/* Le business plan d'une opération : le monde avec elle, moins le monde sans elle. Aucun écran ici. Méthode dans docs/bp-2026-12.md. Testé par tests/test_bp.py.
   dossier : { debut (« 2027-07 », ou une année), vente, fin, garde, frais_an, voisins: [{ cle, nom, prix, paye, accise, gestion, fin }], partage(cles) -> { cle: kWh la première année } }.
   Une boucle a en plus producteurs : [{ id, nom, vente, fin, garde }] et fractions(cles) -> { producteur: { voisin: sa part de l'énergie reçue } }.
   Prix en €/MWh hors TVA. garde : le complément de rémunération est gardé, le producteur ne renonce qu'au prix de marché du solaire. */
const Bp = (() => {
  const DUREE = 10, hausse = (pct, t) => (1 + pct / 100) ** t, somme = (l, f) => l.reduce((s, x) => s + f(x), 0);
  /* Chaque année du plan commence au mois du démarrage. m : ce mois, de 0 à 11. */
  const depart = d => typeof d === "number" ? [d, 0] : [+d.slice(0, 4), +d.slice(5, 7) - 1];
  /* La part de cette année du plan qui précède la date. */
  const avant = (date, a, m) => { if (!date) return 1; const d = Date.UTC(a, m), f = Date.UTC(a + 1, m); return Math.max(0, Math.min(1, (Date.parse(date) - d) / (f - d))); };
  const civil = (h, a) => h["marche_" + Math.min(2030, Math.max(2027, a))] * hausse(h.marche_pct || 0, Math.max(0, a - 2030)), marche = (h, a, m) => (civil(h, a) * (12 - m) + civil(h, a + 1) * m) / 12;
  /* Ce que le solaire touche au marché : il produit quand tous les panneaux produisent, donc quand les prix sont bas. */
  const capte = (h, a, m) => { const x = n => civil(h, n) * h[n < 2030 ? "capture_2027" : "capture_2030"] / 100; return (x(a) * (12 - m) + x(a + 1) * m) / 12; };

  /* Dans une boucle, ce que chaque producteur donne : à chaque voisin, et en tout. */
  function partager(d, cles, kwh) {
    const f = d.fractions(cles), total = somme(cles, k => kwh[k]); return Object.fromEntries(d.producteurs.map(p => [p.id, { voisins: f[p.id], part: total ? somme(cles, k => kwh[k] * f[p.id][k]) / total : 1 / d.producteurs.length }]));
  }

  /* h : une valeur par réglage. choix : { part: cle du voisin qui s'en va l'année 2, taxe: false si elle devient due, revoir: baisser le prix d'un voisin plutôt que le perdre, duree: 10 ans sinon, revenir: un voisin parti revient dès que tous deux y regagnent }. */
  function simuler(d, h, choix = {}) {
    const annees = [], partis = [], [an0, m] = depart(d.debut); let la = d.voisins, cumul = -h.montage, ferme = cumul, dix = cumul, retour_ans = cumul >= 0 ? 0 : null;
    for (let t = 0; t < (choix.duree || DUREE); t++) {
      const a = an0 + t; if (choix.revenir) la = d.voisins; if (t === 1 && choix.part) la = la.filter(v => v.cle !== choix.part);
      const reseau = hausse(h.turpe_pct, t) * (a >= 2029 ? 1 + h.turpe_marche / 100 : 1), du = v => v.gestion * reseau + (v.cotisation || 0) * hausse(h.frais_pct, t), usure = hausse(-h.departs, t) * hausse(-h.degradation, t), base = marche(h, a, m), renoncer = p => { const garanti = p.garde ? 0 : avant(p.fin, a, m); return garanti * p.vente * hausse(h.vente_pct, t) + (1 - garanti) * capte(h, a, m); };
      let par, renonce, parts;
      /* Un voisin que l'opération ferait perdre s'en va, et l'énergie est partagée à nouveau entre ceux qui restent. Prudent : son prix pourrait être revu. */
      for (;;) {
        const cles = la.map(v => v.cle), kwh = d.partage(cles); par = {}; parts = d.producteurs ? partager(d, cles, kwh) : null; renonce = parts ? somme(d.producteurs, p => parts[p.id].part * renoncer(p)) : renoncer(d);
        for (const v of la) {
          const k = kwh[v.cle] * usure, reste = avant(v.fin, a, m), paye = reste * v.paye + (1 - reste) * (base * h.soleil / 100 + h.marge) + (choix.taxe === false ? 0 : v.accise * hausse(h.accise_pct, t)) + h.turpe_poste; let prix = v.prix * hausse(h.acc_pct, t);
          /* Le voisin garde ses 10 %, gestion payée. Le producteur accepte tant qu'il touche plus qu'avec son contrat. */
          if (choix.revoir && k && k / 1000 * (paye - prix) < du(v)) { const revu = paye * .9 - du(v) / (k / 1000); if (revu > renonce) prix = revu; }
          par[v.cle] = { kwh: k, prix, paye, verse: k / 1000 * prix, economie: k / 1000 * (paye - prix) - du(v) };
        }
        const perdants = la.filter(v => par[v.cle].economie < 0); if (!perdants.length) break;
        partis.push(...perdants.map(v => ({ cle: v.cle, annee: a }))); la = la.filter(v => !perdants.includes(v));
      }
      const l = Object.values(par), partage_kwh = somme(l, x => x.kwh), ventes = somme(l, x => x.verse);
      const perdu = partage_kwh / 1000 * renonce, impayes = ventes * h.impayes / 100, frais = l.length ? d.frais_an * hausse(h.frais_pct, t) + h.gestion_centrale * reseau * (d.producteurs?.length || 1) : 0, net = brut => brut > 0 ? brut * (1 - h.impot / 100) : brut;
      /* Chaque producteur : ses ventes, ce à quoi il renonce, sa part des frais et sa propre gestion réseau. */
      const bruts = parts && Object.fromEntries(d.producteurs.map(p => { const x = parts[p.id], vendu = somme(Object.entries(par), ([k, v]) => v.verse * x.voisins[k]), kwh = somme(Object.entries(par), ([k, v]) => v.kwh * x.voisins[k]); return [p.id, vendu * (1 - h.impayes / 100) - kwh / 1000 * renoncer(p) - (l.length ? d.frais_an * hausse(h.frais_pct, t) * x.part + h.gestion_centrale * reseau : 0)]; }));
      /* L'impôt porte sur le gain du propriétaire : la perte d'une de ses centrales compense l'autre. */
      const sien = p => p.proprietaire || p.id, taxable = p => somme(d.producteurs.filter(q => sien(q) === sien(p)), q => bruts[q.id]) > 0, producteurs = parts && Object.fromEntries(d.producteurs.map(p => [p.id, taxable(p) ? bruts[p.id] * (1 - h.impot / 100) : bruts[p.id]]));
      const gain = producteurs ? somme(Object.values(producteurs), x => x) : net(ventes - perdu - impayes - frais);
      if (retour_ans === null && cumul + gain >= 0) retour_ans = t - cumul / gain;
      cumul += gain; const valeur = gain / hausse(h.actualisation, t + 1); dix += valeur; if (t < h.duree_ferme) ferme += valeur;
      annees.push({ annee: a, partage_kwh, ventes, perdu, impayes, frais, gain, cumul, voisins: par, ...(producteurs ? { producteurs } : {}) });
    }
    if (cumul < 0) retour_ans = null;
    return { annees, cumul, van: { ferme, dix }, retour_ans, partis };
  }

  /* Les trois valeurs d'un réglage. Celle de Florent les remplace toutes : pour cette centrale d'abord, sinon pour toutes. */
  const valable = (v, r) => typeof v === "number" && Number.isFinite(v) && v >= (r.min ?? 0) && (!r.entier || Number.isInteger(v)) && v <= (r.max ?? (r.unite.startsWith("%") ? 100 : 1e6));
  const lire = (liste, corrections, id) => Object.fromEntries(liste.map(r => { const v = [corrections[id]?.[r.cle], corrections.tous?.[r.cle]].find(x => valable(x, r)); return [r.cle, v === undefined ? [r.bas, r.central, r.haut] : [v, v, v]]; }));

  /* Une valeur par réglage : q = 0 le mauvais côté de chacun, 1 le milieu, 2 le bon côté. */
  const cote = (hyp, liste, q) => Object.fromEntries(liste.map(r => [r.cle, hyp[r.cle][!r.mauvais || q === 1 ? 1 : (r.mauvais === "bas") === (q === 0) ? 0 : 2]]));

  /* Tout ce que montre l'écran. hyp : rendu de lire(). */
  function etudier(d, hyp, liste) {
    const centre = cote(hyp, liste, 1), c = simuler(d, centre), pire = simuler(d, cote(hyp, liste, 0)), mieux = simuler(d, cote(hyp, liste, 2));
    /* Quand chaque kWh partagé fait perdre, en perdre moins devient le bon côté : les bornes se rangent d'elles-mêmes. */
    const trois = f => { const l = [f(pire), f(c), f(mieux)]; return [Math.min(...l), l[1], Math.max(...l)]; }, essai = (h, choix) => simuler(d, { ...centre, ...h }, choix).cumul, u = c.annees[0], l = Object.entries(u.voisins), mwh = u.partage_kwh / 1000, moyen = f => mwh ? somme(l, ([k, x]) => x.kwh / 1000 * f(x, d.voisins.find(v => v.cle === k))) / mwh : null;
    const bascules = liste.filter(r => r.mauvais && r.cle !== "actualisation" && hyp[r.cle][0] !== hyp[r.cle][2]).map(r => { const [b, , f] = hyp[r.cle], x = essai({ [r.cle]: b }) - c.cumul, y = essai({ [r.cle]: f }) - c.cumul; return { cle: r.cle, nom: r.nom, bas: Math.min(x, y), haut: Math.max(x, y) }; })
      .filter(b => Math.max(-b.bas, b.haut) >= 50)      // moins de 50 € en dix ans s'afficherait 0 €
     .sort((a, b) => (b.haut - b.bas) - (a.haut - a.bas));
    /* La taxe ne change rien pour la centrale, sauf si un voisin s'en va : on dit aussi ce que perd un voisin. */
    const sansAvantage = () => { const s = simuler(d, centre, { taxe: false }), v = s.annees[0].voisins, touches = l.filter(([k]) => d.voisins.find(x => x.cle === k).accise > 0); return { cumul: s.cumul, voisin: touches.length ? somme(touches, ([k, x]) => (v[k]?.economie ?? 0) - x.economie) / l.length : 0 }; };
    const poids = ([k]) => u.voisins[k].kwh, gros = [...l].sort((a, b) => poids(b) - poids(a))[0]?.[0], bas = Object.fromEntries(liste.filter(r => r.cle.startsWith("marche_")).map(r => [r.cle, hyp[r.cle][0]]));
    const scenarios = [l.length > 1 && { cle: "plus_gros", nom: `${d.voisins.find(v => v.cle === gros).nom} part l'année 2`, cumul: essai({}, { part: gros }) }, c.partis.length && { cle: "revoir", nom: "Prix revu à la baisse au lieu de perdre un voisin", cumul: essai({}, { revoir: true }) }, { cle: "marche_bas", nom: "Le marché reste bas", cumul: essai(bas) }, d.voisins.some(v => v.accise > 0) && { cle: "taxe", nom: "La taxe devient due", ...sansAvantage() }].filter(Boolean).map(s => ({ ...s, base: c.cumul }));
    /* Le montage se partage comme l'énergie de la première année. */
    const montant = (s, p) => { const x = partager(d, d.voisins.map(v => v.cle), d.partage(d.voisins.map(v => v.cle)))[p.id].part; return somme(s.annees, a => a.producteurs[p.id]) + (s.annees[0].cumul - s.annees[0].gain) * x; };
    return {
      ...(d.producteurs ? { producteurs: d.producteurs.map(p => ({ id: p.id, nom: p.nom, cumul: trois(s => montant(s, p)) })) } : {}),
      annees: c.annees.map((a, i) => ({ ...a, cumul: trois(x => x.annees[i].cumul) })), montage: trois(x => x.annees[0].cumul - x.annees[0].gain), gain_an: trois(x => x.cumul / DUREE), cumul: trois(x => x.cumul), van: { ferme: trois(x => x.van.ferme), dix: trois(x => x.van.dix) }, retour_ans: c.retour_ans, partis: c.partis, duree_ferme: centre.duree_ferme,
      economie_an: l.length ? somme(l, ([, x]) => x.economie) / l.length : null, voisins: d.voisins.map(v => ({ cle: v.cle, nom: v.nom, recu_kwh: u.voisins[v.cle]?.kwh ?? 0, prix: v.prix, paye: v.paye + v.accise, gestion: v.gestion, fin: v.fin, economie: u.voisins[v.cle]?.economie ?? null, dix: somme(c.annees, a => a.voisins[v.cle]?.economie || 0), part: c.partis.find(p => p.cle === v.cle)?.annee ?? null })),
      plancher: mwh && centre.impayes < 100 ? (u.perdu + u.frais + centre.montage / Math.max(1, centre.duree_ferme)) / mwh / (1 - centre.impayes / 100) : null, prix: moyen(x => x.prix), plafond: moyen((x, v) => x.paye - (x.kwh ? v.gestion / (x.kwh / 1000) : 0)), minimum: minimum(d, centre), bascules, scenarios,
    };
  }

  /* « Et si » : le même calcul, avec les valeurs du milieu, un prix vendu décalé de `prix` €/MWh et un marché décalé de `marche` %. Rien n'est gardé, le dossier n'est pas touché. */
  function essayer(d, hyp, { prix = 0, marche = 0 }) {
    const h = Object.fromEntries(Object.entries(hyp).map(([k, v]) => [k, k.startsWith("marche_") ? v[1] * (1 + marche / 100) : v[1]])), r = simuler({ ...d, voisins: d.voisins.map(v => ({ ...v, prix: Math.max(0, v.prix + prix) })) }, h), l = Object.values(r.annees[0].voisins);
    return { ...r, gain_an: r.cumul / DUREE, economie_an: l.length ? somme(l, x => x.economie) / l.length : null, restent: d.voisins.length - r.partis.length };
  }

  /* Démarrage supposé : dans six mois, le temps des accords écrits et de la convention avec Enedis. */
  const demarrage = aujourdhui => { const [a, m] = depart(aujourdhui); return new Date(Date.UTC(a, m + 6)).toISOString().slice(0, 7); };

  /* Les valeurs possibles mais étonnantes : elles ne bloquent rien, elles se relisent. */
  function verifier(d, aujourdhui) {
    const l = [], dit = (texte, v) => l.push({ texte, ...(v ? { voisin: v.cle } : {}) }), debut = typeof d.debut === "number" ? d.debut + "-01" : d.debut, jma = x => x.split("-").reverse().join("/"), mois = x => { if (!x) return null; const [a, m] = depart(x), [b, n] = depart(aujourdhui); return (b - a) * 12 + n - m; };
    if (debut < aujourdhui.slice(0, 7)) dit("La date de démarrage est passée");
    for (const p of d.producteurs || [{ ...d, nom: "" }]) {
      if (!p.garde && (p.vente < 30 || p.vente > 650)) dit(`${p.nom || "Le producteur"} vend à ${p.vente} €/MWh : c'est rare, vérifie l'unité`);
      if (p.fin && p.fin.slice(0, 7) < debut) dit(p.nom ? `${p.nom} : son contrat finit avant le démarrage, il est compté au prix du marché` : "Le contrat du producteur finit avant le démarrage : il est compté au prix du marché");
    }
    if (d.frais_an < 300) dit(`Frais de gestion de ${d.frais_an} € par an : vérifie que le devis couvre toute l'année`);
    for (const v of d.voisins) {
      const n = v.nom;
      if (v.paye < 40 || v.paye > 250) dit(`${n} paie ${Math.round(v.paye)} €/MWh aux heures de soleil : c'est rare, vérifie que c'est la fourniture seule`, v); else if (v.prix > v.paye + v.accise) dit(`${n} : prix vendu plus cher que ce qu'il paie`, v);
      if (v.fin.slice(0, 7) < debut) dit(`${n} : son contrat finit avant le démarrage, l'app prend le prix du marché`, v);
      if (v.minimum) dit(`${n} : son contrat impose un volume minimum, la pénalité n'est pas comptée`, v);
      if (!v.facture_le) dit(`${n} : facture sans date`, v); else if (mois(v.facture_le) > 12) dit(`${n} : facture du ${jma(v.facture_le)}, plus d'un an`, v);
      if (v.courbe_fin && mois(v.courbe_fin) > 18) dit(`${n} : courbe arrêtée au ${jma(v.courbe_fin)}, demande une année plus récente`, v);
    }
    const flous = d.voisins.filter(v => !v.raccord);
    if (flous.length === 1) dit(`${flous[0].nom} : puissance souscrite inconnue, sa gestion est supposée à ${flous[0].gestion} € par an`, flous[0]); else if (flous.length) dit(`Puissance souscrite inconnue pour ${flous.length} voisins : leurs frais de gestion sont supposés`);
    return l;
  }

  /* Combien de voisins il faut pour gagner sur dix ans, montage compris : ceux qui rapportent le plus d'abord. */
  function minimum(d, h) {
    const kwh = d.partage(d.voisins.map(v => v.cle)), l = [...d.voisins].sort((a, b) => kwh[b.cle] * (b.prix - d.vente) - kwh[a.cle] * (a.prix - d.vente));
    for (let n = 1; n <= l.length; n++) if (simuler({ ...d, voisins: l.slice(0, n) }, h).cumul > 0) return n;
    return null;
  }

  /* Ce qu'il faut encore demander. Un business plan n'est fait qu'avec de vraies valeurs. c et l : ce qu'on sait déjà. Dans une boucle, c est la liste des producteurs. */
  function manque(c, l) {
    const boucle = Array.isArray(c), lui = c => ({ courbe: "Sa courbe de production, 12 mois", ...(c.complement && c.dit === 1 ? {} : { vente: "Son prix de vente actuel" }), ...(c.libre ? {} : { fin: "La fin de son contrat" }), ecrit: "L'accord écrit de son acheteur d'électricité", ...(c.complement ? { dit: "Complément de rémunération, gardé ou perdu" } : {}) });
    const VOISIN = { facture: "Sa facture", courbe: "Sa courbe de consommation, 12 mois", fin: "La fin de son contrat", minimum: "Volume minimum à acheter, oui ou non" }, vide = v => v === undefined || v === null || v === "";
    const lister = (qui, o, quoi, plus = {}) => Object.entries(quoi).filter(([k]) => vide(o[k])).map(([cle, texte]) => ({ qui, cle, texte, ...plus }));
    return [...(boucle ? c.flatMap(x => lister(x.qui, x, lui(x), x.id ? { centrale: x.id } : {})) : lister("Le producteur", c, lui(c))), ...lister("L'opération", boucle ? c[0] : c, { frais_an: "Le devis des frais de gestion, par an" }), ...(l.length ? l.flatMap(v => lister(v.nom, v, VOISIN, v.cle ? { voisin: v.cle } : {})) : [{ qui: "Les voisins", cle: "accord", texte: "Au moins un voisin d'accord" }])];
  }

  /* Le dossier d'une centrale, tel que la fiche le calcule. e : rendu d'Affinage.calculer. su : les lignes du business plan, par centrale. repartage : Affinage.partager. repartir : Affinage.repartir, pour une boucle.
     manque n'est pas vide : pas de dossier, donc pas de business plan. */
  const jour = v => typeof v === "string" && /^20\d\d-\d\d-\d\d$/.test(v) && !Number.isNaN(Date.parse(v)) ? v : null;
  /* La part de chaque producteur dans ce que reçoit chaque voisin : { producteur: { voisin: 0 à 1 } }. */
  function fractionner(voisins, repartir) {
    const memoire = new Map();
    return cles => { const k = cles.join(); if (!memoire.has(k)) { const r = repartir(voisins.filter(v => cles.includes(v.cle))), l = Object.entries(r.producteurs); memoire.set(k, Object.fromEntries(l.map(([id, x]) => [id, Object.fromEntries(cles.map(c => [c, r.par[c] ? x.par[c] / r.par[c] : 1 / l.length]))]))); } return memoire.get(k); };
  }
  function dossier(M, c, e, su, debut, repartage, repartir) {
    const ps = e.centrale?.producteurs, x = e.centrale || c, oui = e.rangs.filter(v => v.etat === "accord"), { frais_an } = e.prix_donnes;
    const lire = (c, { vente, complement }) => { const fin = jour(su[c.id]?.fin), libre = /^vente libre/i.test(c.contrat || ""); return { courbe: c.courbe, vente, fin, ecrit: jour(su[c.id]?.ecrit), libre, complement: !!c.plancher.complement, dit: complement, frais_an, garde: !!c.plancher.complement && complement === 1 }; };
    const sait = ps ? ps.map((p, i) => ({ ...lire(p, p.reglages), qui: p.titre, ...(i ? { id: p.id } : {}) })) : lire(c, e.prix_donnes), un = ps ? sait[0] : sait, producteurs = ps?.map((p, i) => ({ id: p.id, nom: p.titre, proprietaire: p.proprietaire_id, kwh_an: p.kwh_an, vente: sait[i].vente ?? 0, fin: sait[i].libre ? null : sait[i].fin, garde: sait[i].garde })), nom = v => v.mention_nom === "inconnue" ? v.adresse || "Voisin sans nom" : v.nom;
    const trous = manque(sait, oui.map(v => ({ cle: v.cle, nom: nom(v), facture: v.facture, courbe: v.courbe, fin: v.signe?.fin, minimum: v.signe?.minimum }))); if (trous.length) return { manque: trous, dossier: null };
    const memoire = new Map(), voulu = jour(su[c.id]?.debut);
    return { manque: [], dossier: {
      debut: voulu ? voulu.slice(0, 7) : debut, vente: ps ? somme(ps, (p, i) => producteurs[ps.indexOf(p)].vente * p.poids) / somme(ps, p => p.poids) : un.vente ?? 0, fin: un.libre ? null : un.fin, garde: un.garde, frais_an, ...(ps ? { producteurs, fractions: fractionner(oui, l => repartir(M, x, l)) } : {}), voisins: oui.map(v => ({ cle: v.cle, nom: nom(v), prix: v.prix, paye: v.haut[1] - (v.accise || 0), accise: v.accise || 0, gestion: v.gestion || 0, fin: v.signe.fin, minimum: v.signe.minimum, raccord: v.signe.raccord || null, facture_le: v.facture.date || null, courbe_fin: v.courbe.fin || null })),
      partage(cles) { const k = cles.join(); if (!memoire.has(k)) memoire.set(k, cles.length ? repartage(M, x, oui.filter(v => cles.includes(v.cle))).par : {}); return memoire.get(k); },
    } };
  }

  /* Des chiffres inventés, pour montrer l'écran avant d'avoir un vrai dossier. */
  const exemple = () => { const voisins = Array.from({ length: 12 }, (_, i) => ({ cle: "e" + i, nom: "Voisin " + (i + 1), prix: 85, paye: 118 + i * 2, accise: 0, gestion: 66, fin: `${2028 + i % 4}-12-31` })); return { debut: 2027, vente: 55, fin: "2034-06-30", garde: false, frais_an: 2220, voisins, partage: cles => Object.fromEntries(cles.map(k => [k, 50000])) }; };
  return { depart, avant, marche, capte, hausse, cote, simuler, essayer, lire, valable, etudier, verifier, demarrage, manque, dossier, fractionner, partager, jour, exemple, DUREE };
})();
if (typeof module !== "undefined") module.exports = Bp;
