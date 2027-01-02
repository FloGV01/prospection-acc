"""La batterie commune : qui peut l'héberger et de quelle taille, puissance toujours consommée, énergie au quart d'heure."""
import json
import subprocess
from datetime import date

import numpy as np
import pytest
from pytest import approx

from prospection import app, centrales, config, plancher
from prospection.calendrier import Calendrier

MOTEUR = config.RACINE / "app" / "moteur.js"
REGLES = f"const B = require({json.dumps(str(config.RACINE / 'app' / 'batterie.js'))});"
AFFINAGE = f"const A = require({json.dumps(str(config.RACINE / 'app' / 'affinage.js'))});"
PRIX = config.charger()["prix"]
CFG = config.charger()["batterie"]
CAL = Calendrier(2025)
NUIT = np.ones((12, 3, 96))
NUIT[:, :, :12] = 0.2
# Des entiers sur 16 bits, le plus grand compris : la page relit exactement les mêmes.
VARIE = np.random.default_rng(3).integers(5_000, 65_536, (12, 3, 96)).astype(float)
VARIE[0, 0, 0] = 65_535
FORMES = {"PLAT": np.ones((12, 3, 96)), "NUIT": NUIT, "VARIE": VARIE}
# Soleil de 12 h à 13 h, ou de 8 h à 9 h : quatre quarts d'heure par jour.
MIDI = ((CAL.quart >= 48) & (CAL.quart < 52)).astype(float)
MATIN = ((CAL.quart >= 32) & (CAL.quart < 36)).astype(float)


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("batterie") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [MIDI, MATIN])))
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


@pytest.mark.parametrize("ligne, limite, refus, serree", [(None, 343, None, False), (2000, 343, None, False), (687, 343, None, False), (500, 156, None, True), (443.1, 100, None, True), (443, 99, "ligne", True), (300, 0, "ligne", True)])
def test_la_batterie_tient_dans_le_raccordement_en_place(brut, ligne, limite, refus, serree):
    """Florent, 02/01/2027 : pas de raccordement neuf, la batterie s'adapte. Il consomme 343,1 kW tout le temps : ce qui reste est pour la recharge."""
    h = seul(hotes(brut, [v("a", 343.1)], lignes={} if ligne is None else {"a": ligne}))
    assert (h["limite"], h["refus"], h["serree"], h["consomme"], h["ligne"]) == (limite, refus, serree, 343, ligne)


def test_le_raccordement_se_compare_aux_heures_chargees(brut):
    """Ce qu'il consomme 95 % du temps, par compteur, et non son minimum. Un site trop petit le reste, quel que soit son raccordement."""
    nuit = voisin("a", 3_000_000, "NUIT") | {"etat": "recruter"}
    haut = js("return M.talon(v.l, 95);", brut, l=nuit)
    assert haut > js("return M.talon(v.l, 10);", brut, l=nuit) * 4
    h = seul(hotes(brut, [nuit], cfg=CFG | {"talon": 50}, lignes={"a": haut + 120.5}))
    assert (h["limite"], h["serree"]) == (120, True)
    deux = seul(hotes(brut, [v("a", 600, compteurs=2)], lignes={"a": 450}))
    assert (deux["limite"], deux["consomme"]) == (150, 300)
    assert seul(hotes(brut, [v("a", 90)], lignes={"a": 95}))["refus"] == "petit"


def test_une_taille_ecrite_se_ramene_au_raccordement(brut):
    h = seul(hotes(brut, [v("a", 343.1)], tailles={"a": 300}, lignes={"a": 500}))
    assert (h["ecrite"], h["kw"], h["reduite"]) == (300, 150, True)
    h = seul(hotes(brut, [v("a", 343.1)], tailles={"a": 300}, lignes={"a": 400}))
    assert (h["refus"], h["kw"], h["reduite"]) == ("ligne", 0, True)


def test_les_raccordements_ecrits():
    """Lus parmi les réglages, sur le site. Une valeur vide, hors des bornes ou qui n'est pas un nombre ne limite rien."""
    bp = {"a": {"bat_ligne": 630}, "b": {"bat_ligne": None}, "c": {"bat_ligne": 0}, "d": {"bat_ligne": "500"}, "e": {"bat_ligne": CFG["ligne_max"] + 1}, "c1": {"bat_hotes": 12}, "tous": {}}
    assert regles("return B.lignes(v.bp, v.cfg);", bp=bp, cfg=CFG) == {"a": 630}
    assert regles("return B.reglages({ ...v.cfg, pointe: undefined });", cfg=CFG) is None      # des données préparées avant cette règle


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


def test_assez_gros_mais_hors_du_calcul(brut):
    """Il consomme assez : s'il ne reste personne, c'est sa réponse qu'il faut dire, pas sa taille. Les plus gros d'abord, et jamais un petit."""
    hors = [v("petit", 99.96, etat="refus"), v("a", 160.6, etat="refus"), v("b", 343.1, etat="retire"), v("c", 120, etat="loin"), v("d", 300, etat="ailleurs", compteurs=2)]
    r = hotes(brut, [*hors, v("e", 150), v("f", 90, etat="prix")])
    assert [(h["cle"], h["etat"], h["limite"]) for h in r["ecartes"]] == [("b", "retire", 343), ("a", "refus", 160), ("d", "ailleurs", 150), ("c", "loin", 120)]
    assert set(tailles(r)) == {"c1", "e"} and [h["cle"] for h in r["exclus"]] == ["f"] and r["total"] == 7
    assert hotes(brut, [v("a", 343.1)])["ecartes"] == []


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


def test_l_etat_du_voisin(brut):
    """Tel qu'affinage.js le rend, possible ou non : l'écran dit pourquoi il est hors de la boucle. Une centrale n'en a pas."""
    r = hotes(brut, [v("a", 343.1, etat="accord"), v("b", 160.6, etat="prix"), v("d", 150, etat="optimum"), v("petit", 50)])
    assert {h["cle"]: h["etat"] for h in r["possibles"] + r["exclus"]} == {"c1": None, "a": "accord", "b": "prix", "d": "optimum", "petit": "recruter"}


def test_le_bout_du_curseur(brut):
    """maxi : la plus grande taille qu'on peut écrire, au pas près. La limite, elle, garde ce que le site consomme."""
    r = hotes(brut, [v("a", 343.1), v("b", 1500), v("petit", 93.99)], centrale=LIBRE | {"kw": 604})
    assert {h["cle"]: (h["limite"], h["maxi"]) for h in r["possibles"] + r["exclus"]} == {"c1": (604, 600), "a": (343, 340), "b": (1000, 1000), "petit": (93, 90)}
    assert seul(hotes(brut, [v("a", 343.1)], tailles={"a": 9999}))["kw"] == 340
    assert seul(hotes(brut, [v("a", 343.1)], cfg=CFG | {"pas_kw": 50}))["maxi"] == 300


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


@pytest.mark.parametrize("kw, limite, refus", [(99.9, 99, "petit"), (100, 100, "achat"), (150, 100, "achat"), (151, 99, "tension"), (250, 0, "tension"), (251, 251, "achat"), (630.7, 630, "achat")])
def test_trop_petite_avant_son_contrat(brut, kw, limite, refus):
    """Trop petite, ou sans place en basse tension, son contrat ne change rien : rien à demander au producteur."""
    [h] = hotes(brut, [], centrale=LIBRE | ACHAT | {"kw": kw})["exclus"]
    assert (h["limite"], h["refus"]) == (limite, refus)


@pytest.mark.parametrize("kw, limite", [(99.9, 99), (120, 120), (125, 125), (130, 120), (149.6, 100), (150.4, 99), (236, 14), (250, 0), (250.5, 250), (604, 604), (2365, 1000)])
def test_la_place_en_basse_tension(brut, kw, limite):
    """Solaire et batterie réunis ne dépassent pas 250 kW : au-delà, tout le raccordement serait à refaire. Une centrale plus grosse est déjà en moyenne tension."""
    r = hotes(brut, [v("a", 120)], centrale=LIBRE | {"kw": kw})
    [c] = [h for h in r["possibles"] + r["exclus"] if h["centrale"]]
    assert (c["limite"], c["solaire"], c["refus"]) == (limite, kw, None if limite >= 100 else "petit" if kw < 100 else "tension")
    assert seul(r)["limite"] == 120 and seul(r)["solaire"] is None      # un voisin n'est pas concerné
    [d] = [h for h in hotes(brut, [], centrale=LIBRE | {"kw": kw}, cfg=CFG | {"seuil_bt_kw": 0})["possibles"] if h["centrale"]] or [None]
    assert (d and d["limite"]) == (min(1000, int(kw)) if kw >= 100 else None)


def test_une_taille_ecrite_avant_la_regle_de_basse_tension(brut):
    """Elle se retire d'elle-même, et l'écran peut le dire."""
    [c] = hotes(brut, [], centrale=LIBRE | {"kw": 200}, tailles={"c1": 150})["exclus"]
    assert (c["refus"], c["kw"], c["ecrite"], c["reduite"]) == ("tension", 0, 150, True)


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
           "const h = B.hotes({ e, moteur: M, cfg: v.cfg, annee: 2028 }), groupe = h.possibles.filter(x => x.kw > 0), etude = B.etudier(groupe, B.lire(v.cfg, {}, 'c1'), v.cfg);"
           "return { etats: [...e.rangs, ...e.hors].map(x => [x.cle, x.etat]), ...h, haut: e.gardes[0].haut[1], vente: e.plancher[1], energie: B.energie({ moteur: M, e, groupe, etude, cfg: v.cfg, entretien: 2.2 }) };", brut, c=centrale, par=tous, aff=aff, prix=PRIX, cfg=CFG)
    assert dict(r["etats"]) == {"a": "accord", "b": "prix", "c": "refus", "x1": "prix"}
    dits = ("cle", "limite", "compteurs", "averifier", "fixe", "boucle", "source", "secteur", "confiance")
    assert [tuple(h[k] for k in dits) for h in r["possibles"]][1:3] == [("a", 171, 2, True, True, True, "mesuré", "INDUSTRIE", "A"), ("b", 160, 1, False, None, False, "mesuré", "INDUSTRIE", "A")]
    [x] = [h for h in r["possibles"] if h["cle"] == "x1"]
    assert (x["limite"], x["compteurs"], x["averifier"], x["source"], x["confiance"]) == (100, None, True, "ajouté par toi", "C") and r["total"] == 4
    assert [(h["cle"], h["etat"], h["limite"]) for h in r["ecartes"]] == [("c", "refus", 500)]
    g = r["energie"]["gardes"]      # a seul est gardé : sa batterie et celle de la centrale, sans celles de b et de x1
    assert (g["nombre"], g["batteries"], r["energie"]["tous"]["nombre"]) == (1, 2, 3)
    assert g["prix"] == approx(r["haut"]) and g["vente"] == r["vente"] and g["cout_an"] == approx((2000 * 300 + 300 * 426.67) * (1 / 15 + .022), rel=1e-4)


# Toute une zone, sans boucle solaire

def zone(brut, voisins, centrales=(LIBRE,), **x):
    return js(f"{REGLES} return B.zone({{ ...v.x, voisins: v.l, centrales: v.c, cfg: v.cfg, moteur: M }});", brut, l=voisins, c=list(centrales), cfg=CFG, x={"annee": 2028} | x)


def test_le_groupe_d_une_zone_part_vide(brut):
    """Personne n'est choisi d'avance, pas même une centrale. Le reste suit les mêmes règles que pour une boucle."""
    l = [v("petit", 93.99), v("b", 160.6), v("a", 343.1, etat=None), v("z", 1500)]
    r = zone(brut, l, (LIBRE, ACHAT | {"id": "c2", "kw": 900}))
    assert [(h["cle"], h["limite"], h["propose"], h["kw"], h["ecrite"]) for h in r["possibles"]] == [("c1", 1000, 1000, 0, None), ("z", 1000, 1000, 0, None), ("a", 343, 250, 0, None), ("b", 160, 150, 0, None)]
    assert [(h["cle"], h["refus"]) for h in r["exclus"]] == [("c2", "achat"), ("petit", "petit")] and r["ecartes"] == [] and r["total"] == 4
    assert not any(h["boucle"] for h in r["possibles"] if not h["centrale"])
    assert [h["cle"] for h in zone(brut, l, ())["possibles"]] == ["z", "a", "b"]


def test_le_groupe_d_une_zone_ne_montre_que_ses_sites(brut):
    """Une taille à 0 reste, pour la remonter. Un site choisi puis devenu trop petit aussi : il faut dire pourquoi il n'y est plus."""
    l = [v("petit", 93.99), v("jamais", 40), v("b", 160.6), v("a", 343.1), v("z", 1500), v("serre", 300)]
    x = {"tailles": {"z": 500, "a": 0, "petit": 150, "serre": 250, "parti": 200}, "lignes": {"serre": 320}}
    r = js(f"{REGLES} return B.choisis(B.zone({{ ...v.x, voisins: v.l, centrales: [], cfg: v.cfg, moteur: M }}));", brut, l=l, cfg=CFG, x={"annee": 2028} | x)
    assert [(h["cle"], h["kw"]) for h in r["possibles"]] == [("z", 500), ("a", 0)]
    assert [(h["cle"], h["refus"], h["reduite"]) for h in r["exclus"]] == [("petit", "petit", True), ("serre", "ligne", True)]


def test_les_sites_classes(brut):
    """Chacun compté seul, à la taille choisie ou proposée : le même résultat que l'étude complète."""
    l = [v("b", 160.6), v("a", 343.1), v("fixe", 343.1, signe={"sorte": "fixe"}), v("z", 1500), v("y", 1600)]
    r, etudes = js(f"{REGLES} const h = B.zone({{ ...v.x, voisins: v.l, centrales: v.c, cfg: v.cfg, moteur: M }}), l = B.classer(h.possibles, v.h, v.cfg); return [l, l.map(x => B.etudier([x], v.h, v.cfg).scenarios[1])];", brut,
                   l=l, c=[LIBRE], cfg=CFG, h=hypotheses(), x={"annee": 2028, "tailles": {"y": 500, "b": 0}})
    assert [(h["cle"], h["kw"], h["choisi"]) for h in r] == [("z", 1000, False), ("y", 500, True), ("c1", 1000, False), ("a", 250, False), ("fixe", 250, False), ("b", 150, True)]      # une taille à 0 reste un choix : sa case reste cochée
    assert [(h["solde"], h["tri"], h["retour"]) for h in r] == [(s["solde"], s["tri"], s["retour"]) for s in etudes]
    assert r[0]["tri"] == approx(5.2, abs=.05) and r[-1]["tri"] < 0


def test_compter_les_sites_qui_gagnent():
    """Juste à l'objectif compte, zéro tout rond non : un site à zéro ne finit pas au-dessus."""
    l = [{"tri": 8, "solde": 900}, {"tri": 7.99, "solde": 800}, {"tri": 0, "solde": 0}, {"tri": -2, "solde": -5}, {"tri": None, "solde": -90}]
    assert regles("return [B.compter(v.l, v.h), B.compter([], v.h)];", l=l, h=hypotheses()) == [{"atteignent": 1, "positifs": 2}, {"atteignent": 0, "positifs": 0}]


def test_le_resultat_court_est_celui_de_l_etude(reference):
    court = regles("return [B.bref(v.g, v.h, v.cfg), B.bref([], v.h, v.cfg)];", g=REF, h=hypotheses(), cfg=CFG)
    s = reference["scenarios"][1]
    assert court == [{"kw": 1400, "solde": s["solde"], "tri": s["tri"], "retour": s["retour"]}, None]


def test_un_voisin_connu_hors_de_toute_centrale(brut):
    """La même personne que dans la fiche d'une centrale : mêmes corrections, même talon."""
    a = v("a", 343.1, nom=None, mention_nom="inconnue", adresse="RUE X", naf2="10", candidats=[], lieux=[], confiance="D")
    del a["source"]
    faits = {"a": {"nom": "Usine", "kwh_an": 876_000, "naf2": "55", "contrat": {"sorte": "fixe"}}}
    centrale = LIBRE | {"nom": "Toit", "commune": "Blyes", "production": 0, "kwh_an": 300_000, "voisins": [["a", 300]]}
    centrale["plancher"] = centrale["plancher"] | {"prix": [60, 65, 70], "source": ""}
    connu, dedans, brute, rien = js(f"{AFFINAGE} const N = {{ ...M, forme: n => n === '55' ? 'NUIT' : 'PLAT' }}, e = A.calculer(N, v.c, {{ a: v.a }}, v.f, {{}}, v.prix), avant = JSON.stringify(v.a), x = A.connaitre(N, v.a, v.f.a); return [x, [...e.rangs, ...e.hors][0], JSON.stringify(v.a) === avant, A.connaitre(N, v.a, undefined)];",
                                    brut, c=centrale, a=a, f=faits, prix=PRIX)
    champs = ("nom", "mention_nom", "kwh_an", "naf2", "secteur", "forme", "source", "signe")
    assert {k: connu[k] for k in champs} == {k: dedans[k] for k in champs} and brute
    assert (connu["nom"], connu["kwh_an"], connu["secteur"], connu["forme"], connu["source"]) == ("Usine", 876_000, "TERTIAIRE", "NUIT", "confirmé par toi")
    assert rien == a | {"source": "estimé"}


def pris(hors_projet=None, *projets, boucle=("c1",), etats=None):
    """etats : { "c2" ou "P0": { hôte: son état là-bas, None s'il n'y est plus } }. Sans rien, il y est encore."""
    return regles("return B.pris({ ...v, etats: (id, projet) => cle => { const l = v.etats[projet ?? id] || {}; return cle in l ? l[cle] : 'recruter'; } });",
                  tailles=hors_projet or {}, projets={f"P{i}": p for i, p in enumerate(projets)}, centrales=[{"id": i} for i in boucle], etats=etats or {})


def projet(**champs):
    return {"centrale": "c2", "etape": "idee", "archive": False, "tailles": {"a": 250}} | champs


def test_ce_qui_ne_prend_pas_un_site():
    assert pris({"c2": {"a": 250, "b": 0}}) == {"a": "c2"}
    assert pris(None, projet()) == {"a": "c2"}
    assert pris({"c1": {"a": 250}}) == {} and pris(None, projet(centrale="c1")) == {}
    assert pris(None, projet(archive=True), projet(etape="abandonne"), projet(tailles={"a": 0})) == {}
    assert pris({"c2": {"a": 250}}, projet(), boucle=("c1", "c2")) == {}
    assert pris({"c2": {"a": 0}, "c3": {"a": 100}}) == {"a": "c3"}


@pytest.mark.parametrize("etat, tient", [("refus", False), ("retire", False), ("ailleurs", False), ("loin", False), (None, False), ("recruter", True), ("accord", True), ("", True)])
def test_un_hote_parti_ne_reserve_plus_son_site(etat, tient):
    """La taille reste écrite : s'il revient, elle réserve à nouveau."""
    assert pris({"c2": {"a": 250, "b": 100}}, etats={"c2": {"a": etat}}) == ({"a": "c2"} if tient else {}) | {"b": "c2"}
    assert pris(None, projet(), etats={"P0": {"a": etat}}) == ({"a": "c2"} if tient else {})


def test_une_taille_morte_ne_cache_pas_une_taille_vivante():
    assert pris({"c2": {"a": 250}, "c3": {"a": 100}}, etats={"c2": {"a": "ailleurs"}}) == {"a": "c3"}
    assert pris({"c2": {"a": 250}}, projet(centrale="c4"), etats={"c2": {"a": None}}) == {"a": "c4"}
    assert pris({"c2": {"a": 250}}, projet(), etats={"P0": {"a": "refus"}}) == {"a": "c2"}      # écarté du projet seulement


def test_un_etat_ne_se_cherche_que_pour_une_taille():
    """Lire une autre centrale coûte du temps : rien à lire pour une taille à 0, la sienne, un projet rangé ou un site déjà pris."""
    lus = regles("const lus = []; B.pris({ ...v, etats: (id, projet) => { lus.push(projet ?? id); return () => 'recruter'; } }); return lus;", centrales=[{"id": "c1"}],
                 tailles={"c1": {"a": 250}, "c2": {"a": 0}, "c3": {"a": 100, "b": 100}, "c5": {"b": 100}}, projets={"P0": projet(archive=True), "P1": projet(tailles={"a": 100}), "P2": projet(tailles={"d": 100})})
    assert lus == ["c3", "P2"]


def test_aussi_voisin_d_autres_centrales():
    centrales = [{"id": f"c{i}", "voisins": [[k, 300] for k in l]} for i, l in enumerate(("ab", "a", "a", "b"), 1)]
    for siennes, attendu in ((["c1"], 2), (["c1", "c2"], 1), (["c4"], 3)):
        assert regles("return B.aussi('a', v.c, v.s);", c=centrales, s=[{"id": i} for i in siennes]) == attendu


def test_lire():
    r = regles("return B.lire(v.cfg, v.c, 'c1');", cfg=CFG, c={"tous": {"bat_baisse": 40, "bat_hotes": 12}, "c1": {"bat_baisse": 30}, "c2": {"bat_hotes": 20}})
    assert r["bat_baisse"] == [65, 30, 9] and r["bat_hotes"] == [12, 12, 12] and r["bat_plancher"] == [56, 72, 95]
    assert list(r) == [x["cle"] for x in CFG["reglages"]]
    lire = lambda c: regles("return B.lire(v.cfg, v.c, 'c1');", cfg=CFG, c=c)
    assert lire({"tous": {"bat_baisse": 40}, "c1": {"bat_baisse": 90}})["bat_baisse"] == [65, 40, 9]
    assert lire({"c1": {"bat_baisse": 90}})["bat_baisse"] == [65, 29, 9]
    assert lire({"c1": {"bat_baisse": 0}})["bat_baisse"] == [65, 0, 9]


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


@pytest.mark.parametrize("ident, kw, service, attendu", [
    ("17W0000013519648", 9000, "2021-12-22", "possible"), ("17W0000013519648", 300, "2021-12-22", "demander"),      # lauréat : un complément seulement au-dessus de 500 kW
    ("", 250, "2026-11-01", "demander"), ("", 250, "2024-02-27", "achat"), ("", 80, "2026-07-01", "achat"),      # « S21 probable » pour les trois : seul le texte du prix dit l'appel d'offres simplifié
    ("", 200, "2021-09-10", "demander"), ("", 80, "2019-05-01", "demander"), ("", 80, None, "demander"),
    ("", 3000, None, "possible"), ("", 501, "2012-06-20", "possible"), ("", 500, "2012-06-20", "demander")])      # au-dessus de 500 kW, même sans rien savoir du contrat
def test_le_contrat_d_apres_le_vrai_prix_plancher(ident, kw, service, attendu):
    """Ce que la préparation écrit vraiment : si plancher.py change un mot, la règle ne doit pas changer sans bruit."""
    jour = service and date.fromisoformat(service)
    x = {"contrat": centrales.contrat_probable(jour, kw, config.charger()).libelle, "plancher": plancher.estimer(ident, kw, jour, plancher.charger())}
    assert regles("return B.contrat(v.x, 2028);", x=x) == attendu


def test_un_contrat_suppose_ou_confirme():
    """Comme partout dans l'app : confirmé si Florent l'a écrit, ou s'il a dit que l'ancien contrat s'arrête. Corriger la puissance ne confirme rien."""
    assert [regles("return B.suppose(v.x);", x=x) for x in ({}, {"origines": {"kw": "toi"}}, {"origines": {"contrat": "toi"}}, {"fin_loi": "2027-07-01"})] == [True, True, False, False]


def test_un_ancien_contrat_selon_l_annee():
    assert regles("return [2027, 2028].map(a => B.contrat(v.x, a));", x={"contrat": "Ancien contrat, arrêté le 01/07/2027", "fin_loi": "2027-07-01", "plancher": {}}) == ["achat", "possible"]


def test_les_alertes():
    C, V, rien = (lambda kw: {"centrale": True, "kw": kw}), (lambda kw: {"centrale": False, "kw": kw}), {"essai": False, "certificats": None, "petits": False}
    seule = rien | {"certificats": "avant"}
    alertes = lambda groupe, annee=2028: regles("return B.alertes(v.g, v.a, v.cfg);", g=groupe, a=annee, cfg=CFG)
    assert alertes([C(1000), V(250)]) == {"essai": True, "certificats": "avant", "petits": False}
    assert alertes([V(250), V(150)], 2027) == {"essai": False, "certificats": "pendant", "petits": False}
    assert alertes([C(150)]) == alertes([C(150), C(150)]) == seule and alertes([]) == rien      # la réserve par batterie est un essai, même sans voisin
    assert regles("return B.alertes(v.g, 2028, { ...v.cfg, certificats_fin: '2050-01-01' });", g=[C(150)], cfg=CFG) == rien
    assert alertes([C(150), V(150)])["petits"]
    assert not alertes([C(250), V(150)])["petits"] and not alertes([V(150), V(150)])["petits"]


# L'argent

NOMS = ("prudent", "normal", "optimiste")
REF = [{"cle": "c1", "centrale": True, "solaire": 2365, "kw": 1000, "fixe": False, "boucle": True},
       {"cle": "a", "centrale": False, "solaire": None, "kw": 250, "fixe": False, "boucle": True},
       {"cle": "b", "centrale": False, "solaire": None, "kw": 150, "fixe": False, "boucle": True}]
# Tout nombre sans valeur, et tout champ vide : JSON les cacherait en null ou les enlèverait.
# Le calcul d'avant le 02/01/2027, qui se refait à la main : ni frais de réseau, ni raccordement, ni inflation, ni impôt, et les prix de départ de ce jour-là.
# place n'est pas un réglage : présent, il dit de ne rien perdre sur la ligne partagée avec le solaire.
SANS = dict(reseau=0, abonnement=0, raccordement=0, inflation=0, impot=0, place=0)
AVANT = SANS | dict(depart=283, baisse=[65, 28, 15])
MALADES = "const malades = (x, ou = 'r') => x === undefined || typeof x === 'number' && !Number.isFinite(x) ? [ou] : x && typeof x === 'object' ? Object.entries(x).flatMap(([k, y]) => malades(y, ou + '.' + k)) : [];"


def hypotheses(**mis):
    """Les valeurs de départ, avec celles passées : une seule pour les trois scénarios, ou les trois."""
    h = {r["cle"]: [r[n] for n in NOMS] for r in CFG["reglages"]}
    return h | {f"bat_{k}": x if isinstance(x, list) else [x] * 3 for k, x in mis.items()}


def reglages(h):
    return CFG | {"partage": [[1, 0]]} if "bat_place" in h else CFG


def etudier(groupe=REF, /, **mis):
    h = hypotheses(**mis)
    x = regles(f"{MALADES} const r = B.etudier(v.g, v.h, v.cfg); return {{ r, malades: malades(r) }};", g=groupe, h=h, cfg=reglages(h))
    assert x["malades"] == []
    return x["r"]


def flux(h, groupe=REF, **x):
    return regles("return B.flux(v.g, v.h, v.cfg, v.constant);", g=groupe, h=h, cfg=reglages(h), **x)


def scenario(i, **mis):
    return {k: x[i] for k, x in hypotheses(**mis).items()}


@pytest.fixture(scope="module")
def reference():
    return etudier()


@pytest.fixture(scope="module")
def avant():
    return etudier(**AVANT)


def test_le_cas_de_reference(reference):
    r = reference
    assert r["achat"] == approx(918_000) and r["raccordement"] == 0 and r["prix"] == approx([300, 380, 426.67], abs=.01)      # derrière le compteur, pas de raccordement neuf
    assert [s["solde"] for s in r["scenarios"]] == approx([-57_531, 35, 85_687], abs=1)
    assert r["scenarios"][0]["tri"] is None and [s["tri"] for s in r["scenarios"][1:]] == approx([.01, 17.12], abs=.01)
    assert [s["retour"] for s in r["scenarios"]] == [None, 2042, 2032]
    assert r["part"] == [None, None, 39] and (r["offre"], r["offre_groupe"], r["prix_max"]) == (221, 203, 230)
    assert list(r["necessaire"].values()) == approx([120.7, 184.9], abs=.05) and [l["tri"] for l in r["leviers"]] == approx([.01, 1.97, 2.18, 4.10], abs=.01)
    assert [round(k) for _, k in r["courbe"]] == [349, 220, 182, 154, 121, 101, 100]
    assert r["fixe"] is None and r["croise"] is False


def test_le_depart_est_la_somme_des_marches():
    """Ce que l'écran liste, marché par marché, fait bien le prix de départ des trois scénarios."""
    [depart] = [r for r in CFG["reglages"] if r["cle"] == "bat_depart"]
    assert sum(x for _, x, _ in CFG["marches"]) == depart["prudent"] == depart["normal"] == depart["optimiste"]
    calcules = sum(x for _, x, origine in CFG["marches"] if origine == "calculé")      # les périodes ne comptent que ceux-là, pondérées par leurs jours
    assert sum(x * j for (_, x), j in zip(CFG["marche"], (90, 91, 92, 92), strict=True)) / 365 == approx(calcules, abs=1)
    solmeria, rte = (sum(x for _, x, origine in CFG["marches"] if origine == o) for o in ("Solmeria", "enchère de RTE"))
    assert f"{calcules} calculés par nous" in depart["source"] and f"{solmeria + rte} repris : {solmeria} chez Solmeria, {rte} à l'enchère" in depart["source"]


def test_des_donnees_preparees_avant_les_marches():
    """Sans un des coûts ajoutés le 02/01/2027, tout serait « NaN » ou zéro : rien ne s'affiche tant que les données n'ont pas été refaites."""
    nouvelles = {"cycles", "marches"}
    vieille = {k: x for k, x in CFG.items() if k not in nouvelles} | {"reglages": [r for r in CFG["reglages"] if r["cle"] not in ("bat_reseau", "bat_inflation", "bat_impot")]}
    assert regles("return [B.reglages(v.vieille), B.reglages({ ...v.cfg, partage: undefined }), B.reglages(null), B.reglages(undefined), B.reglages(v.cfg) === v.cfg];", vieille=vieille, cfg=CFG) == [None, None, None, None, True]


def test_les_cycles_le_rendement_et_l_annee_des_prix_viennent_des_reglages():
    cfg, h = CFG | {"cycles": 1.5, "rendement": 90, "annee_prix": 2025, "charge_solaire": 30, "partage": [[1, 20], [3, 10]]}, scenario(1, depart=100, plancher=100, annee=2027, reseau=20, abonnement=0, inflation=10, hotes=0, agregateur=0, entretien=0, impot=0)
    centrale, voisin = regles("return v.g.map(x => B.flux([x], v.h, v.cfg).recettes[1]);", g=REF[:2], h=h, cfg=cfg)
    rendu = 2 * 1.5 * .365      # deux années de hausse, de 2025 à 2027
    perdu = 20 - 10 * (2.365 - 1) / 2
    assert centrale == approx(1000 * (100 - perdu - 20 * rendu / .9 * .7) * 1.21) and voisin == approx(250 * (100 - 20 * (rendu / .9 - rendu)) * 1.21)


def test_la_premiere_annee_a_la_main(reference):
    """1 000 kW à la centrale et 400 chez deux voisins, en 2028 : chaque poste refait à la main."""
    prix = (72 + 277 * .71 ** 2) * 1.02 ** 2
    rendu = 2 * 1.15 * 365 / 1000                      # MWh par kW : 1,15 charge de 2 h par jour
    charge = rendu / .85
    reseau = 1.02 ** 2 * (14 * (1000 * charge * .4 + 400 * (charge - rendu)) + 7.5 * 1000)      # à la centrale, 40 % de la charge et la puissance souscrite ; chez un voisin, seulement les pertes
    brut, place = prix * 1400, prix * 1000 * (4 - .365 / 3) / 100      # 2 365 kW de solaire pour 1 000 de batterie : entre 4 % à 2 fois et 3 % à 5 fois
    agregateur = (brut - place) * .2
    nettes = brut - place - agregateur - reseau
    avant_impot, achat = nettes * .9 - 20_196 - 918_000 / 15, 918_000
    assert reference["un"] == approx({"brut": brut, "place": place, "agregateur": agregateur, "reseau": reseau, "hotes": nettes * .1, "entretien": 20_196, "achat": achat / 15, "impot": avant_impot / 4, "reste": avant_impot * .75}, abs=.01)
    assert reference["achat"] == approx(achat) and reference["raccordement"] == 0 and reference["prix_moyen"] == approx(918_000 / 2800)


def test_les_frais_de_reseau_suivent_ce_qui_est_tire():
    """Chez un voisin, ce que rend la batterie baisse sa consommation : il ne paie que les pertes, 15 % de la charge. À la centrale, le solaire en donne 60 %."""
    cout = lambda hote: regles("return B.flux(v.g, v.a, v.cfg).recettes[1] - B.flux(v.g, v.b, v.cfg).recettes[1];", g=[hote | {"kw": 100}], a=scenario(1, **SANS), b=scenario(1, **SANS | {"reseau": 10}), cfg=CFG)
    assert cout(REF[1]) == approx(.375 * cout(REF[0])) and cout(REF[0]) == approx(100 * 10 * 2 * 1.15 * .365 / .85 * .4)


def test_la_puissance_souscrite_ne_se_paie_qu_a_la_centrale():
    """Elle est due en entier même quand la batterie s'use. Un voisin la paie déjà."""
    ecart = lambda hote: np.subtract(*(flux(scenario(1, **SANS | {"abonnement": x}), [hote | {"kw": 100}])["recettes"] for x in (0, 15)))
    assert ecart(REF[0])[1:] == approx([1500] * 15) and ecart(REF[1]) == approx([0] * 16)


@pytest.mark.parametrize("solaire, kw, perdu", [(1000, 1000, 7), (500, 1000, 7), (1250, 1000, 6), (1500, 1000, 5), (600, 400, 5), (2000, 1000, 4), (3500, 1000, 3.5), (1e5, 1000, 3)])
def test_le_solaire_passe_d_abord(solaire, kw, perdu):
    """Plus la centrale est grosse face à la batterie, plus la ligne lui laisse de place. Une offre est faite pour ce site : rien à retirer."""
    hote, h = [REF[0] | {"solaire": solaire, "kw": kw}], scenario(1, **{k: x for k, x in SANS.items() if k != "place"})
    libre = flux(h | {"bat_place": 0}, hote)["recettes"][1:]
    assert flux(h, hote)["recettes"][1:] == approx([x * (1 - perdu / 100) for x in libre])
    assert flux(h | {"bat_garanti": 126, "bat_garanti_duree": 15}, hote)["recettes"][1:] == approx([126 * kw] * 15)


def test_le_raccordement_s_ajoute_a_l_achat():
    """Payé une fois et amorti avec le reste, sans entretien ni effet sur le prix des batteries au kWh."""
    sans, avec = (etudier(**AVANT | {"raccordement": x}) for x in (0, 100))
    assert avec["achat"] - sans["achat"] == approx(140_000) == approx(avec["raccordement"]) and sans["raccordement"] == 0
    assert [a["solde"] - b["solde"] for a, b in zip(avec["scenarios"], sans["scenarios"])] == approx([-140_000 / 15] * 3)
    assert (avec["prix"], avec["prix_moyen"], avec["un"]["entretien"]) == (sans["prix"], sans["prix_moyen"], sans["un"]["entretien"]) and avec["prix_max"] < sans["prix_max"]


def test_l_inflation():
    """Le marché, le réseau et l'entretien montent ; une offre garantie ne bouge pas."""
    plat = dict(baisse=0, usure=0, impot=0, inflation=3, entretien=2, hotes=0, annee=2027)
    f = flux(scenario(1, **plat))
    sans_entretien = np.array(f["investisseur"][1:]) + .02 * 918_000 * 1.03 ** np.arange(15)
    assert sans_entretien == approx(f["recettes"][1:]) and f["recettes"][2:] == approx([x * 1.03 for x in f["recettes"][1:-1]])
    offre = flux(scenario(1, **plat | {"garanti": 150, "garanti_duree": 15, "reseau": 0, "abonnement": 0}))["recettes"]
    assert offre[1:] == approx([150 * 1400] * 15)
    assert etudier(**plat)["courbe"][0][1] == 349 and etudier(**plat)["courbe"][1][1] == approx(349 * 1.03)


def test_l_impot_reporte_les_pertes():
    """L'impôt ne se paie qu'une fois les pertes passées rattrapées."""
    h = scenario(1, **SANS | {"impot": 25, "hotes": 0, "entretien": 0, "agregateur": 10, "usure": 0, "garanti": 40, "garanti_duree": 3})
    f = flux(h | {"bat_depart": 100, "bat_plancher": 100, "bat_baisse": 0})
    pertes, gain = 3 * (61_200 - 40 * 1400), 100 * 1400 * .9 - 61_200      # trois ans sous l'amortissement, puis un marché à 100
    assert f["impots"][:4] == [0, 0, 0, 0] and f["impots"][4] == approx((gain - pertes) / 4) and f["impots"][5:] == approx([gain / 4] * 11)
    assert f["investisseur"][4] == approx(100 * 1400 * .9 - f["impots"][4])
    assert sum(flux(scenario(0))["impots"]) < sum(flux(scenario(1))["impots"])


def test_sans_les_couts_ajoutes_rien_ne_change(avant):
    """Frais de réseau, inflation et impôt à zéro, anciens prix : le calcul validé le 01/01/2027, à l'euro près."""
    r = avant
    assert (r["kw"], r["kwh"], r["annee"]) == (1400, 2800, 2028) and r["parts"] == approx([71.4286, 17.8571, 10.7143], abs=1e-4)
    assert r["achat"] == approx(918_000) and r["prix_moyen"] == approx(327.86, abs=.01) and r["prix"] == approx([300, 380, 426.67], abs=.01)
    assert [s["nom"] for s in r["scenarios"]] == list(NOMS)
    assert [s["solde"] for s in r["scenarios"]] == approx([-30_800.2, 4_653.3, 49_983.8], abs=.1)
    assert [s["tri"] for s in r["scenarios"]] == approx([-8.861, 1.301, 11.794], abs=.001)
    assert [s["retour"] for s in r["scenarios"]] == [None, 2040, 2033]
    assert r["scenarios"][1]["hotes"] == approx([6_829.3, 1_707.3, 1_024.4], abs=.1)
    assert r["part"] == [None, None, 21.5] and r["part_deux"] == [7.5, 12.5, 22]
    assert r["necessaire"]["rembourser"] == approx(95.45, abs=.01) and r["necessaire"]["viser"] == approx(144.18, abs=.01)
    assert (r["offre"], r["offre_groupe"], r["prix_max"]) == (144, 130, 251)
    assert [l["cle"] for l in r["leviers"]] == ["seules", "ensemble", "garanti", "deux"]
    assert [l["tri"] for l in r["leviers"]] == approx([1.301, 3.443, 6.488, 8.835], abs=.001)
    assert [round(k) for _, k in r["courbe"]] == [283, 181, 151, 129, 101, 83, 73] and [a for a, _ in r["courbe"]] == [2026, 2028, 2029, 2030, 2032, 2035, 2042]
    assert r["un"] == approx({"brut": 253_935.4, "place": 0, "agregateur": 50_787.1, "reseau": 0, "hotes": 20_314.8, "entretien": 20_196, "achat": 61_200, "impot": 0, "reste": 101_437.5}, abs=.1)
    assert r["fixe"] is None and r["croise"] is False


def test_a_prix_fixe(avant):
    def groupe(*fixes):
        return [x | {"fixe": f} for x, f in zip(REF, (False, *fixes))]
    inconnus = etudier(groupe(None, None), **AVANT)
    assert inconnus["fixe"] == approx([-32_505.7, 2_947.8, 48_278.3], abs=.1)
    assert {**inconnus, "fixe": None} == avant      # inconnu : le prix du marché, et l'autre résultat dessous
    connus = etudier(groupe(True, True), **AVANT)
    assert connus["fixe"] is None and [s["solde"] for s in connus["scenarios"]] == approx(inconnus["fixe"])
    un = etudier(groupe(True, None), **AVANT)
    assert un["fixe"] == approx(inconnus["fixe"]) and avant["scenarios"][1]["solde"] > un["scenarios"][1]["solde"] > un["fixe"][1]
    assert connus["un"]["brut"] == approx(avant["un"]["brut"] - 7 * 400)
    assert connus["courbe"] == avant["courbe"]


def test_le_marche_necessaire_a_prix_fixe(avant):
    """Un prix du marché, à comparer à sa courbe : a et b touchent 7 k€/MW de moins, il faut donc qu'il paie un peu plus. Un contrat inconnu compte au prix du marché."""
    r = etudier([x | {"fixe": not x["centrale"]} for x in REF], **AVANT)["necessaire"]
    for cle, taux in (("viser", .08), ("rembourser", 0)):
        v = (1 + taux) ** -np.arange(1., 16)
        brut = 918_000 * (1 + .022 * v.sum()) / .9 / .8 / ((1 - .022 * np.arange(15)) @ v)      # ce que tout le groupe doit toucher la première année, en euros
        assert r[cle] == approx((brut + 7 * 400) / 1400, abs=1e-6)
    assert r["viser"] == approx(146.2, abs=.05)
    assert etudier([x | {"fixe": None} for x in REF], **AVANT)["necessaire"] == avant["necessaire"]


def test_un_hote_ne_perd_jamais():
    """Retrait au-dessus du marché : sa batterie s'arrête, elle ne coûte rien à l'hôte et n'enlève rien aux autres."""
    bornes, a_prix_fixe = dict(depart=0, plancher=40, fixe=50), REF[1] | {"fixe": True}
    seul, avec = flux(scenario(1, **bornes), [a_prix_fixe]), flux(scenario(1, **bornes), [REF[0], a_prix_fixe])
    assert seul["recettes"] == [0] * 16 and avec["recettes"] == approx(flux(scenario(1, **bornes), [REF[0]])["recettes"])
    for groupe in ([a_prix_fixe], [REF[0], a_prix_fixe], [REF[1] | {"fixe": None}]):
        r = etudier(groupe, **bornes)
        assert all(x >= 0 for s in r["scenarios"] for x in s["hotes"]) and r["un"]["brut"] >= 0 and r["un"]["hotes"] >= 0
    assert flux(scenario(1, fixe=50, **SANS), [REF[0], a_prix_fixe], constant=30)["recettes"][1] == approx(30 * 1000 * .8)      # le même plancher pour un revenu constant


def test_des_frais_de_reseau_plus_hauts_que_le_marche():
    """Chaque batterie décide pour elle : celle de la centrale s'arrête, celles des voisins, qui ne paient que leurs pertes, continuent."""
    mis = dict(depart=30, plancher=30, baisse=0, reseau=60)      # 24 au plus nets de l'agrégateur, pour 31,2 de réseau à la centrale et 8,9 chez un voisin
    assert flux(scenario(1, **mis), [REF[0]])["recettes"] == [0] * 16
    assert flux(scenario(1, **mis))["recettes"] == approx(flux(scenario(1, **mis), REF[1:])["recettes"]) and flux(scenario(1, **mis), REF[1:])["recettes"][1] > 0


def test_une_offre_remplace_le_marche(avant):
    r, recettes = etudier(garanti=126, **AVANT), flux(scenario(1, garanti=126, **AVANT))["recettes"]
    assert recettes[0] == 0 and recettes[1:8] == approx([176_400] * 7) and recettes[8] == approx(78_617.4, abs=.1)
    assert r["un"]["brut"] == approx(176_400) and r["un"]["agregateur"] == 0
    assert r["un"]["reste"] == approx(176_400 * .9 - 20_196 - 61_200)
    assert r["part"] == [None, 4.5, 14.5]
    for k in ("necessaire", "offre", "offre_groupe", "prix_max", "leviers", "part_deux", "courbe"):
        assert r[k] == avant[k], k
    a_prix_fixe = [x | {"fixe": not x["centrale"]} for x in REF]      # l'offre vaut pour tout le groupe
    assert flux(scenario(1, garanti=126, **AVANT), a_prix_fixe)["recettes"][1:8] == approx([176_400] * 7)


def test_la_duree_de_l_offre(reference):
    """Plus longue, l'offre à demander baisse ; le reste ne la regarde pas."""
    r = etudier(garanti_duree=15)
    assert r["offre"] < reference["offre"] and r["offre_groupe"] < reference["offre_groupe"]
    for k in ("necessaire", "leviers", "prix_max", "part_deux"):      # part_deux prend les 7 ans du repère
        assert r[k] == reference[k], k


def test_un_prix_demande_ne_fait_jamais_perdre():
    """Gagner beaucoup au début puis perdre : la valeur actuelle peut suivre, et le total rester en perte. Le prix annoncé doit tenir les deux."""
    def tient(i, vise, **mis):
        s = etudier(**AVANT | mis)["scenarios"][i]
        return s["solde"] >= 0 and s["tri"] is not None and s["tri"] >= vise and s["retour"] is not None

    mis = dict(garanti_duree=1, entretien=6.4)      # une offre d'un an, puis un marché sous l'entretien
    offre = etudier(**AVANT | mis)["offre"]
    assert offre > 890 and tient(0, 8, garanti=offre, **mis) and not tient(0, 8, garanti=offre - 1, **mis)
    mis = dict(annee=2027, depart=600, baisse=50, plancher=40, usure=5, hotes=40, entretien=10, rendement=4)      # un marché très haut qui s'effondre
    prix = etudier(**AVANT | mis)["prix_max"]
    assert prix < 90 and tient(1, 4, prix=prix, **mis) and not tient(1, 4, prix=prix + 1, **mis)
    mis = dict(entretien=60, rendement=15, usure=5)      # un marché constant, mais une batterie qui s'use. Entretien hors des bornes du curseur : dedans, le cas n'existe pas
    n = etudier(**AVANT | mis)["necessaire"]
    assert sum(flux(scenario(1, **AVANT | mis), constant=n["viser"])["investisseur"]) >= 0 and n["viser"] == approx(n["rembourser"])


def test_le_devis_passe_avant_le_bareme(avant):
    r = etudier(prix=300, **AVANT)
    assert r["achat"] == approx(840_000) and r["prix"] == [300] * 3 and etudier(prix=300, groupe=1, **AVANT) == r
    assert r["part"] == [None, None, 28] and r["offre"] == 130 and r["necessaire"]["viser"] == approx(131.93, abs=.01)
    assert r["prix_max"] == avant["prix_max"] and r["leviers"] == avant["leviers"] and r["part_deux"] == avant["part_deux"]
    cher = etudier(prix=500, **AVANT)      # l'achat groupé à demander ne suit pas le devis
    assert cher["offre_groupe"] == avant["offre_groupe"] and cher["offre"] > avant["offre"]


def test_le_prix_du_groupe_entier(reference):
    """Le barème à la taille du groupe, quel que soit l'achat déjà choisi : c'est le prix du levier « achetées ensemble »."""
    assert reference["prix_ensemble"] == etudier(prix=500)["prix_ensemble"] == etudier(groupe=1)["prix_ensemble"] == 300
    assert etudier(REF[1:])["prix_ensemble"] == approx(364, abs=.01)      # 400 kW


def test_un_achat_groupe():
    """1 400 kW ensemble : 300 €/kWh, comme le devis."""
    assert etudier(groupe=1) == etudier(prix=300)


def test_reperdre_a_la_fin_n_est_pas_rembourse():
    mis = AVANT | dict(garanti=190, garanti_duree=7, plancher=10, baisse=90, entretien=6)
    cumul = np.cumsum(flux(scenario(0, **mis))["investisseur"])
    assert cumul[4] < 0 < cumul[5] and cumul[15] == approx(-6_388, abs=1)
    s = etudier(**mis)["scenarios"][0]
    assert s["retour"] is None and s["solde"] == approx(-6_388 / 15, abs=.1)


def test_un_marche_hors_fourchette():
    assert etudier(baisse=[65, 0, 9], plancher=[56, 120, 95])["croise"] is True
    assert etudier(baisse=[65, 65, 9], plancher=[56, 40, 95], **SANS)["croise"] is True      # sous le prudent aussi, à coûts égaux
    assert etudier(baisse=[65, 65, 9], plancher=[56, 40, 95])["croise"] is False      # des coûts plus hauts gardent le prudent en bas : les trois barres restent dans l'ordre


def test_tout_aux_hotes(reference):
    r = etudier(hotes=100)
    assert [s["tri"] for s in r["scenarios"]] == [None] * 3 and [s["retour"] for s in r["scenarios"]] == [None] * 3
    assert r["necessaire"] == {"rembourser": None, "viser": None} and (r["offre"], r["offre_groupe"], r["prix_max"]) == (None, None, None)
    assert r["part"] == reference["part"] and r["part_deux"] == reference["part_deux"]      # la part déjà saisie n'y compte pas


def test_cout():
    assert regles("return v.l.map(kw => B.cout(kw, v.cfg));", l=[100, 150, 250, 500, 1000, 1400], cfg=CFG) == approx([450, 426.67, 380, 353.33, 300, 300], abs=.01)


def test_une_offre_compte_sur_le_marche_prudent_ensuite():
    """144 pendant 7 ans donnent 8 % seulement si le marché paie encore 56 : à 24, comme avant 2021, il en manque."""
    tri = lambda **mis: etudier(garanti=144, **AVANT | mis)["scenarios"][0]["tri"]
    assert tri() >= 8 and tri(plancher=[24, 72, 95]) == approx(5.3, abs=.05)
    groupees = {x: [s["tri"] for s in etudier(garanti=x, groupe=1, **AVANT)["scenarios"]] for x in (126, 130)}      # en normal, 126 et un achat groupé suffisent ; en prudent, il faut 130
    assert groupees[126][0] < 8 <= groupees[126][1] and groupees[130][0] >= 8 and etudier(prix=251, **AVANT)["scenarios"][0]["tri"] == approx(-3.9, abs=.05)
    assert [etudier(**mis)["marche_bas"] for mis in ({}, {"depart": 40}, {"depart": 40, "plancher": 20}, {"plancher": [56, 20, 95]})] == [56, 40, 20, 56]


def test_ce_que_touche_un_hote_baisse_ou_non():
    """Le montant affiché est une moyenne sur 15 ans : on dit « plus au début, moins à la fin » seulement quand c'est vrai, à la centaine près."""
    r = regles("return B.flux(v.g, v.h, v.cfg).recettes;", g=REF, h=scenario(1, **AVANT), cfg=reglages(scenario(1, **AVANT)))
    voisin = [x * .1 * 250 / 1400 for x in r[1:]]
    assert [round(x, -2) for x in (voisin[0], sum(voisin) / 15, voisin[-1])] == [3600, 1700, 1000] and etudier(**AVANT)["declin"] == [True] * 3
    for mis, dit in (({"garanti": 150}, True), ({"garanti": 150, "garanti_duree": 15}, False), ({"garanti": 1, "garanti_duree": 3}, False), ({"depart": 72, "usure": 0}, False), ({"depart": 20, "usure": 0}, False), ({"hotes": 0}, False)):
        assert etudier(**AVANT | mis)["declin"] == [dit] * 3, mis


def test_groupe_vide():
    assert etudier([]) is None


@pytest.mark.parametrize("mis", [
    {"depart": 0, "plancher": 40, "fixe": 50, "hotes": 0}, {"depart": 600, "plancher": 120, "baisse": 0, "usure": 0, "entretien": 0, "prix": 1},
    {"garanti": 250, "garanti_duree": 15}, {"garanti": 1, "garanti_duree": 1, "prix": 2000}, {"baisse": 100, "hotes": 40, "annee": 2029}])
def test_aux_bornes_tout_reste_lisible(mis):
    """Aucun nombre sans valeur, et chaque réponse reste dans ses bornes."""
    for groupe in (REF, [REF[1] | {"fixe": True}], [REF[2] | {"fixe": None}]):
        r = etudier(groupe, **mis)
        assert all(p is None or 0 <= p <= 100 for p in r["part"] + r["part_deux"])
        assert all(x is None or x >= 1 for x in (r["offre"], r["offre_groupe"], r["prix_max"]))


def test_les_reponses_s_arretent_a_leurs_bornes():
    """Un marché très haut : le prix d'achat s'arrête à 2 000, et 1 k€ garanti suffirait."""
    r = etudier(depart=600, plancher=120, baisse=0, usure=0, entretien=0, hotes=0, agregateur=10, **SANS)
    assert (r["prix_max"], r["offre"]) == (2000, 1)


def prix_python(groupe, h, groupe_entier=False, bareme=False):
    """Prix au kWh de chaque batterie. Le devis, sinon le barème : 450 à 100 kW, 380 à 250, 300 à 1 000."""
    if h["bat_prix"] and not bareme:
        return np.full(len(groupe), float(h["bat_prix"]))
    kw = np.array([x["kw"] for x in groupe], dtype=float)
    return np.interp(np.full(len(kw), kw.sum()) if groupe_entier or h["bat_groupe"] else kw, [100, 250, 1000], [450, 380, 300])


def flux_python(groupe, h, constant=None, **prix):
    """Les flux de l'investisseur et les recettes à partager, années 0 à 15, refaits sans regarder batterie.js : une matrice hôtes × années."""
    kw, fixe, centrale = (np.array([x[k] is True if k != "kw" else float(x[k]) for x in groupe]) for k in ("kw", "fixe", "centrale"))
    rang = np.arange(1, 16)
    depuis = h["bat_annee"] + rang - 1 - 2026
    hausse, use = (1 + h["bat_inflation"] / 100) ** depuis, 1 - h["bat_usure"] / 100 * (rang - 1)
    marche = (h["bat_plancher"] + (h["bat_depart"] - h["bat_plancher"]) * (1 - h["bat_baisse"] / 100) ** depuis) * hausse if constant is None else np.full(15, float(constant))
    perdu = np.array([np.interp(x["solaire"] / x["kw"], *np.array(CFG["partage"], dtype=float).T) / 100 if x["centrale"] else 0. for x in groupe])
    touche = (marche - np.outer(fixe * h["bat_fixe"], hausse)).clip(0) * use * (1 - h["bat_agregateur"] / 100) * (1 - perdu)[:, None]
    if constant is None and h["bat_garanti"]:
        touche = np.where(rang <= h["bat_garanti_duree"], float(h["bat_garanti"]), touche)
    rendu = 2 * 1.15 * 365 / 1000
    tire = np.where(centrale, rendu / .85 * .4, rendu * (1 / .85 - 1))
    recettes = kw @ (touche - np.outer(tire * h["bat_reseau"], hausse * use) - np.outer(centrale * h["bat_abonnement"], hausse)).clip(0)      # un hôte ne touche jamais moins que zéro
    batteries = float(2 * kw @ prix_python(groupe, h, **prix))
    achat = batteries + kw.sum() * h["bat_raccordement"]
    avant = recettes * (1 - h["bat_hotes"] / 100) - h["bat_entretien"] / 100 * batteries * (1 + h["bat_inflation"] / 100) ** (rang - 1)
    cumul, impots = 0, []      # le bénéfice imposable s'additionne depuis le départ ou depuis le dernier impôt payé
    for b in avant - achat / 15:
        cumul += b
        impots.append(max(0, cumul) * h["bat_impot"] / 100)
        cumul = min(0, cumul)
    return np.array([-achat, *(avant - impots)]), np.array([0, *recettes])


def gagne(flux_, taux):
    """Le rendement visé, sans finir en perte."""
    return flux_.sum() >= -1e-6 and flux_ @ (1 + taux / 100) ** -np.arange(16.) >= -1e-6


def test_contre_python():
    alea = np.random.default_rng(2028)

    def au_hasard(r):
        return round(float(r["min"] + r["pas"] * alea.integers(0, round((r["max"] - r["min"]) / r["pas"]) + 1)), 6)

    tirages = []
    for i in range(70):
        groupe = [{"cle": f"h{k}", "centrale": k == 0, "solaire": float(alea.integers(100, 5000)) if k == 0 else None, "kw": int(10 * alea.integers(10, 101)), "fixe": [False, True, None][0 if k == 0 else alea.integers(3)], "boucle": True} for k in range(alea.integers(1, 6))]
        tires = {r["cle"]: [au_hasard(r)] * 3 if not r.get("normal_seul") else [au_hasard(r) for _ in range(3)] for r in CFG["reglages"]}
        if i % 2:
            tires["bat_garanti"] = [0] * 3
        if i % 3:
            tires["bat_prix"] = [0] * 3
        if i % 5 == 0:      # une offre courte, puis un marché sous l'entretien : gagner au début, perdre ensuite
            tires |= {"bat_garanti_duree": [2 + i // 5 % 3] * 3, "bat_entretien": [float(alea.integers(6, 11))] * 3, "bat_depart": [283] * 3, "bat_baisse": [65, 28, 15], "bat_plancher": [56, 72, 95]}
        tirages.append((groupe, tires))
    r = regles("return v.t.map(([g, h]) => ({ flux: [0, 1, 2].map(j => B.flux(g, Object.fromEntries(Object.entries(h).map(([k, x]) => [k, x[j]])), v.cfg)), etude: B.etudier(g, h, v.cfg) }));", t=tirages, cfg=CFG)
    trouves = {k: 0 for k in ("part", "offre", "offre_groupe", "prix_max", "viser", "total")}

    def juste(x, bas, haut, pas, convient):
        """x est la dernière valeur qui convient : elle convient, et un pas plus loin ne convient plus. Rien : même la plus facile ne convient pas."""
        if x is None:
            assert not convient(bas)
            return False
        assert convient(x) and (x == haut or not convient(x + pas))
        return True

    for (groupe, tires), x in zip(tirages, r):
        cas = [{k: v[j] for k, v in tires.items()} for j in range(3)]
        for h, f in zip(cas, x["flux"]):
            investisseur, recettes = flux_python(groupe, h)
            assert f["achat"] == approx(-investisseur[0], abs=1e-6) and f["recettes"] == approx(list(recettes), abs=1e-6) and f["investisseur"] == approx(list(investisseur), abs=1e-6)
        # Les calculs à l'envers : chaque réponse est essayée dans les flux refaits ici, puis la valeur d'à côté.
        e, prudent, h = x["etude"], cas[0], cas[1]
        vise, sans = h["bat_rendement"], {**h, "bat_garanti": 0}
        trouves["part"] += any([juste(p, 0, 100, .5, lambda y, c=c: gagne(flux_python(groupe, {**c, "bat_hotes": y})[0], vise)) for p, c in zip(e["part"], cas)])
        for cle, prix in (("offre", {}), ("offre_groupe", {"groupe_entier": True, "bareme": True})):
            trouves[cle] += juste(e[cle], 1000, 1, -1, lambda y, prix=prix: gagne(flux_python(groupe, {**prudent, "bat_garanti": y}, **prix)[0], vise))
        trouves["prix_max"] += juste(e["prix_max"], 1, 2000, 1, lambda y: gagne(flux_python(groupe, {**sans, "bat_prix": y})[0], vise))
        for cle, taux in (("viser", vise), ("rembourser", 0)):
            trouves["viser"] += juste(e["necessaire"][cle], 2000, 0, -1e-3, lambda y, taux=taux: gagne(flux_python(groupe, h, constant=y)[0], taux))
        if e["offre"] is not None:      # là où la valeur actuelle seule se tromperait
            f = flux_python(groupe, {**prudent, "bat_garanti": e["offre"] - 1})[0]
            trouves["total"] += e["offre"] > 1 and f @ (1 + vise / 100) ** -np.arange(16.) >= 0 > f.sum()
    assert min(trouves.values()) >= 3, trouves      # des tirages qui ne trouvent rien ne prouveraient rien


# L'énergie

def test_stocker_contre_python(brut):
    alea, cas = np.random.default_rng(15), []
    for _ in range(20):
        voisins = [voisin(k, float(alea.uniform(5_000, 400_000)), ("PLAT", "NUIT", "VARIE")[alea.integers(3)]) for k in "abc"]
        chez = [None, "a", "b", "c"][:alea.integers(2, 5)]
        alea.shuffle(chez)
        cas.append({"c": {"production": 0, "kwh_an": float(alea.uniform(200_000, 2_000_000))}, "l": voisins, "b": [batterie(float(10 * alea.integers(10, 101)), x) for x in chez], "r": int(alea.integers(70, 96))})
    # La première suffit à tout : les autres ne rendent rien.
    cas += [{"c": {"production": 0, "kwh_an": 2_000_000}, "l": [voisin("a", 100_000)], "b": l, "r": 85} for l in ([batterie(1000), batterie(500)], [batterie(500), batterie(1000)])]
    rendus = js("return v.cas.map(x => ({ talon: x.l.map(n => M.talon(n)), ...M.stocker(x.c, x.l, x.b, x.r) }));", brut, cas=cas)
    soleil = MIDI / MIDI.sum()
    formes = {k: f.reshape(-1)[CAL.idx] for k, f in FORMES.items()}
    formes = {k: f / f.sum() for k, f in formes.items()}
    for x, r in zip(cas, rendus):
        conso = {n["cle"]: formes[n["forme"]] * n["kwh_an"] for n in x["l"]}
        assert r["talon"] == approx([4 * np.sort(conso[n["cle"]])[3504] for n in x["l"]], rel=1e-6)
        ecart = soleil * x["c"]["kwh_an"] - sum(conso.values())
        perte, puissance = (x["r"] / 100) ** .5, [b["kw"] / 4 for b in x["b"]]
        siennes = [conso[b["voisin"]].tolist() if "voisin" in b else None for b in x["b"]]
        plein, charge, rendu = [0.] * len(puissance), [0.] * len(puissance), [0.] * len(puissance)
        for t, d in enumerate(ecart.tolist()):
            if d > 0:
                for j, b in enumerate(x["b"]):      # le surplus se divise selon la puissance, sans dépasser ce qui tient encore
                    entre = min(d * puissance[j] / sum(puissance), puissance[j], (b["kwh"] - plein[j]) / perte)
                    plein[j] += entre * perte
                    charge[j] += entre
            else:
                for j in range(len(puissance)):      # dans l'ordre reçu, chacune prend ce que les précédentes ont laissé
                    sort = min(puissance[j], plein[j] * perte, -d, *([siennes[j][t]] if siennes[j] else []))
                    plein[j] -= sort / perte
                    rendu[j] += sort
                    d += sort
        assert r["surplus_kwh"] == approx(ecart[ecart > 0].sum(), rel=1e-6)
        assert r["charge"] == approx(charge, rel=1e-6, abs=1e-6) and r["rendu"] == approx(rendu, rel=1e-6, abs=1e-6)
    for r in rendus[-2:]:
        assert r["rendu"][0] > 1_000 and r["rendu"][1] == 0


def energie(brut, groupe, gardes, hors=(), plancher=(55, 60, 65), entretien=2.2, kwh_an=146_000, **mis):
    """Le calcul affiché : ce que vend la centrale, qui est gardé, qui ne l'est pas."""
    e = {"centrale": LIBRE | {"production": 0, "kwh_an": kwh_an, "plancher": {"prix": [99, 99, 99]}}, "rangs": gardes, "gardes": gardes, "hors": list(hors), "plancher": plancher and list(plancher)}
    x = js(f"{REGLES} {MALADES} const r = B.energie({{ moteur: M, e: v.e, groupe: v.g, etude: B.etudier(v.g, v.h, v.cfg), cfg: v.cfg, entretien: v.n }}); return {{ r, malades: malades(r) }};",
           brut, e=e, g=groupe, h=hypotheses(**mis), cfg=CFG, n=entretien)
    assert x["malades"] == [] and x["r"].pop("annee") == CAL.annee
    return x["r"]


def chez(cle, kw=100, boucle=True):
    return {"cle": cle, "centrale": False, "solaire": None, "kw": kw, "fixe": False, "boucle": boucle}


A_LA_CENTRALE = {"cle": "c1", "centrale": True, "solaire": 300, "kw": 100, "fixe": False, "boucle": True}
GARDE = voisin("v", 350_400) | {"etat": "recruter", "haut": [80, 90, 100]}
ECARTE = voisin("w", 876_000) | {"etat": "prix", "haut": [50, 60, 70]}


def test_l_energie_face_au_cout(brut):
    r = energie(brut, [A_LA_CENTRALE], [GARDE], [ECARTE])
    assert r["gardes"] == approx({"nombre": 1, "batteries": 1, "deja_mwh": 14.6, "surplus_mwh": 131.4, "plus_mwh": 31.025, "prix": 90, "vente": 60, "gain": 602.25, "cout_an": 7_980}, rel=1e-4)
    assert r["tous"] == approx({"nombre": 2, "deja_mwh": 51.1, "surplus_mwh": 94.9, "plus_mwh": 31.025}, rel=1e-4)


def test_chez_un_voisin_c_est_la_charge_qui_se_partage(brut):
    g = energie(brut, [chez("v")], [GARDE])["gardes"]
    assert (g["plus_mwh"], g["gain"]) == (approx(36.5, rel=1e-4), approx(602.25, rel=1e-4))      # il paie ce qui est rendu, le producteur renonce à ce qui est chargé


def test_l_energie_de_deux_producteurs(brut):
    """Une boucle réunie par boucle.js : 400 kWh à midi chez l'un, 200 le matin chez l'autre, et v qui consomme 10 kWh par quart d'heure.
    Par jour, 80 partagés et 520 en trop. Chaque batterie de 100 kW charge 100 à midi et 80 le matin ; les 306 rendus tiennent dans la consommation."""
    producteurs = [LIBRE | {"id": i, "nom": i, "production": n, "kwh_an": kwh} for n, (i, kwh) in enumerate((("c1", 146_000), ("c2", 73_000)))]
    r = js(f"{REGLES} {MALADES} const c = require({json.dumps(str(config.RACINE / 'app' / 'boucle.js'))}).assembler(M, v.p[0], {{ producteurs: v.p, voisins: [] }});"
           "const r = B.energie({ moteur: M, e: { centrale: c, rangs: v.l, gardes: v.l, hors: [], plancher: [55, 60, 65] }, groupe: v.g, etude: B.etudier(v.g, v.h, v.cfg), cfg: v.cfg, entretien: 2.2 }); return { r, malades: malades(r) };",
           brut, p=producteurs, l=[GARDE], g=[A_LA_CENTRALE, A_LA_CENTRALE | {"cle": "c2"}], h=hypotheses(), cfg=CFG)
    energies = {"nombre": 1, "deja_mwh": .080 * 365, "surplus_mwh": .520 * 365, "plus_mwh": .306 * 365}
    assert r["malades"] == [] and r["r"]["tous"] == approx(energies, rel=1e-4)
    assert r["r"]["gardes"] == approx(energies | {"batteries": 2, "prix": 90, "vente": 60, "gain": (.306 * 90 - .360 * 60) * 365, "cout_an": 15_960}, rel=1e-4)


def test_le_prix_moyen_des_voisins_gardes(brut):
    g = energie(brut, [A_LA_CENTRALE], [GARDE, ECARTE | {"etat": "recruter"}])["gardes"]
    assert g["nombre"] == 2 and g["prix"] == approx((350.4 * 90 + 876 * 60) / 1226.4, rel=1e-4)


def test_le_rendement_vient_des_reglages(brut):
    e = {"centrale": {"production": 0, "kwh_an": 146_000}, "rangs": [GARDE], "gardes": [GARDE], "hors": [], "plancher": [55, 60, 65]}
    r = js(f"{REGLES} const cfg = {{ ...v.cfg, rendement: 50 }}; return B.energie({{ moteur: M, e: v.e, groupe: v.g, etude: B.etudier(v.g, v.h, cfg), cfg, entretien: 2.2 }});", brut, e=e, g=[A_LA_CENTRALE], h=hypotheses(), cfg=CFG)
    assert r["gardes"]["plus_mwh"] == approx(36.5 * .5, rel=1e-4)


def test_l_energie_sans_personne(brut):
    r = energie(brut, [A_LA_CENTRALE], [], [ECARTE, voisin("z", 500_000) | {"etat": "refus"}, voisin("y", 350_400) | {"etat": "optimum", "haut": [80, 90, 100]}])
    assert r["gardes"] is None and r["tous"] == approx({"nombre": 2, "deja_mwh": 51.1, "surplus_mwh": 94.9, "plus_mwh": 31.025}, rel=1e-4)
    r = energie(brut, [chez("w", boucle=False)], [GARDE], [ECARTE])
    assert r["gardes"] is None and r["tous"]["plus_mwh"] == approx(36.5, rel=1e-4)
    # La plus grosse est chez w, hors de la boucle, et passe la première : ni son énergie ni son achat ne comptent avec les gardés.
    avec, sans = energie(brut, [chez("w", 250, boucle=False), A_LA_CENTRALE], [GARDE], [ECARTE]), energie(brut, [A_LA_CENTRALE], [GARDE], [ECARTE])
    assert avec["gardes"] == sans["gardes"] and avec["tous"]["plus_mwh"] > sans["tous"]["plus_mwh"]
    g = energie(brut, [A_LA_CENTRALE], [GARDE], plancher=None)["gardes"]
    assert (g["vente"], g["gain"]) == (None, None) and g["prix"] == approx(90) and g["cout_an"] == approx(7_980)
    assert energie(brut, [A_LA_CENTRALE], []) == {"gardes": None, "tous": None}


def test_rien_de_partage_aucun_prix_invente(brut):
    """Sans production, personne ne reçoit rien : pas de moyenne, donc pas de gain."""
    g = energie(brut, [A_LA_CENTRALE], [GARDE], kwh_an=0)["gardes"]
    assert (g["deja_mwh"], g["surplus_mwh"], g["plus_mwh"], g["prix"], g["gain"]) == (0, 0, 0, None, None)
