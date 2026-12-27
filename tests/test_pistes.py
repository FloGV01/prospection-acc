"""Des noms possibles pour un voisin sans nom : jamais confirmés ici, toujours avec la raison."""
from prospection import pistes
from prospection.consommateurs import Consommateur
from prospection.entreprises import Etablissement
from prospection.estimation import Ratios

CFG = {"maximum": 3, "score_max": 4.0, "ecart_max": 2.5, "surs": 2.0, "marge": 1.0, "taille": 3.0, "numero": 1.5, "reclamee": 0.5, "classe": 0.5, "autre_activite": 1.0, "classe_min_mwh": 300}
RATIOS = Ratios({"10": 10_000}, {"INDUSTRIE": 10_000, "TERTIAIRE": 5_000})
UN_KM = 1 / 111.2


def site(**champs):
    d = dict(id="m-1", nom="RUE DU PORT", mention_nom="inconnue", naf2="10", secteur="INDUSTRIE", insee="01002", adresse="RUE DU PORT", lat=45.9, lon=5.2,
             precision="rue", kwh_an=350_000, kwh_bas=0, kwh_haut=0, confiance="A", origine="", cle_courbe="NAF10")
    return Consommateur(**(d | champs))


def etab(siret, nom="BISCUITS SA", effectif=34.5, voie="rue du port", km=0.0, **champs):
    d = dict(siret=siret, nom=nom, enseigne=None, naf="10.72Z", naf2="10", effectif=effectif, adresse="", numero=None, voie=voie, insee="01002", lat=45.9 + km * UN_KM, lon=5.2)
    return Etablissement(**(d | champs))


def noms(consos, etabs, classes=()):
    pistes.proposer(consos, etabs, RATIOS, CFG, classes)
    return [[p["nom"] for p in c.pistes] for c in consos]


def test_meme_rue_et_meme_activite():
    c = site()
    assert noms([c], [etab("1")]) == [["BISCUITS SA"]]
    assert c.pistes == [{"nom": "BISCUITS SA", "indice": "même rue, même activité", "forte": True}] and c.mention_nom == "inconnue", "proposé, jamais confirmé"


def test_une_autre_activite_ou_commune_n_est_pas_une_piste():
    assert noms([site()], [etab("1", naf2="47"), etab("2", insee="01003")]) == [[]]


def test_le_plus_proche_et_de_la_bonne_taille_d_abord():
    l = [etab("1", "LOIN", voie="route de lyon", km=1.2), etab("2", "PROCHE", voie="route de lyon", km=0.1), etab("3", "MINUSCULE", voie="route de lyon", km=0.1, effectif=1.5)]
    assert noms([site()], l) == [["PROCHE", "MINUSCULE"]]


def test_raison_dite_avec_la_distance():
    c = site()
    noms([c], [etab("2", "PROCHE", voie="route de lyon", km=0.2)])
    assert c.pistes[0]["indice"] == "même activité, à 0,2 km"
    c = site(precision="zone")
    noms([c], [etab("2", "PROCHE", voie="route de lyon", km=0.2)])
    assert c.pistes[0]["indice"] == "même activité, même commune", "la position du site est trop vague pour dire une distance"


def test_deux_candidats_proches_aucun_n_est_fort():
    c = site()
    noms([c], [etab("1", "A"), etab("2", "B")])
    assert [p["forte"] for p in c.pistes] == [False, False]


def test_seule_de_son_activite_mais_pas_de_la_bonne_taille():
    c = site(precision="zone", kwh_an=20_000_000)
    noms([c], [etab("1")])
    assert not any(p["forte"] for p in c.pistes)


def test_trois_au_plus_et_sans_doublon():
    assert len(noms([site()], [etab(str(i), f"E{i}") for i in range(9)])[0]) == 3
    assert noms([site()], [etab("1", "A"), etab("2", "A")]) == [["A"]]


def test_un_voisin_nomme_est_laisse_tranquille():
    c = site(mention_nom="identifiée")
    assert noms([c], [etab("1")]) == [[]]


def test_l_enseigne_d_abord_sauf_pour_une_administration():
    assert noms([site()], [etab("1", "HOLDIS", enseigne="LECLERC")]) == [["LECLERC"]]
    assert noms([site(naf2="84", secteur="TERTIAIRE")], [etab("1", "COMMUNE DE BLYES", enseigne="MAIRIE", naf2="84")]) == [["COMMUNE DE BLYES"]]


def test_une_entreprise_deja_reconnue_ailleurs_n_est_plus_proposee():
    autre = site(id="m-2", mention_nom="identifiée", siret="1")
    assert noms([site(), autre], [etab("1")])[0] == []


def test_un_effectif_ou_une_position_inconnus_ne_bloquent_pas():
    assert noms([site(kwh_an=30_000)], [etab("1", effectif=None, lat=None, lon=None)]) == [["BISCUITS SA"]]


def classe(nom="GRANDE USINE", siret="9", naf2="10", voie="rue du port", numero=None, km=0.0, insee="01002"):
    return {"nom": nom, "siret": siret, "naf2": naf2, "voie": voie, "numero": numero, "insee": insee, "adresse": voie, "lat": 45.9 + km * UN_KM, "lon": 5.2}


def test_le_numero_de_rue_departage():
    c = site(adresse="12 RUE DU PORT")
    assert noms([c], [etab("1", "A", numero="40"), etab("2", "B", numero="12")])[0][0] == "B"
    assert c.pistes[0] == {"nom": "B", "indice": "même adresse, même activité", "forte": True}


def test_un_site_classe_absent_de_sirene_est_propose():
    c = site(adresse="ALLEE DES PINS", kwh_an=4_000_000)
    assert noms([c], [], [classe(voie="allee des pins")]) == [["GRANDE USINE"]]
    assert c.pistes[0]["indice"] == "même rue, même activité, site classé"


def test_un_site_classe_deja_dans_sirene_n_est_pas_un_doublon():
    c = site()
    assert noms([c], [etab("9"), etab("2", "AUTRE")], [classe("BISCUITS SA - USINE", siret="9")])[0] == ["BISCUITS SA", "AUTRE"]
    assert c.pistes[0]["indice"] == "même rue, même activité, site classé"


def test_une_autre_activite_dans_la_meme_rue_seulement_pour_un_gros_site_classe():
    l = [classe(naf2="52")]
    assert noms([site(kwh_an=900_000)], [], l) == [["GRANDE USINE"]] and noms([site(kwh_an=20_000)], [], l) == [[]]
    assert noms([site(kwh_an=900_000)], [], [classe(naf2="52", voie="route de lyon")]) == [[]]
    c = site(kwh_an=900_000)
    noms([c], [], l)
    assert c.pistes[0] == {"nom": "GRANDE USINE", "indice": "même rue, site classé, autre activité", "forte": False}


def test_le_meme_nom_n_est_pas_fort_pour_deux_sites():
    """Le site qui lui ressemble le plus le garde ; l'autre propose d'abord le nom resté libre."""
    a, b = site(id="m-1", kwh_an=350_000), site(id="m-2", kwh_an=700_000)
    noms([b, a], [etab("1", "PRES", effectif=34.5), etab("2", "LOIN", effectif=74.5, km=.3)])
    assert a.pistes[0]["nom"] == "PRES" and b.pistes[0]["nom"] == "LOIN"
    seul_a, seul_b = site(id="m-1", kwh_an=350_000), site(id="m-2", kwh_an=700_000)
    noms([seul_b, seul_a], [etab("1", "PRES")])
    assert seul_a.pistes[0]["forte"] and not seul_b.pistes[0]["forte"] and seul_b.pistes[0]["nom"] == "PRES"


def test_une_commune_garde_ses_batiments():
    l = [site(id=f"m-{i}", naf2="84", secteur="TERTIAIRE", kwh_an=170_000) for i in (1, 2)]
    assert noms(l, [etab("1", "COMMUNE DE BLYES", naf2="84")]) == [["COMMUNE DE BLYES"]] * 2 and l[0].pistes == l[1].pistes


def test_une_rue_ecrite_de_deux_facons():
    c = site(adresse="AVENUE CHARLES DE GAULLE")
    assert noms([c], [etab("1", voie="avenue du general de gaulle")]) == [["BISCUITS SA"]] and c.pistes[0]["indice"].startswith("même rue")


def test_un_autre_numero_de_la_rue_est_dit():
    c = site(adresse="650 RUE DU PORT")
    noms([c], [etab("1", numero="760")])
    assert c.pistes[0]["indice"] == "même rue, au 760, même activité"


def test_une_longue_rue_ne_penalise_pas_un_site_sans_numero():
    """Sans numéro, le site est placé au milieu de la rue : l'entreprise peut être à 1 km, au bout de la même rue."""
    c = site()
    assert noms([c], [etab("1", "AU BOUT", km=1.2), etab("2", "AILLEURS", voie="route de lyon", km=.3)])[0][0] == "AU BOUT"
