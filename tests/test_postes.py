"""Le poste électrique probable : en suivant les lignes basse tension publiées par Enedis. Un indice, jamais une preuve."""
import json
import subprocess

import pytest

from prospection import config, postes

APP = config.RACINE / "app"
REGLES = config.charger()["postes"]


def reseau(lignes, points, **regles):
    return sorted((p, sorted(map(tuple, pts))) for p, pts in postes.reseau(lignes, points, REGLES | {"pas_m": 1000} | regles))


# Le réseau, en mètres

def test_deux_lignes_bout_a_bout_menent_au_meme_poste():
    r = reseau([[(0, 0), (100, 0)], [(100, .1), (200, 0)]], [(0, 3)])
    assert len(r) == 1 and r[0][0] == 0 and (200, 0) in r[0][1]


def test_un_branchement_au_milieu_d_une_ligne_compte():
    assert [p for p, _ in reseau([[(0, 0), (100, 0)], [(50, 0), (50, 80)]], [(0, 0)])] == [0]


def test_deux_lignes_qui_se_croisent_sans_se_toucher_par_un_bout_restent_separees():
    assert [p for p, _ in reseau([[(0, 0), (100, 0)], [(50, -50), (50, 50)]], [(0, 0), (50, 50)])] == [0, 1]


def test_sans_poste_ou_avec_deux_on_ne_tranche_pas():
    r = reseau([[(0, 0), (100, 0)], [(0, 500), (100, 500)]], [(0, 0), (100, 0)])
    assert [(p, len(pts)) for p, pts in r] == [(-1, 4)]


def test_deux_departs_du_meme_poste_se_rejoignent():
    r = reseau([[(1, 0), (100, 0)], [(-1, 0), (-100, 0)]], [(0, 0)], jonction_m=.3)
    assert [p for p, _ in r] == [0] and len(r[0][1]) == 4


def test_une_longue_ligne_est_jalonnee():
    [(_, pts)] = reseau([[(0, 0), (100, 0)]], [(0, 0)], pas_m=25)
    assert pts == [(0, 0), (25, 0), (50, 0), (75, 0), (100, 0)]


def test_le_fichier_est_court_et_se_relit():
    f = postes.fichier([(3, [(0, 0), (1000, 2000), (1004, 2004)]), (-1, [(500, 500)])], lambda x, y: (x / 1000, y / 1000), REGLES, "2026-07-03")
    assert f["postes"] == [[-1, 50, 50], [3, 0, 0, 100, 200]], "au pas de 10 m, sans doublon, chaque point écrit en écart au précédent"
    assert f["date"] == "2026-07-03" and f["distance_m"] == REGLES["distance_m"] and f["centrale_max_kw"] == 250


# Dans la page

def js(expression, **valeurs):
    code = (f"const Po = require({json.dumps(str(APP / 'postes.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


BRUT = {"distance_m": 60, "marge_m": 10, "centrale_max_kw": 250, "date": "2026-07-03", "postes": [[1, 0, 0, 5, 0], [2, 0, 40, 5, 0], [-1, 0, 80]]}


@pytest.mark.parametrize("x, y, poste", [(0, 0, 1), (.05, .02, 1), (0, .4, 2), (0, .1, None), (0, .8, None), (9, 9, None)])
def test_le_poste_d_un_point(x, y, poste):
    assert js("Po(v.b).trouver(v.x, v.y)", b=BRUT, x=x, y=y) == poste


def test_entre_deux_postes_on_ne_tranche_pas():
    b = BRUT | {"postes": [[1, 0, 0], [2, 0, 8]]}
    assert js("[0, .02, .04, .08].map(y => Po(v.b).trouver(0, y))", b=b) == [1, 1, None, 2]


def voisin(cle, x=0, y=0, **champs):
    return {"cle": cle, "x": x, "y": y, "precision": "numéro", "contrat": {"cle": "moyen"}, "etat": "recruter"} | champs


def memes(l, **c):
    return js("Po(v.b).memes(v.c, v.l)", b=BRUT, c={"id": "c", "kw": 100, "x": 0, "y": 0, "localisation": "toit détecté"} | c, l=l)


def test_les_voisins_du_meme_poste():
    r = memes([voisin("a"), voisin("b", y=.4), voisin("c", precision="rue"), voisin("d", x=None), voisin("e", contrat={"cle": "gros"}), voisin("f", etat="refus"), voisin("g", etat="prix")])
    assert [(m["cle"], m["sur"]) for m in r] == [("a", True), ("c", False), ("g", True)], "la haute tension et ceux qui refusent n'y sont pas"


def test_pas_de_poste_pour_une_grosse_centrale_ni_une_centrale_perdue():
    assert memes([voisin("a")], kw=400) is None and memes([voisin("a")], localisation="à localiser") is None and memes([voisin("a")], y=9) is None
    assert memes([]) == []
