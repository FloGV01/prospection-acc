/* Le fichier de courbe d'Enedis : le lire, le contrôler, le résumer. Aucun écran ici, rien n'est enregistré. Testé par tests/test_courbe.py.
   Le numéro de compteur ne sort jamais en entier : quatre chiffres, pour choisir.
   Format R63 : guide des flux R6X. L'horodate est la fin du pas sous 36 kVA (C5, P4), son début au-dessus (C1 à C4, P1 à P3) : voir caler. */
const Courbe = (() => {
  const JOUR = 86400000, QUART = 900000, CINQ = 300000, TROUS = .05, ERREURS = .01, UNITES = ["kW", "W", "kWh", "Wh"];
  const NOM = { CONS: "consommation", PROD: "production" };

  /* ---------- L'heure de Paris, comme calendrier.py ---------- */
  const annees = new Map();
  const bascules = y => { if (!annees.has(y)) annees.set(y, [2, 9].map(m => { const d = new Date(Date.UTC(y, m + 1, 0, 1)); return d.getTime() - d.getUTCDay() * JOUR; })); return annees.get(y); };
  const decalage = ms => { const [a, b] = bascules(new Date(ms).getUTCFullYear()); return ms >= a && ms < b ? 7200000 : 3600000; };
  /* Une heure locale vers l'instant. L'heure doublée d'octobre : la première fois l'été, la seconde l'hiver, d'après l'ordre du fichier. */
  function instant(local, precedent) { const ete = local - 7200000, [a, b] = bascules(new Date(local).getUTCFullYear()); return ete >= a && ete < b && !(ete >= b - 3600000 && ete <= precedent) ? ete : local - 3600000; }

  const feries = new Map();
  function ferie(y, m, d) {
    if (!feries.has(y)) {
      const a = y % 19, b = Math.floor(y / 100), c = y % 100, h = (19 * a + b - (b >> 2) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30, l = (32 + 2 * (b % 4) + 2 * (c >> 2) - h - c % 4) % 7, k = h + l - 7 * Math.floor((a + 11 * h + 22 * l) / 451) + 114;
      const paques = Date.UTC(y, Math.floor(k / 31) - 1, k % 31 + 1);
      feries.set(y, new Set([[0, 1], [4, 1], [4, 8], [6, 14], [7, 15], [10, 1], [10, 11], [11, 25]].map(([m, d]) => Date.UTC(y, m, d)).concat([1, 39, 50].map(j => paques + j * JOUR))));
    }
    return feries.get(y).has(Date.UTC(y, m, d));
  }
  /* Les jours de Paris d'une date à une autre, exclue. Dates en minuit UTC. quarts : la place locale de chaque quart d'heure, 92, 96 ou 100. */
  const PLEIN = Array.from({ length: 96 }, (_, q) => q), minuit = date => date - decalage(date - 3600000);
  function jours(de, a) {
    const l = [];
    for (let date = de; date < a; date += JOUR) {
      const d = new Date(date), m = d.getUTCMonth(), s = d.getUTCDay(), debut = minuit(date), n = (minuit(date + JOUR) - debut) / QUART;
      const type = s === 0 || ferie(d.getUTCFullYear(), m, d.getUTCDate()) ? 2 : s === 6 ? 1 : 0;
      l.push({ date, debut, base: m * 288 + type * 96, quarts: n === 96 ? PLEIN : Array.from({ length: n }, (_, i) => (debut + i * QUART + decalage(debut + i * QUART)) % JOUR / QUART) });
    }
    return l;
  }
  const places = l => Uint16Array.from(l.flatMap(j => j.quarts.map(q => j.base + q)));
  const calendrier = annee => ({ idx: places(jours(Date.UTC(annee, 0, 1), Date.UTC(annee + 1, 0, 1))) });

  /* ---------- Lire ---------- */
  const ISO = /^(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d)(?::\d\d(?:\.\d+)?)?\s*(Z|[+-]\d\d:?\d\d)?$/, FR = /^(\d\d)\/(\d\d)\/(\d{4})[T ](\d\d):(\d\d)(?::\d\d)?$/;
  function date(t, precedent) {
    let m = ISO.exec(t); if (m) {
      const u = Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5]); if (!m[6]) return instant(u, precedent); if (m[6] === "Z") return u;
      return u - (m[6][0] === "-" ? -1 : 1) * (+m[6].slice(1, 3) * 60 + +m[6].slice(-2)) * 60000;
    }
    return (m = FR.exec(t)) ? instant(Date.UTC(+m[3], m[2] - 1, +m[1], +m[4], +m[5]), precedent) : NaN;
  }
  /* La nuit, un onduleur soutire un peu : une production négative vaut zéro. */
  const valeur = t => /^-?\d+(?:[.,]\d+)?$/.test(t) ? Math.max(0, Number(t.replace(",", "."))) : NaN;
  const mauvaisSens = attendu => non(attendu === "CONS" ? "Ce fichier contient une production, pas une consommation. Dépose-le dans la fiche de la centrale." : "Ce fichier contient une consommation, pas une production. Demande la courbe d'injection de la centrale.");
  const finPrm = t => /^\d{14}$/.test(t) ? t.slice(-4) : null;
  const vide = () => ({ fin: [], pas: [], v: [], estime: [] });
  const noter = (p, fin, pas, v, estime) => { p.fin.push(fin); p.pas.push(pas); p.v.push(v); p.estime.push(estime); };
  /* Ici tout est compté en fins de pas. Une journée va de 00:00 à 23:55 si Enedis date le début, de 00:05 à 00:00 s'il date la fin :
     le minuit au bord du fichier le dit. Sinon le pas décide : 5 et 10 minutes, c'est un grand site, daté au début. */
  function caler(p) {
    let a = 0, b = 0; for (let i = 1; i < p.fin.length; i++) { if (p.fin[i] < p.fin[a]) a = i; if (p.fin[i] > p.fin[b]) b = i; }
    const minuit = i => (p.fin[i] + decalage(p.fin[i])) % JOUR === 0, debut = minuit(a), fin = minuit(b);
    if (debut !== fin ? debut : p.pas[b] <= 10) for (let i = 0; i < p.fin.length; i++) p.fin[i] += p.pas[i] * 60000;
    return p;
  }
  const non = refus => ({ refus }), DEUX = "Demande l'export de la courbe de charge en CSV, ou un CSV à deux colonnes : date et heure, puis valeur.";
  const PAS_LU = "Ce format n'est pas lu. Refais l'export chez Enedis en choisissant CSV.", INDEX = "Ce fichier contient des index ou des totaux par jour, pas une courbe de charge. Refais l'export en choisissant la courbe de charge.";
  const CONTRAT = "C'est le fichier du contrat (C68). Dépose-le avec « Je connais son contrat ».";
  const illisible = "Trop de lignes illisibles dans ce fichier. S'il a été ouvert dans un tableur, reprends l'original d'Enedis.";

  function lire(texte, attendu) {
    const t = String(texte ?? "").replace(/^\ufeff/, ""), debut = t.trimStart().slice(0, 5);
    if (!debut) return non("Ce fichier est vide.");
    if (debut.startsWith("PK")) return non("C'est une archive ou un classeur Excel. Ouvre-le, puis dépose le fichier .csv qu'il contient.");
    if (debut.startsWith("%PDF")) return non("C'est un PDF. " + DEUX);
    if (/^[{[]/.test(debut)) return lireJson(t, attendu);
    if (debut[0] === "<") return non(PAS_LU);
    const lignes = t.split(/\r?\n/); while (lignes.length && !lignes[0].trim()) lignes.shift();
    if (/PRM/.test(lignes[0]) && /type de donn/i.test(lignes[0])) return lireEspace(lignes, attendu);
    if (/^"?PRM"?;/.test(lignes[0]) && /;"?segment"?;/i.test(lignes[0])) return non(CONTRAT);
    return /horodate/i.test(lignes[0]) && /unit/i.test(lignes[0]) && /valeur/i.test(lignes[0]) ? lireR63(lignes, attendu) : lireSimple(lignes);
  }

  /* Un groupe par compteur, grandeur et étape. L'étape BEST est la courbe corrigée par Enedis : elle passe avant la brute. */
  function lireR63(lignes, attendu) {
    const sans = s => s.replace(/"/g, "").trim(), tete = lignes[0].split(";").map(sans), col = r => tete.findIndex(x => r.test(x));
    const c = { prm: col(/PRM/i), phys: col(/physique/i), metier: col(/grandeur m/i), etape: col(/tape/i), unite: col(/^unit/i), date: col(/^horodate/i), v: col(/^valeur/i), nature: col(/^nature/i), pas: col(/^pas$/i) };
    if (c.prm < 0 || c.pas < 0) return non("Il manque des colonnes dans ce fichier. " + DEUX);
    const r = releve(attendu);
    for (let i = 1; i < lignes.length; i++) {
      if (!lignes[i]) continue; const l = lignes[i].split(";"), x = k => c[k] < 0 || l[c[k]] === undefined ? "" : l[c[k]].charCodeAt(0) === 34 ? sans(l[c[k]]) : l[c[k]].trim();
      r.ajouter(x("prm"), x("metier"), x("etape"), x("phys"), x("unite"), x("date"), x("v"), x("nature"), x("pas"));
    }
    return r.conclure();
  }

  /* Le même flux en JSON : un objet, des mesures, des grandeurs, des points. */
  function lireJson(t, attendu) {
    let f; try { f = JSON.parse(t); } catch { return non("Ce fichier est incomplet ou abîmé. Reprends l'original d'Enedis."); }
    const liste = x => Array.isArray(x) ? x.filter(y => y && typeof y === "object") : [], dit = x => String(x ?? "").trim(), flux = f?.header?.codeFlux, mesures = liste(f?.mesures);
    if (flux && flux !== "R63" && mesures.length) return non(INDEX);
    if (!mesures.length) return non(Array.isArray(f) && f[0]?.situationsContractuelles ? CONTRAT : PAS_LU);
    const r = releve(attendu);
    for (const m of mesures) for (const g of liste(m.grandeur)) for (const p of liste(g.points)) r.ajouter(dit(m.idPrm), dit(g.grandeurMetier), dit(m.etapeMetier), dit(g.grandeurPhysique), dit(g.unite), dit(p.d), dit(p.v), dit(p.n), dit(p.p));
    return r.conclure();
  }

  function releve(attendu) {
    const groupes = new Map(), lesPas = new Map(); let lues = 0, reactives = 0, mauvaises = 0;
    function ajouter(prm, metier, etape, ph, u, quand, val, nature, p) {
      lues++; if (/^V/i.test(u) || /^(PR|E$)/.test(ph)) { reactives++; return; }
      const cle = prm + "|" + metier + "|" + etape; let g = groupes.get(cle);
      if (!g) groupes.set(cle, g = { prm, metier, best: etape === "BEST", unite: UNITES.includes(u) ? u : null, points: vide(), dernier: -Infinity });
      let pas = lesPas.get(p); if (pas === undefined) { const m = /^PT(?:(\d+)H)?(?:(\d+)M)?$/.exec(p); lesPas.set(p, pas = m ? (m[1] || 0) * 60 + +(m[2] || 0) : 0); }
      const fin = date(quand, g.dernier), v = valeur(val); if (!(fin === fin && (v === v || val === "") && pas >= 5 && pas <= 60 && pas % 5 === 0)) { mauvaises++; return; }
      g.dernier = fin; if (val !== "") noter(g.points, fin, pas, v, nature === "E" ? 1 : 0);      // une valeur vide est un trou
    }
    const conclure = () => {
      if (!lues) return non("Ce fichier est vide.");
      if (reactives === lues) return non("Ce fichier ne contient que de la puissance réactive ou de la tension. Demande la puissance active.");
      if (mauvaises > lues * ERREURS) return non(illisible);
      const bons = [...groupes.values()].filter(g => g.points.v.length && (!NOM[g.metier] || g.metier === attendu));
      if (![...groupes.values()].some(g => g.points.v.length)) return non("Ce fichier ne contient aucune mesure. Redemande la courbe à Enedis.");
      if (!bons.length) return mauvaisSens(attendu);
      /* La courbe corrigée passe avant, sauf si elle couvre nettement moins de temps que la brute. */
      const duree = g => g.points.pas.reduce((s, x) => s + x, 0) * (g.best ? 1 + TROUS : 1), parPrm = new Map(); for (const g of bons) if (!parPrm.has(g.prm) || duree(g) > duree(parPrm.get(g.prm))) parPrm.set(g.prm, g);
      return { compteurs: [...parPrm.values()].map(g => ({ fin_prm: finPrm(g.prm), grandeur: g.metier || null, unite: g.unite, points: caler(g.points) })) };
    };
    return { ajouter, conclure };
  }

  /* L'export de l'espace client Enedis : un en-tête et sa ligne, puis « Horodate;Valeur ». */
  function lireEspace(lignes, attendu) {
    const couper = l => (l || "").split(";").map(x => x.replace(/"/g, "").trim()), tete = couper(lignes[0]), infos = couper(lignes[1]), x = r => infos[tete.findIndex(t => r.test(t))] || "";
    const i = lignes.slice(0, 12).findIndex(l => /^"?horodate"?;"?valeur/i.test(l)), sens = /^(prod|inj)/i.test(x(/grandeur m/i)) ? "PROD" : /^(cons|sout)/i.test(x(/grandeur m/i)) ? "CONS" : null, u = x(/^unit/i);
    if (i < 0 || !/courbe/i.test(x(/type de donn/i))) return non(INDEX);
    if (sens && sens !== attendu) return mauvaisSens(attendu);
    const r = lireSimple(lignes.slice(i).map(l => l.split(";", 2).join(";"))); if (r.refus) return r;      // F380 complète par des colonnes vides
    return { compteurs: r.compteurs.map(c => ({ ...c, fin_prm: finPrm(x(/PRM/)), grandeur: sens, unite: UNITES.includes(u) ? u : c.unite })) };
  }

  /* Deux colonnes : date et heure, puis valeur. L'unité n'est lue que si l'en-tête l'écrit ; sinon Florent la choisit. */
  function lireSimple(lignes) {
    const exemple = lignes[1] || lignes[0], sep = [";", "\t", ","].find(s => exemple.includes(s)); if (!sep) return non("Ce n'est pas une courbe. " + DEUX);
    const couper = l => l.split(sep).map(x => x.replace(/"/g, "").trim()), tete = couper(lignes[0]), entete = Number.isNaN(date(tete[0], -Infinity)), points = vide(); let lues = 0, mauvaises = 0, dernier = -Infinity;
    if (tete.length !== 2) return non(`Ce fichier a ${tete.length} colonnes. ${DEUX}`);
    for (let i = entete ? 1 : 0; i < lignes.length; i++) {
      if (!lignes[i].trim()) continue; lues++; const l = couper(lignes[i]), fin = date(l[0], dernier), v = valeur(l[1] ?? ""); if (l.length !== 2 || Number.isNaN(fin) || Number.isNaN(v) && l[1] !== "") { mauvaises++; continue; }
      dernier = fin; if (l[1] === "") continue; noter(points, fin, 0, v, 0);
    }
    if (!points.v.length) return non("Ce n'est pas une courbe. " + DEUX);
    if (mauvaises > lues * ERREURS) return non(illisible);
    const ecarts = new Map(); for (let i = 1; i < points.fin.length; i++) { const e = Math.abs(points.fin[i] - points.fin[i - 1]) / 60000; ecarts.set(e, (ecarts.get(e) || 0) + 1); }
    const [pas] = [...ecarts].sort((a, b) => b[1] - a[1])[0] || [0]; if (!(pas >= 5 && pas <= 60 && pas % 5 === 0)) return non("Il faut une valeur toutes les 5 à 60 minutes : ce fichier n'est pas une courbe de charge.");
    /* Des trous isolés donnent des écarts doubles. Beaucoup d'écarts différents, c'est un pas qui change : les kWh seraient faux. */
    const autres = f => [...ecarts].reduce((s, [e, k]) => s + (e && e !== pas && e <= 60 && f(e) ? k : 0), 0), n = points.v.length;
    if (autres(e => e % pas) > n * ERREURS || autres(e => e % pas === 0) > n * TROUS) return non("Le pas de temps change dans ce fichier. Demande un export avec un seul pas, par exemple 30 minutes.");
    points.pas.fill(pas); caler(points); const u = entete && /(?:^|[\s([])(kWh|Wh|kW|W)(?=$|[\s)\]])/.exec(tete[1]);
    return { compteurs: [{ fin_prm: null, grandeur: null, unite: u ? u[1] : null, points }] };
  }

  /* ---------- Contrôler : les 12 mois jusqu'au dernier jour complet, quart d'heure par quart d'heure, en kWh ---------- */
  const enIso = d => new Date(d).toISOString().slice(0, 10), pourcent = v => Math.max(1, Math.round(v * 100)) + " %";
  function etudier(points, unite) {
    const { fin, pas, v, estime } = points; let premier = Infinity, dernier = -Infinity;
    for (let i = 0; i < fin.length; i++) { if (fin[i] > dernier) dernier = fin[i]; if (fin[i] - pas[i] * 60000 < premier) premier = fin[i] - pas[i] * 60000; }
    const local = dernier + decalage(dernier), a = local - local % JOUR, d = new Date(a), de = Date.UTC(d.getUTCFullYear() - 1, d.getUTCMonth(), d.getUTCDate()), l = jours(de, a), debut = l[0].debut, idx = places(l), n = idx.length;
    const cinq = new Float32Array(n * 3).fill(NaN), devine = new Uint8Array(n * 3), k = { W: () => .001, kW: () => 1, Wh: p => .06 / p, kWh: p => 60 / p }[unite]; let heurts = 0;
    for (let i = 0; i < fin.length; i++) {
      const j = Math.round((fin[i] - debut) / CINQ), kw = v[i] * k(pas[i]);
      for (let c = Math.max(0, j - pas[i] / 5); c < j && c < cinq.length; c++) if (Number.isNaN(cinq[c])) { cinq[c] = kw; devine[c] = estime[i]; } else if (Math.abs(cinq[c] - kw) > .001 + kw * .001) heurts++;
    }
    if (heurts > cinq.length * ERREURS) return non("Ce fichier donne deux valeurs différentes pour les mêmes heures. Demande une courbe par compteur.");
    const quarts = new Float64Array(n), sommes = [new Float64Array(3456), new Float64Array(1152), new Float64Array(96)], comptes = sommes.map(s => new Uint32Array(s.length)); let trous = 0, estimes = 0;
    const rangs = p => [p, Math.floor(p / 288) * 96 + p % 96, p % 96];
    for (let q = 0; q < n; q++) {
      let s = 0, m = 0, e = 0; for (let c = 3 * q; c < 3 * q + 3; c++) if (!Number.isNaN(cinq[c])) { s += cinq[c]; m++; e += devine[c]; }
      if (!m) { quarts[q] = NaN; trous++; continue; }
      quarts[q] = s / m / 4; if (e) estimes++; rangs(idx[q]).forEach((r, i) => { sommes[i][r] += quarts[q]; comptes[i][r]++; });
    }
    if (trous > n * TROUS) { const mois = Math.round((minuit(a) - premier) / JOUR / 30.4); return non(premier > debut + TROUS * 365 * JOUR ? `Ce fichier couvre ${Math.max(0, mois)} mois. Il en faut 12, pour compter l'hiver et l'été.` : `Il manque ${pourcent(trous / n)} des mesures sur les 12 derniers mois, c'est trop. Redemande la courbe à Enedis.`); }
    /* Un trou prend la moyenne des mêmes heures : même mois et même type de jour, sinon même mois. */
    if (trous) for (let q = 0; q < n; q++) if (Number.isNaN(quarts[q])) { const r = rangs(idx[q]), i = r.findIndex((x, i) => comptes[i][x]); quarts[q] = i < 0 ? 0 : sommes[i][r[i]] / comptes[i][r[i]]; }
    const total = quarts.reduce((s, x) => s + x, 0); if (!total) return non("Cette courbe ne contient que des zéros.");
    return { quarts, idx, jours: l, debut: enIso(de), fin: enIso(a - JOUR), kwh_an: total * 365 / l.length, manquants: trous / n, estimes: estimes / n };
  }

  /* Un nom court pour une courbe : le même contenu donne le même nom. */
  const empreinte = t => { let a = 5381, b = 52711; for (let i = 0; i < t.length; i++) { const c = t.charCodeAt(i); a = Math.imul(a, 33) ^ c; b = Math.imul(b, 31) + c | 0; } return "m" + (a >>> 0).toString(36) + (b >>> 0).toString(36); };

  /* ---------- Résumer : seulement cela est gardé ---------- */
  const TAILLE = { CONS: 3456, PROD: 1152 };
  function resumer(e, attendu) {
    const n = TAILLE[attendu], s = new Float64Array(n), c = new Uint32Array(n);
    e.idx.forEach((p, q) => { const r = attendu === "PROD" ? Math.floor(p / 288) * 96 + p % 96 : p; s[r] += e.quarts[q]; c[r]++; });
    for (let r = 0; r < n; r++) if (c[r]) s[r] /= c[r];
    const max = s.reduce((a, x) => Math.max(a, x), 0), octets = new Uint8Array(2 * n), vue = new DataView(octets.buffer); s.forEach((x, r) => vue.setUint16(2 * r, Math.round(x / max * 65535), true));
    return { forme: typeof Buffer !== "undefined" ? Buffer.from(octets).toString("base64") : btoa(String.fromCharCode(...octets)), kwh_an: Math.round(e.kwh_an), debut: e.debut, fin: e.fin, manquants: e.manquants, estimes: e.estimes };
  }
  function cases(b64) { const o = typeof Buffer !== "undefined" ? new Uint8Array(Buffer.from(b64, "base64")) : Uint8Array.from(atob(b64), x => x.charCodeAt(0)), v = new DataView(o.buffer, o.byteOffset, o.length); return Float64Array.from({ length: o.length / 2 }, (_, i) => v.getUint16(2 * i, true)); }

  /* La base peut contenir une ligne abîmée : on ne garde que ce qui a la bonne forme, et jamais sans accord daté. */
  const jour = v => typeof v === "string" && /^20\d\d-\d\d-\d\d$/.test(v) && !Number.isNaN(Date.parse(v)) && enIso(Date.parse(v)) === v, part = v => typeof v === "number" && v >= 0 && v <= 1;
  function valable(o, attendu) {
    if (!o || typeof o !== "object" || typeof o.forme !== "string" || o.forme.length !== TAILLE[attendu] / 3 * 8 || !/^[A-Za-z0-9+/]+$/.test(o.forme) || /^A+$/.test(o.forme)) return null;
    if (!(typeof o.kwh_an === "number" && o.kwh_an > 0 && o.kwh_an <= 5e7) || ![o.debut, o.fin, o.accord_le].every(jour)) return null;
    return { forme: o.forme, kwh_an: o.kwh_an, debut: o.debut, fin: o.fin, accord_le: o.accord_le, ...Object.fromEntries(["manquants", "estimes", "ecart"].filter(k => part(o[k])).map(k => [k, o[k]])) };
  }

  /* ---------- La courbe entière, posée sur l'année du calcul au même jour de la semaine ---------- */
  function aligner(e, annee) {
    const parJour = []; let q = 0;
    for (const j of e.jours) { const s = new Float64Array(96), c = new Uint8Array(96); for (const x of j.quarts) { s[x] += e.quarts[q++]; c[x]++; } for (let x = 0; x < 96; x++) s[x] = c[x] ? s[x] / c[x] : s[x - 1]; parJour.push(s); }
    const r = []; for (const j of jours(Date.UTC(annee, 0, 1), Date.UTC(annee + 1, 0, 1))) { const d = Math.round((j.date - e.jours[0].date) / JOUR), s = parJour[parJour[d] ? d : (d % 364 + 364) % 364]; for (const x of j.quarts) r.push(s[x]); }
    return Float64Array.from(r);
  }

  return { UNITES, lire, etudier, resumer, cases, valable, empreinte, calendrier, aligner };
})();
if (typeof module !== "undefined") module.exports = Courbe;
