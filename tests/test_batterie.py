"""La batterie commune : qui peut l'héberger et de quelle taille, puissance toujours consommée, énergie au quart d'heure."""
import json
import subprocess

import numpy as np
import pytest
from pytest import approx

from prospection import app, config
from prospection.calendrier import Calendrier

MOTEUR = config.RACINE / "app" / "moteur.js"
REGLES = f"const B = require({json.dumps(str(config.RACINE / 'app' / 'batterie.js'))});"
AFFINAGE = f"const A = require({json.dumps(str(config.RACINE / 'app' / 'affinage.js'))});"
PRIX = config.charger()["prix"]
CFG = config.charger()["batterie"]
CAL = Calendrier(2025)
NUIT = np.ones((12, 3, 96))
NUIT[:, :, :12] = 0.2
FORMES = {"PLAT": np.ones((12, 3, 96)), "NUIT": NUIT}
# Soleil de 12 h à 13 h : quatre quarts d'heure par jour.
MIDI = ((CAL.quart >= 48) & (CAL.quart < 52)).astype(float)


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("batterie") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [MIDI])))
    return f


def js(corps, brut, **valeurs):
    """Exécute le corps avec le moteur sous le nom M et les valeurs sous v."""
    code = (f"const M = require({json.dumps(str(MOTEUR))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def regles(corps, **valeurs):
    """Exécute le corps avec les règles de la batterie sous le nom B, sans le moteur."""
    code = (f"{REGLES} const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh, forme="PLAT"):
    return {"cle": cle, "forme": forme, "kwh_an": kwh}


def batterie(kw, chez=None):
    """Une batterie de 2 h, à la centrale si chez est absent."""
    return {"kw": kw, "kwh": 2 * kw} | ({"voisin": chez} if chez else {})


def stocker(brut, kwh_an, voisins, batteries):
    return js("return M.stocker(v.c, v.l, v.b);", brut, c={"production": 0, "kwh_an": kwh_an}, l=voisins, b=batteries)


def test_le_talon(brut):
    assert js("return [M.talon({ forme: 'PLAT', kwh_an: 350400 }), M.talon({ forme: 'NUIT', kwh_an: 350400 })];", brut) == approx([40, 8.8889], rel=1e-4)


def test_le_talon_garde_chaque_centile(brut):
    r = js("const a = { forme: 'NUIT', kwh_an: 350400 }; return [M.talon(a), M.talon(a, 50), M.talon(a), M.talon({ ...a, kwh_an: 175200 })];", brut)
    assert r == approx([8.8889, 44.4444, 8.8889, 4.4444], rel=1e-4)


@pytest.mark.parametrize("chez_voisin", [False, True])
def test_stocker_a_la_main(brut, chez_voisin):
    r = stocker(brut, 146_000, [voisin("a", 350_400)], [batterie(100, "a" if chez_voisin else None)])
    assert r["surplus_kwh"] == approx(131_400, rel=1e-4)
    assert r["charge"] == approx([36_500], rel=1e-4)
    assert r["rendu"] == approx([31_025], rel=1e-4)


def test_deux_batteries_chargent_au_prorata(brut):
    r = stocker(brut, 43_800, [voisin("a", 350_400)], [batterie(100), batterie(50, "a")])
    assert r["surplus_kwh"] == approx(29_200, rel=1e-4)
    assert r["charge"] == approx([19_466.67, 9_733.33], rel=1e-4)
    assert r["rendu"] == approx([16_546.67, 8_273.33], rel=1e-4)


def test_chez_un_voisin_elle_ne_rend_pas_plus_que_sa_consommation(brut):
    voisins = [voisin("a", 8_760), voisin("b", 341_640)]
    r = stocker(brut, 146_000, voisins, [batterie(100, "a")])
    assert r["surplus_kwh"] == approx(131_400, rel=1e-4)
    assert r["charge"] == approx([10_066.34], rel=1e-4)
    assert r["rendu"] == approx([8_383], rel=1e-4)
    r = stocker(brut, 146_000, voisins, [batterie(100)])
    assert (r["charge"], r["rendu"]) == (approx([36_500], rel=1e-4), approx([31_025], rel=1e-4))


def test_sans_batterie_seul_le_surplus(brut):
    r = stocker(brut, 146_000, [voisin("a", 350_400)], [])
    assert (r["surplus_kwh"], r["charge"], r["rendu"]) == (approx(131_400, rel=1e-4), [], [])


def test_l_energie_se_conserve(brut):
    alea = np.random.default_rng(7)
    voisins = [voisin(k, float(alea.uniform(5_000, 400_000)), f) for k, f in zip("abc", ("PLAT", "NUIT", "PLAT"))]
    batteries = [batterie(float(alea.uniform(100, 1000)), chez) for chez in (None, "a", "b", "c")]
    production = float(alea.uniform(200_000, 900_000))
    r = js("return [M.stocker(v.c, v.l, v.b), M.partage(v.c, v.l).total_kwh];", brut, c={"production": 0, "kwh_an": production}, l=voisins, b=batteries)
    s, direct = r
    charge, rendu = sum(s["charge"]), sum(s["rendu"])
    assert 0 < rendu <= charge * 0.85 + 1e-6 and charge <= s["surplus_kwh"]
    for x, y in zip(s["charge"], s["rendu"]):
        assert y <= x * 0.85 + 1e-6
    assert s["surplus_kwh"] == approx(production - direct, rel=1e-9)
    assert direct + rendu <= min(production, sum(v["kwh_an"] for v in voisins))


# Qui peut héberger

LIBRE = {"id": "c1", "kw": 2365, "contrat": "Appel d'offres probable", "plancher": {"complement": True, "origine": "appel d'offres"}}
ACHAT = {"contrat": "S21 probable", "plancher": {"complement": False, "origine": "barème"}}


def v(cle, kw, **champs):
    """Un voisin qui consomme toujours la même puissance, tel qu'affinage.js le rend."""
    return voisin(cle, kw * 8760) | {"etat": "recruter", "secteur": "INDUSTRIE", "source": "mesuré", "confiance": "A"} | champs


def hotes(brut, voisins, centrale=LIBRE, cfg=CFG, **x):
    """Un voisin à recruter ou d'accord est gardé dans la boucle, les autres sont hors du calcul."""
    rangs = [n for n in voisins if n["etat"] in ("recruter", "accord")]
    e = {"centrale": centrale, "rangs": rangs, "gardes": rangs, "hors": [n for n in voisins if n not in rangs]}
    return js(f"{REGLES} return B.hotes({{ ...v.x, e: v.e, cfg: v.cfg, moteur: M }});", brut, e=e, cfg=cfg, x={"annee": 2028} | x)


def tailles(r):
    return {h["cle"]: h["kw"] for h in r["possibles"]}


def seul(r):
    """Le seul voisin de la réponse, possible ou exclu."""
    [h] = [h for h in r["possibles"] + r["exclus"] if not h["centrale"]]
    return h


def test_l_exemple(brut):
    r = hotes(brut, [v("petit", 93.99), v("b", 160.6), v("a", 343.1)])
    assert [(h["cle"], h["limite"], h["propose"], h["kw"]) for h in r["possibles"]] == [("c1", 1000, 1000, 1000), ("a", 343, 250, 250), ("b", 160, 150, 150)]
    assert [(h["cle"], h["limite"], h["refus"]) for h in r["exclus"]] == [("petit", 93, "petit")] and r["total"] == 3
    assert [h["centrale"] for h in r["possibles"]] == [True, False, False]
    assert all(h["refus"] is None and h["ecrite"] is None and not h["reduite"] for h in r["possibles"])


@pytest.mark.parametrize("kw, limite, possible", [(99.96, 99, False), (100, 100, True), (1500, 1000, True)])
def test_la_limite_s_arrondit_vers_le_bas(brut, kw, limite, possible):
    r = hotes(brut, [v("a", kw)])
    assert seul(r)["limite"] == limite and ("a" in tailles(r)) == possible
    assert (seul(r)["kw"] > 0) == possible


@pytest.mark.parametrize("champs, limite, averifier", [
    ({"compteurs": 2}, 171, True), ({"compteurs": 1}, 343, False), ({}, 343, True), ({"compteurs": None}, 343, True), ({"compteurs": 0}, 343, True),
    ({"compteurs": 2, "courbe": {"kwh_an": 1}}, 343, False), ({"courbe": {"kwh_an": 1}}, 343, False)])
def test_deux_compteurs_divisent_la_limite(brut, champs, limite, averifier):
    h = seul(hotes(brut, [v("a", 343.1, **champs)]))
    assert (h["limite"], h["averifier"], h["compteurs"]) == (limite, averifier, champs.get("compteurs") or None)


def test_trois_voisins_au_depart_puis_retirer_n_en_ajoute_pas(brut):
    quatre = [v("f", 120), v("d", 130), v("b", 160), v("a", 343)]
    assert tailles(hotes(brut, quatre)) == {"c1": 1000, "a": 250, "b": 150, "d": 100, "f": 0}
    r = hotes(brut, quatre, tailles={"a": 0})
    assert tailles(r) == {"c1": 1000, "a": 0, "b": 150, "d": 100, "f": 0}
    assert [(h["cle"], h["ecrite"], h["reduite"]) for h in r["possibles"]][1:3] == [("a", 0, False), ("b", None, False)]
    assert tailles(hotes(brut, quatre, tailles={"f": 110})) == {"c1": 1000, "a": 250, "b": 150, "d": 100, "f": 110}
    assert set(tailles(hotes(brut, quatre, tailles={k: 0 for k in ("c1", "a", "b", "d")})).values()) == {0}


def test_a_limite_egale_la_cle_decide(brut):
    assert list(tailles(hotes(brut, [v("z", 1500), v("b", 2000), v("m", 1200)]))) == ["c1", "b", "m", "z"]


def test_une_taille_ecrite_trop_grande_est_ramenee(brut):
    h = seul(hotes(brut, [v("a", 343.1)], tailles={"a": 500}))
    assert (h["kw"], h["ecrite"], h["reduite"]) == (340, 500, True)
    h = seul(hotes(brut, [v("a", 343.1)], tailles={"a": 340}))
    assert (h["kw"], h["reduite"]) == (340, False)
    h = seul(hotes(brut, [v("a", 93.99)], tailles={"a": 250}))
    assert (h["kw"], h["refus"], h["ecrite"], h["reduite"]) == (0, "petit", 250, True)
    assert not seul(hotes(brut, [v("a", 93.99)]))["reduite"]


def test_deja_retire_puis_trop_petit_n_est_pas_reduit(brut):
    """Retiré par Florent avant : sa consommation n'y est pour rien."""
    h = seul(hotes(brut, [v("a", 93.99)], tailles={"a": 0}))
    assert (h["refus"], h["ecrite"], h["reduite"]) == ("petit", 0, False)


@pytest.mark.parametrize("ecrite, kw", [(0, 0), (40, 0), (60, 100), (155, 150), (250, 250)])
def test_de_dix_en_dix_zero_ou_au_moins_cent(brut, ecrite, kw):
    h = seul(hotes(brut, [v("a", 343.1)], tailles={"a": ecrite}))
    assert (h["kw"], h["ecrite"], h["reduite"]) == (kw, ecrite, False)


def test_une_taille_dont_l_hote_n_existe_plus(brut):
    assert hotes(brut, [v("a", 343.1)], tailles={"x3": 250}) == hotes(brut, [v("a", 343.1)])


@pytest.mark.parametrize("etat, possible", [("accord", True), ("recruter", True), ("prix", True), ("optimum", True), ("refus", False), ("retire", False), ("loin", False), ("ailleurs", False)])
def test_les_voisins_etudies(brut, etat, possible):
    r = hotes(brut, [v("a", 343.1, etat=etat), v("b", 160.6)])
    assert ("a" in tailles(r)) == possible and "b" in tailles(r)
    assert r["exclus"] == [] and r["total"] == 2


def test_ce_qu_il_faut_dire_a_cote_de_la_taille(brut):
    r = hotes(brut, [v("a", 343.1, source="estimé", secteur="TERTIAIRE", confiance="D"), v("b", 160, source="mesuré sur sa courbe", courbe={"kwh_an": 1})])
    dits = ("source", "secteur", "confiance", "courbe")
    assert [[h[k] for k in dits] for h in r["possibles"]] == [[None, None, None, False], ["estimé", "TERTIAIRE", "D", False], ["mesuré sur sa courbe", "INDUSTRIE", "A", True]]
    assert [h["kwh_an"] for h in r["possibles"]] == [None, approx(343.1 * 8760), approx(160 * 8760)]


@pytest.mark.parametrize("signe, fixe", [({"sorte": "fixe"}, True), ({"sorte": "indexe"}, False), ({"fin": "2029-12-31"}, None), (None, None)])
def test_le_prix_de_son_contrat(brut, signe, fixe):
    """Une date de fin seule ne dit pas si le prix est fixe."""
    r = hotes(brut, [v("a", 343.1, **({"signe": signe} if signe else {}))])
    assert [h["fixe"] for h in r["possibles"]] == [False, fixe]


def test_les_seuils_viennent_des_reglages(brut):
    nuit = v("n", 800) | {"forme": "NUIT"}      # 800 kW en moyenne, 178 kW au 10e centile, 889 au milieu
    assert seul(hotes(brut, [nuit]))["limite"] == 177 and seul(hotes(brut, [nuit], cfg=CFG | {"talon": 50}))["limite"] == 888
    autres = CFG | {"kw_min": 140, "kw_max": 600, "pas_kw": 20, "tailles": [140, 400], "voisins_max": 1}
    r = hotes(brut, [v("a", 700), v("b", 450), v("c", 139)], cfg=autres, tailles={"c1": 330})
    assert tailles(r) == {"c1": 320, "a": 400, "b": 0} and [h["cle"] for h in r["exclus"]] == ["c"]
    assert [h["limite"] for h in r["possibles"]] == [600, 600, 450]


def test_dans_la_boucle_ou_non(brut):
    r = hotes(brut, [v("a", 343.1), v("b", 160.6, etat="prix")])
    assert {h["cle"]: h["boucle"] for h in r["possibles"]} == {"c1": True, "a": True, "b": False}


def test_deja_une_batterie_ailleurs(brut):
    quatre = [v("f", 120), v("d", 130), v("b", 160), v("a", 343)]
    r = hotes(brut, quatre, pris={"a": "c2"})
    assert tailles(r) == {"c1": 1000, "a": 0, "b": 150, "d": 100, "f": 100}
    assert {h["cle"]: h["pris"] for h in r["possibles"]} == {"c1": None, "a": "c2", "b": None, "d": None, "f": None}
    assert tailles(hotes(brut, quatre, pris={"a": "c2"}, tailles={"a": 200}))["a"] == 200


def test_la_centrale_exclue_par_son_contrat(brut):
    r = hotes(brut, [v("a", 343.1)], centrale=LIBRE | ACHAT, tailles={"c1": 500})
    assert tailles(r) == {"a": 250}
    assert [(h["cle"], h["refus"], h["kw"], h["ecrite"], h["reduite"]) for h in r["exclus"]] == [("c1", "achat", 0, 500, False)]


@pytest.mark.parametrize("kw, limite, refus", [(99.9, 99, "petit"), (100, 100, "achat"), (630.7, 630, "achat")])
def test_trop_petite_avant_son_contrat(brut, kw, limite, refus):
    """Trop petite, son contrat ne change rien : rien à demander au producteur."""
    [h] = hotes(brut, [], centrale=LIBRE | ACHAT | {"kw": kw})["exclus"]
    assert (h["limite"], h["refus"]) == (limite, refus)


def test_plusieurs_producteurs(brut):
    demander = {"contrat": "Appel d'offres probable", "plancher": {"complement": False, "origine": "lauréat"}}
    # La boucle réunie dit « complément » dès qu'un seul producteur en a un : chaque centrale se juge sur son propre contrat.
    boucle = {"id": "c1", "kw": 1605, "contrat": "S21 probable", "plancher": {"complement": True},
              "producteurs": [LIBRE | ACHAT | {"kw": 400}, LIBRE | {"id": "c2", "kw": 755}, LIBRE | demander | {"id": "c3", "kw": 450}]}
    r = hotes(brut, [v("a", 343.1)], centrale=boucle)
    assert tailles(r) == {"c2": 750, "a": 250}
    assert [(h["cle"], h["refus"]) for h in r["exclus"]] == [("c1", "achat"), ("c3", "demander")]


def test_ce_que_rend_affinage(brut):
    """Le vrai calcul de la fiche : voisin gardé, écarté pour son prix, ajouté à la main, refusé."""
    tous = {k: v(k, kw, nom=None, mention_nom="inconnue", adresse="RUE X", naf2="10", candidats=[], lieux=[], compteurs=n) for k, kw, n in (("a", 343.1, 2), ("b", 160.6, 1), ("c", 500, None))}
    centrale = LIBRE | {"nom": "Toit", "commune": "Blyes", "production": 0, "kwh_an": 300_000, "voisins": [[k, 300] for k in tous]}
    centrale["plancher"] = centrale["plancher"] | {"prix": [60, 65, 70], "source": ""}
    aff = {"choix": {"a": {"etat": "accord"}, "c": {"etat": "refus"}}, "ajoutes": {"x1": {"nom": "Ajouté", "naf2": "10", "kwh_an": 876_000}}, "prix": {"min_voisin": 1e5}}
    r = js(f"{REGLES} {AFFINAGE} const e = A.calculer({{ ...M, forme: () => 'PLAT' }}, v.c, v.par, {{ a: {{ contrat: {{ sorte: 'fixe' }} }} }}, v.aff, v.prix);"
           "return { etats: [...e.rangs, ...e.hors].map(x => [x.cle, x.etat]), ...B.hotes({ e, moteur: M, cfg: v.cfg, annee: 2028 }) };", brut, c=centrale, par=tous, aff=aff, prix=PRIX, cfg=CFG)
    assert dict(r["etats"]) == {"a": "accord", "b": "prix", "c": "refus", "x1": "prix"}
    dits = ("cle", "limite", "compteurs", "averifier", "fixe", "boucle", "source", "secteur", "confiance")
    assert [tuple(h[k] for k in dits) for h in r["possibles"]][1:3] == [("a", 171, 2, True, True, True, "mesuré", "INDUSTRIE", "A"), ("b", 160, 1, False, None, False, "mesuré", "INDUSTRIE", "A")]
    [x] = [h for h in r["possibles"] if h["cle"] == "x1"]
    assert (x["limite"], x["compteurs"], x["averifier"], x["source"], x["confiance"]) == (100, None, True, "ajouté par toi", "C") and r["total"] == 4


def test_ce_qui_ne_prend_pas_un_site():
    def pris(hors_projet=None, *projets, boucle=("c1",)):
        return regles("return B.pris(v);", tailles=hors_projet or {}, projets={f"P{i}": p for i, p in enumerate(projets)}, centrales=[{"id": i} for i in boucle])

    def projet(**champs):
        return {"centrale": "c2", "etape": "idee", "archive": False, "tailles": {"a": 250}} | champs

    assert pris({"c2": {"a": 250, "b": 0}}) == {"a": "c2"}
    assert pris(None, projet()) == {"a": "c2"}
    assert pris({"c1": {"a": 250}}) == {} and pris(None, projet(centrale="c1")) == {}
    assert pris(None, projet(archive=True), projet(etape="abandonne"), projet(tailles={"a": 0})) == {}
    assert pris({"c2": {"a": 250}}, projet(), boucle=("c1", "c2")) == {}
    assert pris({"c2": {"a": 0}, "c3": {"a": 100}}) == {"a": "c3"}


def test_aussi_voisin_d_autres_centrales():
    centrales = [{"id": f"c{i}", "voisins": [[k, 300] for k in l]} for i, l in enumerate(("ab", "a", "a", "b"), 1)]
    for siennes, attendu in ((["c1"], 2), (["c1", "c2"], 1), (["c4"], 3)):
        assert regles("return B.aussi('a', v.c, v.s);", c=centrales, s=[{"id": i} for i in siennes]) == attendu


def test_lire():
    r = regles("return B.lire(v.cfg, v.c, 'c1');", cfg=CFG, c={"tous": {"bat_baisse": 40, "bat_hotes": 12}, "c1": {"bat_baisse": 30}, "c2": {"bat_hotes": 20}})
    assert r["bat_baisse"] == [65, 30, 15] and r["bat_hotes"] == [12, 12, 12] and r["bat_plancher"] == [56, 72, 95]
    assert list(r) == [x["cle"] for x in CFG["reglages"]]
    lire = lambda c: regles("return B.lire(v.cfg, v.c, 'c1');", cfg=CFG, c=c)
    assert lire({"tous": {"bat_baisse": 40}, "c1": {"bat_baisse": 90}})["bat_baisse"] == [65, 40, 15]
    assert lire({"c1": {"bat_baisse": 90}})["bat_baisse"] == [65, 28, 15]
    assert lire({"c1": {"bat_baisse": 0}})["bat_baisse"] == [65, 0, 15]


@pytest.mark.parametrize("x, attendu", [
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": True, "origine": "appel d'offres"}}, "possible"),
    ({"contrat": "Vente libre", "plancher": {"complement": False}}, "possible"),
    ({"contrat": "Ancien contrat", "fin_loi": "2027-07-01", "plancher": {}}, "possible"),
    ({"contrat": "Ancien contrat", "fin_loi": "2028-07-01", "plancher": {}}, "achat"),
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": False, "origine": "lauréat"}}, "demander"),
    ({"contrat": "S21 ou S17", "plancher": {"complement": False, "origine": "barème"}}, "achat"),
    ({"contrat": "S21 ou S17", "plancher": {"complement": False, "origine": "appel d'offres"}}, "demander"),
    ({"contrat": "S21 probable", "plancher": {"complement": False, "origine": "barème", "source": "Appel d'offres simplifié, période 1"}}, "demander"),
    ({"contrat": "S21 au tarif de juin 2026 possible", "plancher": {"complement": False, "origine": "barème", "source": "S21, demande supposée"}}, "achat"),
    ({"contrat": "Obligation d'achat", "plancher": {"complement": False, "origine": "appel d'offres"}}, "achat"),
    ({"contrat": "Contrat antérieur au S21", "plancher": {"complement": False}}, "demander"),
    ({"contrat": "Date de mise en service inconnue", "plancher": {}}, "demander"),
    ({}, "demander")])
def test_le_contrat_de_la_centrale(x, attendu):
    assert regles("return B.contrat(v.x, 2028);", x=x) == attendu


def test_un_ancien_contrat_selon_l_annee():
    assert regles("return [2027, 2028].map(a => B.contrat(v.x, a));", x={"contrat": "Ancien contrat, arrêté le 01/07/2027", "fin_loi": "2027-07-01", "plancher": {}}) == ["achat", "possible"]


def test_les_alertes():
    C, V, rien = (lambda kw: {"centrale": True, "kw": kw}), (lambda kw: {"centrale": False, "kw": kw}), {"essai": False, "certificats": None, "petits": False}
    alertes = lambda groupe, annee=2028: regles("return B.alertes(v.g, v.a, v.cfg);", g=groupe, a=annee, cfg=CFG)
    assert alertes([C(1000), V(250)]) == {"essai": True, "certificats": "avant", "petits": False}
    assert alertes([V(250), V(150)], 2027) == {"essai": False, "certificats": "pendant", "petits": False}
    assert alertes([C(150)]) == alertes([C(150), C(150)]) == alertes([]) == rien
    assert alertes([C(150), V(150)])["petits"]
    assert not alertes([C(250), V(150)])["petits"] and not alertes([V(150), V(150)])["petits"]
