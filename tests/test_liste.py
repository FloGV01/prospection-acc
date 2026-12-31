"""La liste d'appels : les voisins à recruter, dans l'ordre, pour un tableur français."""
import csv
import io
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
CENTRALE = {"id": "c1", "nom": "Toit d'Été / Nord", "commune": "Blyes", "kw": 250, "x": 1, "y": 1, "localisation": "nom retrouvé"}


def rang(cle="a", **champs):
    return {"cle": cle, "nom": "Martin SA", "mention_nom": "identifiée", "adresse": "12 RUE DU PORT", "commune": "Blyes", "naf2": "10",
            "distance_m": 412, "precision": "numéro", "kwh_an": 123_456, "source": "mesurée par Enedis à l'adresse, 2025", "recu_kwh": 40_000,
            "ajout_kwh": 35_000, "prix": 96.54, "saisons": [121.2, 66.8], "economie": [-120.4, 800, 1650.6], "etat": "recruter", "part": .5} | champs


def js(expression, **valeurs):
    code = (f"const L = require({json.dumps(str(APP / 'liste.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify({expression}))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def lire(*rangs, centrale=CENTRALE):
    texte = js("L.csv(v.c, v.r)", c=centrale, r=list(rangs))
    return texte, list(csv.DictReader(io.StringIO(texte.removeprefix("\ufeff"), newline=""), delimiter=";"))


def test_excel_francais_ouvre_le_fichier():
    texte, lignes = lire(rang())
    assert texte.startswith("\ufeff") and texte.endswith("\r\n") and texte.count("\r\n") == 2
    assert lignes[0]["Consommation (MWh/an)"] == "123,5" and (lignes[0]["Prix proposé, hiver (€/MWh)"], lignes[0]["Prix proposé, été (€/MWh)"]) == ("121", "67")


def test_ordre_de_recrutement_garde():
    _, lignes = lire(rang("b", nom="B"), rang("a", nom="A"), rang("c", nom="C"))
    assert [(x["Ordre"], x["Nom"]) for x in lignes] == [("1", "B"), ("2", "A"), ("3", "C")]


def test_colonnes_utiles_a_l_appel():
    _, [x] = lire(rang())
    assert x["Centrale"] == "Toit d'Été / Nord" and x["Activité"] == "Industrie alimentaire"
    assert x["Commune"] == "Blyes" and x["Adresse"] == "12 Rue du Port" and x["Distance"] == "0,4 km"
    assert x["Énergie solaire reçue, estimée (MWh/an)"] == "40"
    assert [x[f"Gain estimé, {k} (€/an)"] for k in ("bas", "milieu", "haut")] == ["-120", "800", "1651"]
    assert [x[k] for k in ("Téléphone", "Appelé le", "Réponse", "À rappeler le")] == [""] * 4


def test_estimation_jamais_presentee_comme_mesure():
    _, lignes = lire(rang(), rang("b", source="estimée d'après l'effectif", mention_nom="probable"), rang("c", mention_nom="inconnue", nom=None))
    assert [x["Origine de la consommation"] for x in lignes][:2] == ["mesurée par Enedis à l'adresse, 2025", "estimée d'après l'effectif"]
    assert [x["Origine du nom"] for x in lignes] == ["identifié", "probable, à vérifier", "inconnu, à trouver"]
    assert lignes[2]["Nom"] == ""


@pytest.mark.parametrize("etat, attendu", [("recruter", "À recruter"), ("accord", "D'accord")])
def test_etat(etat, attendu):
    assert lire(rang(etat=etat))[1][0]["État"] == attendu


def test_evolution_de_la_consommation():
    _, lignes = lire(rang(tendance={"ecart": -.45, "de": "2023", "a": "2024"}), rang(tendance={"ecart": .12, "de": "2024", "a": "2024"}), rang())
    assert [x["Évolution de la consommation"] for x in lignes] == ["45 % de moins qu'en 2023 à 2024", "12 % de plus qu'en 2024", ""]


def test_noms_possibles_a_verifier():
    pistes = [{"nom": "VERALLIA", "indice": "même activité, même commune", "forte": True}, {"nom": "AUTRE", "indice": "même activité, à 1,0 km", "forte": False}]
    _, lignes = lire(rang(mention_nom="inconnue", nom=None, lieux=[], candidats=[], pistes=pistes), rang())
    assert [x["Noms possibles, à vérifier"] for x in lignes] == ["VERALLIA ; AUTRE", ""]


def test_gain_inconnu_reste_vide():
    _, [x] = lire(rang(prix=None, saisons=None, economie=None))
    assert x["Gain estimé, milieu (€/an)"] == "" and x["Prix proposé, hiver (€/MWh)"] == ""


@pytest.mark.parametrize("nom", ["=1+1", "+33", "-2x", "@a", "\t=1", "\r=1"])
def test_une_formule_ne_s_execute_pas(nom):
    assert lire(rang(nom=nom))[1][0]["Nom"].startswith("'")


def test_guillemets_et_points_virgules():
    _, [x] = lire(rang(nom='Le "Bon"; Pain\nSuite'))
    assert x["Nom"] == 'Le "Bon"; Pain\nSuite'


def test_aucun_identifiant_dans_le_fichier():
    texte, _ = lire(rang(cle="abc123cle", siret="12345678900011", prm="30001234567890"))
    assert not any(k in texte for k in ("abc123cle", "12345678900011", "30001234567890"))


def test_nom_du_fichier():
    assert js("L.fichier(v.c, '2026-12-26')", c=CENTRALE) == "appels-toit-d-ete-nord-2026-12-26.csv"
    assert js("L.fichier(v.c, '2026-12-26')", c=CENTRALE | {"nom": "Ω"}) == "appels-centrale-2026-12-26.csv"
