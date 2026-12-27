import json
from pathlib import Path

import numpy as np
import pytest

from prospection import config
from prospection.solaire import Meteo, maille, repartir

FIXTURES = Path(__file__).parent / "fixtures"
METEO = FIXTURES / "meteo_46.0_5.5.json"


@pytest.fixture(scope="module")
def meteo():
    return Meteo(METEO, 46.0, 5.5, config.charger()["pv"])


def test_repartition_conserve_energie():
    cosz = np.array([[0.1] * 3 + [0.2] * 3 + [0.3] * 3 + [0.4] * 3])  # 12 sous-pas, 1 heure
    np.testing.assert_allclose(repartir(np.array([10.0]), cosz), [1, 2, 3, 4])


def test_nuit():
    q = repartir(np.array([5.0]), np.full((1, 12), -0.2))
    np.testing.assert_array_equal(q, [0, 0, 0, 0])


def test_soleil_qui_se_leve_dans_l_heure():
    cosz = np.array([[-0.1] * 6 + [0.1] * 6])
    np.testing.assert_allclose(repartir(np.array([8.0]), cosz), [0, 0, 4, 4])


def test_maille():
    assert maille(45.9575, 5.3706) == (46.0, 5.5)
    assert maille(45.74, 5.10) == (45.5, 5.0)


def test_annee(meteo):
    p = meteo.par_kwc(30, 180)
    assert p.shape == (35040,) and p.min() >= 0
    assert 1000 < p.sum() < 1500  # kWh/kWc, contrôle de vraisemblance


def test_identique_au_simulateur(meteo):
    attendu = json.loads((FIXTURES / "simulateur_30_180.json").read_text())["somme_kwh_par_kwc"]
    assert meteo.par_kwc(30, 180).sum() == pytest.approx(attendu, rel=1e-3)


@pytest.mark.parametrize("debut,fin", [(0, -1), (1, None)])
def test_meteo_incomplete(tmp_path, debut, fin):
    complet = json.loads(METEO.read_text())
    fichier = tmp_path / "meteo.json"
    fichier.write_text(json.dumps({k: v[debut:fin] for k, v in complet.items()}))
    with pytest.raises(ValueError):
        Meteo(fichier, 46.0, 5.5, config.charger()["pv"])
