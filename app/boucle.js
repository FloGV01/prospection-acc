/* Une boucle à plusieurs producteurs. Aucun écran ici. Testé par tests/test_boucle.py.
   Vue des voisins, c'est une seule centrale : toutes les productions s'additionnent. Vue des producteurs, chacun garde son contrat, son prix
   de vente et sa part de l'énergie partagée. Les centrales ajoutées sont rangées une par ligne : e_<projet>_<centrale>. */
const Boucle = ((K, P) => {
  const objet = o => o && typeof o === "object" && !Array.isArray(o) ? o : null, CLE = /^[A-Za-z0-9]+$/, VENTE_MAX = 1000;
  /* proprietaire : la centrale de la boucle qui a le même propriétaire, ou elle-même si elle est à part. Rien : on compare les noms. */
  function lireUn(v) {
    v = objet(v); if (!v) return null;
    return { ...(typeof v.proprietaire === "string" && CLE.test(v.proprietaire) ? { proprietaire: v.proprietaire } : {}), ...(typeof v.vente === "number" && v.vente > 0 && v.vente <= VENTE_MAX ? { vente: v.vente } : {}), ...([0, 1].includes(v.complement) ? { complement: v.complement } : {}) };
  }
  const lire = o => Object.fromEntries(Object.entries(objet(o) || {}).filter(([k]) => CLE.test(k)).map(([k, v]) => [k, lireUn(v)]).filter(([, v]) => v));

  /* À qui est chaque centrale : { id: première centrale du même propriétaire }. */
  function proprietaires(ps, reglages = {}) {
    const sien = p => (p.nom || p.proprietaire || "").trim().toLowerCase(), rang = new Map(ps.map((p, i) => [p.id, i])), lie = new Map(ps.map(p => [p.id, p.id])), chef = id => { while (lie.get(id) !== id) id = lie.get(id); return id; };
    const unir = (a, b) => { a = chef(a); b = chef(b); if (rang.get(a) < rang.get(b)) lie.set(b, a); else lie.set(a, b); };
    ps.forEach((p, i) => {
      const v = i ? reglages[p.id]?.proprietaire : p.id; if (lie.has(v)) return unir(p.id, v);      // elle-même : à part
      const q = sien(p) && ps.slice(0, i).find(q => sien(q) === sien(p)); if (q) unir(p.id, q.id);
    });
    return Object.fromEntries(ps.map(p => [p.id, chef(p.id)]));
  }
  /* Deux centrales du même nom se reconnaissent à leur puissance. */
  const nommer = (p, ps) => K.nom(p) + (ps.some(q => q !== p && K.nom(q) === K.nom(p)) ? ` de ${K.nb(p.kw)} kW` : "");

  /* b : { producteurs: [centrales, celle du projet d'abord], reglages, voisins, centre, rayon }, rendu d'Implantation.former. M : le moteur. */
  function assembler(M, c, b) {
    if (c.producteurs || !(b?.producteurs?.length > 1)) return c;
    const chef = proprietaires(b.producteurs, b.reglages), somme = f => b.producteurs.reduce((s, p) => s + f(p), 0);
    const producteurs = b.producteurs.map(p => ({ ...p, voisins: undefined, depart: undefined, poids: p.dedie_kwh ?? p.kwh_an, titre: nommer(p, b.producteurs), proprietaire_id: chef[p.id], reglages: b.reglages?.[p.id] || {} }));
    return { ...c, kw: somme(p => p.kw), kwh_an: somme(p => p.kwh_an), dedie_kwh: b.producteurs.some(p => p.dedie_kwh) ? somme(p => p.dedie_kwh ?? p.kwh_an) : undefined, dedie_kw: undefined, production: M.reunir(b.producteurs), profil: undefined, soleil: undefined, depart: undefined, derogations: {}, voisins: b.voisins, centre: b.centre, rayon: b.rayon, ...(b.sdis && { sdis: b.sdis }), producteurs,
      plancher: { ...c.plancher, complement: producteurs.some(p => p.plancher.complement) } };
  }
  /* La part de chaque producteur dans l'énergie partagée, avec ces voisins, et les prix donnés pour la centrale du projet. */
  function peser(M, c, voisins, prix) {
    if (!c.producteurs) return c; const r = voisins.length ? M.partageBoucle(c.producteurs, voisins).producteurs : null, total = r && Object.values(r).reduce((s, x) => s + x.total_kwh, 0);
    return { ...c, producteurs: c.producteurs.map((p, i) => ({ ...p, poids: total ? r[p.id].total_kwh : p.dedie_kwh ?? p.kwh_an, reglages: i ? p.reglages : { vente: prix.vente, complement: prix.complement } })) };
  }

  /* Ce que gagne chaque producteur : [normal, normal, optimiste], comme Prix.euros. planchers : un par producteur, [bas, central, haut]. ecos : ce que
     l'opération rapporte et coûte à chacun (finance.js). La gestion se partage comme l'énergie ; chacun paie la sienne au réseau. */
  function compter(c, voisins, r, planchers, ecos) {
    const connus = voisins.every(v => v.prix !== null), total = Object.values(r.producteurs).reduce((s, x) => s + x.total_kwh, 0), entier = c.producteurs.reduce((s, p) => s + p.poids, 0);
    const producteurs = c.producteurs.map((p, i) => {
      const x = r.producteurs[p.id], part = total ? x.total_kwh / total : entier ? p.poids / entier : 0, bas = planchers[i], eco = ecos[i];
      const [n, o] = !bas || !connus ? [] : P.SCENARIOS.map(([, poids, prix]) => { if (!voisins.length) return 0; const pese = par => voisins.reduce((s, v) => s + poids(v, eco.part) * par[v.cle], 0), tous = pese(r.par); return P.gagner(eco, voisins, poids, prix, x.par) - eco.gestion * (tous ? pese(x.par) / tous : 1 / c.producteurs.length) - eco.reseau; });
      return { id: p.id, nom: p.titre, proprietaire: p.proprietaire_id, kw: p.kw, pris_kw: p.dedie_kw ?? p.kwc ?? p.kw, kwh_an: p.kwh_an, total_kwh: x.total_kwh, part, plancher: bas, euros: !bas || !connus ? null : [n, n, o] };
    });
    const somme = f => producteurs.every(p => f(p)) ? [0, 1, 2].map(k => producteurs.reduce((s, p) => s + f(p)[k], 0)) : null;
    return { producteurs, prod: somme(p => p.euros), plancher: somme(p => p.plancher && p.plancher.map(v => v * p.part)) };
  }
  /* Un propriétaire par ligne, ses centrales réunies. */
  function parProprietaire(producteurs) {
    const m = new Map(); for (const p of producteurs) m.set(p.proprietaire, [...(m.get(p.proprietaire) || []), p]);
    return [...m].map(([id, l]) => ({ id, nom: l[0].nom + (l.length > 1 ? ` et ${l.length - 1} autre${l.length > 2 ? "s" : ""}` : ""), ids: l.map(p => p.id), kw: l.reduce((s, p) => s + p.kw, 0), total_kwh: l.reduce((s, p) => s + p.total_kwh, 0), euros: l.every(p => p.euros) ? [0, 1, 2].map(k => l.reduce((s, p) => s + p.euros[k], 0)) : null }));
  }
  /* Ceux qui n'ont pas leur minimum dans le scénario normal. */
  const perdants = (l, minimum = 0) => l.filter(p => p.euros && !K.assez(p.euros[1], minimum));

  /* Les autres projets prêts à présenter qui comptent déjà sur cette centrale : elle ne peut être que dans une boucle. */
  const engagee = (id, projets, sauf) => Object.entries(projets).filter(([k, p]) => k !== sauf && !p.archive && p.etape === "pret" && (p.centrale === id || p.producteurs?.[id])).map(([, p]) => p.nom);
  return { lire, proprietaires, nommer, assembler, peser, compter, parProprietaire, perdants, engagee };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./prix.js")] : [Calculs, Prix]));
if (typeof module !== "undefined") module.exports = Boucle;
