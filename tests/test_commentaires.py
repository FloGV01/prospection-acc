"""Un commentaire « // » glissé au milieu d'une longue ligne avale la suite : la page se charge, mais des gestes ne font plus rien."""
import re
from pathlib import Path

import pytest

APP = Path(__file__).parent.parent / "app"


@pytest.mark.parametrize("f", sorted(APP.glob("*.js")), ids=lambda f: f.name)
def test_aucun_commentaire_n_avale_du_code(f):
    fautes = []
    for n, ligne in enumerate(f.read_text().splitlines(), 1):
        m = re.search(r"\s{2,}// (.*)$", ligne)
        if m and re.search(r"\$\(|\);|\w\.\w+ = |; \w+ = ", m[1]):
            fautes.append(f"{f.name}:{n} {m[1][:80]}")
    assert not fautes
