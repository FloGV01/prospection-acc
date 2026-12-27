"""Les emplacements possibles d'une centrale : des indices classés, jamais une preuve."""
from datetime import date

import pytest

from prospection import indices
from prospection.centrales import Centrale

REGLES = {"rapport_min": 0.4, "rapport_max": 2.5, "kwc_par_m2": 0.15, "meme_site_m": 60, "deja_pris_m": 150, "maximum": 8,
          "accord_m": 200, "societes_max": 4}
LAT, LON = 45.85, 5.27
M = 1 / 111_200          # un mètre, en degrés de latitude


def centrale(kw=200.0, jour=date(2024, 5, 1), insee="01047", ident="C1"):
    return Centrale(id=ident, nom="TEST", insee=insee, commune="Blyes", kw=kw, date_service=jour, kwh_injecte=None)


def site(kwc=200.0, au_nord_m=0, sources=("toit",), vu=2024, insee="01047"):
    return {"insee": insee, "lat": LAT + au_nord_m * M, "lon": LON, "sources": list(sources), "kwc": {s: kwc for s in sources}, "vu": vu}


def test_rapport_de_taille():
    tailles = [70, 90, 200, 490, 510]
    gardes = indices.proposer(centrale(200), [site(k, i * 500) for i, k in enumerate(tailles)], [], [], REGLES)
    assert sorted(p["kwc"] for p in gardes) == [90, 200, 490]
    assert gardes[0]["kwc"] == 200                        # la taille la plus proche d'abord


def test_vu_trop_tot_ecarte():
    c = centrale(jour=date(2024, 5, 1))
    assert not indices.proposer(c, [site(vu=2021)], [], [], REGLES)
    assert indices.proposer(c, [site(vu=2023)], [], [], REGLES)
    assert indices.proposer(centrale(jour=None), [site(vu=2012)], [], [], REGLES)       # date inconnue : on garde


def test_site_deja_pris():
    prises = [{"id": "AUTRE", "nom": "PARKING NORD", "lat": LAT + 40 * M, "lon": LON}]
    r = indices.proposer(centrale(), [site(200), site(120, 900)], prises, [], REGLES)
    assert [p["kwc"] for p in r] == [120, 200]
    assert "déjà attribué à PARKING NORD" in r[1]["raison"] and "déjà" not in r[0]["raison"]


def test_sa_propre_position_ne_le_rend_pas_pris():
    prises = [{"id": "C1", "nom": "TEST", "lat": LAT, "lon": LON}]
    assert "attribué" not in indices.proposer(centrale(), [site()], prises, [], REGLES)[0]["raison"]


def test_doublon_des_deux_sources():
    a = [site(200, 0, ("toit",), 2024)]
    b = [site(150, 45, ("satellite",), None), site(90, 400, ("satellite",), None)]
    r = indices.reunir(a, b, REGLES["meme_site_m"])
    assert len(r) == 2 and r[0]["sources"] == ["toit", "satellite"] and r[0]["kwc"] == {"toit": 200, "satellite": 150} and r[0]["vu"] == 2024
    raison = indices.proposer(centrale(), r, [], [], REGLES)[0]["raison"]
    assert raison == "Vu sur photo dès 2024 et par satellite, environ 200 kWc"


def test_repere_en_premier():
    reperes = [{"id_centrale": "C1", "lat": LAT + 900 * M, "lon": LON, "surete": "probable", "raison": "seul toit restant"},
               {"id_centrale": "C2", "lat": LAT, "lon": LON, "surete": "sûr", "raison": "autre"}]
    r = indices.proposer(centrale(), [site(200), site(190, 900)], [], reperes, REGLES)
    assert [p["source"] for p in r] == ["repere", "toit"] and r[0]["kwc"] == 190          # le site du repère n'est pas répété
    assert r[0]["raison"].startswith("Repéré le 24/12, probable : seul toit restant")


def test_raison_sans_chiffre_presente_comme_mesure():
    r = indices.proposer(centrale(1832), [site(1815.075, 0, ("satellite",), None)], [], [], REGLES)
    assert r[0]["raison"] == "Surface vue par satellite, environ 1 800 kWc"


def test_autre_commune_ecartee():
    assert not indices.proposer(centrale(), [site(insee="01390")], [], [], REGLES)


def test_huit_au_plus():
    assert len(indices.proposer(centrale(), [site(200, i * 300) for i in range(12)], [], [], REGLES)) == 8


def test_reperes_illisibles_refuses(tmp_path):
    f = tmp_path / "r.csv"
    f.write_text("id_centrale,lat,lon,surete,raison\nC1,45.8,5.2,certain,x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        indices.lire_reperes(f)


# Les noms en renfort des photos

def declaree(texte="SIRENE, même nom : X", nom=True, au_nord_m=0):
    return {"lat": LAT + au_nord_m * M, "lon": LON, "texte": texte, "nom": nom}


def test_photo_et_nom_au_meme_endroit_passent_devant():
    r = indices.proposer(centrale(200), [site(200, 900), site(120)], [], [], REGLES, [declaree(au_nord_m=60)])
    assert [p["kwc"] for p in r] == [120, 200]
    assert r[0]["raison"].endswith("kWc. SIRENE, même nom : X, à 60 m") and len(r) == 2, "dite une fois, avec la photo"


def test_un_nom_seul_vient_apres_les_photos():
    r = indices.proposer(centrale(200), [site(200)], [], [], REGLES, [declaree("Société solaire", False, 5000), declaree(au_nord_m=3000)])
    assert [p["raison"] for p in r[1:]] == ["SIRENE, même nom : X", "Société solaire"] and r[1]["kwc"] is None and r[1]["source"] == "nom"


def test_societe_solaire_deja_attribuee_ecartee():
    prises = [{"id": "AUTRE", "nom": "N", "lat": LAT, "lon": LON}]
    assert indices.proposer(centrale(), [], prises, [], REGLES, [declaree(nom=False)]) == []
    assert len(indices.proposer(centrale(), [], prises, [], REGLES, [declaree()])) == 1


def test_pas_plus_de_quatre_societes_solaires():
    l = [declaree(f"S{i}", False, 1000 * i) for i in range(1, 9)]
    assert len(indices.proposer(centrale(), [], [], [], REGLES, l)) == 4


BAIL = {"insee": "01047", "lat": LAT, "lon": LON, "texte": "Terrain loué par SOLEIL 1", "nom": False, "bail": True, "exploitant": {"nom": "SOLEIL 1"}}


def test_un_terrain_loue_passe_avant_les_autres_panneaux():
    r = indices.proposer(centrale(), [site(200, 900), site(150, 50)], [], [], REGLES, [BAIL])
    assert r[0]["kwc"] == 150 and r[0]["exploitant"] == {"nom": "SOLEIL 1"} and r[0]["raison"].endswith("Terrain loué par SOLEIL 1, à 50 m")
    assert "exploitant" not in r[1]


def test_un_terrain_loue_sans_panneaux_vus_reste_une_piste():
    """Une centrale récente n'est encore sur aucune photo."""
    r = indices.proposer(centrale(), [], [], [], REGLES, [BAIL, {"insee": "01047", "lat": LAT + 500 * M, "lon": LON, "texte": "Société solaire", "nom": False}])
    assert [p["raison"] for p in r] == ["Terrain loué par SOLEIL 1", "Société solaire"] and r[0]["source"] == "bail" and r[0]["exploitant"]


def test_un_terrain_loue_deja_occupe_n_est_pas_propose():
    assert not indices.proposer(centrale(), [], [{"id": "AUTRE", "nom": "X", "lat": LAT, "lon": LON}], [], REGLES, [BAIL])


def test_les_baux_ne_prennent_pas_la_place_des_societes():
    autres = [{"insee": "01047", "lat": LAT + i * 500 * M, "lon": LON, "texte": f"Société {i}", "nom": False} for i in range(1, 5)]
    assert len(indices.proposer(centrale(), [], [], [], REGLES, [BAIL, *autres])) == 5
