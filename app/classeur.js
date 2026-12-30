/* « Mes projets » : la liste par étape à l'accueil, et le projet ouvert dans la fiche. Du HTML, rien d'autre : les règles sont dans projets.js. Testé par tests/test_classeur.py. */
const Classeur = ((K, J, S) => {
  const { nb, euro, couleur } = K, POINT = { interessant: "bon", creuser: "moyen", non: "" };
  const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const jma = d => d.split("-").reverse().join("/"), pluriel = (n, un, des) => `${nb(n)} ${n > 1 ? des : un}`;
  const options = (l, choisi) => l.map(([v, t]) => `<option value="${esc(v)}"${v === choisi ? " selected" : ""}>${esc(t)}</option>`).join("");

  /* i : { centrale, commune, verdict, gain, kwh, avancement, ecart }, { ailleurs, verdict, gain, le } si le projet est dans une autre zone, { attente } si sa zone n'est pas prête, ou rien si la centrale a disparu. */
  const gestes = p => `<p class="liens"><button class="lien" data-act="projet-archiver" data-projet="${esc(p.id)}" data-f="arch-${esc(p.id)}" aria-label="${p.archive ? "Désarchiver" : "Archiver"} ${esc(p.nom)}">${p.archive ? "Désarchiver" : "Archiver"}</button><button class="lien" data-act="projet-supprimer" data-projet="${esc(p.id)}" data-f="suppr-${esc(p.id)}" aria-label="Supprimer ${esc(p.nom)}">Supprimer</button></p>`;
  function rang(p, i) {
    if (!i) return `<li><div class="rang"><span class="pt"></span><span><strong><span>${esc(p.nom)}</span></strong><span class="cap">Sa centrale n'existe plus dans les données. Le projet est gardé.</span></span><span></span></div>${gestes(p)}</li>`;
    if (i.attente !== undefined) return `<li><div class="rang"><span class="pt"></span><span><strong><span>${esc(p.nom)}</span></strong>${i.attente ? `<span class="cap">${esc(i.attente)}</span>` : ""}<span class="cap">Zone à préparer avec Claude</span></span><span></span></div>${gestes(p)}</li>`;
    if (i.ailleurs !== undefined) return `<li><button class="rang" data-id="${esc(p.centrale)}" data-projet="${esc(p.id)}"><span class="pt ${POINT[i.verdict] || ""}"></span><span><strong><span>${esc(p.nom)}</span></strong><span class="cap">${esc(i.ailleurs || "Autre zone")}</span><span class="cap">${i.le ? `${J.VERDICT[i.verdict]}. Chiffres du ${jma(i.le)}` : "Ouvre-le pour le calculer"}</span></span><span>${typeof i.gain === "number" ? `<em class="nb ${couleur(i.gain)}">${euro(i.gain)}</em><span class="cap">par an</span>` : ""}</span></button>${gestes(p)}</li>`;
    const a = i.avancement, mot = J.VERDICT[i.verdict] || "Calcul en cours";
    return `<li><button class="rang" data-id="${esc(p.centrale)}" data-projet="${esc(p.id)}"><span class="pt ${POINT[i.verdict] || ""}"></span><span><strong><span>${esc(p.nom)}</span></strong><span class="cap">${esc(i.centrale)}, ${esc(i.commune)}</span><span class="cap">${mot}${a?.total ? `. <span class="nb">${nb(a.accord / 1000)} MWh d'accord sur ${nb(a.total / 1000)}</span>` : ""}</span>${i.ecart ? '<span class="cap">Chiffres changés depuis l\'enregistrement</span>' : ""}</span><span>${typeof i.gain === "number" ? `<em class="nb ${couleur(i.gain)}">${euro(i.gain)}</em><span class="cap">par an</span>` : `<span class="cap">${i.verdict ? "Prix à demander" : "Calcul…"}</span>`}</span>${a?.total ? S.suite(a) : ""}</button>${gestes(p)}</li>`;
  }
  /* infos : id du projet -> i. archives : dépliées ou non. */
  function liste(projets, infos, { archives = false, etat = "ok", dit = "" } = {}) {
    if (dit) return `<p class="depart" role="status"><span>${esc(dit)}</span><button class="lien" data-act="projet-annuler" data-f="projet-annuler">Annuler</button></p>${liste(projets, infos, { archives, etat })}`;
    const g = J.ranger(projets), rangs = l => `<ul>${l.map(p => rang(p, infos(p.id))).join("")}</ul>`, n = g.archives.length;
    /* Sans la base, une liste vide ne veut pas dire « aucun projet ». */
    const coupe = etat === "copie" || etat === "panne"; if (!g.etapes.length && !n && etat === "attente") return '<div class="vide" role="status"><b>Chargement de tes projets…</b></div>'; if (!g.etapes.length && !n && coupe) return '<div class="vide" role="status"><b>Projets injoignables</b>Vérifie ta connexion, puis reviens sur la page.</div>';
    const seul = ["navigateur", "volatil", "visiteur"].includes(etat) ? `<div class="avis" role="status"><div>Enregistré sur cet appareil seulement. ${etat === "visiteur" ? "La base de l'app est réservée à son propriétaire." : "Connecte-toi à Claude pour retrouver tes projets partout."}</div></div>` : "";
    if (!g.etapes.length && !n) return `${seul}<div class="vide"><b>Aucun projet</b>Choisis une centrale, puis touche « Créer un projet ».</div>`;
    return `${seul}${coupe ? '<p class="cap" role="status">Enregistrements injoignables : cette liste est peut-être ancienne.</p>' : ""}${g.etapes.map(e => `<div class="pan"><h3>${e.nom} <span class="cap nb">${nb(e.projets.length)}</span></h3>${rangs(e.projets)}</div>`).join("")}${n ? `<div class="pan"><button class="lien" data-act="projets-archives" data-f="projets-archives" aria-expanded="${archives}">${pluriel(n, "projet archivé", "projets archivés")}</button>${archives ? rangs(g.archives) : ""}</div>` : ""}`;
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
