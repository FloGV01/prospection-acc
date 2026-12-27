"""La photo aérienne, découpée en dalles posées sur la carte de la page."""
import shapely

from prospection import fonds, trace

ORIGINE = (5.3, 45.9)
ZONE = shapely.union(shapely.box(5.20, 45.80, 5.32, 45.95), shapely.box(5.32, 45.94, 5.50, 46.05))


def test_dalles_couvrent_la_zone():
    dalles = fonds.dalles(ZONE, ORIGINE, 5)
    boites = [shapely.box(d["x0"], d["y0"], d["x1"], d["y1"]) for d in dalles]
    zone_km = shapely.transform(ZONE, lambda p: [trace.km(x, y, ORIGINE) for x, y in p])
    assert shapely.union_all(boites).buffer(1e-6).covers(zone_km)                      # sans trou
    assert abs(sum(b.area for b in boites) - shapely.union_all(boites).area) < 1e-6     # sans recouvrement
    assert all(b.intersects(zone_km) for b in boites)                                   # aucune dalle inutile
    assert len({d["fichier"] for d in dalles}) == len(dalles)


def test_adresse_de_la_photo_dans_le_bon_sens():
    d = {"x0": 0, "y0": -5, "x1": 5, "y1": 0}      # y descend vers le sud
    ouest, sud, est, nord = fonds.cadre(d, ORIGINE)
    assert (ouest, sud) == ORIGINE and est > ouest and nord > sud
    assert trace.km(est, nord, ORIGINE) == [5, -5]
    assert "WIDTH=1000&HEIGHT=1000" in fonds.adresse(d, ORIGINE, 5, {"url": "https://exemple.fr", "couche": "PHOTO"})


CARRES = [{"fichier": f"{i}_0.jpg", "x0": i, "y0": 0, "x1": i + 1, "y1": 1} for i in range(3)]


def test_carre_sans_toit_ni_detection_ecarte():
    assert [d["fichier"] for d in fonds.utiles(CARRES, [(0.2, 0.5), (0.9, 0.1), (2.0, 0.5)])] == ["0_0.jpg", "2_0.jpg"]
    assert fonds.utiles(CARRES, []) == []


def test_carre_a_cheval_sur_deux_communes():
    communes = {"Est": shapely.box(0.5, 0, 3, 1), "Ouest": shapely.box(-1, 0, 0.5, 1)}
    par = fonds.par_commune(CARRES, communes)
    assert par == {"Est": ["0_0.jpg", "1_0.jpg", "2_0.jpg"], "Ouest": ["0_0.jpg"]}


def test_image_vide_refusee(tmp_path, monkeypatch):
    """Hors couverture, l'IGN répond une image blanche, très légère : elle ne doit pas passer pour une photo."""
    source = {"url": "https://exemple.fr", "couche": "EXPRESS", "dalle_km": 1, "m_par_pixel": 1, "credit": "IGN"}
    lourd, leger = b"\xff\xd8" + b"p" * 100_000, b"\xff\xd8" + b"b" * 12_000

    def faux(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(leger if dest.name == "1_0.jpg" else lourd)
        return dest

    monkeypatch.setattr(fonds.http, "telecharger", faux)
    gardees, vides = fonds.livrer(source, CARRES, ORIGINE, tmp_path / "cache", tmp_path / "detail")
    assert [d["fichier"] for d in gardees] == ["0_0.jpg", "2_0.jpg"] and [d["fichier"] for d in vides] == ["1_0.jpg"]
    assert sorted(p.name for p in (tmp_path / "detail").glob("*.jpg")) == ["0_0.jpg", "2_0.jpg"]


def test_les_deux_photos_ne_melangent_pas_leur_cache():
    a = {"couche": "PHOTOS", "dalle_km": 1, "m_par_pixel": 1}
    assert fonds.cle(a, ORIGINE) != fonds.cle(a | {"couche": "EXPRESS.2026"}, ORIGINE)
    assert fonds.cle(a, ORIGINE) != fonds.cle(a | {"m_par_pixel": 2}, ORIGINE)
