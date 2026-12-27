"""Les sites classés (ICPE) : un registre officiel de plus pour nommer les gros consommateurs."""
from prospection import icpe


def objet(**champs):
    p = {"nom_ets": "VANDEMOORTELE", "etat_activite": "En exploitation avec titre", "adresse": "760 avenue des Bergeries", "cd_insee": "01390", "code_naf": "10",
         "num_siret": "12345678900011", "bovins": 0, "porcs": 0, "volailles": 0, "url_fiche": "https://www.georisques.gouv.fr/x"} | champs
    return {"properties": p, "geometry": {"type": "Point", "coordinates": [5.28, 45.83]}}


def test_un_site_en_activite():
    [s] = icpe.sites([objet()], {"01390"})
    assert (s["nom"], s["numero"], s["voie"], s["naf2"], s["siret"], s["lat"]) == ("VANDEMOORTELE", "760", "avenue des bergeries", "10", "12345678900011", 45.83)


def test_un_site_absent_de_sirene_est_verifie_avant_d_etre_nomme():
    """SIRENE écarte les entreprises à diffusion restreinte et les personnes : elles ne reviennent pas par les sites classés."""
    l = [{"nom": n, "siret": s} for n, s in (("CONNU", "11111111100011"), ("RESTREINT", "22222222200011"), ("DUPONT JEAN", "33333333300011"), ("USINE", "44444444400011"), ("SANS NUMERO", None))]
    demandes = []
    r = icpe.diffusibles(l, {"11111111100011"}, lambda sirens: demandes.append(sirens) or {"333333333": {"personne": True}, "444444444": {"personne": False}})
    assert [s["nom"] for s in r] == ["CONNU", "USINE"] and demandes == [{"222222222", "333333333", "444444444"}]


def test_ni_ferme_ni_site_ferme_ni_autre_commune():
    l = [objet(etat_activite="Cessation déclarée"), objet(etat_activite="En fin d'exploitation"), objet(bovins=1), objet(code_naf="01"), objet(cd_insee="69000"), objet(nom_ets="")]
    assert icpe.sites(l, {"01390"}) == []


def test_des_champs_absents_ne_bloquent_pas():
    [s] = icpe.sites([objet(code_naf=None, num_siret=None, adresse=None)], {"01390"})
    assert (s["naf2"], s["siret"], s["numero"], s["voie"]) == (None, None, None, "")


def test_le_nom_de_la_zone_ne_cache_pas_la_rue():
    [s] = icpe.sites([objet(adresse="560 avenue Charles De Gaulle - Parc Industriel de la Plaine de l'Ain")], {"01390"})
    assert (s["numero"], s["voie"]) == ("560", "avenue charles de gaulle")
    assert icpe.sites([objet(adresse="La Gare - rue du Port")], {"01390"})[0]["voie"] == "rue du port"
