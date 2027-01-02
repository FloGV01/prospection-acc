import pytest

from prospection import config, consommateurs
from prospection.entreprises import Etablissement

COMMUNES = {"01004", "01007"}  # 01007 : commune voisine hors EPCI


def ligne(adresse="12 RUE DES VIGNES", conso=120.0, insee="01004", naf="25"):
    return {"adresse": adresse, "code_commune": insee, "code_secteur_naf2": naf, "code_grand_secteur": "INDUSTRIE",
            "nombre_de_sites": 1, "consommation_annuelle_totale_de_ladresse_mwh": conso}


def geocode(type_="housenumber", score=0.9):
    return {"result_type": type_, "result_score": str(score), "latitude": "45.95", "longitude": "5.34"}


def lire(lignes, type_="housenumber"):
    geocodes = {(l["code_commune"], l["adresse"]): geocode(type_) for l in lignes if l["adresse"]}
    return consommateurs.depuis_lignes(lignes, geocodes, COMMUNES)


def etab(nom, numero="12", voie="rue des vignes", naf2="25", siret=None, insee="01004"):
    return Etablissement(siret=siret or nom, nom=nom, enseigne=None, naf=naf2 + ".00Z", naf2=naf2, effectif=14.5,
                         adresse="", numero=numero, voie=voie, insee=insee, lat=45.95, lon=5.34)


def test_conso_absente():
    consos, ecartes = lire([ligne(conso=None)])
    assert consos == [] and ecartes == {"consommation absente": (1, 0)}


def test_adresse_absente():
    consos, ecartes = lire([ligne(adresse=None)])
    assert consos == [] and ecartes == {"adresse absente": (1, 120)}


def test_mesure_est_A():
    [c], _ = lire([ligne()])
    assert (c.confiance, c.kwh_an, c.kwh_bas, c.kwh_haut) == ("A", 120_000, 120_000, 120_000)
    assert (c.precision, c.lat, c.lon, c.cle_courbe) == ("numéro", 45.95, 5.34, "I:P1")


def test_une_petite_mairie_mesuree_reste_un_site_de_plus_de_36_kva():
    [c], _ = lire([ligne(conso=20) | {"code_secteur_naf2": "84", "code_grand_secteur": "TERTIAIRE"}])
    assert c.cle_courbe == "NAF8411"


def test_le_nombre_de_compteurs_sort():
    [c], _ = lire([ligne() | {"nombre_de_sites": 4}])
    assert c.compteurs == 4
    sans = ligne()
    del sans["nombre_de_sites"]
    [c], _ = lire([sans])
    assert c.compteurs is None
    estime = consommateurs.Consommateur(
        id="e-1", nom="A", mention_nom="identifiée", naf2="25", secteur="INDUSTRIE", insee="01004", adresse="", lat=45.95,
        lon=5.34, precision="numéro", kwh_an=1, kwh_bas=1, kwh_haut=1, confiance="D", origine="estimée", cle_courbe="NAF25")
    assert estime.compteurs is None


def test_geocodage_a_la_commune():
    consos, ecartes = lire([ligne()], type_="municipality")
    assert consos == [] and ecartes == {"adresse introuvable": (1, 120)}


def test_commune_voisine_presente():
    consos, _ = lire([ligne(insee="01007"), ligne(insee="69999")])
    assert [c.insee for c in consos] == ["01007"]


def test_identifiants_distincts():
    consos, _ = lire([ligne(naf="25"), ligne(naf="47")])
    assert len({c.id for c in consos}) == 2


def test_identifiee():
    [c], _ = lire([ligne()])
    couverts = consommateurs.rapprocher([c], [etab("DUPONT"), etab("AUTRE", numero="14"), etab("PAIN", naf2="10")])
    assert (c.mention_nom, c.nom, c.siret, couverts) == ("identifiée", "DUPONT", "DUPONT", {"DUPONT"})


def test_probable():
    [c], _ = lire([ligne(adresse="RUE DES VIGNES")], type_="street")
    couverts = consommateurs.rapprocher([c], [etab("DUPONT")])
    assert (c.mention_nom, c.nom, couverts) == ("probable", "DUPONT", {"DUPONT"})


def test_plusieurs():
    [c], _ = lire([ligne()])
    couverts = consommateurs.rapprocher([c], [etab("A"), etab("B"), etab("C")])
    assert c.mention_nom == "inconnue" and sorted(c.candidats) == ["A", "B", "C"]
    assert couverts == {"A", "B", "C"}


def test_aucun():
    [c], _ = lire([ligne()])
    assert consommateurs.rapprocher([c], [etab("LOIN", voie="rue de lyon")]) == set()
    assert (c.mention_nom, c.nom) == ("inconnue", "12 RUE DES VIGNES")


@pytest.mark.parametrize("adresse,voie", [
    ("ALLEE DES CEDRES PARC INDUSTRIEL", "ALLEE DES CEDRES"),
    ("50 ALLEE DES TILLEULS ZI PLAINE DE L' AIN", "50 ALLEE DES TILLEULS"),
    ("Z.I. PLAINE DE L'AIN", ""),
    ("RUE DES ZINNIAS", "RUE DES ZINNIAS")])
def test_voie_sans_le_nom_de_la_zone(adresse, voie):
    assert consommateurs.nettoyer_voie(adresse) == voie


@pytest.mark.parametrize("categorie,score,attendu", [
    ("zone industrielle", "0.8", True), ("lieu-dit habité", "0.9", True), ("vallée", "0.5", True),
    ("caserne de pompiers", "0.9", False), ("zone industrielle", "0.3", False), ("", "", False)])
def test_lieu_accepte(categorie, score, attendu):
    ligne = {"result_category": categorie, "result_score": score, "latitude": "45.8"}
    assert consommateurs.lieu_accepte(ligne) is attendu


def etab_nomme(nom, lat=45.75, lon=5.35):
    return Etablissement(siret=nom, nom=nom, enseigne=None, naf="23.13Z", naf2="23", effectif=1.5, adresse="",
                         numero=None, voie="", insee="01202", lat=lat, lon=lon)


def test_adresse_qui_est_un_nom_d_entreprise():
    etabs = [etab_nomme("COMITE ETABLISSEMENT ST GOBAIN"), etab_nomme("BOULANGERIE DURAND", lat=45.9)]
    assert consommateurs.position_par_nom("ST GOBAIN", etabs) == (45.75, 5.35)


@pytest.mark.parametrize("adresse,etabs", [
    ("ST GOBAIN", [etab_nomme("ST GOBAIN A"), etab_nomme("ST GOBAIN B", lat=45.9)]),  # deux endroits
    ("RUE SAINT GOBAIN", [etab_nomme("RUE SAINT GOBAIN")]),                           # c'est une rue
    ("ST GOBAIN", [etab_nomme("GARAGE DURAND")])])                                    # aucun nom
def test_pas_de_position_par_nom(adresse, etabs):
    assert consommateurs.position_par_nom(adresse, etabs) is None


def test_precision_zone():
    geocodes = {("01004", "ZI DES PRES"): {"result_type": "zone", "latitude": "45.9", "longitude": "5.3",
                                          "result_score": "0.8"}}
    consos, ecartes = consommateurs.depuis_lignes(
        [{"code_commune": "01004", "adresse": "ZI DES PRES", "consommation_annuelle_totale_de_ladresse_mwh": 10,
          "code_secteur_naf2": "10", "code_grand_secteur": "INDUSTRIE"}], geocodes, {"01004"})
    assert ecartes == {} and consos[0].precision == "zone"
    assert "position approximative" in consos[0].origine


@pytest.mark.parametrize("adresse,trouvee,attendu", [
    ("ROUTE DE SAINT VULBAS", "Route de Bron", False),          # score IGN de 0,76
    ("AVENUE DES BERGERIES", "Avenue du Bois des Vergnes", False),
    ("LES COMBES", "Rue des Combières", False),
    ("95 RUE DU COLLEGE", "95 Rue du Mollard", False),          # même numéro, autre rue
    ("AVENUE DE NARVICK", "Avenue de Narvik", True),
    ("CHEMIN DE L AVIATION", "Chemin de l’Aviation", True),
    ("ROUTE D HUISELET", "Route d'Iselet", True),
    ("142 GRANDE RUE", "Grande Rue", True),
    ("GRANDE RUE", "Rue du Pont", False),
    ("ALLEE DES CEDRES PARC INDUSTRIEL", "Avenue du Parc Industriel", False)])
def test_meme_rue(adresse, trouvee, attendu):
    assert consommateurs.meme_rue(adresse, trouvee) is attendu


def test_mauvaise_rue_ecartee(monkeypatch):
    def lot(paires, index, cfg):
        if index == "poi":
            return {}
        return {(i, a): geocode("street", 0.76) | {"result_name": "Route de Bron"} for i, a, _ in paires}

    monkeypatch.setattr(consommateurs, "_geocoder_lot", lot)
    adresses = [("01004", "ROUTE DE SAINT VULBAS"), ("01004", "ROUTE DE BRON")]
    assert set(consommateurs.geocoder(adresses, config.charger())) == {("01004", "ROUTE DE BRON")}


# Les années d'avant, à la même adresse

def suivre(avant, actuelle=None):
    l = actuelle or ligne(conso=60)
    [c], _ = consommateurs.depuis_lignes([l], {(l["code_commune"], l["adresse"]): geocode()}, COMMUNES, 2025, avant)
    return c.annees


def test_annees_a_la_meme_adresse():
    assert suivre({2023: [ligne(conso=100)], 2024: [ligne(conso=110)]}) == {2023: 100_000, 2024: 110_000, 2025: 60_000}


def test_sans_annee_d_avant_rien_a_comparer():
    assert suivre({}) == {} and suivre({2024: [ligne(adresse="AILLEURS")]}) == {} and suivre({2024: [ligne(naf="47")]}) == {}


def test_un_nombre_de_compteurs_different_ne_se_compare_pas():
    assert suivre({2023: [ligne(conso=100)], 2024: [ligne(conso=300) | {"nombre_de_sites": 4}]}) == {2023: 100_000, 2025: 60_000}


def test_deux_lignes_pour_la_meme_adresse_ne_se_departagent_pas():
    assert suivre({2024: [ligne(conso=100), ligne(conso=20)]}) == {}
    l = ligne(conso=60)
    consos, _ = consommateurs.depuis_lignes([l, l | {"consommation_annuelle_totale_de_ladresse_mwh": 5}],
                                            {(l["code_commune"], l["adresse"]): geocode()}, COMMUNES, 2025, {2024: [ligne()]})
    assert [c.annees for c in consos] == [{}, {}]


def test_consommation_passee_vide_ignoree():
    assert suivre({2023: [ligne(conso=None)], 2024: [ligne(conso=0)]}) == {}
