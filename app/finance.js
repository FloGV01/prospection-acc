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

  /* Les réglages dont dépendent le partage et les prix : les autres ne relancent pas ce calcul, le plus long. */
  const PARTAGE = /^(turpe_|accise|marche|marge|capture|soleil|acc_pct|vente_pct|duree|degradation|tarif_neuf)/;
  function partager(d, h, choix, memoire) {
    const cle = JSON.stringify([Object.entries(h).filter(([k]) => PARTAGE.test(k)), choix.taxe, d.voisins.map(v => v.prix), d.producteurs?.map(p => p.vente)]); if (memoire?.has(cle)) return memoire.get(cle);
    const r = B.simuler({ ...d, frais_an: 0 }, h, { ...choix, duree: h.duree }); memoire?.set(cle, r); return r;
  }

  /* h : une valeur par réglage. choix : { taxe: false si elle devient due }. */
  /* commun : dans une boucle, le partage fait une fois pour tous les producteurs. */
  function calculer(d0, h, cfg, choix = {}, memoire, commun = null) {
    const d = d0.neuve ? { ...d0, vente: h.tarif_neuf } : d0, [an0, m] = B.depart(d.debut), acc = commun || partager(d, h, choix, memoire), poids = v => v.accord ? 1 : h.part / 100, r = h.actualisation / 100, frais_an = choix.frais_an ?? d.frais_an[1];
    /* Combien de fois les onduleurs changent pendant l'étude. La dépense est mise de côté en parts égales. */
    const construction = d.neuve ? d.kw * h.invest : 0, remplacements = Math.floor((d.age + h.duree - 1) / h.onduleurs_ans) - Math.floor(d.age / h.onduleurs_ans), lignes = [], siens = [];
    for (let t = 0; t < h.duree; t++) {
      const a = an0 + t, inf = hausse(h.inflation, t), { g, capte, garanti, reseau, tarif, garde, vente_marche, indice_acc, indice_frais: f } = B.annee(d, h, t, a, m), age = d.age + t + 1;
      const production = d.kwh_an * h.production / 100 * hausse(-h.degradation, t);
      const tous = d.voisins.filter(v => acc.annees[t].voisins[v.cle]).map(v => ({ v, x: acc.annees[t].voisins[v.cle] })), f_ = d.fractions && d.fractions(tous.map(({ v }) => v.cle))[d.id], vus = f_ ? tous.map(({ v, x }) => ({ v, x: { ...x, kwh: x.kwh * f_[v.cle], verse: x.verse * f_[v.cle] } })) : tous;
      /* Sa part des frais de l'opération : celle de l'énergie qu'il partage cette année-là. */
      const pese = l => somme(l, ({ v, x }) => x.kwh * poids(v)), q = !f_ ? 1 : pese(tous) ? pese(vus) / pese(tous) : 1 / d.producteurs.length; siens.push({ annee: a, voisins: Object.fromEntries(vus.map(({ v, x }) => [v.cle, x])) });
      const partage_kwh = h.production / 100 * somme(vus, ({ v, x }) => x.kwh * poids(v)), ventes_acc = h.production / 100 * somme(vus, ({ v, x }) => x.verse * poids(v));
      const taux = d.kw < cfg.ifer_seuil_kw ? 0 : (d.recente && age > cfg.contrat_ans ? cfg.ifer_apres : h.ifer) + (!d.recente && a >= cfg.ifer_plus_ans[0] && a <= cfg.ifer_plus_ans[1] ? cfg.ifer_plus : 0);
      const ex = { maintenance: d.kw * h.maintenance * inf, assurance: d.kw * h.assurance * inf, loyer: d.kw * h.loyer * inf, onduleurs: d.kw * h.onduleurs * remplacements / h.duree * inf, societe: h.societe * inf, turpe: h.turpe_fixe * reseau, cfe: d.kw * h.cfe * inf, ifer: d.kw * taux * inf };
      const signes = somme(vus, ({ v }) => poids(v)), la = signes > 0 ? 1 : 0, pmo = { signes, gestion: la * frais_an * f * q, commission: partage_kwh / 1000 * h.commission, ...(f_ ? { quote: q } : {}) }; pmo.contribution = pmo.gestion + pmo.commission;
      lignes.push({ annee: a, g, garanti, capte, tarif, garde, vente_marche, production, partage_kwh, ventes_acc, ...ex, entretien: somme(Object.values(ex)), pmo, impayes: ventes_acc * h.impayes / 100, gestion_reseau: la * h.gestion_centrale * reseau, indice_acc });
    }
    const base = d.neuve ? construction * (1 + (h.raccordement + h.projet) / 100) : 0, n = d.neuve ? h.pret : h.pret_ans, dette = !n ? 0 : d.neuve ? base * h.dette / 100 : h.pret_reste, i = h.taux / 100;
    const facteur = n ? i ? (1 - (1 + i) ** -n) / i : n : 0, annuite = facteur ? dette / facteur : 0;      // la part de l'emprunt que rembourse 1 € payé chaque année
    function comptes(avec) {
      const investissement = base, amorti = d.neuve ? base : h.valeur_nette; let reste = dette;
      const annees = lignes.map((l, t) => {
        const S = avec ? l.partage_kwh / 1000 : 0, surplus = l.production / 1000 - S, recettes = surplus * l.tarif + S * l.garde + (avec ? l.ventes_acc : 0), agregateur = surplus * l.vente_marche, charges = l.entretien + agregateur, charges_acc = avec ? l.pmo.contribution + l.gestion_reseau + l.impayes : 0;
        const du = t < n ? annuite : 0, interets = t < n ? reste * i : 0; reste -= du - interets;
        return { ...l, surplus_kwh: surplus * 1000, recettes, agregateur, charges, charges_acc, ebe: recettes - charges - charges_acc, amortissement: t < h.amort ? amorti / h.amort : 0, annuite: du, interets, capital: du - interets, reste: Math.max(0, reste), dscr: du ? (recettes - charges - charges_acc) / du : null };
      });
      return conclure(annees, h, { investissement, apport: investissement - (d.neuve ? dette : 0), neuve: d.neuve, n, facteur });
    }
    const sans = comptes(false), avec = comptes(true), vaut = f => somme(lignes.map((l, t) => f(l) / (1 + r) ** (t + 1))), vendu = vaut(l => l.partage_kwh / 1000 * l.indice_acc) * (1 - h.impayes / 100);
    return assembler({ sans, avec, dette, duree_pret: n, annuite, construction, partage: d.fractions ? { ...acc, annees: siens } : acc,
      sommes: { depenses: base + vaut(l => l.entretien), produit: vaut(l => l.production / 1000), renonce: vaut(l => l.partage_kwh / 1000 * (l.tarif - l.garde - l.vente_marche) + l.pmo.contribution + l.gestion_reseau), vendu } });
  }
  /* Ce qui se lit de deux comptes, sans puis avec : pareil pour une centrale ou pour toutes celles d'un propriétaire. */
  const assembler = r => ({ ...r, gain_van: r.avec.van - r.sans.van, cout_kwh: r.sommes.depenses / r.sommes.produit, prix_min: r.sommes.vendu > 0 ? r.sommes.renonce / r.sommes.vendu : null });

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
    return assembler({ sans: cote("sans"), avec: cote("avec"), dette: plus(r => r.dette), duree_pret: Math.max(...l.map(r => r.duree_pret)), annuite: plus(r => r.annuite), construction: plus(r => r.construction), centrales: l, sommes: Object.fromEntries(Object.keys(l[0].sommes).map(k => [k, plus(r => r.sommes[k])])) });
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
    return assembler({ sans: cote("sans"), avec: cote("avec"), dette: somme(l, r => r.dette), sommes: Object.fromEntries(Object.keys(l[0].sommes).map(k => [k, somme(l, r => r.sommes[k])])) });
  }
  /* Normal : un voisin pas encore d'accord compte pour la part réglée, la moitié au départ. Optimiste : les mêmes voisins en entier, au prix le plus haut. Celui qui a dit oui compte en entier, à son prix, dans les deux. */
  const OPTIMISTE = { part: 100 }, haut = d => ({ ...d, voisins: d.voisins.map(v => ({ ...v, prix: v.accord ? v.prix : v.prix_haut ?? v.prix })) });
  function etudierBoucle(dossiers, x, cfg, memoire = new Map()) {
    const cas = (l, plus) => calculerBoucle(l, x.map(y => ({ ...B.cote(y.hyp, y.liste, 1), ...plus })), cfg, {}, memoire), n = cas(dossiers, {}), o = cas(dossiers.map(haut), OPTIMISTE), deux = f => ({ normal: f(n), optimiste: f(o) });
    return { proprietaires: n.map((p, i) => ({ id: p.id, ids: p.l.map(j => dossiers[j].id), nom: nommer(p.l.map(j => dossiers[j])), kw: somme(p.l, j => dossiers[j].kw), ...deux(c => c[i].r) })), total: deux(c => totaliser(c.map(p => p.r))) };
  }

  /* Un prêt dont on ne connaît pas la durée : sans elle, il ne serait jamais remboursé et le résultat serait faux. hyp : rendu de Bp.lire. */
  const trous = (d, hyp) => !d.neuve && hyp.pret_reste[1] > 0 && !hyp.pret_ans[1] ? ["pret_ans"] : [];

  /* Les deux scénarios avec l'opération ; « sans » est dans chacun. reglages : ceux de bp.js et ceux d'ici. */
  function etudier(d, hyp, reglages, cfg, memoire = new Map()) {
    const h = B.cote(hyp, reglages, 1); return { normal: calculer(d, h, cfg, {}, memoire), optimiste: calculer(haut(d), { ...h, ...OPTIMISTE }, cfg, {}, memoire) };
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
    const bas = mettre(reglages.filter(r => /^marche_2/.test(r.cle)).map(r => r.cle), 0), dit = (cle, nom, x) => ({ cle, nom, van: x.avec.van, gain_van: x.gain_van, tri_apport: x.avec.tri_apport, ecart: ecart(x) });
    return { base: base.avec.van, bascules, scenarios: [dit("marche_bas", "Le marché reste bas", van(bas)), d.voisins.some(v => v.accise > 0) && dit("taxe", "La taxe devient due", van(() => ({}), { taxe: false })), d.neuve && dit("construction", "La construction coûte 10 % de plus", van((h, c) => c.invest ? { invest: c.invest * 1.1 } : {}))].filter(Boolean) };
  }

  /* Le dossier d'une centrale, avec ce qu'on sait et, à défaut, ce qu'on estime. Les mêmes entrées que Bp.dossier. frais : la fourchette des frais de gestion. */
  const support = c => { const s = c.plancher?.source || ""; return /parking|ombri/i.test(s) ? 1 : /\bsol\b/i.test(s) ? 2 : 0; }, plus = (date, ans) => `${+date.slice(0, 4) + ans}${date.slice(4)}`;
  /* partage : Affinage.partager. repartir : Affinage.repartir. Une boucle rend en plus « boucle » : un dossier par producteur, le sien d'abord ; s'il en manque un, qui le dit. */
  function dossier(M, c, e, su, debut, partage, frais, cfg, repartir) {
    const x = e.centrale || c, ps = x.producteurs, voulu = B.jour(su[c.id]?.debut), depart = B.debuter(x, voulu, debut); if (!ps) return seul(M, c, e, e.prix_donnes, x, su, depart, !!voulu, partage, frais, cfg);
    const l = ps.map(p => ({ p, ...seul(M, p, e, { ...p.reglages, frais_an: e.prix_donnes.frais_an }, x, su, depart, !!voulu, partage, frais, cfg) })), creux = l.find(y => !y.dossier), lu = { neuve: l[0].neuve, support: l[0].support };
    if (creux) return { ...lu, manque: creux.manque, qui: creux.p.titre, id: creux.p.id, dossier: null };
    const producteurs = l.map(({ p, dossier: d }) => ({ id: p.id, vente: d.vente, fin: d.fin, garde: d.garde })), fractions = B.fractionner(e.rangs, v => repartir(M, x, v)), boucle = l.map(({ p, dossier: d }) => ({ ...d, id: p.id, nom: p.titre, proprietaire: p.proprietaire_id, producteurs, fractions }));
    return { ...lu, manque: [], dossier: boucle[0], boucle };
  }
  /* Comment cette centrale vend aujourd'hui : neuve ou non, son prix, la fin de son contrat, son complément. Le verdict et le plan lisent la même chose.
     manque : ce qui empêche le plan. Le verdict se calcule quand même, une centrale sans date étant comptée comme neuve. */
  function conditions(c, { vente, complement }, su, depart, cfg) {
    const s = su?.[c.id] || {}, service = B.jour(c.date_service), future = !service || service.slice(0, 7) > depart, neuve = s.neuve === undefined ? future : !!s.neuve, arrete = !!c.fin_loi, libre = arrete || /^vente libre/i.test(c.contrat || ""), [an, m] = B.depart(depart);
    if (arrete) vente = undefined;      // son ancien prix ne vaut plus
    const lu = { neuve, support: [0, 1, 2].includes(s.support) ? s.support : support(c) }, estimes = [], sinon = (cle, v, defaut) => v === undefined || v === null ? (estimes.push(cle), defaut) : v;
    const prix = neuve ? (future ? vente ?? null : null) : libre && vente === undefined ? (estimes.push("vente"), 0) : sinon("vente", vente, c.plancher?.prix?.[1] ?? null);
    const fin = neuve ? plus(depart, cfg.contrat_ans) + "-01" : libre ? vente === undefined ? depart + "-01" : null : sinon("fin", B.jour(s.fin), service ? plus(service, cfg.contrat_ans) : depart + "-01");
    return { ...lu, estimes, manque: c.crete_inconnue ? ["crete"] : !neuve && !service ? ["date"] : !neuve && prix === null ? ["vente"] : [], kw: c.kw, kwh_an: c.kwh_an, debut: depart, age: neuve || !service ? 0 : Math.max(0, Math.floor(((an * 12 + m) - (+service.slice(0, 4) * 12 + +service.slice(5, 7) - 1)) / 12)), recente: neuve || service > "2021-01-01", vente: prix, fin,
      garde: !neuve && !!c.plancher?.complement && complement === 1, complement: neuve ? c.kw > cfg.oa_max_kw : !!c.plancher?.complement };
  }
  /* Ce que rapporte et coûte l'opération, en moyenne par an sur la durée du contrat. Le gain d'une centrale est
     prix × (MWh × prix vendu) − renonce × MWh − gestion − reseau, exactement celui de calculer() : c'est ce qui met d'accord la liste, l'analyse, l'optimum et le plan.
     base.eco : { reglages, finance, corrections, debut }. Sans lui, une seule année, sans indice : pour les essais. garde : le cas étudié. */
  const moyenne = (l, f) => somme(l, f) / l.length;
  /* Une par producteur. Dans une boucle, le démarrage et les réglages communs viennent de la première centrale, comme dans hypotheses(). */
  function economies(c, donnes, base, su, garde) {
    const E = base.eco, dit = x => garde && !!x.plancher.complement; if (!c.producteurs) return [economie(c, donnes, base, su, dit(c))];
    const s = su || E?.corrections || {}, un = c.producteurs[0], voulu = E && B.jour(s[un.id]?.debut), l = E && [...E.reglages, ...E.finance.reglages], communs = E ? { debut: B.debuter(c, voulu, E.debut), h: Object.fromEntries(Object.entries(B.cote(B.lire(l, s, un.id), l, 1)).filter(([k]) => !PROPRES.includes(k))) } : null;
    return c.producteurs.map(p => economie(p, { ...p.reglages, frais_an: donnes.frais_an }, base, su, p.reglages.complement === undefined ? dit(p) : p.reglages.complement === 1 && !!p.plancher.complement, communs));
  }
  function economie(c, donnes, base, su, garde, communs = null) {
    const E = base.eco, frais = donnes.frais_an ?? base.frais_an[1]; if (!E) { const p = c.plancher; return { duree: 1, part: 1, marche: null, commission: 0, prix: 1, energie: 1, renonce: garde && p.complement || c.fin_loi ? base.marche[1] : donnes.vente ?? p.prix?.[1] ?? 0, gestion: frais, reseau: 0 }; }
    const s = su || E.corrections || {}, voulu = B.jour(s[c.id]?.debut), depart = communs?.debut || B.debuter(c, voulu, E.debut), x = conditions(c, { vente: donnes.vente, complement: garde ? 1 : 0 }, s, depart, E.finance), l = [...E.reglages, ...liste(E.finance, x)], h = { ...B.cote(B.lire(l, s, c.id), l, 1), ...communs?.h };
    const d = x.neuve ? { ...x, vente: h.tarif_neuf } : { ...x, vente: x.vente ?? 0 }, [an0, m] = B.depart(depart), n = Math.min(h.duree_ferme, h.duree), ans = Array.from({ length: n }, (_, t) => B.annee(d, h, t, an0 + t, m)), u = y => y.usure * h.production / 100;
    return { duree: n, part: h.part / 100, marche: d.garde || c.fin_loi ? moyenne(ans, y => y.capte) : null, commission: h.commission, energie: moyenne(ans, u), prix: moyenne(ans, y => u(y) * y.indice_acc) * (1 - h.impayes / 100), renonce: moyenne(ans, y => u(y) * (y.renonce + h.commission)), gestion: moyenne(ans, y => frais * y.indice_frais), reseau: moyenne(ans, y => h.gestion_centrale * y.reseau) };
  }

  function seul(M, c, e, prix_donnes, x, su, depart, voulu, partage, frais, cfg) {
    const { manque, estimes, ...lu } = conditions(c, prix_donnes, su, depart, cfg), { frais_an } = prix_donnes; if (manque.length) return { neuve: lu.neuve, support: lu.support, manque, dossier: null };
    const gardes = e.rangs.filter(v => v.prix !== null && v.prix !== undefined), [an, m] = B.depart(depart), bout = new Date(Date.UTC(an, m + cfg.fin_voisin_mois)).toISOString().slice(0, 10), nom = v => v.mention_nom === "inconnue" ? v.adresse || "Voisin sans nom" : v.nom, memoire = new Map();
    if (!voulu) estimes.push("debut"); if (lu.neuve) estimes.push("fin"); if (!c.courbe) estimes.push("production"); if (gardes.some(v => v.etat !== "accord" || !v.facture || !v.courbe || !B.jour(v.signe?.fin))) estimes.push("voisins");
    return { neuve: lu.neuve, support: lu.support, manque: [], dossier: {
      ...lu, frais_an: frais_an === undefined ? frais : [frais_an, frais_an, frais_an], estimes,
      voisins: gardes.map(v => ({ cle: v.cle, nom: nom(v), accord: v.etat === "accord", prix: v.prix, prix_haut: v.prix_haut ?? v.prix, paye: v.haut[1] - (v.accise || 0), accise: v.accise || 0, gestion: v.gestion || 0, fin: B.jour(v.signe?.fin) || bout })),
      partage(cles) { const k = cles.join(); if (!memoire.has(k)) memoire.set(k, cles.length ? partage(M, x, gardes.filter(v => cles.includes(v.cle))).par : {}); return memoire.get(k); },
    } };
  }

  /* Des chiffres inventés : une centrale de 1 MWc et douze voisins. */
  const exemple = neuve => ({ neuve: !!neuve, support: 0, kw: 1000, kwh_an: 1.1e6, debut: "2027-01", age: neuve ? 0 : 6, recente: !!neuve, vente: neuve ? null : 88, fin: neuve ? "2047-01-01" : "2040-12-31", garde: false, complement: !!neuve, frais_an: [3000, 3000, 3000], estimes: [],
    voisins: Array.from({ length: 12 }, (_, i) => ({ cle: "e" + i, nom: "Voisin " + (i + 1), accord: false, prix: 105, prix_haut: 111, paye: 124 + i * 2, accise: 0, gestion: 66, fin: `${2028 + i % 4}-12-31` })), partage: cles => Object.fromEntries(cles.map(k => [k, 50000])) });
  return { liste, tri, calculer, economies, conditions, trous, etudier, effets, hypotheses, etudierBoucle, effetsBoucle, PROPRES, dossier, exemple, support, SUPPORTS };
})(typeof module !== "undefined" ? require("./bp.js") : Bp);
if (typeof module !== "undefined") module.exports = Finance;
