/* La séance de noms : un site sans nom sûr à la fois, le plus gros d'abord, avec ses preuves. Seance : les règles et le HTML, testés par tests/test_seance.py.
   Noms : l'écran. Rien n'est nommé sans un geste de Florent ; chaque réponse s'annule. */
const Seance = ((K, A) => {
  const SURS = ["identifiée", "confirmée"], bas = t => String(t).trim().toLowerCase();
  const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const rue = v => K.minus(v.adresse || "Adresse inconnue");

  /* Une ligne abîmée ne doit rien casser. */
  function lire(q) {
    q = q && typeof q === "object" ? q : {};
    return { ecartes: Array.isArray(q.ecartes) ? q.ecartes.filter(n => typeof n === "string" && n.trim()).slice(-30) : [], passe: typeof q.passe === "string" && /^\d{4}-\d\d-\d\d(T[\d:.]+Z)?$/.test(q.passe) ? q.passe : null };
  }
  /* « Pas lui » retire le nom partout : fiche, liste d'appels, analyse. Annuler le remet. */
  function marquer(voisins, questions) {
    for (const v of voisins) {
      const { ecartes } = lire(questions[v.cle]); if (v.nom_depart) { [v.nom, v.mention_nom] = v.nom_depart; delete v.nom_depart; }
      if (ecartes.length) v.ecartes = ecartes; else delete v.ecartes;
      if (v.mention_nom === "probable" && ecartes.some(n => bas(n) === bas(v.nom))) { v.nom_depart = [v.nom, v.mention_nom]; v.nom = null; v.mention_nom = "inconnue"; }
    }
  }
  /* utile : le site est à portée d'au moins une centrale. Ceux que Florent ne sait pas nommer reviennent après les autres, le plus anciennement passé d'abord. */
  function file(voisins, faits, questions, utile) {
    const passe = new Map(voisins.map(v => [v.cle, lire(questions[v.cle]).passe || ""]));
    return voisins.filter(v => !SURS.includes(v.mention_nom) && !faits[v.cle]?.nom && utile(v.cle)).sort((a, b) => { const p = passe.get(a.cle), q = passe.get(b.cle); return p < q ? -1 : p > q ? 1 : b.kwh_an - a.kwh_an; });
  }
  /* À qui un nom est déjà donné, par Florent ou par le registre : { nom en minuscules: rue }. */
  function pris(voisins, faits) {
    const r = {}; for (const v of voisins) { const nom = faits[v.cle]?.nom || (SURS.includes(v.mention_nom) ? v.nom : null); if (typeof nom === "string" && nom.trim()) r[bas(nom)] ??= rue(v); }
    return r;
  }

  /* Ce qu'il faut écrire, et de quoi annuler. lignes : ce qui est déjà enregistré. */
  const ecrire = (id, valeur, lignes, plus = {}) => ({ ecrit: { [id]: { valeur, ...plus } }, avant: { [id]: { valeur: lignes[id]?.valeur ?? null } } });
  const oui = (v, nom, lignes) => ecrire(A.ligne.fait(v.cle, "nom"), nom.trim().slice(0, 120), lignes, { qui: rue(v) });
  const non = (v, nom, lignes) => { const id = A.ligne.question(v.cle, "ecartes"); return { ...ecrire(id, [...lire({ ecartes: lignes[id]?.valeur }).ecartes, nom], lignes), retire: nom }; };
  const passer = (v, quand, lignes) => ecrire(A.ligne.question(v.cle, "passe"), quand, lignes);
  /* Défait cette réponse, et elle seule : ce qu'un autre appareil a écrit entre-temps reste. */
  function annuler(r, lignes) {
    const l = {};
    for (const [id, { valeur }] of Object.entries(r.ecrit)) {
      if (r.retire) { const reste = lire({ ecartes: lignes[id]?.valeur }).ecartes.filter(n => n !== r.retire); l[id] = { valeur: reste.length ? reste : null }; }
      else if (JSON.stringify(lignes[id]?.valeur) === JSON.stringify(valeur)) l[id] = r.avant[id];
    }
    return l;
  }

  /* e : { file, reste_kwh, trouves, revoir, noms: { nom en minuscules: à qui il est déjà }, dit: la dernière réponse, garde: où en est l'enregistrement, lien: photos de rue, brouillon: un nom commencé }. Chaque bouton porte son site. */
  function html(e) {
    const garde = e.garde ? `<p class="cap" role="status">${esc(e.garde)}</p>` : "", dit = (e.dit ? `<p class="depart" role="status"><span>${esc(e.dit)}</span><button class="lien" data-act="noms-annuler" data-f="noms-annuler">Annuler</button></p>` : "") + garde, [v] = e.file;
    if (!v) return `${dit}<div class="pan"><h3 tabindex="-1">Tous les sites ont un nom</h3><p class="cap">${K.nb(e.trouves)} trouvés par toi.</p></div>`;
    const l = K.possibles(v, 5), n = e.file.length, mesure = { A: "mesurés par Enedis", B: "relevés sur un DPE" }[v.confiance] || "estimés";
    const piste = ([nom, indice], i) => { const deja = e.noms[bas(nom)]; return `<li><div><strong>${esc(nom)}</strong><span class="cap">${esc(indice[0].toUpperCase() + indice.slice(1))}</span>${deja ? `<span class="cap">Déjà donné à ${esc(deja)}</span>` : ""}</div><div class="gestes"><button class="pilule${i ? "" : " pleine"}" data-act="noms-oui" data-cle="${esc(v.cle)}" data-nom="${esc(nom)}" data-f="oui-${i}" aria-label="C'est ${esc(nom)}">C'est lui</button><button class="pilule" data-act="noms-non" data-cle="${esc(v.cle)}" data-nom="${esc(nom)}" data-f="non-${i}" aria-label="Ce n'est pas ${esc(nom)}">Pas lui</button></div></li>`; };
    return `${dit}<div class="pan seance"><p class="cap">${n > 1 ? `${K.nb(n)} sites` : "Dernier site"} sans nom sûr, ${K.nb(e.reste_kwh / 1e6, 1)} GWh par an${e.trouves ? `. ${K.nb(e.trouves)} ${e.trouves > 1 ? "trouvés" : "trouvé"} par toi` : ""}</p>
<h3 tabindex="-1">${esc(rue(v))}</h3><p>${esc(v.commune)}. ${esc(A.activite(v.naf2))}.</p><p><b class="nb">${K.nb(v.kwh_an / 1000)} MWh</b> par an, ${mesure}.</p>${v.precision === "numéro" ? "" : `<p class="cap">Position approximative : ${v.precision === "rue" ? "au milieu de la rue" : "au milieu de la zone"}.</p>`}${e.revoir ? '<p class="cap">Déjà passé une fois.</p>' : ""}
${l.length ? `<ol class="pistes">${l.map(piste).join("")}</ol>` : `<p>Aucune piste${v.ecartes ? " restante" : ""}. Écris son nom si tu le connais, sinon passe.</p>`}
<form class="autre" data-cle="${esc(v.cle)}"><label>Un autre nom<span class="saisie"><input name="nom" autocomplete="off" maxlength="120"${e.brouillon ? ` value="${esc(e.brouillon)}"` : ""} data-f="autre-${esc(v.cle)}"></span></label><button class="pilule" data-f="autre-ok">Valider</button></form>
<div class="gestes"><button class="pilule" data-act="noms-passer" data-cle="${esc(v.cle)}" data-f="passer">Je ne sais pas</button></div>
<p class="liens"><a class="lien" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&amp;query=${encodeURIComponent([v.adresse, v.commune].filter(Boolean).join(", "))}">Voir sur Google Maps</a>${e.lien ? `<a class="lien" target="_blank" rel="noopener" href="${esc(e.lien)}">Photos de rue</a>` : ""}</p></div>`;
  }
  return { lire, marquer, file, pris, oui, non, passer, annuler, html, rue };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./affinage.js")] : [Calculs, Affinage]));

/* carte : { visiter(site ou null) }, le site montré sur la photo. */
const Noms = (app, carte) => {
  const { $, remplacer } = Outils, SOUFFLE_MS = 500;      // un double clic ne répond pas aussi pour le site suivant
  let ouverte = false, derniere = null, dit = null, montre = null, brouillon = null, repondu = 0;
  const file = () => Seance.file(app.voisins, app.faits, app.questions, k => app.portee.has(k)), lignes = () => app.corrections.tout();
  const trouves = () => Object.entries(app.faits).filter(([k, f]) => f.nom && app.par[k]).length;
  const reponses = () => trouves() + Object.keys(app.questions).length;
  function lien(v) { const { lat, lon } = Implantation.enDegres(v.x, v.y, app.contexte().origine); return `https://api.panoramax.xyz/#focus=map&map=18/${lat}/${lon}`; }
  function dessiner() {
    if (!ouverte || !app.voisins.length) return; const l = file(), v = l[0];
    remplacer($("#noms"), Seance.html({ file: l, reste_kwh: l.reduce((s, x) => s + x.kwh_an, 0), trouves: trouves(), garde: reponses() ? Outils.ENREGISTRE[app.corrections.bilan()] : "", revoir: v && Seance.lire(app.questions[v.cle]).passe, noms: v ? Seance.pris(app.voisins, app.faits) : {}, dit, lien: v && lien(v), brouillon: v && brouillon?.cle === v.cle ? brouillon.nom : "" }));
    if (montre !== v?.cle) { montre = v?.cle; carte.visiter(v || null); }
  }
  /* cle : le site écrit sur le bouton. Nommé ailleurs entre-temps : rien n'est écrit. */
  function repondre(cle, faire) {
    if (performance.now() - repondu < SOUFFLE_MS) return; const v = file().find(x => x.cle === cle); if (!v) return dessiner();
    const [r, texte] = faire(v); repondu = performance.now(); derniere = r; dit = texte; if (!r.retire) brouillon = null; app.corrections.ecrire(r.ecrit); dessiner();
    if (montre !== cle) { $("#accueil .defile").scrollTop = 0; $("#noms h3")?.focus({ preventScroll: true }); }
  }
  const nommer = (cle, nom) => repondre(cle, v => [Seance.oui(v, nom, lignes()), `${Seance.rue(v)} : ${nom}.`]);
  $("#noms").addEventListener("input", e => { if (e.target.name === "nom") brouillon = { cle: e.target.form.dataset.cle, nom: e.target.value }; });
  $("#noms").addEventListener("submit", e => { e.preventDefault(); const nom = e.target.elements.nom.value.trim(); if (nom) nommer(e.target.dataset.cle, nom); });
  return {
    dessiner, ouverte: () => ouverte, nombre: () => file().length,
    montrer(v) { ouverte = v; derniere = dit = montre = brouillon = null; if (v) dessiner(); else carte.visiter(null); },
    actions: {
      "noms-oui": b => nommer(b.dataset.cle, b.dataset.nom),
      "noms-non": b => repondre(b.dataset.cle, v => [Seance.non(v, b.dataset.nom, lignes()), `${b.dataset.nom} écarté.`]),
      "noms-passer": b => repondre(b.dataset.cle, v => [Seance.passer(v, new Date().toISOString(), lignes()), `${Seance.rue(v)} : à revoir plus tard.`]),
      "noms-annuler": () => { if (!derniere) return; const l = Seance.annuler(derniere, lignes()); derniere = dit = null; app.corrections.ecrire(l); dessiner(); $("#noms h3")?.focus({ preventScroll: true }); },
    },
  };
};
if (typeof module !== "undefined") module.exports = Seance;
