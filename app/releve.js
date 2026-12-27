/* Déposer la vraie courbe d'un voisin ou de la centrale : l'accord d'abord, le fichier ensuite. Le fichier reste sur l'appareil, seul son résumé
   est rendu, et seulement avec « Utiliser cette courbe ». Lecture et contrôles dans courbe.js.
   cible : { cle, sorte: "CONS" ou "PROD", actuelle, estime_kwh, dessin(resume), refuser(resume), ecart(etude, resume), utiliser(valeur) }. */
const Releve = ({ rafraichir, cibler }) => {
const { $, esc } = Outils, { nb } = Calculs;
let s = null;      // la saisie en cours : { cle, accord, date, lit, lu, choix, unite, etude, resume, ecart, refus }

const dite = d => d.split("-").reverse().join("/"), mwh = v => nb(v / 1000, v < 9950 ? 1 : 0) + " MWh", part = v => !v ? "0 %" : v < .001 ? "Moins de 0,1 %" : nb(v * 100, v < .1 ? 1 : 0) + " %";
const aujourdhui = () => new Date().toLocaleDateString("sv-SE"), pret = () => !!s?.accord && /^20\d\d-\d\d-\d\d$/.test(s.date) && s.date <= aujourdhui();
const bouton = (quoi, t, cle, classe = "lien") => `<button class="${classe}" type="button" data-releve="${quoi}" data-cle="${cle}" data-f="r-${quoi}-${cle}">${t}</button>`;
const choix = (quoi, titre, options, pris) => `<div class="ligne-choix"><span class="cap" id="t-r-${quoi}">${titre}</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-r-${quoi}">${options.map(([v, t], i) => `<button type="button" role="radio" aria-checked="${v === pris}" tabindex="${v === pris || pris === undefined && !i ? 0 : -1}" data-releve="${quoi}" data-v="${v}" data-f="r-${quoi}-${v}">${t}</button>`).join("")}</div></div>`;
const AIDE = { CONS: ["Il ouvre son espace client Enedis", "Il exporte sa courbe de charge en CSV, sur 12 mois", "Il t'envoie le fichier, avec son accord écrit et daté"],
  PROD: ["Le producteur ouvre son espace client Enedis", "Il exporte la courbe de production en CSV, sur 12 mois", "Il t'envoie le fichier, avec son accord écrit et daté"] };

function bilan(q) {
  const r = s.resume, T = (t, v, large) => `<div${large ? ' class="large"' : ""}><dt>${t}</dt><dd class="nb">${v}</dd></div>`;
  return `<dl class="faits">${T("Période", `${dite(r.debut)} au ${dite(r.fin)}`, true)}${T(q.sorte === "PROD" ? "Production" : "Consommation", mwh(r.kwh_an))}${T("Au départ", mwh(q.estime_kwh) + ", " + q.dit)}${T("Mesures manquantes", part(r.manquants))}${r.estimes >= .005 ? T("Estimées par Enedis", part(r.estimes)) : ""}${s.ecart == null ? "" : T("Écart dû au résumé", part(s.ecart))}</dl>
${s.refus || Math.abs(Math.log(r.kwh_an / q.estime_kwh)) < .4 ? "" : `<p>Loin du chiffre de départ. Vérifie le compteur, l'unité, et s'il y a un autre compteur.</p>`}${q.dessin(r)}${s.refus ? "" : `<p class="liens">${bouton("utiliser", "Utiliser cette courbe", q.cle, "pilule pleine").replace("<button", pret() ? "<button" : "<button disabled")}${bouton("fermer", "Annuler", q.cle)}</p>`}`;
}

/* Rien, le bouton, la courbe déjà donnée, ou la saisie en cours. */
function html(q) {
  const a = q.actuelle;
  if (s?.cle !== q.cle) return !a ? "" : `<div class="papier"><h4>${q.sorte === "PROD" ? "Sa vraie production" : "Sa vraie courbe"}</h4>${q.dessin(a)}<p class="cap">Du ${dite(a.debut)} au ${dite(a.fin)}, accord du ${dite(a.accord_le)}.${a.ecart >= .1 ? ` Le résumé se trompe de ${part(a.ecart)} sur l'énergie partagée : ses journées se ressemblent peu.` : ""}</p><p class="liens">${bouton("ouvrir", "Remplacer", q.cle)}${bouton("retirer", "Retirer la courbe", q.cle)}</p></div>`;
  const plusieurs = s.lu?.compteurs?.length > 1, ok = pret();
  return `<div class="papier" id="releve"><h4>${q.sorte === "PROD" ? "Sa vraie production" : "Sa vraie courbe"}</h4>
<label class="ligne-choix"><span>${q.sorte === "PROD" ? "J'ai l'accord écrit du producteur" : "J'ai son accord écrit"}</span><input type="checkbox" role="switch" name="accord" data-f="r-accord"${s.accord ? " checked" : ""}></label>
<div class="champs"><label>Date de l'accord<span class="saisie"><input type="date" name="date" data-f="r-date" min="2020-01-01" max="${aujourdhui()}" value="${esc(s.date)}"></span></label></div>
<p class="gestes"><label class="pilule fichier"${ok ? "" : ' aria-disabled="true"'}><input class="sr" type="file" accept=".zip,.csv,.txt,.json,application/zip,text/csv,text/plain,application/json" data-f="r-fichier"${ok ? "" : " disabled"}>${s.lu ? "Choisir un autre fichier" : "Choisir le fichier"}</label>${s.resume && !s.refus ? "" : bouton("fermer", "Annuler", q.cle)}</p>
${s.lit ? '<p class="cap" role="status">Lecture du fichier…</p>' : ""}<p class="err" role="alert">${esc(s.refus || "")}</p>
${plusieurs ? choix("choix", "Compteur, 4 derniers chiffres", s.lu.compteurs.map((c, i) => [String(i), esc(c.fin_prm || `n° ${i + 1}`)]), s.choix) : ""}
${s.lu?.compteurs && s.lu.compteurs.some(c => !c.unite) ? choix("unite", "Unité des valeurs", Courbe.UNITES.map(u => [u, u]), s.unite) : ""}
${s.resume ? bilan(q) : `<details class="aide"><summary>Comment l'obtenir</summary><ol>${AIDE[q.sorte].map(t => `<li>${t}</li>`).join("")}</ol><p class="cap">Ou toi, sur le portail SGE Tiers, une fois son accord signé : historique de courbe de charge (R63), 12 mois. Dépose le .zip tel quel.</p></details><p class="cap">Le fichier reste sur cet appareil. L'app garde un résumé, sans numéro de compteur.</p>`}</div>`;
}

function calculer(q) {
  Object.assign(s, { etude: null, resume: null, ecart: undefined, refus: "" });
  const c = s.lu.compteurs?.[+s.choix]; if (!c || !(c.unite || s.unite)) return;
  const e = Courbe.etudier(c.points, c.unite || s.unite); if (e.refus) return void (s.refus = e.refus);
  s.etude = e; s.resume = Courbe.resumer(e, q.sorte); s.refus = q.refuser(s.resume) || ""; if (!s.refus) s.ecart = q.ecart?.(e, s.resume) ?? undefined;
}
const patienter = () => new Promise(r => setTimeout(r, 30));      // le temps d'afficher « Lecture du fichier… »
async function lire(fichier) {
  const moi = s, q = cibler(s.cle); if (!fichier || !q || !pret()) return;
  Object.assign(s, { lu: null, choix: undefined, unite: undefined, etude: null, resume: null, refus: "", lit: true }); rafraichir(); await patienter();
  try {
    if (fichier.size > 80e6) moi.refus = "Fichier trop gros, plus de 80 Mo. Demande 12 mois, un seul compteur.";
    else { const o = await Archive.ouvrir(new Uint8Array(await fichier.arrayBuffer())), lu = o.refus ? o : Archive.reunir(o.textes, t => Courbe.lire(t, q.sorte)); if (s !== moi) return; if (lu.refus) moi.refus = lu.refus; else { moi.lu = lu; if (lu.compteurs.length === 1) moi.choix = "0"; calculer(q); } }
  } catch (e) { console.error(e); moi.refus = "Fichier illisible. Reprends l'original envoyé par Enedis."; }
  moi.lit = false; if (s === moi) rafraichir();
}

const viser = (quoi, cle) => $(`[data-f="r-${quoi}-${CSS.escape(cle)}"]`)?.focus();
/* Une date change à chaque chiffre tapé : redessiner ferait perdre le curseur. On n'ouvre ou ne ferme que ce qui en dépend. */
function dater(v) {
  s.date = v; const non = !pret(), f = $("#releve input[type=file]"), u = $('#releve [data-releve="utiliser"]'); f.disabled = non; if (non) f.parentElement.setAttribute("aria-disabled", true); else f.parentElement.removeAttribute("aria-disabled"); if (u) u.disabled = non;
}
const GESTES = {
  ouvrir: b => { s = { cle: b.dataset.cle, accord: false, date: "", refus: "" }; rafraichir(); $('#releve [name="accord"]')?.focus(); },
  fermer: () => { const cle = s?.cle; s = null; rafraichir(); viser("ouvrir", cle); },
  choix: b => { s.choix = b.dataset.v; calculer(cibler(s.cle)); rafraichir(); }, unite: b => { s.unite = b.dataset.v; calculer(cibler(s.cle)); rafraichir(); },
  utiliser: () => { const q = cibler(s.cle), { resume, ecart, date } = s; if (!q || !resume || s.refus || !pret()) return; s = null; const cle = q.cle; q.utiliser({ ...resume, ...(ecart === undefined ? {} : { ecart }), accord_le: date }); rafraichir(); viser("ouvrir", cle); },
  retirer: b => { cibler(b.dataset.cle)?.utiliser(null); viser("ouvrir", b.dataset.cle); },
};
return {
  html, enCours: cle => s?.cle === cle, oublier: () => { s = null; }, geste: b => GESTES[b.dataset.releve](b), bouton: (cle, t) => bouton("ouvrir", t, cle, "pilule"),
  changer(z) { if (z.type === "file") return lire(z.files[0]); if (z.name === "date") return dater(z.value); if (z.name === "accord") s.accord = z.checked; rafraichir(); },
};
};
