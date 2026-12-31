/* L'écran du business plan : la centrale sans l'opération, puis avec, en scénario normal et optimiste. On y lit, on n'y écrit rien. Aucun calcul ici, tout vient de finance.js. Testé par tests/test_plan_complet.py.
   vue : { manque, d, etude, prix: [[hiver, été] du normal, de l'optimiste], reponses: { oui, reste, non }, effets(), etat: { neuve, support }, liste, hyp, corrections, id, projet, portee, ouverts, exemple, excel }. effets n'est appelé que si le détail est ouvert : c'est le calcul le plus long.
   Dans une boucle, en plus : boucle { proprietaires, total, qui }. etude et d sont alors ceux du propriétaire lu, id sa première centrale. */
const PlanComplet = ((K, P, S, V) => {
  const { nb, euro } = K, { chiffre, abs } = P, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const colle = t => t.replace(/ ([:;])/g, "\u00a0$1"), cap = t => `<p class="cap">${colle(t)}</p>`, pc = v => v === null ? "Aucun" : v > 1000 ? "Plus de 1 000 %" : `${nb(v, Math.abs(v) < 100 ? 1 : 0)} %`, fois = v => v === null ? "Pas de prêt" : nb(v, 2), ans = v => v === null ? "Jamais" : v < 1 ? "Moins d'un an" : `${nb(v, 1).replace(",0", "")} an${v >= 2 ? "s" : ""}`, prix = v => v === null ? "Aucun" : `${nb(v)} €/MWh`, sans = t => `<span class="sans">Sans : <span class="nb">${t}</span></span>`;
  const ESTIME = { debut: "date de démarrage", production: "production", vente: "prix de vente", fin: "fin du contrat", voisins: "voisins" }, HEURES_MIN = 600;      // en France, même mal tournée, une centrale fait plus

  /* Ce que rapporte la centrale pendant le contrat, avant impôt et prêt : le même calcul que le verdict. */
  const contrat = v => Math.min(v.hyp.duree_ferme[1], v.etude.normal.sans.annees.length), rapporte = (r, cote, n, k = "ebe") => r[cote].annees.slice(0, n).reduce((s, a) => s + a[k], 0), ajoute = (r, n) => rapporte(r, "avec", n) - rapporte(r, "sans", n);
  const duree = n => n > 1 ? `${n} ans` : "1 an";
  /* Trois barres : le gris est le même partout, la couleur est ce que l'opération ajoute. En dessous, le prix de vente par saison. */
  function trois(v, e = v.etude) {
    const n = contrat(v), S = rapporte(e.normal, "sans", n), l = [["Sans ACC", 0, ""], ["Normal", ajoute(e.normal, n), "normal"], ["Optimiste", ajoute(e.optimiste, n), "optimiste"]], max = Math.max(1, S + Math.max(...l.map(x => x[1]), 0));
    const produit = rapporte(e.normal, "sans", n, "production"), tarif = produit ? rapporte(e.normal, "sans", n, "recettes") / produit * 1000 : null, p = v.d.voisins.length && v.prix || [null, null], rang = (t, f, c = "") => `<span class="cap">${t}</span>` + l.map((x, i) => `<span class="${c}">${f(x, i)}</span>`).join(""), h = x => Math.max(0, x / max * 100).toFixed(1);
    return `<div class="g-trois" role="group" aria-label="Résultat de la centrale sur ${duree(n)}, en trois scénarios">${rang("", x => x[0], "cap")}${rang(duree(n), ([, g, c], i) => i ? `<b class="nb ${g < 0 ? "neg" : c}">${euro(g)}</b>` : `<b class="nb">${euro(S).replace(/^\+/, "")}</b>`)}${rang("", ([, g, c]) => `<i class="tour" aria-hidden="true"><i class="haut ${c}" style="height:${h(g)}%"></i><i class="bas" style="height:${h(S + Math.min(0, g))}%"></i></i>`)}${p[0] ? [["Hiver", 0], ["Été", 1]].map(([t, k]) => rang(t, (_, i) => { const x = i ? p[i - 1]?.[k] : tarif; return x === null || x === undefined ? "" : `<b class="nb">${nb(x)} €</b>`; }, "prix")).join("") : ""}</div>${p[0] ? '<p class="cap droite">Prix de vente par MWh</p>' : ""}${cap("Avant impôt et prêt. Estimé, hors TVA.")}`;
  }
  /* Qui a dit quoi. Les réponses et les prix se règlent dans Prospect. */
  function reponses(v) {
    const r = v.reponses; if (!r) return ""; const n = r.oui + r.reste + r.non; if (!n) return `<div class="reponses">${P.versOnglet("recruter", "Ouvrir Prospect")}</div>`;
    return `<div class="g-suite" role="img" aria-label="${r.oui} d'accord, ${r.reste} à recruter, ${r.non} refus">${[[r.oui, "bon"], [r.reste, "attente"], [r.non, "moyen"]].map(([k, c]) => k ? `<i class="${c}" style="flex:${k}"></i>` : "").join("")}</div><div class="reponses"><span><span class="nb">${nb(r.oui)}</span> d'accord sur <span class="nb">${nb(n)}</span></span>${P.versOnglet("recruter", "Ouvrir Prospect")}</div>`;
  }

  /* Ce qu'a gagné le propriétaire depuis le départ : sans l'opération, puis les deux scénarios. */
  function courbe(...cotes) {
    const [x] = cotes, l = cotes.map(c => [c.flux_apport[0], ...c.annees.map(a => a.tresorerie)]), tous = l.flat(), haut = Math.max(0, ...tous), bas = Math.min(0, ...tous), large = haut - bas || 1, L = 300, H = 120, n = x.annees.length, pas = L / n, NOMS = [["sans", "Sans ACC"], ["normal", "Normal"], ["optimiste", "Optimiste"]];
    const px = i => (i * pas).toFixed(1), py = v => (4 + (haut - v) / large * (H - 8)).toFixed(1), trace = p => p.map((v, i) => `${i ? "L" : "M"}${px(i)} ${py(v)}`).join(""), an = i => i ? x.annees[i - 1].annee : "Au départ", dit = i => l.map((p, k) => `${NOMS[k][1]} : ${euro(p[i])}`).join(", ");
    return `<div class="g-cumul"><svg viewBox="0 0 ${L} ${H}" preserveAspectRatio="none" role="img" aria-label="Ce qui reste au propriétaire en ${an(n)}. ${esc(dit(n))}."><line class="zero" x1="0" x2="${L}" y1="${py(0)}" y2="${py(0)}" stroke="var(--ref)" vector-effect="non-scaling-stroke"/>${l.map((p, k) => `<path class="t-${NOMS[k][0]}" d="${trace(p)}" fill="none" vector-effect="non-scaling-stroke"/>`).reverse().join("")}
${l[0].map((_, i) => `<rect class="an" x="${Math.max(0, i * pas - pas / 2).toFixed(1)}" y="0" width="${pas.toFixed(1)}" height="${H}"><title>${an(i)}. ${dit(i)}</title></rect>`).join("")}</svg><span class="zero cap" style="${l[0][0] ? "" : "left:auto;right:0;"}top:${(+py(0) / H * 100).toFixed(1)}%">0 €</span></div>
<p class="cap heures"><span>Départ</span><span>${an(Math.round(n / 2))}</span><span>${an(n)}</span></p>
<p class="leg">${l.map((p, k) => `<span><i class="trait ${NOMS[k][0]}"></i>${NOMS[k][1]}, <b class="nb">${euro(p.at(-1))}</b></span>`).join("")}</p>`;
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
    if (!d.voisins.length) l.push(point("", "Aucun voisin retenu : voici la centrale seule."));
    return l.join("");
  }
  /* Les indicateurs du scénario normal, avec leur nom de métier. Une centrale en service est déjà payée : ni TRI, ni ROI. */
  function chiffres(v) {
    const r = v.etude.normal, { sans: x, avec: y } = r, pret = v.corrections[v.id]?.pret_reste ?? v.corrections.tous?.pret_reste, connu = v.d.neuve || y.dscr_min !== null || pret !== undefined, n = x.annees.length;
    const van = chiffre(`VAN, sur ${n} ans`, euro(y.van), sans(euro(x.van))), cout = chiffre("Coût de production", prix(r.cout_kwh), v.d.neuve ? "construction comprise, avant impôt" : "d'ici la fin, avant impôt"), mini = chiffre("Prix minimum aux voisins", prix(r.prix_min), plusieurs(v) ? "en dessous, il y perd" : "en dessous, la centrale y perd");
    const dscr = chiffre("DSCR, année la plus basse", connu ? fois(y.dscr_min) : "Inconnu", !connu ? vers(v, "parametres", "Écrire son prêt", "bp-pret_reste", "Prêt en cours") : y.dscr_min === null ? "" : `la banque demande ${nb(v.hyp.dscr?.[1] ?? 1.2, 2)}`);
    return `<div class="g-chiffres">${v.d.neuve ? van + chiffre("TRI du projet", pc(y.tri_projet), sans(pc(x.tri_projet))) + chiffre("TRI de l'apport", pc(y.tri_apport), sans(pc(x.tri_apport))) + chiffre("ROI, temps pour récupérer l'apport", ans(y.retour), sans(ans(x.retour))) + dscr + cout + mini
      : van + dscr + cout + mini}</div>${v.d.neuve ? "" : cap(plusieurs(v) ? "Pas de TRI ni de ROI : une centrale au moins est déjà construite, et l'opération ne demande pas de mise au départ." : "Pas de TRI ni de ROI : la centrale est déjà construite, et l'opération ne demande pas de mise au départ.")}`;
  }
  const sens = v => cap(`VAN : ${v.d.neuve ? "tout ce qu'elle rapporte moins ce qu'elle coûte, en euros d'aujourd'hui" : "ce que la centrale rapportera d'ici la fin, si on le touchait maintenant"}. TRI : le rendement par an. DSCR : ce que la centrale gagne, divisé par ce qu'elle rembourse. ROI : le temps pour récupérer la mise.`);

  /* ---------- Une boucle : un plan par propriétaire, et le total ---------- */
  const plusieurs = v => (v.etude?.ids?.length || 1) > 1, vers = (v, ...a) => P.versOnglet(...a).replace("<button ", v.boucle ? `<button data-de="${esc(v.id)}" ` : "<button ");
  const quel = v => v.boucle ? V.choisir("qui", "Le plan de", [...v.boucle.proprietaires.map(p => [p.id, p.nom]), ["total", "Toute la boucle"]], v.boucle.qui === "total" ? "total" : v.etude.id) : "";
  /* Celui qui perd se lit sur tous les plans : sans lui, pas de boucle. */
  const perdants = v => { const n = contrat(v); return (v.boucle?.proprietaires || []).filter(p => ajoute(p.normal, n) < -100 * n).map(p => point("moyen", `<b>${esc(p.nom)}</b> y perd environ <b class="nb">${abs(ajoute(p.normal, n))}</b> en scénario normal : change les prix, ou retire-le.`)).join(""); };
  function tout(v) {
    const { proprietaires: l, total } = v.boucle, n = contrat(v), E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, gain = g => D(`<span class="${K.couleur(g)}">${euro(g)}</span>`);
    const rang = (nom, r, h) => `<tr><th scope="row" class="long">${h ? `<b>${nom}</b>` : esc(nom)}</th>${D(nb(r.normal.avec.annees[0].partage_kwh / 1000))}${gain(ajoute(r.normal, n))}${gain(ajoute(r.optimiste, n))}</tr>`;
    return `${trois(v, total)}${reponses(v)}${perdants(v)}
<h4>Chaque propriétaire, sur ${duree(n)}</h4><div class="tableau serre" tabindex="0" role="region" aria-label="Chaque propriétaire"><table><thead><tr>${E("Propriétaire", 1)}${E("Partagé, MWh")}${E("Normal")}${E("Optimiste")}</tr></thead><tbody>${l.map(p => rang(p.nom, p)).join("")}${rang("Toute la boucle", total, true)}</tbody></table></div>${cap("Partagé : la première année, en scénario normal. Chacun garde son contrat, son prêt et son impôt.")}${v.excel ? cap("Pour l'Excel, choisis un propriétaire.") : ""}`;
  }

  /* Ce qui pèse le plus et que personne n'a encore confirmé. */
  function demander(v) {
    const vu = k => (v.corrections[v.id]?.[k] ?? v.corrections.tous?.[k]) !== undefined;
    return S.points("À demander", (v.d.neuve ? [!vu("invest") && "Le devis de construction", !vu("raccordement") && "Le devis de raccordement d'Enedis", !vu("taux") && "Une offre de prêt de la banque", !vu("tarif_neuf") && !v.d.vente && "Son prix de vente : tarif ou appel d'offres"]
      : [!vu("pret_reste") && "Son prêt restant : compté à 0 € pour l'instant", !vu("maintenance") && "Ses vraies charges : entretien, assurance, loyer", !vu("valeur_nette") && "Sa valeur comptable restante : comptée à 0 €, donc l'impôt au plus haut"]).filter(Boolean), "coches");
  }

  function detail(v) {
    const { normal: r, optimiste: o } = v.etude, y = r.avec, x = v.effets(), E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, rang = (t, f) => `<tr><th scope="row" class="long">${t}</th>${[r.sans, r.avec, o.avec].map(c => D(f(c))).join("")}</tr>`, fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    const borne = b => ({ ...b, bas: Math.min(0, b.bas), haut: Math.max(0, b.haut) });
    return `${sens(v)}<h4>Les trois scénarios, sur ${y.annees.length} ans</h4><div class="tableau serre" tabindex="0" role="region" aria-label="Les trois scénarios"><table><thead><tr>${E("", 1)}${E("Sans ACC")}${E("Normal")}${E("Optimiste")}</tr></thead><tbody>${rang("VAN", c => euro(c.van))}${rang("Reste, après impôt et prêt", c => euro(c.tresorerie))}${v.d.neuve ? rang("TRI de l'apport", c => pc(c.tri_apport)) : ""}${y.dscr_min === null ? "" : rang("DSCR", c => fois(c.dscr_min))}</tbody></table></div>
<h4>Ce qui peut arriver</h4>${cap("Effet sur la VAN, en scénario normal.")}${P.ecarts(x.scenarios.map(s => borne({ nom: s.nom, note: "", bas: s.ecart, haut: s.ecart })))}
<h4>Ce qui change tout</h4>${x.bascules.length ? P.ecarts(x.bascules.slice(0, 6).map(b => borne({ ...b, note: "" }))) : cap("Aucun : tous les réglages sont fixés par toi.")}
${v.d.neuve || r.dette ? `<h4>L'argent au départ</h4><dl class="faits">${v.d.neuve ? `${fait("Investissement", abs(y.investissement))}${fait(`Prêt, sur ${nb(r.duree_pret)} ans`, abs(r.dette))}${fait("Apport", abs(y.apport))}${y.pret_possible === null ? "" : fait("Prêt que la centrale peut porter", abs(y.pret_possible))}` : fait("Prêt restant", abs(r.dette))}${fait("Remboursement par an", abs(r.annuite))}</dl>` : ""}
<h4>Année par année, en scénario normal</h4><div class="tableau" tabindex="0" role="region" aria-label="Année par année"><table><thead><tr>${E("Année", 1)}${E("Produit, MWh")}${E("Partagé, MWh")}${E("Recettes")}${E("Charges")}${E("Impôt")}${E("Prêt")}${E("Reste")}${E("Cumul")}</tr></thead><tbody>${y.annees.map(a => `<tr><th scope="row">${a.annee}</th>${D(nb(a.production / 1000))}${D(nb(a.partage_kwh / 1000))}${D(abs(a.recettes))}${D(euro(-a.charges - a.charges_acc))}${D(euro(-a.impot))}${D(euro(-a.annuite))}${D(euro(a.flux))}${D(euro(a.tresorerie))}</tr>`).join("")}</tbody></table></div>
${cap("Pas compté : la TVA, la taxe foncière, le démontage, la valeur de la centrale après l'étude.")}`;
  }

  const excel = v => v.excel ? `<div class="gestes"><button class="pilule pleine" data-fiche="bpcExcel" data-f="bpc-excel">Enregistrer en Excel</button></div>${v.exemple || !v.d.voisins.length ? "" : cap("Les voisins y sont nommés : à garder pour toi.")}<p class="cap" id="bpc-enregistre" role="status"></p>` : "";
  const bouton = t => `<div class="gestes"><button class="pilule" data-fiche="bpcExemple" data-f="bpc-exemple">${t}</button></div>`;
  /* Ce qui empêche le calcul : la phrase, l'explication, et le chemin vers le champ. */
  const MANQUE = { crete: ["Il manque sa puissance crête.", "Une opération se limite à moins de 5 MWc : sans elle, sa part est inconnue.", ["parametres", "Écrire sa puissance crête", "g-kwc"]], vente: ["Il manque son prix de vente actuel.", "Aucune estimation fiable n'existe pour cette centrale.", ["parametres", "Écrire son prix", "p-vente"]], date: ["Il manque sa date de mise en service.", "Si elle n'est pas construite, choisis « Neuve » dans Paramètres.", ["centrale", "Écrire sa date", "g-date"]], pret_ans: ["Il manque les années de prêt restantes.", "Sans elles, le résultat serait faux.", ["parametres", "Écrire la durée", "bp-pret_ans", "Prêt en cours"]] };
  const manque = (v, classe) => { const [t, note, [ou, quoi, champ, groupe]] = MANQUE[v.manque[0]]; const autre = v.qui && v.autre, geste = !autre ? P.versOnglet(ou, quoi, champ, groupe, classe) : ou === "centrale" ? `<button class="${classe}" type="button" data-id="${esc(v.id)}">Ouvrir sa fiche</button>` : P.versOnglet(ou, quoi, champ === "p-vente" ? "e-vente" : champ, groupe, classe).replace("<button ", `<button data-de="${esc(v.id)}" `); return `<p>${v.qui ? `<b>${esc(v.qui)}.</b> ` : ""}${t}</p>${cap(note)}<div class="gestes">${geste}</div>`; };
  function html(v) {
    if (!v.etude) return `<h3>Business plan</h3>${manque(v, "pilule pleine")}${v.d ? "" : bouton("Voir un exemple")}`;
    const o = v.ouverts.includes("complet"), r = v.etude; if (v.boucle?.qui === "total") return `${quel(v)}${tout(v)}`;
    return `${quel(v)}${plusieurs(v) ? cap(`${v.etude.ids.length} centrales du même propriétaire, impôt calculé une fois.`) : ""}${v.exemple ? `<p class="cap"><b>Exemple, chiffres inventés.</b></p>${bouton("Fermer l'exemple")}` : ""}${trois(v)}${reponses(v)}${perdants(v)}${avis(v)}
<h4>Les indicateurs, en scénario normal</h4>${phrase(v)}${chiffres(v)}
<h4>Ce qui reste au propriétaire, cumulé</h4>${courbe(r.normal.sans, r.normal.avec, r.optimiste.avec)}${v.exemple ? "" : demander(v)}<div class="gestes">${vers(v, "parametres", "Changer les paramètres", "", "", "pilule")}</div>${excel(v)}${v.exemple ? "" : cap("Pour décider, pas un dossier de banque.")}<button class="deplier" id="bpc-tout" data-fiche="bpOuvrir" data-v="complet" data-f="bpc-tout" aria-expanded="${o}">${o ? "Replier" : "Tout voir : scénarios, risques, années"}</button>${o ? detail(v) : ""}`;
  }
  /* En haut de Paramètres : les chiffres qui bougent quand on change une valeur, sans quitter l'onglet. */
  const chacun = v => v.boucle?.proprietaires.length > 1;      // plusieurs propriétaires : un chiffre chacun
  function cles(v) {
    if (!v.etude) return manque(v, "lien"); const n = contrat(v), r = v.etude, g = x => euro(ajoute(x, n)), fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    return `${v.exemple ? cap("<b>Exemple, chiffres inventés.</b>") : ""}<dl class="cles">${chacun(v) ? v.boucle.proprietaires.map(p => fait(esc(p.nom), g(p.normal))).join("") : fait("Normal", g(r.normal)) + fait("Optimiste", g(r.optimiste)) + fait("Prix minimum", prix(r.normal.prix_min))}</dl>${cap(chacun(v) ? `Ce que l'opération ajoute à chacun sur ${duree(n)}, en scénario normal.` : `Normal et optimiste : ce que l'opération ajoute sur ${duree(n)}.`)}`;
  }
  const centrale = v => choix(v.etat);
  return { html, cles, centrale, courbe, trois, reponses };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./plan.js"), require("./schemas.js"), require("./boucle-vue.js")] : [Calculs, Plan, Schemas, BoucleVue]));
if (typeof module !== "undefined") module.exports = PlanComplet;
