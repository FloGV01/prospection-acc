"""La fiche d'une batterie (app/batterie-fiche.js) et la liste des sites (app/batterie-liste.js) : ce qui se dessine, ce qui s'écrit."""
import json
import re

import pytest

from test_batterie_vue import A, ACHAT, APP, B, C, CENTRALE, PETITS, appeler, ecrans, texte

# La fiche entière, telle qu'elle est : la page, l'app et l'enregistrement sont remplacés. o.lignes : ce que Florent a déjà écrit, comme dans la base.
# Z : ce qui est à l'écran. envois : ce qui part à l'enregistrement. simulations : combien de fois le moteur a simulé une année de batterie. dessous : la centrale et le calcul de la fiche solaire, ouverte dessous.
# Un minuteur attend passer(), comme dans la page : au doigt, « change » et « click » arrivent avant lui. emettre() passe par les vrais écouteurs de la fiche.
PAGE = """
const Affinage = R("affinage"), Bp = R("bp"), Projets = R("projets"), Calculs = R("calculs"), Onglets = R("onglets"), Batterie = B, BatterieVue = V;
const Z = {}, envois = [], erreurs = [], dits = [], listes = [], console = { error: x => erreurs.push(x.message) }; let simulations = 0;
const ecouteurs = [], ecouter = { addEventListener: (type, f) => ecouteurs.push([type, f]) }, document = { activeElement: null, ...ecouter };
const element = id => ({ id, html: "", textContent: "", lus: [], scrollTop: 0, attributs: {}, caler(v) { this.choisi = v; }, setAttribute(k, v) { this.attributs[k] = v; }, contains: z => !!z?.dedans, focus() { document.activeElement = this; } });
for (const s of ["#b-batteries", "#accueil .defile", "#bat-corps", "#bat-resultat", "#bat-onglets", "#bat-titre h2", "#bat-titre p", "#bat-annulation", "#bat-garde", "#fiche-batterie .defile", ...Onglets.NOMS.map(([k]) => "#bat-o-" + k)]) Z[s] = element(s); Z["#fiche-batterie"] = ecouter; const cases = []; Z["#batteries"] = { ...element("#batteries"), addEventListener: (type, f) => cases.push(f) }; Z["#bat-barre"] = element("#bat-barre");
const minuteurs = [], passer = () => { while (minuteurs.length) minuteurs.shift()(); }, setTimeout = (f, n, ...a) => minuteurs.push(() => f(...a));
const emettre = (type, target, plus = {}) => { for (const [t, f] of ecouteurs) if (t === type) f({ target, preventDefault() {}, ...plus }); };
const Outils = { $: s => Z[s] || null, $$: (s, z) => z?.lus || lignesListe(), segments() {}, remplacer: (z, h) => { z.html = h; }, fleches() {}, dire: (z, t) => { if (t) dits.push(t); }, ENREGISTRE: { ok: "Enregistré", envoi: "Envoi" } };
/* Les cases de la liste, lues dans ce qui est dessiné. */
const lignesListe = () => [...Z["#batteries"].html.matchAll(/data-site="([^"]+)"/g)].map(m => ({ dataset: { site: m[1] }, focus() { document.activeElement = this; } }));
const moteur = { annee: 2025, talon: x => x.kw, partage: (la, l) => ({ total_kwh: 1000, par: Object.fromEntries(l.map(x => [x.cle, 10])) }), stocker: (la, l, bat) => { simulations++; return { surplus_kwh: 9e5, charge: bat.map(x => x.kwh), rendu: bat.map(x => x.kwh * .85) }; } };
const zones = [{ epci: "240100883", nom: "Zone A" }], tout = { ...o.lignes }; let apresEcrire = () => {};
const app = { batterie: o.sans ? null : CFG, moteur, zoneOuverte: "240100883", centrales: o.centrales || [{ ...o.centrale, voisins: [] }], voisins: o.voisins, questions: {}, projet: o.projet || null, etatsDe: (id, projet) => etatsDe(id, projet), ou: id => app.centrales.some(x => x.id === id) ? null : (o.ailleurs || {})[id] ?? null, nomDe: id => "Centrale " + id, get raccordements() { return app.batterie ? Batterie.lignes(app.bp, app.batterie) : {}; }, nomZone: id => zones.find(z => z.epci === id)?.nom || "",
  corrections: { tout: () => tout, bilan: () => "ok", ecrire: x => { envois.push(x); Object.assign(tout, x); relire(); apresEcrire(); } }, versBatteries: () => listes.push("liste"), ouvrirBatterie: id => listes.push(id),
  leProjet: la => { const p = app.projets[app.projet]; return p?.centrale === la.id ? p : null; }, plan: la => { const p = app.leProjet(la); return p ? Projets.plan(app.bp, p) : app.bp; }, taillesDe: la => { const p = app.leProjet(la); return p ? p.tailles : app.tailles[la.id] || {}; }, portee_ecriture: la => app.leProjet(la) ? app.projet : la.id,
  boucle: (id, p, la) => { const ps = [la, ...app.centrales.filter(x => x.id in p.producteurs)]; return ps.length > 1 ? { producteurs: ps, voisins: ps.flatMap(x => x.voisins) } : null; }, affinageDe: (la, id) => { const p = app.projets[id], boucle = p && app.boucle(id, p, la); return p ? { ...Projets.vue(app.affinages[la.id], p), ...(boucle ? { boucle } : {}) } : app.affinages[la.id]; } };
const C = app.centrales, relire = () => { Object.assign(app, Affinage.depuisLignes(tout)); app.engages = Affinage.engagements(app.affinages); }; relire();
const dessous = (() => { const c = { nom: "Centrale du Lac", voisins: [], ...o.centrale }, l = o.voisins.map(x => ({ nom: "Voisin " + x.cle, mention_nom: "confirmée", haut: [70, 80, 90], ...x })), dedans = l.filter(x => ["recruter", "accord"].includes(x.etat));
  return { c, e: { centrale: c, rangs: dedans, gardes: dedans, hors: l.filter(x => !dedans.includes(x)), plancher: [50, 60, 70] } }; })();
app.fiche = { calcul: () => dessous, ecrire: x => app.corrections.ecrire(x), nomDe: x => x.nom || "Voisin " + x.cle };
const champ = (dataset, value, type = "range") => ({ dataset, value: String(value), defaultValue: "", type, min: 0, max: 1000, isConnected: true, dedans: true, style: { setProperty(k, x) { this[k] = x; } }, setAttribute(k, x) { this[k] = x; }, closest: () => null, focus() { document.activeElement = this; }, blur() { document.activeElement = null; emettre("change", this); emettre("focusout", this); } });
const taper = (value, dataset = { bat: "bat_prix" }) => { const z = champ(dataset, value, "text"); document.activeElement = z; return z; }, bouton = dataset => { const b = { dataset, closest: s => s === "button" ? b : null }; return b; }, toucher = dataset => emettre("click", bouton(dataset));
"""


def module(nom, variable):
    """Le corps d'un module de la page : ses fonctions restent visibles, et ce qu'il rend prend le nom donné."""
    corps = (APP / f"{nom}.js").read_text().split(" = app => {\n", 1)[1].rsplit("\n};", 1)[0]
    avant, rendu = corps.rsplit("\nreturn {", 1)
    return f"{avant}\nconst {variable} = {{{rendu}"


def fiche(corps, **o):
    """Exécute le corps dans la fiche d'une batterie, ouverte sur sa centrale à l'onglet demandé. o.zone : sur le groupe de sites de la zone."""
    etats = (APP / "app.js").read_text().split("\nfunction etatsDe(", 1)[1].split("\n}\n", 1)[0]      # la vraie : ce que la page donne à pris()
    liste = f"app.batteries = (() => {{ {module('batterie-liste', 'LISTE')}\nreturn LISTE; }})();"
    return appeler(f"{PAGE}\nfunction etatsDe({etats}\n}}\n{liste}\n{{ {module('batterie-fiche', 'MODULE')}\nMODULE.ouvrir(o.zone); onglet = o.onglet || 'centrale'; for (const z of Object.values(Z)) z.html = ''; simulations = erreurs.length = 0;\n{corps} }}", **o)


def poser(**lignes):
    return {k: {"valeur": x} for k, x in lignes.items()}


PROJET = poser(j_Pabcdefgh_nom="Essai", j_Pabcdefgh_centrale="c1")
DEDANS = {"voisins": [A | {"etat": "recruter"}, B, C, *PETITS]}


def test_sans_reglages_la_fiche_solaire_n_a_pas_de_carte_batterie():
    """Les données de Florent n'ont pas encore ces réglages : rien ne se calcule, rien ne s'affiche, aucune erreur."""
    carte = "const n = erreurs.length, h = MODULE.carte(dessous.c, dessous.e); return [h, erreurs.length - n, simulations];"
    assert fiche(carte, sans=True) == ["", 0, 0]
    assert fiche("app.moteur = null;" + carte) == ["", 0, 0] and fiche("return MODULE.carte(dessous.c, null);") == ""


def test_la_carte_de_la_fiche_solaire_mene_a_la_batterie():
    """Une ligne, le rendement, un bouton. Rien ne se simule pour elle."""
    h, n, erreurs = fiche("return [MODULE.carte(dessous.c, dessous.e), simulations, erreurs];")
    assert texte(h).split("\n\n")[1:3] == ["Et une batterie ?", "1 400 kW possibles ici, sur la ligne du solaire et chez deux voisins."] and "Ouvrir la batterie" in h and 'data-fiche="batterie"' in h and [n, erreurs] == [0, []]
    fiche_solaire = (APP / "fiche.js").read_text()
    assert "batterie: () => app.ouvrirBatterie()" in fiche_solaire and fiche_solaire.count('id="bat-carte"') == 1 and "app.ficheBatterie.carte(c, e)" in fiche_solaire
    h, erreurs = fiche("moteur.talon = () => { throw new Error('courbe absente'); }; return [MODULE.carte(dessous.c, dessous.e), erreurs];")
    assert "n'a pas pu être calculée" in h and erreurs == ["courbe absente"]      # le reste de la fiche est déjà dessiné


def test_sans_partage_l_ecran_dit_qu_il_attend():
    lire = "rafraichir(); return [Z['#bat-corps'].html, erreurs];"
    for avant, mot in (("app.moteur = null;", "Calcul en cours"), ("app.moteur = null; app.panne = true;", "vérifie ta connexion"), ("dessous.e = null;", "Calcul en cours")):
        h, erreurs = fiche(avant + lire)
        assert mot in h and erreurs == [], avant
    assert "Une batterie commune ?" in texte(fiche("app.moteur = null; rafraichir(); app.moteur = moteur;" + lire)[0])


def test_seul_l_onglet_ouvert_se_calcule():
    for onglet, titre in (("centrale", "Une batterie commune"), ("recruter", "Qui peut rejoindre"), ("prix", "Effet sur la boucle"), ("parametres", "Le partage")):
        h, n, erreurs = fiche("rafraichir(); return [Z['#bat-corps'].html, simulations, erreurs];", onglet=onglet, **DEDANS)
        assert titre in h and (n > 0) == (onglet == "prix") and erreurs == [], onglet
    code = (APP / "fiche.js").read_text()
    corps = code.split("\nfunction rafraichir(", 1)[1].split("\n}\n", 1)[0]
    assert corps.count("app.ficheBatterie.rafraichir();") == 1 and corps.index("retenir();") < corps.index("app.ficheBatterie.rafraichir();")      # la centrale d'abord, sa batterie ensuite


def test_une_simulation_ne_se_refait_que_si_le_groupe_change():
    """Le moteur simule un an par pas de 15 minutes : lui seul reste en mémoire. Le coût et le gain suivent chaque réglage."""
    r = fiche("""const n = [], voir = () => { rafraichir(); n.push(simulations); return Z["#bat-corps"].html; }, un = voir(), deux = voir();
      ecrire({ b_c1_bat_entretien: { valeur: 9 } }); const trois = voir(); ecrire({ h_c1_a: { valeur: 100 } }); voir(); dessous.e = { ...e, gardes: e.gardes.map(x => ({ ...x, kwh_an: x.kwh_an / 2 })) }; voir(); app.moteur = { ...moteur }; voir();
      return [n, un === deux, un === trois];""", onglet="prix", **DEDANS)
    assert r == [[2, 2, 2, 4, 5, 7], True, False]
    production = """const n = [], voir = la => { dessous.e = { ...e, centrale: { ...c, ...la } }; rafraichir(); n.push(simulations); };
      for (const la of [{ production: "pv", kwh_an: 2e6 }, { production: "pv", kwh_an: 2e6 }, { production: "hydro", kwh_an: 2e6 }, { production: "hydro", kwh_an: 3e6 }, { production: "hydro", kwh_an: 3e6, dedie_kwh: 1e6 }, { production: "pv", kwh_an: 2e6 }]) voir(la); return n;"""
    assert fiche(production, onglet="prix", **DEDANS) == [2, 2, 4, 6, 8, 8]      # une autre production, une autre simulation ; la première est encore en mémoire


def test_les_simulations_d_une_zone_ne_restent_pas():
    """Elles gardaient les courbes de la zone d'avant en mémoire jusqu'à la prochaine ouverture de BP."""
    r = fiche("const vu = () => [simulees.moteur === moteur, simulees.l.size]; rafraichir(); const avant = vu(); MODULE.oublier(); const apres = vu(); rafraichir(); return [avant, apres, vu(), simulations, erreurs];", onglet="prix", **DEDANS)
    assert r == [[True, 2], [False, 0], [True, 2], 4, []]
    installer = (APP / "app.js").read_text().split("\nfunction installer(", 1)[1].split("\n}\n", 1)[0]
    assert installer.count("app.ficheBatterie.oublier();") == 1 and installer.count("app.batteries.oublier();") == 1


def test_toutes_ne_lit_que_les_reglages_communs_et_seulement_dans_parametres():
    lignes = poser(b_c1_bat_hotes=25, b_tous_bat_hotes=15, b_tous_bat_annee=2029)
    lire = "return [batterie().hyp.bat_hotes[1], batterie().hyp.bat_annee[1], batterie().portee, batterie().propres];"
    assert fiche(lire, onglet="parametres", lignes=lignes) == [25, 2029, "c1", True]
    assert fiche("GESTES.batPortee({ dataset: { v: 'tous' } });" + lire, onglet="parametres", lignes=lignes) == [15, 2029, "tous", True]
    assert fiche("batv.portee = 'tous';" + lire, onglet="prix", lignes=lignes) == [25, 2029, "c1", True]
    assert fiche(lire, onglet="parametres", lignes=poser(b_tous_bat_hotes=15, b_c1_duree_ferme=10)) == [15, 2028, "c1", False]


def test_tirer_un_curseur_n_ecrit_rien():
    r = fiche("""rafraichir(); const z = champ({ bat: "bat_hotes" }, 30), ecran = Z["#bat-corps"]; ecran.lus = ["bat_hotes", "bat_kw", "a"].map(k => ({ dataset: { lu: k }, textContent: "" })); ecran.dernier = "x";
      tirerBatterie(z); const un = ecran.lus.map(x => x.textContent); const h = champ({ bat: "h", hote: "a" }, 120); tirerBatterie(h);
      return [un, ecran.lus.map(x => x.textContent), z["aria-valuetext"], h["aria-valuetext"], z.style["--v"], Z["#bat-resultat"].innerHTML.includes("L'investisseur"), envois, ecran.dernier];""", onglet="parametres")
    assert r == [["30\u00a0%", "1\u202f400\u00a0kW", "250\u00a0kW"], ["10\u00a0%", "1\u202f270\u00a0kW", "120\u00a0kW"], "30\u00a0%", "120\u00a0kW", "3%", True, [], None]


@pytest.mark.parametrize("portee, lignes", [("c1", {}), ("Pabcdefgh", PROJET)])
def test_lacher_un_curseur_ecrit_sur_la_centrale_ou_le_projet(portee, lignes):
    """Une taille s'écrit comme elle s'affiche : 30 kW gardés feraient croire ce site pris, alors que l'écran dit 0."""
    r = fiche("""const z = champ({ bat: "bat_hotes" }, 30); lacherBatterie(z); for (const kw of [30, 70, 120, 340]) lacherBatterie(champ({ bat: "h", hote: "a" }, kw)); GESTES.batRegler({ dataset: { cle: "bat_annee", v: "2029" } });
      GESTES.batPortee({ dataset: { v: "tous" } }); lacherBatterie(champ({ bat: "bat_rendement" }, 9.5)); lacherBatterie(champ({ bat: "h", hote: "b" }, 0)); return [envois, z.defaultValue];""", onglet="parametres", lignes=lignes, projet="Pabcdefgh" if lignes else None)
    taille = f"h_{portee}_a"
    assert r == [[poser(**{f"b_{portee}_bat_hotes": 30}), *[poser(**{taille: kw}) for kw in (0, 100, 120, 340)], poser(**{f"b_{portee}_bat_annee": 2029}), poser(b_tous_bat_rendement=9.5), poser(**{f"h_{portee}_b": 0})], "30"]


def test_une_fleche_passe_de_zero_a_la_plus_petite_batterie():
    """De 10 en 10, le clavier resterait bloqué à 0 ou à 100 : rien n'existe entre les deux."""
    r = fiche("""const presser = (key, v, dataset = { bat: "h", hote: "a" }) => { let n = 0; const z = champ(dataset, v); sauterBatterie({ key, target: z, preventDefault: () => n++ }); return [+z.value, n]; };
      return [[presser("ArrowRight", 0), presser("ArrowLeft", 100), presser("ArrowUp", 100), presser("ArrowLeft", 0), presser("ArrowRight", 0, { bat: "bat_garanti" }), presser("Tab", 0)], envois];""", onglet="parametres")
    assert r == [[[100, 1], [0, 1], [100, 0], [0, 0], [0, 0], [0, 0]], [poser(h_c1_a=100), poser(h_c1_a=0)]]


def test_le_prix_du_devis_se_lit_avant_de_s_ecrire():
    r = fiche('const z = []; for (const t of ["318,5", " 2 000 ", "", "1", "0", "0,4", "2001", "abc", "-5"]) { z.push(taper(t)); emettre("change", z.at(-1)); passer(); } return [envois, dits, z.map(z => z.defaultValue)];', onglet="parametres")
    assert r == [[poser(b_c1_bat_prix=x) for x in (318.5, 2000, None, 1)], [appeler("return V.refus(CFG);")] * 5, ["318,5", " 2 000 ", "", "1", *[""] * 5]]


def test_le_plus_petit_prix_n_est_ecrit_qu_a_un_endroit():
    """La phrase et le contrôle lisent le même minimum : 0 veut dire « au barème », 1 est le plus petit prix."""
    assert appeler("return [V.prixMin(CFG), V.prixMin({ reglages: [{ cle: 'bat_prix', min: 50, max: 90 }] }), V.refus({ reglages: [{ cle: 'bat_prix', min: 50, max: 90 }] })];") == [1, 50, "Écris un prix de 50 à 90\u00a0€/kWh."]
    r = fiche('BatterieVue.prixMin = () => 50; for (const t of ["49", "50"]) { emettre("change", taper(t)); passer(); } return [envois, dits.length];', onglet="parametres")
    assert r == [[poser(b_c1_bat_prix=50)], 1]


AVANT = {"c1": "", "tous": "batv.portee = 'tous';", "Pabcdefgh": ""}


@pytest.mark.parametrize("portee", AVANT)
@pytest.mark.parametrize("geste", ["onglet = 'centrale';", "batv.portee = batv.portee === 'tous' ? 'c1' : 'tous';", "c = { ...c, id: 'c9' };", "app.projet = app.projet ? null : 'Pautreprj';", "c = e = null;", "onglet = 'prix'; batv = batNeuf(); app.projet = null; c = { ...c, id: 'c9' };"])
@pytest.mark.parametrize("parti", [False, True])
def test_le_prix_tape_garde_sa_ligne_quoi_que_fasse_le_geste_suivant(portee, geste, parti):
    """Au doigt, le bouton agit avant le minuteur : l'onglet, la portée, la centrale ou le projet ont déjà changé, et le champ a pu quitter la page."""
    for quitter in ("z.defaultValue = ''; emettre('change', z); emettre('focusout', z);", "z.repris = true; emettre('focusout', z);"):
        r = fiche(f"{AVANT[portee]} const z = taper('300'); {quitter} const avant = envois.length; {geste} z.isConnected = {json.dumps(not parti)}; passer(); return [avant, envois, dits, z.defaultValue];",
                  onglet="parametres", lignes=PROJET | poser(j_Pautreprj_nom="Autre", j_Pautreprj_centrale="c1"), projet=portee if portee[0] == "P" else None)
        assert r == [0, [poser(**{f"b_{portee}_bat_prix": 300})], [], "" if parti else "300"], quitter


def test_le_prix_tape_est_garde_avant_le_bouton_touche():
    """Le bouton retrouve le prix dans les lignes, et rien ne s'écrit après lui."""
    for dataset, ensuite in (({"fiche": "batRegler", "cle": "bat_groupe", "v": "1"}, [poser(b_c1_bat_groupe=1)]), ({"fiche": "batOuvrir"}, []), ({"fiche": "batPortee", "v": "tous"}, [])):
        r = fiche(f"const z = taper('300'); emettre('change', z); toucher({json.dumps(dataset)}); const n = envois.length; passer(); return [envois, n];", onglet="parametres")
        assert r == [[poser(b_c1_bat_prix=300), *ensuite], 1 + len(ensuite)], dataset
    # un navigateur qui laisse le curseur dans le champ : le bouton le fait quitter
    assert fiche("taper('300'); toucher({ fiche: 'batPortee', v: 'tous' }); passer(); return [envois, document.activeElement];", onglet="parametres") == [[poser(b_c1_bat_prix=300)], None]


@pytest.mark.parametrize("avant", [None, 250])
def test_revenir_au_depart_gagne_sur_le_prix_qu_on_vient_de_taper(avant):
    """Aucune écriture tardive ne ramène le prix ni n'enlève « Annuler », qui rend le prix tapé."""
    r = fiche("const z = taper('300'); emettre('change', z); toucher({ fiche: 'batDepart' }); passer(); return [envois, annulation, app.plan(c).c1?.bat_prix ?? null];", onglet="parametres", lignes=poser(**({"b_c1_bat_prix": avant} if avant else {})))
    assert r == [[poser(b_c1_bat_prix=300), poser(b_c1_bat_prix=None)], {"lignes": poser(b_c1_bat_prix=300), "texte": "Batteries : retour aux valeurs de départ."}, None]


def test_revenir_au_depart_vide_aussi_le_champ():
    """L'écran d'avant la frappe et celui d'après le retour sont les mêmes : sans cela rien ne se redessine, et le champ montre un prix qui n'est plus enregistré."""
    for t in ("300", "abc"):
        assert fiche(f"Z['#bat-corps'].dernier = 'x'; emettre('change', taper('{t}')); toucher({{ fiche: 'batDepart' }}); return Z['#bat-corps'].dernier;", onglet="parametres") is None, t


def test_un_prix_refuse_ne_deplace_pas_le_bouton_sous_le_doigt():
    """La phrase pousse la page vers le bas : elle attend que le geste soit fini, et ne se dit que si le champ est encore là."""
    for parti in (False, True):
        r = fiche(f"const z = taper('abc'); z.blur(); const avant = dits.length; z.isConnected = {json.dumps(not parti)}; passer(); return [avant, dits.length, envois];", onglet="parametres")
        assert r == [0, 0 if parti else 1, []]


def test_un_ecran_redessine_pendant_la_frappe_n_ecrit_pas_un_prix_a_moitie_tape():
    """L'ancien champ dit qu'il a changé en disparaissant, mais le neuf a repris le texte et le curseur : on lit le neuf, une fois quitté."""
    r = fiche("""const z = taper("30"), n = taper("30"); n.repris = true; emettre("change", z); z.isConnected = false; passer(); const avant = envois.length;
      n.value = "300"; n.blur(); passer(); return [avant, envois];""", onglet="parametres")
    assert r == [0, [poser(b_c1_bat_prix=300)]]


def test_annuler_garde_son_message_jusqu_au_bout():
    """Écrire le prix efface « Annuler » : le bouton passe donc d'abord, le prix tapé après."""
    r = fiche("annulation = { lignes: { b_c1_bat_hotes: { valeur: 25 } }, texte: '' }; emettre('change', taper('300')); toucher({ fiche: 'annuler' }); passer(); return envois;", onglet="parametres")
    assert r == [poser(b_c1_bat_hotes=25), poser(b_c1_bat_prix=300)]


def test_changer_d_onglet_fait_d_abord_quitter_le_champ():
    """La carte ouvre un voisin dès le doigt levé, avant que le champ ne soit quitté. Pour une centrale, voir tests/test_app.py."""
    assert fiche("batv.portee = 'tous'; taper('300'); allerOnglet('recruter'); passer(); return [envois, onglet, document.activeElement.id, Z['#bat-corps'].attributs['aria-labelledby']];", onglet="parametres") == [[poser(b_tous_bat_prix=300)], "recruter", "#bat-o-recruter", "bat-o-recruter"]
    # la saisie découvre que la centrale n'existe plus : la fiche est déjà fermée
    assert fiche("document.activeElement = { dedans: true, blur() { MODULE.fermer(); } }; allerOnglet('recruter'); return [onglet, MODULE.ouverte()];", onglet="parametres") == ["parametres", False]


def test_un_bouton_ne_fait_rien_si_sa_fiche_vient_de_se_fermer():
    """Le prix s'enregistre avant le geste. S'il apprend que la centrale a été supprimée ailleurs, le bouton n'a plus de centrale."""
    r = fiche("apresEcrire = () => { c = e = null; }; emettre('change', taper('300')); toucher({ fiche: 'batRegler', cle: 'bat_groupe', v: '1' }); return envois;", onglet="parametres")
    assert r == [poser(b_c1_bat_prix=300)]


def test_la_fiche_ecoute_la_batterie():
    """Chaque geste passe par le vrai écouteur de la fiche : sans lui, le curseur bougerait sans rien changer."""
    r = fiche("""const ecran = Z["#bat-corps"]; ecran.lus = [{ dataset: { lu: "bat_hotes" }, textContent: "" }]; const z = champ({ bat: "bat_hotes" }, 30); emettre("input", z); const tire = [ecran.lus[0].textContent, envois.length];
      emettre("change", z); const lache = envois.splice(0); const h = champ({ bat: "h", hote: "a" }, 0); emettre("keydown", h, { key: "ArrowRight" }); const fleche = envois.splice(0);
      const p = taper("300"); p.repris = true; emettre("focusout", p); emettre("focusout", p); document.activeElement = null; passer(); const quitte = envois.splice(0); toucher({ fiche: "batRegler", cle: "bat_annee", v: "2029" }); return [tire, lache, fleche, quitte, envois];""", onglet="parametres")
    assert r == [["30\u00a0%", 0], [poser(b_c1_bat_hotes=30)], [poser(h_c1_a=100)], [poser(b_c1_bat_prix=300)], [poser(b_c1_bat_annee=2029)]]
    code = (APP / "batterie-fiche.js").read_text().split("\nconst GESTES = {", 1)[1].split("\n};", 1)[0]
    montres = {g for v in ({}, {"tout": True}, {"ouvert": True}, {"zone": True, "ecrits": True}) for h in ecrans(v=v).values() for g in re.findall(r'data-fiche="(\w+)"', h)} | set(re.findall(r'data-fiche="(\w+)"', appeler("return V.rien({ ...v, zone: true, possibles: [], exclus: [] });")))
    ecrits = set(re.findall(r"(?:^|, |\n  )(\w+): (?:\w+|\([^)]*\)) =>", code))
    assert montres == {"batPortee", "batOuvrir", "batTout", "batRegler", "batDepart", "batVider", "batListe", "onglet"} and ecrits == montres | {"annuler"}


def test_revenir_au_depart_efface_la_portee_choisie_et_s_annule():
    lignes = poser(b_c1_bat_hotes=25, b_c1_duree_ferme=10, b_tous_bat_hotes=15, h_c1_a=0, h_c1_parti=150, h_c2_a=100)
    depart = "GESTES.batDepart(); return [envois, annulation];"
    siennes = {"b_c1_bat_hotes": 25, "h_c1_a": 0, "h_c1_parti": 150}
    assert fiche(depart, onglet="parametres", lignes=lignes) == [[poser(**dict.fromkeys(siennes))], {"lignes": poser(**siennes), "texte": "Batteries : retour aux valeurs de départ."}]
    assert fiche("batv.portee = 'tous';" + depart, onglet="parametres", lignes=lignes) == [[poser(b_tous_bat_hotes=None)], {"lignes": poser(b_tous_bat_hotes=15), "texte": "Batteries, réglages communs : retour aux valeurs de départ."}]
    r = fiche(depart, onglet="parametres", projet="Pabcdefgh", lignes=lignes | PROJET | poser(b_Pabcdefgh_bat_prix=300, h_Pabcdefgh_b=0))
    assert r[0] == [poser(b_Pabcdefgh_bat_prix=None, h_Pabcdefgh_b=None)]
    assert fiche(depart, onglet="parametres", lignes=poser(b_tous_bat_hotes=15)) == [[], {"texte": "Batteries : rien à effacer."}]


def test_une_batterie_en_erreur_le_dit():
    r = fiche("moteur.talon = () => { throw new Error('courbe absente'); }; rafraichir(); return [Z['#bat-corps'].html, Z['#bat-titre h2'].textContent, erreurs];")
    assert "n'a pas pu être calculée" in r[0] and r[1:] == ["Batterie", ["courbe absente"]]


CARTE = [CENTRALE | {"voisins": [["a", 300], ["b", 300]]}, *({"id": i, "voisins": [["a", 300], ["b", 300], ["c", 300]]} for i in ("c2", "c3", "c4", "c5"))]
PRISES = "return batterie().possibles.map(h => [h.cle, h.pris, h.kw]);"


def test_un_site_pris_ailleurs_se_voit_sans_recalculer_l_autre_centrale():
    lignes = poser(h_c2_a=250, h_c3_b=0) | poser(j_Pabcdefgh_nom="Essai", j_Pabcdefgh_centrale="c4", h_Pabcdefgh_c=100)
    assert fiche(PRISES, lignes=lignes, centrales=CARTE) == [["c1", None, 1000], ["a", "c2", 0], ["b", None, 150]]
    assert "Une batterie est déjà prévue chez lui, pour Centrale c2." in texte(fiche("rafraichir(); return Z['#bat-corps'].html;", onglet="recruter", lignes=lignes, centrales=CARTE))


def test_le_voisin_qui_signe_ailleurs_libere_son_site():
    """Une taille écrite chez c2, puis il signe ici : c2 l'a perdu, et il revient si Florent se reprend."""
    r = fiche(f"const voir = () => {{ {PRISES} }}, avant = voir(); ecrire({{ c_c1_a: {{ valeur: {{ etat: 'accord' }} }} }}); const signe = voir(); ecrire({{ c_c1_a: {{ valeur: null }} }}); return [avant, signe, voir(), tout.h_c2_a];",
              lignes=poser(h_c2_a=250), centrales=CARTE)
    pris, libre = [["c1", None, 1000], ["a", "c2", 0], ["b", None, 150]], [["c1", None, 1000], ["a", None, 250], ["b", None, 150]]
    assert r == [pris, libre, pris, {"valeur": 250}]


@pytest.mark.parametrize("lignes, libre", [
    (poser(c_c2_a={"etat": "refus"}), True), (poser(c_c2_a={"etat": "retire"}), True), (poser(c_c2_a={"etat": "accord"}, c_c3_a={"etat": "accord"}), False), (poser(c_c3_a={"etat": "accord"}), True)])
def test_une_reponse_ailleurs_libere_le_site(lignes, libre):
    """Écarté chez c2, ou signé chez un troisième : la taille écrite chez c2 ne tient plus. Un accord chez c2 la garde."""
    [[_, pris, _]] = [h for h in fiche(PRISES, lignes=poser(h_c2_a=250) | lignes, centrales=CARTE) if h[0] == "a"]
    assert pris == (None if libre else "c2")


def test_une_centrale_disparue_ne_reserve_rien_une_autre_zone_si():
    """Le voisin de deux zones : là-bas les voisins ne sont pas chargés, mais un refus se lit encore."""
    lire = lambda **o: dict((h[0], h[1]) for h in fiche(PRISES, centrales=CARTE, **o))["a"]
    assert lire(lignes=poser(h_vieille_a=250)) is None and lire(lignes=poser(h_c9_a=250), ailleurs={"c9": "240100610"}) == "c9"
    assert lire(lignes=poser(h_c9_a=250, c_c9_a={"etat": "refus"}), ailleurs={"c9": "240100610"}) is None and lire(lignes=poser(h_c9_a=250), ailleurs={"c9": ""}) == "c9"


BOUCLE = poser(j_Pabcdefgh_nom="Essai", j_Pabcdefgh_centrale="c2", e_Pabcdefgh_c1={}, h_Pabcdefgh_c1=500, h_Pabcdefgh_a=100)


def test_le_producteur_retire_d_un_projet_reprend_son_site():
    """Sa taille reste dans le projet, sans rien réserver. Remis dans la boucle, il la retrouve."""
    r = fiche(f"const voir = () => {{ {PRISES} }}, avant = voir(); ecrire({{ e_Pabcdefgh_c1: {{ valeur: null }} }}); const seul = voir(); ecrire({{ e_Pabcdefgh_c1: {{ valeur: {{}} }} }}); return [avant, seul, voir(), tout.h_Pabcdefgh_c1];", lignes=BOUCLE, centrales=CARTE)
    avant = [["c1", "c2", 1000], ["a", "c2", 0], ["b", None, 150]]
    assert r == [avant, [["c1", None, 1000], *avant[1:]], avant, {"valeur": 500}]


@pytest.mark.parametrize("portee, lignes", [("c1", poser(h_c1_c5=140)), ("c1", poser(b_c1_bat_hotes=25)), ("Pabcdefgh", PROJET | poser(h_Pabcdefgh_c5=140))])
def test_revenir_au_depart_reste_la_sans_aucun_hote(portee, lignes):
    """Un producteur retiré du projet : plus aucun hôte, mais sa taille est encore écrite. Le bouton l'efface, même si « Toutes » était choisi, et l'écran dit pourquoi il est vide."""
    cas = dict(centrale=ACHAT, voisins=PETITS, onglet="parametres", projet=None if portee == "c1" else portee)
    r = fiche("""batv.portee = "tous"; const voir = () => { rafraichir(); return Z["#bat-corps"].html; }, avant = voir();
      const m = avant.match(/data-fiche="batDepart"[^>]*data-v="([^"]*)"/); toucher({ fiche: "batDepart", v: m && m[1] }); return [avant, envois, voir()];""", lignes=lignes | poser(b_tous_bat_hotes=15), **cas)
    siennes, vide = [k for k in lignes if k[0] in "hb"], "Aucun site ne peut en héberger une aujourd'hui."
    assert "Revenir aux valeurs de départ" in r[0] and "<input" not in r[0]
    assert r[1] == [poser(**dict.fromkeys(siennes))] and vide in r[2] and "batDepart" not in r[2]
    assert vide in fiche("rafraichir(); return Z['#bat-corps'].html;", lignes=poser(b_tous_bat_hotes=15), **cas)      # rien d'écrit ici

# ---------- Le groupe de sites d'une zone ----------

ZONE = {"zone": "240100883", "voisins": [x | {"commune": "Lagnieu", "forme": "industrie", "etat": None} for x in (A, B, C)],
        "centrales": [CENTRALE | {"commune": "Blyes", "nom": "Lac", "voisins": [["a", 300]]}, ACHAT | {"id": "c2", "commune": "Loyettes", "nom": "Pré", "voisins": [["a", 300]]}]}
GROUPE = poser(h_240100883_a=250, h_240100883_b=150)
VU = "Z['#bat-corps'].html"


def test_le_groupe_d_une_zone_a_ses_quatre_onglets():
    for onglet, mot in (("centrale", "Deux batteries, pilotées comme une seule"), ("recruter", "Les sites de ton groupe"), ("prix", "Aucun : ce groupe vend de la réserve, il ne partage pas de solaire."), ("parametres", "Vider le groupe")):
        h, erreurs, n = fiche(f"rafraichir(); return [{VU}, erreurs, simulations];", lignes=GROUPE, onglet=onglet, **ZONE)
        t = texte(h)
        assert mot in t and erreurs == [] and n == 0 and not re.search(r"—|–|NaN|undefined|\bnull\b|\[object", h), onglet
        assert "Voisin a" in t and "Voisin b" in t and "Voisin c" not in t and "Centrale du Lac" not in t, onglet
    assert fiche("rafraichir(); return [Z['#bat-titre h2'].textContent, Z['#bat-titre p'].textContent.replace(/[\\u00a0\\u202f]/g, ' ')];", lignes=GROUPE, **ZONE) == ["Batterie commune, 2 sites", "Voisin a et Voisin b, 400 kW"]


def test_un_reglage_du_groupe_s_ecrit_sur_sa_zone():
    """Les réglages propres au groupe ne touchent aucune centrale. « Toutes » reste commun à toutes les batteries."""
    r = fiche("""lacherBatterie(champ({ bat: "bat_hotes" }, 30)); lacherBatterie(champ({ bat: "h", hote: "a" }, 120)); const seul = batterie().hyp.bat_hotes[1];
      GESTES.batPortee({ dataset: { v: "tous" } }); lacherBatterie(champ({ bat: "bat_rendement" }, 9)); return [envois, seul, lire(dessous.c, dessous.e).hyp.bat_hotes[1], lire(dessous.c, dessous.e).hyp.bat_rendement[1]];""", lignes=GROUPE, onglet="parametres", **ZONE)
    assert r == [[poser(b_240100883_bat_hotes=30), poser(h_240100883_a=120), poser(b_tous_bat_rendement=9)], 30, 10, 9]


def test_revenir_au_depart_garde_les_sites_et_vider_garde_les_reglages():
    lignes = GROUPE | poser(b_240100883_bat_hotes=25, h_c1_b=0)
    r = fiche("const faire = g => { toucher({ fiche: g }); return [envois.splice(0), annulation.texte]; }; return [faire('batDepart'), (toucher({ fiche: 'annuler' }), envois.splice(0)), faire('batVider'), (toucher({ fiche: 'annuler' }), envois.splice(0)), tout];", lignes=lignes, onglet="parametres", **ZONE)
    reglage = poser(b_240100883_bat_hotes=25)
    assert r == [[[poser(b_240100883_bat_hotes=None)], "Batteries : retour aux valeurs de départ."], [reglage], [[poser(h_240100883_a=None, h_240100883_b=None)], "Groupe vidé."], [GROUPE], lignes]


def test_un_groupe_vide_mene_a_la_liste():
    h, listes = fiche(f"rafraichir(); toucher({{ fiche: 'batListe' }}); return [{VU}, listes];", **ZONE)
    assert "Aucun site choisi." in texte(h) and "Choisir des sites" in h and "batVider" not in h and listes == ["liste"]
    for onglet in ("recruter", "prix", "parametres"):
        assert "Aucun site choisi." in texte(fiche(f"rafraichir(); return {VU};", onglet=onglet, **ZONE)), onglet


def test_un_site_du_groupe_devenu_trop_petit_dit_pourquoi():
    """Son raccordement écrit ne laisse plus de place : le champ reste là, pour le corriger."""
    h = fiche(f"rafraichir(); return {VU};", lignes=poser(h_240100883_a=250, b_a_bat_ligne=350), **ZONE)
    t = texte(h)
    assert "Aucun de tes sites choisis ne peut héberger une batterie aujourd'hui." in t and "Voisin a : avec sa consommation, elle dépasserait son raccordement de 350 kW." in t
    assert 'data-bat="bat_ligne"' in h and 'data-site="a"' in h and "Vider le groupe" in h


def test_un_site_ne_porte_qu_une_batterie_zone_ou_centrale():
    """Le premier qui l'écrit le garde, des deux côtés, et chaque écran dit où elle est prévue."""
    autre = fiche("return lire(dessous.c, dessous.e).possibles.map(h => [h.cle, h.pris, h.kw]);", lignes=poser(h_240100883_a=250), **ZONE)
    assert autre == [["c1", None, 1000], ["a", "240100883", 0], ["b", None, 150]]
    h = fiche(f"rafraichir(); return {VU};", lignes=poser(h_240100883_a=250), onglet="recruter", **(ZONE | {"zone": None}))
    assert "Une batterie est déjà prévue chez lui, dans ton groupe de sites, zone Zone A." in texte(h)
    liste = fiche("app.batteries.montrer(true); return Z['#batteries'].html;", lignes=poser(h_c1_a=250), **ZONE)
    assert "Une batterie y est déjà prévue, pour Centrale c1." in texte(liste)


# ---------- La liste de l'accueil ----------

LISTE = "const voir = () => [...Z['#batteries'].html.matchAll(/data-site=\"([^\"]+)\"[^>]*?( checked)?>/g)].map(m => m[1] + (m[2] ? '*' : '')), cocher = (cle, checked) => cases[0]({ target: { dataset: { site: cle }, checked } }), geste = (k, v) => app.batteries.actions[k]({ dataset: { v } }); app.batteries.montrer(true);"


def test_la_liste_part_des_sites_assez_gros():
    l, h, barre, erreurs = fiche(LISTE + "return [voir(), Z['#batteries'].html, [Z['#bat-barre'].hidden, Z['#bat-barre'].html], erreurs];", **ZONE)
    t = texte(h)
    assert l == ["a", "b", "c1"] and barre == [True, ""] and erreurs == []
    for mot in ("Où poser une batterie", "Aucun site n'atteint 8 % en normal. 1 sur 2 finit au-dessus de zéro.", "Un site n'a aucune centrale de la zone à côté : la réserve se vend sans boucle.", "Lagnieu, industrie", "Blyes, 2 365 kW de solaire", "Les autres ne peuvent pas : 1 en obligation d'achat."):
        assert mot in t, mot


def test_cocher_pose_la_batterie_proposee_decocher_l_oublie():
    r = fiche(LISTE + "cocher('a', true); app.batteries.changer(); const un = [voir(), Z['#bat-barre'].hidden, Z['#bat-barre'].html]; cocher('b', true); cocher('a', false); cocher('inconnu', true); geste('bat-groupe'); return [un, envois, listes];", **ZONE)
    assert r[0][:2] == [["a*", "b", "c1"], False] and "Un site, 250 kW" in texte(r[0][2]) and "0,1 % par an en normal, estimé" in texte(r[0][2])
    assert r[1:] == [[poser(h_240100883_a=250), poser(h_240100883_b=150), poser(h_240100883_a=None)], ["240100883"]]


def test_le_filtre_et_ce_qui_s_oublie_avec_la_zone():
    r = fiche(LISTE + "geste('bat-filtre', 'pres'); const pres = voir(); geste('bat-filtre', 'sans'); const sans = voir(); app.batteries.oublier(); app.batteries.changer(); return [pres, sans, voir()];", **ZONE)
    assert r == [["a", "c1"], ["b", "c1"], ["a", "b", "c1"]]


def test_une_reponse_solaire_n_ecarte_personne_de_la_liste():
    """Refuser une boucle solaire n'est pas refuser une batterie : ce n'est pas la même demande. La taille écrite dans le groupe tient aussi."""
    lignes = GROUPE | poser(c_c1_a={"etat": "refus"}, c_c1_b={"etat": "accord"})
    assert fiche(LISTE + "return [voir(), batterie().groupe.map(h => h.cle)];", lignes=lignes, **ZONE) == [["a*", "b*", "c1"], ["a", "b"]]


def test_la_liste_dit_ce_qui_lui_manque():
    """Jamais un écran blanc : réglages absents, partage pas encore chargé, panne, ou calcul en erreur."""
    lire = "app.batteries.montrer(true); return [Z['#batteries'].html, Z['#batteries'].hidden, Z['#bat-barre'].hidden, erreurs];"
    sans = ZONE | {"zone": None}
    for avant, mot, erreurs, plus in (("", "Elles sont à refaire pour cette zone.", [], {"sans": True}), ("app.moteur = null;", "Calcul en cours", [], {}), ("app.moteur = null; app.panne = true;", "recharge la page", [], {}),
                                      ("moteur.talon = () => { throw new Error('courbe absente'); };", "n'a pas pu être calculée", ["courbe absente"], {})):
        h, cachee, barre, vues = fiche(avant + lire, **(sans | plus))
        assert mot in h and cachee is False and barre is True and vues == erreurs, mot
    assert fiche("app.batteries.montrer(true); app.batteries.montrer(false); return [Z['#batteries'].hidden, Z['#bat-barre'].hidden, app.batteries.ouverte()];", lignes=GROUPE, **sans) == [True, True, False]


def test_un_site_qui_ne_tient_plus_se_decoche_et_un_raccordement_s_efface():
    lignes = GROUPE | poser(b_a_bat_ligne=350)
    r = fiche(LISTE + "const t = Z['#batteries'].html, avant = voir(), barre = Z['#bat-barre'].html; app.batteries.actions['bat-ligne']({ dataset: { v: 'a' } }); app.batteries.changer(); const rendu = voir(); app.corrections.ecrire({ b_a_bat_ligne: { valeur: 350 } }); app.batteries.changer(); cocher('a', false); app.batteries.changer(); return [t, avant, barre, rendu, envois, voir()];", lignes=lignes, **ZONE)
    assert re.search(r"À revoir\s+1", texte(r[0])) and r[1] == ["a*", "b*", "c1"] and "Un site, 150 kW" in texte(r[2]) and "Un site à revoir" in texte(r[2])
    assert r[3] == ["a*", "b*", "c1"] and [r[4][0], r[4][-1]] == [poser(b_a_bat_ligne=None), poser(h_240100883_a=None)]
    assert r[5] == ["b*", "c1"]      # il n'est plus dans le groupe, mais « À revoir » garde son raccordement à effacer
    assert 'data-act="bat-ligne" data-v="a"' in r[0]


def test_le_classement_ne_suit_pas_un_prix_negocie_pour_le_groupe():
    """Un devis ou une offre écrits pour tout le groupe ne valent pas pour un site seul de 100 kW. La barre, elle, en tient compte."""
    lire = LISTE + "return [Z['#batteries'].html, Z['#bat-barre'].html];"
    avant, apres, commun = [fiche(lire, lignes=GROUPE | x, **ZONE) for x in ({}, poser(b_240100883_bat_prix=180), poser(b_tous_bat_prix=180))]
    assert "Aucun site n'atteint 8 % en normal. 1 sur 2 finit au-dessus de zéro." in texte(avant[0]) and "Aucun site n'atteint 8 % en normal. 1 sur 2 finit au-dessus de zéro." in texte(apres[0])
    assert "ses propres réglages" in texte(apres[0]) and "ses propres réglages" not in texte(avant[0]) and apres[1] != avant[1]
    assert "2 sites atteignent 8 % en normal" in texte(commun[0]) and commun[1] == apres[1]


def test_deplier_la_liste_garde_la_place_et_va_au_premier_ajoute():
    l = [A | {"cle": f"x{i:02}", "kw": 400 - i, "commune": "Lagnieu", "forme": "industrie", "etat": None} for i in range(14)]
    r = fiche(LISTE + "const d = Z['#accueil .defile']; d.scrollTop = 120; const n = voir().length; geste('bat-tous'); const vu = [n, voir().length, document.activeElement?.dataset?.site, d.scrollTop]; document.activeElement = null; geste('bat-tous'); return [...vu, voir().length, document.activeElement];", **(ZONE | {"voisins": l, "centrales": []}))
    assert r == [10, 14, "x10", 120, 10, None]


def test_annuler_apres_une_saisie_annule_quand_meme():
    """Toucher « Annuler » quitte le champ : sa valeur s'écrit, et l'écriture oubliait ce qu'il fallait annuler."""
    r = fiche("""toucher({ fiche: "batVider" }); envois.length = 0; taper("200"); const b = bouton({ fiche: "annuler" }), cible = { ...b, closest: s => s === "button" || s.includes("annuler") ? b : null };
      emettre("pointerdown", cible); document.activeElement.blur(); passer(); emettre("click", cible); return [envois, erreurs];""", lignes=GROUPE, onglet="parametres", **ZONE)
    assert r == [[poser(b_240100883_bat_prix=200), GROUPE], []]
    assert fiche("toucher({ fiche: 'annuler' }); return [envois, erreurs];", lignes=GROUPE, **ZONE) == [[], []]


def test_un_projet_supprime_pendant_la_saisie_ne_laisse_rien_a_la_centrale():
    """Le prix tapé était pour ce projet. Un raccordement, lui, est un fait sur le site : il s'écrit quand même."""
    corps = "rafraichir(); const z = taper('200', %s); delete app.projets.Pabcdefgh; rafraichir(); const vu = z.value; z.blur(); passer(); return [vu, envois];"
    assert fiche(corps % "{ bat: 'bat_prix' }", lignes=PROJET, projet="Pabcdefgh", onglet="parametres")[0] == ""
    assert fiche(corps % "{ bat: 'bat_ligne', site: 'a' }", lignes=PROJET, projet="Pabcdefgh", onglet="parametres") == ["200", [poser(b_a_bat_ligne=200)]]


def test_un_groupe_dit_ses_centrales_et_ceux_qui_ne_tiennent_plus():
    lignes = poser(h_240100883_c1=500, h_240100883_c2=500)
    prospect, reglages = [texte(fiche(f"rafraichir(); return {VU};", lignes=lignes, onglet=x, **ZONE)) for x in ("recruter", "parametres")]
    assert "Aucun consommateur, une centrale" in prospect and re.search(r"Lac touche .* €\. Par an, en normal", prospect)
    for t in (prospect, reglages):
        assert "Pré : en obligation d'achat, la batterie se chargerait au solaire seulement." in t


def test_le_clavier_ne_se_perd_pas_quand_un_bouton_disparait():
    r = fiche("""const ecran = Z['#bat-corps']; document.activeElement = { dedans: true, dataset: {} }; Object.defineProperty(ecran, "html", { set() { document.activeElement = null; }, get() { return ""; } });
      rafraichir(); return document.activeElement?.id;""", lignes=GROUPE, onglet="parametres", **ZONE)
    assert r == "#bat-o-parametres"
