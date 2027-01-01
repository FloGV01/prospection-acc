"""La batterie commune : puissance toujours consommée et simulation de l'énergie, au quart d'heure."""
import json
import subprocess

import numpy as np
import pytest
from pytest import approx

from prospection import app, config
from prospection.calendrier import Calendrier

MOTEUR = config.RACINE / "app" / "moteur.js"
CAL = Calendrier(2025)
NUIT = np.ones((12, 3, 96))
NUIT[:, :, :12] = 0.2
FORMES = {"PLAT": np.ones((12, 3, 96)), "NUIT": NUIT}
# Soleil de 12 h à 13 h : quatre quarts d'heure par jour.
MIDI = ((CAL.quart >= 48) & (CAL.quart < 52)).astype(float)


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("batterie") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [MIDI])))
    return f


def js(corps, brut, **valeurs):
    """Exécute le corps avec le moteur sous le nom M et les valeurs sous v."""
    code = (f"const M = require({json.dumps(str(MOTEUR))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh, forme="PLAT"):
    return {"cle": cle, "forme": forme, "kwh_an": kwh}


def batterie(kw, chez=None):
    """Une batterie de 2 h, à la centrale si chez est absent."""
    return {"kw": kw, "kwh": 2 * kw} | ({"voisin": chez} if chez else {})


def stocker(brut, kwh_an, voisins, batteries):
    return js("return M.stocker(v.c, v.l, v.b);", brut, c={"production": 0, "kwh_an": kwh_an}, l=voisins, b=batteries)


def test_le_talon(brut):
    assert js("return [M.talon({ forme: 'PLAT', kwh_an: 350400 }), M.talon({ forme: 'NUIT', kwh_an: 350400 })];", brut) == approx([40, 8.8889], rel=1e-4)


def test_le_talon_garde_chaque_centile(brut):
    r = js("const a = { forme: 'NUIT', kwh_an: 350400 }; return [M.talon(a), M.talon(a, 50), M.talon(a), M.talon({ ...a, kwh_an: 175200 })];", brut)
    assert r == approx([8.8889, 44.4444, 8.8889, 4.4444], rel=1e-4)


@pytest.mark.parametrize("chez_voisin", [False, True])
def test_stocker_a_la_main(brut, chez_voisin):
    r = stocker(brut, 146_000, [voisin("a", 350_400)], [batterie(100, "a" if chez_voisin else None)])
    assert r["surplus_kwh"] == approx(131_400, rel=1e-4)
    assert r["charge"] == approx([36_500], rel=1e-4)
    assert r["rendu"] == approx([31_025], rel=1e-4)


def test_deux_batteries_chargent_au_prorata(brut):
    r = stocker(brut, 43_800, [voisin("a", 350_400)], [batterie(100), batterie(50, "a")])
    assert r["surplus_kwh"] == approx(29_200, rel=1e-4)
    assert r["charge"] == approx([19_466.67, 9_733.33], rel=1e-4)
    assert r["rendu"] == approx([16_546.67, 8_273.33], rel=1e-4)


def test_chez_un_voisin_elle_ne_rend_pas_plus_que_sa_consommation(brut):
    voisins = [voisin("a", 8_760), voisin("b", 341_640)]
    r = stocker(brut, 146_000, voisins, [batterie(100, "a")])
    assert r["surplus_kwh"] == approx(131_400, rel=1e-4)
    assert r["charge"] == approx([10_066.34], rel=1e-4)
    assert r["rendu"] == approx([8_383], rel=1e-4)
    r = stocker(brut, 146_000, voisins, [batterie(100)])
    assert (r["charge"], r["rendu"]) == (approx([36_500], rel=1e-4), approx([31_025], rel=1e-4))


def test_sans_batterie_seul_le_surplus(brut):
    r = stocker(brut, 146_000, [voisin("a", 350_400)], [])
    assert (r["surplus_kwh"], r["charge"], r["rendu"]) == (approx(131_400, rel=1e-4), [], [])


def test_l_energie_se_conserve(brut):
    alea = np.random.default_rng(7)
    voisins = [voisin(k, float(alea.uniform(5_000, 400_000)), f) for k, f in zip("abc", ("PLAT", "NUIT", "PLAT"))]
    batteries = [batterie(float(alea.uniform(100, 1000)), chez) for chez in (None, "a", "b", "c")]
    production = float(alea.uniform(200_000, 900_000))
    r = js("return [M.stocker(v.c, v.l, v.b), M.partage(v.c, v.l).total_kwh];", brut, c={"production": 0, "kwh_an": production}, l=voisins, b=batteries)
    s, direct = r
    charge, rendu = sum(s["charge"]), sum(s["rendu"])
    assert 0 < rendu <= charge * 0.85 + 1e-6 and charge <= s["surplus_kwh"]
    for x, y in zip(s["charge"], s["rendu"]):
        assert y <= x * 0.85 + 1e-6
    assert s["surplus_kwh"] == approx(production - direct, rel=1e-9)
    assert direct + rendu <= min(production, sum(v["kwh_an"] for v in voisins))
