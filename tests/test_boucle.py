"""Une boucle à plusieurs producteurs : une seule centrale pour les voisins, chacun ses comptes pour les producteurs."""
import json
import math
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CFG = config.charger()
PRIX, SEUILS, REGLES = CFG["prix"], CFG["optimum"], CFG["perimetre"]
CAL = Calendrier(2025)
JOUR = (CAL.quart >= 28) & (CAL.quart < 72)
SUD = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * JOUR
EST = np.roll(SUD, -10) * (CAL.quart >= 18)
FORMES = {k: np.ones((12, 3, 96)) for k in ("PLAT", "NAF10")}
MODULES = {"K": "calculs", "A": "affinage", "O": "optimum", "J": "projets", "B": "boucle", "I": "implantation", "P": "prix"}


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("boucle") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [SUD, EST])))
    return f


# lancer(aff) : le calcul de la boucle v.c + v.autres. Sans v.autres, la centrale seule.
LANCER = ("const boucle = v.autres.length ? { producteurs: [v.c, ...v.autres], reglages: v.reglages, voisins: v.voisins, centre: { x: 0, y: 0 }, rayon: 1 } : undefined;"
          "const aff = { ...v.aff, boucle }, lancer = (a = aff, detail = true, engages = {}) => A.calculer(M, v.c, v.par, {}, a, v.prix, detail, engages);")


def js(brut, corps, **v):
    code = ("".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in MODULES.items()) + f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));" f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def centrale(id_, nom, kwh=300_000, vente=70, kw=None, production=0, complement=False, **plus):
    return {"id": id_, "nom": nom, "commune": "Blyes", "kw": kw or kwh / 1200, "contrat": "S21 probable", "production": production, "kwh_an": kwh, "x": 0, "y": 0,
            "plancher": {"prix": vente and [vente - 5, vente, vente + 5], "origine": "barème", "source": "S21", "complement": complement}, "voisins": [["a", 300], ["b", 500], ["c", 900]], "alertes": [], "derogations": {}} | plus


def voisin(cle, kwh, paye, **plus):
    return {"cle": cle, "nom": cle.upper(), "mention_nom": "confirmée", "adresse": "RUE X", "naf2": "10", "secteur": "INDUSTRIE", "kwh_an": kwh, "forme": "PLAT", "confiance": "D", "candidats": [], "lieux": [], "paye": paye} | plus


VOISINS = [voisin("a", 900_000, 140), voisin("b", 400_000, 125), voisin("c", 250_000, 130)]
UN, DEUX = centrale("c1", "Toit"), centrale("c2", "Hangar", 150_000, 95, production=1)


def lancer(brut, autres=(DEUX,), corps="return lancer();", c=UN, prix=PRIX, aff=None, reglages=None, **v):
    return js(brut, LANCER + corps, c=c, autres=list(autres), par={x["cle"]: x for x in VOISINS}, voisins=[["a", 300], ["b", 500], ["c", 900]], prix=prix, aff=aff or {}, reglages=reglages or {}, seuils=SEUILS, **v)


# ---------- Le calcul ----------

def test_une_centrale_seule_ne_change_pas(brut):
    e = lancer(brut, ())
    assert e["centrale"]["kw"] == UN["kw"] and e.get("producteurs") is None and e["total_kwh"] > 0


def test_la_somme_des_producteurs_fait_le_total(brut):
    e = lancer(brut)
    assert [p["nom"] for p in e["producteurs"]] == ["Toit", "Hangar"]
    assert sum(p["total_kwh"] for p in e["producteurs"]) == pytest.approx(e["total_kwh"])
    for i in range(3):
        assert sum(p["euros"][i] for p in e["producteurs"]) == pytest.approx(e["euros"]["prod"][i])
    assert sum(p["part"] for p in e["producteurs"]) == pytest.approx(1) and e["centrale"]["kwh_an"] == 450_000


def test_chaque_producteur_garde_son_prix_de_vente(brut):
    """Recalculé à la main : son énergie, au prix de chaque voisin, moins ce qu'il touche déjà, moins sa part des frais."""
    e = lancer(brut, aff={"prix": {"vente": 60}}, reglages={"c2": {"vente": 100}},
               corps="const e = lancer(); return { e, r: M.partageBoucle(e.centrale.producteurs, e.gardes) };")
    e, r = e["e"], e["r"]
    for p, vente in zip(e["producteurs"], (60, 100)):
        assert p["plancher"] == [vente] * 3
        attendu = sum(r["producteurs"][p["id"]]["par"][x["cle"]] / 1000 * (x["prix"] - vente) for x in e["gardes"]) - e["frais"][1] * p["part"]
        assert p["euros"][1] == pytest.approx(attendu)
    assert 60 < e["plancher"][1] < 100


def test_un_producteur_perdant_se_voit(brut):
    """La boucle gagne en tout, mais Hangar vend déjà plus cher que le prix des voisins : jamais « intéressant »."""
    e = lancer(brut, aff={"prix": {"vente": 40}}, reglages={"c2": {"vente": 125}}, corps="const e = lancer(); return { ...e, phrase: A.phrase(e) };")
    assert e["euros"]["prod"][1] > 0 and e["producteurs"][1]["euros"][1] < 0
    assert e["verdict"] == "creuser" and e["phrase"].startswith("À creuser : Hangar y perdrait")


def test_un_prix_de_vente_inconnu_se_demande(brut):
    e = lancer(brut, [centrale("c2", "Hangar", 150_000, None)], corps="const e = lancer(); return { ...e, phrase: A.phrase(e) };")
    assert e["euros"]["prod"] is None and e["verdict"] == "creuser" and "Hangar" in e["phrase"]


def test_deux_centrales_du_meme_proprietaire_se_reunissent(brut):
    e = lancer(brut, [DEUX, centrale("c3", "Silo", 100_000)], reglages={"c3": {"proprietaire": "c1"}})
    assert [(p["id"], p["ids"]) for p in e["proprietaires"]] == [("c1", ["c1", "c3"]), ("c2", ["c2"])]
    assert e["proprietaires"][0]["nom"] == "Toit et 1 autre"
    assert e["proprietaires"][0]["euros"][1] == pytest.approx(e["producteurs"][0]["euros"][1] + e["producteurs"][2]["euros"][1])


def test_le_meme_nom_fait_le_meme_proprietaire_sauf_avis_contraire(brut):
    ps = [{"id": "c1", "nom": "Ferme"}, {"id": "c2", "nom": " ferme"}, {"id": "c3", "nom": None}, {"id": "c4", "nom": None}]
    r = js(brut, "return [B.proprietaires(v.ps), B.proprietaires(v.ps, { c2: { proprietaire: 'c2' }, c4: { proprietaire: 'c3' } }), B.proprietaires(v.ps, { c2: { proprietaire: 'parti' } })];", ps=ps)
    assert r[0] == {"c1": "c1", "c2": "c1", "c3": "c3", "c4": "c4"} and r[1] == {"c1": "c1", "c2": "c2", "c3": "c3", "c4": "c3"}
    assert r[2]["c2"] == "c1"      # celle qu'il désignait n'est plus là : on revient au nom


def test_le_meme_proprietaire_se_designe_dans_les_deux_sens(brut):
    """« Même que » une centrale rangée après, ou de proche en proche."""
    ps = [{"id": f"c{i}", "nom": f"N{i}"} for i in range(1, 5)]
    r = js(brut, "return [B.proprietaires(v.ps, { c2: { proprietaire: 'c3' } }), B.proprietaires(v.ps, { c2: { proprietaire: 'c4' }, c4: { proprietaire: 'c3' } }), B.proprietaires(v.ps, { c3: { proprietaire: 'c2' }, c2: { proprietaire: 'c3' } })];", ps=ps)
    assert r[0] == {"c1": "c1", "c2": "c2", "c3": "c2", "c4": "c4"} and r[1] == {"c1": "c1", "c2": "c2", "c3": "c2", "c4": "c2"} and r[2]["c3"] == "c2"


def test_la_taxe_n_est_evitee_que_pour_les_petites_centrales(brut):
    """Une centrale de 1,2 MW et une petite : seule l'énergie de la petite évite la taxe."""
    grosse = centrale("c2", "Grosse", 1_200_000, kw=1200)
    evite = lancer(brut, prix=PRIX | {"accise_max_kw": 1000})
    partie = lancer(brut, [grosse], prix=PRIX | {"accise_max_kw": 1000})
    assert (evite["taxe"], partie["taxe"]) == ("evitee", "partie")
    a, b = evite["gardes"][0], partie["gardes"][0]
    part = partie["centrale"]["producteurs"][0]["poids"] / sum(p["poids"] for p in partie["centrale"]["producteurs"])
    assert b["accise"] == pytest.approx(a["accise"] * part) and 0 < part < .5


def test_le_complement_se_compte_producteur_par_producteur(brut):
    grosse = centrale("c2", "Grosse", 900_000, 100, kw=800, complement=True)
    doute, garde, perdu = (lancer(brut, [grosse], reglages=r) for r in ({}, {"c2": {"complement": 1}}, {"c2": {"complement": 0}}))
    assert [x["quoi"] for x in doute["cas"]] == ["perdu", "garde"] and [x["quoi"] for x in garde["cas"]] == ["garde"] and [x["quoi"] for x in perdu["cas"]] == ["perdu"]
    assert garde["producteurs"][1]["plancher"] == PRIX["marche"] and garde["producteurs"][0]["plancher"] == UN["plancher"]["prix"]


def test_un_accord_avec_un_producteur_de_la_boucle_ne_l_exclut_pas(brut):
    e = lancer(brut, corps="return ['c2', 'c9'].map(id => { const e = lancer(aff, true, { a: [id] }); return [e.gardes.some(v => v.cle === 'a'), e.gardes.find(v => v.cle === 'a')?.dans_boucle ?? null]; });")
    assert e == [[True, ["c2"]], [False, None]]


def test_retirer_le_producteur_rend_l_etat_d_avant(brut):
    a, b = lancer(brut, ()), lancer(brut, corps="lancer(); return lancer({ ...v.aff });")
    assert a == b


def test_combien_de_oui_suffisent_dans_une_boucle(brut):
    r = lancer(brut, corps="const e = lancer(), s = A.suffisent(M, v.c, e); return { s, tous: e.euros.prod[1] };")
    assert r["s"] and 0 < r["s"]["prod"] <= r["tous"] + 1e-6


# ---------- L'optimum ----------

OPT = "const e = lancer(aff, false), r = O.chercher(M, v.c, e, v.prix, { ...v.seuils, ...v.s });"


def test_l_optimum_donne_son_minimum_a_chaque_proprietaire(brut):
    r = lancer(brut, corps=OPT + "const pris = lancer({ ...aff, optimum: O.choix(r) }, false); return { r, pris: pris.proprietaires, tient: O.tenir(pris, { ...v.seuils, ...v.s }) };",
               aff={"prix": {"vente": 60}}, reglages={"c2": {"vente": 85}}, s={"min_prod": 1500})
    assert r["r"]["etat"] == "trouve" and r["tient"] is None
    assert all(p["euros"][1] >= 1500 - 2 for p in r["pris"])
    assert r["r"]["gain_prod"] == pytest.approx(sum(p["euros"][1] for p in r["pris"]), abs=1)
    assert [p["nom"] for p in r["r"]["proprietaires"]] == ["Toit", "Hangar"]


def test_l_optimum_nomme_celui_qui_n_aura_jamais_son_minimum(brut):
    r = lancer(brut, corps=OPT + "return r;", aff={"prix": {"vente": 60}}, reglages={"c2": {"vente": 160}}, s={"min_prod": 1500})
    assert (r["etat"], r["raison"], r["qui"]) == ("rien", "producteur", "Hangar") and r["manque"] > 0


# ---------- Le projet ----------

P = "Pabcd1234"


def test_un_producteur_ajoute_se_range_se_retire_et_se_copie(brut):
    r = js(brut, f"const poser = (l, x) => {{ for (const [k, d] of Object.entries(x)) if (A.ligneValide(k, d)) l[k] = d; return l; }}, l = poser({{}}, J.creer('{P}', {{ nom: 'Boucle', centrale: 'c1' }}, {{}}, {{}}, null)), avant = JSON.stringify(A.depuisLignes(l));"
           f"poser(l, J.producteur('{P}', 'c2', {{ vente: 80 }})); const avec = A.depuisLignes(l), copie = A.depuisLignes(poser({{}}, J.dupliquer('Pzzzz9999', avec.projets['{P}'], 'Copie'))).projets['Pzzzz9999'].producteurs, s = J.supprimer(l, '{P}').efface;"
           f"poser(l, J.producteur('{P}', 'c2', null)); return [avec.projets['{P}'].producteurs, copie, Object.keys(s).includes('e_{P}_c2'), JSON.stringify(A.depuisLignes(l)) === avant, avec.affinages];")
    assert r == [{"c2": {"vente": 80}}, {"c2": {"vente": 80}}, True, True, {}]


def test_une_ligne_abimee_ne_casse_pas_le_projet(brut):
    r = js(brut, "return B.lire({ c2: { vente: -3, complement: 'oui', proprietaire: '<b>' }, c3: 5, 'c 4': {}, c5: { vente: 80, complement: 1, proprietaire: 'c1' } });")
    assert r == {"c2": {}, "c5": {"vente": 80, "complement": 1, "proprietaire": "c1"}}


def test_une_centrale_deja_dans_une_boucle_prete_se_signale(brut):
    projets = {"P1": {"nom": "Prête", "etape": "pret", "centrale": "c1", "producteurs": {"c2": {}}}, "P2": {"nom": "Idée", "etape": "idee", "centrale": "c2"}, "P3": {"nom": "Rangée", "etape": "pret", "archive": True, "centrale": "c2"}}
    assert js(brut, "return [B.engagee('c2', v.p, 'P9'), B.engagee('c2', v.p, 'P1'), B.engagee('c1', v.p, 'P9')];", p=projets) == [["Prête"], [], ["Prête"]]


# ---------- Le cercle ----------

ORIGINE = [5.2, 45.9]


def former(brut, autres, voisins=(), c=None, accords=()):
    ici = {"id": "c1", "nom": "Toit", "kw": 400, "x": 0, "y": 0, "commune": "A", "localisation": "adresse"} | (c or {})
    return js(brut, "return I.former(v.c, v.autres, {}, { origine: v.o, voisins: v.v, communes: v.k, regles: { perimetre: v.r } }, new Set(v.a));", c=ici, autres=[{"nom": x["id"], "kw": 100, "y": 0, "commune": "A", "localisation": "adresse"} | x for x in autres],
              v=[{"kwh_an": 100, "y": 0, "jusqua": 20} | x for x in voisins], a=list(accords), o=ORIGINE, k=[{"nom": "A", "jusqua": 20}, {"nom": "B", "jusqua": 2}], r=REGLES)


def test_le_cercle_contient_tous_les_producteurs(brut):
    r = former(brut, [{"id": "c2", "x": 1.6}], [{"cle": "ouest", "x": -.9, "kwh_an": 9000}, {"cle": "milieu", "x": .8}, {"cle": "est", "x": 1.7}])
    assert [p["id"] for p in r["producteurs"]] == ["c1", "c2"] and r["hors"] == []
    assert {k for k, _ in r["voisins"]} == {"milieu", "est"}      # à l'ouest, on perdrait c2
    assert dict(r["voisins"])["est"] == pytest.approx(100, abs=5)      # la distance au producteur le plus proche
    assert .6 <= r["centre"]["x"] <= 1 and r["rayon"] == 1


def test_un_producteur_trop_loin_reste_dehors_avec_la_raison(brut):
    r = former(brut, [{"id": "c2", "x": 2.4}, {"id": "c3", "x": 1}, {"id": "c4", "x": 1, "kw": 4800}])
    assert [p["id"] for p in r["producteurs"]] == ["c1", "c3"]
    assert [(h["id"], h["raison"]) for h in r["hors"]] == [("c2", "Trop loin : 2,4 km"), ("c4", "La boucle atteindrait 5 MW")]


def test_le_cercle_garde_les_accords(brut):
    v = [{"cle": "oui", "x": -.95}, {"cle": "gros", "x": 1.1, "kwh_an": 90_000}]
    autres = [{"id": "c2", "x": .3}]
    assert [k for k, _ in former(brut, autres, v)["voisins"]] == ["gros"]
    assert [k for k, _ in former(brut, autres, v, accords=["oui"])["voisins"]] == ["oui"]


def test_a_dix_kilometres_seules_les_communes_admises(brut):
    r = former(brut, [{"id": "c2", "x": 6}, {"id": "c3", "x": 1, "commune": "B"}], [{"cle": "loin", "x": 7}, {"cle": "ville", "x": 1, "jusqua": 2}], c={"perimetre": 10})
    assert [p["id"] for p in r["producteurs"]] == ["c1", "c2"] and r["hors"][0]["raison"] == "Commune trop urbaine"
    assert [k for k, _ in r["voisins"]] == ["loin"] and r["rayon"] == 5


def test_trois_centrales_en_triangle_tiennent_dans_le_cercle(brut):
    """À 1,7 km l'une de l'autre, le plus petit cercle fait 981 m : le milieu des deux plus éloignées ne suffit pas."""
    for degres in range(0, 120, 6):
        a, b = math.radians(degres), math.radians(degres + 60)
        r = former(brut, [{"id": "c2", "x": 1.69 * math.cos(a), "y": 1.69 * math.sin(a)}, {"id": "c3", "x": 1.69 * math.cos(b), "y": 1.69 * math.sin(b)}])
        assert r["hors"] == [], degres
