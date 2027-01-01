/* Graphiques des analyses. Ils reçoivent les chiffres de l'app, jamais ceux de Claude. Testé par tests/test_schemas.py.
   Une seule teinte : plein pour le résultat, pâle pour la comparaison. Chaque valeur est écrite à côté de sa barre. */
const Schemas = ((K, F, T) => {
  const { nb, euro } = K, mwh = v => nb(v / 1000) + " MWh";
  const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pc = (v, max) => max > 0 ? Math.round(Math.min(1, Math.max(0, v / max)) * 1000) / 10 : 0;
  const gain = v => v === undefined ? "" : `<span class="cap nb ${K.couleur(v)}">${euro(v)}</span>`;
  const nom = l => l.id ? `<button class="lien" data-id="${esc(l.id)}" title="${esc(l.nom)}">${esc(l.nom)}</button>` : `<span title="${esc(l.nom)}">${esc(l.nom)}</span>`;

  const cap = t => t ? `<span class="cap">${esc(t)}</span>` : "";

  /* [{ id?, nom, kwh, avant?, gain?, note?, origine? }] : avant = la centrale seule, sans partage des voisins. */
  function barres(l) {
    const max = Math.max(0, ...l.map(x => Math.max(x.kwh, x.avant || 0)));
    return l.length ? `<ul class="g-barres">${l.map(x => `<li><span class="g-nom">${nom(x)}${cap(x.note)}${cap(x.origine)}</span><span class="g-val"><b class="nb">${mwh(x.kwh)}</b>${gain(x.gain)}</span>
<span class="g-piste"${x.avant === undefined ? "" : ` title="Seule : ${mwh(x.avant)}"`}>${x.avant === undefined ? "" : `<i class="pale" style="width:${pc(x.avant, max)}%"></i>`}<i style="width:${pc(x.kwh, max)}%"></i></span></li>`).join("")}</ul>` : "";
  }

  /* [{ nom, val, cap?, ton?, de, a?, sorte? }] : la valeur écrite en face du nom, sa barre dessous. de : plein ; a : pâle, jusqu'où ça peut aller. Une perte part du zéro vers la gauche.
     max : le bout de l'échelle, sinon la plus grande valeur du groupe. repere : un trait orange sur chaque barre, à la valeur qu'il faut atteindre ; l'échelle va au moins jusqu'à lui. */
  function mesures(l, max, repere) {
    const bas = Math.min(0, ...l.flatMap(x => [x.de, x.a ?? 0])), haut = Math.max(max ?? Math.max(0, ...l.flatMap(x => [x.de, x.a ?? 0])), repere || 0), large = haut - bas, x0 = pc(-bas, large);
    const trait = (v, c) => !v ? "" : `<i${c ? ` class="${c}"` : ""} style="left:${v < 0 ? pc(v - bas, large) : x0}%;width:${pc(Math.abs(v), large)}%"></i>`;
    return l.length ? `<ul class="g-barres g-mesures">${l.map(x => `<li><span class="g-nom"><span>${esc(x.nom)}</span></span><span class="g-val"><b class="nb${x.ton ? " " + x.ton : ""}">${esc(x.val)}</b>${cap(x.cap)}</span><span class="g-piste">${x.a > 0 && x.a > x.de ? trait(x.a, "pale") : ""}${trait(x.de, x.de < 0 ? "perte" : x.sorte)}${bas < 0 ? `<u style="left:${x0}%"></u>` : ""}${repere ? `<u class="repere" style="left:${pc(repere - bas, large)}%"></u>` : ""}</span></li>`).join("")}</ul>` : "";
  }

  /* La part du solaire dans chaque tranche d'une facture, et le prix de la tranche. */
  const tranches = (parts, prix) => Object.keys(parts).length < 2 ? "" : `<ul class="g-barres">${Object.entries(parts).map(([k, p]) => `<li><span class="g-nom"><span>${F.TRANCHES[k]}</span></span><span class="g-val"><b class="nb">${nb(p * 100)} %</b><span class="cap nb">${nb(prix[k])} €/MWh</span></span><span class="g-piste"><i style="width:${pc(p, 1)}%"></i></span></li>`).join("")}</ul>`;

  /* [{ nom, note?, prix, plafond }], plancher : la marge entre ce que touche déjà le producteur et ce que paie déjà le voisin.
     prix à null : la marge ne suffit pas. L'échelle ne part pas de zéro, elle est donc écrite aux deux bouts. */
  function prix(l, plancher) {
    const t = [plancher, ...l.map(x => x.plafond)], a = Math.floor((Math.min(...t) - 5) / 10) * 10, b = Math.ceil((Math.max(...t) + 5) / 10) * 10, x = v => (v - a) / (b - a) * 100, large = (d, f) => `left:${x(d)}%;width:${Math.max(0, x(f) - x(d))}%`;
    return l.length ? `<ul class="g-barres g-prix">${l.map(v => `<li><span class="g-nom">${v.nom ? `<span>${esc(v.nom)}</span>` : ""}${cap(v.note)}</span><span class="g-val">${v.prix === null ? '<span class="cap">Pas assez de marge</span>' : `<b class="nb">${nb(v.prix)} €/MWh</b>`}</span>
<span class="g-piste" title="Producteur : ${nb(plancher)}. Voisin : ${nb(v.plafond)} €/MWh">${v.prix === null ? "" : `<i class="pale" style="${large(v.prix, v.plafond)}"></i><i style="${large(plancher, v.prix)}"></i>`}<u style="left:${x(plancher)}%"></u><u style="left:${x(v.plafond)}%"></u></span></li>`).join("")}</ul>
<p class="leg echelle"><span class="nb">${nb(a)} €/MWh</span><span class="nb">${nb(b)} €/MWh</span></p>` : "";
  }

  /* rangs : [{ nom, ajout_kwh, cumul_kwh, origine? }] dans l'ordre de recrutement. Chaque marche part de la précédente. */
  function escalier(rangs, total, max = 5) {
    const vus = rangs.slice(0, max), n = rangs.length - vus.length, avant = vus.length ? vus[vus.length - 1].cumul_kwh : 0;
    const marche = (t, debut, ajout) => `<li><span class="g-nom">${t}</span><span class="g-val"><b class="nb">+${mwh(ajout)}</b></span><span class="g-piste"><i style="left:${pc(debut, total)}%;width:${pc(ajout, total)}%"></i></span></li>`;
    return `<ol class="g-barres">${vus.map(r => marche(nom(r) + cap(r.origine && "Besoin " + r.origine), r.cumul_kwh - r.ajout_kwh, r.ajout_kwh)).join("")}${n > 0 ? marche(n > 1 ? `Les ${nb(n)} autres` : "Un autre voisin", avant, Math.max(0, total - avant)) : ""}</ol>`;
  }

  /* Voisins à gauche, centrales à droite. Trait épais : la centrale où l'app compte ce voisin. */
  function liens(d) {
    if (!d.length) return ""; const C = new Map(); for (const x of d) for (const c of x.centrales) C.set(c.id, c);
    const n = Math.max(d.length, C.size), rangs = [...C.keys()], y = (i, combien) => (i + .5) * n / combien;
    const traits = d.flatMap((x, i) => x.centrales.map(c => [c.id === x.a, `M0 ${y(i, d.length)}C40 ${y(i, d.length)} 60 ${y(rangs.indexOf(c.id), C.size)} 100 ${y(rangs.indexOf(c.id), C.size)}`])).sort((a, b) => a[0] - b[0]);
    return `<div class="g-liens" style="--n:${n}"><ul>${d.map(x => `<li>${nom(x)}<span class="cap"><span class="nb">${mwh(x.kwh)}</span>${x.origine ? ", " + esc(x.origine) : ""}${x.a ? "" : ". Sans place"}</span></li>`).join("")}</ul>
<svg viewBox="0 0 100 ${n}" preserveAspectRatio="none" aria-hidden="true">${traits.map(([pris, t]) => `<path${pris ? ' class="pris"' : ""} d="${t}"/>`).join("")}</svg>
<ul>${[...C.values()].map(c => `<li>${nom(c)}</li>`).join("")}</ul></div>`;
  }

  const avantApres = s => { const max = Math.max(s.avant.kwh, s.apres.kwh), l = (t, x, c) => `<li><span class="g-nom">${t}</span><span class="g-val"><b class="nb">${mwh(x.kwh)}</b>${gain(x.gain)}</span><span class="g-piste"><i${c} style="width:${pc(x.kwh, max)}%"></i></span></li>`; return `<ul class="g-barres">${l("Avant", s.avant, ' class="pale"')}${l("Après", s.apres, "")}</ul>`; };
  /* Ce qu'il consommait les années d'avant, mesuré par Enedis. La dernière année en plein. */
  const annees = t => { if (!t) return ""; const max = Math.max(...t.annees.map(([, k]) => k)), n = t.annees.length - 1, pct = Math.round(t.ecart * 100);
    return `<div class="papier" id="annees"><h4>Sa consommation, mesurée par Enedis</h4><ul class="g-barres">${t.annees.map(([a, k], i) => `<li><span class="g-nom">${esc(a)}</span><span class="g-val"><b class="nb">${nb(k / 1000, k < 9950 ? 1 : 0)} MWh</b></span><span class="g-piste"><i${i < n ? ' class="pale"' : ""} style="width:${pc(k, max)}%"></i></span></li>`).join("")}</ul><p class="cap">${pct ? `${pct > 0 ? "+" : "−"}${nb(Math.abs(pct))} %` : "Stable"} par rapport à ${K.periode(t)}.${t.alerte ? " Demande-lui ce qui a changé avant de compter sur lui." : ""}</p></div>`; };
  const points = (titre, l, sorte = "") => l.length ? `<div class="points ${sorte}"><h4>${titre}</h4><ul>${l.map(t => `<li>${esc(t)}</li>`).join("")}</ul></div>` : "";
  /* Une journée de semaine moyenne, en kW par quart d'heure : [{ nom, a, b }]. a : le trait plein, à l'échelle. b : la surface pâle, coupée si elle est bien plus grande. */
  function journees(l, noms, teintes = ["g2", "g1"]) {
    const A = Math.max(...l.flatMap(j => j.a)), B = Math.max(...l.flatMap(j => j.b)), haut = Math.max(1, A * 1.15, Math.min(B, A * 1.6)), x = i => (i / 95 * 240).toFixed(1), y = v => (88 - Math.min(v, haut * 1.1) / haut * 84).toFixed(1), kw = v => nb(v, v < 10 ? 1 : 0) + " kW";
    const trait = s => s.map((v, i) => `${i ? "L" : "M"}${x(i)} ${y(v)}`).join("");
    return `<div class="g-jours">${l.map(j => `<figure><figcaption class="cap">${esc(j.nom)}, jusqu'à <b class="nb">${kw(Math.max(...j.a))}</b></figcaption><svg viewBox="0 0 240 88" preserveAspectRatio="none" role="img" aria-label="${esc(`${j.nom}. ${noms[0]} : jusqu'à ${kw(Math.max(...j.a))}. ${noms[1]} : jusqu'à ${kw(Math.max(...j.b))}.`)}"><path d="${trait(j.b)}L240 88L0 88Z" fill="var(--${teintes[1]})" opacity=".22"/><path d="${trait(j.a)}" fill="none" stroke="var(--${teintes[0]})" stroke-width="2" vector-effect="non-scaling-stroke"/></svg><p class="cap heures"><span>0 h</span><span>12 h</span><span>24 h</span></p></figure>`).join("")}</div>
<p class="leg"><span><i class="pt" style="background:var(--${teintes[0]})"></i>${esc(noms[0])}</span><span><i class="pt" style="background:var(--${teintes[1]});opacity:.4"></i>${esc(noms[1])}</span></p>${B > haut * 1.02 ? `<p class="cap">${esc(noms[1])} sort du cadre : jusqu'à ${kw(B)}.</p>` : ""}`;
  }

  /* Ce que Florent sait de son vrai contrat, en une ligne. */
  const dite = d => d.split("-").reverse().join("/");
  const engagement = (s, jour) => [s.raccord && T.RACCORDS[s.raccord] + (s.souscrite ? `, ${nb(s.souscrite, s.souscrite % 1 ? 1 : 0)} ${s.raccord === "haut" ? "kW" : "kVA"} souscrits` : ""), s.signature || s.fin ? [s.signature && "signé le " + dite(s.signature), s.fin && (T.fini(s, jour) ? "terminé le " : "jusqu'au ") + dite(s.fin)].filter(Boolean).join(", ") : "", T.SORTES[s.sorte], s.minimum === undefined ? "" : s.minimum ? "volume minimum à acheter" : "pas de volume minimum", T.fini(s, jour) && "son nouveau contrat est à demander", s.collective && "Enedis signale une autoconsommation collective, à vérifier avec lui"]
    .filter(Boolean).map(t => t[0].toUpperCase() + t.slice(1) + ".").join(" ");

  /* Ce que le voisin paie sans doute. accise : la taxe évitée, 0 si la centrale fait 1 MW ou plus. su : ce qu'on sait de son contrat. mesuree : sa vraie courbe est connue. */
  const EPOQUE = { bas: "Prix de 2025, quand le marché était bas", haut: "Prix des contrats signés depuis octobre 2026" };
  function contrat(k, accise, su = {}, mesuree = false) {
    const { raccord } = su; if (T.fini(su)) su = {};
    const [bas, central, haut] = k.paye, eur = v => `${nb(v)} €/MWh`, seul = Object.keys(k.prix).length < 2;
    const lignes = [EPOQUE[k.signe] || `${eur(bas)} s'il a signé en 2025, ${eur(haut)} s'il signe aujourd'hui`, accise && (k.reduite ? `Taxe sans doute réduite pour son industrie : ${nb(accise, 1)} €/MWh` : `Taxe évitée en plus : ${eur(accise)}`),
      k.reglemente && (k.foyers ? "Tarif réglementé possible pour chaque foyer" : "Tarif réglementé possible, à moins de 10 salariés et 2 M€"), k.public && "Achat groupé possible avec le SIEA"].filter(Boolean);
    return `<div class="papier probable"><h4>Contrat probable, estimé</h4><p class="cap">${esc(k.nom[0].toUpperCase() + k.nom.slice(1))}${raccord && !k.foyers ? ", type confirmé" : ""}</p>${tranches(Object.fromEntries(Object.entries(k.parts || {}).filter(([, p]) => p >= .005)), k.prix)}<p>Il paie environ <b class="nb">${eur(central)}</b>${seul ? "" : " aux heures de soleil"}.</p>${seul ? "" : '<p class="cap">En % : la part de ce solaire dans chaque tranche, d\'après ' + (mesuree ? "sa vraie courbe" : "sa courbe type") + ".</p>"}
<div class="points"><ul>${lignes.map(t => `<li>${esc(t)}</li>`).join("")}</ul></div>${points("À lui demander", [!raccord && !k.foyers && "Puissance souscrite", !su.signature && "Date de signature", !su.sorte && "Prix fixe ou indexé", !su.fin && "Date de fin", su.minimum === undefined && "Volume minimum à acheter"].filter(Boolean), "coches")}</div>`;
  }
  /* Où en est la boucle : plein pour les accords, pâle pour les discussions, orange pour ce qui attend un appel. Le reste est la piste vide. */
  const SUITE = [["accord", "D'accord", "bleu"], ["discussion", "En discussion", "mi"], ["relancer", "À relancer", "moyen"], ["refus", "Ont dit non", ""], ["reste", "À contacter", "creux"]];
  const suite = a => `<span class="g-suite" aria-hidden="true">${SUITE.slice(0, 3).filter(([k]) => a[k] > 0).map(([k, , c]) => `<i class="${c}" style="width:${pc(a[k], a.total)}%"></i>`).join("")}</span>`;
  const avancement = a => !a.total ? "" : `${suite(a)}<p class="leg">${SUITE.filter(([k]) => a[k] > 0).map(([k, t, c]) => `<span><i class="pt ${c}"></i>${t} <b class="nb">${mwh(a[k])}</b></span>`).join("")}</p>`;

  return { esc, suite, avancement, barres, mesures, annees, contrat, journees, engagement, tranches, prix, escalier, liens, avantApres, points };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./facture.js"), require("./contrat.js")] : [Calculs, Facture, Contrat]));
if (typeof module !== "undefined") module.exports = Schemas;
