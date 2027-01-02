/* Une batterie commune, payée par un tiers investisseur : qui peut l'héberger, de quelle taille, ce que chacun y gagne et quel prix demander. Aucun écran ici.
   Testé par tests/test_batterie.py. Règles : docs/specs/2027-01-01-batteries.md. cfg : [batterie] de config.toml. */
const Batterie = ((B, F) => {
  /* Des données préparées avant les marchés détaillés, puis avant le raccordement, n'ont pas toutes les règles : rien ne s'affiche tant qu'elles n'ont pas été refaites, plutôt que de faux zéros. */
  const reglages = b => b?.marches && b.partage && b.pointe ? b : null;
  /* [prudent, normal, optimiste] pour chaque réglage. Une valeur de Florent, pour cette centrale d'abord, sinon pour toutes, remplace les trois.
     normal_seul : elle ne change que « normal », sinon les trois scénarios deviendraient identiques. */
  const lire = (cfg, corrections, id) => Object.fromEntries(cfg.reglages.map(r => {
    const v = [corrections[id]?.[r.cle], corrections.tous?.[r.cle]].find(x => B.valable(x, r));
    return [r.cle, v === undefined ? [r.prudent, r.normal, r.optimiste] : r.normal_seul ? [r.prudent, v, r.optimiste] : [v, v, v]];
  }));

  /* ---------- Qui peut héberger ---------- */
  /* Ce que le contrat d'une centrale permet, l'année où la batterie démarre. Les règles se lisent dans cet ordre, la première qui convient l'emporte.
     Un appel d'offres se reconnaît à l'origine du prix, jamais au nom du contrat : selon l'année et la taille, il donnait un achat ou un complément. */
  function contrat(x, annee) {
    const { complement, origine, source } = x.plancher || {}, nom = x.contrat || "";
    if (complement || nom === "Vente libre" || x.fin_loi && x.fin_loi <= `${annee}-01-01`) return "possible";
    if (nom === "Obligation d'achat" || x.fin_loi) return "achat";
    if (["appel d'offres", "lauréat"].includes(origine) || source?.startsWith("Appel d'offres simplifié")) return "demander";
    return nom.startsWith("S21") ? "achat" : "demander";
  }

  /* Le contrat vient-il de Florent ? Il l'a écrit, ou il a dit que l'ancien s'arrête. Sinon l'app le suppose, d'après la date et la puissance. */
  const suppose = x => !(x.origines?.contrat || x.fin_loi);

  const ECARTES = ["refus", "retire", "loin", "ailleurs"], TROP_PETITS = ["petit", "tension", "ligne"];
  const auPas = (kw, cfg) => Math.floor(kw / cfg.pas_kw) * cfg.pas_kw;
  /* Une taille écrite, de 10 en 10 : jamais entre zéro et la plus petite batterie. */
  const arrondir = (kw, cfg) => kw < cfg.kw_min / 2 ? 0 : Math.max(cfg.kw_min, auPas(kw, cfg));

  /* La place qu'une centrale laisse à une batterie sur sa ligne. En basse tension, solaire et batterie s'additionnent : passer le seuil voudrait dire se raccorder à neuf. */
  const place = (kw, cfg) => kw > cfg.seuil_bt_kw ? kw : Math.min(kw, cfg.seuil_bt_kw - kw);
  /* permis : ce que dit le contrat de vente. Un voisin n'en a pas. solaire : la puissance de la centrale, pour savoir ce que la ligne partagée fait perdre. */
  const deCentrale = (p, cfg, annee) => ({ cle: p.id, centrale: true, solaire: p.kw, limite: Math.min(cfg.kw_max, Math.floor(place(p.kw, cfg) + 1e-6)), consomme: null, ligne: null, serree: false, permis: contrat(p, annee), compteurs: null, averifier: false, fixe: false, boucle: true, etat: null, kwh_an: null, source: null, secteur: null, confiance: null, courbe: false });
  /* La batterie se pose derrière un seul compteur. Une adresse mesurée par Enedis peut en réunir plusieurs ; une vraie courbe vient d'un seul.
     Deux limites. Quand elle rend, jamais plus que ce que le site consomme presque tout le temps (consomme) : rien ne part sur le réseau. Quand elle se charge, elle
     s'ajoute à sa consommation : le tout tient dans le raccordement déjà en place, même aux heures chargées. ligne : ce raccordement en kW, null tant que Florent ne l'a pas écrit. */
  function deVoisin(v, cfg, moteur, gardes, ligne = null) {
    const courbe = !!v.courbe, compteurs = v.compteurs >= 1 ? v.compteurs : null, sorte = v.signe?.sorte, puissance = centile => moteur.talon(v, centile) / (courbe ? 1 : compteurs ?? 1);
    const consomme = Math.min(cfg.kw_max, Math.floor(puissance(cfg.talon) + 1e-6)), reste = ligne === null ? Infinity : Math.max(0, Math.floor(ligne - puissance(cfg.pointe) + 1e-6));
    return { cle: v.cle, centrale: false, solaire: null, limite: Math.min(consomme, reste), consomme, ligne, serree: reste < consomme, permis: "possible", compteurs, averifier: !courbe && compteurs !== 1, fixe: sorte ? sorte === "fixe" : null, boucle: gardes.has(v.cle), etat: v.etat ?? null, kwh_an: v.kwh_an, source: v.source ?? null, secteur: v.secteur ?? null, confiance: v.confiance ?? null, courbe };
  }

  /* e : rendu d'Affinage.calculer, avec le détail. annee : mise en service. tailles : { hôte: kW } écrites pour cette centrale ou ce projet, 0 pour un hôte retiré.
     pris : rendu de pris(). Le groupe de départ ne dépend pas des tailles écrites : une taille à 0 ne fait entrer personne. Un voisin qui refuse, que Florent retire
     du calcul, hors du cercle, qui a signé ailleurs, a déjà une batterie prévue ailleurs ou passe sous la taille minimum laisse, lui, sa place au suivant. Une centrale
     qui a déjà une batterie dans le projet d'une autre reste proposée : pris le dit.
     ecartes : ceux qui ne sont pas étudiés alors qu'ils sont assez gros. total : tous les voisins de la centrale, même ceux-là. reduite : la taille écrite ne tient plus sous la limite.
     vide : aucun groupe de départ, Florent choisit lui-même. lignes : { voisin: kW }, les raccordements que Florent a écrits. maxi : la limite ramenée au pas, le bout du curseur. etat : celui du voisin dans le calcul affiché, pour dire pourquoi il est hors de la boucle. */
  function hotes({ e, moteur, cfg, annee, tailles = {}, pris = {}, lignes = {}, vide = false }) {
    const voisins = [...e.rangs, ...e.hors], gardes = new Set(e.gardes.map(v => v.cle)), lus = voisins.map(v => deVoisin(v, cfg, moteur, gardes, lignes[v.cle] ?? null)).sort((a, b) => b.limite - a.limite || (a.cle < b.cle ? -1 : 1));
    const vus = [
      ...(e.centrale.producteurs || [e.centrale]).map(p => deCentrale(p, cfg, annee)),
      ...lus.filter(h => !ECARTES.includes(h.etat)),
    ].map(({ permis, ...h }) => ({ ...h, refus: h.limite < cfg.kw_min ? h.solaire >= cfg.kw_min ? "tension" : h.consomme >= cfg.kw_min ? "ligne" : "petit" : permis === "possible" ? null : permis }));
    const libres = vide ? [] : vus.filter(h => !h.refus), depart = new Set([...libres.filter(h => h.centrale), ...libres.filter(h => !h.centrale && !pris[h.cle]).slice(0, cfg.voisins_max)].map(h => h.cle));
    const l = vus.map(h => {
      const maxi = auPas(h.limite, cfg), ecrite = tailles[h.cle] ?? null, voulue = ecrite === null ? null : arrondir(ecrite, cfg), propose = h.refus ? 0 : Math.max(0, ...cfg.tailles.filter(t => t <= h.limite));
      const kw = h.refus ? 0 : voulue === null ? depart.has(h.cle) ? propose : 0 : Math.min(voulue, maxi);
      return { ...h, maxi, propose, kw, ecrite, reduite: TROP_PETITS.includes(h.refus) ? voulue > 0 : !h.refus && ecrite > h.limite, pris: pris[h.cle] ?? null };
    });
    return { possibles: l.filter(h => !h.refus), exclus: l.filter(h => h.refus), ecartes: lus.filter(h => ECARTES.includes(h.etat) && h.limite >= cfg.kw_min), total: voisins.length };
  }

  /* Toute une zone, sans boucle solaire : chaque consommateur et chaque centrale peut héberger. voisins : tous ceux de la zone ; centrales : les siennes. Le reste comme hotes(). */
  const zone = ({ voisins, centrales, ...x }) => hotes({ ...x, e: { rangs: voisins, hors: [], gardes: [], centrale: { producteurs: centrales } }, vide: true });
  /* Le groupe de la zone ne montre que les sites choisis : ceux dont la taille est écrite, même 0, même ceux qui ne tiennent plus. */
  const choisis = h => ({ ...h, possibles: h.possibles.filter(x => x.ecrite !== null), exclus: h.exclus.filter(x => x.ecrite !== null) });
  /* Chaque site compté seul, en normal, à la taille choisie ou proposée : du meilleur rendement au moins bon, puis du plus gros au plus petit. choisi : dans le groupe. retire : dans le groupe, avec une taille à 0. */
  const classer = (l, hyp, cfg) => l.map(h => ({ ...h, ...bref([{ ...h, kw: h.kw || h.propose }], hyp, cfg), choisi: h.ecrite !== null, retire: h.ecrite !== null && !h.kw }))
    .sort((a, b) => (b.tri ?? -Infinity) - (a.tri ?? -Infinity) || b.solde - a.solde || (b.kwh_an ?? 0) - (a.kwh_an ?? 0) || (a.cle < b.cle ? -1 : 1));

  /* l : rendu de classer(). Combien atteignent le rendement visé, combien finissent au-dessus de zéro. */
  const compter = (l, hyp) => ({ atteignent: l.filter(x => x.tri !== null && x.tri >= hyp.bat_rendement[1]).length, positifs: l.filter(x => x.solde > 0).length });

  /* ---------- Un site, une batterie ---------- */
  /* Les sites où une batterie est déjà écrite pour une autre centrale : { hôte: cette centrale }. tailles : hors projet, { centrale: { hôte: kW } }.
     centrales : celles de la boucle affichée, e.centrale.producteurs ou la centrale seule. Leurs tailles ne comptent pas, ni un projet archivé ou abandonné.
     etats(centrale, projet) : rendu d'Affinage.etats pour cette centrale, ou pour ce projet. Un hôte parti (il refuse, il a signé ailleurs, il n'est plus dans la boucle)
     ne réserve plus rien ; sa taille reste écrite, et réserve à nouveau s'il revient. Lu seulement s'il y a une taille à juger : une autre centrale se lit moins vite qu'une ligne. */
  function pris({ tailles, projets, centrales, etats }) {
    const siennes = new Set(centrales.map(c => c.id)), vifs = Object.entries(projets).filter(([, p]) => !p.archive && p.etape !== "abandonne"), r = {};
    for (const [id, l, projet] of [...Object.entries(tailles), ...vifs.map(([cle, p]) => [p.centrale, p.tailles, cle])]) {
      const poses = siennes.has(id) ? [] : Object.keys(l).filter(hote => l[hote] > 0 && !r[hote]); if (!poses.length) continue;
      const etat = etats(id, projet); for (const hote of poses) { const x = etat(hote); if (x !== null && !ECARTES.includes(x)) r[hote] = id; }
    }
    return r;
  }
  /* Les raccordements écrits, lus avec les réglages : un fait sur le site, le même pour toutes les centrales et tous les projets. { voisin: kW } */
  const lignes = (corrections, cfg) => Object.fromEntries(Object.entries(corrections).map(([cle, l]) => [cle, l.bat_ligne]).filter(([, x]) => typeof x === "number" && x >= 1 && x <= cfg.ligne_max));
  /* De combien d'autres centrales ce site est voisin. siennes : celles de la boucle affichée. */
  const aussi = (cle, centrales, siennes) => centrales.filter(c => !siennes.some(s => s.id === c.id) && c.voisins.some(([k]) => k === cle)).length;

  /* ---------- Les règles de RTE ---------- */
  /* groupe : les hôtes retenus, kw au-dessus de zéro. essai : une centrale et des voisins réunis. certificats : la réserve par batterie est un essai, pour tous ; ses
     certificats s'arrêtent avant la mise en service, ou pendant l'étude. petits : aucun site n'atteint la taille que RTE demande à l'un d'eux. */
  function alertes(groupe, annee, cfg) {
    const voisin = groupe.some(h => !h.centrale), essai = voisin && groupe.some(h => h.centrale), avant = an => cfg.certificats_fin <= `${an}-01-01`;
    return { essai, certificats: !groupe.length ? null : avant(annee) ? "avant" : avant(annee + cfg.duree) ? "pendant" : null, petits: essai && groupe.every(h => h.kw < cfg.groupe_min_kw) };
  }

  /* ---------- L'argent ---------- */
  /* groupe : les hôtes retenus, kw au-dessus de zéro. h : une valeur par réglage, celles d'un seul scénario. En euros courants par an, hors TVA.
     Un hôte à la centrale partage la ligne du solaire : il ne paie ni ligne neuve ni puissance d'injection, mais il laisse passer le solaire d'abord. */
  const somme = l => l.reduce((s, x) => s + x, 0), puissance = groupe => somme(groupe.map(x => x.kw));
  /* En ligne droite entre des points [x, y], constant avant le premier et après le dernier. */
  function droite(l, x) {
    const i = l.findIndex(([a]) => x <= a); if (i < 1) return l.at(i)[1];
    const [[a, avant], [b, apres]] = [l[i - 1], l[i]]; return avant + (apres - avant) * (x - a) / (b - a);
  }
  /* Le barème, en €/kWh. */
  const cout = (kw, cfg) => droite(cfg.cout, kw);
  /* La part des recettes du marché perdue, de 0 à 1, parce que le solaire occupe la ligne : plus la centrale est grosse face à la batterie, plus il reste de place. */
  const perte = (x, cfg) => x.centrale ? droite(cfg.partage, x.solaire / x.kw) / 100 : 0;
  /* Le prix au kWh de chaque batterie : celui du devis, sinon le barème, à la taille du groupe entier si l'achat est groupé. */
  const prixDe = (groupe, h, cfg) => groupe.map(x => h.bat_prix || cout(h.bat_groupe ? puissance(groupe) : x.kw, cfg));
  const indice = (h, n) => (1 + h.bat_inflation / 100) ** n;
  /* Ce que le marché paie cette année-là, en k€ par MW, donc en € par kW. En euros de l'année : la baisse et le plancher sont en euros du départ, l'inflation s'ajoute. */
  const marche = (h, an, cfg) => (h.bat_plancher + (h.bat_depart - h.bat_plancher) * (1 - h.bat_baisse / 100) ** (an - cfg.annee_prix)) * indice(h, an - cfg.annee_prix);
  /* Ce qu'une batterie tire du réseau en plus, par an, en MWh par kW : à la centrale, sa charge moins ce que le solaire sur place lui donne ; chez un voisin, seulement ses pertes, car elle baisse sa consommation quand elle rend. */
  const tire = (x, cfg) => { const rendu = cfg.heures * cfg.cycles * 365 / 1000, charge = rendu / (cfg.rendement / 100); return x.centrale ? charge * (1 - cfg.charge_solaire / 100) : charge - rendu; };

  /* Les recettes d'une année, rang de 1 à cfg.duree : ce que paie le marché, ce que la ligne partagée avec le solaire fait perdre, la part de l'agrégateur, les frais de réseau, et ce qui reste à partager. Une offre garantie vaut pour tout le groupe,
     sa part déjà déduite, sans usure, ni inflation, ni perte de place ; les frais de réseau restent dus : l'énergie tirée, et à la centrale la puissance souscrite, qu'un voisin paie déjà. Le retrait à prix fixe ne touche que son hôte. Contrat inconnu : prix du marché.
     Jamais sous zéro, hôte par hôte : personne ne fait tourner une batterie à perte. constant remplace le prix du marché et l'offre, avec les mêmes retraits. */
  function recettesDe(groupe, h, cfg, rang, constant) {
    const an = h.bat_annee + rang - 1, hausse = indice(h, an - cfg.annee_prix), use = 1 - h.bat_usure / 100 * (rang - 1), offre = constant === undefined && h.bat_garanti && rang <= h.bat_garanti_duree, prix = offre ? h.bat_garanti : constant ?? marche(h, an, cfg);
    const r = { brut: 0, place: 0, agregateur: 0, reseau: 0, nettes: 0 };
    for (const x of groupe) {
      const brut = offre ? prix : Math.max(0, prix - (x.fixe ? h.bat_fixe * hausse : 0)) * use, place = offre ? 0 : brut * perte(x, cfg), agregateur = offre ? 0 : (brut - place) * h.bat_agregateur / 100;
      const reseau = (h.bat_reseau * tire(x, cfg) * use + (x.centrale ? h.bat_abonnement : 0)) * hausse, nettes = brut - place - agregateur - reseau;
      if (nettes > 0) for (const [k, v] of Object.entries({ brut, place, agregateur, reseau, nettes })) r[k] += v * x.kw;
    }
    return r;
  }
  /* L'année 0 est l'achat, raccordement compris ; l'entretien se compte sur les batteries seules. constant : un prix du marché en k€/MW, le même chaque année, facultatif. L'impôt : sur ce qui reste une fois l'achat étalé sur la durée étudiée ; une perte se déduit des années suivantes. */
  function flux(groupe, h, cfg, constant) {
    const prix = prixDe(groupe, h, cfg), batteries = somme(groupe.map((x, i) => x.kw * cfg.heures * prix[i])), raccordement = puissance(groupe) * h.bat_raccordement, achat = batteries + raccordement, recettes = [0], investisseur = [-achat], impots = [0]; let report = 0;
    for (let rang = 1; rang <= cfg.duree; rang++) {
      const { nettes } = recettesDe(groupe, h, cfg, rang, constant), avant = nettes * (1 - h.bat_hotes / 100) - h.bat_entretien / 100 * batteries * indice(h, rang - 1), benefice = avant - achat / cfg.duree, impot = Math.max(0, benefice - report) * h.bat_impot / 100;
      report = Math.max(0, report - benefice); recettes.push(nettes); impots.push(impot); investisseur.push(avant - impot);
    }
    return { achat, batteries, raccordement, investisseur, recettes, impots };
  }

  /* ---------- Les calculs à l'envers ---------- */
  /* L'investisseur gagne au moins ce taux, en % : la valeur actuelle de ses flux n'est pas négative, et leur total non plus. Les deux comptent : s'il gagne beaucoup
     au début puis perd, la première peut suivre alors qu'il finit en perte, sans aucun rendement. Bien plus court que de chercher le taux à chaque essai. */
  const gagne = (l, taux) => somme(l) >= 0 && somme(l.map((f, t) => f / (1 + taux / 100) ** t)) >= 0;
  const atteint = (groupe, h, cfg) => gagne(flux(groupe, h, cfg).investisseur, h.bat_rendement);
  /* Par moitiés, entre deux entiers. premier : le plus petit qui convient, si tous les suivants conviennent aussi. dernier : le plus grand, si tous les précédents conviennent. null : aucun. */
  function premier(a, b, convient) { if (!convient(b)) return null; while (a < b) { const m = Math.floor((a + b) / 2); convient(m) ? b = m : a = m + 1; } return b; }
  function dernier(a, b, convient) { if (!convient(a)) return null; while (a < b) { const m = Math.ceil((a + b) / 2); convient(m) ? a = m : b = m - 1; } return a; }

  const BAREME = { bat_prix: 0, bat_groupe: 0 }, ENSEMBLE = { bat_prix: 0, bat_groupe: 1 }, repere = cfg => ({ bat_garanti: cfg.repere.garanti, bat_garanti_duree: cfg.repere.ans });
  /* La plus grande part à laisser aux hôtes, en %, de 0,5 en 0,5. */
  const partMax = (groupe, h, cfg) => { const n = dernier(0, 200, n => atteint(groupe, { ...h, bat_hotes: n / 2 }, cfg)); return n === null ? null : n / 2; };
  /* Le prix que le marché doit payer, le même chaque année, pour donner ce taux : en k€/MW, à comparer à sa courbe. Un hôte à prix fixe en touche moins. */
  function revenu(groupe, h, cfg, taux) {
    const convient = x => gagne(flux(groupe, h, cfg, x).investisseur, taux); let a = 0, b = 2000; if (!convient(b)) return null;
    for (let i = 0; i < 45; i++) { const m = (a + b) / 2; convient(m) ? b = m : a = m; }
    return b;
  }
  const offreMin = (groupe, h, cfg) => premier(1, 1000, x => atteint(groupe, { ...h, bat_garanti: x }, cfg));

  /* L'année à partir de laquelle le cumul reste positif jusqu'au bout. Remboursé grâce à une offre, puis en perte à la fin : null. */
  function retour(l, annee) {
    let cumul = 0, depuis = null; l.forEach((f, rang) => { cumul += f; if (cumul < 0) depuis = null; else depuis ??= rang; });
    return depuis === null ? null : annee + depuis - 1;
  }

  /* Ce que l'investisseur gagne dans un scénario. h : une valeur par réglage. */
  function gain(groupe, h, cfg) { const { investisseur: l, recettes } = flux(groupe, h, cfg); return { solde: somme(l) / cfg.duree, tri: F.tri(l), retour: retour(l, h.bat_annee), recettes }; }
  /* Le seul résultat en normal : pour une liste de sites, ou une phrase. null sans aucun hôte. */
  function bref(groupe, hyp, cfg) { if (!groupe.length) return null; const { recettes, ...r } = gain(groupe, scenario(hyp, 1), cfg); return { kw: puissance(groupe), ...r }; }
  const scenario = (hyp, i) => Object.fromEntries(Object.entries(hyp).map(([cle, l]) => [cle, l[i]]));

  /* hyp : rendu de lire(). null sans aucun hôte. Les trois listes de trois suivent prudent, normal, optimiste.
     Une offre et un devis déjà écrits comptent dans scenarios, fixe, un et part ; le devis seul, dans necessaire et offre ; ni l'un ni l'autre, dans offre_groupe, prix_max, leviers et part_deux.
     offre et offre_groupe gardent la durée écrite, et comptent sur prudent ensuite ; necessaire, prix_max et leviers, sur normal. marche_bas : le moins que le marché paie en prudent, en euros de 2026.
     prix_ensemble : le barème à la taille du groupe entier, en €/kWh, celui du levier « ensemble ».
     declin : en normal, cet hôte touche plus que sa moyenne la première année et moins la dernière, à la centaine près. */
  function etudier(groupe, hyp, cfg) {
    if (!groupe.length) return null;
    const cas = [0, 1, 2].map(i => scenario(hyp, i)), [prudent, normal] = cas, annee = normal.bat_annee, kw = puissance(groupe), kwh = kw * cfg.heures, parts = groupe.map(x => x.kw / kw * 100);
    const { achat, batteries, raccordement, recettes, impots } = flux(groupe, normal, cfg), { brut, place, agregateur, reseau, nettes } = recettesDe(groupe, normal, cfg, 1);
    const scenarios = cas.map((h, i) => {
      const { recettes, ...r } = gain(groupe, h, cfg), commune = somme(recettes) / cfg.duree * h.bat_hotes / 100;
      return { nom: ["prudent", "normal", "optimiste"][i], ...r, hotes: parts.map(p => commune * p / 100) };
    });
    const centaines = (recette, p) => Math.round(recette * normal.bat_hotes / 100 * p / 100 / 100), moyenne = somme(recettes) / cfg.duree, declin = parts.map(p => centaines(recettes[1], p) > centaines(moyenne, p) && centaines(moyenne, p) > centaines(recettes.at(-1), p));
    /* Un contrat de voisin inconnu : le résultat s'il paie un prix fixe. */
    const fixe = groupe.some(x => x.fixe === null) ? cas.map(h => gain(groupe.map(x => ({ ...x, fixe: x.fixe ?? true })), h, cfg).solde) : null;
    const un = { brut, place, agregateur, reseau, hotes: nettes * normal.bat_hotes / 100, entretien: normal.bat_entretien / 100 * batteries, achat: achat / cfg.duree, impot: impots[1] }, sans = { ...normal, bat_garanti: 0 }, [bas, milieu, haut] = scenarios.map(s => s.solde);
    return {
      kw, kwh, achat, raccordement, prix: prixDe(groupe, normal, cfg), prix_moyen: batteries / kwh, prix_ensemble: cout(kw, cfg), parts, annee, scenarios, fixe, declin, marche_bas: Math.min(prudent.bat_depart, prudent.bat_plancher),
      un: { ...un, reste: brut - place - agregateur - reseau - un.hotes - un.entretien - un.achat - un.impot },
      courbe: [cfg.annee_prix, ...[0, 1, 2, 4, 7, 14].map(n => annee + n)].map(an => [an, marche(normal, an, cfg)]),
      part: cas.map(h => partMax(groupe, h, cfg)), part_deux: cas.map(h => partMax(groupe, { ...h, ...ENSEMBLE, ...repere(cfg) }, cfg)),
      necessaire: { rembourser: revenu(groupe, normal, cfg, 0), viser: revenu(groupe, normal, cfg, normal.bat_rendement) },
      offre: offreMin(groupe, prudent, cfg), offre_groupe: offreMin(groupe, { ...prudent, ...ENSEMBLE }, cfg),
      prix_max: dernier(1, 2000, x => atteint(groupe, { ...sans, bat_prix: x }, cfg)),
      leviers: Object.entries({ seules: BAREME, ensemble: ENSEMBLE, garanti: { ...BAREME, ...repere(cfg) }, deux: { ...ENSEMBLE, ...repere(cfg) } }).map(([cle, x]) => ({ cle, tri: F.tri(flux(groupe, { ...sans, ...x }, cfg).investisseur) })),
      croise: milieu < Math.min(bas, haut) || milieu > Math.max(bas, haut),
    };
  }

  /* ---------- L'énergie ---------- */
  /* Ce que ces batteries ajoutent au solaire partagé si elles ne font que cela : une comparaison, jamais ajoutée au marché. En MWh par an, prix en €/MWh.
     e : rendu d'Affinage.calculer, avec le détail. groupe et etude : ceux d'etudier. entretien : % de l'achat par an.
     gardes : les voisins du calcul affiché et les seules batteries de la boucle. tous : le cercle entier, même ceux que le prix écarte, et tout le groupe. annee : celle des courbes. */
  function energie({ moteur, e, groupe, etude, cfg, entretien }) {
    /* Chez un voisin, ce qui se charge est partagé ; à la centrale, ce qui est rendu. */
    const simuler = (voisins, batteries) => {
      const { par, total_kwh } = moteur.partage(e.centrale, voisins), r = moteur.stocker(e.centrale, voisins, batteries.map(x => ({ kw: x.kw, kwh: x.kw * cfg.heures, ...(x.centrale ? {} : { voisin: x.cle }) })), cfg.rendement);
      return { par, charge: somme(r.charge) / 1000, rendu: somme(r.rendu) / 1000, mwh: { deja_mwh: total_kwh / 1000, surplus_mwh: r.surplus_kwh / 1000, plus_mwh: somme(batteries.map((x, i) => (x.centrale ? r.rendu : r.charge)[i])) / 1000 } };
    };
    const cercle = [...e.rangs, ...e.hors.filter(v => ["prix", "optimum"].includes(v.etat))], connus = new Set(cercle.map(v => v.cle)), dedans = groupe.filter(x => x.boucle);
    const tous = cercle.length ? { nombre: cercle.length, ...simuler(cercle, groupe.filter(x => x.centrale || connus.has(x.cle))).mwh } : null;
    if (!e.gardes.length || !dedans.length) return { gardes: null, tous, annee: moteur.annee };
    /* Le prix complet que paient les voisins, selon ce que chacun reçoit. Le solaire chargé se vendait déjà : le producteur y renonce. Un prix inconnu le reste, et le gain avec lui. */
    const s = simuler(e.gardes, dedans), recu = somme(Object.values(s.par)), prix = recu ? somme(e.gardes.map(v => s.par[v.cle] * v.haut[1])) / recu : null, vente = e.plancher?.[1] ?? null;
    const batteries = somme(groupe.map((x, i) => x.boucle ? x.kw * cfg.heures * etude.prix[i] : 0)), achat = batteries + etude.raccordement * puissance(dedans) / etude.kw;
    return { gardes: { nombre: e.gardes.length, batteries: dedans.length, ...s.mwh, prix, vente, gain: prix === null || vente === null ? null : s.rendu * prix - s.charge * vente, cout_an: achat / cfg.duree + entretien / 100 * batteries }, tous, annee: moteur.annee };
  }
  return { reglages, lire, lignes, TROP_PETITS, contrat, suppose, hotes, zone, choisis, classer, compter, pris, aussi, alertes, cout, flux, bref, etudier, energie };
})(...(typeof module !== "undefined" ? [require("./bp.js"), require("./finance.js")] : [Bp, Finance]));
if (typeof module !== "undefined") module.exports = Batterie;
