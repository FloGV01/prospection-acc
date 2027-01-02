/* La fiche d'une batterie : celle d'une centrale ou d'un projet, ouverte par-dessus la fiche solaire, ou le groupe de sites d'une zone.
   batterie.js calcule, batterie-vue.js écrit les textes, batterie-liste.js choisit les sites. Ici : ce que l'écran lit, et les gestes. */
const BatterieFiche = app => {
const { $, $$, segments, remplacer, fleches, dire, ENREGISTRE } = Outils, A = Affinage;
const VUES = { centrale: "analyse", recruter: "prospect", prix: "bp", parametres: "parametres" }, corps = "#bat-corps";
/* zone : le code de la zone pour son groupe de sites, sinon null. c et e : la centrale et le calcul de la fiche solaire, ouverte dessous. Pour une zone, c ne porte que son code, et il n'y a pas de boucle. */
let zone = null, c = null, e = null, onglet = "centrale", hauteurs = {}, annulation = null, retenue = null, ecrits = false, sur = null;
const batNeuf = () => ({ portee: "", ouvert: false, tout: false }); let batv = batNeuf(), simulees;

/* ---------- Ce que l'écran lit ---------- */
/* Simuler une année de batterie est long : ce calcul seul reste en mémoire, tant que la production, les voisins et les tailles ne changent pas. Il s'oublie avec sa zone. */
const oublierSimulations = (moteur = null) => { simulees = { moteur, l: new Map() }; }; oublierSimulations();
function simuler(la, voisins, batteries, rendement) {
  if (simulees.moteur !== app.moteur || simulees.l.size > 20) oublierSimulations(app.moteur);
  const cle = JSON.stringify([la.production, la.dedie_kwh ?? la.kwh_an, voisins.map(v => [v.cle, v.forme, v.kwh_an]), batteries, rendement]), { l } = simulees;
  if (!l.has(cle)) l.set(cle, app.moteur.stocker(la, voisins, batteries, rendement)); return l.get(cle);
}
/* « Toutes » se choisit et se lit dans Paramètres. Ailleurs, l'écran donne toujours le résultat de cette batterie. */
const porteeBat = () => onglet === "parametres" && batv.portee === "tous" ? "tous" : c.id;
/* Dans la fiche, « cette batterie » ; dans la base, le projet ouvert, la centrale ou la zone. */
const ecrireSur = portee => portee === c.id ? app.portee_ecriture(c) : portee;
/* Une batterie, quel que soit l'écran. la : la centrale, ou { id } pour une zone ; calcul : celui de sa boucle, null pour une zone.
   tenu : le curseur qu'on tire, pas encore écrit. { cle, valeur } pour un réglage, { hote, valeur } pour une taille. */
function lire(la, calcul, { tenu = {}, portee = la.id, energie = false } = {}) {
  const cfg = app.batterie, plan = app.plan(la), lus = portee === "tous" ? { tous: plan.tous } : plan, hyp = Batterie.lire(cfg, tenu.cle ? { ...lus, [portee]: { ...lus[portee], [tenu.cle]: tenu.valeur } } : lus, la.id), annee = hyp.bat_annee[1];
  const ecrites = app.taillesDe(la), tailles = tenu.hote ? { ...ecrites, [tenu.hote]: tenu.valeur } : ecrites, boucle = calcul?.centrale || la, liste = app.batteries;
  const h = calcul ? Batterie.hotes({ e: calcul, moteur: app.moteur, cfg, annee, tailles, lignes: app.raccordements, pris: Batterie.pris({ tailles: app.tailles, projets: app.projets, centrales: boucle.producteurs || [boucle], etats: app.etatsDe }) }) : Batterie.choisis(liste.sites(hyp, tailles));
  const siennes = calcul ? boucle.producteurs || [boucle] : app.centrales.filter(p => [...h.possibles, ...h.exclus].some(x => x.cle === p.id)), groupe = h.possibles.filter(x => x.kw > 0), etude = Batterie.etudier(groupe, hyp, cfg);
  const propres = Object.keys(plan[la.id] || {}).some(k => k.startsWith("bat_")), projet = app.leProjet(la), voisin = cle => [...calcul.rangs, ...calcul.hors].find(v => v.cle === cle);
  return { ...h, groupe, hyp, cfg, etude, energie: energie && calcul && etude ? Batterie.energie({ moteur: { ...app.moteur, stocker: simuler }, e: calcul, groupe, etude, cfg, entretien: hyp.bat_entretien[1] }) : null, court: Batterie.bref(groupe, hyp, cfg),
    alertes: Batterie.alertes(groupe, annee, cfg), contrats: siennes.map(p => ({ cle: p.id, contrat: Batterie.contrat(p, annee), suppose: Batterie.suppose(p) })), crete_inconnue: siennes.some(p => p.crete_inconnue),
    aussi: cle => Batterie.aussi(cle, app.centrales, calcul ? siennes : []), centrale_de: app.nomDe, zone_de: app.nomZone, nom: cle => { const p = siennes.find(p => p.id === cle); return p ? p.titre || Calculs.titre(p) : calcul ? app.fiche.nomDe(voisin(cle)) : liste.nom(cle); },
    zone: !calcul, sujet: projet?.nom || (calcul ? Calculs.titre(la) : ""), portee, id: la.id, projet: !!projet, propres, ecrits: propres || Object.keys(ecrites).length > 0, ouvert: batv.ouvert, tout: batv.tout };
}
const batterie = tenu => lire(c, e, { tenu, portee: porteeBat(), energie: onglet === "prix" });

/* ---------- Dessin ---------- */
const RATE = `<div class="pan"><h3>Une batterie commune</h3><p>Elle n'a pas pu être calculée.</p></div>`, ATTENTE = t => `<p class="cap" role="status">${t}</p>`;
function rafraichir() {
  if (!c) return; if (!zone) ({ c, e } = app.fiche.calcul()); if (!c) return; let t = ["Batterie", ""], h;
  /* Son projet a été supprimé ailleurs pendant la saisie : ce prix était pour lui, il ne passe pas à la centrale. */
  const ou = app.portee_ecriture(c), dedans = $(corps).contains(document.activeElement), z = enSaisie(); if (sur !== ou && z?.dataset.bat === "bat_prix") { z.value = z.defaultValue; z.repris = false; } sur = ou;
  if (!app.moteur || !zone && !e) h = ATTENTE(app.panne ? "Calcul indisponible : vérifie ta connexion, puis recharge la page." : "Calcul en cours…");
  else try { const v = batterie(); t = BatterieVue.titre(v); ecrits = v.ecrits; h = BatterieVue[VUES[onglet]](v) || BatterieVue.rien(v); } catch (x) { console.error(x); h = RATE; }
  $("#bat-titre h2").textContent = t[0]; $("#bat-titre p").textContent = t[1]; direRetour(); direGarde(); remplacer($(corps), h);
  if (dedans && !$(corps).contains(document.activeElement)) $("#bat-o-" + onglet).focus({ preventScroll: true });      // le bouton touché a disparu : le clavier repart de l'onglet
}
const direRetour = () => remplacer($("#bat-annulation"), annulation ? `<p class="depart" role="status"><span>${annulation.texte}</span>${annulation.lignes ? '<button class="lien" data-fiche="annuler" data-f="annuler">Annuler</button>' : ""}</p>` : "");
function direGarde() { if (!c) return; const etat = app.corrections.bilan(); $("#bat-garde").textContent = etat === "ok" && !ecrits ? "" : ENREGISTRE[etat]; }
/* La carte de la fiche solaire : une ligne, et le chemin vers la batterie. Si elle échoue, le reste de la fiche est déjà juste, et sa place le dit. */
function carte(la, calcul) {
  if (!app.batterie || !app.moteur || !calcul) return "";
  try { return BatterieVue.carte(lire(la, calcul)); } catch (x) { console.error(x); return RATE; }
}
/* Chaque onglet garde sa hauteur de lecture tant que la fiche reste ouverte. */
function allerOnglet(v) {
  const d = $("#fiche-batterie .defile"); v = Onglets.lire(v); if (v === onglet) return;
  const perdu = $(corps).contains(document.activeElement);      // le bouton touché va disparaître : le clavier repart de l'onglet
  if (perdu) document.activeElement.blur(); if (!c) return;      // un prix de devis se lit dans son onglet. La saisie peut aussi apprendre que la centrale n'existe plus
  hauteurs[onglet] = d.scrollTop; onglet = v; $("#bat-onglets").caler(v); $(corps).setAttribute("aria-labelledby", "bat-o-" + v); rafraichir(); d.scrollTop = hauteurs[v] || 0;
  if (perdu) $("#bat-o-" + v).focus({ preventScroll: true });
}

/* ---------- Écrire ---------- */
function ecrire(lignes) { annulation = null; app.fiche.ecrire(lignes); }
function effacer(ids, avant, texte) {
  const lignes = Object.fromEntries(ids.map(i => { const { le, ...ligne } = avant[i]; return [i, ligne]; }));
  ecrire(Object.fromEntries(ids.map(i => [i, { valeur: null }]))); annulation = { lignes, texte }; rafraichir();
}
const pris = (z, lignes) => { dire(z, ""); z.repris = false; z.defaultValue = z.value; ecrire(lignes); };
const reglerBatterie = (cle, valeur) => ecrire({ [A.ligne.bp(ecrireSur(porteeBat()), cle)]: { valeur } }), tenir = z => ({ [z.dataset.hote ? "hote" : "cle"]: z.dataset.hote || z.dataset.bat, valeur: +z.value });
/* Pendant qu'on tire un curseur, seuls les chiffres changent, comme pour le prix d'essai. */
function tirerBatterie(z) {
  if (z.type !== "range") return; const zone = $(corps), tenu = tenir(z), v = batterie(tenu);
  z.style.setProperty("--v", (z.value - z.min) / (z.max - z.min) * 100 + "%"); z.setAttribute("aria-valuetext", BatterieVue.lu(v, tenu.hote || tenu.cle));
  for (const x of $$("[data-lu]", zone)) x.textContent = BatterieVue.lu(v, x.dataset.lu); $("#bat-resultat").innerHTML = BatterieVue.resultat(v); zone.dernier = null;      // l'écran a bougé sans passer par remplacer()
}
/* Une taille s'écrit comme elle s'affiche, jamais entre zéro et la plus petite batterie : ce site passerait pour déjà pris dans une autre fiche. */
function lacherBatterie(z) {
  if (z.type !== "range") return lireDevis(z); const tenu = tenir(z); z.defaultValue = z.value; if (!tenu.hote) return reglerBatterie(tenu.cle, tenu.valeur);
  const h = batterie(tenu).possibles.find(h => h.cle === tenu.hote); if (h) ecrire({ [A.ligne.taille(app.portee_ecriture(c), h.cle)]: { valeur: h.kw } });
}
/* Au clavier, une flèche passe de zéro à la plus petite batterie, et retour : de 10 en 10, le curseur resterait bloqué. */
function sauterBatterie(x) {
  const z = x.target, sens = { ArrowRight: 1, ArrowUp: 1, PageUp: 1, ArrowLeft: -1, ArrowDown: -1, PageDown: -1 }[x.key]; if (!z.dataset.hote || !sens) return;
  const mini = app.batterie.kw_min; if (+z.value !== (sens > 0 ? 0 : mini)) return; x.preventDefault(); z.value = sens > 0 ? mini : 0; tirerBatterie(z); lacherBatterie(z);
}
/* Le prix d'un devis, ou le raccordement d'un site. Sa ligne se choisit en quittant le champ : au doigt, le même geste peut déjà changer d'onglet, de portée, de projet ou de centrale.
   Vide : retour au barème, ou raccordement inconnu. Un raccordement est un fait : il s'écrit sur le site, quels que soient le projet et la portée. */
const ECRITS = ["bat_prix", "bat_ligne"]; let devis = null; const enSaisie = () => { const z = document.activeElement; return ECRITS.includes(z?.dataset.bat) ? z : null; };
function lireDevis(z) {
  if (!c) return; const k = z.dataset.bat, { site } = z.dataset, t = z.value.trim().replace(/\s*kW$/i, ""), r = app.batterie.reglages.find(r => r.cle === k), n = t ? A.lireNombre(t, r ? r.max : app.batterie.ligne_max) : null; z.repris = false;
  devis = { z, lignes: t && (n === null || n < (r ? BatterieVue.prixMin(app.batterie) : 1) || r && !Bp.valable(n, r)) ? null : { [A.ligne.bp(site || ecrireSur(porteeBat()), k)]: { valeur: n } } }; setTimeout(garderDevis);
}
/* Il s'écrit une fois le champ suivant atteint : redessiner avant ferait perdre le curseur. Ou juste avant le bouton touché, qui a le dernier mot.
   Redessiné en pleine frappe, le champ neuf a repris le texte : lui seul sera écrit, une fois quitté. */
function garderDevis() {
  if (!devis) return; const { z, lignes } = devis; devis = null; if (z.isConnected) return lignes ? pris(z, lignes) : dire(z, BatterieVue.refus(app.batterie, z.dataset.bat)); if (lignes && !enSaisie()?.repris) ecrire(lignes);
}
const finirDevis = () => { enSaisie()?.blur(); garderDevis(); };

/* ---------- Gestes de la batterie ---------- */
const GESTES = {
  batPortee: b => { batv.portee = b.dataset.v; rafraichir(); }, batOuvrir: () => { batv.ouvert = !batv.ouvert; rafraichir(); }, batTout: () => { batv.tout = !batv.tout; rafraichir(); }, batRegler: b => reglerBatterie(b.dataset.cle, +b.dataset.v),
  /* Les réglages, et les tailles d'une centrale ou d'un projet. Le groupe d'une zone garde ses sites : ils ont leur bouton. b.dataset.v : sans aucun hôte possible, le bouton ne vaut que pour cette centrale ou ce projet. */
  batDepart: b => {
    $(corps).dernier = null;      // le texte tapé n'est pas dans le dernier dessin : sans cela il resterait dans le champ
    const portee = b?.dataset.v || porteeBat(), commun = portee === "tous", avant = app.corrections.tout(), ids = [...Object.keys(app.plan(c)[portee] || {}).filter(k => k.startsWith("bat_")).map(k => A.ligne.bp(ecrireSur(portee), k)), ...(commun || zone ? [] : tailles())].filter(id => avant[id]);
    if (ids.length) return effacer(ids, avant, `Batteries${commun ? ", réglages communs" : ""} : retour aux valeurs de départ.`); annulation = { texte: "Batteries : rien à effacer." }; rafraichir();
  },
  batVider: () => { const avant = app.corrections.tout(), ids = tailles().filter(id => avant[id]); if (ids.length) effacer(ids, avant, "Groupe vidé."); },
  batListe: () => app.versBatteries(), annuler: () => { const a = annulation || retenue; if (a?.lignes) ecrire(a.lignes); },
  /* Vers un autre onglet, jusqu'au champ à remplir. */
  onglet: b => { const { v, z } = b.dataset; allerOnglet(v); const champ = z && $(`${corps} [data-f="${z}"]`); if (!champ) return; champ.focus({ preventScroll: true }); champ.scrollIntoView({ block: "center" }); },
};
const tailles = () => Object.keys(app.taillesDe(c)).map(k => A.ligne.taille(app.portee_ecriture(c), k));
/* Quitter un champ en touchant « Annuler » écrit ce champ, et l'écriture oublie ce qu'il fallait annuler : on le retient dès l'appui. */
$("#fiche-batterie").addEventListener("pointerdown", x => { retenue = x.target.closest('[data-fiche="annuler"]') ? annulation : null; });
$("#fiche-batterie").addEventListener("click", x => {
  const b = x.target.closest("button"); if (!b || !c) return; const d = b.dataset; if (d.fiche !== "annuler") finirDevis(); if (c && d.fiche) GESTES[d.fiche](b);      // écrire enlève « Annuler » : ce bouton-là passe d'abord. Et la fiche a pu se fermer
});
$("#fiche-batterie").addEventListener("change", x => { if (x.target.dataset.bat) lacherBatterie(x.target); });
$("#fiche-batterie").addEventListener("input", x => { if (x.target.dataset.bat) tirerBatterie(x.target); });
$("#fiche-batterie").addEventListener("focusout", x => { if (x.target.repris && ECRITS.includes(x.target.dataset.bat)) lireDevis(x.target); });
$("#fiche-batterie").addEventListener("keydown", sauterBatterie); fleches($("#fiche-batterie"));
segments($("#bat-onglets"), Onglets.NOMS, onglet, allerOnglet, { role: "tab", etat: "aria-selected", plus: k => ` id="bat-o-${k}" aria-controls="bat-corps"` });

return {
  /* epci : le groupe de cette zone. Sans lui, la batterie de la centrale ou du projet de la fiche solaire. */
  ouvrir(epci = null) { zone = epci; c = epci ? { id: epci } : app.fiche.calcul().c; e = annulation = retenue = null; sur = app.portee_ecriture(c); batv = batNeuf(); hauteurs = {}; onglet = "centrale"; $("#bat-onglets").caler(onglet); $(corps).setAttribute("aria-labelledby", "bat-o-centrale"); $(corps).dernier = null; rafraichir(); },
  fermer() { zone = c = e = null; }, ouverte: () => !!c, seule: () => !!zone, rafraichir, direGarde, carte, oublier: oublierSimulations,
};
};
