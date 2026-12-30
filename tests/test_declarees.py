"""Où une centrale peut être, d'après les noms : SIRENE et les lieux de l'IGN. Des pistes, jamais une position."""
from datetime import date

from prospection import declarees, entreprises
from prospection.centrales import Centrale
from prospection.entreprises import Etablissement

LAT, LON = 45.85, 5.27
REGLES = {"adresses_m": 40, "refus_m": 100, "creee_avant_ans": 5, "creee_apres_ans": 1}


def centrale(nom, commune="Blyes", jour=None):
    return Centrale(id="C1", nom=nom, insee="01047", commune=commune, kw=200.0, date_service=jour, kwh_injecte=None)


def etab(nom, naf="10.71C", enseigne=None, adresse="12 RUE DU PORT 01150 BLYES", lat=LAT, **champs):
    return Etablissement(**(dict(siret=nom, nom=nom, enseigne=enseigne, naf=naf, naf2=naf[:2], effectif=None, adresse=adresse, numero=None, voie="", insee="01047", lat=lat, lon=LON) | champs))


def textes(c, noms=(), solaires=(), lieux=(), refus=None):
    return [(p["texte"], p["nom"]) for p in declarees.pistes(c, list(noms), list(solaires), list(lieux), REGLES, refus)]


def test_un_mot_du_nom_suffit_pour_une_piste():
    l = [etab("BERNIN DAMIANS MENUISERIE"), etab("BOULANGERIE X")]
    assert textes(centrale("BERNIN"), l) == [("SIRENE, même nom : BERNIN DAMIANS MENUISERIE, 12 Rue du Port", True)]


def test_un_mot_de_metier_ou_la_commune_ne_suffit_pas():
    assert textes(centrale("GROUPE SCOLAIRE BLYES"), [etab("GROUPE BLYES SERVICES")]) == []


def test_le_nom_peut_etre_dans_l_adresse():
    [(t, _)] = textes(centrale("INTERMARCHE"), [etab("SUSHI SAS", adresse="CC INTERMARCHE RTE DE LYON 01150 BLYES")])
    assert t == "SIRENE, même nom : SUSHI SAS, Cc Intermarche Rte de Lyon"


def test_societe_solaire_de_la_commune():
    s = etab("PHEBUS INVEST 05", "35.11Z", "GAEC DES TREFLES", "AU PLAT 01230 ARANDAS")
    assert textes(centrale(None), solaires=[s]) == [("Société solaire déclarée ici : PHEBUS INVEST 05 (GAEC DES TREFLES), Au Plat", False)]


def test_un_particulier_n_est_jamais_montre_sans_lien_avec_le_nom():
    p = etab("PIERRE DURAND", "35.11Z", personne=True)
    assert textes(centrale(None), solaires=[p]) == [] and textes(centrale("TOTEM"), solaires=[p]) == []
    assert textes(centrale("DURAND 01"), solaires=[p]) == [("SIRENE, entreprise individuelle, nom non montré : 12 Rue du Port", True)], "l'adresse aide à placer, le nom ne sort pas"


def test_le_nom_d_un_particulier_ne_sort_jamais():
    p = etab("PIERRE DURAND", enseigne="FERME DURAND", adresse="LES COURTANES 01150 BLYES", personne=True)
    for nom in ("DURAND 01", "LES COURTANES"):
        [(t, _)] = textes(centrale(nom), [p])
        assert "DURAND" not in t.upper() and "Les Courtanes" in t
    assert textes(centrale("DURAND"), [etab("PIERRE DURAND", adresse="", personne=True)]) == [("SIRENE, entreprise individuelle, nom non montré", True)]


def test_forme_juridique_lue():
    r = {"nom_complet": "X", "statut_diffusion": "O", "matching_etablissements": [{"siret": "1", "statut_diffusion_etablissement": "O", "etat_administratif": "A"}]}
    assert [entreprises.depuis_resultats([r | {"nature_juridique": n}])[0].personne for n in ("1000", "5710")] == [True, False]


def test_le_nom_et_le_solaire_d_abord():
    noms = [etab("RAMBAUD", lat=LAT + .01), etab("TENGO 6 RAMBAUD", "35.11Z", lat=LAT + .02)]
    r = textes(centrale("Rambaud existant"), noms, [etab("AUTRE SOLAIRE", "35.11Z", lat=LAT + .03)])
    assert [t.split(" : ")[1].split(",")[0] for t, _ in r] == ["TENGO 6 RAMBAUD", "RAMBAUD", "AUTRE SOLAIRE"]


def test_une_adresse_deja_refusee_n_est_pas_reproposee():
    l = [etab("MIROCLO"), etab("MIROCLO", lat=LAT + .02)]
    assert len(textes(centrale("MIROCLO"), l, refus=(LAT, LON))) == 1


def test_un_meme_endroit_une_seule_fois():
    assert len(textes(centrale("MIROCLO"), [etab("MIROCLO"), etab("MIROCLO GROUPE", lat=LAT + .0001)])) == 1


def test_lieux_de_l_ign():
    carre = {"type": "Polygon", "coordinates": [[[5.27, 45.85], [5.271, 45.85], [5.271, 45.851], [5.27, 45.851], [5.27, 45.85]]]}
    lieu = lambda nom, nature, insee="01047": {"nom": nom, "nature": nature, "insee": insee, "lat": 45.8505, "lon": 5.2705}
    assert textes(centrale("Groupe scolaire"), lieux=[lieu("École du Port", "Enseignement primaire"), lieu("Stade", "Stade")]) == [("IGN : École du Port", True)]
    assert textes(centrale("MARPA"), lieux=[lieu("Marpa les Courtanes", "Maison de retraite"), lieu("Marpa", "Mairie", "01002")]) == [("IGN : Marpa les Courtanes", True)]
    assert declarees.lire_lieux([{"geometry": carre, "properties": {"toponyme": "Marpa", "nature": "Mairie"}}, {"geometry": carre, "properties": {}}], {"01047": _forme(carre)})[0]["insee"] == "01047"


def _forme(g):
    from shapely.geometry import shape
    return shape(g).buffer(.01)


def test_sans_position_pas_de_piste():
    assert textes(centrale("MIROCLO"), [etab("MIROCLO", lat=None)]) == []


def test_societe_creee_autour_de_la_mise_en_service():
    s = lambda nom, cree, n: etab(nom, "35.11Z", cree=cree, lat=LAT + n * .01)
    l = [s("VIEILLE", "2017-01-01", 1), s("SANS DATE", None, 2), s("AVANT", "2021-06-01", 3), s("PROCHE", "2024-04-01", 4), s("APRES", "2025-12-01", 5)]
    assert [t.split(" : ")[1].split(",")[0] for t, _ in textes(centrale(None, jour=date(2024, 5, 1)), solaires=l)] == ["PROCHE", "AVANT", "SANS DATE"]
    assert len(textes(centrale(None), solaires=l)) == 5, "sans date de mise en service, on garde tout"


def test_l_hydraulique_n_est_pas_du_solaire():
    assert textes(centrale(None), solaires=[etab("USINE HYDROELECTRIQUE DE L'ALBARINE", "35.11Z")]) == []


def test_un_meme_texte_une_seule_fois_et_sans_sigle_repete():
    l = [etab("SERFIM (SERFIM)", "35.11Z"), etab("SERFIM (SERFIM)", "35.11Z", lat=LAT + .01, siret="2")]
    assert textes(centrale(None), solaires=l) == [("Société solaire déclarée ici : SERFIM, 12 Rue du Port", False)]


def test_adresse_lisible():
    assert declarees._voie("155 RUE DU PLAN D'EAU 01500 AMBRONAY") == "155 Rue du Plan d'Eau"
    assert declarees._voie("LE VARAMBIER 01500 DOUVRES") == "Le Varambier"
