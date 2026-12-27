import numpy as np
import pytest

from prospection import bilan
from prospection.calendrier import Calendrier

P = np.array([10., 10., 0., 4.])
C = np.array([[2., 20., 5., 1.], [3., 0., 5., 1.]])
CAL = Calendrier(2025)


def test_partage():
    r = bilan.partager(P, C)
    assert r.total_kwh == 17
    np.testing.assert_allclose(r.par_conso, [13, 4])
    assert r.autoconsommation == pytest.approx(17 / 24) and r.autoproduction == pytest.approx(17 / 37)


def test_sans_consommateur():
    r = bilan.partager(P, np.empty((0, 4)))
    assert (r.total_kwh, r.autoconsommation, r.autoproduction) == (0, 0, None) and len(r.par_conso) == 0


def test_regularite_constante():
    assert bilan.seul(np.ones(CAL.n), np.full(CAL.n, 2.0), CAL) == (CAL.n, 1.0)


def test_ferme_le_week_end():
    conso = np.where(CAL.type_jour == 0, 2.0, 0.0)
    absorbe, regularite = bilan.seul(np.ones(CAL.n), conso, CAL)
    assert regularite == 0.0 and absorbe == (CAL.type_jour == 0).sum()


def test_ferme_l_ete():
    conso = np.where(np.isin(CAL.mois, [6, 7]), 0.25, 1.0)
    assert bilan.seul(np.ones(CAL.n), conso, CAL)[1] == pytest.approx(0.25)


@pytest.mark.parametrize("absorbe,regularite,attendu", [
    (50_000, 0.6, "bon"), (49_999, 1.0, "moyen"), (50_000, 0.599, "moyen"),
    (10_000, 0.0, "moyen"), (9_999, 1.0, "faible"), (0, 0.0, "faible")])
def test_verdict_aux_bornes(absorbe, regularite, attendu):
    cfg = {"verdict": {"bon_mwh": 50, "bon_regularite": 0.6, "moyen_mwh": 10}}
    assert bilan.verdict(absorbe, regularite, cfg) == attendu
