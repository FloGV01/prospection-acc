/* Ce que Florent sait mieux que l'estimation. Testé par tests/test_affinage.py.
   Les faits (consommation, nom, activité) valent pour toutes les centrales ; les choix, ajouts et prix pour une seule.
   L'estimation de départ n'est jamais modifiée : on pose les corrections par-dessus, à chaque calcul. */
const Affinage = ((K, P, F, T, Cb, J, B) => {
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
  function lireAffinage(a) {
    a = objet(a); const cercle = lireCercle(a.cercle), optimum = lireOptimum(a.optimum);
    const garder = (o, lire) => Object.fromEntries(Object.entries(objet(o)).map(([k, v]) => [k, lire(objet(v))]).filter(([, v]) => v));
    return {
      choix: garder(a.choix, v => ETATS.includes(v.etat) && v.etat !== "recruter" ? net({ etat: v.etat, qui: nom(v.qui), commun: v.etat === "retire" && ["accord", "refus"].includes(v.commun) ? v.commun : undefined }) : null),
      ajoutes: garder(a.ajoutes, v => { const r = net({ nom: nom(v.nom), kwh_an: energie(v.kwh_an), naf2: code(v.naf2), paye: paye(v.paye), de: /^[0-9a-f]{12}$/.test(v.de) ? v.de : undefined, ...appris(v) }); return r.nom && r.kwh_an && r.naf2 ? { ...r, ...(ETATS.includes(v.etat) ? { etat: v.etat } : {}) } : null; }),
      prix: Object.fromEntries(Object.entries(objet(a.prix)).filter(([k, v]) => PRIX[k] && typeof v === "number" && v >= 0 && v <= PRIX[k])),
      ...(cercle ? { cercle } : {}), ...(optimum ? { optimum } : {}),
    };
  }

  /* Il a dit oui, même si la version de travail l'écarte : des projets comptent sur lui. */
  const ditOui = v => v.etat === "accord" || v.commun === "accord";

  /* Une ligne de la base par correction : f_<voisin>_<champ>, c_<centrale>_<voisin>, a_<centrale>_<ajout>, p_<centrale>_<prix>, g_<centrale>_<champ>, n_<centrale ajoutée>, s_v_<voisin> et s_c_<centrale> pour les appels, q_<voisin>_ecartes et q_<voisin>_passe pour la séance de noms, b_<centrale ou tous>_<réglage> pour le business plan, z_<intercommunalité>_demande pour une étude demandée depuis la carte de France.
     Un projet a ses propres lignes : j_<projet>_<champ>, e_<projet>_<centrale> pour chaque producteur ajouté à la boucle, et c_, p_, b_ avec son identifiant à la place de la centrale. */
  const ligne = { fait: (cle, champ) => `f_${cle}_${champ}`, choix: (centrale, cle) => `c_${centrale}_${cle}`, ajout: (centrale, cle) => `a_${centrale}_${cle}`, prix: (centrale, quoi) => `p_${centrale}_${quoi}`, cercle: portee => `o_${portee}_cercle`, optimum: portee => `o_${portee}_optimum`, implantation: (centrale, champ) => `g_${centrale}_${champ}`, nouvelle: centrale => `n_${centrale}`, suivi: id => `s_${id}`, question: (cle, champ) => `q_${cle}_${champ}`, bp: (portee, quoi) => `b_${portee}_${quoi}` };
  /* Les clés finissent dans des attributs HTML : rien d'autre que des lettres et des chiffres. */
  const FORME = /^(?:o_[A-Za-z0-9]+_(?:cercle|optimum)|q_[A-Za-z0-9]+_(?:ecartes|passe)|f_[A-Za-z0-9]+_(?:kwh_an|nom|naf2|paye|facture|courbe|contrat)|[ca]_[A-Za-z0-9]+_[A-Za-z0-9]+|p_[A-Za-z0-9]+_(?:vente|acc|frais_an|complement|min_voisin|min_prod)|g_[A-Za-z0-9]+_(?:position|kw|kwh_an|date_service|contrat|perimetre|courbe)|n_N[A-Za-z0-9]{8}|b_[A-Za-z0-9]+_[a-z0-9_]+|s_[vc]_[A-Za-z0-9]+|z_\d{9}_demande|e_P[A-Za-z0-9]{8}_[A-Za-z0-9]+|j_P[A-Za-z0-9]{8}_(?:nom|centrale|zone|etape|note|archive|repere))$/;
  const ligneValide = (id, d) => FORME.test(id) && d.valeur !== undefined;
  function depuisLignes(lignes) {
    const faits = {}, affinages = {}, implantations = {}, nouvelles = {}, suivis = {}, bp = {}, bruts = {}, questions = {}, demandes = {};
    for (const [id, d] of Object.entries(lignes)) if (d.valeur !== null) {
      const [sorte, portee, ...reste] = id.split("_"), quoi = reste.join("_");
      /* Un projet ne se mélange jamais à la version de travail de sa centrale. */
      if (J.estProjet(portee) && "jcpboe".includes(sorte)) { const p = bruts[portee] ??= { choix: {}, prix: {}, bp: {}, producteurs: {} }; (sorte === "j" || sorte === "o" ? p : p[{ c: "choix", p: "prix", b: "bp", e: "producteurs" }[sorte]])[quoi] = d.valeur; }
      else if (sorte === "e") continue;
      else if (sorte === "o") (affinages[portee] ??= { choix: {}, ajoutes: {}, prix: {} })[quoi] = d.valeur;
      else if (sorte === "f") (faits[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "q") (questions[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "z") demandes[portee] = d.valeur;
      else if (sorte === "n") nouvelles[portee] = d.valeur;
      else if (sorte === "s") suivis[`${portee}_${quoi}`] = d.valeur;
      else if (sorte === "b") (bp[portee] ??= {})[quoi] = d.valeur;
      else if (sorte === "g") (implantations[portee] ??= {})[quoi] = d.valeur;
      else ((affinages[portee] ??= { choix: {}, ajoutes: {}, prix: {} })[{ c: "choix", a: "ajoutes", p: "prix" }[sorte]])[quoi] = d.valeur;
    }
    const projets = Object.fromEntries(Object.entries(bruts).map(([id, p]) => [id, J.lire(p)]).filter(([, p]) => p));
    return { faits, affinages, implantations, nouvelles, suivis, bp, projets, questions, demandes };
  }

  /* Une centrale ajoutée à la main part avec toutes ses corrections. remet : de quoi annuler. */
  function supprimer(lignes, centrale) {
    const siennes = Object.entries(lignes).filter(([id, d]) => (id === ligne.suivi("c_" + centrale) || /^[ngcapbo]_/.test(id) && id.split("_")[1] === centrale) && d.valeur !== null);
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
  const accords = affinages => Object.fromEntries(Object.entries(affinages).map(([id, a]) => [id, Object.entries(lireAffinage(a).choix).filter(([, v]) => ditOui(v)).map(([cle]) => cle).sort()]).filter(([, l]) => l.length));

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
    const large = lignes[ligne.implantation(id, "perimetre")], dates = [lignes[ligne.implantation(id, "position")], large?.valeur === 20 ? null : large].filter(Boolean).map(l => String(l.le)); if (!dates.length) return [];
    const depuis = dates.sort().at(-1);
    return Object.entries(lignes).filter(([k, d]) => k.startsWith(`a_${id}_`) && d.valeur && String(d.le) < depuis).map(([, d]) => nom(d.valeur.nom) || "voisin sans nom");
  }

  const MESURE = "mesuré sur sa courbe", SOURCES = { A: "mesuré", B: "relevé sur un DPE", C: "estimé", D: "estimé" };

  const depart = (centrale, par) => centrale.voisins.filter(([cle]) => par[cle]).map(([cle, d]) => ({ ...par[cle], distance_m: d, etat: "recruter", source: SOURCES[par[cle].confiance] }));

  /* Un curseur de prix redemande sans cesse le même partage : on garde les derniers. */
  const memoires = new WeakMap();
  function partager(M, centrale, voisins) {
    let m = memoires.get(M); if (!m) memoires.set(M, m = new Map());
    const k = `${centrale.id}|${centrale.production}|${centrale.kwh_an}` + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 1500) m.clear(); m.set(k, r = M.partage(centrale, voisins)); } return r;
  }

  const boucles = new WeakMap();
  function repartir(M, centrale, voisins) {
    let m = boucles.get(M); if (!m) boucles.set(M, m = new Map());
    const k = centrale.production + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 300) m.clear(); m.set(k, r = M.partageBoucle(centrale.producteurs, voisins)); } return r;
  }
  /* Ce que gagnent le producteur et les voisins. Dans une boucle, chaque producteur compte avec son propre prix de vente. */
  function compter(M, centrale, voisins, par, bas, frais, planchers) {
    const euros = P.euros(voisins, par, bas, frais); if (!centrale.producteurs) return { euros, plancher: bas };
    const x = B.compter(centrale, voisins, repartir(M, centrale, voisins), planchers, frais); return { euros: { ...euros, prod: x.prod }, plancher: x.plancher, producteurs: x.producteurs };
  }

  /* L'ordre de recrutement est le calcul le plus long : à 20 km, une demi-seconde. */
  const ordres = new WeakMap();
  function ordonner(M, centrale, voisins) {
    let m = ordres.get(M); if (!m) ordres.set(M, m = new Map());
    const k = `${centrale.production}|${centrale.kwh_an}` + voisins.map(v => `|${v.cle}:${v.kwh_an}:${v.forme}:${v.accord ? 1 : 0}${v.confiance}`).join(""); let r = m.get(k);
    if (!r) { if (m.size > 60) m.clear(); m.set(k, r = M.ordre(centrale, voisins)); } return r;
  }

  /* Ce que perd le résumé d'une courbe : l'écart sur l'énergie partagée avec ce voisin seul, face à la courbe entière. */
  function ecart(M, centrale, etude, resume) {
    if (!M.annee) return null;      // sans l'année du calcul, rien à comparer : ne pas dire 0
    const seul = forme => M.partage(centrale, [{ cle: "x", forme, kwh_an: resume.kwh_an }]).total_kwh, vrai = seul(M.poser(Cb.aligner(etude, M.annee)));
    return vrai ? Math.min(1, Math.abs(seul(M.ajouter(resume.forme)) / vrai - 1)) : 0;
  }

  /* Un des cas de prix : qui y gagne assez pour être recruté, à quel prix, et ce que chacun y gagne.
     Un accord déjà donné reste compté, même s'il ne laisse plus de marge au producteur.
     donnes.optimum : le groupe et les prix pris dans la recherche de l'optimum ; un prix commun tapé ensuite l'emporte. */
  function bilan(M, centrale, voisins, base, donnes, quoi) {
    const bas = P.plancher(centrale, base, donnes.vente, quoi === "garde"), planchers = centrale.producteurs && P.planchers(centrale, base, quoi === "garde"), frais = donnes.frais_an === undefined ? base.frais_an : [donnes.frais_an, donnes.frais_an, donnes.frais_an], chers = [], laisses = [], pris = donnes.optimum?.voisins; let gardes = [];
    for (const v of voisins) {
      const contrat = T.probable(M, centrale, v, base), accise = P.accise(centrale, base, contrat)[1], haut = P.plafond(centrale, base, contrat, v.paye), voulu = pris?.[v.cle];
      if (pris && v.etat !== "accord" && !voulu && (voulu === 0 || !v.ajoute)) { laisses.push({ ...v, contrat, haut, prix: null, accise }); continue; }
      let prix = voulu && donnes.acc === undefined ? voulu <= haut[1] || v.etat === "accord" ? voulu : null : P.proposer(haut, bas, base, donnes.acc);
      if (prix === null && v.etat === "accord" && (bas || donnes.acc !== undefined)) prix = donnes.acc ?? haut[1] * (1 - base.gain_voisin);
      (prix === null && (bas || donnes.acc !== undefined) ? chers : gardes).push({ ...v, contrat, haut, prix, accise, gestion: P.gestion(T.taille(v, base) * 1000, base) * P.foyers(v, base) });
    }
    /* La gestion ferait perdre certains voisins : on ne les démarche pas. Les plus perdants partent d'abord, leur part revient aux autres. */
    let r = partager(M, centrale, gardes); const net = v => r.par[v.cle] / 1000 * (v.haut[1] - v.prix) - v.gestion;
    for (;;) {
      const perdants = gardes.filter(v => v.etat !== "accord" && v.prix !== null && net(v) < 0).sort((a, b) => net(a) - net(b)); if (!perdants.length) break;
      const partent = new Set(perdants.slice(0, Math.ceil(perdants.length / 2)));
      gardes = gardes.filter(v => !partent.has(v)); chers.push(...[...partent].map(v => ({ ...v, perdant: true }))); r = partager(M, centrale, gardes);
    }
    return { quoi, frais, gardes, chers, laisses, nombre: gardes.length, total_kwh: r.total_kwh, autoconsommation: r.autoconsommation, par: r.par, ...compter(M, centrale, gardes, r.par, bas, frais, planchers) };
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

  /* detail à false : sans l'ordre de recrutement, le seul calcul long. Suffit pour la liste et la carte.
     engages : un voisin d'accord avec une autre centrale sort du calcul, sauf si Florent a noté autre chose ici.
     affinage.boucle : les autres producteurs du projet (voir boucle.js). Tout se calcule alors sur leurs productions réunies, rendues dans « centrale ». */
  function calculer(M, seule, par, faits, affinage, base, detail = true, engages = {}) {
    let centrale = B.assembler(M, seule, affinage?.boucle); const a = lireAffinage(affinage), avant = depart(centrale, par), boucle = !!centrale.producteurs, dansBoucle = id => id === centrale.id || boucle && centrale.producteurs.some(p => p.id === id);
    /* Le cercle choisi ne vaut plus si la centrale a bougé, ou si son périmètre est passé à 10 ou 20 km. */
    const cercle = a.cercle && !boucle && !centrale.perimetre && Math.hypot(centrale.x - a.cercle.de[0], centrale.y - a.cercle.de[1]) < .01 ? a.cercle : null;
    const voisins = (cercle ? depart({ ...centrale, voisins: cercle.voisins }, par) : avant).map(v => {
      const f = lireFait(faits?.[v.cle]), ailleurs = (engages[v.cle] || []).filter(id => !dansBoucle(id));
      const w = { ...v, ailleurs, etat: a.choix[v.cle]?.etat || (ailleurs.length ? "ailleurs" : "recruter"), depart: { kwh_an: v.kwh_an, nom: v.nom, naf2: v.naf2 }, corrige: Object.keys(f).length > 0 };
      if (boucle) w.dans_boucle = (engages[v.cle] || []).filter(id => id !== centrale.id && dansBoucle(id));
      if (f.nom) { w.nom = f.nom; w.mention_nom = "confirmée"; }
      if (f.kwh_an) { w.kwh_an = f.kwh_an; w.source = "confirmé par toi"; }
      if (f.paye) w.paye = f.paye;
      if (f.naf2 && f.naf2 !== v.naf2) { w.naf2 = f.naf2; w.secteur = secteur(f.naf2); w.forme = M.forme(f.naf2, w.secteur, w.kwh_an, v.confiance === "A"); }      // « A » : mesuré par Enedis, donc plus de 36 kVA
      return facturer(M, centrale, mesurer(M, w, f), f.facture, base);
    });
    for (const [cle, x] of Object.entries(a.ajoutes)) voisins.push(facturer(M, centrale, mesurer(M, { cle, nom: x.nom, mention_nom: "confirmée", adresse: "", commune: "", naf2: x.naf2, secteur: secteur(x.naf2), kwh_an: x.kwh_an, paye: x.paye, forme: M.forme(x.naf2, secteur(x.naf2), x.kwh_an), confiance: "C", source: "ajouté par toi", distance_m: null, ajoute: true, ailleurs: [], etat: x.etat || "recruter", candidats: [], lieux: [] }, x), x.facture, base));
    const dedans = voisins.filter(v => v.etat === "recruter" || v.etat === "accord"); centrale = B.peser(M, centrale, dedans, a.prix);
    const juge = (l, donnes, centre = centrale) => {
      const cas = P.cas(centre, donnes.complement).map(q => bilan(M, centre, l, base, donnes, q)), verdict = P.juger(cas), proprietaires = cas[0].producteurs && B.parProprietaire(cas[0].producteurs);
      return { cas, proprietaires, verdict: verdict === "interessant" && proprietaires && B.perdants(proprietaires).length ? "creuser" : verdict };      // personne ne signe pour y perdre
    };
    const { cas, verdict, proprietaires } = juge(dedans, a.optimum ? { ...a.prix, optimum: a.optimum } : a.prix), r = cas[0], cles = new Map(r.gardes.map(v => [v.cle, v]));      // le cas montré est le plus prudent
    const rangs = !detail ? [] : ordonner(M, centrale, r.gardes.map(v => ({ cle: v.cle, forme: v.forme, kwh_an: v.kwh_an, accord: v.etat === "accord", confiance: v.courbe || v.source === "confirmé par toi" ? "A" : v.confiance })))
      .map(o => { const v = cles.get(o.cle), kwh = r.par[o.cle]; return { ...v, ...o, part: r.total_kwh ? o.cumul_kwh / r.total_kwh : 0, recu_kwh: kwh, couverture: v.kwh_an ? kwh / v.kwh_an : 0, economie: v.prix === null ? null : v.haut.map(h => kwh / 1000 * (h - v.prix) - v.gestion) }; });
    const tous = detail && partager(M, centrale, dedans), d = centrale.depart ? juge(depart(centrale.depart, par), {}, centrale.depart) : juge(avant, {}, B.peser(M, centrale, avant, {})), change = Object.keys(centrale.origines || {}), touche = voisins.some(v => v.corrige || v.ajoute || !["recruter", "ailleurs"].includes(v.etat)) || Object.keys(a.prix).some(k => !SEUILS.includes(k)) || !!cercle || !!a.optimum, connus = new Set(voisins.map(v => v.cle)), sortis = Object.entries(a.choix).filter(([k]) => !connus.has(k));
    const petites = P.petites(centrale, base.accise_max_kw);
    return {
      centrale, ...(boucle ? { producteurs: r.producteurs, proprietaires } : {}),
      optimum: a.optimum || null, cercle, cercle_perdu: !!a.cercle && !cercle && !boucle && !centrale.perimetre, total_kwh: r.total_kwh, autoconsommation: r.autoconsommation, euros: r.euros, verdict, cas, taxe: petites === 1 ? "evitee" : petites ? "partie" : base.accise_max_kw ? null : "due", plancher: r.plancher, frais: r.frais, prix_donnes: a.prix, rangs, gardes: r.gardes, nombre: r.nombre,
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

  /* Combien de « oui » suffisent pour que le producteur y gagne, frais de gestion payés : ceux déjà donnés, puis les voisins qui lui rapportent le plus.
     Le cas prudent d'abord, le complément gardé ensuite. null : même tous d'accord, il n'y gagne pas, ou son prix de vente est inconnu. */
  function suffisent(M, centrale, e) {
    centrale = e.centrale || centrale;
    const i = e.cas.findIndex(x => x.euros.prod?.[1] > 0), x = e.cas[i]; if (!x) return null;
    const rapporte = v => x.par[v.cle] * (v.prix - x.plancher[1]), oui = x.gardes.filter(v => v.etat === "accord"), reste = x.gardes.filter(v => v.etat !== "accord").sort((a, b) => rapporte(b) - rapporte(a));
    const essai = qui => { const r = partager(M, centrale, qui); return { total_kwh: r.total_kwh, prod: compter(M, centrale, qui, r.par, x.plancher, x.frais, x.producteurs?.map(p => p.plancher)).euros.prod?.[1] ?? 0 }; };
    for (let n = 0; n <= reste.length; n++) {
      const qui = [...oui, ...reste.slice(0, n)], r = essai(qui);
      if (r.prod > 0) return { cas: i, quoi: x.quoi, nombre: qui.length, accords: oui.length, manque: n, qui, ...r, seuls: n === 1 ? reste.filter(v => essai([...oui, v]).prod > 0) : [] };      // seuls : chacun d'eux suffirait, sans les autres
    }
    return null;
  }

  /* Le prix de vente actuel, en €/MWh, sous lequel le producteur y gagne. null : aucun prix n'y suffit, ou il ne compte pas. */
  function bascule(M, centrale, par, faits, affinage, base, engages) {
    const a = lireAffinage(affinage); if (affinage?.boucle || centrale.plancher.complement && a.prix.complement === 1) return null;
    const gagne = vente => calculer(M, centrale, par, faits, { ...affinage, prix: { ...a.prix, vente } }, base, false, engages).cas[0].euros.prod?.[1] > 0;
    let bas = PRIX_MIN, haut = PRIX.vente; if (!gagne(bas)) return null;
    while (haut - bas > 1) { const m = Math.floor((bas + haut) / 2); gagne(m) ? bas = m : haut = m; }
    return bas;
  }

  function phrase({ euros: { prod }, verdict: v, rangs, hors = [], cas = [], prix_donnes = {}, producteurs, proprietaires = [] }) {
    const garde = cas[1]?.euros.prod, inconnus = (producteurs || []).filter(p => !p.plancher), [perd] = rangs.length && prod ? B.perdants(proprietaires).sort((a, b) => a.euros[1] - b.euros[1]) : [];
    if (inconnus.length) return `À creuser : demande son prix de vente à ${inconnus.map(p => p.nom).join(", ")}, il n'est dans aucun barème.`;
    if (perd && prod[1] > 0) return perd.euros[1] > -.5 ? `À creuser : ${perd.nom} n'y gagnerait rien.` : `À creuser : ${perd.nom} y perdrait environ ${K.euro(perd.euros[1]).replace("−", "")} par an.`;
    if (!prod) return "À creuser : demande au producteur son prix de vente, il n'est dans aucun barème.";
    if (v === "creuser" && garde?.[1] > 0) return "À creuser : le producteur n'y gagne que s'il garde son complément de rémunération.";
    if (!rangs.length && hors.some(h => h.etat === "prix") && hors.every(h => h.etat !== "prix" || h.perdant)) return "Pas intéressant : les frais de gestion mangeraient le gain de chaque voisin.";
    if (!rangs.length) return hors.some(h => h.etat === "prix") ? prix_donnes.acc !== undefined ? "Pas intéressant : à ton prix commun, aucun voisin n'y gagnerait assez." : "Pas intéressant : le contrat du producteur paie trop bien, aucun voisin n'y gagnerait assez." : "Aucun voisin retenu : il n'y a rien à partager.";
    return v === "interessant" ? `Intéressant : ${producteurs ? "les producteurs gagneraient ensemble" : "le producteur gagnerait"} environ ${K.euro(prod[1]).replace("+", "")} par an avec ces voisins.`
      : v === "creuser" ? "À creuser : le producteur n'y gagne que si son prix de vente actuel est plus bas que prévu."
      : "Pas intéressant : aux prix estimés, le producteur n'y gagne rien.";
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
  const vue = (c, e, portee, fragiles = []) => ({ ...c, ...(e.producteurs ? { kwh_an: e.centrale.kwh_an, producteurs: e.producteurs, proprietaires: e.proprietaires } : {}), fragiles, taxe: e.taxe, base_kwh: c.partage_kwh, potentiel: e.potentiel, trop: e.hors.filter(v => v.etat === "prix").sort((a, b) => b.kwh_an - a.kwh_an).slice(0, 5), partage_kwh: e.total_kwh, autoconsommation: e.autoconsommation, nb_consommateurs: e.nombre, euros: e.euros, cas: e.cas.map(({ quoi, total_kwh, euros, nombre }) => ({ quoi, total_kwh, euros, nombre })), prix_plancher: e.plancher, frais: e.frais, exclus: e.hors.filter(v => !["prix", "optimum"].includes(v.etat)).length, laisses: e.hors.filter(v => v.etat === "optimum").length, optimum: e.optimum, chers: e.hors.filter(v => v.etat === "prix").length, rangs: e.rangs.slice(0, 10).map(r => ({ ...r, autres: Math.max(0, (portee?.get(r.cle) || 0) - (c.voisins.some(([k]) => k === r.cle) ? 1 : 0)) })), depart: e.depart, corrige: e.corrige, prix_donnes: e.prix_donnes });

  return { phrase, suffisent, SEUILS, bascule, decouper, vue, ACTIVITES, activite, secteur, lireNombre, lirePrix, PRIX_MIN, lireFait, lireAffinage, partager, repartir, compter, ecart, calculer, dependance, ligne, ligneValide, depuisLignes, supprimer, engagements, accords, consommations, perdus, averifier, ETATS, PRIX, MAX_MWH };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./prix.js"), require("./facture.js"), require("./contrat.js"), require("./courbe.js"), require("./projets.js"), require("./boucle.js")] : [Calculs, Prix, Facture, Contrat, Courbe, Projets, Boucle]));
if (typeof module !== "undefined") module.exports = Affinage;
