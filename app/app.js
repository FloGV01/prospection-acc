/* L'écran : choisir une centrale par la recherche ou la carte. La fiche est dans fiche.js, les règles dans calculs.js. */
{
const { $, $$, esc, ico, mobile, borne, lire, garder, Ressort, elan, animer, vitesse, segments, patienter } = Outils;
const { nb, euro, couleur, decaler, prixAGarder, prixGardes, TRIS, trier, classer, placee, estimee, nom, titre } = Calculs;
let C = [], D = [], V = [], origine, geo, prix, base, depart, choisie = null, toutes = false, filtre = "toutes", q = "", ordre = "rang", tranches = [], ignorees = [], illisibles = [], baremes, regles, rendements, supprimee = null, zones = [], zone = null, demande = 0, autres = Zones.ailleurs([], null, {});
const cles = {};      // ce que contient chaque zone : { zone: { centrales, voisins } }

/* C : les centrales telles que Florent les voit ; D : celles des données, jamais modifiées par un déplacement ; V : tous les voisins possibles.
   Avant l'arrivée des données, aucune centrale n'est « disparue ». */
const lireSaisies = () => recercler(Affinage.depuisLignes(app.corrections.tout()));
const engager = a => Affinage.engagements(a, C.length ? new Map([...Object.keys(a).filter(id => app.ou(id) !== null).map(id => [id, null]), ...C.map(c => [c.id, new Set(Implantation.portee(c, V))])]) : undefined);
/* Les producteurs d'un projet, et le cercle qui les contient tous. Refait seulement si l'un d'eux, un accord ou une consommation a changé. Rien si le projet n'a que sa centrale. */
const formees = new Map();
function laBoucle(id, p, c) {
  const ids = Object.keys(p.producteurs || {}); if (!ids.length || !regles) return null;
  const autres = ids.map(k => C.find(x => x.id === k)).filter(Boolean), a = Affinage.accords(app.affinages), accords = new Set([c.id, ...ids].flatMap(k => a[k] || []).filter(k => !p.choix[k])), kwh = Affinage.consommations(app.faits), cle = JSON.stringify([p.producteurs, [...accords], kwh, app.poses(c.id)]); let m = formees.get(id);
  if (m?.cle !== cle || m.V !== V || m.l.length !== autres.length + 1 || [c, ...autres].some((x, i) => x !== m.l[i])) formees.set(id, m = { cle, V, l: [c, ...autres], b: { ...Implantation.former(c, autres, p.producteurs, app.contexte(c.id), accords, kwh), absents: ids.filter(k => !autres.some(x => x.id === k)) } });
  return m.b;
}
/* L'état de chaque voisin pour une autre centrale, ou pour son projet : dit si une batterie écrite là-bas a encore son hôte. Une centrale d'une autre zone n'a ici
   ni voisins ni boucle : il reste les réponses de Florent. Disparue de partout, elle n'a plus personne. */
function etatsDe(id, projet) {
  if (zones.some(z => z.epci === id)) return () => "";      // le groupe de sites d'une zone : chacun y est parce que Florent l'a coché
  const la = C.find(c => c.id === id), p = projet && app.projets[projet]; if (la) return Affinage.etats(la, app.affinageDe(la, projet), app.engages); if (app.ou(id) === null) return () => null;
  return Affinage.etats({ id }, p ? { ...Projets.vue(app.affinages[id], p), boucle: { producteurs: [id, ...Object.keys(p.producteurs || {})].map(id => ({ id })) } } : app.affinages[id], app.engages);
}
/* Tout ce que la fiche lit. Le tri et les corrections vivent chacun dans leur dépôt ; on ne recalcule que s'ils changent. */
const app = { moteur: null, panne: false, par: {}, faits: {}, affinages: {}, implantations: {}, nouvelles: {}, suivis: {}, bp: {}, tailles: {}, projets: {}, questions: {}, projet: null, hypotheses: [], finances: null, batterie: null, engages: {}, indices: null, portee: new Map(), dossiers: null, coupeContacts: false, sample: null, fichiers: null, autres: null, limites: null, replie: 10, tri: {},
  /* Seules entrées pour lire ce qui est choisi pour une centrale, et savoir où l'écrire : le projet ouvert, sinon la version de travail. */
  leProjet: c => { const p = app.projets[app.projet]; return p?.centrale === c.id ? p : null; }, commun: c => app.affinages[c.id], affinage: c => app.affinageDe(c, app.leProjet(c) && app.projet), affinageDe: (c, id) => { const p = id && app.projets[id], boucle = p && app.boucle(id, p, c); return p ? { ...Projets.vue(app.affinages[c.id], p), bp: Projets.plan(app.bp, p), ...(boucle ? { boucle } : {}) } : app.affinages[c.id]; }, boucle: (id, p, c) => laBoucle(id, p, c), etatsDe, cadrer: () => choisie && viserCentrale(choisie), plan: c => { const p = app.leProjet(c); return p ? Projets.plan(app.bp, p) : app.bp; }, taillesDe: c => { const p = app.leProjet(c); return p ? p.tailles : app.tailles[c.id] || {}; }, portee_ecriture: c => app.leProjet(c) ? app.projet : c.id,
  get reglages() { const g = prixAGarder(prix, depart); return g ? JSON.stringify(g.prix) : ""; },
  /* Les raccordements écrits : des faits sur les sites, les mêmes dans la version de travail et dans tous les projets. */
  get raccordements() { return app.batterie ? Batterie.lignes(app.bp, app.batterie) : {}; },
  /* Les prix, avec de quoi compter toute la durée du contrat (finance.js) : jamais dans « prix », qui se compare aux prix de départ et s'enregistre. */
  get prix() { return app.finances ? { ...prix, accise_seuil_kw: base.accise_max_kw, min_voisin: app.seuils?.min_voisin ?? 0, min_prod: app.seuils?.min_prod ?? 0, eco: { reglages: app.hypotheses, finance: app.finances, corrections: app.bp, debut: Bp.demarrage(new Date().toLocaleDateString("sv-SE")) } } : prix; }, get tarifs() { return base; }, reglerTaxe: due => { prix = Prix.avecTaxe(prix, base, due); caleCurseurs(); recalculer(); }, get centrales() { return C; }, get voisins() { return V; }, ou: id => C.some(c => c.id === id) ? null : autres.zone(id), get zoneOuverte() { return zone?.epci ?? null; }, get zonesEtudiees() { return zones; }, nomZone: epci => zones.find(z => z.epci === epci)?.nom || "", poses: id => geo && app.affinages[id]?.ajoutes ? Implantation.poses(app.affinages[id].ajoutes, { origine, communes: geo.communes }) : [],
  /* id : avec les voisins ajoutés et posés autour de cette centrale. */
  contexte: id => ({ zone: zone?.epci, origine, communes: geo.communes, casernes: geo.casernes, voisins: id && app.poses(id).length ? [...V, ...app.poses(id)] : V, baremes, regles, rendements }), redessiner: () => redessiner(), cherche: () => !!q,  nomDe: id => { const c = C.find(c => c.id === id); return c ? Assistant.nomSeul(c, C) : autres.zone(id) ? `une centrale de la zone ${app.nomZone(autres.zone(id))}` : autres.zone(id) === "" ? "une centrale d'une autre zone" : "une autre centrale"; }, resultat(c, e) { Object.assign(c, { kwh: e.total_kwh, e: e.euros, verdict: e.verdict, affine: e.affine, si_garde: e.si_garde, estime: e.estime, tient: Decision.tient(e) }); redessiner(); } };
app.garde = Garde({ lire, garder, change() {
  const avant = JSON.stringify(app.tri); app.tri = app.garde.tri();
  if (C.length && avant !== JSON.stringify(app.tri)) { lister(); if (choisie) { fiche.caler(app.tri[choisie.id] || "etude"); fiche.direContacts(); } }
  fiche.direGarde();
} });
/* Ce qui ne change aucun calcul du solaire, mais se lit à l'écran : la liste des batteries, puis la fiche ouverte. */
const redire = () => { app.batteries.changer(); fiche.rafraichir(); if (app.ficheBatterie.seule()) app.ficheBatterie.rafraichir(); };
app.corrections = Depot({ nom: "affinages", valider: Affinage.ligneValide, lire, garder, change() {
  const { faits, affinages, implantations, nouvelles, suivis, bp, tailles, projets, questions } = lireSaisies(), neuf = JSON.stringify([faits, affinages, implantations, nouvelles, bp, tailles]);
  /* Un appel noté ne change aucun calcul. */
  if (JSON.stringify(suivis) !== JSON.stringify(app.suivis)) { app.suivis = suivis; app.agenda.changer(); if (C.length) { lister(); fiche.rafraichir(); } }
  if (JSON.stringify(questions) !== JSON.stringify(app.questions)) { app.questions = questions; Seance.marquer(V, questions); app.agenda.changer(); if (C.length) { lister(); redire(); } }
  app.bp = bp; app.tailles = tailles;      // durée, frais, dates, batteries : la fiche en dépend, tout se recalcule plus bas
  if (JSON.stringify(projets) !== JSON.stringify(app.projets)) { app.projets = projets; if (C.length) lister(); redire(); }      // un projet peut prendre un site à une batterie, ou le rendre
  fiche.retenir(); app.france?.dessiner();      // aussi quand seul l'enregistrement avance
  app.mesprojets.dessiner(); app.noms.dessiner(); if (neuf === app.lu) { app.ficheBatterie.direGarde(); return fiche.direGarde(); } app.lu = neuf; const place = x => JSON.stringify([x.implantations, x.nouvelles, Affinage.accords(x.affinages), Affinage.consommations(x.faits), Affinage.poses(x.affinages)]), deplacee = D.length && place({ faits, affinages, implantations, nouvelles }) !== place(app);
  Object.assign(app, { faits, affinages, implantations, nouvelles }); if (zone) situer(); if (deplacee) implanter(); app.engages = engager(affinages);
  if (C.length) recalculer();
} });
app.tri = app.garde.tri(); Object.assign(app, lireSaisies()); app.engages = engager(app.affinages);
const couches = Couches({ lire, garder }); let terrains = { sources: {}, objets: [] }, fonds = { credit: "", dalles: [] }, objet = null;
app.dialogue = Dialogue(app); app.zone = Zone(app); app.agenda = Agenda(app); app.batteries = BatterieListe(app); app.ficheBatterie = BatterieFiche(app); app.mesprojets = MesProjets(app, { cherche: () => q }); app.noms = Noms(app, { visiter: v => visiter(v) }); const fiche = app.fiche = Fiche(app);
app.france = CarteFrance(app, { lireFichier: f => lireFichier(f), visible: () => feuille.visible(), revenir: () => { lister(); legender(); toutVoir(); }, ouvrirProjet: (epci, id, projet) => changerZone(epci, { id, projet }), voirProjets: () => { q = $("#q").value = ""; allerVue("centrales"); if (mobile.matches) feuille.aller(2); app.mesprojets.montrer(); }, ouvrirPanneau: () => { rester(); fermerFlot(); fermer(); placer.fermer(); montrerObjet(null); fermerVues(); lister(); if (mobile.matches) feuille.aller(1); } });
const placer = app.placer = Placer(app, { charger: () => chargerIndices(), cadrer: c => cadrerCommune(c), approcher: p => approcher(p), montrer: v => montrerPlacement(v), ouvrir: (c, projet) => ouvrir(c, projet), fermer: () => fermer(), loin: () => ech() < PRES, rond: c => cercleDe(c) });
const PRES = 250;      // points par km : en dessous, la photo fine ne se charge pas et un toucher n'est pas précis

/* ---------- Feuille tirée ---------- */
class Feuille {
  constructor(el, crans, fermer) {
    this.el = el; this.crans = crans; this.fermer = fermer; this.y = new Ressort(9999); this.cran = 0; this.actif = false;
    const p = el.querySelector(".prise-f"); let d = null, v;
    p.addEventListener("pointerdown", e => { if (!this.actif || e.button || e.target.closest("button:not(.poignee),a")) return; d = { y: e.clientY, o: this.y.x, bouge: false }; v = vitesse(); p.setPointerCapture(e.pointerId); this.tenue = true; this.y.poser(this.y.x); });
    p.addEventListener("pointermove", e => {
      if (!d) return; const dy = e.clientY - d.y; if (!d.bouge && Math.abs(dy) < 4) return; d.bouge = true; v.note(e.clientY);
      let y = d.o + dy; const haut = this.pos(this.crans().length - 1); if (y < haut) y = haut - (haut - y) * 60 * .55 / (60 + .55 * (haut - y)); this.y.poser(y); this.rendre();
    });
    const lacher = e => {
      if (!d) return; const b = d.bouge; d = null; this.tenue = false; if (!b) { if (e.type === "pointerup") this.aller((this.cran + 1) % this.crans().length); return; }
      const vy = v.lue(1), fin = this.y.x + elan(vy), pos = this.crans().map((_, i) => this.pos(i)), H = this.H();
      if (this.fermer && fin > (pos[0] + H) / 2) return this.fermer(vy);
      this.aller(pos.reduce((m, y, i) => Math.abs(y - fin) < Math.abs(pos[m] - fin) ? i : m, 0), vy, Math.abs(vy) > 200 ? .8 : 1);
    };
    p.addEventListener("pointerup", lacher); p.addEventListener("pointercancel", lacher);
    p.querySelector(".poignee").addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); this.aller((this.cran + 1) % this.crans().length); } });
    this.f = dt => { if (!this.actif && !this.apres) return false; if (this.tenue) return true; const a = this.y.pas(dt, .3); this.rendre(); if (!a && this.apres) { const g = this.apres; this.apres = null; g(); } return a; };
  }
  H() { return this.el.parentElement.clientHeight; }
  pos(i) { return this.H() - this.crans()[i]; }
  aller(i, v, z = 1) { this.cran = i; this.apres = null; this.y.vers(this.pos(i), { v, z, r: .36 }); this.el.style.setProperty("--cache", this.pos(i) + "px"); this.marge(); animer(this.f); cadrerSiBesoin(); }
  marge() { $$(".defile", this.el).forEach(d => d.style.paddingBottom = this.pos(this.cran) + 16 + "px"); }
  sortir(v, apres) { this.y.vers(this.H() + 30, { v: Math.max(v || 0, 0), r: .32 }); this.apres = apres; animer(this.f); }
  rendre() { this.el.style.transform = `translate3d(0,${this.y.x}px,0)`; }
  visible() { return this.actif ? Math.max(0, this.H() - this.y.but) : 0; }
}
const feuille = new Feuille($("#panneau"), () => { const H = $("#corps").clientHeight; return [150, H * .5, H - 74]; });

/* ---------- Carte ---------- */
const toile = $("#toile"), ctx = toile.getContext("2d");
const cam = { x: new Ressort(0), y: new Ressort(0), z: new Ressort(Math.log(12)), foc: new Ressort(0) };
let W = 0, HT = 0, teintes = {}, chemins, points = [];
const teinter = () => { const s = getComputedStyle(document.documentElement); for (const k of ["terre", "hors", "trait", "eau", "route", "gris", "doux", "encre", "carte", "g1", "ref", "g3", "vert", "orange", "rouge", "eteint", "bleu", "t1", "t2", "t3", "contour"]) teintes[k] = s.getPropertyValue("--" + k).trim(); teintes.surTeinte = "#fff"; dessiner(); };
const zoneVisible = () => { const f = feuille.visible(), haut = !mobile.matches ? 0 : !$("#perimetre").hidden ? 160 : 70; return { cx: W / 2, cy: haut + (Math.max(120, HT - f - haut)) / 2, w: W, h: Math.max(120, HT - f - haut) }; };
const ech = () => Math.exp(cam.z.x);
const ecran = (x, y, k = ech()) => [(x - cam.x.x) * k + W / 2, (y - cam.y.x) * k + HT / 2];
const carteAnim = dt => { let a = 0; a |= cam.x.pas(dt, .0005); a |= cam.y.pas(dt, .0005); a |= cam.z.pas(dt, .0005); a |= cam.foc.pas(dt, .002); dessiner(); return !!a; };
function viser(x, y, k, o = {}) { const v = zoneVisible(); cam.z.vers(Math.log(k), { r: .5, ...o }); cam.x.vers(x - (v.cx - W / 2) / k, { r: .5, ...o }); cam.y.vers(y - (v.cy - HT / 2) / k, { r: .5, ...o }); animer(carteAnim); }
function toutVoir(sec) { const v = zoneVisible(), [x0, y0, x1, y1] = geo.boite, k = Math.min(v.w / (x1 - x0), v.h / (y1 - y0)) * .94; viser((x0 + x1) / 2, (y0 + y1) / 2, k); if (sec) for (const c of ["x", "y", "z"]) cam[c].poser(cam[c].but); }
/* Le cercle entier, aussi grand que possible : c'est là qu'on recrute. */
const cercleDe = c => { const o = fiche.cercle(), b = c === choisie && fiche.boucle(); return b ? { ...b.centre, rayon: b.rayon } : o && c === choisie ? { x: c.x + o.x, y: c.y + o.y, rayon: 1 } : rondDe(c); };
function viserCentrale(c) { const v = zoneVisible(), o = cercleDe(c); viser(o.x, o.y, Couches.echelle(o.rayon, v.w, v.h)); }
const boiteDe = k => k.boite ||= (n => { const X = n.map(p => p[0]), Y = n.map(p => p[1]); return [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)]; })(k.d.match(/-?[\d.]+ -?[\d.]+/g).map(s => s.split(" ").map(Number)));
function cadrerCommune(c) { const a = placer.autour(); if (a) { libre = false; return viserCentrale(a); } if (c.neuve) return libre || toutVoir(); const v = zoneVisible(), k = geo.communes.find(k => k.nom === c.commune); libre = false; if (!k) return viserCentrale(c); const [x0, y0, x1, y1] = boiteDe(k); viser((x0 + x1) / 2, (y0 + y1) / 2, Math.min(v.w / (x1 - x0), v.h / (y1 - y0)) * .92); }
/* Assez près pour reconnaître des panneaux : environ 500 m à l'écran. */
function approcher(p) { const v = zoneVisible(); libre = false; viser(p.x, p.y, Math.max(Math.exp(cam.z.but), Math.min(v.w, v.h) / .5)); }
function cadrerSiBesoin() { if (app.france.ouverte()) return app.france.cadrer(); if (!W || !geo) return; if (placer.actif()) { if (!libre) placer.point() ? approcher(placer.point()) : cadrerCommune(placer.centrale()); return; } choisie ? viserCentrale(choisie) : libre || (visitee ? approcherSite(visitee) : toutVoir()); }
let libre = false;
/* La photo : seules les dalles visibles se chargent, puis restent en mémoire. Pendant un placement, la photo fine passe par-dessus. */
const images = new Map();
function photo(k, fine) {
  const net = v => Math.round(v * (devicePixelRatio || 1)) / (devicePixelRatio || 1), o = (x, y) => ecran(x, y, k).map(net); ctx.globalAlpha = fine || visitee && !choisie ? 1 : couches.opacite() * Couches.fondu(k); ctx.imageSmoothingQuality = "high";
  for (const [dossier, f] of [...fonds.dalles.map(f => ["fonds/", f]), ...(fine && (!placer.neuve() || k > PRES) ? placer.dalles().map(f => ["detail/", f]) : [])]) {
    const [x0, y0] = o(f.x0, f.y0), [x1, y1] = o(f.x1, f.y1); if (x1 < 0 || y1 < 0 || x0 > W || y0 > HT) continue;
    let i = images.get(dossier + f.fichier); if (!i) { images.set(dossier + f.fichier, i = new Image()); i.onload = () => redessiner(); if (dossier === "detail/") i.onerror = () => { images.delete(dossier + f.fichier); placer.manque(f.fichier); legender(); }; i.src = Zones.dossier(zone.epci) + dossier + f.fichier; }
    if (i.complete && i.naturalWidth) ctx.drawImage(i, x0, y0, x1 - x0, y1 - y0);      // calées au pixel : ni trait ni recouvrement entre deux dalles
  }
  ctx.globalAlpha = 1;
}
/* Futures centrales : jamais des ronds, réservés à ce qui existe. Carré, losange, et le P des parkings. */
const SIGNES = { cadre: "t1", friche: "t2", parking: "t3", indice: "encre", immeuble: "g3", borne: "g3", sdis: "rouge" };      // indice : un triangle, ni centrale ni terrain
function signe(t, x, y, s) {
  ctx.beginPath(); if (t === "friche") { ctx.moveTo(x, y - s * 1.2); ctx.lineTo(x + s * 1.2, y); ctx.lineTo(x, y + s * 1.2); ctx.lineTo(x - s * 1.2, y); ctx.closePath(); } else if (t === "indice") { ctx.moveTo(x, y - s * 1.1); ctx.lineTo(x + s * 1.1, y + s * .8); ctx.lineTo(x - s * 1.1, y + s * .8); ctx.closePath(); } else if (t === "immeuble") { ctx.moveTo(x, y - s * 1.3); ctx.lineTo(x + s * 1.1, y - s * .3); ctx.lineTo(x + s * 1.1, y + s); ctx.lineTo(x - s * 1.1, y + s); ctx.lineTo(x - s * 1.1, y - s * .3); ctx.closePath(); } else if (t === "borne") { ctx.moveTo(x + s * .5, y - s * 1.5); ctx.lineTo(x - s, y + s * .3); ctx.lineTo(x - s * .1, y + s * .3); ctx.lineTo(x - s * .5, y + s * 1.5); ctx.lineTo(x + s, y - s * .3); ctx.lineTo(x + s * .1, y - s * .3); ctx.closePath(); } else if (t === "sdis") { ctx.moveTo(x, y - s * 1.3); ctx.lineTo(x + s * 1.1, y - s * .8); ctx.lineTo(x + s * 1.1, y + s * .1); ctx.quadraticCurveTo(x + s, y + s, x, y + s * 1.4); ctx.quadraticCurveTo(x - s, y + s, x - s * 1.1, y + s * .1); ctx.lineTo(x - s * 1.1, y - s * .8); ctx.closePath(); } else ctx.roundRect(x - s, y - s, 2 * s, 2 * s, t === "parking" ? 4 : 1);
  ctx.fillStyle = teintes[SIGNES[t]]; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = teintes.carte; ctx.stroke();
  if (t === "parking") { ctx.fillStyle = teintes.carte; ctx.font = "700 9px -apple-system,BlinkMacSystemFont,system-ui,sans-serif"; ctx.fillText("P", x, y + .5); }
}
function dessinerTerrains(k, d) {
  for (const o of [...terrains.objets, ...(app.indices?.sites || []), ...(app.autres || []), ...(geo.casernes || [])]) {
    if (!couches.visible(o.type)) continue; const [x, y] = ecran(o.x, o.y, k), taille = Math.sqrt((o.surface_m2 || 0) / Math.PI) / 1000 * k, contour = o.d && taille > 4;
    if (x < -60 || y < -60 || x > W + 60 || y > HT + 60) continue; const teinte = teintes[SIGNES[o.type]], vu = o === objet;
    if (contour) { o.path ||= new Path2D(o.d); ctx.save(); ctx.setTransform(d * k, 0, 0, d * k, d * (W / 2 - cam.x.x * k), d * (HT / 2 - cam.y.x * k)); ctx.fillStyle = teinte; ctx.globalAlpha = .3; ctx.fill(o.path); ctx.globalAlpha = 1; ctx.lineWidth = (vu ? 3 : 1.8) / k; ctx.strokeStyle = vu ? teintes.encre : teinte; ctx.stroke(o.path); ctx.restore(); }
    if (!contour || taille < 26) signe(o.type, x, y, (vu ? 8 : 6) + (o.type === "sdis" && k > 22 ? 2 : 0));
    if (vu && !contour) { ctx.beginPath(); ctx.arc(x, y, 13, 0, 7); ctx.strokeStyle = teintes.carte; ctx.lineWidth = 5; ctx.stroke(); ctx.strokeStyle = teintes.encre; ctx.lineWidth = 2; ctx.stroke(); }
    points.push({ x, y, r: borne(contour ? taille : 0, 8, 40), terrain: o });
  }
}
/* Le placement : les pistes numérotées et le repère choisi, pointe sur l'endroit exact. Le reste s'efface. */
function dessinerPlacement(k) {
  const T = teintes, commune = !placer.rond() && geo.communes.find(c => c.nom === placer.centrale().commune), d = devicePixelRatio || 1;
  if (commune) { ctx.setTransform(d * k, 0, 0, d * k, d * (W / 2 - cam.x.x * k), d * (HT / 2 - cam.y.x * k)); for (const [c, w] of [[T.carte, 5], [T.bleu, 2]]) { ctx.strokeStyle = c; ctx.lineWidth = w / k; ctx.stroke(commune.path); } ctx.setTransform(d, 0, 0, d, 0, 0); }
  const rond = placer.rond(), ici = (placer.autour() || placer.centrale()).id; if (rond) { const [x, y] = ecran(rond.x, rond.y, k); for (const [t, w] of [[T.carte, 6], [T.g1, 2.5]]) { ctx.beginPath(); ctx.arc(x, y, rond.rayon * k, 0, 7); ctx.strokeStyle = t; ctx.lineWidth = w; ctx.stroke(); } }      // un voisin se pose dans le cercle de sa centrale
  for (const c of C) if (placee(c)) { const [x, y] = ecran(c.x, c.y, k); ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.fillStyle = c.id === ici ? T.encre : T.eteint; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = T.carte; ctx.stroke(); }      // en foncé : sa position actuelle
  const epingle = (o, texte, vu, i) => {
    const [x, y] = ecran(o.x, o.y, k), s = vu ? 15 : 12, cy = y - s * 1.7; ctx.beginPath(); ctx.arc(x, cy, s, Math.PI * .8, Math.PI * 2.2); ctx.lineTo(x, y); ctx.closePath(); ctx.fillStyle = vu ? T.bleu : T.carte; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = vu ? T.carte : T.bleu; ctx.stroke();
    ctx.fillStyle = vu ? T.carte : T.encre; if (texte) { ctx.font = `600 ${vu ? 14 : 12}px -apple-system,BlinkMacSystemFont,system-ui,sans-serif`; ctx.fillText(texte, x, cy + .5); } else { ctx.beginPath(); ctx.arc(x, cy, 4, 0, 7); ctx.fill(); }
    points.push({ x, y: cy, r: s + 1, piste: i, pointe: vu && [x, y] });
  };
  const choix = placer.choix(), p = placer.point(); placer.pistes().forEach((o, i) => { if (i !== choix) epingle(o, i + 1, false, i); }); if (p) epingle(p, choix === null ? "" : choix + 1, true, choix);
  if (toile.matches(":focus-visible")) { const v = zoneVisible(); for (const [c, w] of [[T.carte, 5], [T.encre, 2]]) { ctx.beginPath(); ctx.moveTo(v.cx - 9, v.cy); ctx.lineTo(v.cx + 9, v.cy); ctx.moveTo(v.cx, v.cy - 9); ctx.lineTo(v.cx, v.cy + 9); ctx.strokeStyle = c; ctx.lineWidth = w; ctx.stroke(); } }
}
/* La séance de noms : le site cherché, seul sur la photo. */
let visitee = null;
function visiter(v) { const avant = visitee; visitee = v; if (geo) legender(); if (v) { libre = false; approcherSite(v); } else if (avant && !choisie && W && geo) toutVoir(); redessiner(); }
function approcherSite(v) { if (!W) return; const z = zoneVisible(); viser(v.x, v.y, Math.min(z.w, z.h) / (v.precision === "numéro" ? .5 : v.precision === "rue" ? .9 : 1.8)); }
function dessinerVisite(k) {
  const [x, y] = ecran(visitee.x, visitee.y, k), s = 15, cy = y - s * 1.7, T = teintes;
  ctx.beginPath(); ctx.arc(x, cy, s, Math.PI * .8, Math.PI * 2.2); ctx.lineTo(x, y); ctx.closePath(); ctx.fillStyle = T.bleu; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = T.carte; ctx.stroke(); ctx.fillStyle = T.carte; ctx.beginPath(); ctx.arc(x, cy, 4, 0, 7); ctx.fill();
}
function montrerPlacement(v) {
  $("#placer").hidden = !v; toile.setAttribute("aria-label", v ? "Photo de la commune. Flèches pour bouger, plus et moins pour zoomer, Entrée pour poser le repère au centre." : TOILE); $("#b-couches").hidden = v;
  if (v) {
    rester(); fermerBatterie(); choisie = placer.centrale(); fiche.fermer(); fermerFlot(); montrerObjet(null); $("#accueil").hidden = $("#fiche").hidden = true; $("#panneau").setAttribute("aria-label", "Placer la centrale sur la photo"); if (mobile.matches) feuille.aller(1);
    if (!finePrete) finePrete = json("detail").then(d => { placer.charger(d); legender(); }).catch(e => { finePrete = null; placer.charger(null); console.error(e); });
  } else for (const k of [...images.keys()]) if (k.startsWith("detail/")) images.delete(k);      // 1 Mo de points par carré : rien ne reste en mémoire
  legender(); redessiner();
}
/* Le cercle qui contient vraiment les voisins retenus : à 2 km, il n'est pas toujours centré sur la centrale. */
const ronds = new WeakMap(), rondDe = c => { let r = ronds.get(c); if (!r) ronds.set(c, r = Implantation.rond(c, app.contexte(c.id))); return r; };
const TOILE = toile.getAttribute("aria-label"); let finePrete = null;
/* Les voisins retenus : un repère numéroté comme dans la liste, et le nom des premiers. Plein : mesuré ; creux : estimé ; vert d'eau : confirmé.
   Les autres : un petit point gris par endroit. */
const NUMEROTES = 9;
function dessinerVoisins(k, foc, cibles, surPhoto, police) {
  const T = teintes, sel = choisie, kq = Math.exp(Math.round(Math.log(k) * 6) / 6), ouvert = fiche.ouvert(), tous = fiche.voisins().filter(m => m.x !== undefined), compte = m => m.part !== undefined || m.cle === ouvert, pris = [];
  const cadre = (x, y, r) => pris.push([x - r, y - r, x + r, y + r]); if (placee(sel)) cadre(sel.x * kq + sel.ecart[0], sel.y * kq + sel.ecart[1], sel.r + 4);
  for (const g of Couches.grouper(tous.filter(m => !compte(m)), k)) {
    const [x, y] = ecran(g.x, g.y, k), r = g.nombre > 1 ? 4 : 3; cibles.push({ x, y, r, voisin: g.cle }); ctx.globalAlpha = (surPhoto ? .9 : .7) * foc; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = surPhoto ? T.carte : T.ref; ctx.fill(); if (surPhoto) { ctx.lineWidth = 1.5; ctx.strokeStyle = T.eteint; ctx.stroke(); }
  }
  const vus = tous.filter(compte).map(m => ({ m, n: fiche.numero(m.cle) || Infinity })).sort((a, b) => a.n - b.n);
  for (const v of vus) { v.num = v.n <= NUMEROTES; v.r = v.num ? borne(5 + Math.sqrt(v.m.kwh_an / 1000) / 9, 10, 15) : 5; if (v.m.cle === ouvert) v.r += 3; v.d = v.num ? Couches.degager(v.m.x * kq, v.m.y * kq, v.r, pris) : [0, 0]; if (v.num) cadre(v.m.x * kq + v.d[0], v.m.y * kq + v.d[1], v.r); }
  ctx.globalAlpha = foc;
  for (const { m, n, num, r, d } of [...vus].reverse()) {
    const [x0, y0] = ecran(m.x, m.y, k), x = x0 + d[0], y = y0 + d[1], vu = m.cle === ouvert, creux = m.source === "estimé", teinte = m.part === undefined ? T.eteint : m.source === "confirmé par toi" ? T.g3 : T.g1;
    if (Math.hypot(...d) > r) { ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x, y); ctx.lineWidth = 2; ctx.strokeStyle = teinte; ctx.stroke(); ctx.beginPath(); ctx.arc(x0, y0, 2.5, 0, 7); ctx.fillStyle = teinte; ctx.fill(); }      // écarté pour rester lisible : un trait vers sa vraie place
    cibles.push({ x, y, r, voisin: m.cle }); ctx.beginPath(); ctx.arc(x, y, r + (creux ? 1.5 : 0), 0, 7); ctx.fillStyle = T.carte; ctx.fill(); ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = creux ? T.carte : teinte; ctx.fill(); ctx.lineWidth = vu ? 3 : 2; ctx.strokeStyle = vu ? T.encre : creux ? teinte : T.carte; ctx.stroke();
    if (num) { ctx.font = `600 11px ${police}`; ctx.fillStyle = creux ? teinte : T.surTeinte; ctx.fillText(n, x, y + .5); }
  }
  ctx.font = `600 12px ${police}`;
  for (const { m, num, r, d } of vus.filter((v, i) => v.num && i < (mobile.matches ? 3 : 5) || v.m.cle === ouvert)) {
    const t = fiche.nomDe(m).replace(/ \((nom )?probable\)$/, ""), texte = t.length > 24 ? t.slice(0, 22).trim() + "…" : t, demi = ctx.measureText(texte).width / 2 + 8, X = m.x * kq + d[0], Y = m.y * kq + d[1], o = Couches.poser(X, Y, demi, pris, Couches.autour(demi, r)); if (!o) continue;
    const [x0, y0] = ecran(m.x, m.y, k), x = x0 + d[0] + o[0], y = y0 + d[1] + o[1]; if (x < demi || x > W - demi) continue; pris.push([X + o[0] - demi, Y + o[1] - 11, X + o[0] + demi, Y + o[1] + 11]);
    ctx.globalAlpha = .94 * foc; ctx.beginPath(); ctx.roundRect(x - demi, y - 10, 2 * demi, 20, 10); ctx.fillStyle = T.carte; ctx.fill(); ctx.globalAlpha = foc; ctx.fillStyle = T.encre; ctx.fillText(texte, x, y + .5);
  }
  return pris;
}
function dessiner() {
  if (!W || !geo || !teintes.terre) return;
  const k = ech(), d = devicePixelRatio || 1, ox = W / 2 - cam.x.x * k, oy = HT / 2 - cam.y.x * k, T = teintes;
  ctx.setTransform(d, 0, 0, d, 0, 0); ctx.clearRect(0, 0, W, HT); ctx.setTransform(d * k, 0, 0, d * k, d * ox, d * oy); ctx.lineJoin = ctx.lineCap = "round";
  const pose = placer.actif(), visite = !choisie && !pose && visitee, surPhoto = couches.visible("photo");
  const bords = (teinte = T.trait, force = 1) => { ctx.globalAlpha = force; ctx.strokeStyle = teinte; ctx.lineWidth = .8 / k; for (const c of geo.communes) ctx.stroke(c.path); ctx.globalAlpha = 1; };
  /* La zone étudiée se détache : un halo, un contour net, puis les communes par-dessus. */
  for (const [w, a] of [[14, .25], [7, .45], [2.4, 1]]) { ctx.globalAlpha = a; ctx.strokeStyle = T.contour; ctx.lineWidth = w / k; for (const c of geo.communes) ctx.stroke(c.path); } ctx.globalAlpha = 1;
  ctx.fillStyle = T.terre; for (const c of geo.communes) ctx.fill(c.path); bords();
  const L = (p, c, w) => { ctx.strokeStyle = c; ctx.lineWidth = w / k; ctx.stroke(p); }; const g = borne(k / 14, .7, 2.6);
  L(chemins.riviere, T.eau, 1.4 * g); L(chemins.fleuves, T.eau, 4 * g); L(chemins.routes, T.route, 1.4 * g); L(chemins.autoroute, T.route, 3.2 * g); L(chemins.autoroute, T.terre, 1 * g);
  if (pose || visite || surPhoto) {
    if (!geo.zone) { geo.zone = new Path2D(); for (const c of geo.communes) geo.zone.addPath(c.path); }
    ctx.save(); ctx.clip(geo.zone); ctx.setTransform(d, 0, 0, d, 0, 0); photo(k, pose); ctx.restore(); bords(T.carte, .55);
  }
  ctx.setTransform(d, 0, 0, d, 0, 0); points = [];
  const police = "-apple-system,BlinkMacSystemFont,system-ui,sans-serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.font = `500 11px ${police}`;
  if (pose) return dessinerPlacement(k);
  if (visite) return dessinerVisite(k);
  dessinerTerrains(k, d); ctx.font = `500 11px ${police}`;
  const foc = cam.foc.x, sel = choisie, cibles = []; let voisinage = [];
  if (sel && foc > .01) {
    const o = cercleDe(sel), [x, y] = ecran(o.x, o.y, k), r = o.rayon * k;
    if (sel.perimetre && !sel.sdis && couches.visible("cercle")) { ctx.save(); ctx.setTransform(d * k, 0, 0, d * k, d * ox, d * oy); ctx.globalAlpha = .6 * foc; ctx.fillStyle = T.hors; for (const c of geo.communes) if (c.jusqua < sel.perimetre) ctx.fill(c.path); ctx.restore(); }      // communes trop urbaines : estompées
    if (couches.visible("cercle")) {
      ctx.save(); ctx.fillStyle = surPhoto ? T.terre : T.g1; ctx.beginPath(); if (surPhoto) ctx.rect(0, 0, W, HT); ctx.arc(x, y, r, 0, 2 * Math.PI); ctx.globalAlpha = (surPhoto ? .55 : .08) * foc; ctx.fill("evenodd"); ctx.restore();      // sur la photo, le dehors s'efface
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); for (const [t, w, a] of [[T.carte, 6, .8], [T.g1, 2.5, 1]]) { ctx.globalAlpha = a * foc; ctx.strokeStyle = t; ctx.lineWidth = w; ctx.stroke(); }
    }
    if (couches.visible("voisins")) voisinage = dessinerVoisins(k, foc, cibles, surPhoto, police);
    ctx.globalAlpha = 1;
  }
  /* Places calculées par paliers de zoom et sans la position de la carte : rien ne saute quand on la fait glisser. */
  const kq = Math.exp(Math.round(Math.log(k) * 6) / 6), pris = [], boite = (x, y, r) => pris.push([x - r, y - r, x + r, y + r]);
  const siens = new Set(sel && fiche.boucle()?.ids || []), vues = C.filter(c => placee(c) && (c === sel || siens.has(c.id) || (couches.visible("centrales") && dansFiltre(c)))).sort((a, b) => (a === sel) - (b === sel) || siens.has(a.id) - siens.has(b.id) || (POIDS[a.verdict] || 0) - (POIDS[b.verdict] || 0) || b.r - a.r);      // les intéressantes par-dessus les autres, puis les petites par-dessus les grandes
  for (const c of vues) {
    let [x, y] = ecran(c.x, c.y, k); const e = c.ecart, r = c === sel ? c.r + 3 : POIDS[c.verdict] ? c.r : c.r * .7; x += e[0]; y += e[1]; points.push({ x, y, r, c }); ctx.globalAlpha = c === sel || siens.has(c.id) ? 1 : 1 - .72 * foc;
    if (c.verdict === "interessant" && c !== sel && foc < .5) { ctx.save(); ctx.globalAlpha = .22; ctx.beginPath(); ctx.arc(x, y, r + 6, 0, 7); ctx.fillStyle = T.vert; ctx.fill(); ctx.restore(); }
    ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = T[{ interessant: "vert", creuser: "orange" }[c.verdict] || "eteint"]; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = c === sel || siens.has(c.id) ? T.encre : T.carte; ctx.stroke(); boite(c.x * kq + e[0], c.y * kq + e[1], r + 1);
    if (c === sel || siens.has(c.id)) soleil(x, y, r * .42);
    else if (app.tri[c.id] === "retenue") { ctx.fillStyle = T.carte; ctx.beginPath(); ctx.arc(x, y, r * .38, 0, 7); ctx.fill(); }
  }
  const compteur = k > 22; if (couches.visible("localiser")) for (const g of geo.vides) {
    const n = g.c.filter(c => dansFiltre(c)).length; if (!n) continue; const R = compteur ? 10 : 4, [dx, dy] = Couches.degager(g.x * kq, g.y * kq, R + 1, pris), [x0, y0] = ecran(g.x, g.y, k), x = x0 + dx, y = y0 + dy; boite(g.x * kq + dx, g.y * kq + dy, R + 1); points.push({ x, y, r: R, commune: g.nom });
    ctx.globalAlpha = 1 - .75 * foc; ctx.beginPath(); ctx.arc(x, y, R, 0, 7); ctx.fillStyle = T.carte; ctx.fill(); ctx.strokeStyle = T.ref; ctx.lineWidth = 1.5; ctx.stroke(); if (compteur) { ctx.fillStyle = T.doux; ctx.fillText(n, x, y + .5); }      // de loin, un simple anneau : le nombre vient en zoomant
  }
  points.push(...cibles); pris.push(...voisinage);      // un nom de commune ne couvre ni un voisin ni son nom
  ctx.globalAlpha = 1; ctx.font = `500 12px ${police}`; ctx.lineWidth = 3.5; ctx.strokeStyle = surPhoto ? T.carte : T.terre; ctx.fillStyle = surPhoto ? T.encre : T.doux;
  const boutons = ["#legende", "#perimetre", "#zoom", "#b-couches", "#credit", ...(mobile.matches ? ["#tete"] : [])].map(s => $(s)).map(e => [e.offsetLeft, e.offsetTop, e.offsetLeft + e.offsetWidth, e.offsetTop + e.offsetHeight]);
  if (couches.visible("sdis") && k > 30) for (const s of geo.casernes || []) {      // le nom des casernes passe avant celui des communes
    const [x, y] = ecran(s.x, s.y, k); if (x < 0 || y < 0 || x > W || y > HT) continue; const texte = "SDIS " + (s.court.length > 20 ? s.court.slice(0, 18).trim() + "…" : s.court), demi = texte.length * 3.5 + 4, X = s.x * kq, Y = s.y * kq, o = Couches.poser(X, Y, demi, pris); if (!o) continue;
    pris.push([X + o[0] - demi, Y + o[1] - 7, X + o[0] + demi, Y + o[1] + 7]); const a = x + o[0], b = y + o[1]; if (a < demi || a > W - demi || !Couches.libre([a - demi, b - 7, a + demi, b + 7], boutons)) continue;
    ctx.save(); ctx.font = `600 12px ${police}`; ctx.fillStyle = T.rouge; ctx.strokeText(texte, a, b); ctx.fillText(texte, a, b); ctx.restore();
  }
  for (const c of geo.communes) {
    if (k < 40 && c.pop < 60000 / k / k * 3) continue; const X = c.p[0] * kq, Y = c.p[1] * kq, demi = c.nom.length * 3.4 + 4, o = Couches.poser(X, Y, demi, pris); if (!o) continue;
    pris.push([X + o[0] - demi, Y + o[1] - 7, X + o[0] + demi, Y + o[1] + 7]);
    const [x0, y0] = ecran(c.p[0], c.p[1], k), x = x0 + o[0], y = y0 + o[1]; if (x < demi || x > W - demi || !Couches.libre([x - demi, y - 7, x + demi, y + 7], boutons)) continue;      // jamais un nom coupé au bord ou sous un bouton
    ctx.strokeText(c.nom, x, y); ctx.fillText(c.nom, x, y);
  }
}
/* La centrale choisie porte un soleil : on ne la confond pas avec un voisin. */
function soleil(x, y, r) {
  ctx.save(); ctx.fillStyle = ctx.strokeStyle = teintes.surTeinte; ctx.lineWidth = Math.max(1.4, r * .3); ctx.beginPath(); ctx.arc(x, y, r * .62, 0, 7); ctx.fill(); ctx.beginPath();
  for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; ctx.moveTo(x + Math.cos(a) * r * 1.05, y + Math.sin(a) * r * 1.05); ctx.lineTo(x + Math.cos(a) * r * 1.5, y + Math.sin(a) * r * 1.5); } ctx.stroke(); ctx.restore();
}
const POIDS = { interessant: 2, creuser: 1 };
const redessiner = () => animer(() => { dessiner(); return false; });
{ // gestes : glisser avec élan, pincer, molette
  const doigts = new Map(); let v, bouge = 0, pince = 0, prise = null; const maxi = () => placer.actif() || visitee && !choisie ? 2400 : 400, monde = ([x, y], k = ech()) => [(x - W / 2) / k + cam.x.x, (y - HT / 2) / k + cam.y.x]; const pt = e => { const r = toile.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const zoomer = (f, x, y) => { const k = ech(), k2 = borne(k * f, 7, maxi()), wx = (x - W / 2) / k + cam.x.x, wy = (y - HT / 2) / k + cam.y.x; cam.z.poser(Math.log(k2)); cam.x.poser(wx - (x - W / 2) / k2); cam.y.poser(wy - (y - HT / 2) / k2); libre = true; redessiner(); };
  toile.zoomer = f => { const v = zoneVisible(), k = ech(), k2 = borne(Math.exp(cam.z.but) * f, 7, maxi()), wx = (v.cx - W / 2) / k + cam.x.x, wy = (v.cy - HT / 2) / k + cam.y.x; libre = true; viser(wx, wy, k2, { r: .35 }); };
  toile.onpointerdown = e => { toile.setPointerCapture(e.pointerId); doigts.set(e.pointerId, pt(e)); for (const c of ["x", "y", "z"]) cam[c].poser(cam[c].x); if (doigts.size === 1) { v = vitesse(); bouge = 0; } else bouge = 5; pince = 0; toile.classList.add("prise"); const t = placer.actif() && doigts.size === 1 ? touche(pt(e), 8) : null; prise = t?.pointe ? [t.pointe[0] - pt(e)[0], t.pointe[1] - pt(e)[1]] : null; };
  toile.onpointermove = e => {
    const p = pt(e), a = doigts.get(e.pointerId);
    if (!a) { toile.style.cursor = touche(p, 0) ? "pointer" : ""; return; }
    doigts.set(e.pointerId, p); const k = ech(), n = doigts.size, dx = p[0] - a[0], dy = p[1] - a[1]; bouge += Math.hypot(dx, dy); if (bouge < 5) return;
    if (prise) return placer.poser(...monde([p[0] + prise[0], p[1] + prise[1]]));      // le repère suit le doigt, là où on l'a pris
    cam.x.poser(cam.x.x - dx / k / n); cam.y.poser(cam.y.x - dy / k / n); libre = true; v.note(...p);
    if (n === 2) { const [m, o] = [...doigts.values()], l = Math.hypot(m[0] - o[0], m[1] - o[1]); if (pince) zoomer(l / pince, (m[0] + o[0]) / 2, (m[1] + o[1]) / 2); pince = l; }
    redessiner();
  };
  toile.onpointerup = toile.onpointercancel = e => {
    const p = doigts.get(e.pointerId); doigts.delete(e.pointerId); pince = 0; if (doigts.size) return; toile.classList.remove("prise"); if (!p) return;
    const tenu = prise; prise = null; if (tenu) return;
    if (placer.actif() && bouge < 5) { if (e.type === "pointerup") { const t = touche(p, e.pointerType === "mouse" ? 0 : 6); t ? placer.choisir(t.piste) : placer.poser(...monde(p)); } return; }
    if (bouge < 5) { if (e.type === "pointerup") { const t = touche(p, e.pointerType === "mouse" ? 3 : 12); montrerObjet(t?.terrain); if (t?.terrain) return; if (t?.voisin) { fermerBatterie(); fiche.montrer(t.voisin); if (mobile.matches) feuille.aller(2); } else if (t?.c) ouvrir(t.c); else if (t) { fermer(); chercher(t.commune); } } return; }
    const k = ech(), vx = -v.lue(1) / k, vy = -v.lue(2) / k, [x0, y0, x1, y1] = geo.boite;
    cam.x.vers(borne(cam.x.x + elan(vx, .995), x0, x1), { v: vx, r: .7 }); cam.y.vers(borne(cam.y.x + elan(vy, .995), y0, y1), { v: vy, r: .7 }); animer(carteAnim);
  };
  toile.addEventListener("wheel", e => { e.preventDefault(); const p = pt(e); if (e.ctrlKey || !Number.isInteger(e.deltaY) || Math.abs(e.deltaY) > 60 || !e.deltaX) zoomer(Math.exp(-borne(e.deltaY, -80, 80) * (e.ctrlKey ? .012 : .004)), ...p); else { cam.x.poser(cam.x.x + e.deltaX / ech()); cam.y.poser(cam.y.x + e.deltaY / ech()); libre = true; redessiner(); } }, { passive: false });
  toile.onkeydown = e => { const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key], k = ech(); if (d) { e.preventDefault(); libre = true; cam.x.vers(cam.x.but + d[0] * 80 / k); cam.y.vers(cam.y.but + d[1] * 80 / k); animer(carteAnim); } if (e.key === "+") toile.zoomer(1.6); if (e.key === "-") toile.zoomer(1 / 1.6); if (e.key === "Enter" && placer.actif()) { e.preventDefault(); const v = zoneVisible(); placer.poser(...monde([v.cx, v.cy])); } };
  toile.onfocus = toile.onblur = () => { if (placer.actif()) redessiner(); };
}
const touche = ([x, y], marge) => couches.sous(x, y, points, marge);
new ResizeObserver(() => { const r = $("#monde").getBoundingClientRect(), premier = !W; if (!r.width) return; W = r.width; HT = r.height; const d = devicePixelRatio || 1; toile.width = W * d; toile.height = HT * d; if (geo) { recaler(); premier ? toutVoir(true) : cadrerSiBesoin(); dessiner(); } }).observe($("#monde"));

/* ---------- Choisir ---------- */
const trouvee = c => Accueil.contient(q, nom(c), c.commune);
const suivie = c => app.tri[c.id] === "retenue" || !!app.affinages[c.id] || !!c.origines || !!c.ajoutee;
/* La carte montre ce que montre la liste : les centrales des projets y restent, quel que soit le filtre. */
let enProjet = new Set();
const dansFiltre = c => enProjet.has(c.id) || (q ? trouvee(c) : vue() !== "centrales" || Accueil.FILTRES[filtre](c));
const MOT = { interessant: ["bon", "Intéressant"], creuser: ["moyen", "À creuser"], non: ["", "Pas intéressant"] };
const rang = c => { const [p, t] = MOT[c.verdict] || ["", "Calcul en cours"], g = c.e?.prod; return `<li><button class="rang ${app.tri[c.id] || ""}" data-id="${esc(c.id)}"><span class="pt ${p}" title="${t}"><span class="sr">${t}. </span></span><span><strong><span>${esc(titre(c))}</span>${app.tri[c.id] === "retenue" ? ico("signet") : ""}</strong><span class="cap">${esc(c.commune)}, ${nb(c.kw)} kW${placee(c) ? Calculs.probablePlace(c) ? ", position probable" : "" : ", à localiser"}${c.ajoutee ? ", ajoutée par toi" : c.deplacee ? ", placée par toi" : ""}${c.perimetre ? `, à ${c.perimetre} km` : ""}${c.affine ? ", corrigée par toi" : ""}</span></span><span>${c.verdict === "non" && !c.kwh ? '<span class="cap">Aucun voisin</span>' : c.si_garde ? `<span class="cap">Selon son contrat</span><span class="cap nb">jusqu'à ${nb(c.si_garde.kwh / 1000)} MWh${c.estime ? " estimés" : ""}</span>` : `${g ? `<em class="nb ${couleur(g[1])}">${euro(g[1])}</em>` : `<span class="cap">${c.verdict === "non" ? "Trop petite" : c.verdict ? "Prix à demander" : "Calcul…"}</span>`}<span class="cap nb">${typeof c.kwh === "number" ? `${nb(c.kwh / 1000)} MWh${estimee(c) || c.estime ? " estimés" : ""}` : ""}</span>`}</span></button></li>`; };
/* « À faire maintenant » : trois actions au plus. La question d'une centrale ne se recalcule que si un chiffre a changé. Une centrale en projet se lit dans son projet. */
const questions = new Map();
function question(c, projet) {
  const v = app.dialogue.version() + JSON.stringify([projet, app.projets[projet], app.bp]), m = questions.get(c.id); if (m?.v === v && m.c === c) return m.q;
  const a = app.affinageDe(c, projet), e = Affinage.calculer(app.moteur, c, app.par, app.faits, a, app.prix, false, app.engages), x = e.verdict !== "non" && Incertitude.peser(app.moteur, c, app.par, app.faits, a, app.prix, app.engages, e).find(x => x.a !== "organisateur");
  const q = x ? `${x.titre}${x.gain ? ` : le gain va de ${euro(x.gain[0])} à ${euro(x.gain[1])} par an selon la réponse` : ", pour chiffrer son gain"}` : null; questions.set(c.id, { v, c, q }); return q;
}
function aFaire() {
  if (!app.moteur) return ""; const auj = new Date().toLocaleDateString("sv-SE"), enProjet = new Map(Object.entries(app.projets).filter(([, p]) => p && !p.archive && p.etape !== "abandonne").map(([id, p]) => [p.centrale, id]));
  return AFaire.html(AFaire.choisir({ rappels: Suivi.agenda(app.suivis, auj).maintenant, centrales: trier(C, "rang"), suivie: c => suivie(c) || enProjet.has(c.id), ecartee: c => app.tri[c.id] === "ecartee", contactee: c => !!app.suivis["c_" + c.id], question: c => question(c, enProjet.get(c.id)), projet: id => enProjet.get(id) || null, nom: titre, quand: x => Suivi.quand(x, auj) }),
    { esc, detail: id => { const c = C.find(x => x.id === id); return `${c.commune}, ${nb(c.kw)} kW${c.verdict === "creuser" ? `. ${c.e?.prod ? c.tient ? "Intéressant si son complément de rémunération est gardé" : "Intéressant si assez de voisins disent oui" : c.crete_inconnue ? "Sa puissance crête est à demander" : c.vieux ? "La date de son contrat est à demander" : "Son prix de vente est à demander"}` : c.e?.prod ? `. Gain estimé du producteur : ${euro(c.e.prod[1])} par an` : ""}`; } });
}
function lister() {
  if (!C.length) return; const disparus = Affinage.perdus(app.corrections.tout(), app.par).length && autres.pret ? Affinage.perdus(Object.fromEntries(Object.entries(app.corrections.tout()).filter(([id]) => !autres.voisin(id.split("_")[1]))), app.par) : [], absentes = [...new Set([...Object.keys(app.affinages), ...Object.keys(app.implantations)])].filter(id => !(id in app.nouvelles) && !C.some(c => c.id === id) && autres.zone(id) === null).length;
  const v = vue(), ici = v === "centrales", { liste, total, reste } = Accueil.autres(trier(C, q ? "rang" : ordre), { projets: app.projets, trouve: q ? trouvee : null, filtre: Accueil.FILTRES[filtre], dabord: q || ordre === "rang" ? suivie : null, tout: toutes });
  $("#aide").innerHTML = (supprimee ? `<p class="depart" role="status"><span>« ${esc(supprimee.nom)} » ${supprimee.remet ? "est supprimée." : "n'existe plus : elle a été supprimée sur un autre appareil."}</span>${supprimee.remet ? '<button class="lien" data-act="remettre">Annuler</button>' : ""}</p>` : "") + (q || !ici ? "" : (app.panne ? `<div class="avis">${ico("triangle")}<div>Calcul indisponible. Recharge la page.</div></div>` : "") + (disparus.length ? `<div class="avis">${ico("triangle")}<div>${disparus.length > 1 ? "Voisins corrigés, mais absents" : "Voisin corrigé, mais absent"} des dernières données : ${esc(disparus.join(", "))}. Ta correction est gardée, mais ne compte plus.</div></div>` : "") + (absentes ? `<div class="avis">${ico("triangle")}<div>${absentes > 1 ? `${absentes} centrales corrigées sont absentes` : "Une centrale corrigée est absente"} des dernières données. Tes corrections sont gardées, mais ne comptent plus.</div></div>` : "") + (illisibles.length ? `<div class="avis">${ico("triangle")}<div>${illisibles.length > 1 ? `${illisibles.length} centrales ajoutées par toi ne comptent` : "Une centrale ajoutée par toi ne compte"} plus, car illisible${illisibles.length > 1 ? "s" : ""} ou hors de la zone étudiée : ${esc(illisibles.map(x => typeof x?.nom === "string" && x.nom.trim() || "sans nom").join(", "))}.</div></div>` : "") + (ignorees.length ? `<div class="avis">${ico("triangle")}<div>Position hors de la zone étudiée, donc ignorée : ${esc(ignorees.map(nom).join(", "))}. Replace-la sur la photo.</div></div>` : ""));
  const trouves = q ? app.mesprojets.trouves(q) : null; enProjet = trouves ? new Set(trouves.map(id => app.projets[id].centrale)) : Accueil.prises(app.projets);
  /* Avant de dessiner les projets : ils ne se calculent que s'ils sont à l'écran. */
  const noms = app.noms.ouverte(), sans = app.noms.nombre();
  $("#centrales").hidden = $("#projets").hidden = $("#chercher").hidden = $("#maintenant").hidden = !ici; $("#aide").hidden = !ici && !supprimee; $("#zone").hidden = v !== "zone" || noms; $("#agenda").hidden = v !== "agenda"; $("#noms").hidden = !noms;
  Outils.remplacer($("#maintenant"), q || !ici ? "" : aFaire()); $("#reglages").hidden = !!q; $("#nb-centrales").textContent = total ? nb(total) : ""; $("#b-toutes").hidden = !reste; $("#b-toutes").textContent = reste > 1 ? `Voir les ${nb(reste)} autres` : "Voir la dernière";
  $("#rangs").innerHTML = liste.map(rang).join("") || (q ? `<li class="vide"><b>Aucune ${trouves.length ? "autre " : ""}centrale pour « ${esc(q)} »</b>Essaie un autre nom ou une commune.<br><button class="pilule" data-act="effacer">Effacer la recherche</button></li>` : `<li class="vide"><b>Aucune centrale dans ce filtre</b>${app.moteur || app.panne ? "" : "Calcul en cours…"}</li>`);
  $("#b-noms").hidden = v !== "zone" || noms; $("#b-bilan").hidden = !noms; $("#b-noms span").textContent = sans ? `Trouver les ${nb(sans)} noms manquants` : "Tous les noms sont trouvés";
  app.mesprojets.dessiner(); app.noms.dessiner(); direVues(v);
  redessiner();
}
/* Une seule vue à la fois dans l'accueil. La recherche des noms fait partie de la zone. */
const vue = () => app.batteries.ouverte() ? "batteries" : app.agenda.ouverte() ? "agenda" : app.zone.ouverte() || app.noms.ouverte() ? "zone" : "centrales";
let vuesDites = "";
function direVues(v) {
  const l = Onglets.vues({ appels: app.agenda.nombre() }), cle = JSON.stringify([v, l]); if (cle === vuesDites) return; vuesDites = cle;
  for (const [k, t] of l) { const b = $("#b-" + k); if (b.innerHTML !== t) b.innerHTML = t; } $("#vues").caler(v);
}
function allerVue(v) { fermer(); if (v === "centrales") { fermerVues(); lister(); $("#accueil .defile").scrollTop = 0; } else ({ batteries: montrerBatteries, agenda: montrerAgenda, zone: montrerZone })[v](true); }
const fermerVues = sauf => { for (const v of [app.batteries, app.agenda, app.zone, app.noms]) if (v.ouverte()) if (v !== sauf) v.montrer(false); };
function montrerNoms(v) { if (v) { fermerVues(app.noms); q = $("#q").value = ""; } if (v && mobile.matches) feuille.aller(1); app.noms.montrer(v); lister(); $("#accueil .defile").scrollTop = 0; }
function montrerAgenda(v) { app.agenda.montrer(v); if (v) { fermerVues(app.agenda); q = $("#q").value = ""; } lister(); $("#accueil .defile").scrollTop = 0; if (v && mobile.matches) feuille.aller(2); }
function montrerBatteries(v) { app.batteries.montrer(v); if (v) { fermerVues(app.batteries); q = $("#q").value = ""; } lister(); $("#accueil .defile").scrollTop = 0; if (v && mobile.matches) feuille.aller(2); }
function montrerZone(v) { app.zone.montrer(v); if (v) { fermerVues(app.zone); q = $("#q").value = ""; } lister(); $("#accueil .defile").scrollTop = 0; if (v && mobile.matches) feuille.aller(2); }
function chercher(t) { fermerVues(); q = $("#q").value = t; lister(); $("#accueil .defile").scrollTop = 0; if (mobile.matches) feuille.aller(1); }
/* Le prix de chaque voisin dépend de son partage : sans le moteur, encore en route, pas d'euros. */
function evaluer(c) {
  if (app.moteur && c.a_recalculer && c.partage_kwh === null) Object.assign(c, Implantation.completer(app.moteur, c, app.par));
  if (!app.moteur) return Object.assign(c, { kwh: c.partage_kwh, e: null, verdict: undefined });
  const e = Affinage.calculer(app.moteur, c, app.par, app.faits, app.affinages[c.id], app.prix, false, app.engages); Object.assign(c, { kwh: e.total_kwh, e: e.euros, verdict: e.verdict, affine: e.affine, si_garde: e.si_garde, estime: e.estime, tient: Decision.tient(e) });
}
function direPrix() { const g = prixAGarder(prix, depart); $("#b-prix span").textContent = g ? "Prix modifiés" : "Prix"; garder("prospection-prix", g); }
function reglerPrix(k, v) { prix[k] = Array.isArray(base[k]) ? decaler(base[k], v) : v / 100; }
/* Un curseur envoie des dizaines de valeurs par seconde : un seul calcul par image. */
let prevu = 0;
const recalculer = () => { prevu ||= requestAnimationFrame(() => { prevu = 0; direPrix(); C.forEach(evaluer); classer(C, tranches).forEach((c, i) => c.place = i); if (choisie) fiche.rafraichir(); else app.ficheBatterie.rafraichir(); lister(); app.zone.changer(); app.agenda.changer(); app.batteries.changer(); }); };

/* Les centrales ajoutées par Florent. Leur rang suit celui des données et ne change plus : Claude désigne une centrale par son rang. */
const ajoutees = new Map();
function ajoutes() {
  illisibles = [];
  return Object.entries(app.nouvelles).filter(([, x]) => Zones.de(x?.zone) === zone.epci).map(([id, x]) => {
    const cle = JSON.stringify(x), f = ajoutees.get(id); if (f?.cle === cle) { if (!f.c) illisibles.push(x); return f.c; }
    const c = Implantation.nouvelle({ ...(x && typeof x === "object" ? x : {}), id }, app.contexte()); if (!c) illisibles.push(x); if (c) c.rang = f?.rang ?? D.length + ajoutees.size + 1;
    ajoutees.set(id, { cle, c, rang: c?.rang ?? D.length + ajoutees.size + 1 }); return c;
  }).filter(Boolean);
}
/* Une centrale placée par Florent remplace celle des données partout : carte, liste, fiche, zone et Claude. Son cercle garde les voisins d'accord. */
const faites = new Map();
/* Les cercles choisis se relisent avec les voisins du jour : un nouveau site y entre, un site disparu en sort. */
function recercler(x) {
  const ici = new Map(C.map(c => [c.id, c])), relire = (o, id) => { if (o.cercle && ici.has(id)) o.cercle = Implantation.recercler(o.cercle, ici.get(id), app.contexte(id)); };
  for (const [id, a] of Object.entries(x.affinages)) relire(a, id); for (const p of Object.values(x.projets)) relire(p, p.centrale);
  return x;
}
function implanter() {
  const accords = Affinage.accords(app.affinages), kwh = Affinage.consommations(app.faits), corrigees = JSON.stringify(kwh);
  C = [...D, ...ajoutes()].map(d => {
    const x = app.implantations[d.id], oui = accords[d.id] || [], siens = app.poses(d.id); if (!x && !oui.length && !siens.length) return d;
    const cle = JSON.stringify([x, siens]), qui = oui.join() + corrigees; let f = faites.get(d.id);
    if (f?.d !== d || f.cle !== cle) faites.set(d.id, f = { d, cle, base: Implantation.elargir(Implantation.accueillir(x ? Implantation.appliquer(d, x, app.contexte()) : d, siens, app.contexte(d.id)), x?.perimetre, app.contexte(d.id)) });
    if (f.qui !== qui) Object.assign(f, { qui, c: f.base.perimetre ? f.base : Implantation.garderAccords(f.base, oui, app.contexte(d.id), kwh) });
    return f.c;
  });
  ignorees = D.filter(d => app.implantations[d.id]?.position && !Implantation.position(app.implantations[d.id].position, app.contexte()));
  app.portee = new Map(); for (const x of C) for (const [k] of x.voisins) app.portee.set(k, (app.portee.get(k) || 0) + 1);
  const groupes = new Map(), seules = new Map(); for (const c of C) { const [m, k] = placee(c) ? [groupes, c.x + "," + c.y] : [seules, c.commune]; m.set(k, [...(m.get(k) || []), c]); }
  for (const l of groupes.values()) l.forEach((c, i) => { c.r = 5 + Math.sqrt(c.kw) / 12; const a = i / l.length * 2 * Math.PI, d = l.length > 1 ? 6 + l.length * 2.4 : 0; c.ecart = [Math.cos(a) * d, Math.sin(a) * d]; });
  geo.vides = [...seules].map(([nom, c]) => ({ nom, c, x: c[0].x, y: c[0].y })); attribuer(); recercler(app);
  const n = choisie && C.find(c => c.id === choisie.id); if (choisie?.id && !n) { supprimee ||= { nom: nom(choisie) }; fermer(); }      // supprimée, ici ou sur un autre appareil, même pendant son placement
  if (n && n !== choisie) { const bouge = n.x !== choisie.x || n.y !== choisie.y || n.perimetre !== choisie.perimetre || !n.sdis !== !choisie.sdis; choisie = n; if (!placer.actif()) { app.engages = engager(app.affinages); evaluer(n); legender();
    /* À l'image suivante : avec la touche Tab, le curseur doit d'abord être passé au champ d'après. */
    requestAnimationFrame(() => patienter("fiche", () => { if (choisie === n && !placer.actif()) { fiche.ouvrir(n, true); if (bouge) viserCentrale(n); } })); } }
}
/* Cmd+K pendant la saisie, ou un toucher sur la carte : quitter le champ l'enregistre avant de partir, et « C » et « choisie » peuvent alors changer.
   Sauf un champ du business plan : il n'est lu qu'un instant après, donc perdu si une fiche s'ouvre ou se ferme entre-temps. */
const quitterChamp = () => { if (document.activeElement?.closest("#fiche,#fiche-batterie")) document.activeElement.blur(); };
/* projet : identifiant du projet à ouvrir, sinon la version de travail. */
function ouvrir(c, projet = null) {
  quitterChamp(); c = C.find(x => x.id === c?.id); if (!c) return;      // refaite par la saisie, ou disparue des données
  rester(); retrouver(); app.france.fermer(); fermerBatterie();
  placer.fermer(); supprimee = null; if (c.a_recalculer) evaluer(c);
  /* La même centrale, retouchée ou replacée, garde son projet ouvert. */
  app.projet = projet || (choisie?.id === c.id ? app.projet : null); choisie = c; libre = false; $("#accueil").hidden = true; $("#fiche").hidden = false; fiche.ouvrir(c); $("#fiche .defile").scrollTop = 0; $("#panneau").setAttribute("aria-label", "Fiche de la centrale");
  legender(); if (mobile.matches) { feuille.aller(1); } viserCentrale(c); cam.foc.vers(1); animer(carteAnim);
}
function fermer() {
  quitterChamp(); fermerBatterie(); if (!choisie) return;
  placer.fermer(); const c = choisie; choisie = null; app.projet = null; fiche.fermer(); $("#fiche").hidden = true; $("#accueil").hidden = false; $("#panneau").setAttribute("aria-label", "Choisir une centrale");
  cam.foc.vers(0); libre = false; lister(); toutVoir(); legender(); if (!mobile.matches) ([$(`#projets:not([hidden]) [data-id="${CSS.escape(c.id)}"]`), $(`.rang[data-id="${CSS.escape(c.id)}"]`), $(`#zone:not([hidden]) [data-id="${CSS.escape(c.id)}"]`), $(`#agenda:not([hidden]) [data-id="${CSS.escape(c.id)}"]`)].find(b => b?.offsetParent) || $("#q")).focus({ preventScroll: true });
}
/* La fiche d'une batterie se pose sur celle de sa centrale, qui reste ouverte dessous, ou sur l'accueil pour le groupe de sites de la zone. epci : cette zone. */
let dessous = 0;
function ouvrirBatterie(epci) {
  quitterChamp(); if (epci) fermer(); else if (!choisie) return; const sous = epci ? "#accueil" : "#fiche";
  dessous = $(sous + " .defile").scrollTop; $(sous).hidden = true; $("#fiche-batterie").hidden = false; app.ficheBatterie.ouvrir(epci); $("#fiche-batterie .defile").scrollTop = 0; $("#panneau").setAttribute("aria-label", "Batterie"); $("#bat-titre h2").focus({ preventScroll: true });
}
/* Rend faux s'il n'y avait rien à fermer. */
function fermerBatterie() {
  if (!app.ficheBatterie.ouverte()) return false; quitterChamp(); const seule = app.ficheBatterie.seule(), sous = seule ? "#accueil" : "#fiche"; if (!app.ficheBatterie.ouverte()) return true;      // la saisie a pu tout fermer
  app.ficheBatterie.fermer(); $("#fiche-batterie").hidden = true; $(sous).hidden = false; $(sous + " .defile").scrollTop = dessous; $("#panneau").setAttribute("aria-label", seule ? "Choisir une centrale" : "Fiche de la centrale");
  ($(seule ? "#b-batteries" : "#bat-carte button") || $("#titre h2"))?.focus({ preventScroll: true }); return true;
}
app.ouvrirBatterie = ouvrirBatterie; app.versBatteries = () => allerVue("batteries");
const MARQUES = { cadre: '<path d="M2 2h12v12H2z"/>', friche: '<path d="m8 0 8 8-8 8-8-8z"/>', indice: '<path d="M8 1.5 15 14H1z"/>', immeuble: '<path d="M8 1 15 7v8H1V7z"/>', borne: '<path d="M10 0 3 9h4L6 16l7-9H9z"/>', sdis: '<path d="M8 0 14.5 3v5.5C14.5 12.5 11 15 8 16 5 15 1.5 12.5 1.5 8.5V3z"/>', parking: '<rect x="1" y="1" width="14" height="14" rx="4"/><text x="8" y="11.6" text-anchor="middle">P</text>' };
const marque = t => `<svg class="marque" viewBox="0 0 16 16" style="--c:var(--${SIGNES[t]})" aria-hidden="true">${MARQUES[t]}</svg>`;
function legender() {
  const v = couches.visible, L = (choisie ? v("voisins") ? [["bleu", "Voisin retenu, mesuré"], ["contour", "Voisin retenu, estimé"], ...(fiche.voisins().some(m => m.source === "confirmé par toi") ? [["eau", "Confirmé par toi"]] : []), ["gris", "Pas retenu"]] : [] : [...(v("centrales") ? [["bon", "Intéressant"], ["moyen", "À creuser"], ["", "Pas intéressant"]] : []), ...(v("localiser") ? [["creux", "À localiser"]] : [])]).map(([c, t]) => `<span><i class="pt ${c}"></i>${t}</span>`);
  for (const c of couches.liste()) if (SIGNES[c.nom] && v(c.nom)) L.push(`<span>${marque(c.nom)}${c.titre}</span>`);
  if (choisie?.perimetre && !choisie.sdis && v("cercle") && geo.communes.some(k => k.jusqua < choisie.perimetre && atteinte(k, choisie))) L.push('<span><i class="pt estompe"></i>Commune trop urbaine</span>');
  direPerimetre(); const pose = placer.actif(), seance = !choisie && !!visitee, photo = pose || seance || v("photo"); $("#legende").innerHTML = L.join(""); $("#legende").hidden = pose || seance || !L.length; $("#b-couches").hidden = pose || seance;
  $("#credit").textContent = (photo ? (pose && placer.credit()) || fonds.credit : "").replace(/(.)$/, "$1. ") + "IGN, geo.api.gouv.fr, OpenStreetMap"; $("#credit").classList.toggle("photo", photo);
}

const atteinte = (commune, c) => { const [x0, y0, x1, y1] = boiteDe(commune), r = c.perimetre / 2; return Math.hypot(borne(c.x, x0, x1) - c.x, borne(c.y, y0, y1) - c.y) < r; };
/* ---------- Périmètre : 2 km, 10 et 20 km sur dérogation si la commune y a droit, ou 20 km si des pompiers participent ---------- */
segments($("#perimetre .seg"), [[2, "2 km"], [10, "10 km"], [20, "20 km"], ["sdis", "SDIS"]], 2, v => choisie && fiche.ecrire({ [Affinage.ligne.implantation(choisie.id, "perimetre")]: { valeur: v === "sdis" ? v : +v === 2 ? null : +v } }));
function direPerimetre() {
  const el = $("#perimetre"), c = choisie; el.hidden = !c || placer.actif(); document.body.classList.toggle("avec-perimetre", !el.hidden); if (el.hidden) return;
  const max = Implantation.jusqua(c, geo.communes), pompiers = Implantation.caserne(c, app.contexte()), choix = $("#perimetre .seg");
  for (const b of $$("button", choix)) b.disabled = b.dataset.v === "sdis" ? !pompiers : +b.dataset.v > max; choix.caler(c.sdis ? "sdis" : c.perimetre || 2);
  const projet = app.leProjet(c), sdis = projet && app.boucle(app.projet, projet, c)?.sdis || c.sdis;      // une boucle décale le cercle : sa caserne n'est pas toujours la plus proche
  const voulu = app.implantations[c.id]?.perimetre; $("#perimetre p").textContent = !c.perimetre && (voulu > max || voulu === "sdis") ? `${voulu === "sdis" ? "20 km avec un SDIS" : `${voulu} km`} n'est plus possible ici : retour à 2 km` : c.sdis ? `20 km sans dérogation, si les pompiers participent. Caserne repérée : ${sdis.court || "caserne sans nom"}, ${nb(sdis.km, 1)} km` : c.perimetre ? `${c.perimetre / 2} km autour, sur dérogation` : max === 2 ? pompiers ? "10 et 20 km : commune trop urbaine. SDIS : 20 km avec les pompiers" : "10 et 20 km : commune trop urbaine" : max === 10 ? "20 km : communes rurales seulement" : "10 et 20 km : sur dérogation";
}

/* ---------- Couches, et fiche d'un terrain ---------- */
const jma = d => d.split("-").reverse().join("/"), surface = m2 => m2 === null ? "Surface inconnue" : m2 >= 10000 ? nb(m2 / 10000, 1) + " ha" : nb(m2) + " m²";
function panneauCouches() {
  const n = t => terrains.objets.filter(o => o.type === t).length, S = terrains.sources, s = t => S[t] ? `${nb(n(t))}. ${S[t].nom}, ${jma(S[t].date)}${S[t].manquants ? `. ${S[t].manquants} parcelles introuvables au cadastre` : ""}` : "Pas encore chargés";
  const dit = { photo: fonds.credit ? "IGN, 5 m par point" : "Pas encore chargée", centrales: `${nb(C.filter(placee).length)}. Registre national, couleur selon le verdict`, localiser: `${nb(C.filter(c => !placee(c)).length)}. Groupées au centre de leur commune`, voisins: "Plein : consommation connue. Creux : estimée", cadre: s("cadre"), friche: s("friche"), parking: `${s("parking")}. Plus de 1 500 m²`, cercle: "Tous les participants doivent y tenir. 2 km, ou plus sur dérogation ou avec un SDIS", sdis: `${nb((geo.casernes || []).length)}. IGN. Un seul dans la boucle permet 20 km, sans dérogation`,
    immeuble: app.autres ? `${nb(app.autres.filter(a => a.type === "immeuble").length)}, de 10 logements ou plus. Enedis, 2025. Chaque foyer doit dire oui` : "Pas encore chargés", borne: app.autres ? `${nb(app.autres.filter(a => a.type === "borne").length)}. Registre national. Consommation inconnue` : "Pas encore chargées",
    indice: !app.indices || app.indices.panne ? "Pas encore chargés" : `${nb(app.indices.sites.length)}. À vérifier : ce ne sont pas des centrales confirmées. ${app.indices.source}, ${jma(app.indices.date)}` };
  let groupe = "";
  $("#p-couches").innerHTML = `<div class="haut"><h2 tabindex="-1">Couches</h2><button class="rond" data-act="fermer-flot" aria-label="Fermer">${ico("croix", "width:15px")}</button></div>` + couches.liste().map(c => `${c.groupe === groupe ? "" : `<h3 class="lib">${groupe = c.groupe}</h3>`}<label class="couche"><span>${SIGNES[c.nom] ? marque(c.nom) : ""}<b>${c.titre}</b><span class="cap">${esc(dit[c.nom])}</span></span><input type="checkbox" role="switch" data-couche="${c.nom}"${couches.visible(c.nom) ? " checked" : ""}></label>${c.nom === "photo" ? `<label class="regle" id="l-opacite"${couches.visible("photo") ? "" : " hidden"}><span>Force de la photo<output class="nb"></output></span><input type="range" id="opacite" min="20" max="100" step="5"></label>` : ""}`).join("")
    + `<p class="note">Futures centrales : pour regarder. Rien ne dit qu'un projet y est autorisé.</p><p class="liens">${Object.values(S).map(x => `<a class="lien" target="_blank" rel="noopener" href="${esc(x.url)}">${esc(x.nom.split(",")[0])}</a>`).join("")}</p>`;
  calerOpacite();
}
function calerOpacite() { const r = $("#opacite"), v = Math.round(couches.opacite() * 100); r.value = v; r.style.setProperty("--v", (v - 20) / 80 * 100 + "%"); $("#l-opacite output").textContent = v + " %"; }
$("#p-couches").oninput = e => {
  const n = e.target.dataset.couche; if (n) { couches.basculer(n); if (n === "photo") $("#l-opacite").hidden = !couches.visible("photo"); if (objet && !couches.visible(objet.type)) montrerObjet(null); legender(); } else { couches.opacite(e.target.value / 100); calerOpacite(); }
  redessiner();
};
const VUS = { toit: "sur photo", satellite: "par satellite", osm: "sur OpenStreetMap" };
const SORTES = { cadre: "Surface compatible avec le solaire au sol", friche: "Friche", parking: "Grand parking" };
function montrerObjet(o) {
  if (!o && !objet) return; objet = o || null; const el = $("#objet"); el.hidden = !o; redessiner(); if (!o) return;
  if (o.type === "indice") {
    const deja = Couches.deja(o, C).map(nom);
    el.innerHTML = `<div class="haut"><div><h3>Indice de panneaux</h3><p class="cap">${esc(Implantation.commune(o.x, o.y, geo.communes) || "")}</p></div><button class="rond" data-act="fermer-objet" aria-label="Fermer">${ico("croix", "width:15px")}</button></div>
<p>${o.kwc ? `<b class="nb">Environ ${nb(Number(o.kwc.toPrecision(2)))} kWc</b>. ` : ""}Vu ${esc(o.sources.map(s => VUS[s] + (s === "toit" && o.vu ? ` dès ${o.vu}` : "")).join(", "))}.</p><p class="alerte">Indice, pas une centrale confirmée.</p>${deja.length ? `<p>Centrale déjà placée à moins de 300 m : ${esc(deja.join(", "))}.</p>` : ""}
<p class="liens"><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${o.lat},${o.lon}">Voir sur Google Maps</a></p>`;
    if (mobile.matches) feuille.aller(0); return;
  }
  if (o.type === "sdis") {
    const km = choisie && placee(choisie) ? Math.hypot(o.x - choisie.x, o.y - choisie.y) : null;
    el.innerHTML = `<div class="haut"><div><h3>${esc(o.nom)}</h3><p class="cap">Service d'incendie et de secours${o.approx ? ", position approximative" : ""}</p></div><button class="rond" data-act="fermer-objet" aria-label="Fermer">${ico("croix", "width:15px")}</button></div>
${km === null ? "" : `<p>À <b class="nb">${nb(km, 1)} km</b> de la centrale.</p>`}<p>${km !== null && km > 10 ? "Hors du cercle de 20 km autour de cette centrale." : `S'il participe, la boucle peut aller jusqu'à <b>20 km, sans dérogation</b>.${km === null ? "" : " Choisis « SDIS » au-dessus de la carte."}`}</p><p class="cap">Consommation inconnue, hors calcul. Article L. 315-2 du code de l'énergie.</p>
<p class="liens"><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${o.lat},${o.lon}">Voir sur Google Maps</a></p>`;
    if (mobile.matches) feuille.aller(0); return;
  }
  if (o.type === "immeuble" || o.type === "borne") {
    el.innerHTML = `<div class="haut"><div><h3>${esc(Autres.nom(o))}</h3><p class="cap">${o.type === "immeuble" ? `Immeuble de logements, ${esc(o.commune)}` : `Station de recharge${o.operateur ? `, ${esc(o.operateur)}` : ""}`}</p></div><button class="rond" data-act="fermer-objet" aria-label="Fermer">${ico("croix", "width:15px")}</button></div><p>${esc(Autres.detail(o))}.</p>${o.tel ? `<p>Exploitant : <a class="lien" href="tel:${o.tel.replace(/ /g, "")}">${o.tel}</a></p>` : ""}<p class="cap">Hors calcul. Pour le compter, ouvre une centrale proche, puis « Autres consommateurs ».</p>`;
    if (mobile.matches) feuille.aller(0); return;
  }
  const s = terrains.sources[o.type], deja = Couches.deja(o, C).map(nom), avis = [...(deja.length ? [`Centrale déjà placée à moins de 300 m : ${deja.join(", ")}. Le terrain est peut-être déjà équipé.`] : []), ...o.alertes];
  el.innerHTML = `<div class="haut"><div><h3>${esc(o.nom)}</h3><p class="cap">${o.nom.startsWith(SORTES[o.type]) ? "" : SORTES[o.type] + ", "}${esc(o.commune)}</p></div><button class="rond" data-act="fermer-objet" aria-label="Fermer">${ico("croix", "width:15px")}</button></div>
<p><b class="nb">${surface(o.surface_m2)}</b>. ${esc(o.statut)}.</p>${avis.map(a => `<p class="alerte">${esc(a)}</p>`).join("")}
<p class="cap">${esc(s.nom)}, ${jma(s.date)}${o.vu ? `, site relevé le ${jma(o.vu)}` : ""}. À regarder seulement : ce n'est pas une autorisation.</p>
<p class="liens"><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${o.lat},${o.lon}">Voir sur Google Maps</a></p>`;
  if (mobile.matches) feuille.aller(0);
}

/* Le propriétaire retrouvé donne son nom à la centrale, dans la liste et la fiche. */
function attribuer() { for (const c of C) if (!c.nom) c.exploitant = Implantation.exploitant(c, app.indices?.propositions[c.id]) || undefined; if (app.dossiers) for (const c of C) c.proprietaire = app.dossiers[c.id] ? Contacts.proprietaire(app.dossiers[c.id]) : undefined; }
function nommer() {
  if (!C.length || !app.dossiers) return; attribuer();
  lister(); fiche.rafraichir();
}
function suivreContacts(db) {
  db?.collection("contacts").onSnapshot(cliche => {
    if (cliche.metadata.fromCache && !cliche.docs.length) return;
    app.dossiers = Object.fromEntries(cliche.docs.map(d => [d.id, Contacts.lire(d.data())]).filter(([, d]) => d)); nommer();
  }, () => { app.coupeContacts = !app.dossiers; fiche.direContacts(); });
}

/* ---------- Prix ---------- */
const CURSEURS = [["part_producteur", "Part de la marge pour le producteur", 0, 100, 5, "%"], ["gain_voisin", "Gain minimum du voisin", 0, 40, 1, "%"], ["ajustement", "Prix payés par les voisins", 70, 150, 1, "% du prix probable"], ["frais_an", "Frais de gestion", 0, 10000, 250, "€/an"]];
function panneauPrix() {
  $("#p-prix").innerHTML = `<div class="haut"><div><h2 tabindex="-1">Prix généraux</h2><p>Pour toutes les centrales, hors TVA. Un voisin qui gagne moins que son minimum n'est pas recruté.</p></div><button class="rond" data-act="fermer-flot" aria-label="Fermer">${ico("croix", "width:15px")}</button></div>` + CURSEURS.map(([k, t, a, b, s, u]) => `<label class="regle"><span>${t}<output class="nb" id="o-${k}"></output></span><input type="range" id="r-${k}" min="${a}" max="${b}" step="${s}" data-u="${u}"></label>`).join("") + `<label class="couche"><span><b>Taxe évitée sous 1 MW</b><span class="cap">Éteint par prudence : la loi de finances 2027, promulguée le 30/12/2026, y met fin.</span></span><input type="checkbox" role="switch" id="r-taxe"></label>` + `<button class="pilule" data-act="defaut" style="margin-top:12px;width:100%;justify-content:center;height:40px">Revenir aux prix de départ</button>`;
  caleCurseurs(); $("#p-prix").oninput = e => { if (e.target.id === "r-taxe") return app.reglerTaxe(!e.target.checked); reglerPrix(e.target.id.slice(2), +e.target.value); caleCurseurs(); app.mesprojets.patienter(); recalculer(); };
}
const caleCurseurs = () => { $("#r-taxe").checked = !Prix.taxeDue(prix, base); CURSEURS.forEach(([k, , a, b, , u]) => { const r = $("#r-" + k), v = Array.isArray(prix[k]) ? prix[k][1] : Math.round(prix[k] * 100); r.value = v; r.style.setProperty("--v", (v - a) / (b - a) * 100 + "%"); $("#o-" + k).textContent = `${nb(v)} ${u}`; }); };
function limites(r) {
  $("#date").textContent = `${zone.nom}, calcul du ${r.calcule_le.split("-").reverse().join("/")}`;
  $("#p-limites").innerHTML = `<div class="haut"><h2 tabindex="-1">À savoir avant d'appeler</h2><button class="rond" data-act="fermer-flot" aria-label="Fermer">${ico("croix", "width:15px")}</button></div><h3>Les euros</h3><ul><li>Des ordres de grandeur, à confirmer par l'étude.</li><li><b>Normal et optimiste</b> : en normal, un voisin pas encore d'accord compte pour moitié. En optimiste, ils disent tous oui, au prix le plus haut. Un voisin d'accord compte en entier, à son prix.</li><li><b>Intéressant</b> : le producteur gagne au moins ${nb(app.seuils?.min_prod ?? 0)} € par an en normal.</li><li><b>Prix de vente d'une centrale</b> : supposé, d'après les barèmes officiels S17 et S21 (mise en service un an après la demande de raccordement) ou la moyenne de son appel d'offres. Sans l'indexation annuelle.</li><li><b>Prix payé par un voisin</b> : supposé selon sa taille, d'après le tarif réglementé d'août 2026, sans le réseau. Un contrat de 2025 coûte moins, un contrat signé aujourd'hui près de moitié plus. Au-dessus de 250 kVA, ces écarts sont repris des sites plus petits. Sa facture remplace l'estimation.</li><li><b>Taxe évitée</b> : seulement sous 1 MW, réduite pour les grosses industries. Comptée comme payée au départ, car la loi de finances 2027, promulguée le 30/12/2026, met fin à l'avantage.</li><li><b>Frais d'un voisin</b> : 5, 66 ou 132 € par an selon sa taille, déjà retirés de son économie. Il est proposé seulement s'il y gagne au moins 10 % et ${nb(app.seuils?.min_voisin ?? 0)} € par an.</li><li><b>Au-dessus de 500 kW</b> : deux cas, sans complément de rémunération, ou s'il est gardé. Le ministère dit gardé pour les appels d'offres de 2024 et 2025. Avant, à vérifier dans le contrat.</li></ul>
<h3>Les voisins</h3><ul><li>Une adresse peut regrouper plusieurs entreprises : il faut alors plusieurs accords.</li><li>« Mesuré » vient d'Enedis.${r.part_facteur_2 === null ? "" : ` « Estimé » : ${nb(r.part_facteur_2 * 100)} % des consommations tombent à un facteur 2 près.`}</li><li>Les courbes sont des courbes types par activité.</li><li>Un site ne peut être que dans une opération à la fois (convention Enedis-MOP-CF_037E, version 2 du 01/10/2026, article 2). D'accord avec une centrale, il sort du calcul des autres.</li>${r.operations?.noms.length ? `<li>${esc(r.operations.noms.join(", "))} : autoconsommation collective déjà en place. ${r.operations.centrales} centrales, très probablement les siennes, et ${r.operations.consommateurs} points de consommation sont retirés du calcul. Des participants non publiés restent comptés.</li>` : ""}</ul>
<h3>Les centrales</h3><ul><li>Calculées une par une : deux centrales proches comptent les mêmes voisins. Leurs énergies ne s'additionnent pas.</li><li><b>Périmètre</b> : 2 km sans demande. 10 km si toutes les communes sont périurbaines ou rurales, 20 km si toutes sont rurales, avec une dérogation du ministère. 20 km partout, sans dérogation, si un service d'incendie et de secours participe. Le gain y est sans doute surestimé : les frais de gestion restent les mêmes.</li><li><b>Plafond de 5 MW</b> : il faut moins, en puissance crête. Une plus grosse centrale n'en dédie qu'une part, le reste garde son contrat. Règle confirmée par toi le 31/12/2026, sans texte officiel trouvé : à faire écrire par Enedis avant de signer.</li><li><b>Contrats de 2006 et 2010</b> : arrêtés en 2027 par la loi de finances (article 165). L'app pose la question aux centrales en service avant ${r.regles.anciens.service_avant.slice(0, 4)}. Un nouveau contrat est parfois possible sous 250 kWc : non compté, son arrêté n'est pas paru.</li><li><b>Partage de l'énergie</b> : à chaque quart d'heure, le plus petit de la production et de la consommation, réparti selon la consommation. Au 01/07/2027, ce que les clés laissent ira aussi aux voisins qui consomment encore (décret 2026-561). D'ici là, des clés mal réglées partagent moins.</li><li><b>Position probable</b> : trouvée par recoupement (terrain loué, nom, panneaux sur la photo). À confirmer avant de t'appuyer dessus. Sa note ne dépasse pas C.</li><li><b>À localiser</b> : placée au centre de sa commune tant que tu ne l'as pas placée. Les pistes sont des indices, jamais une preuve.</li></ul>
<h3>Tes données et Claude</h3><ul><li>Ton suivi et tes corrections sont gardés avec la page, sur tous tes appareils. Tes projets, notes et contacts : toi seul peux les lire.</li><li>La consommation, le nom et l'activité d'un voisin valent pour toutes les centrales. Son accord ou son refus, pour une seule.</li><li>Claude lit les chiffres de la fiche. Une phrase qui en cite un autre est retirée. Relis toujours. Pour un message, il ne lit ni les euros ni le nom des consommateurs.</li><li>Les contacts viennent de sources publiques, citées avec leur date.</li></ul><details><summary>Sources</summary><ul>${r.sources.map(s => `<li>${esc(s)}</li>`).join("")}</ul></details>`;
}
let flot = null, retour = null;
function basculer(el, b) { if (flot === el) return fermerFlot(); fermerFlot(); const r = b.getBoundingClientRect(), l = Math.min(372, innerWidth - 24); let x = borne(r.right - l, 12, innerWidth - l - 12), y = r.bottom + 10; if (b.closest("#monde")) { x = $("#monde").getBoundingClientRect().right + 12; y = Math.max(12, r.bottom - el.offsetHeight); }   // la carte reste visible
  el.style.left = x + "px"; el.style.top = y + "px"; el.style.setProperty("--ox", r.left + r.width / 2 - x + "px"); el.style.transformOrigin = b.closest("#monde") ? "0 100%" : ""; el.classList.add("ouvert"); flot = el; retour = b; el.querySelector("h2").focus({ preventScroll: true }); }
function fermerFlot() { if (!flot) return; flot.classList.remove("ouvert"); if (flot.contains(document.activeElement)) retour?.focus({ preventScroll: true }); flot = null; }

/* ---------- Actions ---------- */
const ACTIONS = { ...app.france.actions, chercher: () => { if (app.france.ouverte()) return app.france.chercher(); allerVue("centrales"); $("#q").focus(); $("#q").select(); }, toutes: () => { const n = $$("#rangs .rang").length; toutes = true; lister(); $$("#rangs .rang")[n]?.focus({ preventScroll: true }); }, bilan: () => allerVue("zone"), ...app.zone.actions, ...app.agenda.actions, ...app.batteries.actions, "bat-fermer": fermerBatterie, ...app.mesprojets.actions, ...app.noms.actions, noms: () => { fermer(); montrerNoms(true); }, effacer: () => { chercher(""); $("#q").focus(); }, plus: () => toile.zoomer(1.7), moins: () => toile.zoomer(1 / 1.7), cadrer: () => { libre = false; placer.actif() ? cadrerCommune(placer.centrale()) : choisie ? viserCentrale(choisie) : toutVoir(); }, fermer, prix: b => basculer($("#p-prix"), b), limites: b => basculer($("#p-limites"), b), couches: b => { panneauCouches(); basculer($("#p-couches"), b); }, supprimer: b => { const c = C.find(c => c.id === b.dataset.centrale); if (!c?.ajoutee) return; const { efface, remet } = Affinage.supprimer(app.corrections.tout(), c.id); supprimee = { nom: nom(c), remet }; app.corrections.ecrire(efface); lister(); },
  remettre: () => { const s = supprimee; supprimee = null; if (s?.remet) app.corrections.ecrire(s.remet); lister(); }, "fermer-objet": () => { montrerObjet(null); toile.focus({ preventScroll: true }); }, "fermer-flot": fermerFlot, defaut: () => { prix = structuredClone(depart); caleCurseurs(); recalculer(); }, ...fiche.actions, ...placer.actions };
document.addEventListener("click", e => {
  const b = e.target.closest("button"); if (flot && !e.target.closest(".flot") && !b?.dataset.act && !(flot.id === "p-couches" && e.target === toile)) fermerFlot(); if (!b) return;
  if (b.closest("#projets") && app.mesprojets.trop_vite()) return;
  if (b.dataset.act) ACTIONS[b.dataset.act](b);
  const la = b.dataset.id && (app.projets[b.dataset.projet]?.zone || app.ou(b.dataset.id));
  if (la && la !== zone.epci) return changerZone(la, { id: b.dataset.id, projet: b.dataset.projet, vers: b.dataset.vers });
  if (b.dataset.id) { ouvrir(C.find(c => c.id === b.dataset.id), b.dataset.projet); if (b.dataset.vers) fiche.vers(b.dataset.vers); if (e.detail === 0) $("#titre h2").focus({ preventScroll: true }); }   // au clavier : on entre dans la fiche
});
document.addEventListener("keydown", e => { if (e.key === "Escape") { if (flot) fermerFlot(); else if (objet) montrerObjet(null); else if (e.target.id === "q") chercher(""); else if (e.target.matches("input,textarea,select")) e.target.blur(); else if (placer.actif()) placer.quitter(); else if (app.france.ouverte()) app.france.retour(); else if (!fermerBatterie()) fermer(); } if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !e.target.closest("input,textarea"))) { e.preventDefault(); ACTIONS.chercher(); } });
$("#q").oninput = e => { q = e.target.value.trim(); lister(); }; $("#q").onfocus = () => { if (mobile.matches) feuille.aller(2); };
$("#q").onkeydown = e => { if (e.key === "Enter") $("#projets .rang[data-id],#rangs .rang")?.click(); };

/* ---------- Ordinateur ou téléphone ---------- */
function recaler() { if (feuille.actif) { feuille.y.poser(feuille.pos(feuille.cran)); feuille.rendre(); feuille.aller(feuille.cran); } }
function format() {
  const m = mobile.matches, l = $("#panneau"); l.classList.toggle("feuille", m); feuille.actif = m;
  if (m) feuille.cran = 1; else { l.style.transform = ""; $$(".defile", l).forEach(d => d.style.paddingBottom = ""); }
  recaler(); if (geo && W && !choisie) toutVoir(true);
}
mobile.onchange = format;
matchMedia("(prefers-color-scheme:dark)").onchange = teinter; new MutationObserver(teinter).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

/* Base et Claude : seulement dans la page publiée, et après le premier affichage. */
const capacite = async nom => { try { return await window.claude?.use?.(nom) || null; } catch { return null; } };
capacite("db").then(db => { app.garde.brancher(db); app.corrections.brancher(db); suivreContacts(db); }); capacite("downloads").then(d => { app.fichiers = d; fiche.rafraichir(); }); capacite("sample").then(async s => { app.sample = s || null; app.limites = await s?.limits?.().catch(() => null) || null; app.zone.dessiner(); fiche.rafraichir(); fiche.direContacts(); });
const reessayer = () => { app.garde.reessayer(); app.corrections.reessayer(); if (app.panne) chargerMoteur(); if (app.indices?.panne) chargerIndices(); if (zone && !autres.pret) chargerAutresZones(); };
addEventListener("online", reessayer); document.addEventListener("visibilitychange", () => { if (!document.hidden) reessayer(); });

/* Une réponse qui arrive après un changement de zone est oubliée. */
const lireFichier = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }), jamais = new Promise(() => {});
const json = f => { const z = zone; return lireFichier(Zones.dossier(z.epci) + f + ".json").then(o => z === zone ? o : jamais, e => { if (z !== zone) return jamais; throw e; }); };
/* Les courbes pèsent 1,5 Mo : la carte s'affiche sans les attendre. */
const chargerMoteur = () => { app.panne = false; return json("moteur").then(m => { app.moteur = Moteur(m); recalculer(); if (choisie?.a_recalculer && !placer.actif()) { evaluer(choisie); fiche.ouvrir(choisie, true); } }).catch(e => { app.panne = true; lister(); fiche.rafraichir(); app.zone.dessiner(); app.batteries.changer(); console.error(e); }); };
/* Les couches ne bloquent rien : sans elles, le reste de l'outil marche. */
const chargerCouches = () => Promise.all(["terrains", "fonds"].map(json)).then(([t, f]) => { terrains = t; fonds = f; legender(); if (flot?.id === "p-couches") panneauCouches(); redessiner(); }).catch(e => console.error(e));
const chargerAutres = () => json("autres").then(l => { app.autres = l; if (flot?.id === "p-couches") panneauCouches(); redessiner(); fiche.rafraichir(); }).catch(e => console.error(e));
/* Le poste électrique probable : un indice de plus, sans effet sur le calcul. */
const chargerPostes = () => json("postes").then(b => { app.postes = Postes(b); fiche.rafraichir(); }).catch(e => console.error(e));
let indicesPrets = null;
const chargerIndices = () => indicesPrets ||= json("indices").then(i => { for (const s of i.sites) s.type = "indice"; app.indices = i; if (C.length) { attribuer(); lister(); fiche.rafraichir(); } }).catch(e => { indicesPrets = null; app.indices = { sites: [], propositions: {}, panne: true }; console.error(e); }).then(() => { if (flot?.id === "p-couches") panneauCouches(); redessiner(); });
/* Ce que contiennent les autres zones : un voisin d'accord là-bas n'est plus libre ici. */
const chargerAutresZones = () => Promise.all(zones.filter(z => !cles[z.epci]).map(z => lireFichier(Zones.dossier(z.epci) + "cles.json").then(c => { cles[z.epci] = c; }))).catch(e => console.error(e)).then(() => { situer(); app.engages = engager(app.affinages); recalculer(); });
const situer = () => { autres = Zones.ailleurs(zones, zone.epci, cles, app.nouvelles); };
function preparerEcran() {
  $("#tri").innerHTML = Object.entries(TRIS).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join(""); $("#tri").onchange = e => { ordre = e.target.value; lister(); };
  segments($("#vues"), Onglets.vues({ appels: 0 }), "centrales", allerVue, { role: "tab", etat: "aria-selected", plus: k => ` id="b-${k}"` });
  segments($("#filtre"), [["toutes", "Toutes"], ["interessant", "Intéressantes"], ["creuser", "À creuser"], ["localiser", "À localiser"]], filtre, x => { filtre = x; toutes = false; lister(); });
  $("#zone-choix").innerHTML = zones.map(z => `<option value="${esc(z.epci)}">${esc(z.nom)}, ${nb(z.centrales)} centrales</option>`).join(""); $("#zones").hidden = zones.length < 2; $("#zone-choix").onchange = e => changerZone(e.target.value);
}
const direZone = (texte, but) => { $("#zone-etat").innerHTML = !texte ? "" : but ? `<div class="avis">${ico("triangle")}<div>${esc(texte)} <button class="lien" data-act="zone-reessayer">Réessayer</button></div></div>` : `<p class="cap">${esc(texte)}</p>`; };
/* L'ancienne zone reste à l'écran tant que la nouvelle n'est pas là en entier. but : la centrale ou le projet à ouvrir ensuite. */
let voulue = null, enRoute = false;
/* Ouvrir une centrale pendant le chargement : c'est qu'on reste ici. */
function rester() { if (!enRoute) return; enRoute = false; demande++; $("#zone-choix").value = zone.epci; direZone(""); }
async function changerZone(epci, but = {}) {
  const z = Zones.lire(zones, epci); if (!z || z.epci !== epci) return; app.france.fermer(); if (z === zone) { rester(); direZone(""); return viserBut(but); }
  const n = ++demande; enRoute = true; voulue = [epci, but]; $("#zone-choix").value = epci; direZone(`Chargement : ${z.nom}…`);
  let d; try { d = await essentiels(z); } catch (e) { console.error(e); if (n === demande) { enRoute = false; $("#zone-choix").value = zone.epci; direZone(`Impossible de charger ${z.nom}. Tu es toujours sur ${zone.nom}.`, but); } return; }
  if (n !== demande) return; enRoute = false; fermerFlot(); fermer(); placer.fermer(); montrerObjet(null); app.noms.montrer(false); feuille.actif && feuille.aller(1);
  direZone(""); garder("prospection-zone", z.epci); installer(z, d); viserBut(but);
}
ACTIONS["zone-reessayer"] = () => changerZone(...voulue);
let perdue = false;
const introuvable = id => { if (id) { perdue = true; direZone(`Centrale introuvable dans les données de ${zone.nom}.`); } }, retrouver = () => { if (perdue) { perdue = false; direZone(""); } };
function viserBut({ id, projet, vers }) { quitterChamp(); const c = id && C.find(c => c.id === id); if (!c) return introuvable(id); ouvrir(c, projet); if (vers) fiche.vers(vers); $("#titre h2")?.focus({ preventScroll: true }); }
const essentiels = z => Promise.all(["centrales", "carte", "reglages", "voisins", "baremes"].map(f => lireFichier(Zones.dossier(z.epci) + f + ".json")));
function installer(z, [c, g, p, v, b]) {
  /* Rien de l'ancienne zone ne doit rester : ni courbes, ni couches, ni photos, ni recherche. */
  $("#b-france").disabled = false; zone = z; situer(); Object.assign(app, { moteur: null, panne: false, indices: null, autres: null, postes: null }); indicesPrets = finePrete = null; placer.vider(); app.zone.oublier(); app.agenda.oublier(); app.batteries.oublier(); app.ficheBatterie.oublier(); terrains = { sources: {}, objets: [] }; fonds = { credit: "", dalles: [] };
  for (const m of [images, faites, ajoutees, questions]) m.clear(); visitee = null; libre = false; toutes = false; q = $("#q").value = ""; supprimee = null;
  C = D = c.map(x => Implantation.finir(x, p.regles)); baremes = b; regles = p.regles; rendements = p.rendements; V = v; origine = p.origine; app.par = Object.fromEntries(v.map(x => [x.cle, x])); app.replie = p.replie_mwh; app.dependance = p.dependance; app.gain_cercle_min = p.gain_cercle_min; app.seuils = p.optimum || null; app.hypotheses = p.bp || []; app.finances = p.finance || null; app.batterie = Batterie.reglages(p.batterie); for (const x of v) x.tendance = Calculs.tendance(x, p.baisse); Seance.marquer(V, app.questions); tranches = p.tranches_mwh;
  base = p.prix; depart = Prix.depart(base); prix = prixGardes(lire("prospection-prix", null), depart); limites(p); geo = g; for (const s of g.casernes || []) s.type = "sdis"; chemins = Object.fromEntries(["fleuves", "riviere", "autoroute", "routes"].map(k => [k, new Path2D(g[k])]));
  g.communes.sort((a, b) => b.pop - a.pop).forEach(k => k.path = new Path2D(k.d)); const n = g.communes.flatMap(k => k.d.match(/-?[\d.]+ -?[\d.]+/g).map(s => s.split(" ").map(Number))), X = n.map(p => p[0]), Y = n.map(p => p[1]); g.boite = [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)];
  implanter(); Object.assign(app, lireSaisies()); app.engages = engager(app.affinages);
  direPrix(); C.forEach(evaluer);
  lister(); app.zone.dessiner(); app.agenda.changer(); app.batteries.changer(); app.mesprojets.dessiner(); legender(); panneauPrix(); teinter(); format(); if (W) { toutVoir(true); dessiner(); } nommer(); chargerMoteur(); chargerCouches(); chargerAutres(); chargerIndices(); chargerPostes(); if (!autres.pret) chargerAutresZones();
}
/* La zone gardée d'abord ; si elle ne se charge pas, une autre vaut mieux qu'un écran vide. */
lireFichier("donnees/zones.json").then(async l => {
  zones = l; const premiere = Zones.lire(l, lire("prospection-zone", null)); let echec;
  for (const z of [premiere, ...l.filter(z => z !== premiere)]) {
    let d; try { d = await essentiels(z); } catch (e) { echec ||= e; continue; }
    preparerEcran(); installer(z, d); $("#zone-choix").value = z.epci; if (z !== premiere) { voulue = [premiere.epci, {}]; direZone(`Impossible de charger ${premiere.nom}. Voici ${z.nom}.`, {}); } return;
  }
  throw echec;
})
  .catch(e => { $("#centrales").hidden = false; $("#reglages").hidden = true; $("#rangs").innerHTML = '<li class="vide"><b>Données introuvables</b>Recharge la page.</li>'; console.error(e); });
}
