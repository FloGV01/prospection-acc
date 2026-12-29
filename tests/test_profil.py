"""La fiche d'un voisin : sa journée face à la centrale, ses mois, son week-end, et ce qui reste à lui demander."""
import json
import re
import subprocess

import pytest
from test_moteur import CAL, CENTRALE, P, VOISINS, brut, charge  # noqa: F401
from test_moteur import js as moteur

from prospection import config

PROFIL = config.RACINE / "app" / "profil.js"


def js(expression, **v):
    r = subprocess.run(["node", "-e", f"const F = require({json.dumps(str(PROFIL))}), v = {json.dumps(v)}; process.stdout.write(JSON.stringify({expression}))"],
                       capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def plat(semaine, weekend):
    """Quatre saisons, semaine puis week-end, à puissance constante."""
    return [[[semaine] * 96, [weekend] * 96] for _ in range(4)]


def test_mois_du_voisin_comme_le_partage(brut):
    v = VOISINS[1]
    r = moteur(brut, "return [M.mois(v.c, v.l, v.v), M.partage(v.c, v.l).par[v.v.cle]];", c=CENTRALE, l=VOISINS, v=v)
    m, recu = r
    seul, tous = charge(v), sum(charge(x) for x in VOISINS)
    for i in range(12):
        choix = CAL.mois == i
        assert m["besoin"][i] == pytest.approx(seul[choix].sum(), rel=1e-3)
        assert m["solaire"][i] == pytest.approx((seul * (P.clip(max=tous) / tous))[choix].sum(), rel=1e-3)
    assert sum(m["besoin"]) == pytest.approx(v["kwh_an"], rel=1e-6) and sum(m["solaire"]) == pytest.approx(recu, rel=1e-6)


def test_jour_type_d_une_activite(brut):
    j = moteur(brut, "return M.jourType('F2');")
    u = charge(VOISINS[1])
    moyenne = [u[(CAL.type_jour == 0) & (CAL.quart == q)].mean() for q in range(96)]
    assert max(j) == 1 and j == pytest.approx([x / max(moyenne) for x in moyenne], rel=1e-3)


@pytest.mark.parametrize("semaine, weekend, dit", [
    (100, 50, "50 % de moins"), (100, 130, "30 % de plus"), (100, 95, ""), (0, 0, ""),
])
def test_week_end_dit_seulement_s_il_change(semaine, weekend, dit):
    h = js("F.weekend(v.s)", s=plat(semaine, weekend))
    assert dit in h and bool(h) == bool(dit)


def test_journee_montre_les_deux_courbes_et_leurs_kw():
    d = {"s": plat(80, 40), "p": plat(100, 100)}
    h = js("F.journee(v.d, 2, 0)", d=d)
    assert h.count("<path") >= 3 and "jusqu'à 80 kW" in h and "jusqu'à 100 kW" in h and "aria-label" in h
    assert "jusqu'à 40 kW" in js("F.journee(v.d, 2, 1)", d=d)
    assert "à 12 h 15" in js("F.legende(v.d, 2, 0, 49)", d=d)


def test_petit_voisin_reste_lisible_sous_une_grosse_centrale():
    d = {"s": plat(5, 5), "p": plat(2000, 2000)}
    h = js("F.journee(v.d, 2, 0)", d=d)
    y = min(float(y) for y in re.findall(r"[ML][\d.]+ ([\d.]+)", h.split('class="lui"')[1].split("/>")[0]))
    assert y < 60 and "jusqu'à 2 000 kW" in h.replace("\u202f", " ").replace("\u00a0", " ")


def test_meme_echelle_ete_et_hiver():
    d = {"s": plat(10, 10), "p": plat(10, 10)}
    d["s"][0][0] = [100] * 96
    trait = lambda s: js("F.journee(v.d, v.s, 0)", d=d, s=s).split('class="lui"')[1].split("/>")[0]
    assert trait(0) != trait(2)


def test_mois_par_mois():
    h = js("F.mois(v.m)", m={"besoin": [100] * 11 + [200], "solaire": [50] * 11 + [20]})
    assert h.count("<i style") == 12 and "height:50%" in h and "height:100%" in h and "Décembre" in h


def test_mini_courbe_sans_texte():
    h = js("F.mini([...Array(96)].map((_, i) => i / 95), [...Array(96)].map(() => 1))")
    assert h.startswith("<svg") and h.count("<path") == 2 and 'aria-hidden="true"' in h


@pytest.mark.parametrize("champs, dit", [
    ({"courbe": {}, "source": "mesuré sur sa courbe"}, "Sa vraie courbe"),
    ({"confiance": "A", "source": "mesuré"}, "Total mesuré, forme type"),
    ({"confiance": "D", "source": "estimé"}, "Total et forme estimés"),
    ({"confiance": "D", "source": "confirmé par toi"}, "Total donné par toi, forme type"),
])
def test_origine_de_la_courbe_toujours_dite(champs, dit):
    assert dit in js("F.origine(v.v)", v={"confiance": "C"} | champs)


def test_charge_avant_la_fiche():
    page = (config.RACINE / "app" / "index.html").read_text()
    assert page.index('src="calculs.js"') < page.index('src="profil.js"') < page.index('src="fiche.js"')
