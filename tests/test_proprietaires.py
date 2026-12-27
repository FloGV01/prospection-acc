"""À qui est le terrain d'une centrale, et qui le loue : un exploitant probable, jamais sûr, avec sa preuve."""
import json

import pytest

from prospection import proprietaires as P

E = {"111111111": {"nom": "SOLEIL 1", "naf": "35.11Z", "personne": False, "mere": "GRAND GROUPE"},
     "222222222": {"nom": "COMMUNE DE BLYES", "naf": "84.11Z", "personne": False, "mere": None},
     "333333333": {"nom": "JEAN DUPONT", "naf": "35.11Z", "personne": True, "mere": None},
     "444444444": {"nom": "GARAGE X", "naf": "45.20A", "personne": False, "mere": None}}


def droit(siren="111111111", code="E", nom=None, section="AB", numero=12, m2=5000, insee="01047"):
    return {"insee": insee, "section": section, "numero": numero, "siren": siren, "nom": nom or E.get(siren, {}).get("nom", "X"), "droit": code, "m2": m2}


def test_le_locataire_du_terrain_passe_avant_son_proprietaire():
    r = P.exploitant([droit("222222222", "P"), droit("111111111", "E")], E, "2026")
    assert r == {"nom": "SOLEIL 1", "role": "locataire", "preuve": "Loue le terrain par un bail de longue durée. Propriétaires du cadastre, DGFiP 2026", "mere": "GRAND GROUPE"}


def test_sans_locataire_le_proprietaire():
    r = P.exploitant([droit("222222222", "P")], E, "2026")
    assert (r["nom"], r["role"], r["mere"]) == ("COMMUNE DE BLYES", "propriétaire", None) and r["preuve"].startswith("Propriétaire du terrain.")


@pytest.mark.parametrize("droits", [[], [droit("333333333")], [droit("999999999")], [droit("111111111", "P"), droit("222222222", "P")], [droit("111111111"), droit("444444444")]])
def test_un_particulier_un_inconnu_ou_deux_noms_ne_donnent_rien(droits):
    """Une personne, une entreprise à diffusion restreinte (absente des entités), ou un doute entre deux noms."""
    assert P.exploitant(droits, E, "2026") is None


def test_les_baux_solaires_seulement_et_la_plus_grande_parcelle():
    l = [droit(m2=100), droit(numero=13, m2=9000), droit("444444444", "R"), droit("333333333"), droit("111111111", "P", numero=20), droit(insee="01007")]
    assert [(b["insee"], b["numero"], b["nom"]) for b in P.baux(l, E)] == [("01007", 12, "SOLEIL 1"), ("01047", 13, "SOLEIL 1")]


def test_la_parcelle_sous_un_point(monkeypatch):
    vus = []
    monkeypatch.setattr(P.http, "get_json", lambda url, cache, attente_s=0: vus.append(url) or {"features": [{"properties": {"idu": "010470000B0012", "section": "0B", "numero": "0012"}}]})
    assert P.parcelle(45.8, 5.2, {"chemins": {"brut": "x"}, "sources": {"cadastre": {"url": "https://c"}}}) == ("01047", "B", 12)
    assert "5.2" in vus[0] and vus[0].startswith("https://c?geom=")


def test_hors_parcelle(monkeypatch):
    monkeypatch.setattr(P.http, "get_json", lambda *a, **k: {"features": []})
    assert P.parcelle(45.8, 5.2, {"chemins": {"brut": "x"}, "sources": {"cadastre": {"url": "https://c"}}}) is None


def test_une_zone_agrandie_ne_reprend_pas_l_ancien_extrait():
    src = {"date": "2026-11-17"}
    assert P.nom_cache(src, ["01390", "01004"]) == P.nom_cache(src, ["01004", "01390"]) != P.nom_cache(src, ["01004"])


def test_une_entite_restreinte_n_est_jamais_gardee():
    brut = {"siren": "1", "nom_complet": "SOLEIL (SOL)", "activite_principale": "35.11Z", "nature_juridique": "5710", "statut_diffusion": "O",
            "dirigeants": [{"type_dirigeant": "personne physique", "nom": "DUPONT"}, {"type_dirigeant": "personne morale", "denomination": "GROUPE", "qualite": "Président de SAS"}]}
    assert P.entite([brut], "1") == {"nom": "SOLEIL", "naf": "35.11Z", "personne": False, "mere": "GROUPE"}
    assert P.entite([brut | {"statut_diffusion": "P"}], "1") is None and P.entite([brut], "2") is None
    assert P.entite([brut | {"nature_juridique": "1000"}], "1")["personne"] is True


def test_un_nom_de_dirigeant_personne_physique_ne_sort_jamais():
    brut = {"siren": "1", "nom_complet": "SOLEIL", "activite_principale": "35.11Z", "nature_juridique": "5710", "statut_diffusion": "O", "dirigeants": [{"type_dirigeant": "personne physique", "nom": "DUPONT"}]}
    assert "DUPONT" not in json.dumps(P.entite([brut], "1")) and P.entite([brut], "1")["mere"] is None


def test_ni_auditeur_ni_administrateur_ne_passe_pour_la_mere():
    """Le registre donne parfois un auditeur sous « Autre », ou un administrateur sans qualité."""
    brut = {"siren": "1", "nom_complet": "USINE", "activite_principale": "35.11Z", "nature_juridique": "5710", "statut_diffusion": "O"}
    d = lambda nom, qualite: {"type_dirigeant": "personne morale", "denomination": nom, "qualite": qualite}
    assert P.entite([brut | {"dirigeants": [d("AUDIT ET AUTRES", "Autre")]}], "1")["mere"] is None and P.entite([brut | {"dirigeants": [d("REGION", None)]}], "1")["mere"] is None
    assert P.entite([brut | {"dirigeants": [d("GROUPE", "Président de SAS"), d("AUDIT", "Commissaire aux comptes titulaire"), d("AUTRE", "Administrateur")]}], "1")["mere"] == "GROUPE"
    assert P.entite([brut | {"dirigeants": [d("GERANTE", "Gérant")]}], "1")["mere"] == "GERANTE"


def test_plusieurs_societes_au_conseil_aucune_n_est_la_mere():
    brut = {"siren": "1", "nom_complet": "GRAND PRODUCTEUR", "activite_principale": "35.11Z", "nature_juridique": "5710", "statut_diffusion": "O",
            "dirigeants": [{"type_dirigeant": "personne morale", "denomination": x, "qualite": "Associé"} for x in ("REGION A", "REGION B")]}
    assert P.entite([brut], "1")["mere"] is None
