"""La fiche en trois onglets : l'en-tête qui reste, et ce que range chaque onglet."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(corps, **v):
    code = (f"const O = require({json.dumps(str(APP / 'onglets.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(String((() => {{ {corps} }})()).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def e(**plus):
    return {"verdict": "interessant", "total_kwh": 2_607_000, "accords": 0, "rangs": [{}] * 16, "euros": {"prod": [-1500, 16642, 33000]}, "cas": [{}]} | plus


def texte(**plus):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", js("return O.bref(v.e);", e=e(**plus))))


def test_l_en_tete_dit_l_essentiel():
    t = texte()
    assert "Intéressant" in t and "2 607 MWh" in t and "0 sur 16" in t and "estimé" in t


@pytest.mark.parametrize("plus, mot", [({"verdict": "creuser"}, "À creuser"), ({"verdict": "non"}, "Pas intéressant"), ({"accords": 3}, "3 sur 16"), ({"rangs": [], "total_kwh": 0}, "Aucun voisin")])
def test_l_en_tete_suit_la_fiche(plus, mot):
    assert mot in texte(**plus)


def test_chaque_onglet_a_son_panneau():
    h = js("return O.panneaux({ recruter: '<p>R</p>', prix: '<p>P</p>', centrale: '<p>C</p>' }, 'prix');")
    assert h.count('role="tabpanel"') == 3 and h.count(" hidden") == 2
    for cle in ("recruter", "prix", "centrale"):
        assert f'id="onglet-{cle}"' in h and f'aria-labelledby="o-{cle}"' in h
    assert re.search(r'id="onglet-prix"[^>]*>', h).group(0).count("hidden") == 0


def test_un_onglet_inconnu_ouvre_le_premier():
    assert js("return O.lire('zzz') + O.lire('prix') + O.lire();") == "recruterprixrecruter"
    assert json.loads(js("return JSON.stringify(O.NOMS);")) == [["recruter", "Recruter"], ["prix", "Prix et BP"], ["centrale", "Centrale"]]


def test_la_page_charge_les_onglets_avant_la_fiche():
    page = (APP / "index.html").read_text()
    assert page.index('src="onglets.js"') < page.index('src="fiche.js"') and 'id="onglets"' in page and 'id="bref"' in page


def test_chaque_identifiant_est_unique_dans_la_page():
    ids = re.findall(r'\bid="([^"]+)"', (APP / "index.html").read_text())
    assert len(ids) == len(set(ids))


def test_les_onglets_ne_prennent_le_nom_de_rien_d_autre():
    """Un nom déjà pris casse l'autre élément en silence : la flèche de retour et le panneau des prix y sont passés."""
    pris = set(re.findall(r'\bid="([^"]+)"', (APP / "index.html").read_text()))
    miens = re.findall(r'(?:id|aria-labelledby)="([^"]+)"', js("return O.panneaux({}, 'prix');"))
    assert len(set(miens)) == 6 and not pris & set(miens)
    fiche = (APP / "fiche.js").read_text()
    assert not pris & set(re.findall(r'\bid="([a-z-]+)"', fiche))
