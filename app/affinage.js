/* Ce que Florent sait mieux que l'estimation. Testé par tests/test_affinage.py.
   Les faits (consommation, nom, activité) valent pour toutes les centrales ; les choix, ajouts et prix pour une seule.
   L'estimation de départ n'est jamais modifiée : on pose les corrections par-dessus, à chaque calcul. */
const Affinage = ((K, P, F, T, Cb, J, B, E) => {
  const ACTIVITES = Object.fromEntries(`01 Agriculture|02 Sylviculture|03 Pêche|05 Houille|06 Hydrocarbures|07 Minerais|08 Carrières|09 Services aux mines|10 Industrie alimentaire|11 Boissons|12 Tabac|13 Textile|14 Habillement|15 Cuir et chaussure|16 Bois|17 Papier et carton|18 Imprimerie|19 Raffinage|20 Chimie|21 Pharmacie|22 Caoutchouc et plastique|23 Verre, béton, minéraux|24 Métallurgie|25 Produits en métal|26 Électronique|27 Équipements électriques|28 Machines|29 Automobile|30 Autres véhicules|31 Meubles|32 Autres industries|33 Réparation de machines|35 Énergie|36 Eau potable|37 Eaux usées|38 Déchets|39 Dépollution|41 Construction de bâtiments|42 Génie civil|43 Travaux du bâtiment|45 Garage et vente automobile|46 Commerce de gros|47 Commerce de détail|49 Transport terrestre|50 Transport par eau|51 Transport aérien|52 Entrepôt et logistique|53 Poste et courrier|55 Hébergement|56 Restauration|58 Édition|59 Cinéma et audiovisuel|60 Radio et télévision|61 Télécommunications|62 Informatique|63 Services d'information|64 Banque|65 Assurance|66 Services financiers|68 Immobilier|69 Droit et comptabilité|70 Siège et conseil|71 Architecture et ingénierie|72 Recherche|73 Publicité|74 Autres services spécialisés|75 Vétérinaire|77 Location|78 Intérim|79 Voyages|80 Sécurité|81 Nettoyage et espaces verts|82 Services administratifs|84 Administration publique|85 Enseignement|86 Santé|87 Hébergement médico-social|88 Action sociale|90 Spectacle|91 Bibliothèques et musées|92 Jeux|93 Sport et loisirs|94 Associations|95 Réparation de biens|96 Services à la personne|97 Emploi à domicile|98 Logements en immeuble|99 Organisations internationales`.split("|").map(l => [l.slice(0, 2), l.slice(3)]));
  const activite = naf2 => ACTIVITES[naf2] || "activité inconnue";
  const secteur = naf2 => { const n = /^\d+$/.test(naf2) ? +naf2 : 99; return n <= 3 ? "AGRICULTURE" : n <= 43 ? "INDUSTRIE" : "TERTIAIRE"; };
  const MAX_MWH = 50000, ETATS = ["recruter", "accord", "refus", "retire"], PRIX = { vente: F.MAX, acc: F.MAX, frais_an: 100000, complement: 1, min_voisin: 100000, min_prod: 1000000 }, SEUILS = ["min_voisin", "min_prod"];

  /* « 1 250,5 » ou « 12 MWh ». Rien, zéro, négatif, démesuré ou ambigu (« 1.250 », « 1.250,5 ») : null. */
  function lireNombre(texte, max = MAX_MWH, zero = false) {
    const t = String(texte ?? "").trim().replace(/\s*(?:MWh|€\/MWh|€)(?:\/an)?$/i, "");
    if (!/^(?:\d+|\d{1,3}(?:[\s\u00a0\u202f]\d{3})+)(?:[.,]\d+)?$/.test(t) || /^[1-9]\d{0,2}\.\d{3}$/.test(t)) return null;
    const n = Number(t.replace(/\s/g, "").replace(",", "."));
    return (n > 0 || zero) && n <= max ? n : null;
  }

  /* Un prix lu sur une facture ou un contrat. Sous 10 €/MWh, c'est un prix en €/kWh recopié tel quel : null. */
  const PRIX_MIN = F.MIN, lirePrix = t => { const n = lireNombre(t, PRIX.vente); return n !== null && n >= PRIX_MIN ? n : null; };

  /* Une base peut contenir un document abîmé ou d'une autre version : on ne garde que ce qui a la bonne forme. */
  const objet = o => o && typeof o === "object" && !Array.isArray(o) ? o : {};
  const energie = v => typeof v === "number" && v > 0 && v <= MAX_MWH * 1000 ? v : undefined;
  const nom = v => typeof v === "string" && v.trim() ? v.trim().slice(0, 120) : undefined;
  const code = v => ACTIVITES[v] ? v : undefined;
  const net = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
  const paye = v => typeof v === "number" && v > 0 && v <= PRIX.vente ? v : undefined;
  /* Ce qu'il a donné : sa facture, sa courbe, son contrat. */
  const appris = f => ({ facture: F.lire(f.facture) ?? undefined, courbe: Cb.valable(f.courbe, "CONS") ?? undefined, contrat: T.lire(f.contrat) ?? undefined });
  const lireFait = f => { f = objet(f); return net({ kwh_an: energie(f.kwh_an), nom: nom(f.nom), naf2: code(f.naf2), paye: paye(f.paye), ...appris(f) }); };
  /* Un cercle choisi à la place du cercle habituel : son centre par rapport à la centrale (x et y en km pour la carte, m en mètres Lambert pour le calcul), où elle était, et qui il contient. */
  const fini = v => typeof v === "number" && Number.isFinite(v);
  const lireCercle = v => { v = objet(v); return fini(v.x) && fini(v.y) && v.x * v.x + v.y * v.y <= 1.02 && Array.isArray(v.m) && v.m.length === 2 && v.m.every(fini) && Math.hypot(...v.m) <= 1010 && Array.isArray(v.de) && v.de.length === 2 && v.de.every(fini) && Array.isArray(v.voisins) && v.voisins.length <= 1000 && v.voisins.every(x => Array.isArray(x) && x.length === 2 && /^[A-Za-z0-9]+$/.test(x[0]) && fini(x[1]) && x[1] >= 0) ? { x: v.x, y: v.y, m: v.m, de: v.de, voisins: v.voisins } : null; };
  /* Le groupe pris dans la recherche de l'optimum (optimum.js) : le prix de chaque voisin, 0 pour un ajout non retenu. */
  const lireOptimum = v => { v = objet(v); const l = Object.entries(objet(v.voisins)), ici = ([k]) => /^[A-Za-z0-9]+$/.test(k); return l.length && l.length <= 1000 && l.every(x => ici(x) && fini(x[1]) && x[1] >= 0 && x[1] <= PRIX.vente) ? { voisins: Object.fromEntries(l) } : null; };
  /* Le prix convenu avec un voisin pour cette centrale, en €/MWh : un pour l'hiver, un pour l'été. auto : gardé tout seul au moment de son accord. */
  const prixJuste = v => typeof v === "number" && v >= 0 && v <= PRIX.vente, lireConvenu = v => { v = objet(v); return prixJuste(v.hiver) && prixJuste(v.ete) ? { hiver: v.hiver, ete: v.ete, ...(v.auto === 1 ? { auto: 1 } : {}) } : null; };
  /* Le lieu d'un voisin ajouté. pose : 1 si Florent l'a montré sur la photo, sinon il vient des données. Abîmé, il est oublié : le voisin reste. */
  const lieu = v => typeof v.lat === "number" && typeof v.lon === "number" && Math.abs(v.lat) <= 90 && Math.abs(v.lon) <= 180 ? { lat: v.lat, lon: v.lon, ...(v.pose === 1 ? { pose: 1 } : {}) } : {};
  function lireAffinage(a) {
    a = objet(a); const cercle = lireCercle(a.cercle), optimum = lireOptimum(a.optimum);
    const garder = (o, lire) => Object.fromEntries(Object.entries(objet(o)).map(([k, v]) => [k, lire(objet(v))]).filter(([, v]) => v));
    return {
      choix: garder(a.choix, v => ETATS.includes(v.etat) && v.etat !== "recruter" ? net({ etat: v.etat, qui: nom(v.qui), commun: v.etat === "retire" && ["accord", "refus"].includes(v.commun) ? v.commun : undefined }) : null),
      ajoutes: garder(a.ajoutes, v => { const r = net({ nom: nom(v.nom), kwh_an: energie(v.kwh_an), naf2: code(v.naf2), paye: paye(v.paye), de: /^[0-9a-f]{12}$/.test(v.de) ? v.de : undefined, ...lieu(v), ...appris(v) }); return r.nom && r.kwh_an && r.naf2 ? { ...r, ...(ETATS.includes(v.etat) ? { etat: v.etat } : {}), ...(v.etat === "retire" && ["accord", "refus"].includes(v.commun) ? { commun: v.commun } : {}) } : null; }),
      prix: Object.fromEntries(Object.entries(objet(a.prix)).filter(([k, v]) => PRIX[k] && typeof v === "number" && v >= 0 && v <= PRIX[k])),
      convenus: garder(a.convenus, lireConvenu), ...(cercle ? { cercle } : {}), ...(optimum ? { optimum } : {}),
    };
  }

  /* Il a dit oui, même si la version de travail l'écarte : des projets comptent sur lui. */
  const ditOui = v => v.etat === "accord" || v.commun === "accord";

  /* Une ligne de la base par correction : f_<voisin>_<champ>, c_<centrale>_<voisin>, t_<centrale>_<voisin> pour le prix convenu, a_<centrale>_<ajout>, p_<centrale>_<prix>, g_<centrale>_<champ>, n_<centrale ajoutée>, s_v_<voisin> et s_c_<centrale> pour les appels, q_<voisin>_ecartes et q_<voisin>_passe pour la séance de noms, b_<centrale ou tous>_<réglage> pour le business plan, h_<centrale>_<hôte> pour la taille de sa batterie en kW, 0 s'il est retiré.
     Un projet a ses propres lignes : j_<projet>_<champ>, e_<projet>_<centrale> pour chaque producteur ajouté à la boucle, et c_, p_, b_, h_ avec son identifiant à la place de la centrale. */
  const ligne = { fait: (cle, champ) => `f_${cle}_${champ}`, choix: (centrale, cle) => `c_${centrale}_${cle}`, convenu: (centrale, cle) => `t_${centrale}_${cle}`, ajout: (centrale, cle) => `a_${centrale}_${cle}`, prix: (centrale, quoi) => `p_${centrale}_${quoi}`, cercle: portee => `o_${portee}_cercle`, optimum: portee => `o_${portee}_optimum`, implantation: (centrale, champ) => `g_${centrale}_${champ}`, nouvelle: centrale => `n_${centrale}`, suivi: id => `s_${id}`, question: (cle, champ) => `q_${cle}_${champ}`, bp: (portee, quoi) => `b_${portee}_${quoi}`, taille: (portee, hote) => `h_${portee}_${hote}` };
  /* Les clés finissent dans des attributs HTML : rien d'autre que des lettres et des chiffres. */
  const FORME = /^(?:o_[A-Za-z0-9]+_(?:cercle|optimum)|q_[A-Za-z0-9]+_(?:ecartes|passe)|f_[A-Za-z0-9]+_(?:kwh_an|nom|naf2|paye|facture|courbe|contrat)|[cath]_[A-Za-z0-9]+_[A-Za-z0-9]+|p_[A-Za-z0-9]+_(?:vente|acc|frais_an|complement|min_voisin|min_prod)|g_[A-Za-z0-9]+_(?:position|kw|kwc|dedie|kwh_an|date_service|contrat|ancien|perimetre|courbe)|n_N[A-Za-z0-9]{8}|b_[A-Za-z0-9]+_[a-z0-9_]+|s_[vc]_[A-Za-z0-9]+|e_P[A-Za-z0-9]{8}_[A-Za-z0-9]+|j_P[A-Za-z0-9]{8}_(?:nom|centrale|zone|lieu|etape|note|archive|repere))$/;
  const ligneValide = (id, d) => FORME.test(id) && d.valeur !== undefined;
  function depuisLignes(lignes) {
    const faits = {}, affinages = {}, implantations = {}, nouvelles = {}, suivis = {}, bp = {}, tailles = {}, bruts = {}, questions = {};
    for (const [id, d] of Object.entries(lignes)) if (d.valeur !== null) {
      const [sorte, portee, ...reste] = id.split("_"), quoi = reste.join("_");
      /* Un projet ne se mélange jamais à la version de travail de sa centrale. */
      if (J.estProjet(portee) && "jcpboeh".includes(sorte)) { const p = bruts[portee] ??= { choix: {}, prix: {}, bp: {}, tailles: {}, producteurs: {} }; (sorte === "j" || sorte === "o" ? p : p[{ c: "choix", p: "prix", b: "bp", h: "tailles", e: "producteurs" }[sorte]])[quoi] = d.valeur; }
      else if (sorte === "e" || sorte === "z") continue;      // z : une étude demandée avant le 30/12/2026, quand la carte de France ne créait pas de projet
      else if (sorte === "o") (affinages[portee] ??= { choix: {}, ajoutes: {}, prix: {} })[quoi] = d.valeur;
      else if (sorte === "t") ((affinages[portee] ??= { choix: {}, ajoutes: {}, prix: {} }).convenus ??= {})[quoi] = d.valeur;
      else if (sorte === "f") (faits[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "q") (questions[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "n") nouvelles[portee] = d.valeur;
      else if (sorte === "s") suivis[`${portee}_${quoi}`] = d.valeur;
      else if (sorte === "b") (bp[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "h") { if (J.estTaille(d.valeur)) (tailles[portee] ??= {})[quoi] = d.valeur; }
      else if (sorte === "g") (implantations[portee] ??= {})[quoi] = d.valeur;
      else ((affinages[portee] ??= { choix: {}, ajoutes: {}, prix: {} })[{ c: "choix", a: "ajoutes", p: "prix" }[sorte]])[quoi] = d.valeur;
    }
    const projets = Object.fromEntries(Object.entries(bruts).map(([id, p]) => [id, J.lire(p)]).filter(([, p]) => p));
    return { faits, affinages, implantations, nouvelles, suivis, bp, tailles, projets, questions };
  }

  /* Une centrale ajoutée à la main part avec toutes ses corrections. remet : de quoi annuler. */
  function supprimer(lignes, centrale) {
    const siennes = Object.entries(lignes).filter(([id, d]) => (id === ligne.suivi("c_" + centrale) || /^[ngcapboth]_/.test(id) && id.split("_")[1] === centrale) && d.valeur !== null);
    return { efface: Object.fromEntries(siennes.map(([id]) => [id, { valeur: null }])), remet: Object.fromEntries(siennes.map(([id, { valeur }]) => [id, { valeur }])) };
  }

  /* Qui a dit oui, et pour quelles centrales : { voisin: [centrales] }. Un site ne peut être que dans une opération
     d'autoconsommation collective à la fois (convention Enedis-MOP-CF_037E, version 2 du 01/10/2026, article 2). */
  /* connues : une centrale absente des données ne retient plus personne. Avec ses voisins (Map), un voisin trop loin depuis un déplacement non plus. */
  /* connues : { centrale: ses voisins à portée }. null à la place des voisins : la centrale est dans une autre zone, son accord compte quand même. */
  function engagements(affinages, connues) {
    const r = {};
    for (const [id, a] of Object.entries(affinages)) if (!connues || connues.has(id)) for (const [cle, v] of Object.entries(lireAffinage(a).choix)) if (ditOui(v) && (!(connues instanceof Map) || !connues.get(id) || connues.get(id).has(cle))) (r[cle] ??= []).push(id);
    return r;
  }

  /* Les voisins d'accord avec chaque centrale : { centrale: [voisins] }. Le cercle de 2 km doit les garder. */
  const accords = affinages => Object.fromEntries(Object.entries(affinages).map(([id, a]) => { const l = lireAffinage(a); return [id, [...Object.entries(l.choix), ...Object.entries(l.ajoutes).filter(([, v]) => v.lat !== undefined)].filter(([, v]) => ditOui(v)).map(([cle]) => cle).sort()]; }).filter(([, l]) => l.length));
  /* Les voisins ajoutés et posés, par centrale : s'ils changent, les cercles se refont. */
  const poses = affinages => Object.entries(affinages).flatMap(([id, a]) => Object.entries(lireAffinage(a).ajoutes).filter(([, v]) => v.lat !== undefined).map(([cle, v]) => [id, cle, v.lat, v.lon, v.courbe?.kwh_an ?? v.kwh_an]));
  /* Pourquoi un voisin posé ne compte pas. perimetre : 10 ou 20 km. choisi : Florent a pris un autre cercle. */
  function dehors(v, perimetre, choisi) {
    const km = K.nb(v.distance_m / 1000, 1); if (perimetre && v.jusqua < perimetre && v.distance_m <= perimetre * 500) return `À ${km} km, dans une commune trop urbaine pour ${perimetre} km. Il ne compte pas.`;
    if (perimetre) return `À ${km} km, hors du périmètre de ${perimetre} km. Il ne compte pas.`;
    if (v.distance_m > 2000) return `À ${km} km : trop loin, 2 km au plus. Il ne compte pas.`;
    return `À ${km} km, mais hors du cercle retenu. ${!choisi && v.reponse !== "accord" ? "S'il dit oui, le cercle se déplace pour le garder." : "Il ne compte pas."}`;
  }

  /* Les consommations corrigées : { voisin: kWh par an }. */
  const consommations = faits => Object.fromEntries(Object.entries(faits).map(([cle, f]) => [cle, lireFait(f)]).map(([cle, f]) => [cle, f.courbe?.kwh_an ?? f.kwh_an]).filter(([, k]) => k));

  /* Les voisins corrigés qui ne sont plus dans les données : leur correction ne compte plus, il faut le dire. */
  function perdus(lignes, par) {
    const noms = new Map();
    for (const [id, d] of Object.entries(lignes)) {
      const [sorte, cle, champ] = id.split("_"); if (sorte !== "f" || d.valeur === null || par[cle]) continue;
      noms.set(cle, (champ === "nom" && nom(d.valeur)) || noms.get(cle) || nom(d.qui));
    }
    return [...noms.values()].map(n => n || "un voisin sans nom");
  }

  /* Les voisins ajoutés à la main avant que la centrale ne change de place, ou de périmètre : l'outil ne connaît pas leur adresse. */
  function averifier(lignes, id) {
    const large = lignes[ligne.implantation(id, "perimetre")], dates = [lignes[ligne.implantation(id, "position")], [20, "sdis"].includes(large?.valeur) ? null : large].filter(Boolean).map(l => String(l.le)); if (!dates.length) return [];
    const depuis = dates.sort().at(-1);
    return Object.entries(lignes).filter(([k, d]) => k.startsWith(`a_${id}_`) && d.valeur && d.valeur.lat === undefined && String(d.le) < depuis).map(([, d]) => nom(d.valeur.nom) || "voisin sans nom");
  }

  const MESURE = "mesuré sur sa courbe", SOURCES = { A: "mesuré", B: "relevé sur un DPE", C: "estimé", D: "estimé" };

  const depart = (centrale, par) => centrale.voisins.filter(([cle]) => par[cle]).map(([cle, d]) => ({ ...par[cle], distance_m: d, etat: "recruter", source: SOURCES[par[cle].confiance] }));

  /* Un curseur de prix redemande sans cesse le même partage : on garde les derniers. */
  const memoires = new WeakMap();
  /* hiver : avec les heures où chacun reçoit (moteur.js). */
  function partager(M, centrale, voisins, hiver = null) {
    let m = memoires.get(M); if (!m) memoires.set(M, m = new Map());
    const k = `${hiver ? "h" : ""}${centrale.id}|${centrale.production}|${centrale.dedie_kwh ?? centrale.kwh_an}` + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 1500) m.clear(); m.set(k, r = M.partage(centrale, voisins, hiver)); } return r;
  }

  const boucles = new WeakMap();
  function repartir(M, centrale, voisins) {
    let m = boucles.get(M); if (!m) boucles.set(M, m = new Map());
    /* Les noms aussi : deux centrales du même lieu et de la même production donnent la même production réunie. */
    const k = centrale.producteurs.map(p => p.id).join("+") + "|" + centrale.production + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 300) m.clear(); m.set(k, r = M.partageBoucle(centrale.producteurs, voisins)); } return r;
  }
  /* Ce que gagnent le producteur et les voisins. Dans une boucle, chaque producteur compte avec son propre prix de vente. */
  function compter(M, centrale, voisins, par, bas, ecos, planchers) {
    const euros = P.euros(voisins, par, bas, ecos[0]); if (!centrale.producteurs) return { euros, plancher: bas };
    const x = B.compter(centrale, voisins, repartir(M, centrale, voisins), planchers, ecos); return { euros: { ...euros, prod: x.prod }, plancher: x.plancher, producteurs: x.producteurs };
  }

  /* Un accord fige le prix affiché : ensuite, ni la durée ni les frais ne le changent. Un accord repris rend le prix proposé, sauf si Florent l'avait réglé lui-même. */
  const accorder = (centrale, v, etat, convenu, deux) => etat === "accord" && !convenu && v.paye_saisons && deux ? { [ligne.convenu(centrale, v.cle)]: { valeur: { hiver: deux[0], ete: deux[1], auto: 1 } } } : etat === "recruter" && convenu?.auto ? { [ligne.convenu(centrale, v.cle)]: { valeur: null } } : {};

  /* Ce que rapporte un voisin à ce prix moyen, une fois d'accord : au producteur (ou à tous ceux de la boucle) et à lui, par an, avant les frais fixes.
     e : rendu de calculer. null : il ne reçoit rien, ou n'est plus dans le calcul. */
  function apport(M, e, v, prix) {
    const { par, ecos, plancher } = e.cas[0]; if (!(par[v.cle] > 0)) return null; const w = [{ ...v, prix }], un = (eco, par) => P.gagner(eco, w, () => 1, "prix", par), ps = e.centrale?.producteurs;
    return { prod: !plancher ? null : ps ? ps.reduce((s, p, i) => s + un(ecos[i], repartir(M, e.centrale, e.gardes).producteurs[p.id].par), 0) : un(ecos[0], par), conso: par[v.cle] / 1000 * (v.haut[1] - prix) - (v.gestion || 0) };
  }

  /* L'ordre de recrutement est le calcul le plus long : à 20 km, une demi-seconde. */
  const ordres = new WeakMap();
  function ordonner(M, centrale, voisins) {
    let m = ordres.get(M); if (!m) ordres.set(M, m = new Map());
    const k = `${centrale.production}|${centrale.dedie_kwh ?? centrale.kwh_an}` + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}:${v.accord ? 1 : 0}${v.confiance}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 60) m.clear(); m.set(k, r = M.ordre(centrale, voisins)); } return r;
  }

  /* Ce que perd le résumé d'une courbe : l'écart sur l'énergie partagée avec ce voisin seul, face à la courbe entière. */
  function ecart(M, centrale, etude, resume) {
    if (!M.annee) return null;      // sans l'année du calcul, rien à comparer : ne pas dire 0
    const seul = forme => M.partage(centrale, [{ cle: "x", forme, kwh_an: resume.kwh_an }]).total_kwh, vrai = seul(M.poser(Cb.aligner(etude, M.annee)));
    return vrai ? Math.min(1, Math.abs(seul(M.ajouter(resume.forme)) / vrai - 1)) : 0;
  }

  /* Ce que paie un voisin aux heures où il reçoit, et ce que lui coûte la gestion. recu : ces heures, une fois le solaire partagé avec les autres. */
  function payer(M, centrale, v, base, recu) {
    const s = v.facture && F.auSoleil(M, centrale, v, v.facture, base, recu), w = s ? { ...v, paye: s.paye, parts: s.parts } : v, contrat = T.probable(M, centrale, w, base, recu), haut = P.plafond(centrale, base, contrat, w.paye), accise = P.accise(centrale, base, contrat)[1];
    /* Un prix tapé, sans facture : l'écart entre l'hiver et l'été est celui de son contrat probable. */
    const paye = haut[1] - accise, l = s ? s.saisons : (contrat.saisons || [null, null]).map(x => x === null || !contrat.paye[1] ? paye : x * paye / contrat.paye[1]);
    return { ...w, contrat, haut, accise, hiver: (s || contrat).hiver ?? 0, paye_saisons: l.map(x => x + accise), gestion: P.gestion(T.taille(w, base) * 1000, base) * P.foyers(w, base) };
  }

  /* Un des cas de prix : qui y gagne assez pour être recruté, à quel prix, et ce que chacun y gagne. Un voisin y gagne s'il économise 10 % et son minimum en euros.
     Un accord déjà donné reste compté, même s'il ne laisse plus de marge au producteur. Un prix convenu l'emporte sur tous les autres.
     donnes.optimum : le groupe et les prix pris dans la recherche de l'optimum ; un prix commun tapé ensuite l'emporte. */
  function bilan(M, centrale, voisins, base, donnes, quoi, su) {
    const garde = quoi === "garde", ecos = E.economies(centrale, donnes, base, su, garde), eco = ecos[0], bas = P.plancher(centrale, base, donnes.vente, garde, ecos), planchers = centrale.producteurs && P.planchers(centrale, base, garde, ecos), frais = donnes.frais_an === undefined ? base.frais_an : [donnes.frais_an, donnes.frais_an, donnes.frais_an];
    const mini = donnes.min_voisin ?? base.min_voisin ?? 0, chers = [], laisses = [], pris = donnes.optimum?.voisins, connu = !!bas || donnes.acc !== undefined, fige = v => donnes.convenus?.[v.cle]; let gardes = [];
    /* Le prix d'un voisin. null : il n'y gagnerait pas ses 10 %. Un optimum ou un prix convenu se garde tel quel, tant que le voisin n'y perd pas. */
    const fixer = v => {
      const c = fige(v), voulu = pris?.[v.cle], accord = v.etat === "accord"; if (c) { const p = P.moyenne(v, c); return accord || p <= v.haut[1] ? p : null; }
      if (voulu && donnes.acc === undefined) return accord || voulu <= v.haut[1] * (1 - base.gain_voisin) + .01 ? voulu : null;
      const p = P.proposer(v.haut, bas, base, donnes.acc, eco.commission); return p === null && accord && connu ? donnes.acc ?? v.haut[1] * (1 - base.gain_voisin) : p;
    };
    for (const v of voisins) {
      const w = { ...payer(M, centrale, v, base, null), convenu: !!fige(v) }, voulu = pris?.[v.cle];
      if (pris && v.etat !== "accord" && !voulu && !fige(v) && (voulu === 0 || !v.ajoute)) { laisses.push({ ...w, prix: null }); continue; }
      const prix = fixer(w); (prix === null && connu ? chers : gardes).push({ ...w, prix });
    }
    /* Une fois le solaire partagé, chacun en reçoit moins, à d'autres heures : son prix payé change, et son gain aussi. Ceux qui n'y gagnent pas assez
       partent, les plus perdants d'abord, et leur part revient aux autres. */
    let r; const net = v => v.prix === null ? -Infinity : r.par[v.cle] / 1000 * (v.haut[1] - v.prix) - v.gestion;
    for (;;) {
      r = partager(M, centrale, gardes, base.hiver); gardes = gardes.map(v => { const w = payer(M, centrale, v, base, r.heures[v.forme]); return { ...w, prix: fixer(w) }; });
      const perdants = !connu ? [] : gardes.filter(v => v.etat !== "accord" && net(v) < (fige(v) ? 0 : mini - 1)).sort((a, b) => net(a) - net(b)); if (!perdants.length) break;
      const partent = new Set(perdants.slice(0, Math.ceil(perdants.length / 2)));
      gardes = gardes.filter(v => !partent.has(v)); chers.push(...[...partent].map(v => ({ ...v, perdant: true })));
    }
    gardes = gardes.map(v => { const oui = v.etat === "accord" || v.prix === null, prix_haut = oui || donnes.acc !== undefined && !fige(v) ? v.prix : P.auPlusHaut(v, r.par[v.cle], base, mini), c = fige(v) && [fige(v).hiver, fige(v).ete], deux = c || P.saisons(v, v.prix); return { ...v, prix_haut, saisons: deux, saisons_haut: prix_haut === v.prix ? deux : P.saisons(v, prix_haut) }; });
    const compte = compter(M, centrale, gardes, r.par, bas, ecos, planchers), scenarios = P.compter(gardes, r.par, eco.part).map((s, i) => ({ ...s, gain: compte.euros.prod && compte.euros.prod[1 + i] }));
    return { quoi, frais, gardes, chers, laisses, nombre: gardes.length, total_kwh: r.total_kwh, autoconsommation: r.autoconsommation, par: r.par, duree: eco.duree, ecos, scenarios, ...compte };
  }

  /* Une vraie facture l'emporte sur le prix saisi à la main. Le prix qu'elle donne dépend de la centrale : il est pesé par son soleil. */
  function facturer(M, centrale, v, facture, base) {
    const s = facture && F.auSoleil(M, centrale, v, facture, base);
    return s ? Object.assign(v, { facture, paye: s.paye, parts: s.parts }) : v;
  }

  /* Sa vraie courbe l'emporte sur la consommation tapée et sur la courbe type de son activité. Son contrat resserre le prix supposé. */
  function mesurer(M, v, { courbe, contrat }) {
    if (courbe) Object.assign(v, { courbe, kwh_an: courbe.kwh_an, forme: M.ajouter(courbe.forme), source: MESURE });
    return contrat ? Object.assign(v, { signe: contrat }) : v;
  }

  /* Pose sur w ce que Florent sait de v, le voisin des données. f : rendu de lireFait. */
  function corriger(M, v, w, f) {
    if (f.nom) { w.nom = f.nom; w.mention_nom = "confirmée"; }
    if (f.kwh_an) { w.kwh_an = f.kwh_an; w.source = "confirmé par toi"; }
    if (f.paye) w.paye = f.paye;
    if (f.naf2 && f.naf2 !== v.naf2) { w.naf2 = f.naf2; w.secteur = secteur(f.naf2); }
    /* Seulement si la correction le fait changer de type : la préparation connaît le nombre de sites à l'adresse, pas l'app. « A » : mesuré par Enedis, donc plus de 36 kVA. */
    const type = x => M.forme(x.naf2, x.secteur, x.kwh_an, v.confiance === "A"); if (w.naf2 !== v.naf2 || w.kwh_an !== v.kwh_an) { const t = type(w); if (t !== type(v)) w.forme = t; }
    return mesurer(M, w, f);
  }
  /* Un voisin hors de toute centrale, avec ce que Florent sait de lui : pour les sites de toute une zone. fait : app.faits[v.cle]. */
  const connaitre = (M, v, fait) => corriger(M, v, { ...v, source: SOURCES[v.confiance] }, lireFait(fait));

  /* Le cercle choisi ne vaut plus si la centrale a bougé, ou si son périmètre est passé à 10 ou 20 km. */
  const cercleDe = (a, centrale) => a.cercle && !centrale.producteurs && !centrale.perimetre && Math.hypot(centrale.x - a.cercle.de[0], centrale.y - a.cercle.de[1]) < .01 ? a.cercle : null;
  /* La réponse de Florent ici, sinon un accord avec une autre centrale. Posé hors du cercle, il est trop loin, sauf s'il est déjà écarté. */
  const etatDe = (choix, ailleurs) => choix?.etat || (ailleurs.length ? "ailleurs" : "recruter"), dehorsDe = reponse => ["recruter", "accord"].includes(reponse) ? "loin" : reponse;
  /* L'état qu'un voisin aurait dans « calculer », sans rien calculer : cle => état. null : il n'est plus dans cette boucle. "" : c'est un producteur, il y est.
     « prix » et « optimum » demandent le calcul : ici, ces voisins restent « recruter ». Sans seule.voisins (centrale d'une autre zone), seules les réponses de Florent comptent. */
  function etats(seule, affinage, engages = {}) {
    const a = lireAffinage(affinage), b = affinage?.boucle, producteurs = b?.producteurs?.length > 1 ? b.producteurs : null, ids = new Set((producteurs || [seule]).map(p => p.id)), { voisins } = producteurs ? b : seule;
    const portee = voisins && new Set((cercleDe(a, { ...seule, producteurs }) || { voisins }).voisins.map(([cle]) => cle)), ici = cle => !portee || portee.has(cle);
    return cle => {
      if (ids.has(cle)) return ""; const x = a.ajoutes[cle]; if (x) return seule.poses?.[cle] && !ici(cle) ? dehorsDe(x.etat || "recruter") : x.etat || "recruter";
      return ici(cle) ? etatDe(a.choix[cle], (engages[cle] || []).filter(id => !ids.has(id))) : null;
    };
  }

  /* detail à false : sans l'ordre de recrutement, le seul calcul long. Suffit pour la liste et la carte.
     engages : un voisin d'accord avec une autre centrale sort du calcul, sauf si Florent a noté autre chose ici.
     affinage.boucle : les autres producteurs du projet (voir boucle.js). Tout se calcule alors sur leurs productions réunies, rendues dans « centrale ». */
  function calculer(M, seule, par, faits, affinage, base, detail = true, engages = {}) {
    const su = affinage?.bp; let centrale = B.assembler(M, seule, affinage?.boucle); const a = lireAffinage(affinage), avant = depart(centrale, par), boucle = !!centrale.producteurs, dansBoucle = id => id === centrale.id || boucle && centrale.producteurs.some(p => p.id === id);
    const cercle = cercleDe(a, centrale);
    const voisins = (cercle ? depart({ ...centrale, voisins: cercle.voisins }, par) : avant).map(v => {
      const f = lireFait(faits?.[v.cle]), ailleurs = (engages[v.cle] || []).filter(id => !dansBoucle(id));
      const w = { ...v, ailleurs, etat: etatDe(a.choix[v.cle], ailleurs), depart: { kwh_an: v.kwh_an, nom: v.nom, naf2: v.naf2 }, corrige: Object.keys(f).length > 0 };
      if (boucle) w.dans_boucle = (engages[v.cle] || []).filter(id => id !== centrale.id && dansBoucle(id));
      return facturer(M, centrale, corriger(M, v, w, f), f.facture, base);
    });
    /* Posé sur la photo, il suit la même règle que les autres : dans le cercle, ou hors du calcul. Sans lieu, il compte, distance non vérifiée. */
    const dansCercle = new Map((cercle || centrale).voisins), situer = (cle, reponse) => {
      const p = centrale.poses?.[cle]; if (!p) return { distance_m: null, etat: reponse }; const pose = a.ajoutes[cle].pose === 1, la = { x: p.x, y: p.y, jusqua: p.jusqua, pose, ...(pose && { precision: "numéro" }) }; if (dansCercle.has(cle)) return { ...la, distance_m: dansCercle.get(cle), etat: reponse };
      return { ...la, distance_m: Math.round(Math.min(...(centrale.producteurs || [centrale]).map(q => Math.hypot(p.x - q.x, p.y - q.y))) * 1000), etat: dehorsDe(reponse), reponse };
    };
    for (const [cle, x] of Object.entries(a.ajoutes)) voisins.push(facturer(M, centrale, mesurer(M, { cle, nom: x.nom, mention_nom: K.anonyme(x.nom) ? "à trouver" : "confirmée", adresse: "", commune: "", naf2: x.naf2, secteur: secteur(x.naf2), kwh_an: x.kwh_an, paye: x.paye, forme: M.forme(x.naf2, secteur(x.naf2), x.kwh_an), confiance: "C", source: "ajouté par toi", ...situer(cle, x.etat || "recruter"), ajoute: true, ailleurs: [], candidats: [], lieux: [] }, x), x.facture, base));
    const dedans = voisins.filter(v => v.etat === "recruter" || v.etat === "accord"); centrale = B.peser(M, centrale, dedans, a.prix);
    const juge = (l, donnes, centre = centrale) => {
      const cas = P.cas(centre, donnes.complement).map(q => bilan(M, centre, l, base, donnes, q, su)), min_prod = donnes.min_prod ?? base.min_prod ?? 0, verdict = P.juger(cas, min_prod), proprietaires = cas[0].producteurs && B.parProprietaire(cas[0].producteurs);
      return { cas, proprietaires, verdict: verdict === "interessant" && proprietaires && B.perdants(proprietaires, min_prod).length ? "creuser" : verdict };      // personne ne signe sans y gagner
    };
    const { cas, verdict: premier, proprietaires } = juge(dedans, { ...a.prix, convenus: a.convenus, ...(a.optimum ? { optimum: a.optimum } : {}) }), r = cas[0], cles = new Map(r.gardes.map(v => [v.cle, v]));      // le cas montré est le plus prudent
    const rangs = !detail ? [] : ordonner(M, centrale, r.gardes.map(v => ({ cle: v.cle, forme: v.forme, kwh_an: v.kwh_an, accord: v.etat === "accord", confiance: v.courbe || v.source === "confirmé par toi" ? "A" : v.confiance })))
      .map(o => { const v = cles.get(o.cle), kwh = r.par[o.cle]; return { ...v, ...o, part: r.total_kwh ? o.cumul_kwh / r.total_kwh : 0, recu_kwh: kwh, couverture: v.kwh_an ? kwh / v.kwh_an : 0, economie: v.prix === null ? null : v.haut.map(h => kwh / 1000 * (h - v.prix) - v.gestion) }; });
    const tous = detail && partager(M, centrale, dedans), d = centrale.depart ? juge(depart(centrale.depart, par), {}, centrale.depart) : juge(avant, {}, B.peser(M, centrale, avant, {})), change = Object.keys(centrale.origines || {}), touche = voisins.some(v => v.corrige || v.ajoute || !["recruter", "ailleurs"].includes(v.etat)) || Object.keys(a.prix).some(k => !SEUILS.includes(k)) || !!cercle || !!a.optimum || Object.keys(a.convenus).length > 0, connus = new Set(voisins.map(v => v.cle)), sortis = Object.entries(a.choix).filter(([k]) => !connus.has(k));
    /* Prix de vente inconnu : si même le plus bas ne suffit pas, il n'y a rien à demander. */
    const petite = !boucle && premier === "creuser" && !r.euros.prod && a.prix.vente === undefined && calculer(M, seule, par, faits, { ...affinage, prix: { ...a.prix, vente: PRIX_MIN } }, base, false, engages).verdict === "non";
    /* Un contrat que la loi arrête peut-être : son bon prix d'avant ne ferme pas la porte, sauf si même le plus bas n'y suffit pas. */
    const mienne = p => p.id === seule.id, dit = p => mienne(p) ? a.prix.vente : p.reglages.vente, chers = premier !== "non" ? [] : (boucle ? centrale.producteurs : [centrale]).filter(p => p.vieux && dit(p) > PRIX_MIN);
    const baisses = Object.fromEntries(chers.filter(p => !mienne(p)).map(p => [p.id, { ...p.reglages, vente: PRIX_MIN }]));
    const douteux = chers.length > 0 && calculer(M, seule, par, faits, { ...affinage, prix: chers.some(mienne) ? { ...a.prix, vente: PRIX_MIN } : a.prix, ...(boucle ? { boucle: { ...affinage.boucle, reglages: { ...affinage.boucle.reglages, ...baisses } } } : {}) }, base, false, engages).verdict !== "non", verdict = petite ? "non" : douteux ? "creuser" : premier;
    const petites = P.petites(centrale, base.accise_max_kw);
    return {
      centrale, ...(boucle ? { producteurs: r.producteurs, proprietaires } : {}),
      optimum: a.optimum || null, cercle, cercle_perdu: !!a.cercle && !cercle && !boucle && !centrale.perimetre, total_kwh: r.total_kwh, autoconsommation: r.autoconsommation, euros: r.euros, scenarios: r.scenarios, duree: r.duree, minimums: { voisin: a.prix.min_voisin ?? base.min_voisin ?? 0, prod: a.prix.min_prod ?? base.min_prod ?? 0 }, verdict, petite, douteux, estime: cas.some(x => x.gardes.some(K.suppose)), cas, taxe: petites === 1 ? "evitee" : petites ? "partie" : base.accise_max_kw || !P.petites(centrale, base.accise_seuil_kw ?? Infinity) ? null : "due", plancher: r.plancher, frais: r.frais, prix_donnes: a.prix, rangs, gardes: r.gardes, nombre: r.nombre,
      potentiel: tous && { kwh: tous.total_kwh, nombre: dedans.length },      // sans tenir compte des prix
      si_garde: r.gardes.every(v => v.etat === "accord") && cas[1]?.nombre > r.nombre ? { nombre: cas[1].nombre, kwh: cas[1].total_kwh } : null,      // sans le complément, personne d'autre que les accords ; avec, du monde : à dire, sans le compter
      hors: [...r.chers.map(v => ({ ...v, etat: "prix" })), ...r.laisses.map(v => ({ ...v, etat: "optimum" })), ...voisins.filter(v => !dedans.includes(v)).map(v => { const contrat = T.probable(M, centrale, v, base); return { ...v, contrat, accise: P.accise(centrale, base, contrat)[1] }; })], depart: { total_kwh: d.cas[0].total_kwh, euros: d.cas[0].euros, verdict: d.verdict },
      confirmes: voisins.filter(v => v.corrige || v.ajoute).length, accords: dedans.filter(v => v.etat === "accord").length,
      a_effacer: touche || change.length > 0, corrige: touche || change.length > 0 || voisins.some(v => v.etat === "ailleurs"),
      affine: touche || change.some(k => k !== "position") || voisins.some(v => v.etat === "ailleurs"),      // autre chose que sa place
      disparus: sortis.filter(([k]) => !par[k]).map(([, v]) => v.qui || "voisin sans nom"),
      eloignes: sortis.filter(([k]) => par[k]).map(([k, v]) => { const km = Math.hypot(par[k].x - centrale.x, par[k].y - centrale.y); return { nom: v.qui || "voisin sans nom", km: Number.isFinite(km) ? km : null }; }),      // hors du périmètre retenu
    };
  }

  /* Combien de « oui » suffisent pour que le producteur ait son minimum, avec ces seuls voisins : ceux déjà donnés, puis ceux qui lui rapportent le plus.
     Le cas prudent d'abord, le complément gardé ensuite. null : même tous d'accord, il ne l'a pas, ou son prix de vente est inconnu. */
  function suffisent(M, centrale, e) {
    centrale = e.centrale || centrale; const mini = e.minimums.prod, assez = g => K.assez(g, mini), sur = l => l.map(v => ({ ...v, etat: "accord", prix_haut: v.prix }));
    const essayer = (x, qui) => { const r = partager(M, centrale, qui); return { total_kwh: r.total_kwh, prod: compter(M, centrale, sur(qui), r.par, x.plancher, x.ecos, x.producteurs?.map(p => p.plancher)).euros.prod?.[1] ?? 0 }; };
    const i = e.cas.findIndex(x => x.euros.prod && assez(essayer(x, x.gardes).prod)), x = e.cas[i]; if (!x) return null;
    const rapporte = v => x.par[v.cle] * (v.prix - x.plancher[1]), oui = x.gardes.filter(v => v.etat === "accord"), reste = x.gardes.filter(v => v.etat !== "accord").sort((a, b) => rapporte(b) - rapporte(a));
    for (let n = 0; n <= reste.length; n++) {
      const qui = [...oui, ...reste.slice(0, n)], r = essayer(x, qui);
      if (assez(r.prod)) return { cas: i, quoi: x.quoi, nombre: qui.length, accords: oui.length, manque: n, qui, ...r, seuls: n === 1 ? reste.filter(v => assez(essayer(x, [...oui, v]).prod)) : [] };      // seuls : chacun d'eux suffirait, sans les autres
    }
    return null;
  }

  /* Le prix de vente actuel, en €/MWh, sous lequel la centrale devient intéressante. null : aucun prix n'y suffit, ou il ne compte pas. */
  function bascule(M, centrale, par, faits, affinage, base, engages, assez = v => v === "interessant") {
    const a = lireAffinage(affinage); if (affinage?.boucle || centrale.plancher.complement && a.prix.complement === 1) return null;
    const gagne = vente => assez(calculer(M, centrale, par, faits, { ...affinage, prix: { ...a.prix, vente } }, base, false, engages).verdict);
    let bas = PRIX_MIN, haut = PRIX.vente; if (!gagne(bas)) return null;
    while (haut - bas > 1) { const m = Math.floor((bas + haut) / 2); gagne(m) ? bas = m : haut = m; }
    return bas;
  }
  /* bon : intéressante jusqu'à ce prix. possible : à creuser jusqu'à celui-ci. */
  const seuils = (M, centrale, par, faits, affinage, base, engages) => { const jusque = assez => bascule(M, centrale, par, faits, affinage, base, engages, assez), bon = jusque(), possible = jusque(v => v !== "non"); return { bon, possible: possible === null ? bon : Math.max(bon ?? 0, possible) }; };
  /* Ce que le producteur toucherait au mieux, par an : son prix de vente au plus bas, tous les voisins d'accord, avant les frais fixes. */
  function mieux(M, centrale, par, faits, affinage, base, engages) {
    const a = lireAffinage(affinage), e = calculer(M, centrale, par, faits, { ...affinage, prix: { ...a.prix, vente: PRIX_MIN, frais_an: 0 } }, base, false, engages);
    return { frais: a.prix.frais_an ?? base.frais_an[1], gain: e.euros.prod?.[2] ?? 0 };
  }

  function phrase({ centrale: c, euros: { prod }, verdict: v, rangs, hors = [], cas = [], prix_donnes = {}, producteurs, proprietaires = [], minimums = {}, petite, douteux }) {
    const mini = minimums.prod || 0, assez = g => K.assez(g, mini), garde = cas[1]?.euros.prod, inconnus = (producteurs || []).filter(p => !p.plancher), [perd] = rangs.length && prod ? B.perdants(proprietaires, mini).sort((a, b) => a.euros[1] - b.euros[1]) : [];
    if (c?.crete_inconnue) return "À creuser : demande au producteur sa puissance crête, le registre ne donne que le raccordement.";
    const vieille = v === "creuser" && !petite && (rangs.length || douteux) && K.ancienne(c);
    if (vieille) return `À creuser : demande ${producteurs ? `à ${vieille.titre}` : "au producteur"} si son contrat date de 2006 ou de 2010.`;
    if (inconnus.length) return `À creuser : demande son prix de vente à ${inconnus.map(p => p.nom).join(", ")}, il n'est dans aucun barème.`;
    if (perd && assez(prod[1])) return perd.euros[1] < -.5 ? `À creuser : ${perd.nom} y perdrait environ ${K.euro(perd.euros[1]).replace("−", "")} par an.` : `À creuser : ${perd.nom} n'y gagnerait ${mini ? "pas assez" : "rien"}.`;
    if (petite && rangs.length) return "Pas intéressant : trop peu d'énergie, quel que soit son prix de vente.";
    if (!prod && rangs.length) return "À creuser : demande au producteur son prix de vente, il n'est dans aucun barème.";
    if (v === "creuser" && !assez(prod[2]) && garde) return "À creuser : le producteur n'y gagne assez que s'il garde son complément de rémunération.";
    if (!rangs.length && hors.some(h => h.etat === "prix") && hors.every(h => h.etat !== "prix" || h.perdant)) return "Pas intéressant : aucun voisin n'y gagnerait assez, une fois ses frais payés.";
    if (!rangs.length) return hors.some(h => h.etat === "prix") ? prix_donnes.acc !== undefined ? "Pas intéressant : à ton prix commun, aucun voisin n'y gagnerait assez." : "Pas intéressant : le contrat du producteur paie trop bien, aucun voisin n'y gagnerait assez." : "Aucun voisin retenu : il n'y a rien à partager.";
    return v === "interessant" ? `Intéressant : ${producteurs ? "les producteurs gagneraient ensemble" : "le producteur gagnerait"} environ ${K.euro(prod[1]).replace("+", "")} par an avec ces voisins.`
      : v === "creuser" ? "À creuser : le producteur n'y gagne assez que si presque tous les voisins disent oui, à un bon prix."
      : `Pas intéressant : aux prix estimés, même si tous disaient oui, le producteur ${prod[2] > 0 ? "gagnerait trop peu" : "n'y gagnerait rien"}.`;
  }

  /* seuil : nombre de voisins pour atteindre 80 % du potentiel. Un petit voisin reste visible s'il aide à l'atteindre ou si Florent y a touché. */
  function decouper(rangs, replie) {
    const seuil = rangs.findIndex(r => r.part >= .8) + 1, visible = (r, i) => i < seuil || r.kwh_an >= replie || r.corrige || r.ajoute || r.etat === "accord";
    return { seuil, grands: rangs.filter(visible), petits: rangs.filter((r, i) => !visible(r, i)) };
  }

  /* Ce que la centrale perd si un voisin s'en va sans être remplacé, à partir du seuil. On ne perd jamais plus que ce qu'il reçoit : les autres ne sont pas recalculés. */
  function dependance(M, seule, { rangs, total_kwh, centrale = seule }, seuil) {
    if (!total_kwh) return [];
    return rangs.filter(r => r.recu_kwh >= seuil * total_kwh * .999).map(r => { const perte_kwh = total_kwh - M.partage(centrale, rangs.filter(x => x !== r)).total_kwh; return { ...r, perte_kwh, part: perte_kwh / total_kwh }; })
      .filter(r => r.part >= seuil).sort((a, b) => b.part - a.part);
  }

  /* La centrale telle que Florent la voit, pour Claude et les messages. */
  const vue = (c, e, portee, fragiles = []) => ({ ...c, ...(e.producteurs ? { kwh_an: e.centrale.kwh_an, dedie_kwh: e.centrale.dedie_kwh, dedie_kw: undefined, producteurs: e.producteurs, proprietaires: e.proprietaires } : {}), fragiles, petite: e.petite, taxe: e.taxe, base_kwh: c.partage_kwh, potentiel: e.potentiel, trop: e.hors.filter(v => v.etat === "prix").sort((a, b) => b.kwh_an - a.kwh_an).slice(0, 5), partage_kwh: e.total_kwh, autoconsommation: e.autoconsommation, nb_consommateurs: e.nombre, euros: e.euros, duree: e.duree, commission: e.cas[0].ecos[0].commission, cas: e.cas.map(({ quoi, total_kwh, euros, nombre }) => ({ quoi, total_kwh, euros, nombre })), prix_plancher: e.plancher, frais: e.frais, exclus: e.hors.filter(v => !["prix", "optimum", "loin"].includes(v.etat)).length, loin: e.hors.filter(v => v.etat === "loin").length, laisses: e.hors.filter(v => v.etat === "optimum").length, optimum: e.optimum, chers: e.hors.filter(v => v.etat === "prix").length, rangs: e.rangs.slice(0, 10).map(r => ({ ...r, autres: Math.max(0, (portee?.get(r.cle) || 0) - (c.voisins.some(([k]) => k === r.cle) ? 1 : 0)) })), depart: e.depart, corrige: e.corrige, prix_donnes: e.prix_donnes });

  return { accorder, phrase, suffisent, SEUILS, bascule, seuils, mieux, decouper, vue, ACTIVITES, activite, secteur, lireNombre, lirePrix, PRIX_MIN, lireFait, lireAffinage, partager, payer, repartir, compter, apport, ecart, connaitre, calculer, dependance, ligne, ligneValide, depuisLignes, supprimer, engagements, accords, poses, dehors, consommations, perdus, averifier, etats, ETATS, PRIX, MAX_MWH };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./prix.js"), require("./facture.js"), require("./contrat.js"), require("./courbe.js"), require("./projets.js"), require("./boucle.js"), require("./finance.js")] : [Calculs, Prix, Facture, Contrat, Courbe, Projets, Boucle, Finance]));
if (typeof module !== "undefined") module.exports = Affinage;
