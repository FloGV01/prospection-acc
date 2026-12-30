/* Le business plan complet : les comptes de la centrale année par année, sans puis avec l'opération. Aucun écran ici. Méthode dans docs/bp-complet-2026-12.md. Testé par tests/test_finance.py.
   dossier : { neuve, support, kw, kwh_an, debut (« 2027-07 »), age, recente (mise en service après 2020), vente, fin, garde, complement, frais_an: [bas, milieu, haut], estimes, voisins: [comme bp.js, avec accord], partage }.
   Une boucle : un dossier par producteur, avec en plus { id, nom, proprietaire, producteurs, fractions } comme dans bp.js. Les voisins et leurs prix sont les mêmes pour tous.
   Prix en €/MWh, comptes en euros courants, hors TVA. Le partage de l'énergie et le prix de chaque voisin viennent de bp.js. */
const Finance = (B => {
  const { hausse } = B, somme = (l, f = x => x) => l.reduce((s, x) => s + f(x), 0), SUPPORTS = ["Toiture", "Ombrière", "Sol"];

  /* Les réglages qui comptent pour cette centrale, avec les valeurs de sa taille, de son support et de son âge. */
  function liste(cfg, d) {
    const fixe = v => ({ bas: v, central: v, haut: v }), mis = {};
    for (const [cle, l] of Object.entries(cfg.par_taille)) { const x = l.find(x => (x.support ?? d.support) === d.support && d.kw <= x.max); mis[cle] = { bas: x.v[0], central: x.v[1], haut: x.v[2], ...(x.source ? { source: x.source } : {}) }; }
    if (d.neuve && d.vente) mis.tarif_neuf = { ...fixe(d.vente), source: "Ton prix de vente", preuve: "toi" };
    if (!d.recente) mis.ifer = fixe(cfg.ifer_apres);
    if (!d.neuve) mis.amort = fixe(Math.max(1, cfg.contrat_ans - d.age));
    return cfg.reglages.filter(r => r.neuve === undefined || !!r.neuve === !!d.neuve).map(r => ({ ...r, ...mis[r.cle] }));
  }

  /* Le taux qui annule la somme des flux, en %. Sans mise au départ ou sans retour, il n'existe pas.
     Une petite perte à la fin crée un second taux, négatif : si le total est positif, on ne cherche qu'au-dessus de zéro. */
  function tri(flux) {
    const van = r => somme(flux.map((f, t) => f / (1 + r) ** t)); if (!(flux[0] < 0) || !flux.some(f => f > 0)) return null;
    let a = somme(flux) > 0 ? 0 : -.99, b = 1000; if (van(a) < 0 || van(b) > 0) return null;
    for (let i = 0; i < 200; i++) { const m = (a + b) / 2; van(m) > 0 ? a = m : b = m; }
    return (a + b) / 2 * 100;
  }

  /* L'opération comme un projet à part : le montage au départ, puis ce qu'elle ajoute chaque année. Pas de taux si les flux changent trop souvent de sens : il y en aurait plusieurs. */
  function seule(flux) {
    let sens = 0, virages = 0, cumul = flux[0], retour = flux[0] < 0 ? null : 0;
    flux.forEach((f, t) => { const s = f > .005 ? 1 : f < -.005 ? -1 : sens; if (sens && s !== sens) virages++; sens = s; if (!t) return; if (retour === null && f > 0 && cumul + f >= 0) retour = t - 1 - cumul / f; cumul += f; });
    return { flux, gain: cumul, tri: flux[0] < 0 && (virages === 1 || virages === 2 && cumul > 0) ? tri(flux) : null, retour: cumul < 0 ? null : retour };
  }

  /* Les réglages dont dépendent le partage et les prix : les autres ne relancent pas ce calcul, le plus long. */
  const PARTAGE = /^(turpe_|accise|marche|marge|capture|soleil|acc_pct|vente_pct|departs|degradation|duree$|cotisation|frais_pct|tarif_neuf)/;
  function partager(d, h, choix, memoire) {
    const cle = JSON.stringify([Object.entries(h).filter(([k]) => PARTAGE.test(k)), choix.revoir, choix.taxe, choix.revenir, d.producteurs?.map(p => p.vente)]); if (memoire?.has(cle)) return memoire.get(cle);
    const r = B.simuler({ ...d, frais_an: 0, voisins: d.voisins.map(v => ({ ...v, cotisation: h.cotisation })) }, h, { revoir: true, ...choix, duree: h.duree }); memoire?.set(cle, r); return r;
  }

  /* h : une valeur par réglage. choix : { revoir: false pour ne jamais baisser un prix, taxe: false si elle devient due }. frais : le devis de gestion. */
  /* commun : dans une boucle, le partage fait une fois pour tous les producteurs. */
  function calculer(d0, h, cfg, choix = {}, memoire, commun = null) {
    const d = d0.neuve ? { ...d0, vente: h.tarif_neuf } : d0, [an0, m] = B.depart(d.debut), acc = commun || partager(d, h, choix, memoire), poids = v => v.accord ? 1 : h.part / 100, r = h.actualisation / 100, frais_an = choix.frais_an ?? d.frais_an[1];
    /* Combien de fois les onduleurs changent pendant l'étude. La dépense est mise de côté en parts égales. */
    const construction = d.neuve ? d.kw * h.invest : 0, remplacements = Math.floor((d.age + h.duree - 1) / h.onduleurs_ans) - Math.floor(d.age / h.onduleurs_ans), lignes = [], siens = []; let quote = 1;
    for (let t = 0; t < h.duree; t++) {
      const a = an0 + t, inf = hausse(h.inflation, t), g = B.avant(d.fin, a, m), capte = B.capte(h, a, m), garanti = d.vente * hausse(h.vente_pct, t), reseau = hausse(h.turpe_pct, t) * (a >= 2029 ? 1 + h.turpe_marche / 100 : 1), age = d.age + t + 1;
      const production = d.kwh_an * h.production / 100 * hausse(-h.degradation, t), tarif = g * garanti + (1 - g) * capte, garde = d.garde ? g * (garanti - capte) : 0, vente_marche = (d.complement ? 1 : 1 - g) * h.agregateur * inf;
      const tous = d.voisins.filter(v => acc.annees[t].voisins[v.cle]).map(v => ({ v, x: acc.annees[t].voisins[v.cle] })), f_ = d.fractions && d.fractions(tous.map(({ v }) => v.cle))[d.id], vus = f_ ? tous.map(({ v, x }) => ({ v, x: { ...x, kwh: x.kwh * f_[v.cle], verse: x.verse * f_[v.cle] } })) : tous;
      /* Sa part des frais de l'opération : celle de l'énergie qu'il partage cette année-là. */
      const pese = l => somme(l, ({ v, x }) => x.kwh * poids(v)), q = !f_ ? 1 : pese(tous) ? pese(vus) / pese(tous) : 1 / d.producteurs.length; if (!t) quote = q; siens.push({ annee: a, voisins: Object.fromEntries(vus.map(({ v, x }) => [v.cle, x])) });
      const partage_kwh = h.production / 100 * somme(vus, ({ v, x }) => x.kwh * poids(v)), ventes_acc = h.production / 100 * somme(vus, ({ v, x }) => x.verse * poids(v));
      const taux = d.kw < cfg.ifer_seuil_kw ? 0 : (d.recente && age > cfg.contrat_ans ? cfg.ifer_apres : h.ifer) + (!d.recente && a >= cfg.ifer_plus_ans[0] && a <= cfg.ifer_plus_ans[1] ? cfg.ifer_plus : 0);
      const ex = { maintenance: d.kw * h.maintenance * inf, assurance: d.kw * h.assurance * inf, loyer: d.kw * h.loyer * inf, onduleurs: d.kw * h.onduleurs * remplacements / h.duree * inf, societe: h.societe * inf, turpe: h.turpe_fixe * reseau, cfe: d.kw * h.cfe * inf, ifer: d.kw * taux * inf };
      const signes = somme(vus, ({ v }) => poids(v)), la = signes > 0 ? 1 : 0, f = hausse(h.frais_pct, t), presents = signes * hausse(-h.departs, t), pmo = { signes, gestion: la * frais_an * f * q, fixe: la * h.pmo_fixe * inf * q, presents, cotisations: presents * h.cotisation * f * q, ...(f_ ? { quote: q } : {}) }; pmo.contribution = Math.max(0, pmo.gestion + pmo.fixe - pmo.cotisations);
      lignes.push({ annee: a, g, garanti, capte, tarif, garde, vente_marche, production, partage_kwh, ventes_acc, ...ex, entretien: somme(Object.values(ex)), pmo, impayes: ventes_acc * h.impayes / 100, gestion_reseau: la * h.gestion_centrale * reseau, indice_acc: hausse(h.acc_pct, t) });
    }
    const base = d.neuve ? construction * (1 + (h.raccordement + h.projet) / 100) : 0, montage = d.voisins.some(v => poids(v) > 0) ? h.montage * quote : 0, n = d.neuve ? h.pret : h.pret_ans, dette = !n ? 0 : d.neuve ? base * h.dette / 100 : h.pret_reste, i = h.taux / 100;
    const facteur = n ? i ? (1 - (1 + i) ** -n) / i : n : 0, annuite = facteur ? dette / facteur : 0;      // la part de l'emprunt que rembourse 1 € payé chaque année
    function comptes(avec) {
      const investissement = base + (avec ? montage : 0), amorti = (d.neuve ? base : h.valeur_nette) + (avec ? montage : 0); let reste = dette;
      const annees = lignes.map((l, t) => {
        const S = avec ? l.partage_kwh / 1000 : 0, surplus = l.production / 1000 - S, recettes = surplus * l.tarif + S * l.garde + (avec ? l.ventes_acc : 0), agregateur = surplus * l.vente_marche, charges = l.entretien + agregateur, charges_acc = avec ? l.pmo.contribution + l.gestion_reseau + l.impayes : 0;
        const du = t < n ? annuite : 0, interets = t < n ? reste * i : 0; reste -= du - interets;
        return { ...l, surplus_kwh: surplus * 1000, recettes, agregateur, charges, charges_acc, ebe: recettes - charges - charges_acc, amortissement: t < h.amort ? amorti / h.amort : 0, annuite: du, interets, capital: du - interets, reste: Math.max(0, reste), dscr: du ? (recettes - charges - charges_acc) / du : null };
      });
      return conclure(annees, h, { investissement, apport: investissement - (d.neuve ? dette : 0), neuve: d.neuve, n, facteur });
    }
    const sans = comptes(false), avec = comptes(true), vaut = f => somme(lignes.map((l, t) => f(l) / (1 + r) ** (t + 1))), vendu = vaut(l => l.partage_kwh / 1000 * l.indice_acc) * (1 - h.impayes / 100);
    return assembler({ sans, avec, dette, duree_pret: n, annuite, construction, montage, partis: acc.partis, revus: d.voisins.filter(v => acc.annees.some((a, t) => a.voisins[v.cle] && a.voisins[v.cle].prix < v.prix * hausse(h.acc_pct, t) - 1e-6)).map(v => v.cle), partage: d.fractions ? { ...acc, annees: siens } : acc,
      sommes: { depenses: base + vaut(l => l.entretien), produit: vaut(l => l.production / 1000), renonce: montage + vaut(l => l.partage_kwh / 1000 * (l.tarif - l.garde - l.vente_marche) + l.pmo.contribution + l.gestion_reseau), vendu } });
  }
  /* Ce qui se lit de deux comptes, sans puis avec : pareil pour une centrale ou pour toutes celles d'un propriétaire. */
  const assembler = r => ({ ...r, gain_van: r.avec.van - r.sans.van, operation: seule(r.avec.flux_projet.map((f, t) => f - r.sans.flux_projet[t])), cout_kwh: r.sommes.depenses / r.sommes.produit, prix_min: r.sommes.vendu > 0 ? r.sommes.renonce / r.sommes.vendu : null });

  /* L'impôt, puis ce qui reste. annees : les comptes avant impôt. L'impôt se calcule une fois par propriétaire : ses centrales sont dans la même société. */
  function conclure(annees, h, { investissement, apport, neuve, n, facteur }) {
    const r = h.actualisation / 100, imposer = resultat => { let report = 0; return resultat.map(x => { const imposable = Math.max(0, x - report); report = Math.max(0, report - x); return Math.min(imposable, h.is_seuil) * h.is_reduit / 100 + Math.max(0, imposable - h.is_seuil) * h.is_normal / 100; }); };
      const impot = imposer(annees.map(a => a.ebe - a.amortissement - a.interets)), sans_pret = imposer(annees.map(a => a.ebe - a.amortissement)); let tresorerie = -apport, retour = apport > 0 ? null : 0;
      annees.forEach((a, t) => { const flux = a.ebe - impot[t] - a.annuite; if (retour === null && tresorerie + flux >= 0) retour = t - tresorerie / flux; tresorerie += flux; Object.assign(a, { impot: impot[t], impot_sans_pret: sans_pret[t], resultat: a.ebe - a.amortissement - a.interets - impot[t], flux, tresorerie }); });
      if (tresorerie < 0) retour = null;
      const flux_projet = [-investissement, ...annees.map(a => a.ebe - a.impot_sans_pret)], flux_apport = [-apport, ...annees.map(a => a.flux)], couverts = annees.filter(a => a.dscr !== null).map(a => a.dscr);
      return { investissement, apport, annees, flux_projet, flux_apport, van: somme(flux_projet.map((f, t) => f / (1 + r) ** t)), tri_projet: neuve ? tri(flux_projet) : null, tri_apport: neuve ? tri(flux_apport) : null, tresorerie, retour,
        dscr_min: couverts.length ? Math.min(...couverts) : null, dscr_moyen: couverts.length ? somme(couverts) / couverts.length : null, pret_possible: neuve && facteur !== null ? n === 0 ? 0 : Math.max(0, Math.min(...annees.slice(0, n).map(a => a.ebe)) / h.dscr * facteur) : null };
  }

  /* Les centrales d'un même propriétaire : leurs comptes s'additionnent, puis l'impôt et ce qui en découle se refont une fois. */
  const SOMMES = ["production", "partage_kwh", "ventes_acc", "surplus_kwh", "entretien", "recettes", "agregateur", "charges", "charges_acc", "ebe", "amortissement", "annuite", "interets", "capital", "reste", "impayes", "gestion_reseau"];
  function reunir(l, h, neuves) {
    if (l.length === 1) return { ...l[0], centrales: l }; const plus = f => somme(l, f), cote = c => {
      const annees = l[0][c].annees.map((a, t) => { const x = Object.fromEntries(SOMMES.map(k => [k, plus(r => r[c].annees[t][k])])); return { annee: a.annee, ...x, pmo: { contribution: plus(r => r[c].annees[t].pmo.contribution) }, dscr: x.annuite ? x.ebe / x.annuite : null }; });
      return conclure(annees, h, { investissement: plus(r => r[c].investissement), apport: plus(r => r[c].apport), neuve: neuves, n: Math.max(...l.map(r => r.duree_pret)), facteur: null });
    };
    return assembler({ sans: cote("sans"), avec: cote("avec"), dette: plus(r => r.dette), duree_pret: Math.max(...l.map(r => r.duree_pret)), annuite: plus(r => r.annuite), construction: plus(r => r.construction), montage: plus(r => r.montage), partis: l[0].partis, revus: l[0].revus, centrales: l, sommes: Object.fromEntries(Object.keys(l[0].sommes).map(k => [k, plus(r => r.sommes[k])])) });
  }

  /* ---------- Une boucle ---------- */
  /* Ce qui se règle centrale par centrale. Le reste (marché, taxes, contrats, durée, organisateur) est commun : c'est la centrale du projet qui le donne. */
  const PROPRES = ["production", "invest", "raccordement", "projet", "tarif_neuf", "pret_reste", "pret_ans", "valeur_nette", "maintenance", "assurance", "loyer", "onduleurs", "onduleurs_ans", "societe", "turpe_fixe", "cfe", "ifer", "dette", "taux", "pret", "dscr", "amort"];
  /* Les réglages de chaque producteur : [{ liste, hyp }], celui du projet en premier. */
  function hypotheses(dossiers, reglages, cfg, corrections) {
    const lus = dossiers.map(d => { const l = [...reglages, ...liste(cfg, d)]; return { liste: l, hyp: B.lire(l, corrections, d.id) }; }), [un] = lus;
    return lus.map(x => ({ ...x, hyp: Object.fromEntries(Object.entries(x.hyp).map(([k, v]) => [k, PROPRES.includes(k) || !un.hyp[k] ? v : un.hyp[k]])) }));
  }
  /* hs : une valeur par réglage, pour chaque producteur. Rend un résultat par propriétaire. */
  function calculerBoucle(dossiers, hs, cfg, choix, memoire) {
    const producteurs = dossiers.map((d, i) => ({ id: d.id, vente: d.neuve ? hs[i].tarif_neuf : d.vente, fin: d.fin, garde: d.garde })), commun = partager({ ...dossiers[0], producteurs }, hs[0], choix, memoire);
    const r = dossiers.map((d, i) => calculer({ ...d, producteurs }, hs[i], cfg, choix, memoire, commun)), m = new Map(); dossiers.forEach((d, i) => m.set(d.proprietaire, [...(m.get(d.proprietaire) || []), i]));
    return [...m].map(([id, l]) => ({ id, l, r: reunir(l.map(i => r[i]), hs[l[0]], l.every(i => dossiers[i].neuve)) }));
  }
  const nommer = l => l[0].nom + (l.length > 1 ? ` et ${l.length - 1} autre${l.length > 2 ? "s" : ""}` : "");
  /* Tous les propriétaires ensemble : une addition, chacun garde son impôt. */
  function totaliser(l) {
    const cote = c => ({ van: somme(l, r => r[c].van), investissement: somme(l, r => r[c].investissement), apport: somme(l, r => r[c].apport), tresorerie: somme(l, r => r[c].tresorerie), flux_projet: l[0][c].flux_projet.map((_, t) => somme(l, r => r[c].flux_projet[t])), flux_apport: l[0][c].flux_apport.map((_, t) => somme(l, r => r[c].flux_apport[t])),
      annees: l[0][c].annees.map((a, t) => ({ annee: a.annee, ...Object.fromEntries([...SOMMES, "impot", "flux", "tresorerie"].map(k => [k, somme(l, r => r[c].annees[t][k])])) })) });
    return assembler({ sans: cote("sans"), avec: cote("avec"), montage: somme(l, r => r.montage), dette: somme(l, r => r.dette), partis: l[0].partis, sommes: Object.fromEntries(Object.keys(l[0].sommes).map(k => [k, somme(l, r => r.sommes[k])])) });
  }
  function etudierBoucle(dossiers, x, cfg, memoire = new Map()) {
    const cas = q => calculerBoucle(dossiers, x.map(y => B.cote(y.hyp, y.liste, q)), cfg, { frais_an: dossiers[0].frais_an[2 - q] }, memoire), l = [cas(0), cas(1), cas(2)], trois = f => ({ prudent: f(l[0]), central: f(l[1]), favorable: f(l[2]) });
    return { proprietaires: l[1].map((p, i) => ({ id: p.id, ids: p.l.map(j => dossiers[j].id), nom: nommer(p.l.map(j => dossiers[j])), kw: somme(p.l, j => dossiers[j].kw), ...trois(c => c[i].r) })), total: trois(c => totaliser(c.map(p => p.r))) };
  }

  /* Un prêt dont on ne connaît pas la durée : sans elle, il ne serait jamais remboursé et le résultat serait faux. hyp : rendu de Bp.lire. */
  const trous = (d, hyp) => !d.neuve && hyp.pret_reste[1] > 0 && !hyp.pret_ans[1] ? ["pret_ans"] : [];

  /* Prudent, central, favorable : tous les réglages du mauvais côté, au milieu, du bon côté. reglages : ceux de bp.js et ceux d'ici. */
  function etudier(d, hyp, reglages, cfg, memoire = new Map()) {
    const cas = q => calculer(d, B.cote(hyp, reglages, q), cfg, { frais_an: d.frais_an[2 - q] }, memoire);
    return { prudent: cas(0), central: cas(1), favorable: cas(2) };
  }
  /* Ce que change chaque réglage, un seul à la fois, sur la valeur de la centrale avec l'opération. Plus long : à la demande. */
  const effets = (d, hyp, reglages, cfg, memoire = new Map()) => { const centre = B.cote(hyp, reglages, 1); return peser(d, hyp, reglages, (change, choix) => calculer(d, { ...centre, ...change(hyp, centre) }, cfg, choix, memoire)); };
  /* Dans une boucle, un réglage bouge pour tous les producteurs à la fois ; on lit ce qu'en retire un propriétaire. */
  function effetsBoucle(dossiers, x, cfg, proprietaire, memoire = new Map()) {
    const i = dossiers.findIndex(d => d.proprietaire === proprietaire), centres = x.map(y => B.cote(y.hyp, y.liste, 1));
    return peser(dossiers[i], x[i].hyp, x[i].liste, (change, choix) => calculerBoucle(dossiers, x.map((y, j) => ({ ...centres[j], ...change(y.hyp, centres[j]) })), cfg, choix || {}, memoire).find(p => p.id === proprietaire).r);
  }
  function peser(d, hyp, reglages, van) {
    const mettre = (cles, i) => h => Object.fromEntries(cles.filter(k => h[k]).map(k => [k, h[k][i]])), base = van(() => ({})), ecart = x => x.avec.van - base.avec.van;
    const bascules = reglages.filter(r => r.mauvais && r.cle !== "actualisation" && r.cle !== "impot" && hyp[r.cle][0] !== hyp[r.cle][2]).map(r => { const x = ecart(van(mettre([r.cle], 0))), y = ecart(van(mettre([r.cle], 2))); return { cle: r.cle, nom: r.nom, bas: Math.min(0, x, y), haut: Math.max(0, x, y) }; }).filter(b => Math.max(-b.bas, b.haut) >= 50).sort((a, b) => (b.haut - b.bas) - (a.haut - a.bas));
    const bas = mettre(reglages.filter(r => /^marche_2/.test(r.cle)).map(r => r.cle), 0), rien = () => ({}), dit = (cle, nom, x) => ({ cle, nom, van: x.avec.van, gain_van: x.gain_van, tri_apport: x.avec.tri_apport, ecart: ecart(x) }), l = d.voisins.length;
    return { base: base.avec.van, bascules, scenarios: [l && dit("moitie", "Deux fois moins de voisins signent", van((h, c) => ({ part: c.part / 2 }))), l && dit("sans_revoir", "Les prix des voisins ne sont jamais revus", van(rien, { revoir: false })), dit("marche_bas", "Le marché reste bas", van(bas)), base.partis.length && dit("revenir", "Les voisins partis reviennent dès qu'ils y regagnent", van(rien, { revenir: true })), d.voisins.some(v => v.accise > 0) && dit("taxe", "La taxe devient due", van(rien, { taxe: false })), d.neuve && dit("construction", "La construction coûte 10 % de plus", van((h, c) => c.invest ? { invest: c.invest * 1.1 } : {}))].filter(Boolean) };
  }

  /* Le dossier d'une centrale, avec ce qu'on sait et, à défaut, ce qu'on estime. Les mêmes entrées que Bp.dossier. frais : la fourchette des frais de gestion. */
  const support = c => { const s = c.plancher?.source || ""; return /parking|ombri/i.test(s) ? 1 : /\bsol\b/i.test(s) ? 2 : 0; }, plus = (date, ans) => `${+date.slice(0, 4) + ans}${date.slice(4)}`;
  /* partage : Affinage.partager. repartir : Affinage.repartir. Une boucle rend en plus « boucle » : un dossier par producteur, le sien d'abord ; s'il en manque un, qui le dit. */
  function dossier(M, c, e, su, debut, partage, frais, cfg, repartir) {
    const x = e.centrale || c, ps = x.producteurs, voulu = B.jour(su[c.id]?.debut), depart = voulu ? voulu.slice(0, 7) : debut; if (!ps) return seul(M, c, e, e.prix_donnes, x, su, depart, !!voulu, partage, frais, cfg);
    const l = ps.map(p => ({ p, ...seul(M, p, e, { ...p.reglages, frais_an: e.prix_donnes.frais_an }, x, su, depart, !!voulu, partage, frais, cfg) })), creux = l.find(y => !y.dossier), lu = { neuve: l[0].neuve, support: l[0].support };
    if (creux) return { ...lu, manque: creux.manque, qui: creux.p.titre, id: creux.p.id, dossier: null };
    const producteurs = l.map(({ p, dossier: d }) => ({ id: p.id, vente: d.vente, fin: d.fin, garde: d.garde })), fractions = B.fractionner(e.rangs, v => repartir(M, x, v)), boucle = l.map(({ p, dossier: d }) => ({ ...d, id: p.id, nom: p.titre, proprietaire: p.proprietaire_id, producteurs, fractions }));
    return { ...lu, manque: [], dossier: boucle[0], boucle };
  }
  function seul(M, c, e, prix_donnes, x, su, depart, voulu, partage, frais, cfg) {
    const s = su[c.id] || {}, service = B.jour(c.date_service), neuve = s.neuve === undefined ? !service || service.slice(0, 7) > depart : !!s.neuve, future = !service || service.slice(0, 7) > depart, { vente, frais_an, complement } = prix_donnes, libre = /^vente libre/i.test(c.contrat || "");
    const lu = { neuve, support: [0, 1, 2].includes(s.support) ? s.support : support(c) }; if (!neuve && !service) return { ...lu, manque: ["date"], dossier: null };
    const estimes = [], sinon = (cle, v, defaut) => v === undefined || v === null ? (estimes.push(cle), defaut) : v, prix = neuve ? (future ? vente ?? null : null) : libre && vente === undefined ? (estimes.push("vente"), 0) : sinon("vente", vente, c.plancher?.prix?.[1] ?? null);
    if (!neuve && prix === null) return { ...lu, manque: ["vente"], dossier: null };
    const fin = neuve ? plus(depart, cfg.contrat_ans) + "-01" : libre ? vente === undefined ? depart + "-01" : null : sinon("fin", B.jour(s.fin), service ? plus(service, cfg.contrat_ans) : depart + "-01");
    const gardes = e.rangs.filter(v => v.prix !== null && v.prix !== undefined), [an, m] = B.depart(depart), bout = new Date(Date.UTC(an, m + cfg.fin_voisin_mois)).toISOString().slice(0, 10), nom = v => v.mention_nom === "inconnue" ? v.adresse || "Voisin sans nom" : v.nom, memoire = new Map();
    if (!voulu) estimes.push("debut"); if (neuve) estimes.push("fin"); if (!c.courbe) estimes.push("production"); if (frais_an === undefined) estimes.push("frais_an"); if (gardes.some(v => v.etat !== "accord" || !v.facture || !v.courbe || !B.jour(v.signe?.fin))) estimes.push("voisins");
    return { ...lu, manque: [], dossier: {
      ...lu, kw: c.kw, kwh_an: c.kwh_an, debut: depart, age: neuve ? 0 : Math.max(0, Math.floor(((an * 12 + m) - (+service.slice(0, 4) * 12 + +service.slice(5, 7) - 1)) / 12)), recente: neuve || service > "2021-01-01", vente: prix, fin,
      garde: !neuve && !!c.plancher?.complement && complement === 1, complement: neuve ? c.kw > cfg.oa_max_kw : !!c.plancher?.complement, frais_an: frais_an === undefined ? frais : [frais_an, frais_an, frais_an], estimes,
      voisins: gardes.map(v => ({ cle: v.cle, nom: nom(v), accord: v.etat === "accord", prix: v.prix, paye: v.haut[1] - (v.accise || 0), accise: v.accise || 0, gestion: v.gestion || 0, fin: B.jour(v.signe?.fin) || bout })),
      partage(cles) { const k = cles.join(); if (!memoire.has(k)) memoire.set(k, cles.length ? partage(M, x, gardes.filter(v => cles.includes(v.cle))).par : {}); return memoire.get(k); },
    } };
  }

  /* Des chiffres inventés : une centrale de 1 MWc et douze voisins. */
  const exemple = neuve => ({ neuve: !!neuve, support: 0, kw: 1000, kwh_an: 1.1e6, debut: "2027-01", age: neuve ? 0 : 6, recente: !!neuve, vente: neuve ? null : 88, fin: neuve ? "2047-01-01" : "2040-12-31", garde: false, complement: !!neuve, frais_an: [2000, 3000, 5000], estimes: [],
    voisins: Array.from({ length: 12 }, (_, i) => ({ cle: "e" + i, nom: "Voisin " + (i + 1), accord: false, prix: 105, paye: 124 + i * 2, accise: 0, gestion: 66, fin: `${2028 + i % 4}-12-31` })), partage: cles => Object.fromEntries(cles.map(k => [k, 50000])) });
  return { liste, tri, seule, calculer, trous, etudier, effets, hypotheses, etudierBoucle, effetsBoucle, PROPRES, dossier, exemple, support, SUPPORTS };
})(typeof module !== "undefined" ? require("./bp.js") : Bp);
if (typeof module !== "undefined") module.exports = Finance;
