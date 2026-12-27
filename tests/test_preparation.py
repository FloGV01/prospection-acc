"""Préparer l'appel à un voisin : ce que Claude lit, et ce qu'on garde de sa réponse."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(expression, **valeurs):
    code = (f"const R = require({json.dumps(str(APP / 'preparation.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


CENTRALE = {"id": "c1", "nom": "Toit Alpha", "commune": "Blyes", "kw": 250, "origine_production": "registre"}
CONTRAT = {"cle": "moyen", "nom": "site moyen, 36 à 250 kVA", "paye": [60, 90, 130], "taxe": [26.35] * 3, "reduite": False, "public": False, "reglemente": True}


def voisin(**champs):
    return {"cle": "a", "nom": "Boulangerie Dupont", "mention_nom": "probable", "adresse": "12 RUE DU PORT", "commune": "Blyes", "naf2": "10", "kwh_an": 420_000,
            "source": "mesuré", "confiance": "A", "distance_m": 640, "contrat": CONTRAT, "prix": 95, "haut": [86.35, 116.35, 156.35], "accise": 26.35, "gestion": 66,
            "couverture": .31, "recu_kwh": 130_000, "economie": [-1200, 2700, 7900], "etat": "recruter", "ailleurs": []} | champs


def faits(c=None, suivi=None, **champs):
    return js("R.faits(v.c, v.v, v.s)", c=CENTRALE | (c or {}), v=voisin(**champs), s=suivi)


def test_ni_nom_ni_adresse_ni_note_ne_partent():
    f = faits(suivi={"qui": "Boulangerie Dupont", "contact": "Mme Durand", "tel": "04 74 00 00 00", "appels": [{"le": "2026-12-20", "issue": "absent", "note": "voir la gérante"}]})
    for secret in ("Dupont", "Boulangerie", "PORT", "Durand", "04 74", "gérante", "Toit Alpha"):
        assert secret not in f
    assert "Déjà appelé : 1 fois, dernier résultat : pas joint" in f


def test_les_faits_utiles_y_sont():
    f = faits()
    assert "Industrie alimentaire" in f and "420 MWh par an (mesuré)" in f and "0,6 km" in f and "250 kW" in f and "31 %" in f
    assert "95 €/MWh" in f and "90 €/MWh" in f and "supposé" in f
    assert "gain de 2 700 €" in f.replace("\u202f", " ") and "66 € par an" in f


def test_le_gain_sans_l_avantage_de_taxe_est_dit():
    f = faits().replace("\u202f", " ")
    assert "Si la taxe redevient due" in f and "perte de 700 €" in f
    assert "Si la taxe redevient due" not in faits(accise=0, haut=[60, 90, 130])


def test_son_vrai_contrat_et_sa_vraie_facture_passent_devant():
    f = faits(paye=120, haut=[146.35] * 3, signe={"fin": "2027-06-30", "minimum": True})
    assert "120 €/MWh, lu sur sa facture" in f and "30/06/2027" in f and "volume minimum" in f


BON = {"accroche": "Une centrale solaire toute proche peut vous vendre son électricité.",
       "arguments": ["Prix proposé d'environ 95 €/MWh, hors réseau et taxes.", "Vous gardez votre fournisseur pour le reste.", "Aucuns travaux chez vous."],
       "objections": [{"dit": "Je suis déjà sous contrat.", "reponds": "Le solaire ne couvre qu'environ 31 % de vos besoins."}, {"dit": "Et la nuit ?", "reponds": "Votre fournisseur actuel prend le relais."}],
       "questions": ["Quand finit votre contrat ?"]}


def nettoyer(r, **champs):
    return js("R.nettoyer(v.r, R.faits(v.c, v.v, null))", r=r, c=CENTRALE, v=voisin(**champs))


def test_une_bonne_reponse_passe_entiere():
    r = nettoyer(BON)
    assert r["accroche"] == BON["accroche"] and r["arguments"] == BON["arguments"] and r["objections"] == BON["objections"] and r["questions"] == BON["questions"] and r["retires"] == 0


@pytest.mark.parametrize("phrase", [
    "Vous économiserez environ 5 000 € par an.",      # chiffre absent des faits
    "Vous gagnez 2 700 € par an.",                     # sûr de lui
    "L'économie est garantie.", "C'est sans aucun risque.", "Le prix est assuré de baisser, promis.",
    "Votre facture sera divisée par deux."])
def test_promesses_et_chiffres_inventes_sont_retires(phrase):
    r = nettoyer(BON | {"arguments": [phrase, "Aucuns travaux chez vous."]})
    assert r["arguments"] == ["Aucuns travaux chez vous."] and r["retires"] == 1


def test_une_objection_sans_reponse_sure_disparait_entiere():
    r = nettoyer(BON | {"objections": [{"dit": "C'est trop beau.", "reponds": "Le gain est garanti."}, {"dit": "Et la nuit ?", "reponds": "Votre fournisseur prend le relais."}, "x", {"dit": 3}]})
    assert [o["dit"] for o in r["objections"]] == ["Et la nuit ?"]


@pytest.mark.parametrize("r", [None, {}, {"accroche": "x"}, {"arguments": "abc"}, []])
def test_reponse_illisible(r):
    assert nettoyer(r) is None


def test_la_consigne_porte_les_faits_et_le_format():
    t = js("R.consigne('- Fait test')")
    assert "- Fait test" in t and '"objections"' in t and "Vouvoiement" in t and "—" not in t
