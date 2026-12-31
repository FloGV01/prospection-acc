"""Le périmètre d'une boucle : les cinq cas de l'arrêté, selon les communes et les participants."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
REGLES = config.charger()["perimetre"]


def js(corps, **v):
    code = f"const P = require({json.dumps(str(APP / 'perimetre.js'))}), v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null));"
    r = subprocess.run(["node", "-e", code], input=json.dumps({"regles": REGLES} | v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def cas(*participants):
    return {c["cle"]: c for c in js("return P.cas(v.l, v.regles);", l=list(participants))}


def centrale(x=0, kw=400, jusqua=20, **plus):
    return {"x": x, "y": 0, "kw": kw, "jusqua": jusqua} | plus


def voisin(x, jusqua=20, **plus):
    return {"x": x, "y": 0, "jusqua": jusqua} | plus


@pytest.mark.parametrize("km, permis", [(1.99, "oui"), (2.01, "non")])
def test_deux_kilometres_par_defaut(km, permis):
    c = cas(centrale(jusqua=2), voisin(km, 2))["defaut"]
    assert c["permis"] == permis and c["km"] == 2 and not c["derogation"]


def test_la_distance_se_compte_entre_les_plus_eloignes():
    assert cas(centrale(0), voisin(-1.5), voisin(1.5))["defaut"]["permis"] == "non"      # chacun à 1,5 km de la centrale, mais 3 km entre eux


def test_une_seule_commune_dense_interdit_dix_et_vingt():
    c = cas(centrale(), voisin(1), voisin(1.2, 2))
    assert c["periurbain"]["permis"] == c["rural"]["permis"] == "non" and "urbaine" in c["rural"]["raison"]
    c = cas(centrale(), voisin(8, 10))
    assert c["periurbain"]["permis"] == "oui" and c["periurbain"]["derogation"] and c["rural"]["permis"] == "non"


def test_des_secours_permettent_vingt_kilometres_sans_derogation():
    c = cas(centrale(jusqua=2), voisin(15, 2, statut="pompiers"))["pompiers"]
    assert c["permis"] == "oui" and c["km"] == 20 and not c["derogation"]
    assert cas(centrale(jusqua=2), voisin(15, 2))["pompiers"]["permis"] == "non"


@pytest.mark.parametrize("kw, permis", [(4999, "oui"), (5000, "non")])
def test_moins_de_cinq_megawatts(kw, permis):      # la règle dit « inférieure à 5 MW »
    c = cas(centrale(kw=kw - 1000), centrale(kw=1000), voisin(1))
    assert {c[k]["permis"] for k in ("defaut", "periurbain", "rural")} == {permis}


def test_l_intercommunalite_demande_une_commune_et_que_des_publics():
    ville, ecole = voisin(5, statut="commune", epci="A"), voisin(6, statut="public", epci="A")
    c = cas(centrale(kw=9999, statut="public", epci="A"), ville, ecole)["epci"]
    assert c["permis"] == "oui" and c["derogation"] and c["max_kw"] == 10000
    assert cas(centrale(kw=10000, statut="public"), ville)["epci"]["permis"] == "non"
    assert cas(centrale(statut="public"), ecole)["epci"]["permis"] == "non"      # aucune commune
    assert cas(centrale(statut="public"), ville, voisin(1, statut="prive"))["epci"]["permis"] == "non"


def test_l_intercommunalite_garde_tout_le_monde_sur_son_territoire():
    """Article 1 bis : les points sont « exclusivement » dans l'intercommunalité de la commune qui participe."""
    ville = voisin(5, statut="commune", epci="A")
    c = cas(centrale(statut="public", epci="A"), ville, voisin(6, statut="public", epci="B"))["epci"]
    assert c["permis"] == "non" and "hors" in c["raison"]
    assert cas(centrale(statut="public"), ville)["epci"]["permis"] == "à confirmer"      # territoire inconnu


def test_un_statut_inconnu_reste_a_confirmer():
    c = cas(centrale(), voisin(5, statut="commune"))["epci"]
    assert c["permis"] == "à confirmer" and "1" in c["raison"]


def test_ajouter_un_producteur_dit_pourquoi_c_est_non():
    ici = [centrale(0, 3000)]
    def peut(x, km=2, jusqua=20, **plus):
        return js("return P.peut(v.ici, v.x, v.km, v.regles);", ici=ici, x=centrale(x, jusqua=jusqua, **plus), km=km)
    assert peut(1.5) is None
    assert "2,4 km" in peut(2.4) and peut(2.4, 10) is None
    assert "5 MW" in peut(1, kw=2000)
    assert "urbaine" in peut(5, 10, jusqua=2)
    assert "localiser" in peut(1, perdue=True)
