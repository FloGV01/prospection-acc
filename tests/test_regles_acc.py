"""Lot 3 : la part dédiée à l'opération, la puissance crête, les contrats de 2006 et 2010 que la loi arrête."""
import json
import re
import subprocess

import numpy as np
import pytest

from prospection import app, config, plancher
from test_implantation import APP, CAL, CONTEXTE, FICHE, SOLEIL, VOISIN

CFG = config.charger()
REGLES = CFG["regles"] | {"puissance_min_kw": 36, "perimetre": CFG["perimetre"]}
X = CONTEXTE | {"voisins": [VOISIN | {"cle": "a", "x": 0.6, "y": 0.2, "kwh_an": 40_000_000}], "baremes": plancher.baremes(plancher.charger(), CFG), "regles": REGLES}
GROSSE = FICHE | {"kw": 8750, "kwc": 10_000, "date_service": "2022-09-12", "kwh_an": 10_000_000, "contrat": "Appel d'offres probable", "voisins": [["a", 100]],
                  "plancher": {"prix": [50, 50, 50], "origine": "lauréat", "source": "Lauréat", "complement": False}}
VIEILLE = FICHE | {"kw": 249, "date_service": "2012-01-05", "kwh_an": 280_000, "contrat": "Contrat antérieur au S21", "voisins": [["a", 100]],
                   "plancher": {"prix": None, "origine": "inconnu", "source": "Tarif inconnu", "complement": False}}
BASE = {**CFG["prix"], "min_voisin": 0, "min_prod": 1000}


@pytest.fixture(scope="module")
def moteur(tmp_path_factory):
    f = tmp_path_factory.mktemp("regles") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": np.ones((12, 3, 96))}, [SOLEIL])))
    return f


def js(corps, moteur=None, **v):
    m = f"const M = R('moteur')(require({json.dumps(str(moteur))}));" if moteur else ""
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), I = R('implantation'), A = R('affinage'), B = R('bp'), F = R('finance'), D = R('decision'), v = JSON.parse(require('fs').readFileSync(0));{m}"
            "const base = { ...v.base, eco: { reglages: v.bp, finance: v.fin, corrections: {}, debut: '2027-06' } }, par = Object.fromEntries((v.x.voisins || []).map(x => [x.cle, x]));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"x": X, "base": BASE, "bp": CFG["bp"]["reglages"], "fin": CFG["finance"]} | v), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def finir(c, **corrections):
    return js("return v.q ? I.appliquer(I.finir(v.c, v.x.regles), v.q, v.x) : I.finir(v.c, v.x.regles);", c=c, q=corrections or None)


# ---------- La part dédiée ----------

def test_une_grosse_centrale_ne_dedie_que_sa_part_sous_5_mw():
    r = finir(GROSSE)
    assert r["dedie_kw"] == 4999 and r["dedie_kwh"] == 4_999_000 and r["kwh_an"] == 10_000_000, "la production entière reste connue"
    assert r["partage_kwh"] is None and r["a_recalculer"] is True and r["derogations"] == {}


def test_la_part_se_compte_en_puissance_crete_pas_au_raccordement():
    r = finir(GROSSE | {"kw": 4250, "kwc": 5140, "kwh_an": 5_140_000})
    assert r["dedie_kw"] == 4999 and r["dedie_kwh"] == 4_999_000


@pytest.mark.parametrize("kwc, dedie", [(4999, None), (5000, 4999)])
def test_strictement_moins_de_5_mw(kwc, dedie):
    assert finir(GROSSE | {"kw": 4000, "kwc": kwc}).get("dedie_kw") == dedie


def test_une_petite_centrale_ne_change_pas():
    assert finir(FICHE) == FICHE


def test_la_part_dediee_se_choisit():
    r = finir(GROSSE, dedie=3000)
    assert r["dedie_kw"] == 3000 and r["dedie_kwh"] == 3_000_000 and r["origines"]["dedie"] == "confirmée par toi"
    assert finir(GROSSE | {"kw": 400, "kwc": 400, "kwh_an": 400_000}, dedie=100)["dedie_kwh"] == 100_000, "possible aussi sous 5 MW"
    assert finir(GROSSE, dedie=5000)["dedie_kw"] == 4999, "5 MW pile est refusé, la valeur abîmée est ignorée"


def test_ce_que_florent_tape():
    r = js("return [I.lireCrete('5 140 kWc', v.x.regles), I.lireCrete('abc', v.x.regles), I.lireDedie('3000', 10000, v.x.regles), I.lireDedie('5000', 10000, v.x.regles), I.lireDedie('4000', 3000, v.x.regles)];")
    assert r[0] == {"kwc": 5140} and "erreur" in r[1] and r[2] == {"dedie": 3000} and "moins de 5 000" in r[3]["erreur"] and "3 000" in r[4]["erreur"]


def test_corriger_le_raccordement_garde_la_crete_donnee_pas_celle_du_laureat():
    """Le lauréat a été reconnu à sa puissance : si elle change, sa crête ne vaut plus."""
    assert finir(GROSSE, kw=4000).get("kwc") is None
    assert finir(GROSSE, kw=8000, kwc=9000)["kwc"] == 9000


def test_le_partage_ne_depasse_pas_la_part_dediee(moteur):
    r = js("const c = I.finir(v.c, v.x.regles), l = [par.a], p = M.partage(c, l), q = M.partage({ ...c, dedie_kwh: undefined, kwh_an: c.dedie_kwh }, l), j = M.journee(c, l).p.flat(2), k = M.journee({ ...c, dedie_kwh: undefined, kwh_an: c.dedie_kwh }, l).p.flat(2);"
           "return [p.total_kwh, q.total_kwh, p.autoconsommation, M.ordre(c, l)[0].ajout_kwh, Math.max(...j) - Math.max(...k), M.repartir([c], { [c.id]: l }, {}).par[c.id].total_kwh, M.prevue(c, l).total_kwh];", moteur, c=GROSSE)
    assert r[0] == pytest.approx(r[1]) and 0 < r[0] <= 4_999_001 and r[2] == pytest.approx(r[0] / 10_000_000), "la part vendue se lit sur toute la production"
    assert r[3] == pytest.approx(r[0]) and r[4] == 0 and r[5] == pytest.approx(r[0]) and r[6] <= 4_999_001


def test_changer_la_part_ne_ressort_pas_l_ancien_calcul(moteur):
    r = js("const f = q => { const c = I.appliquer(I.finir(v.c, v.x.regles), q, v.x); return A.calculer(M, c, par, {}, {}, base).total_kwh; }; return [f({}), f({ dedie: 1000 }), f({})];", moteur, c=GROSSE)
    assert r[1] < r[0] / 4 and r[2] == r[0]


def test_dans_une_boucle_chacun_n_apporte_que_sa_part(moteur):
    autre = GROSSE | {"id": "C2", "nom": "AUTRE", "kw": 1000, "kwc": 1000, "kwh_an": 1_000_000, "x": 0.1}
    f = ("const f = d => { const c = I.appliquer(I.finir(v.c, v.x.regles), d ? { dedie: d } : {}, v.x), o = I.finir(v.o, v.x.regles), b = I.former(c, [o], {}, { ...v.x, communes: v.x.communes.map(k => ({ ...k, jusqua: 2 })) });"
         "if (b.producteurs.length < 2) return b.hors.map(h => h.raison); const e = A.calculer(M, c, par, {}, { boucle: b }, base); return [e.centrale.dedie_kwh, e.centrale.kwh_an, e.total_kwh, ...e.producteurs.map(p => p.total_kwh)]; };")
    r = js(f + "return [f(), f(3000)];", moteur, c=GROSSE | {"localisation": "adresse"}, o=autre | {"localisation": "adresse"})
    assert r[0] == ["La boucle atteindrait 5 MW"]
    dedie, entier, total, un, deux = r[1]
    assert (dedie, entier) == (4_000_000, 11_000_000) and total == pytest.approx(un + deux) and un == pytest.approx(3 * deux, rel=1e-6)


# ---------- La puissance crête inconnue ----------

def test_une_crete_inconnue_se_demande(moteur):
    e, d = js("const c = I.finir(v.c, v.x.regles), e = A.calculer(M, c, par, {}, {}, base), d = D.lire(c, e, { phrase: A.phrase(e) }); return [{ ...e, cas: null, centrale: null }, { ...d, html: D.html(d, 'g-kwc'), oui: D.oui(d) }];", moteur, c=GROSSE | {"kw": 11100, "kwc": None})
    assert e["verdict"] == "creuser" and e["euros"]["prod"] is None, "aucun gain annoncé sans elle"
    assert d["cas"] == "crete" and d["demande"] and "puissance crête" in d["titre"] and "11 100 kW" in d["html"] and 'data-z="g-kwc"' in d["html"]
    assert "crête" in d["oui"][0]


def test_la_phrase_et_le_plan_demandent_la_crete(moteur):
    r = js("const c = I.finir(v.c, v.x.regles), e = A.calculer(M, c, par, {}, {}, base); return [A.phrase(e), F.dossier(M, c, e, {}, '2027-06', A.partager, base.frais_an, v.fin).manque, R('incertitude').peser(M, c, par, {}, {}, base, {}, e).map(x => x.quoi)];", moteur, c=GROSSE | {"kw": 11100, "kwc": None})
    assert "puissance crête" in r[0] and r[1] == ["crete"] and r[2] == ["crete"]


def test_repondre_leve_la_question():
    assert finir(GROSSE | {"kw": 11100, "kwc": None})["crete_inconnue"] is True
    r = finir(GROSSE | {"kw": 11100, "kwc": None}, kwc=12_000)
    assert "crete_inconnue" not in r and r["dedie_kw"] == 4999 and r["dedie_kwh"] == round(10_000_000 * 4999 / 12_000)


def test_une_crete_inconnue_n_entre_pas_dans_une_boucle():
    r = js("const c = I.finir(v.c, v.x.regles), g = I.finir(v.g, v.x.regles); return [I.refuser([c], g, v.x), I.refuser([g], c, v.x)];", c=FICHE | {"localisation": "adresse"}, g=GROSSE | {"id": "C2", "kw": 11100, "kwc": None, "localisation": "adresse"})
    assert r == ["Sa puissance crête manque", "Donne d'abord la puissance crête de la centrale du projet"]


# ---------- Les contrats de 2006 et 2010 ----------

@pytest.mark.parametrize("kw, fin", [(99, "2027-11-01"), (100, "2027-07-01"), (499, "2027-07-01"), (500, "2027-02-01")])
def test_la_date_d_arret_suit_la_taille(kw, fin):
    assert finir(VIEILLE | {"kw": kw})["vieux"] == fin


def test_seules_les_centrales_assez_anciennes_sont_concernees():
    assert "vieux" not in finir(VIEILLE | {"date_service": "2013-11-21"}) and "vieux" not in finir(VIEILLE | {"date_service": None})
    assert "vieux" not in finir(VIEILLE, contrat="libre") and finir(VIEILLE, contrat="achat")["vieux"] == "2027-07-01"


def test_la_question_vient_avant_le_prix(moteur):
    d = js("const c = I.finir(v.c, v.x.regles), e = A.calculer(M, c, par, {}, {}, base), d = D.lire(c, e, { seuils: { bon: 40, possible: 60 }, debut: '2027-06' }); return { ...d, html: D.html(d, 'x'), oui: D.oui(d) };", moteur, c=VIEILLE | {"kwh_an": 2_800_000})
    assert d["cas"] == "vieux" and "2006 ou 2010" in d["titre"] and "01/07/2027" in d["html"] and "article 165" in d["html"]
    assert re.search(r'data-fiche="ancien" data-v="1"[^>]*>Oui<', d["html"]) and re.search(r'data-fiche="ancien" data-v="0"[^>]*>Non<', d["html"])


def test_non_le_contrat_continue():
    r = finir(VIEILLE, ancien=0)
    assert "vieux" not in r and "fin_loi" not in r and r["contrat"] == "Contrat antérieur au S21" and r["plancher"]["prix"] is None


def test_oui_il_s_arrete_et_l_operation_commence_apres(moteur):
    c = finir(VIEILLE, ancien=1)
    assert c["fin_loi"] == "2027-07-01" and "01/07/2027" in c["contrat"] and "vieux" not in c and c["plancher"]["prix"] is None
    e, d, tard = js("const e = A.calculer(M, v.c, par, {}, {}, base), f = (s, deb) => F.dossier(M, v.c, e, s, deb, A.partager, base.frais_an, v.fin).dossier; return [{ plancher: e.plancher, prod: e.euros.prod, marche: e.cas[0].ecos[0].marche }, f({}, '2027-06'), f({}, '2028-01')];", moteur, c=c)
    assert e["prod"] and e["plancher"] == [e["marche"]] * 3 and 30 < e["marche"] < 80, "le prix du marché, pas un prix deviné"
    assert (d["debut"], d["fin"], d["vente"]) == ("2027-07", "2027-07-01", 0) and tard["debut"] == "2028-01"


def test_la_question_est_l_action_mais_pas_avant_de_savoir_a_qui_la_poser():
    f = "return v.l.map(([c, x]) => R('calculs').prochaineAction({ place: true, x: 0, y: 0, localisation: 'adresse', alertes: [], ...c }, { verdict: 'creuser', nombre: 2, euros: { prod: null }, ...x }));"
    r = js(f, l=[[{"nom": "A", "crete_inconnue": True}, {}], [{"nom": "A", "vieux": "2027-07-01"}, {}], [{"crete_inconnue": True}, {}], [{"vieux": "2027-07-01"}, {}]])
    assert "puissance crête" in r[0] and "2006 ou de 2010" in r[1]
    assert "Demander au producteur" not in r[2] + r[3], "personne à appeler encore : on cherche d'abord à qui elle est"


def test_la_date_de_demarrage_affichee_est_la_vraie():
    r = js("const P = R('plan'), f = (su, demarrage) => P.dates({ su, demarrage }); return [f({}, '2027-07'), f({ debut: '2027-03-01' }, '2027-07'), f({ debut: '2027-09-01' }, '2027-09')];")
    assert "Démarrage supposé : juillet 2027" in r[0]
    assert "commence en juillet 2027" in r[1] and "supposé" not in r[1], "une date trop tôt est repoussée, et l'écran le dit"
    assert "juillet" not in r[2] and "commence" not in r[2]


def test_l_ancien_prix_ne_compte_plus_une_fois_le_contrat_arrete(moteur):
    r = js("const f = prix => A.calculer(M, v.c, par, {}, { prix }, base).euros.prod; return [f({}), f({ vente: 400 })];", moteur, c=finir(VIEILLE, ancien=1))
    assert r[0] == r[1]


def test_un_bon_prix_d_avant_ne_ferme_pas_la_porte(moteur):
    """« Son contrat paie déjà mieux » serait faux si la loi l'arrête dans quelques mois : la question passe d'abord."""
    r = js("const c = I.finir(v.c, v.x.regles), e = A.calculer(M, c, par, {}, { prix: { vente: 400 } }, base), non = A.calculer(M, I.appliquer(c, { ancien: 0 }, v.x), par, {}, { prix: { vente: 400 } }, base); return [e.verdict, D.lire(c, e, { debut: '2027-06' }).cas, non.verdict];", moteur, c=VIEILLE | {"kwh_an": 2_800_000})
    assert r == ["creuser", "vieux", "non"]


def test_dans_une_boucle_on_attend_la_fin_du_dernier_contrat():
    d = js("return [B.debuter({ producteurs: [{ fin_loi: '2027-07-01' }, { fin_loi: '2027-11-01' }, {}] }, null, '2027-06'), B.debuter({}, '2028-03-01', '2027-06'), B.debuter({ fin_loi: '2027-11-01' }, '2027-08-01', '2027-06')];")
    assert d == ["2027-11", "2028-03", "2027-11"]


# ---------- Les données ----------

def test_les_lignes_de_la_base():
    l = {f"g_C1_{k}": {"valeur": x} for k, x in (("kwc", 5140), ("dedie", 3000), ("ancien", 1))}
    assert js("return [Object.entries(v.l).map(([i, d]) => A.ligneValide(i, d)), A.depuisLignes(v.l).implantations];", l=l) == [[True] * 3, {"C1": {"kwc": 5140, "dedie": 3000, "ancien": 1}}]


def test_la_crete_des_laureats_part_dans_la_page():
    t = plancher.charger()
    assert plancher.crete("17W000001434661G", t) == 5140 and plancher.crete("17W000001480165I", t) == 10_000 and plancher.crete("inconnu", t) is None


def test_les_regles_portent_leur_source():
    texte = (config.RACINE / "config.toml").read_text()
    assert "2026-1330" in texte and "article 165" in texte and re.search(r"[Pp]art dédiée.*31/12/2026", texte)


# ---------- Relecture du 31/12/2026 ----------

BOUCLE = "const deux = (a, b, r = {}, prix = {}) => { const q = I.former(a, [b], r, { ...v.x, communes: v.x.communes.map(k => ({ ...k, jusqua: 2 })) }); return A.calculer(M, a, par, {}, { boucle: q, prix }, base); };"
VOISINE = VIEILLE | {"id": "C2", "nom": "AUTRE", "x": 0.1, "date_service": "2022-05-01", "localisation": "adresse", "plancher": {"prix": [60, 60, 60], "origine": "barème", "source": "S21", "complement": False}}


def test_le_bp_strict_ne_renonce_qu_au_marche_apres_l_arret(moteur):
    """Le BP comptait 0 €/MWh pour toujours : le gain du producteur sortait beaucoup trop haut."""
    r = js("const e = A.calculer(M, v.c, par, {}, {}, base), g = { ...e.rangs[0], etat: 'accord', facture: { date: '2026-10-01' }, courbe: { fin: '2026-10-01' }, signe: { fin: '2035-01-01', minimum: 0 } }, x = { ...e, rangs: [g], prix_donnes: { frais_an: 3000 } };"
           "const d = B.dossier(M, { ...v.c, courbe: { fin: '2026-10-01' } }, { ...x, centrale: { ...v.c, courbe: { fin: '2026-10-01' } } }, { [v.c.id]: { ecrit: '2026-11-01' } }, '2027-06', A.partager), h = B.lire(v.bp, {}, v.c.id), an = B.etudier(d.dossier, h, v.bp).annees[0];"
           "return { manque: d.manque, fin: d.dossier.fin, debut: d.dossier.debut, perdu: an.perdu / an.partage_kwh * 1000, dits: B.verifier(d.dossier, '2026-12-31').map(a => a.texte) };", moteur, c=finir(VIEILLE, ancien=1))
    assert r["manque"] == [] and (r["debut"], r["fin"]) == ("2027-07", "2027-07-01")
    assert 30 < r["perdu"] < 90, "commission comprise, le marché et pas zéro"
    assert not [t for t in r["dits"] if "0 €/MWh" in t or "finit avant" in t]


def test_dans_une_boucle_la_question_designe_la_bonne_centrale(moteur):
    f = BOUCLE + "const f = (a, b, r, p) => { const e = deux(I.finir(a, v.x.regles), I.finir(b, v.x.regles), r, p), d = D.lire(e.centrale, e, { phrase: A.phrase(e), debut: '2027-06' }); return { verdict: e.verdict, cas: d.cas, titre: d.titre, html: D.html(d, 'x'), phrase: A.phrase(e), quoi: R('incertitude').peser(M, I.finir(a, v.x.regles), par, {}, {}, base, {}, e)[0]?.quoi, action: R('calculs').prochaineAction(e.centrale, e) }; };"
    vieille = VIEILLE | {"localisation": "adresse", "kwh_an": 2_800_000}
    r = js(f + "return [f(v.a, v.b), f(v.b, v.a), f(v.a, v.b, {}, { vente: 400 }), f(v.b, v.a, { [v.a.id]: { vente: 400 } })];", moteur, a=vieille, b=VOISINE)
    for x in r:
        assert (x["verdict"], x["cas"], x["quoi"]) == ("creuser", "vieux", "ancien"), x
        assert vieille["id"] in x["html"] and "2006 ou" in x["titre"] and "2006 ou" in x["phrase"] and "2006 ou" in x["action"] and "Pas intéressant" not in x["phrase"]


def test_une_reponse_contredite_ne_vaut_plus():
    assert "fin_loi" not in finir(VIEILLE, ancien=1, date_service="2022-05-01")
    for q in ({"date_service": "2022-05-01"}, {"contrat": "libre"}, {"contrat": "complement"}):
        r = finir(VIEILLE, ancien=1, **q)
        assert "ancien" not in r and "ancien" not in r["origines"], q
    assert finir(VIEILLE, ancien=0)["ancien"] == 0


def test_une_production_estimee_suit_la_crete():
    c = GROSSE | {"kw": 8000, "kwc": None, "kwh_an": 10_000_000, "origine_production": "modèle"}
    assert finir(c, kwc=12_000)["kwh_an"] == 15_000_000 and finir(c, kwc=12_000)["dedie_kwh"] == round(15_000_000 * 4999 / 12_000)
    assert finir(c | {"origine_production": "registre"}, kwc=12_000)["kwh_an"] == 10_000_000, "mesurée : elle ne bouge pas"


def test_ce_que_claude_lit(moteur):
    f = "const f = (c, prix = {}) => { const e = A.calculer(M, c, par, {}, { prix }, base); return R('analyse').faits(A.vue(c, e)); };"
    crete, oui, oui_prix = js(f + "return [f(I.finir(v.g, v.x.regles)), f(v.o), f(v.o, { vente: 400 })];", moteur, g=GROSSE | {"kw": 11100, "kwc": None}, o=finir(VIEILLE, ancien=1))
    assert "prix de vente actuel du producteur n'est pas public" not in crete and "puissance crête" in crete
    assert "Contrat supposé" not in oui and "20 ans après" not in oui and "01/07/2027, fixée par la loi" in oui
    assert "confirmé pour cette centrale" not in oui_prix and "le marché, une fois son contrat arrêté" in oui_prix


def test_le_reste_d_un_contrat_arrete_n_est_pas_au_contrat(moteur):
    f = "const e = A.calculer(M, v.c, par, {}, {}, base); return R('analyse').faits(A.vue(v.c, e));"
    t = js(f, moteur, c=finir(GROSSE | {"date_service": "2011-05-01", "plancher": VIEILLE["plancher"], "contrat": VIEILLE["contrat"]}, ancien=1))
    assert "Part dédiée" in t and "garde son contrat" not in t and "Le reste se vend au marché" in t


def test_la_part_dediee_d_une_boucle_ne_melange_pas_deux_perimetres(moteur):
    t = js(BOUCLE + "const a = I.appliquer(I.finir(v.a, v.x.regles), { dedie: 2000 }, v.x), e = deux(a, I.finir(v.b, v.x.regles)); return R('analyse').faits(A.vue(a, e));", moteur, a=GROSSE | {"localisation": "adresse"}, b=VOISINE)
    ligne = next(l for l in t.split("\n") if "Part dédiée" in l)
    assert "2 000 kWc sur" not in ligne and "MWh" in ligne
