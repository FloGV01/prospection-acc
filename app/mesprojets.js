/* « Mes projets », en haut de l'accueil : chaque projet recalculé avec les données du jour. Le HTML est dans classeur.js, les règles dans projets.js. */
/* cherche : le texte de la recherche en cours, qui vaut aussi pour les projets. */
const MesProjets = (app, { cherche = () => "" } = {}) => {
const { $, remplacer, lire, garder } = Outils, memoire = new Map(), auj = () => new Date().toLocaleDateString("sv-SE");
let archives = false, menu = null, plie = lire("prospection-projets-plies", false) === true, fait = 0; const SOUFFLE_MS = 500, gestes = [];      // gestes : { texte, ecrit, remet }, du plus ancien au dernier. Chacun s'annule, tant que la page reste ouverte.

/* Un curseur de prix bouge : les projets gardent leurs chiffres, puis se recalculent une fois, à l'arrêt. */
let souple = 0; const patienter = () => { clearTimeout(souple); souple = setTimeout(() => { souple = 0; dessiner(); }, 300); };
/* Un projet ne se recalcule que si quelque chose a changé pour lui. */
function calculer(id, p, c) {
  if (souple && memoire.has(id)) return memoire.get(id).e;
  const boucle = app.boucle(id, p, c), cle = JSON.stringify([app.faits, app.affinages[c.id], p.choix, p.prix, p.bp, p.cercle, p.optimum, p.producteurs, app.prix, app.engages]); let m = memoire.get(id);
  if (m?.cle !== cle || m.c !== c || m.boucle !== boucle) memoire.set(id, m = { cle, c, boucle, e: Affinage.calculer(app.moteur, c, app.par, app.faits, { ...Projets.vue(app.affinages[c.id], p), bp: Projets.plan(app.bp, p), ...(boucle ? { boucle } : {}) }, app.prix, false, app.engages) });
  return m.e;
}
function info(id) {
  const p = app.projets[id]; if (p.zone !== app.zoneOuverte && !app.zonesEtudiees.some(z => z.epci === p.zone)) return { attente: p.lieu };
  if (p.zone !== app.zoneOuverte) { const r = p.repere; return { ailleurs: app.nomZone(p.zone), ...(r ? { verdict: r.verdict, gain: r.gain?.[1], le: r.le } : {}) }; }
  const c = app.centrales.find(c => c.id === p.centrale); if (!c) return null;
  const nomme = { centrale: Calculs.titre(c), commune: c.commune }; if (!app.moteur) return { ...nomme, verdict: p.repere?.verdict, gain: p.repere?.gain?.[1], kwh: p.repere?.kwh };
  const e = calculer(id, p, c), n = (e.producteurs?.length || 1) - 1; return { ...nomme, ...(n ? { centrale: `${nomme.centrale} et ${n} autre${n > 1 ? "s" : ""}` } : {}), verdict: e.verdict, gain: e.euros.prod?.[1], kwh: e.total_kwh, avancement: Suivi.avancement(e, app.suivis, auj()), ecart: Projets.ecart(p.repere, e) };
}
/* Un double clic ne touche pas aussi le projet qui remonte sous la souris. */
const trop_vite = () => performance.now() - fait < SOUFFLE_MS;
const dernier = () => { while (gestes.length && !Object.keys(Projets.defaire(gestes[gestes.length - 1], app.corrections.tout())).length) gestes.pop(); return gestes[gestes.length - 1]; };
/* Le curseur suit : la ligne touchée a disparu ou changé de place. */
const viser = quoi => ($(quoi) || $('#projets [data-act="projets-plier"]') || $("#q")).focus();
function faire(ecrit, remet, texte) { fait = performance.now(); menu = null; app.corrections.ecrire(ecrit); gestes.push({ texte, ecrit, remet }); dessiner(); viser('#projets [data-act="projet-annuler"]'); }
/* La recherche regarde le nom du projet, sa centrale, sa commune et sa zone. */
function trouve(p, q) { const c = app.centrales.find(c => c.id === p.centrale); return Accueil.contient(q, p.nom, c && Calculs.nom(c), c && Calculs.titre(c), c?.commune, p.lieu, p.zone !== app.zoneOuverte && app.nomZone(p.zone)); }
const trouves = q => Object.keys(app.projets).filter(id => trouve(app.projets[id], q));
/* Seulement à l'écran : chaque projet se recalcule, et une boucle prend du temps. */
function dessiner() {
  const el = $("#projets"), q = cherche(); if (!app.centrales.length || el.hidden || $("#accueil").hidden) return;
  remplacer(el, Classeur.liste(app.projets, info, { archives, plie, menu, etat: app.corrections.etat(""), dit: dernier()?.texte, garde: q ? trouves(q) : null }));
}
const plier = v => { plie = v; garder("prospection-projets-plies", v); dessiner(); };
return { dessiner, patienter, trop_vite, trouve, trouves, retenir: g => { gestes.push(g); }, montrer() { plier(false); viser('#projets [data-act="projets-plier"]'); }, actions: { "projets-archives": () => { archives = !archives; dessiner(); }, "projets-plier": () => plier(!plie),
  "projet-menu": b => { menu = menu === b.dataset.projet ? null : b.dataset.projet; dessiner(); },
  "projet-archiver": b => { const id = b.dataset.projet, p = app.projets[id]; if (p && !trop_vite()) faire(Projets.champ(id, "archive", !p.archive), Projets.champ(id, "archive", p.archive), `« ${p.nom} » ${p.archive ? "sorti des archives" : "archivé"}.`); },
  "projet-supprimer": b => { const id = b.dataset.projet, p = app.projets[id]; if (!p || trop_vite()) return; const { efface, remet } = Projets.supprimer(app.corrections.tout(), id); if (app.projet === id) app.projet = null; faire(efface, remet, `« ${p.nom} » supprimé.`); },
  "projet-annuler": () => { const g = dernier(); if (!g || trop_vite()) return; fait = performance.now(); gestes.pop(); app.corrections.ecrire(Projets.defaire(g, app.corrections.tout())); dessiner(); viser("#projets [data-act]"); } } };
};
