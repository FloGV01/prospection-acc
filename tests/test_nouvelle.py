"""Ajouter une centrale absente du registre : un lieu, une puissance. Le reste est estimé, et écrit comme tel."""
import json
import re

import numpy as np
import pytest

from prospection import app, config, run
from test_centrale_corrigee import CFG, X as BASE
from test_implantation import APP, CAL, DONNEES, SOLEIL, js

REND = [{"lat": 46.0, "lon": 5.5, "inclinaison": 12, "azimut": 170, "kwh_par_kw": 1200}, {"lat": 46.0, "lon": 5.5, "inclinaison": 30, "azimut": 180, "kwh_par_kw": 1331.2},
        {"lat": 46.0, "lon": 5.0, "inclinaison": 30, "azimut": 180, "kwh_par_kw": 1272.1}]
X = BASE | {"rendements": REND}
Q = {"x": 0.5, "y": 0.2, "kw": 250, "nom": "Toit du garage", "mise_en_service": "2024-06-15"}


def neuve(**q):
    return js("return I.nouvelle(v.q, v.x);", q=Q | q, x=X)


def test_nouvelle_plein_sud_30_degres():
    """La courbe de la maille la plus proche, jamais celle d'une autre centrale mal tournée."""
    c = neuve()
    assert c["production"] == 1 and c["kwh_an"] == round(250 * 1331.2)
    ouest = js("return I.nouvelle(v.q, { ...v.x, origine: [5.1, 45.9] });", q=Q, x=X)
    assert ouest["production"] == 2 and ouest["kwh_an"] == round(250 * 1272.1)


def test_identifiant():
    ids = js("return Array.from({ length: 50 }, () => I.nouvelle(v.q, v.x).id);", q=Q, x=X)
    assert len(set(ids)) == 50 and all(re.fullmatch(r"N[A-Za-z0-9]{8}", i) for i in ids)
    assert js("return A.ligneValide(A.ligne.nouvelle(I.nouvelle(v.q, v.x).id), { valeur: 1 });", q=Q, x=X) is True
    assert js("return ['n_17W1', 'n_N1', 'n_N1234567<', 'n_N12345678_kw'].map(i => A.ligneValide(i, { valeur: 1 }));") == [False] * 4


@pytest.mark.parametrize("q", [{"kw": 20}, {"kw": 0}, {"kw": None}, {"kw": "250"}, {"kw": 1e9}, {"x": 50, "y": 50}, {"x": None}, {"nom": ""}, {"nom": 3}, {"nom": "   "}])
def test_moins_de_36_kw_refuse(q):
    assert neuve(**q) is None


@pytest.mark.parametrize("jour", ["", None, "2024-13-01", "hier", 12])
def test_date_absente_ou_abimee(jour):
    c = neuve(mise_en_service=jour)
    assert c["date_service"] is None and c["plancher"] == X["baremes"]["sans_date"][1]["plancher"]


def test_plus_de_5_mw_avertit():
    assert neuve(kw=6000)["crete_inconnue"] is True and "crete_inconnue" not in neuve() and neuve()["alertes"] == []


def test_tout_est_marque_estime():
    c = neuve()
    assert c["origine_production"] == "estimé" and "origines" not in c and c["ajoutee"] is True and c["localisation"] == "placée par toi"
    assert c["plancher"] == [l for d, l in X["baremes"]["depuis"] if d <= "2024-06-15"][-1][1]["plancher"] and c["plancher"]["origine"] == "barème"
    assert c["commune"] == "Blyes" and [k for k, _ in c["voisins"]] == ["a"] and c["a_recalculer"] is True and c["partage_kwh"] is None


def test_relue_depuis_la_base():
    """La page range un lieu en degrés ; elle retrouve la même centrale en la relisant."""
    r = js("const c = I.nouvelle(v.q, v.x), l = { [A.ligne.nouvelle(c.id)]: { valeur: I.aRanger(c) } }, [[id, x]] = Object.entries(A.depuisLignes(l).nouvelles); return [c, I.nouvelle({ ...x, id }, v.x), l];", q=Q, x=X)
    assert r[0] == r[1] and set(next(iter(r[2].values()))["valeur"]) == {"lat", "lon", "kw", "nom", "mise_en_service"}


@pytest.mark.parametrize("x", [None, 3, [], {}, {"lat": 45.9, "lon": 5.3}, {"lat": "a", "lon": 5.3, "kw": 100, "nom": "A"}])
def test_ligne_abimee(x):
    assert js("return I.nouvelle(v.l && typeof v.l === 'object' ? { ...v.l, id: 'N12345678' } : v.l, v.x);", l=x, x=X) is None


def test_corriger_une_centrale_ajoutee():
    r = js("const c = I.nouvelle(v.q, v.x); return [c, I.appliquer(c, { kw: 300, position: v.p }, v.x)];", q=Q, x=X, p={"lat": 45.9, "lon": 5.34})
    assert r[1]["kwh_an"] == pytest.approx(300 * 1331.2, abs=2) and r[1]["commune"] == "Lagnieu" and r[1]["depart"] == r[0]


def test_supprimer_une_centrale_ajoutee():
    """Tout ce qui la concerne part avec elle, et revient avec Annuler."""
    lignes = {"n_N12345678": {"valeur": {"kw": 1}, "le": "1"}, "g_N12345678_kw": {"valeur": 300, "le": "2"}, "c_N12345678_a": {"valeur": {"etat": "accord"}, "le": "3"}, "p_N12345678_vente": {"valeur": None, "le": "4"},
              "a_N12345678_x1": {"valeur": {"nom": "B"}, "le": "5"}, "g_N1234567_kw": {"valeur": 1, "le": "6"}, "f_a_nom": {"valeur": "Reste", "le": "7"}, "c_17W1_a": {"valeur": 1, "le": "8"}}
    r = js("return A.supprimer(v.l, 'N12345678');", l=lignes)
    touchees = {"n_N12345678", "g_N12345678_kw", "c_N12345678_a", "a_N12345678_x1"}
    assert r["efface"] == {k: {"valeur": None} for k in touchees}
    assert r["remet"] == {k: {"valeur": lignes[k]["valeur"]} for k in touchees}


def test_nouvelle_dans_la_repartition_de_zone(tmp_path):
    f = tmp_path / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": np.ones((12, 3, 96))}, [SOLEIL] * 3)))
    S = json.dumps(str(APP / "assistant.js"))
    r = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(f))})), S = require({S}), par = Object.fromEntries(v.x.voisins.map(x => [x.cle, x]));"
           f"const c = Object.assign(I.completer(M, I.nouvelle(v.q, v.x), par), {{ rang: 1 }}), etat = {{ moteur: M, centrales: [c], par, faits: {{}}, affinages: {{ [c.id]: {{ prix: {{ vente: 60 }} }} }}, engages: {{}}, prix: v.prix, portee: new Map(), tri: {{}} }};"
           "return S.zone(etat, async () => {}).then(z => [c, z, S.faitsCentrale(etat, S.references(etat), c.id)]);", q=Q, x=X, prix=CFG["prix"])
    c, z, faits = r
    assert z["lignes"][0]["id"] == c["id"] and z["total_kwh"] > 0 and "estimée" in z["lignes"][0]["origine"]
    assert "ajoutée par le prospecteur, absente du registre" in faits and "estimée" in faits and "sans nom" not in faits and "placée par toi" not in faits


def test_rendements_dans_l_ordre_des_productions():
    from types import SimpleNamespace as S
    c = lambda i, lat, inc: S(id=i, centrale=S(lat=lat, lon=5.4, inclinaison=inc, azimut=180.0))
    r = run.rendements([c("a", 45.9, 30.0), c("b", 45.9, 12.0), c("c", 46.0, 30.0)], [np.full(4, 300.0), np.full(4, 250.0)], {"a": 0, "b": 1, "c": 0})
    assert r == [{"lat": 46.0, "lon": 5.5, "inclinaison": 30.0, "azimut": 180.0, "kwh_par_kw": 1200.0}, {"lat": 46.0, "lon": 5.5, "inclinaison": 12.0, "azimut": 180.0, "kwh_par_kw": 1000.0}]


@pytest.mark.skipif("rendements" not in json.loads((DONNEES / "reglages.json").read_text() if (DONNEES / "reglages.json").exists() else "{}"), reason="données absentes")
def test_vraies_donnees_meme_estimation_que_python():
    """Une centrale estimée du registre, ajoutée à la main au même endroit, donne la même production et le même contrat."""
    reglages = json.loads((DONNEES / "reglages.json").read_text())
    x = {"origine": reglages["origine"], "regles": reglages["regles"], "rendements": reglages["rendements"], "communes": json.loads((DONNEES / "carte.json").read_text())["communes"],
         "voisins": json.loads((DONNEES / "voisins.json").read_text()), "baremes": json.loads((DONNEES / "baremes.json").read_text())}
    l = [c for c in json.loads((DONNEES / "centrales.json").read_text()) if c["origine_production"] == "estimé" and c["localisation"] != "à localiser" and reglages["rendements"][c["production"]]["inclinaison"] == 30]
    r = js("return v.c.map(c => I.nouvelle({ lat: c.lat, lon: c.lon, kw: c.kw, nom: 'X', mise_en_service: c.date_service }, v.x));", c=l, x=x)
    assert len(l) > 5
    for c, n in zip(l, r):
        assert n["production"] == c["production"] and abs(n["kwh_an"] - c["kwh_an"]) <= 0.001 * c["kwh_an"], c["id"]
        assert {k: n[k] for k in ("plancher", "contrat", "acc", "interet")} == {k: c[k] for k in ("plancher", "contrat", "acc", "interet")}, c["id"]
