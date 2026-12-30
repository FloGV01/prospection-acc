"""Ce que Florent apprend après le premier contact : la vraie courbe et le contrat d'un voisin, la vraie courbe de la centrale."""
import base64
import json

import numpy as np
import pytest

from prospection import config
from test_affinage import CENTRALE, CHERS, PAR, PRIX, brut, etat, js  # noqa: F401
from test_centrale_corrigee import C, corriger

RESUME = {"debut": "2025-12-01", "fin": "2026-11-30", "manquants": .01, "estimes": 0, "ecart": .03, "accord_le": "2026-12-20"}


def b64(cases):
    v = np.asarray(cases, float).reshape(-1)
    return base64.b64encode(np.round(v / v.max() * 65535).astype("<u2").tobytes()).decode()


NUIT, OUEST = np.zeros((12, 3, 96)), np.zeros((12, 96))
NUIT[:, :, :16] = 1
OUEST[:, 44:76] = 1
COURBE = RESUME | {"forme": b64(NUIT), "kwh_an": 80_000}
PLATE = COURBE | {"forme": b64(np.ones((12, 3, 96)))}
SOLAIRE = RESUME | {"forme": b64(OUEST), "kwh_an": 110_000}


def de(e, cle):
    return next(v for v in e["rangs"] + e["hors"] if v["cle"] == cle)


# La courbe d'un voisin

def test_la_courbe_change_la_consommation_et_la_forme(brut):
    e = etat(brut, {"b": {"courbe": PLATE}}, prix=CHERS)
    b = de(e, "b")
    assert (b["kwh_an"], b["source"], b["corrige"], b["depart"]["kwh_an"]) == (80_000, "mesuré sur sa courbe", True, 100_000)
    assert e["depart"] == etat(brut, prix=CHERS)["depart"]


def test_un_voisin_qui_ne_consomme_que_la_nuit_ne_recoit_rien(brut):
    assert de(etat(brut, {"b": {"courbe": COURBE}}, {"choix": {"b": {"etat": "accord"}}}, prix=CHERS), "b")["recu_kwh"] == 0


def test_la_courbe_l_emporte_sur_la_consommation_tapee(brut):
    assert de(etat(brut, {"b": {"courbe": PLATE, "kwh_an": 1e6, "naf2": "55"}}, prix=CHERS), "b")["kwh_an"] == 80_000
    assert js("return A.consommations({ a: { courbe: v.x, kwh_an: 5 }, b: { kwh_an: 7 } });", x=PLATE) == {"a": 80_000, "b": 7}


def test_la_courbe_vaut_pour_toutes_les_centrales(brut):
    for ident in ("c1", "c2"):
        assert de(etat(brut, {"b": {"courbe": PLATE}}, prix=CHERS, id=ident), "b")["kwh_an"] == 80_000


def test_retirer_la_courbe_ramene_l_estimation(brut):
    lignes = {"f_b_courbe": {"valeur": None, "le": "2"}, "f_b_nom": {"valeur": "Boulangerie", "le": "1"}}
    assert js("return A.depuisLignes(v.l).faits;", l=lignes) == {"b": {"nom": "Boulangerie"}}
    assert de(etat(brut, {"b": {"nom": "Boulangerie"}}, prix=CHERS), "b")["kwh_an"] == 100_000


@pytest.mark.parametrize("casse", [{"forme": "AAAA"}, {"kwh_an": "beaucoup"}, {"accord_le": None}, {"fin": "hier"}])
def test_courbe_abimee_ignoree(brut, casse):
    assert etat(brut, {"b": {"courbe": PLATE | casse}}, prix=CHERS)["total_kwh"] == etat(brut, prix=CHERS)["total_kwh"]


def test_voisin_ajoute_avec_sa_courbe(brut):
    e = etat(brut, None, {"ajoutes": {"z": {"nom": "Zinc", "kwh_an": 5_000, "naf2": "10", "courbe": PLATE, "contrat": {"fin": "2027-06-30"}}}}, prix=CHERS)
    z = de(e, "z")
    assert (z["kwh_an"], z["source"], z["signe"]) == (80_000, "mesuré sur sa courbe", {"fin": "2027-06-30"})


def test_lignes_de_la_base():
    r = js("return v.l.map(k => A.ligneValide(k, { valeur: 1 }));", l=["f_ab_courbe", "f_ab_contrat", "g_c1_courbe", "g_c1_contrat", "p_c1_courbe", "f_ab_autre"])
    assert r == [True, True, True, True, False, False]


def test_ecart_du_resume(brut):
    """Un voisin qui ne travaille qu'un jour ouvré sur deux : le résumé étale sa consommation, l'écart le dit."""
    corps = ("const Cb = require(v.f), e = { ...Cb.calendrier(2025), jours: [], quarts: null }; const an = Cb.etudier(v.p, 'kW'), r = Cb.resumer(an, 'CONS');"
             "return A.ecart(M, v.c, an, r);")
    t0 = 1_733_007_600_000      # 01/12/2024, minuit à Paris
    points = lambda kw: {"fin": [t0 + 900_000 * (i + 1) for i in range(35_040)], "pas": [15] * 35_040, "v": [kw(i) for i in range(35_040)], "estime": [0] * 35_040}
    f = str(config.RACINE / "app" / "courbe.js")
    assert js(corps, brut, f=f, c=CENTRALE, p=points(lambda i: 20)) == pytest.approx(0, abs=1e-3)
    assert .1 < js(corps, brut, f=f, c=CENTRALE, p=points(lambda i: 200 if i // 96 % 2 else 0)) <= 1


# Son contrat

def test_signature_de_2025_prix_bas(brut):
    libre, signe = (de(etat(brut, f), "b") for f in ({}, {"b": {"contrat": {"signature": "2025-06-01"}}}))
    assert signe["contrat"]["paye"][:2] == [libre["contrat"]["paye"][0]] * 2 and signe["contrat"]["paye"][2] == libre["contrat"]["paye"][1]
    assert signe["contrat"]["signe"] == "bas" and libre["contrat"]["signe"] is None


def test_signature_recente_prix_haut(brut):
    libre, signe = (de(etat(brut, f), "b") for f in ({}, {"b": {"contrat": {"signature": "2026-12-01", "sorte": "fixe"}}}))
    assert signe["contrat"]["paye"] == [libre["contrat"]["paye"][i] for i in (1, 2, 2)] and signe["contrat"]["signe"] == "haut"


@pytest.mark.parametrize("contrat", [{"signature": "2023-05-01"}, {"signature": "2026-04-01"}, {"fin": "2027-12-31"}, {"signature": "2025-06-01", "sorte": "indexe"}])
def test_sinon_la_fourchette_reste(brut, contrat):
    assert de(etat(brut, {"b": {"contrat": contrat}}), "b")["contrat"]["paye"] == de(etat(brut), "b")["contrat"]["paye"]


def test_la_facture_l_emporte_sur_la_date(brut):
    f = {"facture": {"prix": {"unique": 150}}}
    assert de(etat(brut, {"b": f}), "b")["haut"] == de(etat(brut, {"b": f | {"contrat": {"signature": "2025-06-01"}}}), "b")["haut"]


@pytest.mark.parametrize("saisi, attendu", [
    ({"signature": "2025-06-01", "fin": "2028-05-31", "sorte": "fixe", "minimum": False, "autre": 1}, {"signature": "2025-06-01", "fin": "2028-05-31", "sorte": "fixe", "minimum": False}),
    ({"signature": "2025-13-01", "sorte": "variable", "minimum": "oui"}, None), ({}, None), (None, None),
    ({"signature": "2026-01-01", "fin": "2025-01-01"}, None), ({"minimum": True}, {"minimum": True})])
def test_lire_un_contrat(saisi, attendu):
    assert js(f"return require({json.dumps(str(config.RACINE / 'app' / 'contrat.js'))}).lire(v.s);", s=saisi) == attendu


# La courbe de la centrale

def test_la_courbe_de_la_centrale_change_sa_production():
    r = corriger({"courbe": SOLAIRE, "kwh_an": 95_000}, production=0)
    assert (r["kwh_an"], r["origine_production"], r["origines"]) == (110_000, "mesurée sur sa courbe", {"courbe": "confirmée par toi"})
    assert r["profil"] == SOLAIRE["forme"] and r["soleil"] == 0 and r["production"] != 0 and r["a_recalculer"] is True
    assert r["depart"]["production"] == 0 and "profil" not in r["depart"]
    assert js(f"const K = require({json.dumps(str(config.RACINE / 'app' / 'calculs.js'))}); return [K.estimee(v.r), K.production(v.r)];", r=r) == [False, "mesurée sur sa courbe"]


def test_meme_energie_mais_courbe_differente_se_recalcule():
    assert corriger({"courbe": SOLAIRE | {"kwh_an": C["kwh_an"]}}, production=0)["a_recalculer"] is True


def test_courbe_de_centrale_abimee():
    assert corriger({"courbe": SOLAIRE | {"forme": COURBE["forme"]}}, production=0) == C | {"production": 0}


def test_une_centrale_plein_ouest_partage_autrement(brut):
    c = corriger({"courbe": SOLAIRE | {"kwh_an": 300_000}}, **CENTRALE)
    a, b = etat(brut, prix=CHERS), etat(brut, prix=CHERS, **{k: c[k] for k in ("production", "profil", "soleil", "kwh_an")})
    assert b["total_kwh"] != pytest.approx(a["total_kwh"], rel=.01) and b["potentiel"]["kwh"] > 0


# Relecture du 26/12/2026

def test_sans_annee_l_ecart_est_inconnu(brut):
    assert js("return A.ecart({ ...M, annee: undefined }, v.c, null, null);", brut, c=CENTRALE) is None


def test_les_donnees_de_l_app_disent_leur_annee():
    f = config.RACINE / "app" / "donnees" / "zones" / "240100883" / "moteur.json"
    if not f.exists():
        pytest.skip("données non exportées")
    assert json.loads(f.read_text())["annee"] == config.charger()["zone"]["annee"]


def test_un_contrat_termine_ne_donne_plus_son_prix(brut):
    sans, fini, en_cours = (de(etat(brut, {"b": {"contrat": k}} if k else {}, prix=CHERS), "b")["contrat"] for k in
                            (None, {"signature": "2025-01-15", "fin": "2025-12-31"}, {"signature": "2025-01-15", "fin": "2045-12-31"}))
    assert fini["paye"] == sans["paye"] and fini["signe"] is None and en_cours["signe"] == "bas" and en_cours["paye"][1] < sans["paye"][1]
