"""La facture d'un voisin : ce qu'il paie aux heures où la centrale produit. Prix et courbes inventés."""
import json
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CAL = Calendrier(2025)
PRIX = config.charger()["prix"]
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))
MATIN = np.zeros((12, 3, 96))
MATIN[:, :, 28:40] = 1                                                      # une activité de 7 h à 10 h
QUATRE = {"hph": 100, "hch": 100, "hpe": 100, "hce": 100}


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("facture") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": np.ones((12, 3, 96)), "MATIN": MATIN}, [SOLEIL])))
    return f


def js(corps, brut=None, **valeurs):
    code = (f"const F = require({json.dumps(str(APP / 'facture.js'))});"
            + (f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));" if brut else "")
            + "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def soleil(brut, prix, creuses=((22, 6),), forme="NAF10", kwh=100_000, production=300_000):
    return js("return F.auSoleil(M, v.c, v.w, F.lire(v.f), v.p);", brut, c={"production": 0, "kwh_an": production},
              w={"cle": "a", "forme": forme, "kwh_an": kwh}, f={"prix": prix, "creuses": creuses, "date": "2026-11-30"}, p=PRIX)


# Le prix aux heures de soleil

def test_quatre_prix_egaux(brut):
    r = soleil(brut, QUATRE)
    assert r["paye"] == pytest.approx(100, abs=0.01) and sum(r["parts"].values()) == pytest.approx(1)
    assert set(r["parts"]) == set(QUATRE) and r["parts"]["hpe"] > r["parts"]["hph"] > 0


def test_creuses_l_apres_midi_font_baisser_le_prix(brut):
    prix = {"hph": 150, "hch": 100, "hpe": 80, "hce": 50}
    nuit, midi = soleil(brut, prix), soleil(brut, prix, [[12, 16]])
    assert midi["paye"] < nuit["paye"] - 5 and midi["parts"]["hce"] > 0.2 > nuit["parts"]["hce"]


def test_un_seul_prix_rendu_tel_quel(brut):
    r = soleil(brut, {"unique": 112.34})
    assert r["paye"] == 112.34 and r["parts"] == {"unique": 1} and r["saisons"] == pytest.approx([112.34] * 2) and 0 < r["hiver"] < 1


def test_pleines_et_creuses_sans_saison(brut):
    r = soleil(brut, {"hp": 120, "hc": 60}, [[12, 14]])
    assert 60 < r["paye"] < 120 and r["paye"] == pytest.approx(120 - 60 * r["parts"]["hc"])


def test_le_poids_suit_le_voisin_et_la_centrale(brut):
    """Un voisin qui ne travaille que le matin ne profite pas des heures creuses de midi."""
    prix = {"hp": 120, "hc": 60}
    assert soleil(brut, prix, [[12, 16]], "MATIN")["paye"] == pytest.approx(120)
    assert soleil(brut, prix, [[12, 16]])["paye"] < 110
    petite, grande = (soleil(brut, prix, [[12, 16]], production=p)["paye"] for p in (30_000, 3_000_000))
    assert petite < grande - 5                                              # la petite centrale ne donne qu'au soleil haut


def test_hiver_de_novembre_a_mars(brut):
    r = js("return F.auSoleil(M, { production: 0, kwh_an: 1 }, { cle: 'a', forme: 'NAF10', kwh_an: 1e9 }, F.lire(v.f), v.p);", brut,
           f={"prix": QUATRE, "creuses": [[22, 6]]}, p=PRIX)
    mois = np.array([SOLEIL[CAL.mois == m].sum() for m in range(12)]) / SOLEIL.sum()
    assert r["parts"]["hph"] + r["parts"]["hch"] == pytest.approx(mois[[0, 1, 2, 10, 11]].sum(), abs=1e-3)


# Ce qui est lisible

@pytest.mark.parametrize("prix", [
    None, {}, 3, {"unique": None}, {"unique": -5}, {"unique": 0}, {"unique": 0.115}, {"unique": 401}, {"unique": "115"},
    {"hp": 120}, {"hph": 100, "hch": 100, "hpe": 100}, QUATRE | {"hce": -1}, QUATRE | {"hph": 4000}])
def test_prix_illisible(prix):
    assert js("return F.lire(v.f);", f={"prix": prix, "creuses": [[22, 6]]}) is None


def test_lire_garde_ce_qui_est_sur():
    f = {"prix": {"unique": 115, "autre": 3}, "creuses": [[22, 6], [12, 14.5]], "date": "2026-11-30", "prm": "123"}
    assert js("return F.lire(v.f);", f=f) == {"prix": {"unique": 115}, "creuses": [[22, 6], [12, 14.5]], "date": "2026-11-30"}
    assert js("return [null, 3, [], 'x'].map(F.lire);") == [None] * 4


@pytest.mark.parametrize("creuses", [None, [], "22-6", [[22]], [[22, 22]], [[25, 3]], [["22", 6]], [[-1, 6]]])
def test_heures_creuses_abimees_reviennent_a_la_nuit(creuses):
    assert js("return F.lire(v.f).creuses;", f={"prix": QUATRE, "creuses": creuses}) == [[22, 6]]


def test_date_impossible_ignoree():
    assert js("return ['2026-02-30', 'hier', 3, undefined].map(d => F.lire({ prix: { unique: 100 }, date: d }).date);") == [None] * 4


# Ce que Florent tape

@pytest.mark.parametrize("texte, unite, attendu", [
    ("0,115", "eur_kwh", 115), ("11,5", "cent_kwh", 115), ("115", "eur_mwh", 115), ("0.11534", "eur_kwh", 115.34), (" 115,3 €/MWh", "eur_mwh", 115.3),
    ("0,115 €/kWh", "eur_kwh", 115), ("11,5 c€/kWh", "cent_kwh", 115), ("0,0915", "eur_kwh", 91.5),
    ("115", "eur_kwh", None), ("0,115", "eur_mwh", None), ("0,115", "cent_kwh", None), ("", "eur_mwh", None), ("-3", "eur_mwh", None), ("abc", "eur_kwh", None),
    ("0,115 €/kWh", "eur_mwh", None), ("115", "autre", None)])
def test_unite_de_la_facture(texte, unite, attendu):
    r = js("return F.lirePrix(v.t, v.u);", t=texte, u=unite)
    assert r == (attendu if attendu is None else pytest.approx(attendu))


@pytest.mark.parametrize("mwh, unite, texte", [(115, "eur_kwh", "0,115"), (115.34, "cent_kwh", "11,534"), (91.5, "eur_mwh", "91,5"), (100, "eur_kwh", "0,1")])
def test_relire_dans_son_unite(mwh, unite, texte):
    assert js("return F.ecrirePrix(v.m, v.u);", m=mwh, u=unite) == texte


@pytest.mark.parametrize("texte, attendu", [
    ("22 h à 6 h", [[22, 6]]), ("22h-6h", [[22, 6]]), ("22:30 - 06:30", [[22.5, 6.5]]), ("1h30 à 7h30 et 12h30 à 14h30", [[1.5, 7.5], [12.5, 14.5]]),
    ("22 h à 6 h, 12 h à 14 h", [[22, 6], [12, 14]]), ("23h02-7h02", [[23, 7]]), ("22-6", [[22, 6]]), ("0h à 24h", None), ("22h", None), ("", None), ("la nuit", None), ("26h à 6h", None), ("22h à 22h", None), ("22h75 à 6h", None),
    ("1200-1400", None), ("22h 06 12h 14", None), ("22h 6h", None), ("de 22h à 6h ; 12h/14h", [[22, 6], [12, 14]])])
def test_heures_creuses_tapees(texte, attendu):
    assert js("return F.lireHeures(v.t);", t=texte) == attendu


def test_heures_creuses_relues():
    assert js("return F.ecrireHeures([[22, 6], [12.5, 14.25]]);") == "22 h à 6 h, 12 h 30 à 14 h 15"
    assert js("return F.lireHeures(F.ecrireHeures([[22, 6], [12.5, 14.25]]));") == [[22, 6], [12.5, 14.25]]


# Le formulaire : une facture juste, ou une phrase qui dit quoi corriger

SAISIE = {"sorte": "4", "unite": "eur_kwh", "prix": {"hph": "0,15", "hch": "0,11", "hpe": "0,09", "hce": "0,06"}, "heures": "22 h à 6 h, 12 h à 14 h", "date": "2026-11-30"}
saisir = "return F.saisir(v.s, '2026-12-26');"


def test_formulaire_complet():
    assert js(saisir, s=SAISIE) == {"facture": {"prix": {"hph": 150, "hch": 110, "hpe": 90, "hce": 60}, "creuses": [[22, 6], [12, 14]], "date": "2026-11-30", "unite": "eur_kwh"}}
    assert js("return F.lire(F.saisir(v.s, '2026-12-26').facture);", s=SAISIE) == js(saisir, s=SAISIE)["facture"]


def test_formulaire_a_un_prix_ignore_le_reste():
    s = SAISIE | {"sorte": "1", "prix": SAISIE["prix"] | {"unique": "11,5"}, "unite": "cent_kwh", "heures": "n'importe quoi", "date": ""}
    assert js(saisir, s=s) == {"facture": {"prix": {"unique": 115}, "creuses": [[22, 6]], "unite": "cent_kwh"}}


@pytest.mark.parametrize("change, champ, mot", [
    ({"prix": {"hph": "0,15"}}, "hch", "Creuses, hiver"), ({"prix": SAISIE["prix"] | {"hpe": "90"}}, "hpe", "unité"), ({"unite": "eur_mwh"}, "hph", "unité"),
    ({"heures": "la nuit"}, "heures", "22 h à 6 h"), ({"date": "2027-01-15"}, "date", "futur"), ({"date": "2026-02-31"}, "date", "date")])
def test_formulaire_refuse_clairement(change, champ, mot):
    r = js(saisir, s=SAISIE | change)
    assert r["champ"] == champ and mot in r["erreur"] and "facture" not in r


def test_formulaire_relu_comme_ecrit():
    assert js("return F.enTexte(F.saisir(v.s, '2026-12-26').facture);", s=SAISIE) == SAISIE
    assert js("return F.enTexte(null);") == {"sorte": "1", "unite": "eur_kwh", "prix": {}, "heures": "22 h à 6 h", "date": ""}


def test_dire_la_facture():
    assert js("return [F.enMots({ date: '2026-11-30' }), F.enMots({ date: null })];") == ["sa facture du 30/11/2026", "sa facture"]


@pytest.mark.parametrize("texte, unite, autre", [("11,5", "eur_mwh", "12"), ("35", "cent_kwh", "36"), ("0,029", "eur_kwh", "0,028")])
def test_prix_surprenant_a_confirmer(texte, unite, autre):
    """11,5 en €/MWh ou 35 en c€/kWh sont possibles, mais c'est presque toujours la mauvaise unité."""
    s = SAISIE | {"sorte": "1", "unite": unite, "prix": {"unique": texte}}
    r = js(saisir, s=s)
    assert r["champ"] == "unique" and "unité" in r["erreur"] and "encore" in r["erreur"] and "facture" not in r
    assert "facture" in js(saisir, s=s | {"sur": r["sur"]})
    assert "facture" not in js(saisir, s=s | {"sur": r["sur"], "prix": {"unique": autre}})   # un autre prix se confirme à nouveau


def test_accord_de_lecture_garde_avec_la_facture():
    lire = "return F.lire(v.f);"
    assert js(lire, f={"prix": {"unique": 115}, "accord_le": "2026-12-20"})["accord_le"] == "2026-12-20"
    assert "accord_le" not in js(lire, f={"prix": {"unique": 115}, "accord_le": "hier"})
