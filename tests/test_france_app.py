"""La carte de France dans l'app : trier, filtrer, dire l'état d'une centrale, demander une étude."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(expression, **v):
    charge = "".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in (("F", "france.js"), ("A", "affinage.js")))
    code = charge + f"const v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify((() => {{ return {expression} }})() ?? null))"
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DEP = {"communes": {"01047": ["Blyes", "240100883", 789.1, 630.2, 110586, True], "01999": ["Évosges", "240100883", 800.0, 620.0, None, True], "01500": ["Seule", None, None, None, 50, False]},
       "epcis": {"240100883": "CC de la Plaine de l'Ain"},
       "lignes": [["17W3", None, "01999", 200, 2020, 220, "registre", None, "inconnu"], ["17W1", "CENTRALE DES ESSAIS", "01047", 9000, 2020, 9500, "registre", 9500, "ok"],
                  ["17W6", "SEM DES PLAINES", "01047", 300, 2020, 300, "registre", None, "hors_enedis"], ["17W2", None, "01047", 100, None, 110, "estimé", 110, "ok"],
                  ["17W8", None, "01047", 2540, 2022, 3156, "estimé", None, "sans_injection"], ["17W7", None, "01047", 12000, None, 13000, "registre", None, "rte"], ["17W5", "SARL DU TOIT", "01500", 5000, 2021, 5500, "registre", 50, "ok"]]}


def ids(filtre="{}"):
    return js(f"F.trier(F.lire(v.d), {filtre}).map(l => l.id)", d=DEP)


def test_les_meilleures_d_abord_puis_inconnues_puis_hors_enedis():
    assert ids() == ["17W1", "17W2", "17W5", "17W8", "17W3", "17W6", "17W7"]


def test_une_ligne_connait_sa_commune_et_son_intercommunalite():
    l = js("F.lire(v.d)[1]", d=DEP)
    assert (l["commune"], l["epci"], l["interco"], l["autour"], l["mwh"], l["potentiel"]) == ("Blyes", "240100883", "CC de la Plaine de l'Ain", 110586, 9500, 9500)


@pytest.mark.parametrize("filtre, attendu", [
    ("{max_kw: 5000}", ["17W2", "17W8", "17W3", "17W6"]),      # 5 000 kW pile : hors plafond, la règle dit « moins de 5 MW »
    ("{min_kw: 5000}", ["17W1", "17W5", "17W7"]), ("{commune: 'evos'}", ["17W3"]), ("{commune: 'ESSAIS'}", ["17W1"]), ("{commune: 'zzz'}", []), ("{insee: ['01999']}", ["17W3"])])
def test_les_filtres(filtre, attendu):
    assert ids(filtre) == attendu


def test_l_etat_se_dit_sans_dire_ineligible_a_tort():
    dit = js("Object.fromEntries(F.lire(v.d).map(l => [l.id, F.mention(l, 5000)]))", d=DEP)
    assert dit["17W6"] == "Hors Enedis, non étudiée" and dit["17W7"] == "Réseau de transport : inéligible"
    assert dit["17W3"] == "Consommation autour inconnue" and dit["17W2"] == "" and "5 MW" in dit["17W1"] and "5 MW" in dit["17W5"]
    assert dit["17W8"].startswith("Aucune injection au registre")
    assert not [d for i, d in dit.items() if i != "17W7" and "inéligible" in d]


def test_un_total_incomplet_ou_un_surplus_se_disent():
    l = js("F.lire(v.d).map(l => ({ id: l.id, plus: F.auMoins(l), surplus: F.surplus(l, 700) }))", d=DEP | {"lignes": DEP["lignes"] + [["17WC", None, "01047", 200000, 2020, 111000, "registre", 110586, "ok"]]})
    l = {x["id"]: x for x in l}
    assert l["17WC"] == {"id": "17WC", "plus": True, "surplus": True}      # plafonné par une consommation incomplète, et 555 kWh par kW
    assert l["17W1"] == {"id": "17W1", "plus": False, "surplus": False} and l["17W5"]["plus"] is False and l["17W2"]["surplus"] is False


def test_cinq_classes_de_couleur():
    c = js("F.classes(v.n)", n=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    assert c == [20, 40, 60, 80, 100] and js("[1, 20, 21, 100].map(n => F.classe(n, v.c))", c=c) == [0, 0, 1, 4]
    assert js("F.classes([7, 7])") == [7] and js("F.classes([])") == []


# La demande d'étude

def test_une_demande_porte_sur_l_intercommunalite():
    d = js("F.demande('240100883', '17W1')")
    assert d == {"z_240100883_demande": {"valeur": {"centrales": ["17W1"]}}}
    assert js("A.ligneValide('z_240100883_demande', v.d.z_240100883_demande)", d=d) is True
    assert js("[A.ligneValide('z_x_demande', {valeur: 1}), A.ligneValide('z_240100883_autre', {valeur: 1})]") == [False, False]


def test_une_deuxieme_centrale_s_ajoute_et_la_derniere_retiree_efface():
    avant = {"240100883": {"centrales": ["17W1"], "nom": "CC de la Plaine de l'Ain"}}
    v = js("F.demande('240100883', '17W2', v.a)", a=avant)["z_240100883_demande"]["valeur"]
    assert v == {"centrales": ["17W1", "17W2"], "nom": "CC de la Plaine de l'Ain"}
    assert js("F.demande('240100883', '17W1', v.a)", a=avant)["z_240100883_demande"]["valeur"]["centrales"] == ["17W1"]
    assert js("F.retirer('240100883', '17W1', v.a)", a=avant) == {"z_240100883_demande": {"valeur": None}}


def test_sans_intercommunalite_pas_de_demande():
    assert js("[F.demande(null, '17W1'), F.demande('../x', '17W1')]") == [None, None]


def test_les_demandes_se_relisent_et_ne_touchent_a_rien_d_autre():
    lignes = {"z_240100883_demande": {"valeur": {"centrales": ["17W1", "<b>"], "nom": "CC"}}, "z_200000000_demande": {"valeur": "abîmé"}, "z_240100610_demande": {"valeur": None}}
    r = js("A.depuisLignes(v.l)", l=lignes)
    assert r["affinages"] == {} and r["projets"] == {}
    assert js("F.demandes(v.d)", d=r["demandes"]) == {"240100883": {"centrales": ["17W1"], "nom": "CC"}}


# L'écran

def test_aucun_euro_et_estime_toujours_ecrit():
    code = (APP / "france.js").read_text() + (APP / "carte-france.js").read_text()
    assert "€" not in code and "euro(" not in code and "estimé" in code and "—" not in code
    assert not re.search(r"fetch\(", (APP / "france.js").read_text())
