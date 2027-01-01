"""La carte de France dans l'app : trier, filtrer, dire l'état d'une centrale, créer son projet."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(expression, **v):
    charge = "".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in (("F", "france.js"), ("A", "affinage.js")))
    code = charge + f"const v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify((() => {{ return {expression} }})() ?? null))"
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


DEP = {"communes": {"01047": ["Blyes", "240100883", 789.1, 630.2, 110586, True], "01999": ["Évosges", "240100883", 800.0, 620.0, None, True], "01500": ["Seule", None, None, None, 50, False]},
       "epcis": {"240100883": "CC de la Plaine de l'Ain"},
       "lignes": [["17W3", None, "01999", 200, 2020, 220, "registre", None, "inconnu"], ["17W1", "CENTRALE DES ESSAIS", "01047", 9000, 2020, 9500, "registre", 9500, "ok"],
                  ["17W6", "SEM DES PLAINES", "01047", 300, 2020, 300, "registre", None, "hors_enedis"], ["17W2", None, "01047", 100, None, 110, "estimé", 110, "ok"],
                  ["17W8", None, "01047", 2540, 2022, 3156, "estimé", None, "sans_injection"], ["17W7", None, "01047", 12000, None, 13000, "registre", None, "rte"], ["17W5", "SARL DU TOIT", "01500", 5000, 2021, 5500, "registre", 50, "ok"]]}


def ids(filtre="{}"):
    return js(f"F.trier(F.lire(v.d), {filtre}).map(l => l.id)", d=DEP)


def test_les_meilleures_d_abord_puis_inconnues_puis_hors_enedis():
    assert ids() == ["17W1", "17W2", "17W5", "17W8", "17W3", "17W6", "17W7"]


def test_une_ligne_connait_sa_commune_et_son_intercommunalite():
    l = js("F.lire(v.d)[1]", d=DEP)
    assert (l["commune"], l["epci"], l["interco"], l["autour"], l["mwh"], l["potentiel"]) == ("Blyes", "240100883", "CC de la Plaine de l'Ain", 110586, 9500, 9500)


@pytest.mark.parametrize("filtre, attendu", [
    ("{max_kw: 5000}", ["17W2", "17W8", "17W3", "17W6"]),      # 5 000 kW pile : hors plafond, la règle dit « moins de 5 MW »
    ("{min_kw: 5000}", ["17W1", "17W5", "17W7"]), ("{commune: 'evos'}", ["17W3"]), ("{commune: 'ESSAIS'}", ["17W1"]), ("{commune: 'zzz'}", []), ("{insee: ['01999']}", ["17W3"])])
def test_les_filtres(filtre, attendu):
    assert ids(filtre) == attendu


def test_l_etat_se_dit_sans_dire_ineligible_a_tort():
    dit = js("Object.fromEntries(F.lire(v.d).map(l => [l.id, F.mention(l, 5000)]))", d=DEP)
    assert dit["17W6"] == "Hors Enedis, non étudiée" and dit["17W7"] == "Réseau de transport : inéligible"
    assert dit["17W3"] == "Consommation autour inconnue" and dit["17W2"] == "" and "5 MW" in dit["17W1"] and "5 MW" in dit["17W5"]
    assert dit["17W8"].startswith("Aucune injection au registre")
    assert not [d for i, d in dit.items() if i != "17W7" and "inéligible" in d]


def test_un_total_incomplet_ou_un_surplus_se_disent():
    l = js("F.lire(v.d).map(l => ({ id: l.id, plus: F.auMoins(l), surplus: F.surplus(l, 700) }))", d=DEP | {"lignes": DEP["lignes"] + [["17WC", None, "01047", 200000, 2020, 111000, "registre", 110586, "ok"]]})
    l = {x["id"]: x for x in l}
    assert l["17WC"] == {"id": "17WC", "plus": True, "surplus": True}      # plafonné par une consommation incomplète, et 555 kWh par kW
    assert l["17W1"] == {"id": "17W1", "plus": False, "surplus": False} and l["17W5"]["plus"] is False and l["17W2"]["surplus"] is False


def test_cinq_classes_de_couleur():
    c = js("F.classes(v.n)", n=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    assert c == [20, 40, 60, 80, 100] and js("[1, 20, 21, 100].map(n => F.classe(n, v.c))", c=c) == [0, 0, 1, 4]
    assert js("F.classes([7, 7])") == [7] and js("F.classes([])") == []


# Un seul geste : « Créer un projet »

@pytest.mark.parametrize("ligne, v, attendu", [
    ("17W1", {}, "creer"), ("17W1", {"projet": "Pabcd1234"}, "attendre"),      # sa zone n'est pas prête
    ("17W1", {"zone": True, "connue": True}, "creer"), ("17W1", {"zone": True, "connue": True, "projet": "Pabcd1234"}, "ouvrir"),
    ("17W1", {"zone": True}, "absente"), ("17W1", {"zone": True, "projet": "Pabcd1234"}, "absente"),
    ("17W5", {}, "isolee"), ("17W6", {}, ""), ("17W7", {}, "")])      # sans intercommunalité, hors Enedis, réseau de transport
def test_un_seul_geste_par_centrale(ligne, v, attendu):
    assert js("F.geste(F.lire(v.d).find(l => l.id === v.l), v.v)", d=DEP, l=ligne, v={"zone": False, "connue": False, "projet": None} | v) == attendu


def test_une_ancienne_demande_d_etude_ne_gene_rien():
    """Avant le 30/12/2026, la carte de France écrivait des lignes z_ : une copie gardée sur un appareil peut en contenir."""
    r = js("A.depuisLignes(v.l)", l={"z_240100883_demande": {"valeur": {"centrales": ["17W1"], "nom": "CC"}}, "f_a_nom": {"valeur": "Garage"}})
    assert r["faits"] == {"a": {"nom": "Garage"}} and r["affinages"] == r["projets"] == {} and "demandes" not in r


# L'écran

def test_aucun_euro_et_estime_toujours_ecrit():
    code = (APP / "france.js").read_text() + (APP / "carte-france.js").read_text()
    assert "€" not in code and "euro(" not in code and "estimé" in code and "—" not in code
    assert not re.search(r"fetch\(", (APP / "france.js").read_text())


FAUX = """
const APP = %s, v = JSON.parse(require('fs').readFileSync(0));
const faux = () => ({ h: '', value: '', dataset: {}, style: {}, hidden: false, clientWidth: 0, clientHeight: 0, textContent: '', classList: { add() {}, remove() {}, toggle() {} }, addEventListener() {}, setAttribute() {}, focus() {}, querySelector: () => null });
const el = {}, K = require(APP + 'calculs.js'), F = require(APP + 'france.js'), J = require(APP + 'projets.js'), A = require(APP + 'affinage.js');
const Outils = { $: s => el[s] ||= faux(), $$: () => [], esc: s => String(s).replace(/</g, '&lt;').replace(/"/g, '&quot;'), ico: n => `[${n}]`, mobile: { matches: false }, remplacer: (e, h) => { e.h = h; }, ENREGISTRE: { envoi: 'Enregistrement…' } };
const lignes = { ...v.lignes }, va = [], app = { zonesEtudiees: v.zones, centrales: v.centrales.map(id => ({ id })), ou: () => null, corrections: { etat: () => v.etat, ecrire: l => { for (const [k, d] of Object.entries(l)) if (!A.ligneValide(k, d)) throw new Error(k); Object.assign(lignes, l); lire(); f.dessiner(); } } };
const lire = () => Object.assign(app, A.depuisLignes(lignes)); lire();
const index = { registre: '2026-11-30', annee: 2024, rayon_km: 3, plafond_kw: 5000, surplus_kwh_par_kw: 700, departements: [{ code: '01', nom: 'Ain', d: 'M0 0L9 9', etudiables: 5 }] };
const f = new Function('Outils', 'Calculs', 'France', 'Projets', 'document', 'ResizeObserver', require('fs').readFileSync(APP + 'carte-france.js', 'utf8') + ';return CarteFrance')(Outils, K, F, J, { body: faux() }, class { observe() {} })(app, { lireFichier: async n => n.endsWith('index.json') ? index : v.d, ouvrirPanneau() {}, visible: () => 0, revenir() {}, ouvrirProjet: (...x) => va.push(x), voirProjets: () => va.push('projets') });
const vu = () => el['#fr-contenu'].h, souffle = () => new Promise(r => setTimeout(r)), geste = (quoi, dataset = {}) => f.actions[quoi]({ dataset });
""" % json.dumps(str(APP) + "/")
PRETE, UNE = [{"epci": "240100883", "nom": "Plaine de l'Ain"}], [["17W1", "CENTRALE DES ESSAIS", "01047", 900, 2020, 950, "registre", 950, "ok"]]


def carte(corps, zones=(), centrales=(), lignes=None, etat="ok"):
    code = FAUX + f"(async () => {{ geste('france'); await souffle(); const pays = vu(); geste('france-departement', {{ dep: '01' }}); await souffle(); geste('france-deplier', {{ centrale: '17W1' }}); {corps} }})().then(r => process.stdout.write(JSON.stringify(r).replace(/[\\u202f\\u00a0]/g, ' ')))"
    r = subprocess.run(["node", "-e", code], input=json.dumps({"d": DEP | {"lignes": UNE}, "zones": list(zones), "centrales": list(centrales), "lignes": lignes or {}, "etat": etat}), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def texte(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).strip()


def test_sans_zone_prete_le_projet_se_cree_et_attend():
    avant, apres, projets, va = carte("const avant = vu(); geste('france-creer'); geste('france-creer'); return [avant, vu(), app.projets, va];")
    assert "Créer un projet" in avant and "Zone à préparer avec Claude : CC de la Plaine de l'Ain." in texte(avant) and "Demander" not in avant and "fiche" not in avant
    assert "Projet créé." in texte(apres) and "Voir mes projets" in apres and "Créer un projet" not in apres and "[signet]" in apres and "[signet]" not in avant
    p, = projets.values()      # un double clic n'en crée pas deux
    assert (p["nom"], p["centrale"], p["zone"], p["etape"], p["lieu"]) == ("Centrale des Essais", "17W1", "240100883", "idee", "Blyes, CC de la Plaine de l'Ain")
    assert va == []


def test_dans_une_zone_prete_le_projet_s_ouvre_tout_de_suite():
    travail = {"p_17W1_vente": {"valeur": 80}, "c_17W1_aaa": {"valeur": {"etat": "retire"}}, "b_17W1_montage": {"valeur": 4000}, "h_17W1_bbb": {"valeur": 250}, "h_17W1_aaa": {"valeur": 0}}
    avant, projets, va = carte("const avant = vu(); geste('france-creer'); return [avant, app.projets, va];", zones=PRETE, centrales=["17W1"], lignes=travail)
    assert "Créer un projet" in avant and "Zone prête : Plaine de l'Ain." in texte(avant) and 'data-id="17W1"' in avant and "Ouvrir sa fiche" in avant
    (cle, p), = projets.items()
    assert va == [["240100883", "17W1", cle]] and p["lieu"] == ""
    assert p["prix"] == {"vente": 80} and p["choix"] == {"aaa": {"etat": "retire"}} and p["bp"] == {"montage": 4000} and p["tailles"] == {"bbb": 250, "aaa": 0}      # comme depuis la fiche


def test_un_projet_deja_cree_s_ouvre_au_lieu_d_etre_refait():
    siennes = {"j_Pabcd1234_nom": {"valeur": "Mon <projet>"}, "j_Pabcd1234_centrale": {"valeur": "17W1"}, "j_Pabcd1234_zone": {"valeur": "240100883"}}
    h = carte("return vu();", zones=PRETE, centrales=["17W1"], lignes=siennes)
    assert 'data-id="17W1" data-projet="Pabcd1234"' in h and "Ouvrir le projet" in h and "Mon &lt;projet>" in h and "Créer un projet" not in h
    assert "Créer un projet" in carte("return vu();", zones=PRETE, centrales=["17W1"], lignes=siennes | {"j_Pabcd1234_archive": {"valeur": True}})


def test_la_carte_dit_quand_le_projet_n_est_pas_encore_enregistre():
    corps = "geste('france-creer'); return vu();"
    assert "Enregistrement…" in carte(corps, etat="envoi") and "Enregistrement…" not in carte(corps)


def test_les_projets_en_attente_se_retrouvent_dans_projets():
    pays, va = carte("geste('france-creer'); await new Promise(r => setTimeout(r, 550)); geste('france-projets'); geste('france'); await souffle(); return [pays, va];")
    assert va == ["projets"] and "tude demandée" not in pays and "prépare les études" not in pays


def test_un_double_clic_sur_creer_ne_quitte_pas_la_carte():
    """Le second clic tombe sur « Voir mes projets », qui vient de prendre la place du bouton."""
    assert carte("geste('france-creer'); geste('france-projets'); return [va, vu().includes('Projet créé.')];") == [[], True]


def test_une_centrale_absente_dit_que_son_projet_existe():
    siennes = {"j_Pabcd1234_nom": {"valeur": "Mon <projet>"}, "j_Pabcd1234_centrale": {"valeur": "17W1"}, "j_Pabcd1234_zone": {"valeur": "240100883"}}
    avec, sans = carte("return vu();", zones=PRETE, lignes=siennes), carte("return vu();", zones=PRETE)
    assert "absente de ses données" in avec and "Le projet « Mon &lt;projet> » est gardé." in avec
    assert "absente de ses données" in sans and "est gardé" not in sans


def test_ouvrir_une_centrale_introuvable_le_dit():
    t = (APP / "app.js").read_text().split("function viserBut(", 1)[1].split("\n", 1)[0]
    assert "if (!c) return introuvable(id);" in t
    a = (APP / "app.js").read_text()
    corps = a.split("let perdue = false;\n", 1)[1].split("\n", 1)[0]
    code = "let dit = [], perdue = false; const zone = { nom: 'Ain' }, direZone = t => dit.push(t);" + corps + ";introuvable(undefined); retrouver(); introuvable('x'); retrouver(); retrouver(); process.stdout.write(JSON.stringify(dit))"
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["Centrale introuvable dans les données de Ain.", ""]      # effacé dès qu'une centrale s'ouvre, une seule fois
    assert "retrouver();" in a.split("function ouvrir(c, projet = null) {", 1)[1].split("\n}", 1)[0]


def test_la_liste_dit_ce_que_son_nombre_compte():
    """Titre : le réseau Enedis. Liste : une puissance, tous réseaux. Deux nombres différents, chacun avec ses mots."""
    dit = lambda etats, taille: js("F.compte(v.l, v.t)", l=[{"etat": e} for e in etats], t=taille)
    assert dit(["ok", "ok", "hors_enedis", "rte"], "plafond") == "de moins de 5 MW, dont 2 hors réseau Enedis"
    assert dit(["ok"], "plafond") == "de moins de 5 MW" and dit(["ok"], "toutes") == "" and dit(["hors_enedis"], "toutes") == "dont 1 hors réseau Enedis"
