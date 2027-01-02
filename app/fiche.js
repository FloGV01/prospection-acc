/* La fiche d'une centrale : verdict, qui recruter, corrections, prix. Les calculs sont dans affinage.js et moteur.js.
   app donne l'état partagé : moteur, par, prix, faits, affinages, corrections, garde, tri, portee, dossiers, sample. */
const Fiche = app => {
const { ENREGISTRE, $, $$, esc, ico, calme, borne, Ressort, animer, segments, remplacer, enPlace } = Outils;
const K_FIN = Calculs.finContrat, { nb, euro, couleur, prochaineAction, placee, production, titre, minus, casse, MOTS } = Calculs, A = Affinage;
let onglet = "centrale", hauteurs = {}, c = null, e = null, fragiles = [], ouvert = null, tout = false, petits = false, chers = false, laissesVus = false, parRue = false, ajout = false, annexe = false, neuf = {}, papier = null, engage = null, coup = null, annulation = null, projetv = null, saison = 2, jour = 0;

const mwh = v => nb(v / 1000, v < 9950 ? 1 : 0);
/* Une valeur donnée par Florent se relit telle qu'il l'a écrite. */
const decimales = v => Math.min(3, (String(v).split(".")[1] || "").length);
const pluriel = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;
/* La centrale vue des voisins : toute la boucle s'il y a plusieurs producteurs. c reste la centrale du projet, celle qu'on corrige. */
const tous = () => e?.centrale || c, seule = () => !e?.producteurs;
const VERDICT = { interessant: "bon", creuser: "moyen", non: "" };
const sur = v => v.mention_nom === "inconnue" ? minus(v.adresse || "Adresse inconnue") : casse(v.nom) + (v.mention_nom === "probable" ? " (nom probable)" : "");

/* ---------- Verdict ---------- */
/* Le premier producteur dont le prix de vente manque, et le champ où l'écrire. */
const sansPrix = () => { const p = e.producteurs?.find(p => !p.plancher); return p ? { nom: p.nom, de: p.id, champ: p.id === c.id ? "p-vente" : "e-vente" } : null; };
/* Dans une boucle, le complément se dit producteur par producteur : celui de la centrale du projet d'abord, sinon le premier concerné. */
const versGarde = () => { const p = seule() || c.plancher.complement && e.prix_donnes.complement === undefined ? null : tous().producteurs.find(p => p.id !== c.id && p.plancher.complement); return p ? { de: p.id, champ: "e-comp-1" } : { champ: "comp-1" }; };
function complement() {
  if (!c.plancher.complement) return ""; const v = e.prix_donnes.complement;
  return `<div class="ligne-choix"><span class="cap" id="t-comp">Complément de rémunération${seule() ? "" : ` ${Calculs.de(esc(e.producteurs[0].nom))},`} sur la part vendue aux voisins</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-comp">${[["", "Pas confirmé"], ["1", "Gardé"], ["0", "Perdu"]].map(([m, t]) => { const o = m === String(v ?? ""); return `<button role="radio" aria-checked="${o}" tabindex="${o ? 0 : -1}" data-complement="${m}" data-f="comp-${m}">${t}</button>`; }).join("")}</div></div>`;
}
/* Avec et sans l'avantage de taxe, pour les centrales qui en profitent. Le réglage vaut pour toutes. */
const court = { interessant: "Intéressant", creuser: "À creuser", non: "Pas intéressant" };
function taxe() {
  if (!Prix.concernee(tous(), app.tarifs)) return ""; const due = Prix.taxeDue(app.prix, app.tarifs), autre = A.calculer(app.moteur, c, app.par, app.faits, app.affinage(c), Prix.avecTaxe(app.prix, app.tarifs, !due), false, app.engages);
  const cas = (t, x) => { const g = x.euros.prod; return `<div><h4>${t}</h4><p><span class="pt ${VERDICT[x.verdict]}"></span> ${court[x.verdict]}</p><p class="cap">${!x.nombre ? "Aucun voisin n'y gagnerait assez" : `${g ? `${seule() ? "Producteur" : "Producteurs"} : <b class="nb ${couleur(g[1])}">${euro(g[1])}</b>, avec ` : ""}${pluriel(x.nombre, "voisin", "voisins")}`}</p></div>`; };
  return `<div id="taxe"><div class="ligne-choix"><span class="cap" id="t-taxe">Taxe sur l'électricité partagée, pour toutes les centrales</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-taxe">${[["evitee", "Évitée"], ["due", "Payée"]].map(([m, t]) => { const o = (m === "due") === due; return `<button role="radio" aria-checked="${o}" tabindex="${o ? 0 : -1}" data-taxe="${m}" data-f="taxe-${m}">${t}</button>`; }).join("")}</div></div>
<div class="deux colle">${cas("Évitée, comme aujourd'hui", due ? autre : e)}${cas("Payée, loi de finances 2027", due ? e : autre)}</div><p class="cap">Loi promulguée le 30/12/2026, article 68.</p></div>`;
}
/* Ce qui ne se recalcule que si un chiffre a changé : l'information qui pèse le plus, les prix de vente limites, le gain au mieux. */
let manque = {}, limites = {};
const clef = () => JSON.stringify([c.id, c.kw, c.kwh_an, c.dedie_kwh, c.vieux, c.fin_loi, c.x, c.y, c.perimetre, !!c.sdis, app.dialogue.version(), tous().production, tous().kwh_an]);
const donnees = () => [app.moteur, c, app.par, app.faits, app.affinage(c), app.prix, app.engages];
function limite() {
  const cle = clef(); if (limites.cle !== cle) { const seuils = A.seuils(...donnees()); limites = { cle, seuils, mieux: e.verdict === "non" && (e.petite || !seuils.possible) ? A.mieux(...donnees()) : null }; }
  return limites;
}
const decision = () => Decision.lire(tous(), e, { ...(seule() && (e.verdict === "non" || !e.euros.prod) ? limite() : {}), phrase: A.phrase(e), oui: e.verdict === "creuser" && e.nombre ? A.suffisent(app.moteur, c, e) : null, debut: String(Bp.debuter(tous(), Bp.jour(app.plan(c)[c.id]?.debut), Bp.demarrage(jourAuj()))) });
function resserrer() {
  const cle = clef(); if (manque.cle !== cle) manque = { cle, l: Incertitude.peser(...donnees(), e) };
  const [x] = manque.l; if (!x) return "";
  return `<div id="manque"><h4>${x.a === "organisateur" ? "À chiffrer d'abord" : x.a === "voisin" ? "À demander d'abord au voisin" : "À demander d'abord au producteur"}</h4>${x.gain ? Schemas.mesures([{ nom: x.titre, val: `${euro(x.gain[0])} à ${euro(x.gain[1])}`, cap: "Gain par an, selon la réponse", de: x.gain[0], a: x.gain[1] }]) : `<p>${esc(x.titre)}</p>`}</div>`;
}
const aLui = p => [p.choix, p.prix, p.bp, p.tailles || {}, p.cercle || {}, p.optimum || {}, p.producteurs || {}].some(o => Object.keys(o).length);
/* L'estimation de départ, avec de quoi y revenir. Un projet peut n'avoir choisi que des tailles de batterie : rien n'est corrigé, ses choix s'effacent quand même. */
function direDepart(e, projet, estimation) {
  const siens = projet && aLui(projet); if (!e.corrige && !siens) return "";
  return `<p class="depart"><span>${e.corrige ? estimation : "Ce projet a ses propres choix."}</span>${projet ? siens ? '<button class="lien" data-fiche="depart" data-f="depart">Effacer les choix du projet</button>' : "" : e.a_effacer ? '<button class="lien" data-fiche="depart" data-f="depart">Revenir au départ</button>' : ""}</p>`;
}
function verdict() {
  const d = e.depart, dehors = e.hors.filter(v => !["prix", "optimum"].includes(v.etat));
  const ailleurs = dehors.filter(v => v.etat === "ailleurs").length, loin = dehors.filter(v => v.etat === "loin").length, sortis = dehors.length - ailleurs - loin;
  const change = Object.keys(c.origines || {}).map(k => CHAMPS[k]).join(", ");
  const faits = [change && `centrale corrigée (${change})`, e.confirmes && pluriel(e.confirmes, "voisin corrigé ou ajouté", "voisins corrigés ou ajoutés"), e.accords && pluriel(e.accords, "voisin d'accord", "voisins d'accord"), sortis && pluriel(sortis, "voisin refuse ou est retiré", "voisins refusent ou sont retirés"), loin && pluriel(loin, "voisin hors du cercle", "voisins hors du cercle"), ailleurs && pluriel(ailleurs, "voisin d'accord avec une autre centrale", "voisins d'accord avec une autre centrale"), Object.keys(e.prix_donnes).some(k => !A.SEUILS.includes(k)) && "prix changés", e.cercle && "cercle déplacé", e.optimum && "optimum pris", Object.keys(A.lireAffinage(app.affinage(c)).convenus).length && "prix convenus"].filter(Boolean).join(", ");
  const x = decision(), champ = versGarde().champ, posee = x.demande || x.cas === "vieux", question = posee || e.verdict === "non" ? "" : resserrer(), connu = Calculs.connu(c);
  return `${Decision.html(x, x.cas === "vente" ? "p-vente" : x.cas === "crete" ? "g-kwc" : champ)}
${x.lignes.length && !["crete", "vieux"].includes(x.cas) ? `<p class="cap">${["contrat", "vente"].includes(x.cas) ? "Estimé" : "Euros par an, estimés"}, hors TVA.${c.perimetre ? ` À ${c.perimetre} km, il faut ${c.sdis ? "qu'un service de secours participe" : "une dérogation du ministère"}. Gain sans doute surestimé : les frais de gestion ne montent pas avec le nombre de voisins.` : ""}</p>` : ""}
${question}
${direDepart(e, app.leProjet(c), e.corrige && `Estimation de départ : <b class="nb">${nb(d.total_kwh / 1000)} MWh${d.euros.prod ? ", " + euro(d.euros.prod[1]) : ""}</b>. ${faits[0].toUpperCase() + faits.slice(1)}.`)}
${e.verdict === "non" || connu && (posee || question && e.verdict !== "interessant") ? "" : `<p class="action"><b>À faire</b>${esc(prochaineAction(c, e))}</p>`}`;
}

/* ---------- Qui recruter ---------- */
/* Ce à quoi le producteur renonce, et ce que le voisin paie : l'estimé reste « environ », la taxe évitée n'est pas sur la facture. */
const renonce = () => e.cas[0].quoi === "garde", tarif = () => `${renonce() || e.prix_donnes.vente === undefined ? "environ " : ""}${nb(e.plancher[1])}`;
const facture = v => `${v.paye ? "" : "environ "}${nb(v.haut[1] - v.accise)}${v.accise ? `, plus ${nb(v.accise, v.accise < 10 ? 1 : 0)} de taxe évitée` : ""}`;
const noms = l => l.map(v => `<b>${esc(sur(v))}</b>`).join(", ").replace(/, ([^,]*)$/, " et $1");
const REPONSES = PrixVue.REPONSE, rep = v => REPONSES[v.etat] || REPONSES.recruter;
const nomVoisin = v => `<strong><span class="pt ${v.etat === "retire" ? "" : rep(v)[0]}"></span><span>${esc(sur(v))}</span></strong>`;
const distance = v => { const d = Calculs.distance(v, tous()); return d && ", " + d; };
const autres = v => esc(v.ailleurs.map(app.nomDe).join(", "));
function ligne(r, i, numero) {
  numeros.set(r.cle, i + 1);
  const o = ouvert === r.cle;
  return `<li><button class="voisin${o ? " vu" : ""}" data-voisin="${r.cle}" data-f="v-${r.cle}" aria-expanded="${o}"><span class="nb cap">${i + 1}</span><span>${nomVoisin(r)}${numero && r.mention_nom !== "inconnue" ? `<span class="cap">Au ${esc(numero)}</span>` : ""}<span class="cap">${mwh(r.recu_kwh)} MWh partagés, ${rep(r)[1]}</span>${Suivi.lire(app.suivis["v_" + r.cle]) ? `<span class="cap">${esc(Suivi.court(Suivi.lire(app.suivis["v_" + r.cle]), jourAuj()))}</span>` : ""}${Calculs.peutEtre(r) ? `<span class="cap">Peut-être ${esc(Calculs.peutEtre(r))}</span>` : ""}${r.tendance?.alerte ? `<span class="cap neg">En baisse : ${nb(-r.tendance.ecart * 100)} % de moins qu'avant</span>` : ""}${r.ailleurs.length ? `<span class="cap neg">Aussi d'accord avec ${autres(r)} : une seule est possible</span>` : ""}</span>${r.prix === null ? '<span class="cap a-fixer">Prix à fixer</span>' : prixDe(r).map((p, k) => `<b class="nb" data-prix-ligne="${k}">${PrixVue.dit(p)}</b>`).join("")}</button>${o ? editeur(r) : ""}</li>`;
}
/* Le prix convenu avec un voisin, s'il y en a un ; sinon celui que l'app propose. */
const convenuDe = v => A.lireAffinage(app.affinage(c)).convenus[v.cle], prixDe = v => PrixVue.actuels(v, convenuDe(v), app.prix.gain_voisin);
/* Sa journée face à la centrale. face : la saison et le jour montrés, gardés d'un voisin à l'autre. */
const face = { saison: 2, jour: 0, d: null };
const choixFace = (quoi, nom, l) => `<div class="seg fixe" role="radiogroup" aria-label="${nom}">${l.map(([v, t]) => `<button type="button" role="radio" aria-checked="${face[quoi] === v}" tabindex="${face[quoi] === v ? 0 : -1}" data-fiche="face" data-quoi="${quoi}" data-v="${v}" data-f="face-${quoi}-${v}">${t}</button>`).join("")}</div>`;
function saFace(v) { face.d = app.moteur.journee(tous(), [v]); return `<div class="choix">${choixFace("saison", "Saison", [[2, "Été"], [0, "Hiver"]])}${choixFace("jour", "Jour", [[0, "Semaine"], [1, "Week-end"]])}</div>${Profil.journee(face.d, face.saison, face.jour)}`; }
function sesCourbes(v) {
  const m = app.moteur.mois(tous(), e.rangs, v); if (!e.rangs.includes(v)) m.solaire = null;
  return `<div id="face">${saFace(v)}</div><p class="cap">${Profil.origine(v)}</p>${Profil.weekend(face.d.s)}<h4>Mois par mois</h4>${Profil.mois(m)}`;
}
/* Ce qu'on sait de lui, une ligne par sujet : vert si c'est connu, orange si c'est à demander. Le détail vient au toucher. */
function sujet(k, quoi, connu, nom, valeur, html, { ouvre = "", force = false } = {}) {
  const id = quoi + "-" + k, o = force || !ouvre && deplies.has(id);
  return `<li><button class="info" type="button" ${ouvre || `data-fiche="deplier" data-v="${id}" data-f="d-${id}"`} aria-expanded="${o}"><i class="pt ${connu ? "bon" : "moyen"}"></i><span>${nom}</span><span class="val">${valeur}</span></button>${o ? `<div class="dans">${html}</div>` : ""}</li>`;
}
/* Le nom d'un voisin cherché sur le web : seule son adresse part, et c'est Florent qui confirme. */
const trouves = new Map();
function chercherNom(v) {
  if (!app.sample || !app.limites?.webSearch || v.ajoute || v.mention_nom !== "inconnue" || !Assistant.cherchable(v)) return "";
  const r = trouves.get(v.cle), b = (quoi, t) => `<p><button class="pilule" data-fiche="${quoi}" data-cle="${v.cle}" data-f="web-${v.cle}">${t}</button></p>`;
  return !r ? b("web", "Chercher son nom sur le web") : r.arret ? `<p class="cap" role="status">Claude cherche cette adresse sur le web…</p>${b("webStop", "Arrêter")}` : r.erreur ? `<p class="cap" role="status">${r.erreur}</p>${r.ferme ? "" : b("web", "Réessayer")}`
    : r.noms.length ? `<p class="cap">Trouvé sur le web, à confirmer :</p>${r.noms.map(n => `<p class="noms"><button class="pilule" data-nom="${esc(n.nom)}" data-cle="${v.cle}">${esc(n.nom)}</button><span class="cap">${esc(n.preuve)} <a class="lien" target="_blank" rel="noopener noreferrer" href="${esc(n.url)}">${esc(n.site)}</a></span></p>`).join("")}` : `<p class="cap" role="status">Rien de sûr sur le web pour cette adresse.</p>`;
}
/* La facture lue par Claude : l'accord d'abord, puis Florent vérifie chaque prix. papier.f : { accord, date, ouvre, refus }. lectures : une réponse par saisie. */
const lectures = new Map(), unite = p => Facture.UNITES[p.unite][0];
function lectureDe(k) {
  if (!app.sample) return ""; const f = papier.f, l = lectures.get(papier), lien = (quoi, t, classe = "lien") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-cle="${k}" data-f="${quoi}-${k}">${t}</button>`;
  if (!f) return `<p class="liens">${lien("lecture", "Faire lire la facture par Claude")}</p>`;
  const ok = accordPret(f), occupe = f.ouvre || l?.arret, lu = l?.saisie, refus = f.refus || l?.refus || l?.erreur || l?.echec;
  const COMPTE = { juste: p => `${esc(p.kwh)} kWh à ce prix font bien ${esc(p.montant)} €`, faux: p => `Le compte n'est pas bon avec ${esc(p.kwh)} kWh et ${esc(p.montant)} € : vérifie ce prix et l'unité`, null: () => "Pas de montant pour vérifier : compare avec la facture" };
  return `<div id="lecture"><label class="ligne-choix"><span>Son accord écrit prévoit la lecture par Claude</span><input type="checkbox" role="switch" data-f="l-accord"${f.accord ? " checked" : ""}></label>
<div class="champs"><label>Date de l'accord<span class="saisie"><input type="date" name="accord_le" data-f="l-accord_le" min="2020-01-01" max="${jourAuj()}" value="${esc(f.date)}"></span></label></div>
${occupe ? `<p class="cap" role="status">${f.ouvre ? "Ouverture du fichier…" : "Claude lit la facture…"}</p>${l?.arret ? `<p class="gestes">${lien("lectureStop", "Arrêter", "pilule")}</p>` : ""}` : `<p class="gestes"><label class="pilule fichier"${ok ? "" : ' aria-disabled="true"'}><input class="sr" type="file" accept="application/pdf,image/jpeg,image/png,image/webp,image/heic" data-f="l-fichier"${ok ? "" : " disabled"}>${lu ? "Choisir une autre facture" : "Choisir la facture, PDF ou photo"}</label></p>`}
${refus && !occupe ? `<p class="refus" role="alert">${esc(refus)}</p>` : ""}
${lu && !occupe ? `<p role="status"><b>Lu par Claude, à vérifier avec la facture</b></p><ul>${l.lignes.map(p => `<li><i class="pt ${p.compte === "juste" ? "bon" : p.compte === "faux" ? "moyen" : "creux"}"></i> ${esc(Facture.TRANCHES[p.tranche])} : <b class="nb">${esc(p.prix)} ${unite(p)}</b><span class="cap">${COMPTE[p.compte](p)}.</span></li>`).join("")}</ul>
${l.manque.length ? `<p class="cap">Absent de cette facture : ${l.manque.map(m => Facture.TRANCHES[m].toLowerCase()).join(" ; ")}. Il faut une facture de l'autre saison, ou son contrat.</p>` : ""}${l.retires ? `<p class="cap">${l.retires === 1 ? "Un prix retiré" : l.retires + " prix retirés"} : introuvable dans le fichier.</p>` : ""}${f.reste ? `<p class="cap">${pluriel(f.reste, "page n'a pas été lue", "pages n'ont pas été lues")}.</p>` : ""}` : ""}
<p class="cap">${lu ? "Rien n'est gardé tant que tu ne valides pas." : "D'un PDF, seul le texte part chez Claude, sans les numéros ni les adresses que l'app reconnaît ; le nom peut partir. Une photo part entière. Le fichier n'est pas gardé."}</p></div>`;
}
async function lireFacture(fichier) {
  const moi = papier, f = moi?.f; if (!fichier || !f || !accordPret(f) || f.ouvre || lectures.get(moi)?.arret) return;
  Object.assign(f, { refus: "", ouvre: true }); rafraichir(); let o;
  try { o = await Lecture.ouvrir(fichier, Math.min(8, app.limites?.images?.maxCount || 0)); } catch (x) { console.error(x); o = { refus: "Fichier illisible. Essaie avec un PDF ou une photo." }; }
  f.ouvre = false; if (papier !== moi) return; if (o.refus) { f.refus = o.refus; return rafraichir(); } f.reste = o.reste;
  /* Sans cache : une facture ne reste pas dans le navigateur. */
  await app.dialogue.demander(lectures, moi, signal => app.sample.json(Lecture.consigne(o.texte || ""), { signal, cache: false, ...(o.images ? { images: o.images } : {}) }), r => Lecture.nettoyer(r, o.texte || "", jourAuj()), () => {
    if (papier !== moi) return; const l = lectures.get(moi);
    if (l?.saisie && !l.pose) { l.pose = true; Object.assign(moi, l.saisie, { sur: undefined, lu: { fin: l.fin } }); } rafraichir();
  });
}
const quitterPapier = () => { lectures.get(papier)?.arret?.abort(); lectures.delete(papier); papier = null; };
/* Sa vraie facture. papier : la saisie en cours, gardée si la fiche se redessine. */
const choixDe = (quoi, titre, options, choisi) => `<div class="ligne-choix"><span class="cap" id="t-${quoi}">${titre}</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-${quoi}">${options.map(([m, t]) => `<button type="button" role="radio" aria-checked="${m === choisi}" tabindex="${m === choisi ? 0 : -1}" data-fiche="${quoi}" data-v="${m}" data-f="${quoi}-${m}">${t}</button>`).join("")}</div></div>`;
/* Un détail replié : le titre dit l'essentiel, le reste vient au toucher. */
const deplies = new Set(), replie = (k, quoi, t, html) => { const id = quoi + "-" + k, o = deplies.has(id); return `<button class="deplier" type="button" data-fiche="deplier" data-v="${id}" data-f="d-${id}" aria-expanded="${o}">${t}</button>${o ? html : ""}`; };
function saFacture(v) {
  const k = v.cle, f = v.facture, bouton = (quoi, t, classe = "lien") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-cle="${k}" data-f="${quoi}-${k}">${t}</button>`;
  if (papier?.cle !== k) return !f ? v.paye || !v.contrat ? "" : replie(k, "probable", "D'où vient ce prix", Schemas.contrat(v.contrat, v.accise, v.signe, !!v.courbe))
    : `<div class="papier"><h4>${esc(Facture.enMots(f).replace("sa", "Sa"))}</h4>${Schemas.tranches(v.parts, f.prix)}<p>Aux heures de soleil, il paie <b class="nb">${nb(v.paye)} €/MWh</b>.</p>${f.prix.unique ? "" : `<p class="cap">En % : la part de ce solaire dans chaque tranche, d'après sa ${v.courbe ? "vraie courbe" : "courbe type"}. Creuses : ${Facture.ecrireHeures(f.creuses)}.</p>`}<p class="liens">${bouton("facture", "Modifier")}${bouton("sansFacture", "Retirer la facture")}</p></div>`;
  const u = Facture.UNITES[papier.unite][0], champ = (nom, t, val, plus) => `<label>${t}<span class="saisie"><input name="${nom}" data-f="f-${nom}" autocomplete="off" value="${esc(val || "")}" ${plus}</span></label>`;
  return `<form class="papier" id="papier"><h4>Sa facture</h4>${lectureDe(k)}${choixDe("sorte", "Prix différents sur la facture", [["1", "Un"], ["2", "Deux"], ["4", "Quatre"]], papier.sorte)}${choixDe("unite", "Unité écrite sur la facture", Object.entries(Facture.UNITES).map(([m, [t]]) => [m, t]), papier.unite)}
<div class="champs">${Facture.tranches(papier.sorte).map(n => champ(n, Facture.TRANCHES[n], papier.prix[n], `inputmode="decimal" placeholder="${Facture.ecrirePrix(115, papier.unite)}"><i>${u}</i>`)).join("")}
${papier.sorte === "1" ? "" : champ("heures", "Heures creuses", papier.heures, 'maxlength="80">')}${champ("date", "Date de la facture", papier.date, 'type="date" min="2020-01-01" max="2035-12-31">')}</div>
<p class="err" role="alert"></p><p class="cap">La fourniture seule, hors taxes : ni acheminement, ni abonnement, ni heures de pointe.${papier.sorte === "4" ? " Hiver : de novembre à mars." : ""}</p>
<p class="liens"><button class="pilule pleine" type="submit">Utiliser ces prix</button>${bouton("sansPapier", "Annuler")}</p></form>`;
}
/* Son contrat de fourniture : ce que Florent en sait, champ par champ. engage : la saisie en cours. */
const jourAuj = () => new Date().toLocaleDateString("sv-SE");
/* Le fichier C68 d'Enedis, lu sur l'appareil : l'accord d'abord, comme pour une courbe. engage.f : { accord, date, lit, refus, points, choix }. */
const accordPret = f => f.accord && /^20\d\d-\d\d-\d\d$/.test(f.date) && f.date <= jourAuj();
function fichierContrat(k) {
  const f = engage.f, lien = (quoi, t) => `<button class="lien" type="button" data-fiche="${quoi}" data-cle="${k}" data-f="${quoi}-${k}">${t}</button>`;
  if (!f) return `<p class="liens">${lien("fichierContrat", "Lire le fichier d'Enedis (C68)")}</p>`;
  const p = f.points?.[f.choix], ok = accordPret(f);
  return `<div id="c68"><label class="ligne-choix"><span>J'ai son accord écrit</span><input type="checkbox" role="switch" data-f="k-accord"${f.accord ? " checked" : ""}></label>
<div class="champs"><label>Date de l'accord<span class="saisie"><input type="date" name="accord_le" data-f="k-accord_le" min="2020-01-01" max="${jourAuj()}" value="${esc(f.date)}"></span></label></div>
<p class="gestes"><label class="pilule fichier"${ok ? "" : ' aria-disabled="true"'}><input class="sr" type="file" accept=".zip,.csv,.json,application/zip,text/csv,application/json" data-f="k-fichier"${ok ? "" : " disabled"}>${f.points ? "Choisir un autre fichier" : "Choisir le fichier"}</label></p>
${f.lit ? '<p class="cap" role="status">Lecture du fichier…</p>' : ""}${f.refus ? `<p class="refus" role="alert">${esc(f.refus)}</p>` : ""}
${f.points?.length > 1 ? choixDe("pointContrat", "Compteur, 4 derniers chiffres", f.points.map((x, i) => [String(i), esc(x.fin_prm || `n° ${i + 1}`)]), String(f.choix ?? "")) : ""}
${p ? `<p role="status">Lu : ${esc(Schemas.engagement(p))}</p>` : ""}
<p class="cap">${f.points ? "Le fichier ne dit ni son prix, ni son fournisseur, ni ses dates." : "Sur le portail SGE Tiers : informations techniques et contractuelles. Dépose le .zip tel quel, il reste sur cet appareil."}</p></div>`;
}
function choisirPoint(i) { engage.f.choix = i; engage.raccord = engage.f.points[i].raccord; }
async function lireContrat(fichier) {
  const moi = engage, f = moi?.f; if (!fichier || !f || !accordPret(f)) return;
  Object.assign(f, { points: null, choix: undefined, refus: "", lit: true }); rafraichir();
  try {
    const o = fichier.size > 80e6 ? { refus: "Fichier trop gros. Demande un seul compteur." } : await Archive.ouvrir(new Uint8Array(await fichier.arrayBuffer())), lu = o.refus ? o : C68.reunir(o.textes);
    if (engage !== moi) return; if (lu.refus) f.refus = lu.refus; else { f.points = lu.points; if (lu.points.length === 1) choisirPoint(0); }
  } catch (x) { console.error(x); f.refus = "Fichier illisible. Reprends l'original envoyé par Enedis."; }
  f.lit = false; if (engage === moi) rafraichir();
}
/* Ce que le fichier a dit ne vaut que si Florent garde le même raccordement. */
function luContrat() {
  const { f, raccord, deja } = engage, p = f?.points?.[f.choix]; if (!raccord) return {};
  return p?.raccord === raccord ? { ...p, accord_le: f.date } : deja?.raccord === raccord ? { raccord, souscrite: deja.souscrite, collective: deja.collective, accord_le: deja.accord_le } : { raccord };
}
function sonContrat(v) {
  const k = v.cle, bouton = (quoi, t) => `<button class="lien" type="button" data-fiche="${quoi}" data-cle="${k}" data-f="${quoi}-${k}">${t}</button>`;
  if (engage?.cle !== k) return !v.signe ? "" : `<div class="papier"><h4>Son contrat</h4><p>${esc(Schemas.engagement(v.signe))}</p><p class="liens">${bouton("contrat", "Modifier")}${bouton("sansContrat", "Retirer ce contrat")}</p></div>`;
  const champ = (nom, t) => `<label>${t}<span class="saisie"><input type="date" name="${nom}" data-f="k-${nom}" min="2015-01-01" max="2045-12-31" value="${esc(engage[nom])}"></span></label>`;
  return `<form class="papier" id="contrat"><h4>Son contrat</h4>${engage.lu ? '<p class="cap">Fin lue sur sa facture par Claude : vérifie, puis enregistre.</p>' : ""}${v.naf2 === "98" ? "" : `${choixDe("raccord", "Puissance souscrite, en kVA", [["petit", "≤ 36"], ["moyen", "36 à 250"], ["haut", "Haute tension"], ["", "Inconnue"]], engage.raccord)}${fichierContrat(k)}`}<div class="champs">${champ("signature", "Signé le")}${champ("fin", "Se termine le")}</div>
${choixDe("prixContrat", "Prix", [["fixe", "Fixe"], ["indexe", "Indexé"], ["", "Je ne sais pas"]], engage.sorte)}${choixDe("minimum", "Volume minimum à acheter", [["oui", "Oui"], ["non", "Non"], ["", "Je ne sais pas"]], engage.minimum)}
<p class="err" role="alert"></p><p class="liens"><button class="pilule pleine" type="submit">Enregistrer</button>${bouton("fermerContrat", "Annuler")}</p></form>`;
}
/* Les appels passés, à un voisin (« v_… ») ou au producteur (« c_… »). coup : la saisie en cours. */
function appels(id, avant = "", apres = "") {
  const s = Suivi.lire(app.suivis[id]), bouton = (quoi, t, classe = "lien") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-cle="${id}" data-f="${quoi}-${id}">${t}</button>`;
  if (coup?.id !== id) return s ? `<div class="papier"><h4>Appels</h4><p>${esc(Suivi.court(s, jourAuj()))}</p>${s.contact || s.tel ? `<p>${[esc(s.contact || ""), s.tel && `<a class="lien nb" href="tel:${s.tel.replace(/[ .]/g, "")}">${esc(s.tel)}</a>`].filter(Boolean).join(", ")}</p>` : ""}${s.appels.some(a => a.note) ? `<ul class="notes">${s.appels.filter(a => a.note).slice(-3).reverse().map(a => `<li><span class="cap">${Suivi.jma(a.le)}</span> ${esc(a.note)}</li>`).join("")}</ul>` : ""}<p class="liens">${avant}${bouton("coup", "Noter un appel", "pilule")}${apres}${bouton("sansSuivi", "Effacer ce suivi")}</p></div>` : `<p class="gestes">${avant}${bouton("coup", parRue && id.startsWith("v_") ? "Noter la visite" : "Noter un appel", "pilule")}${apres}</p>`;
  const champ = (nom, t, plus, large = "") => `<label${large}>${t}<span class="saisie"><input name="${nom}" data-f="s-${nom}" autocomplete="off" value="${esc(coup[nom])}" ${plus}></span></label>`;
  return `<form class="papier" id="coup"><h4>Appel du ${Suivi.jma(jourAuj())}</h4>${choixDe("issue", "Résultat", Object.entries({ ...Suivi.ISSUES, non: "Refuse" }), coup.issue)}
<div class="champs">${champ("contact", "Avec qui", 'maxlength="120"')}${champ("tel", "Téléphone", 'type="tel" maxlength="20"')}${champ("note", "Note", 'maxlength="300"', ' class="large"')}${coup.issue === "non" ? "" : champ("relance", "Rappeler le", 'type="date"')}</div>
${coup.issue === "non" ? "" : `<p class="gestes">${Suivi.dates(jourAuj()).map(([t, d]) => `<button type="button" class="pilule" data-fiche="relance" data-v="${d}" data-f="r-${d}" aria-pressed="${coup.relance === d}">${t}</button>`).join("")}</p>`}
<p class="err" role="alert"></p><p class="cap">Gardé dans ta base privée. Reste factuel : la personne peut demander à lire ce que tu notes.</p><p class="liens"><button class="pilule pleine" type="submit">Enregistrer</button>${bouton("sansCoup", "Annuler")}</p></form>`;
}
const producteur = () => `<h3>Le producteur</h3>${appels("c_" + c.id)}`;
function garderCoup(form) {
  const id = coup.id, v = id.startsWith("v_") && voisin(id.slice(2)), r = form.elements.relance?.validity.badInput ? { champ: "relance", erreur: "Complète la date, par exemple 04/01/2027." } : Suivi.noter(app.suivis[id], coup, jourAuj(), { qui: v ? sur(v) : titre(c), centrale: c.id });
  for (const i of $$("input", form)) i.setAttribute("aria-invalid", false);
  if (r.erreur) { form.querySelector(".err").textContent = r.erreur; const z = form.elements[r.champ]; z?.setAttribute("aria-invalid", true); return (z || $('#coup [role="radio"]')).focus(); }
  coup = null; ecrire({ [A.ligne.suivi(id)]: { valeur: r.suivi } }); rafraichir();
}
/* L'appel préparé par Claude : il disparaît dès qu'un fait change, pour ne jamais citer un vieux chiffre. */
const prepas = new Map(), faitsAppel = v => Preparation.faits(tous(), v, app.suivis["v_" + v.cle]);
const preparable = v => app.sample && e.rangs.includes(v), boutonPrepa = v => preparable(v) && !prepas.has(faitsAppel(v)) ? `<button class="pilule" type="button" data-fiche="prepa" data-cle="${v.cle}" data-f="prepa-${v.cle}">Préparer l'appel</button>` : "";
function prepa(v) {
  if (!preparable(v)) return ""; const a = prepas.get(faitsAppel(v)), b = (quoi, t, classe = "pilule") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-cle="${v.cle}" data-f="${quoi}-${v.cle}">${t}</button>`;
  if (!a) return "";
  if (a.arret) return `<div class="papier" id="prepa"><p class="cap" role="status">Claude prépare l'appel…</p><p class="gestes">${b("prepaStop", "Arrêter")}</p></div>`;
  if (a.erreur) return `<div class="papier" id="prepa"><p role="status">${a.erreur}</p>${a.ferme ? "" : `<p class="gestes">${b("prepa", "Réessayer")}</p>`}</div>`;
  const { points } = Schemas;
  return `<div class="papier" id="prepa"><h4>Pour cet appel</h4>${a.accroche ? `<p class="resume">« ${esc(a.accroche)} »</p>` : ""}${points("À dire", a.arguments, "plus")}${a.objections.length ? `<div class="points"><h4>S'il répond</h4><dl>${a.objections.map(o => `<dt>« ${esc(o.dit)} »</dt><dd>${esc(o.reponds)}</dd>`).join("")}</dl></div>` : ""}${points("À lui demander", a.questions, "coches")}
<p class="cap">Rédigé par Claude, à relire. Il n'a lu ni son nom, ni son adresse, ni tes notes.${a.retires ? ` ${a.retires === 1 ? "Une phrase retirée" : a.retires + " phrases retirées"} : promesse, ou chiffre absent de la fiche.` : ""}</p>${a.echec ? `<p role="status">${a.echec}</p>` : ""}<p class="liens">${b("prepa", "Refaire", "lien")}${b("prepaFin", "Fermer", "lien")}</p></div>`;
}
const choixActivite = (v, f) => `<select ${f}>${v ? "" : '<option value="">Choisis</option>'}${v && !A.ACTIVITES[v] ? `<option value="${esc(v)}" selected>Activité inconnue</option>` : ""}${Object.entries(A.ACTIVITES).map(([k, t]) => `<option value="${k}"${k === v ? " selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
/* Un voisin ajouté à la main : sans lieu, l'outil ne peut pas vérifier sa distance. */
const sonLieu = v => `<p class="cap" id="lieu-voisin">${v.x === undefined ? "Distance pas vérifiée." : v.etat === "loin" ? esc(A.dehors(v, c.perimetre, !!e.cercle)) : `${v.pose ? "Placé par toi, à" : "Lieu des données, à environ"} ${nb(v.distance_m / 1000, 1)} km.`} ${placee(c) ? `<button class="${v.x === undefined ? "pilule" : "lien"}" type="button" data-fiche="situer" data-cle="${v.cle}" data-f="situer-${v.cle}">${v.x === undefined ? "Placer sur la carte" : "Déplacer"}</button>` : ""}</p>`;
function editeur(v) {
  if (v.etat === "ailleurs") return `<div class="edit"><p class="cap">D'accord avec ${autres(v)}. Un site ne peut être que dans une opération à la fois.</p><p class="liens">${v.ailleurs.map(id => `<button class="lien" data-id="${esc(id)}">Ouvrir ${esc(app.nomDe(id))}</button>`).join("")}</p></div>`;
  const k = v.cle, etat = v.etat === "loin" ? v.reponse : ["prix", "optimum"].includes(v.etat) ? "recruter" : v.etat, dedans = v.couverture !== undefined, pdf = app.fichiers && e.rangs.includes(v) && Fiches.proposable(v);
  const T = (t, x, note) => `<div><dt>${t}</dt><dd class="nb">${x}</dd><dd class="cap">${note}</dd></div>`, eco = v.economie, etats = [["recruter", "À recruter"], ["accord", "D'accord"], ["refus", "Refuse"]], sans = !etats.some(([m]) => m === etat);
  return `<div class="edit"><div class="seg fixe etat" role="radiogroup" aria-label="Sa réponse">${etats.map(([m, t], i) => `<button role="radio" aria-checked="${etat === m}" tabindex="${etat === m || sans && !i ? 0 : -1}" data-etat="${m}" data-cle="${k}" data-f="${m}-${k}">${t}</button>`).join("")}</div>
${v.ajoute ? sonLieu(v) : ""}${["refus", "retire"].includes(v.etat) || !v.paye_saisons ? "" : saNegociation(v)}
<dl class="trio">${T("Consomme", `${mwh(v.kwh_an)} MWh`, `par an, ${v.source}${distance(v)}`)}${dedans ? T("Solaire", `${nb(v.couverture * 100)} %`, "de ses besoins") : ""}</dl>
${sesCourbes(v)}
${prepa(v)}${appels("v_" + k, boutonPrepa(v), pdf ? `<button class="pilule" type="button" data-fiche="pourLui" data-cle="${k}" data-f="pdf-${k}">${ico("fleche-bas", "width:15px")}Fiche PDF</button>` : "")}${pdf ? '<p class="cap" id="pour-lui" role="status"></p>' : eco?.[1] >= 50 && Prix.sansTaxe(v) < 50 ? '<p class="cap">Pas de fiche PDF : son économie ne tient que par une taxe évitée.</p>' : ""}
<ul class="sujets">${saConso(v)}${sonPrix(v)}${leContrat(v)}${laCourbe(v)}${sonNom(v)}</ul>
<p class="liens">${v.etat === "retire" ? "" : `<button class="lien" data-etat="retire" data-cle="${k}" data-f="retire-${k}">Retirer du calcul</button>`}${v.ajoute ? `<button class="lien" data-fiche="supprimer" data-cle="${k}">Supprimer ce voisin</button>` : v.corrige ? `<button class="lien" data-fiche="oublier" data-cle="${k}">Revenir à l'estimation</button>` : ""}</p></div>`;
}
/* Ses deux prix, et ce que chacun y gagne. Rien n'est écrit tant que le curseur n'est pas lâché. */
const leBilan = (v, [h, x]) => { const a = A.apport(app.moteur, e, v, Prix.moyenne(v, { hiver: h, ete: x })); return a ? PrixVue.bilan(a.prod, a.conso) : `<p class="cap">Pas compté pour l'instant. Change son prix : le calcul se refait quand tu lâches.</p>`; };
function saNegociation(v) {
  const deux = prixDe(v); return `<div class="negocie">${PrixVue.curseurs(v, deux)}<div class="bil" role="status">${leBilan(v, deux)}</div>${convenuDe(v) ? `<p class="liens"><button class="lien" data-fiche="prixPropose" data-cle="${v.cle}" data-f="propose-${v.cle}">Revenir au prix proposé</button></p>` : v.etat === "accord" ? `<p class="cap">Prix pas encore fixé : il suit le calcul. <button class="lien" data-fiche="prixFixer" data-cle="${v.cle}" data-f="fixer-${v.cle}">Fixer ce prix</button></p>` : ""}</div>`;
}
const lesDeux = () => $$(".negocie input[type=range]").map(x => +x.value);
function tirerPrix(z) {
  const v = voisin(z.dataset.cle), i = +z.dataset.saison; if (!v) return; z.value = PrixVue.borner(v, i, +z.value); const deux = lesDeux();
  z.setAttribute("aria-valuetext", PrixVue.dit(deux[i])); $(`[data-lu-prix="${i}"]`).textContent = PrixVue.dit(deux[i]); $(`[data-barres="${i}"]`).innerHTML = PrixVue.barres(v, i, deux[i]); $(".negocie .bil").innerHTML = leBilan(v, deux);
  const b = $(`.voisin.vu [data-prix-ligne="${i}"]`); if (b) b.textContent = PrixVue.dit(deux[i]); $("#recruter").dernier = null;      // l'écran a bougé sans passer par remplacer()
}
const garderPrix = z => { const v = voisin(z.dataset.cle); if (!v) return; const [hiver, ete] = lesDeux().map((x, i) => PrixVue.borner(v, i, x)); ecrire({ [A.ligne.convenu(c.id, v.cle)]: { valeur: { hiver, ete } } }); };
const champV = (k, n) => `data-champ-v="${n}" data-cle="${k}" data-f="${n}-${k}"`, ERR = '<p class="err" role="alert"></p>', aDemander = '<span class="cap">à demander</span>';
function saConso(v) {
  const k = v.cle, t = v.tendance, pct = t ? Math.round(t.ecart * 100) : 0, tien = v.source === "confirmé par toi", connu = !!(v.courbe || tien || v.ajoute || v.confiance === "A");
  const origine = v.courbe ? `Au départ : ${mwh(avantCourbe(v))} MWh.` : tien ? `Au départ : ${mwh(v.depart.kwh_an)} MWh.` : v.confiance === "A" ? "Compteurs de l'adresse : il peut y avoir plusieurs entreprises." : "";
  return sujet(k, "conso", connu, "Consommation", `${mwh(v.kwh_an)} MWh${pct ? `<span class="cap${t.alerte ? " neg" : ""}">${pct > 0 ? "+" : "−"}${nb(Math.abs(pct))} % en ${t.annees[t.annees.length - 1][0]}</span>` : connu ? "" : '<span class="cap">estimé, à demander</span>'}`,
    `<div class="champs">${v.courbe ? "" : `<label>Par an<span class="saisie"><input inputmode="decimal" autocomplete="off" value="${v.ajoute || tien ? nb(v.kwh_an / 1000, decimales(v.kwh_an / 1000)) : mwh(v.kwh_an)}" ${champV(k, "conso")}><i>MWh</i></span></label>`}<label>Activité<span class="saisie">${choixActivite(v.naf2, champV(k, "naf2"))}</span></label></div>${ERR}${origine ? `<p class="cap">${origine}</p>` : ""}${!v.ajoute && !v.corrige && ["C", "D"].includes(v.confiance) ? `<p class="liens"><button class="lien" data-fiche="confirmer" data-cle="${k}">Cette consommation est juste</button></p>` : ""}${t ? Schemas.annees(t) : ""}`);
}
function sonPrix(v) {
  const k = v.cle, saisie = papier?.cle === k, simple = !v.facture && !saisie, paye = v.paye || v.contrat?.paye[1];
  return sujet(k, "prix", !!(v.facture || v.paye), "Prix payé", !paye ? aDemander : `${v.paye ? "" : "environ "}${nb(paye)} €/MWh${v.paye ? "" : '<span class="cap">estimé, à demander</span>'}`,
    `${simple ? `<div class="champs"><label class="large">Fourniture seule, hors taxes<span class="saisie"><input inputmode="decimal" autocomplete="off" value="${v.paye ? nb(v.paye, decimales(v.paye)) : ""}" placeholder="${v.paye || !v.contrat ? "115 pour 0,115 €/kWh" : `environ ${nb(v.contrat.paye[1])}`}" ${champV(k, "paye")}><i>€/MWh</i></span></label></div>${ERR}<p class="gestes"><button class="pilule" type="button" data-fiche="facture" data-cle="${k}" data-f="facture-${k}">J'ai sa facture</button></p>` : ""}${saFacture(v)}${v.gestion && v.economie ? `<p class="cap">${v.gestion}\u00a0€ de gestion déjà retirés de son économie.</p>` : ""}`, { force: saisie });
}
function leContrat(v) {
  const k = v.cle, s = v.signe, saisie = engage?.cle === k;
  return sujet(k, "contrat", !!s?.fin, "Contrat", !s ? aDemander : s.fin ? `${Contrat.fini(s, jourAuj()) ? "fini le" : "jusqu'au"} ${datee(s.fin)}` : '<span class="cap">fin à demander</span>', sonContrat(v), { force: saisie, ouvre: s || saisie ? "" : `data-fiche="contrat" data-cle="${k}" data-f="contrat-${k}"` });
}
function laCourbe(v) {
  const k = v.cle, saisie = releve.enCours(k);
  return sujet(k, "courbe", !!v.courbe, "Vraie courbe", v.courbe ? "reçue" : aDemander, releve.html(cible(k)), { force: saisie, ouvre: v.courbe || saisie ? "" : `data-releve="ouvrir" data-cle="${k}" data-f="r-ouvrir-${k}"` });
}
function sonNom(v) {
  const k = v.cle, noms = Calculs.possibles(v), portee = (app.portee.get(k) || 0) + (c.voisins.some(([q]) => q === k) ? 0 : 1), inconnu = ["inconnue", "à trouver"].includes(v.mention_nom);
  return sujet(k, "nom", !inconnu && v.mention_nom !== "probable", "Nom", inconnu ? '<span class="cap">à trouver</span>' : `${esc(casse(v.nom))}${v.mention_nom === "probable" ? '<span class="cap">à confirmer</span>' : ""}`,
    `<div class="champs"><label class="large">Nom<span class="saisie"><input autocomplete="off" maxlength="120" value="${inconnu ? "" : esc(v.nom)}" placeholder="Pas encore trouvé" ${champV(k, "nom")}></span></label></div>${ERR}${noms.length ? `<p class="noms">${noms.map(([n, s]) => `<button class="pilule" data-nom="${esc(n)}" data-cle="${k}">${esc(n)} <small>${s}</small></button>`).join("")}</p>` : ""}${chercherNom(v)}${v.adresse ? `<p class="liens"><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([v.adresse, v.commune].filter(Boolean).join(", "))}">${esc(minus(v.adresse))}, sur Google Maps</a></p>` : ""}${portee > 1 ? `<p class="cap">Aussi à portée de ${pluriel(portee - 1, "autre centrale", "autres centrales")}.</p>` : ""}`);
}
/* À qui appartient la courbe déposée, et ce qu'on en montre. cle : un voisin, ou la centrale (« c-… »). */
const SEMAINE = [[2, "Été"], [0, "Hiver"]], jours = (a, b) => SEMAINE.map(([s, nom]) => ({ nom, a: a[s][0], b: b[s][0] }));
const avantCourbe = v => v.depart?.kwh_an ?? app.commun(c).ajoutes[v.cle].kwh_an;
const cibler = cle => !c || !e ? null : cle === "c-" + c.id ? cibleCentrale() : voisin(cle) ? cible(cle) : null;
function cible(cle) {
  const v = voisin(cle), M = app.moteur;
  return { cle, sorte: "CONS", actuelle: v.courbe, estime_kwh: avantCourbe(v), dit: !v.depart ? "tapés par toi" : v.confiance === "A" ? "mesurés" : "estimés",
    dessin: r => { const d = M.journee(tous(), [{ cle, forme: M.ajouter(r.forme), kwh_an: r.kwh_an }]); return Schemas.journees(jours(d.s, d.p), ["Ce voisin", "La centrale"]); },
    refuser: r => r.kwh_an > A.MAX_MWH * 1000 ? `${nb(r.kwh_an / 1000)} MWh par an, c'est trop pour un site. Vérifie l'unité.` : null,
    ecart: (etude, r) => A.ecart(M, tous(), etude, r),
    utiliser: x => garder(fait(v, "courbe", x ?? (v.ajoute ? undefined : null)), x, "Courbe retirée.") };
}
function cibleCentrale() {
  const M = app.moteur, avant = c.courbe ? c.depart : c, type = M.journee(avant, []).p, id = A.ligne.implantation(c.id, "courbe");
  return { cle: "c-" + c.id, sorte: "PROD", actuelle: c.courbe, estime_kwh: avant.kwh_an, dit: { "estimée": "estimés", "confirmée par toi": "confirmés par toi" }[production(avant)] || "mesurés",
    dessin: r => Schemas.journees(jours(M.journee(Implantation.mesurer(avant, r), []).p, type), ["Mesurée", "L'estimation de départ"], ["g1", "gris"]),
    refuser: r => r.kwh_an > app.contexte().regles.rendement_max_kwh_par_kw * 1.3 * c.kw ? `${nb(r.kwh_an / c.kw)} kWh par kW, c'est impossible. Vérifie l'unité, le compteur ou la puissance de la centrale.` : null,
    utiliser: x => garder({ [id]: { valeur: x } }, x, "Courbe de production retirée.") };
}
/* Enregistre ; un retrait se dit et s'annule. */
function garder(lignes, valeur, texte) {
  const [id] = Object.keys(lignes), avant = app.corrections.tout()[id]; ecrire(lignes);
  if (!valeur && avant) { const { le, ...reste } = avant; annulation = { lignes: { [id]: reste }, texte }; rafraichir(); }
}
const releve = Releve({ rafraichir: () => rafraichir(), cibler });
const MAXIMUM = 5;
/* Pourquoi un voisin déjà coché ne compte plus : trop loin, ou tout près mais laissé dehors par le cercle retenu. Et ceux dont on ignore l'adresse. */
let absent = null;      // le voisin demandé depuis « Appels », s'il n'est pas dans ce cercle
function eloignes() {
  const large = c.perimetre, loin = e.eloignes.filter(v => large || v.km === null || v.km > 2), pres = e.eloignes.filter(v => !loin.includes(v)), ajoutes = A.averifier(app.corrections.tout(), c.id);
  const avis = (t, id = "") => `<div class="avis"${id}>${ico("triangle")}<div>${t}</div></div>`, liste = l => esc(l.map(v => v.nom + (v.km === null ? "" : `, à ${nb(v.km, 1)} km`)).join(" ; "));
  return (loin.length ? avis(`${large ? `Hors du périmètre de ${large} km, trop loin ou dans une commune trop urbaine` : "À plus de 2 km de la centrale"} : ${liste(loin)}. Ton choix est gardé, mais ne compte plus.`) : "")
    + (pres.length ? avis(e.cercle ? `Le cercle que tu as choisi laisse dehors : ${liste(pres)}. Ton choix est gardé, mais ne compte plus ici. Reviens au cercle habituel, puis relance « Chercher un meilleur cercle ».` : `Hors du cercle retenu : ${liste(pres)}. Tous les participants doivent tenir dans 2 km : l'outil garde d'abord tes voisins d'accord, puis le cercle qui consomme le plus. Ton choix est gardé, mais ne compte plus ici.`) : "")
    + (absent?.c === c.id && !voisin(absent.cle) ? avis(`${esc(absent.nom)} n'est pas dans le cercle affiché. Regarde dans tes projets, ou change de cercle.`, ' id="absent"') : "")
    + (ajoutes.length ? avis(`${esc(ajoutes.join(", "))} : ajouté${ajoutes.length > 1 ? "s" : ""} avant de changer la place ou le périmètre de la centrale. Vérifie la distance, ${large ? `${large / 2} km de la centrale` : "2 km"} au plus : l'outil ne connaît pas l'adresse.`) : "");
}
const siGarde = () => { const { de, champ } = versGarde(); return `${seule() ? "Si le producteur garde son complément" : "Si les producteurs gardent leur complément"}, ${e.si_garde.nombre > 1 ? `${e.si_garde.nombre} voisins y gagnent` : "un voisin y gagne"} : ${mwh(e.si_garde.kwh)} MWh par an. <button class="lien" data-fiche="onglet" data-v="parametres" data-z="${champ}"${de ? ` data-de="${esc(de)}"` : ""} data-f="vers-prix">Choisir « Gardé »</button>`; };
/* Un seul voisin porte une grosse part : à savoir avant de compter sur la centrale. */
function depend() {
  if (!fragiles.length) return ""; if (e.rangs.length === 1) return `<div class="avis">${ico("triangle")}<div><b>Un seul voisin.</b> S'il s'en va, plus rien à partager.</div></div>`;
  return `<div class="avis" id="depend">${ico("triangle")}<div><b>${fragiles.length > 1 ? "Des voisins portent" : "Un voisin porte"} une grosse part.</b> Énergie perdue s'il s'en va, sans remplaçant :<ul>${fragiles.map(r => `<li>${esc(sur(r))} : <b class="nb">${nb(r.part * 100)} %</b>, ${mwh(r.perte_kwh)} MWh</li>`).join("")}</ul></div></div>`;
}
/* Immeubles et bornes : repliés, hors calcul, jusqu'à ce que Florent en ajoute un. */
function annexes() {
  const l = app.autres && placee(c) ? Autres.autour(app.autres, c, Object.values(app.commun(c)?.ajoutes || {}).map(x => x.de)) : []; if (!l.length) return "";
  const vus = Autres.montres(l), i = l.length - vus.length;
  return `<ol class="nu" id="annexes"><li><button class="deplier" data-fiche="annexe" data-f="annexe" aria-expanded="${annexe}">${annexe ? "Replier les autres consommateurs" : `Autres consommateurs, hors calcul : ${Autres.combien(l)}`}</button></li></ol>${annexe ? `<p class="cap">Un immeuble demande l'accord de chaque foyer. Une station, celui de son exploitant.</p><ul id="autres">${vus.map(a => `<li><span><strong>${esc(Autres.nom(a))}</strong><span class="cap">${esc(Autres.detail(a))}, ${a.precision === "rue" ? "environ " : ""}${nb(a.distance_m / 1000, 1)} km</span></span><button class="pilule" data-fiche="autre" data-cle="${a.cle}" data-f="u-${a.cle}">Ajouter<span class="sr"> ${esc(Autres.nom(a))}</span></button></li>`).join("")}</ul>${i ? `<p class="cap">Et ${nb(i)} ${i > 1 ? "autres, visibles" : "autre, visible"} sur la carte (Couches).</p>` : ""}` : ""}`;
}
/* Un fichier préparé par l'app : la personne le demande, le navigateur ou Claude le range. */
const REFUS = { declined: "", rate_limited: "Une demande est déjà ouverte. Réessaie dans un instant.", host_unavailable: "Ici, Claude ne peut pas ranger de fichier. Ouvre la page dans un navigateur ou sur ordinateur." };
async function enregistrer(filename, data, ou = "#enregistre") {
  const dire = t => { const z = $(ou); if (z) z.textContent = t; }; dire("");
  try { await app.fichiers.save({ filename, data }); dire(`Enregistré : ${filename}`); } catch (x) { dire(REFUS[x?.code] ?? "Le fichier n'a pas pu être enregistré."); }
}
/* Le logo en JPEG sur fond blanc : le seul format qu'un PDF prend tel quel. Préparé d'avance, pour que l'enregistrement parte dans le clic. */
const logoPret = (async () => {
  try {
    const i = new Image(); i.src = "logo.png"; await i.decode(); const t = Object.assign(document.createElement("canvas"), { width: i.naturalWidth, height: i.naturalHeight }), x = t.getContext("2d");
    x.fillStyle = "#fff"; x.fillRect(0, 0, t.width, t.height); x.drawImage(i, 0, 0); const b = await new Promise(r => t.toBlob(r, "image/jpeg", .92)); return { octets: new Uint8Array(await b.arrayBuffer()), l: t.width, h: t.height };
  } catch { return null; }      // sans logo, la fiche porte le nom en toutes lettres
})();
const aujourdhui = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
/* Combien de « oui » il faut, ou ce qui empêche. */
function objectif() {
  if (!e.rangs.length && !e.hors.some(v => v.etat === "prix")) return "";
  const s = A.suffisent(app.moteur, c, e), si = s?.quoi === "garde" && e.cas.length > 1 ? seule() ? "Si le producteur garde son complément" : "Si les producteurs gardent leur complément" : "";
  if (s) {
    const vise = s.qui.filter(v => v.etat !== "accord");
    return `<div id="oui"><div class="grand">${Decision.suffit(s)}</div>${si || s.accords ? `<p class="cap">${[si, s.accords && `Déjà ${pluriel(s.accords, "accord", "accords")}`].filter(Boolean).join(". ")}.</p>` : ""}
${vise.length ? `<p>Vise d'abord ${noms(vise.slice(0, 5))}${vise.length > 5 ? ` et ${pluriel(vise.length - 5, "autre", "autres")}` : ""}.</p>` : ""}</div>`;
  }
  const [t, d] = seule() ? Decision.oui(decision()) : ["Aucun nombre de oui ne suffit", "Ajuste les prix, ajoute des voisins, ou retire le producteur qui perd."];
  return `<div id="oui"><div class="grand">${t}</div><p class="cap">${d}</p></div>`;
}
/* Le même poste que la centrale, d'après les lignes publiées par Enedis : un indice à vérifier, jamais compté. */
function memePoste() {
  const par = new Map([...e.rangs, ...e.hors].map(v => [v.cle, v])), l = app.postes?.memes(c, [...par.values()]); if (!l?.length) return "";
  const de = b => l.filter(m => m.sur === b).map(m => par.get(m.cle)), surs = de(true), rue = de(false), cite = x => noms(x.slice(0, 5)) + (x.length > 5 ? ` et ${pluriel(x.length - 5, "autre", "autres")}` : "");
  return `<div id="poste"><h4>Même poste électrique que la centrale</h4>${surs.length ? `<p>Probable pour ${cite(surs)}.</p>` : ""}${rue.length ? `<p>Possible pour ${cite(rue)}, ${rue.length > 1 ? "situés" : "situé"} à la rue près.</p>` : ""}<p class="cap">Si tous les participants y sont, un tarif de réseau réduit peut se demander. À faire confirmer par Enedis : rien n'est compté ici.</p></div>`;
}
/* Les mêmes voisins, rue par rue : pour une journée de visites, téléphone en main. */
function tournee(l) {
  const par = new Map(l.map(r => [r.cle, r])); let i = 0;
  return Tournee.grouper(l, c).map(a => `<li class="rue"><span><b>${a.rue ? esc(minus(a.rue)) : "Adresse à trouver"}</b>${a.rue ? `<span class="cap">${esc(a.commune)}, à ${a.km < .95 ? `${nb(Math.max(10, Math.round(a.km * 100) * 10))} m` : `${nb(a.km, 1)} km`}</span>` : ""}</span>${a.lien ? `<a class="pilule" target="_blank" rel="noopener" href="${esc(a.lien)}">Y aller<span class="sr">, ${esc(minus(a.rue))}</span></a>` : ""}</li>${a.voisins.map(v => ligne(par.get(v.cle), i++, v.numero)).join("")}`).join("");
}
/* Le numéro d'un voisin dans la liste affichée : la carte montre le même. */
const numeros = new Map();
function recruter() {
  numeros.clear();
  const { seuil, grands, petits: menus } = A.decouper(e.rangs, app.replie * 1000), rang = new Map(e.rangs.map((r, i) => [r.cle, i])), L = r => ligne(r, rang.get(r.cle));
  const coupe = tout ? grands.length : Math.max(MAXIMUM, seuil), reste = grands.slice(coupe), somme = l => mwh(l.reduce((s, r) => s + r.ajout_kwh, 0));
  const vus = reste.some(r => r.cle === ouvert) ? grands : grands.slice(0, coupe), lignes = vus.map(L), deplie = petits || menus.some(r => r.cle === ouvert);
  if (seuil && !parRue) lignes.splice(seuil, 0, `<li class="repere"><span>80 % du potentiel avec ${seuil > 1 ? `ces ${seuil} voisins` : "ce seul voisin"}</span></li>`);
  const trop = e.hors.filter(v => v.etat === "prix"), laisses = e.hors.filter(v => v.etat === "optimum"), sortis = e.hors.filter(v => !["prix", "optimum"].includes(v.etat)), voirChers = chers || trop.some(v => v.cle === ouvert), voirLaisses = laissesVus || laisses.some(v => v.cle === ouvert), plus = (id, t, o) => `<li><button class="deplier" data-fiche="${id}" data-f="${id}" aria-expanded="${o}">${t}</button></li>`;
  return `<h3>Qui recruter</h3>${boucle()}${objectif()}${Schemas.avancement(Suivi.avancement(e, app.suivis, jourAuj()))}${e.rangs.length > 1 ? `<div class="seg fixe" id="ordre" role="radiogroup" aria-label="Ranger les voisins">${[["", "Par énergie"], ["1", "Par rue"]].map(([m, t]) => { const o = !!m === parRue; return `<button role="radio" aria-checked="${o}" tabindex="${o ? 0 : -1}" data-fiche="ordre" data-v="${m}" data-f="ordre-${m}">${t}</button>`; }).join("")}</div>` : ""}
${e.disparus.length ? `<div class="avis">${ico("triangle")}<div>Plus dans les données depuis le dernier calcul : ${esc(e.disparus.join(", "))}. Ta correction est gardée, mais ne compte plus.</div></div>` : ""}
${eloignes()}
${depend()}
${e.si_garde && lignes.length ? `<p class="cap">${siGarde()}</p>` : ""}${e.rangs.length ? '<div class="tete cap"><span>Prix proposé, €/MWh</span><span>Hiver</span><span>Été</span></div>' : ""}<ol id="voisins">${(parRue ? tournee(vus) : lignes.join("")) || `<li class="vide"><b>Aucun voisin retenu</b>${e.si_garde ? siGarde() : trop.length ? "À ces prix, aucun n'y gagnerait assez. Un vrai prix de vente ou une vraie facture peut tout changer." : sortis.length ? "Remets-en un ci-dessous, ou ajoute-le toi-même." : "Aucune entreprise connue dans le périmètre. Tu peux en ajouter une."}</li>`}
${vus.length < grands.length ? plus("tout", `Voir ${reste.length > 1 ? `les ${reste.length} suivants` : "le suivant"}, ${somme(reste)} MWh de plus`, false) : ""}
${menus.length ? plus("petits", `${deplie ? "Replier" : "Voir"} ${pluriel(menus.length, "petit voisin", "petits voisins")}, sous ${app.replie} MWh par an, déjà ${menus.length > 1 ? "comptés" : "compté"}`, deplie) + (deplie ? parRue ? tournee(menus) : menus.map(L).join("") : "") : ""}</ol>${memePoste()}
${trop.length ? `<ol class="nu">${plus("chers", `${voirChers ? "Replier" : "Voir"} ${pluriel(trop.length, "voisin qui n'y gagnerait", "voisins qui n'y gagneraient")} pas assez`, voirChers)}</ol>${voirChers ? `<ul id="chers">${trop.map(v => `<li><button class="voisin${ouvert === v.cle ? " vu" : ""}" data-voisin="${v.cle}" data-f="v-${v.cle}" aria-expanded="${ouvert === v.cle}"><span></span><span>${nomVoisin(v)}<span class="cap">En €/MWh, paie ${facture(v)}${e.plancher ? ` ; le producteur ${renonce() ? "renonce à" : "touche déjà"} ${tarif()}` : ""}. ${mwh(v.kwh_an)} MWh, ${v.source}${v.perdant ? ". Les frais de gestion mangeraient son gain" : ""}</span></span></button>${ouvert === v.cle ? editeur(v) : ""}</li>`).join("")}</ul>` : ""}` : ""}
${laisses.length ? `<ol class="nu">${plus("laisses", `${voirLaisses ? "Replier" : "Voir"} ${pluriel(laisses.length, "voisin", "voisins")} hors de l'optimum`, voirLaisses)}</ol>${voirLaisses ? `<ul id="laisses">${laisses.map(v => `<li><button class="voisin${ouvert === v.cle ? " vu" : ""}" data-voisin="${v.cle}" data-f="v-${v.cle}" aria-expanded="${ouvert === v.cle}"><span></span><span>${nomVoisin(v)}<span class="cap">Pas compté. ${mwh(v.kwh_an)} MWh, ${v.source}</span></span></button>${ouvert === v.cle ? editeur(v) : ""}</li>`).join("")}</ul>` : ""}` : ""}
${sortis.length ? `<h4>Hors du calcul</h4><ul id="hors">${sortis.map(v => { const o = ouvert === v.cle; return `<li><button class="voisin${o ? " vu" : ""}" data-voisin="${v.cle}" data-f="v-${v.cle}" aria-expanded="${o}"><span></span><span>${nomVoisin(v)}<span class="cap">${v.etat === "ailleurs" ? `D'accord avec ${autres(v)}` : v.etat === "refus" ? "Refuse" : v.etat === "loin" ? "Hors du cercle" : "Retiré"}, ${mwh(v.kwh_an)} MWh, ${v.source}</span></span></button>${o ? editeur(v) : ["ailleurs", "loin"].includes(v.etat) ? "" : `<button class="lien" data-etat="recruter" data-cle="${v.cle}">Remettre</button>`}</li>`; }).join("")}</ul>` : ""}
${ajout ? `<form id="ajout" class="edit"><h4>Ajouter un voisin</h4><div class="champs"><label class="large">Nom<span class="saisie"><input name="nom" data-f="a-nom" autocomplete="off" maxlength="120" value="${esc(neuf.nom || "")}" placeholder="${INCONNU}"></span></label><label>Consommation par an<span class="saisie"><input name="conso" data-f="a-conso" inputmode="decimal" autocomplete="off" value="${esc(neuf.conso || "")}"><i>MWh</i></span></label><label>Activité<span class="saisie">${choixActivite(neuf.naf2 || "", 'name="naf2" data-f="a-naf2"')}</span></label></div><p class="err" role="alert"></p><p class="cap">${neuf.aide ? esc(neuf.aide) : "Ensuite, place-le sur la carte : l'app vérifie sa distance."}</p><p class="liens"><button class="pilule pleine" type="submit">Ajouter</button><button class="lien" type="button" data-fiche="ajout">Annuler</button></p></form>` : `<button class="pilule" data-fiche="ajout" data-f="ajout">${ico("plus", "width:15px")}Ajouter un voisin</button>`}${app.fichiers && e.rangs.length && !ajout ? ` <button class="pilule" data-fiche="appels" data-f="appels">${ico("fleche-bas", "width:15px")}Liste d'appels</button> ${seule() ? `<button class="pilule" data-fiche="document" data-f="document">${ico("fleche-bas", "width:15px")}Fiche PDF pour le producteur</button>` : ""}<p class="cap note" id="enregistre" role="status"></p>` : ""}${annexes()}`;
}

const INCONNU = "Consommateur non identifié", sansNom = () => Projets.nomLibre(INCONNU, app.commun(c)?.ajoutes || {});
/* ---------- La centrale elle-même : ce que Florent en sait ---------- */
const CHAMPS = { position: "position", kw: "puissance", kwc: "puissance crête", dedie: "part dédiée", kwh_an: "production", date_service: "date", contrat: "contrat", ancien: "date du contrat", perimetre: "périmètre", courbe: "courbe" };
const datee = d => d ? d.split("-").reverse().join("/") : "inconnue";
function corriger() {
  const d = c.depart || c, su = k => c.origines?.[k] ? c[k] : undefined, contrat = app.implantations[c.id]?.contrat, simple = v => nb(v, decimales(v));
  const champ = (k, t, u, v, vide) => `<label>${t}<span class="saisie"><input inputmode="decimal" autocomplete="off" data-centrale="${k}" data-f="g-${k}" value="${v === undefined ? "" : simple(v)}" placeholder="${vide}"><i>${u}</i></span></label>`;
  return `<summary>Corriger la centrale</summary><div class="champs">${champ("kw", "Raccordement", "kW", su("kw"), simple(d.kw))}${c.courbe ? "" : champ("kwh_an", "Production par an", "MWh", su("kwh_an") && su("kwh_an") / 1000, nb((c.origines?.kwh_an ? d : c).kwh_an / 1000))}
<label>Mise en service<span class="saisie"><input type="date" min="1990-01-01" max="2035-12-31" data-centrale="date_service" data-f="g-date" value="${su("date_service") || ""}"></span></label>
<label>Contrat de vente<span class="saisie"><select data-centrale="contrat" data-f="g-contrat"><option value="">Supposé</option>${Object.entries(Implantation.CONTRATS).map(([k, t]) => `<option value="${k}"${c.origines?.contrat && contrat === k ? " selected" : ""}>${t}</option>`).join("")}</select></span></label></div>
<p class="err" role="alert"></p><p class="cap">Vide un champ pour revenir au départ.</p><div id="mesure"></div>`;
}
/* Ce que la centrale donne à l'opération. Son plafond se compte en puissance crête : le registre ne donne que le raccordement. x : la centrale réglée, une autre que c dans une boucle. */
function saPart(x) {
  const r = app.contexte().regles, su = k => x.origines?.[k] ? nb(x[k], decimales(x[k])) : "", max = r.puissance_max_kw, crete = x.kwc ?? x.kw, de = x.id === c.id ? "" : ` data-de="${esc(x.id)}"`, v = x.ancien === undefined ? "" : String(x.ancien);
  const champ = (k, t, vide) => `<label>${t}<span class="saisie"><input inputmode="decimal" autocomplete="off" data-centrale="${k}"${de} data-f="g-${k}" value="${su(k)}" placeholder="${vide}"><i>kWc</i></span></label>`, depart = x.depart || x;
  return `<div class="champs">${champ("kwc", "Puissance crête", x.crete_inconnue || x.origines?.kw && depart.kw >= max ? "à demander" : depart.kwc ? nb(depart.kwc) : `${nb(x.kw)}, supposée`)}${champ("dedie", "Part dédiée", x.crete_inconnue ? `moins de ${nb(max)}` : crete < max ? "toute la centrale" : nb(max - 1))}</div><p class="err" role="alert"></p>
${x.vieux || x.ancien !== undefined ? `<div class="ligne-choix"><span class="cap" id="t-ancien">Contrat de 2006 ou 2010</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-ancien">${[["", "Pas confirmé"], ["1", "Oui"], ["0", "Non"]].map(([m, t]) => `<button type="button" role="radio" aria-checked="${m === v}" tabindex="${m === v ? 0 : -1}" data-fiche="ancien"${de} data-v="${m}" data-f="vieux-${m}">${t}</button>`).join("")}</div></div>` : ""}`;
}
function saisirCentrale(z) {
  const k = z.dataset.centrale, t = z.value.trim(), r = app.contexte().regles, x = z.dataset.de ? app.centrales.find(x => x.id === z.dataset.de) : c; let v = null; if (!x) return;
  if (z.validity?.badInput) return dire(z, "Complète la date, par exemple 15/06/2024.");
  if (t && (k === "kw" || k === "kwh_an")) { const l = k === "kw" ? Implantation.lirePuissance(t, r) : Implantation.lireProduction(t, c.kw, r); if (l.erreur) return dire(z, l.erreur); v = l[k]; }
  else if (t && (k === "kwc" || k === "dedie")) { const l = k === "kwc" ? Implantation.lireCrete(t) : Implantation.lireDedie(t, x.kwc ?? x.kw, r); if (l.erreur) return dire(z, l.erreur); v = l[k]; }
  else if (t) { if (!Implantation.valable(k, t, r)) return dire(z, "Écris une date entre 1990 et 2035."); v = t; }
  const id = A.ligne.implantation(x.id, k); if ((app.corrections.tout()[id]?.valeur ?? null) === v) return dire(z, "");
  pris(z, { [id]: { valeur: v } });
}

/* ---------- Prix de cette centrale ---------- */
const PRIX = [["vente", "Vente actuelle du producteur", "€/MWh"], ["acc", "Un même prix pour tous", "€/MWh"]], MINIMUMS = [["min_voisin", "Gain d'un voisin", "€/an"], ["min_prod", "Gain du producteur", "€/an"]];
/* ---------- Business plan : bp.js calcule, plan.js dessine ---------- */
const bpNeuf = () => ({ ouverts: [], exemple: false, portee: "", essai: { prix: 0, marche: 0 }, inventee: false, faits: {} }); let bpv = bpNeuf(), memo = {};
/* Le partage fait partie de la clé : une consommation ou une production corrigée change les kWh sans changer le dossier. */
function planifier() {
  const bp = app.plan(c), { manque, dossier } = Bp.dossier(app.moteur, c, e, bp, Bp.demarrage(jourAuj()), A.partager, A.repartir), exemple = bpv.exemple && !dossier, corrections = exemple ? { tous: bp.tous } : bp, hyp = Bp.lire(app.hypotheses, corrections, c.id), d = exemple ? Bp.exemple() : dossier;
  const cle = JSON.stringify([d, hyp, d?.partage(d.voisins.map(v => v.cle))]); if (memo.cle !== cle) memo = { cle, etude: d && Bp.etudier(d, hyp, app.hypotheses) };
  return { manque, projet: !!app.leProjet(c), pdf: !!app.fichiers && seule(), etude: memo.etude, essai: bpv.essai, essaye: d && Bp.essayer(d, hyp, bpv.essai), liste: app.hypotheses, hyp, corrections, id: c.id, portee: exemple || bpv.portee === "tous" ? "tous" : c.id, ouverts: bpv.ouverts, exemple, entrees: dossier && { ...dossier, production_kwh: tous().kwh_an }, alertes: dossier ? Bp.verifier(dossier, jourAuj()) : [], demarrage: Bp.debuter(tous(), Bp.jour(bp[c.id]?.debut), Bp.demarrage(jourAuj())), su: { ...bp[c.id], prevue: K_FIN(c) }, avis: { complement: !exemple && c.plancher.complement, taxe: !exemple && d?.voisins.some(v => v.accise > 0) } };
}
/* Le plan complet : finance.js calcule, plan-complet.js dessine, bp-excel.js écrit le tableur. Il se calcule avec des estimations, et le dit. */
let memoc = {};
const aRegler = () => seule() ? completerSeule() : completerBoucle();
/* Ce que le plan montre et ne calcule pas : les prix par saison et les réponses, tels que Prospect les donne. */
const lus = v => v.exemple || !v.etude ? v : { ...v, prix: e.scenarios.map(s => s.prix), reponses: { oui: e.accords || 0, reste: e.rangs.length - (e.accords || 0), non: e.hors.filter(x => x.etat === "refus").length } };
function completer() { const v = lus(aRegler()); return seule() || v.etude || !bpv.inventee ? v : completerSeule(); }
/* Une boucle : un plan par propriétaire. regler : la centrale choisie dans Paramètres, avec ses propres réglages ; les réglages communs viennent de celle du projet. */
function completerBoucle() {
  const cfg = app.finances, bp = app.plan(c), l = e.producteurs, lu = Finance.dossier(app.moteur, c, e, bp, Bp.demarrage(jourAuj()), A.partager, app.prix.frais_an, cfg, A.repartir), choisi = l.find(p => p.id === bpv.producteur) || l[0], premier = choisi.id === c.id;
  const base = { corrections: bp, projet: true, ouverts: bpv.ouverts, exemple: false, excel: !!app.fichiers, etat: { neuve: lu.neuve, support: lu.support } }, siens = p => ({ neuve: bp[p.id]?.neuve === undefined ? undefined : !!bp[p.id].neuve, support: bp[p.id]?.support });
  const dossiers = lu.boucle || [], x = dossiers.length ? Finance.hypotheses(dossiers, app.hypotheses, cfg, bp) : [], i = Math.max(0, dossiers.findIndex(d => d.id === choisi.id)), d0 = dossiers[i];
  const liste = d0 ? Finance.liste(cfg, d0) : [], propres = t => premier ? t : t.filter(r => Finance.PROPRES.includes(r.cle)), regler = { ...base, id: choisi.id, titre: choisi.nom, commune: premier ? "Marché, taxes, contrats et durée : communs à toute la boucle." : "Le marché, les taxes et la durée se règlent sur la première centrale.", projet: premier, d: d0, portee: bpv.portee === "tous" ? "tous" : choisi.id, liste: propres(liste), tous: propres([...liste, ...app.hypotheses]), hyp: x[i]?.hyp || {}, etat: d0 ? { neuve: d0.neuve, support: d0.support } : premier ? base.etat : siens(choisi) };
  if (lu.manque.length) return { ...base, manque: lu.manque, id: lu.id, qui: lu.qui, autre: lu.id !== c.id, d: null, etude: null, regler, tous: regler.tous, liste: regler.liste, portee: regler.portee };
  const cle = JSON.stringify([dossiers, x.map(y => y.hyp), dossiers[0].partage(dossiers[0].voisins.map(v => v.cle)), dossiers[0].fractions(dossiers[0].voisins.map(v => v.cle))]); if (memoc.cle !== cle) memoc = { cle, memoire: new Map(), effets: {} }; const m = memoc, etude = m.etude ??= Finance.etudierBoucle(dossiers, x, cfg, m.memoire);
  const p = etude.proprietaires.find(p => p.id === bpv.qui) || etude.proprietaires[0], ks = p.ids.map(id => dossiers.findIndex(d => d.id === id)), k = ks[0], somme = f => ks.reduce((s, j) => s + f(dossiers[j]), 0);
  const d = ks.length === 1 ? dossiers[k] : { ...dossiers[k], kw: somme(d => d.kw), kwh_an: somme(d => d.kwh_an), neuve: ks.every(j => dossiers[j].neuve), estimes: [...new Set(ks.flatMap(j => dossiers[j].estimes))] };
  return { ...base, manque: [], id: p.id, d, etude: p, effets: () => m.effets[p.id] ??= Finance.effetsBoucle(dossiers, x, cfg, p.id, m.memoire), liste: regler.liste, tous: regler.tous, portee: regler.portee, hyp: x[k].hyp, regler, boucle: { ...etude, qui: bpv.qui === "total" ? "total" : p.id }, centrales: ks.map(j => ({ nom: dossiers[j].nom, d: dossiers[j], hyp: x[j].hyp, liste: x[j].liste, corrections: { ...bp.tous, ...bp[dossiers[j].id] } })) };
}
function completerSeule() {
  const cfg = app.finances, bp = app.plan(c), { dossier, ...lu } = seule() ? Finance.dossier(app.moteur, c, e, bp, Bp.demarrage(jourAuj()), A.partager, app.prix.frais_an, cfg) : { dossier: null, manque: [] }, exemple = bpv.inventee && !dossier, corrections = exemple ? { tous: bp.tous } : bp;
  const d = dossier || (exemple ? { ...Finance.exemple(bpv.faits.neuve), support: bpv.faits.support || 0 } : null), liste = d ? Finance.liste(cfg, d) : [], tous = [...app.hypotheses, ...liste], hyp = Bp.lire(tous, corrections, c.id), manque = d ? [] : lu.manque;
  const cle = JSON.stringify([d, hyp, d?.partage(d.voisins.map(v => v.cle))]); if (memoc.cle !== cle) memoc = { cle, memoire: new Map() }; const m = memoc;
  if (d) m.etude ??= Finance.etudier(d, hyp, tous, cfg, m.memoire);
  return { manque, d, tous, etat: { neuve: d?.neuve ?? lu.neuve, support: d?.support ?? lu.support }, etude: m.etude || null, effets: () => m.effets ??= Finance.effets(d, hyp, tous, cfg, m.memoire), liste, hyp, corrections, id: c.id, projet: !!app.leProjet(c), portee: exemple || bpv.portee === "tous" ? "tous" : c.id, ouverts: bpv.ouverts, exemple, excel: !!app.fichiers };
}
/* Le calcul le plus long de la fiche : seulement quand son onglet est ouvert. */
const direComplet = () => { const z = $("#bpc"); if (!z || !e || !app.finances || onglet !== "prix") return; remplacer(z, PlanComplet.html(completer())); z.hidden = false; };
/* La centrale qu'on règle. Dans une boucle, on choisit laquelle ; ce qu'on sait d'un producteur ajouté est rangé dans le projet, ses faits sur sa centrale. */
function laCentrale(v, r) {
  const type = v ? PlanComplet.centrale(r) : "", p = r?.regler === undefined && !seule() && e.producteurs.find(p => p.id === r?.id); if (seule() || !r?.titre) return `<h3>La centrale</h3>${saPart(c)}${type}${Plan.dates(planifier())}<div class="gestes">${Plan.versOnglet("centrale", "Puissance, production, mise en service", "g-kw")}</div>`;
  const choix = BoucleVue.choisir("producteur", "Centrale à régler", e.producteurs.map(p => [p.id, p.nom]), p.id); if (p.id === c.id) return `<h3>Les centrales</h3>${choix}${saPart(c)}${type}${Plan.dates(planifier())}<div class="gestes">${Plan.versOnglet("centrale", "Puissance, production, mise en service", "g-kw")}</div>`;
  const x = tous().producteurs.find(x => x.id === p.id), su = app.plan(c)[p.id] || {}, dit = app.leProjet(c).producteurs[p.id] || {}, prix = x.plancher.prix;
  return `<h3>Les centrales</h3>${choix}${saPart(x)}${type}${BoucleVue.reglages(p, e.producteurs, { vente: dit.vente, complement: dit.complement, voulu: dit.proprietaire, concerne: !!x.plancher.complement, indice: prix ? prix[0] === prix[2] ? nb(prix[0]) : `de ${nb(prix[0])} à ${nb(prix[2])}` : "" })}${Plan.dates({ de: p.id, su: { ...su, prevue: K_FIN(x) } })}<div class="gestes"><button class="lien" type="button" data-id="${esc(p.id)}">Ouvrir sa fiche : puissance, production, courbe</button></div>`;
}
/* Écrit ce qu'on apprend d'un producteur ajouté, sans perdre le reste de sa ligne. */
const ecrireProducteur = (id, plus) => { const p = app.leProjet(c); if (p) ecrire(Projets.producteur(app.projet, id, sansVide({ ...p.producteurs[id], ...plus }))); };
function saisirBoucle(z) {
  const { boucle: quoi, de } = z.dataset; if (quoi === "producteur") { bpv.producteur = z.value; return rafraichir(); } if (quoi === "qui") { bpv.qui = z.value; bpv.ouverts = bpv.ouverts.filter(k => k !== "complet"); return rafraichir(); }
  if (quoi === "proprietaire") return ecrireProducteur(de, { proprietaire: z.value || undefined });
  const t = z.value.trim(), n = t ? A.lirePrix(t) : undefined; if (n === null) return dire(z, TARIF); dire(z, ""); z.repris = false; z.defaultValue = z.value; ecrireProducteur(de, { vente: n });
}
/* Les saisies : les réglages de cette centrale d'abord, puis ceux du marché et du réseau. */
function direParametres() {
  if (!$("#r-cles") || !e || onglet !== "parametres") return;
  const v = app.finances && aRegler(), r = v?.regler || v, poser = (id, h) => { const z = $("#r-" + id); remplacer(z, h || ""); z.hidden = !h; };
  poser("cles", v && PlanComplet.cles(v)); poser("operation", app.finances && lOperation()); poser("prix", prixConnus()); poser("centrale", laCentrale(v, r)); poser("reglages", v && (v.regler ? r.liste.length || r.d ? Plan.reglages({ ...r, liste: r.tous }) : "" : Plan.reglages({ ...v, liste: [...v.liste, ...app.hypotheses] })));
}
/* À l'écran, « cette centrale » ; dans la base, le projet ouvert. */
const ecrireSur = portee => portee === c.id ? app.portee_ecriture(c) : portee;
/* Appelé une fois le champ suivant atteint : redessiner avant ferait perdre le curseur. */
function saisirPlan(z) {
  if (!c || !e || !z.isConnected) return;
  const k = z.dataset.bp, date = z.type === "date", t = z.value.trim(), lue = date ? null : aRegler(), vue = lue?.regler || lue, portee = Projets.FAITS_BP.includes(k) ? z.dataset.de || c.id : ecrireSur(date || z.dataset.ici !== undefined ? c.id : vue.portee), r = (z.dataset.ici === undefined ? vue?.tous : app.hypotheses)?.find(x => x.cle === k);
  if (z.validity.badInput) return dire(z, "Complète la date, par exemple 30/11/2032.");
  const n = !t ? null : date ? Bp.jour(t) : A.lireNombre(t.replace(/\s*%$/, ""), r.max ?? 1e6, true);
  if (t && (n === null || !date && !Bp.valable(n, r))) return dire(z, date ? "Vérifie cette date." : r.max || r.min ? `Écris un nombre${r.entier ? " entier" : ""} ${r.max ? `de ${nb(r.min ?? 0)} à ${nb(r.max)}` : `d'au moins ${nb(r.min)}`}.` : r.unite.startsWith("%") ? "Écris un pourcentage de 0 à 100, par exemple 2,5." : "Écris un nombre positif, par exemple 1 500.");
  pris(z, { [A.ligne.bp(portee, k)]: { valeur: n } });
}

const vides = () => { const fourchette = ([a, , b]) => a === b ? nb(a) : `de ${nb(a)} à ${nb(b)}`; return { vente: c.fin_loi ? "prix du marché" : c.plancher.prix ? fourchette(c.plancher.prix) : "à demander", acc: "un prix par voisin", frais_an: fourchette(app.prix.frais_an), min_voisin: nb(app.seuils?.min_voisin ?? 0), min_prod: nb(app.seuils?.min_prod ?? 0) }; };
/* Les choix de l'opération : combien de temps, à quels frais, et le complément. Le BP et le verdict les lisent. */
function lOperation() {
  const h = Bp.lire(app.hypotheses, app.plan(c), c.id), regle = app.hypotheses.find(r => r.cle === "duree_ferme"), n = h.duree_ferme[1], su = app.plan(c)[c.id]?.commission, frais = e.prix_donnes.frais_an, connu = regle.choix.includes(n);
  return `<h3>L'opération</h3><div class="ligne-choix"><span class="cap" id="t-duree">Durée du contrat</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-duree">${regle.choix.map((x, i) => `<button role="radio" aria-checked="${x === n}" tabindex="${x === n || !connu && !i ? 0 : -1}" data-fiche="bpDuree" data-v="${x}" data-f="duree-${x}">${x} an${x > 1 ? "s" : ""}</button>`).join("")}</div></div>${complement()}
<div class="champs"><label>Gestion par an<span class="saisie"><input inputmode="decimal" autocomplete="off" data-prix="frais_an" data-f="p-frais_an" value="${frais === undefined ? "" : nb(frais, decimales(frais))}" placeholder="${vides().frais_an}"><i>€</i></span></label><label>Commission sur l'énergie partagée<span class="saisie"><input inputmode="decimal" autocomplete="off" data-bp="commission" data-ici data-f="bp-commission" value="${su === undefined ? "" : nb(su, decimales(su))}" placeholder="${nb(h.commission[1], decimales(h.commission[1]))}"><i>€/MWh</i></span></label></div><p class="err" role="alert"></p>`;
}
/* Tout ce qui s'écrit à la main pour cette centrale, hors de la centrale elle-même. */
function prixConnus() {
  const vide = vides(), champs = l => `<div class="champs">${l.map(([k, t, u]) => { const v = e.prix_donnes[k]; return `<label>${k === "vente" && !seule() ? `Vente actuelle, ${esc(e.producteurs[0].nom)}` : k === "min_prod" && !seule() ? "Gain de chaque propriétaire" : t}<span class="saisie"><input inputmode="decimal" autocomplete="off" data-prix="${k}" data-f="p-${k}" value="${v === undefined ? "" : nb(v, decimales(v))}" placeholder="${vide[k]}"><i>${u}</i></span></label>`; }).join("")}</div>`;
  return `<h3>Les prix que tu connais</h3>${champs(PRIX)}${app.seuils ? `<h4>Gains minimums</h4>${champs(MINIMUMS)}` : ""}<p class="err" role="alert"></p>${taxe()}`;
}

/* ---------- La batterie commune : batterie.js calcule, batterie-vue.js dessine, une zone au bas de chaque onglet ---------- */
const BAT_VUES = { centrale: "analyse", recruter: "prospect", prix: "bp", parametres: "parametres" };
const batNeuf = () => ({ portee: "", ouvert: false, tout: false }); let batv = batNeuf(), simulees;
/* Simuler une année de batterie est long : ce calcul seul reste en mémoire, tant que la production, les voisins et les tailles ne changent pas. Il s'oublie avec sa zone. */
const oublierSimulations = (moteur = null) => { simulees = { moteur, l: new Map() }; }; oublierSimulations();
function simuler(la, voisins, batteries, rendement) {
  if (simulees.moteur !== app.moteur || simulees.l.size > 20) oublierSimulations(app.moteur);
  const cle = JSON.stringify([la.production, la.dedie_kwh ?? la.kwh_an, voisins.map(v => [v.cle, v.forme, v.kwh_an]), batteries, rendement]), { l } = simulees;
  if (!l.has(cle)) l.set(cle, app.moteur.stocker(la, voisins, batteries, rendement)); return l.get(cle);
}
/* « Toutes » se choisit et se lit dans Paramètres. Ailleurs, l'écran donne toujours le résultat de cette centrale. */
const porteeBat = () => onglet === "parametres" && batv.portee === "tous" ? "tous" : c.id;
/* tenu : le curseur qu'on tire, pas encore écrit. { cle, valeur } pour un réglage, { hote, valeur } pour une taille. */
function batterie(tenu = {}) {
  const cfg = app.batterie, plan = app.plan(c), portee = porteeBat(), lus = portee === "tous" ? { tous: plan.tous } : plan, hyp = Batterie.lire(cfg, tenu.cle ? { ...lus, [portee]: { ...lus[portee], [tenu.cle]: tenu.valeur } } : lus, c.id), annee = hyp.bat_annee[1];
  const siennes = tous().producteurs || [tous()], tailles = tenu.hote ? { ...app.taillesDe(c), [tenu.hote]: tenu.valeur } : app.taillesDe(c), h = Batterie.hotes({ e, moteur: app.moteur, cfg, annee, tailles, lignes: app.raccordements, pris: Batterie.pris({ tailles: app.tailles, projets: app.projets, centrales: siennes, etats: app.etatsDe }) });
  const groupe = h.possibles.filter(x => x.kw > 0), propres = Object.keys(plan[c.id] || {}).some(k => k.startsWith("bat_")), etude = Batterie.etudier(groupe, hyp, cfg), energie = onglet === "prix" && etude ? Batterie.energie({ moteur: { ...app.moteur, stocker: simuler }, e, groupe, etude, cfg, entretien: hyp.bat_entretien[1] }) : null;
  return { ...h, groupe, hyp, cfg, etude, energie, alertes: Batterie.alertes(groupe, annee, cfg), contrats: siennes.map(p => ({ cle: p.id, contrat: Batterie.contrat(p, annee), suppose: Batterie.suppose(p) })), crete_inconnue: siennes.some(p => p.crete_inconnue), aussi: cle => Batterie.aussi(cle, app.centrales, siennes), centrale_de: app.nomDe,
    nom: cle => { const p = siennes.find(p => p.id === cle); return p ? p.titre || titre(p) : sur(voisin(cle)); }, portee, id: c.id, projet: !!app.leProjet(c), propres, ecrits: propres || Object.keys(app.taillesDe(c)).length > 0, ouvert: batv.ouvert, tout: batv.tout };
}
/* Seulement l'onglet ouvert. Dessinée en dernier : si elle échoue, le reste de la fiche est déjà juste, et sa zone le dit. */
function direBatteries() {
  const vue = BAT_VUES[onglet], z = $("#bat-" + vue); if (!z) return; let h = "";
  if (app.batterie && app.moteur && e) try { h = BatterieVue[vue](batterie()); } catch (x) { console.error(x); h = `<div class="pan"><h3>Une batterie commune</h3><p>Elle n'a pas pu être calculée. Le reste de la fiche est à jour.</p></div>`; }
  remplacer(z, h); z.hidden = !h;
}
const reglerBatterie = (cle, valeur) => ecrire({ [A.ligne.bp(ecrireSur(porteeBat()), cle)]: { valeur } }), tenir = z => ({ [z.dataset.hote ? "hote" : "cle"]: z.dataset.hote || z.dataset.bat, valeur: +z.value });
/* Pendant qu'on tire un curseur, seuls les chiffres changent, comme pour le prix d'essai. */
function tirerBatterie(z) {
  if (z.type !== "range") return; const zone = $("#bat-parametres"), tenu = tenir(z), v = batterie(tenu);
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
/* Le prix d'un devis, ou le raccordement d'un voisin. Sa ligne se choisit en quittant le champ : au doigt, le même geste peut déjà changer d'onglet, de portée, de projet ou de centrale.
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
const BATTERIE = {
  batPortee: b => { batv.portee = b.dataset.v; direBatteries(); }, batOuvrir: () => { batv.ouvert = !batv.ouvert; direBatteries(); }, batTout: () => { batv.tout = !batv.tout; direBatteries(); }, batRegler: b => reglerBatterie(b.dataset.cle, +b.dataset.v),
  /* Le seul geste qui efface les tailles hors d'un projet. Celles de « toutes » n'existent pas. b.dataset.v : sans aucun hôte possible, le bouton ne vaut que pour cette centrale ou ce projet. */
  batDepart: b => {
    $("#bat-parametres").dernier = null;      // le texte tapé n'est pas dans le dernier dessin : sans cela il resterait dans le champ
    const portee = b?.dataset.v || porteeBat(), commun = portee === "tous", avant = app.corrections.tout(), ids = [...Object.keys(app.plan(c)[portee] || {}).filter(k => k.startsWith("bat_")).map(k => A.ligne.bp(ecrireSur(portee), k)), ...(commun ? [] : Object.keys(app.taillesDe(c)).map(k => A.ligne.taille(app.portee_ecriture(c), k)))].filter(id => avant[id]);
    if (ids.length) return effacer(ids, avant, `Batteries${commun ? ", réglages communs" : ""} : retour aux valeurs de départ.`); annulation = { texte: "Batteries : rien à effacer." }; rafraichir();
  },
};

/* ---------- Enregistrer ---------- */
function ecrire(lignes) {
  annulation = null; const p = c && app.leProjet(c), suivre = p && e && !Projets.ecart(p.repere, e); app.corrections.ecrire(lignes);
  /* Le repère du projet suit ce que Florent change lui-même : l'écart ne parle que de ce qui a bougé ailleurs. */
  if (!suivre || !app.leProjet(c)) return; const la = app.centrales.find(x => x.id === c.id) || c, r = A.calculer(app.moteur, la, app.par, app.faits, app.affinage(la), app.prix, false, app.engages);
  if (Projets.ecart(p.repere, r)) app.corrections.ecrire(Projets.champ(app.projet, "repere", Projets.repere(r, jourAuj(), app.reglages)));
}
const voisin = cle => e.rangs.find(r => r.cle === cle) || e.hors.find(r => r.cle === cle);
/* Un voisin ajouté tient en une ligne : on repart de la dernière enregistrée, l'écran peut avoir une image de retard. */
const sansVide = o => Object.fromEntries(Object.entries(o).filter(([, x]) => x !== undefined));      // la base refuse un champ sans valeur
const ajoute = (v, champs) => ({ [A.ligne.ajout(c.id, v.cle)]: { valeur: sansVide({ nom: v.nom, kwh_an: v.kwh_an, naf2: v.naf2, etat: app.leProjet(c) ? "recruter" : v.reponse || v.etat, ...app.commun(c)?.ajoutes[v.cle], ...champs }) } });
/* « qui » : de quoi le nommer si une mise à jour des données le fait disparaître. */
const fait = (v, champ, valeur) => v.ajoute ? ajoute(v, { [champ]: valeur }) : { [A.ligne.fait(v.cle, champ)]: { valeur, qui: sur(v) } };
const dire = (zone, texte) => { zone.closest("form,.dans,.edit,.bp-reglages,.pan").querySelector(".err").textContent = texte; zone.setAttribute("aria-invalid", !!texte); };
const NOMBRE = "Écris un nombre de MWh par an, par exemple 1 250,5. Maximum : 50 000.";
const TARIF = `Écris un prix en €/MWh, de ${A.PRIX_MIN} à ${A.PRIX.vente}. 0,115 € le kWh s'écrit 115.`;
/* Une fois enregistré, le texte tapé n'est plus « en cours » : le prochain dessin peut le remplacer. */
const pris = (z, lignes) => { dire(z, ""); z.repris = false; if ("defaultValue" in z) z.defaultValue = z.value; ecrire(lignes); };
function saisir(z) {
  if (z.dataset.prix) {
    const k = z.dataset.prix, t = z.value.trim(), euros = k === "frais_an" || A.SEUILS.includes(k), n = !t ? null : euros ? A.lireNombre(t, A.PRIX[k], true) : A.lirePrix(t);
    if (t && n === null) return dire(z, euros ? `Écris un nombre, par exemple 1 500. Maximum : ${nb(A.PRIX[k])}.` : TARIF);
    return pris(z, { [A.ligne.prix(app.portee_ecriture(c), k)]: { valeur: n } });
  }
  const v = voisin(z.dataset.cle); if (!v) return;
  if (z.dataset.champV === "conso") { const n = A.lireNombre(z.value); return n === null ? dire(z, NOMBRE) : pris(z, fait(v, "kwh_an", n * 1000)); }
  if (z.dataset.champV === "paye") { const t = z.value.trim(), n = t ? A.lirePrix(t) : null; return t && n === null ? dire(z, TARIF) : pris(z, fait(v, "paye", n ?? (v.ajoute ? undefined : null))); }
  if (z.dataset.champV === "naf2") return pris(z, fait(v, "naf2", z.value));
  if (z.dataset.champV !== "nom") return;
  const t = z.value.trim(); 
  pris(z, fait(v, "nom", t || (v.ajoute ? Calculs.anonyme(v.nom) ? v.nom : sansNom() : null)));
}
function garderFacture(form) {
  const z = form.elements, v = voisin(papier.cle), r = z.date.validity.badInput ? { champ: "date", erreur: "Complète la date, par exemple 30/11/2026." } : Facture.saisir(papier, new Date().toLocaleDateString("sv-SE"));
  for (const i of $$("input", form)) i.setAttribute("aria-invalid", false);
  papier.sur = r.sur; if (r.erreur) { dire(z[r.champ], r.erreur); return z[r.champ].focus(); }
  const lu = papier.lu, accord_le = lu ? papier.f.date : papier.accord_le; if (lu && !accordPret(papier.f)) { papier.f.refus = "Il faut son accord écrit et sa date pour garder cette lecture."; return rafraichir(); }
  quitterPapier(); ecrire(fait(v, "facture", { ...r.facture, ...(accord_le ? { accord_le } : {}) }));
  /* La fin du contrat, si la facture la dit : proposée dans le formulaire du contrat, jamais gardée seule. */
  if (lu?.fin && !v.signe?.fin && !engage) { FICHE.contrat({ dataset: { cle: v.cle } }); engage.fin = lu.fin; engage.lu = true; } rafraichir();
}
function garderContrat(form) {
  const z = form.elements, { signature, fin, sorte, minimum } = engage, non = (champ, t) => { dire(z[champ], t); z[champ].focus(); };
  for (const i of $$("input", form)) i.setAttribute("aria-invalid", false);
  for (const k of ["signature", "fin"]) if (z[k].validity.badInput) return non(k, "Complète la date, par exemple 30/11/2026.");
  if (signature > jourAuj()) return non("signature", "Cette date est dans le futur."); if (signature && fin && fin <= signature) return non("fin", "La fin vient après la signature.");
  if (engage.f?.points && !accordPret(engage.f)) return non("accord_le", "Il faut son accord écrit et sa date pour garder ce fichier.");
  if (engage.f?.points?.length > 1 && engage.f.choix === undefined) { dire(z.signature, "Choisis son compteur."); z.signature.setAttribute("aria-invalid", false); return $('#c68 [role="radio"]').focus(); }
  const s = Contrat.lire({ ...luContrat(), signature, fin, sorte, ...(minimum ? { minimum: minimum === "oui" } : {}) }); if (!s) return non("signature", "Remplis au moins une ligne.");
  const v = voisin(engage.cle); engage = null; ecrire(fait(v, "contrat", s)); rafraichir();
}
function changerEtat(cle, etat) {
  const v = voisin(cle); if (!v || v.etat === etat) return;
  const id = A.ligne.choix(c.id, cle), avant = app.corrections.tout()[id], p = app.leProjet(c), { lignes, commun } = p ? Projets.choisir(app.projet, p, cle, etat, sur(v)) : { lignes: {}, commun: true };
  /* La réponse d'un voisin vaut pour tous les projets : l'écarter de la version de travail ne l'efface pas, le remettre la rend. */
  const enBase = v.ajoute ? app.commun(c)?.ajoutes[cle] : app.commun(c)?.choix[cle], garde = !p && Object.values(app.projets).some(x => x.centrale === c.id), vrai = !p && etat === "recruter" && enBase?.etat === "retire" && enBase.commun || etat, plus = garde && etat === "retire" && ["accord", "refus"].includes(v.reponse || v.etat) ? { commun: v.reponse || v.etat } : {};
  const convenu = convenuDe(v), fige = A.accorder(c.id, v, etat, convenu, v.paye_saisons && prixDe(v));
  ecrire({ ...lignes, ...fige, ...(!commun ? {} : v.ajoute ? ajoute(v, { etat: vrai, commun: undefined, ...plus }) : { [id]: { valeur: vrai === "recruter" ? null : { etat: vrai, qui: sur(v), ...plus } } }) }); if (!commun || plus.commun === "accord") return;
  /* Hors du cercle, il n'avait pas de prix. Son accord l'y fait entrer : son prix se fixe maintenant, comme pour les autres. L'écran se refait plus tard : on calcule ici. */
  if (v.etat === "loin" && etat === "accord") { const ici = app.centrales.find(x => x.id === c.id) || c, la = A.calculer(app.moteur, ici, app.par, app.faits, app.affinage(ici), app.prix, true, app.engages).rangs.find(r => r.cle === cle); if (la) ecrire(A.accorder(c.id, la, "accord", convenuDe(la), prixDe(la))); return; }
  /* Il n'était dans le cercle que par son accord : sans lui, il quitte la fiche. On le dit, avec de quoi revenir. */
  if (v.ajoute || !avant || voisin(cle) || app.centrales.find(x => x.id === c.id)?.voisins.some(([k]) => k === cle)) return;
  annulation = { lignes: { [id]: { valeur: avant.valeur }, ...Object.fromEntries(Object.keys(fige).map(k => [k, { valeur: convenu }])), ...Object.fromEntries(Object.keys(lignes).map(k => [k, { valeur: p.choix[cle] }])) }, texte: `${esc(sur(v))} sort du cercle de 2 km : seul son accord l'y gardait.` }; ouvert = null; rafraichir();
}
/* Toutes les corrections visibles sur cette fiche, avec de quoi les remettre. */
function revenir() {
  const avant = app.corrections.tout(), a = app.commun(c) || {}, ids = []; let voisins = 0;
  if (app.leProjet(c)) return effacer(Object.keys(avant).filter(id => new RegExp(`^[cpboeh]_${app.projet}_`).test(id) && avant[id].valeur !== null), avant, "Choix de ce projet effacés. Les accords et les vraies valeurs restent.");
  for (const k in a.choix) ids.push(A.ligne.choix(c.id, k)); for (const k in a.convenus) ids.push(A.ligne.convenu(c.id, k)); for (const k in a.ajoutes) ids.push(A.ligne.ajout(c.id, k)); for (const k in a.prix) ids.push(A.ligne.prix(app.portee_ecriture(c), k));
  if (a.cercle) ids.push(A.ligne.cercle(c.id)); if (a.optimum) ids.push(A.ligne.optimum(c.id));
  for (const k in app.implantations[c.id]) ids.push(A.ligne.implantation(c.id, k)); app.placer.oublier();
  for (const k of new Set([...(c.proches || c.voisins), ...(e.cercle?.voisins || [])].map(([k]) => k))) if (app.faits[k]) { voisins++; for (const champ in app.faits[k]) ids.push(A.ligne.fait(k, champ)); }
  effacer(ids, avant, `Retour à l'estimation de départ.${voisins ? ` Ce que tu savais de ${pluriel(voisins, "voisin", "voisins")} est aussi effacé pour les autres centrales.` : ""}`);
}
function effacer(ids, avant, texte) {
  const lignes = Object.fromEntries(ids.map(i => { const { le, ...ligne } = avant[i]; return [i, ligne]; }));
  ouvert = null; ecrire(Object.fromEntries(ids.map(i => [i, { valeur: null }]))); annulation = { lignes, texte }; rafraichir();
}
/* ---------- Les producteurs de la boucle ---------- */
let ajoutable = { ouvert: false, tout: false };
function direProducteurs() {
  const z = $("#boucle"); if (!z) return; const p = app.leProjet(c), b = p && app.affinage(c).boucle, dedans = e.producteurs || [{ id: c.id, nom: titre(c), kw: c.kw, total_kwh: e.total_kwh, euros: e.euros.prod, proprietaire: c.id }], ids = new Set([c.id, ...Object.keys(p?.producteurs || {})]);
  z.hidden = !placee(c); if (z.hidden) return; let choix = [];
  if (p && ajoutable.ouvert) {
    const x = app.contexte(), ps = b?.producteurs || [c], loin = v => Math.min(...ps.map(q => Math.hypot(q.x - v.x, q.y - v.y)));
    choix = app.centrales.filter(v => !ids.has(v.id) && placee(v)).map(v => ({ v, km: loin(v) })).filter(({ km }) => km <= (c.perimetre || 2) + 2).sort((a, b) => a.km - b.km).map(({ v, km }) => ({ id: v.id, nom: titre(v), commune: v.commune, kw: v.kw, km, raison: Implantation.refuser(ps, v, x) }));
  }
  remplacer(z, BoucleVue.html({ projet: !!p, producteurs: dedans, hors: b?.hors || [], absents: (b?.absents || []).map(id => ({ id, nom: app.nomDe(id) })), engagees: Object.fromEntries([...ids].map(id => [id, Boucle.engagee(id, app.projets, app.projet)])), choix, limite_kw: app.contexte().regles.perimetre.puissance_kw, ...ajoutable }));
}
/* Un producteur de plus ou de moins change le cercle, donc les voisins. */
function changerProducteur(id, v, texte) {
  const avant = app.leProjet(c).producteurs[id] || null; annulation = null; ouvert = null; ecrire(Projets.producteur(app.projet, id, v)); bpv.producteur = ""; bpv.qui = "";
  annulation = { lignes: Projets.producteur(app.projet, id, avant), texte }; rafraichir(); app.cadrer();
}
/* Une centrale tout juste créée depuis la boucle : elle y entre si le périmètre le permet. Annuler l'efface. */
function adopter(id) {
  const x = app.centrales.find(x => x.id === id), p = app.leProjet(c); if (!x || !p) return;
  const raison = Implantation.refuser(app.affinage(c).boucle?.producteurs || [c], x, app.contexte()), { efface } = A.supprimer(app.corrections.tout(), id); let lignes = efface;
  if (!raison) { changerProducteur(id, {}, ""); lignes = { ...annulation.lignes, ...efface }; }
  annulation = { lignes, texte: raison ? `Centrale « ${esc(titre(x))} » créée, mais hors de la boucle : ${esc(raison[0].toLowerCase() + raison.slice(1))}.` : `Centrale « ${esc(titre(x))} » créée et ajoutée à la boucle.` }; rafraichir();
}
const BOUCLE = {
  boucleOuvrir: () => { ajoutable = { ouvert: !ajoutable.ouvert, tout: false }; rafraichir(); }, boucleTout: () => { ajoutable.tout = true; rafraichir(); },
  boucleAjouter: b => { const x = app.centrales.find(x => x.id === b.dataset.cle); if (x) changerProducteur(x.id, {}, `${esc(titre(x))} ajoutée à la boucle.`); },
  boucleNeuve: () => app.placer.ajouterA({ id: c.id, projet: app.projet }),
  boucleRetirer: b => { const x = app.centrales.find(x => x.id === b.dataset.cle); changerProducteur(b.dataset.cle, null, `${x ? esc(titre(x)) : "Centrale"} retirée de la boucle.`); },
  boucleComplement: b => ecrireProducteur(b.dataset.de, { complement: b.dataset.v === "" ? undefined : +b.dataset.v }),
};
/* Les gestes du projet, avec de quoi revenir en arrière. */
const PROJET = {
  projetNeuf: () => saisirProjet({ neuf: true, nom: Projets.nomLibre(c.nom && !/^sans nom/i.test(titre(c)) ? titre(c) : `${c.commune} ${nb(c.kw)} kW`, app.projets), etape: "idee", note: "" }),
  projetGerer: () => { const { nom, etape, note, archive } = app.leProjet(c); saisirProjet({ nom, etape, note, archive, avant: { nom, etape, note } }); },
  projetFermer: () => { projetv = null; rafraichir(); $("#projet button")?.focus(); },
  projetDupliquer: () => { if (!garderProjet()) return; const p = app.leProjet(c), id = Projets.identifiant(), nom = Projets.nomLibre(p.nom, app.projets); ecrire(Projets.dupliquer(id, { ...p, archive: false }, nom)); changerProjet(id); annulation = { texte: `Copie ouverte : « ${esc(nom)} ». L'original ne bouge plus.` }; rafraichir(); },
  projetArchiver: () => { if (!garderProjet()) return; const p = app.leProjet(c), id = app.projet; ecrire(Projets.champ(id, "archive", !p.archive)); projetv = null; annulation = { lignes: Projets.champ(id, "archive", p.archive), texte: p.archive ? "Projet sorti des archives." : "Projet archivé." }; rafraichir(); },
  /* La saisie en cours est gardée d'abord : « Annuler » la rendra, et rouvrira le projet. */
  projetSupprimer: () => {
    if (projetv?.nom.trim()) garderProjet(); const id = app.projet, p = app.leProjet(c); if (!p) return;
    const { efface, remet } = Projets.supprimer(app.corrections.tout(), id), geste = { texte: `« ${p.nom} » supprimé.`, ecrit: efface, remet }; projetv = null; changerProjet(null); ecrire(efface); app.mesprojets.retenir(geste);
    annulation = { geste, projet: id, lignes: remet, texte: `Projet « ${esc(p.nom)} » supprimé. La centrale et ses voisins restent.` }; rafraichir(); $('[data-fiche="annuler"]')?.focus({ preventScroll: true });
  },
  projetRepere: () => ecrire(Projets.champ(app.projet, "repere", Projets.repere(e, jourAuj(), app.reglages))),
};
const FICHE = {
  deplier: b => { const id = b.dataset.v; deplies.has(id) ? deplies.delete(id) : deplies.add(id); rafraichir(); },
  /* Seule la courbe se redessine : rien à recalculer. */
  face: b => { face[b.dataset.quoi] = +b.dataset.v; const v = voisin(ouvert), z = $("#face"); if (!v || !z) return; enPlace(z, () => z.innerHTML = saFace(v)); $("#recruter").dernier = null; },
  /* Oui ou non à « Son contrat date-t-il de 2006 ou 2010 ? ». Vide : pas confirmé. */
  ancien: b => ecrire({ [A.ligne.implantation(b.dataset.de || c.id, "ancien")]: { valeur: b.dataset.v === "" ? null : +b.dataset.v } }),
  bpDuree: b => ecrire({ [A.ligne.bp(ecrireSur(c.id), "duree_ferme")]: { valeur: +b.dataset.v } }),
  prixFixer: b => { const v = voisin(b.dataset.cle); ecrire(A.accorder(c.id, v, "accord", convenuDe(v), prixDe(v))); },
  prixPropose: b => { const cle = b.dataset.cle; effacer([A.ligne.convenu(c.id, cle)], app.corrections.tout(), "Retour au prix proposé."); ouvert = cle; rafraichir(); },
  ...PROJET, ...BOUCLE, ...BATTERIE, bpEtude: () => { bpv.essai = { prix: 0, marche: 0 }; rafraichir(); $('#essai [data-f="essai-prix"]')?.focus({ preventScroll: true }); },
  web: b => { const v = voisin(b.dataset.cle); return app.dialogue.demander(trouves, v.cle, signal => app.sample(Assistant.consigneNom(v), { webSearch: true, signal }), r => Assistant.nettoyerNom(r.text, r.sources), rafraichir); },
  prepa: b => { const f = faitsAppel(voisin(b.dataset.cle)); return app.dialogue.demander(prepas, f, signal => app.sample.json(Preparation.consigne(f), { signal, cache: false }), r => Preparation.nettoyer(r, f), rafraichir); },
  prepaStop: b => prepas.get(faitsAppel(voisin(b.dataset.cle)))?.arret?.abort(), prepaFin: b => { prepas.delete(faitsAppel(voisin(b.dataset.cle))); rafraichir(); },
  webStop: b => trouves.get(b.dataset.cle)?.arret?.abort(),
  document: async () => { const [la, r] = [c, e]; enregistrer(Fiches.fichier(la, aujourdhui()), Fiches.pdf(la, r, app.moteur.journee(la, r.rangs), aujourdhui(), await logoPret)); },
  pourLui: async b => { const la = tous(), v = voisin(b.dataset.cle); enregistrer(Fiches.fichierVoisin(v, aujourdhui()), Fiches.voisin(la, v, aujourdhui(), await logoPret), "#pour-lui"); },
  bpPdf: async () => { const la = c, v = planifier(); enregistrer(PlanPdf.fichier(la, aujourdhui(), v.exemple), PlanPdf.pdf(la, v, aujourdhui(), await logoPret), "#bp-enregistre"); },
  bpcExcel: () => { const v = completer(), { d, hyp, tous, etude, effets, corrections, exemple } = v, nom = exemple ? "Centrale inventée, exemple" : titre(c); if (v.boucle) return enregistrer(PlanExcel.fichier(etude.nom, aujourdhui(), false), PlanExcel.classeur({ nom: etude.nom, centrales: v.centrales, cfg: app.finances, etude, effets: effets(), boucle: v.boucle, date: aujourdhui(), exemple: false }), "#bpc-enregistre"); enregistrer(PlanExcel.fichier(nom, aujourdhui(), exemple), PlanExcel.classeur({ nom, d, hyp, liste: tous, cfg: app.finances, etude, effets: effets(), corrections: { ...corrections.tous, ...corrections[c.id] }, date: aujourdhui(), exemple }), "#bpc-enregistre"); },
  bpcExemple: () => { bpv.inventee = !bpv.inventee; bpv.ouverts = []; rafraichir(); $("#bpc").scrollIntoView({ block: "start", behavior: calme.matches ? "auto" : "smooth" }); },
  bpcFait: b => { const [k, v] = b.dataset.neuve === undefined ? ["support", +b.dataset.support] : ["neuve", +b.dataset.neuve]; const vue = aRegler(); if (vue.exemple) { bpv.faits[k] = v; return rafraichir(); } ecrire({ [A.ligne.bp(vue.regler?.id || c.id, k)]: { valeur: v } }); },
  bpDepart: () => { const v = aRegler(), { portee, corrections, tous } = v.regler || v; effacer(tous.filter(r => !Plan.AILLEURS.includes(r.cle) && corrections[portee]?.[r.cle] !== undefined).map(r => A.ligne.bp(ecrireSur(portee), r.cle)), app.corrections.tout(), portee === "tous" ? "Réglages communs : retour aux valeurs de départ." : "Réglages : retour aux valeurs de départ."); },
  bpOuvrir: b => { const k = b.dataset.v; bpv.ouverts = bpv.ouverts.includes(k) ? bpv.ouverts.filter(x => x !== k) : [...bpv.ouverts, k]; rafraichir(); },
  /* Vers un autre onglet, jusqu'au champ à remplir : sa partie se déplie, le curseur s'y pose. */
  onglet: b => {
    const { v, z, groupe, de } = b.dataset, vise = de || (v === "parametres" && z ? c.id : ""), change = vise && vise !== (bpv.producteur || c.id); if (change) bpv.producteur = vise; if (groupe && !bpv.ouverts.includes(groupe)) bpv.ouverts = [...bpv.ouverts, groupe]; allerOnglet(v); if (change) direParametres();
    const champ = z && $(`#onglet-${v} [data-f="${z}"]`); if (!champ) return; const d = champ.closest("details"); if (d) d.open = true; champ.focus({ preventScroll: true }); champ.scrollIntoView({ block: "center" });
  },
  bpExemple: () => { bpv.exemple = !bpv.exemple; bpv.ouverts = ["dossier"]; rafraichir(); $("#bp").scrollIntoView({ block: "start", behavior: calme.matches ? "auto" : "smooth" }); },
  bpPortee: b => { bpv.portee = b.dataset.v; rafraichir(); }, bpVoisin: b => basculerVoisin(b.dataset.cle, true),
  situer: b => { const v = voisin(b.dataset.cle); if (v) app.placer.situer(c, { cle: v.cle, nom: sur(v) }, e.producteurs && app.affinage(c).boucle?.producteurs); },
  annexe: () => { annexe = !annexe; rafraichir(); }, autre: b => { neuf = Autres.saisie(app.autres.find(a => a.cle === b.dataset.cle)); ajout = true; rafraichir(); const z = $(`#ajout [name="conso"]`); z.focus(); z.scrollIntoView({ block: "center" }); },
  appels: () => enregistrer(Liste.fichier(c, aujourdhui()), Liste.csv(c, e.rangs, app.suivis)),
  optChercher: chercherOptimum, optPrendre: prendreOptimum, optQuitter: quitterOptimum, optExpliquer: expliquerOptimum, optTout: () => { opt.tout = true; rafraichir(); }, optGarder: () => { opt = null; rafraichir(); $("#optimum [data-fiche=optChercher]")?.focus({ preventScroll: true }); },
  optimiser: chercherCercle, cerclePrendre: prendreCercle, cercleGarder: () => { optim = null; rafraichir(); $("#recruter [data-fiche=optimiser]")?.focus({ preventScroll: true }); }, cercleDepart: cercleHabituel, cercleExpliquer: expliquerCercle,
  depart: revenir, annuler: () => { const { geste, projet, lignes } = annulation; ecrire(geste ? Projets.defaire(geste, app.corrections.tout()) : lignes); if (projet && app.projets[projet]) changerProjet(projet); }, tout: () => { tout = true; rafraichir(); },
  petits: b => { petits = b.getAttribute("aria-expanded") !== "true"; if (!petits) ouvert = null; rafraichir(); },
  laisses: b => { laissesVus = b.getAttribute("aria-expanded") !== "true"; if (!laissesVus) ouvert = null; rafraichir(); },
  chers: b => { chers = b.getAttribute("aria-expanded") !== "true"; if (!chers) ouvert = null; rafraichir(); },
  ajout: () => { ajout = !ajout; neuf = {}; rafraichir(); if (ajout) $('#ajout [name="nom"]').focus(); },
  facture: b => { const v = voisin(b.dataset.cle); if (papier) quitterPapier(); papier = { cle: v.cle, accord_le: v.facture?.accord_le, ...Facture.enTexte(v.facture) }; rafraichir(); $('#papier .champs:not(#lecture *) input')?.focus(); },
  lecture: () => { papier.f = { accord: false, date: papier.accord_le || "", refus: "" }; rafraichir(); $("#lecture input")?.focus(); }, lectureStop: () => lectures.get(papier)?.arret?.abort(),
  ordre: b => { parRue = !!b.dataset.v; rafraichir(); },
  sorte: b => { papier.sorte = b.dataset.v; rafraichir(); }, unite: b => { papier.unite = b.dataset.v; rafraichir(); }, sansPapier: () => { quitterPapier(); rafraichir(); },
  sansFacture: b => { const v = voisin(b.dataset.cle), [id] = Object.keys(fait(v, "facture", null)), { le, ...avant } = app.corrections.tout()[id]; ecrire(fait(v, "facture", v.ajoute ? undefined : null)); annulation = { lignes: { [id]: avant }, texte: "Facture retirée." }; rafraichir(); },
  contrat: b => { const v = voisin(b.dataset.cle), s = v.signe || {}; engage = { cle: v.cle, raccord: s.raccord || "", deja: s, signature: s.signature || "", fin: s.fin || "", sorte: s.sorte || "", minimum: s.minimum === undefined ? "" : s.minimum ? "oui" : "non" }; rafraichir(); $("#contrat input")?.focus(); },
  raccord: b => { engage.raccord = b.dataset.v; rafraichir(); }, fichierContrat: () => { engage.f = { accord: false, date: "", refus: "" }; rafraichir(); $("#c68 input")?.focus(); }, pointContrat: b => { choisirPoint(+b.dataset.v); rafraichir(); },
  prixContrat: b => { engage.sorte = b.dataset.v; rafraichir(); }, minimum: b => { engage.minimum = b.dataset.v; rafraichir(); }, fermerContrat: () => { engage = null; rafraichir(); },
  sansContrat: b => { const v = voisin(b.dataset.cle); garder(fait(v, "contrat", v.ajoute ? undefined : null), null, "Contrat retiré."); },
  coup: b => { const id = b.dataset.cle, s = Suivi.lire(app.suivis[id]), k = id.startsWith("c_") ? dossier()?.contacts[0] : null; coup = { id, issue: "", contact: s?.contact || k?.nom || "", tel: s?.tel || k?.tel || "", note: "", relance: "" }; rafraichir(); $('#coup [role="radio"]')?.focus(); },
  issue: b => { coup.issue = b.dataset.v; rafraichir(); }, relance: b => { coup.relance = b.dataset.v; rafraichir(); }, sansCoup: () => { coup = null; rafraichir(); },
  sansSuivi: b => { const id = A.ligne.suivi(b.dataset.cle), { le, ...avant } = app.corrections.tout()[id]; ecrire({ [id]: { valeur: null } }); annulation = { lignes: { [id]: avant }, texte: "Suivi effacé." }; rafraichir(); },
  confirmer: b => { const v = voisin(b.dataset.cle); ecrire(fait(v, "kwh_an", v.kwh_an)); },
  oublier: b => { const cle = b.dataset.cle, nomme = sur(voisin(cle)); effacer(Object.keys(app.faits[cle] || {}).map(k => A.ligne.fait(cle, k)), app.corrections.tout(), `${esc(nomme)} : retour à l'estimation.`); ouvert = cle; rafraichir(); },
  supprimer: b => effacer([A.ligne.ajout(c.id, b.dataset.cle)], app.corrections.tout(), "Voisin supprimé."),
};

/* ---------- Dessin ---------- */
function direGarde() {
  const n = $("#garde"); if (!n || !c) return;
  const etats = [app.garde.etat(c.id), app.corrections.bilan()], pire = ["volatil", "panne", "envoi", "copie", "visiteur", "navigateur", "attente", "ok"].find(x => etats.includes(x));
  n.textContent = pire === "ok" && !app.tri[c.id] && !e?.corrige && !c.origines ? "" : ENREGISTRE[pire];
}
const direRetour = () => remplacer($("#annulation"), annulation ? `<p class="depart" role="status"><span>${annulation.texte}</span>${annulation.lignes ? '<button class="lien" data-fiche="annuler" data-f="annuler">Annuler</button>' : ""}</p>` : "");
/* Chaque onglet garde sa hauteur de lecture tant que la fiche reste ouverte. */
function allerOnglet(v) {
  const d = $("#fiche .defile"); v = Onglets.lire(v); if (v === onglet) return;
  const perdu = $("#onglet-" + onglet).contains(document.activeElement);   // le bouton touché va se cacher : le clavier repart de l'onglet
  if (perdu) document.activeElement.blur(); if (!c) return;      // un prix de devis se lit dans son onglet. La saisie peut aussi apprendre que la centrale n'existe plus
  hauteurs[onglet] = d.scrollTop; onglet = v; $("#onglets").caler(v);
  for (const [k] of Onglets.NOMS) $("#onglet-" + k).hidden = k !== v;
  direComplet(); direParametres(); direBatteries(); d.scrollTop = hauteurs[v] || 0; rendreCourbe();
  if (perdu) $("#o-" + v).focus({ preventScroll: true });
}
/* « Chercher un meilleur cercle » : la proposition ne vaut que tant que rien n'a bougé. */
let optim = null;
const reperesBoucle = () => JSON.stringify([c.id, c.x, c.y, app.projet, app.dialogue.version(), app.prix]);
const accordsIci = () => new Set(Object.entries((a => ({ ...a.choix, ...a.ajoutes }))(A.lireAffinage(app.affinage(c)))).filter(([, v]) => v.etat === "accord").map(([k]) => k));
const avecCercle = (cercle, detail) => A.calculer(app.moteur, c, app.par, app.faits, { ...app.affinage(c), cercle }, app.prix, detail, app.engages);
/* Un optimum pris ne connaît que les voisins de son cercle : tant qu'il est là, le cercle ne bouge pas. */
function boucle() {
  if (e.optimum || !seule()) return "";
  if (e.cercle) return Classeur.optimiser({ etat: "pris" });
  if (c.perimetre || c.commune_seule || !placee(c) || !e.rangs.length && !e.si_garde && !e.cercle_perdu) return "";
  return Classeur.optimiser(optim?.cle === reperesBoucle() ? optim : { etat: "propose", perdu: e.cercle_perdu });
}
function chercherCercle() {
  const cle = reperesBoucle(), centrale = c; optim = { cle, etat: "attente" }; rafraichir();
  /* Une image pour afficher l'attente : le calcul peut prendre quelques secondes. */
  requestAnimationFrame(() => setTimeout(() => {
    if (c !== centrale || optim?.cle !== cle) return;
    const min = app.gain_cercle_min, juger = voisins => { const g = avecCercle({ x: 0, y: 0, m: [0, 0], de: [c.x, c.y], voisins }, false).cas.map(x => x.euros.prod?.[1]); return g[0] === undefined ? null : [g[0], g[1] ?? g[0]]; };
    if (!juger(c.voisins)) optim = { cle, etat: "inconnu" };
    else {
      const r = Implantation.optimiser(c, app.contexte(c.id), accordsIci(), juger, min, A.consommations(app.faits));
      if (!r) optim = { cle, etat: "rien", min };
      else {
        const choix = { x: r.x, y: r.y, m: r.m, de: r.de, voisins: r.voisins }, apres = avecCercle(choix, false), deux = e.cas.length > 1, complement = deux && !(Math.max(0, r.gain[0]) >= Math.max(0, r.avant[0]) + min), i = complement ? 1 : 0, avant = e.cas[i], neuf = apres.cas[i];
        /* Au-dessus de 500 kW, un cercle peut gagner dans un cas et perdre dans l'autre : les deux se lisent. */
        const gains = deux ? e.cas.map((x, k) => ({ nom: x.quoi === "perdu" ? "Gain, sans complément" : "Gain, si son complément est gardé", avant: euro(x.euros.prod[1]), apres: euro(apres.cas[k].euros.prod[1]) })) : [{ nom: "Gain du producteur", avant: euro(avant.euros.prod[1]), apres: euro(neuf.euros.prod[1]) }];
        const nomDe = l => l.sort((a, b) => b.kwh_an - a.kwh_an).map(sur), cles = x => new Set(x.gardes.map(v => v.cle)), la = cles(avant), ici = cles(neuf);
        optim = { cle, etat: "mieux", claude: !!app.sample && !!app.limites?.tools, complement, choix, partage: deux && (r.gain[0] - r.avant[0]) * (r.gain[1] - r.avant[1]) < 0, entrent: nomDe(neuf.gardes.filter(v => !la.has(v.cle))), sortent: nomDe(avant.gardes.filter(v => !ici.has(v.cle))),
          lignes: [...gains, { nom: "Énergie partagée", avant: `${nb(avant.total_kwh / 1000)} MWh`, apres: `${nb(neuf.total_kwh / 1000)} MWh` }, { nom: "Voisins à recruter", avant: nb(avant.nombre), apres: nb(neuf.nombre) }] };
      }
    }
    rafraichir(); $("#recruter [data-fiche=cerclePrendre]")?.focus({ preventScroll: true });
  }, 0));
}
/* L'app a calculé, Claude commente : il reçoit les lignes affichées, et ne peut citer que leurs chiffres. */
function expliquerCercle() {
  const o = optim; if (o?.etat !== "mieux") return; const noms = l => l.length ? `${l.slice(0, 5).join(", ")}${l.length > 5 ? ` et ${l.length - 5} autres` : ""}` : "personne";
  app.dialogue.expliquer(c.id, "Ce nouveau cercle vaut-il le coup ?", `Proposition de l'app, pas encore prise : déplacer le cercle de 2 km. Les faits ci-dessus décrivent le cercle actuel. Chiffres estimés.\n${o.lignes.map(l => `- ${l.nom} : ${l.avant} devient ${l.apres}`).join("\n")}\n- Entrent : ${noms(o.entrent)}\n- Sortent : ${noms(o.sortent)}\n${o.partage ? "Le nouveau cercle gagne dans un cas et perd dans l'autre.\n" : ""}Dis en trois points courts ce qu'on gagne, ce qu'on perd et quoi vérifier avant de décider. Les outils simulent sur le cercle actuel, pas sur le nouveau.`);
  allerOnglet("centrale"); $("#avis")?.scrollIntoView({ block: "start", behavior: calme.matches ? "auto" : "smooth" });
}
function prendreCercle() {
  const id = A.ligne.cercle(app.portee_ecriture(c)), choix = optim.choix; optim = null; ecrire({ [id]: { valeur: choix } });
  annulation = { lignes: { [id]: { valeur: null } }, texte: "Cercle déplacé." }; ouvert = null; rafraichir();
}
function cercleHabituel() {
  const id = A.ligne.cercle(app.portee_ecriture(c)), choix = e.cercle; ecrire({ [id]: { valeur: null } });
  annulation = { lignes: { [id]: { valeur: choix } }, texte: "Retour au cercle habituel." }; optim = null; rafraichir();
}

/* ---------- L'optimum : optimum.js cherche, optimum-vue.js dessine. La proposition tombe dès qu'un chiffre change. ---------- */
let opt = null;
const nomOptimum = cle => { const v = voisin(cle); return v ? sur(v) : "Voisin sorti du calcul"; }, sansOptimum = (garde = false) => {
  const { optimum, ...a } = app.affinage(c) || {}, { acc, ...prix } = a.prix || {}, dit = (p, r = {}) => garde && p.plancher.complement && r.complement === undefined ? { ...r, complement: 1 } : r;
  const boucle = a.boucle && { ...a.boucle, reglages: Object.fromEntries(a.boucle.producteurs.map(p => [p.id, dit(p, a.boucle.reglages?.[p.id])])) };
  return A.calculer(app.moteur, c, app.par, app.faits, { ...a, ...(boucle ? { boucle } : {}), prix: dit(c, prix) }, app.prix, false, app.engages);
};
function direOptimum() {
  const z = $("#optimum"); if (!z) return; z.hidden = !app.seuils || !e; if (z.hidden) return;
  const x = Optimum.lireSeuils(app.seuils, e.prix_donnes), ici = opt?.cle === reperesBoucle() ? opt : null, p = e.optimum;
  remplacer(z, OptimumVue.html(ici ? { ...ici, seuils: x, plusieurs: !seule(), manquant: sansPrix(), crete: !!c.crete_inconnue, deja: !!p, claude: !!app.sample && !!app.limites?.tools } : p ? { etat: "pris", plusieurs: !seule(), pris: { nombre: e.nombre, commun: e.prix_donnes.acc !== undefined, alerte: Optimum.tenir(e, x) } } : { etat: "propose" }, nomOptimum));
}
function chercherOptimum() {
  const cle = reperesBoucle(), centrale = c; opt = { cle, etat: "attente" }; rafraichir();
  requestAnimationFrame(() => setTimeout(() => {
    if (c !== centrale || opt?.cle !== cle) return;
    const chercher = x => Optimum.chercher(app.moteur, c, x, app.prix, app.seuils, e), r = chercher(sansOptimum());
    /* Au-dessus de 500 kW, tant que la réponse manque : ce que donnerait le complément gardé. */
    const g = e.cas.length > 1 ? chercher(sansOptimum(true)) : null, tete = r.groupe?.[0];
    opt = { cle, r, etat: r.etat === "trouve" && Optimum.pareil(r) ? "pareil" : r.etat, garde: g?.etat === "trouve" ? { kwh: g.total_kwh, nombre: g.groupe.length, ...versGarde() } : null, seul: tete && r.groupe.length > 1 && tete.recu_kwh >= app.dependance * r.total_kwh ? { cle: tete.cle, part: tete.recu_kwh / r.total_kwh } : null };
    rafraichir(); const z = $("#optimum [data-fiche=optPrendre]"); z?.focus({ preventScroll: true }); $("#optimum").scrollIntoView({ block: "start", behavior: calme.matches ? "auto" : "smooth" });
    if (opt.etat === "trouve" && app.sample && app.limites?.tools) expliquerOptimum();
  }, 0));
}
/* L'app a calculé, Claude propose : il reçoit le résultat, et ne peut citer que ces chiffres. */
function expliquerOptimum() {
  if (opt?.etat !== "trouve") return;
  app.dialogue.expliquer(c.id, "Que penses-tu de cet optimum ?", `${Optimum.faits(opt.r, v => sur(v), Optimum.lireSeuils(app.seuils, e.prix_donnes))}\nPropose cet optimum en quatre points courts : qui recruter d'abord et à quel prix, quelle clé de répartition et pourquoi, ce qui joue contre, quoi vérifier avant de décider.`);
}
function prendreOptimum() {
  if (opt?.etat !== "trouve") return; const ou = app.portee_ecriture(c), id = A.ligne.optimum(ou), commun = A.ligne.prix(ou, "acc"), acc = e.prix_donnes.acc, avant = e.optimum, choix = Optimum.choix(opt.r); opt = null;
  ecrire({ [id]: { valeur: choix }, ...(acc === undefined ? {} : { [commun]: { valeur: null } }) });
  annulation = { lignes: { [id]: { valeur: avant }, ...(acc === undefined ? {} : { [commun]: { valeur: acc } }) }, texte: "Optimum pris." }; ouvert = null; rafraichir();
}
function quitterOptimum() {
  const id = A.ligne.optimum(app.portee_ecriture(c)), avant = e.optimum; opt = null; ecrire({ [id]: { valeur: null } });
  annulation = { lignes: { [id]: { valeur: avant } }, texte: "Retour au calcul habituel." }; ouvert = null; rafraichir();
}

function rafraichir() {
  if (!c) return; $("#titre h2").textContent = titre(c); $("#titre h2").classList.toggle("long", titre(c).length > 28);
  direRetour(); $("#bref").hidden = $("#projet").hidden = !app.moteur; if (!app.moteur) return remplacer($("#verdict"), `<p class="cap" role="status">${app.panne ? "Calcul indisponible : vérifie ta connexion, puis recharge la page." : "Calcul en cours…"}</p>`);
  e = A.calculer(app.moteur, c, app.par, app.faits, app.affinage(c), app.prix, true, app.engages); fragiles = A.dependance(app.moteur, c, e, app.dependance); if (!app.leProjet(c)) app.resultat(c, e);      // la liste et la carte gardent la version de travail
  direProjet(); direProducteurs(); remplacer($("#bref"), Onglets.bref(e)); remplacer($("#verdict"), verdict()); direOptimum(); remplacer($("#recruter"), recruter()); remplacer($("#producteur"), producteur()); remplacer($("#bp"), Plan.html(planifier())); direComplet(); direParametres(); const m = $("#mesure"), q = m && cibleCentrale(); if (m) remplacer(m, releve.html(q) || `<p class="gestes">${releve.bouton(q.cle, "J'ai sa courbe de production")}</p>`);
  $("#recruter").hidden = $("#bp").hidden = $("#jour-type").hidden = $("#producteur").hidden = false;
  direGarde(); direAnalyse(); direContacts(); tracer();
  retenir(); direBatteries();
}
/* Les premiers chiffres d'un projet, une fois tout le reste à jour : le calcul est refait ici, celui de l'écran peut dater d'avant la base. */
let retenue = 0;
function retenir() {
  retenue ||= setTimeout(() => {
    retenue = 0; const p = c && app.moteur && app.leProjet(c); if (!p || p.repere) return;
    const la = app.centrales.find(x => x.id === c.id) || c;      // corrigée ailleurs, elle n'arrive dans la fiche qu'à l'image suivante
    const frais = A.calculer(app.moteur, la, app.par, app.faits, app.affinage(la), app.prix, true, app.engages), l = Projets.premier(app.projet, p, frais, jourAuj(), app.reglages, app.corrections.etat(""));
    if (Object.keys(l).length) app.corrections.ecrire(l);
  }, 0);
}
/* garder : la même fiche se redessine, parce que la centrale a été corrigée. La saisie en cours et les parties dépliées restent. */
function ouvrir(centrale, garder) {
  const ouverts = garder ? $$("#contenu details[open]").map(d => "#" + d.id) : [];
  enPlace($("#contenu"), () => { remplir(centrale, garder); for (const d of ouverts) $(d).open = true; });
}
function remplir(centrale, garder) {
  if (centrale.id !== c?.id) { optim = opt = null; ajoutable = { ouvert: false, tout: false }; }
  c = centrale; e = null; profil = null; if (!garder) { deplies.clear(); annulation = null; ouvert = null; tout = petits = chers = laissesVus = ajout = annexe = false; neuf = {}; if (papier) quitterPapier(); engage = coup = projetv = null; bpv = bpNeuf(); batv = batNeuf(); releve.oublier(); onglet = "centrale"; hauteurs = {}; }
  $("#titre").innerHTML = `<button class="rond" data-act="fermer" aria-label="Revenir au choix de la centrale">${ico("retour", "width:16px")}</button><div><h2 tabindex="-1"${titre(c).length > 28 ? ' class="long"' : ""}>${esc(titre(c))}</h2><p class="cap">${esc(c.commune)}, ${nb(c.kw)} kW${placee(c) ? Calculs.probablePlace(c) ? ", position probable" : "" : ", à localiser"}</p></div>`;
  const avis = c.alertes.map(a => a[0].toUpperCase() + a.slice(1) + "."), reste = app.placer.reste();
  const quoi = app.placer.recent(c.id), remise = quoi === "depart" ? `<div class="pan place" role="status"><h3>Position de départ remise</h3><div class="gestes"><button class="pilule" data-act="placer-retour">Annuler</button></div></div>` : "";
  const place = remise + (!placee(c) ? `<div class="avis place">${ico("triangle")}<div><b>Position inconnue.</b> Le calcul part du centre de la commune : les voisins sont sans doute faux.<div class="gestes"><button class="pilule pleine" data-act="placer" data-centrale="${c.id}">Placer sur la photo</button></div></div></div>`
    : quoi === "ajout" ? `<div class="pan place" role="status"><h3>Centrale ajoutée</h3><p class="cap">Production, contrat et prix sont estimés. Corrige-les dans Analyse et Paramètres.</p><div class="gestes"><button class="pilule" data-act="placer-retour">Annuler</button></div></div>`
    : quoi === "place" ? `<div class="pan place" role="status"><h3>Position confirmée par toi</h3><p class="cap">Les voisins et le verdict sont recalculés d'ici.</p><div class="gestes">${reste ? `<button class="pilule pleine" data-act="placer-suivante">Centrale suivante</button>` : ""}<button class="pilule" data-act="placer-retour">Annuler</button></div>${reste ? `<p class="cap">Encore ${nb(reste)} à placer, les plus puissantes d'abord.</p>` : ""}</div>` : "");
  const der = Object.entries(c.derogations).filter(([, d]) => d).map(([k, d]) => `${nb(d.partage_kwh / 1000)} MWh à ${k} km`).join(", "), T = (t, v) => `<div><dt>${t}</dt><dd>${v}</dd></div>`;
  $("#contenu").innerHTML = `<div id="projet-p"></div>` + place + Onglets.panneaux({
prix: `<div class="pan" id="bpc" hidden></div><div class="pan" id="bp" hidden></div><div class="bat" id="bat-bp" hidden></div>`,
parametres: `${["cles", "operation", "prix", "centrale", "reglages"].map(k => `<div class="pan" id="r-${k}" hidden></div>`).join("")}<div class="bat" id="bat-parametres" hidden></div>`,
centrale: `<div class="pan" id="verdict"></div>${avis.length ? `<div class="avis">${ico("triangle")}<div>${avis.map(esc).join("<br>")}</div></div>` : ""}
<div class="suivi"><span class="cap" id="t-etat">Mon choix</span><div class="seg" id="etat" role="radiogroup" aria-labelledby="t-etat"></div></div>
<div class="pan" id="boucle" hidden></div>
<div class="pan" id="optimum" hidden></div>
<div class="pan" id="avis" aria-live="polite" hidden></div>
<div class="pan" id="producteur" hidden></div>
<details class="pan" id="contacts" hidden><summary>Contacts du producteur</summary><div></div></details>
<div class="pan"><h3>La centrale</h3><dl class="faits">${T("Production", `${nb(c.kwh_an / 1000)} MWh par an, ${production(c)}`)}${c.kwc ? T("Puissance crête", `${nb(c.kwc)} kWc${c.origines?.kwc ? ", confirmée par toi" : ", d'après son appel d'offres"}`) : ""}${c.dedie_kw && !c.crete_inconnue ? T("Part dédiée", `${nb(c.dedie_kw)} kWc, ${nb(c.dedie_kwh / 1000)} MWh par an. ${c.fin_loi ? "Le reste se vend au marché" : "Le reste garde son contrat"}`) : ""}${c.exploitant && !c.nom && !c.proprietaire ? T("Exploitant probable", `${esc(c.exploitant.nom)}${c.exploitant.mere ? `, société de ${esc(c.exploitant.mere)}` : ""}. ${esc(c.exploitant.preuve)}. À vérifier`) : ""}${T("Position", c.deplacee ? "Confirmée par toi" : Calculs.probablePlace(c) ? `Probable : ${esc(c.preuve)}. À confirmer` : c.localisation[0].toUpperCase() + c.localisation.slice(1))}${T("Confiance du départ", c.partage_kwh === null ? "Calcul en cours" : `${c.confiance}, ${MOTS[c.confiance]}`)}${T(c.origines?.contrat || c.fin_loi ? "Contrat, confirmé par toi" : "Contrat supposé", esc(c.contrat))}${T("ACC avec ce contrat", esc(c.acc[0].toUpperCase() + c.acc.slice(1)))}${T("Mise en service", c.date_service ? datee(c.date_service) + (c.origines?.date_service ? ", confirmée par toi" : "") : "Inconnue")}${Calculs.finContrat(c) ? c.fin_loi ? T("Fin du contrat", `${datee(c.fin_loi)}, loi de finances 2027`) : T("Fin du contrat, estimée", `Vers ${Calculs.finContrat(c)}`) : ""}${der ? T("Avec dérogation", `${der}, contre ${nb(c.partage_kwh / 1000)} à 2 km. Sans tenir compte des prix`) : c.perimetre ? T("Périmètre", `${c.perimetre} km, ${c.sdis ? `sans dérogation si ${esc((tous().sdis || c.sdis).nom)} participe` : "sur dérogation du ministère"}`) : c.a_recalculer ? T("Avec dérogation, 10 ou 20 km", "À essayer sur la carte") : ""}</dl>${placee(c) ? `<p class="liens"><button class="lien" data-act="placer" data-centrale="${c.id}">${Calculs.probablePlace(c) ? "Vérifier sa position" : "Corriger sa position"}</button>${c.ajoutee ? `<button class="lien" data-act="supprimer" data-centrale="${c.id}">Supprimer cette centrale</button>` : ""}${c.deplacee ? `<button class="lien" data-act="placer-depart" data-centrale="${c.id}">Revenir à la position de départ</button>` : ""}<a class="lien" target="_blank" rel="noopener" href="https://cartes.gouv.fr/explorer-les-cartes/?c=${c.lon},${c.lat}&l=ORTHOIMAGERY.ORTHOPHOTOS$GEOPORTAIL:OGC:WMTS(1;1;1;0)&permalink=yes&z=18">Voir la photo aérienne IGN</a><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${c.lat},${c.lon}">Ouvrir dans Google Maps</a></p>` : ""}</div>
<details class="pan" id="corriger">${corriger()}</details>
<div class="pan" id="jour-type" hidden><h3>Une journée type</h3><div class="choix"><div class="seg" id="saison" role="radiogroup" aria-label="Saison"></div><div class="seg" id="jour" role="radiogroup" aria-label="Jour"></div></div><svg id="graphe" role="img" aria-label="Production de la centrale et consommation des voisins gardés sur une journée"></svg><div class="leg" id="leg"></div><p class="cap" style="margin-top:8px">Calcul sur <span id="courbes">des courbes types</span>.</p></div><div class="bat" id="bat-analyse" hidden></div>`,
recruter: `<div class="pan" id="recruter" hidden></div><div class="bat" id="bat-prospect" hidden></div>` }, onglet);
  segments($("#onglets"), Onglets.NOMS, onglet, allerOnglet, { role: "tab", etat: "aria-selected", plus: k => ` id="o-${k}" aria-controls="onglet-${k}"` });
  segments($("#etat"), [["etude", "À étudier"], ["retenue", "Retenue"], ["ecartee", "Écartée"]], app.tri[c.id] || "etude", v => app.garde.choisir(c.id, v));
  segments($("#saison"), [[0, "Hiver"], [1, "Print."], [2, "Été"], [3, "Aut."]], saison, v => { saison = +v; tracer(); });
  segments($("#jour"), [[0, "Semaine"], [1, "Week-end"]], jour, v => { jour = +v; tracer(); });
  direGarde(); direContacts(); rafraichir();
}
/* ---------- Le projet ouvert ---------- */
function direProjet() {
  const p = app.leProjet(c), ecart = p && Projets.ecart(p.repere, e), l = Object.entries(app.projets).filter(([id, x]) => x.centrale === c.id && (!x.archive || id === app.projet)).map(([id, x]) => ({ id, ...x })).sort((a, b) => a.nom.localeCompare(b.nom, "fr", { numeric: true }));
  if (projetv && !projetv.neuf && !p) projetv = null;      // le projet n'existe plus, ou un autre appareil l'a changé de centrale
  remplacer($("#projet"), Classeur.ligne(l, p && app.projet)); remplacer($("#projet-p"), (projetv ? Classeur.saisie(projetv) : "") + (ecart ? Classeur.ecart(p.repere, ecart, Projets.memesPrix(p.repere, app.reglages)) : ""));
}
function changerProjet(id) { if (projetv && !projetv.neuf && !garderProjet()) return; app.projet = id || null; projetv = annulation = ouvert = coup = engage = null; if (papier) quitterPapier(); releve.oublier(); bpv = bpNeuf(); batv = batNeuf(); rafraichir(); app.redessiner(); }
function saisirProjet(v) { projetv = v; rafraichir(); $("#fiche .defile").scrollTop = 0; const z = $('#projet-f [name="nom"]'); z.focus({ preventScroll: true }); if (v.neuf) z.select(); }
/* Rend faux si le nom ne va pas : la saisie reste alors ouverte. */
function garderProjet() {
  const v = projetv; if (!v) return true; const nom = v.nom.trim(), autres = Object.entries(app.projets).filter(([id]) => v.neuf || id !== app.projet).map(([, p]) => p.nom), erreur = !nom ? "Donne un nom à ce projet." : autres.includes(nom) ? "Ce nom est déjà pris par un autre projet." : "";
  if (erreur) { v.erreur = erreur; rafraichir(); $('#projet-f [name="nom"]').focus(); return false; }
  if (!v.neuf) { projetv = null; const l = Projets.changements(app.projet, v.avant, v); if (Object.keys(l).length) ecrire(l); rafraichir(); return true; }
  const id = Projets.identifiant();
  ecrire({ ...Projets.creer(id, { nom, centrale: c.id, zone: app.zoneOuverte }, app.commun(c), app.plan(c)[c.id], Projets.repere(e, jourAuj(), app.reglages), app.taillesDe(c)), ...Projets.champ(id, "etape", v.etape), ...(v.note.trim() ? Projets.champ(id, "note", v.note.trim()) : {}) }); app.projet = id; projetv = null; rafraichir(); return true;
}
function basculerVoisin(cle, montrer) {
  if (montrer) allerOnglet("recruter");
  ouvert = ouvert === cle && !montrer ? null : cle; rafraichir(); app.redessiner();
  if (montrer) $(`[data-voisin="${CSS.escape(cle)}"]`)?.scrollIntoView({ block: "center", behavior: calme.matches ? "auto" : "smooth" });
}

/* ---------- Analyse par Claude : à la demande, sur les chiffres affichés ---------- */
const analyses = new Map();   // une analyse vaut pour des faits précis : si une correction change, elle disparaît
const faitsLus = () => Analyse.faits({ ...A.vue(c, e, app.portee, fragiles), bp: resumeBp() });
function resumeBp() {
  const { manque, etude: x } = planifier(); if (manque.length || !x) return undefined;
  return { duree: x.duree, voisins: x.voisins.length, gain_an: x.gain_an, cumul: x.cumul, minimum: x.minimum, plancher: x.plancher, prix: x.prix, plafond: x.plafond, bascules: x.bascules.slice(0, 3).map(b => b.nom) };
}
function direAnalyse() {
  const el = $("#avis"); if (!el || !c || !e) return; el.hidden = !app.sample; if (!app.sample) return;
  const a = analyses.get(faitsLus()), bouton = (act, t) => `<button class="pilule" data-act="${act}" data-f="${act}">${t}</button>`;
  const { bloc } = app.dialogue, { points } = Schemas;
  remplacer(el, "<h3>Analyse par Claude</h3>" + (!a ? `<p class="cap">Compte dans ton forfait Claude.</p>${bouton("analyser", "Analyser cette centrale")}`
    : a.arret ? `<p>Claude lit la fiche…</p>${bouton("arreter", "Arrêter")}`
    : a.erreur ? `<p>${a.erreur}</p>${a.ferme ? "" : bouton("analyser", "Réessayer")}`
    : `<p class="resume">${esc(a.resume || "Résumé retiré : il citait un chiffre absent de la fiche.")}</p>${e.rangs.length ? `<h4>Énergie ajoutée par chaque voisin</h4>${Schemas.escalier(e.rangs.map(r => ({ nom: sur(r), ajout_kwh: r.ajout_kwh, cumul_kwh: r.cumul_kwh, origine: r.source })), e.total_kwh)}` : ""}<div class="deux-points">${points("Pour", a.pour, "plus")}${points("Contre", a.contre, "moins")}</div>${points("À vérifier avant d'y aller", a.questions, "coches")}<p class="cap">Texte de Claude, à relire. Graphique de l'app.${a.retires ? ` ${a.retires === 1 ? "Une phrase retirée" : a.retires + " phrases retirées"} : chiffre absent de la fiche.` : ""}</p>`) + bloc(c.id, "Et si le premier voisin refuse ?"));
}
const analyser = () => { const faits = faitsLus(); return app.dialogue.demander(analyses, faits, signal => app.sample.json(Analyse.consigne(faits), { signal }), r => Analyse.nettoyer(r, faits), direAnalyse); };

/* ---------- Contacts du producteur, lus dans la base, et premier message ---------- */
const messages = new Map(), dossier = () => app.dossiers?.[c.id];
const cleMessage = i => Contacts.cle(c.id, dossier().contacts[i]) + (c.perimetre ? `|${c.perimetre}${c.sdis ? "s" : ""}` : "");
function direContacts() {
  const boite = $("#contacts"); if (!boite || !c) return;
  const el = boite.lastElementChild, d = dossier(); boite.hidden = !d && !((Object.keys(app.dossiers || {}).length || app.coupeContacts) && app.tri[c.id] === "retenue"); if (boite.hidden) return;
  const bouton = (act, i, t) => `<button class="pilule" data-act="${act}" data-contact="${i}" data-f="${act}-${i}">${t}</button>`;
  const source = (url, t) => url ? `<a class="lien" target="_blank" rel="noopener" href="${esc(url)}">${t}</a>` : "";
  const brouillon = (k, i) => { if (!app.sample || !e) return ""; const m = messages.get(cleMessage(i));
    return !m ? bouton("rediger", i, k.mail ? "Préparer un e-mail" : "Préparer l'appel") : m.arret ? `<p class="cap" role="status">Claude rédige…</p>${bouton("arreterMessage", i, "Arrêter")}` : m.erreur ? `<p>${m.erreur}</p>${m.ferme ? "" : bouton("rediger", i, "Réessayer")}`
      : `<label class="cap">Objet<input class="brouillon" data-champ="objet" data-contact="${i}" data-f="objet-${i}" value="${esc(m.objet)}"></label><label class="cap">Texte<textarea class="brouillon" data-champ="texte" data-contact="${i}" data-f="texte-${i}" rows="12">${esc(m.texte)}</textarea></label><div class="choix" style="margin:12px 0 0">${bouton("copier", i, "Copier")}${bouton("rediger", i, "Refaire")}</div><p class="cap">Rédigé par Claude, à relire. Rien n'est envoyé ni enregistré : copie-le avant de fermer la page.${m.retires ? ` ${m.retires === 1 ? "Une phrase retirée" : m.retires + " phrases retirées"} : chiffre absent de la fiche, promesse ou affirmation non vérifiée.` : ""}</p>${m.echec ? `<p role="status">${m.echec}</p>` : ""}`; };
  remplacer(el, !d ? `<p class="cap">${app.coupeContacts ? "Contacts injoignables. Recharge la page." : "Pas encore cherchés. Demande-les à Claude dans la session du projet."}</p>`
    : `<p class="resume">${esc(Contacts.proprietaire(d))}</p>${d.preuves.length ? `<ul>${d.preuves.map(p => `<li>${esc(p.texte)} ${source(p.url, "Voir")}</li>`).join("")}</ul>` : ""}${d.contacts.map((k, i) => `<div class="contact"><h4>${esc(k.nom)}</h4><p class="cap">${esc([k.fonction, k.role].filter(Boolean).join(", "))}</p>
${k.tel ? `<p><a class="lien nb" href="tel:${k.tel.replace(/[ .]/g, "")}">${esc(k.tel)}</a></p>` : ""}${k.mail ? `<p><a class="lien" href="mailto:${esc(k.mail)}">${esc(k.mail)}</a></p>` : ""}${k.adresse ? `<p>${esc(k.adresse)}</p>` : ""}
<p class="cap">Source : ${esc(k.source)} (${k.vu.split("-").reverse().join("/")}). ${source(k.url, "Voir")}</p><div class="message">${brouillon(k, i)}</div></div>`).join("")}${d.ecartes ? `<p class="cap" style="margin-top:12px">Informations écartées, source ou format incomplet : ${d.ecartes}.</p>` : ""}`);
}
const rediger = b => {
  const i = +b.dataset.contact, d = dossier(), k = d.contacts[i], v = A.vue(c, e, null, fragiles);
  if (messages.get(cleMessage(i))?.modifie && !b.dataset.sur) { b.dataset.sur = 1; b.textContent = "Remplacer mon texte ?"; return; }
  return app.dialogue.demander(messages, cleMessage(i), signal => app.sample.json(Contacts.consigne(v, d, k), { signal, cache: false }), r => Contacts.nettoyer(r, v, d, k), direContacts);
};
async function copier(b) {
  const m = messages.get(cleMessage(+b.dataset.contact)), zone = $(`textarea[data-contact="${b.dataset.contact}"]`);
  try { await navigator.clipboard.writeText(`${m.objet}\n\n${m.texte}`); b.textContent = "Copié"; }
  catch { zone.focus(); zone.select(); b.textContent = "Sélectionné, à copier"; }
}

/* ---------- Courbe : passe d'une saison à l'autre en se déformant ---------- */
let profil = null, curseur = null, depart = null; const melange = new Ressort(1);
function tracer() {
  if (!e || !$("#graphe")) return; $("#courbes").textContent = Calculs.courbes({ ...c, rangs: e.rangs }); const d = app.moteur.journee(tous(), e.rangs);
  const p = d.p[saison][jour], s = d.s[saison][jour], haut = Math.max(1, ...d.p.flat(2)), voisins = Math.max(0, ...d.s.flat(2));
  // Échelle commune à toutes les saisons ; des voisins très gros sortent du cadre plutôt que d'écraser la production
  const cible = { p, s, m: Math.min(Math.max(haut, voisins), haut * 1.5) * 1.08, deborde: voisins > haut * 1.5 };
  if (!profil || calme.matches) { profil = cible; depart = null; return rendreCourbe(); }
  depart = actuel(); profil = cible; melange.poser(0); melange.vers(1, { r: .45 }); animer(dt => { const a = melange.pas(dt, .002); rendreCourbe(); return a; });
}
const actuel = () => { if (!depart || melange.x >= 1) return profil; const t = melange.x, f = k => profil[k].map((v, i) => depart[k][i] + (v - depart[k][i]) * t); return { p: f("p"), s: f("s"), m: profil.m, deborde: profil.deborde }; };
function rendreCourbe() {
  const g = $("#graphe"); if (!g || !profil || !e || !g.clientWidth) return; const L = g.clientWidth, H = 210, g0 = 44, bas = 188, d = actuel(), x = i => g0 + i / 95 * (L - g0 - 4), y = v => bas - v / d.m * (bas - 14);
  const l = a => a.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(""), aire = a => l(a) + `L${x(95)} ${bas}L${g0} ${bas}Z`, min = d.p.map((v, i) => Math.min(v, d.s[i])), pas = 10 ** Math.floor(Math.log10(d.m)), u = [1, 2, 5, 10].map(n => n * pas).find(n => d.m / n < 4.2) || pas;
  let t = ""; for (let v = 0; v < d.m; v += u) t += `<line x1="${g0}" x2="${L - 4}" y1="${y(v)}" y2="${y(v)}" stroke="var(--bord)"/><text x="${g0 - 8}" y="${y(v) + 4}" text-anchor="end">${nb(v)}</text>`;
  for (const h of [0, 6, 12, 18]) t += `<text x="${x(h * 4)}" y="205" text-anchor="${h ? "middle" : "start"}">${h} h</text>`;
  const i = curseur, k = i === null ? "" : `<line x1="${x(i)}" x2="${x(i)}" y1="10" y2="${bas}" stroke="var(--gris)"/><circle cx="${x(i)}" cy="${y(d.p[i])}" r="4.5" fill="var(--g1)" stroke="var(--carte)" stroke-width="2"/><circle cx="${x(i)}" cy="${y(d.s[i])}" r="4.5" fill="var(--g2)" stroke="var(--carte)" stroke-width="2"/>`;
  g.setAttribute("viewBox", `0 0 ${L} ${H}`); g.innerHTML = `<defs><linearGradient id="deg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--g1)" stop-opacity=".2"/><stop offset="1" stop-color="var(--g1)" stop-opacity=".03"/></linearGradient><clipPath id="cadre"><rect x="0" y="6" width="${L}" height="${bas - 4}"/></clipPath></defs>${t}<g clip-path="url(#cadre)"><path d="${aire(d.p)}" fill="url(#deg)"/><path d="${aire(min)}" fill="var(--g1)" opacity=".28"/><path d="${l(d.p)}" fill="none" stroke="var(--g1)" stroke-width="2"/><path d="${l(d.s)}" fill="none" stroke="var(--g2)" stroke-width="2" stroke-dasharray="1 5" stroke-linecap="round"/>${k}</g>`;
  const som = a => a.reduce((s, v) => s + v, 0) / 4000, hh = i === null ? "" : `${String(i >> 2).padStart(2, "0")} h ${String(i % 4 * 15).padStart(2, "0")}`, val = a => i === null ? nb(som(a), 1) + " MWh" : nb(a[i]) + " kW";
  $("#leg").innerHTML = `<span><i class="pt bleu"></i>${tous().dedie_kwh ? "Part dédiée" : "Production"} <b class="nb">${val(d.p)}</b></span><span><i class="pt" style="background:var(--g2)"></i>${e.rangs.length > 1 ? `Les ${e.rangs.length} voisins` : e.rangs.length ? "Le voisin" : "Aucun voisin"} <b class="nb">${val(d.s)}</b></span><span class="nb" style="margin-left:auto;color:var(--gris)">${hh || (d.deborde && Math.max(...d.s) > d.m ? "kW, les voisins sortent du cadre" : "kW, par quart d'heure")}</span>`;
}
/* Le doigt ou la souris sur la courbe d'un voisin : l'heure et les deux puissances. */
let lue = null;
document.addEventListener("pointermove", x => {
  const z = x.target.closest?.("[data-face]"), dit = (z, i) => { const f = z.closest(".face"); z.querySelector("u").hidden = i === null; f.querySelector("[data-legende]").innerHTML = Profil.legende(face.d, face.saison, face.jour, i); };
  if (z && face.d) { const r = z.getBoundingClientRect(), i = borne(Math.round((x.clientX - r.left) / r.width * 95), 0, 95); z.querySelector("u").style.left = i / .95 + "%"; dit(z, i); lue = z; } else if (lue) { if (lue.isConnected) dit(lue, null); lue = null; }
});
document.addEventListener("pointermove", x => { const g = x.target.closest?.("#graphe"); if (g) { const r = g.getBoundingClientRect(); curseur = borne(Math.round((x.clientX - r.left - 44) / (r.width - 48) * 95), 0, 95); rendreCourbe(); } else if (curseur !== null) { curseur = null; rendreCourbe(); } });
new ResizeObserver(() => rendreCourbe()).observe($("#fiche"));

/* ---------- Gestes de la fiche ---------- */
const ouvrable = (i, f) => { if (!i) return; i.disabled = !accordPret(f); if (i.disabled) i.parentElement.setAttribute("aria-disabled", true); else i.parentElement.removeAttribute("aria-disabled"); };
$("#fiche").addEventListener("click", x => {
  const b = x.target.closest("button"); if (!b || !c) return; const d = b.dataset; if (d.fiche !== "annuler") finirDevis(); if (!c) return;      // écrire enlève « Annuler » : ce bouton-là passe d'abord. Et la fiche a pu se fermer
  if (d.voisin) basculerVoisin(d.voisin); else if (d.etat) changerEtat(d.cle, d.etat); else if (d.complement !== undefined) ecrire({ [A.ligne.prix(app.portee_ecriture(c), "complement")]: { valeur: d.complement === "" ? null : +d.complement } }); else if (d.taxe) app.reglerTaxe(d.taxe === "due"); else if (d.nom) ecrire(fait(voisin(d.cle), "nom", d.nom)); else if (d.releve) releve.geste(b); else if (d.fiche) FICHE[d.fiche](b);
});
$("#fiche").addEventListener("change", x => { const z = x.target; if (z.dataset.saison) garderPrix(z); else if (z.dataset.projets) changerProjet(z.value); else if (z.dataset.boucle) saisirBoucle(z); else if (z.closest("#lecture")) { if (z.type === "file") lireFacture(z.files[0]); else if (z.type === "checkbox") { papier.f.accord = z.checked; rafraichir(); } } else if (z.closest("#c68")) { if (z.type === "file") lireContrat(z.files[0]); else if (z.type === "checkbox") { engage.f.accord = z.checked; rafraichir(); } } else if (z.closest("#releve")) { if (z.type !== "date") releve.changer(z); } else if (z.dataset.champV || z.dataset.prix) saisir(z); else if (z.dataset.bp) { if (z.type !== "date") setTimeout(saisirPlan, 0, z); } else if (z.dataset.bat) lacherBatterie(z); else if (z.dataset.centrale && z.tagName !== "BUTTON" && z.type !== "date") saisirCentrale(z); });
/* Une date change à chaque chiffre tapé : elle n'est lue qu'en quittant le champ, ou avec Entrée. */
$("#fiche").addEventListener("keydown", x => { if (x.key === "Enter" && x.target.type === "date" && x.target.dataset.centrale) saisirCentrale(x.target); if (x.key === "Enter" && x.target.type === "date" && x.target.dataset.bp) saisirPlan(x.target); sauterBatterie(x); });
$("#fiche").addEventListener("focusout", x => { const z = x.target; if (c && z.dataset.centrale && (z.type === "date" || z.repris && z.tagName === "INPUT")) { z.repris = false; return saisirCentrale(z); } if (c && e && z.dataset.bp && (z.type === "date" ? z.value !== z.defaultValue || z.validity.badInput : z.repris)) { z.repris = false; return setTimeout(saisirPlan, 0, z); } if (z.repris && c && e && (z.dataset.champV || z.dataset.prix)) { z.repris = false; saisir(z); } if (z.repris && c && e && z.dataset.boucle === "vente") saisirBoucle(z); if (z.repris && ECRITS.includes(z.dataset.bat)) lireDevis(z); });
/* Pendant qu'on tire un curseur, seuls les chiffres changent : redessiner le curseur le ferait lâcher. */
function tirer(z) {
  bpv.essai[z.dataset.essai] = +z.value; z.style.setProperty("--v", (z.value - z.min) / (z.max - z.min) * 100 + "%");
  const v = planifier(); $(`#essai [data-lu="${z.dataset.essai}"]`).textContent = Plan.lu(v, z.dataset.essai); $("#essai-r").innerHTML = Plan.resultat(v); $("#bp").dernier = null;      // l'écran a bougé sans passer par remplacer()
}
$("#fiche").addEventListener("input", x => { if (x.target.dataset.saison) return tirerPrix(x.target); if (x.target.dataset.essai) return tirer(x.target); if (x.target.dataset.bat) return tirerBatterie(x.target); if (projetv && x.target.closest("#projet-f")) { projetv[x.target.name] = x.target.value; return; } if (x.target.closest("#ajout")) neuf[x.target.name] = x.target.value; if (papier && x.target.closest("#lecture")) { if (x.target.type === "date") { papier.f.date = x.target.value; ouvrable($("#lecture input[type=file]"), papier.f); } } else if (papier && x.target.closest("#papier")) { const { name, value } = x.target; if (name in papier) papier[name] = value; else papier.prix[name] = value; } if (engage && x.target.closest("#c68")) { if (x.target.type === "date") { engage.f.date = x.target.value; ouvrable($("#c68 input[type=file]"), engage.f); } } else if (engage && x.target.closest("#contrat")) engage[x.target.name] = x.target.value; if (coup && x.target.closest("#coup")) coup[x.target.name] = x.target.value; if (x.target.type === "date" && x.target.closest("#releve")) releve.changer(x.target); const { champ, contact } = x.target.dataset; if (champ) Object.assign(messages.get(cleMessage(+contact)), { [champ]: x.target.value, modifie: true }); });
$("#fiche").addEventListener("keydown", x => {
  const d = { ArrowRight: 1, ArrowLeft: -1 }[x.key], g = x.target.closest(".seg.fixe"); if (!d || !g) return; x.preventDefault();
  const B = $$("button", g), b = B[(B.indexOf(x.target) + d + B.length) % B.length]; b.focus(); b.click();
});
$("#fiche").addEventListener("submit", x => {
  if (x.target.id === "projet-f") { x.preventDefault(); if (garderProjet()) $("#projet select")?.focus({ preventScroll: true }); return; }
  if (x.target.id === "papier") { x.preventDefault(); return garderFacture(x.target); }
  if (x.target.id === "contrat") { x.preventDefault(); return garderContrat(x.target); }
  if (x.target.id === "coup") { x.preventDefault(); return garderCoup(x.target); }
  if (x.target.id !== "ajout") return;      // l'autre formulaire de la fiche est la question à Claude, dans dialogue.js
  x.preventDefault(); const f = x.target.elements, n = A.lireNombre(f.conso.value), t = f.nom.value.trim(), non = (z, m) => { dire(z, m); z.focus(); };
  for (const z of [f.nom, f.conso, f.naf2]) z.setAttribute("aria-invalid", false);
  if (n === null) return non(f.conso, NOMBRE); if (!f.naf2.value) return non(f.naf2, "Choisis son activité : elle donne la forme de sa consommation.");
  const cle = "x" + [...crypto.getRandomValues(new Uint32Array(2))].join(""); const neuf0 = neuf; ajout = false; neuf = {}; ouvert = cle;
  ecrire({ [A.ligne.ajout(c.id, cle)]: { valeur: { nom: t || sansNom(), kwh_an: n * 1000, naf2: f.naf2.value, etat: "recruter", ...(neuf0.de ? { de: neuf0.de } : {}), ...(neuf0.x === undefined ? {} : Implantation.enDegres(neuf0.x, neuf0.y, app.contexte().origine)) } } });
  basculerVoisin(cle, true);
});

return {
  ouvrir, rafraichir, retenir, ecrire, cercle: () => e?.cercle || null, boucle: () => e?.producteurs ? { centre: e.centrale.centre, rayon: e.centrale.rayon, ids: e.producteurs.map(p => p.id) } : null, direGarde, direContacts, direAnalyse, adopter, situer(cle, lieu) { const v = voisin(cle); if (!v) return; ecrire(ajoute(v, { ...lieu, pose: 1 })); basculerVoisin(cle, true); }, montrer: cle => basculerVoisin(cle, true), vers(id) {
    if (id.startsWith("c_")) { allerOnglet("centrale"); return $("#producteur").scrollIntoView({ block: "start" }); }
    const cle = id.slice(2); if (!e) return; if (voisin(cle)) return basculerVoisin(cle, true);
    absent = { c: c.id, cle, nom: app.par[cle] ? sur(app.par[cle]) : "Ce voisin" }; rafraichir(); $("#absent")?.scrollIntoView({ block: "nearest" });
  }, fermer: () => { c = e = null; }, oublier: oublierSimulations, ouvert: () => ouvert,
  voisins: () => e ? [...e.hors, ...[...e.rangs].reverse()] : [], numero: cle => numeros.get(cle), nomDe: sur, caler: v => $("#etat")?.caler(v),
  actions: { analyser, arreter: () => analyses.get(faitsLus())?.arret?.abort(), rediger, copier, arreterMessage: b => messages.get(cleMessage(+b.dataset.contact))?.arret?.abort() },
};
};
