/* Ce que Florent sait mieux que le registre d'une centrale : sa place, sa puissance, sa production, sa date, son contrat. Aucun écran ici. Testé par tests/test_implantation.py.
   La fiche de départ n'est jamais modifiée : appliquer() en rend une autre, avec les voisins à 2 km du nouvel endroit. */
const Implantation = ((A, K, Cb, P) => {
  const KM = 111.32, RAYON = 1000, PAS = 100, BORD = .15;      // cercle de 2 km de diamètre, centres essayés tous les 100 m
  const mille = v => Math.round(v * 1000) / 1000 + 0, rad = Math.PI / 180;

  /* Les mêmes kilomètres que trace.py : vers l'est, et vers le bas de l'écran. */
  const enKm = (lat, lon, [lon0, lat0]) => [mille((lon - lon0) * KM * Math.cos(lat0 * rad)), mille((lat0 - lat) * KM)];
  const degres = (x, y, [lon0, lat0]) => [lat0 - y / KM, lon0 + x / (KM * Math.cos(lat0 * rad))];
  const enDegres = (x, y, origine) => { const [lat, lon] = degres(x, y, origine).map(v => Math.round(v * 1e6) / 1e6); return { lat, lon }; };

  /* Lambert 93, en mètres, comme localisation.l93 : la carte de l'écran est un peu tournée, les cercles ne tomberaient pas au même endroit. */
  const E = .0818191910428158, N = .725607765053267, C = 11754255.4261;
  function l93(lat, lon) {
    const s = Math.sin(lat * rad), L = Math.log(Math.tan(Math.PI / 4 + lat * rad / 2) * ((1 - E * s) / (1 + E * s)) ** (E / 2)), r = C * Math.exp(-N * L), g = N * (lon - 3) * rad;
    return [700000 + r * Math.sin(g), 12655612.0499 - r * Math.cos(g)];
  }

  const CENTRES = []; for (let i = -10; i <= 10; i++) for (let j = -10; j <= 10; j++) if (i * i + j * j <= 100) CENTRES.push([i * PAS, j * PAS, i * i + j * j]);
  CENTRES.sort((a, b) => a[2] - b[2]);      // à égalité de consommation, le cercle le plus proche de la centrale

  const POUR_KM = [10, 20], TOI = "confirmée par toi", MESURE = "mesurée sur sa courbe";
  /* Du Lambert 93 à la carte de l'écran, autour d'un point : l'inverse de la petite rotation. */
  function versEcran(x, y, dx, dy, origine) {
    const ici = l93(...degres(x, y, origine)), [a, c] = l93(...degres(x + 1, y, origine)).map((v, i) => v - ici[i]), [b, d] = l93(...degres(x, y + 1, origine)).map((v, i) => v - ici[i]), det = a * d - b * c;
    return { x: x + (d * dx - b * dy) / det, y: y + (a * dy - c * dx) / det };
  }

  /* Portage de perimetre.cercle_2km : le cercle qui contient la centrale, garde le plus de consommation déjà d'accord, puis en capte le plus.
     accords : les clés des voisins qui ont dit oui à cette centrale. Rend { voisins, centre }. */
  function cercle(x, y, consommateurs, origine, accords = new Set()) {
    const ici = l93(...degres(x, y, origine)), proches = [];
    for (const v of consommateurs) if (Math.hypot(v.x - x, v.y - y) < 2.1) { const [a, b] = l93(...degres(v.x, v.y, origine)); proches.push({ cle: v.cle, kwh: v.kwh_an, acquis: accords.has(v.cle) ? v.kwh_an : 0, dx: a - ici[0], dy: b - ici[1] }); }
    let mieux = -1, mieuxAcquis = 0, garde = [], centre = [0, 0];
    for (const [cx, cy] of CENTRES) {
      const dedans = proches.filter(v => (v.dx - cx) ** 2 + (v.dy - cy) ** 2 <= RAYON * RAYON), kwh = dedans.reduce((s, v) => s + v.kwh, 0), acquis = dedans.reduce((s, v) => s + v.acquis, 0);
      if (acquis > mieuxAcquis + 1e-6 || acquis > mieuxAcquis - 1e-6 && kwh > mieux + 1e-6) { mieux = kwh; mieuxAcquis = acquis; garde = dedans; centre = [cx, cy]; }
    }
    return { voisins: garde.map(v => [v.cle, Math.round(Math.hypot(v.dx, v.dy))]), centre: versEcran(x, y, ...centre, origine) };
  }
  const voisins = (...a) => cercle(...a).voisins;

  /* Le cercle qui rapporte le plus au producteur, parmi ceux qui contiennent la centrale et gardent les accords.
     juger : [[voisin, mètres]] → [gain dans le cas prudent, gain si le complément est gardé], ou null. Les plus gros consommateurs sont essayés d'abord. */
  /* min : en dessous de ce gain par an, l'écart se perd dans les prix estimés, on ne propose pas de bouger. À gain égal dans le cas prudent, le second départage.
     kwh : les consommations corrigées par Florent, comme pour garderAccords. */
  const plus = (a, b) => a[0] > b[0] + 1 || a[0] > b[0] - 1 && a[1] > b[1] + 1, assez = (g, avant, min) => g[0] >= avant[0] + min || g[0] > avant[0] - 1 && g[1] >= avant[1] + min;
  function autour(c, contexte) {
    const ici = l93(...degres(c.x, c.y, contexte.origine)), l = [];
    for (const v of contexte.voisins) if (Math.hypot(v.x - c.x, v.y - c.y) < 2.1) { const [a, b] = l93(...degres(v.x, v.y, contexte.origine)); l.push({ cle: v.cle, kwh: v.kwh_an, dx: a - ici[0], dy: b - ici[1] }); }
    return l;
  }
  const dansLe = (l, cx, cy) => l.filter(v => (v.dx - cx) ** 2 + (v.dy - cy) ** 2 <= RAYON * RAYON), enListe = l => l.map(v => [v.cle, Math.round(Math.hypot(v.dx, v.dy))]);
  /* Un cercle déjà choisi : ses voisins, avec les données d'aujourd'hui. Il reste tel quel si la centrale a bougé, le calcul le dira. */
  const recercler = (o, c, contexte) => Array.isArray(o?.m) && Array.isArray(o.de) && c && Math.hypot(c.x - o.de[0], c.y - o.de[1]) < .01 ? { ...o, voisins: enListe(dansLe(autour(c, contexte), ...o.m)) } : o;
  function optimiser(c, contexte, accords, juger, min, kwh = {}, essais = 1000) {
    if (c.perimetre || c.commune_seule || c.localisation === "à localiser") return null;
    const proches = autour(c, contexte).map(v => { const k = kwh[v.cle] ?? v.kwh; return { ...v, kwh: k, acquis: accords.has(v.cle) ? k : 0 }; });
    const vus = new Map(); let acquis = 0;
    for (const [cx, cy] of CENTRES) {
      const dedans = dansLe(proches, cx, cy), cle = dedans.map(v => v.cle).join(); if (!dedans.length || vus.has(cle)) continue;
      const x = { cx, cy, dedans, kwh: dedans.reduce((s, v) => s + v.kwh, 0), acquis: dedans.reduce((s, v) => s + v.acquis, 0) }; vus.set(cle, x); acquis = Math.max(acquis, x.acquis);
    }
    const avant = juger(c.voisins); if (!avant) return null;
    /* Une perte, on ne la subit pas : l'opération ne se monte pas. Elle compte donc pour zéro. */
    const reel = g => g && g.map(x => Math.max(0, x)), depart = reel(avant);
    let gain = depart, choisi = null;
    for (const x of [...vus.values()].filter(x => x.acquis > acquis - 1e-6).sort((a, b) => b.kwh - a.kwh).slice(0, essais)) {
      const l = enListe(x.dedans), g = juger(l); if (g && plus(reel(g), gain)) { gain = reel(g); choisi = { ...x, voisins: l, vrai: g }; }
    }
    if (!choisi || !assez(gain, depart, min)) return null;
    const centre = versEcran(c.x, c.y, choisi.cx, choisi.cy, contexte.origine);
    return { x: mille(centre.x - c.x), y: mille(centre.y - c.y), m: [choisi.cx, choisi.cy], de: [c.x, c.y], voisins: choisi.voisins, gain: choisi.vrai, avant };
  }

  /* Le plus grand périmètre auquel une centrale a droit, en km, d'après la commune où elle est. */
  const jusqua = (c, communes) => { const nom = c.deplacee ? commune(c.x, c.y, communes) : c.commune; return communes.find(k => k.nom === nom)?.jusqua || 2; };

  /* Portage de perimetre.cercle_derogation : 10 ou 20 km de diamètre autour de la centrale, dans les seules communes admises.
     Il faut une dérogation du ministère (arrêté du 21/11/2019 modifié). Sans droit, la centrale reste à 2 km. */
  /* « sdis » : 20 km sans dérogation ni condition de commune, si un service d'incendie et de secours participe (L. 315-2 du code de l'énergie). Il doit tenir dans le cercle. */
  const caserne = (c, contexte) => (contexte.casernes || []).map(s => ({ ...s, km: Math.hypot(s.x - c.x, s.y - c.y) })).filter(s => s.km <= (contexte.regles?.perimetre?.pompiers_km ?? 20) / 2).sort((a, b) => a.km - b.km)[0] || null;
  function elargir(c, voulu, contexte) {
    const sdis = voulu === "sdis" ? caserne(c, contexte) : null, km = sdis ? contexte.regles?.perimetre?.pompiers_km ?? 20 : voulu;
    if (!sdis && (!POUR_KM.includes(km) || jusqua(c, contexte.communes) < km)) return c;
    const ici = l93(...degres(c.x, c.y, contexte.origine)), l = [];
    for (const v of contexte.voisins) if ((sdis || v.jusqua >= km) && Math.hypot(v.x - c.x, v.y - c.y) < km / 2 + .1) { const [a, b] = l93(...degres(v.x, v.y, contexte.origine)), d = Math.hypot(a - ici[0], b - ici[1]); if (d <= km * 500) l.push([v.cle, Math.round(d)]); }
    return { ...c, voisins: l, proches: c.voisins, perimetre: km, ...(sdis && { sdis }), rayon: km / 2, centre: { x: c.x, y: c.y }, origines: { ...c.origines, perimetre: TOI }, depart: c.depart || c, partage_kwh: null, derogations: {}, a_recalculer: true };
  }

  /* Le cercle à dessiner : celui qui contient vraiment les voisins retenus. */
  const rond = (c, contexte) => c.centre ? { ...c.centre, rayon: c.rayon || 1 } : { ...cercle(c.x, c.y, contexte.voisins, contexte.origine).centre, rayon: 1 };

  /* Les voisins qui ont pu dire oui à cette centrale : ceux du cercle, et ceux à moins de 2 km que le cercle laisse dehors. */
  const portee = (c, consommateurs) => [...new Set([...c.voisins.map(([cle]) => cle), ...(c.perimetre || c.localisation === "à localiser" ? [] : consommateurs.filter(v => Math.hypot(v.x - c.x, v.y - c.y) <= 2).map(v => v.cle))])];

  /* Les voisins ajoutés à la main, posés sur la photo. Hors des communes de la zone, seule la distance est sûre. */
  const poses = (ajoutes, contexte) => Object.entries(A.lireAffinage({ ajoutes }).ajoutes).map(([cle, v]) => {
    if (v.lat === undefined) return null; const [x, y] = enKm(v.lat, v.lon, contexte.origine); return { cle, x, y, kwh_an: v.courbe?.kwh_an ?? v.kwh_an, jusqua: jusqua({ x, y, deplacee: true }, contexte.communes) };
  }).filter(Boolean);
  /* Ils entrent dans le cercle de la centrale, sans le déplacer. Un accord le déplacera : voir garderAccords. siens : rendu par poses(). */
  function accueillir(c, siens, contexte) {
    if (!siens.length || c.localisation === "à localiser") return c; const r = { ...c, poses: Object.fromEntries(siens.map(({ cle, x, y, jusqua }) => [cle, { x, y, jusqua }])) };
    const eux = new Set(siens.map(v => v.cle)), { x, y } = rond(c, { ...contexte, voisins: contexte.voisins.filter(v => !eux.has(v.cle)) }), m = (x, y) => l93(...degres(x, y, contexte.origine)), loin = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
    const o = m(x, y), ici = m(c.x, c.y), dedans = siens.filter(v => loin(m(v.x, v.y), o) <= RAYON).map(v => [v.cle, Math.round(loin(m(v.x, v.y), ici))]);
    return { ...r, centre: { x, y }, ...(dedans.length && { voisins: [...c.voisins, ...dedans], depart: c.depart || c, partage_kwh: null, a_recalculer: true }) };
  }

  /* Un voisin d'accord, tout proche mais hors du cercle : le cercle est refait pour le garder. S'ils y sont tous, il est déjà le bon.
     kwh : les consommations corrigées par Florent, { voisin: kWh par an }. */
  function garderAccords(c, accords, contexte, kwh = {}) {
    const dans = new Set(c.voisins.map(([cle]) => cle)), proches = new Set(portee(c, contexte.voisins));
    if (!accords.some(k => proches.has(k) && !dans.has(k))) return c;
    const { voisins: l, centre } = cercle(c.x, c.y, contexte.voisins.map(v => kwh[v.cle] ? { ...v, kwh_an: kwh[v.cle] } : v), contexte.origine, new Set(accords));
    if (l.length === dans.size && l.every(([cle]) => dans.has(cle))) return c;
    return { ...c, voisins: l, centre, depart: c.depart || c, partage_kwh: null, derogations: {}, a_recalculer: true };
  }

  /* Le centre du plus petit cercle qui contient ces points : il passe par deux ou trois d'entre eux. */
  function centreDe(points) {
    let mieux = points[0], court = Infinity; const essayer = (x, y) => { const r = Math.max(...points.map(([a, b]) => Math.hypot(a - x, b - y))); if (r < court) { court = r; mieux = [x, y]; } };
    points.forEach(([a, b], i) => points.slice(i + 1).forEach(([c, d], j) => {
      essayer((a + c) / 2, (b + d) / 2);
      for (const [e, f] of points.slice(i + j + 2)) { const k = 2 * (a * (d - f) + c * (f - b) + e * (b - d)); if (Math.abs(k) < 1e-6) continue; const p = a * a + b * b, q = c * c + d * d, r = e * e + f * f; essayer((p * (d - f) + q * (f - b) + r * (b - d)) / k, (p * (e - c) + q * (a - e) + r * (c - a)) / k); }
    }));
    return mieux;
  }
  /* Le cercle d'une boucle : il contient tous ses producteurs, garde les accords, puis capte le plus de consommation. null : ils n'y tiennent pas tous.
     Les distances se lisent jusqu'au producteur le plus proche. */
  function entourer(ps, contexte, accords, kwh) {
    const c = ps[0], loin = c.perimetre || 2, R = loin * 500, ici = l93(...degres(c.x, c.y, contexte.origine)), ecart = v => { const [a, b] = l93(...degres(v.x, v.y, contexte.origine)); return [a - ici[0], b - ici[1]]; }, points = ps.map(ecart), tient = ([x, y]) => points.every(([a, b]) => Math.hypot(a - x, b - y) <= R + 2);
    /* Avec des pompiers : une caserne doit tenir dans le cercle, qui se décale au besoin. La plus proche de la première centrale est nommée. */
    const milieu = centreDe(points), casernes = c.sdis ? (contexte.casernes || []).map(s => ({ ...s, km: Math.hypot(s.x - c.x, s.y - c.y), la: ecart(s) })).sort((a, b) => a.km - b.km) : [], celle = ([x, y]) => casernes.find(({ la: [a, b] }) => Math.hypot(a - x, b - y) <= R + 2);
    const essais = (loin === 2 ? [...CENTRES, milieu] : [[0, 0], milieu, ...casernes.map(s => centreDe([...points, s.la]))]).filter(tient).filter(o => !c.sdis || celle(o)); if (!essais.length) return null;
    const proches = contexte.voisins.filter(v => (loin === 2 || c.sdis || v.jusqua >= loin) && Math.hypot(v.x - c.x, v.y - c.y) < loin + .1).map(v => { const [dx, dy] = ecart(v), k = kwh[v.cle] ?? v.kwh_an; return { cle: v.cle, dx, dy, kwh: k, acquis: accords.has(v.cle) ? k : 0 }; }), somme = (l, k) => l.reduce((s, v) => s + v[k], 0);
    let mieux = null; for (const [cx, cy] of loin === 2 ? essais : essais.slice(0, 1)) { const dedans = proches.filter(v => (v.dx - cx) ** 2 + (v.dy - cy) ** 2 <= R * R), x = { dedans, cx, cy, acquis: somme(dedans, "acquis"), kwh: somme(dedans, "kwh") }; if (!mieux || x.acquis > mieux.acquis + 1e-6 || x.acquis > mieux.acquis - 1e-6 && x.kwh > mieux.kwh + 1e-6) mieux = x; }
    return { voisins: mieux.dedans.map(v => [v.cle, Math.round(Math.min(...points.map(([a, b]) => Math.hypot(v.dx - a, v.dy - b))))]), centre: versEcran(c.x, c.y, mieux.cx, mieux.cy, contexte.origine), rayon: loin / 2, ...(c.sdis && { sdis: (({ la, ...s }) => s)(celle([mieux.cx, mieux.cy])) }) };
  }
  const enProducteur = (c, communes) => ({ x: c.x, y: c.y, kw: c.dedie_kw ?? c.kwc ?? c.kw, jusqua: jusqua(c, communes), perdue: c.localisation === "à localiser" || !!c.commune_seule });
  /* Pourquoi cette centrale ne peut pas rejoindre la boucle : null si elle le peut. ps : les producteurs déjà dedans. */
  function refuser(ps, x, contexte) {
    const loin = ps[0].perimetre || 2, f = c => ({ ...enProducteur(c, contexte.communes), ...(ps[0].sdis && { jusqua: loin }) }); if (f(ps[0]).perdue) return "Place d'abord la centrale du projet";
    if (ps[0].crete_inconnue) return "Donne d'abord la puissance crête de la centrale du projet"; if (x.crete_inconnue) return "Sa puissance crête manque";
    const tient = l => entourer(l, { ...contexte, voisins: [] }, new Set(), {}), sans = l => l.map(({ sdis, ...p }) => p);
    return P.peut(ps.map(f), f(x), loin, contexte.regles.perimetre) || (tient([...ps, x]) ? null : ps[0].sdis && tient(sans([...ps, x])) ? `Trop loin des pompiers : ${loin} km au plus entre tous` : "Trop loin des autres producteurs");
  }
  /* La boucle d'un projet : sa centrale, puis chaque producteur que le périmètre permet encore. Les autres restent dans le projet, hors du calcul, avec la raison. */
  function former(c, autres, reglages, contexte, accords = new Set(), kwh = {}) {
    const producteurs = [c], hors = []; for (const x of autres) { const raison = refuser(producteurs, x, contexte); if (raison) hors.push({ id: x.id, nom: K.nom(x), raison }); else producteurs.push(x); }
    return { producteurs, reglages, hors, ...(producteurs.length > 1 ? entourer(producteurs, contexte, accords, kwh) : {}) };
  }

  const anneaux = new Map();
  const tracer = d => { if (!anneaux.has(d)) anneaux.set(d, d.split("M").filter(Boolean).map(a => a.replace("Z", "").split("L").map(p => p.split(" ").map(Number)))); return anneaux.get(d); };
  const dedans = (x, y, a) => { let r = false; for (let i = 0, j = a.length - 1; i < a.length; j = i++) { const [xi, yi] = a[i], [xj, yj] = a[j]; if (yi > y !== yj > y && x < (xj - xi) * (y - yi) / (yj - yi) + xi) r = !r; } return r; };
  const exacte = (x, y, communes) => communes.find(c => tracer(c.d).some(a => dedans(x, y, a)))?.nom ?? null;
  /* Les contours sont simplifiés : à moins de 150 m du bord, on est encore dans la zone. */
  function commune(x, y, communes) {
    let r = exacte(x, y, communes);
    for (const i of [0, 2, 4, 6, 1, 3, 5, 7]) r ??= exacte(x + BORD * Math.cos(i * Math.PI / 4), y + BORD * Math.sin(i * Math.PI / 4), communes);
    return r;
  }

  const nombre = v => typeof v === "number" && Number.isFinite(v);
  /* Une ligne abîmée, ou un point hors de la zone, ne déplace rien. */
  function position(p, contexte) {
    if (!p || typeof p !== "object" || !nombre(p.lat) || !nombre(p.lon)) return null;
    const [x, y] = enKm(p.lat, p.lon, contexte.origine); return commune(x, y, contexte.communes) === null ? null : { lat: p.lat, lon: p.lon, x, y };
  }

  /* Puissance, production, date et contrat. Une valeur abîmée est ignorée, jamais devinée. */
  const MAX_KW = 50000, SURPLUS = "autoconsommation probable, surplus seulement", CRETE = "puissance crête sans doute supérieure au raccordement", HAUTE = "production très élevée pour cette puissance, à vérifier";
  const plafonne = r => `dépasse le plafond de ${r.puissance_max_kw / 1000} MW`;
  const CONTRATS = { achat: "Obligation d'achat", complement: "Complément de rémunération", libre: "Vente libre" };
  const jour = v => typeof v === "string" && /^\d{4}-\d\d-\d\d$/.test(v) && v >= "1990-01-01" && v < "2036-01-01" && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;
  const VALABLE = {
    kw: (v, r) => nombre(v) && v >= r.puissance_min_kw && v <= MAX_KW, kwh_an: (v, r) => nombre(v) && v > 0 && v <= MAX_KW * 3 * r.rendement_max_kwh_par_kw,
    kwc: v => nombre(v) && v >= 1 && v <= MAX_KW, dedie: (v, r) => nombre(v) && v >= 1 && v < r.puissance_max_kw, ancien: v => v === 0 || v === 1,
    date_service: jour, contrat: v => typeof v === "string" && Object.hasOwn(CONTRATS, v),
    courbe: (v, r) => { const c = Cb.valable(v, "PROD"); return !!c && VALABLE.kwh_an(c.kwh_an, r); },
  };
  const lire = (x, r) => Object.fromEntries(Object.entries(VALABLE).filter(([k, bon]) => x?.[k] !== undefined && bon(x[k], r)).map(([k]) => [k, x[k]]));

  /* Le prix et le contrat supposés, lus dans la table de plancher.baremes : aucune règle n'est recopiée ici. */
  function bareme(kw, service, b) {
    const i = kw <= 100 ? 0 : kw <= 500 ? 1 : 2; if (!service) return b.sans_date[i];
    return (b.depuis.findLast(([d]) => d <= service) || b.depuis[0])[1][i];
  }

  function alerter(c, r) {
    const l = c.alertes.filter(a => ![plafonne(r), SURPLUS, CRETE, HAUTE].includes(a)), rendement = c.kwh_an / c.kw;
    if (!K.estimee(c)) { if (rendement < r.surplus_kwh_par_kw) l.push(SURPLUS); if (rendement > r.rendement_max_kwh_par_kw) l.push(c.origine_production === "registre" ? CRETE : HAUTE); }
    return l;
  }

  /* L'année type garde ses nuages, la vraie courbe donne le total et le profil : voir moteur.js. */
  const mesurer = (c, courbe) => ({ ...c, kwh_an: courbe.kwh_an, profil: courbe.forme, soleil: c.production, production: c.production + Cb.empreinte(courbe.forme) });
  function chiffrer(c, corrections, { baremes, regles }) {
    const { courbe, ...x } = corrections; if (courbe) x.kwh_an = courbe.kwh_an;
    const n = { ...c, ...x, contrat: c.contrat, origines: { ...c.origines, ...Object.fromEntries(Object.keys(x).map(k => [k === "kwh_an" && courbe ? "courbe" : k, TOI])) } }, puissance = n.kw !== c.kw;
    if (x.kwh_an !== undefined) n.origine_production = courbe ? MESURE : TOI; else if (puissance && K.estimee(c)) n.kwh_an = Math.round(c.kwh_an * n.kw / c.kw);
    /* Une production estimée l'est par kW de panneaux : la crête donnée la refait. Mesurée, elle ne bouge pas. */
    if (x.kwc !== undefined && x.kwh_an === undefined && K.estimee(c)) n.kwh_an = Math.round(c.kwh_an / c.kw * x.kwc);
    if (puissance && x.kwc === undefined) delete n.kwc;      // celle du lauréat, reconnu à son raccordement d'avant
    if (courbe) Object.assign(n, mesurer(n, courbe), { courbe });
    /* Un lauréat garde le prix de son appel d'offres, sauf si sa puissance n'est plus celle qui l'a fait reconnaître. */
    if (puissance || n.date_service !== c.date_service && c.plancher.origine !== "lauréat") Object.assign(n, bareme(n.kw, n.date_service, baremes));
    if (x.contrat) {
      const inconnu = (origine, source) => ({ prix: null, origine, source, complement: false }); n.contrat = CONTRATS[x.contrat];
      /* Un prix de barème est un tarif d'achat : il ne dit rien d'un complément de rémunération. */
      if (x.contrat === "libre") { n.plancher = inconnu("vente libre", "Vente libre : prix à demander au producteur"); n.acc = "à vérifier"; n.interet = 1; }
      else if (x.contrat === "complement") { n.plancher = { ...(n.plancher.origine === "barème" ? inconnu("inconnu", "Complément de rémunération : prix à demander au producteur") : n.plancher), complement: true }; n.acc = "à vérifier"; n.interet = 2; }
      else n.plancher = n.kw > 500 ? inconnu("inconnu", "Tarif d'achat inconnu à cette puissance : à demander au producteur") : { ...n.plancher, complement: false };
    }
    if (x.ancien !== undefined && !concerne(n, regles)) { delete n.ancien; delete n.origines.ancien; }      // sa date ou son contrat, corrigés, contredisent la réponse
    else if (x.ancien === 1) {
      n.fin_loi = arret(n, regles); n.contrat = `Ancien contrat, arrêté le ${n.fin_loi.split("-").reverse().join("/")}`; n.acc = "oui";
      n.plancher = { prix: null, origine: "marché", source: "Son contrat s'arrête (loi de finances 2027, article 165) : ensuite, le prix du marché", complement: false };
    }
    if (n.kwh_an === c.kwh_an && !puissance && !courbe) return n;
    return { ...n, alertes: alerter(n, regles), partage_kwh: null, derogations: {}, a_recalculer: true };
  }

  /* Peut-elle avoir un contrat de 2006 ou de 2010 ? */
  const concerne = (c, r) => !!r.anciens && !!c.date_service && c.date_service < r.anciens.service_avant && !/^(Vente libre|Complément)/.test(c.contrat || "") && c.plancher?.origine !== "lauréat";
  /* Le jour où la loi arrête un contrat de 2006 ou de 2010, selon la taille. */
  const arret = (c, r) => r.anciens.fins.find(([max]) => (c.kwc ?? c.kw) < max)[1];

  /* Les règles qui dépendent de la taille et de l'âge, une fois tout corrigé. Appelé pour chaque centrale, corrigée ou non.
     dedie_kw, dedie_kwh : ce qu'elle donne à l'opération, si ce n'est pas tout. Le plafond se compte en puissance crête, strictement.
     crete_inconnue : raccordée à 5 MW ou plus sans crête connue. Le partage se calcule alors au plus, et aucun gain n'est annoncé.
     vieux : la date où la loi arrête son contrat, s'il est de 2006 ou de 2010. On ne le sait pas : à demander. */
  function finir(centrale, r) {
    const { dedie_kw, dedie_kwh, crete_inconnue, vieux, ...c } = centrale, max = r.puissance_max_kw, inconnue = !c.kwc && c.kw >= max, crete = c.kwc || c.kw, part = Math.min(c.dedie ?? max - 1, crete);
    const age = c.ancien === undefined && concerne(c, r);
    const plus = { ...(inconnue ? { crete_inconnue: true } : {}), ...(part < crete ? { dedie_kw: part, dedie_kwh: Math.round(c.kwh_an * part / crete) } : {}), ...(age ? { vieux: arret(c, r) } : {}) }, change = plus.dedie_kwh !== dedie_kwh;
    if (!Object.keys(plus).length && !change && crete_inconnue === undefined && vieux === undefined) return centrale;
    return { ...c, ...plus, alertes: c.alertes.filter(a => a !== plafonne(r)), ...(change ? { partage_kwh: null, derogations: {}, a_recalculer: true } : {}) };
  }

  /* contexte : { origine, communes, voisins, baremes, regles }. */
  function appliquer(centrale, corrections, contexte) {
    const p = position(corrections?.position, contexte), x = contexte.regles ? lire(corrections, contexte.regles) : {}; let c = centrale; const change = p || Object.keys(x).length;
    if (p) c = { ...c, ...p, localisation: "placée par toi", voisins: voisins(p.x, p.y, contexte.voisins, contexte.origine), partage_kwh: null, derogations: {}, a_recalculer: true, deplacee: true, origines: { position: TOI }, ...(c.ajoutee ? { commune: commune(p.x, p.y, contexte.communes) } : {}) };
    if (Object.keys(x).length) c = chiffrer(c, x, contexte);
    if (change && contexte.regles) c = finir(c, contexte.regles);
    return change ? { ...c, depart: centrale } : c;      // depart : ce que disaient les données, pour comparer
  }

  /* Une centrale absente du registre : un lieu (x, y ou lat, lon), une puissance, un nom, une date si on la connaît.
     Le reste est estimé comme pour une centrale jamais mesurée : plein sud, à 30°. null si une valeur est abîmée ou hors de la zone. */
  const LETTRES = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789";
  const identifiant = () => "N" + [...crypto.getRandomValues(new Uint32Array(8))].map(n => LETTRES[n % LETTRES.length]).join("");
  function nouvelle(q, contexte) {
    if (!q || typeof q !== "object" || typeof q.nom !== "string" || !q.nom.trim() || !VALABLE.kw(q.kw, contexte.regles)) return null;
    const p = position(nombre(q.x) && nombre(q.y) ? enDegres(q.x, q.y, contexte.origine) : q, contexte); if (!p) return null;
    const loin = r => (r.lat - p.lat) ** 2 + (r.lon - p.lon) ** 2, date = jour(q.mise_en_service) ? q.mise_en_service : null;
    const [r] = contexte.rendements.map((r, i) => ({ ...r, i })).filter(r => r.inclinaison === 30 && r.azimut === 180).sort((a, b) => loin(a) - loin(b));
    const c = { id: q.id || identifiant(), nom: q.nom.trim().slice(0, 120), commune: commune(p.x, p.y, contexte.communes), kw: q.kw, date_service: date, ...bareme(q.kw, date, contexte.baremes), ajoutee: true,
      kwh_an: Math.round(q.kw * r.kwh_par_kw), origine_production: "estimé", production: r.i, ...p, localisation: "placée par toi", voisins: voisins(p.x, p.y, contexte.voisins, contexte.origine),
      confiance: "D", autoconsommation: 0, alertes: [], derogations: {}, partage_kwh: null, a_recalculer: true };
    return finir({ ...c, alertes: alerter(c, contexte.regles) }, contexte.regles);
  }
  const aRanger = c => ({ lat: c.lat, lon: c.lon, kw: c.kw, nom: c.nom, mise_en_service: c.date_service });

  /* Ce que Florent tape. Rend la valeur, ou une phrase qui dit quoi corriger. */
  const chiffre = v => Math.round(v).toLocaleString("fr-FR"), tape = (t, max) => A.lireNombre(String(t ?? "").replace(/\s*kWc?\s*$/i, ""), max);
  function lirePuissance(texte, r) {
    const kw = tape(texte, Infinity);
    return kw === null ? { erreur: "Écris une puissance en kW, par exemple 250 ou 1 250,5." } : kw < r.puissance_min_kw ? { erreur: `L'outil commence à ${r.puissance_min_kw} kW : pas de petites centrales.` } : kw > MAX_KW ? { erreur: `Plus de ${chiffre(MAX_KW)} kW : vérifie, la puissance s'écrit en kW.` } : { kw };
  }
  function lireCrete(texte) {
    const kwc = tape(texte, Infinity); return kwc === null || kwc < 1 ? { erreur: "Écris une puissance en kWc, par exemple 250 ou 1 250,5." } : kwc > MAX_KW ? { erreur: `Plus de ${chiffre(MAX_KW)} kWc : vérifie, la puissance s'écrit en kWc.` } : { kwc };
  }
  /* crete : celle de la centrale. On ne dédie ni plus que ses panneaux, ni 5 MW ou plus. */
  function lireDedie(texte, crete, r) {
    const dedie = tape(texte, Infinity); if (dedie === null || dedie < 1) return { erreur: "Écris une puissance en kWc, par exemple 3 000." };
    return dedie >= r.puissance_max_kw ? { erreur: `Il faut moins de ${chiffre(r.puissance_max_kw)} kWc.` } : dedie > crete ? { erreur: `Elle n'a que ${chiffre(crete)} kWc.` } : { dedie };
  }
  function lireProduction(texte, kw, r) {
    const mwh = A.lireNombre(texte, Infinity); if (mwh === null) return { erreur: "Écris une production en MWh par an, par exemple 1 250,5." };
    if (Math.round(mwh * 1000) < 1) return { erreur: "Trop petit : la production s'écrit en MWh par an." };
    return mwh * 1000 > kw * 3 * r.rendement_max_kwh_par_kw ? { erreur: `Impossible pour ${chiffre(kw)} kW. 1 250 kWh s'écrit 1,25 MWh.` } : { kwh_an: Math.round(mwh * 1000) };
  }

  const FLOU = "position approximative des principaux consommateurs";
  /* Portage de classement.confiance_centrale : la note qui couvre au moins la moitié de l'énergie partagée. */
  function confiance(parts) {
    const total = parts.reduce((s, p) => s + p.kwh, 0), zone = parts.filter(p => p.precision === "zone").reduce((s, p) => s + p.kwh, 0);
    const flou = zone && zone > total / 2 ? FLOU : null; let cumul = 0;
    if (total > 0) for (const note of "ABC") { cumul += parts.filter(p => p.confiance === note).reduce((s, p) => s + p.kwh, 0); if (cumul >= total / 2) return { note: flou && note < "C" ? "C" : note, flou }; }
    return { note: "D", flou };
  }

  /* Ce que Python calcule d'avance pour les autres : énergie partageable, note et alerte de position. Demande le moteur. */
  function completer(M, centrale, par) {
    if (!centrale.a_recalculer) return centrale;
    const v = centrale.voisins.map(([cle]) => par[cle]).filter(Boolean), r = M.partage(centrale, v), { note, flou } = confiance(v.map(x => ({ confiance: x.confiance, precision: x.precision, kwh: r.par[x.cle] }))), perdue = centrale.localisation === "à localiser";
    return { ...centrale, partage_kwh: Math.round(r.total_kwh), autoconsommation: r.autoconsommation, confiance: perdue ? "D" : centrale.localisation === "position probable" && note < "C" ? "C" : note, alertes: [...centrale.alertes.filter(a => a !== FLOU), ...(flou ? [flou] : [])] };
  }

  const valable = (k, v, r) => VALABLE[k](v, r);
  /* L'exploitant probable vient du terrain : il change avec la position. Posée à moins de 150 m d'un terrain loué connu, elle prend son locataire. Remise à sa place, elle retrouve le sien. */
  const exploitant = (c, propositions) => !c.deplacee ? c.exploitant : [c.depart, ...(propositions || [])].find(p => p?.exploitant && Math.hypot(p.x - c.x, p.y - c.y) < .15)?.exploitant ?? null;

  return { former, refuser, exploitant, mesurer, enKm, enDegres, voisins, cercle, optimiser, recercler, rond, jusqua, caserne, elargir, portee, poses, accueillir, garderAccords, commune, position, bareme, valable, appliquer, nouvelle, aRanger, identifiant, lirePuissance, lireCrete, lireDedie, lireProduction, finir, CONTRATS, confiance, completer };
})(...(typeof module !== "undefined" ? [require("./affinage.js"), require("./calculs.js"), require("./courbe.js"), require("./perimetre.js")] : [Affinage, Calculs, Courbe, Perimetre]));
if (typeof module !== "undefined") module.exports = Implantation;
