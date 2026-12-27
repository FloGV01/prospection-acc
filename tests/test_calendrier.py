from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from prospection.calendrier import Calendrier

PARIS = ZoneInfo("Europe/Paris")


def compte_quarts(cal, jour):
    """Nombre de quarts d'heure du calendrier qui tombent ce jour-là à Paris."""
    cible = date.fromisoformat(jour)
    debut = int(datetime(cible.year, cible.month, cible.day, tzinfo=PARIS).timestamp())
    suivant = cible + timedelta(days=1)
    fin = int(datetime(suivant.year, suivant.month, suivant.day, tzinfo=PARIS).timestamp())
    return sum(1 for i in range(cal.n) if debut <= cal.t0 + 900 * i < fin)


def test_annee_2025():
    c = Calendrier(2025)
    assert c.n == 35040
    assert c.t0 == 1735686000  # 2024-12-31T23:00Z
    assert c.idx[0] == 2 * 96  # 1er janvier, férié, 00:00
    i = (1751364000 - c.t0) // 900  # mardi 1er juillet 2025, 12:00 à Paris
    assert (c.mois[i], c.type_jour[i], c.quart[i]) == (6, 0, 48)


def test_changement_heure():
    c = Calendrier(2025)
    assert compte_quarts(c, "2025-03-30") == 92
    assert compte_quarts(c, "2025-10-26") == 100


def test_samedi_dimanche_ferie():
    c = Calendrier(2025)

    def type_a_midi(jour):
        u = int(datetime.fromisoformat(jour + "T12:00").replace(tzinfo=PARIS).timestamp())
        return c.type_jour[(u - c.t0) // 900]

    assert type_a_midi("2025-03-15") == 1  # samedi
    assert type_a_midi("2025-03-16") == 2  # dimanche
    assert type_a_midi("2025-04-21") == 2  # lundi de Pâques
    assert type_a_midi("2025-03-18") == 0  # mardi
