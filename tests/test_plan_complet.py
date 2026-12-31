"""L'écran du BP : les trois scénarios et leurs prix d'abord, puis les indicateurs, les comptes en dessous. Chiffres inventés."""
import json
import re
import subprocess

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()


def js(corps, **v):
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), B = R('bp'), F = R('finance'), P = R('plan-complet'), v = JSON.parse(require('fs').readFileSync(0));"
            "const vue = (neuve, plus = {}, dossier = {}) => { const d = { ...F.exemple(neuve), ...dossier }, l = F.liste(v.f, d), tous = [...v.l, ...l], corr = plus.corrections || {}, hyp = B.lire(tous, corr, 'x');"
            "return { manque: [], d, etat: { neuve: d.neuve, support: d.support }, etude: F.etudier(d, hyp, tous, v.f), effets: () => F.effets(d, hyp, tous, v.f), liste: l, hyp, corrections: corr, id: 'x', portee: 'x', ouverts: [], exemple: false, excel: true, ...plus }; };"
            f"process.stdout.write(String((() => {{ {corps} }})()).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"l": CFG["bp"]["reglages"], "f": CFG["finance"]} | v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_un_coup_d_oeil_puis_le_detail():
    h = js("return P.html(vue(false));")
    assert h.count('class="g-chiffre"') == 4 and h.index("g-trois") < h.index("g-chiffre") < h.index("g-cumul") and "Enregistrer en Excel" in h
    assert "Année par année" not in h and "Ce qui change tout" not in h


def test_les_indicateurs_ont_leur_nom_de_metier():
    """TRI, VAN, DSCR et ROI se lisent d'un coup d'oeil, avant la courbe."""
    neuve, service = js("return P.html(vue(true));"), js("return P.html(vue(false));")
    for h, noms in ((neuve, ("VAN", "TRI du projet", "TRI de l'apport", "ROI", "DSCR", "Coût de production", "Prix minimum aux voisins")), (service, ("VAN", "DSCR", "Coût de production", "Prix minimum aux voisins"))):
        assert all(f">{n}" in h[:h.index("g-cumul")] for n in noms), noms
    assert ">TRI" not in service and ">ROI" not in service and "Pas de TRI ni de ROI" in service and "déjà construite" in service      # ce qu'elle a coûté est inconnu


def test_un_dscr_inconnu_ne_passe_pas_pour_une_absence_de_pret():
    h = js("return P.html(vue(false));")
    assert "Inconnu" in h and 'data-z="bp-pret_reste"' in h and "Pas de prêt" not in h
    assert "Pas de prêt" in js("return P.html(vue(false, { corrections: { x: { pret_reste: 0 } } }));")
    k = js("return P.html(vue(false, { corrections: { x: { pret_reste: 400000, pret_ans: 6 } } }));")
    assert re.search(r'<b class="nb">[\d,−-]+</b><span class="cap">DSCR', k), k


def test_une_centrale_neuve_montre_son_rendement():
    h = js("return P.html(vue(true));")
    assert "TRI de l'apport" in h and "DSCR" in h and "data-neuve" not in h
    c = js("return P.centrale(vue(true));")
    assert 'data-support="0"' in c and 'data-neuve="1"' in c and 'data-support="0"' not in js("return P.centrale(vue(false));")


def test_le_detail_n_est_calcule_que_deplie():
    assert js("let n = 0; const x = vue(true); const f = x.effets; x.effets = () => { n++; return f(); }; P.html(x); const a = n; P.html({ ...x, ouverts: ['complet'] }); return [a, n > 0];") == "0,true"
    h = js("return P.html(vue(true, { ouverts: ['complet'] }));")
    for t in ("Les trois scénarios", "Ce qui peut arriver", "Ce qui change tout", "Année par année", "Sans ACC", "Normal", "Optimiste"):
        assert t in h, t
    assert h.count('<th scope="row">20') >= 20


def test_ce_qui_est_estime_se_voit():
    h = js("return P.html(vue(false, {}, { estimes: ['production', 'vente', 'voisins'] }));")
    assert "Estimé : production, prix de vente, voisins" in h and "Estimé :" not in js("return P.html(vue(false));")


def test_une_production_impossible_est_signalee():
    assert "heures" in js("return P.html(vue(false, {}, { kwh_an: 20000 }));") and "trop faible" in js("return P.html(vue(false, {}, { kwh_an: 20000 }));")
    assert "trop faible" not in js("return P.html(vue(false));")


def test_sans_prix_de_vente_rien_n_est_invente():
    h = js("return P.html(vue(false, { manque: ['vente'], etude: null, d: null }));")
    assert "prix de vente" in h and "g-chiffre" not in h and "Voir un exemple" in h and "Enregistrer en Excel" not in h


def test_ce_qui_manque_se_dit_et_mene_au_bon_champ():
    for cle, mot in (("vente", "prix de vente"), ("date", "date de mise en service"), ("pret_ans", "années de prêt")):
        h = js("return P.html(vue(false, { manque: [v.k], etude: null, ouverts: ['Prêt en cours'], d: v.k === 'pret_ans' ? F.exemple(false) : null, liste: v.k === 'pret_ans' ? F.liste(v.f, F.exemple(false)) : [], etat: { neuve: false, support: 0 } }));", k=cle)
        assert mot in h and "g-chiffre" not in h and "Enregistrer en Excel" not in h and "data-bp=" not in h, cle
        assert {"vente": 'data-z="p-vente"', "date": 'data-z="g-date"', "pret_ans": 'data-z="bp-pret_ans"'}[cle] in h, cle
        k = js("return P.cles(vue(false, { manque: [v.k], etude: null, d: null }));", k=cle)
        assert mot in k and "<dd" not in k, cle


def test_sans_voisin_la_centrale_seule():
    h = js("return P.html(vue(false, {}, { voisins: [] }));")
    assert "Aucun voisin retenu" in h and "NaN" not in h and "undefined" not in h


def test_l_exemple_le_dit_et_un_nom_ne_casse_rien():
    h = js("return P.html(vue(true, { exemple: true }));")
    assert "Exemple, chiffres inventés" in h and "Fermer l'exemple" in h
    assert "<b>x" not in js("const d = F.exemple(false); d.voisins[0].nom = '<b>x'; return P.html(vue(false, { ouverts: ['complet'] }, d));")


def test_les_reglages_du_plan_ont_leurs_propres_gestes():
    h = js("return R('plan').reglages(vue(true, { ouverts: ['Prêt et impôt'], corrections: { x: { taux: 4.2 } } }));")
    assert 'data-bp="taux"' in h and 'value="4,2"' in h and "bpDepart" in h
    assert "data-bp=" not in js("return P.html(vue(true, { ouverts: ['complet', 'Prêt et impôt'] }));")      # les résultats se lisent, ils ne se saisissent pas


def test_les_chiffres_cles_sont_ceux_du_plan():
    """En haut de Paramètres : trois chiffres, les mêmes que dans l'onglet des résultats."""
    for neuve in ("true", "false"):
        k, h = js(f"return P.cles(vue({neuve}));"), js(f"return P.html(vue({neuve}, {{ ouverts: ['complet'] }}));")
        l = re.findall(r'<dd class="nb">([^<]+)</dd>', k)
        assert len(l) == 3 and all(x in h for x in l), (l, neuve)
    assert "Exemple" in js("return P.cles(vue(true, { exemple: true }));") and "Exemple" not in k


def test_un_prix_ecrit_par_florent_ne_passe_pas_pour_une_hypothese():
    h = js("return R('plan').reglages(vue(true, { ouverts: ['Exploitation', 'Investissement', 'Centrale', 'Opération'] }, { vente: 70 }));")
    assert "Ton prix de vente." in h and "De 70 à 70" not in h


def test_ni_tiret_long_ni_nombre_casse():
    for neuve in ("true", "false"):
        h = js(f"return P.html(vue({neuve}, {{ ouverts: ['complet', 'Centrale', 'Exploitation', 'Opération'] }}));")
        assert not re.search("—|–|NaN|undefined|Infinity|null", h)


PRIX = "prix: [[108.4, 60.2], [115, 64]], reponses: { oui: 1, reste: 3, non: 1 }"


def scenarios(h):
    return re.findall(r'<b class="nb ?[a-z]*">([^<]+)</b>', h[h.index("g-trois"):h.index('class="tour"')])


def test_les_trois_scenarios_disent_leur_prix_et_leur_gain():
    h = js(f"return P.html(vue(false, {{ {PRIX} }}));")
    t = h[h.index("g-trois"):h.index("Avant impôt et prêt")]
    assert [m in t for m in ("Sans ACC", "Normal", "Optimiste", "Hiver", "Été", "3 ans")] == [True] * 6
    assert "108 €" in t and "60 €" in t and "115 €" in t and "64 €" in t and len(scenarios(h)) == 3
    assert "1</span> d'accord sur <span" in h and 'data-v="recruter"' in h


def test_le_bp_se_lit_seulement():
    """Les réponses et les prix se règlent dans Prospect, la durée et les frais dans Paramètres : aucun doublon."""
    h = js(f"return P.html(vue(false, {{ {PRIX}, ouverts: ['complet'] }}));")
    assert "data-etat=" not in h and "data-saison=" not in h and "<input" not in h and "bpDuree" not in h


def test_les_trois_barres_sont_le_calcul_des_comptes():
    r = json.loads(js(f"const x = vue(false, {{ {PRIX} }}), K = R('calculs'), n = 3, s = (e, c) => e[c].annees.slice(0, n).reduce((t, a) => t + a.ebe, 0), e = x.etude; return JSON.stringify({{ h: P.html(x), l: [K.euro(s(e.normal, 'sans')).replace('+', ''), K.euro(s(e.normal, 'avec') - s(e.normal, 'sans')), K.euro(s(e.optimiste, 'avec') - s(e.optimiste, 'sans'))] }});"))
    assert scenarios(r["h"].replace("\u202f", " ").replace("\u00a0", " ")) == [x.replace("\u202f", " ").replace("\u00a0", " ") for x in r["l"]]


def test_la_duree_du_contrat_change_les_barres():
    h = js("return P.html(vue(false, { corrections: { x: { duree_ferme: 1 } } }));")
    assert "1 an<" in h and "3 ans" not in h[:h.index("Les indicateurs")]


def test_la_courbe_a_trois_lignes_et_leur_legende():
    h = js("return P.html(vue(true));")
    c = h[h.index("g-cumul"):]
    assert [c.count(f'class="t-{k}"') for k in ("sans", "normal", "optimiste")] == [1, 1, 1] and "Sans ACC, <b" in c and "Optimiste, <b" in c


def test_sans_reponse_connue_rien_ne_se_dit():
    assert "d'accord sur" not in js("return P.html(vue(false));")
