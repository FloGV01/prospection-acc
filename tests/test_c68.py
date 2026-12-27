"""Le fichier « informations techniques et contractuelles » d'Enedis, flux C68. Tous les fichiers sont inventés ici.
Structure : guide Enedis.SGE.GUI.0504 et schéma JSON 0514, version 1.2.0. Le guide ne montre aucun fichier rempli : les libellés testés sont supposés."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def lire(texte):
    code = f"const C = require({json.dumps(str(APP / 'c68.js'))}); process.stdout.write(JSON.stringify(C.lire(JSON.parse(require('fs').readFileSync(0)))))"
    r = subprocess.run(["node", "-e", code], input=json.dumps(texte if isinstance(texte, str) else json.dumps(texte)), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def point(segment="C4", valeur="120", unite="kVA", tension=None, collective=None, prm="12345678901234", classes=None):
    tarif = {} if valeur is None else {"puissanceSouscrite": {"unite": unite, "valeur": valeur}}
    if classes:
        tarif["grilleTurpe"] = {"classesTemporelles": [{"code": c, "puissance": {"unite": "kVA", "valeur": v}} for c, v in classes.items()]}
    return {"idPrm": prm, "donneesGenerales": {"adresseInstallationNonNormalisee": {"commune": "SECRET"}},
            "situationAlimentation": {"alimentationPrincipale": {} if tension is None else {"domaineTension": tension}},
            "situationsContractuelles": [{"segment": segment, "structureTarifaire": tarif, "clientFinal": {"informationsClient": {"personnePhysique": {"nom": "SECRET"}}}}],
            "syntheseContractuelle": {} if collective is None else {"autoConsommationCollective": {"libelle": collective}}}


def seul(*a, **k):
    r = lire([point(*a, **k)])
    assert len(r["points"]) == 1, r
    return r["points"][0]


@pytest.mark.parametrize("segment, valeur, raccord", [("C5", "36", "petit"), ("C4", "120", "moyen"), ("C3", "200", "haut"), ("C2", "1250", "haut"), ("C1", "4000", "haut")])
def test_le_segment_donne_le_raccordement(segment, valeur, raccord):
    assert seul(segment, valeur) == {"fin_prm": "1234", "raccord": raccord, "souscrite": float(valeur)}


def test_un_site_c1_en_basse_tension():
    """C1 dit qui signe avec Enedis, pas la tension : elle passe avant."""
    assert seul("C1", "200", tension="BTSUP")["raccord"] == "moyen" and seul("C1", "200", tension="HTA")["raccord"] == "haut"
    assert "refus" in lire([point("C1", None)])


def test_la_plus_forte_des_puissances():
    assert seul("C4", None, classes={"HPH": "100", "HCH": "100", "HPB": "100", "HCB": "144"})["souscrite"] == 144


def test_les_unites():
    assert seul("C2", "1.25", "MW")["souscrite"] == 1250 and seul("C5", "9000", "VA")["souscrite"] == 9 and seul("C4", "120,5", "kW")["souscrite"] == 120.5


@pytest.mark.parametrize("segment, valeur, unite", [("C5", "120", "kVA"), ("C4", "12", "kVA"), ("C4", "abc", "kVA"), ("C4", "120", "ampères"), ("C4", "-3", "kVA")])
def test_une_puissance_qui_ne_colle_pas_n_est_pas_gardee(segment, valeur, unite):
    assert "souscrite" not in seul(segment, valeur, unite)


@pytest.mark.parametrize("libelle, dit", [("Oui", True), ("Autoconsommation collective", True), ("Non", False), ("false", False), ("", False), (None, False)])
def test_deja_dans_une_operation(libelle, dit):
    assert seul(collective=libelle).get("collective", False) is dit


def test_rien_de_personnel_ne_sort():
    t = json.dumps(lire([point(collective="Oui")]))
    assert "SECRET" not in t and "12345678" not in t


def test_plusieurs_compteurs():
    r = lire([point(), point("C5", "9", prm="99998888777766"), point("P4", "100", prm="11112222333344")])
    assert [(p["fin_prm"], p["raccord"]) for p in r["points"]] == [("1234", "moyen"), ("7766", "petit")]


def test_un_point_repete_ne_compte_qu_une_fois():
    p = point()
    p["situationsContractuelles"] *= 2
    assert len(lire([p])["points"]) == 1


CSV = "PRM;Commune;Autoconsommation collective;Domaine de tension;Segment;Puissance souscrite;Nom"


@pytest.mark.parametrize("ligne, attendu", [
    ("12345678901234;SECRET;Non;BTSUP;C4;120 kVA;SECRET", {"fin_prm": "1234", "raccord": "moyen", "souscrite": 120}),
    ('"12345678901234";"X";"";"";"C5";"9";""', {"fin_prm": "1234", "raccord": "petit", "souscrite": 9})])
def test_en_csv(ligne, attendu):
    assert lire(CSV + "\r\n" + ligne + "\r\n") == {"points": [attendu]}


@pytest.mark.parametrize("texte, mot", [
    ("", "vide"), ("{", "abîmé"), ("[]", "aucun compteur"), ("bonjour", "pas le fichier du contrat"), ('{"header":{"codeFlux":"R63"},"mesures":[{}]}', "courbe"),
    ('{"header":{"codeFlux":"R67"},"mesures":[{}]}', "relevé"), ("Identifiant PRM;Horodate;Valeur;Unité\n1;2;3;4", "courbe"), (json.dumps([point("P3")]), "producteur"), ("[1,null]", "aucun compteur")])
def test_les_refus(texte, mot):
    assert mot in lire(texte)["refus"]


def test_la_courbe_refuse_un_contrat():
    code = f"const C = require({json.dumps(str(APP / 'courbe.js'))}); process.stdout.write(C.lire(require('fs').readFileSync(0, 'utf8'), 'CONS').refus)"
    for t in (json.dumps([point()]), CSV + "\n1;;;;C4;120;"):
        assert "Je connais son contrat" in subprocess.run(["node", "-e", code], input=t, capture_output=True, text=True, timeout=30).stdout
