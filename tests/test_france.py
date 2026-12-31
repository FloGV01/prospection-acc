"""La carte de France : tri grossier de toutes les centrales, sans nom de particulier."""
import json
from datetime import date

import pytest

from prospection import config, france
from prospection.france import etat, nom_public, potentiel

ENTETE = "codeeicresourceobject;nominstallation;codeinseecommune;commune;codeepci;codedepartement;puismaxinstallee;datemiseenservice_date;gestionnaire;energieannuelleglissanteinjectee"
REGISTRE = [
    "17W1;CENTRALE SOLAIRE DES ESSAIS;01047;Blyes;240100883;01;9000;2020-01-01;Enedis;9500000",
    "17W2;DURAND PAUL;01047;Blyes;240100883;01;100;2020-01-01;Enedis;",                              # pas d'injection : estimée
    "17W3;confidentiel;01999;Ailleurs;240100883;01;200;2020-01-01;Enedis;220000",                    # commune sans consommation connue
    "17W4;SARL DU TOIT;75117;Paris 17e Arrondissement;200054781;75;50;2020-01-01;Enedis;50000",
    "17W5;SARL DU PORT;97101;Les Abymes;;971;300;2020-01-01;EDF-SEI;300000",                         # outre-mer
    "17W6;SEM DES PLAINES;01390;Saint-Vulbas;240100883;01;300;2020-01-01;GÉRÉDIS;300000",
    "17W7;PARC DU RESEAU;01390;Saint-Vulbas;240100883;01;12000;;RTE;13000000",
]
COMMUNES = [("01047", "Blyes", 5.25, 45.85, "240100883", "01"), ("01390", "Saint-Vulbas", 5.27, 45.835, "240100883", "01"),
            ("01999", "Ailleurs", 5.9, 46.3, "240100883", "01"), ("75056", "Paris", 2.35, 48.86, "200054781", "75")]


# Le potentiel : le plus petit de la production et de la consommation autour

def test_potentiel_est_le_plus_petit_des_deux():
    assert potentiel(3000, "01390", {"01390": 107000}, {}) == 3000
    assert potentiel(3100, "01444", {"01444": 370}, {}) == 370


def test_les_communes_voisines_comptent():      # Blyes, dont les clients sont à Saint-Vulbas
    assert potentiel(9500, "01047", {"01047": 3585, "01390": 107000}, {"01047": ["01390"]}) == 9500


def test_consommation_absente_n_est_pas_zero():
    assert potentiel(3000, "01999", {}, {}) is None
    assert potentiel(3000, "01999", {}, {"01999": ["01000"]}) is None


def test_commune_non_publiee_mais_voisine_connue():      # Lavaur : 66 MWh connus chez une voisine ne disent rien de la commune
    assert potentiel(4242, "81140", {"81001": 66}, {"81140": ["81001"]}) is None
    assert potentiel(4242, "81140", {"81001": 9000}, {"81140": ["81001"]}) == 4242      # la voisine suffit déjà


def test_etat():
    assert etat("Enedis", 100.0) == "ok" and etat("Enedis", None) == "inconnu"
    assert etat("GÉRÉDIS", 100.0) == "hors_enedis" and etat("RTE", 100.0) == "rte"


# Les noms : une société ou un lieu public, jamais un particulier

@pytest.mark.parametrize("nom, kw", [
    ("SARL DUPONT 1", 100), ("GAEC DE BELLEVUE", 90), ("SAS LES SAINT-JEAN", 90), ("École Jules Ferry", 60), ("Centre technique municipal", 40),
    ("CENTRALE SOLAIRE TQ 1 - 01150", 8750), ("ANJOS VENTILATION", 100), ("CHARPENTES DU BUGEY", 100), ("SAS DUPONT ENERGIES", 100), ("DUPONT ENERGIES", 900)])
def test_un_nom_de_societe_ou_de_lieu_public_se_montre(nom, kw):
    assert nom_public(nom, kw) == nom


@pytest.mark.parametrize("nom, kw", [
    ("DUPONT PASCAL_", 100), ("ED99_0000_DUPONT XAVIER_BAT_1", 100), ("DUPONT F", 100), ("Dupont_N", 100), ("PV DUPONT TREVOUX", 100),
    ("CENTRALE SOLAIRE DURAND", 100), ("CENTRALE SOLAIRE PAUL DURAND", 9000), ("EURL PAUL DURAND", 100), ("EI DURAND", 100), ("M. DURAND", 9000), ("DUPONT PAUL", 100), ("BATIMENT DUPONT", 100), ("HANGAR DURAND", 100), ("DUPONT Damien_Lieu-dit l'Hôpital", 250), ("DURAND Paul école", 100), ("DUPONT 2 - Auto-conso", 100), ("PARKING PAUL DURAND", 100), ("DUPONT ENERGIES", 100), ("DURAND SOLAR 2", 250), ("DURAND INVEST", 90), ("SAS THIBAULT DURAND ENERGIE", 200), ("SAS_RICHARD_DURAND_ENERGIES", 250), ("GAEC YOANN DURAND", 90),
    ("CENTRALE DURAND JEAN-MARC", 9000), ("privé", 100), ("confidentiel", 100), ("-", 100), ("", 100)])
def test_un_nom_de_particulier_possible_ne_sort_pas(nom, kw):
    assert nom_public(nom, kw) is None


# Les fichiers de l'app

@pytest.fixture
def cfg(tmp_path):
    c = config.charger()
    c["france"] = c["france"] | {"brut": str(tmp_path / "brut"), "app": str(tmp_path / "app"), "minimum": 1}
    brut = tmp_path / "brut"
    (brut / "enedis-2025").mkdir(parents=True)
    (brut / "registre.csv").write_text("\n".join([ENTETE, *REGISTRE]), encoding="utf-8-sig")
    (brut / "communes.json").write_text(json.dumps([
        {"code": i, "nom": n, "centre": {"type": "Point", "coordinates": [x, y]}, "codeEpci": e, "codeDepartement": d} for i, n, x, y, e, d in COMMUNES]))
    carre = lambda x, y: {"type": "Polygon", "coordinates": [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]]}
    (brut / "departements.geojson").write_text(json.dumps({"features": [
        {"properties": {"code": c, "nom": n}, "geometry": carre(x, y)} for c, n, x, y in (("01", "Ain", 5, 45), ("75", "Paris", 2, 48), ("971", "Guadeloupe", -61, 16))]}))
    (brut / "epcis.json").write_text(json.dumps([{"codeepci": "240100883", "epci": "CC de la Plaine de l'Ain"}, {"codeepci": "200054781", "epci": "Métropole du Grand Paris"}]))
    (brut / "infos.json").write_text(json.dumps({"metas": {"default": {"modified": "2026-12-20T00:00:00"}}}))
    entete = '"Code Commune","CODE GRAND SECTEUR","CODE SECTEUR NAF2","nb_sites","Conso totale (MWh)","Nombre de mailles secretisées"\n'
    for d in france.DEPARTEMENTS:
        lignes = {"01": '"01047","INDUSTRIE","10",1,3585.5,0\n"01390","INDUSTRIE","20",4,107000,0\n', "75": '"75056","TERTIAIRE","47",9,900000,0\n'}.get(d, "")
        (brut / "enedis-2025" / f"{d}.csv").write_text(entete + lignes, encoding="utf-8-sig")
    return c


def ecrit(cfg):
    france.exporter(cfg)
    from pathlib import Path
    app = Path(cfg["france"]["app"])
    return json.loads((app / "index.json").read_text()), {f.stem: json.loads(f.read_text()) for f in app.glob("*.json") if f.stem != "index"}


def test_un_fichier_par_departement_sans_l_outre_mer(cfg):
    index, deps = ecrit(cfg)
    assert sorted(deps) == ["01", "75"] == [d["code"] for d in index["departements"]]
    ain = index["departements"][0]
    assert (ain["nom"], ain["centrales"], ain["etudiables"]) == ("Ain", 5, 3) and ain["d"].startswith("M")      # étudiables : raccordées à Enedis
    assert index["registre"] == "2026-12-20" and index["annee"] == 2025 and index["plafond_kw"] == 5000


def test_une_centrale_deja_dans_une_operation_n_est_plus_proposee(cfg, monkeypatch):
    monkeypatch.setattr(france.operations, "lire", lambda chemin: [{"type": "centrale", "id": "17W2"}, {"type": "siret", "id": "17W3"}])
    index, deps = ecrit(cfg)
    assert "17W2" not in {x[0] for x in deps["01"]["lignes"]} and "17W3" in {x[0] for x in deps["01"]["lignes"]}
    assert index["departements"][0]["centrales"] == 4


def test_une_ligne_par_centrale(cfg):
    _, deps = ecrit(cfg)
    l = {x[0]: x for x in deps["01"]["lignes"]}
    assert l["17W1"] == ["17W1", "CENTRALE SOLAIRE DES ESSAIS", "01047", 9000, 2020, 9500, "registre", 5277, "ok"], "au-dessus de 5 MW, seule sa part compte"
    assert l["17W3"][7:] == [None, "inconnu"] and l["17W6"][7:] == [None, "hors_enedis"] and l["17W7"][7:] == [None, "rte"]
    assert l["17W2"][1] is None and l["17W2"][6] == "estimé" and l["17W2"][5] > 0
    assert l["17W7"][4] is None      # date inconnue


def test_la_commune_porte_son_intercommunalite_et_ce_qui_consomme_autour(cfg):
    _, deps = ecrit(cfg)
    nom, epci, x, y, autour, partiel = deps["01"]["communes"]["01047"]
    assert (nom, epci, autour, partiel) == ("Blyes", "240100883", 110586, False)
    assert deps["01"]["communes"]["01999"][4] is None
    assert deps["01"]["epcis"] == {"240100883": "CC de la Plaine de l'Ain"}


def test_un_arrondissement_prend_la_consommation_de_sa_ville(cfg):
    _, deps = ecrit(cfg)
    assert deps["75"]["lignes"][0][7:] == [50, "ok"] and deps["75"]["communes"]["75117"][4] == 900000


def test_les_meilleures_d_abord_les_inconnues_ensuite(cfg):
    _, deps = ecrit(cfg)
    assert [x[8] for x in deps["01"]["lignes"]] == ["ok", "sans_injection", "inconnu", "hors_enedis", "rte"]


def test_aucun_siren_ni_particulier(cfg):
    _, deps = ecrit(cfg)
    assert "DURAND" not in json.dumps(deps)


def test_un_registre_coupe_ne_remplace_rien(cfg):
    france.exporter(cfg)
    with pytest.raises(france.http.SourceIndisponible):
        france.exporter(cfg | {"france": cfg["france"] | {"minimum": 1000}})
    assert ecrit(cfg)[0]["departements"]


def test_energie_et_le_nom_de_la_commune():
    assert nom_public("SOLAR PRIVAS", 100, "Privas") == "SOLAR PRIVAS"
    assert nom_public("DURAND ENERGIE PRIVAS", 100, "Privas") is None


def test_un_nom_avec_un_long_numero_ne_sort_pas():      # numéro de compteur ou SIREN écrit dans le nom
    assert nom_public("Ombrières DU MAGASIN - PDL 12345678901234", 200) is None
    assert nom_public("SAS DU PRE - 123 456 789", 200) is None
    assert nom_public("SAS DFA350 112 KWC 2022", 200) is not None


def test_une_production_impossible_est_remplacee_par_l_estimation(cfg):
    from pathlib import Path
    f = Path(cfg["france"]["brut"]) / "registre.csv"
    f.write_text(f.read_text(encoding="utf-8-sig") + "\n17W8;;01047;Blyes;240100883;01;100;2020-01-01;Enedis;900000", encoding="utf-8-sig")
    l = next(x for x in ecrit(cfg)[1]["01"]["lignes"] if x[0] == "17W8")
    assert l[6] == "estimé" and 50 < l[5] < 200


def test_le_nom_de_la_commune_se_montre():
    assert nom_public("CS BALAN 2", 100, "Balan") and nom_public("CT_Ambérieu", 100, "Ambérieu-en-Bugey") and nom_public("GROUPE SCOLAIRE", 60)
    assert nom_public("DURAND BALAN", 100, "Balan") is None and nom_public("CS 12", 100, "Balan") is None
    assert nom_public("PAUL", 100, "Saint-Paul") is None


def ajouter(cfg, *lignes):
    from pathlib import Path
    f = Path(cfg["france"]["brut"]) / "registre.csv"
    f.write_text(f.read_text(encoding="utf-8-sig") + "".join("\n" + l for l in lignes), encoding="utf-8-sig")


def test_une_voisine_non_publiee_se_dit(cfg):
    import json as J
    from pathlib import Path
    f = Path(cfg["france"]["brut"]) / "communes.json"
    c = J.loads(f.read_text())
    f.write_text(J.dumps(c + [{"code": "01998", "nom": "Muette", "centre": {"type": "Point", "coordinates": [5.26, 45.84]}, "codeEpci": "240100883", "codeDepartement": "01"}]))
    assert ecrit(cfg)[1]["01"]["communes"]["01047"][4:] == [110586, True]


def test_sans_injection_depuis_plus_d_un_an(cfg):      # peut-être tout consommé sur place : jamais en tête
    ajouter(cfg, "17W9;;01047;Blyes;240100883;01;2540;2022-01-01;Enedis;0", "17WA;;01047;Blyes;240100883;01;2540;2026-10-01;Enedis;")
    l = {x[0]: x for x in ecrit(cfg)[1]["01"]["lignes"]}
    assert l["17W9"][7:] == [None, "sans_injection"] and l["17W2"][8] == "sans_injection"
    assert l["17WA"][8] == "ok" and l["17WA"][6] == "estimé"      # mise en service récente : rien d'anormal


def test_une_ancienne_commune_prend_la_nouvelle(cfg):
    from pathlib import Path
    c = cfg["france"]["anciennes"]
    assert c["85224"] == "85146" and len(c) >= 18
    cfg["france"]["anciennes"] = {"01777": "01047"}
    ajouter(cfg, "17WB;;01777;Vieille (commune déléguée);;01;100;2020-01-01;Enedis;90000")
    d = ecrit(cfg)[1]["01"]
    assert d["communes"]["01777"][:2] == ["Vieille", "240100883"] and next(x for x in d["lignes"] if x[0] == "17WB")[7:] == [90, "ok"]


def test_la_mediane_garde_les_meilleures_centrales(cfg):
    """Écarter celles au-dessus de 1 400 kWh par kW, sans écarter le bas, tirait toute la carte de France vers le bas."""
    ligne = lambda r: {"codedepartement": "01", "datemiseenservice_date": "2020-01-01", "energieannuelleglissanteinjectee": str(r * 100), "puismaxinstallee": "100"}
    rendement = lambda l: france._rendements([ligne(r) for r in l], date(2026, 12, 20), cfg)["01"]
    assert rendement([1000] * 10 + [1250] + [1450] * 10) == 1250
    assert rendement([1000] * 21 + [9000] * 30) == 1000      # une énergie impossible reste dehors
