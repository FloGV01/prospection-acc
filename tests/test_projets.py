"""Les projets de boucle : une vue posée sur une centrale. Ce qu'on apprend est commun, ce qu'on choisit est propre au projet."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
P, Q = "Pabcd1234", "Pzzzz9999"


def js(corps, **v):
    charge = "".join(f"const {n} = require({json.dumps(str(APP / f))});" for n, f in (("A", "affinage.js"), ("J", "projets.js")))
    code = (charge + "const v = JSON.parse(require('fs').readFileSync(0)), poser = (l, x) => { for (const [k, d] of Object.entries(x)) if (A.ligneValide(k, d)) l[k] = d; return l; };"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})() ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Une centrale c1 déjà travaillée : a est d'accord, b écarté, x ajouté à la main, un prix de vente et deux réglages.
TRAVAIL = {"c_c1_a": {"valeur": {"etat": "accord"}}, "c_c1_b": {"valeur": {"etat": "retire"}}, "p_c1_vente": {"valeur": 80},
           "a_c1_x1": {"valeur": {"nom": "Ajouté", "kwh_an": 5000, "naf2": "10", "etat": "recruter"}},
           "b_c1_montage": {"valeur": 4000}, "b_c1_fin": {"valeur": "2032-01-01"}, "b_c1_debut": {"valeur": "2027-09-01"}}
CREER = f"const l = {{ ...v.l }}, d0 = A.depuisLignes(l); poser(l, J.creer('{P}', {{ nom: 'Prudent', centrale: 'c1' }}, d0.affinages.c1, d0.bp.c1, null));"


def test_un_projet_reprend_la_version_de_travail():
    p = js(CREER + f"return A.depuisLignes(l).projets['{P}'];", l=TRAVAIL)
    assert (p["nom"], p["centrale"], p["etape"], p["archive"]) == ("Prudent", "c1", "idee", False)
    assert p["choix"] == {"b": {"etat": "retire"}} and p["prix"] == {"vente": 80}
    assert p["bp"] == {"montage": 4000, "debut": "2027-09-01"}      # la fin du contrat est un fait : elle reste commune


def test_un_projet_ne_touche_pas_la_version_de_travail():
    avant, apres = js(CREER + f"const avant = A.depuisLignes(v.l); poser(l, {{ 'p_{P}_vente': {{ valeur: 60 }}, 'b_{P}_montage': {{ valeur: 9000 }}, 'c_{P}_a': {{ valeur: {{ etat: 'retire' }} }} }});"
                      "const apres = A.depuisLignes(l); return [[avant.affinages, avant.bp], [apres.affinages, apres.bp]];", l=TRAVAIL)
    assert avant == apres


def test_un_accord_commun_apparait_dans_tous_les_projets():
    r = js(CREER + f"poser(l, J.creer('{Q}', {{ nom: 'Large', centrale: 'c1' }}, d0.affinages.c1, d0.bp.c1, null)); poser(l, {{ c_c1_z: {{ valeur: {{ etat: 'accord' }} }} }});"
           f"const d = A.depuisLignes(l); return ['{P}', '{Q}'].map(k => J.vue(d.affinages.c1, d.projets[k]).choix.z);", l=TRAVAIL)
    assert r == [{"etat": "accord"}] * 2


def test_un_voisin_ecarte_du_projet_reste_d_accord_ailleurs():
    r = js(CREER + f"poser(l, {{ 'c_{P}_a': {{ valeur: {{ etat: 'retire' }} }} }}); const d = A.depuisLignes(l); return [J.vue(d.affinages.c1, d.projets['{P}']).choix.a, d.affinages.c1.choix.a];", l=TRAVAIL)
    assert r == [{"etat": "retire"}, {"etat": "accord"}]


def test_un_voisin_ecarte_ailleurs_revient_dans_un_projet_qui_ne_l_ecarte_pas():
    r = js(CREER + f"poser(l, {{ 'c_{P}_b': {{ valeur: null }}, a_c1_x1: {{ valeur: {{ ...v.l.a_c1_x1.valeur, etat: 'retire' }} }} }}); const d = A.depuisLignes(l), w = J.vue(d.affinages.c1, d.projets['{P}']); return [w.choix.b, w.ajoutes.x1.etat, d.affinages.c1.ajoutes.x1.etat];", l=TRAVAIL)
    assert r == [None, "recruter", "retire"]


def test_un_voisin_ajoute_peut_etre_ecarte_d_un_seul_projet():
    r = js(CREER + f"poser(l, {{ 'c_{P}_x1': {{ valeur: {{ etat: 'retire' }} }} }}); const d = A.depuisLignes(l); return [J.vue(d.affinages.c1, d.projets['{P}']).ajoutes.x1.etat, d.affinages.c1.ajoutes.x1.etat];", l=TRAVAIL)
    assert r == ["retire", "recruter"]


def test_un_projet_sur_une_centrale_jamais_touchee():
    r = js(f"const l = poser({{}}, J.creer('{P}', {{ nom: 'Neuf', centrale: 'c9' }}, undefined, undefined, null)), d = A.depuisLignes(l); return [d.affinages, J.vue(d.affinages.c9, d.projets['{P}'])];")
    assert r == [{}, {"choix": {}, "ajoutes": {}, "prix": {}, "convenus": {}}]


def test_un_projet_n_engage_personne():
    r = js(CREER + f"poser(l, {{ 'c_{P}_z': {{ valeur: {{ etat: 'accord' }} }} }}); const d = A.depuisLignes(l); return [A.engagements(d.affinages), d.projets['{P}'].choix];", l=TRAVAIL)
    assert r == [{"a": ["c1"]}, {"b": {"etat": "retire"}}]


def test_dupliquer_puis_changer_un_prix_laisse_l_original():
    r = js(CREER + f"poser(l, J.dupliquer('{Q}', A.depuisLignes(l).projets['{P}'], 'Copie')); poser(l, {{ 'p_{Q}_vente': {{ valeur: 55 }} }}); const d = A.depuisLignes(l).projets; return [d['{P}'].prix.vente, d['{Q}'].prix.vente, d['{Q}'].nom, d['{Q}'].choix, d['{Q}'].bp];", l=TRAVAIL)
    assert r == [80, 55, "Copie", {"b": {"etat": "retire"}}, {"montage": 4000, "debut": "2027-09-01"}]


@pytest.mark.parametrize("champ, valeur, attendu", [("etape", "zzz", "idee"), ("etape", "pret", "pret"), ("note", "n" * 2001, ""), ("note", "Vu le maire", "Vu le maire"), ("archive", "oui", False), ("repere", {"le": 3}, None)])
def test_un_champ_abime_est_ignore(champ, valeur, attendu):
    p = js(CREER + f"poser(l, {{ ['j_{P}_' + v.k]: {{ valeur: v.x }} }}); return A.depuisLignes(l).projets['{P}'];", l=TRAVAIL, k=champ, x=valeur)
    assert p["nom"] == "Prudent" and p[champ] == attendu


@pytest.mark.parametrize("champ, valeur", [("nom", "  "), ("nom", "n" * 121), ("nom", None), ("centrale", "<b>"), ("centrale", None)])
def test_sans_nom_ou_sans_centrale_pas_de_projet(champ, valeur):
    assert js(CREER + f"poser(l, {{ ['j_{P}_' + v.k]: {{ valeur: v.x }} }}); return A.depuisLignes(l).projets;", l=TRAVAIL, k=champ, x=valeur) == {}


@pytest.mark.parametrize("cle", ["j_c1_nom", f"j_{P}_zzz", "j_P12_nom", f"j_{P}x_nom"])
def test_une_ligne_de_projet_mal_formee_est_refusee(cle):
    assert js("return A.ligneValide(v.k, { valeur: 'x' });", k=cle) is False


def test_un_projet_dont_la_zone_n_est_pas_prete_garde_son_lieu():
    r = js(f"const l = poser({{}}, J.creer('{P}', {{ nom: 'Genas', centrale: 'c9', zone: '246900575', lieu: 'Genas, CC de l\\'Est' }}, undefined, undefined, null)), p = A.depuisLignes(l).projets['{P}'];"
           f"return [p.lieu, p.zone, A.depuisLignes(poser({{}}, J.dupliquer('{Q}', p, 'Copie'))).projets['{Q}'].lieu, Object.keys(J.creer('{P}', {{ nom: 'A', centrale: 'c1' }})).includes('j_{P}_lieu')];")
    assert r == ["Genas, CC de l'Est", "246900575", "Genas, CC de l'Est", False]


def test_le_projet_d_une_centrale():
    r = js("const p = (nom, centrale, archive = false) => ({ nom, centrale, archive }), t = { P1: p('Z', 'c1'), P2: p('A', 'c1'), P3: p('0', 'c1', true), P4: p('B', 'c2') }; return [J.sien('c1', t), J.sien('c2', t), J.sien('c3', t)];")
    assert r == ["P2", "P4", None]


def test_un_identifiant_a_la_bonne_forme():
    a, b = js("return [J.identifiant(), J.identifiant()];")
    assert re.fullmatch(r"P[A-Za-z0-9]{8}", a) and a != b


# ---------- Ce qui a changé depuis l'enregistrement ----------
E = {"verdict": "creuser", "total_kwh": 1_500_000, "nombre": 8, "euros": {"prod": [-1000, 12_400, 20_000]}}


def test_l_ecart_se_dit_quand_les_donnees_changent():
    r = js("const r = J.repere(v.e, '2026-12-27'); return [r, J.ecart(r, v.e), J.ecart(r, { ...v.e, euros: { prod: [-1000, 11900, 20000] } }), J.ecart(r, { ...v.e, verdict: 'non', nombre: 7 })];", e=E)
    assert r[0] == {"le": "2026-12-27", "verdict": "creuser", "kwh": 1_500_000, "gain": [-1000, 12_400, 20_000], "voisins": 8}
    assert r[1] is None
    assert [x["nom"] for x in r[2]] == ["Gain du producteur"] and "12" in r[2][0]["avant"] and "11" in r[2][0]["apres"]
    assert [x["nom"] for x in r[3]] == ["Verdict", "Voisins"] and r[3][0]["apres"] == "Pas intéressant"


def test_un_gain_inconnu_ne_fait_pas_tomber_l_ecart():
    r = js("const sans = { ...v.e, euros: { prod: null } }, r = J.repere(sans, '2026-12-27'); return [r.gain, J.ecart(r, sans), J.ecart(r, v.e)[0].avant, J.ecart(null, v.e)];", e=E)
    assert r == [None, None, "à demander", None]


def test_un_repere_se_relit_apres_la_base():
    assert js(CREER + f"poser(l, {{ 'j_{P}_repere': {{ valeur: J.repere(v.e, '2026-12-27') }} }}); return J.ecart(A.depuisLignes(l).projets['{P}'].repere, v.e);", l=TRAVAIL, e=E) is None


def test_les_premiers_chiffres_servent_de_repere():
    """Créé depuis la carte de France, un projet n'a pas encore de chiffres."""
    r = js(f"const sans = {{ repere: null }}; return [J.premier('{P}', sans, v.e, '2026-12-30', '', 'ok'), J.premier('{P}', {{ repere: J.repere(v.e, '2026-12-27') }}, v.e, '2026-12-30', '', 'ok'), J.premier('{P}', sans, {{ ...v.e, verdict: undefined }}, '2026-12-30', '', 'ok')];", e=E)
    assert r == [{f"j_{P}_repere": {"valeur": {"le": "2026-12-30", "verdict": "creuser", "kwh": 1_500_000, "gain": [-1000, 12_400, 20_000], "voisins": 8}}}, {}, {}]


def test_les_premiers_chiffres_attendent_la_base():
    """Un autre appareil a pu les poser : une vieille copie ne doit pas les écraser."""
    r = js(f"return ['attente', 'copie', 'panne', 'volatil', undefined, 'ok', 'navigateur'].map(etat => Object.keys(J.premier('{P}', {{ repere: null }}, v.e, '2026-12-30', '', etat)).length);", e=E)
    assert r == [0, 0, 0, 0, 0, 1, 1]


def test_la_fiche_retient_les_premiers_chiffres_apres_la_base():
    """Appelée à chaque dessin et à chaque changement de la base, sur un calcul refait à ce moment-là."""
    fiche, app = (APP / "fiche.js").read_text(), (APP / "app.js").read_text()
    corps = fiche.split("function retenir()", 1)[1].split("\n}", 1)[0]
    assert "setTimeout" in corps and "A.calculer(" in corps and 'app.corrections.etat("")' in corps and "Projets.premier(" in corps
    assert "retenir();" in fiche.split("function rafraichir()", 1)[1].split("\n}", 1)[0]
    assert "fiche.retenir();" in app.split("app.corrections = Depot(", 1)[1].split("\n} });", 1)[0]


def test_les_premiers_chiffres_suivent_la_centrale_corrigee():
    """La base arrive avec une position corrigée ailleurs : la fiche garde l'ancienne centrale un instant de plus."""
    corps = (APP / "fiche.js").read_text().split("let retenue = 0;", 1)[1].split("\n}\n", 1)[0] + "\n}"
    code = (f"const Projets = require({json.dumps(str(APP / 'projets.js'))}), v = JSON.parse(require('fs').readFileSync(0)); let ecrits = [], etat = 'ok', c = {{ id: 'c1', kwh: 1000 }}, retenue = 0; const jourAuj = () => '2026-12-30';"
            "const projet = { nom: 'A', repere: null }, app = { moteur: {}, projet: 'Pabcd1234', centrales: [{ id: 'c1', kwh: 900000 }], affinage: x => x, leProjet: x => x && projet, corrections: { etat: () => etat, ecrire: l => { ecrits.push(l); projet.repere = Object.values(l)[0].valeur; } } };"
            "const A = { calculer: (m, x) => ({ ...v, total_kwh: x.kwh }) };" + corps + ";const souffle = () => new Promise(r => setTimeout(r, 5));"
            "(async () => { etat = 'attente'; retenir(); await souffle(); const avant = ecrits.length; etat = 'ok'; retenir(); retenir(); await souffle(); retenir(); await souffle(); const n = ecrits.length; projet.repere = null; c = null; retenir(); await souffle(); process.stdout.write(JSON.stringify([avant, n, ecrits.length, ecrits[0].j_Pabcd1234_repere.valeur.kwh])); })()")
    r = subprocess.run(["node", "-e", code], input=json.dumps(E), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [0, 1, 1, 900_000]      # rien avant la base, une seule écriture, rien fiche fermée


# ---------- Ranger ----------
def test_les_projets_se_rangent_par_etape():
    r = js("const p = (nom, etape, archive = false) => ({ nom, etape, archive, centrale: 'c1' }); const g = J.ranger({ P1: p('Z', 'contact'), P2: p('A', 'contact'), P3: p('Vieux', 'idee', true), P4: p('Non', 'abandonne'), P5: p('Neuf', 'idee') });"
           "return [g.etapes.map(x => [x.nom, x.projets.map(y => y.nom)]), g.archives.map(x => x.nom)];")
    assert r == [[["Idée", ["Neuf"]], ["Contact pris", ["A", "Z"]], ["Abandonné", ["Non"]]], ["Vieux"]]


def test_le_nom_propose_ne_se_repete_pas():
    r = js("return [J.nomLibre('Lagnieu', {}), J.nomLibre('Lagnieu', { P1: { nom: 'Lagnieu' } }), J.nomLibre('Lagnieu', { P1: { nom: 'Lagnieu' }, P2: { nom: 'Lagnieu 2' } }), J.nomLibre('n'.repeat(130), {}).length];")
    assert r == ["Lagnieu", "Lagnieu 2", "Lagnieu 3", 110]


# ---------- La fiche passe toujours par le projet ouvert ----------
def test_la_fiche_ne_lit_jamais_la_version_de_travail_en_direct():
    for fichier in ("fiche.js", "batterie-fiche.js"):
        t = (APP / fichier).read_text()
        for interdit in ("app.affinages", "app.bp", "ligne.prix(c.id"):
            assert interdit not in t, (fichier, interdit)


def test_choisir_ecrit_au_bon_endroit():
    """Écarter ne vaut que pour le projet ; un accord ou un refus vaut partout."""
    r = js("const p = { choix: { b: { etat: 'retire' } } }, f = (cle, etat, projet = p) => J.choisir('Pabcd1234', projet, cle, etat, 'Nom');"
           "return [f('a', 'retire'), f('a', 'accord'), f('b', 'recruter'), f('b', 'accord'), f('a', 'recruter')];")
    ecarte, rien = {"c_Pabcd1234_a": {"valeur": {"etat": "retire", "qui": "Nom"}}}, {"c_Pabcd1234_b": {"valeur": None}}
    assert r == [{"lignes": ecarte, "commun": False}, {"lignes": {}, "commun": True}, {"lignes": rien, "commun": False}, {"lignes": rien, "commun": True}, {"lignes": {}, "commun": True}]


def test_les_faits_du_contrat_restent_communs():
    r = js("const bp = { tous: { montage: 1 }, c1: { fin: '2032-01-01', montage: 5 } }; return J.plan(bp, { centrale: 'c1', bp: { montage: 9 } });")
    assert r == {"tous": {"montage": 1}, "c1": {"fin": "2032-01-01", "montage": 9}}


def test_claude_lit_le_projet_ouvert():
    code = (f"const S = require({json.dumps(str(APP / 'assistant.js'))}); const e = {{ centrales: [{{ id: 'c1' }}, {{ id: 'c2' }}], affinages: {{ c1: {{ prix: {{ vente: 1 }} }}, c2: {{ prix: {{ vente: 2 }} }} }}, affinage: c => ({{ prix: {{ vente: 9 }} }}), tri: {{}}, faits: {{}}, engages: {{}}, prix: {{}} }};"
            "process.stdout.write(JSON.stringify([S.figer(e, 'c1').affinages, S.figer(e, 'zone').affinages, S.figer(e).affinages]))")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    un, zone, rien = json.loads(r.stdout)
    assert un == {"c1": {"prix": {"vente": 9}}, "c2": {"prix": {"vente": 2}}} and zone == rien == {"c1": {"prix": {"vente": 1}}, "c2": {"prix": {"vente": 2}}}


# ---------- Défauts trouvés à la relecture du 27/12/2026 ----------
def test_ecarter_de_la_version_de_travail_garde_l_accord_des_projets():
    """L'accord est un fait commun : le retirer de la version de travail ne l'enlève pas aux projets."""
    r = js(CREER + f"poser(l, {{ c_c1_a: {{ valeur: {{ etat: 'retire', commun: 'accord' }} }}, a_c1_x1: {{ valeur: {{ ...v.l.a_c1_x1.valeur, etat: 'retire', commun: 'accord' }} }} }}); const d = A.depuisLignes(l), w = J.vue(d.affinages.c1, d.projets['{P}']);"
           "return [w.choix.a, w.ajoutes.x1.etat, A.lireAffinage(d.affinages.c1).choix.a.etat, A.engagements(d.affinages), A.accords(d.affinages)];", l=TRAVAIL)
    assert r == [{"etat": "accord"}, "accord", "retire", {"a": ["c1"]}, {"c1": ["a"]}]


def test_un_retrait_ancien_ou_abime_reste_un_simple_retrait():
    r = js("const a = { c1: { choix: { a: { etat: 'retire', commun: 'zzz' }, b: { etat: 'retire' } } } }; return [A.engagements(a), A.accords(a), J.vue(a.c1, { choix: {}, prix: {} }).choix];")
    assert r == [{}, {}, {}]


def test_un_voisin_ajoute_puis_supprime_sort_du_projet():
    r = js(CREER + f"poser(l, {{ 'c_{P}_x1': {{ valeur: {{ etat: 'retire', qui: 'Garage' }} }}, a_c1_x1: {{ valeur: null }} }}); const d = A.depuisLignes(l); return J.vue(d.affinages.c1, d.projets['{P}']).choix;", l=TRAVAIL)
    assert "x1" not in r


def test_l_ecart_reconnait_des_prix_generaux_differents():
    r = js("const r = J.repere(v.e, '2026-12-27', '{\"part_producteur\":0.3}'), l = J.lire({ nom: 'A', centrale: 'c1', repere: r, choix: {}, prix: {}, bp: {} }); return [J.memesPrix(l.repere, '{\"part_producteur\":0.3}'), J.memesPrix(l.repere, ''), J.memesPrix(J.repere(v.e, '2026-12-27'), ''), J.memesPrix(J.repere(v.e, '2026-12-27'), 'x')];", e=E)
    assert r == [True, False, True, False]


def test_seuls_les_champs_changes_s_ecrivent():
    r = js(f"const a = {{ nom: 'A', etape: 'idee', note: 'x' }}; return [J.changements('{P}', a, {{ ...a, note: ' ' }}), J.changements('{P}', a, {{ ...a, nom: ' A ' }}), J.changements('{P}', a, {{ ...a, etape: 'pret' }})];")
    assert r == [{f"j_{P}_note": {"valeur": None}}, {}, {f"j_{P}_etape": {"valeur": "pret"}}]


# ---------- Le cercle choisi est propre au projet ----------
ROND = {"x": 0.1, "y": 0, "m": [100, 0], "de": [0, 0], "voisins": [["a", 300]]}


def test_un_nouveau_projet_reprend_le_cercle_puis_le_garde_pour_lui():
    l = TRAVAIL | {"o_c1_cercle": {"valeur": ROND}}
    r = js(CREER + f"const d = A.depuisLignes(l), sans = {{ ...d.projets['{P}'], cercle: null }}; return [d.projets['{P}'].cercle, J.vue(d.affinages.c1, d.projets['{P}']).cercle, J.vue(d.affinages.c1, sans).cercle ?? null,"
           f" Object.keys(J.dupliquer('{Q}', d.projets['{P}'], 'B')).includes('o_{Q}_cercle')];", l=l)
    assert r == [ROND, ROND, None, True]


def test_supprimer_un_projet_n_efface_que_lui_et_s_annule():
    lignes = {"j_Paaaaaaaa_nom": {"valeur": "A"}, "j_Paaaaaaaa_note": {"valeur": None}, "c_Paaaaaaaa_v1": {"valeur": {"etat": "retire"}}, "p_Paaaaaaaa_vente": {"valeur": 80}, "b_Paaaaaaaa_montage": {"valeur": 3000}, "o_Paaaaaaaa_cercle": {"valeur": {"x": 1}},
              "j_Pbbbbbbbb_nom": {"valeur": "B"}, "a_c1_x1": {"valeur": {"nom": "Ajouté"}}, "c_c1_v1": {"valeur": {"etat": "accord"}}, "f_v1_nom": {"valeur": "Martin"}, "b_c1_fin": {"valeur": "2040-01-01"}, "n_Paaaaaaaa": {"valeur": 1}}
    r = js("return J.supprimer(v.l, 'Paaaaaaaa');", l=lignes)
    siennes = {"j_Paaaaaaaa_nom", "c_Paaaaaaaa_v1", "p_Paaaaaaaa_vente", "b_Paaaaaaaa_montage", "o_Paaaaaaaa_cercle"}
    assert set(r["efface"]) == siennes and all(x == {"valeur": None} for x in r["efface"].values())
    assert r["remet"] == {k: {"valeur": lignes[k]["valeur"]} for k in siennes}


def test_annuler_ne_remet_que_ce_qui_n_a_pas_bouge_depuis():
    geste = {"ecrit": {"a": {"valeur": None}, "b": {"valeur": None}}, "remet": {"a": {"valeur": "nom"}, "b": {"valeur": "idee"}}}
    defaire = "return J.defaire(v.g, v.l);"
    assert js(defaire, g=geste, l={"a": {"valeur": None}, "b": {"valeur": None}}) == geste["remet"]
    assert js(defaire, g=geste, l={"a": {"valeur": None}, "b": {"valeur": "pret"}}) == {"a": {"valeur": "nom"}}      # changé ailleurs entre-temps : gardé
    assert js(defaire, g=geste, l={"a": {"valeur": "nom"}, "b": {"valeur": "idee"}}) == {}                             # déjà annulé


# ---------- Une taille de batterie par hôte ----------
LIGNES = TRAVAIL | {"h_c1_a": {"valeur": 250}, "h_c1_c1": {"valeur": 0}, "b_c1_bat_hotes": {"valeur": 12}}
COPIER = CREER.replace("d0.bp.c1, null)", "d0.bp.c1, null, d0.tailles.c1)")


def test_une_taille_hors_projet():
    d, seule = js("return [A.depuisLignes(poser({}, v.l)), A.depuisLignes(poser({}, { h_c9_a: { valeur: 100 } }))];", l=LIGNES)
    assert d["tailles"] == {"c1": {"a": 250, "c1": 0}} and d["bp"]["c1"]["bat_hotes"] == 12      # 0 : hôte retiré exprès
    assert seule["tailles"] == {"c9": {"a": 100}} and seule["affinages"] == {}


def test_une_base_d_avant_les_batteries_donne_des_tailles_vides():
    d = js(CREER + "return A.depuisLignes(l);", l=TRAVAIL)
    assert d["tailles"] == {} and d["projets"][P]["tailles"] == {}


def test_un_projet_copie_les_tailles_puis_garde_les_siennes():
    d = js(COPIER + "poser(l, { h_c1_a: { valeur: 100 } }); return A.depuisLignes(l);", l=LIGNES)
    assert d["projets"][P]["tailles"] == {"a": 250, "c1": 0} and d["tailles"] == {"c1": {"a": 100, "c1": 0}}
    d = js(COPIER + f"poser(l, {{ h_{P}_a: {{ valeur: 0 }} }}); return A.depuisLignes(l);", l=LIGNES)
    assert d["projets"][P]["tailles"] == {"a": 0, "c1": 0} and d["tailles"] == {"c1": {"a": 250, "c1": 0}}


def test_dupliquer_et_supprimer_un_projet_emportent_ses_tailles():
    copie, efface, remet, reste, rendu = js(COPIER + f"poser(l, J.dupliquer('{Q}', A.depuisLignes(l).projets['{P}'], 'Copie')); const copie = A.depuisLignes(l).projets['{Q}'].tailles, s = J.supprimer(l, '{P}');"
        "poser(l, s.efface); const reste = A.depuisLignes(l); poser(l, s.remet); return [copie, s.efface, s.remet, reste, A.depuisLignes(l).projets];", l=LIGNES)
    assert copie == {"a": 250, "c1": 0}
    assert efface[f"h_{P}_a"] == efface[f"h_{P}_c1"] == {"valeur": None} and not {"h_c1_a", "h_c1_c1", f"h_{Q}_a"} & set(efface)
    assert remet[f"h_{P}_a"] == {"valeur": 250} and remet[f"h_{P}_c1"] == {"valeur": 0}
    assert reste["tailles"] == {"c1": {"a": 250, "c1": 0}} and set(reste["projets"]) == {Q} and reste["projets"][Q]["tailles"] == copie
    assert rendu[P]["tailles"] == copie


@pytest.mark.parametrize("valeur", ["250", -10, None, 1e9, 1000.5, True, [250], float("nan")])
def test_une_taille_abimee_est_ignoree(valeur):
    x = None if valeur != valeur else valeur      # JSON n'a pas de NaN : il s'écrit null
    d = js(COPIER + f"poser(l, {{ h_c1_b: {{ valeur: v.x }}, h_c8_b: {{ valeur: v.x }}, h_{P}_b: {{ valeur: v.x }} }}); return A.depuisLignes(l);", l=LIGNES, x=x)
    assert d["tailles"] == {"c1": {"a": 250, "c1": 0}} and d["projets"][P]["tailles"] == {"a": 250, "c1": 0}
    cree = js(f"return J.creer('{P}', {{ nom: 'A', centrale: 'c1' }}, undefined, undefined, null, {{ a: 1000, b: v.x }});", x=x)
    assert cree[f"h_{P}_a"] == {"valeur": 1000} and f"h_{P}_b" not in cree


def test_la_borne_des_tailles_suit_les_reglages():
    """Plus bas que kw_max, une taille permise à l'écran disparaîtrait à la relecture."""
    assert js("return J.TAILLE_MAX;") >= config.charger()["batterie"]["kw_max"]


def test_revenir_au_depart_dans_un_projet_efface_ses_tailles():
    """Le geste « revenir » de la fiche, projet ouvert : ses choix partent, ceux de la centrale restent."""
    corps = "function revenir()" + (APP / "fiche.js").read_text().split("function revenir()", 1)[1].split("\n}\n", 1)[0] + "\n}"
    ids = js(COPIER + f"let pris; const c = {{ id: 'c1' }}, app = {{ projet: '{P}', corrections: {{ tout: () => l }}, commun: () => ({{}}), leProjet: () => ({{}}) }}, effacer = ids => {{ pris = ids; }};"
             + corps + "; revenir(); return pris;", l=LIGNES | {f"h_{P}_z": {"valeur": None}})
    assert {f"h_{P}_a", f"h_{P}_c1", f"b_{P}_bat_hotes"} <= set(ids)
    assert all(i.split("_")[1] == P and not i.startswith("j_") for i in ids) and f"h_{P}_z" not in ids


def test_une_taille_seule_suffit_pour_proposer_d_effacer_les_choix_du_projet():
    a_lui = re.search(r"const aLui = (p => .*);", (APP / "fiche.js").read_text()).group(1)
    r = js(f"const aLui = {a_lui}, p = (...x) => A.depuisLignes(poser({{}}, J.creer('{P}', {{ nom: 'A', centrale: 'c1' }}, undefined, undefined, null, ...x))).projets['{P}']; return [aLui(p()), aLui(p({{ a: 0 }}))];")
    assert r == [False, True]


def test_l_app_lit_les_tailles_du_projet_ouvert_sinon_de_la_centrale():
    code = (APP / "app.js").read_text()
    le_projet, tailles_de = re.search(r"leProjet: (c => \{.*?\}),", code).group(1), re.search(r"taillesDe: (c => \{.*?\}),", code).group(1)
    assert re.search(r"const app = \{[^\n]*\btailles: \{\}", code)
    r = js("const app = { tailles: { c1: { a: 250, c1: 0 } }, projets: { P1: { centrale: 'c1', tailles: { a: 0 } }, P2: { centrale: 'c1', tailles: {} } }, projet: null };"
           f"app.leProjet = {le_projet}; app.taillesDe = {tailles_de};"
           "const dit = (projet, id) => { app.projet = projet; return app.taillesDe({ id }); }; return [dit(null, 'c1'), dit('P1', 'c1'), dit('P2', 'c1'), dit('P1', 'c2'), dit(null, 'c2')];")
    assert r == [{"a": 250, "c1": 0}, {"a": 0}, {}, {}, {}]      # un projet sans taille n'emprunte pas celles de sa centrale


def test_une_taille_changee_refait_la_fiche():
    """change() ne recalcule que si ce qu'il compare a changé : une taille oubliée n'y apparaîtrait qu'au rechargement."""
    corps = (APP / "app.js").read_text().split("app.corrections = Depot(", 1)[1].split("change() {", 1)[1].split("\n} });", 1)[0]
    r = js("let l = poser({}, v.l), n = 0; const Affinage = A, C = [1], D = [], V = [], zone = null, rien = () => {}, lireSaisies = () => A.depuisLignes(l), engager = () => ({}), lister = rien, situer = rien, implanter = rien, Seance = { marquer: rien };"
           "const fiche = { retenir: rien, rafraichir: rien, direGarde: rien }, recalculer = () => { n++; }, app = { ...lireSaisies(), agenda: { changer: rien }, batteries: { changer: rien }, ficheBatterie: { direGarde: rien }, mesprojets: { dessiner: rien }, noms: { dessiner: rien } };"
           f"const change = () => {{ {corps}\n }}; change(); const un = n; change(); const deux = n; l = {{ ...l, h_c1_a: {{ valeur: 0 }} }}; change(); return [un, deux, n, app.tailles];", l=LIGNES)
    assert r == [1, 1, 2, {"c1": {"a": 0, "c1": 0}}]


def test_un_projet_change_ailleurs_se_voit_dans_les_batteries():
    """Un projet peut prendre un site à une batterie ou le rendre, sans changer aucun calcul du solaire : la liste et le groupe ouvert se redessinent quand même."""
    code = (APP / "app.js").read_text()
    corps, redire = code.split("app.corrections = Depot(", 1)[1].split("change() {", 1)[1].split("\n} });", 1)[0], re.search(r"const redire = .*;", code).group(0)
    r = js("let l = poser({}, v.l), seule = true; const vus = [], Affinage = A, C = [1], D = [], V = [], zone = null, rien = () => {}, lireSaisies = () => A.depuisLignes(l), engager = () => ({}), lister = rien, situer = rien, implanter = rien, Seance = { marquer: rien }, recalculer = () => vus.push('calcul');"
           "const fiche = { retenir: rien, rafraichir: () => vus.push('fiche'), direGarde: rien }, app = { ...lireSaisies(), agenda: { changer: rien }, batteries: { changer: () => vus.push('liste') }, ficheBatterie: { direGarde: rien, seule: () => seule, rafraichir: () => vus.push('groupe') }, mesprojets: { dessiner: rien }, noms: { dessiner: rien } };"
           f"{redire} const change = () => {{ {corps}\n }}; change(); const suite = [vus.splice(0)]; l = {{ ...l, j_Pabcdefgh_nom: {{ valeur: 'Essai' }}, j_Pabcdefgh_centrale: {{ valeur: 'c1' }} }}; change(); suite.push(vus.splice(0)); seule = false; l = {{ ...l, j_Pabcdefgh_archive: {{ valeur: true }} }}; change(); suite.push(vus.splice(0));"
           "l = { ...l, q_v1_ecartes: { valeur: ['Nom'] } }; seule = true; change(); return [...suite, vus];", l=LIGNES)
    assert r == [["calcul"], ["liste", "fiche", "groupe"], ["liste", "fiche"], ["liste", "fiche", "groupe"]]
