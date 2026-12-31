/* « Trouver l'optimum », dans l'onglet Analyse. Du HTML, rien d'autre : les règles sont dans optimum.js. Testé par tests/test_optimum_vue.py. */
const OptimumVue = ((K, P) => {
  const { nb, euro } = K, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const mwh = v => `${nb(v / 1000)} MWh`, pluriel = n => `${nb(n)} ${n > 1 ? "voisins" : "voisin"}`, dit = t => `<p role="status">${t}</p>`;
  const b = (quoi, t, classe = "pilule") => `<button class="${classe}" type="button" data-fiche="${quoi}" data-f="${quoi}">${t}</button>`;
  const seuils = (x, plusieurs) => `<p class="cap">Au moins ${nb(x.min_voisin)} € par an pour chaque voisin et ${nb(x.min_prod)} € pour ${plusieurs ? "chaque propriétaire" : "le producteur"}. ${P.versOnglet("parametres", "Changer", "p-min_voisin")}</p>`;
  /* Le complément gardé change tout : on le dit, sans le compter. */
  const garde = (g, plusieurs) => g ? `<p>${plusieurs ? "Si les producteurs gardent leur complément" : "Si le producteur garde son complément"} : <b class="nb">${mwh(g.kwh)}</b> avec ${pluriel(g.nombre)}. ${P.versOnglet("parametres", "Choisir « Gardé »", g.champ || "comp-1").replace("<button ", g.de ? `<button data-de="${esc(g.de)}" ` : "<button ")}</p>` : "";

  function cles(c, nommer) {
    const l = [["Prorata", "selon la consommation de chacun", c.prorata, true], ["Fixe", "la même part toute l'année", c.fixe], ...(c.choisie ? [["Choisie", "rapporte plus, à confirmer", c.choisie]] : [])];
    return `<h4>Clé de répartition</h4><ul class="opt">${l.map(([nom, quoi, x, bon]) => `<li><span><strong>${nom}${bon ? (c.choisie ? ", pour démarrer" : ", conseillée") : ""}</strong><span class="cap">${quoi}</span></span><span><em class="nb">${mwh(x.total_kwh)}</em><span class="cap nb">${euro(x.valeur)} à se partager</span></span></li>`).join("")}</ul>
${c.choisie ? `<p>La clé choisie sert d'abord ceux qui paient le plus : ${c.choisie.ordre.slice(0, 3).map(k => esc(nommer(k))).join(", puis ")}.</p><p class="cap">Environ ${euro(c.choisie.gain).replace("+", "")} de plus par an, mais ${mwh(Math.max(0, c.prorata.total_kwh - c.choisie.total_kwh))} partagés en moins : les parts partent chez Enedis 7 jours ouvrés avant, et le non-consommé retourne au producteur. Démarre au prorata, puis vérifie avec de vraies courbes.</p>` : ""}`;
  }

  /* o : { etat, r, seuils, garde, tout, claude, seul, pris }. nommer : la clé d'un voisin donne son nom. */
  function html(o, nommer = k => k) {
    const titre = "<h3>L'optimum</h3>";
    if (o.etat === "attente") return titre + dit("Recherche du meilleur groupe…");
    if (o.etat === "pris") {
      const { nombre, commun, alerte: x } = o.pris, quoi = x && [x.partis && `${pluriel(x.partis)} du groupe ${x.partis > 1 ? "sont sortis" : "est sorti"} du calcul`, x.sous && `${pluriel(x.sous)} n'${x.sous > 1 ? "atteignent" : "atteint"} pas ${x.sous > 1 ? "leur" : "son"} minimum`, x.prod && (o.plusieurs ? "un producteur n'atteint pas le sien" : "le producteur n'atteint pas le sien")].filter(Boolean).join(", ");
      return `${titre}<p role="status"><span class="pt ${x ? "moyen" : "bon"}"></span> Optimum pris : ${pluriel(nombre)}, un prix pour chacun.</p>${x ? `<p><strong>À refaire :</strong> ${quoi}.</p>` : ""}${commun ? '<p class="cap">Ton prix commun remplace les prix trouvés.</p>' : ""}<p class="cap">Compté avec la clé au prorata.</p><div class="gestes">${b("optChercher", "Chercher de nouveau", x ? "pilule pleine" : "pilule")}${b("optQuitter", "Revenir au calcul habituel", "lien")}</div>`;
    }
    if (o.etat === "propose") return `${titre}<p class="cap">Le plus d'énergie partagée, à condition que chacun y gagne.</p>${b("optChercher", "Trouver l'optimum", "pilule pleine")}`;
    if (o.etat === "inconnu" && o.crete) return titre + dit(`Il faut sa puissance crête. ${P.versOnglet("parametres", "Écrire sa puissance crête", "g-kwc")}`);
    if (o.etat === "inconnu") return titre + dit(`Il faut le prix de vente ${o.manquant ? K.de(esc(o.manquant.nom)) : "du producteur"}. ${P.versOnglet("parametres", "Écrire son prix", o.manquant?.champ || "p-vente").replace("<button ", o.manquant ? `<button data-de="${esc(o.manquant.de)}" ` : "<button ")}`);
    if (o.etat === "rien") return titre + dit(o.r.raison === "prix" ? "Aucun voisin ne paie plus que ce que " + (o.plusieurs ? "les producteurs touchent" : "le producteur touche") + " déjà." : o.r.raison === "voisin" ? `Aucun voisin n'y gagnerait ${nb(o.seuils.min_voisin)} € par an.` : o.r.raison === "producteur" ? `${esc(o.r.qui)} n'atteindrait pas son minimum : il lui manquerait <b class="nb">${euro(o.r.manque).replace("+", "")}</b> par an.` : `Aucun groupe ne suffit : il manque <b class="nb">${euro(o.r.manque).replace("+", "")}</b> par an.`) + garde(o.garde, o.plusieurs) + (o.r.raison === "prix" ? "" : seuils(o.seuils, o.plusieurs));
    if (o.etat === "pareil") return titre + dit("Ton calcul actuel est déjà le meilleur groupe trouvé.") + cles(o.r.cles, nommer) + garde(o.garde, o.plusieurs) + seuils(o.seuils, o.plusieurs) + (o.deja ? `<div class="gestes">${b("optQuitter", "Revenir au calcul habituel", "lien")}</div>` : "");
    if (o.etat !== "trouve") return "";
    const { r } = o, a = r.avant, vus = o.tout ? r.groupe : r.groupe.slice(0, 5), reste = r.groupe.length - vus.length;
    const lignes = [["Énergie partagée", mwh(a.total_kwh), mwh(r.total_kwh), `, ${nb(r.autoconsommation * 100)} % de la production`], ["Voisins à recruter", nb(a.nombre), nb(r.groupe.length)], [o.plusieurs ? "Gain des producteurs, ensemble" : "Gain du producteur", euro(a.gain_prod), euro(r.gain_prod)], ["Gain des voisins, tous ensemble", euro(a.gain_voisins), euro(r.gain_voisins)]];
    return `<h3>L'optimum trouvé</h3><ul class="ecarts" role="status">${lignes.map(([nom, x, y, plus = ""]) => `<li><span>${nom}</span> ${x === y ? "" : `<span class="nb">${x}</span> devient `}<b class="nb">${y}</b>${x === y ? ", inchangé" : ""}${plus}</li>`).join("")}</ul>
<p class="cap">Par an, estimé.${r.cas === "perdu" ? " Compté sans le complément de rémunération, par prudence." : r.cas === "garde" ? " Compté avec le complément de rémunération gardé." : ""}</p>${garde(o.garde, o.plusieurs)}
${r.proprietaires?.length > 1 ? `<h4>Chaque propriétaire</h4><ul class="opt">${r.proprietaires.map(p => `<li><span><strong>${esc(p.nom)}</strong></span><span><em class="nb ${K.couleur(p.euros[1])}">${euro(p.euros[1])}</em><span class="cap">par an</span></span></li>`).join("")}</ul>` : ""}
<h4>Qui, à quel prix</h4><ul class="opt">${vus.map(v => `<li><span><strong>${esc(nommer(v.cle))}</strong><span class="cap nb">${mwh(v.recu_kwh)} à ${nb(v.prix)} €/MWh${v.etat === "accord" ? ", déjà d'accord, garde son prix" : ""}</span></span><span><em class="nb">${euro(v.gain)}</em><span class="cap">par an pour lui</span></span></li>`).join("")}</ul>${reste ? `<p>${b("optTout", `Voir ${reste > 1 ? `les ${nb(reste)} autres` : "le dernier"}`, "lien")}</p>` : ""}
${o.seul ? `<p class="cap">${esc(nommer(o.seul.cle))} porte ${nb(o.seul.part * 100)} % de l'énergie : sans lui, tout est à refaire.</p>` : ""}
${cles(r.cles, nommer)}${seuils(o.seuils, o.plusieurs)}
<div class="gestes">${b("optPrendre", "Prendre cet optimum", "pilule pleine")}${b("optGarder", "Garder l'actuel")}${o.claude ? b("optExpliquer", "Avis de Claude", "lien") : ""}</div>`;
  }
  return { html };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./plan.js")] : [Calculs, Plan]));
if (typeof module !== "undefined") module.exports = OptimumVue;
