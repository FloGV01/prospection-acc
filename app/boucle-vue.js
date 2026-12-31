/* Les producteurs d'une boucle, dans la fiche : qui gagne quoi, qui ajouter. Du HTML, rien d'autre : les règles sont dans boucle.js et implantation.js. Testé par tests/test_boucle_vue.py. */
const BoucleVue = (K => {
  const { nb, euro, couleur } = K, MONTRE = 5, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const b = (quoi, t, { cle = "", classe = "lien", plus = "" } = {}) => `<button class="${classe}" type="button" data-fiche="${quoi}"${cle ? ` data-cle="${esc(cle)}"` : ""}${plus} data-f="${quoi}${cle ? "-" + esc(cle) : ""}">${t}</button>`;
  const ouvrir = p => `<button class="lien" type="button" data-id="${esc(p.id)}" data-f="voir-${esc(p.id)}">Ouvrir sa fiche</button>`, retirer = p => b("boucleRetirer", "Retirer", { cle: p.id, plus: ` aria-label="Retirer ${esc(p.nom)}"` });

  /* Une ligne par producteur : sa part, et ce qu'il y gagne lui. */
  function un(p, i, l, projets) {
    const chef = l.find(q => q.id === p.proprietaire), g = p.euros && p.euros[1];
    const droite = g === null ? p.plancher ? `<span class="cap">En attente d'un autre prix</span>` : `<button class="lien" type="button" data-fiche="onglet" data-v="parametres" data-z="${i ? "e-vente" : "p-vente"}" data-de="${esc(p.id)}" data-f="prix-${esc(p.id)}">Prix à demander</button>` : `<em class="nb ${couleur(g)}">${euro(g)}</em><span class="cap">par an</span>`;
    return `<li><span><strong>${esc(p.nom)}</strong><span class="cap nb">${nb(p.kw)} kW, ${nb(p.total_kwh / 1000)} MWh partagés</span>${chef && chef.id !== p.id ? `<span class="cap">Même propriétaire que ${esc(chef.nom)}</span>` : ""}${projets?.length ? `<span class="cap neg">Déjà dans « ${projets.map(esc).join(" », « ")} », prêt à présenter : une seule boucle est possible</span>` : ""}${i ? `<span class="liens">${ouvrir(p)}${retirer(p)}</span>` : ""}</span><span>${droite}</span></li>`;
  }
  /* Les centrales à portée : celles qui peuvent entrer d'abord, puis les plus proches qui ne le peuvent pas, avec la raison. */
  function liste(v) {
    const bons = v.choix.filter(x => !x.raison), non = v.choix.filter(x => x.raison).slice(0, 3), vus = v.tout ? bons : bons.slice(0, MONTRE), reste = bons.length - vus.length;
    const ligne = x => `<li><span><strong>${esc(x.nom)}</strong><span class="cap nb">${esc(x.commune)}, ${nb(x.kw)} kW${x.km === null ? "" : `, à ${nb(x.km, 1)} km`}</span></span><span>${x.raison ? `<span class="cap">${esc(x.raison)}</span>` : b("boucleAjouter", "Ajouter", { cle: x.id, classe: "pilule", plus: ` aria-label="Ajouter ${esc(x.nom)}"` })}</span></li>`;
    return `<h4>Ajouter une centrale</h4>${bons.length ? "" : '<p class="cap">Aucune centrale ne peut entrer dans ce périmètre.</p>'}<ul class="opt">${vus.map(ligne).join("")}</ul>${reste ? `<p>${b("boucleTout", reste > 1 ? `${nb(reste)} autres possibles` : "Une autre possible")}</p>` : ""}${non.length ? `<h4>Pas possible</h4><ul class="opt">${non.map(ligne).join("")}</ul>${non.some(x => /atteindrait/.test(x.raison)) ? `<p class="cap">Pour rester sous ${nb(v.limite_kw / 1000)} MW, baisse une part dédiée dans Paramètres.</p>` : ""}` : ""}<p>${b("boucleNeuve", "Elle n'est pas dans la liste", { classe: "pilule" })}</p>`;
  }
  /* limite_kw : la puissance permise, en crête. v : { projet, producteurs, hors, absents, engagees: { id: [projets] }, choix: [{ id, nom, commune, kw, km, raison }], ouvert, tout }. */
  function html(v) {
    const titre = "<h3>Les producteurs</h3>"; if (!v.projet) return `${titre}<p class="cap">Plusieurs centrales dans la même boucle ? Crée d'abord un projet.</p><p class="gestes"><button class="pilule" type="button" data-fiche="projetNeuf" data-f="boucle-projet">Créer un projet</button></p>`;
    const l = v.producteurs, kw = l.reduce((s, p) => s + (p.pris_kw ?? p.kw), 0), pres = l.length > 1 && v.limite_kw && kw >= .9 * v.limite_kw, dehors = [...v.hors, ...v.absents.map(x => ({ ...x, raison: "Pas dans les données de cette zone" }))];
    return `${titre}${l.length > 1 ? `<ul class="opt">${l.map((p, i) => un(p, i, l, v.engagees[p.id])).join("")}</ul><p class="cap">Estimé, frais partagés selon l'énergie de chacun.</p>${pres ? `<p><b class="nb">${nb(kw / 1000, 1)} MW</b> en tout, il faut moins de ${nb(v.limite_kw / 1000)} MW en puissance crête. La part dédiée de chacun se règle dans Paramètres.</p>` : ""}` : '<p class="cap">Un seul producteur pour l\'instant.</p>'}
${dehors.length ? `<h4>Hors du calcul</h4><ul class="opt">${dehors.map(x => `<li><span><strong>${esc(x.nom)}</strong><span class="cap">${esc(x.raison)}</span></span><span>${retirer(x)}</span></li>`).join("")}</ul>` : ""}
${v.ouvert ? liste(v) : ""}<p class="gestes">${b("boucleOuvrir", v.ouvert ? "Fermer la liste" : "Ajouter un producteur", { classe: "pilule", plus: ` aria-expanded="${!!v.ouvert}"` })}</p>`;
  }

  /* Ce qu'on sait d'un producteur ajouté. o : { vente, complement, voulu, concerne, indice }. voulu : le propriétaire choisi à la main. */
  function reglages(p, l, o) {
    const c = String(o.complement ?? ""), choix = [["", "Reconnu à son nom"], [p.id, "À part"], ...l.filter(q => q.id !== p.id).map(q => [q.id, `Même que ${q.nom}`])];
    return `<div class="champs"><label>Son prix de vente actuel<span class="saisie"><input inputmode="decimal" autocomplete="off" data-boucle="vente" data-de="${esc(p.id)}" data-f="e-vente" value="${o.vente === undefined || o.vente === null ? "" : nb(o.vente, Math.min(3, (String(o.vente).split(".")[1] || "").length))}" placeholder="${esc(o.indice || "à demander")}"><i>€/MWh</i></span></label>
<label>Propriétaire<span class="saisie"><select data-boucle="proprietaire" data-de="${esc(p.id)}" data-f="e-proprietaire">${choix.map(([v, t]) => `<option value="${esc(v)}"${v === (o.voulu || "") ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></span></label></div><p class="err" role="alert"></p>
${o.concerne ? `<div class="ligne-choix"><span class="cap" id="t-ecomp">Complément de rémunération sur la part vendue aux voisins</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-ecomp">${[["", "Pas confirmé"], ["1", "Gardé"], ["0", "Perdu"]].map(([m, t]) => `<button type="button" role="radio" aria-checked="${m === c}" tabindex="${m === c ? 0 : -1}" data-fiche="boucleComplement" data-de="${esc(p.id)}" data-v="${m}" data-f="e-comp-${m}">${t}</button>`).join("")}</div></div>` : ""}`;
  }
  /* Quelle centrale on règle, ou quel plan on lit. */
  const choisir = (quoi, titre, l, choisi) => `<label class="ligne-choix"><span>${titre}</span><span class="saisie"><select data-boucle="${quoi}" data-f="boucle-${quoi}">${l.map(([v, t]) => `<option value="${esc(v)}"${v === choisi ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></span></label>`;
  return { html, reglages, choisir };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = BoucleVue;
