"""Tri enregistré : aucun choix ne se perd, même sans réseau ou avec deux appareils."""
import json
import subprocess

import pytest

from prospection import config

GARDE = config.RACINE / "app" / "garde.js"
FAUX = """
const Garde = require(%s);
const copie = o => JSON.parse(JSON.stringify(o));
function appareil(memoire = {}, heure = null) {
  const a = { memoire, vues: 0, heure };
  a.garde = Garde({ lire: (k, d) => k in memoire ? copie(memoire[k]) : d, garder: (k, v) => { memoire[k] = copie(v); },
                    change: () => { a.vues++; }, delai: () => 5, patience: 20, maintenant: () => a.heure || new Date().toISOString() });
  return a;
}
function base(docs = {}) {
  const b = { docs, ecritures: [], pannes: 0, abonnes: [], muette: false };
  const cliche = cache => ({ metadata: { fromCache: cache }, docs: Object.entries(b.docs).map(([id, d]) => ({ id, exists: true, data: () => d })) });
  b.prevenir = (cache = false) => b.abonnes.forEach(f => f(cliche(cache)));
  const ecrire = async (id, d) => {
    await null;
    if (b.pannes > 0) { b.pannes--; if (b.bavarde) b.prevenir(); throw { code: b.code || "unavailable", message: "" }; }
    b.ecritures.push([id, d.etat]); b.docs[id] = d; b.prevenir();
  };
  b.db = { doc: p => { const id = p.split("/")[1]; return { set: d => ecrire(id, d), get: async () => ({ exists: id in b.docs, data: () => b.docs[id], metadata: { fromCache: !!b.horsLigne } }) }; },
           collection: () => ({ onSnapshot: (f, erreur) => { b.abonnes.push(f); b.erreur = erreur; if (!b.muette) setTimeout(() => f(cliche(false)), 1); return () => {}; } }) };
  return b;
}
const pause = (ms = 15) => new Promise(r => setTimeout(r, ms));
(async () => { %s })().then(r => process.stdout.write(JSON.stringify(r)), e => { console.error(e); process.exit(1); });
"""


def js(corps):
    r = subprocess.run(["node", "-e", FAUX % (json.dumps(str(GARDE)), corps)], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_un_choix_est_enregistre_puis_retrouve_sur_un_autre_appareil():
    r = js("""const b = base(), mac = appareil(), tel = appareil(); mac.garde.brancher(b.db); tel.garde.brancher(b.db); await pause();
              mac.garde.choisir("c1", "retenue"); await pause();
              return [b.docs.c1.etat, tel.garde.tri(), mac.garde.etat("c1"), mac.memoire["tri-attente"]];""")
    assert r == ["retenue", {"c1": "retenue"}, "ok", {}]


def test_revenir_a_etudier_efface_partout():
    r = js("""const b = base({ c1: { etat: "retenue" } }), mac = appareil(), tel = appareil(); mac.garde.brancher(b.db); tel.garde.brancher(b.db); await pause();
              mac.garde.choisir("c1", "etude"); await pause(); return [b.docs, mac.garde.tri(), tel.garde.tri()];""")
    assert r[0]["c1"]["etat"] == "etude" and r[1:] == [{}, {}]


def test_un_choix_efface_ne_revient_pas_depuis_un_autre_appareil():
    r = js("""const b = base(), mac = appareil({ "maquette-tri": { c1: "retenue" } }), tel = appareil({ "maquette-tri": { c1: "retenue" } });
              mac.garde.brancher(b.db); await pause(); mac.garde.choisir("c1", "etude"); await pause();
              tel.garde.brancher(b.db); await pause(); return [tel.garde.tri(), mac.garde.tri()];""")
    assert r == [{}, {}]


def test_un_vieux_choix_hors_reseau_n_ecrase_pas_un_choix_plus_recent():
    r = js("""const b = base({ c1: { etat: "ecartee", le: "2026-12-22T10:00:00.000Z" } });
              const tel = appareil({ "tri-repris": true }, "2026-12-21T10:00:00.000Z"); tel.garde.choisir("c1", "retenue"); tel.garde.brancher(b.db); await pause();
              return [b.docs.c1.etat, tel.garde.tri(), tel.garde.etat("c1"), b.ecritures];""")
    assert r == ["ecartee", {"c1": "ecartee"}, "ok", []]


def test_une_page_restee_ouverte_relit_la_base_avant_d_ecrire():
    r = js("""const b = base(), tel = appareil({}, "2026-12-21T10:00:00.000Z"); tel.garde.brancher(b.db); await pause();
              b.pannes = 1; b.code = "revoked"; tel.garde.choisir("c1", "retenue"); await pause();
              b.docs.c1 = { etat: "ecartee", le: "2026-12-22T10:00:00.000Z" }; tel.garde.reessayer(); await pause();
              return [b.docs.c1.etat, tel.garde.tri()];""")
    assert r == ["ecartee", {"c1": "ecartee"}]


def test_une_relecture_hors_ligne_n_ecrit_rien():
    r = js("""const b = base(), tel = appareil(); tel.garde.brancher(b.db); await pause(); b.horsLigne = true;
              tel.garde.choisir("c1", "retenue"); await pause(40); const avant = [b.ecritures.length, tel.garde.etat("c1")];
              b.horsLigne = false; tel.garde.reessayer(); await pause(); return [avant, b.docs.c1.etat];""")
    assert r == [[0, "panne"], "retenue"]


def test_un_appareil_dont_l_horloge_retarde_peut_changer_d_avis():
    r = js("""const b = base({ c1: { etat: "ecartee", le: "2026-12-22T10:00:00.000Z" } }), tel = appareil({}, "2026-12-01T10:00:00.000Z");
              tel.garde.brancher(b.db); await pause(); tel.garde.choisir("c1", "retenue"); await pause(); return b.docs.c1.etat;""")
    assert r == "retenue"


def test_apres_une_coupure_la_page_se_rebranche():
    r = js("""const b = base(), mac = appareil(); mac.garde.brancher(b.db); await pause(); b.erreur({ code: "unavailable", message: "" });
              mac.garde.choisir("c1", "retenue"); await pause(); const coupe = [mac.garde.etat("c1"), mac.garde.etat("c2"), b.ecritures.length];
              b.docs.c3 = { etat: "ecartee", le: "2026-12-22T10:00:00.000Z" }; mac.garde.reessayer(); await pause();
              return [coupe, b.docs.c1.etat, mac.garde.tri(), mac.garde.etat("c1")];""")
    assert r == [["panne", "copie", 0], "retenue", {"c1": "retenue", "c3": "ecartee"}, "ok"]


def test_deux_onglets_ne_s_effacent_pas_leur_attente():
    r = js("""const b = base(), m = { "tri-repris": true }, un = appareil(m), deux = appareil(m); un.garde.brancher(null); un.garde.choisir("c1", "retenue");
              deux.garde.brancher(null); deux.garde.choisir("c2", "ecartee"); const plus_tard = appareil(m); plus_tard.garde.brancher(b.db); await pause();
              return plus_tard.garde.tri();""")
    assert r == {"c1": "retenue", "c2": "ecartee"}


def test_un_refus_durable_ne_tourne_pas_en_boucle():
    r = js("""const b = base(), mac = appareil(); mac.garde.brancher(b.db); await pause(); b.pannes = 1000; b.code = "invalid_argument"; b.bavarde = true;
              mac.garde.choisir("c1", "retenue"); await pause(60); return [1000 - b.pannes, mac.garde.etat("c1")];""")
    assert r == [1, "visiteur"]       # base vide qui refuse : un visiteur, tests/test_depot.py


def test_sans_stockage_le_choix_part_quand_meme_et_le_risque_est_dit():
    r = js("""const b = base(); const g = Garde({ lire: (k, d) => d, garder: () => {}, change: () => {}, delai: () => 5, patience: 20 });
              g.choisir("c1", "retenue"); const avant = g.etat("c1"); g.brancher(b.db); await pause(); return [avant, b.docs.c1.etat, g.etat("c1")];""")
    assert r == ["volatil", "retenue", "ok"]


def test_les_choix_deja_faits_dans_le_navigateur_sont_repris_une_seule_fois():
    r = js("""const b = base({ c2: { etat: "ecartee" } }), mac = appareil({ "maquette-tri": { c1: "retenue", c2: "retenue" } });
              mac.garde.brancher(b.db); await pause(); const repris = copie(mac.garde.tri());
              delete b.docs.c1; const plus_tard = appareil(mac.memoire); plus_tard.garde.brancher(b.db); await pause();
              return [repris, plus_tard.garde.tri(), b.ecritures];""")
    assert r == [{"c1": "retenue", "c2": "ecartee"}, {"c2": "ecartee"}, [["c1", "retenue"]]]


def test_rien_n_est_ecrit_avant_la_reponse_de_la_base():
    r = js("""const b = base(); b.muette = true; const mac = appareil({ "maquette-tri": { c1: "retenue" } }); mac.garde.brancher(b.db);
              mac.garde.choisir("c2", "retenue"); await pause(5); b.prevenir(true); await pause(5); const avant = copie(b.ecritures);
              b.prevenir(); await pause(); return [avant, b.docs.c1.etat, b.docs.c2.etat];""")
    assert r == [[], "retenue", "retenue"]


def test_un_choix_fait_sans_base_part_a_la_visite_suivante():
    r = js("""const b = base({ c1: { etat: "ecartee" } }), avant = appareil({ "tri-repris": true }); avant.garde.brancher(null);
              avant.garde.choisir("c1", "retenue"); const seul = avant.garde.etat("c1");
              const apres = appareil(avant.memoire); const affiche = apres.garde.tri(); apres.garde.brancher(b.db); await pause();
              return [seul, affiche, b.docs.c1.etat, apres.garde.etat("c1")];""")
    assert r == ["navigateur", {"c1": "retenue"}, "retenue", "ok"]


def test_une_panne_courte_est_reessayee_seule():
    r = js("""const b = base(), mac = appareil(); mac.garde.brancher(b.db); await pause(); b.pannes = 1;
              mac.garde.choisir("c1", "retenue"); await pause(3); const pendant = mac.garde.etat("c1"); await pause(30);
              return [pendant, b.docs.c1.etat, mac.garde.etat("c1")];""")
    assert r == ["panne", "retenue", "ok"]


def test_une_longue_panne_ne_boucle_pas_et_garde_le_choix():
    r = js("""const b = base(), mac = appareil(); mac.garde.brancher(b.db); await pause(); b.pannes = 1000;
              mac.garde.choisir("c1", "retenue"); await pause(60); const essais = 1000 - b.pannes, etat = mac.garde.etat("c1");
              b.pannes = 0; mac.garde.reessayer(); await pause(); return [essais, etat, mac.memoire["maquette-tri"], b.docs.c1.etat];""")
    assert r == [2, "panne", {"c1": "retenue"}, "retenue"]


def test_deux_clics_rapides_gardent_le_dernier():
    r = js("""const b = base(), mac = appareil(); mac.garde.brancher(b.db); await pause();
              mac.garde.choisir("c1", "retenue"); mac.garde.choisir("c1", "ecartee"); await pause();
              return [b.docs.c1.etat, mac.garde.tri()];""")
    assert r == ["ecartee", {"c1": "ecartee"}]


@pytest.mark.parametrize("avant", ["b.muette = true;", ""])
def test_base_muette_ou_coupee_est_dite(avant):
    coupe = "" if avant else 'b.erreur({ code: "revoked", message: "" });'
    r = js(f"""const b = base(); {avant} const mac = appareil(); mac.garde.brancher(b.db); await pause(40); {coupe}
              mac.garde.choisir("c1", "retenue"); await pause(); return [mac.garde.etat("c1"), mac.garde.tri()];""")
    assert r == ["panne", {"c1": "retenue"}]


def test_une_valeur_inconnue_dans_la_base_est_ignoree():
    r = js("""const b = base({ c1: { etat: "<b>" }, c2: {}, c3: { etat: "retenue" } }), mac = appareil(); mac.garde.brancher(b.db);
              await pause(); return mac.garde.tri();""")
    assert r == {"c3": "retenue"}
