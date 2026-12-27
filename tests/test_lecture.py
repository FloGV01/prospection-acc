"""La facture lue par Claude : ce qui part, et ce que l'app accepte en retour. Factures inventées."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
TEXTE = """SARL EXEMPLE
12 RUE DES LILAS
01500 VILLE INVENTEE
Point de livraison 30001234567890
SIRET 123 456 789 00012
contact@exemple.fr 04 74 00 00 00
FR76 3000 4000 0500 0000 0000 123
Facture du 30/11/2026
Heures pleines hiver | 1 234 kWh | 0,1650 | 203,61
Heures creuses hiver | 800 kWh | 0,1200 | 96,00
Rue compris 12 kWh | 0,1"""


def js(corps, **valeurs):
    code = (f"const L = require({json.dumps(str(APP / 'lecture.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def prix(tranche="hph", texte="0,1650", unite="eur_kwh", kwh="1 234", montant="203,61"):
    return {"tranche": tranche, "prix": texte, "unite": unite, "kwh": kwh, "montant": montant}


def lu(texte=TEXTE, **r):
    rep = {"electricite": True, "comprend": [], "prix": [prix(), prix("hch", "0,1200", kwh="800", montant="96,00")], "heures": "22 h à 6 h", "date": "2026-11-30"} | r
    return js("return L.nettoyer(v.r, v.t, '2026-12-26');", r=rep, t=texte)


# Ce qui part

def test_les_numeros_et_adresses_ne_partent_pas():
    t = js("return L.masquer(v.t);", t=TEXTE)
    for secret in ("LILAS", "01500", "30001234567890", "00012", "contact@", "04 74", "FR76"):
        assert secret not in t
    assert "1 234 kWh | 0,1650 | 203,61" in t and "30/11/2026" in t and "Rue compris 12 kWh" in t


@pytest.mark.parametrize("secret", ["30 001 234 567 890", "123456789", "12345678900012", "+33 4 74 00 00 00", "PRM : 30001234567890"])
def test_autres_ecritures_masquees(secret):
    assert not any(m.isdigit() for m in js("return L.masquer(v.t);", t=f"x {secret} y"))


def test_consigne_porte_le_texte_et_les_regles():
    c = js("return L.consigne(v.t);", t="Heures pleines 0,1650")
    assert "Heures pleines 0,1650" in c and "recopie" in c.lower() and "acheminement" in c and "—" not in c
    assert "image" in js("return L.consigne('');").lower()


# Ce que l'app accepte

def test_deux_prix_verifies_par_le_montant():
    quatre = lu(prix=[prix(), prix("hch", "0,1200", kwh="800", montant="96,00"), prix("hpe", "0,1650"), prix("hce", "0,1200", kwh="800", montant="96,00")])
    assert quatre["saisie"]["sorte"] == "4" and quatre["saisie"]["prix"]["hph"] == "0,1650" and quatre["saisie"]["unite"] == "eur_kwh"
    assert [x["compte"] for x in quatre["lignes"]] == ["juste"] * 4 and quatre["saisie"]["date"] == "2026-11-30" and quatre["saisie"]["heures"] == "22 h à 6 h"


def test_hiver_seul_sur_la_facture():
    r = lu()
    assert r["saisie"]["sorte"] == "4" and set(r["saisie"]["prix"]) == {"hph", "hch"} and r["manque"] == ["hpe", "hce"]


def test_montant_faux_signale():
    assert lu(prix=[prix("unique", montant="20,36")])["lignes"][0]["compte"] == "faux"
    assert lu(prix=[prix("unique", kwh="", montant="")])["lignes"][0]["compte"] is None


def test_mauvaise_unite_se_voit_au_montant():
    r = lu(prix=[prix("unique", "16,50", "eur_mwh")], texte="16,50 1 234 kWh 203,61")
    assert r["lignes"][0]["compte"] == "faux"


def test_prix_absent_du_texte_retire():
    r = lu(prix=[prix(), prix("hch", "0,1300")])
    assert set(r["saisie"]["prix"]) == {"hph"} and r["retires"] == 1
    assert lu(prix=[prix("unique", "0,9")])["refus"]
    assert set(lu(texte="", prix=[prix("unique", "0,1300")])["saisie"]["prix"]) == {"unique"}          # une photo : pas de texte à comparer


@pytest.mark.parametrize("comprend, mot", [(["acheminement"], "acheminement"), (["taxes"], "taxes")])
def test_prix_qui_comprend_autre_chose_refuse(comprend, mot):
    assert mot in lu(comprend=comprend)["refus"]


@pytest.mark.parametrize("r", [None, [], {"prix": "x"}])
def test_reponse_illisible(r):
    assert js("return L.nettoyer(v.r, '', '2026-12-26');", r=r) is None


def test_pas_une_facture():
    assert "facture d'électricité" in lu(electricite=False)["refus"]
    assert lu(prix=[])["refus"]


def test_unites_melangees_ou_tranches_melees_refusees():
    assert lu(texte="", prix=[prix("hp"), prix("hc", "12", "cent_kwh")])["refus"]
    assert lu(texte="", prix=[prix("hp"), prix("hph")])["refus"]
    assert lu(texte="", prix=[prix("hp"), prix("hp", "0,2")])["refus"]


def test_date_et_heures_douteuses_laissees_vides():
    r = lu(date="2027-05-01", heures="la nuit <b>")
    assert r["saisie"]["date"] == "" and r["saisie"]["heures"] == ""


def test_fin_de_contrat_lue():
    assert lu(fin="2028-06-30")["fin"] == "2028-06-30" and "fin" not in lu(fin="bientôt")


# Le texte d'un PDF, remis en lignes

def test_lignes_du_pdf():
    items = [{"str": s, "transform": [1, 0, 0, 1, x, y], "width": w} for s, x, y, w in
             [("203,61", 300, 700.4, 30), ("Heures", 10, 700, 30), ("pleines", 43, 700, 30), ("0,1650", 200, 700, 30), ("Facture", 10, 740, 40), ("", 0, 0, 0)]]
    assert js("return L.lignes(v.i);", i=items) == "Facture\nHeures pleines | 0,1650 | 203,61"


@pytest.mark.parametrize("texte, sert", [("abc", False), (TEXTE, True), ("x" * 900, False)])
def test_texte_suffisant(texte, sert):
    assert js("return L.lisible(v.t);", t=texte) is sert


# Une photo, coupée en bandes pour rester lisible

def test_bandes_couvrent_l_image():
    b = js("return L.bandes(3000, 4000);")
    assert len(b) == 2 and b[0]["y"] == 0 and b[-1]["y"] + b[-1]["h"] == 4000 and b[1]["y"] < b[0]["h"]
    assert all(x["l"] * x["k"] ** 2 * x["h"] <= 1_200_001 for x in b)
    assert len(js("return L.bandes(800, 1000);")) == 1 and js("return L.bandes(800, 1000);")[0]["k"] == 1


def test_ligne_de_prix_sans_kwh_gardee():
    ligne = "12345 HPH | 0,1650 | 2036,93"
    assert js("return L.masquer(v.t);", t=ligne) == ligne
