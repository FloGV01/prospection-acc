/* Le partage de l'énergie, au pas de 15 minutes, dans la page. Aucun écran ici. Testé contre Python par tests/test_moteur.py.
   Une centrale : { production, kwh_an }, avec dedie_kwh si elle ne donne qu'une part à l'opération, et si sa courbe est connue { profil, soleil } (voir lieu). Un voisin : { cle, forme, kwh_an, confiance, accord }. */
const Moteur = (Cb => brut => {
  const octets = b64 => typeof Buffer !== "undefined" ? new Uint8Array(Buffer.from(b64, "base64")) : Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const entiers = b64 => { const o = octets(b64), v = new DataView(o.buffer, o.byteOffset, o.length); return Uint16Array.from({ length: o.length / 2 }, (_, i) => v.getUint16(2 * i, true)); };
  const serie = ({ max, v }) => Float64Array.from(entiers(v), x => x * max / 65535);
  /* L'arrondi en entiers décale un peu la somme : on la remet à 1 kWh par an. */
  const unite = s => { const t = s.reduce((a, x) => a + x, 0); return t ? s.map(x => x / t) : s; };

  /* L'énergie que la centrale donne à l'opération : toute sa production, ou la part dédiée. */
  const du = c => c.dedie_kwh ?? c.kwh_an;
  const idx = entiers(brut.idx), n = brut.n, memoire = new Map();
  const garde = (cle, faire) => { if (!memoire.has(cle)) memoire.set(cle, faire()); return memoire.get(cle); };
  /* Une vraie courbe de voisin, résumée par courbe.js, ou entière et déjà posée sur l'année. Rend sa clé, à donner comme « forme ». */
  function ajouter(b64) { const cle = Cb.empreinte(b64); brut.formes[cle] ??= { max: 1, v: b64 }; return cle; }
  let posees = 0;
  function poser(serie) { const cle = "s" + posees++; brut.formes[cle] = {}; memoire.set("c" + cle, unite(Float64Array.from(serie))); return cle; }

  /* La vraie courbe d'une centrale, par mois et quart d'heure (12 fois 96). L'année type garde ses nuages, chaque case prend l'énergie mesurée.
     Là où l'année type n'a presque pas de soleil, l'énergie mesurée se répartit également sur les jours du mois. */
  function profiler(p, b64) {
    const vrai = unite(serie({ max: 1, v: b64 })), rang = k => Math.floor(k / 288) * 96 + k % 96, type = new Float64Array(1152), jours = new Uint16Array(1152); let poids = 0;
    for (let t = 0; t < n; t++) { const r = rang(idx[t]); type[r] += p[t]; jours[r]++; }
    const par = vrai.map((v, r) => { poids += v * jours[r]; return v * jours[r]; }).map(v => v / poids);
    return Float64Array.from(p, (x, t) => { const r = rang(idx[t]); return type[r] > par[r] * .1 ? x * par[r] / type[r] : par[r] / jours[r]; });
  }
  const profils = new Map(), lieu = c => { if (c.profil && !profils.has(c.production)) profils.set(c.production, [c.soleil, c.profil]); return c.production; };
  /* Plusieurs producteurs dans une boucle : leur production additionnée est une production comme une autre. Seules les dernières restent
     en mémoire (une dizaine de Mo chacune) ; une ancienne se refait à la demande. */
  const reunies = new Map(), recentes = [];
  function reunir(producteurs) {
    if (producteurs.length === 1) return lieu(producteurs[0]);
    const l = producteurs.map(p => [lieu(p), du(p)]), i = "r" + l.map(([k, kwh]) => k + ":" + kwh).join("+"), j = recentes.indexOf(i); reunies.set(i, l);
    if (j >= 0) recentes.splice(j, 1); recentes.push(i);
    if (recentes.length > 4) { const x = recentes.shift(); for (const k of [...memoire.keys()]) if (k === "p" + x || k === "m" + x || k.endsWith("|" + x)) memoire.delete(k); }
    return i;
  }
  const annee = i => {
    const l = reunies.get(i); if (l) { const s = new Float64Array(n); for (const [k, kwh] of l) { const { p } = soleil(k); for (let t = 0; t < n; t++) s[t] += p[t] * kwh; } return unite(s); }
    const m = profils.get(i); return m ? unite(profiler(annee(m[0]), m[1])) : unite(serie(brut.productions[i]));
  };

  /* Hors soleil, rien ne se partage : on ne garde que les quarts d'heure produits. */
  const soleil = i => garde("p" + i, () => { const p = annee(i), quand = []; for (let t = 0; t < n; t++) if (p[t] > 0) quand.push(t); return { p, quand: Uint16Array.from(quand), utile: Float64Array.from(quand, t => p[t]) }; });
  const charge = f => garde("c" + f, () => { if (!brut.formes[f]) throw new Error("Courbe type absente : " + f); const s = serie(brut.formes[f]); return unite(Float64Array.from(idx, k => s[k])); });
  const chargeUtile = (f, i) => garde("u" + f + "|" + i, () => { const c = charge(f); return Float64Array.from(soleil(i).quand, t => c[t]); });

  /* Même courbe, même forme de partage : on regroupe avant de calculer. */
  function parForme(voisins) { const m = new Map(); for (const v of voisins) m.set(v.forme, (m.get(v.forme) || 0) + v.kwh_an); return m; }

  /* Où tombe chaque quart d'heure de soleil : 96 cases pour l'hiver, puis 96 pour l'été. hiver : les mois de la saison haute, de 1 à 12. */
  const casesDe = (i, hiver) => garde("h" + hiver.join() + "|" + i, () => Uint8Array.from(soleil(i).quand, t => (hiver.includes(Math.floor(idx[t] / 288) + 1) ? 0 : 96) + idx[t] % 96));

  /* hiver, facultatif : rend en plus « heures », ce que reçoit un voisin de chaque forme pour 1 kWh consommé par an, sur ces 192 cases. */
  function partage(centrale, voisins, hiver = null) {
    const i = lieu(centrale), { utile } = soleil(i), somme = new Float64Array(utile.length), groupes = parForme(voisins);
    for (const [f, kwh] of groupes) { const u = chargeUtile(f, i); for (let t = 0; t < somme.length; t++) somme[t] += u[t] * kwh; }
    let total = 0; const taux = new Float64Array(somme.length);
    for (let t = 0; t < somme.length; t++) if (somme[t] > 0) { const e = Math.min(utile[t] * du(centrale), somme[t]); total += e; taux[t] = e / somme[t]; }
    const part = new Map(), heures = {}, ou = hiver && casesDe(i, hiver);
    for (const f of groupes.keys()) { const u = chargeUtile(f, i), h = hiver && (heures[f] = new Float64Array(192)); let s = 0; for (let t = 0; t < taux.length; t++) { const e = u[t] * taux[t]; s += e; if (h) h[ou[t]] += e; } part.set(f, s); }
    return { ...(hiver ? { heures } : {}), total_kwh: total, autoconsommation: centrale.kwh_an ? total / centrale.kwh_an : 0, par: Object.fromEntries(voisins.map(v => [v.cle, v.kwh_an * part.get(v.forme)])) };
  }

  /* Qui a produit l'énergie partagée. À chaque quart d'heure, chaque producteur donne la même part de sa production : consommation / production
     de la boucle, au plus 1 (convention Enedis-MOP-CF_037E, version 2, annexe 7). producteurs : [{ id, production, kwh_an }]. */
  function partageBoucle(producteurs, voisins) {
    const boucle = { production: reunir(producteurs), kwh_an: producteurs.reduce((s, p) => s + p.kwh_an, 0), dedie_kwh: producteurs.reduce((s, p) => s + du(p), 0) }, tous = partage(boucle, voisins);
    const i = boucle.production, { utile, quand } = soleil(i), somme = new Float64Array(utile.length), groupes = parForme(voisins), rend = {};
    for (const [f, kwh] of groupes) { const u = chargeUtile(f, i); for (let t = 0; t < somme.length; t++) somme[t] += u[t] * kwh; }
    for (const x of producteurs) {
      const { p } = soleil(lieu(x)), taux = new Float64Array(utile.length), part = new Map(); let total = 0;
      for (let t = 0; t < taux.length; t++) if (somme[t] > 0) { const e = p[quand[t]] * du(x) * Math.min(1, somme[t] / (utile[t] * du(boucle))); total += e; taux[t] = e / somme[t]; }
      for (const f of groupes.keys()) { const u = chargeUtile(f, i); let s = 0; for (let t = 0; t < taux.length; t++) s += u[t] * taux[t]; part.set(f, s); }
      rend[x.id] = { total_kwh: total, surplus_kwh: x.kwh_an - total, par: Object.fromEntries(voisins.map(v => [v.cle, v.kwh_an * part.get(v.forme)])) };
    }
    return { ...tous, producteurs: rend };
  }

  /* Les clés envoyées d'avance à Enedis. Ce qu'un voisin ne consomme pas de sa part retourne au producteur, pas aux autres (convention
     Enedis-MOP-CF_037E, version 2, annexe 7). part(j, t, besoins) : la part de la production promise au voisin j, de 0 à 1. */
  function promettre(centrale, voisins, part) {
    const i = lieu(centrale), { utile } = soleil(i), u = voisins.map(v => chargeUtile(v.forme, i)), r = new Float64Array(voisins.length), d = new Float64Array(voisins.length);
    for (let t = 0; t < utile.length; t++) { for (let j = 0; j < d.length; j++) d[j] = u[j][t] * voisins[j].kwh_an; const k = part(t, d); for (let j = 0; j < d.length; j++) r[j] += Math.min(d[j], k[j] * utile[t] * du(centrale)); }
    return { total_kwh: r.reduce((a, x) => a + x, 0), par: Object.fromEntries(voisins.map((v, j) => [v.cle, r[j]])) };
  }
  /* La même part toute l'année. parts : { voisin: part }. */
  const fixe = (centrale, voisins, parts) => { const k = voisins.map(v => parts[v.cle] || 0); return promettre(centrale, voisins, () => k); };
  /* Une part par quart d'heure, écrite 7 jours avant : le soleil du jour est inconnu, on compte le soleil moyen du mois à cette heure.
     Les voisins sont dans l'ordre où on veut les servir. force : 1, le premier passe avant tout ; 0, prorata prévu. */
  function prevue(centrale, voisins, force = 1) {
    const i = lieu(centrale), { utile, quand } = soleil(i), rang = t => { const k = idx[quand[t]]; return Math.floor(k / 288) * 96 + k % 96; }, moyen = garde("m" + i, () => { const s = new Float64Array(1152), c = new Uint16Array(1152); for (let t = 0; t < utile.length; t++) { s[rang(t)] += utile[t]; c[rang(t)]++; } return s.map((x, r) => c[r] ? x / c[r] : 0); }), k = new Float64Array(voisins.length);
    return promettre(centrale, voisins, (t, d) => {
      const p = moyen[rang(t)] * du(centrale), besoin = d.reduce((a, x) => a + x, 0); let reste = p, promis = 0; if (!besoin) return k.fill(0);
      for (let j = 0; j < k.length; j++) { const avant = Math.min(d[j], reste); reste -= avant; k[j] = (force * avant + (1 - force) * d[j] * Math.min(1, p / besoin)) / p; promis += k[j]; }
      /* Plus de soleil que de besoins prévus : la part libre est promise aussi, pour les jours moins beaux. */
      for (let j = 0; j < k.length; j++) k[j] += Math.max(0, 1 - promis) * d[j] / besoin;
      return k;
    });
  }

  /* L'énergie donnée à ce voisin seul, par mois et quart d'heure du jour : 12 fois 96 cases. */
  function quand(centrale, voisin) {
    const { quand: Q, utile } = soleil(lieu(centrale)), u = chargeUtile(voisin.forme, centrale.production), cases = new Float64Array(1152);
    for (let t = 0; t < Q.length; t++) { const k = idx[Q[t]]; cases[Math.floor(k / 288) * 96 + k % 96] += Math.min(utile[t] * du(centrale), u[t] * voisin.kwh_an); }
    return cases;
  }

  /* Mois par mois : ce que ce voisin consomme, et sa part du solaire quand tous partagent. */
  function mois(centrale, voisins, voisin) {
    const { quand: Q, utile } = soleil(lieu(centrale)), i = lieu(centrale), somme = new Float64Array(utile.length), u = chargeUtile(voisin.forme, i), entier = charge(voisin.forme), besoin = Array(12).fill(0), solaire = Array(12).fill(0);
    for (const [f, kwh] of parForme(voisins)) { const x = chargeUtile(f, i); for (let t = 0; t < somme.length; t++) somme[t] += x[t] * kwh; }
    for (let t = 0; t < n; t++) besoin[Math.floor(idx[t] / 288)] += entier[t] * voisin.kwh_an;
    for (let t = 0; t < Q.length; t++) if (somme[t] > 0) solaire[Math.floor(idx[Q[t]] / 288)] += u[t] * voisin.kwh_an * Math.min(1, utile[t] * du(centrale) / somme[t]);
    return { besoin, solaire };
  }

  /* Un jour de semaine moyen sur l'année, le plus haut quart d'heure à 1. */
  const jourType = f => garde("j" + f, () => { const u = charge(f), s = Array(96).fill(0); for (let t = 0; t < n; t++) if (idx[t] % 288 < 96) s[idx[t] % 96] += u[t]; const m = Math.max(...s) || 1; return s.map(v => v / m); });

  /* Qui recruter : à chaque rang, celui qui ajoute le plus à ceux d'avant. Les accords déjà obtenus passent en tête.
     L'ajout d'un voisin ne fait que baisser quand la liste grandit : sa dernière valeur connue est un plafond, et on ne
     recalcule que le premier de la file. */
  function ordre(centrale, voisins) {
    const i = lieu(centrale), { utile } = soleil(i), p = utile.map(x => x * du(centrale)), somme = new Float64Array(p.length), rangs = [];
    let cumul = 0;
    const ajout = v => { const u = chargeUtile(v.forme, i), k = v.kwh_an; let s = 0; for (let t = 0; t < p.length; t++) s += Math.min(p[t], somme[t] + u[t] * k); return Math.max(0, s - cumul); };
    /* À moins d'un kWh d'écart, c'est une égalité : la meilleure note, puis la clé. */
    const devant = (a, b) => Math.abs(b.gain - a.gain) > 1 ? b.gain - a.gain : (a.v.confiance < b.v.confiance ? -1 : a.v.confiance > b.v.confiance ? 1 : a.v.cle < b.v.cle ? -1 : 1);
    for (const accord of [true, false]) {
      let file = voisins.filter(v => !!v.accord === accord).map(v => ({ v, gain: ajout(v), tour: rangs.length }));
      while (file.length) {
        let m = 0; for (let j = 1; j < file.length; j++) if (devant(file[j], file[m]) < 0) m = j;
        const tete = file[m];
        if (tete.tour !== rangs.length) { tete.gain = ajout(tete.v); tete.tour = rangs.length; continue; }
        file[m] = file[file.length - 1]; file.pop();
        const u = chargeUtile(tete.v.forme, i); for (let t = 0; t < p.length; t++) somme[t] += u[t] * tete.v.kwh_an;
        cumul += tete.gain; rangs.push({ cle: tete.v.cle, ajout_kwh: tete.gain, cumul_kwh: cumul });
      }
    }
    return rangs;
  }

  /* Toute la zone, chaque voisin compté une seule fois : un site ne peut être que dans une opération.
     D'abord les accords obtenus, puis les centrales au meilleur verdict ; à verdict égal, le couple qui ajoute le plus.
     Rend la main régulièrement (yield) pour ne pas figer la page.
     parCentrale : { id: [voisins gardés] } ; verdicts : { id: "interessant" | "creuser" | "non" }. */
  const RANG = { interessant: 0, creuser: 1, non: 2 };
  function* repartition(centrales, parCentrale, verdicts) {
    const S = new Map(); let n = 0;
    for (const c of centrales) { const { utile } = soleil(lieu(c)); S.set(c.id, { c, p: utile.map(x => x * du(c)), somme: new Float64Array(utile.length), cumul: 0, cles: [] }); if (++n % 10 === 0) yield n; }
    const portee = new Map(), accords = new Map(), couples = [], attribue = {};
    const ajout = (s, v) => { const u = chargeUtile(v.forme, s.c.production), k = v.kwh_an; let t = 0; for (let i = 0; i < s.p.length; i++) t += Math.min(s.p[i], s.somme[i] + u[i] * k); return Math.max(0, t - s.cumul); };
    const donner = (s, v, gain) => { const u = chargeUtile(v.forme, s.c.production); for (let i = 0; i < s.p.length; i++) s.somme[i] += u[i] * v.kwh_an; s.cumul += gain; s.cles.push(v.cle); attribue[v.cle] = s.c.id; };
    for (const c of centrales) for (const v of parCentrale[c.id] || []) {
      portee.set(v.cle, [...(portee.get(v.cle) || []), c.id]);
      if (v.accord) accords.set(v.cle, [...(accords.get(v.cle) || []), c.id]);
    }
    for (const s of S.values()) for (const v of parCentrale[s.c.id] || []) if (v.accord && !(v.cle in attribue)) donner(s, v, ajout(s, v));
    for (const s of S.values()) for (const v of parCentrale[s.c.id] || []) if (!(v.cle in attribue)) {
      couples.push({ s, v, r: RANG[verdicts[s.c.id]] ?? 2, gain: ajout(s, v), tour: s.cles.length }); if (++n % 25 === 0) yield n;
    }
    yield n;
    /* Un tas : le meilleur couple en tête. L'ajout ne fait que baisser, la valeur connue est donc un plafond. */
    const devant = (a, b) => a.r - b.r || (Math.abs(b.gain - a.gain) > 1 ? b.gain - a.gain : a.v.cle < b.v.cle ? -1 : a.v.cle > b.v.cle ? 1 : a.s.c.id < b.s.c.id ? -1 : 1);
    const descendre = i => { for (;;) { let m = i; for (const j of [2 * i + 1, 2 * i + 2]) if (j < couples.length && devant(couples[j], couples[m]) < 0) m = j; if (m === i) return; [couples[i], couples[m]] = [couples[m], couples[i]]; i = m; } };
    for (let i = couples.length >> 1; i >= 0; i--) descendre(i);
    while (couples.length) {
      const t = couples[0];
      if (!(t.v.cle in attribue) && t.tour !== t.s.cles.length) { t.gain = ajout(t.s, t.v); t.tour = t.s.cles.length; descendre(0); if (++n % 25 === 0) yield n; continue; }
      if (!(t.v.cle in attribue) && t.gain > 0) donner(t.s, t.v, t.gain);
      const dernier = couples.pop(); if (couples.length) { couples[0] = dernier; descendre(0); }
    }
    const plusieurs = m => [...m].filter(([, l]) => l.length > 1).map(([cle, l]) => ({ cle, centrales: l }));
    return { par: Object.fromEntries([...S].map(([id, s]) => [id, { total_kwh: s.cumul, voisins: s.cles }])), attribue, disputes: plusieurs(portee), doubles: plusieurs(accords) };
  }
  function repartir(...a) { const g = repartition(...a); let e; do e = g.next(); while (!e.done); return e.value; }

  /* kW moyens par quart d'heure : 4 saisons, semaine ou week-end et fériés. */
  const SAISON = [0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 0];
  function journee(centrale, voisins) {
    const vide = () => Array.from({ length: 4 }, () => [new Float64Array(96), new Float64Array(96)]), p = vide(), s = vide(), nombre = vide();
    const { p: soleilAn } = soleil(lieu(centrale)), groupes = [...parForme(voisins)].map(([f, kwh]) => [charge(f), kwh]);
    for (let t = 0; t < n; t++) {
      const k = idx[t], a = SAISON[Math.floor(k / 288)], w = Math.floor(k % 288 / 96) ? 1 : 0, q = k % 96;
      nombre[a][w][q]++; p[a][w][q] += soleilAn[t] * du(centrale); for (const [u, kwh] of groupes) s[a][w][q] += u[t] * kwh;
    }
    const moyenne = x => x.map((jours, a) => jours.map((j, w) => Array.from(j, (v, q) => v / (nombre[a][w][q] || 1) * 4)));
    return { p: moyenne(p), s: moyenne(s) };
  }

  /* Courbe type d'une activité, comme courbes.cle en Python pour un seul site. plus36 : on sait qu'il dépasse 36 kVA. */
  function forme(naf2, secteur, kwh, plus36 = false) {
    if (!plus36 && brut.petits[naf2] && kwh / 1000 < brut.petit_max_mwh) return brut.petits[naf2];
    if (brut.activites[naf2]) return brut.activites[naf2];
    const kva = kwh / 8760 / brut.facteur_charge;
    return ({ INDUSTRIE: "I", AGRICULTURE: "G" }[secteur] || "T") + ":" + brut.plages[brut.bornes_kva.filter(b => kva > b).length];
  }

  /* La puissance qu'un voisin consomme au moins 90 % du temps, en kW. */
  const talon = (v, centile = 10) => garde("t" + centile + "|" + v.forme, () => charge(v.forme).slice().sort()[Math.floor(n * centile / 100)]) * 4 * v.kwh_an;

  /* Des batteries qui gardent le solaire en trop pour le rendre ensuite, sur toute l'année, nuits comprises. Elles se chargent au prorata de leur
     puissance et rendent dans l'ordre reçu ; chez un voisin, jamais plus qu'il ne consomme au même moment.
     batteries : [{ kw, kwh, voisin }], voisin absent à la centrale. rendement : aller et retour, en %. charge et rendu suivent l'ordre des batteries. */
  function stocker(centrale, voisins, batteries, rendement = 85) {
    const { p } = soleil(lieu(centrale)), groupes = [...parForme(voisins)].map(([f, kwh]) => [charge(f), kwh]), E = Math.sqrt(rendement / 100);
    const hotes = batteries.map(b => { if (!b.voisin) return null; const v = voisins.find(v => v.cle === b.voisin); return [charge(v.forme), v.kwh_an]; });
    const q = batteries.map(b => b.kw / 4), Q = q.reduce((a, x) => a + x, 0), reserve = q.map(() => 0), pris = q.map(() => 0), rendu = q.map(() => 0); let surplus = 0;
    for (let t = 0; t < n; t++) {
      let d = p[t] * du(centrale); for (const [u, kwh] of groupes) d -= u[t] * kwh;
      if (d > 0) {
        surplus += d; const part = Math.min(1, d / Q);
        for (let j = 0; j < q.length; j++) { const x = Math.min(q[j] * part, (batteries[j].kwh - reserve[j]) / E); reserve[j] += x * E; pris[j] += x; }
      } else {
        let manque = -d;
        for (let j = 0; j < q.length; j++) { const h = hotes[j], x = Math.min(q[j], reserve[j] * E, manque, h ? h[0][t] * h[1] : Infinity); reserve[j] -= x / E; rendu[j] += x; manque -= x; }
      }
    }
    return { surplus_kwh: surplus, charge: pris, rendu };
  }

  return { partage, partageBoucle, reunir, fixe, prevue, quand, mois, jourType, ordre, repartition, repartir, journee, talon, stocker, forme, ajouter, poser, annee: brut.annee };
})(typeof module !== "undefined" ? require("./courbe.js") : Courbe);
if (typeof module !== "undefined") module.exports = Moteur;
