import hashlib
import json
import zipfile

import numpy as np
import pytest

from prospection import config, courbes, http
from prospection.calendrier import Calendrier


def test_interpolation_conserve_chaque_demi_heure():
    q = courbes.demi_heure_vers_quart(np.array([0.0, 8.0, 16.0, 8.0]))  # journée circulaire
    np.testing.assert_allclose(q[2:4], [6, 10])
    np.testing.assert_allclose(q.reshape(-1, 2).mean(1), [0, 8, 16, 8])


def test_jamais_negatif():
    q = courbes.demi_heure_vers_quart(np.array([0.0, 0.0, 100.0, 0.0]))
    assert q.min() >= 0
    np.testing.assert_allclose(q.reshape(-1, 2).mean(1), [0, 0, 100, 0])


def test_forme_a_l_heure_de_paris():
    # 11:00 UTC en janvier = 12:00 à Paris : la pointe doit tomber sur le quart 48 (et 49)
    series = [(f"2025-01-14T{h:02d}:{m:02d}:00Z", 50.0 if (h, m) == (11, 0) else 1.0)
              for h in range(24) for m in (0, 30)]
    f = courbes.forme(series)
    assert f.shape == (12, 3, 96)
    assert f.mean() == pytest.approx(1)
    assert f[0, 0, 48:50].min() > 3 * f[0, 0, 44]


def test_mois_absent_emprunte_un_autre_mois():
    series = [(f"2025-01-14T{h:02d}:{m:02d}:00Z", 2.0) for h in range(24) for m in (0, 30)]  # un seul jour
    f = courbes.forme(series)
    assert f.min() > 0  # aucun mois ni type de jour à zéro faute de données


def test_energie_annuelle():
    formes = {"T:P1": np.random.default_rng(0).uniform(0.5, 1.5, (12, 3, 96))}
    c = courbes.charge("T:P1", 250_000, Calendrier(2025), formes)
    assert c.shape == (35040,) and c.min() >= 0
    assert c.sum() == pytest.approx(250_000, rel=1e-9)


def test_forme_inconnue():
    with pytest.raises(KeyError, match="NAF55"):
        courbes.charge("NAF55", 1000, Calendrier(2025), {})


@pytest.mark.parametrize("naf2,secteur,mwh,attendu", [
    ("10", "INDUSTRIE", 100, "NAF10"), ("36", "INDUSTRIE", 100, "NAF3600"), ("55", "TERTIAIRE", 100, "NAF55"),
    ("84", "TERTIAIRE", 100, "NAF8411"), ("47", "TERTIAIRE", 100, "NAF4711"), ("25", "INDUSTRIE", 100, "I:P1"),
    ("25", "INDUSTRIE", 1000, "I:P4"), ("01", "AGRICULTURE", 100, "G:P1"), ("68", "AUTRE", 100, "T:P1"),
    ("56", "TERTIAIRE", 20, "PRO5610"), ("56", "TERTIAIRE", 300, "PRO5610"), ("37", "INDUSTRIE", 300, "PRO3700"), ("70", "TERTIAIRE", 100, "NAF7010"),
    ("84", "TERTIAIRE", 49, "PRO8411"), ("84", "TERTIAIRE", 50, "NAF8411"), ("55", "TERTIAIRE", 20, "PRO5510"), ("70", "TERTIAIRE", 20, "PRO7010"),
    ("87", "TERTIAIRE", 20, "PRO8790"), ("87", "TERTIAIRE", 100, "T:P1"), ("71", "TERTIAIRE", 20, "T:P1")])
def test_cle(naf2, secteur, mwh, attendu):
    assert courbes.cle(naf2, secteur, mwh, 1) == attendu
    assert attendu in courbes.LIBELLES


def test_somme_des_profils_et_valeurs_secretes():
    lignes = [{"horodate": "a", "total_energie_soutiree_wh": 3}, {"horodate": "a", "total_energie_soutiree_wh": None},
              {"horodate": "b", "total_energie_soutiree_wh": None}, {"horodate": "c", "total_energie_soutiree_wh": 4},
              {"horodate": "c", "total_energie_soutiree_wh": 1}]
    # Un profil secret rend la somme fausse : l'horodate entier est écarté, jamais lu comme 0.
    assert courbes.somme_par_horodate(lignes) == [("c", 5)]


def test_plage_secrete_remplacee_par_le_tertiaire():
    formes = {f"T:{p}": np.full((12, 3, 96), i + 1.0) for i, p in enumerate(courbes.PLAGES)}
    remplaces = courbes.completer(formes)
    assert "G:P5" in remplaces and "I:P1" in remplaces
    np.testing.assert_array_equal(formes["G:P5"], formes["T:P5"])


def test_lignes_suit_les_pages(tmp_path):
    def en_cache(url, contenu):
        (tmp_path / f"{hashlib.sha1(url.encode()).hexdigest()}.json").write_text(json.dumps(contenu))

    en_cache("http://x/1", {"results": [{"v": 1}], "next": "http://x/2"})
    en_cache("http://x/2", {"results": [{"v": 2}]})
    assert courbes.lignes("http://x/1", tmp_path) == [{"v": 1}, {"v": 2}]


def test_un_site_mesure_par_enedis_n_est_jamais_petit():
    """Enedis ne publie à l'adresse que les entreprises de plus de 36 kVA : une petite consommation n'en fait pas un petit site."""
    assert courbes.cle("84", "TERTIAIRE", 20, 1, plus_36=True) == "NAF8411"
    assert courbes.cle("84", "TERTIAIRE", 80, 4) == "PRO8411"      # 20 MWh par site


def test_profil_d_un_fichier_enedis(tmp_path):
    """Les plus grosses courbes seulement, chacune ramenée à la moyenne 1 : une grosse ne pèse pas plus qu'une petite."""
    heures = [f"2025-01-{j:02d} {h:02d}:{m:02d}:00+01:00" for j in range(1, 8) for h in range(24) for m in (0, 30)]
    puissance = {1: lambda h: 10 if h < 12 else 30, 2: lambda h: 3000 if h < 12 else 1000, 3: lambda h: 1 if h == 5 else 0, 4: lambda h: 0}
    lignes = ["ID;Horodate;Valeur"] + [f"{i};{x};{p(int(x[11:13]))}" for i, p in puissance.items() for x in heures]
    fichier = tmp_path / "courbes.zip"
    with zipfile.ZipFile(fichier, "w") as z:
        z.writestr("courbes.csv", "\n".join(lignes))
    f = courbes.profil_du_fichier(fichier, 2)
    assert f.shape == (12, 3, 96) and f.mean() == pytest.approx(1)
    np.testing.assert_allclose(f, 1, atol=1e-9)      # 0,5 puis 1,5 et 1,5 puis 0,5 : la moyenne est plate
    assert courbes.profil_du_fichier(fichier, 1)[0, 0, 20] == pytest.approx(1.5)
    assert [p.name for p in tmp_path.iterdir()] == ["courbes.zip"]


def test_fichier_enedis_sans_courbe(tmp_path):
    fichier = tmp_path / "vide.zip"
    with zipfile.ZipFile(fichier, "w") as z:
        z.writestr("courbes.csv", "ID;Horodate;Valeur\n1;2025-01-01 00:00:00+01:00;0")
    with pytest.raises(http.SourceIndisponible, match="vide.zip"):
        courbes.profil_du_fichier(fichier, 5)


def test_chaque_profil_a_sa_source():
    src = config.charger()["sources"]["enedis"]
    api = {courbes.PAR_NAF[c[:2]] for c in src["courbes"]}
    assert api | set(src["fichiers"]) | {"RES"} == set(courbes.PAR_NAF.values()) | set(courbes.PETITS.values())
