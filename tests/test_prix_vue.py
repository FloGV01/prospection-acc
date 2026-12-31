"""Régler le prix d'un voisin : un pour l'hiver, un pour l'été. Et l'écran du plan en trois scénarios. Chiffres inventés."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def vue(corps, **v):
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), V = R('prix-vue'), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


V = {"cle": "a", "etat": "recruter", "haut": [70, 80, 95], "accise": 0, "paye_saisons": [120.6, 66.8], "saisons": [108.4, 60.2], "hiver": .25, "gestion": 66, "recu_kwh": 100_000}


def test_les_prix_partent_de_ce_qui_est_propose():
    assert vue("return V.actuels(v.v);", v=V) == [108, 60]
    assert vue("return V.actuels(v.v, { hiver: 90, ete: 41.5 });", v=V) == [90, 41.5]
    sorti = {k: x for k, x in V.items() if k != "saisons"}
    assert vue("return V.actuels(v.v);", v=sorti) == [109, 60]        # sans prix proposé : 10 % de moins que ce qu'il paie


def test_un_curseur_ne_depasse_pas_ce_que_paie_le_voisin():
    assert vue("return [V.borner(v.v, 0, 500), V.borner(v.v, 1, 500), V.borner(v.v, 1, 55.4)];", v=V) == [120, 66, 55]


def test_deux_curseurs_un_par_saison():
    h = vue("return V.curseurs(v.v, [108, 60], 'recruter');", v=V)
    assert h.count('type="range"') == 2 and "novembre à mars" in h and "avril à octobre" in h and "Il paie 121 €, estimé" in h
    assert "estimé" not in vue("return V.curseurs({ ...v.v, paye: 80 }, [108, 60]);", v=V) and "taxe comprise" in vue("return V.curseurs({ ...v.v, accise: 5 }, [108, 60]);", v=V)
    assert not re.search("—|NaN|undefined|null", h)


def test_le_bilan_dit_qui_gagne_quoi():
    h = vue("return V.bilan(12345, -200);").replace("\u202f", " ").replace("\xa0", " ")
    assert "12 300 €" in h or "12 345 €" in h
    assert "par an" in h and 'class="nb neg"' in h


@pytest.mark.parametrize("etat", ["recruter", "accord", "refus"])
def test_la_reponse_se_lit_sur_la_ligne(etat):
    assert vue("return V.REPONSE[v.e][1];", e=etat) == {"recruter": "à recruter", "accord": "d'accord", "refus": "refuse"}[etat]
