"""Le fichier de courbe d'Enedis : lu, contrôlé, résumé. Tous les fichiers sont inventés ici.
Format R63 : guide d'implémentation des flux R6X. L'horodate est la fin du pas sous 36 kVA, son début au-dessus."""
import datetime as dt
import json
import re
import subprocess
from zoneinfo import ZoneInfo

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
PARIS, UTC = ZoneInfo("Europe/Paris"), dt.timezone.utc
ENTETE = ("Identifiant PRM;Date de début;Date de fin;Grandeur physique;Grandeur métier;Etape métier;Unité;Horodate;Valeur;Nature;Pas;"
          "Indice de vraisemblance;Etat complémentaire")
PRM = "12345678901234"


def js(corps, **valeurs):
    code = (f"const C = require({json.dumps(str(APP / 'courbe.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            "const fichier = (t, a = 'CONS') => { const l = C.lire(t, a); return l.refus ? l : C.etudier(l.compteurs[0].points, l.compteurs[0].unite); };"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def instants(debut, fin, pas):
    """Les fins de pas entre deux minuits de Paris."""
    a, b = (int(dt.datetime.combine(dt.date.fromisoformat(d), dt.time(), PARIS).timestamp()) for d in (debut, fin))
    return [dt.datetime.fromtimestamp(t, UTC).astimezone(PARIS) for t in range(a + pas * 60, b + 1, pas * 60)]


def r63(debut="2025-12-01", fin="2026-12-01", pas=60, kw=lambda t: 10, prm=PRM, metier="CONS", etape="BRUT", physique="PA", unite="W",
        nature="R", garde=lambda t: True, entete=True, forme="%Y-%m-%d %H:%M:%S", debut_de_pas=False):
    ecrit = lambda t: ((t.astimezone(UTC) - dt.timedelta(minutes=pas)).astimezone(PARIS) if debut_de_pas else t).strftime(forme)
    lignes = [";".join([prm, debut, fin, physique, metier, etape, unite, ecrit(t), str(round(kw(t) * 1000)), nature, f"PT{pas}M", "", ""])
              for t in instants(debut, fin, pas) if garde(t)]
    return "\n".join(([ENTETE] if entete else []) + lignes)


def etudier(texte, attendu="CONS"):
    return js("const e = fichier(v.t, v.a); return e.refus ? e : { ...e, quarts: undefined, total: e.quarts.reduce((s, x) => s + x, 0) };", t=texte, a=attendu)


def refus(texte, attendu="CONS"):
    r = etudier(texte, attendu)
    assert set(r) == {"refus"}, {k: v for k, v in r.items() if k != "refus"}
    return r["refus"]


# L'énergie de l'année

@pytest.mark.parametrize("pas", [5, 10, 15, 30, 60])
def test_tous_les_pas_donnent_la_meme_energie(pas):
    e = etudier(r63(pas=pas))
    assert e["kwh_an"] == pytest.approx(87_600, abs=1)
    assert (e["debut"], e["fin"], e["manquants"], e["estimes"]) == ("2025-12-01", "2026-11-30", 0, 0)


def test_les_jours_de_23_et_25_heures():
    """L'énergie vraie de l'année, heure par heure : 23 h le 29 mars, 25 h le 25 octobre."""
    kw = lambda t: 5 + t.hour + (100 if (t.month, t.day) in ((3, 29), (10, 25)) else 0)
    e = etudier(r63(pas=30, kw=kw))
    assert e["kwh_an"] == pytest.approx(sum(kw(t) for t in instants("2025-12-01", "2026-12-01", 30)) / 2, rel=1e-6) and e["manquants"] == 0


def test_douze_mois_de_date_a_date():
    """Deux ans livrés, jusqu'au 17 à 14 h : l'année qui finit au dernier jour complet."""
    e = etudier(r63("2024-11-05", "2026-11-18", 30, kw=lambda t: 10 if t < dt.datetime(2025, 11, 17, tzinfo=PARIS) else 20, garde=lambda t: t <= dt.datetime(2026, 11, 17, 14, tzinfo=PARIS)))
    assert (e["debut"], e["fin"]) == ("2025-11-17", "2026-11-16") and e["kwh_an"] == pytest.approx(175_200, rel=1e-3)


def test_annee_bissextile_ramenee_a_365_jours():
    assert etudier(r63("2023-06-01", "2024-06-01"))["kwh_an"] == pytest.approx(87_600, abs=1)


def test_un_trou_prend_la_moyenne_des_memes_heures():
    jour = lambda t: 50 if 8 <= (t - dt.timedelta(minutes=30)).hour < 18 else 2
    plein, troue = r63(pas=30, kw=jour), r63(pas=30, kw=jour, garde=lambda t: not (t.month == 6 and 8 <= t.day <= 17))
    a, b = etudier(plein), etudier(troue)
    assert b["kwh_an"] == pytest.approx(a["kwh_an"], rel=1e-3) and b["manquants"] == pytest.approx(10 / 365, abs=.001) and a["manquants"] == 0


def test_un_type_de_jour_absent_tout_un_mois():
    """Tous les dimanches de juin manquent : les autres jours de juin répondent, à la même heure."""
    e = etudier(r63(garde=lambda t: not (t.month == 6 and (t - dt.timedelta(minutes=1)).weekday() == 6)))
    assert e["kwh_an"] == pytest.approx(87_600, rel=1e-4) and e["manquants"] > 0


def test_les_points_estimes_sont_comptes():
    e = etudier("\n".join([r63("2025-12-01", "2026-06-01"), r63("2026-06-01", "2026-12-01", entete=False, nature="E")]))
    assert e["estimes"] == pytest.approx(183 / 365, abs=.01) and e["manquants"] == 0


def test_pas_qui_change_en_route():
    e = etudier("\n".join([r63("2025-12-01", "2026-06-01", 60), r63("2026-06-01", "2026-12-01", 5, entete=False)]))
    assert e["kwh_an"] == pytest.approx(87_600, abs=1) and e["manquants"] == 0


def test_lignes_en_double_comptees_une_fois():
    t = r63()
    assert etudier(t + "\n" + "\n".join(t.split("\n")[1:]))["kwh_an"] == pytest.approx(87_600, abs=1)


def test_courbe_corrigee_preferee_a_la_brute():
    assert etudier("\n".join([r63(kw=lambda t: 99), r63(etape="BEST", entete=False)]))["kwh_an"] == pytest.approx(87_600, abs=1)


# Ce qui est refusé, avec quoi faire

@pytest.mark.parametrize("texte, dit", [
    ("", "vide"), ("   \n ", "vide"), ("PK\x03\x04blabla", ".csv"), ("%PDF-1.7", "PDF"), ("bonjour\nje suis\nun texte", "pas une courbe"),
    ('{"header":{}}', "CSV"), (ENTETE, "vide")])
def test_fichiers_impossibles(texte, dit):
    assert dit in refus(texte)


def test_mauvaise_grandeur():
    assert "production" in refus(r63(metier="PROD")) and "consommation" in refus(r63(), "PROD")
    assert etudier(r63(metier="PROD"), "PROD")["kwh_an"] == pytest.approx(87_600, abs=1)


def test_puissance_reactive_seule():
    assert "réactive" in refus(r63(physique="PRI", unite="VAr"))


def test_puissance_reactive_ignoree_a_cote_de_l_active():
    assert etudier("\n".join([r63(), r63(physique="PRI", unite="VAr", kw=lambda t: 77, entete=False)]))["kwh_an"] == pytest.approx(87_600, abs=1)


def test_moins_de_douze_mois():
    r = refus(r63("2026-06-01", "2026-12-01"))
    assert "6 mois" in r and "12" in r


def test_trop_de_trous():
    assert "manque" in refus(r63(garde=lambda t: t.month != 7))


def test_que_des_zeros():
    assert "zéro" in refus(r63(kw=lambda t: 0))


def test_deux_valeurs_pour_la_meme_heure():
    assert "deux valeurs" in refus("\n".join([r63(), r63(kw=lambda t: 30, entete=False)]))


def test_trop_de_lignes_illisibles():
    assert "illisible" in refus(r63().replace(";10000;", ";dix;"))
    assert etudier(r63().replace(";10000;", ";;", 5))["manquants"] == pytest.approx(5 / 8760, rel=.01)


# Les compteurs

def test_deux_compteurs_jamais_additionnes_et_jamais_nommes_en_entier():
    deux = "\n".join([r63(), r63(prm="98765432109876", kw=lambda t: 20, entete=False)])
    r = js("const l = C.lire(v.t, 'CONS'); return { fins: l.compteurs.map(c => c.fin_prm), kwh: l.compteurs.map(c => C.etudier(c.points, c.unite).kwh_an), tout: JSON.stringify(l) };", t=deux)
    assert r["fins"] == ["1234", "9876"] and r["kwh"] == pytest.approx([87_600, 175_200], abs=2)
    assert PRM not in r["tout"] and "98765432109876" not in r["tout"]


# Un CSV simple, à deux colonnes

@pytest.mark.parametrize("sep, forme, entete", [(";", "%d/%m/%Y %H:%M", "Date;Puissance"), (",", "%Y-%m-%dT%H:%M:%S%z", "date,valeur"), ("\t", "%Y-%m-%d %H:%M", None)])
def test_csv_simple(sep, forme, entete):
    lignes = [f"{t.strftime(forme)}{sep}10" for t in instants("2025-12-01", "2026-12-01", 30)]
    t = "\n".join(([entete] if entete else []) + lignes)
    r = js("const [c] = C.lire(v.t, 'CONS').compteurs; return [c.unite, c.fin_prm, ...['kW', 'kWh', 'W', 'Wh'].map(u => C.etudier(c.points, u).kwh_an)];", t=t)
    assert r[:2] == [None, None] and r[2:] == pytest.approx([87_600, 175_200, 87.6, 175.2], rel=1e-4)


def test_unite_lue_dans_l_entete():
    lignes = "\n".join(["Horodate;Consommation (kWh)"] + [f"{t:%Y-%m-%d %H:%M};2,5" for t in instants("2025-12-01", "2026-12-01", 15)])
    assert js("const [c] = C.lire(v.t, 'CONS').compteurs; return [c.unite, C.etudier(c.points, c.unite).kwh_an];", t=lignes) == ["kWh", pytest.approx(87_600, rel=1e-4)]


# Le résumé

def test_meme_calendrier_que_python():
    for annee in (2024, 2025, 2026):
        r = js("const c = C.calendrier(v.a); return { n: c.idx.length, idx: Array.from(c.idx) };", a=annee)
        cal = Calendrier(annee)
        assert r["n"] == cal.n and np.array_equal(r["idx"], cal.idx)


def test_resume_mois_type_de_jour_et_quart_d_heure():
    """12 kW le lundi matin de janvier, 3 le reste du temps : le résumé le retrouve dans la bonne case."""
    kw = lambda t: 12 if (d := t - dt.timedelta(minutes=1)).month == 1 and d.weekday() < 5 and d.hour == 9 and d.day != 1 else 3
    r = js("const s = C.resumer(fichier(v.t), 'CONS'); return { ...s, cases: Array.from(C.cases(s.forme)) };", t=r63(pas=15, kw=kw))
    c = np.array(r["cases"]).reshape(12, 3, 96)
    assert c[0, 0, 36:40] / c[0, 0, 0] == pytest.approx([4] * 4, rel=1e-3) and c[0, 1, 36] == pytest.approx(c[6, 0, 40], rel=1e-3)
    assert len(r["forme"]) < 9_300 and set(r) == {"forme", "kwh_an", "debut", "fin", "manquants", "estimes", "cases"}


def test_resume_de_production_sans_type_de_jour():
    r = js("const s = C.resumer(fichier(v.t, 'PROD'), 'PROD'); return Array.from(C.cases(s.forme));",
           t=r63(pas=15, metier="PROD", kw=lambda t: 40 if 10 <= (t - dt.timedelta(minutes=1)).hour < 16 else 0))
    c = np.array(r).reshape(12, 96)
    assert (c[:, 40:64] > 0).all() and c[:, :40].sum() == 0 and c[:, 64:].sum() == 0


@pytest.mark.parametrize("forme", [None, "", 12, "AAAA", "é" * 9216, {"v": 1}])
def test_resume_abime(forme):
    assert js("return C.valable({ forme: v.f, kwh_an: 1000, debut: '2025-12-01', fin: '2026-11-30' }, 'CONS');", f=forme) is None


def test_resume_garde_et_relu():
    r = js("const s = { ...C.resumer(fichier(v.t), 'CONS'), ecart: .02, accord_le: '2026-12-01' }; return [C.valable({ ...s, autre: 1 }, 'CONS'), s, C.valable(s, 'PROD'), C.valable({ ...s, accord_le: undefined }, 'CONS'), C.valable({ ...s, kwh_an: -1 }, 'CONS')];", t=r63())
    assert r[0] == r[1] and r[2:] == [None, None, None]


# La courbe entière, posée sur l'année du calcul

def test_alignee_au_meme_jour_de_la_semaine():
    kw = lambda t: 1 + (t - dt.timedelta(minutes=1)).weekday()
    r = np.array(js("return Array.from(C.aligner(fichier(v.t), 2025));", t=r63("2025-11-20", "2026-11-20", 15, kw=kw)))
    cal = Calendrier(2025)
    jours = np.array([dt.datetime.fromtimestamp(cal.t0 + 900 * i, PARIS).weekday() for i in range(cal.n)])
    assert len(r) == cal.n and r * 4 == pytest.approx(1 + jours, abs=1e-3)


def test_un_an_au_pas_de_cinq_minutes_en_moins_de_deux_secondes():
    t = r63(pas=5)
    assert t.count("\n") == 105_120
    assert js("const d = Date.now(); const e = fichier(v.t); C.resumer(e, 'CONS'); C.aligner(e, 2025); return Date.now() - d;", t=t) < 2_000


# Relecture du 26/12/2026

ESPACE = "Identifiant PRM;Type de donnees;Date de debut;Date de fin;Grandeur physique;Grandeur metier;Etape metier;Unite;Pas en minutes"


def espace_client(metier="Consommation", unite="W", pas=30, physique="Energie active", type_="Courbe de charge", pas_ecrit=""):
    """L'export de l'espace client : un en-tête, sa ligne, puis date et valeur. Le pas est souvent laissé vide."""
    lignes = [ESPACE, f"{PRM};{type_};01/12/2025;01/12/2026;{physique};{metier};Comptage Brut;{unite};{pas_ecrit}", "Horodate;Valeur"]
    return "\ufeff" + "\n".join(lignes + [f"{t.isoformat()};10000" for t in instants("2025-12-01", "2026-12-01", pas)])


def test_export_de_l_espace_client():
    e = etudier(espace_client())
    assert e["kwh_an"] == pytest.approx(87_600, abs=1) and e["manquants"] == 0
    c = js("return C.lire(v.t, 'CONS').compteurs.map(c => [c.fin_prm, c.unite, c.grandeur]);", t=espace_client())
    assert c == [["1234", "W", "CONS"]]


def test_export_de_l_espace_client_refuse_ce_qu_il_faut():
    assert "production" in refus(espace_client("Production")) and "consommation" in refus(espace_client(), "PROD")
    assert "index" in refus(espace_client(type_="Index quotidiens")).lower()


def test_un_csv_simple_dont_le_pas_change_est_refuse():
    dix, quart = ([t for t in instants("2025-12-01", "2026-12-01", p) if (t.month in (12, 1, 2, 3, 4, 5)) == (p == 10)] for p in (10, 15))
    texte = "Date;kWh\n" + "\n".join(f"{t.isoformat()};{10 / 6 if t in d else 2.5}" for d in [set(dix)] for t in dix + quart)
    assert "pas" in refus(texte)
    trous = "Date;kWh\n" + "\n".join(f"{t.isoformat()};5" for i, t in enumerate(instants("2025-12-01", "2026-12-01", 30)) if i % 50)
    assert etudier(trous)["kwh_an"] == pytest.approx(87_600, rel=1e-3)      # des trous isolés ne sont pas un changement de pas


def test_une_courbe_corrigee_trop_courte_ne_remplace_pas_la_brute():
    e = etudier(r63() + "\n" + r63("2026-11-01", "2026-12-01", etape="BEST", entete=False))
    assert e["kwh_an"] == pytest.approx(87_600, abs=1)


def test_une_valeur_legerement_negative_vaut_zero():
    e = etudier(r63(metier="PROD", kw=lambda t: 10 if 8 <= t.hour < 18 else -.002), "PROD")
    assert e["kwh_an"] == pytest.approx(36_500, rel=1e-3)


def test_un_numero_de_compteur_abime_n_est_pas_montre():
    assert js("return C.lire(v.t, 'CONS').compteurs[0].fin_prm;", t=r63(prm="1234567890<!--")) is None


# Les formats officiels d'Enedis, d'après les exemples de l'espace SGE Tiers et le guide R6X v1.5 (26/12/2026)

def r63_json(pas=30, kw=lambda t: 10, debut_de_pas=False, metier="CONS", etape="BRUT", flux="R63", unite="W", physique="PA"):
    recul = dt.timedelta(minutes=pas if debut_de_pas else 0)
    points = [{"v": str(round(kw(t) * 1000)), "d": (t.astimezone(UTC) - recul).astimezone(PARIS).strftime("%Y-%m-%d %H:%M:%S"), "p": f"PT{pas}M", "n": "R", "iv": None}
              for t in instants("2025-12-01", "2026-12-01", pas)]
    grandeur = [{"grandeurMetier": metier, "grandeurPhysique": physique, "unite": unite, "points": points}]
    return json.dumps({"header": {"codeFlux": flux, "format": "JSON"}, "mesures": [{"idPrm": PRM, "etapeMetier": etape, "modeCalcul": "MESURE", "grandeur": grandeur}]})


MATIN = lambda t: 40 if (t - dt.timedelta(minutes=1)).hour == 9 else 2


@pytest.mark.parametrize("pas", [5, 10])
def test_grand_site_date_au_debut_du_pas(pas):
    """La même courbe, datée au début ou à la fin du pas, donne le même résultat : 9 h reste 9 h, et aucun jour ne se perd."""
    a, b = (js("const s = C.resumer(fichier(v.t), 'CONS'); return { ...s, cases: Array.from(C.cases(s.forme)) };", t=t) for t in (r63(pas=pas, kw=MATIN), r63(pas=pas, kw=MATIN, debut_de_pas=True)))
    assert b == a and np.array(b["cases"]).reshape(12, 3, 96)[5, 0, 35:41] == pytest.approx(np.array([2, 40, 40, 40, 40, 2]) * np.array(b["cases"]).reshape(12, 3, 96)[5, 0, 0] / 2, rel=5e-3)


@pytest.mark.parametrize("pas, debut", [(5, True), (10, True), (10, False), (30, False)])
def test_bords_abimes_le_pas_decide(pas, debut):
    """Sans minuit au bord du fichier : 5 et 10 minutes sont des grands sites, 15 et 30 des petits. Un minuit seul au bord décide avant le pas."""
    garde = (lambda t: True) if pas == 10 and not debut else (lambda t: t.date() > dt.date(2025, 12, 1) or t.hour >= 5)
    t = r63("2025-11-30", "2026-12-01", pas=pas, garde=garde, debut_de_pas=debut)
    if debut:
        t = "\n".join(t.split("\n")[:-3])
    fins = js("const p = C.lire(v.t, 'CONS').compteurs[0].points; return [p.fin[0], p.pas[0]];", t=t)
    attendu = [x for x in instants("2025-11-30", "2026-12-01", pas) if garde(x)][0]
    assert fins == [attendu.timestamp() * 1000, pas]


@pytest.mark.parametrize("pas, debut", [(5, True), (30, False)])
def test_r63_en_json(pas, debut):
    t = r63_json(pas=pas, debut_de_pas=debut)
    assert etudier(t)["kwh_an"] == pytest.approx(87_600, abs=1) and etudier(t)["fin"] == "2026-11-30"
    assert js("return C.lire(v.t, 'CONS').compteurs.map(c => [c.fin_prm, c.unite, c.grandeur]);", t=t) == [["1234", "W", "CONS"]]


def test_json_refuse_ce_qu_il_faut():
    assert "production" in refus(r63_json(metier="PROD")) and "index" in refus(r63_json(flux="R64"))
    assert "abîmé" in refus(r63_json()[:5000]) and "réactive" in refus(r63_json(unite="VAr", physique="PRI"))
    assert "pas lu" in refus("<xml/>") and "CSV" in refus('{"mesures": 3}') and "CSV" in refus("[null]")


def test_espace_client_a_neuf_colonnes():
    """L'exemple officiel F380 complète chaque ligne par des colonnes vides."""
    t = "\n".join(l + ";;;;;;;" if i > 1 else l for i, l in enumerate(espace_client().split("\n")))
    assert etudier(t)["kwh_an"] == pytest.approx(87_600, abs=1)


def test_valeur_vide_est_un_trou_pas_une_ligne_illisible():
    """F380 laisse la valeur vide quand la mesure manque : 3 % de vides se comblent, 10 % se refusent en disant pourquoi."""
    def troue(n):
        return "\n".join(re.sub(r";10000$", ";", l) if i > 2 and i % 100 < n else l for i, l in enumerate(espace_client().split("\n")))
    e = etudier(troue(3))
    assert e["kwh_an"] == pytest.approx(87_600, abs=1) and e["manquants"] == pytest.approx(.03, abs=.002)
    assert "Il manque" in refus(troue(10))
    assert "aucune mesure" in refus(r63().replace(";10000;", ";;"))
