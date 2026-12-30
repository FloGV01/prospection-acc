"""Zones : une intercommunalité se prépare seule, sans toucher aux données des autres."""
import pytest

from prospection import app, config, courbes, icpe, localisation, run, terrains

PLAINE, COTIERE = "240100883", "240100610"


def test_zone_par_defaut_et_zone_choisie():
    assert config.charger()["zone"]["epci"] == PLAINE
    c = config.charger(epci=COTIERE)
    assert c["zone"]["nom"] == "Côtière à Montluel" and c["zone"]["annee"] == 2025 and c["zone"]["departement"] == "01"
    assert c["chemins"]["sortie"] == f"donnees/sortie/{COTIERE}" and c["chemins"]["app"] == f"app/donnees/zones/{COTIERE}"


def test_zone_inconnue_dit_quoi_faire():
    with pytest.raises(ValueError, match="config.toml"):
        config.charger(epci="999999999")


def test_deux_zones_ne_partagent_pas_leurs_fichiers_de_travail():
    a, b = config.charger(epci=PLAINE), config.charger(epci=COTIERE)
    assert a["chemins"]["travail"] != b["chemins"]["travail"] and a["chemins"]["brut"] == b["chemins"]["brut"]
    assert courbes._fichier_formes(a) == courbes._fichier_formes(b)      # mêmes courbes types dans toute la région


def test_les_courbes_types_changent_avec_la_region():
    a = config.charger()
    b = config.charger()
    b["sources"]["enedis"]["region"] = "93"
    assert courbes._fichier_formes(a) != courbes._fichier_formes(b)


def test_une_zone_sans_lignes_a_dessiner_a_quand_meme_une_carte(monkeypatch):
    cfg = config.charger()
    cfg["zone"].pop("lignes")
    monkeypatch.setattr(app.http, "get_json", lambda *a: [])
    assert app.telecharger_carte(cfg)[1] == {"fleuves": [], "riviere": [], "autoroute": [], "routes": []}


def test_le_cadre_vient_des_communes():
    assert localisation.cadre([(4.9, 45.8), (5.1, 45.9)], 0.05) == (4.85, 45.75, 5.15, 45.95)
    assert localisation.cadre([(4.9049, 45.8)], 0) == (4.9, 45.8, 4.91, 45.8)      # arrondi vers l'extérieur


def test_les_sites_classes_se_lisent_en_une_seule_demande(monkeypatch):
    """Le serveur ne range pas ses pages : d'une page à l'autre, des sites revenaient et d'autres manquaient."""
    vues = []
    monkeypatch.setattr(icpe.http, "get_json", lambda url, cache: vues.append(url) or {"features": [{"n": 1}] * 1200})
    monkeypatch.setattr(icpe, "sites", lambda objets, insees: objets)
    trouves = icpe.lire({"01249": {"lat": 45.85, "lon": 5.05}}, config.charger())
    assert len(trouves) == 1200 and len(vues) == 1 and "startindex" not in vues[0] and f"count={icpe.MAXIMUM}" in vues[0]
    assert "bbox=45.7,4.9,46.0,5.2" in vues[0]


def test_une_liste_de_sites_classes_coupee_arrete_le_calcul(monkeypatch):
    monkeypatch.setattr(icpe.http, "get_json", lambda url, cache: {"features": [{}] * icpe.MAXIMUM})
    with pytest.raises(icpe.http.SourceIndisponible, match="sites classés"):
        icpe.lire({"01249": {"lat": 45.85, "lon": 5.05}}, config.charger())


def test_un_departement_sans_document_cadre_n_a_pas_ce_terrain(monkeypatch):
    cfg = config.charger()
    cfg["zone"]["departement"] = "99"
    monkeypatch.setattr(terrains.http, "telecharger", lambda *a: config.RACINE / "donnees" / "noms.csv")
    monkeypatch.setattr(terrains, "friches", lambda *a: ([], 0))
    monkeypatch.setattr(terrains, "parkings", lambda *a: [])
    monkeypatch.setattr(terrains, "_parkings_ign", lambda *a: [])
    carre = {"type": "Polygon", "coordinates": [[[5, 45], [5.1, 45], [5.1, 45.1], [5, 45]]]}
    r = terrains.exporter(cfg, [{"code": "99001", "nom": "Ici", "contour": carre}], (5, 45))
    assert r["objets"] == [] and set(r["sources"]) == {"friche", "parking"}


@pytest.mark.parametrize("argv, attendu", [
    (["app"], PLAINE), (["--zone", COTIERE, "app"], COTIERE)])
def test_la_zone_se_choisit_a_la_commande(argv, attendu):
    vues = []
    assert run.main(argv, etapes={"app": lambda cfg: vues.append(cfg["zone"]["epci"])}) == 0
    assert vues == [attendu]


@pytest.mark.parametrize("argv", [["--zone"], ["--zone", "999", "app"], ["--zone", COTIERE]])
def test_une_commande_incomplete_ne_lance_rien(argv, capsys):
    vues = []
    assert run.main(argv, etapes={"app": vues.append}) == 2
    assert vues == [] and capsys.readouterr().err


def test_le_sommaire_liste_les_zones_pretes(tmp_path):
    import json
    for epci, nom, n in ((PLAINE, "Plaine de l'Ain", 2), (COTIERE, "Côtière à Montluel", 1)):
        d = tmp_path / epci
        d.mkdir()
        (d / "centrales.json").write_text(json.dumps([{}] * n))
        (d / "carte.json").write_text(json.dumps({"communes": [{}, {}, {}]}))
        (d / "reglages.json").write_text(json.dumps({"calcule_le": "2026-12-30"}))
    (tmp_path / "240000000").mkdir()      # préparation interrompue : absente du sommaire
    zones = [{"epci": e, "nom": n, "departement": "01"} for e, n in ((PLAINE, "Plaine de l'Ain"), ("240000000", "Vide"), (COTIERE, "Côtière à Montluel"))]
    assert app.sommaire(tmp_path, zones) == [
        {"epci": PLAINE, "nom": "Plaine de l'Ain", "departement": "01", "communes": 3, "centrales": 2, "calcule_le": "2026-12-30"},
        {"epci": COTIERE, "nom": "Côtière à Montluel", "departement": "01", "communes": 3, "centrales": 1, "calcule_le": "2026-12-30"}]


def test_les_cles_disent_ce_que_contient_une_zone():
    contenus = {"centrales": [{"id": "17W1", "kw": 5}], "voisins": [{"cle": "aaa", "nom": "X"}, {"cle": "bbb"}]}
    assert app.cles(contenus) == {"centrales": ["17W1"], "voisins": ["aaa", "bbb"]}


@pytest.mark.parametrize("fichier", ["noms.csv", "noms-probables.csv", "operations.csv"])
def test_chaque_ligne_ecrite_a_la_main_a_une_zone_connue(fichier):
    import csv
    connues = {z["epci"] for z in config.charger()["zones"]}
    with (config.RACINE / "donnees" / fichier).open(encoding="utf-8") as f:
        assert {l["zone"] for l in csv.DictReader(f)} <= connues
