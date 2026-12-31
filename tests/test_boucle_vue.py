"""L'écran d'une boucle à plusieurs producteurs. Chiffres et noms inventés."""
import json
import re
import subprocess

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()
P = [{"id": "A", "nom": "Hangar <Un>", "kw": 1000, "total_kwh": 210_000, "part": .7, "proprietaire": "A", "euros": [2000, 4000, 6000]},
     {"id": "B", "nom": "Hangar Deux", "kw": 500, "total_kwh": 90_000, "part": .3, "proprietaire": "B", "euros": [-1500, -900, 200]}]


def js(corps, **v):
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), V = R('boucle-vue'), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(String((() => {{ {corps} }})()).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def texte(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).strip()


def html(**v):
    return js("return V.html(v);", **({"projet": True, "producteurs": [], "hors": [], "absents": [], "engagees": {}, "choix": [], "ouvert": False} | v))


def test_sans_projet_on_propose_d_en_creer_un():
    h = html(projet=False)
    assert 'data-fiche="projetNeuf"' in h and "boucleOuvrir" not in h and ">Créer un projet</button>" in h and "nregistre" not in h


def test_chaque_producteur_montre_son_gain():
    """Jamais seulement le total : celui qui perd se voit, en rouge."""
    h = html(producteurs=P)
    assert "Hangar &lt;Un&gt;" in h and "+4 000 €" in h and "neg" in h and "−900 €" in h
    assert h.count('data-fiche="boucleRetirer"') == 1 and 'data-cle="B"' in h      # la centrale du projet ne se retire pas
    assert 'data-id="B"' in h and "210 MWh" in h


def test_un_prix_inconnu_se_demande():
    h = html(producteurs=[P[0], P[1] | {"euros": None}])
    assert "Prix à demander" in h and 'data-de="B"' in h


def test_le_meme_proprietaire_se_dit():
    assert "Même propriétaire que Hangar <Un>" in texte(html(producteurs=[P[0], P[1] | {"proprietaire": "A"}])).replace("&lt;", "<").replace("&gt;", ">")


def test_hors_du_calcul_avec_la_raison():
    t = texte(html(producteurs=P, hors=[{"id": "C", "nom": "Toit Trois", "raison": "Trop loin des autres producteurs"}], absents=[{"id": "D", "nom": "une autre centrale"}], engagees={"B": ["Boucle Nord"]}))
    assert "Toit Trois" in t and "Trop loin" in t and "Boucle Nord" in t and "une autre centrale" in t


def test_les_centrales_proposees():
    choix = [{"id": f"X{i}", "nom": f"Toit {i}", "commune": "Ici", "kw": 100, "km": i / 10, "raison": None if i < 8 else "Trop loin"} for i in range(12)]
    h = html(producteurs=P[:1], choix=choix, ouvert=True)
    assert h.count('data-fiche="boucleAjouter"') == 5 and "3 autres possibles" in texte(h) and "Trop loin" in h
    assert html(producteurs=P[:1], choix=choix, ouvert=True, tout=True).count('data-fiche="boucleAjouter"') == 8
    assert "Aucune centrale" in html(producteurs=P[:1], choix=choix[8:], ouvert=True)


def test_un_producteur_absent_se_cree_depuis_la_liste():
    assert 'data-fiche="boucleNeuve"' in html(producteurs=P[:1], ouvert=True) and "boucleNeuve" not in html(producteurs=P[:1])


def test_les_reglages_d_un_producteur_ajoute():
    h = js("return V.reglages(v.p, v.l, v.o);", p=P[1], l=P, o={"vente": 82.5, "complement": None, "concerne": True, "indice": "environ 90"})
    assert 'data-boucle="vente"' in h and 'value="82,5"' in h and h.count('data-fiche="boucleComplement"') == 3 and "Pas confirmé" in h and "Perdu" in h
    assert '<option value="B">À part' in h and "Même que Hangar &lt;Un&gt;" in h
    assert "boucleComplement" not in js("return V.reglages(v.p, v.l, v.o);", p=P[1], l=P, o={"concerne": False, "indice": ""})


# ---------- Le plan complet d'une boucle ----------

BOUCLE = ("const F = R('finance'), C = R('plan-complet'), voisins = F.exemple(true).voisins, ps = ['A', 'B'].map((id, i) => ({ id, nom: 'Centrale ' + id, ...F.exemple(false), voisins, proprietaire: v.meme ? 'A' : id, kw: i ? 500 : 1000, kwh_an: i ? 550000 : 1100000, vente: i ? 40 : 88 }));"
          "ps.forEach(p => Object.assign(p, { producteurs: ps.map(q => ({ id: q.id, vente: q.vente, fin: q.fin, garde: q.garde })), fractions: k => ({ A: Object.fromEntries(k.map(x => [x, .7])), B: Object.fromEntries(k.map(x => [x, .3])) }) }));"
          "const x = F.hypotheses(ps, v.l, v.f, {}), e = F.etudierBoucle(ps, x, v.f), vue = qui => { const p = e.proprietaires.find(p => p.id === qui) || e.proprietaires[0]; return { manque: [], d: ps[0], etat: {}, etude: p, effets: () => F.effetsBoucle(ps, x, v.f, p.id), liste: [], hyp: x[0].hyp, corrections: {}, id: p.id, portee: p.id, ouverts: v.o || [], excel: true, boucle: { ...e, qui } }; };")


def plan(qui, **v):
    return js(BOUCLE + f"return C.html(vue('{qui}'));", l=CFG["bp"]["reglages"], f=CFG["finance"], **v)


def test_un_plan_par_proprietaire_et_le_total():
    a, total = plan("A"), plan("total")
    assert "Toute la boucle" in a and 'data-boucle="qui"' in a and "Enregistrer en Excel" in a
    assert "Centrale A" in texte(total) and "Centrale B" in texte(total) and "bpcExcel" not in total
    assert "y perd" in texte(a) and "y perd" in texte(total)      # A perd : dit partout


def test_un_seul_plan_pour_deux_centrales_du_meme_proprietaire():
    t = texte(plan("A", meme=True, o=["complet"]))
    assert "2 centrales" in t and "impôt calculé une fois" in t and "undefined" not in t and "NaN" not in t


def test_les_faits_pour_claude_disent_qui_perd():
    code = ("const A = R('affinage'), An = R('analyse'); const e = { producteurs: v.p, proprietaires: v.p.map(p => ({ ...p, ids: [p.id] })), taxe: 'partie', hors: [], cas: [{ ecos: v.p.map(() => ({ commission: 15 })) }], duree: 3, rangs: [], euros: { prod: [500, 3100, 6200], conso: null }, total_kwh: 300000, autoconsommation: .2, nombre: 0, plancher: null, prix_donnes: {}, centrale: { kwh_an: 1650000 } };"
            "return An.faits(A.vue({ nom: 'Hangar', commune: 'Ici', kw: 1000, kwh_an: 1100000, localisation: 'adresse', contrat: 'x', acc: 'oui', plancher: { source: 's', prix: null }, derogations: {}, alertes: [], voisins: [], confiance: 'B', origine_production: 'registre' }, e, null));")
    t = js(code, p=[p | {"plancher": [80, 90, 100]} for p in P])
    assert "2 producteurs" in t and "Hangar Deux" in t and "perte de 900 €" in t and "1 650 MWh" in t and "moins de 1 MW" in t


# ---------- Les mots et l'optimum d'une boucle ----------

def optimum(**o):
    r = {"etat": "trouve", "total_kwh": 900_000, "autoconsommation": .9, "gain_prod": 5_000, "gain_voisins": 11_000, "cas": "perdu", "dehors": [], "proprietaires": [{"id": "A", "nom": "Hangar <Un>", "euros": [0, 3_800, 9_000]}, {"id": "B", "nom": "Hangar Deux", "euros": [0, 1_200, 2_000]}],
         "cles": {"prorata": {"total_kwh": 900_000, "valeur": 20_000}, "fixe": {"total_kwh": 890_000, "valeur": 19_500}, "choisie": None},
         "avant": {"total_kwh": 300_000, "nombre": 12, "gain_prod": -600, "gain_voisins": 2_000}, "groupe": [{"cle": "a", "recu_kwh": 900_000, "prix": 70.4, "gain": 11_000}]}
    return js("return R('optimum-vue').html(v);", etat="trouve", r=r, seuils={"min_voisin": 300, "min_prod": 1000}, plusieurs=True, garde={"kwh": 950_000, "nombre": 2, "de": "B", "champ": "e-comp-1"}, **o)


def test_l_optimum_d_une_boucle_montre_chaque_proprietaire():
    h = optimum()
    t = texte(h)
    assert "Gain des producteurs, ensemble" in t and "Hangar &lt;Un&gt;" in h and "+3 800 €" in t and "+1 200 €" in t
    assert "1 000 € pour chaque propriétaire" in t and "Si les producteurs gardent leur complément" in t
    assert 'data-de="B"' in h and 'data-z="e-comp-1"' in h


def test_l_optimum_pour_claude_dit_chaque_proprietaire():
    t = js("const O = R('optimum'); return O.faits(v.r, x => x.cle, { min_voisin: 300, min_prod: 1000 });", r={
        "total_kwh": 900_000, "autoconsommation": .9, "gain_prod": 5_000, "gain_voisins": 11_000, "cas": "perdu", "groupe": [], "cles": {"fixe": {"total_kwh": 1}, "choisie": None},
        "proprietaires": [{"id": "A", "nom": "Hangar Un", "euros": [0, 3_800, 9_000]}, {"id": "B", "nom": "Hangar Deux", "euros": [0, 1_200, 2_000]}], "avant": {"total_kwh": 1, "nombre": 1, "gain_prod": 0}})
    assert "Hangar Deux : gain de 1 200 €" in t and "pour chaque propriétaire" in t


def test_le_nom_se_dit_avec_l_elision():
    assert js("const K = R('calculs'); return [K.de('Opale'), K.de('Hangar'), K.de('Élan')].join('|');") == "d'Opale|de Hangar|d'Élan"


def test_un_seul_plan_ne_se_lit_pas_dans_un_tiers_d_ecran():
    code = BOUCLE + "return C.cles(vue('A'));"
    un = js(code, l=CFG["bp"]["reglages"], f=CFG["finance"], meme=True)
    deux = js(code, l=CFG["bp"]["reglages"], f=CFG["finance"])
    assert ">Normal<" in un and "Centrale B" in deux


def test_le_prix_se_demande_a_celui_qui_manque():
    h = html(producteurs=[P[0] | {"euros": None, "plancher": [60, 65, 70]}, P[1] | {"euros": None, "plancher": None}])
    assert h.count("Prix à demander") == 1 and 'data-de="B"' in h and "En attente d'un autre prix" in h
    o = js("return R('optimum-vue').html(v);", etat="inconnu", plusieurs=True, manquant={"nom": "Hangar Deux", "de": "B", "champ": "e-vente"})
    assert "Hangar Deux" in o and 'data-de="B"' in o and 'data-z="e-vente"' in o


def test_pres_du_seuil_on_le_dit():
    """Le registre donne parfois une autre puissance que la puissance crête."""
    seuil = {"limite_kw": 5000}
    assert "4,7 MW" in texte(html(producteurs=[P[0] | {"kw": 4200}, P[1]], **seuil)) and "crête" in html(producteurs=[P[0] | {"kw": 4200}, P[1]], **seuil)
    assert "crête" not in html(producteurs=P, **seuil)


def test_l_appel_prepare_parle_de_toute_la_boucle():
    v = {"naf2": "10", "kwh_an": 1000, "source": "mesuré", "confiance": "A", "contrat": {"nom": "x", "paye": [80, 90, 100]}, "couverture": .3, "prix": 70, "distance_m": 400}
    un, deux = js("return ['', [1, 2]].map(p => R('preparation').faits({ kw: 1500, ...(p ? { producteurs: p } : {}) }, v.v, null)).join('|||');", v=v).split("|||")
    assert "- Centrale solaire voisine : 1 500 kW" in un and "- 2 centrales solaires voisines : 1 500 kW en tout" in deux


def test_une_centrale_refusee_a_cause_des_5_mw_dit_comment_la_faire_entrer():
    x = {"id": "C", "nom": "Hangar Trois", "commune": "Blyes", "kw": 3168, "km": .1}
    dit = "Pour rester sous 5 MW, baisse une part dédiée dans Paramètres."
    assert dit in texte(html(ouvert=True, limite_kw=5000, choix=[x | {"raison": "La boucle atteindrait 5 MW"}]))
    assert dit not in texte(html(ouvert=True, limite_kw=5000, choix=[x | {"raison": "Trop loin : 2,4 km"}]))
