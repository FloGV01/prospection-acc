"""L'écran du BP : le bonus de l'ACC d'abord, d'où il vient, puis les indicateurs du projet. Ni prêt ni apport. Chiffres inventés."""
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
    assert h.count('class="g-chiffre"') == 2 and h.index("Le bonus de l'ACC, par an") < h.index("D'où il vient, en normal") < h.index("g-chiffre") and "Enregistrer en Excel" in h
    assert "Année par année" not in h and "Ce qui change tout" not in h


def test_les_indicateurs_ont_leur_nom_de_metier():
    """En service : le bonus seul. Neuve : le projet entier, avec et sans l'opération."""
    neuve, service = js("return P.html(vue(true));"), js("return P.html(vue(false));")
    for h, noms in ((neuve, ("Investissement", "VAN, sur 20 ans", "TRI du projet", "ROI, temps de retour", "Coût de production", "VAN du bonus", "Prix minimum aux voisins")), (service, ("VAN du bonus", "Prix minimum aux voisins"))):
        assert all(f">{n}" in h for n in noms), noms
    assert not re.search("TRI|ROI|Coût de production|VAN, sur", service) and "L'investissement de départ ne change pas." in service and "Sans : " in neuve


def test_ni_pret_ni_apport_nulle_part():
    """Florent, 31/12/2026 : « On reste en BP projet. Pas de Equity pour le moment. »"""
    for neuve in ("true", "false"):
        h = js(f"const x = vue({neuve}, {{ ouverts: ['complet'] }}); return P.html(x) + P.cles(x) + R('plan').reglages({{ ...x, ouverts: x.liste.map(r => r.groupe) }});")
        assert not re.search(r"\bprêt\b|apport\b|DSCR|emprunt|annuité|valeur comptable|au propriétaire", h, re.I), re.search(r".{40}(\bprêt\b|apport\b|DSCR|emprunt|annuité|valeur comptable|au propriétaire).{20}", h, re.I)


def test_une_centrale_neuve_ou_en_service_se_choisit():
    c = js("return P.centrale(vue(true));")
    assert 'data-support="0"' in c and 'data-neuve="1"' in c and 'data-support="0"' not in js("return P.centrale(vue(false));") and "data-neuve" not in js("return P.html(vue(true));")


def test_le_detail_n_est_calcule_que_deplie():
    assert js("let n = 0; const x = vue(true); const f = x.effets; x.effets = () => { n++; return f(); }; P.html(x); const a = n; P.html({ ...x, ouverts: ['complet'] }); return [a, n > 0];") == "0,true"
    h = js("return P.html(vue(true, { ouverts: ['complet'] }));")
    for t in ("Les trois scénarios", "Ce qui peut arriver", "Ce qui change tout", "Année par année", "Sans ACC", "Normal", "Optimiste"):
        assert t in h, t
    assert h.count('<th scope="row">20') >= 20
    h = js("return P.html(vue(false, { ouverts: ['complet'] }));")
    assert h.count('<th scope="row">20') == 3 and "Les deux scénarios" in h and "VAN du bonus" in h      # le contrat seulement : après, plus de bonus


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
    for cle, mot in (("vente", "prix de vente"), ("date", "date de mise en service")):
        h = js("return P.html(vue(false, { manque: [v.k], etude: null, d: null, liste: [], etat: { neuve: false, support: 0 } }));", k=cle)
        assert mot in h and "g-chiffre" not in h and "Enregistrer en Excel" not in h and "data-bp=" not in h, cle
        assert {"vente": 'data-z="p-vente"', "date": 'data-z="g-date"'}[cle] in h, cle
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
    h = js("return R('plan').reglages(vue(true, { ouverts: ['Impôt'], corrections: { x: { is_normal: 24.2 } } }));")
    assert 'data-bp="is_normal"' in h and 'value="24,2"' in h and "bpDepart" in h
    assert "data-bp=" not in js("return P.html(vue(true, { ouverts: ['complet', 'Impôt'] }));")      # les résultats se lisent, ils ne se saisissent pas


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


def bonus(h):
    """Les valeurs écrites, dans l'ordre : normal, optimiste, vendu, touché sans, frais, bonus."""
    return re.findall(r'<b class="nb ?[a-z]*">([^<]+)</b>', h[h.index("Le bonus de l'ACC"):h.index("d'accord")])


def test_le_bonus_dit_ses_prix_et_son_gain():
    h = js(f"return P.html(vue(false, {{ {PRIX} }}));")
    assert "Hiver 108 €, été 60 € par MWh" in h and "Hiver 115 €, été 64 € par MWh" in h and "3 ans de contrat" in h and len(bonus(h)) == 6
    assert "1</span> d'accord sur <span" in h and 'data-v="recruter"' in h


def test_le_bp_se_lit_seulement():
    """Les réponses et les prix se règlent dans Prospect, la durée et les frais dans Paramètres : aucun doublon."""
    h = js(f"return P.html(vue(false, {{ {PRIX}, ouverts: ['complet'] }}));")
    assert "data-etat=" not in h and "data-saison=" not in h and "<input" not in h and "bpDuree" not in h


def test_le_bonus_est_le_calcul_des_comptes():
    r = json.loads(js(f"const x = vue(false, {{ {PRIX} }}), K = R('calculs'), m = (e, f) => e.avec.annees.slice(0, 3).reduce((t, a, i) => t + f(a, e.sans.annees[i]), 0) / 3, g = (a, s) => a.ebe - s.ebe, {{ normal: n, optimiste: o }} = x.etude; return JSON.stringify({{ h: P.html(x), l: [m(n, g), m(o, g), m(n, a => a.ventes_acc), -m(n, a => a.renonce), -m(n, a => a.charges_acc), m(n, g)], dit: [m(n, g), m(o, g), m(n, a => a.ventes_acc), -m(n, a => a.renonce), -m(n, a => a.charges_acc), m(n, g)].map(K.euro) }});"))
    propre = lambda x: x.replace("\u202f", " ").replace("\u00a0", " ")
    vus = [propre(x) for x in bonus(propre(r["h"]))]
    assert [v.lstrip("+") for v in vus] == [propre(x).lstrip("+") for x in r["dit"]]
    assert r["l"][2] + r["l"][3] + r["l"][4] == __import__("pytest").approx(r["l"][5])      # les trois lignes font le bonus


def test_la_duree_du_contrat_change_le_bonus():
    h = js("return P.html(vue(false, { corrections: { x: { duree_ferme: 1 } } }));")
    assert "1 an de contrat" in h and "3 ans" not in h
    assert "sur 1 an, la durée étudiée" in js("return P.html(vue(false, { corrections: { x: { duree: 1 } } }));")


def test_sans_reponse_connue_rien_ne_se_dit():
    assert "d'accord sur" not in js("return P.html(vue(false));")


def test_sans_voisin_retenu_le_bp_le_dit():
    """Une centrale déjà payée n'a rien d'autre à montrer ; une neuve montre encore son projet."""
    corps = "const d = { ...F.exemple(%s), voisins: [], partage: () => ({}) }, x = vue(%s), h = x.hyp; return P.html({ ...x, d, etude: F.etudier(d, h, [...v.l, ...F.liste(v.f, d)], v.f) });"
    service, neuve = js(corps % ("false", "false")), js(corps % ("true", "true"))
    assert "Pas de bonus pour l'instant" in service and "Tout voir" not in service and "Excel" not in service and "g-chiffre" not in service
    assert "Pas de bonus pour l'instant" in neuve and "TRI du projet" in neuve and "Tout voir" in neuve and "Le projet, sans ACC" in neuve and "Sans : " not in neuve and "Prix minimum" not in neuve


def test_une_part_a_zero_montre_encore_l_optimiste():
    """Des voisins retenus, mais comptés à 0 : « Aucun voisin retenu » était faux et cachait l'optimiste."""
    h = js("return P.html(vue(false, { corrections: { x: { part: 0 } } }));")
    assert "Pas de bonus" not in h and "Optimiste" in h


def test_une_neuve_parmi_ses_centrales_se_dit():
    h = js("const x = vue(false); for (const s of ['normal', 'optimiste']) for (const c of ['sans', 'avec']) x.etude[s][c].investissement = 370500; return P.html(x);")
    assert "370 500 € à investir" in h and "ne change pas" not in h
