"""Le business plan d'une boucle : un par propriétaire, et le total. Les frais de l'opération ne comptent qu'une fois. Chiffres inventés, recalculés ici à part."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()
FIN, BP = CFG["finance"], CFG["bp"]["reglages"]

# Une boucle inventée : A (1 000 kW) et B (500 kW). parts : la part de chaque producteur dans l'énergie de chaque voisin.
DEBUT = ("const voisins = F.exemple(true).voisins, ex = (id, neuve, kw, plus) => ({ id, nom: 'Centrale ' + id, ...F.exemple(neuve), kw, kwh_an: kw * 1100, ...plus });"
         "const boucle = (l, part) => { const ps = l.map(p => ({ ...p })), commun = { fractions: cles => Object.fromEntries(ps.map((p, i) => [p.id, Object.fromEntries(cles.map(k => [k, part(i, k)]))])) };"
         "  return ps.map(p => Object.assign(p, commun, { proprietaire: p.proprietaire || p.id, producteurs: ps.map(q => ({ id: q.id, vente: q.vente, fin: q.fin, garde: q.garde })) })); };"
         "const etudier = (l, c = {}) => { const x = F.hypotheses(l, v.bp, v.fin, c); return { x, e: F.etudierBoucle(l, x, v.fin) }; };")


def js(corps, **v):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), F = require({json.dumps(str(APP / 'finance.js'))}), v = JSON.parse(require('fs').readFileSync(0)); {DEBUT}"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"fin": FIN, "bp": BP} | v), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


CHAMPS = ("recettes", "charges", "ebe", "flux", "impot")


def test_un_seul_producteur_donne_le_plan_d_avant():
    """La boucle à un producteur et le plan complet d'une centrale : les mêmes comptes."""
    a, b = js("const d = ex('A', true, 1000), [w] = boucle([d], () => 1), { x, e } = etudier([w]), l = [...v.bp, ...F.liste(v.fin, d)], h = B.lire(l, {}, 'A'), t = F.etudier(d, h, l, v.fin);"
              "return [t.central, e.proprietaires[0].central].map(r => [r.avec.van, r.sans.van, r.gain_van, r.avec.tri_apport, r.avec.dscr_min, r.operation.tri, r.prix_min, r.cout_kwh, r.avec.annees.map(y => y.flux)]);")
    assert a == b


def deux(plus="{}", part="i ? .3 : .7", proprietaire="'B'", neuves=("true", "true"), c="{}"):
    return js(f"const l = boucle([ex('A', {neuves[0]}, 1000), ex('B', {neuves[1]}, 500, {{ proprietaire: {proprietaire}, ...{plus} }})], (i, k) => {part}), {{ x, e }} = etudier(l, {c}); return {{ ...e, h: x.map(y => B.cote(y.hyp, y.liste, 1)) }};")


def test_deux_proprietaires_deux_plans():
    e = deux()
    a, b = (p["central"] for p in e["proprietaires"])
    assert [p["nom"] for p in e["proprietaires"]] == ["Centrale A", "Centrale B"]
    for x, y, t in zip(a["avec"]["annees"], b["avec"]["annees"], e["total"]["central"]["avec"]["annees"]):
        assert x["partage_kwh"] == pytest.approx(.7 * (x["partage_kwh"] + y["partage_kwh"]))
        for k in CHAMPS:
            assert x[k] + y[k] == pytest.approx(t[k])
    assert e["total"]["central"]["gain_van"] == pytest.approx(a["gain_van"] + b["gain_van"])


def test_les_frais_de_l_operation_ne_comptent_qu_une_fois():
    """Devis de gestion, organisateur et montage se partagent selon l'énergie ; la gestion réseau se paie pour chaque centrale."""
    e = deux()
    a, b = (p["central"] for p in e["proprietaires"])
    h = e["h"][0]
    x, y = a["avec"]["annees"][0], b["avec"]["annees"][0]
    assert x["pmo"]["contribution"] + y["pmo"]["contribution"] == pytest.approx(3000 + h["pmo_fixe"])
    assert x["pmo"]["contribution"] / y["pmo"]["contribution"] == pytest.approx(7 / 3)
    assert a["montage"] + b["montage"] == pytest.approx(h["montage"])
    assert x["gestion_reseau"] == y["gestion_reseau"] == pytest.approx(h["gestion_centrale"])


def test_deux_centrales_du_meme_proprietaire_un_seul_impot():
    """Leurs comptes s'additionnent, puis l'impôt se calcule une fois : le taux réduit ne sert pas deux fois."""
    un, separes = deux(proprietaire="'A'"), deux()
    assert len(un["proprietaires"]) == 1 and un["proprietaires"][0]["ids"] == ["A", "B"]
    r, h = un["proprietaires"][0]["central"], un["h"][0]
    a, b = (p["central"] for p in separes["proprietaires"])
    report = 0
    for t, (z, x, y) in enumerate(zip(r["avec"]["annees"], a["avec"]["annees"], b["avec"]["annees"])):
        assert z["ebe"] == pytest.approx(x["ebe"] + y["ebe"]) and z["annuite"] == pytest.approx(x["annuite"] + y["annuite"])
        resultat = z["ebe"] - x["amortissement"] - y["amortissement"] - x["interets"] - y["interets"]
        imposable, report = max(0, resultat - report), max(0, report - resultat)
        impot = min(imposable, h["is_seuil"]) * h["is_reduit"] / 100 + max(0, imposable - h["is_seuil"]) * h["is_normal"] / 100
        assert z["impot"] == pytest.approx(impot), t
        assert z["flux"] == pytest.approx(z["ebe"] - impot - z["annuite"])
    assert r["avec"]["van"] == pytest.approx(sum(f / (1 + h["actualisation"] / 100) ** t for t, f in enumerate(r["avec"]["flux_projet"])))
    assert sum(z["impot"] for z in r["avec"]["annees"]) >= sum(x["impot"] + y["impot"] for x, y in zip(a["avec"]["annees"], b["avec"]["annees"])) - 1e-6
    assert r["avec"]["tri_apport"] is not None and r["gain_van"] == pytest.approx(r["avec"]["van"] - r["sans"]["van"])


def test_une_neuve_et_une_en_service_du_meme_proprietaire():
    """L'une est déjà payée : pas de TRI d'ensemble, mais les deux comptes et l'opération restent."""
    e = deux(proprietaire="'A'", neuves=("false", "true"))
    r = e["proprietaires"][0]["central"]
    assert r["avec"]["tri_projet"] is None and r["avec"]["investissement"] > 0 and r["operation"]["gain"] == pytest.approx(sum(r["operation"]["flux"]))


def test_le_prix_auquel_on_renonce_est_celui_de_chacun():
    """A vend déjà 88 €/MWh, B seulement 40 : au même prix partagé, l'un y perd et l'autre y gagne. Le prix de B ne change rien pour A."""
    e, f = (deux("{ vente: %d }" % v, neuves=("false", "false")) for v in (40, 140))
    a, b = (p["central"]["gain_van"] for p in e["proprietaires"])
    assert b > 0 > a and f["proprietaires"][0]["central"]["gain_van"] == pytest.approx(a)


def test_les_reglages_du_marche_sont_communs_les_charges_propres():
    e = deux(c="{ A: { marche_2027: 200, duree: 12, loyer: 9 }, B: { marche_2027: 50, duree: 25, loyer: 1, pret: 9 } }")
    a, b = e["h"]
    assert (a["marche_2027"], b["marche_2027"], a["duree"], b["duree"]) == (200, 200, 12, 12)
    assert (a["loyer"], b["loyer"], b["pret"]) == (9, 1, 9)


def test_ce_qui_change_tout_porte_sur_toute_la_boucle():
    r = js("const l = boucle([ex('A', false, 1000), ex('B', false, 500)], i => i ? .3 : .7), { x, e } = etudier(l), f = F.effetsBoucle(l, x, v.fin, 'B'); return { f, van: e.proprietaires[1].central.avec.van };")
    assert r["f"]["base"] == pytest.approx(r["van"]) and any(s["cle"] == "marche_bas" for s in r["f"]["scenarios"]) and len(r["f"]["bascules"]) > 3


# ---------- Le dossier avec de vraies valeurs ----------

def test_le_plan_simple_partage_le_gain_entre_producteurs():
    r = js("const d = { ...B.exemple(), producteurs: [{ id: 'A', nom: 'Un', vente: 55, fin: '2034-06-30', garde: false }, { id: 'B', nom: 'Deux', vente: 95, fin: null, garde: false }], fractions: cles => ({ A: Object.fromEntries(cles.map(k => [k, .6])), B: Object.fromEntries(cles.map(k => [k, .4])) }) };"
           "const h = B.lire(v.bp, {}, 'x'), s = B.simuler(d, B.cote(h, v.bp, 1)), e = B.etudier(d, h, v.bp); return { s, e: e.producteurs, h: B.cote(h, v.bp, 1), total: e.cumul };")
    h, a = r["h"], r["s"]["annees"][0]
    ventes, kwh = a["ventes"], a["partage_kwh"]
    for i, part, vente in (("A", .6, 55), ("B", .4, 95)):
        attendu = part * (ventes * (1 - h["impayes"] / 100) - kwh / 1000 * vente - 2220) - h["gestion_centrale"]
        assert a["producteurs"][i] == pytest.approx(attendu)
    assert a["gain"] == pytest.approx(sum(a["producteurs"].values()))
    assert [p["nom"] for p in r["e"]] == ["Un", "Deux"] and sum(p["cumul"][1] for p in r["e"]) == pytest.approx(r["total"][1])


def test_il_manque_quelque_chose_a_chaque_producteur():
    r = js("return B.manque([{ qui: 'Un', courbe: 1, vente: 60, fin: '2030-01-01', ecrit: '2026-12-01', frais_an: 2000 }, { qui: 'Deux', id: 'B', vente: 60, ecrit: '2026-12-01' }], [{ nom: 'V', facture: 1, courbe: 1, fin: 1, minimum: false }]);")
    assert [(m["qui"], m["cle"]) for m in r] == [("Deux", "courbe"), ("Deux", "fin")]
