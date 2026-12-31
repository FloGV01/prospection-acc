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
            "const poser = (d, c = {}) => { const l = F.liste(v.fin, d); return { d, l, hyp: { ...B.lire(v.bp, {}, 'x'), ...B.lire(l, { x: c }, 'x') } }; };"
            "const centre = h => Object.fromEntries(Object.entries(h).map(([k, x]) => [k, x[1]]));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"fin": FIN, "bp": BP} | v), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def calcul(neuve=True, corr=None, plus="{}", d="{}"):
    return js(f"const p = poser({{ ...F.exemple(v.neuve), ...{d} }}, v.c), h = {{ ...centre(p.hyp), ...{plus} }}; return {{ r: F.calculer(p.d, h, v.fin), h, d: p.d }};", neuve=neuve, c=corr or {})


def test_la_liste_suit_la_taille_le_support_et_l_age():
    l = js("return [F.liste(v.fin, { ...F.exemple(true), kw: 80, support: 0 }), F.liste(v.fin, { ...F.exemple(true), kw: 3000, support: 2 }), F.liste(v.fin, { ...F.exemple(false), age: 12, recente: false })].map(l => Object.fromEntries(l.map(r => [r.cle, r.central])));")
    assert l[0]["invest"] == 800 and l[0]["turpe_fixe"] == 547 and l[0]["tarif_neuf"] == 11
    assert l[1]["invest"] == 850 and l[1]["maintenance"] == 4
    assert "invest" not in l[2] and "amort" not in l[2] and l[2]["ifer"] == 8.62 and l[0]["ifer"] == 3.588
    assert not {"pret_reste", "pret_ans", "valeur_nette", "dette", "taux", "pret", "dscr"} & {k for x in l for k in x}      # un BP de projet : ni prêt ni apport


@pytest.mark.parametrize("neuve", [True, False])
def test_les_comptes_recalcules_a_part(neuve):
    x = calcul(neuve)
    r, h, d = x["r"], x["h"], x["d"]
    invest = d["kw"] * h["invest"] * (1 + (h["raccordement"] + h["projet"]) / 100) if neuve else 0
    for cote in ("sans", "avec"):      # l'opération ne demande aucune mise au départ
        s = r[cote]
        assert s["investissement"] == pytest.approx(invest) and s["flux"][0] == pytest.approx(-invest)
        deficit, cumul = 0, -invest
        for t, a in enumerate(s["annees"], 1):
            amort = invest / h["amort"] if neuve and t <= h["amort"] else 0
            ebe = a["recettes"] - a["charges"] - a["charges_acc"]
            resultat = ebe - amort
            imposable, deficit = max(0, resultat - deficit), max(0, deficit - resultat)
            du = min(imposable, 42500) * .15 + max(0, imposable - 42500) * .25
            cumul += ebe - du
            assert a["ebe"] == pytest.approx(ebe) and a["impot"] == pytest.approx(du, abs=.01)
            assert s["flux"][t] == pytest.approx(ebe - du, abs=.01) and a["cumul"] == pytest.approx(cumul, abs=.1)
        assert s["van"] == pytest.approx(sum(f / 1.055 ** t for t, f in enumerate(s["flux"])))
        if neuve and s["tri"] is not None:
            assert sum(f / (1 + s["tri"] / 100) ** t for t, f in enumerate(s["flux"])) == pytest.approx(0, abs=1)
        if not neuve:
            assert s["tri"] is None and s["retour"] is None


def test_le_bonus_se_lit_en_trois_lignes():
    """Vendu aux voisins, moins ce que la même énergie rapportait déjà, moins les frais : c'est l'écart entre les deux comptes."""
    for d in ("{}", "{ garde: true, complement: true }"):
        r = calcul(False, d=d)["r"]
        for a, s in zip(r["avec"]["annees"][:3], r["sans"]["annees"]):
            assert a["renonce"] > 0 and a["ventes_acc"] - a["renonce"] - a["charges_acc"] == pytest.approx(a["ebe"] - s["ebe"])


def test_le_temps_de_retour_du_projet():
    r = calcul(True, {"invest": 500, "tarif_neuf": 100})["r"]["sans"]
    k = r["retour"]
    assert 0 < k < 20 and r["annees"][int(k)]["cumul"] >= 0 > r["annees"][int(k) - 1]["cumul"]
    assert calcul(True, {"invest": 5000})["r"]["sans"]["retour"] is None


SEUL = "{ part: 100, is_reduit: 0, is_normal: 0 }"
DEUX = "h = centre(p.hyp), x = F.calculer(p.d, h, v.fin), b = B.simuler({ ...p.d, frais_an: p.d.frais_an[1] }, h);"


def test_sans_impot_l_ecart_est_celui_du_premier_plan():
    """Deux calculs écrits séparément disent la même chose pendant le contrat, et rien n'est ajouté après."""
    r = js(f"const p = poser(F.exemple(false), {SEUL}), {DEUX} return [x.avec.annees.map((a, i) => [a.ebe - x.sans.annees[i].ebe, b.annees[i]?.gain ?? 0]), x.gain_van, b.van, b.annees.length];")
    assert r[3] == 3 and len(r[0]) == 20 and abs(r[0][0][0]) > 100
    for a, b in r[0] + [r[1:3]]:
        assert a == pytest.approx(b, abs=.01)


def test_le_complement_garde_reste_du_par_l_etat():
    r = js(f"const p = poser({{ ...F.exemple(false), garde: true, complement: true }}, {SEUL}), {DEUX} return [x.gain_van, b.van];")
    assert r[0] == pytest.approx(r[1], abs=.01)


def test_le_prix_minimum_rend_l_operation_neutre():
    """Au prix minimum, sans impôt, la centrale gagne autant avec et sans l'opération."""
    r = js("""const sans = { part: 100, is_reduit: 0, is_normal: 0 }, d = { ...F.exemple(false), fin: '2060-01-01', voisins: F.exemple(false).voisins.map(w => ({ ...w, paye: 900, fin: '2060-01-01' })) }, p = poser(d, sans), h = centre(p.hyp), m = F.calculer(d, h, v.fin).prix_min;
    return [m, F.calculer({ ...d, voisins: d.voisins.map(w => ({ ...w, prix: m })) }, h, v.fin).gain_van];""")
    assert 50 < r[0] < 120 and r[1] == pytest.approx(0, abs=.5)


def test_l_ifer_des_vieilles_centrales_est_majore_de_2027_a_2029():
    a = calcul(False, d="{ recente: false, age: 12, debut: '2027-01' }", plus="{ inflation: 0 }")["r"]["sans"]["annees"]
    assert [round(x["ifer"] / 1000, 2) for x in a[:4]] == [16.16, 16.16, 16.16, 8.62]
    a = calcul(False, d="{ recente: true, age: 18, debut: '2027-01' }", plus="{ inflation: 0 }")["r"]["sans"]["annees"]
    assert [round(x["ifer"] / 1000, 3) for x in a[:4]] == [3.588, 3.588, 8.62, 8.62]
    assert all(x["ifer"] == 0 for x in calcul(True, d="{ kw: 90 }")["r"]["sans"]["annees"])


def test_les_frais_de_l_operation():
    """La gestion par an, plus la commission sur l'énergie partagée, pendant le contrat seulement."""
    a = calcul(False)["r"]["avec"]["annees"]
    assert a[0]["pmo"]["gestion"] == pytest.approx(3000) and a[1]["pmo"]["gestion"] == pytest.approx(3060)
    for x in a[:3]:
        assert x["pmo"]["commission"] == pytest.approx(15 * x["partage_kwh"] / 1000) and x["pmo"]["contribution"] == pytest.approx(x["pmo"]["gestion"] + x["pmo"]["commission"])
    assert all(x["partage_kwh"] == 0 and x["charges_acc"] == 0 for x in a[3:])


def test_un_voisin_d_accord_compte_en_entier():
    demi, tout = (calcul(False, {"part": p})["r"]["avec"]["annees"][0]["partage_kwh"] for p in (50, 100))
    assert demi == pytest.approx(tout / 2)
    d = "{ voisins: F.exemple(false).voisins.map(w => ({ ...w, accord: true })) }"
    assert calcul(False, {"part": 50}, d=d)["r"]["avec"]["annees"][0]["partage_kwh"] == pytest.approx(tout)


def test_sans_voisin_l_operation_ne_coute_rien_de_plus():
    r = calcul(False, d="{ voisins: [], partage: () => ({}) }")["r"]
    assert r["gain_van"] == 0 and r["prix_min"] is None and r["avec"]["investissement"] == 0


def test_l_etude_donne_deux_scenarios_et_les_effets():
    e = js("const d = F.exemple(true); d.voisins.forEach(w => w.prix_haut = w.prix + 10); const p = poser(d); return F.etudier(p.d, p.hyp, [...v.bp, ...p.l], v.fin);")
    n, o = e["normal"], e["optimiste"]
    assert set(e) == {"normal", "optimiste"} and n["avec"]["van"] < o["avec"]["van"] and n["sans"]["van"] == o["sans"]["van"]
    assert o["avec"]["annees"][0]["partage_kwh"] == pytest.approx(2 * n["avec"]["annees"][0]["partage_kwh"])
    effets = js("const p = poser(F.exemple(true)); return F.effets(p.d, p.hyp, [...v.bp, ...p.l], v.fin);")
    larges = [b["haut"] - b["bas"] for b in effets["bascules"]]
    assert larges == sorted(larges, reverse=True) and "invest" in {b["cle"] for b in effets["bascules"]}
    assert {s["cle"] for s in effets["scenarios"]} <= {"marche_bas", "taxe", "construction"} and "marche_bas" in {s["cle"] for s in effets["scenarios"]}


def test_tous_d_accord_les_deux_scenarios_se_confondent():
    e = js("const d = F.exemple(false); d.voisins.forEach(w => { w.accord = true; w.prix_haut = w.prix + 10; }); const p = poser(d); return F.etudier(p.d, p.hyp, [...v.bp, ...p.l], v.fin);")
    assert e["normal"]["avec"]["van"] == pytest.approx(e["optimiste"]["avec"]["van"])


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


def test_les_onduleurs_changent_une_fois_en_vingt_ans_deux_en_trente():
    fois = lambda neuve, d, **c: sum(a["onduleurs"] for a in calcul(neuve, c, d=d, plus="{ inflation: 0 }")["r"]["sans"]["annees"]) / 100_000
    assert fois(True, "{}") == pytest.approx(1) and fois(True, "{}", duree=30) == pytest.approx(2)
    assert fois(False, "{ age: 10 }") == pytest.approx(2) and fois(False, "{ age: 13 }", duree=10) == pytest.approx(0)


def test_les_reglages_qui_casseraient_le_calcul_sont_refuses():
    r = js("const l = Object.fromEntries(F.liste(v.fin, F.exemple(true)).map(r => [r.cle, r])); return [['duree', 0], ['duree', 12.5], ['duree', 12], ['onduleurs_ans', 0], ['amort', 0], ['production', 0], ['production', 80]].map(([k, x]) => B.valable(x, l[k]));")
    assert r == [False, False, True, False, False, False, True]


def test_une_centrale_sans_date_ne_plante_pas():
    r = js("""const c = { id: 'x', kw: 100, kwh_an: 1e5, contrat: '', plancher: { prix: [80, 90, 100] } }, e = { rangs: [], prix_donnes: { vente: 90 } }, f = s => { const r = F.dossier(null, c, e, { x: s }, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin); return [r.manque, r.neuve, r.support, !!r.dossier]; };
      return [f({ neuve: 0 }), f({}), F.dossier(null, { ...c, date_service: '2012-05-01', plancher: {} }, { rangs: [], prix_donnes: {} }, {}, '2027-06', () => ({ par: {} }), [1, 2, 3], v.fin).manque];""")
    assert r == [[["date"], False, 0, False], [[], True, 0, True], ["vente"]]


def test_tout_ce_que_l_app_suppose_est_estime():
    r = js("""const c = { id: 'x', kw: 100, kwh_an: 1e5, date_service: '2015-05-01', contrat: '', courbe: {}, plancher: { prix: [80, 90, 100] } }, w = { cle: 'a', nom: 'A', etat: 'accord', facture: {}, courbe: {}, prix: 90, haut: [1, 120, 1], signe: { fin: '2029-01-01' } }, e = (g, p) => ({ rangs: [{ ...w, ...g }], prix_donnes: { frais_an: 9, ...p } });
      const f = (c, e, s) => F.dossier(null, c, e, { x: s }, '2027-06', () => ({ par: { a: 1 } }), [1, 2, 3], v.fin).dossier.estimes, s = { fin: '2035-01-01', debut: '2027-06-01' };
      return [f(c, e({}, { vente: 90 }), s), f(c, e({}, { vente: 90 }), { fin: s.fin }), f(c, e({}, { vente: 90 }), { ...s, neuve: 1 }), f({ ...c, contrat: 'Vente libre' }, e({}, {}), s), f(c, e({ signe: {} }, { vente: 90 }), s)];""")
    assert r == [[], ["debut"], ["fin"], ["vente"], ["voisins"]]




def test_les_effets_d_une_centrale_en_service_portent_sur_le_bonus():
    """Le marché fait bouger toute la centrale ; ici, seul ce que l'opération ajoute compte."""
    r = js("const p = poser({ ...F.exemple(false), garde: true, complement: true }), l = [...v.bp, ...p.l]; return [F.effets(p.d, p.hyp, l, v.fin), F.etudier(p.d, p.hyp, l, v.fin).normal.gain_van];")
    assert r[0]["base"] == pytest.approx(r[1]) and all(s["ecart"] == pytest.approx(s["van"] - r[1]) for s in r[0]["scenarios"])


def test_le_prix_tape_d_une_neuve_deja_en_service_compte():
    r = js("const c = { id: 'c', kw: 1000, kwh_an: 1.1e6, date_service: '2019-03-01', contrat: '', plancher: { prix: [70, 80, 90] } }, base = { frais_an: [3000, 3000, 3000], marche: [50, 60, 70], eco: { reglages: v.bp, finance: v.fin, corrections: {}, debut: '2027-06' } };"
           "const f = vente => F.economies(c, { vente, frais_an: 3000 }, base, { c: { neuve: 1 } }, false)[0].renonce; return [f(60), f(90), f(undefined)];")
    assert r[1] > r[0] and r[1] / r[0] == pytest.approx(90 / 60, rel=.05) and r[2] > 0


def test_une_neuve_ne_garde_pas_l_ancien_complement():
    """« Neuve » et « Gardé » à la fois : la fiche comptait l'ancien complément, le BP non. L'une gagnait, l'autre perdait."""
    r = js("const c = { id: 'c', kw: 1000, kwh_an: 1.1e6, date_service: '2019-03-01', contrat: '', plancher: { prix: [70, 80, 90], complement: true } }, base = { frais_an: [3000, 3000, 3000], marche: [50, 60, 70], eco: { reglages: v.bp, finance: v.fin, corrections: {}, debut: '2027-06' } };"
           "const f = (su, garde) => F.economies(c, { frais_an: 3000 }, base, su, garde)[0]; return [f({ c: { neuve: 1 } }, true), f({ c: { neuve: 1 } }, false), f({}, true), f({}, false)];")
    assert r[0] == r[1] and r[0]["marche"] is None and r[2]["marche"] and r[2]["renonce"] < r[3]["renonce"]
