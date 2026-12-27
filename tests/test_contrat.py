"""Le contrat d'électricité probable d'un voisin : son type selon sa taille, son prix aux heures de soleil, sa taxe selon son activité.
Sources et choix dans docs/contrats-2026-12.md."""
import json
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CAL = Calendrier(2025)
PRIX = config.charger()["prix"]
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))
PLAT = np.ones((12, 3, 96))
HIVER, NUIT = PLAT.copy(), np.zeros((12, 3, 96))
HIVER[3:10] = 0.05
NUIT[:, :, :8] = 1
QUATRE = ("hph", "hch", "hpe", "hce")


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("contrat") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": PLAT, "HIVER": HIVER, "NUIT": NUIT}, [SOLEIL])))
    return f


def probable(brut, mwh=300, naf2="47", forme="NAF10", prix=PRIX, confiance="D", signe=None):
    code = (f"const T = require({json.dumps(str(APP / 'contrat.js'))}), M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            "process.stdout.write(JSON.stringify(T.probable(M, { production: 0, kwh_an: 3e6 }, v.w, v.p)))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"w": {"cle": "a", "forme": forme, "kwh_an": mwh * 1000, "naf2": naf2, "confiance": confiance, "signe": signe}, "p": prix}),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Le type de contrat suit la taille

@pytest.mark.parametrize("mwh, cle, prix", [
    (5, "petit", 1), (49, "petit", 1), (50, "moyen", 4), (766, "moyen", 4), (767, "gros", 4), (19_999, "gros", 4), (20_000, "tres_gros", 4), (400_000, "tres_gros", 4)])
def test_type_selon_la_taille(brut, mwh, cle, prix):
    t = probable(brut, mwh)
    assert t["cle"] == cle and len(t["prix"]) == prix


def test_memes_seuils_de_puissance_que_la_gestion_et_les_courbes():
    assert [c["max_mwh"] for c in PRIX["contrats"][:2]] == [m for m, _ in PRIX["gestion"][:2]]
    assert PRIX["contrats"][0]["max_mwh"] == config.charger()["charge"]["petit_max_mwh"]


@pytest.mark.parametrize("mwh, cle", [(5, "moyen"), (300, "moyen"), (800, "gros")])
def test_un_voisin_mesure_par_enedis_depasse_36_kva(brut, mwh, cle):
    """Le fichier d'Enedis par adresse ne contient que des sites de plus de 36 kVA, même ceux qui consomment peu."""
    assert probable(brut, mwh, confiance="A")["cle"] == cle


def test_prix_officiels_sans_le_reseau():
    """Tarif réglementé d'août 2026 en autoconsommation collective : prix de l'énergie moins prix du réseau."""
    c = {x["cle"]: x["central"] for x in PRIX["contrats"]}
    assert c["petit"] == {"unique": pytest.approx(131.8 - 40.8)}
    assert c["moyen"] == pytest.approx({"hph": 185.86 - 58.6, "hch": 120.93 - 35.8, "hpe": 87.03 - 20.7, "hce": 80.13 - 15.4}, abs=.06)
    assert c["gros"] == pytest.approx({"hph": 142.44 - 21.6, "hch": 96.08 - 15.1, "hpe": 76.94 - 9.5, "hce": 67.79 - 7.0}, abs=.06)


# Le prix se compte aux heures de soleil

def test_le_soleil_d_ete_coute_moins_cher(brut):
    t = probable(brut)
    bas, central, haut = t["paye"]
    assert t["prix"]["hpe"] < central < t["prix"]["hph"] and bas < central < haut
    assert sum(t["parts"].values()) == pytest.approx(1) and central == pytest.approx(sum(t["parts"][k] * t["prix"][k] for k in QUATRE))


def test_l_activite_change_le_prix(brut):
    """Même taille, mais l'un consomme surtout l'hiver, quand l'électricité est chère."""
    assert probable(brut, forme="HIVER")["paye"][1] > probable(brut)["paye"][1] + 5


def test_contrat_signe_aujourd_hui_au_plus_haut(brut):
    t = probable(brut, 20)
    assert t["paye"] == pytest.approx([72, 91, 91 * PRIX["contrat_neuf"]]) and t["paye"][2] == pytest.approx(131, abs=.5)


def test_curseur_general(brut):
    un, plus = probable(brut), probable(brut, prix=PRIX | {"ajustement": 1.2})
    assert plus["paye"] == pytest.approx([x * 1.2 for x in un["paye"]]) and plus["prix"]["hph"] == pytest.approx(un["prix"]["hph"] * 1.2)


def test_voisin_qui_ne_consomme_jamais_au_soleil(brut):
    t = probable(brut, forme="NUIT")
    assert t["parts"] is None and t["paye"][0] < t["paye"][1] < t["paye"][2]


# La taxe évitée dépend de la taille et de l'activité

@pytest.mark.parametrize("mwh, naf2, taxe, reduite", [
    (20, "47", [30.62] * 3, False), (300, "47", [26.35] * 3, False), (5000, "52", [26.35] * 3, False),
    (5000, "20", [.5, 5.5, 26.35], True), (5000, "10", [.5, 5.5, 26.35], True), (300, "20", [26.35] * 3, False),      # trop petit pour être supposé électro-intensif
    (5000, "28", [5.5, 26.35, 26.35], False), (5000, "", [26.35] * 3, False), (5000, "68", [26.35] * 3, False)])
def test_taxe_selon_l_activite(brut, mwh, naf2, taxe, reduite):
    t = probable(brut, mwh, naf2)
    assert t["taxe"] == pytest.approx(taxe) and t["reduite"] is reduite


@pytest.mark.parametrize("mwh, naf2, reglemente, public", [(20, "47", True, False), (300, "84", True, True), (5000, "85", False, True), (5000, "20", False, False)])
def test_ce_qui_est_possible(brut, mwh, naf2, reglemente, public):
    t = probable(brut, mwh, naf2)
    assert (t["reglemente"], t["public"]) == (reglemente, public)


def test_un_immeuble_est_un_ensemble_de_foyers(brut):
    t = probable(brut, 500, "98")
    assert (t["cle"], t["foyers"]) == ("petit", True) and probable(brut, 20, "47")["foyers"] is False


# Son vrai raccordement passe avant sa taille

@pytest.mark.parametrize("mwh, raccord, confiance, cle", [
    (300, "petit", "D", "petit"), (5, "moyen", "D", "moyen"), (900, "moyen", "D", "moyen"), (40, "haut", "D", "gros"), (30_000, "haut", "D", "tres_gros"), (20, "petit", "A", "petit"),
    (300, None, "D", "moyen")])
def test_le_vrai_raccordement_donne_le_type(brut, mwh, raccord, confiance, cle):
    assert probable(brut, mwh, confiance=confiance, signe={"raccord": raccord} if raccord else None)["cle"] == cle


def test_un_immeuble_reste_un_ensemble_de_foyers(brut):
    assert probable(brut, 300, naf2="98", signe={"raccord": "haut"})["cle"] == "petit"


def lire(o):
    r = subprocess.run(["node", "-e", f"const T = require({json.dumps(str(APP / 'contrat.js'))}); process.stdout.write(JSON.stringify(T.lire(JSON.parse(require('fs').readFileSync(0)))))"],
                       input=json.dumps(o), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_le_contrat_garde_son_raccordement():
    tout = {"raccord": "moyen", "souscrite": 120, "collective": True, "accord_le": "2026-12-20"}
    assert lire(tout) == tout and lire({"raccord": "haut"}) == {"raccord": "haut"}


@pytest.mark.parametrize("o", [{"raccord": "autre"}, {"raccord": "constructor"}, {"souscrite": 120}, {"collective": True}, {"accord_le": "2026-12-20"}])
def test_un_raccordement_abime_ne_compte_pas(o):
    assert lire(o) is None


@pytest.mark.parametrize("v", [0, -5, "120", None, 1e9])
def test_une_puissance_abimee_est_ignoree(v):
    assert lire({"raccord": "moyen", "souscrite": v}) == {"raccord": "moyen"}
