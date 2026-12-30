"""Dépôt daté : chaque correction est une ligne à part, aucune ne se perd. Le tri (tests/test_garde.py) l'utilise aussi."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
FAUX = """
const Depot = require(%s), A = require(%s);
const copie = o => JSON.parse(JSON.stringify(o));
function appareil(memoire = {}, heure = null) {
  const a = { memoire, vues: 0, heure };
  a.d = Depot({ nom: "affinages", valider: A.ligneValide, lire: (k, d) => k in memoire ? copie(memoire[k]) : d, garder: (k, v) => { memoire[k] = copie(v); },
                change: () => { a.vues++; }, delai: () => 5, patience: 20, maintenant: () => a.heure || new Date().toISOString() });
  a.lu = () => A.depuisLignes(a.d.tout());
  return a;
}
function base(docs = {}) {
  const b = { docs, chemins: [], pannes: 0, abonnes: [] };
  const cliche = cache => ({ metadata: { fromCache: cache }, docs: Object.entries(b.docs).map(([id, d]) => ({ id, exists: true, data: () => d })) });
  b.prevenir = (cache = false) => b.abonnes.forEach(f => f(cliche(cache)));
  const ecrire = async (p, id, d) => { await null; if (b.pannes > 0) { b.pannes--; throw { code: "unavailable" }; } b.chemins.push(p); b.docs[id] = d; b.prevenir(); };
  b.db = { doc: p => { const id = p.split("/")[1]; return { set: d => ecrire(p, id, d), get: async () => ({ exists: id in b.docs, data: () => b.docs[id], metadata: {} }) }; },
           collection: () => ({ onSnapshot: (f, erreur) => { b.abonnes.push(f); b.erreur = erreur; setTimeout(() => f(cliche(false)), 1); return () => {}; } }) };
  return b;
}
const pause = (ms = 15) => new Promise(r => setTimeout(r, ms));
(async () => { %s })().then(r => process.stdout.write(JSON.stringify(r)), e => { console.error(e); process.exit(1); });
"""


def js(corps):
    code = FAUX % (json.dumps(str(APP / "depot.js")), json.dumps(str(APP / "affinage.js")), corps)
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_une_correction_se_retrouve_sur_un_autre_appareil():
    r = js("""const b = base(), mac = appareil(), tel = appareil(); mac.d.brancher(b.db); tel.d.brancher(b.db); await pause();
              mac.d.ecrire({ [A.ligne.fait("ab12", "kwh_an")]: { valeur: 5000 }, [A.ligne.choix("17W1", "ab12")]: { valeur: { etat: "refus", qui: "Rue X" } },
                             [A.ligne.ajout("17W1", "x9")]: { valeur: { nom: "Boulanger", kwh_an: 10, naf2: "10" } }, [A.ligne.prix("17W1", "frais_an")]: { valeur: 900 },
                             [A.ligne.implantation("17W1", "position")]: { valeur: { lat: 45.9, lon: 5.3 } } });
              await pause(); return [tel.lu(), mac.d.etat(A.ligne.fait("ab12", "kwh_an")), b.chemins];""")
    assert r[0] == {"faits": {"ab12": {"kwh_an": 5000}}, "affinages": {"17W1": {
        "choix": {"ab12": {"etat": "refus", "qui": "Rue X"}}, "ajoutes": {"x9": {"nom": "Boulanger", "kwh_an": 10, "naf2": "10"}},
        "prix": {"frais_an": 900}}}, "implantations": {"17W1": {"position": {"lat": 45.9, "lon": 5.3}}}, "nouvelles": {}, "suivis": {}, "bp": {}, "projets": {}, "questions": {}, "demandes": {}}
    assert r[1] == "ok" and len(r[2]) == 5 and all(p.replace("affinages/", "").replace("_", "").isalnum() for p in r[2])


def test_deux_appareils_corrigent_deux_voisins_sans_se_perdre():
    r = js("""const b = base(), mac = appareil(), tel = appareil(); mac.d.brancher(b.db); tel.d.brancher(b.db); await pause();
              mac.d.ecrire({ [A.ligne.choix("c", "a")]: { valeur: { etat: "refus" } } }); tel.d.ecrire({ [A.ligne.choix("c", "b")]: { valeur: { etat: "accord" } } });
              await pause(); return [mac.lu(), tel.lu()];""")
    assert r[0] == r[1] and set(r[0]["affinages"]["c"]["choix"]) == {"a", "b"}


def test_la_correction_la_plus_recente_gagne():
    r = js("""const id = A.ligne.fait("a", "kwh_an"), b = base({ [id]: { valeur: 9, le: "2026-12-26T10:00:00.000Z" } }), tel = appareil({}, "2026-12-25T10:00:00.000Z");
              tel.d.ecrire({ [id]: { valeur: 5 } }); tel.d.brancher(b.db); await pause(); return [b.docs[id].valeur, tel.lu().faits.a.kwh_an, b.chemins];""")
    assert r == [9, 9, []]


def test_effacer_une_correction_ne_la_fait_pas_revenir():
    r = js("""const id = A.ligne.fait("a", "nom"), b = base(), mac = appareil(), tel = appareil(); mac.d.brancher(b.db); tel.d.brancher(b.db); await pause();
              mac.d.ecrire({ [id]: { valeur: "X" } }); await pause(); mac.d.ecrire({ [id]: { valeur: null } }); await pause();
              return [mac.lu(), tel.lu(), b.docs[id].valeur];""")
    assert r == [{"faits": {}, "affinages": {}, "implantations": {}, "nouvelles": {}, "suivis": {}, "bp": {}, "projets": {}, "questions": {}, "demandes": {}}] * 2 + [None]


def test_hors_ligne_la_page_rouvre_avec_les_corrections():
    r = js("""const b = base(), mac = appareil(); mac.d.brancher(b.db); await pause(); mac.d.ecrire({ [A.ligne.fait("a", "kwh_an")]: { valeur: 7 } }); await pause();
              const demain = appareil(mac.memoire); return [demain.lu().faits, demain.d.etat(A.ligne.fait("a", "kwh_an"))];""")
    assert r == [{"a": {"kwh_an": 7}}, "attente"]


def test_une_panne_garde_la_correction_puis_l_envoie():
    r = js("""const id = A.ligne.fait("a", "kwh_an"), b = base(), mac = appareil(); mac.d.brancher(b.db); await pause(); b.pannes = 1000;
              mac.d.ecrire({ [id]: { valeur: 7 } }); await pause(40); const avant = [mac.d.etat(id), mac.lu().faits, mac.d.bilan()]; b.pannes = 0; mac.d.reessayer(); await pause();
              return [avant, b.docs[id].valeur, mac.d.bilan()];""")
    assert r == [["panne", {"a": {"kwh_an": 7}}, "panne"], 7, "ok"]


@pytest.mark.parametrize("ident, doc", [("f_a_kwh_an", '{"le": "x"}'), ("n_importe", '{"valeur": 1}'), ("f_a_autre", '{"valeur": 1}'),
                                        ("p_c_inconnu", '{"valeur": 1}'), ("f_a_nom", "3"), ("g_c_autre", '{"valeur": 1}')])
def test_document_invalide_ignore(ident, doc):
    r = js(f"""const b = base({{ {json.dumps(ident)}: {doc}, [A.ligne.fait("b", "nom")]: {{ valeur: "Bon" }} }}), mac = appareil(); mac.d.brancher(b.db); await pause(); return mac.lu();""")
    assert r == {"faits": {"b": {"nom": "Bon"}}, "affinages": {}, "implantations": {}, "nouvelles": {}, "suivis": {}, "bp": {}, "projets": {}, "questions": {}, "demandes": {}}


def test_visiteur_sans_droit_d_ecrire_garde_sur_son_appareil():
    """La base répond « invalid_argument » à qui n'a pas le droit d'écrire, et lui paraît vide."""
    r = js("""const b = base(), v = appareil(); b.db.doc = () => ({ get: async () => ({ exists: false, metadata: {} }), set: async () => { throw { code: "invalid_argument" }; } });
              v.d.brancher(b.db); await pause(); const avant = v.d.bilan(); v.d.ecrire({ "a.b": {} }); await pause();
              return [avant, v.d.bilan(), v.d.etat("a.b"), Object.keys(v.memoire["affinages-attente"])];""")
    assert r == ["ok", "visiteur", "visiteur", ["a.b"]]


def test_une_panne_reste_une_panne():
    r = js("""const b = base(), v = appareil(); b.pannes = 9; v.d.brancher(b.db); await pause(); v.d.ecrire({ "a.b": {} }); await pause(40); return v.d.bilan();""")
    assert r == "panne"
