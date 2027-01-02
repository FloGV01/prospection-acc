"""Corrections de Florent : posées par-dessus l'estimation, jamais mélangées à elle."""
import json
import subprocess

import numpy as np
import pytest

from prospection import app, config, estimation
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CAL = Calendrier(2025)
PRIX = config.charger()["prix"]
CHERS = PRIX | {"ajustement": 1.4}       # des voisins qui paient cher : tous y gagnent, pour les tests qui ne parlent pas du prix
FORMES = {k: np.ones((12, 3, 96)) for k in ("RES", "NAF10", "NAF55", "PRO5510", "I:P1", "T:P1", "T:P2")}
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("affinage") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [SOLEIL])))
    return f


def js(corps, brut=None, **valeurs):
    code = (f"const K = require({json.dumps(str(APP / 'calculs.js'))}), A = require({json.dumps(str(APP / 'affinage.js'))});"
            + (f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));" if brut else "")
            + "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh=100_000, forme="NAF10", **champs):
    return {"cle": cle, "nom": None, "mention_nom": "inconnue", "adresse": "RUE X", "naf2": "10", "secteur": "INDUSTRIE",
            "kwh_an": kwh, "forme": forme, "confiance": "D", "candidats": [], "lieux": []} | champs


PLANCHER = {"prix": [88, 95, 105], "origine": "barème", "source": "S21", "complement": False}
CENTRALE = {"id": "c1", "nom": "Toit", "commune": "Blyes", "kw": 250, "plancher": PLANCHER, "contrat": "S21 probable", "production": 0, "kwh_an": 300_000,
            "voisins": [["a", 300], ["b", 500], ["c", 900]]}
PAR = {v["cle"]: v for v in [voisin("a", 200_000, confiance="A"), voisin("b"), voisin("c", 50_000)]}


def etat(brut, faits=None, affinage=None, prix=PRIX, **centrale):
    return js("return A.calculer(M, v.c, v.par, v.faits, v.aff, v.prix);", brut, c=CENTRALE | centrale, par=PAR, faits=faits or {},
              aff=affinage or {}, prix=prix)


# Saisies

@pytest.mark.parametrize("texte, attendu", [
    ("1 250,5", 1250.5), ("1\u202f250", 1250), ("12.5", 12.5), (" 40 ", 40), ("50000", 50000), ("0,4", 0.4),
    ("", None), ("abc", None), ("-3", None), ("0", None), ("50 001", None), ("1.250,5", None), ("12 MWh", 12), ("1e5", None),
    ("1 25", None), ("NaN", None), (None, None),
    ("1.250", None), ("12.500", None), ("0.125", 0.125), ("1,250", 1.25)])
def test_lire_nombre(texte, attendu):
    assert js("return A.lireNombre(v.t);", t=texte) == attendu


# Verdict et économies

def test_economies_somment_au_total(brut):
    e = etat(brut)
    assert len(e["rangs"]) == 3
    for i in range(3):
        assert sum(r["economie"][i] for r in e["rangs"]) == pytest.approx(e["euros"]["conso"][i])
    assert sum(r["ajout_kwh"] for r in e["rangs"]) == pytest.approx(e["total_kwh"])
    assert e["rangs"][-1]["part"] == pytest.approx(1)
    assert all(0 < r["couverture"] <= 1 for r in e["rangs"])


# Corrections

def test_sans_correction_c_est_l_estimation(brut):
    e = etat(brut)
    assert (e["total_kwh"], e["euros"], e["verdict"]) == (e["depart"]["total_kwh"], e["depart"]["euros"], e["depart"]["verdict"])
    assert (e["corrige"], e["confirmes"]) == (False, 0)


@pytest.mark.parametrize("mot", ["refus", "retire"])
def test_refus_et_retrait_sortent_du_calcul(brut, mot):
    e = etat(brut, affinage={"choix": {"a": {"etat": mot}}})
    assert {r["cle"] for r in e["rangs"]} == {"b", "c"} and [h["cle"] for h in e["hors"]] == ["a"]
    assert e["hors"][0]["etat"] == mot
    assert 0 < e["total_kwh"] < e["depart"]["total_kwh"] and e["corrige"]


def test_tous_retires(brut):
    e = etat(brut, affinage={"choix": {k: {"etat": "retire"} for k in "abc"}})
    assert (e["total_kwh"], e["rangs"], e["verdict"]) == (0, [], "non") and len(e["hors"]) == 3
    assert e["euros"]["prod"] == [0, 0, 0] and e["euros"]["conso"] == [0, 0, 0]


def test_accord_passe_en_tete(brut):
    e = etat(brut, affinage={"choix": {"c": {"etat": "accord"}}})
    assert e["rangs"][0]["cle"] == "c" and e["rangs"][0]["etat"] == "accord"


def test_consommation_confirmee_garde_l_estimation_visible(brut):
    e = etat(brut, faits={"b": {"kwh_an": 400_000}})
    b = next(r for r in e["rangs"] if r["cle"] == "b")
    assert (b["kwh_an"], b["source"], b["depart"]["kwh_an"], b["forme"]) == (400_000, "confirmé par toi", 100_000, "NAF10")
    assert e["total_kwh"] > e["depart"]["total_kwh"] and e["confirmes"] == 1
    sources = {r["cle"]: r["source"] for r in e["rangs"]}
    assert sources["a"] == "mesuré" and sources["c"] == "estimé"


def test_nom_confirme_ne_confirme_pas_la_consommation(brut):
    b = next(r for r in etat(brut, faits={"b": {"nom": "Scierie Durand"}})["rangs"] if r["cle"] == "b")
    assert (b["nom"], b["mention_nom"], b["source"]) == ("Scierie Durand", "confirmée", "estimé")


def test_activite_corrigee_change_la_courbe(brut):
    b = next(r for r in etat(brut, faits={"b": {"naf2": "55"}})["rangs"] if r["cle"] == "b")
    assert (b["naf2"], b["forme"], b["source"]) == ("55", "NAF55", "estimé")
    b = next(r for r in etat(brut, faits={"b": {"naf2": "71"}})["rangs"] if r["cle"] == "b")
    assert b["forme"] == "T:P1"


def test_activite_corrigee_selon_la_taille(brut):
    """Un voisin estimé à 20 MWh est un petit site. Mesuré par Enedis à l'adresse, il dépasse 36 kVA."""
    for confiance, forme in (("D", "PRO5510"), ("A", "NAF55")):
        par = PAR | {"b": PAR["b"] | {"kwh_an": 20_000, "confiance": confiance}}
        e = js("return A.calculer(M, v.c, v.par, { b: { naf2: '55' } }, {}, v.prix);", brut, c=CENTRALE, par=par, prix=CHERS)
        assert next(r for r in e["rangs"] + e["hors"] if r["cle"] == "b")["forme"] == forme


def test_un_petit_consommateur_mesure_paie_la_gestion_de_plus_de_36_kva(brut):
    """Et cela reste vrai quand Florent corrige sa consommation."""
    for confiance, faits, gestion in (("D", {}, 5), ("A", {}, 66), ("A", {"b": {"kwh_an": 30_000}}, 66)):
        par = PAR | {"b": PAR["b"] | {"kwh_an": 20_000, "confiance": confiance}}
        e = js("return A.calculer(M, v.c, v.par, v.f, { choix: { b: { etat: 'accord' } } }, v.prix);", brut, c=CENTRALE, par=par, f=faits, prix=CHERS)
        assert next(r for r in e["rangs"] if r["cle"] == "b")["gestion"] == gestion


def test_retour_au_depart(brut):
    assert etat(brut, faits={}, affinage={"choix": {"a": {"etat": "recruter"}}, "ajoutes": {}, "prix": {}}) == etat(brut)


def test_voisin_ajoute(brut):
    e = etat(brut, affinage={"ajoutes": {"x1": {"nom": "Boulangerie", "kwh_an": 80_000, "naf2": "10"}}})
    x = next(r for r in e["rangs"] if r["cle"] == "x1")
    assert (x["nom"], x["source"], x["distance_m"], x["ajoute"]) == ("Boulangerie", "ajouté par toi", None, True)
    assert e["total_kwh"] > e["depart"]["total_kwh"]


POSE = {"nom": "Boulangerie", "kwh_an": 80_000, "naf2": "10", "lat": 45.9, "lon": 5.31}


def test_voisin_ajoute_et_pose_dans_le_cercle(brut):
    """Posé sur la photo, il a une distance et un point sur la carte."""
    e = etat(brut, affinage={"ajoutes": {"x1": POSE}}, voisins=CENTRALE["voisins"] + [["x1", 640]], poses={"x1": {"x": .6, "y": .2}})
    x = next(r for r in e["rangs"] if r["cle"] == "x1")
    assert (x["distance_m"], x["x"], x["y"]) == (640, .6, .2)


def test_voisin_pose_hors_du_cercle_ne_compte_pas(brut):
    seul = etat(brut)["total_kwh"]
    for reponse in ("recruter", "accord"):
        e = etat(brut, affinage={"ajoutes": {"x1": POSE | {"etat": reponse}}}, x=0, y=0, poses={"x1": {"x": 3, "y": 4}})
        [x] = [v for v in e["hors"] if v["cle"] == "x1"]
        assert e["total_kwh"] == pytest.approx(seul) and (x["etat"], x["reponse"], x["distance_m"]) == ("loin", reponse, 5000)
    refuse = etat(brut, affinage={"ajoutes": {"x1": POSE | {"etat": "refus"}}}, x=0, y=0, poses={"x1": {"x": 3, "y": 4}})
    assert next(v for v in refuse["hors"] if v["cle"] == "x1")["etat"] == "refus"


def test_un_lieu_abime_ne_perd_pas_le_voisin():
    lire = lambda **p: js("return A.lireAffinage({ ajoutes: { x1: v.x } }).ajoutes.x1;", x=POSE | p)
    assert lire()["lat"] == 45.9 and lire()["lon"] == 5.31
    assert "lat" not in lire(lat="nord") and "lon" not in lire(lat="nord") and lire(lat="nord")["nom"] == "Boulangerie"


def test_un_accord_pose_compte_pour_le_cercle():
    accords = lambda **p: js("return A.accords({ c1: { choix: {}, ajoutes: { x1: v.x } } });", x=POSE | p)
    assert accords(etat="accord") == {"c1": ["x1"]} and accords() == {}
    assert js("const { lat, lon, ...x } = v.x; return A.accords({ c1: { ajoutes: { x1: { ...x, etat: 'accord' } } } });", x=POSE) == {}


def test_un_accord_ecarte_de_la_version_de_travail_tient_encore_le_cercle():
    """Un projet compte sur lui : l'écarter ici ne l'efface pas."""
    x = POSE | {"etat": "retire", "commun": "accord"}
    assert js("return A.accords({ c1: { ajoutes: { x1: v.x } } });", x=x) == {"c1": ["x1"]}
    assert "commun" not in js("return A.lireAffinage({ ajoutes: { x1: v.x } }).ajoutes.x1;", x=x | {"commun": "nul"})


def test_sans_nom_il_reste_a_trouver(brut):
    noms = lambda n: next(r for r in etat(brut, affinage={"ajoutes": {"x1": POSE | {"nom": n}}})["rangs"] if r["cle"] == "x1")["mention_nom"]
    assert [noms(n) for n in ("Consommateur non identifié", "Consommateur non identifié 2", "Four")] == ["à trouver", "à trouver", "confirmée"]


def test_l_origine_du_lieu_est_dite(brut):
    x = lambda **p: next(r for r in etat(brut, affinage={"ajoutes": {"x1": POSE | p}}, voisins=CENTRALE["voisins"] + [["x1", 640]], poses={"x1": {"x": .6, "y": .2}})["rangs"] if r["cle"] == "x1")
    assert x(pose=1)["pose"] is True and x(pose=1)["precision"] == "numéro" and x()["pose"] is False and "precision" not in x()


def test_claude_ne_lit_pas_un_refus_pour_un_voisin_hors_du_cercle(brut):
    r = js("const e = A.calculer(M, v.c, v.par, {}, v.a, v.prix); const x = A.vue(v.c, e, null); return [x.exclus, x.loin];", brut, par=PAR, prix=PRIX, a={"ajoutes": {"x1": POSE}}, c=CENTRALE | {"x": 0, "y": 0, "poses": {"x1": {"x": 3, "y": 4}}})
    assert r == [0, 1]


def test_un_voisin_pose_n_est_plus_a_verifier():
    lignes = {"g_c1_position": {"valeur": {"lat": 45.9, "lon": 5.3}, "le": "2026-12-26T10:00:00.000Z"}, "a_c1_x1": {"valeur": POSE, "le": "2026-12-26T09:00:00.000Z"}}
    assert js("return A.averifier(v.l, 'c1');", l=lignes) == []


def test_pourquoi_un_voisin_pose_est_dehors():
    dit = lambda m, etat="recruter", perimetre=None, cercle=False: js("return A.dehors({ distance_m: v.m, reponse: v.e }, v.p, v.c);", m=m, e=etat, p=perimetre, c=cercle)
    assert "2,4" in dit(2400) and "trop loin" in dit(2400)
    assert "s'il dit oui" in dit(1500).lower() and "s'il dit oui" not in dit(1500, "accord").lower() and "s'il dit oui" not in dit(1500, cercle=True).lower()
    assert "10 km" in dit(5400, perimetre=10)
    assert "urbaine" in js("return A.dehors({ distance_m: 3800, reponse: 'recruter', jusqua: 2 }, 10, false);") and "urbaine" not in js("return A.dehors({ distance_m: 5400, reponse: 'recruter', jusqua: 20 }, 10, false);")


def test_voisin_disparu_signale(brut):
    e = etat(brut, affinage={"choix": {"vieux": {"etat": "accord", "qui": "Garage Petit"}, "autre": {"etat": "recruter"}}})
    assert e["disparus"] == ["Garage Petit"] and len(e["rangs"]) == 3


def test_voisin_trop_loin_n_est_pas_dit_disparu(brut):
    """La centrale a été déplacée : ce voisin existe toujours dans les données, mais plus à 2 km."""
    e = etat(brut, affinage={"choix": {"c": {"etat": "accord", "qui": "Usine C"}, "vieux": {"etat": "refus", "qui": "Garage"}}}, voisins=[["a", 300], ["b", 500]])
    assert e["disparus"] == ["Garage"] and e["eloignes"] == [{"nom": "Usine C", "km": None}]


@pytest.mark.parametrize("faits, affinage", [
    ({"b": {"kwh_an": -5}}, None), ({"b": {"kwh_an": "12"}}, None), ({"b": {"kwh_an": 1e12}}, None), ({"b": None}, None),
    ({"b": {"naf2": "zz"}}, None), ({"b": {"paye": -4}}, None), ({"b": {"paye": 900}}, None), ({"b": {"nom": "  "}}, None), (None, {"choix": {"a": {"etat": "bizarre"}}}),
    (None, {"ajoutes": {"x": {"nom": "", "kwh_an": 10}}}), (None, {"ajoutes": {"x": {"nom": "A", "kwh_an": None, "naf2": "10"}}}),
    (None, {"prix": {"acc": "cher"}}), (None, {"prix": {"inconnu": 3}}), (None, {"prix": {"evite": 90}}), (None, {"choix": [], "ajoutes": 3, "prix": None})])
def test_document_abime_ignore(brut, faits, affinage):
    e = etat(brut, faits, affinage)
    assert e["total_kwh"] == pytest.approx(e["depart"]["total_kwh"]) and e["euros"] == e["depart"]["euros"] and not e["corrige"]


# Prix : les cinq règles, appliquées aux voisins d'une centrale

GROSSE = {"kw": 3000, "plancher": PLANCHER | {"complement": True}}


def test_prix_de_vente_du_producteur(brut):
    e = etat(brut, affinage={"prix": {"vente": 80}})
    assert e["plancher"] == [80, 80, 80] and e["corrige"] and set(e["prix_donnes"]) == {"vente"}
    assert e["euros"]["prod"][1] > etat(brut)["euros"]["prod"][1] and e["depart"]["euros"] == etat(brut)["euros"]
    for r in e["rangs"]:       # ce qu'il évite, moins 10 % ; à mi-chemin de 80
        assert r["haut"][1] == pytest.approx(r["contrat"]["paye"][1] + r["contrat"]["taxe"][1])
        assert r["prix"] == pytest.approx((80 + r["haut"][1] * .9) / 2) and r["haut"][1] - r["prix"] >= .1 * r["haut"][1]


def test_chaque_voisin_a_son_contrat_probable(brut):
    e = etat(brut, faits={"a": {"paye": 60}}, affinage={"choix": {"c": {"etat": "refus"}}})
    assert {v["cle"]: v["contrat"]["cle"] for v in e["rangs"] + e["hors"]} == {"a": "moyen", "b": "moyen", "c": "moyen"}
    assert all("contrat" in v for v in etat(brut, plancher=PLANCHER | {"prix": None})["rangs"])


def test_un_meme_prix_pour_tous(brut):
    e = etat(brut, affinage={"prix": {"acc": 100, "vente": 80, "frais_an": 1000}})
    mwh = e["total_kwh"] / 1000
    assert [r["prix"] for r in e["rangs"]] == [100] * 3 and e["euros"]["prod"][:2] == pytest.approx([mwh * 20 - 1000] * 2)
    assert e["euros"]["prod"][2] == pytest.approx(e["euros"]["prod"][1]) and all(r["prix_haut"] == 100 for r in e["rangs"])        # le même pour tous : l'optimiste ne le dépasse pas


def test_voisin_qui_n_y_gagnerait_pas_n_est_pas_recrute(brut):
    e = etat(brut, faits={"a": {"paye": 60}})       # 60 + 26,35 évités, contre 95 déjà touchés par le producteur
    assert [(h["cle"], h["etat"], h["prix"]) for h in e["hors"]] == [("a", "prix", None)]
    assert e["nombre"] == 2 and "a" not in [r["cle"] for r in e["rangs"]] and e["total_kwh"] < etat(brut)["total_kwh"]
    assert e["confirmes"] == 1 and e["depart"]["total_kwh"] == etat(brut)["total_kwh"]


def test_un_accord_reste_compte_meme_sans_marge(brut):
    e = etat(brut, faits={"a": {"paye": 60}}, affinage={"choix": {"a": {"etat": "accord"}}})
    a = next(r for r in e["rangs"] if r["cle"] == "a")
    assert a["prix"] == pytest.approx(86.35 * .9) and e["hors"] == [] and a["economie"][1] > 0


def test_tarif_inconnu_pas_d_euros_inventes(brut):
    e = etat(brut, plancher=PLANCHER | {"prix": None})
    assert (e["euros"], e["verdict"], e["nombre"], e["hors"]) == ({"prod": None, "conso": None}, "creuser", 3, [])
    assert e["total_kwh"] > 0 and all(r["prix"] is None and r["economie"] is None for r in e["rangs"])
    assert "demande au producteur" in js("return A.phrase(v.e);", e=e)
    assert etat(brut, affinage={"prix": {"vente": 80}}, prix=CHERS, plancher=PLANCHER | {"prix": None})["euros"]["prod"][1] > 0


def test_plus_de_500_kw_montre_les_deux_cas(brut):
    e = etat(brut, prix=CHERS, **GROSSE)
    perdu, garde = e["cas"]
    assert (perdu["quoi"], garde["quoi"]) == ("perdu", "garde") and garde["euros"]["prod"][1] > perdu["euros"]["prod"][1]
    assert e["total_kwh"] == perdu["total_kwh"] and e["plancher"] == PLANCHER["prix"] and garde["plancher"] == PRIX["marche"]
    assert perdu["nombre"] == 3 and all(r["prix"] < r["haut"][1] * .9 and r["accise"] == 0 for r in e["rangs"])


def test_creuser_si_la_centrale_ne_gagne_qu_avec_le_complement(brut):
    cher = GROSSE | {"plancher": PLANCHER | {"complement": True, "prix": [130, 140, 150]}}
    e = etat(brut, prix=CHERS, **cher)
    assert e["verdict"] == "creuser" and e["nombre"] == 0 and e["cas"][1]["euros"]["prod"][1] > 0
    assert "complément de rémunération" in js("return A.phrase(v.e);", e=e)
    garde, perdu = (etat(brut, affinage={"prix": {"complement": n}}, prix=CHERS, **cher) for n in (1, 0))
    assert garde["verdict"] == "interessant" and garde["nombre"] == 3 and len(garde["cas"]) == 1
    assert perdu["verdict"] == "non" and "paie trop bien" in js("return A.phrase(v.e);", e=perdu)
    # Le cas prudent n'a personne, l'autre si : on dit combien, sans jamais le compter
    assert e["si_garde"] == {"nombre": 3, "kwh": pytest.approx(garde["total_kwh"])} and e["total_kwh"] == 0
    assert garde["si_garde"] is perdu["si_garde"] is etat(brut, prix=CHERS, **GROSSE)["si_garde"] is None


def test_meme_partage_calcule_une_seule_fois(brut):
    r = js("""let n = 0; const N = { ...M, partage: (...a) => { n++; return M.partage(...a); } };
        for (const part of [.2, .5, .8]) A.calculer(N, v.c, v.par, {}, {}, { ...v.prix, part_producteur: part }, false);
        const avant = n; A.calculer(N, v.c, v.par, { a: { kwh_an: 5e5 } }, {}, v.prix, false); return [avant, n];""", brut, c=CENTRALE, par=PAR, prix=PRIX)
    assert r == [1, 2]


def test_secteurs_comme_python():
    codes = [f"{i:02d}" for i in range(1, 100)]
    assert js("return v.l.map(A.secteur);", l=codes) == [estimation.secteur_de(c) for c in codes]


def test_activites_lisibles():
    noms = js("return A.ACTIVITES;")
    assert len(noms) >= 85 and all(len(k) == 2 and "—" not in t for k, t in noms.items())
    assert js("return [A.activite('10'), A.activite(''), A.activite('zz')];")[1:] == ["activité inconnue"] * 2


# Ce que la fiche affiche

def test_lire_nombre_accepte_zero_pour_des_frais():
    assert js("return [A.lireNombre('0', 100, true), A.lireNombre('101', 100, true), A.lireNombre('-1', 100, true)];") == [0, None, None]


@pytest.mark.parametrize("euros, rangs, mots", [
    ([-1, 5000, 9000], 2, ["gagnerait environ 5\u202f000 €", "avec ces voisins"]), ([-9000, -100, 4000], 2, ["À creuser", "prix"]),
    ([-9000, -5000, -10], 2, ["Pas intéressant"]), ([-5000, -3000, -2000], 0, ["Aucun voisin retenu"])])
def test_phrase_de_verdict(euros, rangs, mots):
    r = js("return A.phrase({ euros: { prod: v.e }, verdict: require(v.f).juger([{ euros: { prod: v.e } }]), rangs: Array(v.n).fill({}) });", f=str(APP / "prix.js"), e=euros, n=rangs)
    assert all(m in r for m in mots) and "NaN" not in r


def test_petits_voisins_replies_sauf_s_ils_comptent():
    rang = lambda cle, kwh, part, **k: {"cle": cle, "kwh_an": kwh, "part": part, "etat": "recruter"} | k
    r = js("return A.decouper(v.r, 10000);", r=[
        rang("a", 9000, .5), rang("b", 90_000, .81), rang("c", 9000, .85), rang("d", 9000, .9, corrige=True), rang("e", 9000, .95, etat="accord"),
        rang("f", 50_000, .99), rang("g", 10, 1)])
    assert r["seuil"] == 2 and [x["cle"] for x in r["grands"]] == ["a", "b", "d", "e", "f"] and [x["cle"] for x in r["petits"]] == ["c", "g"]
    assert js("return A.decouper([], 10000);") == {"seuil": 0, "grands": [], "petits": []}


def test_calcul_court_pour_la_liste(brut):
    r = js("return [true, false].map(o => A.calculer(M, v.c, v.par, v.f, {}, v.prix, o));", brut, c=CENTRALE, par=PAR, f={"b": {"kwh_an": 9e5}}, prix=CHERS)
    assert r[1]["rangs"] == [] and r[0]["euros"] == r[1]["euros"] and r[0]["verdict"] == r[1]["verdict"] and r[1]["nombre"] == 3


def test_vue_pour_claude(brut):
    r = js("const e = A.calculer(M, v.c, v.par, {}, { choix: { a: { etat: 'refus' } } }, v.prix); return [e, A.vue(v.c, e)];", brut, c=CENTRALE, par=PAR, prix=PRIX)
    assert (r[1]["partage_kwh"], r[1]["nb_consommateurs"], r[1]["commune"]) == (r[0]["total_kwh"], 2, "Blyes")
    assert [x["cle"] for x in r[1]["rangs"]] == [x["cle"] for x in r[0]["rangs"]] and r[1]["exclus"] == 1


# Relecture du lot 1a

def test_correction_d_un_voisin_disparu_signalee():
    """Une consommation corrigée sans accord ni refus : si le voisin disparaît des données, Florent doit le savoir."""
    lignes = {"f_vieux_kwh_an": {"valeur": 900_000, "qui": "12 rue du Port"}, "f_vieux_naf2": {"valeur": "10", "qui": "12 rue du Port"},
              "f_nomme_nom": {"valeur": "Scierie Petit", "qui": "3 rue Haute"}, "f_ancien_kwh_an": {"valeur": 5000},
              "f_a_kwh_an": {"valeur": 5000, "qui": "Encore là"}, "f_efface_kwh_an": {"valeur": None, "qui": "Effacé"},
              "c_c1_vieux": {"valeur": {"etat": "accord"}}}
    assert js("return A.perdus(v.l, v.par);", l=lignes, par=PAR) == ["12 rue du Port", "Scierie Petit", "un voisin sans nom"]


@pytest.mark.parametrize("cle", ['"><img src=q onerror=alert(1)>', "a b", "a'b", "a\nb", ""])
def test_cle_piegee_refusee(cle):
    ids = [f"f_{cle}_nom", f"c_c1_{cle}", f"a_c1_{cle}", f"c_{cle}_a", f"p_{cle}_acc"]
    assert js("return v.ids.map(i => A.ligneValide(i, {valeur: 1}));", ids=ids) == [False] * 5


def test_cles_reelles_acceptees():
    ids = ["f_39940df0667d_kwh_an", "c_17W000001480165I_39940df0667d", "a_17W000001480165I_x12345", "p_17W000001480165I_frais_an", "p_17W000001480165I_complement", "f_39940df0667d_paye"]
    assert js("return v.ids.map(i => A.ligneValide(i, {valeur: 1}));", ids=ids) == [True] * 6


# Un site ne peut être que dans une opération à la fois (convention Enedis-MOP-CF_037E, version 2, article 2).

def engage(brut, engages, affinage=None):
    return js("return A.calculer(M, v.c, v.par, {}, v.aff, v.prix, true, v.engages);", brut, c=CENTRALE, par=PAR,
              aff=affinage or {}, prix=PRIX, engages=engages)


def test_accords_de_toute_la_zone():
    affinages = {"c1": {"choix": {"a": {"etat": "accord"}, "b": {"etat": "refus"}}}, "c2": {"choix": {"a": {"etat": "accord"}}}}
    assert js("return A.engagements(v.a);", a=affinages) == {"a": ["c1", "c2"]}


def test_accord_ailleurs_sort_du_calcul(brut):
    e = engage(brut, {"a": ["c2"]})
    assert [(v["cle"], v["etat"], v["ailleurs"]) for v in e["hors"]] == [("a", "ailleurs", ["c2"])]
    assert "a" not in [r["cle"] for r in e["rangs"]] and e["total_kwh"] < etat(brut)["total_kwh"]
    assert e["corrige"] and not e["a_effacer"]      # le résultat change, mais il n'y a rien à effacer sur cette fiche


def test_accord_ici_n_est_pas_un_accord_ailleurs(brut):
    e = engage(brut, {"a": ["c1"]}, {"choix": {"a": {"etat": "accord"}}})
    assert e["hors"] == [] and e["rangs"][0]["cle"] == "a" and e["rangs"][0]["ailleurs"] == [] and e["a_effacer"]


def test_deux_accords_restent_visibles_et_sont_signales(brut):
    e = engage(brut, {"a": ["c1", "c2"]}, {"choix": {"a": {"etat": "accord"}}})
    assert e["rangs"][0]["ailleurs"] == ["c2"] and e["hors"] == []


def test_refus_ici_l_emporte_sur_un_accord_ailleurs(brut):
    e = engage(brut, {"a": ["c2"]}, {"choix": {"a": {"etat": "refus"}}})
    assert [v["etat"] for v in e["hors"]] == ["refus"]


LOIN = {"nom": "Four", "kwh_an": 80_000, "naf2": "10", "lat": 45.9, "lon": 5.31}


@pytest.mark.parametrize("affinage, engages, plus, attendu", [
    ({}, {}, {}, {"a": "recruter", "b": "recruter", "c": "recruter"}),
    ({"choix": {"a": {"etat": "refus"}, "b": {"etat": "retire"}, "c": {"etat": "accord"}}}, {"a": ["c2"], "c": ["c1", "c2"]}, {}, {"a": "refus", "b": "retire", "c": "accord"}),
    ({}, {"a": ["c2"], "b": ["c1"]}, {}, {"a": "ailleurs", "b": "recruter", "c": "recruter"}),
    ({"choix": {"a": {"etat": "recruter"}}}, {"a": ["c2"]}, {}, {"a": "ailleurs", "b": "recruter", "c": "recruter"}),
    ({"cercle": {"x": 0.1, "y": 0, "m": [100, 0], "de": [0, 0], "voisins": [["a", 300]]}, "choix": {"b": {"etat": "accord"}}}, {}, {"x": 0, "y": 0}, {"a": "recruter"}),
    ({"cercle": {"x": 0.1, "y": 0, "m": [100, 0], "de": [0, 0], "voisins": [["a", 300]]}}, {}, {"x": 0, "y": 0, "perimetre": 10}, {"a": "recruter", "b": "recruter", "c": "recruter"}),
    ({"ajoutes": {"x1": LOIN, "x2": LOIN | {"etat": "refus"}, "x3": {"nom": "Gare", "kwh_an": 1, "naf2": "10", "etat": "accord"}}}, {}, {"x": 0, "y": 0, "poses": {"x1": {"x": 3, "y": 4}, "x2": {"x": 3, "y": 4}}},
     {"a": "recruter", "b": "recruter", "c": "recruter", "x1": "loin", "x2": "refus", "x3": "accord"}),
])
def test_l_etat_d_un_voisin_sans_rien_calculer(brut, affinage, engages, plus, attendu):
    """Les mêmes que le calcul de la fiche. None : hors de portée, il n'est pas dans ce calcul."""
    cles = ["a", "b", "c", "x1", "x2", "x3", "inconnu"]
    r = js("const e = A.calculer(M, v.c, v.par, {}, v.a, v.prix, true, v.engages), lire = A.etats(v.c, v.a, v.engages); return [[...e.rangs, ...e.hors].map(x => [x.cle, ['prix', 'optimum'].includes(x.etat) ? 'recruter' : x.etat]), v.cles.map(k => [k, lire(k)]), lire('c1')];",
           brut, c=CENTRALE | plus, par=PAR, a=affinage, prix=CHERS, engages=engages, cles=cles)
    assert dict(r[0]) == attendu and dict(r[1]) == {k: attendu.get(k) for k in cles} and r[2] == ""


def test_l_etat_d_un_voisin_dans_une_boucle():
    """Un producteur n'a pas d'état : il y est, ou il n'y est plus. Les voisins sont ceux de la boucle, et un accord avec un de ses producteurs n'est pas un accord ailleurs."""
    lire = lambda ps, **a: js("const lire = A.etats(v.c, v.a, { a: ['c2'], b: ['c3'] }); return ['c1', 'c2', 'c3', 'a', 'b', 'c'].map(lire);", c={"id": "c1", "voisins": [["a", 300], ["b", 300]]}, a=a | {"boucle": {"producteurs": [{"id": i} for i in ps], "voisins": [["a", 300], ["b", 300], ["c", 300]]}})
    assert lire(["c1", "c2"]) == ["", "", None, "recruter", "ailleurs", "recruter"]
    assert lire(["c1"]) == ["", None, None, "ailleurs", "ailleurs", None]      # le deuxième producteur n'y entre plus : il reste la centrale et ses voisins


def test_l_etat_d_un_voisin_d_une_autre_zone():
    """Ses voisins ne sont pas chargés : seules les réponses de Florent comptent."""
    r = js("const lire = A.etats({ id: 'c9' }, { choix: { a: { etat: 'refus' } } }, { b: ['c1'] }); return ['a', 'b', 'c', 'c9'].map(lire);")
    assert r == ["refus", "ailleurs", "recruter", ""]


def test_accord_avec_une_centrale_disparue():
    a = {"c1": {"choix": {"a": {"etat": "accord"}}}, "vieille": {"choix": {"a": {"etat": "accord"}, "b": {"etat": "accord"}}}}
    assert js("return A.engagements(v.a, new Set(['c1', 'c2']));", a=a) == {"a": ["c1"]}


# Défauts trouvés à la relecture du 25/12/2026

def test_potentiel_sans_tenir_compte_des_prix(brut):
    """Les messages au producteur parlent des voisins repérés, pas de ceux que les prix gardent."""
    plein, trie = etat(brut), etat(brut, faits={"a": {"paye": 60}})
    assert trie["nombre"] == 2 and trie["potentiel"]["nombre"] == 3
    assert trie["potentiel"]["kwh"] == pytest.approx(plein["total_kwh"]) and trie["total_kwh"] < trie["potentiel"]["kwh"]


def test_la_taxe_evitee_est_separee_de_la_facture(brut):
    a = next(r for r in etat(brut, faits={"a": {"paye": 115}})["rangs"] if r["cle"] == "a")
    assert a["accise"] == 26.35 and a["haut"][1] - a["accise"] == pytest.approx(115)
    assert etat(brut, prix=CHERS, **GROSSE)["rangs"][0]["accise"] == 0


def test_un_prix_commun_trop_haut_n_accuse_pas_le_contrat(brut):
    e = etat(brut, affinage={"prix": {"acc": 300}})
    p = js("return A.phrase(v.e);", e=e)
    assert e["nombre"] == 0 and "ton prix" in p and "contrat" not in p


def test_sans_voisin_pas_d_operation_donc_pas_de_perte(brut):
    e = etat(brut, affinage={"choix": {k: {"etat": "refus"} for k in PAR}})
    assert e["nombre"] == 0 and e["euros"]["prod"] == [0, 0, 0] and e["verdict"] == "non"


@pytest.mark.parametrize("texte, attendu", [("115", 115), ("92,5", 92.5), ("10", 10), ("0,115", None), ("9,9", None), ("401", None), ("abc", None)])
def test_un_prix_en_euros_par_kwh_est_refuse(texte, attendu):
    assert js("return A.lirePrix(v.t);", t=texte) == attendu


def test_ajout_d_avant_le_deplacement_a_verifier():
    """L'outil ne connaît pas l'adresse d'un voisin ajouté à la main : après un déplacement, il faut le revérifier."""
    ajout = lambda nom, le: {"valeur": {"nom": nom, "kwh_an": 9, "naf2": "10"}, "le": le}
    lignes = {"g_c1_position": {"valeur": {"lat": 45.9, "lon": 5.3}, "le": "2026-12-26T10:00:00.000Z"}, "a_c1_x1": ajout("Usine", "2026-12-26T09:00:00.000Z"),
              "a_c1_x2": ajout("Four", "2026-12-26T11:00:00.000Z"), "a_c2_x3": ajout("Autre", "2026-12-26T09:00:00.000Z"), "a_c1_x4": {"valeur": None, "le": "2026-12-26T09:00:00.000Z"}}
    assert js("return A.averifier(v.l, 'c1');", l=lignes) == ["Usine"]
    assert js("return A.averifier(v.l, 'c2');", l=lignes) == []
    assert js("return A.averifier({ ...v.l, g_c1_position: { valeur: null, le: '2026-12-26T12:00:00.000Z' } }, 'c1');", l=lignes) == ["Usine", "Four"]      # remise au départ : c'est aussi un déplacement


def test_ajout_d_avant_le_retrecissement_du_perimetre_a_verifier():
    """Ajouté à 8 km quand la centrale était à 20 km : de retour à 2 km, il faut le dire."""
    a = {"a_c1_x1": {"valeur": {"nom": "Usine", "kwh_an": 9, "naf2": "10"}, "le": "2026-12-26T09:00:00.000Z"}}
    dit = lambda valeur, le: js("return A.averifier(v.l, 'c1');", l=a | {"g_c1_perimetre": {"valeur": valeur, "le": f"2026-12-26T{le}:00:00.000Z"}})
    assert [dit(None, "10"), dit(10, "10"), dit(20, "10"), dit(None, "08")] == [["Usine"], ["Usine"], [], []]


# La vraie facture d'un voisin

FACTURE = {"prix": {"hp": 160, "hc": 90}, "creuses": [[12, 14]], "date": "2026-11-30"}


def voisin_a(e):
    return next(r for r in e["rangs"] + e["hors"] if r["cle"] == "a")


def test_la_facture_se_pese_au_soleil_de_la_centrale(brut):
    faits = {"a": {"facture": FACTURE}}
    petite, grande = (voisin_a(etat(brut, faits, kwh_an=k)) for k in (60_000, 3_000_000))
    assert 90 < petite["paye"] < grande["paye"] - 1 < 160
    assert petite["facture"] == FACTURE and set(petite["parts"]) == {"hp", "hc"} and petite["corrige"]
    assert grande["haut"] == pytest.approx([grande["paye"] + 26.35] * 3)


def test_la_facture_l_emporte_puis_s_efface(brut):
    paye = lambda f: voisin_a(etat(brut, {"a": f} if f else {})).get("paye")
    assert paye({"paye": 120, "facture": FACTURE}) == paye({"facture": FACTURE}) != 120
    assert paye({"paye": 120}) == 120 and paye(None) is None


def test_facture_abimee_ignoree(brut):
    assert voisin_a(etat(brut, {"a": {"paye": 120, "facture": {"prix": {"hp": 160}}}}))["paye"] == 120
    assert js("return A.lireFait({ facture: { prix: { unique: 0.1 } } });") == {}


def test_facture_d_un_voisin_ajoute(brut):
    x = {"nom": "Garage", "kwh_an": 80_000, "naf2": "45", "etat": "recruter", "facture": FACTURE}
    e = etat(brut, affinage={"ajoutes": {"x1": x}})
    assert 90 < next(r for r in e["rangs"] + e["hors"] if r["cle"] == "x1")["paye"] < 160


def test_ligne_de_la_facture():
    assert js("return ['f_a1_facture', 'f_a1_factures'].map(i => A.ligneValide(i, { valeur: {} }));") == [True, False]
    assert js("return A.depuisLignes({ f_a_facture: { valeur: v.f } }).faits;", f=FACTURE) == {"a": {"facture": FACTURE}}


def test_la_gestion_se_retire_de_l_economie_du_voisin(brut):
    sans, avec = etat(brut, prix=CHERS | {"gestion": []}), etat(brut, prix=CHERS)
    gros = lambda e, k: next(r for r in e["rangs"] if r["cle"] == k)["economie"]
    assert gros(sans, "a")[1] - gros(avec, "a")[1] == pytest.approx(66)      # 200 MWh par an : au-dessus de 36 kVA
    assert sans["euros"]["prod"] == avec["euros"]["prod"]
    hta = {"a": {"kwh_an": 2_000_000}}
    assert gros(etat(brut, hta, prix=CHERS | {"gestion": []}), "a")[1] - gros(etat(brut, hta, prix=CHERS), "a")[1] == pytest.approx(132)


# Un voisin que la gestion ferait perdre n'est pas démarché (Florent, 26/12/2026)

PETIT = voisin("petit", 300)


def avec_petit(brut, affinage=None, prix=PRIX):
    return js("return A.calculer(M, v.c, v.par, {}, v.aff, v.prix);", brut, c=CENTRALE | {"voisins": [*CENTRALE["voisins"], ["petit", 200]]},
              par=PAR | {"petit": PETIT}, aff=affinage or {}, prix=prix)


def test_un_voisin_que_la_gestion_ferait_perdre_est_ecarte(brut):
    e, sans = avec_petit(brut), avec_petit(brut, prix=PRIX | {"gestion": []})
    assert "petit" in [r["cle"] for r in sans["rangs"]] and "petit" not in [r["cle"] for r in e["rangs"]]
    [p] = [v for v in e["hors"] if v["cle"] == "petit"]
    assert p["etat"] == "prix" and p["perdant"] is True
    assert e["total_kwh"] == pytest.approx(etat(brut)["total_kwh"]) and all(r["economie"][1] >= 0 for r in e["rangs"])


def test_un_accord_perdant_reste_compte(brut):
    e = avec_petit(brut, {"choix": {"petit": {"etat": "accord"}}})
    [p] = [r for r in e["rangs"] if r["cle"] == "petit"]
    assert p["economie"][1] < 0


def test_les_plus_perdants_partent_d_abord(brut):
    """Quand un voisin s'en va, sa part revient aux autres : certains, perdants au départ, redeviennent gagnants."""
    f = """const l = Array.from({ length: 40 }, (_, i) => ({ ...v.modele, cle: 'n' + i, kwh_an: 20000 + 100 * i }));
        const c = { ...v.c, kwh_an: 5000, voisins: l.map(x => [x.cle, 100]) };
        const e = A.calculer(M, c, Object.fromEntries(l.map(x => [x.cle, x])), {}, {}, v.prix);
        return { restent: e.rangs.length, pire: Math.min(...e.rangs.map(r => r.economie[1])), hors: e.hors.length };"""
    r = js(f, brut, modele=PAR["a"], c=CENTRALE, prix=PRIX)
    assert 0 < r["restent"] < 40 and r["pire"] >= 0 and r["restent"] + r["hors"] == 40


def test_la_phrase_n_accuse_pas_le_contrat_quand_c_est_la_gestion():
    e = {"euros": {"prod": [0, 0, 0]}, "verdict": "non", "rangs": [], "hors": [{"etat": "prix", "perdant": True}]}
    assert "frais" in js("return A.phrase(v.e);", e=e) and "contrat" not in js("return A.phrase(v.e);", e=e)
    e["hors"].append({"etat": "prix"})
    assert "contrat du producteur" in js("return A.phrase(v.e);", e=e)


def test_l_ordre_deja_calcule_est_repris(brut):
    """À 20 km, l'ordre de 400 voisins prend une demi-seconde : ouvrir une fiche de voisin ne doit pas le refaire."""
    f = """let n = 0; const N = { ...M, ordre: (...a) => { n++; return M.ordre(...a); } }, par = v.par;
        const calc = a => A.calculer(N, v.c, par, {}, a, v.prix); const x = calc({}), y = calc({}), m = n; calc({ choix: { a: { etat: "accord" } } });
        return [m, n, JSON.stringify(x.rangs) === JSON.stringify(y.rangs)];"""
    assert js(f, brut, c=CENTRALE, par=PAR, prix=PRIX) == [1, 2, True]


def test_pas_interessant_ne_dit_pas_jamais(brut):
    """Un voisin qui signe aujourd'hui paie bien plus : le verdict ne vaut qu'aux prix estimés."""
    e = etat(brut, affinage={"prix": {"vente": 100}})
    p = js("return [A.phrase(v.e), K.prochaineAction(v.c, v.e)];", e=e, c=CENTRALE | {"localisation": "placée", "acc": "oui"})
    assert e["verdict"] == "non" and "aux prix estimés" in p[0] and "pour l'instant" in p[1] and not any("même au mieux" in t for t in p)


# Défauts trouvés à la relecture du contrat probable (26/12/2026)

def test_un_premier_accord_ne_vide_pas_la_centrale(brut):
    cher = GROSSE | {"plancher": PLANCHER | {"complement": True, "prix": [130, 140, 150]}}
    e = etat(brut, affinage={"choix": {"c": {"etat": "accord"}}}, prix=CHERS, **cher)
    assert e["nombre"] == 1 and e["si_garde"]["nombre"] == 3 and e["si_garde"]["kwh"] > e["total_kwh"]
    tous = etat(brut, affinage={"choix": {k: {"etat": "accord"} for k in PAR}}, prix=CHERS, **cher)
    assert tous["nombre"] == 3 and tous["si_garde"] is None


def test_un_voisin_qui_refuse_garde_sa_taxe(brut):
    e = etat(brut, affinage={"choix": {"a": {"etat": "refus"}}})
    assert e["hors"][0]["accise"] == 26.35 and etat(brut, affinage={"choix": {"a": {"etat": "refus"}}}, **GROSSE)["hors"][0]["accise"] == 0


# Dépendance : ce que la centrale perd si un voisin s'en va

def dependre(brut, seuil=.3, **valeurs):
    return js("const e = A.calculer(M, v.c, v.par, {}, {}, v.prix); return [A.dependance(M, v.c, e, v.seuil), e];", brut,
              c=CENTRALE, par=PAR, prix=CHERS, seuil=seuil, **valeurs)


def test_dependance_recalcule_sans_ce_voisin(brut):
    fragiles, e = dependre(brut, seuil=0)
    assert len(fragiles) == 3 and [x["part"] for x in fragiles] == sorted((x["part"] for x in fragiles), reverse=True)
    for x in fragiles:
        reste = js("return M.partage(v.c, v.r).total_kwh;", brut, c=CENTRALE, r=[r for r in e["rangs"] if r["cle"] != x["cle"]])
        assert x["perte_kwh"] == pytest.approx(e["total_kwh"] - reste)
        assert x["part"] == pytest.approx(x["perte_kwh"] / e["total_kwh"])


def test_dependance_sous_le_seuil_tue(brut):
    toutes, _ = dependre(brut, seuil=0)
    assert [x["cle"] for x in dependre(brut, seuil=toutes[0]["part"])[0]] == [toutes[0]["cle"]]
    assert dependre(brut, seuil=toutes[0]["part"] + 1e-6)[0] == []


def test_dependance_sans_voisin(brut):
    assert js("return A.dependance(M, v.c, {rangs: [], total_kwh: 0}, .3);", brut, c=CENTRALE) == []


def test_la_vue_porte_la_dependance(brut):
    vue = js("const e = A.calculer(M, v.c, v.par, {}, {}, v.prix); return A.vue(v.c, e, null, A.dependance(M, v.c, e, 0));", brut, c=CENTRALE, par=PAR, prix=CHERS)
    assert len(vue["fragiles"]) == 3


# Un immeuble de logements ajouté à la main

def immeuble(brut, kwh=52_000, **champs):
    aff = {"choix": {}, "ajoutes": {"x1": {"nom": "Immeuble", "kwh_an": kwh, "naf2": "98", "etat": "recruter", "de": "a" * 12} | champs}, "prix": {}}
    return js("const e = A.calculer(M, v.c, v.par, {}, v.aff, v.prix); return [...e.rangs, ...e.hors].find(r => r.cle === 'x1');", brut, c=CENTRALE, par=PAR, aff=aff, prix=CHERS)


def test_un_immeuble_paie_comme_des_foyers_pas_comme_un_gros_site(brut):
    v = immeuble(brut, kwh=520_000)
    assert v["contrat"]["cle"] == "petit" and v["naf2"] == "98"
    assert v["gestion"] == 200 * 5, "200 foyers de 2,6 MWh : autant de petits compteurs à gérer"
    assert immeuble(brut, kwh=1000)["gestion"] == 5


def test_l_origine_d_un_ajout_est_gardee_si_elle_est_propre():
    lire = lambda de: js("return A.lireAffinage({ajoutes: {x1: {nom: 'I', kwh_an: 5, naf2: '98', de: v.de}}}).ajoutes.x1.de ?? null;", de=de)
    assert lire("a" * 12) == "a" * 12 and lire('"><script>') is None and lire(3) is None


# Combien de « oui » suffisent pour que le producteur y gagne

def suffisent(brut, affinage=None, prix=PRIX, par=PAR, **centrale):
    return js("const c = v.c, e = A.calculer(M, c, v.par, {}, v.aff, v.prix), r = A.suffisent(M, c, e);"
              "return { r, prod: e.cas.map(x => x.euros.prod?.[1] ?? null), verdict: e.verdict,"
              " verif: r && [0, 1].map(n => { const x = e.cas[r.cas], l = r.qui.slice(0, r.qui.length - n).map(q => x.gardes.find(g => g.cle === q.cle)); return P.euros(l, A.partager(M, c, l).par, x.plancher, x.ecos[0]).prod[1]; }) };"
              .replace("P.euros", f"require({json.dumps(str(APP / 'prix.js'))}).euros"),
              brut, c=CENTRALE | centrale, par=par, aff=affinage or {}, prix=prix)


MODESTE = CHERS | {"frais_an": [300, 400, 500]}


def test_le_plus_petit_nombre_de_oui_qui_paie_la_gestion(brut):
    x = suffisent(brut, prix=MODESTE)
    r = x["r"]
    assert x["prod"][0] > 0 and r["cas"] == 0 and 1 <= r["nombre"] <= 3 and r["nombre"] == len(r["qui"]) and r["accords"] == 0 and r["manque"] == r["nombre"]
    assert x["verif"][0] > 0 and x["verif"][1] <= 0, "un de moins ne suffit pas"


def test_un_accord_deja_donne_compte_en_premier(brut):
    r = suffisent(brut, prix=MODESTE, affinage={"choix": {"c": {"etat": "accord"}}})["r"]
    assert r["qui"][0]["cle"] == "c" and r["accords"] == 1 and r["manque"] == r["nombre"] - 1


def test_les_accords_suffisent_deja(brut):
    r = suffisent(brut, prix=MODESTE, affinage={"choix": {k: {"etat": "accord"} for k in "abc"}})["r"]
    assert r["manque"] == 0 and r["accords"] == r["nombre"]


def test_meme_tous_les_oui_ne_suffisent_pas(brut):
    x = suffisent(brut, prix=CHERS | {"frais_an": [90_000, 90_000, 90_000]})
    assert x["prod"][0] < 0 and x["r"] is None


def test_sans_prix_de_vente_on_ne_dit_rien(brut):
    assert suffisent(brut, plancher={"prix": None, "origine": "inconnu", "source": "x", "complement": False})["r"] is None


def test_avec_le_complement_garde_quand_c_est_la_seule_voie(brut):
    x = suffisent(brut, prix=PRIX | {"frais_an": [10, 10, 10]}, kw=900, plancher={"prix": [180, 190, 200], "origine": "barème", "source": "AO", "complement": True})
    assert x["prod"][0] <= 0 < x["prod"][1] and x["r"]["cas"] == 1 and x["r"]["nombre"] >= 1


def test_qui_suffirait_a_lui_seul(brut):
    x = js("const e = A.calculer(M, v.c, v.par, {}, {}, v.prix), r = A.suffisent(M, v.c, e), x = e.cas[0], P = require(v.f);"
           "return [r.seuls.map(s => s.cle).sort(), x.gardes.filter(g => P.euros([g], A.partager(M, v.c, [g]).par, x.plancher, x.ecos[0]).prod[1] > 0).map(g => g.cle).sort()];",
           brut, c=CENTRALE, par=PAR, prix=CHERS | {"frais_an": [100, 150, 200]}, f=str(APP / "prix.js"))
    assert x[0] == x[1] and x[0]


# Le prix de vente sous lequel une centrale devient intéressante

def bascule(brut, affinage=None, prix=PRIX, **centrale):
    return js("return A.bascule(M, v.c, v.par, {}, v.aff, v.prix);", brut, c=CENTRALE | centrale, par=PAR, aff=affinage or {}, prix=prix)


@pytest.mark.parametrize("vente", [None, [150, 160, 170]])
def test_le_prix_de_vente_qui_fait_basculer(brut, vente):
    c = {"plancher": {"prix": vente, "origine": "x", "source": "x", "complement": False}}
    seuil = bascule(brut, **c)
    gagne = lambda v: etat(brut, affinage={"prix": {"vente": v}}, **c)["euros"]["prod"][1] > 0
    assert seuil and gagne(seuil) and not gagne(seuil + 1)


def test_pas_de_bascule_si_rien_ne_suffit(brut):
    assert bascule(brut, prix=PRIX | {"frais_an": [90_000] * 3}) is None
    assert bascule(brut, affinage={"choix": {k: {"etat": "refus"} for k in "abc"}}) is None
    garde = {"kw": 900, "plancher": {"prix": [180, 190, 200], "origine": "x", "source": "AO", "complement": True}}
    assert bascule(brut, affinage={"prix": {"complement": 1}}, **garde) is None, "complément gardé : son prix de vente ne compte plus"


def test_la_vue_dit_si_la_taxe_compte(brut):
    vue = lambda base, **c: js("return A.vue(v.c, A.calculer(M, v.c, v.par, {}, {}, v.p)).taxe ?? null;", brut, c=CENTRALE | c, par=PAR, p=base)
    assert vue(PRIX) == "evitee" and vue(PRIX | {"accise_max_kw": 0}) == "due" and vue(PRIX, **GROSSE) is None


def test_les_reglages_du_business_plan():
    r = js("""return { r: A.depuisLignes({ b_tous_turpe_pct: { valeur: 3 }, b_c1_montage: { valeur: 2000 }, b_c1_fin: { valeur: "2032-01-01" }, b_c1_impot: { valeur: null } }).bp, l: A.ligne.bp("c1", "turpe_pct"),
        ok: A.ligneValide("b_tous_marche_2030", { valeur: 1 }), non: A.ligneValide('b_tous_"x', { valeur: 1 }), efface: Object.keys(A.supprimer({ b_N1_montage: { valeur: 1 }, b_tous_montage: { valeur: 1 } }, "N1").efface) };""")
    assert r == {"r": {"tous": {"turpe_pct": 3}, "c1": {"montage": 2000, "fin": "2032-01-01"}}, "l": "b_c1_turpe_pct", "ok": True, "non": False, "efface": ["b_N1_montage"]}


def test_une_taille_de_batterie_a_sa_ligne():
    r = js("""return [A.ligne.taille("17W1", "39940df0667d"), ...["h_17W1_39940df0667d", "h_Pabcd1234_x12345", "h_17W1", "h_17W1_a_b", 'h_17W1_"x', "h__a"].map(i => A.ligneValide(i, { valeur: 0 }))];""")
    assert r == ["h_17W1_39940df0667d", True, True, False, False, False, False]


def test_supprimer_une_centrale_ajoutee_emporte_ses_tailles():
    """Une taille à 0 est un choix : elle part et revient comme les autres."""
    l = {"h_N12345678_a": {"valeur": 250}, "h_N12345678_N12345678": {"valeur": 0}, "h_N12345678_b": {"valeur": None}, "h_c1_a": {"valeur": 100}, "h_c1_N12345678": {"valeur": 100}}
    r = js("return A.supprimer(v.l, 'N12345678');", l=l)
    siennes = ["h_N12345678_a", "h_N12345678_N12345678"]
    assert r == {"efface": {k: {"valeur": None} for k in siennes}, "remet": {k: l[k] for k in siennes}}


# ---------- Un cercle choisi par Florent remplace le cercle habituel ----------
ROND = {"x": 0.1, "y": 0, "m": [100, 0], "de": [0, 0], "voisins": [["a", 300]]}
ICI = {"x": 0, "y": 0}


def test_le_cercle_choisi_decide_qui_est_dedans(brut):
    r, sans = etat(brut, affinage={"cercle": ROND}, **ICI), etat(brut, **ICI)
    assert [v["cle"] for v in r["gardes"]] == ["a"] and r["a_effacer"] and r["cercle"] == ROND
    assert r["depart"] == sans["depart"] and len(sans["gardes"]) == 3 and sans["cercle"] is None


@pytest.mark.parametrize("centrale", [{"x": 0.5, "y": 0}, {"x": 0, "y": 0, "perimetre": 10}], ids=["centrale déplacée", "périmètre élargi"])
def test_le_cercle_choisi_est_oublie_quand_il_n_a_plus_de_sens(brut, centrale):
    r = etat(brut, affinage={"cercle": ROND}, **centrale)
    assert len(r["gardes"]) == 3 and r["cercle"] is None and r["cercle_perdu"] == ("perimetre" not in centrale)


@pytest.mark.parametrize("abime", [{"x": "0"}, {"x": 3}, {"de": [0]}, {"voisins": "a"}, {"voisins": [["<b>", 1]]}, {"voisins": [["a", -1]]}, {"m": [5000, 0]}, {"m": None}], ids=str)
def test_un_cercle_abime_est_ignore(abime):
    assert "cercle" not in js("return A.lireAffinage({ cercle: v.c });", c=ROND | abime)


def test_le_cercle_s_enregistre_par_centrale_ou_par_projet_et_part_avec_une_centrale_supprimee():
    l = {"o_c1_cercle": {"valeur": ROND}, "j_Pabcd1234_nom": {"valeur": "A"}, "j_Pabcd1234_centrale": {"valeur": "c1"}, "o_Pabcd1234_cercle": {"valeur": ROND | {"x": -0.2}}}
    r = js("const d = A.depuisLignes(v.l); return [Object.keys(v.l).every(k => A.ligneValide(k, v.l[k])), A.ligne.cercle('c1'), d.affinages.c1.cercle, d.projets.Pabcd1234.cercle.x, Object.keys(A.supprimer(v.l, 'c1').efface)];", l=l)
    assert r == [True, "o_c1_cercle", ROND, -0.2, ["o_c1_cercle"]]


def test_un_voisin_entre_par_le_cercle_choisi_compte_toutes_les_autres_centrales(brut):
    vue = js("const e = A.calculer(M, v.c, v.par, {}, {}, v.prix); return A.vue({ ...v.c, voisins: v.c.voisins.slice(1) }, e, new Map([['a', 1], ['b', 2], ['c', 1]])).rangs.map(r => [r.cle, r.autres]);", brut, c=CENTRALE, par=PAR, prix=CHERS)
    assert dict(vue) == {"a": 1, "b": 1, "c": 0}


# Une centrale au prix inconnu qu'aucun prix de vente ne rendrait intéressante

SANS_PRIX = {"plancher": PLANCHER | {"prix": None}}


def test_trop_petite_quel_que_soit_le_prix(brut):
    e = etat(brut, prix=PRIX | {"frais_an": [90_000] * 3}, **SANS_PRIX)
    assert e["petite"] and e["verdict"] == "non" and e["euros"]["prod"] is None
    dit = js("return [A.phrase(v.e), K.prochaineAction(v.c, v.e)];", e=e, c=CENTRALE | {"localisation": "placée"})
    assert "quel que soit son prix de vente" in dit[0] and dit[1].startswith("Ne pas appeler")
    e = etat(brut, **SANS_PRIX)
    assert not e["petite"] and e["verdict"] == "creuser" and not etat(brut)["petite"]


def test_trop_petite_se_voit_aussi_dans_la_liste(brut):
    v = js("return A.calculer(M, v.c, v.par, {}, {}, v.prix, false).verdict;", brut, c=CENTRALE | SANS_PRIX, par=PAR, prix=PRIX | {"frais_an": [90_000] * 3})
    assert v == "non"


def test_les_deux_seuils_du_prix_de_vente(brut):
    s = js("return A.seuils(M, v.c, v.par, {}, {}, v.prix);", brut, c=CENTRALE | SANS_PRIX, par=PAR, prix=PRIX)
    verdict = lambda v: etat(brut, affinage={"prix": {"vente": v}}, **SANS_PRIX)["verdict"]
    assert s["bon"] and s["possible"] >= s["bon"] and verdict(s["bon"]) == "interessant" and verdict(s["possible"]) != "non" and verdict(s["possible"] + 1) == "non"


def test_le_gain_au_mieux_avant_les_frais(brut):
    m = js("return A.mieux(M, v.c, v.par, {}, {}, v.prix);", brut, c=CENTRALE | SANS_PRIX, par=PAR, prix=PRIX)
    sans = etat(brut, affinage={"prix": {"vente": js("return A.PRIX_MIN;"), "frais_an": 0}}, **SANS_PRIX)
    assert m == {"frais": PRIX["frais_an"][1], "gain": pytest.approx(sans["euros"]["prod"][2])}


def test_la_taxe_ne_se_dit_que_pour_une_centrale_concernee(brut):
    """1 MW ou plus : elle n'a jamais eu l'avantage, la loi de finances ne lui retire rien."""
    vue = lambda kw: js("const P = require(%s); return A.vue(v.c, A.calculer(M, v.c, v.par, {}, {}, { ...P.avecTaxe(v.p, v.p, true), accise_seuil_kw: v.p.accise_max_kw })).taxe ?? null;" % json.dumps(str(APP / "prix.js")), brut, c=CENTRALE | {"kw": kw}, par=PAR, p=PRIX | {"accise_max_kw": 1000})
    assert [vue(999), vue(1000)] == ["due", None]


def test_un_producteur_non_identifie_reste_a_trouver():
    c = {"nom": "Producteur non identifié", "kw": 100, "localisation": "placée par toi", "commune": "Blyes"}
    dit = lambda **p: js("return K.prochaineAction(v.c, v.e);", c=c | p, e={"verdict": "interessant", "nombre": 2, "euros": {"prod": [1, 2, 3]}})
    assert "Trouver le propriétaire" in dit() and "Trouver le propriétaire" not in dit(nom="Toit")
