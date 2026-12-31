"""L'écran du business plan : la vue simple d'abord, tout le reste en dessous. Chiffres inventés."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
LISTE = config.charger()["bp"]["reglages"]


def js(corps, **v):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), P = require({json.dumps(str(APP / 'plan.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            "const vue = plus => { const corr = v.c || {}, hyp = B.lire(v.l, corr, 'x'); return { manque: [], etude: B.etudier(B.exemple(), hyp, v.l), liste: v.l, hyp, corrections: corr, id: 'x', portee: 'x', ouverts: ['dossier'], su: {}, avis: {}, ...plus }; };"
            f"process.stdout.write(String((() => {{ {corps} }})()).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"l": LISTE} | v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_ce_qui_manque_ferme_le_business_plan():
    h = js("return P.html(vue({ etude: null, manque: [{ qui: 'Martin <b>', cle: 'facture', texte: 'Sa facture', voisin: 'a' }, { qui: 'Le producteur', cle: 'fin', texte: 'La fin de son contrat' }] }));")
    assert "il manque 2 valeurs" in h and "Martin &lt;b&gt;" in h and "Voir un exemple" in h and "g-cumul" not in h
    assert "data-bp=" not in h and 'data-v="parametres"' in h and 'data-z="bp-fin"' in h      # la saisie est dans Paramètres, à un geste


def test_la_vue_simple():
    h = js("return P.html(vue());")
    assert "Avec 12 voisins, la centrale gagne" in h and h.count('class="g-chiffre"') == 4 and "g-cumul" in h and "g-prix" in h
    assert "Tout voir" in h and "Ce qui change tout" not in h and "data-bp=" not in h and "Réglages" not in h


def test_l_exemple_le_dit():
    h = js("return P.html(vue({ exemple: true }));")
    assert "Exemple, chiffres inventés" in h and "Fermer l'exemple" in h and 'data-bp="fin"' not in h


def test_la_vue_complete():
    h = js("return P.html(vue({ ouverts: ['dossier', 'tout'] }));")
    for t in ("Ce qui change tout", "Ce qui peut arriver", "Chaque voisin", "Année par année", "2029", "Voisin 12"):
        assert t in h, t


def test_seul_le_groupe_ouvert_montre_ses_champs():
    h = js("return P.reglages(vue({ ouverts: ['Frais'] }));")
    assert 'data-bp="frais_pct"' in h and 'data-bp="turpe_pct"' not in h      # seul le groupe ouvert montre ses champs
    assert "De 1 à 3, " in h and "Tarifs publics" not in h      # la source complète est dans l'Excel


def test_une_valeur_reglee_se_voit():
    h = js("return P.reglages(vue({ ouverts: ['Risques'] }));", c={"tous": {"impayes": 3}, "x": {"degradation": 1.2}})
    assert re.search(r'data-bp="impayes"[^>]*value=""[^>]*placeholder="3"', h) and re.search(r'data-bp="degradation"[^>]*value="1,2"', h)
    assert "Revenir aux valeurs de départ" in h


@pytest.mark.parametrize("corr", [{}, {"tous": {"impayes": 40}}, {"tous": {"impayes": 100}}])
def test_la_bande_et_la_ligne_ont_la_meme_echelle(corr):
    r = json.loads(js("const e = vue().etude, h = P.cumul(e); return JSON.stringify({ h, e });", c=corr))
    y = lambda s: [float(p.split()[1]) for p in re.findall(r"[ML]([\d.]+ [\d.]+)", s)]
    bande, ligne = (y(d) for d in re.findall(r' d="([^"]+)"', r["h"])[:2])
    zero = float(re.search(r'<line class="zero"[^>]*y1="([\d.]+)"', r["h"]).group(1))
    assert len(ligne) == 4 and len(bande) == 8 and all(0 <= v <= 120 for v in bande + ligne)
    for i, a in enumerate(r["e"]["annees"], 1):
        assert bande[i] <= ligne[i] + .11 and ligne[i] <= bande[7 - i] + .11      # le haut est plus haut à l'écran
        assert (a["cumul"][1] < 0) == (ligne[i] > zero) or abs(ligne[i] - zero) < .2


def test_sans_prix_possible():
    h = js("const e = { ...vue().etude, plancher: 120, plafond: 100 }; return P.html(vue({ etude: e }));")
    assert "Aucun prix ne convient" in h


def test_la_taxe_dit_ce_que_perd_le_voisin():
    h = js("const e = vue().etude; e.scenarios = [{ cle: 'taxe', nom: 'La taxe devient due', cumul: e.cumul[1], base: e.cumul[1], voisin: -900 }]; return P.html(vue({ etude: e, ouverts: ['dossier', 'tout'] }));")
    assert "Un voisin gagne 900 € de moins par an" in re.sub("<[^>]+>", "", h) and "Aucun effet" in h


def test_une_perte_se_dit():
    h = js("return P.html(vue());", c={"tous": {"impayes": 100}})
    assert "perd environ" in h and "pas de prix possible" in h.lower()


def test_les_entrees_du_calcul():
    h = js("return P.html(vue({ ouverts: ['dossier', 'tout'], entrees: { debut: '2027-07', production_kwh: 280000, vente: 80, fin: '2033-05-01', frais_an: 1500 } }));")
    t = re.sub("<[^>]+>", " ", h)
    for x in ("Ce qui entre dans le calcul", "280 MWh", "80 €/MWh", "01/05/2033", "1 500 €", "Voisin 12", "31/12/2028", "juillet"):
        assert x in t, x


def test_les_valeurs_etonnantes_sont_dites():
    h = js("return P.html(vue({ alertes: [{ texte: 'Martin <b> paie 260 €/MWh', voisin: 'a' }, { texte: 'Date passée' }] }));")
    assert "À relire dans tes valeurs" in h and "Martin &lt;b&gt;" in h and h.count('data-fiche="bpVoisin"') == 1
    assert "À relire" not in js("return P.html(vue());")


def test_la_date_de_demarrage_se_regle():
    h = js("return P.dates(vue({ su: { debut: '2027-10-01' }, demarrage: '2027-06' }));")
    assert re.search(r'data-bp="debut"[^>]*value="2027-10-01"', h)
    assert "juin 2027" in js("return P.dates(vue({ demarrage: '2027-06' }));")


def test_le_resultat_passe_avant_les_alertes():
    h = js("return P.html(vue({ alertes: [{ texte: 'Date passée' }] }));")
    assert h.index("par an, sur 3 ans") < h.index("À relire dans tes valeurs") < h.index('id="bp-tout"')


def test_une_piece_qui_manque_mene_au_bon_onglet():
    h = js("return P.html(vue({ etude: null, manque: [{ qui: 'Le producteur', cle: 'courbe', texte: 'Sa courbe' }, { qui: 'Le producteur', cle: 'vente', texte: 'Son prix' }, { qui: 'Les voisins', cle: 'accord', texte: 'Un accord' }] }));")
    assert h.count('data-fiche="onglet"') == 3 and 'data-v="centrale"' in h and 'data-z="p-vente"' in h and 'data-v="recruter"' in h


def test_les_curseurs_disent_l_ecart_avec_l_etude():
    h = js("const d = B.exemple(), hyp = B.lire(v.l, {}, 'x'), a = { prix: 5, marche: 0 }; return P.html(vue({ essai: a, essaye: B.essayer(d, hyp, a) }));")
    assert 'data-essai="prix"' in h and 'data-essai="marche"' in h and h.count('type="range"') == 2
    assert "Revenir à l'étude" in h and "Dans l'étude" in h


def test_sans_essai_en_cours_pas_de_bouton_de_retour():
    h = js("const d = B.exemple(), hyp = B.lire(v.l, {}, 'x'), a = { prix: 0, marche: 0 }; return P.html(vue({ essai: a, essaye: B.essayer(d, hyp, a) }));")
    assert "Revenir à l'étude" not in h and "Bouge un curseur" in h


def test_projet_ouvert_le_reglage_dit_ce_projet():
    assert "Ce projet" in js("return P.reglages(vue({ projet: true }));") and "Ce projet" not in js("return P.reglages(vue());")


def test_le_bouton_pdf_suit_l_etude():
    h = js("return P.html(vue({ pdf: true }));")
    assert 'data-fiche="bpPdf"' in h and "aucun voisin" in h and 'id="bp-enregistre"' in h
    assert "Les curseurs n'y comptent pas" in h      # toujours dit : bouger un curseur ne redessine pas cette phrase
    assert "bpPdf" not in js("return P.html(vue());") and "bpPdf" not in js("return P.html(vue({ pdf: true, etude: null, manque: [{ qui: 'Le producteur', cle: 'fin', texte: 'x' }] }));")
    assert "bpPdf" in js("return P.html(vue({ pdf: true, exemple: true }));")


MANQUE = "etude: null, manque: [{ qui: 'Le producteur', cle: 'fin', texte: 'La fin de son contrat' }]"


@pytest.mark.parametrize("plus", ["", MANQUE, "exemple: true"])
def test_les_reglages_se_modifient_toujours(plus):
    """Avec ou sans étude, sans passer par « Tout voir » ni par l'exemple."""
    ferme, ouvert = (js(f"return P.reglages(vue({{ {plus}{', ' if plus else ''}ouverts: {o} }}));") for o in ("[]", "['Frais', 'Finance']"))
    assert ferme.count("Réglages du calcul") == 1 and 'data-v="Frais"' in ferme and 'data-bp="frais_pct"' not in ferme
    assert 'data-bp="frais_pct"' in ouvert and 'data-bp="impot"' in ouvert


def test_un_voisin_du_calcul_ouvre_sa_fiche():
    e = "entrees: { ...B.exemple(), debut: '2027-06' }, ouverts: ['dossier', 'tout']"
    assert js(f"return P.html(vue({{ {e} }}));").count('data-fiche="bpVoisin"') == 12
    assert 'data-fiche="bpVoisin"' not in js("return P.html(vue({ exemple: true, ouverts: ['dossier', 'tout'] }));")


def test_l_etude_ne_se_fait_pas_passer_pour_un_dossier_de_banque():
    assert "pas un dossier de banque" in js("return P.html(vue());") and "pas un dossier de banque" not in js(f"return P.html(vue({{ {MANQUE} }}));")


def test_le_dossier_strict_tient_en_une_ligne():
    """Un seul plan se voit : celui-ci attend, replié, et dit où il en est."""
    ferme = lambda plus: js(f"return P.html(vue({{ ouverts: []{plus} }}));")
    for plus, mot in ((", etude: null, manque: [{ qui: 'P', cle: 'fin', texte: 'x' }, { qui: 'P', cle: 'ecrit', texte: 'y' }]", "il manque 2 valeurs"), (", etude: null, manque: [{ qui: 'P', cle: 'fin', texte: 'x' }]", "il manque 1 valeur"), ("", "complet"), (", alertes: [{ texte: 'Date passée' }]", "1 point à relire")):
        h = ferme(plus)
        assert mot in h and 'aria-expanded="false"' in h and 'data-v="dossier"' in h and h.count("<button") == 1 and "g-chiffre" not in h, mot
    assert 'aria-expanded="true"' in js("return P.html(vue());")


def test_la_duree_et_la_commission_ont_leur_place_en_haut():
    """Une valeur ne se règle qu'à un seul endroit."""
    h = js("return P.reglages(vue({ ouverts: [...new Set(v.l.map(r => r.groupe))] }));")
    assert 'data-bp="frais_pct"' in h and 'data-bp="duree_ferme"' not in h and 'data-bp="commission"' not in h


@pytest.mark.parametrize("ans, dit", [(1, "sur 1 an"), (3, "sur 3 ans"), (10, "sur 10 ans")])
def test_le_dossier_suit_la_duree_du_contrat(ans, dit):
    h = js("return P.html(vue({ ouverts: ['dossier', 'tout'] }));", c={"x": {"duree_ferme": ans}})
    assert dit in h and not re.search("NaN|undefined|null", h) and len(re.findall(r'<th scope="row">20', h)) == ans


def test_revenir_aux_valeurs_de_depart_ne_touche_pas_l_operation():
    assert js("return P.AILLEURS;") == "duree_ferme,commission", "la fiche les laisse de côté"
