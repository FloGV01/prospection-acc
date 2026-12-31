/* L'optimum d'une centrale : quel groupe de voisins, à quel prix pour chacun, avec quelle clé de répartition. Aucun écran ici.
   Règles et limites : docs/specs/2026-12-30-optimum.md. Testé par tests/test_optimum.py.
   C'est une recherche pas à pas : le meilleur groupe trouvé, pas une preuve qu'il n'en existe aucun autre. */
const Optimum = ((K, A, B, P) => {
  const somme = (l, f) => l.reduce((s, x, i) => s + f(x, i), 0), acquis = v => v.etat === "accord" || !!v.convenu;

  /* Un groupe, au prorata, dans le scénario normal : un voisin pas encore d'accord compte pour x.part, la moitié au départ. Ce que chacun paie est pesé par ce qu'il
     reçoit dans ce groupe. marge : ce que ce voisin apporte à partager entre lui et le producteur, sa gestion payée. du : son minimum, 10 % de moins et x.min_voisin ;
     un prix convenu, ou celui d'un accord, reste tel quel : tout ce qu'il gagne lui est dû. reste : ce qu'il y a pour le producteur, une fois chaque minimum et les frais payés. */
  function peser(M, c, voisins, x) {
    const { par, total_kwh, heures } = A.partager(M, c, voisins, x.base.hiver), l = voisins.map(v => ({ ...A.payer(M, c, v, x.base, heures[v.forme]) })), mwh = v => par[v.cle] / 1000;
    const marge = l.map(v => mwh(v) * (v.haut[1] - x.bas) - v.gestion), du = l.map((v, i) => acquis(v) ? marge[i] - mwh(v) * (v.fige - x.bas) : Math.max(x.min_voisin, mwh(v) * v.haut[1] * x.base.gain_voisin - v.gestion)), poids = l.map(v => v.etat === "accord" ? 1 : x.part);
    return { l, par, total_kwh, marge, du, poids, perdants: l.map((v, i) => [v, marge[i] - du[i]]).filter(([v, m]) => !acquis(v) && m < 0).sort((a, b) => a[1] - b[1]).map(([v]) => v), reste: x.rend * somme(l, (v, i) => poids[i] * (marge[i] - du[i])) - x.frais };
  }
  const sans = (l, partis) => { const p = new Set(partis.map(v => v.cle)); return l.filter(v => !p.has(v.cle)); };

  function grouper(M, c, candidats, x) {
    let g = peser(M, c, candidats, x); const partis = [];
    /* Les plus perdants d'abord : leur part revient aux autres, qui passent peut-être leur minimum. */
    while (g.perdants.length) { const p = g.perdants.slice(0, g.perdants.length > 12 ? g.perdants.length >> 1 : 1); partis.push(...p); g = peser(M, c, sans(g.l, p), x); }
    for (const v of partis.sort((a, b) => b.kwh_an - a.kwh_an).slice(0, 40)) { const n = peser(M, c, [...g.l, v], x); if (!n.perdants.length && n.total_kwh > g.total_kwh + 1) g = n; }
    /* Le producteur n'a pas son minimum : ceux qui paient le moins laissent leur part à ceux qui paient plus. */
    while (g.reste < x.min_prod) {
      let mieux = null; for (const v of g.l.filter(v => !acquis(v)).sort((a, b) => a.haut[1] - b.haut[1]).slice(0, 25)) { const n = peser(M, c, sans(g.l, [v]), x); if (n.reste > (mieux || g).reste + .01) mieux = n; }
      if (!mieux) return g; g = mieux;
    }
    /* Le plus petit groupe, à 1 % près : en énergie, et en euros à se partager, sinon un petit qui paie cher partirait au profit d'un gros. */
    const apport = g => somme(g.marge, m => m), plein = g.total_kwh, riche = apport(g);
    for (const v of [...g.l].filter(v => !acquis(v)).sort((a, b) => g.par[a.cle] - g.par[b.cle])) { const n = peser(M, c, sans(g.l, [v]), x); if (n.total_kwh >= plein * (1 - x.perte_max) - 1e-6 && apport(n) >= riche - Math.abs(riche) * x.perte_max && n.reste >= x.min_prod && !n.perdants.length) g = n; }
    return g;
  }

  /* Ce que chaque clé partage et rapporte, pour un groupe donné, si tous disent oui. Le prix que paie chacun reste celui du prorata. choisie : ceux qui paient le plus servis d'abord, null si elle ne vaut pas son travail. */
  function comparer(M, c, g, x) {
    const l = [...g.l].sort((a, b) => b.haut[1] - a.haut[1]), marge = (v, par) => par[v.cle] / 1000 * (v.haut[1] - x.bas) - v.gestion, dit = r => ({ total_kwh: r.total_kwh, valeur: somme(l, v => marge(v, r.par)) - x.frais });
    const prorata = dit(g), fixe = dit(M.fixe(c, l, Object.fromEntries(l.map(v => [v.cle, g.total_kwh ? g.par[v.cle] / g.total_kwh : 0])))), seuil = Math.max(x.gain_cle, x.part_cle * Math.max(0, prorata.valeur)); let choisie = null;
    /* Servir les uns d'abord prive les autres : on adoucit jusqu'à ce que chacun garde son minimum. */
    if (l.length > 1) for (const force of [1, .75, .5, .25]) { const r = M.prevue(c, l, force), k = dit(r), gain = k.valeur - prorata.valeur; if (gain >= seuil && gain > (choisie?.gain || 0) && l.every(v => acquis(v) ? r.par[v.cle] >= g.par[v.cle] * .99 : marge(v, r.par) >= x.min_voisin)) choisie = { ...k, gain, ordre: l.map(v => v.cle) }; }
    return { prorata, fixe, choisie };
  }

  /* e : le calcul de la fiche, sans optimum déjà pris ni prix commun ; actuel : celui qui est affiché, pour comparer. seuils : ceux de config.toml ; ceux de la centrale l'emportent. */
  const lireSeuils = (seuils, donnes = {}) => ({ ...seuils, ...Object.fromEntries(["min_voisin", "min_prod"].filter(k => donnes[k] !== undefined).map(k => [k, donnes[k]])) });
  /* Ce qui cloche dans un calcul par rapport aux minimums, null si tout tient. Un optimum pris se périme : prix corrigé, voisin parti ou ajouté. */
  function tenir(e, x) {
    const ici = new Map(e.gardes.map(v => [v.cle, v])), gain = v => e.cas[0].par[v.cle] / 1000 * (v.haut[1] - v.prix) - v.gestion;
    const partis = Object.entries(e.optimum?.voisins || {}).filter(([k, prix]) => prix > 0 && !ici.has(k)).length, sous = e.gardes.filter(v => !acquis(v) && v.prix !== null && gain(v) < x.min_voisin - 2).length, prod = e.proprietaires ? e.proprietaires.some(p => (p.euros?.[1] ?? 0) < x.min_prod - 2) : (e.euros.prod?.[1] ?? 0) < x.min_prod - 2;
    return partis || sous || prod ? { partis, sous, prod } : null;
  }
  function chercher(M, c, e, base, seuils, actuel = e) {
    if (!e.plancher) return { etat: "inconnu" }; c = e.centrale || c;
    /* Dans une boucle, chaque propriétaire doit avoir son minimum. */
    const ecos = e.cas[0].ecos, parts = ecos.length > 1 ? e.producteurs.map(p => p.part) : [1], pese = f => somme(ecos, (y, i) => parts[i] * f(y)), rend = pese(y => y.prix);
    /* bas : le prix sous lequel le producteur perd à vendre à un voisin, commission et impayés compris. */
    const x = { ...lireSeuils(seuils, e.prix_donnes), base, part: ecos[0].part, rend, bas: pese(y => y.renonce) / rend, frais: pese(y => y.gestion) + somme(ecos, y => y.reseau) }, min_seul = x.min_prod, n = e.proprietaires?.length || 1; x.min_prod *= n;
    const aujourdhui = new Map(actuel.gardes.map(v => [v.cle, v.prix])),
      candidats = [...e.gardes, ...e.hors.filter(v => v.etat === "prix" && !v.convenu).map(v => ({ ...v, etat: "recruter" }))].filter(v => acquis(v) || v.haut[1] > x.bas).map(v => acquis(v) ? { ...v, fige: aujourdhui.get(v.cle) ?? v.prix } : v);
    if (!candidats.length) return { etat: "rien", raison: "prix" };
    const g = grouper(M, c, candidats, x); if (!g.l.length) return { etat: "rien", raison: "voisin" }; if (g.reste < x.min_prod) return { etat: "rien", raison: "seuil", manque: x.min_prod - g.reste };
    /* Au-dessus des minimums, la marge se partage selon le réglage général, sans jamais priver le producteur du sien. */
    const large = x.rend * somme(g.l, (v, i) => acquis(v) ? 0 : g.poids[i] * (g.marge[i] - g.du[i])), part = large > 0 ? Math.min(1 - base.part_producteur, (g.reste - x.min_prod) / large) : 0;
    const partager = part => g.l.map((v, i) => { const recu = g.par[v.cle], voulu = g.du[i] + part * (g.marge[i] - g.du[i]), prix = acquis(v) ? v.fige : recu ? Math.round(Math.min(v.haut[1], Math.max(x.bas, v.haut[1] - (voulu + v.gestion) * 1000 / recu)) * 1e4) / 1e4 : x.bas; return { ...v, recu_kwh: recu, prix, gain: recu / 1000 * (v.haut[1] - prix) - v.gestion }; }).sort((a, b) => b.recu_kwh - a.recu_kwh);
    let groupe = partager(part), chacun = null;
    if (c.producteurs) {
      const planchers = e.producteurs.map(p => p.plancher), voir = l => { const r = A.compter(M, c, l, g.par, e.plancher, ecos, planchers), qui = B.parProprietaire(r.producteurs).sort((a, b) => a.euros[1] - b.euros[1]); return { l, qui, gain: r.euros.prod[1], bon: qui[0].euros[1] >= min_seul }; };
      /* Celui qui gagne le moins fixe la limite : on laisse aux voisins ce qu'on peut sans le priver. */
      let r = voir(groupe); if (!r.bon) {
        const plein = voir(partager(0)); if (!plein.bon) return { etat: "rien", raison: "producteur", qui: plein.qui[0].nom, manque: min_seul - plein.qui[0].euros[1] };
        let a = 0, b = part; r = plein; for (let i = 0; i < 12; i++) { const m = (a + b) / 2, t = voir(partager(m)); if (t.bon) { a = m; r = t; } else b = m; }
      }
      groupe = r.l; chacun = { gain_prod: r.gain, proprietaires: e.proprietaires.map(p => r.qui.find(q => q.id === p.id)) };
    }
    return { etat: "trouve", groupe, dehors: sans(candidats, g.l).map(v => v.cle), total_kwh: g.total_kwh, autoconsommation: c.kwh_an ? g.total_kwh / c.kwh_an : 0, gain_prod: chacun ? chacun.gain_prod : A.compter(M, c, groupe, g.par, e.plancher, ecos).euros.prod[1], ...(chacun ? { proprietaires: chacun.proprietaires } : {}), gain_voisins: somme(groupe, v => v.gain), cles: comparer(M, c, g, x), cas: e.cas[0].quoi,
      avant: { cles: actuel.gardes.map(v => v.cle), tient: !tenir(actuel, x), total_kwh: actuel.total_kwh, nombre: actuel.nombre, gain_prod: actuel.euros.prod?.[1] ?? 0, gain_voisins: actuel.euros.conso?.[1] ?? 0 } };
  }

  /* Ce qui s'enregistre : le prix de chacun. Un voisin ajouté à la main et non retenu vaut 0. */
  const choix = r => ({ voisins: { ...Object.fromEntries(r.dehors.filter(k => /^x\d+$/.test(k)).map(k => [k, 0])), ...Object.fromEntries(r.groupe.map(v => [v.cle, v.prix])) } });

  /* Les mêmes voisins, déjà à leurs minimums, et rien à y gagner : inutile de le proposer. */
  const pareil = (r, ecart = 200) => r.avant.tient && r.groupe.length === r.avant.nombre && r.groupe.every(v => r.avant.cles.includes(v.cle)) && r.total_kwh <= r.avant.total_kwh * 1.01 && r.gain_prod < r.avant.gain_prod + ecart;

  /* Pour Claude : seulement des chiffres que l'app vient de calculer. nommer : comment appeler un voisin. */
  function faits(r, nommer, x) {
    const { nb } = K, mwh = v => `${nb(v / 1000)} MWh`, eur = v => { const t = K.euro(v).replace(/^[+−]/, ""); return t === "0 €" ? t : (v > 0 ? "gain de " : "perte de ") + t; }, sept = r.groupe.slice(0, 7), { fixe, choisie } = r.cles;
    return [
      "Optimum cherché par l'app, pas encore pris, chiffres estimés. C'est le meilleur groupe trouvé, pas une preuve.",
      `- Règle : le plus d'énergie partagée, avec au moins ${nb(x.min_voisin)} € par an pour chaque voisin et ${nb(x.min_prod)} € par an pour ${r.proprietaires ? "chaque propriétaire" : "le producteur"}`,
      `- Énergie partagée : ${mwh(r.avant.total_kwh)} par an aujourd'hui, ${mwh(r.total_kwh)} avec l'optimum, soit ${nb(r.autoconsommation * 100)} % de la production`,
      `- Voisins : ${nb(r.avant.nombre)} aujourd'hui, ${nb(r.groupe.length)} avec l'optimum`,
      `- ${r.proprietaires ? "Producteurs, tous ensemble" : "Producteur"} : ${eur(r.avant.gain_prod)} par an aujourd'hui, ${eur(r.gain_prod)} avec l'optimum`,
      ...(r.proprietaires || []).map(p => `  - ${p.nom} : ${eur(p.euros[1])} par an avec l'optimum`),
      `- Voisins, tous ensemble : ${eur(r.gain_voisins)} par an avec l'optimum`,
      ...(r.cas === "perdu" ? ["- Compté au cas prudent : le producteur perd son complément de rémunération sur l'énergie vendue aux voisins"] : r.cas === "garde" ? ["- Tous ces chiffres, aujourd'hui compris, supposent que le producteur garde son complément de rémunération : à vérifier dans son contrat"] : []),
      ...sept.map(v => `- ${nommer(v)} : reçoit ${mwh(v.recu_kwh)} par an, à ${nb(v.prix)} €/MWh, ${eur(v.gain)} par an pour lui${acquis(v) ? ", déjà d'accord, garde son prix" : ""}`),
      ...(r.groupe.length > 7 ? [`- Et ${nb(r.groupe.length - 7)} autres voisins, plus petits`] : []),
      "- Clé au prorata des consommations : clé par défaut d'Enedis, aucune autre ne partage plus d'énergie",
      `- Clé fixe toute l'année : ${mwh(fixe.total_kwh)} par an`,
      choisie ? `- Clé choisie, ceux qui paient le plus servis d'abord (${choisie.ordre.slice(0, 3).map(k => nommer(r.groupe.find(v => v.cle === k))).join(", puis ")}) : ${mwh(choisie.total_kwh)} par an, donc moins d'énergie que le prorata, mais environ ${K.euro(choisie.gain).replace("+", "")} de plus par an à se partager. À confirmer avec de vraies courbes : les parts partent chez Enedis 7 jours ouvrés avant, et ce qu'un voisin ne consomme pas retourne au producteur` : "- Clé choisie par quart d'heure : elle ne rapporterait pas assez pour ce groupe. Le prorata est conseillé",
    ].join("\n");
  }

  return { chercher, tenir, comparer, choix, pareil, lireSeuils, faits };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./affinage.js"), require("./boucle.js"), require("./prix.js")] : [Calculs, Affinage, Boucle, Prix]));
if (typeof module !== "undefined") module.exports = Optimum;
