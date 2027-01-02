/* La vue « Batteries » de l'accueil : tous les sites de la zone assez gros, à cocher pour composer un groupe. Les règles sont dans batterie.js, les textes dans batterie-vue.js, le groupe lui-même dans batterie-fiche.js. */
const BatterieListe = app => {
const { $, $$, remplacer, fleches } = Outils;
let ouverte = false, filtre = "tous", tout = false, toutes = false, connus = null, vus = [];
/* Les consommateurs de la zone, avec ce que Florent sait d'eux. Un refus pour une boucle solaire n'écarte personne : ce n'est pas la même demande. */
function consommateurs() {
  const { moteur, faits, voisins, questions } = app;
  if (!connus || connus.moteur !== moteur || connus.faits !== faits || connus.voisins !== voisins || connus.questions !== questions) connus = { moteur, faits, voisins, questions, l: voisins.map(v => Affinage.connaitre(moteur, v, faits[v.cle])) };
  return connus.l;
}
const site = cle => consommateurs().find(v => v.cle === cle), centrale = id => app.centrales.find(c => c.id === id), nom = cle => { const c = centrale(cle); return c ? Calculs.titre(c) : app.fiche.nomDe(site(cle)); };
const moi = () => ({ id: app.zoneOuverte }), pris = () => Batterie.pris({ tailles: app.tailles, projets: app.projets, centrales: [moi()], etats: app.etatsDe });
/* Chaque site de la zone, possible ou non, aux réglages et aux tailles donnés. */
const sites = (hyp, tailles) => Batterie.zone({ voisins: consommateurs(), centrales: app.centrales, moteur: app.moteur, cfg: app.batterie, annee: hyp.bat_annee[1], tailles, lignes: app.raccordements, pris: pris() });
const ATTENTE = t => `<div class="pan"><h3>Où poser une batterie</h3><p class="cap" role="status">${t}</p></div>`;
function dessiner() {
  const el = $("#batteries"), barre = $("#bat-barre"); el.hidden = !ouverte; if (!ouverte) { barre.hidden = true; return; }
  let h, b = ""; vus = [];
  if (!app.batterie) h = ATTENTE("Les réglages des batteries manquent dans ces données. Elles sont à refaire pour cette zone.");
  else if (!app.moteur) h = ATTENTE(app.panne ? "Calcul indisponible : recharge la page." : "Calcul en cours…");
  else try {
    /* Le classement prend les réglages communs : un prix obtenu pour le groupe entier ne vaut pas pour chaque site seul. La barre, elle, prend ceux du groupe. */
    const cfg = app.batterie, propres = Batterie.lire(cfg, app.bp, moi().id), hyp = Batterie.lire(cfg, { tous: app.bp.tous }), z = sites(propres, app.taillesDe(moi())), l = Batterie.classer(z.possibles, hyp, cfg), groupe = z.possibles.filter(x => x.kw > 0), choix = Batterie.choisis(z), aussi = cle => Batterie.aussi(cle, app.centrales, []);
    const consos = l.filter(x => !x.centrale), v = { cfg, hyp, sites: consos, centrales: l.filter(x => x.centrale), exclues: z.exclus.filter(x => x.centrale), revoir: z.exclus.filter(x => x.ecrite !== null || x.refus === "ligne"), a_part: Object.keys(app.bp[moi().id] || {}).some(k => k.startsWith("bat_")), compte: Batterie.compter(consos, hyp), seuls: consos.filter(x => !aussi(x.cle)).length, alertes: Batterie.alertes(l.slice(0, 1), hyp.bat_annee[1], cfg),
      filtre, tout, toutes, nom, lieu: cle => (centrale(cle) || site(cle)).commune, aussi, zone_de: app.nomZone, centrale_de: app.nomDe };
    vus = [...l, ...v.revoir]; h = BatterieVue.accueil(v); b = BatterieVue.barre({ ...v, hyp: propres }, { court: Batterie.bref(groupe, propres, cfg), n: groupe.length, ecrits: choix.possibles.length + choix.exclus.length, revoir: choix.exclus.length });
  } catch (x) { console.error(x); h = ATTENTE("La liste n'a pas pu être calculée."); }
  const touches = () => $$("input,button", el), rang = touches().indexOf(document.activeElement); remplacer(el, h); remplacer(barre, b); barre.hidden = !b;
  if (rang >= 0 && !el.contains(document.activeElement)) { const l = touches(); (l[Math.min(rang, l.length - 1)] || $("#b-batteries"))?.focus({ preventScroll: true }); }      // la ligne touchée a disparu : le clavier repart de sa voisine
}
/* Déplier montre la suite sous les yeux : la liste ne bouge pas, et le clavier va au premier site ajouté. */
function deplier(faire) {
  const cases = () => $$("#batteries input[data-site]"), avant = new Set(cases().map(x => x.dataset.site)), d = $("#accueil .defile"), haut = d.scrollTop; faire(); dessiner();
  const neuf = cases().find(x => !avant.has(x.dataset.site)); if (neuf) { d.scrollTop = haut; neuf.focus({ preventScroll: true }); }
}
/* Cocher pose la batterie proposée. Décocher l'oublie : rien ne reste écrit. */
$("#batteries").addEventListener("change", x => { const z = x.target, h = z.dataset.site && vus.find(h => h.cle === z.dataset.site); if (h) app.corrections.ecrire({ [Affinage.ligne.taille(moi().id, h.cle)]: { valeur: z.checked ? h.propose : null } }); });
fleches($("#batteries"));
return { sites, nom, dessiner, ouverte: () => ouverte, changer() { if (ouverte) dessiner(); }, montrer(v) { ouverte = v; if (!v) tout = toutes = false; dessiner(); },
  /* On change de zone : ni ses sites, ni son filtre ne doivent rester. */
  oublier() { connus = null; vus = []; filtre = "tous"; tout = toutes = false; },
  actions: { "bat-tous": () => deplier(() => tout = !tout), "bat-toutes": () => deplier(() => toutes = !toutes), "bat-filtre": b => { filtre = b.dataset.v; tout = false; dessiner(); }, "bat-groupe": () => app.ouvrirBatterie(moi().id),
    /* Un raccordement qui écarte un site de la liste n'a plus de champ où le corriger : il s'efface d'ici. */
    "bat-ligne": b => app.corrections.ecrire({ [Affinage.ligne.bp(b.dataset.v, "bat_ligne")]: { valeur: null } }) } };
};
