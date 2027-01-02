/* Les textes des batteries : les quatre onglets de la fiche d'une batterie, la carte de la fiche solaire et la liste de l'accueil. Aucun calcul ici, tout vient de batterie.js. Testé par tests/test_batterie_vue.py.
   v : { etude, possibles, exclus, ecartes, total, groupe, hyp, cfg, energie, alertes, contrats: [{ cle, contrat, suppose }], nom: cle => texte, aussi: cle => n, centrale_de: id => texte, zone_de: id => nom de cette zone, vide si ce n'en est pas une, portee, id, propres, ecrits, ouvert, tout }, plus
   zone : vrai pour le groupe de toute une zone, sans boucle solaire ; possibles et exclus n'ont alors que les sites choisis. sujet : la centrale ou le projet, pour l'en-tête. ecrits : une taille ou un réglage est écrit ici, même sans aucun hôte possible. projet : les réglages valent pour un projet. crete_inconnue : le prix de vente manque parce que la puissance crête manque. Les noms arrivent en texte, échappés ici. */
const BatterieVue = ((K, S, P, { TROP_PETITS }) => {
  const { nb } = K, { esc, mesures } = S, INS = "\u00a0", euro = v => K.euro(v).replace(" €", INS + "€"), signe = v => K.euro(v).replace(" €", "");
  /* Aucune ligne ne commence par « : », « ? » ou « % ». */
  const colle = h => h.replace(/ ([:;?%»])/g, INS + "$1").replace(/« /g, "«" + INS);
  const dec = v => nb(Math.round(v * 10) / 10 || 0, 1).replace(/,0$/, ""), pct = v => `${dec(v)}${INS}%`, kw = v => `${nb(v)}${INS}kW`, mwh = v => `${nb(v)}${INS}MWh`, ans = n => `${nb(n)}${INS}an${n > 1 ? "s" : ""}`;
  /* Un achat, un coût ou une recette : à la centaine, comme un gain, sans signe ni couleur. */
  const centaine = v => nb(Math.round(Math.abs(v) / 100) * 100), somme = v => `${centaine(v)}${INS}€`, retrait = v => Math.round(Math.abs(v) / 100) ? "−" + somme(v) : somme(v);
  /* Un rendement juste sous celui qu'il vise ne s'arrondit pas dessus : l'écran dirait qu'il y est. */
  const taux = (t, vise) => { const r = Math.round(t * 10) / 10; return pct(t < vise && r >= vise ? r - .1 : r); };
  const jma = d => d.split("-").reverse().join("/"), liste = l => l.length > 1 ? `${l.slice(0, -1).join(", ")} et ${l.at(-1)}` : l.join("");
  const MOTS = ["aucune", "une", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix"], mot = n => MOTS[n] || nb(n), grand = t => t[0].toUpperCase() + t.slice(1), SCENARIOS = { prudent: "Prudent", normal: "Normal", optimiste: "Optimiste" };

  const cap = t => t ? `<p class="cap">${t}</p>` : "", pan = (titre, ...l) => `<div class="pan"><h3>${titre}</h3>${l.join("")}</div>`, partie = (titre, ...l) => `<div class="papier"><h4>${titre}</h4>${l.join("")}</div>`;
  const avis = t => `<div class="avis"><svg class="i" aria-hidden="true"><use href="#triangle"/></svg><div>${t}</div></div>`, orange = t => `<b class="g-ligne">Ligne orange : ${t}</b>`, point = (sorte, t, note) => `<div class="bp-depart"><i class="pt ${sorte}"></i><div><b>${t}</b>${cap(note)}</div></div>`;
  /* [{ t, v, ton?, note? }] : trois chiffres de front. */
  const trio = l => `<dl class="trio">${l.map(x => `<div><dt>${x.t}</dt><dd class="nb${x.ton ? " " + x.ton : ""}">${x.v}</dd>${x.note ? `<dd class="cap">${x.note}</dd>` : ""}</div>`).join("")}</dl>`;

  /* ---------- Ce que les quatre écrans partagent ---------- */
  const reg = (v, cle) => v.cfg.reglages.find(r => r.cle === cle), normal = (v, cle) => v.hyp[cle][1], depart = (v, cle) => normal(v, cle) === reg(v, cle).normal, presque = v => pct(100 - v.cfg.talon) + " du temps";
  /* Une seule centrale n'a pas besoin de son nom : la fiche est la sienne. Dans un groupe de la zone, tous en ont un. brut : pour un graphique, qui échappe lui-même. */
  const seule = v => !v.zone && v.contrats.length < 2, habitant = (v, n = 1) => (v.zone ? "consommateur" : "voisin") + (n > 1 ? "s" : "");
  const brut = (v, h) => h.centrale && seule(v) ? "Centrale" : v.nom(h.cle), nom = (v, h) => esc(brut(v, h)), noms = (v, l) => liste(l.map(h => nom(v, h)));
  const voisins = l => l.filter(h => !h.centrale), un = v => v.groupe.length === 1, auxHotes = v => un(v) ? "à l'hôte" : "aux hôtes", laisses = v => { const n = normal(v, "bat_hotes"); return `laissé${n >= 2 ? "s" : ""} ${auxHotes(v)}`; }, part = v => pct(normal(v, "bat_hotes"));
  const atteint = (v, tri) => tri !== null && tri >= normal(v, "bat_rendement"), vise = v => pct(normal(v, "bat_rendement")), rend = (v, s) => s.tri === null || s.retour === null ? "Jamais remboursée" : `${taux(s.tri, normal(v, "bat_rendement"))} par an`;
  const petits = v => v.exclus.filter(h => TROP_PETITS.includes(h.refus)), sortis = v => petits(v).filter(h => h.reduite), tropPetit = (v, h) => h.refus === "ligne" ? `avec sa consommation, elle dépasserait son raccordement de ${kw(h.ligne)}` : h.refus === "tension" ? `avec le solaire, elle dépasserait ${kw(v.cfg.seuil_bt_kw)}` : h.centrale ? `elle fait moins de ${kw(v.cfg.kw_min)}` : `il ne consomme plus ${kw(v.cfg.kw_min)} ${presque(v)}`;
  const sortie = (v, h) => cap(`${nom(v, h)} : retiré${h.centrale ? "e" : ""}, ${tropPetit(v, h)}.`), AUCUNE = "<p>Aucune batterie choisie.</p>";
  /* Assez gros, mais hors du calcul : quand il ne reste aucun voisin, c'est la vraie raison. */
  const RAISONS = { refus: ["il refuse", "ils refusent"], retire: ["tu l'as retiré du calcul", "tu les as retirés du calcul"], loin: ["il est hors du cercle", "ils sont hors du cercle"], ailleurs: ["il est d'accord avec une autre centrale", "ils sont d'accord avec d'autres centrales"] };
  const ecartes = v => Object.entries(RAISONS).map(([etat, [un, des]]) => { const l = v.ecartes.filter(h => h.etat === etat); return l.length ? cap(`${noms(v, l)} ${l.length > 1 ? `sont assez gros, mais ${des}` : `est assez gros, mais ${un}`}.`) : ""; }).join("");
  const offre = v => `${nb(v.cfg.repere.garanti)}${INS}k€`, duree = v => normal(v, "bat_garanti_duree"), versTailles = v => P.versOnglet("parametres", "Changer les tailles", "bat-h-" + esc(v.possibles[0].cle), "", "pilule"), versPart = P.versOnglet("parametres", "Changer la part", "bat-hotes", "", "pilule");

  /* D'une courbe type, et parfois d'une consommation estimée : la taille reste à confirmer. */
  const estimee = h => !h.centrale && !h.courbe ? "taille estimée" : "", surUn = h => !h.courbe && h.compteurs > 1 ? `pour un compteur sur ${nb(h.compteurs)}` : "";
  const MOYENNE = v => `en moyenne sur ${ans(v.cfg.duree)}`;
  /* Après une offre garantie, le marché reprend, sauf si elle couvre toute l'étude. */
  const reprend = v => duree(v) < v.cfg.duree, instable = v => !normal(v, "bat_garanti") || reprend(v), doutes = v => [instable(v) && "marché instable", Object.values(v.alertes).some(Boolean) && "règle provisoire"].filter(Boolean).join(", ");
  /* Une centrale déjà hôte ailleurs : proposée quand même, mais c'est dit. Ailleurs : le groupe d'une zone, la fiche de ce site, ou celle d'une autre centrale. */
  const ailleurs = (v, h) => v.zone_de(h.pris) ? `dans ton groupe de sites, zone ${esc(v.zone_de(h.pris))}` : h.pris === h.cle ? "dans sa propre fiche" : h.centrale ? `dans un projet pour ${esc(v.centrale_de(h.pris))}` : `pour ${esc(v.centrale_de(h.pris))}`;
  const dejaHote = v => v.possibles.filter(h => h.centrale && h.pris).map(h => cap(`Une batterie est déjà prévue ${seule(v) ? "à la centrale" : `sur ${nom(v, h)}`}, ${ailleurs(v, h)}. Une seule est possible par site.`)).join("");

  /* Vert seulement quand il gagne ce qu'il vise, rouge s'il perd. Entre les deux, un gain reste neutre : il ne suffit pas à le faire entrer. */
  const ton = (v, s) => s.solde < 0 || atteint(v, s.tri) ? K.couleur(s.solde) : "";
  const scenarios = (v, retour) => mesures(v.etude.scenarios.map(s => ({ nom: SCENARIOS[s.nom], val: euro(s.solde), cap: rend(v, s) + (retour && s.tri !== null && s.retour !== null ? `, remboursée en ${s.retour}` : ""), ton: ton(v, s), de: s.solde, sorte: atteint(v, s.tri) ? "vert" : "" })));
  /* Ce que le résultat compte déjà et ce qu'il laisse dehors : un réglage à zéro change la phrase. Des travaux de raccordement à zéro ne manquent pas : derrière le compteur, il n'y en a pas de neufs. */
  const gonfle = v => normal(v, "bat_inflation") ? ", inflation comprise" : "", compte = v => {
    const impot = normal(v, "bat_impot"), reseau = normal(v, "bat_reseau") || normal(v, "bat_abonnement"), dedans = [normal(v, "bat_raccordement") && "travaux de raccordement", reseau && "frais de réseau"].filter(Boolean);
    return grand([impot ? `après ${liste(["impôt", ...dedans])}` : "avant impôt", !impot && dedans.length && `après ${liste(dedans)}`, !reseau && "hors frais de réseau"].filter(Boolean).join(", ")) + gonfle(v);
  };
  const resume = (v, annee = "", note = "") => { const e = v.etude; return cap(`Solde par an pour l'investisseur, sur ${ans(v.cfg.duree)}, achat compris, ${part(v)} des recettes ${laisses(v)}. ${kw(e.kw)}, ${nb(e.kwh)}${INS}kWh, ${somme(e.achat)}${e.raccordement ? ` dont ${somme(e.raccordement)} de raccordement` : ""}${annee}. ${compte(v)}, estimé.${note}`); };
  const touchent = v => trio(v.groupe.map((h, i) => { const x = v.etude.scenarios[1].hotes[i]; return { t: nom(v, h), v: euro(x), ton: K.couleur(x) }; }));
  const parts = v => trio(v.etude.scenarios.map((s, i) => { const x = v.etude.part[i]; return { t: SCENARIOS[s.nom], v: x ? pct(x) : "Rien", ton: x ? "pos" : "neg", note: x ? "des recettes" : "" }; }));

  /* ---------- Analyse ---------- */
  function provisoire(v) {
    const { essai, certificats, petits: tous } = v.alertes, { normal: baisse, mesure } = reg(v, "bat_baisse"), dits = doutes(v);
    const l = [instable(v) && mesure && `La réserve a baissé de ${pct(baisse)} ${esc(mesure)}.`, certificats && `La réserve par batterie est ouverte à titre d'essai : les certificats s'arrêtent au ${jma(v.cfg.certificats_fin)}, ${certificats === "avant" ? "avant la mise en service" : "pendant l'étude"}.`, essai && `Réunir une centrale et des ${habitant(v, 2)} est ${certificats ? "aussi " : ""}un essai de RTE.`, tous && `Tous les sites font moins de ${kw(v.cfg.groupe_min_kw)} : la règle de RTE exclut ce groupe.`].filter(Boolean);
    return dits ? avis(`<b>${grand(dits)}.</b> ${l.join(" ")}`) : "";
  }
  /* Ce qu'un résultat en normal veut dire pour l'investisseur, en une phrase. */
  function phrase(v, s) {
    return s.tri === null || s.retour === null ? "En normal, l'investisseur ne récupère pas sa mise." : `En normal, ${rend(v, s)} pour l'investisseur${!atteint(v, s.tri) ? `. Il faudrait ${vise(v)}.` : taux(s.tri, normal(v, "bat_rendement")) === vise(v) ? ` : il atteint les ${vise(v)} visés.` : `, au-dessus des ${vise(v)} visés.`}`;
  }
  function commune(v) {
    const e = v.etude, s = e.scenarios[1], n = v.groupe.length, oui = atteint(v, s.tri);
    const taille = (h, i) => [n > 1 && `${nb(e.parts[i])}${INS}%${h.centrale || h.courbe ? " du groupe" : ""}`, estimee(h)].filter(Boolean).join(", ");
    return pan("Une batterie commune ?", `<p class="phrase"><span class="pt ${oui ? "bon" : "moyen"}"></span><span>${phrase(v, s)}</span></p>`, scenarios(v), resume(v), provisoire(v), dejaHote(v),
      partie(n > 1 ? `${grand(mot(n))} batteries, pilotées comme une seule` : "Une batterie", mesures(v.groupe.map((h, i) => ({ nom: brut(v, h), val: kw(h.kw), cap: taille(h, i), de: h.kw }))), n > 1 ? cap(`Une seule pour le marché. ${grand(mot(n))} pour Enedis : chacune reste derrière son compteur.`) : ""),
      partie(n > 1 ? "Ce que touchent les hôtes, en normal" : "Ce que touche l'hôte, en normal", touchent(v), cap(`Par an, ${MOYENNE(v)}. Un tiers investisseur paie tout. ${n > 1 ? `Les hôtes ne paient rien et se partagent ${part(v)} des recettes, selon les kWh installés chez chacun.` : `L'hôte ne paie rien et reçoit ${part(v)} des recettes.`}`), `<div class="gestes">${P.versOnglet("prix", "Voir le plan", "", "", "pilule pleine")}${versPart}</div>`));
  }
  function leviers(v) {
    const { garanti, ans: n, source } = v.cfg.repere, but = normal(v, "bat_rendement"), dit = `${offre(v)} par MW garantis ${ans(n)}`;
    const NOMS = un(v) ? { seules: "Batterie achetée seule", garanti: dit } : { seules: "Batteries achetées une par une", ensemble: `Achetées ensemble, à ${nb(v.etude.prix_ensemble)}${INS}€/kWh`, garanti: dit, deux: "Les deux" };
    /* Un rendement négatif : l'achat n'est pas récupéré sur la durée étudiée. Le même mot que dans les scénarios, et pas de barre. */
    const ligne = ({ cle, tri }) => { const perdu = tri === null || tri < 0, oui = atteint(v, tri); return { nom: NOMS[cle], val: perdu ? "Jamais remboursée" : taux(tri, but), ton: perdu ? "neg" : oui ? "pos" : "", de: perdu ? 0 : tri, sorte: oui ? "vert" : "" }; };
    return pan("Ce qui ferait entrer l'investisseur", mesures(v.etude.leviers.filter(x => NOMS[x.cle]).map(ligne), undefined, but),
      cap(`Rendement par an, en normal, ${part(v)} ${laisses(v)}. ${orange(vise(v))}, ${depart(v, "bat_rendement") ? "notre repère de départ" : "ton rendement visé"}.`), cap(`${nb(garanti)} : ${esc(source)}. Aucun prix français trouvé : à demander à un agrégateur.${reprend(v) ? " Dans BP, l'offre à demander est calculée en prudent : elle peut être plus haute." : ""}`));
  }
  /* Le contrat d'une centrale vient de sa date et de sa puissance, tant que Florent ne l'a pas écrit. */
  const dApres = (n, de = "") => `d'après ${n > 1 ? "des contrats supposés" : "un contrat supposé"}${de}, à confirmer`;
  const BASSE = v => `En basse tension, solaire et batterie réunis s'arrêtent à ${kw(v.cfg.seuil_bt_kw)}.`, bloquees = v => v.exclus.filter(h => h.refus === "tension");
  const deborde = v => { const l = bloquees(v); return !l.length ? "" : seule(v) ? ` Ici, il ne reste que ${kw(l[0].limite)}, moins que la plus petite batterie étudiée.` : ` Il reste trop peu de place pour ${noms(v, l)}.`; };
  function permis(v) {
    const une = seule(v), l = (x, f = () => true) => v.contrats.filter(c => c.contrat === x && f(c)).map(c => esc(v.nom(c.cle))), inconnus = l("demander"), de = n => une ? "ici" : K.de(liste(n));
    const ici = x => { const [surs, supposes] = [c => !c.suppose, c => c.suppose].map(f => l(x, f)); return surs.length + supposes.length ? ` C'est le cas ${[surs.length && de(surs), supposes.length && `${de(supposes)}, ${dApres(supposes.length)}`].filter(Boolean).join(", et ")}.` : ""; };
    return pan("Où la règle le permet", point("bon", `Chez les ${habitant(v, 2)}`, "Elle se charge librement sur le réseau. La réserve s'ouvre par un agrégateur."), ...(v.zone && !v.contrats.length ? [] : [
      point("moyen", "À la centrale, si elle vend au marché", `Complément de rémunération, vente libre ou ancien contrat arrêté. Possible avec un comptage séparé. Si elle se charge sur le réseau, ce qu'elle rend ne compte plus dans la boucle.${ici("possible")}`),
      point("moyen", "À la centrale, sur la ligne du solaire", `Ajoutée sur devis d'Enedis, sans ligne neuve, tant que le tout ne dépasse pas la puissance de raccordement actuelle : un appareil bride la batterie quand le solaire prend la place. ${BASSE(v)}${deborde(v)}`),
      point("non", "À la centrale, en obligation d'achat", `Charge au solaire seulement, donc hors du groupe : il ne reste que les ${habitant(v, 2)}.${ici("achat")}`)]),
      inconnus.length ? `<p>${une ? "Contrat" : `Contrat ${K.de(liste(inconnus))}`} à demander au producteur avant d'y poser une batterie.</p>` : "", cap("Sources : photovoltaique.info, 06/10/2026. CRE, 05/03/2026. Enedis, 25/08/2026. Règles de RTE, 01/01/2026."));
  }
  /* Aucun hôte possible ici : ce qui bloque, ligne par ligne. */
  function aucun(v) {
    /* Une centrale écartée par son contrat est assez grosse : on dit ce qui la bloque. */
    const bloques = x => v.exclus.filter(h => h.refus === x), achats = bloques("achat"), supposes = achats.filter(h => v.contrats.find(c => c.cle === h.cle)?.suppose), dou = supposes.length ? ` ${dApres(supposes.length, supposes.length < achats.length ? ` pour ${noms(v, supposes)}` : "")}` : "";
    const raisons = [achats.length && `À la centrale, en obligation d'achat${dou} : charge au solaire seulement, donc hors du groupe.`, bloques("demander").length && "Contrat à demander au producteur avant d'y poser une batterie.", bloquees(v).length && `À la centrale : ${BASSE(v)}${deborde(v)}`].filter(Boolean);
    return [`<p>Aucun ${v.ecartes.length ? "site disponible" : `${raisons.length ? "voisin" : "site"} assez gros`} pour une batterie.</p>`, ecartes(v), ...raisons.map(cap), ...sortis(v).map(h => sortie(v, h))];
  }
  function analyse(v) {
    if (!v.cfg) return ""; if (!v.possibles.length) return v.zone ? groupeVide(v) : colle(pan("Une batterie commune ?", ...aucun(v)));
    return colle((v.etude ? commune(v) + leviers(v) : pan("Une batterie commune ?", AUCUNE, dejaHote(v), `<div class="gestes">${versTailles(v)}</div>`)) + permis(v));
  }

  /* ---------- Un écran sans rien à montrer ---------- */
  const versListe = `<button class="pilule" type="button" data-fiche="batListe" data-f="bat-liste">Choisir des sites</button>`, vider = `<button class="pilule" type="button" data-fiche="batVider" data-f="bat-vider">Vider le groupe</button>`;
  /* Le groupe de la zone sans aucun site qui tienne : chaque site choisi garde sa ligne, avec sa raison, et le champ qui peut le faire revenir. */
  const REFUS = { achat: "en obligation d'achat, la batterie se chargerait au solaire seulement", demander: "contrat à demander au producteur" }, pourquoi = (v, h) => REFUS[h.refus] || tropPetit(v, h);
  const perdus = v => v.exclus.map(h => cap(raison(v, h)) + (h.refus === "ligne" ? ligne(v, h, true) : ""));
  function groupeVide(v) {
    return colle(pan("Ton groupe de sites", `<p>${v.exclus.length ? `Aucun de tes sites choisis ne peut héberger une batterie aujourd'hui.` : "Aucun site choisi."}</p>`, ...perdus(v), `<div class="gestes">${versListe}${v.exclus.length ? vider : ""}</div>`));
  }
  /* Prospect, BP et Paramètres sans hôte, ou sans batterie : la fiche n'a jamais d'onglet blanc. */
  const rien = v => !v.cfg ? "" : !v.possibles.length ? v.zone ? groupeVide(v) : colle(pan("Une batterie commune", "<p>Aucun site ne peut en héberger une aujourd'hui.</p>", `<div class="gestes">${P.versOnglet("centrale", "Voir pourquoi", "", "", "pilule")}</div>`)) : colle(pan("Une batterie commune", AUCUNE, `<div class="gestes">${versTailles(v)}</div>`));
  /* L'en-tête : combien de sites, puis lesquels pour un groupe de la zone, ou la centrale à laquelle elle tient. */
  function titre(v) {
    const n = v.groupe.length, l = v.groupe.map(h => v.nom(h.cle)), qui = n > 3 ? `${l.slice(0, 2).join(", ")} et ${mot(n - 2)} autres` : liste(l);
    return [n > 1 ? `Batterie commune, ${nb(n)} sites` : n ? "Batterie, un site" : "Batterie", v.zone ? n ? `${qui}, ${kw(v.etude.kw)}` : "Ton groupe de sites" : `${v.sujet}, ${n ? kw(v.etude.kw) : "aucune batterie choisie"}`];
  }

  /* ---------- La carte de la fiche solaire ---------- */
  /* v.court : rendu de Batterie.bref, null sans batterie. Le bouton disparaît seulement s'il n'y a rien à voir ni à corriger. */
  function carte(v) {
    if (!v.cfg) return ""; const voir = `<div class="gestes"><button class="pilule" type="button" data-fiche="batterie" data-f="bat-voir">Ouvrir la batterie</button></div>`, t = "Et une batterie ?";
    if (!v.possibles.length) return colle(pan(t, ...aucun(v), v.ecrits || serres(v).length ? voir : "")); if (!v.court) return colle(pan(t, AUCUNE, dejaHote(v), voir));
    const c = v.groupe.filter(h => h.centrale).length, n = v.groupe.length - c, ou = [c && (seule(v) ? "sur la ligne du solaire" : c > 1 ? `sur ${mot(c)} centrales` : "sur une centrale"), n && `chez ${n > 1 ? mot(n) : "un"} ${habitant(v, n)}`].filter(Boolean);
    return colle(pan(t, `<p>${kw(v.court.kw)} possibles ici, ${liste(ou)}.</p>`, cap(`${phrase(v, v.court)} Estimé${doutes(v) ? ` : ${doutes(v)}` : ""}.`), dejaHote(v), voir));
  }

  /* ---------- L'accueil : où poser une batterie ---------- */
  /* v : { cfg, hyp, sites, centrales : rendus de Batterie.classer, exclues : les centrales refusées, revoir : les sites choisis qui ne tiennent plus et ceux que leur raccordement écarte, a_part : le groupe a ses propres réglages, compte : rendu de Batterie.compter, seuls : sites sans centrale de la zone à côté, alertes, filtre, tout, toutes, nom, lieu: cle => commune, aussi, zone_de, centrale_de }. */
  const MONTRES = 10, FILTRES = [["tous", "Tous"], ["pres", "Près d'une centrale"], ["sans", "Sans centrale"]];
  const LOIN = "Aucune centrale de la zone à côté";      // l'app ne connaît que la zone ouverte : une autre peut en avoir une
  const raison = (v, h) => `${nom(v, h)} : ${pourquoi(v, h)}.`;
  const ligneCap = t => t ? `<span class="cap">${t}</span>` : "";
  function rangee(v, h) {
    const note = h.centrale ? `${esc(v.lieu(h.cle))}, ${kw(h.solaire)} de solaire` : [esc(v.lieu(h.cle)), ACTIVITES[h.secteur]].filter(Boolean).join(", "), pres = h.centrale ? "" : v.aussi(h.cle) ? "Près d'une centrale" : LOIN;
    return `<li><label class="bat-l"><input type="checkbox" data-site="${esc(h.cle)}" data-f="bl-${esc(h.cle)}"${h.choisi ? " checked" : ""}><span><strong>${esc(v.nom(h.cle))}</strong><span class="cap">${note}</span>${ligneCap(pres)}${h.retire ? ligneCap("Dans ton groupe, taille à 0 : pas de batterie ici.") : ""}${h.pris ? ligneCap(`Une batterie y est déjà prévue, ${ailleurs(v, h)}.`) : ""}</span><span class="nb"><b>${kw(h.kw || h.propose)}</b><span class="cap">${rend(v, h)}</span></span></label></li>`;
  }
  /* Un site choisi qui ne tient plus se décoche ici. Un raccordement écrit qui écarte un site s'efface ici : sans cela, il sortirait de la liste pour de bon. */
  const revoir = (v, h) => `<li>${h.ecrite !== null ? `<label class="bat-l"><input type="checkbox" data-site="${esc(h.cle)}" data-f="bl-${esc(h.cle)}" checked><span><strong>${esc(v.nom(h.cle))}</strong>${ligneCap(`${grand(pourquoi(v, h))}.`)}</span></label>` : cap(raison(v, h))}${h.refus === "ligne" ? `<button class="lien" type="button" data-act="bat-ligne" data-v="${esc(h.cle)}" data-f="bll-${esc(h.cle)}" aria-label="Effacer le raccordement de ${esc(v.nom(h.cle))}">Effacer ce raccordement</button>` : ""}</li>`;
  /* Les meilleurs d'abord ; ceux que Florent a cochés restent visibles plus bas dans la liste. */
  function rangs(v, l, max, tout, geste) {
    const vus = l.filter((h, i) => tout || i < max || h.choisi), reste = l.length - l.filter((h, i) => i < max || h.choisi).length;
    return `<ul class="bat-ll">${vus.map(h => rangee(v, h)).join("")}</ul>${reste ? `<button class="pilule" type="button" data-act="${geste}" data-f="${geste}" aria-expanded="${!!tout}">${tout ? "Replier" : reste > 1 ? `Voir les ${nb(reste)} autres` : "Voir le dernier"}</button>` : ""}`;
  }
  function accueil(v) {
    const { sites: l, centrales: c, compte: x } = v, n = l.length, montres = l.filter(h => v.filtre === "tous" || (v.filtre === "pres") === v.aussi(h.cle) > 0);
    const visent = x.atteignent > 1 ? `${nb(x.atteignent)} sites atteignent` : x.atteignent ? "Un site atteint" : "Aucun site n'atteint", finissent = `${x.positifs ? nb(x.positifs) : "Aucun"} sur ${nb(n)} ${x.positifs > 1 ? "finissent" : x.positifs ? "finit" : "ne finit"} au-dessus de zéro`;
    const bilan = n ? `${visent} ${vise(v)} en normal. ${finissent}.` : `Aucun consommateur ne prend ${kw(v.cfg.kw_min)} ${presque(v)}.`;
    const haut = pan("Où poser une batterie", `<p class="phrase">${bilan}</p>`, v.seuls ? cap(`${v.seuls > 1 ? `${nb(v.seuls)} n'ont` : "Un site n'a"} aucune centrale de la zone à côté : la réserve se vend sans boucle.`) : "", n ? cap(`Estimé, chaque site compté seul${doutes(v) ? ` : ${doutes(v)}` : ""}.`) : "", v.a_part ? cap("Ton groupe a ses propres réglages : ils comptent dans la barre, pas dans cette liste.") : "", cap("Coche des sites : leurs batteries n'en font qu'une pour le marché."));
    const aRevoir = v.revoir.length ? `<div class="pan"><h3>À revoir <span class="nb">${nb(v.revoir.length)}</span></h3><ul class="bat-ll bat-revoir">${v.revoir.map(h => revoir(v, h)).join("")}</ul></div>` : "";
    const consommateurs = !n ? "" : `<div class="pan"><h3>Consommateurs assez gros <span class="nb">${nb(n)}</span></h3><div class="seg fixe" role="radiogroup" aria-label="Filtrer les sites">${FILTRES.map(([k, t]) => `<button type="button" role="radio" aria-checked="${k === v.filtre}" tabindex="${k === v.filtre ? 0 : -1}" data-act="bat-filtre" data-v="${k}" data-f="bat-filtre-${k}">${t}</button>`).join("")}</div>${cap("Dans la zone et aux alentours. Un même site peut aussi apparaître dans une autre zone.")}${montres.length ? rangs(v, montres, MONTRES, v.tout, "bat-tous") : cap("Aucun site dans ce filtre.")}</div>`;
    const combien = (r, t, des = t) => { const k = v.exclues.filter(h => h.refus === r).length; return k ? `${nb(k)} ${k > 1 ? des : t}` : ""; }, exclues = liste([combien("tension", "sans place en basse tension"), combien("petit", "trop petite", "trop petites"), combien("achat", "en obligation d'achat"), combien("demander", "au contrat à demander")].filter(Boolean));
    const producteurs = !c.length && !exclues ? "" : `<div class="pan"><h3>Centrales possibles <span class="nb">${nb(c.length)}</span></h3>${cap("Une batterie commune peut réunir une centrale et des consommateurs.")}${c.length ? rangs(v, c, MONTRES / 2, v.toutes, "bat-toutes") : ""}${exclues ? cap(`Les autres ne peuvent pas : ${exclues}.`) : ""}</div>`;
    return colle(haut + aRevoir + consommateurs + producteurs);
  }
  /* La barre du groupe, tant qu'un site est choisi. court : rendu de Batterie.bref, null si aucun ne tient plus. n : les sites qui ont une batterie, ecrits : tous ceux qui sont choisis, revoir : ceux qui ne tiennent plus. */
  const barre = (v, { court, n, ecrits, revoir: k = 0 }) => !ecrits ? "" : colle(`<div><b>${court ? `${n > 1 ? `Groupe de ${nb(n)} sites` : "Un site"}, ${kw(court.kw)}` : "Ton groupe, aucune batterie"}</b><span class="cap">${court ? `${rend(v, court)} en normal, estimé${k ? `. ${k > 1 ? `${nb(k)} sites` : "Un site"} à revoir` : ""}` : `${ecrits > 1 ? `${nb(ecrits)} sites choisis` : "Un site choisi"}, à revoir`}</span></div><button class="pilule pleine" type="button" data-act="bat-groupe" data-f="bat-groupe">Ouvrir</button>`);

  /* ---------- Prospect ---------- */
  const ORIGINES = { "mesuré": "mesurés", "confirmé par toi": "confirmés par toi", "mesuré sur sa courbe": "mesurés sur sa courbe", "ajouté par toi": "donnés par toi", "relevé sur un DPE": "relevés sur un DPE", "estimé": "estimés" }, CONFIANCES = { A: "mesurés", B: "relevés sur un DPE" };
  const ACTIVITES = { INDUSTRIE: "industrie", TERTIAIRE: "tertiaire", AGRICULTURE: "agriculture" };
  function prospect(v) {
    if (!v.cfg || !v.possibles.length) return "";
    const l = voisins(v.possibles), choisis = voisins(v.groupe), pris = new Set(choisis.map(h => h.cle)), libres = l.filter(h => !pris.has(h.cle)), gagne = h => v.etude.scenarios.map(s => s.hotes[v.groupe.findIndex(x => x.cle === h.cle)]);
    const menus = voisins(petits(v)), dit = (h, i) => !i || h.reduite || h.refus === "ligne", vus = menus.filter((h, i) => v.tout || dit(h, i)), caches = menus.length - menus.filter(dit).length, centrales = sortis(v).filter(h => h.centrale); let rang = 0;
    const pres = h => { const n = v.aussi(h.cle); return n ? `Près ${n > 1 ? `de ${nb(n)} centrales` : "d'une centrale"}` : LOIN; }, conso = h => `${mwh(h.kwh_an / 1000)} par an, ${ORIGINES[h.source] || CONFIANCES[h.confiance] || "estimés"}`, compteurs = h => !surUn(h) ? "" : h.source === "confirmé par toi" ? `Taille calculée ${surUn(h)}` : `${nb(h.compteurs)} compteurs : limite divisée`;
    const ligne = (h, notes, droite, dit) => `<tr><td class="cap nb">${h.centrale ? "" : ++rang}</td><th scope="row">${nom(v, h)}${ACTIVITES[h.secteur] ? `, ${ACTIVITES[h.secteur]}` : ""}<span class="cap">${notes.filter(Boolean).join(". ")}</span></th><td class="nb">${droite}</td>${dit}</tr>`;
    const possible = (h, droite, dit) => ligne(h, [conso(h), compteurs(h) || h.averifier && "Compteurs à vérifier", v.zone ? pres(h) : !h.boucle && "Hors de la boucle", h.pris && `Une batterie est déjà prévue chez lui, ${ailleurs(v, h)}.`], droite, dit), gris = t => `<td class="cap">${t}</td>`;
    const groupe = (titre, lignes) => lignes.length ? `<tbody>${titre ? `<tr><th colspan="4" scope="rowgroup"><span class="repere">${titre}</span></th></tr>` : ""}${lignes.join("")}</tbody>` : "";
    const retenus = groupe("", choisis.map(h => { const x = gagne(h)[1]; return possible(h, kw(h.kw), `<td class="nb ${K.couleur(x)}">${euro(x)}</td>`); })), aussi = groupe(retenus ? "Possibles aussi" : "Possibles", libres.map(h => possible(h, kw(h.limite), gris("au plus"))));
    const trop = groupe("Trop petits aujourd'hui", [...centrales, ...vus].map(h => ligne(h, h.centrale ? [`Retirée : ${tropPetit(v, h)}.`] : [conso(h), compteurs(h), h.reduite ? `Retiré : ${tropPetit(v, h)}.` : h.refus === "ligne" && `${grand(tropPetit(v, h))}.`], kw(h.limite), gris(["tension", "ligne"].includes(h.refus) ? "de place" : h.centrale ? "trop petite" : "trop petit"))));
    const voir = caches ? `<button class="pilule" type="button" data-fiche="batTout" data-f="bat-tout" aria-expanded="${!!v.tout}">${v.tout ? "Replier" : caches > 1 ? `Voir les ${nb(caches)} autres` : "Voir le dernier"}</button>` : "";
    const producteurs = v.groupe.filter(h => h.centrale), centrale = producteurs.map(h => `${seule(v) ? "La centrale" : nom(v, h)} touche ${somme(gagne(h)[1])}.`).join(" "), dehors = x => !v.zone && l.some(h => !h.boucle && h.etat === x), heberge = "Il peut quand même héberger une batterie.";
    const autres = v.zone ? "" : choisis.map(h => [h, v.aussi(h.cle)]).filter(([, n]) => n > 0).map(([h, n]) => cap(`<b>${nom(v, h)}.</b> Aussi voisin ${n > 1 ? `de ${nb(n)} autres centrales` : "d'une autre centrale"} : une seule batterie possible par site.`)).join("");
    const qui = pan(v.zone ? "Les sites de ton groupe" : "Qui peut rejoindre la batterie commune", `<p class="phrase">${l.length ? nb(l.length) : "Aucun"} ${habitant(v, l.length)}${v.zone ? producteurs.length ? `, ${producteurs.length > 1 ? `${nb(producteurs.length)} centrales` : "une centrale"}` : "" : ` sur ${nb(v.total)}`}</p>`, v.groupe.length ? "" : AUCUNE, cap(`Il faut un site qui consomme au moins ${kw(v.cfg.kw_min)} presque tout le temps. Sinon la batterie renverrait du courant sur le réseau.`), l.length ? "" : ecartes(v),
      retenus || aussi || trop ? `<table class="bat-t"><thead><tr><th colspan="2" scope="col">${grand(habitant(v))}</th><th scope="col">Batterie</th><th scope="col">Il touche</th></tr></thead>${retenus}${aussi}${trop}</table>` : "", `<div class="gestes">${voir}${versTailles(v)}${v.zone ? versListe : ""}</div>`,
      choisis.length ? cap(`Par an, en normal, ${MOYENNE(v)}, sans rien acheter : sa part des ${part(v)} ${laisses(v)}, selon les kWh posés chez lui. ${centrale ? centrale + " " : ""}Estimé${doutes(v) ? ` : ${doutes(v)}` : ""}.`) : v.zone && centrale ? cap(`${centrale} Par an, en normal, ${MOYENNE(v)}. Estimé${doutes(v) ? ` : ${doutes(v)}` : ""}.`) : "", ...(v.zone ? v.exclus.filter(h => REFUS[h.refus]).map(h => cap(raison(v, h))) : []),
      dehors("prix") ? cap(`Hors de la boucle : au prix du solaire actuel, il n'y gagne pas assez. ${heberge}`) : "", dehors("optimum") ? cap(`Hors de la boucle : l'optimum choisi ne le retient pas. ${heberge}`) : "", autres);
    return colle(qui + consommations(v, [...l, ...vus]) + demander(v, choisis, gagne));
  }
  /* Une limite arrêtée à la plus grande batterie étudiée n'est pas la consommation du site. */
  function consommations(v, l) {
    if (!l.length) return ""; const { kw_min: mini, kw_max: maxi } = v.cfg, vraies = l.filter(h => h.courbe), n = vraies.length;
    const courbes = n === l.length ? `D'après ${n > 1 ? "leurs vraies courbes" : "sa vraie courbe"}.` : n ? `Courbes types, sauf pour ${noms(v, vraies)} : ${n > 1 ? "leurs vraies courbes sont connues" : "sa vraie courbe est connue"}.` : l.length > 1 ? "Courbes types, pas leurs vraies courbes." : "Courbe type, pas sa vraie courbe.";
    return pan(`Ce que chaque site consomme ${presque(v)}`, mesures(l.map(h => ({ nom: brut(v, h), val: kw(h.consomme) + (h.consomme >= maxi ? " ou plus" : ""), cap: !h.courbe && h.compteurs > 1 ? "par compteur" : "", de: h.consomme, sorte: h.refus ? "gris" : "" })), undefined, mini), cap(`${orange(kw(mini))}, la taille minimum étudiée. ${courbes}`));
  }
  function demander(v, choisis, gagne) {
    if (!choisis.length) return ""; const h = choisis.reduce((a, b) => b.kw > a.kw ? b : a), reste = choisis.filter(x => x !== h), [bas, milieu, haut] = gagne(h);
    /* Une offre sur toute la durée étudiée ne laisse plus de place au marché : pas de fourchette. */
    const l = [["S'il accepte d'héberger", `${somme(milieu)} par an ${MOYENNE(v)}, en normal${v.etude.declin[v.groupe.findIndex(x => x.cle === h.cle)] ? " : plus au début, moins à la fin" : ""}.${centaine(bas) === centaine(haut) ? "" : ` De ${centaine(bas)} à ${somme(haut)} selon le marché.`} Il ne paie rien.`], ["Son accord écrit", "RTE le demande pour mettre son site dans un groupe de réserve."],
      ["Qui paie l'électricité de la batterie", "La batterie passe par son compteur : sa facture change. L'investisseur doit la compenser, c'est à écrire au contrat."], ["Son contrat d'électricité", "À prix fixe, un opérateur peut quand même vendre ses décalages de consommation. À confirmer avec lui."],
      ...(h.courbe ? [] : [["Combien de compteurs à son adresse", "La batterie se pose derrière un seul. Enedis ne publie que le total."], ["Sa vraie courbe de consommation", `Elle confirme ${h.consomme >= v.cfg.kw_max ? `qu'il consomme au moins ${kw(h.consomme)}` : `les ${kw(h.consomme)}`}, donc la taille de la batterie.`]]),
      ...(h.ligne === null ? [["Sa puissance de raccordement", "En se chargeant, la batterie s'ajoute à sa consommation. Écris-la dans Paramètres : la taille s'adapte."]] : []), ["Sa puissance souscrite", `Si la recharge la dépasse, son abonnement monte : environ ${nb(reg(v, "bat_abonnement").prudent)}${INS}€ par kW et par an, non comptés ici.`], ["Une place dehors", "7 m entre deux blocs dans le projet de règle, pas encore paru."], ["L'avis de son assureur", "Aucun critère français publié trouvé."]];
    return pan(`À demander à ${nom(v, h)}`, `<div class="points coches bat-q"><ul>${l.map(([t, d]) => `<li><span>${t}</span><span class="cap">${d}</span></li>`).join("")}</ul></div>`, reste.length ? cap(`Les mêmes questions valent pour ${noms(v, reste)}.`) : "");
  }

  /* ---------- BP ---------- */
  /* Un contrat de voisin inconnu : ce qui change s'il paie un prix fixe. Rien à dire si les trois montants restent ceux du dessus : une offre sur toute l'étude, ou aucun retrait. */
  function siFixe(v) {
    if (!v.etude.fixe || v.etude.fixe.every((x, i) => signe(x) === signe(v.etude.scenarios[i].solde))) return ""; const l = voisins(v.groupe), x = l.filter(h => h.fixe === null), n = x.length, qui = n < l.length ? noms(v, x) : `${n > 1 ? "les" : "le"} ${habitant(v, n)}`;
    return avis(`<b>Si ${qui} paie${n > 1 ? "nt" : ""} un prix fixe</b> : ${liste(v.etude.fixe.map(signe))}${INS}€ par an. Il faut alors un opérateur qui vende ${n > 1 ? "leurs" : "ses"} décalages.`);
  }
  function hotesBp(v) {
    const e = v.etude, l = v.groupe.map((h, i) => `<div${i ? ' class="papier"' : ""}><h4>${[nom(v, h), kw(h.kw), estimee(h)].filter(Boolean).join(", ")}</h4>${un(v) ? "" : cap(`${nb(e.parts[i])}${INS}% de la part commune`)}${trio(e.scenarios.map(s => ({ t: SCENARIOS[s.nom], v: euro(s.hotes[i]), ton: K.couleur(s.hotes[i]) })))}</div>`);
    return pan(un(v) ? "L'hôte, par an" : "Les hôtes, par an", cap(`${grand(MOYENNE(v))}. ${un(v) ? "Il ne paie rien." : "Ils ne paient rien. La part commune est divisée selon les kWh installés."} Avant ${un(v) ? "son" : "leur"} impôt${gonfle(v)}.`), ...l, `<div class="gestes">${versPart}</div>`);
  }
  /* « Rien » a deux sens : null, il n'y arrive jamais ; 0, il y arrive seulement s'il ne laisse rien. Quand les deux sont là, chacun est nommé. */
  function siRien(v) {
    const cas = [[null, `il n'atteint pas ${vise(v)}, même sans rien laisser.`], [0, `il atteint ${vise(v)} seulement s'il ne laisse rien.`]].map(([x, t]) => [v.etude.scenarios.filter((s, i) => v.etude.part[i] === x).map(s => s.nom), t]).filter(([l]) => l.length);
    return cas.map(([l, t]) => `« Rien »${cas.length > 1 ? ` en ${liste(l)}` : ""} : ${t} `).join("");
  }
  function laisser(v) {
    const deux = v.etude.part_deux, dernier = deux.findLastIndex(x => x), l = liste(deux.map((x, i) => x ? i === dernier ? pct(x) : dec(x) : "rien"));
    return pan(`Combien peut-il laisser ${auxHotes(v)} ?`, parts(v), cap(`La plus grande part qui lui laisse ${vise(v)} par an. ${siRien(v)}Avec ${offre(v)} garantis ${ans(v.cfg.repere.ans)}${un(v) ? "" : " et un achat groupé"} : ${l}.`));
  }
  /* Ce que fait le prix du marché, d'un prix de départ à un plancher qu'il n'atteint pas toujours par le haut. */
  function chemin(v) {
    const [x, baisse, bas] = ["bat_depart", "bat_baisse", "bat_plancher"].map(k => normal(v, k)), sol = nb(bas), mesure = depart(v, "bat_baisse") && reg(v, "bat_baisse").mesure;
    if (x === bas) return `Le marché reste au plancher de ${sol}`; if (x < bas) return baisse ? `Le marché part de ${nb(x)}, sous le plancher, et remonte vers ${sol}` : `Le marché reste à ${nb(x)}, sous le plancher de ${sol}`;
    return baisse ? `La réserve baisse de ${pct(baisse)} par an${mesure ? `, comme ${esc(mesure)}` : ""}, jusqu'au plancher de ${sol}` : `La réserve ne baisse pas. Plancher de ${sol}`;
  }
  function revenu(v) {
    const e = v.etude, { rembourser, viser } = e.necessaire, n = duree(v), moyen = un(v) ? "" : " en moyenne", chiffre = (t, x, note) => ({ t, v: x === null ? "Aucun" : nb(x), ton: x === null ? "neg" : "", note: x === null ? "" : note }), moyenne = "en moyenne, avant l'agrégateur";
    /* Les offres supposent le scénario prudent une fois la garantie finie ; les autres chiffres, le scénario normal. Chaque phrase le dit. */
    const suite = reprend(v), inflation = normal(v, "bat_inflation"), suffit = x => `${nb(x)} garantis pendant ${ans(n)} suffisent${suite ? ` si le marché suit ensuite le scénario prudent${e.marche_bas ? ` : au moins ${nb(e.marche_bas)}${INS}k€ par MW${inflation ? ", plus l'inflation" : ""}` : ""}` : ""}.`, enNormal = "si le marché suit le scénario normal";
    const groupe = e.offre_groupe === null || un(v) || normal(v, "bat_prix") || normal(v, "bat_groupe") ? "" : e.offre === null ? `Avec un achat groupé, ${suffit(e.offre_groupe)}` : `Avec un achat groupé : ${nb(e.offre_groupe)}.`, max = e.prix_max === null ? "" : `${nb(e.prix_max)}${INS}€/kWh`, paye = nb(e.prix_moyen) + moyen;
    const voies = e.offre === null && !groupe && !max ? "Aucun prix ne suffit." : [e.offre === null ? `${suite ? "En prudent, aucune" : "Aucune"} offre garantie ne suffit.` : suffit(e.offre), groupe, max && (e.prix_max < e.prix_moyen ? `Autre voie, sans garantie, ${enNormal} : acheter à ${max}, au lieu de ${paye}.` : `Sans garantie, ${enNormal}, un achat jusqu'à ${max} suffit : c'est ${paye} ici.`)].filter(Boolean).join(" ");
    const egaux = viser !== null && Math.round(viser) === e.offre ? ` Les deux ${nb(e.offre)} sont égaux par hasard : l'un sur ${ans(v.cfg.duree)}, l'autre sur ${nb(n)}.` : "";
    const marche = mesures(e.courbe.map(([an, x], i) => ({ nom: i ? String(an) : `${an}, ${depart(v, "bat_depart") ? "estimé" : "ton chiffre"}`, val: nb(x), de: x, sorte: i ? "" : "gris" })), undefined, viser);
    return pan("Combien faut-il gagner ?", trio([chiffre("Pour se rembourser", rembourser, moyenne), chiffre(`Pour gagner ${vise(v)}`, viser, moyenne), chiffre(`À demander, garanti ${ans(n)}`, e.offre, `net de l'agrégateur, pour ${vise(v)}`)]), cap(`En k€ par MW et par an, ${part(v)} ${laisses(v)}. Les deux premiers sont calculés en normal${suite ? ", l'offre en prudent" : ""}.${egaux}`), cap(voies), e.offre === null && !groupe ? "" : cap([inflation && "Une offre est comptée sans hausse avec l'inflation.", (normal(v, "bat_reseau") || normal(v, "bat_abonnement")) && "Ces prix couvrent les frais de réseau, que l'investisseur paie en plus de l'agrégateur."].filter(Boolean).join(" ")),
      partie("Ce que le marché paierait, en normal", marche, cap(`k€ par MW et par an. ${viser === null ? "" : `${orange(nb(viser))}. `}${chemin(v)} : revente jour et nuit, plus la prime de capacité.${inflation ? ` L'inflation s'ajoute, ${pct(inflation)} par an.` : ""}`)));
  }
  /* Chaque marché, du plus gros au plus petit, puis ce que la saison change. Les périodes ne comptent que les marchés calculés par nous. */
  const passe = v => pan(`Ce que le marché aurait payé en ${v.cfg.annee_prix}`, mesures(v.cfg.marches.map(([t, x, origine]) => ({ nom: t, val: nb(x), cap: origine, de: x }))),
    cap(`${nb(v.cfg.marches.reduce((s, x) => s + x[1], 0))}${INS}k€ par MW et par an en tout, avant la part de l'agrégateur.`),
    partie("Selon la saison, marchés calculés seulement", mesures(v.cfg.marche.map(([t, x]) => ({ nom: t, val: nb(x), de: x }))), cap("k€ par MW, comme si toute l'année ressemblait à la saison.")), cap(esc(v.cfg.marche_source)));
  function premiere(v) {
    const { un: x, courbe } = v.etude, garanti = normal(v, "bat_garanti"), usure = normal(v, "bat_usure"), impot = normal(v, "bat_impot"), moins = (t, y, note = "") => ({ nom: t, val: retrait(y), cap: note, de: Math.abs(y), sorte: "gris" });
    const prix = garanti ? `${nb(garanti)}${INS}k€ par MW` : `${nb(courbe[1][1])}${INS}k€ par MW${v.groupe.some(h => h.fixe) ? ", moins le retrait à prix fixe" : ""}`, suite = liste([courbe.at(-1)[1] < courbe[1][1] && "le marché baisse", usure && `la batterie perd ${dec(usure)} point${usure >= 2 ? "s" : ""} de capacité par an`].filter(Boolean));
    return pan("La première année, en normal", mesures([{ nom: garanti ? "Offre garantie" : "Réserve et marché", val: somme(x.brut), cap: prix, de: x.brut }, ...(x.place ? [moins("Place laissée au solaire", x.place, "Une seule ligne pour les deux")] : []), moins("Part de l'agrégateur", x.agregateur, garanti ? "Déjà déduite" : pct(normal(v, "bat_agregateur"))), ...(x.reseau ? [moins("Frais de réseau", x.reseau, v.groupe.some(h => h.centrale) && normal(v, "bat_abonnement") ? "Énergie et puissance souscrite" : "Énergie perdue à la charge")] : []), moins(un(v) ? "Part de l'hôte" : "Part des hôtes", x.hotes, `${part(v)} du reste`),
      moins("Entretien et assurance", x.entretien), moins(`${v.etude.raccordement ? "Achat et raccordement, étalés" : "Achat, étalé"} sur ${ans(v.cfg.duree)}`, x.achat), ...(impot ? [moins("Impôt", x.impot, `${pct(impot)} du bénéfice`)] : []), { nom: "Reste à l'investisseur", val: euro(x.reste), ton: K.couleur(x.reste), de: x.reste, sorte: "vert" }]), cap([garanti && `Garantie pendant ${ans(duree(v))}.`, suite && !(garanti && duree(v) >= v.cfg.duree) && `Ensuite ${suite}.`].filter(Boolean).join(" ")));
  }
  /* Réserve et solaire partagé ne s'additionnent jamais : deux barres, et c'est dit. */
  function boucle(v) {
    if (v.zone) return pan("Effet sur la boucle", cap("Aucun : ce groupe vend de la réserve, il ne partage pas de solaire. Pour une batterie dans une boucle, ouvre-la depuis la fiche de la centrale.")); if (!v.energie) return ""; const { gardes: g, tous: t } = v.energie, dedans = v.groupe.filter(h => h.boucle), dehors = v.groupe.filter(h => !h.boucle), plusieurs = dedans.length > 1, chez = l => liste(l.map(h => h.centrale && seule(v) ? "de la centrale" : K.de(nom(v, h))));
    const toutes = un(v) ? "la batterie" : `les ${mot(v.groupe.length)} batteries`, lesquelles = !dehors.length ? un(v) ? `la batterie ${chez(dedans)}` : toutes : `${plusieurs ? "les seules batteries" : "la seule batterie"} ${chez(dedans)}`, rien = x => Math.round(x) === 0;
    const reserve = { nom: "En réserve", val: mwh(0), cap: "L'énergie partagée ne change pas", de: 0 }, solaire = g && { nom: "En solaire partagé seulement", val: `${rien(g.plus_mwh) ? "" : "+"}${mwh(g.plus_mwh)} par an`, cap: `Sur ${nb(g.deja_mwh)} partagés aujourd'hui`, de: g.plus_mwh };
    const argent = () => {
      if (g.gain === null && g.prix === null) return "Gain inconnu : ses voisins ne reçoivent aucun solaire."; if (rien(g.surplus_mwh)) return "Tout le solaire est déjà partagé : une batterie n'ajouterait rien.";
      if (g.gain === null) return `Gain inconnu : il manque ${v.crete_inconnue ? "la puissance crête de la centrale" : "son prix de vente"}.`;
      return `Ce solaire se vendait déjà ${nb(g.vente)}${INS}€/MWh. Partagé, il rapporterait ${K.couleur(g.gain) === "neg" ? "moins que vendu." : `au plus ${somme(g.gain)} par an, pour ${somme(g.cout_an)} de coût${g.gain < g.cout_an ? ` : il ne paie pas ${plusieurs ? "les batteries" : "la batterie"}` : ""}.`}`;
    };
    const absent = dedans.length ? "Aucun voisin n'est dans la boucle au prix actuel : la batterie ne change rien au solaire partagé." : un(v) ? "Cette batterie n'est pas dans la boucle au prix actuel." : "Aucune de ces batteries n'est dans la boucle au prix actuel.";
    const dit = !g ? cap(absent) : cap(`Avec ${g.nombre > 1 ? `les ${nb(g.nombre)} voisins` : "le seul voisin"} de la boucle et ${lesquelles}. ${dehors.length ? `${noms(v, dehors)} ${dehors.length > 1 ? "n'y sont" : "n'y est"} pas. ` : ""}Barre entière : ${mwh(g.surplus_mwh)} de surplus par an. Les deux usages ne s'additionnent pas.`) + cap(argent());
    const entraient = !t || t.nombre <= (g?.nombre ?? 0) ? "" : partie(t.nombre > 1 ? `Si les ${nb(t.nombre)} voisins entraient` : "Si le seul voisin entrait", cap(`${mwh(t.deja_mwh)} partagés sans aucune batterie${rien(t.surplus_mwh) ? ", et plus rien à rattraper." : `. Il ne resterait que ${mwh(t.surplus_mwh)} de surplus : ${toutes} en rattraperai${un(v) ? "t" : "ent"} ${nb(t.plus_mwh)}.`}`));
    return pan("Effet sur la boucle", mesures([reserve, ...(g ? [solaire] : [])], g?.surplus_mwh ?? 1), dit, entraient, cap(`Estimé, année ${v.energie.annee}.`));
  }
  const bp = v => !v.cfg || !v.etude ? "" : colle(pan("L'investisseur, par an", scenarios(v, true), resume(v, `, départ en ${v.etude.annee}`, doutes(v) && ` ${grand(doutes(v))}.`), siFixe(v)) + hotesBp(v) + laisser(v) + revenu(v) + passe(v) + premiere(v) + boucle(v));

  /* ---------- Paramètres ---------- */
  /* La valeur écrite en face d'un curseur : celle d'un réglage, d'un hôte, ou du groupe (bat_kw, bat_achat). */
  function lu(v, cle) {
    if (cle === "bat_kw") return kw(v.etude?.kw ?? 0); if (cle === "bat_achat") return somme(v.etude?.achat ?? 0);
    const r = reg(v, cle); if (!r) return kw(v.possibles.find(h => h.cle === cle)?.kw ?? 0);
    const x = normal(v, cle); return cle === "bat_garanti" && !x ? "Aucune offre" : r.unite[0] === "%" ? pct(x) : r.unite === "ans" ? ans(x) : r.unite.startsWith("k€") ? `${nb(x)}${INS}k€ par MW` : `${dec(x)}${INS}${x < 2 ? r.unite.replace("points", "point") : r.unite}`;
  }
  const glissiere = (v, cle, titre, champs, f, [min, max, pas, x], note) => `<label class="regle"><span>${titre}<output class="nb" data-lu="${esc(cle)}">${lu(v, cle)}</output></span><input type="range" min="${min}" max="${max}" step="${pas}" value="${x}" ${champs} data-f="${esc(f)}" aria-valuetext="${lu(v, cle)}" style="--v:${max > min ? (x - min) / (max - min) * 100 : 0}%"></label>${note}`;
  const curseur = (v, cle) => { const r = reg(v, cle); return glissiere(v, cle, esc(r.nom), `data-bat="${cle}"`, "bat-" + cle.slice(4), [r.min, r.max, r.pas, normal(v, cle)], cap(esc(r.source))); };
  const choix = (id, titre, geste, l, choisi, cle = "") => `<div class="ligne-choix"><span id="t-${id}">${titre}</span><div class="seg fixe" role="radiogroup" aria-labelledby="t-${id}">${l.map(([x, t, f = x]) => { const o = x === choisi; return `<button type="button" role="radio" aria-checked="${o}" tabindex="${o ? 0 : -1}" data-fiche="${geste}"${cle ? ` data-cle="${cle}"` : ""} data-v="${esc(x)}" data-f="${id}-${f}">${t}</button>`; }).join("")}</div></div>`;

  /* Zéro dans les réglages veut dire « au barème » : ce n'est pas un prix. */
  const prixMin = cfg => Math.max(1, reg({ cfg }, "bat_prix").min), refus = (cfg, cle = "bat_prix") => colle(cle === "bat_ligne" ? `Écris un raccordement de 1 à ${kw(cfg.ligne_max)}.` : `Écris un prix de ${nb(prixMin(cfg))} à ${nb(reg({ cfg }, "bat_prix").max)}${INS}€/kWh.`);
  /* Les trois chiffres de l'investisseur restent en haut de l'écran pendant qu'on tire un curseur : cette carte ne garde qu'eux. Le reste défile. */
  const figee = (titre, ...l) => `<div class="pan bat-fige"><h3>${titre}</h3>${l.join("")}</div>`;
  function resultat(v) {
    if (!v.cfg || !v.possibles.length) return ""; const e = v.etude; if (!e) return colle(figee("L'investisseur", AUCUNE, cap("Monte un curseur dans « Les batteries » pour en poser une.")));
    return colle(figee("L'investisseur, par an", trio(e.scenarios.map(s => ({ t: SCENARIOS[s.nom], v: euro(s.solde), ton: ton(v, s), note: rend(v, s) })))) + pan("Le détail", cap(`Solde par an pour l'investisseur, sur ${ans(v.cfg.duree)}, achat compris, part ${un(v) ? "de l'hôte" : "des hôtes"} payée${gonfle(v)}.${doutes(v) && ` ${grand(doutes(v))}.`}`), e.croise ? avis("Ton marché normal sort de la fourchette prudent à optimiste.") : "",
      partie(un(v) ? "L'hôte, en normal" : "Les hôtes, en normal", touchent(v), cap(`Par an, ${MOYENNE(v)}, sans rien acheter.`)), partie(`La plus grande part possible pour ${un(v) ? "l'hôte" : "les hôtes"}`, parts(v), cap(`Pour que l'investisseur garde ${vise(v)} par an. Sinon, offre à demander${reprend(v) ? ", calculée en prudent" : ""} : ${e.offre === null ? "aucun prix ne suffit" : `${nb(e.offre)}${INS}k€ par MW et par an, garantis ${ans(duree(v))}, part déduite`}.`))));
  }
  function taille(v, h) {
    const ou = h.centrale ? `À la centrale${seule(v) ? "" : `, ${nom(v, h)}`}` : `Chez ${nom(v, h)}`, moins = h.reduite ? ` Ramenée à ${kw(h.kw)} : ${h.centrale ? "la centrale est moins puissante qu'avant" : h.serree ? "son raccordement ne permet pas plus" : "il consomme moins qu'avant"}.` : "";
    const note = h.centrale ? `De ${nb(v.cfg.kw_min)} à ${kw(h.maxi)}, sur le raccordement du solaire, déjà en place. 0 : pas de batterie ici.${h.solaire > v.cfg.seuil_bt_kw ? "" : ` ${BASSE(v)}`}${h.pris ? ` Une batterie y est déjà prévue, ${ailleurs(v, h)}.` : ""}` : `${kw(h.limite)} au plus, ${h.serree ? `pour tenir avec sa consommation dans ses ${kw(h.ligne)}` : h.limite >= v.cfg.kw_max ? "la plus grande batterie étudiée" : "pour ne rien renvoyer sur le réseau"}.${estimee(h) && ` ${grand([estimee(h), surUn(h)].filter(Boolean).join(", "))}.`}`;
    return glissiere(v, h.cle, ou, `data-bat="h" data-hote="${esc(h.cle)}"`, "bat-h-" + h.cle, [0, h.maxi, v.cfg.pas_kw, h.kw], cap(note + moins)) + (h.centrale ? "" : ligne(v, h));
  }
  /* Le raccordement d'un site n'est pas public : Florent l'écrit, la taille s'y adapte. Un champ vide ne limite rien, et c'est dit. */
  const ligne = (v, h, nomme = false) => `<label class="reglage"><span>Son raccordement${nomme ? `, ${nom(v, h)}` : ""}</span><span class="saisie"><input type="text" inputmode="decimal" autocomplete="off" data-bat="bat_ligne" data-site="${esc(h.cle)}" data-f="bat-l-${esc(h.cle)}" value="${h.ligne === null ? "" : nb(h.ligne)}" placeholder="à demander"><i>kW</i></span></label><p class="err" role="alert"></p>`;
  /* Un site que son raccordement écarte garde son champ : une faute de frappe se corrige ici. */
  const serres = v => v.exclus.filter(h => h.refus === "ligne"), retenus = v => v.zone ? perdus(v) : [...sortis(v), ...serres(v).filter(h => !h.reduite)].map(h => (h.reduite ? sortie(v, h) : cap(`${nom(v, h)} : ${tropPetit(v, h)}.`)) + (h.refus === "ligne" ? ligne(v, h, true) : ""));
  function batteries(v) {
    const devis = normal(v, "bat_prix"), prix = reg(v, "bat_prix"), annee = reg(v, "bat_annee"), achat = v.etude ? `<div class="reglage bat-g"><span>${un(v) ? "Batterie" : "Groupe"} de <b data-lu="bat_kw">${lu(v, "bat_kw")}</b>, achat${normal(v, "bat_raccordement") ? " et raccordement" : ""}</span><b class="nb" data-lu="bat_achat">${lu(v, "bat_achat")}</b></div>` : "";
    return pan("Les batteries", ...v.possibles.map(h => taille(v, h)), v.possibles.some(h => !h.centrale) ? cap("Son raccordement : facultatif. Sa consommation et la recharge doivent y tenir ensemble. Vide, rien n'est vérifié.") : "", ...retenus(v), achat, v.groupe.length > 1 ? choix("bat-groupe", "Prix d'achat", "batRegler", [[0, "Séparées"], [1, "Ensemble"]], normal(v, "bat_groupe"), "bat_groupe") + cap(esc(reg(v, "bat_groupe").source)) : "",
      `<label class="reglage"><span>${esc(prix.nom)}</span><span class="saisie"><input type="text" inputmode="decimal" autocomplete="off" data-bat="bat_prix" data-f="bat-prix" value="${devis ? String(devis).replace(".", ",") : ""}" placeholder="${v.etude ? nb(v.etude.prix_moyen) : ""}"><i>${prix.unite}</i></span></label>`, '<p class="err" role="alert"></p>', cap(esc(prix.source)), curseur(v, "bat_raccordement"),
      choix("bat-annee", esc(annee.nom), "batRegler", annee.choix.map(a => [a, a]), normal(v, "bat_annee"), "bat_annee"), cap(esc(annee.source)));
  }
  /* Ce qu'on sait du contrat d'électricité des hôtes, d'après les fiches des voisins. */
  function contrats(v) {
    const l = voisins(v.groupe); if (!l.length) return ""; const DITS = [[true, "à prix fixe"], [false, "au prix du marché"], [null, "inconnu, compté au prix du marché"]], ceux = x => l.filter(h => h.fixe === x), la = DITS.filter(([x]) => ceux(x).length);
    const dit = la.length === 1 ? la[0][1] : liste(la.map(([x, t]) => `${t.replace(", ", " et ")} pour ${noms(v, ceux(x))}`)).replace(/ et (inconnu|au prix du marché pour)/, ", $1");
    return point(ceux(null).length ? "moyen" : "bon", `Contrat ${l.length > 1 ? "des" : "du"} ${habitant(v, l.length)} : ${dit}`, `Il s'écrit dans la fiche du voisin, onglet Prospect de ${v.zone ? "la centrale la plus proche. Sans centrale proche, il reste inconnu" : "la centrale"}. À prix fixe, on retire ${nb(normal(v, "bat_fixe"))}${INS}k€ par MW chez lui.`);
  }
  /* Sans aucun hôte possible, rien à régler. Mais ce qui est écrit ici revient avec l'hôte : on peut toujours l'effacer. */
  const departBat = (id = "", plus = "") => `<div class="gestes"><button class="pilule" type="button" data-fiche="batDepart"${id ? ` data-v="${esc(id)}"` : ""} data-f="bat-retour">Revenir aux valeurs de départ</button>${plus}</div>`;
  function parametres(v) {
    const ici = v.zone ? "ce groupe" : v.projet ? "ce projet" : "cette centrale"; if (!v.cfg) return ""; if (!v.possibles.length) return v.zone ? groupeVide(v) : v.ecrits || serres(v).length ? colle(pan("Une batterie commune", `<p>Aucun site ne peut en héberger une aujourd'hui.</p>`, ...serres(v).map(h => cap(`${nom(v, h)} : ${tropPetit(v, h)}.`) + ligne(v, h, true)), v.ecrits ? cap(`Ce qui est écrit pour ${ici} est gardé, au cas où un site reviendrait.`) + departBat(v.id) : "")) : "";
    const l = k => k.map(x => curseur(v, x)).join("");
    return colle(`<div id="bat-resultat">${resultat(v)}</div>` + pan("Le partage", choix("bat-p", "Ces réglages valent pour", "batPortee", [[v.id, grand(ici), "ici"], ["tous", "Toutes"]], v.portee), cap(`Les tailles des batteries restent propres à ${ici}.`), v.portee === "tous" && v.propres ? cap(`${grand(ici)} a ses propres réglages : ils passent avant.`) : "", l(["bat_hotes", "bat_rendement"]))
      + batteries(v) + pan("Le marché", contrats(v), l(["bat_baisse", "bat_plancher", "bat_agregateur"]), `<h4 class="plier"><button class="deplier" type="button" data-fiche="batOuvrir" data-f="bat-ouvrir" aria-expanded="${!!v.ouvert}">Autres hypothèses</button></h4>`, v.ouvert ? l(["bat_depart", "bat_reseau", "bat_abonnement", "bat_inflation", "bat_impot", "bat_entretien", "bat_usure", "bat_fixe"]) : "")
      + pan("Une offre d'agrégateur ?", cap("Elle remplace l'estimation pendant la durée garantie. Laisse à 0 si tu n'en as pas."), l(["bat_garanti", "bat_garanti_duree"]), v.zone ? cap("Les tailles ne bougent pas : elles se vident à part.") + departBat("", vider) : departBat()));
  }
  return { analyse, prospect, bp, parametres, rien, titre, carte, accueil, barre, resultat, lu, refus, prixMin };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./schemas.js"), require("./plan.js"), require("./batterie.js")] : [Calculs, Schemas, Plan, Batterie]));
if (typeof module !== "undefined") module.exports = BatterieVue;
