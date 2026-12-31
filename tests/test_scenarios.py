"""Le verdict et le business plan sur le même calcul : contrat de n années, frais, prix par saison, trois scénarios. Règles de Florent, 31/12/2026."""
import copy
import json
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CAL = Calendrier(2025)
CFG = config.charger()
PRIX = CFG["prix"] | {"min_voisin": CFG["optimum"]["min_voisin"], "min_prod": CFG["optimum"]["min_prod"]}
HEURES = {k: np.ones((12, 3, 96)) for k in ("NAF10", "NAF55")}
HEURES["NAF55"][[10, 11, 0, 1, 2]] *= 4        # lui consomme surtout l'hiver
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("scenarios") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, HEURES, [SOLEIL])))
    return f


def js(corps, brut, **valeurs):
    code = ("".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in [("A", "affinage.js"), ("F", "finance.js"), ("B", "bp.js"), ("P", "prix.js")])
            + f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0)), prix = { ...P.depart(v.prix), eco: { reglages: v.bp, finance: v.fin, corrections: v.su, debut: '2027-06' } };"
            "const calculer = (c = v.c, aff = v.aff) => A.calculer(M, c, v.par, v.faits, { ...aff, bp: v.su }, prix);"
            "const plan = (e, c = v.c) => { const d = F.dossier(M, c, e, v.su, '2027-06', A.partager, prix.frais_an, v.fin, A.repartir); return d; };"
            "const total = (r, n) => r.avec.annees.slice(0, n).reduce((s, a, t) => s + a.ebe - r.sans.annees[t].ebe, 0);"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"prix": PRIX, "bp": CFG["bp"]["reglages"], "fin": CFG["finance"], "par": PAR, "faits": {}, "aff": {}, "su": {}, "c": CENTRALE} | valeurs), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh, forme="NAF10", **champs):
    return {"cle": cle, "nom": "V " + cle, "mention_nom": "confirmée", "adresse": "", "naf2": "10", "secteur": "INDUSTRIE", "kwh_an": kwh, "forme": forme, "confiance": "D", "candidats": [], "lieux": []} | champs


PAR = {v["cle"]: v for v in [voisin("a", 2_000_000), voisin("b", 1_500_000, "NAF55"), voisin("c", 900_000), voisin("d", 4_000)]}
CENTRALE = {"id": "c1", "nom": "Champ", "commune": "Blyes", "kw": 2000, "date_service": "2020-06-01", "contrat": "CR probable", "production": 0, "kwh_an": 2_400_000,
            "plancher": {"prix": [60, 62, 64], "origine": "lauréat", "source": "CRE, sol", "complement": True}, "voisins": [["a", 300], ["b", 500], ["c", 900], ["d", 100]]}
GARDE = {"prix": {"complement": 1}}


def test_les_reglages_de_florent():
    regles = {r["cle"]: r for r in CFG["bp"]["reglages"] + CFG["finance"]["reglages"]}
    assert CFG["prix"]["frais_an"] == [3000, 3000, 3000]
    assert [regles["commission"][k] for k in ("bas", "central", "haut", "unite")] == [15, 15, 15, "€/MWh partagé"]
    assert regles["duree_ferme"]["central"] == 3 and regles["duree_ferme"]["choix"] == [1, 3, 5, 10]
    assert regles["part"]["central"] == 50 and regles["part"]["bas"] == regles["part"]["haut"] == 50
    assert not {"pmo_fixe", "montage", "departs", "cotisation"} & set(regles)


# Le prix payé, pesé par ce que chacun reçoit vraiment

def test_le_partage_dit_a_quelles_heures_chacun_recoit(brut):
    r = js("const l = [v.par.a, v.par.b], x = M.partage(v.c, l, [11, 12, 1, 2, 3]), m = M.mois(v.c, l, v.par.b).solaire, h = x.heures.NAF55.map ? x.heures.NAF55 : []; const s = (a, b) => Array.from(h).slice(a, b).reduce((p, q) => p + q, 0) * v.par.b.kwh_an; return { hiver: s(0, 96), ete: s(96, 192), par: x.par.b, vrai: [11, 12, 1, 2, 3].reduce((p, k) => p + m[k - 1], 0) };", brut)
    assert r["hiver"] == pytest.approx(r["vrai"]) and r["hiver"] + r["ete"] == pytest.approx(r["par"])


def test_le_prix_paye_change_quand_on_partage(brut):
    """Défaut 1.9 : seul, un voisin reçoit tout le soleil d'hiver qu'il veut ; à plusieurs, moins."""
    r = js("const seul = calculer({ ...v.c, voisins: [['b', 1]] }, v.aff).gardes[0], e = calculer(), b = e.gardes.find(x => x.cle === 'b'), tous = e.gardes.map(x => v.par[x.cle]), m = M.mois(v.c, tous, v.par.b).solaire, t = m.reduce((p, q) => p + q, 0); return { seul: seul.hiver, b: b.hiver, w: v.prix.hiver.reduce((p, k) => p + m[k - 1], 0) / t, haut: b.haut[1], saisons: b.paye_saisons };", brut, aff=GARDE)
    assert r["b"] == pytest.approx(r["w"]) and abs(r["b"] - r["seul"]) > .001
    assert r["haut"] == pytest.approx(r["w"] * r["saisons"][0] + (1 - r["w"]) * r["saisons"][1])


# Un prix d'hiver et un prix d'été

def test_la_meme_remise_aux_deux_saisons(brut):
    for v in js("return calculer().rangs.map(x => [x.prix, x.hiver, x.saisons, x.paye_saisons, x.haut[1]]);", brut, aff=GARDE):
        prix, w, (h, e), (ph, pe), haut = v
        assert w * h + (1 - w) * e == pytest.approx(prix) and h / ph == pytest.approx(e / pe) == pytest.approx(prix / haut) and h > e


def test_une_facture_a_quatre_prix_l_emporte(brut):
    f = {"prix": {"hph": 200, "hch": 150, "hpe": 90, "hce": 70}, "creuses": [[22, 6]]}
    x = js("return calculer().rangs.find(x => x.cle === 'a').paye_saisons;", brut, aff=GARDE, faits={"a": {"facture": f}})
    assert 149.9 <= x[0] <= 200.1 and 69.9 <= x[1] <= 90.1


def test_un_prix_tape_garde_l_ecart_entre_saisons(brut):
    x = js("return calculer().rangs.find(x => x.cle === 'a');", brut, aff=GARDE, faits={"a": {"paye": 110}})
    assert x["haut"][1] == pytest.approx(110) and x["hiver"] * x["paye_saisons"][0] + (1 - x["hiver"]) * x["paye_saisons"][1] == pytest.approx(110) and x["paye_saisons"][0] > x["paye_saisons"][1]


# Qui y gagne : 10 % et 300 € par an

def test_chaque_voisin_garde_ses_dix_pour_cent_et_ses_300_euros(brut):
    e = js("return calculer();", brut, aff=GARDE)
    assert {v["cle"] for v in e["rangs"]} == {"a", "b", "c"} and [v["cle"] for v in e["hors"]] == ["d"]
    for v in e["rangs"]:
        for p in (v["prix"], v["prix_haut"]):
            assert p <= v["haut"][1] * .9 + 1e-9 and v["recu_kwh"] / 1000 * (v["haut"][1] - p) - v["gestion"] >= 300 - 1e-6


# Trois scénarios

def test_la_moitie_des_voisins_puis_tous_au_prix_haut(brut):
    e = js("return calculer();", brut, aff=GARDE)
    n, o = e["scenarios"]
    assert n["kwh"] == pytest.approx(e["total_kwh"] / 2) and o["kwh"] == pytest.approx(e["total_kwh"])
    assert e["euros"]["prod"] == pytest.approx([n["gain"], n["gain"], o["gain"]]) and o["gain"] > n["gain"]
    assert o["prix"][0] > n["prix"][0] and o["prix"][1] > n["prix"][1]


def test_d_accord_il_compte_en_entier_au_prix_convenu(brut):
    aff = GARDE | {"choix": {k: {"etat": "accord"} for k in "abc"} | {"d": {"etat": "refus"}}, "convenus": {"a": {"hiver": 100, "ete": 60}}}
    e = js("return calculer();", brut, aff=aff)
    a = next(v for v in e["rangs"] if v["cle"] == "a")
    assert a["saisons"] == [100, 60] == a["saisons_haut"] and a["prix"] == pytest.approx(a["hiver"] * 100 + (1 - a["hiver"]) * 60) == pytest.approx(a["prix_haut"])
    assert e["scenarios"][0]["gain"] == pytest.approx(e["scenarios"][1]["gain"]) and e["scenarios"][0]["kwh"] == pytest.approx(e["total_kwh"])


def test_un_refus_donne_son_energie_aux_autres(brut):
    r = js("const f = e => Object.fromEntries(e.rangs.map(x => [x.cle, x.recu_kwh])); return [f(calculer()), f(calculer(v.c, { ...v.aff, choix: { a: { etat: 'refus' } } }))];", brut, aff=GARDE)
    assert "a" not in r[1] and r[1]["b"] > r[0]["b"] and r[1]["c"] > r[0]["c"]


# Le même calcul que le business plan

CAS = [({}, {}), (GARDE, {}), (GARDE | {"choix": {"a": {"etat": "accord"}}, "convenus": {"a": {"hiver": 105, "ete": 62}}}, {}), (GARDE, {"c1": {"duree_ferme": 1}}), (GARDE, {"c1": {"duree_ferme": 10}}),
       ({}, {"c1": {"duree_ferme": 5, "fin": "2029-03-01"}}), (GARDE, {"tous": {"impayes": 2, "commission": 8, "agregateur": 9, "part": 70}, "c1": {"debut": "2028-10-01"}}), ({"prix": {"vente": 55, "frais_an": 1200}}, {})]


@pytest.mark.parametrize("aff, su", CAS)
def test_le_gain_est_celui_du_plan_complet(brut, aff, su):
    r = js("const e = calculer(), { dossier: d } = plan(e), l = [...v.bp, ...F.liste(v.fin, d)], hyp = B.lire(l, v.su, 'c1'), x = F.etudier(d, hyp, l, v.fin), n = e.duree; return { n, e: e.scenarios.map(s => s.gain * n), k: e.scenarios.map(s => s.kwh), plan: [x.normal, x.optimiste].map(r => total(r, n)), apres: [x.normal, x.optimiste].map(r => r.avec.annees.slice(n).reduce((s, a) => s + a.partage_kwh, 0)), l: e.nombre };", brut, aff=aff, su=su)
    assert r["l"] and r["e"] == pytest.approx(r["plan"], abs=.01) and r["apres"] == [0, 0]
    assert r["n"] == su.get("c1", {}).get("duree_ferme", 3)


def test_une_boucle_donne_les_memes_gains_que_ses_plans(brut):
    c2 = copy.deepcopy(CENTRALE) | {"id": "c2", "nom": "Toit", "kw": 400, "kwh_an": 440_000, "plancher": {"prix": [80, 85, 90], "origine": "barème", "source": "S21", "complement": False}}
    for aff in (GARDE, {}, GARDE | {"choix": {"b": {"etat": "accord"}}}):
        r = js("const aff = { ...v.aff, boucle: { producteurs: [v.c, v.c2], reglages: {}, voisins: v.c.voisins, centre: [0, 0], rayon: 1 } }, e = calculer(v.c, aff), d = plan(e).boucle, x = F.hypotheses(d, v.bp, v.fin, v.su), y = F.etudierBoucle(d, x, v.fin); return { e: e.proprietaires.map(p => [p.euros[1] * e.duree, p.euros[2] * e.duree]), plan: y.proprietaires.map(p => [total(p.normal, e.duree), total(p.optimiste, e.duree)]), somme: e.euros.prod[1] };", brut, aff=aff, c2=c2)
        assert len(r["e"]) == 2 and np.array(r["e"]) == pytest.approx(np.array(r["plan"]), abs=.02)
        assert r["somme"] * 3 == pytest.approx(sum(p[0] for p in r["e"]))


# Le verdict

@pytest.mark.parametrize("prod, garde, attendu", [
    ([1000, 1000, 5000], None, "interessant"), ([999, 999, 1000], None, "creuser"), ([-5, -5, 999], None, "non"), ([0, 0, 0], [-1, -1, 1000], "creuser"), ([0, 0, 0], [900, 900, 999], "non"), (None, None, "creuser")])
def test_le_verdict(brut, prod, garde, attendu):
    assert js("return P.juger([v.a, v.b].filter(x => x !== undefined && x !== 0).map(prod => ({ euros: { prod } })), 1000);", brut, a=prod, **({"b": garde} if garde else {"b": 0})) == attendu


# Ce que rapporte un voisin, au prix qu'on lui propose

def test_les_apports_des_voisins_font_le_gain_du_producteur(brut):
    """Le chiffre lu sous les curseurs est celui du verdict : tous d'accord, la somme des voisins moins les frais donne le gain."""
    oui = {"choix": {k: {"etat": "accord"} for k in "abc"}}
    r = js("const e = calculer(), x = e.cas[0].ecos[0]; return { somme: e.gardes.reduce((s, w) => s + A.apport(M, e, w, w.prix).prod, 0) - x.gestion - x.reseau, vrai: e.euros.prod[1], eux: e.gardes.reduce((s, w) => s + A.apport(M, e, w, w.prix).conso, 0), conso: e.euros.conso[1] };", brut, aff=oui)
    assert r["somme"] == pytest.approx(r["vrai"]) and r["eux"] == pytest.approx(r["conso"])


def test_un_apport_inconnu_ne_devient_pas_zero(brut):
    c = CENTRALE | {"plancher": {"prix": None, "origine": "inconnu", "source": "", "complement": False}}
    r = js("const e = calculer(); return [A.apport(M, e, e.gardes[0], 70), A.apport(M, e, { ...e.gardes[0], cle: 'zz' }, 70)];", brut, c=c)
    assert r[0]["prod"] is None and r[0]["conso"] is not None and r[1] is None


# Relecture du 31/12/2026

def test_un_accord_fige_le_prix_affiche(brut):
    r = js("""const id = "X1", v1 = { cle: "a", paye_saisons: [120, 66] }, dire = (etat, convenu, deux = [101, 56]) => A.accorder(id, v1, etat, convenu, deux);
        return { oui: dire("accord"), deja: dire("accord", { hiver: 90, ete: 50 }), annule: dire("recruter", { hiver: 101, ete: 56, auto: 1 }), choisi: dire("recruter", { hiver: 101, ete: 56 }),
                 non: dire("refus", { hiver: 101, ete: 56, auto: 1 }), inconnu: A.accorder(id, { cle: "a" }, "accord", undefined, null) };""", brut)
    assert r["oui"] == {"t_X1_a": {"valeur": {"hiver": 101, "ete": 56, "auto": 1}}}
    assert r["deja"] == {} and r["choisi"] == {} and r["non"] == {} and r["inconnu"] == {}
    assert r["annule"] == {"t_X1_a": {"valeur": None}}, "un oui repris rend le prix proposé par l'app"


def test_un_prix_fige_par_un_accord_ne_bouge_plus(brut):
    r = js("""const aff = { choix: { a: { etat: "accord" } }, convenus: { a: { hiver: 101, ete: 56, auto: 1 } } }, prix_de = su => { const e = A.calculer(M, v.c, v.par, v.faits, { ...aff, bp: su }, { ...prix, eco: { ...prix.eco, corrections: su } }); const x = e.rangs.find(x => x.cle === "a"); return x.saisons.map(p => Math.round(p * 10) / 10); };
        return [prix_de({}), prix_de({ tous: { duree_ferme: 10 } }), prix_de({ tous: { commission: 5 } }), A.lireAffinage(aff).convenus.a];""", brut)
    assert r[0] == r[1] == r[2] and r[3] == {"hiver": 101, "ete": 56, "auto": 1}
