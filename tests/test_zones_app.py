"""Zones dans l'app : laquelle s'ouvre, où sont ses fichiers, et ce qui vit dans une autre."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
PLAINE, COTIERE = "240100883", "240100610"
LISTE = [{"epci": PLAINE, "nom": "Plaine de l'Ain", "centrales": 103}, {"epci": COTIERE, "nom": "Côtière à Montluel", "centrales": 44}]


def js(expression, **v):
    charge = "".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in (("Z", "zones.js"), ("A", "affinage.js"), ("J", "projets.js")))
    code = charge + f"const v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify((() => {{ return {expression} }})() ?? null))"
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("voulue, attendue", [(COTIERE, COTIERE), (None, PLAINE), ("999999999", PLAINE), ("../x", PLAINE), (12, PLAINE)])
def test_la_zone_gardee_ou_la_premiere(voulue, attendue):
    assert js("Z.lire(v.l, v.z)", l=LISTE, z=voulue)["epci"] == attendue


def test_aucune_zone():
    assert js("Z.lire([], 'x')") is None


def test_un_dossier_n_accepte_qu_un_code():
    assert js("Z.dossier(v.z)", z=COTIERE) == f"donnees/zones/{COTIERE}/"
    assert js("['../x', '', null, '24010061', '240100610/..'].map(z => { try { return Z.dossier(z); } catch { return 'refus'; } })") == ["refus"] * 5


# Ce qui vit dans une autre zone

CLES = {PLAINE: {"centrales": ["17W1"], "voisins": ["aaa"]}, COTIERE: {"centrales": ["17W2"], "voisins": ["aaa", "bbb"]}}


def ailleurs(ici=PLAINE, cles=CLES, nouvelles=None, liste=LISTE):
    return js("(() => { const a = Z.ailleurs(v.l, v.i, v.c, v.n); return [a.pret, a.zone('17W1'), a.zone('17W2'), a.zone('Nabcd'), a.zone('perdue'), a.voisin('aaa'), a.voisin('bbb'), a.voisin('ccc')]; })()",
              l=liste, i=ici, c=cles, n=nouvelles or {})


def test_une_centrale_d_une_autre_zone_est_retrouvee():
    assert ailleurs() == [True, None, COTIERE, None, None, True, True, False]
    assert ailleurs(ici=COTIERE)[1:3] == [PLAINE, None]


def test_une_centrale_ajoutee_a_la_main_connait_sa_zone():
    assert ailleurs(nouvelles={"Nabcd": {"zone": COTIERE}})[3] == COTIERE
    assert ailleurs(nouvelles={"Nabcd": {"nom": "d'avant les zones"}})[3] is None      # elle est dans la Plaine de l'Ain
    assert ailleurs(ici=COTIERE, nouvelles={"Nabcd": {"nom": "d'avant les zones"}})[3] == PLAINE


def test_tant_que_les_autres_zones_ne_sont_pas_lues_rien_n_est_dit_perdu():
    pret, *_, perdue, a, _, c = ailleurs(cles={PLAINE: CLES[PLAINE]})
    assert (pret, perdue, a, c) == (False, "", True, True)      # "" : ailleurs, sans savoir où


def test_une_seule_zone_se_comporte_comme_avant():
    assert ailleurs(liste=LISTE[:1], cles={})[:5] == [True, None, None, None, None]


def test_un_accord_dans_une_autre_zone_engage_le_voisin():
    a = {"17W2": {"choix": {"aaa": {"etat": "accord"}}}, "17W1": {"choix": {"aaa": {"etat": "accord"}, "loin": {"etat": "accord"}}}, "perdue": {"choix": {"aaa": {"etat": "accord"}}}}
    assert js("A.engagements(v.a, new Map([['17W1', new Set(['aaa'])], ['17W2', null]]))", a=a) == {"aaa": ["17W2", "17W1"]}


# Un projet connaît sa zone

@pytest.mark.parametrize("zone, attendue", [(None, PLAINE), (COTIERE, COTIERE), ("../a", PLAINE), (3, PLAINE)])
def test_un_projet_a_une_zone(zone, attendue):
    assert js("J.lire({ nom: 'Balan', centrale: '17W2', zone: v.z })", z=zone)["zone"] == attendue


def test_la_zone_se_garde_a_la_creation_et_a_la_copie():
    cree = js("J.creer('Pabcd1234', { nom: 'Balan', centrale: '17W2', zone: v.z }, {}, {}, null)", z=COTIERE)
    assert cree["j_Pabcd1234_zone"] == {"valeur": COTIERE}
    assert js("Object.entries(v.l).every(([k, d]) => A.ligneValide(k, d))", l=cree)
    projet = js("A.depuisLignes(v.l).projets.Pabcd1234", l=cree)
    assert js("J.dupliquer('Pzzzz9999', v.p, 'Copie')", p=projet)["j_Pzzzz9999_zone"] == {"valeur": COTIERE}


# La page

def test_aucun_nom_de_zone_ecrit_en_dur_dans_la_page():
    for f in ("index.html", "app.js", "assistant.js", "zones.js"):
        texte = (APP / f).read_text()
        assert not re.search(r"Plaine de l|dans l'Ain", texte), f


def test_les_donnees_se_lisent_par_zone():
    assert not re.search(r'"donnees/"', (APP / "app.js").read_text())
    scripts = re.findall(r'src="([\w.-]+\.js)"', (APP / "index.html").read_text())
    assert scripts.index("zones.js") < scripts.index("projets.js")
