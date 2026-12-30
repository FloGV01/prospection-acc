"""Noms confirmés par Florent, dans donnees/noms.csv : le site mesuré prend son nom, son double estimé disparaît."""
import inspect

import pytest

from prospection import config, noms, run
from prospection.consommateurs import Consommateur

ENTETE = "id,nom,siret,preuve,vu,zone\n"
LIGNE = "m-000000000001,Verrerie,12345678900011,seule verrerie de la commune,2026-12-26,240100883"


def ecrire(tmp_path, *lignes):
    fichier = tmp_path / "noms.csv"
    fichier.write_text(ENTETE + "\n".join(lignes), encoding="utf-8")
    return fichier


def site(**champs):
    d = dict(id="m-000000000001", nom="ST GOBAIN", mention_nom="inconnue", naf2="23", secteur="INDUSTRIE", insee="01202", adresse="ST GOBAIN", lat=45.9, lon=5.3,
             precision="zone", kwh_an=71e6, kwh_bas=0, kwh_haut=0, confiance="A", origine="mesurée", cle_courbe="NAF23", candidats=["AUTRE"])
    return Consommateur(**(d | champs))


def test_le_site_prend_le_nom_confirme_et_son_double_est_couvert(tmp_path):
    c, autre = site(), site(id="m-000000000002")
    assert noms.appliquer([c, autre], noms.lire(ecrire(tmp_path, LIGNE))) == {"12345678900011"}
    assert (c.nom, c.mention_nom, c.siret, c.candidats) == ("Verrerie", "confirmée", "12345678900011", [])
    assert (c.kwh_an, c.confiance, c.origine) == (71e6, "A", "mesurée"), "la mesure ne bouge pas"
    assert autre.mention_nom == "inconnue"


def test_sans_fichier_rien_ne_change(tmp_path):
    assert noms.appliquer([site()], noms.lire(tmp_path / "absent.csv")) == set()


def test_un_site_disparu_arrete_tout(tmp_path):
    with pytest.raises(noms.FichierInvalide, match="m-000000000001"):
        noms.appliquer([], noms.lire(ecrire(tmp_path, LIGNE)))


@pytest.mark.parametrize("ligne", [LIGNE.replace("m-0", "e-0"), LIGNE.replace("Verrerie", ""), LIGNE.replace("00011", "11"),
                                   LIGNE.replace("seule verrerie de la commune", ""), LIGNE.replace("2026-12-26", "hier"), LIGNE + "\n" + LIGNE])
def test_une_ligne_mal_ecrite_est_refusee(tmp_path, ligne):
    with pytest.raises(noms.FichierInvalide):
        noms.lire(ecrire(tmp_path, ligne))


def test_la_preparation_applique_les_noms_avant_les_pistes_et_les_estimations():
    code = inspect.getsource(run.preparer)
    assert code.index("rapprocher(") < code.index("noms.appliquer(") < code.index("pistes.proposer(") < code.index("estimation.estimer(")


def test_le_vrai_fichier_se_lit():
    assert len(noms.lire(config.RACINE / "donnees" / "noms.csv")) >= 6


# Noms trouvés par recherche : proposés avec leur preuve, jamais présentés comme sûrs.
PROBABLE = "cle,nom,preuve,vu,zone\nabcdef012345,Scierie Dupont,seule scierie de la rue,2026-12-27,240100883\n"


def probables(tmp_path, texte=PROBABLE):
    fichier = tmp_path / "noms-probables.csv"
    fichier.write_text(texte, encoding="utf-8")
    return noms.lire_probables(fichier)


def test_un_nom_trouve_reste_probable_avec_sa_preuve(tmp_path):
    voisins = [{"cle": "abcdef012345", "nom": None, "mention_nom": "inconnue", "pistes": [{"nom": "AUTRE", "indice": "même rue"}]}, {"cle": "0" * 12, "nom": None, "mention_nom": "inconnue"}]
    assert noms.proposer(voisins, probables(tmp_path)) == 1
    assert voisins[0] == {"cle": "abcdef012345", "nom": "Scierie Dupont", "mention_nom": "probable", "preuve": "seule scierie de la rue", "pistes": [{"nom": "AUTRE", "indice": "même rue"}]}
    assert voisins[1]["mention_nom"] == "inconnue"


@pytest.mark.parametrize("mention", ["confirmée", "identifiée", "probable"])
def test_un_nom_deja_connu_n_est_pas_remplace(tmp_path, mention):
    voisins = [{"cle": "abcdef012345", "nom": "Vrai nom", "mention_nom": mention}]
    noms.proposer(voisins, probables(tmp_path)); assert voisins[0]["nom"] == "Vrai nom" and "preuve" not in voisins[0]


@pytest.mark.parametrize("avant, apres", [("abcdef012345", "m-1"), ("Scierie Dupont", ""), ("seule scierie de la rue", ""), ("2026-12-27", "hier"), ("cle,", "id,")])
def test_un_nom_probable_mal_ecrit_est_refuse(tmp_path, avant, apres):
    with pytest.raises(noms.FichierInvalide):
        probables(tmp_path, PROBABLE.replace(avant, apres))


def test_un_nom_probable_dont_le_site_a_disparu_se_dit(tmp_path):
    with pytest.raises(noms.FichierInvalide, match="abcdef012345"):
        noms.proposer([], probables(tmp_path))


def test_l_app_recoit_les_noms_probables():
    from prospection import app
    code = inspect.getsource(app.exporter); assert code.index("noms.proposer(") < code.rindex("ecrire(")
    assert len(noms.lire_probables(config.RACINE / "donnees" / "noms-probables.csv")) >= 15


# Une ligne appartient à une zone : exigée chez elle, appliquée ailleurs si le site y est (les zones voisines se chevauchent).

@pytest.mark.parametrize("zone, arrete", [("240100883", True), ("240100610", False)])
def test_un_site_disparu_n_arrete_que_sa_zone(tmp_path, zone, arrete):
    for appel in (lambda: noms.appliquer([], noms.lire(ecrire(tmp_path, LIGNE)), zone), lambda: noms.proposer([], probables(tmp_path), zone)):
        if arrete:
            with pytest.raises(noms.FichierInvalide):
                appel()
        else:
            assert not appel()


def test_un_nom_d_une_zone_voisine_sert_si_le_site_est_la(tmp_path):
    c = site()
    assert noms.appliquer([c], noms.lire(ecrire(tmp_path, LIGNE)), "240100610") == {"12345678900011"} and c.nom == "Verrerie"


def test_une_ligne_sans_zone_est_refusee(tmp_path):
    with pytest.raises(noms.FichierInvalide):
        noms.lire(ecrire(tmp_path, LIGNE.replace("240100883", "")))
    with pytest.raises(noms.FichierInvalide):
        probables(tmp_path, PROBABLE.replace("240100883", "ici"))
