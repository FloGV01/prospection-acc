/* Les prix, d'après les cinq règles de Florent (docs/prix-2026-12.md). Aucun écran ici. Testé par tests/test_prix.py.
   Plancher : ce que le producteur touche déjà. Plafond : ce que le voisin paie déjà. Le prix proposé est entre les deux.
   Fourchettes [bas, central, haut], en €/MWh hors TVA. */
const Prix = (() => {
  const trois = v => [v, v, v];

  /* La taxe que le voisin ne paie plus sur l'électricité partagée : seulement si la centrale fait moins de 1 MW. */
  const accise = (c, p, contrat) => { const f = petites(c, p.accise_max_kw); return f === 1 ? contrat.taxe : contrat.taxe.map(t => t * f); };
  /* La part de l'énergie partagée qui vient de centrales de moins de `max` kW. Dans une boucle, chaque producteur compte pour ce qu'il partage. */
  function petites(c, max) {
    if (!c.producteurs) return c.kw < max ? 1 : 0; const somme = l => l.reduce((s, x) => s + x.poids, 0), l = c.producteurs.filter(x => x.kw < max);
    return l.length === c.producteurs.length ? 1 : l.length ? somme(l) / somme(c.producteurs) : 0;
  }
  /* L'avantage tombe avec l'article 68 de la loi de finances 2027, votée, pas encore promulguée. Le réglage vaut pour toutes les centrales. */
  const avecTaxe = (p, base, due) => ({ ...p, accise_max_kw: due ? 0 : base.accise_max_kw }), taxeDue = (p, base) => p.accise_max_kw < base.accise_max_kw, concernee = (c, base) => petites(c, base.accise_max_kw) > 0, depart = base => avecTaxe(base, base, !!base.accise_due);
  /* contrat : le contrat probable du voisin (contrat.js). paye : la fourniture lue sur sa vraie facture, qui l'emporte. */
  const plafond = (c, p, contrat, paye) => accise(c, p, contrat).map((t, i) => t + (paye === undefined ? contrat.paye[i] : paye));

  /* Complément de rémunération gardé : le producteur ne renonce qu'au prix de marché. */
  const seul = (c, p, vente, garde) => garde && c.plancher.complement ? p.marche : vente !== undefined ? trois(vente) : c.plancher.prix;
  /* Dans une boucle, chaque producteur a le sien ; ce qu'il a confirmé l'emporte sur le cas étudié. Celui de la boucle est leur moyenne, au poids de l'énergie partagée. */
  const planchers = (c, p, garde) => c.producteurs.map(x => seul(x, p, x.reglages.vente, x.reglages.complement === undefined ? garde : x.reglages.complement === 1));
  function plancher(c, p, vente, garde) {
    if (!c.producteurs) return seul(c, p, vente, garde); const l = planchers(c, p, garde), total = c.producteurs.reduce((s, x) => s + x.poids, 0);
    return l.every(Boolean) ? [0, 1, 2].map(i => l.reduce((s, b, j) => s + b[i] * c.producteurs[j].poids, 0) / total) : null;
  }

  /* Le voisin gagne d'abord son minimum, le reste de la marge se partage. null : il n'y gagnerait pas assez.
     commun : un même prix pour tous, décidé par Florent. */
  function proposer(haut, bas, p, commun) {
    const max = haut[1] * (1 - p.gain_voisin);
    if (commun !== undefined) return commun <= max + 1e-9 ? commun : null;
    return bas && bas[1] < max - 1e-9 ? bas[1] + (max - bas[1]) * p.part_producteur : null;
  }

  /* Ce que participer coûte au voisin chaque année, en gestion : selon sa puissance, estimée par sa consommation. */
  const gestion = (kwh_an, p) => ((p.gestion || []).find(([max]) => kwh_an / 1000 < max) || [0, 0])[1];

  /* voisins : [{ cle, prix, haut, gestion }], kwh : { cle: énergie reçue }. Le prix est décidé ; ce qui reste incertain, ce sont ses deux bornes. */
  function euros(voisins, kwh, bas, frais) {
    if (!voisins.length) return { prod: bas ? trois(0) : null, conso: bas ? trois(0) : null };      // pas d'opération, donc pas de frais
    const somme = f => [0, 1, 2].map(i => voisins.reduce((s, v) => s + kwh[v.cle] / 1000 * f(v, i), 0)), connus = voisins.every(v => v.prix !== null);
    return { prod: bas && connus ? somme((v, i) => v.prix - bas[2 - i]).map((x, i) => x - frais[2 - i]) : null, conso: connus ? somme((v, i) => v.haut[i] - v.prix).map(x => x - voisins.reduce((s, v) => s + (v.gestion || 0), 0)) : null };
  }

  /* Au-dessus de 500 kW, on ne sait pas si le complément est gardé : on calcule les deux, le plus prudent d'abord.
     dit : 1 gardé, 0 perdu, quand le producteur l'a confirmé. */
  const cas = (c, dit) => {
    if (!c.producteurs) return casSeul(c, dit); const l = c.producteurs.filter(x => x.plancher.complement).map(x => casSeul(x, x.reglages.complement));
    return !l.length ? ["seul"] : l.some(x => x.length > 1) ? ["perdu", "garde"] : l.every(x => x[0] === l[0][0]) ? l[0] : ["seul"];      // ["seul"] : chacun a confirmé le sien, rien à comparer
  };
  const casSeul = (c, dit) => !c.plancher.complement ? ["seul"] : dit === 1 ? ["garde"] : dit === 0 ? ["perdu"] : ["perdu", "garde"];

  /* Intéressant seulement si la centrale y gagne dans le cas le plus prudent. Un prix inconnu reste à demander. */
  function juger(liste) {
    const [a, b] = liste.map(x => x.euros.prod); if (!a) return "creuser";
    return a[1] > 0 ? "interessant" : a[2] > 0 || b?.[1] > 0 ? "creuser" : "non";
  }

  const foyers = (v, p) => v.naf2 === "98" && p.foyer_kwh ? Math.max(1, Math.round(v.kwh_an / p.foyer_kwh)) : 1;

  /* Ce que gagnerait un voisin si la taxe restait due sur l'énergie partagée (loi de finances 2027, article 68). */
  const sansTaxe = v => v.economie[1] - v.accise * v.recu_kwh / 1000;

  return { depart, avecTaxe, taxeDue, concernee, petites, sansTaxe, accise, foyers, gestion, plafond, plancher, planchers, proposer, euros, cas, juger };
})();
if (typeof module !== "undefined") module.exports = Prix;
