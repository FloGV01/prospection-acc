/* Les demandes à Claude : une seule à la fois par sujet, toujours sur un clic, et les questions libres. Règles dans assistant.js. */
const Dialogue = app => {
const { esc } = Outils, { points } = Schemas;
const ECHECS = { rate_limited: "Limite d'utilisation atteinte. Réessaie plus tard.", session_expired: "Reconnecte-toi à Claude, puis réessaie.", invalid_json: "Réponse illisible. Réessaie.", refused: "Claude n'a pas voulu répondre. Change ta demande.", image_rejected: "Image refusée. Essaie une autre photo, ou le PDF.", images_unavailable: "Claude ne peut pas lire d'image ici. Dépose le PDF d'origine." };
const FERMES = ["not_granted", "sampling_disabled", "not_declared", "capability_disabled", "capability_removed"];

/* Une demande rangée sous sa clé : en cours, erreur ou réponse nettoyée. Un échec ne fait jamais perdre le texte d'avant. */
async function demander(ou, cle, lancer, nettoyer, afficher) {
  const arret = new AbortController(), avant = ou.get(cle); ou.set(cle, { arret }); afficher();
  const rate = (erreur, ferme) => ou.set(cle, avant && !avant.erreur ? { ...avant, echec: erreur } : { erreur, ferme });
  try {
    const r = nettoyer(await lancer(arret.signal));
    r ? ou.set(cle, r) : rate(ECHECS.invalid_json);
  } catch (x) {
    if (arret.signal.aborted || x?.code === "cancelled") avant && !avant.erreur ? ou.set(cle, avant) : ou.delete(cle);
    else { const ferme = FERMES.includes(x?.code); if (!x?.code) console.error(x); rate(ferme ? "Claude n'est pas autorisé sur cette page. Recharge-la pour changer d'avis." : ECHECS[x?.code] || "Claude n'a pas répondu. Réessaie.", ferme); }
  }
  afficher();
}
const retires = n => n ? ` ${n === 1 ? "Une phrase retirée" : n + " phrases retirées"} : chiffre que l'app n'a pas calculé.` : "";

/* ---------- Questions libres : Claude choisit le calcul, l'app le fait ---------- */
const fils = new Map(), fil = sujet => { const cle = sujet === "zone" ? `zone ${app.zoneOuverte}` : sujet; return fils.get(cle) || fils.set(cle, { texte: "", suite: [], reponses: new Map() }).get(cle); };
/* zone : la même page parle de toute la zone ou d'une centrale. version : change dès qu'une correction change un chiffre ou un nom. */
const version = () => { const p = app.projets?.[app.projet]; return JSON.stringify([app.zoneOuverte, app.faits, app.affinages, app.implantations, app.nouvelles, app.prix, Object.entries(app.questions || {}).flatMap(([k, q]) => q.ecartes ? [[k, q.ecartes]] : []), ...(p ? [app.projet, p.choix, p.prix, p.bp, p.cercle, p.optimum, p.producteurs] : [])]); };
/* Ce que Claude a lu : les chiffres et, pour la zone, ce que Florent a décidé de chaque centrale (« Retenue », « Écartée »). */
const moment = sujet => version() + (sujet === "zone" ? JSON.stringify(app.tri ?? null) : "");
function echange(x, f, i, sujet) {
  const r = f.reponses.get(x) || {}, vus = r.arret ? x.calculs : x.calculs.filter(k => k.schema), calculs = vus.length ? `<p class="cap">${r.arret ? "Calculs en cours" : "Calculs faits par l'app"} :</p><ul class="calculs">${vus.map(k => `<li>${esc(k.t)}${k.schema ? Schemas[k.schema.sorte](k.schema.lignes || k.schema) : ""}</li>`).join("")}</ul>` : "";
  return `<div class="echange"><h4>${esc(x.q)}</h4>` + (r.arret ? `<p role="status">Claude cherche la réponse…</p>${calculs}<button class="pilule" data-dialogue="arreter" data-i="${i}" data-f="arreter-${i}">Arrêter</button>`
    : r.erreur ? `<p role="status">${r.erreur}</p>${r.ferme ? "" : `<button class="pilule" data-dialogue="refaire" data-i="${i}" data-f="refaire-${i}">Réessayer</button>`}`
    : r.reponse ? `${calculs}${points("Réponse", r.reponse) || "<p>Réponse retirée : elle ne citait que des chiffres que l'app n'a pas calculés.</p>"}${points("À vérifier", r.a_verifier, "coches")}<p class="cap">Rédigé par Claude, à relire. Rien n'est enregistré.${retires(r.retires)}${x.version !== moment(sujet) ? " Réponse donnée avant ta dernière correction." : ""}</p>` : "") + "</div>";
}
/* Le bloc à poser dans la fiche ou dans le bilan de la zone. */
function bloc(sujet, exemple) {
  if (!app.sample || !app.limites?.tools) return ""; const f = fil(sujet), occupe = f.suite.some(x => f.reponses.get(x)?.arret);
  return `<div class="questions" data-sujet="${esc(sujet)}">${f.suite.map((x, i) => echange(x, f, i, sujet)).join("")}<form class="question"><label><span class="sr">Ta question à Claude</span><span class="saisie"><input name="q" autocomplete="off" maxlength="400" placeholder="${esc(exemple)}" value="${esc(f.texte)}" data-f="q-${esc(sujet)}"></span></label><button class="pilule" data-f="poser-${esc(sujet)}"${occupe ? " disabled" : ""}>Demander</button></form></div>`;
}
const afficher = sujet => sujet === "zone" ? app.zone.dessiner() : app.fiche.direAnalyse();
function poser(sujet, x) {
  const f = fil(sujet), etat = Assistant.figer(app, sujet), refs = Assistant.references(etat), lu = [], v = version(), m = moment(sujet), bilan = () => app.zone.bilan(etat, v); Object.assign(x, { calculs: [], version: m });      // un chiffre tapé dans la question n'est pas un chiffre de l'app
  return demander(f.reponses, x, async signal => {
    const faits = sujet === "zone" ? Assistant.faitsZone(await bilan(), etat, refs) : Assistant.faitsCentrale(etat, refs, sujet) + (x.faits ? `\n\n${x.faits}` : ""); lu.push(faits);
    const avant = f.suite.slice(0, f.suite.indexOf(x)).filter(y => y.version === m).map(y => ({ q: y.q, r: f.reponses.get(y)?.reponse?.join(" ") })).filter(y => y.r).slice(-3); lu.push(...avant.map(y => y.r));
    /* Tout ce que l'app répond à Claude est noté : ce sont les seuls chiffres qu'il pourra citer. */
    const tools = Assistant.outils(etat, refs, { zone: bilan, noter: (t, schema) => { x.calculs.push({ t, schema }); afficher(sujet); } })
      .map(t => ({ ...t, async execute(e) { const r = await t.execute(e); lu.push(r); return r; } }));
    return app.sample.json(Assistant.consigneQuestion(faits, x.q, avant), { tools, signal });
  }, r => Assistant.nettoyerQuestion(r, lu.join("\n"), refs), () => afficher(sujet));
}
document.addEventListener("input", e => { const s = e.target.closest(".question") && e.target.closest(".questions")?.dataset.sujet; if (s) fil(s).texte = e.target.value; });
document.addEventListener("submit", e => {
  const s = e.target.matches(".question") && e.target.closest(".questions").dataset.sujet; if (!s) return; e.preventDefault();
  const f = fil(s), q = e.target.elements.q.value.trim(); if (!q || f.suite.some(x => f.reponses.get(x)?.arret)) return;
  const x = { q, calculs: [] }; f.suite.push(x); if (f.suite.length > 6) f.reponses.delete(f.suite.shift()); f.texte = e.target.elements.q.value = ""; poser(s, x);
});
document.addEventListener("click", e => {
  const b = e.target.closest("[data-dialogue]"); if (!b) return; const s = b.closest(".questions").dataset.sujet, f = fil(s), x = f.suite[+b.dataset.i];
  if (b.dataset.dialogue === "refaire") return f.suite.some(y => f.reponses.get(y)?.arret) ? undefined : poser(s, x);
  f.reponses.get(x)?.arret?.abort(); f.suite = f.suite.filter(y => y !== x); if (!f.texte) f.texte = x.q;      // la question arrêtée revient dans le champ
});
/* Une question toute prête, avec des chiffres que l'app vient de calculer et qui ne sont pas encore sur la fiche. */
function expliquer(sujet, q, faits) {
  const f = fil(sujet); if (f.suite.some(x => f.reponses.get(x)?.arret)) return; f.suite = f.suite.filter(x => !x.faits);
  const x = { q, faits, calculs: [] }; f.suite.push(x); if (f.suite.length > 6) f.reponses.delete(f.suite.shift()); return poser(sujet, x);
}
return { demander, retires, bloc, version, expliquer };
};
