"""La tournée : les voisins à voir, rue par rue, en partant de la centrale."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(expression, **valeurs):
    code = (f"const T = require({json.dumps(str(APP / 'tournee.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("adresse, numero, rue", [
    ("12 RUE DU PORT", "12", "RUE DU PORT"), ("12 BIS RUE DU PORT", "12 bis", "RUE DU PORT"), ("12B RUE DU PORT", "12 b", "RUE DU PORT"), ("6-8 AVENUE FOCH", "6-8", "AVENUE FOCH"),
    ("RUE DU 8 MAI 1945", "", "RUE DU 8 MAI 1945"), ("8 RUE DU 8 MAI 1945", "8", "RUE DU 8 MAI 1945"), ("ZA LES BLACHES", "", "ZA LES BLACHES"), ("", "", ""), ("0005 RUE X", "5", "RUE X"),
    ("12 T RUE DU PORT", "12 t", "RUE DU PORT"), ("3 A", "3", "A"),
    ("7 RUE DES FRERES SALVEZ 01500 AMBERIEU-EN-BUGEY", "7", "RUE DES FRERES SALVEZ"), ("ZA EN POINT BOEUF 10 RUE DES FRERES SALVEZ 01500 AMBERIEU-EN-BUGEY", "10", "RUE DES FRERES SALVEZ"),
    ("PARC INDUSTRIEL DE LA PLAINE DE L'AIN ALL DES CHENES BAT E 01150 SAINT-VULBAS", "", "ALLEE DES CHENES"), ("ZI DE LA PLAINE (PORTE DROITE 1085 ALLEE DES CHENES 01150 SAINT-VULBAS", "1085", "ALLEE DES CHENES"),
    ("AVENUE DES BERGERIES 80 ALLEE FIGUE ET LIEVRE 01150 SAINT-VULBAS", "80", "ALLEE FIGUE ET LIEVRE"), ("EN PRAGNAT NORD 01500 AMBERIEU-EN-BUGEY", "", "EN PRAGNAT NORD"), ("5 AV. FOCH", "5", "AVENUE FOCH"), ("RUE DES CHENES -", "", "RUE DES CHENES"), ("464, ZONE INDUSTRIELLE", "464", "ZONE INDUSTRIELLE")])
def test_couper_une_adresse(adresse, numero, rue):
    assert js("T.couper(v.a)", a=adresse) == {"numero": numero, "rue": rue}


def voisin(cle, adresse, x=0, y=0, commune="Blyes"):
    return {"cle": cle, "adresse": adresse, "commune": commune, "x": x, "y": y}


def test_une_rue_ne_se_fait_qu_une_fois_et_dans_l_ordre_des_numeros():
    l = [voisin("a", "20 RUE DU PORT", 1), voisin("b", "3 rue du Port", 1.1), voisin("c", "1 RUE HAUTE", .1), voisin("d", "RUE DU PORT", 1), voisin("e", "100 RUE DU PORT", 1)]
    t = js("T.grouper(v.l, { x: 0, y: 0 })", l=l)
    assert [(e["rue"], [x["cle"] for x in e["voisins"]]) for e in t] == [("RUE HAUTE", ["c"]), ("RUE DU PORT", ["b", "a", "e", "d"])]


def test_la_meme_rue_dans_deux_communes_fait_deux_arrets():
    t = js("T.grouper(v.l, { x: 0, y: 0 })", l=[voisin("a", "1 RUE HAUTE", 1), voisin("b", "2 RUE HAUTE", 5, commune="Lagnieu")])
    assert [(e["commune"], round(e["km"], 1)) for e in t] == [("Blyes", 1), ("Lagnieu", 4)], "la distance part de l'arrêt d'avant"


def test_on_va_toujours_au_plus_proche():
    l = [voisin("loin", "1 RUE C", 3), voisin("pres", "1 RUE A", 1), voisin("milieu", "1 RUE B", 2)]
    assert [e["voisins"][0]["cle"] for e in js("T.grouper(v.l, { x: 0, y: 0 })", l=l)] == ["pres", "milieu", "loin"]


def test_sans_adresse_a_la_fin():
    l = [{"cle": "x", "adresse": "", "commune": ""}, voisin("a", "1 RUE A", 1)]
    t = js("T.grouper(v.l, { x: 0, y: 0 })", l=l)
    assert [e["voisins"][0]["cle"] for e in t] == ["a", "x"] and t[1]["rue"] == "" and t[1]["km"] is None and t[1]["lien"] is None


def test_le_lien_mene_a_la_rue_pas_a_l_entreprise():
    t = js("T.grouper(v.l, { x: 0, y: 0 })", l=[voisin("a", "3 RUE DE L'ÉTANG & CO", 1) | {"nom": "Secret SA"}])
    assert t[0]["lien"] == "https://www.google.com/maps/dir/?api=1&destination=3%20RUE%20DE%20L'%C3%89TANG%20%26%20CO%2C%20Blyes" and "Secret" not in t[0]["lien"]
