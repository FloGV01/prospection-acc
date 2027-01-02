/* La vue « Batteries » de l'accueil : tous les sites de la zone assez gros, à cocher pour composer un groupe. Les règles sont dans batterie.js, les textes dans batterie-vue.js, le groupe lui-même dans batterie-fiche.js. */
const BatterieListe = app => {
const { $, remplacer, fleches } = Outils;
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
    const cfg = app.batterie, hyp = Batterie.lire(cfg, app.bp, moi().id), z = sites(hyp, app.taillesDe(moi())), l = Batterie.classer(z.possibles, hyp, cfg), groupe = z.possibles.filter(x => x.kw > 0), choix = Batterie.choisis(z), aussi = cle => Batterie.aussi(cle, app.centrales, []);
    const consos = l.filter(x => !x.centrale), v = { cfg, hyp, sites: consos, centrales: l.filter(x => x.centrale), exclues: z.exclus.filter(x => x.centrale), compte: Batterie.compter(consos, hyp), seuls: consos.filter(x => !aussi(x.cle)).length, alertes: Batterie.alertes(groupe, hyp.bat_annee[1], cfg),
      filtre, tout, toutes, nom, lieu: cle => (centrale(cle) || site(cle)).commune, aussi, zone_de: app.nomZone, centrale_de: app.nomDe };
    vus = l; h = BatterieVue.accueil(v); b = BatterieVue.barre(v, { court: Batterie.bref(groupe, hyp, cfg), n: groupe.length, ecrits: choix.possibles.length + choix.exclus.length });
  } catch (x) { console.error(x); h = ATTENTE("La liste n'a pas pu être calculée."); }
  remplacer(el, h); remplacer(barre, b); barre.hidden = !b;
}
/* Cocher pose la batterie proposée. Décocher l'oublie : rien ne reste écrit. */
$("#batteries").addEventListener("change", x => { const z = x.target, h = z.dataset.site && vus.find(h => h.cle === z.dataset.site); if (h) app.corrections.ecrire({ [Affinage.ligne.taille(moi().id, h.cle)]: { valeur: z.checked ? h.propose : null } }); });
fleches($("#batteries"));
return { sites, nom, dessiner, ouverte: () => ouverte, changer() { if (ouverte) dessiner(); }, montrer(v) { ouverte = v; if (!v) tout = toutes = false; dessiner(); },
  /* On change de zone : ni ses sites, ni son filtre ne doivent rester. */
  oublier() { connus = null; vus = []; filtre = "tous"; tout = toutes = false; },
  actions: { "bat-tous": () => { tout = !tout; dessiner(); }, "bat-toutes": () => { toutes = !toutes; dessiner(); }, "bat-filtre": b => { filtre = b.dataset.v; tout = false; dessiner(); }, "bat-groupe": () => app.ouvrirBatterie(moi().id) } };
};
