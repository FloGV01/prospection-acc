from prospection import entreprises


def resultat(nom="BOULANGERIE DUPONT", statut="O", statut_etab="O", tranche="11",
             adresse="12 AV DU GENERAL SARRAIL 01500 AMBERIEU-EN-BUGEY"):
    return {"nom_complet": nom, "statut_diffusion": statut, "matching_etablissements": [{
        "siret": "1", "statut_diffusion_etablissement": statut_etab, "etat_administratif": "A",
        "activite_principale": "10.71C", "tranche_effectif_salarie": tranche, "adresse": adresse,
        "commune": "01004", "latitude": "45.95", "longitude": "5.34", "liste_enseignes": None,
        "nom_commercial": None}]}


def test_etablissement_lu():
    [e] = entreprises.depuis_resultats([resultat()])
    assert (e.siret, e.naf2, e.effectif, e.insee, e.numero, e.voie) == \
        ("1", "10", 14.5, "01004", "12", "avenue du general sarrail")
    assert (e.lat, e.lon) == (45.95, 5.34)


def test_diffusion_restreinte():
    assert entreprises.depuis_resultats([resultat(statut_etab="P")]) == []
    assert entreprises.depuis_resultats([resultat(statut="P")]) == []
    assert entreprises.depuis_resultats([resultat(adresse="[PROTÉGÉ]")]) == []


def test_effectif_inconnu():
    [e] = entreprises.depuis_resultats([resultat(tranche="NN")])
    assert e.effectif is None


def test_normaliser():
    assert entreprises.normaliser("S.A.S. Dupont-Énergie") == "dupont energie"
    assert entreprises.normaliser("Rue de l’Industrie") == entreprises.normaliser("Rue de l'Industrie")


def test_adresse():
    assert entreprises.decouper_adresse("GARE SNCF 10 PLACE DE LA GARE 01500 AMBERIEU") == ("10", "place de la gare")
    assert entreprises.decouper_adresse("RTE DE LYON") == (None, "route de lyon")
    assert entreprises.decouper_adresse("5 BIS CHE DES VIGNES") == ("5", "chemin des vignes")
