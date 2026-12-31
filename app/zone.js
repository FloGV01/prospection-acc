/* Le bilan de toute la zone : chaque voisin compté une seule fois. Calculé par assistant.js et moteur.js, expliqué par Claude à la demande. */
const Zone = app => {
const { $, esc, remplacer } = Outils, { nb } = Calculs, { points } = Schemas;
const mwh = v => nb(v / 1000) + " MWh";
let ouverte = false, calcul = null, dernier = null, minuteur = 0; const analyses = new Map();

/* Une seconde de calcul environ, par petits morceaux : la page reste vivante. */
function bilan(etat = Assistant.figer(app), v = app.dialogue.version()) {
  if (calcul?.v === v) return calcul.p;
  let t = performance.now(); const pause = async () => { if (performance.now() - t < 12) return; await new Promise(r => setTimeout(r)); t = performance.now(); };
  if (v !== app.dialogue.version()) return Assistant.zone(etat, pause);      // une question posée avant une correction garde ses chiffres
  const moi = calcul = { v, p: Assistant.zone(etat, pause) };
  moi.p.then(z => { if (calcul === moi) { dernier = { v, z }; dessiner(); } }, e => { console.error(e); if (calcul === moi) { calcul = null; dernier = { v, panne: true }; dessiner(); } });
  return moi.p;
}
function changer() { if (!ouverte || !app.moteur) return; dessiner(); clearTimeout(minuteur); minuteur = setTimeout(() => bilan(), 250); }   // un curseur de prix bouge sans cesse : on attend qu'il s'arrête

const barre = (l, note) => ({ id: l.id, nom: app.nomDe(l.id), kwh: l.total_kwh, avant: l.seule.total_kwh, gain: l.si_garde ? undefined : l.euros?.[1], note: [note, l.si_garde && `${mwh(l.si_garde.kwh)} si son complément est gardé`].filter(Boolean).join(". "), origine: l.origine });
const LEGENDE = '<p class="leg"><span><i class="pt bleu"></i>Voisins partagés</span><span><i class="pt pale"></i>Si elle était seule</span></p>';
/* Cinq voisins, et les centrales qui en gagnent un, puis les meilleures : au-delà, le schéma ne se lit plus. */
function disputes(z) {
  const d = z.disputes.slice(0, 5), rang = new Map(z.lignes.map((l, i) => [l.id, i])), gardees = new Set([...new Set([...d.map(x => x.a).filter(Boolean), ...z.lignes.map(l => l.id).filter(id => d.some(x => x.centrales.includes(id)))])].slice(0, 6));
  return Schemas.liens(d.map(x => ({ nom: x.voisin.mention_nom === "inconnue" ? Calculs.minus(x.voisin.adresse || "Adresse inconnue") : Calculs.casse(x.voisin.nom), kwh: x.voisin.kwh_an, origine: x.voisin.source, a: x.a, centrales: x.centrales.filter(id => gardees.has(id)).sort((a, b) => rang.get(a) - rang.get(b)).map(id => ({ id, nom: app.nomDe(id) })) })));
}
function dessiner() {
  const el = $("#zone"); el.hidden = !ouverte || app.cherche(); if (!ouverte) return; const z = dernier?.z;
  if (!z) return remplacer(el, `<div class="pan"><h3>Toute la zone</h3><p class="cap" role="status">${app.panne || dernier?.panne ? "Calcul indisponible : recharge la page." : "Calcul en cours…"}</p></div>`);
  const vieux = dernier.v !== app.dialogue.version(), bonnes = z.lignes.filter(l => l.verdict !== "non").slice(0, 5), schema = disputes(z);
  remplacer(el, `<div class="pan"><h3 class="lib">Énergie partageable dans la zone</h3><div class="grand nb">${nb(z.total_kwh / 1000)} <small>MWh par an</small></div><p class="cap">Sans complément de rémunération au-dessus de 500 kW, sauf si tu l'as noté gardé.</p>
<div class="g-piste gros" title="Somme des centrales une par une : ${mwh(z.somme_kwh)}"><i class="pale" style="width:100%"></i><i style="width:${z.somme_kwh ? z.total_kwh / z.somme_kwh * 100 : 0}%"></i></div>
<p class="leg"><span><i class="pt bleu"></i>Vraiment partageable</span><span><i class="pt pale"></i>Compté en double : <b class="nb">${mwh(z.somme_kwh - z.total_kwh)}</b></span></p>
${vieux ? '<p class="cap" role="status">Nouveau calcul en cours…</p>' : `<div class="trois"><div><b class="nb">${nb(z.disputes.length)}</b><span class="cap">voisins disputés, sur ${nb(z.voisins)}</span></div><div><b class="nb">${nb(z.libres.nombre)}</b><span class="cap">voisins sans place : centrales pleines</span></div><div><b class="nb">${nb(z.localiser.nombre)}</b><span class="cap">centrales à localiser, hors calcul</span></div></div>`}</div>
${app.centrales.some(c => c.perimetre) ? `<div class="avis"><div>À 10 ou 20 km, sur dérogation ou avec les pompiers : ${app.centrales.filter(c => c.perimetre).map(c => esc(app.nomDe(c.id))).join(", ")}. Les autres centrales sont comptées à 2 km.</div></div>` : ""}
${z.doubles.length ? `<div class="avis"><div>${z.doubles.map(d => `${esc(d.voisin.nom || Calculs.minus(d.voisin.adresse || "Un voisin"))} a dit oui à ${d.centrales.map(app.nomDe).map(esc).join(" et ")} : il doit choisir.`).join("<br>")}</div></div>` : ""}
<div class="pan" aria-live="polite">${claude()}</div>
<div class="pan"><h3>Les meilleures centrales</h3>${LEGENDE}${Schemas.barres(bonnes.map(l => barre(l))) || '<p class="cap">Aucune centrale intéressante à ces prix.</p>'}<p class="cap">En euros : gain du producteur par an, estimé, à confirmer.</p></div>
${schema ? `<div class="pan"><h3>Qui se dispute qui</h3><p class="leg"><span><i class="trait pris"></i>Compté ici</span><span><i class="trait"></i>Aussi à portée</span></p>${schema}</div>` : ""}`);
}
/* Claude choisit les centrales, l'app dessine leurs vrais chiffres. */
const choisies = l => { const L = new Map(dernier.z.lignes.map(x => [x.id, x])), vues = l.filter(c => L.has(c.id)); return vues.length ? `<h4>À travailler d'abord</h4>${LEGENDE}${Schemas.barres(vues.map(c => barre(L.get(c.id), c.pourquoi)))}` : ""; };
const cle = () => JSON.stringify([app.zoneOuverte, app.dialogue.version(), app.tri ?? null]), ici = v => JSON.parse(v)[0] === app.zoneOuverte, enCours = () => [...analyses].find(([v, a]) => a.arret && ici(v))?.[1];      // une correction pendant l'analyse ne doit pas cacher « Arrêter »
function claude() {
  if (!app.sample) return '<h3>Analyse par Claude</h3><p class="cap">Disponible dans la page publiée sur claude.ai.</p>';
  const a = analyses.get(cle()) || enCours(), { retires, bloc } = app.dialogue, bouton = (act, t) => `<button class="pilule" data-act="${act}" data-f="${act}">${t}</button>`;
  return "<h3>Analyse par Claude</h3>" + (!a ? `<p class="cap">Par où commencer et ce qui manque. Compte dans ton forfait Claude.</p>${bouton("analyser-zone", "Analyser la zone")}`
    : a.arret ? `<p role="status">Claude lit toute la zone…</p>${bouton("arreter-zone", "Arrêter")}`
    : a.erreur ? `<p role="status">${a.erreur}</p>${a.ferme ? "" : bouton("analyser-zone", "Réessayer")}`
    : `<p class="resume">${esc(a.resume || "Résumé retiré : chiffre non calculé par l'app.")}</p>${choisies(a.centrales)}${a.ordre.length ? `<h4>Dans l'ordre</h4><ol class="etapes">${a.ordre.map(t => `<li>${esc(t)}</li>`).join("")}</ol>` : ""}<div class="deux-points">${points("Voisins disputés", a.disputes)}${points("Il manque", a.manques, "coches")}</div><p class="cap">Texte de Claude, à relire. Graphiques de l'app.${retires(a.retires)}</p>`) + bloc("zone", "Une question sur la zone");
}
function analyser() {
  const etat = Assistant.figer(app), v = app.dialogue.version(), refs = Assistant.references(etat); let faits;
  return app.dialogue.demander(analyses, cle(), async signal => { faits = Assistant.faitsZone(await bilan(etat, v), etat, refs); return app.sample.json(Assistant.consigneZone(faits), { signal }); }, r => Assistant.nettoyerZone(r, faits, refs), dessiner);
}
/* On change de zone : ces chiffres ne sont plus ceux de la page. */
function oublier() { calcul = dernier = null; clearTimeout(minuteur); }
return { bilan, oublier, dessiner, changer, ouverte: () => ouverte, montrer(v) { ouverte = v; dessiner(); changer(); },
  actions: { "analyser-zone": analyser, "arreter-zone": () => enCours()?.arret.abort() } };
};
