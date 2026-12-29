"""Quelle information réduit le plus l'écart du gain : une inconnue à la fois, entre ses bornes."""
from test_affinage import APP, CENTRALE, CHERS, PAR, PLANCHER, brut, js  # noqa: F401
import json


def peser(brut, faits=None, affinage=None, prix=CHERS, **centrale):
    return js(f"const X = require({json.dumps(str(APP / 'incertitude.js'))}), e = A.calculer(M, v.c, v.par, v.faits, v.aff, v.prix);"
              "return { l: X.peser(M, v.c, v.par, v.faits, v.aff, v.prix, {}, e), prod: e.euros.prod };",
              brut, c=CENTRALE | centrale, par=PAR, faits=faits or {}, aff=affinage or {}, prix=prix)


def test_la_plus_lourde_en_tete_avec_sa_question(brut):
    l = peser(brut)["l"]
    assert l and [x["poids"] for x in l] == sorted((x["poids"] for x in l), reverse=True)
    assert {"vente", "facture"} <= {x["quoi"] for x in l} and all(x["question"].endswith("?") and x["gain"][0] < x["gain"][1] for x in l)


def test_les_bornes_du_prix_de_vente(brut):
    """Le poids du prix de vente est le gain recalculé à chaque borne du barème."""
    vente = next(x for x in peser(brut)["l"] if x["quoi"] == "vente")
    bornes = sorted(peser(brut, affinage={"prix": {"vente": p}})["prod"][1] for p in (88, 105))
    assert [round(x) for x in vente["gain"]] == [round(x) for x in bornes]


def test_une_information_connue_ne_se_redemande_pas(brut):
    assert "vente" not in {x["quoi"] for x in peser(brut, affinage={"prix": {"vente": 95}})["l"]}
    assert "a" not in {x.get("cle") for x in peser(brut, faits={"a": {"paye": 150}})["l"]}


def test_complement_inconnu_demande(brut):
    l = peser(brut, kw=600, plancher=PLANCHER | {"complement": True})["l"]
    assert "complement" in {x["quoi"] for x in l}
    dit = peser(brut, affinage={"prix": {"complement": 0}}, kw=600, plancher=PLANCHER | {"complement": True})["l"]
    assert "complement" not in {x["quoi"] for x in dit}


def test_prix_inconnu_c_est_la_question_a_poser(brut):
    l = peser(brut, plancher=PLANCHER | {"prix": None})["l"]
    assert [(x["quoi"], x["gain"]) for x in l] == [("vente", None)]


def test_sans_voisin_rien_a_demander(brut):
    assert peser(brut, affinage={"choix": {k: {"etat": "refus"} for k in "abc"}})["l"] == []
