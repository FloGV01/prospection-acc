/* La vue « Mes projets » de l'accueil : chaque projet recalculé avec les données du jour. Le HTML est dans classeur.js, les règles dans projets.js. */
const MesProjets = app => {
const { $, remplacer } = Outils, memoire = new Map(), auj = () => new Date().toLocaleDateString("sv-SE");
let ouverte = false, archives = false, fait = 0; const SOUFFLE_MS = 500, gestes = [];      // gestes : { texte, ecrit, remet }, du plus ancien au dernier. Chacun s'annule, tant que la page reste ouverte.

/* Un projet ne se recalcule que si quelque chose a changé pour lui. */
function calculer(id, p, c) {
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
function viser(quoi) { $("#accueil .defile").scrollTop = 0; ($(quoi) || $("#b-projets")).focus({ preventScroll: true }); }
function faire(ecrit, remet, texte) { fait = performance.now(); app.corrections.ecrire(ecrit); gestes.push({ texte, ecrit, remet }); dessiner(); viser('#projets [data-act="projet-annuler"]'); }
const dessiner = () => { if (ouverte && app.centrales.length) remplacer($("#projets"), Classeur.liste(app.projets, info, { archives, etat: app.corrections.etat(""), dit: dernier()?.texte })); };
return { dessiner, trop_vite, retenir: g => { gestes.push(g); }, nombre: () => Object.values(app.projets).filter(p => !p.archive && (p.zone !== app.zoneOuverte || app.centrales.some(c => c.id === p.centrale))).length, ouverte: () => ouverte, montrer(v) { ouverte = v; dessiner(); }, actions: { "projets-archives": () => { archives = !archives; dessiner(); }, 
  "projet-archiver": b => { const id = b.dataset.projet, p = app.projets[id]; if (p && !trop_vite()) faire(Projets.champ(id, "archive", !p.archive), Projets.champ(id, "archive", p.archive), `« ${p.nom} » ${p.archive ? "sorti des archives" : "archivé"}.`); },
  "projet-supprimer": b => { const id = b.dataset.projet, p = app.projets[id]; if (!p || trop_vite()) return; const { efface, remet } = Projets.supprimer(app.corrections.tout(), id); if (app.projet === id) app.projet = null; faire(efface, remet, `« ${p.nom} » supprimé.`); },
  "projet-annuler": () => { const g = dernier(); if (!g || trop_vite()) return; fait = performance.now(); gestes.pop(); app.corrections.ecrire(Projets.defaire(g, app.corrections.tout())); dessiner(); viser("#projets [data-act]"); } } };
};
