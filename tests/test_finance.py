"""Le business plan complet : comptes annuels de la centrale, avec et sans l'opération. Chiffres inventés, recalculés ici à part."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()
FIN = CFG["finance"]
BP = CFG["bp"]["reglages"]


def js(corps, **v):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), F = require({json.dumps(str(APP / 'finance.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            "const pret = (d, c = {}) => { const l = F.liste(v.fin, d); return { d, l, hyp: { ...B.lire(v.bp, {}, 'x'), ...B.lire(l, { x: c }, 'x') } }; };"
            "const centre = h => Object.fromEntries(Object.entries(h).map(([k, x]) => [k, x[1]]));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"fin": FIN, "bp": BP} | v), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def calcul(neuve=True, corr=None, plus="{}", d="{}"):
    return js(f"const p = pret({{ ...F.exemple(v.neuve), ...{d} }}, v.c), h = {{ ...centre(p.hyp), ...{plus} }}; return {{ r: F.calculer(p.d, h, v.fin), h, d: p.d }};", neuve=neuve, c=corr or {})


def test_la_liste_suit_la_taille_le_support_et_l_age():
    l = js("return [F.liste(v.fin, { ...F.exemple(true), kw: 80, support: 0 }), F.liste(v.fin, { ...F.exemple(true), kw: 3000, support: 2 }), F.liste(v.fin, { ...F.exemple(false), age: 12, recente: false })].map(l => Object.fromEntries(l.map(r => [r.cle, r.central])));")
    assert l[0]["invest"] == 800 and l[0]["turpe_fixe"] == 547 and l[0]["tarif_neuf"] == 11
    assert l[1]["invest"] == 850 and l[1]["dette"] == 74 and l[1]["maintenance"] == 4
    assert "invest" not in l[2] and "pret_reste" in l[2] and l[2]["ifer"] == 8.62 and l[2]["amort"] == 8
    assert "pret_reste" not in l[0] and l[0]["ifer"] == 3.588


@pytest.mark.parametrize("neuve", [True, False])
def test_les_comptes_recalcules_a_part(neuve):
    x = calcul(neuve, None if neuve else {"pret_reste": 400_000, "pret_ans": 6, "valeur_nette": 300_000})
    r, h, d = x["r"], x["h"], x["d"]
    invest = d["kw"] * h["invest"] * (1 + (h["raccordement"] + h["projet"]) / 100) if neuve else 0
    dette, n = (invest * h["dette"] / 100, h["pret"]) if neuve else (400_000, 6)
    i = h["taux"] / 100
    annuite = dette * i / (1 - (1 + i) ** -n)
    for cote, montage in (("sans", 0), ("avec", h["montage"])):
        s = r[cote]
        assert s["investissement"] == pytest.approx(invest + montage)
        reste, deficit, deficit_hd, cumul = dette, 0, 0, s["flux_apport"][0]
        assert s["flux_projet"][0] == pytest.approx(-(invest + montage))
        assert s["flux_apport"][0] == pytest.approx(-(invest + montage - (dette if neuve else 0)))
        for t, a in enumerate(s["annees"], 1):
            interet = reste * i if t <= n else 0
            paye = annuite if t <= n else 0
            reste -= paye - interet
            base = invest if neuve else 300_000
            amort = (base + montage) / h["amort"] if t <= h["amort"] else 0
            ebe = a["recettes"] - a["charges"] - a["charges_acc"]

            def impot(resultat, report):
                imposable = max(0, resultat - report)
                return min(imposable, 42500) * .15 + max(0, imposable - 42500) * .25, max(0, report - resultat)
            du, deficit = impot(ebe - amort - interet, deficit)
            du_hd, deficit_hd = impot(ebe - amort, deficit_hd)
            cumul += ebe - du - paye
            assert a["ebe"] == pytest.approx(ebe) and a["interets"] == pytest.approx(interet, abs=.01) and a["impot"] == pytest.approx(du, abs=.01)
            assert s["flux_projet"][t] == pytest.approx(ebe - du_hd, abs=.01) and s["flux_apport"][t] == pytest.approx(ebe - du - paye, abs=.01)
            assert a["tresorerie"] == pytest.approx(cumul, abs=.1)
            if t <= n:
                assert a["dscr"] == pytest.approx(ebe / annuite)
            else:
                assert a["dscr"] is None
        assert reste == pytest.approx(0, abs=.01)
        van = sum(f / 1.055 ** t for t, f in enumerate(s["flux_projet"]))
        assert s["van"] == pytest.approx(van)
        if neuve and s["tri_projet"] is not None:
            assert sum(f / (1 + s["tri_projet"] / 100) ** t for t, f in enumerate(s["flux_projet"])) == pytest.approx(0, abs=1)
            assert sum(f / (1 + s["tri_apport"] / 100) ** t for t, f in enumerate(s["flux_apport"])) == pytest.approx(0, abs=1)
        if not neuve:
            assert s["tri_projet"] is None and s["tri_apport"] is None


def test_sans_impot_ni_frais_en_plus_l_ecart_est_celui_du_premier_plan():
    """Deux calculs écrits séparément disent la même chose sur dix ans."""
    r = js("""const p = pret(F.exemple(false), { duree: 10, part: 100, pmo_fixe: 0, agregateur: 0, is_reduit: 0, is_normal: 0 }), h = centre(p.hyp), x = F.calculer(p.d, h, v.fin), b = B.simuler({ ...p.d, frais_an: p.d.frais_an[1] }, h, { revoir: true });
    return x.avec.annees.map((a, i) => [a.ebe - x.sans.annees[i].ebe, b.annees[i].gain]).concat([[x.gain_van, b.van.dix]]);""")
    for a, b in r:
        assert a == pytest.approx(b, abs=.01)


def test_le_complement_garde_reste_du_par_l_etat():
    r = js("""const p = pret({ ...F.exemple(false), garde: true, complement: true }, { duree: 10, part: 100, pmo_fixe: 0, agregateur: 0, is_reduit: 0, is_normal: 0 }), h = centre(p.hyp), x = F.calculer(p.d, h, v.fin), b = B.simuler({ ...p.d, frais_an: p.d.frais_an[1] }, h, { revoir: true });
    return [x.gain_van, b.van.dix];""")
    assert r[0] == pytest.approx(r[1], abs=.01)


def test_le_prix_minimum_rend_l_operation_neutre():
    """Au prix minimum, sans impôt, la centrale gagne autant avec et sans l'opération."""
    r = js("""const sans = { part: 100, is_reduit: 0, is_normal: 0, pmo_fixe: 800 }, d = { ...F.exemple(false), fin: '2060-01-01', voisins: F.exemple(false).voisins.map(w => ({ ...w, paye: 900, fin: '2060-01-01' })) }, p = pret(d, sans), h = centre(p.hyp), m = F.calculer(d, h, v.fin).prix_min;
    return [m, F.calculer({ ...d, voisins: d.voisins.map(w => ({ ...w, prix: m })) }, h, v.fin).gain_van];""")
    assert 50 < r[0] < 120 and r[1] == pytest.approx(0, abs=.5)


def test_l_ifer_des_vieilles_centrales_est_majore_de_2027_a_2029():
    a = calcul(False, d="{ recente: false, age: 12, debut: '2027-01' }", plus="{ inflation: 0 }")["r"]["sans"]["annees"]
    assert [round(x["ifer"] / 1000, 2) for x in a[:4]] == [16.16, 16.16, 16.16, 8.62]
    a = calcul(False, d="{ recente: true, age: 18, debut: '2027-01' }", plus="{ inflation: 0 }")["r"]["sans"]["annees"]
    assert [round(x["ifer"] / 1000, 3) for x in a[:4]] == [3.588, 3.588, 8.62, 8.62]
    assert all(x["ifer"] == 0 for x in calcul(True, d="{ kw: 90 }")["r"]["sans"]["annees"])


def test_la_pmo_est_a_l_equilibre():
    r = calcul(False, {"cotisation": 100})["r"]
    for a in r["avec"]["annees"]:
        p = a["pmo"]
        assert p["contribution"] == pytest.approx(max(0, p["gestion"] + p["fixe"] - p["cotisations"]))
    assert r["avec"]["annees"][0]["pmo"]["cotisations"] == pytest.approx(600)      # 12 voisins, la moitié signe
    assert calcul(False, {"cotisation": 100_000})["r"]["avec"]["annees"][0]["charges_acc"] >= 0


def test_un_voisin_d_accord_compte_en_entier():
    demi, tout = (calcul(False, {"part": p})["r"]["avec"]["annees"][0]["partage_kwh"] for p in (50, 100))
    assert demi == pytest.approx(tout / 2)
    d = "{ voisins: F.exemple(false).voisins.map(w => ({ ...w, accord: true })) }"
    assert calcul(False, {"part": 50}, d=d)["r"]["avec"]["annees"][0]["partage_kwh"] == pytest.approx(tout)


def test_sans_voisin_l_operation_ne_coute_rien_de_plus():
    r = calcul(False, d="{ voisins: [], partage: () => ({}) }")["r"]
    assert r["gain_van"] == 0 and r["prix_min"] is None and r["avec"]["investissement"] == 0


def test_l_etude_range_les_trois_cas_et_les_effets():
    e = js("const p = pret(F.exemple(v.neuve)); return F.etudier(p.d, p.hyp, [...v.bp, ...p.l], v.fin);", neuve=True)
    assert e["prudent"]["avec"]["van"] < e["central"]["avec"]["van"] < e["favorable"]["avec"]["van"]
    effets = js("const p = pret(F.exemple(true)); return F.effets(p.d, p.hyp, [...v.bp, ...p.l], v.fin);")
    larges = [b["haut"] - b["bas"] for b in effets["bascules"]]
    assert larges == sorted(larges, reverse=True) and "invest" in {b["cle"] for b in effets["bascules"]}
    assert {"marche_bas", "sans_revoir"} <= {s["cle"] for s in effets["scenarios"]}


def test_le_tri():
    tri = js("return [F.tri([-100, 60, 60]), F.tri([-100, 10, 10]), F.tri([100, 10]), F.tri([0, 5, 5]), F.tri([-1, 0, 0])];")
    assert tri[0] == pytest.approx(13.066, abs=.001) and tri[1] == pytest.approx(-62.98, abs=.01) and tri[2:] == [None, None, None]
    assert js("return F.tri([-1, 5000]);") is None      # au-delà de 100 000 %, aucun taux
    assert js("return F.tri([-100, 150, 60, -5]);") == pytest.approx(81.53, abs=.01)      # 150/1,8153 + 60/1,8153² - 5/1,8153³ = 100


def test_le_dossier_se_fait_avec_des_estimations():
    """Rien ne ferme ce plan-ci, sauf un prix de vente introuvable. Chaque valeur supposée est dite."""
    r = js("""const c = { id: 'x', kw: 1000, kwh_an: 1.1e6, contrat: 'S21 probable', date_service: '2016-05-10', plancher: { prix: [80, 90, 100], source: 'CRE4 sol, période 1, parkings' } },
      e = { rangs: [{ cle: 'a', nom: 'A', etat: 'recruter', prix: 95, haut: [100, 120, 140], accise: 20, gestion: 66 }, { cle: 'b', nom: 'B', etat: 'accord', prix: 95, haut: [100, 110, 140], accise: 0, gestion: 66, signe: { fin: '2031-01-01' }, facture: {} }, { cle: 'c', nom: 'C', etat: 'recruter', prix: null, haut: [1, 2, 3] }], prix_donnes: {} };
      const x = F.dossier(null, c, e, {}, '2027-06', () => ({ par: { a: 10, b: 20 } }), [2000, 3000, 5000], v.fin), y = F.dossier(null, { ...c, plancher: {} }, e, {}, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin), z = F.dossier(null, { ...c, date_service: null, plancher: {} }, e, {}, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin);
      return [x.manque, x.dossier, x.dossier.partage(['a', 'b']), y.manque, z.dossier.neuve, z.manque];""")
    d = r[1]
    assert r[0] == [] and d["neuve"] is False and d["vente"] == 90 and d["fin"] == "2036-05-10" and d["support"] == 1 and d["age"] == 11 and d["recente"] is False
    assert [w["cle"] for w in d["voisins"]] == ["a", "b"] and d["voisins"][0]["fin"] == "2029-06-01" and d["voisins"][1]["accord"] and d["voisins"][0]["paye"] == 100
    assert r[2] == {"a": 10, "b": 20} and {"vente", "fin", "voisins"} <= set(d["estimes"])
    assert r[3] == ["vente"] and r[4] is True and r[5] == []


def test_les_voisins_peuvent_revenir_quand_le_contrat_finit():
    """Le marché bas fait partir tout le monde. Quand la centrale perd son tarif, le partage redevient bon pour les deux, s'il y a assez d'énergie pour payer les frais fixes."""
    r = js("""const d = { ...F.exemple(false), vente: 100, fin: '2036-12-31', partage: l => Object.fromEntries(l.map(k => [k, 80000])) }, p = pret(d, { part: 100 }), h = { ...centre(p.hyp), departs: 0 }, x = F.calculer(d, h, v.fin), y = F.calculer(d, h, v.fin, { revenir: true });
    return [x, y].map(z => [z.gain_van, z.avec.annees.map(a => Math.round(a.partage_kwh))]).concat([F.effets(d, p.hyp, [...v.bp, ...p.l], v.fin).scenarios.map(s => s.cle)]);""")
    assert r[0][1][0] > 0 and r[0][1][12] == 0 and r[1][1][12] > 0 and r[1][0] > r[0][0] and "revenir" in r[2]


def test_les_onduleurs_changent_une_fois_en_vingt_ans_deux_en_trente():
    fois = lambda neuve, d, **c: sum(a["onduleurs"] for a in calcul(neuve, c, d=d, plus="{ inflation: 0 }")["r"]["sans"]["annees"]) / 100_000
    assert fois(True, "{}") == pytest.approx(1) and fois(True, "{}", duree=30) == pytest.approx(2)
    assert fois(False, "{ age: 10 }") == pytest.approx(2) and fois(False, "{ age: 13 }", duree=10) == pytest.approx(0)


def test_un_pret_sans_duree_n_est_jamais_de_l_argent_gratuit():
    """Existante : on réclame la durée. Neuve : zéro an veut dire pas de prêt."""
    t = js("return [[false, { pret_reste: 4e5 }], [false, { pret_reste: 4e5, pret_ans: 6 }], [false, {}], [true, { pret: 0 }]].map(([n, c]) => { const p = pret(F.exemple(n), c); return F.trous(p.d, p.hyp); });")
    assert t == [["pret_ans"], [], [], []]
    r = calcul(True, {"pret": 0})["r"]
    assert r["dette"] == 0 and r["sans"]["apport"] == r["sans"]["investissement"] and r["sans"]["tresorerie"] == pytest.approx(calcul(True, {"dette": 0})["r"]["sans"]["tresorerie"])


def test_les_reglages_qui_casseraient_le_calcul_sont_refuses():
    r = js("const l = Object.fromEntries(F.liste(v.fin, F.exemple(true)).map(r => [r.cle, r])); return [['duree', 0], ['duree', 12.5], ['duree', 12], ['onduleurs_ans', 0], ['dscr', 0], ['dscr', 1.25], ['pret', 12.5], ['pret', 0], ['amort', 0]].map(([k, x]) => B.valable(x, l[k]));")
    assert r == [False, False, True, False, False, True, False, True, False]


def test_une_centrale_sans_date_ne_plante_pas():
    r = js("""const c = { id: 'x', kw: 100, kwh_an: 1e5, contrat: '', plancher: { prix: [80, 90, 100] } }, e = { rangs: [], prix_donnes: { vente: 90 } }, f = s => { const r = F.dossier(null, c, e, { x: s }, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin); return [r.manque, r.neuve, r.support, !!r.dossier]; };
      return [f({ neuve: 0 }), f({}), F.dossier(null, { ...c, date_service: '2012-05-01', plancher: {} }, { rangs: [], prix_donnes: {} }, {}, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin).manque];""")
    assert r == [[["date"], False, 0, False], [[], True, 0, True], ["vente"]]


def test_tout_ce_que_l_app_suppose_est_estime():
    r = js("""const c = { id: 'x', kw: 100, kwh_an: 1e5, date_service: '2015-05-01', contrat: '', courbe: {}, plancher: { prix: [80, 90, 100] } }, w = { cle: 'a', nom: 'A', etat: 'accord', facture: {}, courbe: {}, prix: 90, haut: [1, 120, 1], signe: { fin: '2029-01-01' } }, e = (g, p) => ({ rangs: [{ ...w, ...g }], prix_donnes: { frais_an: 9, ...p } });
      const f = (c, e, s) => F.dossier(null, c, e, { x: s }, '2027-06', () => ({ par: { a: 1 } }), [1, 2, 3], v.fin).dossier.estimes, s = { fin: '2035-01-01', debut: '2027-06-01' };
      return [f(c, e({}, { vente: 90 }), s), f(c, e({}, { vente: 90 }), { fin: s.fin }), f(c, e({}, { vente: 90 }), { ...s, neuve: 1 }), f({ ...c, contrat: 'Vente libre' }, e({}, {}), s), f(c, e({ signe: {} }, { vente: 90 }), s)];""")
    assert r == [[], ["debut"], ["fin"], ["vente"], ["voisins"]]


@pytest.mark.parametrize("neuve", [True, False])
def test_l_operation_seule_a_son_propre_rendement(neuve):
    """Ce que l'opération ajoute, année par année : le montage au départ, puis l'écart entre avec et sans."""
    r = calcul(neuve, {"part": 100, "montage": 5000}, d="{ fin: '2060-01-01', voisins: F.exemple(false).voisins.map(w => ({ ...w, prix: 130, paye: 900, fin: '2060-01-01' })) }")["r"]
    o = r["operation"]
    assert o["flux"] == pytest.approx([a - s for a, s in zip(r["avec"]["flux_projet"], r["sans"]["flux_projet"])])
    assert o["flux"][0] == pytest.approx(-5000) and o["gain"] == pytest.approx(sum(o["flux"])) and o["tri"] > 0
    assert sum(f / (1 + o["tri"] / 100) ** t for t, f in enumerate(o["flux"])) == pytest.approx(0, abs=1)
    n = int(o["retour"])
    assert sum(o["flux"][:n + 1]) < 0 <= sum(o["flux"][:n + 2]) + .01


def test_pas_de_rendement_invente_pour_l_operation():
    """Sans mise, ou si les flux changent plusieurs fois de sens, un taux ne voudrait rien dire."""
    l = js("return [[-100, 60, 60], [-100, 300, -250], [0, 5, 5], [-100, 10, 10], [-100, 0, 60, 0, 60], [-100, -5, -5], [-100, 150, 60, -5]].map(f => { const o = F.seule(f); return [o.tri === null ? null : Math.round(o.tri * 10) / 10, o.retour]; });")
    assert l[0][0] == 13.1 and l[0][1] == pytest.approx(1.667, abs=.001) and l[1] == [None, None] and l[2] == [None, 0]
    assert l[3][0] < 0 and l[3][1] is None and l[4][0] > 0 and l[4][1] == pytest.approx(3.667, abs=.001) and l[5] == [None, None]
    assert 80 < l[6][0] < 90      # une petite perte à la fin n'efface pas le rendement
