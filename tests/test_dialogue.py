"""Les questions à Claude, dans un faux navigateur : quels chiffres il a le droit de citer."""
import json
import subprocess

from prospection import config

APP = config.RACINE / "app"
FAUX = """
global.Outils = { esc: x => String(x) }; global.Calculs = require(APP + 'calculs.js'); global.Schemas = require(APP + 'schemas.js');
const ecoute = {}; global.document = { addEventListener: (n, f) => { ecoute[n] = f; } };
let connu, avant; global.Assistant = { references: () => ({}), figer: a => a, faitsZone: () => 'FAITS', faitsCentrale: () => 'FAITS', outils: () => [],
  consigneQuestion: (f, q, a) => { avant = a; return q; }, nettoyerQuestion: (r, lu) => { connu = lu; return { reponse: r.reponse, a_verifier: [], retires: 0 }; } };
const app = { faits: {}, affinages: {}, prix: {}, limites: { tools: true }, sample: { json: async () => ({ reponse: ['Il reste 340 MWh.'] }) }, fiche: { direAnalyse() {} }, zone: { bilan: async () => ({}), dessiner() {} } };
const D = new Function('Outils', 'Schemas', 'Assistant', 'document', require('fs').readFileSync(APP + 'dialogue.js', 'utf8') + ';return Dialogue;')(Outils, Schemas, Assistant, document)(app);
let sujet = 'p'; const poser = async q => { const champ = { value: q }; ecoute.submit({ preventDefault() {}, target: { matches: () => true, closest: () => ({ dataset: { sujet } }), elements: { q: champ } } }); await new Promise(r => setTimeout(r, 5)); return { connu, avant }; };
"""


def js(corps):
    r = subprocess.run(["node", "-e", f"const APP = {json.dumps(str(APP) + '/')};" + FAUX + f"(async () => {{ {corps} }})().then(r => process.stdout.write(JSON.stringify(r)))"],
                       capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_un_chiffre_de_la_question_n_est_pas_un_chiffre_de_l_app():
    assert js("return poser('Je peux gagner 87 654 € par an ?');") == {"connu": "FAITS", "avant": []}


def test_reponse_d_avant_oubliee_apres_une_correction():
    suite, corrige = js("await poser('Un ?'); const suite = await poser('Deux ?'); app.faits = { a: { kwh_an: 5 } }; return [suite, await poser('Trois ?')];")
    assert "340 MWh" in suite["connu"] and len(suite["avant"]) == 1
    assert corrige == {"connu": "FAITS", "avant": []}


def test_reponse_d_avant_oubliee_quand_le_cercle_du_projet_change():
    r = js("app.projet = 'P1'; app.projets = { P1: { choix: {}, prix: {}, cercle: null } }; await poser('Un ?'); app.projets.P1.cercle = { x: .1 }; return poser('Deux ?');")
    assert r == {"connu": "FAITS", "avant": []}


def test_claude_explique_une_proposition_avec_les_chiffres_de_l_app():
    """Les chiffres de la proposition ne sont pas dans la fiche : l'app les donne, Claude peut donc les citer."""
    r = js("D.expliquer('p', 'Vaut-il le coup ?', 'Gain : 100 € devient 900 €'); await new Promise(r => setTimeout(r, 5)); const un = connu; D.expliquer('p', 'Vaut-il le coup ?', 'Gain : 100 € devient 950 €'); await new Promise(r => setTimeout(r, 5)); return [un, connu, D.bloc('p', '').split('echange').length - 1];")
    assert "devient 900 €" in r[0] and "devient 950 €" in r[1] and r[2] == 1


def test_les_questions_sur_une_zone_ne_suivent_pas_dans_une_autre():
    ici, la, retour = js("const bloc = () => D.bloc('zone', 'x'), demander = async q => { const champ = { value: q }; ecoute.submit({ preventDefault() {}, target: { matches: () => true, closest: () => ({ dataset: { sujet: 'zone' } }), elements: { q: champ } } }); await new Promise(r => setTimeout(r, 5)); };"
                       "app.zoneOuverte = '240100883'; await demander('Par où commencer ?'); const ici = bloc(); app.zoneOuverte = '240100610'; const la = bloc(); app.zoneOuverte = '240100883'; return [ici, la, bloc()];")
    assert "Par où commencer" in ici and "Par où commencer" not in la and "Par où commencer" in retour


def test_une_reponse_sur_la_zone_vieillit_quand_une_centrale_est_ecartee():
    zone, seule = (js("sujet = '%s'; await poser('Un ?'); app.tri = { q: 'ecartee' }; return poser('Deux ?');" % s) for s in ("zone", "p"))
    assert zone == {"connu": "FAITS", "avant": []}
    assert "340 MWh" in seule["connu"], "une question sur une autre centrale garde sa suite"
