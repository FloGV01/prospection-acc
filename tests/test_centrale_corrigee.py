"""Puissance, production, date et contrat corrigés par Florent : tout se recalcule, et la fiche de départ reste."""
import json

import pytest

from prospection import app, config, plancher, trace
from test_implantation import APP, BASE, CAL, CONTEXTE, DONNEES, FICHE, SOLEIL, VOISIN, js

CFG = config.charger()
X = CONTEXTE | {"voisins": [VOISIN | {"cle": "a", "x": 0.6, "y": 0.2, "kwh_an": 200_000}], "baremes": plancher.baremes(plancher.charger(), CFG),
                "regles": {"puissance_min_kw": 36, "puissance_max_kw": 5000, "surplus_kwh_par_kw": 700, "rendement_max_kwh_par_kw": 1400}}
LAUREAT = {"prix": [77, 85.6, 94.2], "origine": "lauréat", "source": "Lauréat", "complement": True}
C = FICHE | {"kw": 90, "date_service": "2024-06-15", "kwh_an": 100_000, "interet": 1, "derogations": {"10": {"partage_kwh": 5}}}


def corriger(x, **c):
    return js("return I.appliquer(v.c, v.q, v.x);", c=C | c, q=x, x=X)


def test_puissance_corrigee_change_le_plancher():
    r = corriger({"kw": 120})
    assert r["kw"] == 120 and r["plancher"] == plancher.estimer("x", 120, __import__("datetime").date(2024, 6, 15), plancher.charger())
    assert r["origines"] == {"kw": "confirmée par toi"} and r["a_recalculer"] is True and r["partage_kwh"] is None
    assert corriger({"kw": 1500})["plancher"]["complement"] is True and corriger({"kw": 1500})["contrat"] == "Appel d'offres probable"


def test_puissance_corrigee_change_une_production_estimee_pas_une_mesure():
    assert corriger({"kw": 180}, origine_production="estimé")["kwh_an"] == 200_000
    assert corriger({"kw": 180})["kwh_an"] == 100_000


def test_production_reelle_remplace_l_estimation():
    r = corriger({"kwh_an": 95_000}, origine_production="estimé")
    assert (r["kwh_an"], r["origine_production"], r["origines"]) == (95_000, "confirmée par toi", {"kwh_an": "confirmée par toi"})
    assert r["a_recalculer"] is True and r["partage_kwh"] is None and r["derogations"] == {}      # calculés avec l'ancienne production
    assert r["localisation"] == C["localisation"] and "deplacee" not in r and r["voisins"] == C["voisins"]
    k = js(f"const K = require({json.dumps(str(APP / 'calculs.js'))}); return ['registre', 'confirmée par toi', 'estimé', 'modèle'].map(o => K.estimee({{ origine_production: o }}));")
    assert k == [False, False, True, True]


def test_production_invraisemblable():
    dire = lambda kwh, **c: corriger({"kwh_an": kwh}, **c)["alertes"]
    assert any("à vérifier" in a for a in dire(150_000)) and dire(110_000) == []
    assert any("autoconsommation probable" in a for a in dire(30_000))
    assert dire(110_000, alertes=["autoconsommation probable, surplus seulement", "autre"]) == ["autre"]


def test_plus_de_5_mw_suit_la_puissance():
    assert corriger({"kw": 6000})["crete_inconnue"] is True and corriger({"kw": 5000})["crete_inconnue"] is True, "5 000 kW pile : il faut strictement moins"
    assert corriger({"kw": 4000}, alertes=["dépasse le plafond de 5 MW"], kw=8750, kwh_an=4_400_000)["alertes"] == []


def test_contrat_ou_date_seuls_gardent_l_energie():
    r = corriger({"contrat": "libre"})
    assert r["partage_kwh"] == C["partage_kwh"] and "a_recalculer" not in r and r["derogations"] == C["derogations"]
    d = corriger({"date_service": "2019-05-01"})
    assert d["plancher"]["prix"][1] == 112.4 and "a_recalculer" not in d and d["contrat"] == "Contrat antérieur au S21"


def test_vente_libre_demande_le_prix():
    r = corriger({"contrat": "libre"})
    assert r["plancher"]["prix"] is None and r["plancher"]["complement"] is False and "demander" in r["plancher"]["source"]
    assert "Vente libre" in r["contrat"] and r["origines"] == {"contrat": "confirmée par toi"}


def test_complement_garde_les_deux_cas():
    P = f"const P = require({json.dumps(str(APP / 'prix.js'))});"
    r = corriger({"contrat": "complement"}, kw=1500, plancher=C["plancher"] | {"origine": "appel d'offres"})
    assert js(P + "return [P.cas(v.c), P.cas(v.c, 1), P.cas(v.c, 0)];", c=r) == [["perdu", "garde"], ["garde"], ["perdu"]]
    assert r["plancher"]["prix"] == C["plancher"]["prix"] and r["interet"] == 2
    assert js(P + "return P.cas(v.c);", c=corriger({"contrat": "achat"})) == ["seul"]


def test_achat_au_dessus_de_500_kw_ne_devine_pas_de_tarif():
    assert corriger({"contrat": "achat"}, kw=1500)["plancher"]["prix"] is None
    assert corriger({"contrat": "achat", "kw": 95})["plancher"]["prix"] == [118.7, 126.8, 126.8]
    assert corriger({"contrat": "achat"}, interet=3)["interet"] == 3


def test_laureat_garde_son_prix():
    l = {"plancher": LAUREAT, "kw": 1500, "contrat": "Appel d'offres probable"}
    assert corriger({"date_service": "2024-01-01"}, **l)["plancher"] == LAUREAT
    assert corriger({"kwh_an": 1_500_000}, **l)["plancher"] == LAUREAT
    assert corriger({"contrat": "complement"}, **l)["plancher"] == LAUREAT
    assert corriger({"kw": 1500}, **l)["plancher"] == LAUREAT                  # la même puissance, seulement confirmée
    assert corriger({"kw": 1600}, **l)["plancher"]["origine"] != "lauréat"


@pytest.mark.parametrize("champ, valeur", [("kw", 0), ("kw", -5), ("kw", "120"), ("kw", None), ("kw", 20), ("kw", 1e9), ("kwh_an", 0), ("kwh_an", -1), ("kwh_an", "x"),
                                           ("kwh_an", 1e11), ("date_service", "2024-13-40"), ("date_service", "12/05/2024"), ("date_service", 3), ("date_service", "1901-01-01"), ("contrat", "autre"), ("contrat", {})])
def test_ligne_abimee_ignoree(champ, valeur):
    assert corriger({champ: valeur}) == C


def test_position_et_puissance_ensemble():
    lon, lat = trace.degres(0.5, 0.2, tuple(CONTEXTE["origine"]))
    r = corriger({"position": {"lat": lat, "lon": lon}, "kw": 120}, voisins=[["z", 100]])
    assert r["localisation"] == "placée par toi" and r["deplacee"] is True and [k for k, _ in r["voisins"]] == ["a"]
    assert r["origines"] == {"position": "confirmée par toi", "kw": "confirmée par toi"}


def test_centrale_a_localiser_reste_d_meme_corrigee():
    """La note d'une centrale sans position ne monte pas parce qu'on connaît sa puissance."""
    r = js("return I.completer({ partage: () => ({ total_kwh: 10, autoconsommation: 1, par: { a: 10 } }) }, I.appliquer(v.c, { kwh_an: 90000 }, v.x), { a: v.x.voisins[0] });",
           c=C | {"voisins": [["a", 100]]}, x=X)
    assert r["confiance"] == "D" and r["partage_kwh"] == 10


@pytest.mark.parametrize("texte, attendu", [("1 250,5", 1250.5), ("120 kW", 120), ("120 kWc", 120), ("", None), ("0", None), ("-5", None), ("1.250", None), ("20", None), ("abc", None), ("9000000", None)])
def test_lire_puissance(texte, attendu):
    r = js("return I.lirePuissance(v.t, v.x.regles);", t=texte, x=X)
    assert r.get("kw") == attendu and bool(r.get("erreur")) == (attendu is None)
    assert not r.get("erreur") or "kW" in r["erreur"]


@pytest.mark.parametrize("texte, attendu", [("110", 110_000), ("1 250,5", None), ("110,5 MWh", 110_500), ("110 000", None), ("0", None), ("", None), ("12e3", None)])
def test_lire_production(texte, attendu):
    """90 kW : 1 250 MWh serait impossible, 110 000 est sans doute écrit en kWh."""
    r = js("return I.lireProduction(v.t, 90, v.x.regles);", t=texte, x=X)
    assert r.get("kwh_an") == attendu and bool(r.get("erreur")) == (attendu is None)


def test_lignes_de_la_base():
    l = {f"g_C1_{k}": {"valeur": x} for k, x in (("kw", 120), ("kwh_an", 95000), ("date_service", "2024-01-01"), ("contrat", "libre"))}
    assert js("return Object.entries(v.l).map(([i, d]) => A.ligneValide(i, d));", l=l) == [True] * 4
    assert js("return A.depuisLignes(v.l).implantations;", l=l) == {"C1": {"kw": 120, "kwh_an": 95000, "date_service": "2024-01-01", "contrat": "libre"}}


@pytest.fixture(scope="module")
def moteur(tmp_path_factory):
    import numpy as np
    f = tmp_path_factory.mktemp("corrigee") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": np.ones((12, 3, 96))}, [SOLEIL])))
    return f


def test_l_energie_partagee_suit_la_nouvelle_production(moteur):
    """Le partage déjà calculé pour l'ancienne production ne doit pas ressortir."""
    r = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(moteur))})), par = {{ a: v.x.voisins[0] }}, c = {{ ...v.c, voisins: [['a', 100]] }};"
           "return [c, I.appliquer(c, { kwh_an: 20000 }, v.x), c].map(c => A.calculer(M, c, par, {}, undefined, v.prix).total_kwh);", c=C, x=X, prix=CFG["prix"])
    assert r[1] < r[0] / 2 and r[2] == r[0]


def test_l_estimation_de_depart_reste_celle_du_registre(moteur):
    """Une centrale corrigée se compare à la vraie estimation de départ, pas à elle-même."""
    r = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(moteur))})), par = {{ a: v.x.voisins[0] }}, c = {{ ...v.c, voisins: [['a', 100]] }}, faire = c => A.calculer(M, c, par, {{}}, undefined, v.prix);"
           "return [{}, { kwh_an: 20000 }, { position: v.p }].map(q => { const e = faire(I.appliquer(c, q, v.x)); return [e.depart, e.corrige, e.a_effacer, e.affine]; });",
           c=C, x=X, prix=CFG["prix"], p={"lat": 45.9, "lon": 5.3})
    assert r[0][0] == r[1][0] == r[2][0]
    assert [x[1:] for x in r] == [[False] * 3, [True] * 3, [True, True, False]]


def test_production_dite_telle_qu_elle_est():
    k = js(f"const K = require({json.dumps(str(APP / 'calculs.js'))}); return ['registre', 'confirmée par toi', 'estimé'].map(o => K.production({{ origine_production: o }}));")
    assert k == ["mesurée", "confirmée par toi", "estimée"]


def test_claude_lit_ce_qui_est_confirme(moteur):
    f = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(moteur))})), N = require({json.dumps(str(APP / 'analyse.js'))}), par = {{ a: v.x.voisins[0] }};"
           "return [undefined, { kw: 120, kwh_an: 95000, contrat: 'libre', date_service: '2024-01-01' }].map(q => { const c = I.completer(M, I.appliquer({ ...v.c, voisins: [['a', 100]] }, q, v.x), par); return N.faits(A.vue(c, A.calculer(M, c, par, {}, undefined, v.prix), new Map())); });",
           c=C, x=X, prix=CFG["prix"])
    assert "confirmé" not in f[0] and "mesurée au registre" in f[0] and "Contrat supposé" in f[0]
    assert "120 kW, puissance confirmée par le prospecteur" in f[1] and "95 MWh par an, confirmée par le prospecteur" in f[1].replace("\u202f", " ")
    assert "- Contrat : Vente libre" in f[1] and "Contrat supposé" not in f[1] and "pas vérifié" not in f[1]
    assert "Position : confirmée" not in f[1] and "Estimation de départ" in f[1]


@pytest.mark.skipif(not (DONNEES / "baremes.json").exists(), reason="données absentes")
def test_vraies_centrales_confirmees_a_l_identique():
    """Confirmer la puissance et la date déjà connues ne change ni le contrat ni le plancher des 103 centrales."""
    centrales = json.loads((DONNEES / "centrales.json").read_text())
    x = X | {"baremes": json.loads((DONNEES / "baremes.json").read_text()), "origine": json.loads((DONNEES / "reglages.json").read_text())["origine"]}
    r = js("return v.c.map(c => I.appliquer(c, { kw: c.kw, ...(c.date_service ? { date_service: c.date_service } : {}) }, v.x));", c=centrales, x=x)
    for c, n in zip(centrales, r):
        c["alertes"] = [a for a in c["alertes"] if "plafond" not in a]      # dit autrement dans la page : la part dédiée
        assert {k: n[k] for k in ("plancher", "contrat", "acc", "interet", "alertes", "kwh_an")} == {k: c[k] for k in ("plancher", "contrat", "acc", "interet", "alertes", "kwh_an")}, c["id"]


@pytest.mark.skipif(not (DONNEES / "baremes.json").exists(), reason="données absentes")
def test_la_table_redonne_les_vraies_centrales():
    centrales = [c for c in json.loads((DONNEES / "centrales.json").read_text()) if c["plancher"]["origine"] != "lauréat"]
    r = js("return v.c.map(c => I.bareme(c.kw, c.date_service, v.b));", c=centrales, b=json.loads((DONNEES / "baremes.json").read_text()))
    for c, n in zip(centrales, r):
        assert n == {k: c[k] for k in ("plancher", "contrat", "acc", "interet")}, c["id"]


@pytest.mark.parametrize("texte", ["0,0004", "0,0001"])
def test_production_arrondie_a_zero_est_refusee(texte):
    assert "erreur" in js("return I.lireProduction(v.t, 250, v.r);", t=texte, r=X["regles"])


def test_complement_sous_500_kw_ne_garde_pas_un_tarif_d_achat():
    """Le barème S21 est un tarif d'achat : ce n'est pas le prix d'un complément de rémunération."""
    r = corriger({"contrat": "complement"}, kw=250)
    assert r["plancher"]["prix"] is None and r["plancher"]["complement"] is True and "demander" in r["plancher"]["source"] and "S21" not in r["plancher"]["source"]


def test_complement_sans_prix_se_calcule_sans_nan():
    """Sans prix connu, le résultat le demande ; avec le prix saisi, il se calcule."""
    c = corriger({"contrat": "complement"}, kw=250)
    P = f"const P = require({json.dumps(str(APP / 'prix.js'))});"
    r = js(P + "return P.cas(v.c).map(q => P.plancher(v.c, v.p, undefined, q === 'garde'));", c=c, p=CFG["prix"])
    assert r[0] is None and all(isinstance(x, (int, float)) for x in r[1])
