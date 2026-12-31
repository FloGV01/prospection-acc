"""« Mes projets » à l'écran : la liste par étape, la ligne du projet dans la fiche, et sa saisie."""
import json
import re
import subprocess

from prospection import config

APP = config.RACINE / "app"
PROJET = {"nom": "Lagnieu <b>", "centrale": "c1", "etape": "contact", "note": "", "archive": False, "repere": None, "choix": {}, "prix": {}, "bp": {}}


def js(expression, **v):
    code = (f"const C = require({json.dumps(str(APP / 'classeur.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(String({expression}).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def texte(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).strip()


INFO = {"centrale": "Mairie, 250 kW", "commune": "Lagnieu", "verdict": "creuser", "gain": 12400, "kwh": 900_000, "avancement": {"total": 900_000, "accord": 300_000, "discussion": 0, "relancer": 0, "refus": 0, "reste": 600_000}, "ecart": None}


def liste(projets, infos, **plus):
    return js("C.liste(v.p, id => v.i[id], v.o)", p=projets, i=infos, o=plus)


def test_liste_vide_dit_quoi_faire():
    assert "Choisis une centrale, puis touche « Créer un projet »" in texte(liste({}, {}))


def test_un_projet_dit_son_etape_son_verdict_et_ses_accords():
    h = liste({"P1": PROJET}, {"P1": INFO}); t = texte(h)
    assert "Contact pris" in t and "Lagnieu &lt;b&gt;" in h and "À creuser" in t and "300 MWh d'accord sur 900" in t and "+12 400 €" in t
    assert 'data-projet="P1"' in h and 'data-id="c1"' in h


def test_une_centrale_disparue_se_dit_et_ne_s_ouvre_pas():
    h = liste({"P1": PROJET}, {})
    assert "n'existe plus" in h and "data-id" not in h and "Contact pris" in h


def test_les_archives_sont_repliees():
    p = {"P1": PROJET | {"archive": True}}
    assert "Lagnieu" not in liste(p, {"P1": INFO}) and "1 projet archivé" in texte(liste(p, {"P1": INFO})) and "Lagnieu" in liste(p, {"P1": INFO}, archives=True)


def test_l_ecart_se_voit_dans_la_liste():
    i = INFO | {"ecart": [{"nom": "Verdict", "avant": "Intéressant", "apres": "À creuser"}]}
    assert "Chiffres changés" in texte(liste({"P1": PROJET}, {"P1": i}))


def test_la_ligne_de_la_fiche():
    sans, avec = js("C.ligne([], null)"), js("C.ligne(v.l, 'P1')", l=[{"id": "P1", **PROJET}, {"id": "P2", **PROJET, "nom": "Autre"}])
    assert "Créer un projet" in sans and "Enregistrer" not in sans and "<select" not in sans
    assert avec.count("<option") == 3 and 'value="P1" selected' in avec and "Version de travail" in avec and "Gérer" in avec


def test_la_saisie_d_un_projet():
    neuf = js("C.saisie({ neuf: true, nom: 'A\"b', etape: 'idee', note: '' })"); suite = js("C.saisie({ nom: 'A', etape: 'pret', note: 'x</textarea>', archive: false })")
    assert "Dupliquer" not in neuf and "Archiver" not in neuf and 'value="A&quot;b"' in neuf
    assert ">Créer</button>" in neuf and ">Enregistrer</button>" in suite and ">Enregistrer</button>" not in neuf
    assert "Dupliquer" in suite and "Archiver" in suite and '<option value="pret" selected>' in suite and "x&lt;/textarea&gt;" in suite


def test_l_ecart_de_la_fiche_propose_les_nouveaux_chiffres():
    h = js("C.ecart({ le: '2026-12-01' }, [{ nom: 'Gain du producteur', avant: '+12 400 €', apres: '+11 900 €' }])")
    assert "01/12/2026" in h and "+12 400 €" in h and "+11 900 €" in h and 'data-fiche="projetRepere"' in h


def test_une_base_injoignable_ne_se_lit_pas_comme_aucun_projet():
    assert "Chargement" in texte(liste({}, {}, etat="attente")) and "Aucun projet" not in liste({}, {}, etat="attente")
    assert "injoignables" in texte(liste({}, {}, etat="copie")) and "Aucun projet" not in liste({}, {}, etat="copie")
    assert "peut-être ancienne" in texte(liste({"P1": PROJET}, {"P1": INFO}, etat="copie")) and "peut-être ancienne" not in texte(liste({"P1": PROJET}, {"P1": INFO}, etat="ok"))


def test_un_projet_sans_centrale_peut_etre_archive():
    h = liste({"P1": PROJET}, {}, menu="P1")
    assert 'data-act="projet-archiver"' in h and "Archiver" in h


def test_l_ecart_accuse_les_prix_generaux_quand_ce_sont_eux():
    l = [{"nom": "Gain du producteur", "avant": "a", "apres": "b"}]
    assert "sur cet appareil" in js("C.ecart({ le: '2026-12-01' }, v.l, false)", l=l) and "sur cet appareil" not in js("C.ecart({ le: '2026-12-01' }, v.l, true)", l=l)


# ---------- « Chercher un meilleur cercle » ----------
def boucle(**o):
    return js("C.optimiser(v.o)", o=o)


def test_le_bouton_puis_les_reponses_sans_proposition():
    assert 'data-fiche="optimiser"' in boucle(etat="propose") and "Chercher un meilleur cercle" in texte(boucle(etat="propose"))
    assert "Recherche" in texte(boucle(etat="attente"))
    assert "200 € de plus" in texte(boucle(etat="rien", min=200)) and "prix de vente" in texte(boucle(etat="inconnu"))
    assert boucle(etat=None) == ""


def test_la_proposition_montre_avant_apres_qui_entre_qui_sort_et_demande_un_clic():
    h = boucle(etat="mieux", lignes=[{"nom": "Gain du producteur", "avant": "+10 €", "apres": "+100 €"}], entrent=["<b>Scierie", "Mairie", "Garage", "Ferme", "École"], sortent=[], complement=False)
    t = texte(h)
    assert "+10 €" in t and "+100 €" in t and "Entrent" in t and "&lt;b&gt;Scierie" in h and "et 2 autres" in t and "Sortent" not in t and "complément" not in t
    assert 'data-fiche="cerclePrendre"' in h and 'data-fiche="cercleGarder"' in h


def test_la_proposition_dit_quand_elle_suppose_le_complement_garde():
    assert "garde son complément" in texte(boucle(etat="mieux", lignes=[], entrent=[], sortent=["Mairie"], complement=True))


def test_un_cercle_deplace_se_dit_et_se_defait():
    h = boucle(etat="pris")
    assert "Cercle déplacé" in texte(h) and 'data-fiche="cercleDepart"' in h


def test_au_dessus_de_500_kw_les_deux_cas_se_montrent_cote_a_cote():
    h = boucle(etat="mieux", lignes=[{"nom": "Gain, complément perdu", "avant": "−630 €", "apres": "+8 240 €"}, {"nom": "Gain, complément gardé", "avant": "+28 560 €", "apres": "+24 840 €"}], entrent=[], sortent=[])
    assert "complément perdu" in texte(h) and "+24 840 €" in texte(h)


def test_un_cercle_qui_gagne_dans_un_cas_et_perd_dans_l_autre_le_dit():
    assert "perd dans l'autre" in texte(boucle(etat="mieux", lignes=[], entrent=[], sortent=[], partage=True)) and "perd dans l'autre" not in texte(boucle(etat="mieux", lignes=[], entrent=[], sortent=[]))


def test_un_cercle_choisi_devenu_faux_se_dit():
    h = boucle(etat="propose", perdu=True)
    assert "la centrale a bougé" in texte(h) and 'data-fiche="optimiser"' in h


def test_la_proposition_offre_l_avis_de_claude_seulement_s_il_est_la():
    o = {"etat": "mieux", "lignes": [], "entrent": [], "sortent": []}
    assert 'data-fiche="cercleExpliquer"' in boucle(**o, claude=True) and "cercleExpliquer" not in boucle(**o)


def test_chaque_projet_s_archive_et_se_supprime_depuis_la_liste():
    """Derrière « … » : un clic l'ouvre, pour ce projet seulement."""
    tous = {"P1": PROJET, "P2": PROJET | {"archive": True}, "P3": PROJET}, {"P1": INFO, "P2": INFO, "P3": None}
    ferme = liste(*tous, archives=True)
    assert ferme.count('data-act="projet-menu"') == 3 and "projet-supprimer" not in ferme and 'aria-label="Archiver ou supprimer Lagnieu &lt;b&gt;"' in ferme
    for p in ("P1", "P2", "P3"):
        h = liste(*tous, archives=True, menu=p)
        assert h.count('data-act="projet-supprimer"') == 1 and h.count('aria-expanded="true" aria-label="Archiver ou') == 1 and ("Désarchiver" in h) == (p == "P2")
        assert re.search(rf'data-act="projet-archiver" data-projet="{p}"', h) and re.search(rf'data-act="projet-supprimer" data-projet="{p}"', h)
        assert 'aria-label="Supprimer Lagnieu &lt;b&gt;"' in h
        assert not re.search(r"<button(?:(?!</button>).)*<button", h, re.S)      # jamais un bouton dans un bouton


def test_la_liste_propose_d_annuler():
    h = liste({}, {}, dit="Projet « A <b> » supprimé.")
    assert "A &lt;b&gt;" in h and 'data-act="projet-annuler"' in h and "<b>Aucun projet</b>" in h
    assert "projet-annuler" not in liste({"P1": PROJET}, {"P1": INFO})


def test_la_saisie_permet_de_supprimer():
    p = {"nom": "A", "etape": "idee", "note": ""}
    assert "projetSupprimer" in js("C.saisie(v.p)", p=p) and "projetSupprimer" not in js("C.saisie(v.p)", p=p | {"neuf": True})


def test_sans_connexion_la_liste_dit_que_rien_ne_part_en_ligne():
    """Page ouverte sans être connecté à Claude : les projets restent sur l'appareil, et cela se voit dès l'accueil."""
    for projets in ({}, {"p1": PROJET}):
        assert "Tes projets restent dans ce navigateur. Ouvre l'app sur claude.ai pour les retrouver sur tous tes appareils." in texte(liste(projets, {}, etat="navigateur")) and "claude.ai" not in liste(projets, {}, etat="ok")


# Un projet d'une autre zone : son dernier repère, et un clic qui l'ouvre là-bas

def test_un_projet_d_une_autre_zone_montre_son_dernier_repere():
    i = {"ailleurs": "Côtière à Montluel", "verdict": "creuser", "gain": 5300, "le": "2026-12-28"}
    h = liste({"Pabcd1234": PROJET | {"nom": "Balan"}}, {"Pabcd1234": i})
    assert '<button class="rang" data-id="c1" data-projet="Pabcd1234">' in h
    assert "Côtière à Montluel" in texte(h) and "Chiffres du 28/12/2026" in texte(h) and "5 300 €" in texte(h) and "n'existe plus" not in h


def test_un_projet_d_une_autre_zone_sans_repere():
    h = texte(liste({"Pabcd1234": PROJET}, {"Pabcd1234": {"ailleurs": "Côtière à Montluel"}}))
    assert "Ouvre-le pour le calculer" in h and "€" not in h and "Calcul en cours" not in h


def test_un_projet_dont_la_zone_n_est_pas_prete():
    """Il se voit, se range et se supprime, mais ne s'ouvre pas encore : pas de bouton muet."""
    h = liste({"Pabcd1234": PROJET}, {"Pabcd1234": {"attente": "Genas, CC de l'Est <i>"}}); t = texte(h)
    assert "Zone à préparer avec Claude" in t and "Genas, CC de l&#39;Est &lt;i&gt;" in h and "data-id" not in h and "n'existe plus" not in h and "Ouvre-le" not in h
    assert 'data-act="projet-menu"' in h
    assert "Zone à préparer avec Claude" in texte(liste({"Pabcd1234": PROJET}, {"Pabcd1234": {"attente": ""}}))


def test_une_ligne_sans_chiffre_garde_ses_trois_colonnes():
    """Le style aligne la dernière colonne à droite : sans colonne vide, c'est le texte qui partirait à droite."""
    for i in ({}, {"P1": {"attente": "Genas"}}, {"P1": {"ailleurs": "Côtière"}}):
        assert re.search(r"<span></span></(div|button)>", liste({"P1": PROJET}, i)), i


def test_mes_projets_separe_les_zones_pretes_des_autres():
    projet = lambda nom, zone: PROJET | {"nom": nom, "zone": zone, "producteurs": {}}
    code = f"const APP = {json.dumps(str(APP) + '/')}, v = JSON.parse(require('fs').readFileSync(0)), el = {{}};" + """
const M = Object.fromEntries([['Calculs', 'calculs'], ['Projets', 'projets'], ['Classeur', 'classeur'], ['Accueil', 'accueil'], ['Affinage', 'affinage'], ['Suivi', 'suivi']].map(([n, f]) => [n, require(APP + f + '.js')]));
const Outils = { lire: (k, d) => d, garder() {}, $: s => el[s] ||= {}, remplacer: (e, h) => { e.h = h; } };
const app = { projets: v.projets, zoneOuverte: '240100883', zonesEtudiees: v.zones, nomZone: e => v.zones.find(z => z.epci === e)?.nom || '', centrales: [{ id: 'c1', nom: 'Mairie', kw: 100, commune: 'Blyes' }], moteur: null, corrections: { etat: () => 'ok', tout: () => ({}) } };
const m = new Function('Outils', ...Object.keys(M), require('fs').readFileSync(APP + 'mesprojets.js', 'utf8') + ';return MesProjets')(Outils, ...Object.values(M))(app); m.dessiner();
process.stdout.write(JSON.stringify([el['#projets'].h, m.trouve(app.projets.P3, 'GENAS')]));"""
    v = {"projets": {"P1": projet("Ici", "240100883"), "P2": projet("Là", "240100610"), "P3": projet("Attend", "246900575") | {"lieu": "Genas, CC de l'Est"}}, "zones": [{"epci": "240100883", "nom": "Plaine"}, {"epci": "240100610", "nom": "Côtière"}]}
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    h, trouve = json.loads(r.stdout)
    ligne = {nom: next(x for x in h.split("<li ") if f"<span>{nom}</span>" in x) for nom in ("Ici", "Là", "Attend")}
    assert "Mairie, Blyes" in ligne["Ici"] and "Côtière" in ligne["Là"] and "data-id" in ligne["Là"]
    assert "Zone à préparer avec Claude" in ligne["Attend"] and "Genas" in ligne["Attend"] and "data-id" not in ligne["Attend"]
    assert h.count("Zone à préparer") == 1 and trouve and ">3</span>" in h


# La section repliable, en haut de la liste des centrales

def test_les_projets_les_plus_avances_d_abord():
    noms = {"idee": "Un", "pret": "Deux", "abandonne": "Trois", "qualification": "Quatre", "contact": "Cinq"}
    h = texte(liste({f"P{i}": PROJET | {"nom": n, "etape": e} for i, (e, n) in enumerate(noms.items())}, {f"P{i}": INFO for i in range(5)}))
    assert sorted(noms.values(), key=h.index) == ["Deux", "Quatre", "Cinq", "Un", "Trois"]


def test_replier_garde_le_titre_le_nombre_et_l_annulation():
    h = liste({"P1": PROJET, "P2": PROJET | {"archive": True}}, {"P1": INFO, "P2": INFO}, plie=True, dit="Projet archivé.", etat="copie")
    assert 'data-act="projets-plier"' in h and 'aria-expanded="false"' in h and "Mes projets 1" in texte(h) and "Lagnieu" not in h
    assert "projet-annuler" in h and "injoignables" in h
    assert 'aria-expanded="true"' in liste({"P1": PROJET}, {"P1": INFO})


def test_la_recherche_ouvre_la_section_et_cache_ce_qui_ne_va_pas():
    p, i = {"P1": PROJET, "P2": PROJET | {"nom": "Autre"}, "P3": PROJET | {"nom": "Vieux", "archive": True}}, {"P1": INFO, "P2": INFO, "P3": INFO}
    h = liste(p, i, plie=True, garde=["P1"])
    assert "Lagnieu" in h and "Autre" not in h and "Mes projets 1" in texte(h) and "archivé" not in texte(h)
    assert "Vieux" in liste(p, i, garde=["P3"])                              # un projet archivé se retrouve en le cherchant
    assert liste(p, i, garde=[]) == ""


def test_une_recherche_sans_projet_garde_l_annulation_et_les_avis():
    """Supprimer le seul projet trouvé ne doit pas emporter « Annuler », ni une base coupée se lire « aucun projet »."""
    h = liste({}, {}, garde=[], dit="« Lagnieu » supprimé.")
    assert 'data-act="projet-annuler"' in h and "Mes projets" not in h
    assert "injoignables" in liste({}, {}, garde=[], etat="panne") and "Chargement" in liste({}, {}, garde=[], etat="attente")
    assert "Aucun projet" not in liste({}, {}, garde=[], etat="panne")


def test_replie_ne_calcule_aucun_projet():
    assert js("(() => { let n = 0; C.liste(v.p, () => { n++; return v.i; }, { plie: true }); C.liste(v.p, () => { n += 10; return v.i; }, {}); return n; })()", p={"P1": PROJET}, i=INFO) == "10"


def test_le_nom_de_la_centrale_ne_se_repete_pas():
    assert texte(liste({"P1": PROJET | {"nom": "Mairie, 250 kW"}}, {"P1": INFO})).count("Mairie") == 1
