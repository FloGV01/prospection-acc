/* « Mes projets » : la section en haut de l'accueil, et le projet ouvert dans la fiche. Du HTML, rien d'autre : les règles sont dans projets.js. Testé par tests/test_classeur.py. */
const Classeur = ((K, J, S) => {
  const { nb, euro, couleur } = K, POINT = { interessant: "bon", creuser: "moyen", non: "" };
  const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const jma = d => d.split("-").reverse().join("/"), pluriel = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;
  const options = (l, choisi) => l.map(([v, t]) => `<option value="${esc(v)}"${v === choisi ? " selected" : ""}>${esc(t)}</option>`).join("");

  const ORDRE = ["pret", "qualification", "contact", "idee", "abandonne"];      // le plus avancé d'abord
  /* « … » cache Archiver et Supprimer, pour un projet à la fois. */
  function gestes(p, menu) {
    const b = (quoi, f, t) => `<button class="pilule" data-act="projet-${quoi}" data-projet="${esc(p.id)}" data-f="${f}-${esc(p.id)}" aria-label="${t} ${esc(p.nom)}">${t}</button>`;
    return `<button class="menu-p" data-act="projet-menu" data-projet="${esc(p.id)}" data-f="menu-${esc(p.id)}" aria-expanded="${menu === p.id}" aria-label="Archiver ou supprimer ${esc(p.nom)}"><svg class="i"><use href="#trois"/></svg></button>${menu === p.id ? `<div class="gestes">${b("archiver", "arch", p.archive ? "Désarchiver" : "Archiver")}${b("supprimer", "suppr", "Supprimer")}</div>` : ""}`;
  }
  /* i : { centrale, commune, verdict, gain, kwh, avancement, ecart }, { ailleurs, verdict, gain, le } si le projet est dans une autre zone, { attente } si sa zone n'est pas prête, ou rien si la centrale a disparu. */
  function rang(p, i, menu) {
    const etape = (p.archive ? "Archivé. " : "") + J.ETAPES[p.etape], a = i?.avancement, mot = J.VERDICT[i?.verdict] || (i?.centrale ? "Calcul en cours" : "");
    const [lignes, ouvre] = !i ? [["Sa centrale n'existe plus dans les données. Le projet est gardé.", etape], false]
      : i.attente !== undefined ? [[esc(i.attente), "Zone à préparer avec Claude", etape], false]
      : i.ailleurs !== undefined ? [[esc(i.ailleurs || "Autre zone"), etape, i.le ? `Chiffres du ${jma(i.le)}` : "Ouvre-le pour le calculer"], true]
      : [[(i.centrale === p.nom ? "" : `${esc(i.centrale)}, `) + esc(i.commune), etape + (a?.accord ? `. <span class="nb">${nb(a.accord / 1000)} MWh d'accord sur ${nb(a.total / 1000)}</span>` : ""), i.ecart ? "Chiffres changés depuis l'enregistrement" : ""], true];
    const point = `<span class="pt ${POINT[i?.verdict] || ""}"${mot ? ` title="${mot}"><span class="sr">${mot}. </span>` : ">"}</span>`;
    const dedans = `${point}<span><strong><span>${esc(p.nom)}</span></strong>${lignes.filter(Boolean).map(l => `<span class="cap">${l}</span>`).join("")}</span><span>${ouvre && typeof i.gain === "number" ? `<em class="nb ${couleur(i.gain)}">${euro(i.gain)}</em><span class="cap">par an</span>` : ""}</span>`;
    return `<li class="proj">${ouvre ? `<button class="rang" data-id="${esc(p.centrale)}" data-projet="${esc(p.id)}">${dedans}</button>` : `<div class="rang">${dedans}</div>`}${gestes(p, menu)}</li>`;
  }
  /* « Mes projets », en haut de la liste des centrales. infos : id du projet -> i. archives : dépliées ou non. plie : le titre seul. menu : le projet dont « … » est ouvert.
     garde : les projets trouvés par la recherche, archivés compris. Rien trouvé : pas de section, sauf si la base ne répond pas. */
  function liste(projets, infos, { archives = false, etat = "ok", dit = "", plie = false, menu = null, garde = null } = {}) {
    const g = J.ranger(projets), vifs = ORDRE.flatMap(e => g.etapes.find(x => x.cle === e)?.projets || []), vus = garde ? [...vifs, ...g.archives].filter(p => garde.includes(p.id)) : vifs, n = g.archives.length, ouvert = !!garde || !plie;
    const rangs = l => l.length ? `<ul>${l.map(p => rang(p, infos(p.id), menu)).join("")}</ul>` : "", rien = !vifs.length && !n, dire = t => `<p class="cap" role="status">${t}</p>`;
    /* Sans la base, une liste vide ne veut pas dire « aucun projet ». */
    const coupe = etat === "copie" || etat === "panne", seul = ["navigateur", "volatil", "visiteur"].includes(etat);
    const annuler = dit ? `<p class="depart" role="status"><span>${esc(dit)}</span><button class="lien" data-act="projet-annuler" data-f="projet-annuler">Annuler</button></p>` : "", panne = !coupe ? "" : dire(rien ? "Projets injoignables. Vérifie ta connexion, puis reviens sur la page." : "Enregistrements injoignables : cette liste est peut-être ancienne."), attend = rien && etat === "attente" ? dire("Chargement de tes projets…") : "";
    if (garde && !vus.length) return annuler + (panne || attend ? `<section class="pan" aria-label="Mes projets"><h3>Mes projets</h3>${panne}${attend}</section>` : "");
    const avis = (seul ? `<div class="avis" role="status"><div>Tes projets restent dans ce navigateur. ${etat === "visiteur" ? "La base de l'app est réservée à son propriétaire." : "Ouvre l'app sur claude.ai pour les retrouver sur tous tes appareils."}</div></div>` : "") + panne;
    const corps = !ouvert ? "" : rien ? coupe ? "" : attend || dire("<b>Aucun projet</b>. Choisis une centrale, puis touche « Créer un projet ».")
      : rangs(vus) + (n && !garde ? `<button class="lien" data-act="projets-archives" data-f="projets-archives" aria-expanded="${archives}">${pluriel(n, "projet archivé", "projets archivés")}</button>${archives ? rangs(g.archives) : ""}` : "");
    const titre = `Mes projets${vus.length ? ` <span class="nb">${nb(vus.length)}</span>` : ""}`;
    return `${annuler}<section class="pan" aria-label="Mes projets"><h3>${rien || garde ? titre : `<button class="pli" data-act="projets-plier" data-f="projets-plier" aria-expanded="${ouvert}"><span>${titre}</span><svg class="i"><use href="#chevron"/></svg></button>`}</h3>${avis}${corps}</section>`;
  }

  /* L'en-tête de la fiche : sur quoi on travaille. l : les projets de cette centrale. */
  function ligne(l, ouvert) {
    const b = (quoi, t) => `<button class="lien" data-fiche="${quoi}" data-f="${quoi}">${t}</button>`;
    return `${l.length ? `<label><span class="sr">Projet ouvert</span><span class="saisie"><select data-projets="choisir" data-f="projet-choix">${options([["", "Version de travail"], ...l.map(p => [p.id, p.nom + (p.archive ? " (archivé)" : "")])], ouvert || "")}</select></span></label>` : ""}${ouvert ? b("projetGerer", "Gérer") : '<button class="pilule" data-fiche="projetNeuf" data-f="projetNeuf">Créer un projet</button>'}`;
  }
  /* « Chercher un meilleur cercle ». o.etat : propose, attente, inconnu, rien, mieux, pris. Rien ne change sans un clic sur « Prendre ce cercle ». */
  function optimiser(o) {
    const b = (quoi, t, classe = "pilule") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-f="${quoi}">${t}</button>`, dit = t => `<p class="cap" role="status">${t}</p>`;
    if (o.etat === "propose") return `${o.perdu ? dit("Ton cercle déplacé ne compte plus : la centrale a bougé depuis.") : ""}<p class="gestes">${b("optimiser", "Chercher un meilleur cercle")}</p>`;
    if (o.etat === "attente") return dit("Recherche du meilleur cercle…");
    if (o.etat === "inconnu") return dit("Impossible de comparer : il faut le prix de vente du producteur.");
    if (o.etat === "rien") return dit(`Aucun autre cercle ne rapporte au moins ${nb(o.min)} € de plus par an.`);
    if (o.etat === "pris") return `<p class="depart" role="status"><span>Cercle déplacé par toi.</span>${b("cercleDepart", "Revenir au cercle habituel", "lien")}</p>`;
    if (o.etat !== "mieux") return "";
    const qui = (titre, l) => l.length ? `<p class="cap"><b>${titre} :</b> ${l.slice(0, 3).map(esc).join(", ")}${l.length > 3 ? ` et ${nb(l.length - 3)} autres` : ""}</p>` : "";
    return `<div class="pan" role="status"><h4>Un cercle rapporte plus</h4>${o.partage ? "<p>Il gagne dans un cas et perd dans l'autre. Compare les deux lignes.</p>" : ""}<ul class="ecarts">${o.lignes.map(l => `<li><span>${esc(l.nom)}</span> <span class="nb">${esc(l.avant)}</span> devient <b class="nb">${esc(l.apres)}</b></li>`).join("")}</ul>${qui("Entrent", o.entrent)}${qui("Sortent", o.sortent)}${o.complement ? '<p class="cap">Énergie et voisins comptés si le producteur garde son complément de rémunération.</p>' : ""}
<div class="gestes">${b("cerclePrendre", "Prendre ce cercle", "pilule pleine")}${b("cercleGarder", "Garder l'actuel")}${o.claude ? b("cercleExpliquer", "Avis de Claude", "lien") : ""}</div></div>`;
  }

  /* p : { neuf, nom, etape, note, archive, erreur }. */
  function saisie(p) {
    const b = (quoi, t) => `<button class="pilule" type="button" data-fiche="${quoi}" data-f="${quoi}">${t}</button>`;
    return `<form class="pan" id="projet-f"><h3>${p.neuf ? "Nouveau projet" : "Ce projet"}</h3>${p.neuf ? '<p class="cap">Garde tes voisins écartés, tes prix et tes réglages. Les accords et les vraies valeurs valent pour tous les projets.</p>' : ""}
<div class="champs"><label>Nom<span class="saisie"><input name="nom" maxlength="${J.NOM_MAX}" autocomplete="off" data-f="projet-nom" value="${esc(p.nom)}"${p.erreur ? ' aria-invalid="true"' : ""}></span></label><label>Étape<span class="saisie"><select name="etape" data-f="projet-etape">${options(Object.entries(J.ETAPES), p.etape)}</select></span></label>
<label class="large">Note<textarea name="note" rows="3" maxlength="${J.NOTE_MAX}" data-f="projet-note">${esc(p.note)}</textarea></label></div><p class="err" role="alert">${esc(p.erreur || "")}</p>
<div class="gestes"><button class="pilule pleine" type="submit" data-f="projet-ok">${p.neuf ? "Créer" : "Enregistrer"}</button>${b("projetFermer", p.neuf ? "Annuler" : "Fermer")}${p.neuf ? "" : b("projetDupliquer", "Dupliquer") + b("projetArchiver", p.archive ? "Sortir des archives" : "Archiver") + b("projetSupprimer", "Supprimer")}</div></form>`;
  }
  /* Ce qui a bougé ailleurs : les données, un autre projet, ou les prix généraux. */
  const ecart = (repere, l, memes = true) => `<div class="pan" role="status"><h3>Les chiffres ont changé</h3><p class="cap">Depuis le ${jma(repere.le)}. ${memes ? "Cause : les données ou un voisin." : "Tes prix généraux, en haut de la page, ne sont pas les mêmes sur cet appareil qu'à l'enregistrement."}</p><ul class="ecarts">${l.map(x => `<li><span>${esc(x.nom)}</span> <span class="nb">${esc(x.avant)}</span> devient <b class="nb">${esc(x.apres)}</b></li>`).join("")}</ul><div class="gestes"><button class="pilule" data-fiche="projetRepere" data-f="projetRepere">J'ai vu, garder les nouveaux</button></div></div>`;
  return { liste, ligne, saisie, ecart, optimiser };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./projets.js"), require("./schemas.js")] : [Calculs, Projets, Schemas]));
if (typeof module !== "undefined") module.exports = Classeur;
