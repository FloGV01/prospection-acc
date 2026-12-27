"""Autres consommateurs autour d'une centrale : immeubles de logements et bornes de recharge. À regarder, jamais comptés d'office."""
import json
import subprocess

import numpy as np
import pytest

from prospection import autres, config, courbes

GEO = {"result_type": "housenumber", "result_score": "0.9", "latitude": "45.95", "longitude": "5.34"}


def immeuble(adresse="14 RUE AGUETANT", mwh=61.4, logements=29, insee="01004"):
    return {"adresse": adresse, "code_commune": insee, "nom_commune": "Ambérieu-en-Bugey", "nombre_de_logements": logements,
            "consommation_annuelle_totale_de_ladresse_mwh": mwh}


def lire(*lignes, geo=GEO):
    return autres.immeubles(list(lignes), {(l["code_commune"], l["adresse"]): geo for l in lignes})


def test_immeuble():
    [i] = lire(immeuble())
    assert (i["type"], i["adresse"], i["commune"], i["kwh_an"], i["logements"], i["lat"], i["lon"], i["precision"]) == (
        "immeuble", "14 RUE AGUETANT", "Ambérieu-en-Bugey", 61_400, 29, 45.95, 5.34, "numéro")


def test_immeuble_sans_position_ou_sans_mesure_ecarte():
    assert lire(immeuble(), geo={}) == [] and lire(immeuble(mwh=None)) == []
    assert lire(immeuble(), geo=GEO | {"result_type": "municipality"}) == []


def test_cles_stables_et_distinctes():
    a, b = lire(immeuble(), immeuble("16 RUE AGUETANT"))
    assert a["cle"] != b["cle"] and a["cle"].isalnum() and lire(immeuble(mwh=70))[0]["cle"] == a["cle"]


def point(station="S1", pdc="P1", lon=5.34, lat=45.95, **champs):
    return {"id_station_itinerance": station, "id_pdc_itinerance": pdc, "nom_station": "Mairie", "nom_operateur": "Izivia", "nom_amenageur": "Commune",
            "telephone_operateur": "+33 4 23 10 03 50", "adresse_station": "1 Place de la Mairie 01150 Blyes", "puissance_nominale": 22.0,
            "consolidated_longitude": lon, "consolidated_latitude": lat, "num_pdl": "30001234567890"} | champs


def test_station():
    [s] = autres.bornes([point(), point(pdc="P2", puissance_nominale=50.0)])
    assert (s["type"], s["nom"], s["operateur"], s["tel"], s["points"], s["kw"]) == ("borne", "Mairie", "Izivia", "04 23 10 03 50", 2, 72)
    assert "kwh_an" not in s, "la consommation d'une borne n'est publiée nulle part"


def test_la_meme_station_declaree_deux_fois_compte_une_fois():
    double = [point("A", f"A{i}", telephone_operateur=None, nom_operateur="Freshmile", nom_station="Freshmile France/LMFX", nom_amenageur="SIEA") for i in range(2)]
    [s] = autres.bornes(double + [point("B", f"B{i}", lon=5.3402) for i in range(3)])
    assert s["points"] == 3 and s["operateur"] == "Izivia" and s["tel"]
    [seule] = autres.bornes(double)
    assert seule["nom"] == "SIEA" and seule["tel"] is None


def test_stations_eloignees_ou_points_repetes():
    assert len(autres.bornes([point(), point("S2", "P2", lon=5.35)])) == 2
    assert autres.bornes([point(), point()])[0]["points"] == 1


@pytest.mark.parametrize("lon, lat", [(45.95, 5.34), (5.34, 45.95)])
def test_coordonnees_inversees(lon, lat):
    [s] = autres.bornes([point(lon=lon, lat=lat)])
    assert (s["lon"], s["lat"]) == (5.34, 45.95)


def test_ni_position_ni_puissance():
    assert autres.bornes([point(lon=None, lat=None)]) == []
    assert autres.bornes([point(puissance_nominale=None)])[0]["kw"] == 0
    assert autres.bornes([point(puissance_nominale=22000.0)])[0]["kw"] == 22, "une puissance écrite en watts"


def test_aucun_compteur_ni_siret_dans_la_page():
    assert "30001234567890" not in json.dumps(autres.bornes([point(siren_amenageur="123456789")]))
    assert "123456789" not in json.dumps(autres.bornes([point(siren_amenageur="123456789")]))


@pytest.mark.parametrize("brut, attendu", [("+33 4 23 10 03 50", "04 23 10 03 50"), ("0176310684", "01 76 31 06 84"), ("+33-972668001", "09 72 66 80 01"),
                                           (None, None), ("abc", None), ("+41 22 345 67 89", None)])
def test_telephone(brut, attendu):
    assert autres.telephone(brut) == attendu


def test_courbe_des_logements_a_sa_source():
    assert courbes.cle("98", "TERTIAIRE", 60, 1) == "RES" and "RES" in courbes.LIBELLES
    assert config.charger()["sources"]["enedis"]["petits_sites"]


def test_profils_residentiels_additionnes(monkeypatch):
    """Le total des logements, tous tarifs confondus : la forme suit l'énergie, pas le nombre de profils."""
    heures = [f"2025-{m:02d}-{j:02d}T{h:02d}:{k:02d}:00+01:00" for m in range(1, 13) for j in range(1, 29) for h in range(24) for k in (0, 30)]
    demandes = []

    def lignes(url, cache):
        demandes.append(url)
        return [{"horodate": t, "profil": p, "total_energie_soutiree_wh": v * (1 if int(t[11:13]) < 12 else 3)} for t in heures for p, v in (("RES1", 1), ("RES2", 9))]

    monkeypatch.setattr(courbes, "lignes", lignes)
    f = courbes.logements({"base": "b", "petits_sites": "j", "region": "84"}, None, 2025)
    assert f.shape == (12, 3, 96) and f.mean() == pytest.approx(1) and "RES" in demandes[0]
    assert f[5, 0, 80] / f[5, 0, 20] == pytest.approx(3, rel=.3) and np.isfinite(f).all()


# Dans l'app

def js(expression, **valeurs):
    app = config.RACINE / "app"
    code = (f"const U = require({json.dumps(str(app / 'autres.js'))}); const v = {json.dumps(valeurs)}; process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


IMMEUBLE = {"cle": "a" * 12, "type": "immeuble", "adresse": "14 RUE AGUETANT", "commune": "Blyes", "kwh_an": 46_258, "logements": 28, "precision": "numéro", "x": 0, "y": 1}
BORNE = {"cle": "b" * 12, "type": "borne", "nom": "Mairie", "operateur": "Izivia", "tel": "04 23 10 03 50", "adresse": "1 place X", "points": 2, "kw": 44, "x": 1, "y": 0}


def test_autour_de_la_centrale():
    loin, gros = IMMEUBLE | {"cle": "c" * 12, "y": 2.01}, IMMEUBLE | {"cle": "d" * 12, "kwh_an": 90_000}
    c = {"x": 0, "y": 0}
    trouves = js("U.autour(v.l, v.c, [])", l=[BORNE, IMMEUBLE, loin, gros], c=c)
    assert [(a["cle"][0], a["distance_m"]) for a in trouves] == [("d", 1000), ("a", 1000), ("b", 1000)], "les immeubles d'abord, du plus gros au plus petit"
    assert len(js("U.autour(v.l, v.c, [])", l=[loin], c=c | {"perimetre": 10})) == 1
    assert js("U.autour(v.l, v.c, v.d)", l=[IMMEUBLE, BORNE], c=c, d=["a" * 12])[0]["type"] == "borne", "déjà ajouté : il n'est plus proposé"


def test_saisie_preparee_pour_un_immeuble():
    s = js("U.saisie(v.a)", a=IMMEUBLE)
    assert (s["nom"], s["conso"], s["naf2"], s["de"]) == ("Immeuble, 14 Rue Aguetant", "46,3", "98", "a" * 12)
    assert "28 logements" in s["aide"] and "chaque foyer" in s["aide"]


def test_la_consommation_d_une_borne_n_est_jamais_inventee():
    s = js("U.saisie(v.a)", a=BORNE)
    assert s["conso"] == "" and "Izivia, 04 23 10 03 50" in s["aide"] and s["naf2"] == "47"
    assert "son exploitant" in js("U.saisie(v.a)", a=BORNE | {"operateur": None, "tel": None})["aide"]


def test_textes():
    assert js("U.nom(v.a)", a=BORNE) == "Mairie" and js("U.nom(v.a)", a=IMMEUBLE) == "14 Rue Aguetant"
    assert js("U.detail(v.a)", a=IMMEUBLE).replace("\u202f", " ") == "28 logements, 46 MWh mesurés par Enedis"
    assert js("U.detail(v.a)", a=BORNE) == "2 points de recharge, 44 kW. Consommation inconnue"
    assert js("U.combien(v.l)", l=[IMMEUBLE, BORNE, BORNE]) == "1 immeuble, 2 stations de recharge" and js("U.combien(v.l)", l=[BORNE]) == "1 station de recharge"


def test_les_stations_restent_visibles_meme_avec_beaucoup_d_immeubles():
    l = [IMMEUBLE | {"cle": f"{i:012x}"} for i in range(30)] + [BORNE | {"cle": f"{i:012x}"} for i in range(100, 110)]
    montres = js("U.montres(v.l)", l=l)
    assert [sum(a["type"] == t for a in montres) for t in ("immeuble", "borne")] == [8, 4]
    assert len(js("U.montres(v.l)", l=l[:3])) == 3
