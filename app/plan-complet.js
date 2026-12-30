/* L'écran du plan complet : la centrale entière, avec et sans l'opération. Aucun calcul ici, tout vient de finance.js. Testé par tests/test_plan_complet.py.
   vue : { manque, d, etude, effets(), etat: { neuve, support }, liste, hyp, corrections, id, projet, portee, ouverts, exemple, excel }. effets n'est appelé que si le détail est ouvert : c'est le calcul le plus long.
   Dans une boucle, en plus : boucle { proprietaires, total, qui }. etude et d sont alors ceux du propriétaire lu, id sa première centrale. */
const PlanComplet = ((K, P, S, V) => {
  const { nb, euro } = K, { chiffre, abs } = P, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const colle = t => t.replace(/ ([:;])/g, "\u00a0$1"), cap = t => `<p class="cap">${colle(t)}</p>`, pc = v => v === null ? "Aucun" : v > 1000 ? "Plus de 1 000 %" : `${nb(v, Math.abs(v) < 100 ? 1 : 0)} %`, fois = v => v === null ? "Pas de prêt" : nb(v, 2), ans = v => v === null ? "Jamais" : v < 1 ? "Moins d'un an" : `${nb(v, 1).replace(",0", "")} an${v >= 2 ? "s" : ""}`, prix = v => v === null ? "Aucun" : `${nb(v)} €/MWh`, sans = t => `<span class="sans">Sans : <span class="nb">${t}</span></span>`;
  const ESTIME = { debut: "date de démarrage", production: "production", vente: "prix de vente", fin: "fin du contrat", frais_an: "frais de gestion", voisins: "voisins" }, HEURES_MIN = 600;      // en France, même mal tournée, une centrale fait plus

  /* Ce qu'a gagné le propriétaire depuis le départ : une ligne sans l'opération, une avec. */
  function courbe(x, y) {
    const l = [x, y].map(c => [c.flux_apport[0], ...c.annees.map(a => a.tresorerie)]), tous = l.flat(), haut = Math.max(0, ...tous), bas = Math.min(0, ...tous), large = haut - bas || 1, L = 300, H = 120, n = x.annees.length, pas = L / n;
    const px = i => (i * pas).toFixed(1), py = v => (4 + (haut - v) / large * (H - 8)).toFixed(1), trace = p => p.map((v, i) => `${i ? "L" : "M"}${px(i)} ${py(v)}`).join(""), an = i => i ? x.annees[i - 1].annee : "Au départ", [a, b] = l.map(p => p.at(-1));
    return `<div class="g-cumul"><svg viewBox="0 0 ${L} ${H}" preserveAspectRatio="none" role="img" aria-label="Ce qui reste au propriétaire en ${an(n)} : ${esc(euro(b))} avec l'opération, ${esc(euro(a))} sans."><line class="zero" x1="0" x2="${L}" y1="${py(0)}" y2="${py(0)}" stroke="var(--ref)" vector-effect="non-scaling-stroke"/><path d="${trace(l[1])}" fill="none" stroke="var(--g1)" stroke-width="2.5" vector-effect="non-scaling-stroke"/><path d="${trace(l[0])}" fill="none" stroke="var(--ref)" stroke-width="2" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/>
${l[0].map((v, i) => `<rect class="an" x="${Math.max(0, i * pas - pas / 2).toFixed(1)}" y="0" width="${pas.toFixed(1)}" height="${H}"><title>${an(i)} : ${euro(l[1][i])} avec, ${euro(v)} sans</title></rect>`).join("")}</svg><span class="zero cap" style="${l[0][0] ? "" : "left:auto;right:0;"}top:${(+py(0) / H * 100).toFixed(1)}%">0 €</span></div>
<p class="cap heures"><span>Départ</span><span>${an(Math.round(n / 2))}</span><span>${an(n)}</span></p>
<p class="leg"><span><i class="trait pris"></i>Avec l'opération, <b class="nb">${euro(b)}</b></span><span><i class="trait sans"></i>Sans, <b class="nb">${euro(a)}</b></span></p>`;
  }

  const seg = (nom, l, choisi, cle) => `<div class="seg fixe" role="radiogroup" aria-label="${nom}">${l.map((t, i) => `<button role="radio" aria-checked="${choisi === i}" tabindex="${choisi === i ? 0 : -1}" data-fiche="bpcFait" data-${cle}="${i}" data-f="bpc-${cle}-${i}">${t}</button>`).join("")}</div>`;
  const choix = d => `<div class="ligne-choix">${seg("Centrale en service ou neuve", ["En service", "Neuve"], d.neuve ? 1 : 0, "neuve")}${d.neuve ? seg("Support de la centrale", ["Toiture", "Ombrière", "Sol"], d.support, "support") : ""}</div>`;

  function phrase(v) {
    const { prudent, central: r, favorable } = v.etude, n = r.sans.annees.length, g = r.gain_van, bornes = [prudent.gain_van, g, favorable.gain_van], total = v.d.voisins.length, y = r.avec.van;
    const seule = v.d.neuve ? `Sur ${n} ans, construire ${plusieurs(v) ? "ces centrales" : "cette centrale"} ${y >= 0 ? "rapporte" : "fait perdre"} environ <b class="nb">${abs(y)}</b>.` : "";
    const op = !total ? "Aucun voisin retenu : voici la centrale seule." : Math.abs(g) < 1000 ? "L'opération n'y change presque rien." : `L'opération ${g > 0 ? "ajoute" : "coûte"} environ <b class="nb">${abs(g)}</b>${v.d.neuve ? "" : ` ${plusieurs(v) ? "à ses centrales" : "à la centrale"}, sur ${n} ans`}.`;
    return `<p class="bp-phrase">${[seule, op].filter(Boolean).join(" ")}</p>${total ? cap(`Entre <span class="nb">${euro(Math.min(...bornes))}</span> et <span class="nb">${euro(Math.max(...bornes))}</span> ajoutés par l'opération, si tout va mal ou bien.`) : ""}`;
  }
  const point = (sorte, t) => `<p class="bp-depart"><i class="pt ${sorte}"></i><span>${colle(t)}</span></p>`;
  function avis(v) {
    const { d } = v, p = v.etude.central.partis, n = d.voisins.length, h = d.kwh_an / d.kw, l = [];
    if (d.estimes.length) l.push(point("creux", `Estimé : ${d.estimes.map(k => ESTIME[k]).join(", ")}.`));
    if (h < HEURES_MIN) l.push(point("moyen", `Production trop faible pour être vraie : <b class="nb">${nb(h)}</b> heures par an, il en faut plus de ${HEURES_MIN}. Corrige-la dans l'onglet Analyse.`));
    if (p.length) l.push(point("moyen", p.length === n ? `En <b class="nb">${Math.max(...p.map(x => x.annee))}</b>, plus aucun voisin n'y gagne : le marché devient moins cher que la centrale.` : `${p.length} voisin${p.length > 1 ? "s" : ""} sur ${n} ${p.length > 1 ? "s'en vont" : "s'en va"}, le premier en <b class="nb">${Math.min(...p.map(x => x.annee))}</b>.`));
    return l.join("");
  }
  /* Les indicateurs, avec leur nom de métier. Une centrale en service est déjà payée : son TRI et son ROI sont ceux de l'opération. */
  function chiffres(v) {
    const r = v.etude.central, { sans: x, avec: y, operation: o } = r, op = r.montage > 0, pret = v.corrections[v.id]?.pret_reste ?? v.corrections.tous?.pret_reste, connu = v.d.neuve || y.dscr_min !== null || pret !== undefined;
    const van = chiffre("VAN", euro(y.van), sans(euro(x.van))), cout = chiffre("Coût de production", prix(r.cout_kwh), v.d.neuve ? "construction comprise, avant impôt" : "d'ici la fin, avant impôt"), mini = chiffre("Prix minimum aux voisins", prix(r.prix_min), plusieurs(v) ? "en dessous, il y perd" : "en dessous, la centrale y perd");
    const dscr = chiffre("DSCR, année la plus basse", connu ? fois(y.dscr_min) : "Inconnu", !connu ? vers(v, "parametres", "Écrire son prêt", "bp-pret_reste", "Prêt en cours") : y.dscr_min === null ? "" : `la banque demande ${nb(v.hyp.dscr?.[1] ?? 1.2, 2)}`), tri = chiffre("TRI de l'opération", op ? pc(o.tri) : "Aucun", op ? `sur seulement ${abs(r.montage)} de montage` : "aucun voisin retenu");
    return `<div class="g-chiffres">${v.d.neuve ? van + chiffre("TRI du projet", pc(y.tri_projet), sans(pc(x.tri_projet))) + chiffre("TRI de l'apport", pc(y.tri_apport), sans(pc(x.tri_apport))) + chiffre("ROI, temps pour récupérer l'apport", ans(y.retour), sans(ans(x.retour))) + dscr + tri + cout + mini
      : van + tri + chiffre("ROI de l'opération", op ? ans(o.retour) : "Aucun", "temps pour récupérer le montage") + dscr + cout + mini}</div>${v.d.neuve ? "" : cap(plusieurs(v) ? "TRI et ROI : l'opération seule. Une centrale au moins est déjà construite, son coût de départ est inconnu." : "TRI et ROI : l'opération seule. La centrale est déjà construite, son coût de départ est inconnu.")}`;
  }
  const sens = v => cap(`VAN : ${v.d.neuve ? "tout ce qu'elle rapporte moins ce qu'elle coûte, en euros d'aujourd'hui" : "ce que la centrale rapportera d'ici la fin, si on le touchait maintenant"}. TRI : le rendement par an. DSCR : ce que la centrale gagne, divisé par ce qu'elle rembourse. ROI : le temps pour récupérer la mise.`);

  /* ---------- Une boucle : un plan par propriétaire, et le total ---------- */
  const plusieurs = v => (v.etude?.ids?.length || 1) > 1, vers = (v, ...a) => P.versOnglet(...a).replace("<button ", v.boucle ? `<button data-de="${esc(v.id)}" ` : "<button ");
  const quel = v => v.boucle ? V.choisir("qui", "Le plan de", [...v.boucle.proprietaires.map(p => [p.id, p.nom]), ["total", "Toute la boucle"]], v.boucle.qui === "total" ? "total" : v.etude.id) : "";
  /* Celui qui perd se lit sur tous les plans : sans lui, pas de boucle. */
  const perdants = v => (v.boucle?.proprietaires || []).filter(p => p.central.gain_van < -1000).map(p => point("moyen", `<b>${esc(p.nom)}</b> y perd environ <b class="nb">${abs(p.central.gain_van)}</b> : change les prix, ou retire-le.`)).join("");
  function tout(v) {
    const { proprietaires: l, total } = v.boucle, n = total.central.sans.annees.length, g = total.central.gain_van, E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`;
    const rang = (nom, r, h) => `<tr><th scope="row" class="long">${h ? `<b>${nom}</b>` : esc(nom)}</th>${D(nb(r.avec.annees[0].partage_kwh / 1000))}${D(abs(r.montage))}${D(`<span class="${K.couleur(r.gain_van)}">${euro(r.gain_van)}</span>`)}${D(euro(r.avec.tresorerie))}</tr>`;
    return `<p class="bp-phrase">Sur ${n} ans, l'opération ${g >= 0 ? "ajoute" : "coûte"} environ <b class="nb">${abs(g)}</b> à toute la boucle.</p>${perdants(v)}
<div class="tableau serre" tabindex="0" role="region" aria-label="Chaque propriétaire"><table><thead><tr>${E("Propriétaire", 1)}${E("Partagé, MWh")}${E("Montage")}${E("Ajouté (VAN)")}${E("Reste, cumulé")}</tr></thead><tbody>${l.map(p => rang(p.nom, p.central)).join("")}${rang("Toute la boucle", total.central, true)}</tbody></table></div>${cap("Partagé : la première année. Chacun garde son contrat, son prêt et son impôt.")}${v.excel ? cap("Pour l'Excel, choisis un propriétaire.") : ""}`;
  }

  /* Ce qui pèse le plus et que personne n'a encore confirmé. */
  function demander(v) {
    const vu = k => (v.corrections[v.id]?.[k] ?? v.corrections.tous?.[k]) !== undefined;
    return S.points("À demander", (v.d.neuve ? [!vu("invest") && "Le devis de construction", !vu("raccordement") && "Le devis de raccordement d'Enedis", !vu("taux") && "Une offre de prêt de la banque", !vu("tarif_neuf") && !v.d.vente && "Son prix de vente : tarif ou appel d'offres"]
      : [!vu("pret_reste") && "Son prêt restant : compté à 0 € pour l'instant", !vu("maintenance") && "Ses vraies charges : entretien, assurance, loyer", !vu("valeur_nette") && "Sa valeur comptable restante : comptée à 0 €, donc l'impôt au plus haut"]).filter(Boolean), "coches");
  }

  function detail(v) {
    const { prudent, central: r, favorable } = v.etude, y = r.avec, x = v.effets(), base = x.base, E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, rang = (t, f) => `<tr><th scope="row" class="long">${t}</th>${[prudent, r, favorable].map(c => D(f(c))).join("")}</tr>`, fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    const borne = b => ({ ...b, bas: Math.min(0, b.bas), haut: Math.max(0, b.haut) });
    return `${sens(v)}<h4>Trois cas</h4><div class="tableau serre" tabindex="0" role="region" aria-label="Trois cas"><table><thead><tr>${E("", 1)}${E("Prudent")}${E("Central")}${E("Favorable")}</tr></thead><tbody>${rang("VAN, sans l'opération", c => euro(c.sans.van))}${rang("VAN, avec", c => euro(c.avec.van))}${rang("Ajouté par l'opération", c => euro(c.gain_van))}${v.d.neuve ? rang("TRI de l'apport", c => pc(c.avec.tri_apport)) : ""}${r.avec.dscr_min === null ? "" : rang("DSCR", c => fois(c.avec.dscr_min))}</tbody></table></div>${cap("Prudent : chaque réglage est du mauvais côté en même temps.")}
<h4>Ce qui peut arriver</h4>${cap("Effet sur la valeur de la centrale, avec l'opération.")}${P.ecarts(x.scenarios.map(s => borne({ nom: s.nom, note: "", bas: s.ecart, haut: s.ecart })))}
<h4>Ce qui change tout</h4>${x.bascules.length ? P.ecarts(x.bascules.slice(0, 6).map(b => borne({ ...b, note: "" }))) : cap("Aucun : tous les réglages sont fixés par toi.")}
<h4>L'argent au départ</h4><dl class="faits">${v.d.neuve ? `${fait("Investissement", abs(y.investissement))}${fait("Dont montage de l'opération", abs(r.montage))}${fait(`Prêt, sur ${nb(r.duree_pret)} ans`, abs(r.dette))}${fait("Apport", abs(y.apport))}${y.pret_possible === null ? "" : fait("Prêt que la centrale peut porter", abs(y.pret_possible))}` : `${fait("Montage de l'opération", abs(r.montage))}${fait("Prêt restant", abs(r.dette))}`}${fait("Remboursement par an", abs(r.annuite))}</dl>
<h4>Année par année, avec l'opération</h4><div class="tableau" tabindex="0" role="region" aria-label="Année par année"><table><thead><tr>${E("Année", 1)}${E("Produit, MWh")}${E("Partagé, MWh")}${E("Recettes")}${E("Charges")}${E("Impôt")}${E("Prêt")}${E("Reste")}${E("Cumul")}</tr></thead><tbody>${y.annees.map(a => `<tr><th scope="row">${a.annee}</th>${D(nb(a.production / 1000))}${D(nb(a.partage_kwh / 1000))}${D(abs(a.recettes))}${D(euro(-a.charges - a.charges_acc))}${D(euro(-a.impot))}${D(euro(-a.annuite))}${D(euro(a.flux))}${D(euro(a.tresorerie))}</tr>`).join("")}</tbody></table></div>
${cap("Pas compté : la TVA, la taxe foncière, le démontage, la valeur de la centrale après l'étude.")}`;
  }

  const excel = v => v.excel ? `<div class="gestes"><button class="pilule pleine" data-fiche="bpcExcel" data-f="bpc-excel">Enregistrer en Excel</button></div>${v.exemple || !v.d.voisins.length ? "" : cap("Les voisins y sont nommés : à garder pour toi.")}<p class="cap" id="bpc-enregistre" role="status"></p>` : "";
  const bouton = t => `<div class="gestes"><button class="pilule" data-fiche="bpcExemple" data-f="bpc-exemple">${t}</button></div>`;
  /* Ce qui empêche le calcul : la phrase, l'explication, et le chemin vers le champ. */
  const MANQUE = { vente: ["Il manque son prix de vente actuel.", "Aucune estimation fiable n'existe pour cette centrale.", ["parametres", "Écrire son prix", "p-vente"]], date: ["Il manque sa date de mise en service.", "Si elle n'est pas construite, choisis « Neuve » dans Paramètres.", ["centrale", "Écrire sa date", "g-date"]], pret_ans: ["Il manque les années de prêt restantes.", "Sans elles, le résultat serait faux.", ["parametres", "Écrire la durée", "bp-pret_ans", "Prêt en cours"]] };
  const manque = (v, classe) => { const [t, note, [ou, quoi, champ, groupe]] = MANQUE[v.manque[0]]; const autre = v.qui && v.autre, geste = !autre ? P.versOnglet(ou, quoi, champ, groupe, classe) : ou === "centrale" ? `<button class="${classe}" type="button" data-id="${esc(v.id)}">Ouvrir sa fiche</button>` : P.versOnglet(ou, quoi, champ === "p-vente" ? "e-vente" : champ, groupe, classe).replace("<button ", `<button data-de="${esc(v.id)}" `); return `<p>${v.qui ? `<b>${esc(v.qui)}.</b> ` : ""}${t}</p>${cap(note)}<div class="gestes">${geste}</div>`; };
  function html(v) {
    if (!v.etude) return `<h3>Plan complet</h3>${manque(v, "pilule pleine")}${v.d ? "" : bouton("Voir un exemple")}`;
    const o = v.ouverts.includes("complet"), r = v.etude.central; if (v.boucle?.qui === "total") return `<h3>Plan complet</h3>${quel(v)}${tout(v)}`;
    return `<h3>Plan complet</h3>${quel(v)}${plusieurs(v) ? cap(`${v.etude.ids.length} centrales du même propriétaire, impôt calculé une fois.`) : ""}${v.exemple ? `<p class="cap"><b>Exemple, chiffres inventés.</b></p>${bouton("Fermer l'exemple")}` : cap("Pour décider, pas un dossier de banque.")}${phrase(v)}${perdants(v)}${chiffres(v)}${avis(v)}
<h4>Ce qui reste au propriétaire, cumulé</h4>${courbe(r.sans, r.avec)}${v.exemple ? "" : demander(v)}<div class="gestes">${vers(v, "parametres", "Changer les paramètres", "", "", "pilule")}</div>${excel(v)}<button class="deplier" id="bpc-tout" data-fiche="bpOuvrir" data-v="complet" data-f="bpc-tout" aria-expanded="${o}">${o ? "Replier" : "Tout voir : cas, risques, prêt, années"}</button>${o ? detail(v) : ""}`;
  }
  /* En haut de Paramètres : les chiffres qui bougent quand on change une valeur, sans quitter l'onglet. */
  const chacun = v => v.boucle?.proprietaires.length > 1;      // plusieurs propriétaires : un chiffre chacun
  function cles(v) {
    if (!v.etude) return manque(v, "lien"); const r = v.etude.central, fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    return `${v.exemple ? cap("<b>Exemple, chiffres inventés.</b>") : ""}<dl class="cles">${chacun(v) ? v.boucle.proprietaires.map(p => fait(esc(p.nom), euro(p.central.gain_van))).join("") : fait("VAN", euro(r.avec.van)) + fait("Ajouté par l'opération", euro(r.gain_van)) + fait("Prix minimum", prix(r.prix_min))}</dl>${chacun(v) ? cap("Ajouté par l'opération (VAN), pour chaque propriétaire.") : ""}`;
  }
  const centrale = v => choix(v.etat);
  return { html, cles, centrale, courbe };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./plan.js"), require("./schemas.js"), require("./boucle-vue.js")] : [Calculs, Plan, Schemas, BoucleVue]));
if (typeof module !== "undefined") module.exports = PlanComplet;
