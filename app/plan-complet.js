/* L'écran du business plan : le bonus de l'opération, en scénario normal et optimiste, puis d'où il vient. Une centrale neuve montre en plus le projet entier. Ni prêt ni apport. On y lit, on n'y écrit rien. Aucun calcul ici, tout vient de finance.js. Testé par tests/test_plan_complet.py.
   vue : { manque, d, etude, prix: [[hiver, été] du normal, de l'optimiste], reponses: { oui, reste, non }, effets(), etat: { neuve, support }, liste, hyp, corrections, id, projet, portee, ouverts, exemple, excel }. effets n'est appelé que si le détail est ouvert : c'est le calcul le plus long.
   Dans une boucle, en plus : boucle { proprietaires, total, qui }. etude et d sont alors ceux du propriétaire lu, id sa première centrale. */
const PlanComplet = ((K, P, S, V) => {
  const { nb, euro } = K, { chiffre, abs } = P, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const colle = t => t.replace(/ ([:;])/g, "\u00a0$1"), cap = t => `<p class="cap">${colle(t)}</p>`, pc = v => v === null ? "Aucun" : v > 1000 ? "Plus de 1 000 %" : `${nb(v, Math.abs(v) < 100 ? 1 : 0)} %`, ans = v => v === null ? "Jamais" : v < 1 ? "Moins d'un an" : `${nb(v, 1).replace(",0", "")} an${v >= 2 ? "s" : ""}`, prix = v => v === null ? "Aucun" : `${nb(v)} €/MWh`, sans = t => `<span class="sans">Sans : <span class="nb">${t}</span></span>`;
  const ESTIME = { debut: "date de démarrage", production: "production", vente: "prix de vente", fin: "fin du contrat", voisins: "voisins" }, HEURES_MIN = 600;      // en France, même mal tournée, une centrale fait plus

  /* Le bonus : ce que l'opération ajoute par an, en moyenne sur le contrat, avant impôt. Le même calcul que le verdict. */
  const contrat = v => Math.min(v.hyp.duree_ferme[1], v.etude.normal.sans.annees.length), moyen = (r, cote, n, f) => r[cote].annees.slice(0, n).reduce((s, a) => s + f(a), 0) / n, ajoute = (r, n) => moyen(r, "avec", n, a => a.ebe) - moyen(r, "sans", n, a => a.ebe);
  const duree = n => n > 1 ? `${n} ans` : "1 an";
  function bonus(v, e = v.etude) {
    const n = contrat(v), r = e.normal, g = [ajoute(r, n), ajoute(e.optimiste, n)], x = f => moyen(r, "avec", n, f), saison = p => p ? `Hiver ${nb(p[0])} €, été ${nb(p[1])} € par MWh` : "", moins = k => euro(-k), kwh = r.avec.annees[0].partage_kwh;
    if (!v.d.voisins.length) return `<h3>Pas de bonus pour l'instant</h3>${cap("Aucun voisin retenu à ces prix.")}`;
    return `<h3>Le bonus de l'ACC, par an</h3>${S.mesures([["Normal", 0], ["Optimiste", 1]].map(([nom, i]) => ({ nom, val: euro(g[i]), cap: saison(v.prix?.[i]), ton: K.couleur(g[i]), de: g[i], sorte: "vert" })))}${cap(`En moyenne ${n < v.hyp.duree_ferme[1] ? `sur ${duree(n)}, la durée étudiée` : `sur ${duree(n)} de contrat`}. Avant impôt, estimé, hors TVA.`)}
<h4>D'où il vient, en normal</h4>${S.mesures([{ nom: "Vendu aux voisins", val: abs(x(a => a.ventes_acc)), cap: `${nb(kwh / 1000)} MWh la première année`, de: x(a => a.ventes_acc) }, { nom: "Touché sans l'ACC", val: moins(x(a => a.renonce)), cap: "Pour la même énergie", de: x(a => a.renonce), sorte: "gris" }, { nom: "Frais de l'ACC", val: moins(x(a => a.charges_acc)), cap: "Gestion, commission, etc.", de: x(a => a.charges_acc), sorte: "gris" }, { nom: "Bonus", val: euro(g[0]), ton: K.couleur(g[0]), de: g[0], sorte: "vert" }])}`;
  }
  /* Qui a dit quoi. Les réponses et les prix se règlent dans Prospect. */
  function reponses(v) {
    const r = v.reponses; if (!r) return ""; const n = r.oui + r.reste + r.non; if (!n) return `<div class="reponses">${P.versOnglet("recruter", "Ouvrir Prospect")}</div>`;
    return `<div class="g-suite" role="img" aria-label="${r.oui} d'accord, ${r.reste} à recruter, ${r.non} refus">${[[r.oui, "bon"], [r.reste, "attente"], [r.non, "moyen"]].map(([k, c]) => k ? `<i class="${c}" style="flex:${k}"></i>` : "").join("")}</div><div class="reponses"><span><span class="nb">${nb(r.oui)}</span> d'accord sur <span class="nb">${nb(n)}</span></span>${P.versOnglet("recruter", "Ouvrir Prospect")}</div>`;
  }

  const seg = (nom, l, choisi, cle) => `<div class="seg fixe" role="radiogroup" aria-label="${nom}">${l.map((t, i) => `<button role="radio" aria-checked="${choisi === i}" tabindex="${choisi === i ? 0 : -1}" data-fiche="bpcFait" data-${cle}="${i}" data-f="bpc-${cle}-${i}">${t}</button>`).join("")}</div>`;
  const choix = d => `<div class="ligne-choix">${seg("Centrale en service ou neuve", ["En service", "Neuve"], d.neuve ? 1 : 0, "neuve")}${d.neuve ? seg("Support de la centrale", ["Toiture", "Ombrière", "Sol"], d.support, "support") : ""}</div>`;

  /* Une centrale à construire : la première question est ce qu'elle rapporte, avec ou sans opération. */
  function phrase(v) {
    if (!v.d.neuve) return ""; const { sans, avec } = v.etude.normal; return `<p class="bp-phrase">Sur ${sans.annees.length} ans, construire ${plusieurs(v) ? "ces centrales" : "cette centrale"} ${avec.van >= 0 ? "rapporte" : "fait perdre"} environ <b class="nb">${abs(avec.van)}</b>.</p>`;
  }
  const point = (sorte, t) => `<p class="bp-depart"><i class="pt ${sorte}"></i><span>${colle(t)}</span></p>`;
  function avis(v) {
    const { d } = v, h = d.kwh_an / d.kw, l = [];
    if (d.estimes.length) l.push(point("creux", `Estimé : ${d.estimes.map(k => ESTIME[k]).join(", ")}.`));
    if (h < HEURES_MIN) l.push(point("moyen", `Production trop faible pour être vraie : <b class="nb">${nb(h)}</b> heures par an, il en faut plus de ${HEURES_MIN}. Corrige-la dans l'onglet Analyse.`));
    return l.join("");
  }
  /* Une centrale en service est déjà payée : seul le bonus compte. Une neuve montre le projet entier, avec et sans l'opération. */
  function chiffres(v) {
    const r = v.etude.normal, { sans: x, avec: y } = r, partage = v.d.voisins.length > 0, gagne = partage ? chiffre("VAN du bonus", euro(r.gain_van), `contrat de ${duree(contrat(v))}, après impôt`) : "", mini = partage ? chiffre("Prix minimum aux voisins", prix(r.prix_min), plusieurs(v) ? "en dessous, il y perd" : "en dessous, la centrale y perd") : "", seule = t => partage ? sans(t) : "";
    if (!v.d.neuve) return partage ? `<h4>Les indicateurs, en normal</h4><div class="g-chiffres">${gagne}${mini}</div>${cap(y.investissement ? `Une de ses centrales est neuve : ${abs(y.investissement)} à investir. Sa VAN et son TRI se lisent hors de la boucle, sur sa propre fiche.` : "L'investissement de départ ne change pas.")}` : "";
    return `<h4>Le projet, ${partage ? "avec l'ACC en normal" : "sans ACC"}</h4>${phrase(v)}<div class="g-chiffres">${chiffre("Investissement", abs(y.investissement), "raccordement compris")}${chiffre(`VAN, sur ${x.annees.length} ans`, euro(y.van), seule(euro(x.van)))}${chiffre("TRI du projet", pc(y.tri), seule(pc(x.tri)))}${chiffre("ROI, temps de retour", ans(y.retour), seule(ans(x.retour)))}${chiffre("Coût de production", prix(r.cout_kwh), "construction comprise, avant impôt")}${gagne}${mini}</div>`;
  }
  const sens = v => cap(v.d.neuve ? "VAN : tout ce qu'elle rapporte moins ce qu'elle coûte, en euros d'aujourd'hui. TRI : le rendement par an. ROI : le temps pour récupérer l'investissement." : "VAN du bonus : ce que l'opération ajoute, impôt payé, en euros d'aujourd'hui.");

  /* ---------- Une boucle : un plan par propriétaire, et le total ---------- */
  const plusieurs = v => (v.etude?.ids?.length || 1) > 1, vers = (v, ...a) => P.versOnglet(...a).replace("<button ", v.boucle ? `<button data-de="${esc(v.id)}" ` : "<button ");
  const quel = v => v.boucle ? V.choisir("qui", "Le plan de", [...v.boucle.proprietaires.map(p => [p.id, p.nom]), ["total", "Toute la boucle"]], v.boucle.qui === "total" ? "total" : v.etude.id) : "";
  /* Celui qui perd se lit sur tous les plans : sans lui, pas de boucle. */
  const perdants = v => { const n = contrat(v); return (v.boucle?.proprietaires || []).filter(p => ajoute(p.normal, n) < -100).map(p => point("moyen", `<b>${esc(p.nom)}</b> y perd environ <b class="nb">${abs(ajoute(p.normal, n))}</b> par an en scénario normal : change les prix, ou retire-le.`)).join(""); };
  function tout(v) {
    const { proprietaires: l, total } = v.boucle, n = contrat(v), E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, gain = g => D(`<span class="${K.couleur(g)}">${euro(g)}</span>`);
    const rang = (nom, r, h) => `<tr><th scope="row" class="long">${h ? `<b>${nom}</b>` : esc(nom)}</th>${D(nb(r.normal.avec.annees[0].partage_kwh / 1000))}${gain(ajoute(r.normal, n))}${gain(ajoute(r.optimiste, n))}</tr>`;
    return `${bonus(v, total)}${reponses(v)}${perdants(v)}
<h4>Chaque propriétaire, par an</h4><div class="tableau serre" tabindex="0" role="region" aria-label="Chaque propriétaire"><table><thead><tr>${E("Propriétaire", 1)}${E("Partagé, MWh")}${E("Normal")}${E("Optimiste")}</tr></thead><tbody>${l.map(p => rang(p.nom, p)).join("")}${rang("Toute la boucle", total, true)}</tbody></table></div>${cap("Partagé : la première année, en scénario normal. Chacun garde son contrat et son impôt.")}${v.excel ? cap("Pour l'Excel, choisis un propriétaire.") : ""}`;
  }

  /* Ce qui pèse le plus et que personne n'a encore confirmé. */
  function demander(v) {
    const vu = k => (v.corrections[v.id]?.[k] ?? v.corrections.tous?.[k]) !== undefined;
    return v.d.neuve ? S.points("À demander", [!vu("invest") && "Le devis de construction", !vu("raccordement") && "Le devis de raccordement d'Enedis", !vu("tarif_neuf") && !v.d.vente && "Son prix de vente : tarif ou appel d'offres"].filter(Boolean), "coches") : "";
  }

  function detail(v) {
    const { normal: r, optimiste: o } = v.etude, y = r.avec, n = contrat(v), neuve = v.d.neuve, x = v.effets(), E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, borne = b => ({ ...b, note: "", bas: Math.min(0, b.bas), haut: Math.max(0, b.haut) });
    const table = (nom, tetes, corps) => `<div class="tableau${tetes.length < 5 ? " serre" : ""}" tabindex="0" role="region" aria-label="${nom}"><table><thead><tr>${tetes.map((t, i) => E(t, !i)).join("")}</tr></thead><tbody>${corps.map(([t, ...l]) => `<tr><th scope="row"${tetes.length < 5 ? ' class="long"' : ""}>${t}</th>${l.map(D).join("")}</tr>`).join("")}</tbody></table></div>`, trois = (t, f) => [t, ...[r.sans, r.avec, o.avec].map(f)];
    return `${sens(v)}${neuve ? `<h4>Les trois scénarios, sur ${y.annees.length} ans</h4>${table("Les trois scénarios", ["", "Sans ACC", "Normal", "Optimiste"], [trois("VAN", c => euro(c.van)), trois("TRI", c => pc(c.tri)), trois("Temps de retour", c => ans(c.retour))])}`
      : `<h4>Les deux scénarios</h4>${table("Les deux scénarios", ["", "Normal", "Optimiste"], [["Bonus par an", euro(ajoute(r, n)), euro(ajoute(o, n))], ["VAN du bonus", euro(r.gain_van), euro(o.gain_van)]])}`}
<h4>Ce qui peut arriver</h4>${cap(`Effet sur la VAN ${neuve ? "du projet" : "du bonus"}, en scénario normal.`)}${x.scenarios.length ? P.ecarts(x.scenarios.map(s => borne({ nom: s.nom, bas: s.ecart, haut: s.ecart }))) : ""}
<h4>Ce qui change tout</h4>${x.bascules.length ? P.ecarts(x.bascules.slice(0, 6).map(borne)) : cap("Aucun réglage ne pèse plus de 50 €.")}
<h4>Année par année, en scénario normal</h4>${neuve ? table("Année par année", ["Année", "Produit, MWh", "Partagé, MWh", "Recettes", "Charges", "Impôt", "Reste", "Cumul"], y.annees.map(a => [a.annee, nb(a.production / 1000), nb(a.partage_kwh / 1000), abs(a.recettes), euro(-a.charges - a.charges_acc), euro(-a.impot), euro(a.flux), euro(a.cumul)]))
      : table("Année par année", ["Année", "Partagé, MWh", "Vendu", "Touché sans l'ACC", "Frais", "Bonus"], y.annees.slice(0, n).map((a, i) => [a.annee, nb(a.partage_kwh / 1000), abs(a.ventes_acc), euro(-a.renonce), euro(-a.charges_acc), euro(a.ebe - r.sans.annees[i].ebe)]))}
${cap(neuve ? "Pas compté : la TVA, la taxe foncière, le démontage, la valeur de la centrale après l'étude." : "Avant impôt. Pas compté : la TVA.")}`;
  }

  const excel = v => v.excel ? `<div class="gestes"><button class="pilule pleine" data-fiche="bpcExcel" data-f="bpc-excel">Enregistrer en Excel</button></div>${v.exemple || !v.d.voisins.length ? "" : cap("Les voisins y sont nommés : à garder pour toi.")}<p class="cap" id="bpc-enregistre" role="status"></p>` : "";
  const bouton = t => `<div class="gestes"><button class="pilule" data-fiche="bpcExemple" data-f="bpc-exemple">${t}</button></div>`;
  /* Ce qui empêche le calcul : la phrase, l'explication, et le chemin vers le champ. */
  const MANQUE = { crete: ["Il manque sa puissance crête.", "Une opération se limite à moins de 5 MWc : sans elle, sa part est inconnue.", ["parametres", "Écrire sa puissance crête", "g-kwc"]], vente: ["Il manque son prix de vente actuel.", "Aucune estimation fiable n'existe pour cette centrale.", ["parametres", "Écrire son prix", "p-vente"]], date: ["Il manque sa date de mise en service.", "Si elle n'est pas construite, choisis « Neuve » dans Paramètres.", ["centrale", "Écrire sa date", "g-date"]] };
  const manque = (v, classe) => { const [t, note, [ou, quoi, champ, groupe]] = MANQUE[v.manque[0]]; const autre = v.qui && v.autre, geste = !autre ? P.versOnglet(ou, quoi, champ, groupe, classe) : ou === "centrale" ? `<button class="${classe}" type="button" data-id="${esc(v.id)}">Ouvrir sa fiche</button>` : P.versOnglet(ou, quoi, champ === "p-vente" ? "e-vente" : champ, groupe, classe).replace("<button ", `<button data-de="${esc(v.id)}" `); return `<p>${v.qui ? `<b>${esc(v.qui)}.</b> ` : ""}${t}</p>${cap(note)}<div class="gestes">${geste}</div>`; };
  function html(v) {
    if (!v.etude) return `<h3>Business plan</h3>${manque(v, "pilule pleine")}${v.d ? "" : bouton("Voir un exemple")}`;
    /* Déjà payée et sans voisin : rien à détailler. */
    const o = v.ouverts.includes("complet"), rien = !v.d.neuve && !v.d.voisins.length; if (v.boucle?.qui === "total") return `${quel(v)}${tout(v)}`;
    return `${quel(v)}${plusieurs(v) ? cap(`${v.etude.ids.length} centrales du même propriétaire, impôt calculé une fois.`) : ""}${v.exemple ? `<p class="cap"><b>Exemple, chiffres inventés.</b></p>${bouton("Fermer l'exemple")}` : ""}${bonus(v)}${reponses(v)}${perdants(v)}${avis(v)}
${chiffres(v)}${v.exemple ? "" : demander(v)}<div class="gestes">${vers(v, "parametres", "Changer les paramètres", "", "", "pilule")}</div>${rien ? "" : `${excel(v)}${v.exemple ? "" : cap("Pour décider, pas un dossier de banque.")}<button class="deplier" id="bpc-tout" data-fiche="bpOuvrir" data-v="complet" data-f="bpc-tout" aria-expanded="${o}">${o ? "Replier" : "Tout voir : scénarios, risques, années"}</button>${o ? detail(v) : ""}`}`;
  }
  /* En haut de Paramètres : les chiffres qui bougent quand on change une valeur, sans quitter l'onglet. */
  const chacun = v => v.boucle?.proprietaires.length > 1;      // plusieurs propriétaires : un chiffre chacun
  function cles(v) {
    if (!v.etude) return manque(v, "lien"); const n = contrat(v), r = v.etude, g = x => euro(ajoute(x, n)), fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    return `${v.exemple ? cap("<b>Exemple, chiffres inventés.</b>") : ""}<dl class="cles">${chacun(v) ? v.boucle.proprietaires.map(p => fait(esc(p.nom), g(p.normal))).join("") : fait("Normal", g(r.normal)) + fait("Optimiste", g(r.optimiste)) + fait("Prix minimum", prix(r.normal.prix_min))}</dl>${cap(chacun(v) ? "Le bonus de chacun par an, en scénario normal." : `Le bonus par an, en moyenne sur ${duree(n)} de contrat.`)}`;
  }
  const centrale = v => choix(v.etat);
  return { html, cles, centrale, bonus, reponses };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./plan.js"), require("./schemas.js"), require("./boucle-vue.js")] : [Calculs, Plan, Schemas, BoucleVue]));
if (typeof module !== "undefined") module.exports = PlanComplet;
