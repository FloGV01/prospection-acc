"""Le business plan d'une opération : ce qu'elle ajoute, année par année. Fond et sources : docs/bp-2026-12.md. Chiffres inventés."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
LISTE = config.charger()["bp"]["reglages"]
ZERO = {r["cle"]: 0 for r in LISTE} | {"duree_ferme": 4, "soleil": 100, "marche_2027": 300, "marche_2028": 300, "marche_2029": 300, "marche_2030": 300}


def js(corps, **v):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            # chacun reçoit sa part, sauf si le soleil manque : `soleil` MWh à partager au prorata
            "const d = v.d && { ...v.d, partage: cles => { const l = v.d.voisins.filter(x => cles.includes(x.cle)), s = l.reduce((t, x) => t + x.kwh, 0), k = Math.min(1, (v.d.soleil || 1e12) / s); return Object.fromEntries(l.map(x => [x.cle, x.kwh * k])); } };"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle="a", kwh=50_000, prix=95, paye=130, **plus):
    return {"cle": cle, "nom": cle, "kwh": kwh, "prix": prix, "paye": paye, "accise": 0, "gestion": 0, "fin": "2050-01-01"} | plus


def dossier(voisins=None, **plus):
    return {"debut": 2027, "vente": 80, "fin": "2050-01-01", "garde": False, "frais_an": 2220, "voisins": voisins or [voisin(f"v{i}") for i in range(12)]} | plus


def simuler(d, **h):
    return js("return B.simuler(d, v.h);", d=d, h=ZERO | h)


# Le calcul

def test_l_exemple_de_la_recherche():
    r = simuler(dossier(), montage=8000, actualisation=5.5)
    assert r["annees"][0]["gain"] == pytest.approx(6780) and len(r["annees"]) == 10
    assert r["van"]["ferme"] == pytest.approx(15_765, abs=1) and r["van"]["dix"] == pytest.approx(43_105, abs=1)
    assert r["retour_ans"] == pytest.approx(8000 / 6780, abs=.01) and r["cumul"] == pytest.approx(59_800)


def test_ce_que_paient_les_voisins_est_ce_que_touche_le_producteur():
    r = simuler(dossier(), acc_pct=2, departs=7, impayes=1.5, degradation=.5)
    for a in r["annees"]:
        assert sum(v["verse"] for v in a["voisins"].values()) == pytest.approx(a["ventes"])
        assert a["gain"] == pytest.approx(a["ventes"] - a["perdu"] - a["impayes"] - a["frais"])


def test_les_evolutions_partent_de_la_deuxieme_annee():
    r = simuler(dossier(), departs=10, acc_pct=2, vente_pct=1, frais_pct=3)
    a, b = r["annees"][:2]
    assert a["partage_kwh"] == 600_000 and b["partage_kwh"] == pytest.approx(540_000)
    assert b["ventes"] == pytest.approx(540 * 95 * 1.02) and b["perdu"] == pytest.approx(540 * 80 * 1.01) and b["frais"] == pytest.approx(2220 * 1.03)


def test_le_contrat_du_producteur_finit():
    r = simuler(dossier(fin="2031-01-01"), marche_2030=80, capture_2030=50)
    assert [round(a["perdu"] / 600) for a in r["annees"][:6]] == [80, 80, 80, 80, 40, 40]
    moitie = simuler(dossier(fin="2027-07-02"), marche_2027=80, capture_2027=50)["annees"][0]      # à la moitié de l'année
    assert moitie["perdu"] / 600 == pytest.approx(60, abs=.2)


def test_le_complement_garde_ne_perd_que_le_marche():
    """Le prix capté suit le marché de l'année : quand le marché est haut, le producteur renonce à plus."""
    a = simuler(dossier(garde=True), marche_2027=110, marche_2028=80, capture_2027=60)["annees"]
    assert a[0]["perdu"] == pytest.approx(600 * 66) and a[1]["perdu"] == pytest.approx(600 * 48)


def test_aux_heures_de_soleil_le_voisin_ne_paierait_pas_le_prix_moyen():
    e = lambda soleil: simuler(dossier([voisin(fin="2027-01-01")], frais_an=0), marche_2027=140, marge=10, soleil=soleil)["annees"][0]["voisins"]["a"]["paye"]
    assert e(100) == pytest.approx(150) and e(80) == pytest.approx(140 * .8 + 10)


def test_demarrer_en_juillet():
    """Chaque année du plan va de juillet à juin : le marché et les fins de contrat suivent."""
    r = simuler(dossier([voisin(fin="2028-01-01")], debut="2027-07", frais_an=0), marche_2027=200, marche_2028=100, marche_2029=100, marche_2030=100, marge=10)
    assert [a["annee"] for a in r["annees"][:2]] == [2027, 2028]
    assert r["annees"][0]["voisins"]["a"]["paye"] == pytest.approx(.5 * 130 + .5 * (150 + 10), abs=.5)
    assert simuler(dossier(debut="2027-01")) == simuler(dossier())

def test_le_contrat_du_voisin_finit():
    """Après son contrat, il paierait le marché de l'année plus la marge du fournisseur."""
    r = simuler(dossier([voisin(fin="2029-01-01", gestion=66)], frais_an=0), marche_2029=120, marche_2030=100, marge=10)
    e = [a["voisins"]["a"]["economie"] for a in r["annees"]]
    assert e[0] == pytest.approx(50 * 35 - 66) and e[2] == pytest.approx(50 * 35 - 66) and e[3] == pytest.approx(50 * 15 - 66)


def test_un_voisin_qui_perdrait_s_en_va_et_le_soleil_va_aux_autres():
    d = dossier([voisin("a", 60_000, fin="2028-01-01"), voisin("b", 60_000)], soleil=80_000)
    r = simuler(d, marche_2028=50, marge=10)
    assert r["annees"][0]["partage_kwh"] == 80_000 and r["annees"][1]["partage_kwh"] == 60_000 and r["partis"] == [{"cle": "a", "annee": 2028}]
    assert "a" not in r["annees"][5]["voisins"]


def test_le_plus_gros_part_l_annee_2():
    d = dossier([voisin("a", 60_000), voisin("b", 40_000)], soleil=80_000)
    r = js("return B.simuler(d, v.h, { part: 'a' });", d=d, h=ZERO)
    assert [round(a["partage_kwh"]) for a in r["annees"][:2]] == [80_000, 40_000]


def test_la_taxe_et_le_reseau_changent_le_voisin_pas_le_producteur():
    d = dossier([voisin(accise=26)], frais_an=0)
    avec, sans, poste = simuler(d), js("return B.simuler(d, v.h, { taxe: false });", d=d, h=ZERO), simuler(d, turpe_poste=10)
    e = lambda r: r["annees"][0]["voisins"]["a"]["economie"]
    assert e(avec) - e(sans) == pytest.approx(50 * 26) and e(poste) - e(avec) == pytest.approx(500)
    assert avec["annees"][0]["gain"] == sans["annees"][0]["gain"] == poste["annees"][0]["gain"]


def test_le_turpe_monte_et_marche_en_2029():
    r = simuler(dossier([voisin(gestion=100)]), turpe_pct=2, turpe_marche=10)
    e = [a["voisins"]["a"]["economie"] for a in r["annees"][:3]]
    assert [round(50 * 35 - x, 2) for x in e] == [100, 102, round(100 * 1.02 ** 2 * 1.1, 2)]


def test_la_centrale_paie_aussi_sa_gestion_reseau():
    a = simuler(dossier(), gestion_centrale=132, turpe_pct=2)["annees"]
    assert a[0]["frais"] == pytest.approx(2220 + 132) and a[1]["frais"] == pytest.approx(2220 + 132 * 1.02)


def test_l_impot_ne_touche_que_les_gains():
    assert simuler(dossier(), impot=25)["annees"][0]["gain"] == pytest.approx(6780 * .75)
    assert simuler(dossier(frais_an=20_000), impot=25)["annees"][0]["gain"] == pytest.approx(-11_000)


def test_jamais_rembourse():
    r = simuler(dossier(), montage=1e6)
    assert r["retour_ans"] is None


def test_sans_voisin_plus_de_frais():
    r = simuler(dossier([voisin(fin="2028-01-01")]), marche_2028=50)
    assert r["annees"][0]["frais"] == 2220 and r["annees"][1]["frais"] == 0 and r["annees"][1]["gain"] == 0


def test_revoir_le_prix_garde_le_voisin_si_le_producteur_y_gagne_encore():
    d = dossier([voisin(fin="2028-01-01", gestion=50)], vente=60, frais_an=0)
    essai = lambda marche: js("return B.simuler(d, v.h, { revoir: true });", d=d, h=ZERO | {"marche_2028": marche, "marche_2029": marche, "marche_2030": marche})
    r = essai(90)
    assert r["partis"] == [] and r["annees"][1]["voisins"]["a"]["prix"] == pytest.approx(90 * .9 - 1) and r["annees"][1]["gain"] == pytest.approx(50 * 20)
    assert essai(65)["partis"] == [{"cle": "a", "annee": 2028}]      # à 57,5 €/MWh, le producteur gagnerait moins qu'avec son contrat


# La fourchette et ce qui change tout

def etudier(d, corrections=None):
    return js("return B.etudier(d, B.lire(v.l, v.c || {}, 'x'), v.l);", d=d, l=LISTE, c=corrections)


def test_la_fourchette_encadre_le_central():
    r = etudier(dossier())
    for a in r["annees"]:
        assert a["cumul"][0] <= a["cumul"][1] <= a["cumul"][2]
    assert r["gain_an"][1] == pytest.approx(r["cumul"][1] / 10)      # montage compris : la phrase et la courbe disent la même chose
    assert r["gain_an"][0] < r["gain_an"][1] < r["gain_an"][2]


def test_ce_qui_change_tout_est_trie():
    b = etudier(dossier())["bascules"]
    assert [abs(x["haut"] - x["bas"]) for x in b] == sorted((abs(x["haut"] - x["bas"]) for x in b), reverse=True)
    m = next(x for x in b if x["cle"] == "montage")
    assert m["bas"] < 0 < m["haut"]          # le mauvais côté coûte, le bon rapporte
    assert "actualisation" not in {x["cle"] for x in b}


def test_une_valeur_de_florent_n_est_plus_incertaine():
    r = etudier(dossier(), {"x": {"montage": 2000}})
    assert "montage" not in {x["cle"] for x in r["bascules"]}


def test_le_nombre_minimal_de_voisins():
    assert etudier(dossier(frais_an=2000), {"tous": {r["cle"]: ZERO[r["cle"]] for r in LISTE}})["minimum"] == 3      # 750 € chacun
    assert etudier(dossier(frais_an=90_000))["minimum"] is None


def test_plancher_prix_plafond():
    r = etudier(dossier(), {"tous": {r["cle"]: ZERO[r["cle"]] for r in LISTE} | {"montage": 8000}})
    assert r["plancher"] == pytest.approx(80 + (2220 + 2000) / 600) and r["prix"] == pytest.approx(95) and r["plafond"] == pytest.approx(130)


def test_les_scenarios():
    s = {x["cle"]: x for x in etudier(dossier([voisin(accise=26, kwh=300_000), voisin("b")]))["scenarios"]}
    assert set(s) == {"plus_gros", "marche_bas", "taxe"} and s["plus_gros"]["cumul"] < s["plus_gros"]["base"]
    assert s["taxe"]["voisin"] == pytest.approx(-26 * 300 / 2)      # la centrale ne perd rien, le voisin si
    assert "taxe" not in {x["cle"] for x in etudier(dossier())["scenarios"]}


# Les réglages

def test_chaque_reglage_a_sa_source():
    assert len({r["cle"] for r in LISTE}) == len(LISTE)
    for r in LISTE:
        assert r["bas"] <= r["central"] <= r["haut"] and r["source"] and r["preuve"] in ("texte", "vendeur", "supposé") and r["mauvais"] in ("bas", "haut", ""), r["cle"]


def test_la_centrale_puis_le_commun_puis_la_source():
    lire = lambda c: js("return B.lire(v.l, v.c, 'x').montage;", l=LISTE, c=c)
    source = next([r["bas"], r["central"], r["haut"]] for r in LISTE if r["cle"] == "montage")
    assert lire({}) == source and lire({"tous": {"montage": 3000}}) == [3000] * 3 and lire({"tous": {"montage": 3000}, "x": {"montage": 0}}) == [0] * 3
    assert lire({"x": {"montage": -5}}) == source and lire({"x": {"montage": "3000"}}) == source


# Il manque

COMPLET = {"courbe": True, "vente": 80, "fin": "2032-01-01", "ecrit": "2026-12-20", "libre": False, "complement": False, "frais_an": 2000}
V = {"nom": "Martin", "facture": True, "courbe": True, "fin": "2028-01-01", "minimum": False}


def manque(c=None, l=None):
    return js("return B.manque(v.c, v.l);", c=COMPLET | (c or {}), l=[V] if l is None else l)


def test_dossier_complet():
    assert manque() == [] and manque({"libre": True, "fin": None}) == [] and manque({"complement": True, "dit": 0}) == []


@pytest.mark.parametrize("champ", ["courbe", "vente", "fin", "ecrit", "frais_an"])
def test_une_valeur_de_la_centrale_manque(champ):
    assert [m["cle"] for m in manque({champ: None})] == [champ]


@pytest.mark.parametrize("champ", ["facture", "courbe", "fin", "minimum"])
def test_une_valeur_du_voisin_manque(champ):
    r = manque(l=[V, {k: x for k, x in V.items() if k != champ} | {"nom": "Durand"}])
    assert [(m["qui"], m["cle"]) for m in r] == [("Durand", champ)]


def test_complement_et_voisins():
    assert [m["cle"] for m in manque({"complement": True})] == ["dit"]
    assert [m["cle"] for m in manque(l=[])] == ["accord"]


def test_l_exemple_montre_un_gain():
    r = js("const x = B.exemple(); return { n: x.voisins.length, r: B.simuler(x, v.h).annees[0].gain };", h=ZERO)
    assert r["n"] == 12 and r["r"] > 0


# Le dossier tiré de la fiche

def fiche(corps, **v):
    """Une centrale de 250 kW au tarif S21, avec deux voisins d'accord et un moteur réduit : le partage est au prorata, 60 MWh au plus."""
    code = ("const partager = (M, c, l) => { const s = l.reduce((t, x) => t + x.kwh_an, 0), k = Math.min(1, 60000 / s); return { par: Object.fromEntries(l.map(x => [x.cle, x.kwh_an * k])) }; };"
            "const C = { id: 'c1', kw: 250, contrat: 'S21 probable', plancher: { complement: false }, courbe: {}, ...v.c };"
            "const E = { prix_donnes: { vente: 80, frais_an: 500, ...v.p }, rangs: v.r };")
    return js(code + corps, **v)


def rang(cle, **plus):
    return {"cle": cle, "nom": cle.upper(), "mention_nom": "confirmée", "etat": "accord", "kwh_an": 50_000, "prix": 95, "haut": [130, 140, 150], "accise": 20, "gestion": 66,
            "facture": {}, "courbe": {}, "signe": {"fin": "2028-06-30", "minimum": False}} | plus


SU = {"c1": {"fin": "2035-01-01", "ecrit": "2026-12-20"}}


def test_le_dossier_ne_prend_que_les_voisins_d_accord():
    r = fiche("const r = B.dossier(null, C, E, v.s, 2027, partager); return { m: r.manque, v: r.dossier.voisins, p: r.dossier.partage(['a', 'b']), seul: r.dossier.partage(['a']), d: [r.dossier.vente, r.dossier.fin, r.dossier.frais_an, r.dossier.garde] };",
              r=[rang("a"), rang("b"), rang("z", etat="recruter")], s=SU)
    assert r["m"] == [] and [v["cle"] for v in r["v"]] == ["a", "b"] and r["d"] == [80, "2035-01-01", 500, False]
    assert r["v"][0]["paye"] == 120 and r["v"][0]["accise"] == 20 and r["v"][0]["fin"] == "2028-06-30"
    assert r["p"] == {"a": 30_000, "b": 30_000} and r["seul"] == {"a": 50_000}


def test_une_valeur_manque_pas_de_dossier():
    r = fiche("return B.dossier(null, C, E, v.s, 2027, partager);", r=[rang("a", facture=None)], s={"c1": {"fin": "2035-01-01"}})
    assert r["dossier"] is None and {m["cle"] for m in r["manque"]} == {"ecrit", "facture"} and next(m for m in r["manque"] if m["cle"] == "facture")["voisin"] == "a"


def test_le_complement_garde_ne_demande_pas_le_prix_de_vente():
    r = fiche("return B.dossier(null, C, E, v.s, 2027, partager);", c={"kw": 800, "plancher": {"complement": True}}, p={"vente": None, "complement": 1}, r=[rang("a")], s=SU)
    assert r["manque"] == [] and r["dossier"]["garde"] is True


def test_une_date_abimee_est_ignoree():
    r = fiche("return B.dossier(null, C, E, v.s, 2027, partager).manque.map(m => m.cle);", r=[rang("a")], s={"c1": {"fin": "<b>", "ecrit": 3}})
    assert r == ["fin", "ecrit"]


@pytest.mark.parametrize("su, debut", [({}, "2027-06"), ({"debut": "2027-10-01"}, "2027-10"), ({"debut": "2020-01-01"}, "2020-01"), ({"debut": "<b>"}, "2027-06")])
def test_la_date_de_demarrage(su, debut):
    r = fiche("return B.dossier(null, C, E, v.s, B.demarrage('2026-12-26'), partager).dossier.debut;", r=[rang("a")], s={"c1": SU["c1"] | su})
    assert r == debut


# Tout ce qui entre dans le calcul, et ce qui paraît faux

def test_les_entrees_se_lisent_d_un_coup():
    r = js("return B.etudier(d, B.lire(v.l, {}, 'x'), v.l).voisins;", d=dossier([voisin(gestion=66, accise=5)], debut="2027-07"), l=LISTE)[0]
    assert r["recu_kwh"] == 50_000 and r["prix"] == 95 and r["paye"] == 135 and r["gestion"] == 66 and r["fin"] == "2050-01-01"


def verifier(d, jour="2026-12-26"):
    return js("return B.verifier(d, v.j);", d=d, j=jour)


def test_rien_a_verifier():
    assert verifier(dossier([voisin(facture_le="2026-11-30", courbe_fin="2026-10-31", minimum=False, raccord="moyen")], production_kwh=1)) == []


@pytest.mark.parametrize("plus, mot", [
    ({"paye": 260}, "260 €/MWh"), ({"paye": 30}, "30 €/MWh"), ({"fin": "2027-01-15"}, "avant le démarrage"), ({"minimum": True}, "volume minimum"),
    ({"facture_le": "2025-01-10"}, "facture"), ({"facture_le": None}, "facture"), ({"courbe_fin": "2024-12-31"}, "courbe"), ({"raccord": None}, "puissance"), ({"prix": 131}, "plus cher")])
def test_une_valeur_de_voisin_douteuse(plus, mot):
    l = verifier(dossier([voisin(facture_le="2026-11-30", courbe_fin="2026-10-31", minimum=False, raccord="moyen") | plus], debut="2027-06"))
    assert len(l) == 1 and mot in l[0]["texte"] and l[0]["voisin"] == "a"


@pytest.mark.parametrize("plus, mot", [({"vente": 800}, "800 €/MWh"), ({"vente": 8}, "8 €/MWh"), ({"fin": "2027-03-01"}, "avant le démarrage"), ({"frais_an": 100}, "100 €"), ({"debut": "2026-05"}, "passée")])
def test_une_valeur_de_centrale_douteuse(plus, mot):
    l = verifier(dossier([voisin(facture_le="2026-11-30", courbe_fin="2026-10-31", minimum=False, raccord="moyen")], **{"debut": "2027-06"} | plus))
    assert len(l) == 1 and mot in l[0]["texte"] and "voisin" not in l[0]


def test_les_puissances_inconnues_tiennent_en_une_ligne():
    v = lambda c: voisin(c, facture_le="2026-11-30", courbe_fin="2026-10-31", minimum=False)
    l = verifier(dossier([v("a"), v("b")], debut="2027-06"))
    assert len(l) == 1 and "2 voisins" in l[0]["texte"] and "voisin" not in l[0]


# ---------- « Et si » : deux curseurs, sans rien changer à l'étude ----------
def essayer(d, essai, **h):
    return js("const hyp = B.lire(v.l, {}, 'x'); return [B.etudier(d, hyp, v.l), B.essayer(d, hyp, v.e), JSON.stringify(d.voisins.map(x => x.prix))];", d=d, l=LISTE, e=essai)


def test_curseurs_a_zero_on_retrouve_l_etude():
    etude, r, _ = essayer(dossier(), {"prix": 0, "marche": 0})
    assert r["gain_an"] == pytest.approx(etude["gain_an"][1]) and r["economie_an"] == pytest.approx(etude["economie_an"]) and r["restent"] == 12 - len(etude["partis"])


def test_vendre_plus_cher_profite_a_la_centrale_et_coute_aux_voisins():
    d = dossier([voisin(f"v{i}", paye=160) for i in range(4)])
    _, zero, _ = essayer(d, {"prix": 0, "marche": 0}); _, plus, prix = essayer(d, {"prix": 5, "marche": 0})
    assert plus["annees"][0]["ventes"] > zero["annees"][0]["ventes"] and plus["economie_an"] < zero["economie_an"]
    assert json.loads(prix) == [95] * 4      # l'étude garde ses prix


def test_un_marche_plus_haut_garde_les_voisins_apres_leur_contrat():
    d = dossier([voisin(f"v{i}", fin="2028-01-01") for i in range(4)])
    _, bas, _ = essayer(d, {"prix": 0, "marche": -30}); _, haut, _ = essayer(d, {"prix": 0, "marche": 30})
    assert haut["cumul"] != bas["cumul"] and haut["restent"] >= bas["restent"]


def test_un_prix_ne_devient_jamais_negatif():
    _, r, _ = essayer(dossier([voisin(prix=10)]), {"prix": -20, "marche": 0})
    assert r["annees"][0]["ventes"] == 0
