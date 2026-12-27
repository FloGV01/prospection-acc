"""Les appels et les relances : ce qui est noté, et qui rappeler aujourd'hui, toutes centrales réunies."""
import json
import subprocess

from prospection import config

APP = config.RACINE / "app"
AUJ = "2026-12-26"      # un samedi


def js(expression, **valeurs):
    code = (f"const S = require({json.dumps(str(APP / 'suivi.js'))}), A = require({json.dumps(str(APP / 'affinage.js'))}), L = require({json.dumps(str(APP / 'liste.js'))});"
            f"const v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def saisie(**champs):
    return {"issue": "rappeler", "contact": "", "tel": "", "note": "", "relance": "2027-01-04"} | champs


def noter(avant=None, **champs):
    return js("S.noter(v.a, v.s, v.j, v.q)", a=avant, s=saisie(**champs), j=AUJ, q={"qui": "Martin SA", "centrale": "17W1"})


def test_un_appel_note():
    r = noter(contact=" Mme Durand ", tel="04 74 00 00 00", note="Rappeler après inventaire")["suivi"]
    assert r == {"qui": "Martin SA", "centrale": "17W1", "contact": "Mme Durand", "tel": "04 74 00 00 00", "relance": "2027-01-04",
                 "appels": [{"le": AUJ, "issue": "rappeler", "note": "Rappeler après inventaire"}]}


def test_le_deuxieme_appel_s_ajoute():
    un = noter(tel="0474000000")["suivi"]
    deux = noter(un, issue="interesse", relance="", tel="0474000000")["suivi"]
    assert [a["issue"] for a in deux["appels"]] == ["rappeler", "interesse"] and "relance" not in deux


def test_un_refus_arrete_les_relances():
    assert "relance" not in noter(issue="non", relance="2027-01-04")["suivi"]


def test_saisies_refusees():
    assert noter(issue="")["champ"] == "issue"
    assert noter(relance="")["champ"] == "relance", "à rappeler, mais quand ?"
    assert noter(relance="2026-12-25")["champ"] == "relance"
    assert noter(relance="2036-12-25")["champ"] == "relance"
    assert noter(tel="appeler le soir")["champ"] == "tel"
    assert "suivi" in noter(relance=AUJ)


def test_un_enregistrement_abime_ne_casse_rien():
    lire = lambda x: js("S.lire(v.x)", x=x)
    assert lire(None) is None and lire("x") is None and lire({"appels": "x"}) is None and lire({"appels": [{"le": "hier", "issue": "rappeler"}]}) is None
    assert lire({"appels": [{"le": AUJ, "issue": "absent"}], "relance": "demain", "tel": "<b>", "qui": 3}) == {"qui": "", "appels": [{"le": AUJ, "issue": "absent"}]}


def test_dates_proposees_jamais_le_week_end():
    assert js("S.dates(v.j)", j=AUJ) == [["Lundi", "2026-12-28"], ["Dans une semaine", "2027-01-04"], ["Dans un mois", "2027-01-26"]]
    assert js("S.dates('2026-12-22')")[0] == ["Demain", "2026-12-23"]
    assert js("S.dates('2027-01-31')")[2] == ["Dans un mois", "2027-03-01"], "pas de 31 février"


def suivi(relance=None, issue="rappeler", le="2026-12-20", **champs):
    return {"qui": "X", "appels": [{"le": le, "issue": issue}]} | ({"relance": relance} if relance else {}) | champs


def test_agenda_toutes_centrales():
    r = js("S.agenda(v.s, v.j)", j=AUJ, s={
        "v_a": suivi("2026-12-26"), "v_b": suivi("2026-12-10"), "c_17W1": suivi("2026-12-18"), "v_c": suivi("2026-12-30"), "v_d": suivi("2027-02-01"),
        "v_e": suivi(issue="interesse"), "v_f": suivi(issue="non"), "v_g": "abîmé", "v_h": suivi(issue="absent")})
    ids = {k: [x["id"] for x in l] for k, l in r.items()}
    assert ids == {"maintenant": ["v_b", "c_17W1", "v_a"], "semaine": ["v_c"], "plus": ["v_d"], "sans": ["v_e", "v_h"]}


def test_resume_court():
    assert js("S.court(v.s, v.j)", s=suivi("2026-12-10", "absent"), j=AUJ) == "Pas joint le 20/12. À rappeler depuis le 10/12"
    assert js("S.court(v.s, v.j)", s=suivi("2026-12-26"), j=AUJ) == "Joint le 20/12. À rappeler aujourd'hui"
    assert js("S.court(v.s, v.j)", s=suivi("2027-01-04", "interesse"), j=AUJ) == "Intéressé le 20/12. À rappeler le 04/01/2027"
    assert js("S.court(v.s, v.j)", s=suivi(issue="non"), j=AUJ) == "Pas intéressé le 20/12"


def test_la_base_les_accepte_sans_toucher_au_calcul():
    d = {"valeur": suivi(), "le": "x"}
    assert js("[A.ligneValide(v.a, v.d), A.ligneValide(v.b, v.d), A.ligneValide('s_x_1', v.d), A.ligneValide('s_v_a_b', v.d)]", a="s_v_abc123", b="s_c_17W1", d=d) == [True, True, False, False]
    r = js("A.depuisLignes(v.l)", l={"s_v_abc123": d, "s_c_17W1": {"valeur": None}})
    assert r["suivis"] == {"v_abc123": suivi()} and r["affinages"] == {} and r["faits"] == {}


def test_supprimer_une_centrale_ajoutee_emporte_son_suivi():
    r = js("A.supprimer(v.l, 'N12345678')", l={"n_N12345678": {"valeur": {}}, "s_c_N12345678": {"valeur": suivi()}, "s_v_N12345678": {"valeur": suivi()}})
    assert set(r["efface"]) == {"n_N12345678", "s_c_N12345678"}


def test_la_liste_d_appels_reprend_le_suivi():
    r = {"cle": "a", "nom": "Martin SA", "mention_nom": "identifiée", "naf2": "10", "kwh_an": 1000, "commune": "Blyes"}
    texte = js("L.csv({nom: 'C'}, [v.r], {v_a: v.s})", r=r, s=suivi("2027-01-04", "interesse", tel="0474000000", contact="Mme Durand"))
    entetes, ligne = [l.split(";") for l in texte.lstrip("\ufeff").strip().split("\r\n")]
    x = dict(zip(entetes, ligne))
    assert [x[k] for k in ("Contact", "Téléphone", "Appelé le", "Réponse", "À rappeler le")] == ["Mme Durand", "0474000000", "20/12/2026", "Intéressé", "04/01/2027"]


# Un appel, plusieurs centrales

def dispute(cle, *centrales, kwh=100_000, a=None):
    return {"cle": cle, "centrales": list(centrales), "voisin": {"cle": cle, "kwh_an": kwh}, "a": a}


def utiles(disputes, suivis=None, engages=None):
    z = {"lignes": [{"id": i, "verdict": v} for i, v in (("A", "interessant"), ("B", "creuser"), ("C", "creuser"), ("N", "non"))], "disputes": disputes}
    return js("S.utiles(v.z, v.s, v.e)", z=z, s=suivis or {}, e=engages or {})


def test_les_voisins_utiles_a_le_plus_de_centrales_d_abord():
    r = utiles([dispute("gros", "A", "B", kwh=900_000, a="B"), dispute("trois", "A", "B", "C", "N"), dispute("petit", "B", "C", kwh=1), dispute("une", "A", "N")])
    assert [(x["cle"], x["centrales"]) for x in r] == [("trois", ["A", "B", "C"]), ("gros", ["B", "A"]), ("petit", ["B", "C"])], "sans les centrales pas intéressantes, et la sienne d'abord"


def test_ni_ceux_qui_ont_dit_non_ni_ceux_qui_sont_engages():
    r = utiles([dispute("a", "A", "B"), dispute("b", "A", "B"), dispute("c", "A", "B")], {"v_a": suivi(issue="non"), "v_c": suivi(issue="absent")}, {"b": ["A"]})
    assert [x["cle"] for x in r] == ["c"]


# ---------- La barre des MWh : où en est la boucle ----------
def appele(issue, relance=None):
    return {"qui": "X", "centrale": "17W1", "appels": [{"le": "2026-12-20", "issue": issue}]} | ({"relance": relance} if relance else {})


def avancement(suivis, accords=("a",)):
    voisins = [{"cle": k, "etat": "accord" if k in accords else "recruter"} for k in "abcdef"]
    e = {"gardes": voisins, "total_kwh": 2100, "cas": [{"par": dict(zip("abcdef", (100, 200, 300, 400, 500, 600)))}]}
    return js("S.avancement(v.e, v.s, v.j)", e=e, s=suivis, j=AUJ)


def test_chaque_voisin_compte_une_seule_fois():
    r = avancement({"v_a": appele("interesse"), "v_b": appele("interesse"), "v_c": appele("rappeler", "2027-01-10"), "v_d": appele("interesse", "2026-12-26"), "v_e": appele("absent"), "v_f": appele("non")})
    assert r == {"total": 2100, "accord": 100, "discussion": 500, "relancer": 900, "refus": 600, "reste": 0}


def test_sans_appel_tout_reste_a_contacter():
    assert avancement({}, accords=()) == {"total": 2100, "accord": 0, "discussion": 0, "relancer": 0, "refus": 0, "reste": 2100}


def test_un_suivi_abime_ne_fait_pas_tomber_la_barre():
    assert avancement({"v_b": {"appels": "?"}})["reste"] == 2000
