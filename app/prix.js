/* Les prix, d'après les cinq règles de Florent (docs/prix-2026-12.md). Aucun écran ici. Testé par tests/test_prix.py.
   Plancher : ce que le producteur touche déjà. Plafond : ce que le voisin paie déjà. Le prix proposé est entre les deux.
   Fourchettes [bas, central, haut], en €/MWh hors TVA. */
const Prix = (K => {
  const trois = v => [v, v, v];

  /* La taxe que le voisin ne paie plus sur l'électricité partagée : seulement si le site fait moins de 1 MW en puissance crête (CIBS, L. 312-87). Crête inconnue : le raccordement. */
  const accise = (c, p, contrat) => { const f = petites(c, p.accise_max_kw); return f === 1 ? contrat.taxe : contrat.taxe.map(t => t * f); };
  /* La part de l'énergie partagée qui vient de centrales de moins de `max` kW. Dans une boucle, chaque producteur compte pour ce qu'il partage. */
  const taille = c => c.kwc ?? c.kw;
  function petites(c, max) {
    if (!c.producteurs) return taille(c) < max ? 1 : 0; const somme = l => l.reduce((s, x) => s + x.poids, 0), l = c.producteurs.filter(x => taille(x) < max);
    return l.length === c.producteurs.length ? 1 : l.length ? somme(l) / somme(c.producteurs) : 0;
  }
  /* L'avantage tombe avec l'article 68 de la loi n° 2026-1330 du 30/12/2026 (finances 2027). Le réglage vaut pour toutes les centrales. */
  const avecTaxe = (p, base, due) => ({ ...p, accise_max_kw: due ? 0 : base.accise_max_kw }), taxeDue = (p, base) => p.accise_max_kw < base.accise_max_kw, concernee = (c, base) => petites(c, base.accise_max_kw) > 0, depart = base => avecTaxe(base, base, !!base.accise_due);
  /* contrat : le contrat probable du voisin (contrat.js). paye : la fourniture lue sur sa vraie facture, qui l'emporte. */
  const plafond = (c, p, contrat, paye) => accise(c, p, contrat).map((t, i) => t + (paye === undefined ? contrat.paye[i] : paye));

  /* Complément de rémunération gardé : le producteur ne renonce qu'au prix de marché, en moyenne sur la durée du contrat (eco, voir finance.js). */
  /* Un contrat que la loi arrête : l'opération commence après, le producteur ne renonce qu'au marché. Crête inconnue : rien à annoncer. */
  const seul = (c, p, vente, garde, eco) => c.crete_inconnue ? null : c.fin_loi ? eco?.marche != null ? trois(eco.marche) : p.marche : garde && c.plancher.complement && (!p.eco || eco?.marche != null) ? eco?.marche != null ? trois(eco.marche) : p.marche : vente !== undefined ? trois(vente) : c.plancher.prix;
  /* Dans une boucle, chaque producteur a le sien ; ce qu'il a confirmé l'emporte sur le cas étudié. Celui de la boucle est leur moyenne, au poids de l'énergie partagée. */
  const planchers = (c, p, garde, ecos = []) => c.producteurs.map((x, i) => seul(x, p, x.reglages.vente, x.reglages.complement === undefined ? garde : x.reglages.complement === 1, ecos[i]));
  function plancher(c, p, vente, garde, ecos = []) {
    if (!c.producteurs) return seul(c, p, vente, garde, ecos[0]); const l = planchers(c, p, garde, ecos), total = c.producteurs.reduce((s, x) => s + x.poids, 0);
    return l.every(Boolean) ? [0, 1, 2].map(i => l.reduce((s, b, j) => s + b[i] * c.producteurs[j].poids, 0) / total) : null;
  }

  /* Le voisin gagne d'abord son minimum, le reste de la marge se partage. null : il n'y gagnerait pas assez.
     commun : un même prix pour tous, décidé par Florent. commission : ce que l'organisateur prend sur chaque MWh, payé avant de partager. */
  function proposer(haut, bas, p, commun, commission = 0) {
    const max = haut[1] * (1 - p.gain_voisin);
    if (commun !== undefined) return commun <= max + 1e-9 ? commun : null;
    const mini = bas && bas[1] + commission; return bas && mini < max - 1e-9 ? mini + (max - mini) * p.part_producteur : null;
  }

  /* Ce que participer coûte au voisin chaque année, en gestion : selon sa puissance, estimée par sa consommation. */
  const gestion = (kwh_an, p) => ((p.gestion || []).find(([max]) => kwh_an / 1000 < max) || [0, 0])[1];

  /* Le prix le plus haut qui laisse au voisin ses 10 % et son minimum en euros, gestion payée. */
  const auPlusHaut = (v, kwh, p, minimum) => kwh ? Math.max(v.prix, Math.min(v.haut[1] * (1 - p.gain_voisin), v.haut[1] - (minimum + v.gestion) * 1000 / kwh)) : v.prix;
  /* Un prix moyen, dit en deux : la même remise en hiver et en été. Ce qu'il paie est pesé par ce qu'il reçoit, donc la moyenne des deux redonne ce prix. */
  const saisons = (v, prix) => prix === null || !v.haut[1] ? null : v.paye_saisons.map(p => p * prix / v.haut[1]);
  const moyenne = (v, { hiver, ete }) => v.hiver * hiver + (1 - v.hiver) * ete;

  /* Les deux scénarios de l'opération, par an sur la durée du contrat. Normal : un voisin pas encore d'accord compte pour une part, la moitié au départ,
     au prix proposé. Optimiste : tous en entier, au prix le plus haut. Celui qui a dit oui compte en entier, à son prix, dans les deux.
     eco : ce que rapporte et coûte l'opération (finance.js). kwh : { cle: énergie reçue }. */
  const SCENARIOS = [["normal", (v, part) => v.etat === "accord" ? 1 : part, "prix", "saisons"], ["optimiste", () => 1, "prix_haut", "saisons_haut"]];
  const gagner = (eco, voisins, poids, prix, kwh) => { if (!voisins.length) return 0; const somme = f => voisins.reduce((s, v) => s + poids(v, eco.part) * kwh[v.cle] / 1000 * f(v), 0); return eco.prix * somme(v => v[prix]) - eco.renonce * somme(() => 1); };
  const compter = (voisins, kwh, part) => SCENARIOS.map(([nom, poids, prix, deux]) => {
    const somme = f => voisins.reduce((s, v) => s + poids(v, part) * kwh[v.cle] * f(v), 0), h = somme(v => v.hiver), e = somme(v => 1 - v.hiver), connus = voisins.length && voisins.every(v => v.prix !== null);
    return { nom, kwh: h + e, prix: connus ? [h ? somme(v => v.hiver * v[deux][0]) / h : null, e ? somme(v => (1 - v.hiver) * v[deux][1]) / e : null] : null };
  });
  /* Le gain du producteur : [normal, normal, optimiste]. Celui des voisins, s'ils disent tous oui : ce qui reste incertain, c'est ce qu'ils paient. */
  function euros(voisins, kwh, bas, eco) {
    if (!voisins.length) return { prod: bas ? trois(0) : null, conso: bas ? trois(0) : null };      // pas d'opération, donc pas de frais
    const connus = voisins.every(v => v.prix !== null), [n, o] = bas && connus ? SCENARIOS.map(([, poids, prix]) => gagner(eco, voisins, poids, prix, kwh) - eco.gestion - eco.reseau) : [];
    return { prod: bas && connus ? [n, n, o] : null, conso: connus ? [0, 1, 2].map(i => voisins.reduce((s, v) => s + kwh[v.cle] / 1000 * (v.haut[i] - v.prix) - (v.gestion || 0), 0)) : null };
  }

  /* Au-dessus de 500 kW, on ne sait pas si le complément est gardé : on calcule les deux, le plus prudent d'abord.
     dit : 1 gardé, 0 perdu, quand le producteur l'a confirmé. */
  const cas = (c, dit) => {
    if (!c.producteurs) return casSeul(c, dit); const l = c.producteurs.filter(x => x.plancher.complement).map(x => casSeul(x, x.reglages.complement));
    return !l.length ? ["seul"] : l.some(x => x.length > 1) ? ["perdu", "garde"] : l.every(x => x[0] === l[0][0]) ? l[0] : ["seul"];      // ["seul"] : chacun a confirmé le sien, rien à comparer
  };
  const casSeul = (c, dit) => !c.plancher.complement ? ["seul"] : dit === 1 ? ["garde"] : dit === 0 ? ["perdu"] : ["perdu", "garde"];

  /* Le même verdict partout : la liste, l'analyse, l'optimum et le plan. Intéressant : le producteur a son minimum dans le scénario normal, sans complément
     tant qu'il n'est pas confirmé. À creuser : seulement dans l'optimiste, ou s'il garde son complément, ou si son prix de vente est inconnu. */
  function juger(liste, minimum = 0) {
    const [a, b] = liste.map(x => x.euros.prod), assez = x => K.assez(x, minimum); if (!a) return "creuser";
    return assez(a[1]) ? "interessant" : assez(a[2]) || b && assez(b[2]) ? "creuser" : "non";
  }

  const foyers = (v, p) => v.naf2 === "98" && p.foyer_kwh ? Math.max(1, Math.round(v.kwh_an / p.foyer_kwh)) : 1;

  /* Ce que gagnerait un voisin si la taxe restait due sur l'énergie partagée (loi de finances 2027, article 68). */
  const sansTaxe = v => v.economie[1] - v.accise * v.recu_kwh / 1000;

  return { depart, avecTaxe, taxeDue, concernee, petites, sansTaxe, accise, foyers, gestion, plafond, plancher, planchers, proposer, auPlusHaut, saisons, moyenne, SCENARIOS, gagner, compter, euros, cas, juger };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = Prix;
