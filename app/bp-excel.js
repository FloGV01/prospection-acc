/* Le plan complet en Excel : chaque compte est une formule, chaque hypothèse une case bleue. Les valeurs gardées dans les cases sont celles de finance.js. Testé par tests/test_excel.py.
   entree : { nom, d, hyp, liste, cfg, etude, effets, corrections, date, exemple }.
   Dans une boucle, en plus : centrales, celles du propriétaire [{ nom, d, hyp, liste, corrections }], et boucle, { proprietaires, total } pour la feuille qui les compare. */
const PlanExcel = ((X, B, F) => {
  const { hausse } = B, PREUVE = { texte: "Source officielle ou étude", vendeur: "Prix de vendeur", "supposé": "Supposé", toi: "Ton choix" };
  const jours = d => d ? Math.round(Date.parse(d) / 864e5) + 25569 : null, jma = d => d.split("-").reverse().join("/");
  /* Ces réglages décident qui reste et à quel prix : l'app refait ce partage au quart d'heure, le tableur ne le peut pas. */
  const DANS_L_APP = ["duree", "duree_ferme", "turpe_poste", "accise_pct", "marge", "soleil"], INUTILES = ["impot"];
  const X_EURO = v => `${Math.round(v).toLocaleString("fr-FR")} €`;
  const tete = l => l.map((v, i) => ({ v, s: i && v ? "tete droite" : "tete" })), section = t => [{ v: t, s: "section" }], note = t => [{ v: t, s: "note" }], OBJET = { v: "Sans objet", s: "note droite" };

  /* Une feuille par année : A le nom, B l'unité, C le départ, puis une colonne par année. */
  function plier(nom, titre, texte, n) {
    const lignes = [[{ v: titre, s: "titre" }], note(texte), []], ou = {}, col = t => X.colonne(2 + t), f = {
      nom, lignes, ou, col, ref: (cle, t) => `'${nom}'!${col(t)}${ou[cle]}`, plage: (cle, de = 1) => `'${nom}'!$${col(de)}$${ou[cle]}:$${col(n)}$${ou[cle]}`,
      section(t) { lignes.push([], section(t)); },
      /* faire(t, colonne) rend une case, pour t de 1 à n. zero : la case du départ. */
      ligne(cle, label, unite, faire, s = "n0", zero = null) {
        ou[cle] = lignes.length + 1; const total = s.includes("total"), mise = x => x ? { s, ...x } : total ? { v: "", s } : null;
        lignes.push([{ v: label, s: total ? "total" : "" }, { v: unite, s: total ? "note total" : "note" }, mise(zero), ...Array.from({ length: n }, (_, i) => mise(faire(i + 1, col(i + 1))))]);
      },
      fin: plus => ({ nom, colonnes: [46, 11, 13, ...Array(n).fill(12)], figer: [2, ou.annee], lignes, ...plus }),
    };
    return f;
  }

  const dater = (f, an0) => { f.ligne("t", "Année de l'étude", "", t => ({ v: t }), "tete an droite", { v: 0 }); f.ligne("annee", "Année", "", (t, c) => ({ v: an0 + t - 1, f: `h_debut_an+${c}$${f.ou.t}-1` }), "tete an droite"); };
  /* Ajoute une ligne à une feuille. valeur : un champ du compte de l'année, ou une fonction. formule(colonne, L, t), L(cle) : la case de cette ligne, même année. */
  const poseur = (f, comptes) => (cle, label, unite, valeur, formule, s, zero) => f.ligne(cle, label, unite, (t, c) => ({ v: typeof valeur === "function" ? valeur(comptes[t - 1], t) : comptes[t - 1][valeur], f: formule(c, x => `${c}${f.ou[x]}`, t) }), s, zero);

  /* L'impôt, puis ce qui reste au projet. depart : la mise de départ, en formule. neuve : le temps de retour a un sens. */
  function finir(C, L, eur, x, { depart, neuve }) {
      const a = x.annees, ici = () => C.lignes.length + 1, avant = t => t > 1 ? a[t - 2].cumul : x.flux[0];
      /* Une perte se déduit des bénéfices suivants : le même suivi que finance.js, ligne à ligne. */
      let p = 0; const suivi = a.map(y => { const v = y.ebe - y.amortissement, o = { imposable: Math.max(0, v - p), report: Math.max(0, p - v) }; p = o.report; return o; });
      const l1 = ici(); eur("report", "Pertes à déduire plus tard", (_, t) => suivi[t - 1].report, (c, G, t) => `MAX(0,${C.col(t - 1)}${l1}-${G("avant_impot")})`, "n0", { v: 0 }); eur("imposable", "Bénéfice imposé", (_, t) => suivi[t - 1].imposable, (c, G, t) => `MAX(0,${G("avant_impot")}-${C.col(t - 1)}${l1})`);
      eur("impot", "Impôt sur les sociétés", "impot", (c, G) => `MIN(${G("imposable")},h_is_seuil)*h_is_reduit/100+MAX(0,${G("imposable")}-h_is_seuil)*h_is_normal/100`); eur("resultat", "Résultat net", y => y.ebe - y.amortissement - y.impot, (c, G) => `${G("avant_impot")}-${G("impot")}`, "n0 total");
      C.section("Argent qui entre et sort"); eur("flux", "Reste pour le projet", "flux", (c, G) => `${G("ebe")}-${G("impot")}`, "n0 total", { v: x.flux[0], f: depart });
      const l2 = ici(); eur("cumul", "Cumul", "cumul", (c, G, t) => `${C.col(t - 1)}${l2}+${G("flux")}`, "n0", { v: x.flux[0], f: `C${C.ou.flux}` });
      if (neuve) L("retour", "Investissement récupéré après", "ans", (y, t) => avant(t) < 0 && y.cumul >= 0 ? t - 1 - avant(t) / y.flux : "", (c, G, t) => { const h = `${C.col(t - 1)}${l2}`; return `IF(AND(${h}<0,${G("cumul")}>=0),${t - 1}-${h}/${G("flux")},"")`; }, "n1");
  }
  /* Ce que l'opération ajoute chaque année : la même centrale, avec moins sans. */
  function ajouter(C, eur, avec, sans, CS) {
    const g = avec.annees.map((y, i) => y.ebe - sans.annees[i].ebe); C.section("Le bonus de l'ACC, avant impôt"); eur("bonus", "Bonus", (_, t) => g[t - 1], (c, G, t) => `${G("ebe")}-${CS.ref("ebe", t)}`, "n0 total");
    const l = C.lignes.length + 1; eur("bonus_cumul", "Bonus, cumul", (_, t) => g.slice(0, t).reduce((s, x) => s + x, 0), (c, G, t) => `${C.col(t - 1)}${l}+${G("bonus")}`, "n0", { v: 0 });
  }

  /* un : la première centrale du propriétaire. Les réglages communs des suivantes lisent ses cases : on ne les change qu'une fois. */
  function batir(entree, r, numero = "", un = null) {
    const { d, hyp, liste, cfg, corrections = {}, date, exemple } = entree, S = r.sans.annees, n = S.length, neuve = d.neuve, [an0, m0] = B.depart(d.debut), feuille = (nom, ...a) => plier(nom + numero, ...a), boucle = !!d.fractions;
    const h = Object.fromEntries(Object.entries(hyp).map(([k, v]) => [k, v[1]])), noms = {}, estime = k => d.estimes.includes(k), avertir = `${exemple ? "Exemple, chiffres inventés. " : estime("production") || d.estimes.length ? "Plan fait avec des valeurs estimées. " : ""}Calculé par l'app le ${jma(date)}.`;

    /* ---------- Hypothèses ---------- */
    const H = [[{ v: "Hypothèses" + (numero ? `, ${entree.nom}` : ""), s: "titre" }], note(`Change une case bleue : tout le classeur se recalcule. ${un ? "Les réglages communs suivent la première centrale. " : ""}${avertir}`), [], ["Hypothèse", "Valeur", "Unité", "Bas", "Haut", "Origine", "Source"].map(v => ({ v, s: /Valeur|Bas|Haut/.test(v) ? "tete droite" : "tete" }))];
    const suit = cle => un && ["debut_an", "debut_mois", "frais"].includes(cle) || un && liste.some(x => x.cle === cle) && !F.PROPRES.includes(cle);
    const poser = (cle, nom, v, unite, s, reste = [], bleu = true) => { noms["h_" + cle] = `'Hypothèses${numero}'!$B$${H.length + 1}`; H.push([nom, suit(cle) ? { v, f: un.noms["h_" + cle], s } : { v, s: (bleu ? "saisie " : "") + s }, { v: unite, s: "note" }, ...reste]); };
    const origine = (k, source = "") => [null, null, exemple ? "Inventé" : estime(k) ? "Estimé" : "Connu", { v: source, s: "note" }], OUI = "1 oui, 0 non";
    H.push([], section("La centrale"));
    poser("kw", "Puissance", d.kw, "kW", "n0", origine("kw", exemple ? "" : "Registre national, ou corrigée par toi"));
    poser("kwh", "Production d'une année moyenne", d.kwh_an, "kWh", "n0", origine("production", estime("production") ? "Registre ou calcul de l'app, à remplacer par sa courbe" : ""));
    poser("debut_an", "Démarrage de l'étude, année", an0, "", "an", origine("debut", "Le tableur garde le partage de l'énergie calculé pour cette date"));
    poser("debut_mois", "Démarrage de l'étude, mois", m0 + 1, "1 à 12", "an");
    poser("age", "Âge de la centrale au démarrage", d.age, "ans", "an");
    poser("recente", "Mise en service après 2020", d.recente ? 1 : 0, OUI, "an", [], false);
    if (!neuve) poser("vente", "Prix de vente actuel", d.vente, "€/MWh", "n1", origine("vente", estime("vente") ? d.vente ? "Tarif officiel de sa date et de sa taille, à lire sur sa facture de vente" : "Vente libre : le plan prend le prix du marché" : ""));
    poser("fin", neuve ? "Fin du contrat de vente" : "Fin de son contrat de vente", jours(d.fin) ?? "", d.fin ? "" : "vide : aucune fin", "date", origine("fin", estime("fin") ? neuve ? `Démarrage plus ${cfg.contrat_ans} ans` : d.vente ? `Mise en service plus ${cfg.contrat_ans} ans, à lire sur son contrat` : "Vente libre, sans contrat" : ""));
    poser("complement", "Vend au marché avec un complément", d.complement ? 1 : 0, OUI, "an");
    poser("garde", "Complément gardé sur l'énergie partagée", d.garde ? 1 : 0, OUI, "an");
    poser("frais", "Gestion de l'opération", d.frais_an[1], "€ par an", "n0", [null, null, exemple ? "Inventé" : "Ton choix", { v: exemple ? "" : "Se règle dans l'app, onglet Paramètres", s: "note" }]);
    const vus = liste.filter(x => !INUTILES.includes(x.cle)), decimales = v => Math.min(3, (String(v).split(".")[1] || "").length), forme = x => ["n0", "n1", "n2", "n3"][decimales(x)];
    const hypothese = (x, bleu) => poser(x.cle, x.nom, h[x.cle], x.unite, forme(h[x.cle]), [{ v: x.bas, s: "note " + forme(x.bas) }, { v: x.haut, s: "note " + forme(x.haut) }, corrections[x.cle] === undefined ? PREUVE[x.preuve] : "Ton réglage", { v: x.source, s: "note" }], bleu), vivants = vus.filter(x => !DANS_L_APP.includes(x.cle));
    for (const g of new Set(vivants.map(x => x.groupe))) { H.push([], section(g)); vivants.filter(x => x.groupe === g).forEach(x => hypothese(x, true)); }
    const [de, a_] = cfg.ifer_plus_ans; H.push([], section("Règles fixes de la taxe IFER"));
    poser("ifer_seuil", "À partir de", cfg.ifer_seuil_kw, "kW", "n0"); poser("ifer_apres", "Après les vingt premières années", cfg.ifer_apres, "€/kW par an", "n2");
    poser("ifer_plus", `En plus de ${de} à ${a_}, centrales d'avant 2021`, cfg.ifer_plus, "€/kW par an", "n2", [null, null, PREUVE.texte, { v: "Code général des impôts, art. 1519 F, version du 01/09/2026", s: "note" }]);
    H.push([], section("Déjà comptées par l'app, à changer dans l'app"), note("Elles décident quels voisins restent, et à quel prix. Les changer ici n'aurait aucun effet.")); vus.filter(x => DANS_L_APP.includes(x.cle)).forEach(x => hypothese(x, false));

    /* ---------- Voisins ---------- */
    const V = feuille("Voisins", "Voisins et énergie partagée", `L'énergie de chacun vient du partage au quart d'heure fait par l'app${boucle ? " : ici, la part de cette centrale seulement" : ""}.`, n);
    const annees = f => dater(f, an0);
    const l = d.voisins.length ? d.voisins : [{ cle: "-", nom: "Aucun voisin retenu", prix: 0, vide: true }], chez = (v, t) => r.partage.annees[t - 1].voisins[v.cle], poids = v => v.vide ? 0 : v.accord ? 1 : h.part / 100, usure = t => hausse(-h.degradation, t - 1);
    V.lignes.push(section("La première année"), tete(["Voisin", "Accord", "Part comptée", "Paie, €/MWh", "Prix vendu", "Gestion, €", "Reçoit, MWh", "Économie, €", "Fin contrat"]));
    const v1 = V.lignes.length + 1; l.forEach((v, i) => { const x = chez(v, 1); V.lignes.push([v.nom, { v: v.vide ? "" : v.accord ? "Oui" : "Estimé", s: "saisie" }, { v: poids(v), f: `IF(B${v1 + i}="Oui",1,IF(B${v1 + i}="Estimé",h_part/100,0))`, s: "n2" }, { v: x?.paye ?? 0, s: "n1" }, { v: v.prix, s: "saisie n1" }, { v: v.gestion || 0, s: "n0" }, { v: x ? x.kwh / 1000 : 0, s: "n1" }, boucle ? OBJET : { v: x ? x.economie : 0, s: "n0" }, { v: jours(v.fin) ?? "", s: "date" }]); });
    V.lignes.push([], []); annees(V); V.section("Énergie reçue si tous signent, avant usure");
    const k1 = V.lignes.length + 1; l.forEach((v, i) => V.ligne("k" + i, v.nom, "MWh", t => { const x = chez(v, t); return x && { v: usure(t) ? x.kwh / 1000 / usure(t) : 0 }; }, "n1 saisie", { v: poids(v), f: `C${v1 + i}`, s: "n2" })); const k2 = V.lignes.length;
    V.section("Prix vendu"); const p1 = V.lignes.length + 1;
    l.forEach((v, i) => V.ligne("p" + i, v.nom, "€/MWh", (t, c) => { const x = chez(v, t), prevu = v.prix * hausse(h.acc_pct, t - 1); return x && (Math.abs(x.prix - prevu) < 1e-9 ? { v: prevu, f: `$E${v1 + i}*(1+h_acc_pct/100)^(${c}$${V.ou.t}-1)`, s: "n1" } : { v: x.prix, s: "n1 saisie" }); })); const p2 = V.lignes.length;
    const us = c => `(1-h_degradation/100)^(${c}$${V.ou.t}-1)*h_production/100`, bloc = (c, a, b) => `${c}$${a}:${c}$${b}`; V.section("Total compté, après usure");
    V.ligne("signes", "Voisins comptés", "", (t, c) => ({ v: S[t - 1].pmo.signes, f: `SUMPRODUCT(${bloc("$C", k1, k2)},ISNUMBER(${bloc(c, k1, k2)})*1)` }), "n1");
    V.ligne("partage", "Énergie partagée", "MWh", (t, c) => ({ v: S[t - 1].partage_kwh / 1000, f: `SUMPRODUCT(${bloc("$C", k1, k2)},${bloc(c, k1, k2)})*${us(c)}` }), "n1 total");
    V.ligne("ventes", "Ventes aux voisins", "€", (t, c) => ({ v: S[t - 1].ventes_acc, f: `SUMPRODUCT(${bloc("$C", k1, k2)},${bloc(c, k1, k2)},${bloc(c, p1, p2)})*${us(c)}` }), "n0 total");

    /* ---------- Exploitation ---------- */
    const E = feuille("Exploitation", "Production, prix de vente et charges", "Pareil avec ou sans l'opération.", n); annees(E);
    const T = poseur(E, S), an = c => `${c}$${E.ou.annee}`, avant = c => `(${c}$${E.ou.t}-1)`, solaire = a => h["marche_" + Math.min(2030, Math.max(2027, a))] * hausse(h.marche_pct, Math.max(0, a - 2030)) * h[a < 2030 ? "capture_2027" : "capture_2030"] / 100;
    const marche = a => `CHOOSE(MIN(4,MAX(1,${a}-2026)),h_marche_2027,h_marche_2028,h_marche_2029,h_marche_2030)*(1+h_marche_pct/100)^MAX(0,${a}-2030)*IF(${a}<2030,h_capture_2027,h_capture_2030)/100`;
    T("inf", "Indice des charges", "", (_, t) => hausse(h.inflation, t - 1), c => `(1+h_inflation/100)^${avant(c)}`, "n3");
    T("reseau", "Indice du tarif réseau", "", (x, t) => hausse(h.turpe_pct, t - 1) * (x.annee >= 2029 ? 1 + h.turpe_marche / 100 : 1), c => `(1+h_turpe_pct/100)^${avant(c)}*IF(${an(c)}>=2029,1+h_turpe_marche/100,1)`, "n3");
    E.section("Prix de vente de la centrale");
    T("g", "Part de l'année sous contrat", "", "g", c => `IF(h_fin="",1,MAX(0,MIN(1,(h_fin-DATE(${an(c)},h_debut_mois,1))/(DATE(${an(c)}+1,h_debut_mois,1)-DATE(${an(c)},h_debut_mois,1)))))`, "n2");
    T("garanti", "Prix du contrat", "€/MWh", "garanti", c => `${neuve ? "h_tarif_neuf" : "h_vente"}*(1+h_vente_pct/100)^${avant(c)}`, "n1");
    T("solaire_a", "Prix solaire du marché, année civile", "€/MWh", x => solaire(x.annee), c => marche(an(c)), "n1"); T("solaire_b", "Prix solaire du marché, année civile suivante", "€/MWh", x => solaire(x.annee + 1), c => marche(`(${an(c)}+1)`), "n1");
    T("capte", "Prix solaire du marché, sur l'année d'étude", "€/MWh", "capte", (c, L) => `(${L("solaire_a")}*(13-h_debut_mois)+${L("solaire_b")}*(h_debut_mois-1))/12`, "n1");
    T("tarif", "Prix touché par la centrale", "€/MWh", "tarif", (c, L) => `${L("g")}*${L("garanti")}+(1-${L("g")})*${L("capte")}`, "n1 total");
    T("garde", "Complément gardé sur l'énergie partagée", "€/MWh", "garde", (c, L) => `IF(h_garde=1,${L("g")}*(${L("garanti")}-${L("capte")}),0)`, "n1");
    T("vente_marche", "Frais de vente au marché", "€/MWh", "vente_marche", (c, L) => `IF(h_complement=1,1,1-${L("g")})*h_agregateur*${L("inf")}`, "n1");
    E.section("Production"); T("production", "Production", "MWh", x => x.production / 1000, c => `h_kwh/1000*h_production/100*(1-h_degradation/100)^${avant(c)}`, "n0 total");
    E.section("Charges de la centrale"); const charge = (cle, label, f) => T(cle, label, "€", cle, (c, L) => `${f}*${L("inf")}`);
    charge("maintenance", "Entretien", "h_kw*h_maintenance"); charge("assurance", "Assurance", "h_kw*h_assurance"); charge("loyer", "Loyer", "h_kw*h_loyer"); charge("onduleurs", "Mis de côté pour les onduleurs", `h_kw*h_onduleurs*(INT((h_age+${n - 1})/h_onduleurs_ans)-INT(h_age/h_onduleurs_ans))/${n}`); charge("societe", "Comptabilité, banque et suivi", "h_societe");
    T("turpe", "Accès au réseau", "€", "turpe", (c, L) => `h_turpe_fixe*${L("reseau")}`); charge("cfe", "Cotisation foncière (CFE)", "h_kw*h_cfe");
    T("ifer", "Taxe IFER", "€", "ifer", (c, L) => `IF(h_kw<h_ifer_seuil,0,h_kw*(IF(AND(h_recente=1,h_age+${c}$${E.ou.t}>${cfg.contrat_ans}),h_ifer_apres,h_ifer)+IF(AND(h_recente=0,${an(c)}>=${de},${an(c)}<=${a_}),h_ifer_plus,0))*${L("inf")})`);
    T("entretien", "Total des charges", "€", "entretien", c => `SUM(${c}${E.ou.maintenance}:${c}${E.ou.ifer})`, "n0 total");
    /* Les deux colonnes calculées du premier tableau des voisins : leurs lignes ne sont connues qu'ici. */
    l.forEach((_, i) => { const L = v1 + i, x = V.lignes[L - 1]; x[6].f = `N(D${k1 + i})`; if (!boucle) x[7].f = `IF(G${L}>0,G${L}*(D${L}-D${p1 + i})-F${L}*${E.ref("reseau", 1)},0)`; });

    /* ---------- Frais de l'opération ---------- */
    const O = feuille("Frais", "Frais de l'opération", "La gestion par an, plus la commission sur l'énergie partagée. La centrale les paie.", n); annees(O);
    const P = poseur(O, S), signe = t => `${V.ref("signes", t)}>0`, hf = c => `(1+h_frais_pct/100)^(${c}$${O.ou.t}-1)`;
    if (boucle) P("quote", "Part de cette centrale dans les frais, selon l'énergie partagée", "", x => x.pmo.quote, () => undefined, "n3 saisie"); const q = L => boucle ? `*${L("quote")}` : "";
    P("gestion", "Gestion", "€", x => x.pmo.gestion, (c, L, t) => `IF(${signe(t)},h_frais*${hf(c)}${q(L)},0)`); P("commission", "Commission", "€", x => x.pmo.commission, (c, L, t) => `${V.ref("partage", t)}*h_commission`);
    P("contribution", "Payé par la centrale", "€", x => x.pmo.contribution, (c, L) => `${L("gestion")}+${L("commission")}`, "n0 total");

    /* ---------- Investissement : une centrale en service est déjà payée ---------- */
    const Q = neuve ? feuille("Investissement", "Investissement", "Ce que coûte la centrale. L'opération n'ajoute aucun investissement.", n) : null, mettre = (cle, label, v, f, s = "n0") => { noms["p_" + cle] = `'${Q.nom}'!$C$${Q.lignes.length + 1}`; const total = s.includes("total"); Q.lignes.push([{ v: label, s: total ? "total" : "" }, { v: "€", s: total ? "note total" : "note" }, { v, f, s }]); };
    if (neuve) { mettre("construction", "Construction", r.construction, "h_kw*h_invest"); mettre("raccord", "Raccordement", r.construction * h.raccordement / 100, "p_construction*h_raccordement/100"); mettre("projet", "Études et juridique", r.construction * h.projet / 100, "p_construction*h_projet/100"); mettre("base", "Investissement de la centrale", r.sans.investissement, "p_construction+p_raccord+p_projet", "n0 total"); }

    /* ---------- Les comptes, deux fois ---------- */
    function comptes(nom, titre, texte, x, avec, CS) {
      const C = feuille(nom, titre, texte, n), a = x.annees, L = poseur(C, a), eur = (cle, label, v, f, s, z) => L(cle, label, "€", v, f, s, z); annees(C);
      C.section("Recettes"); L("surplus", avec ? "Énergie vendue au réseau" : "Énergie vendue", "MWh", y => y.surplus_kwh / 1000, (c, G, t) => E.ref("production", t) + (avec ? "-" + V.ref("partage", t) : "")); eur("reseau", "Ventes au réseau", y => y.surplus_kwh / 1000 * y.tarif, (c, G, t) => `${G("surplus")}*${E.ref("tarif", t)}`);
      if (avec) { eur("voisins", "Ventes aux voisins", "ventes_acc", (c, G, t) => V.ref("ventes", t)); eur("garde", "Complément gardé", y => y.partage_kwh / 1000 * y.garde, (c, G, t) => `${V.ref("partage", t)}*${E.ref("garde", t)}`); }
      eur("recettes", "Total des recettes", "recettes", c => `SUM(${c}${C.ou.reseau}:${c}${C.ou[avec ? "garde" : "reseau"]})`, "n0 total");
      C.section("Charges"); eur("entretien", "Charges de la centrale", "entretien", (c, G, t) => E.ref("entretien", t)); eur("agregateur", "Frais de vente au marché", "agregateur", (c, G, t) => `${G("surplus")}*${E.ref("vente_marche", t)}`);
      if (avec) { eur("pmo", "Frais de l'opération", y => y.pmo.contribution, (c, G, t) => O.ref("contribution", t)); eur("gestion", "Gestion réseau en plus", "gestion_reseau", (c, G, t) => `IF(${signe(t)},h_gestion_centrale*${E.ref("reseau", t)},0)`); eur("impayes", "Impayés des voisins", "impayes", (c, G) => `${G("voisins")}*h_impayes/100`); }
      eur("charges", "Total des charges", y => y.charges + y.charges_acc, c => `SUM(${c}${C.ou.entretien}:${c}${C.ou[avec ? "impayes" : "agregateur"]})`, "n0 total");
      C.section("Résultat"); eur("ebe", "Excédent d'exploitation (EBE)", "ebe", (c, G) => `${G("recettes")}-${G("charges")}`, "n0 total"); eur("amortissement", "Amortissement", "amortissement", c => neuve ? `IF(${c}$${C.ou.t}<=h_amort,p_base/h_amort,0)` : "0");
      eur("avant_impot", "Résultat avant impôt", y => y.ebe - y.amortissement, (c, G) => `${G("ebe")}-${G("amortissement")}`);
      finir(C, L, eur, x, { depart: neuve ? "-p_base" : "0", neuve });
      if (avec) { ajouter(C, eur, x, r.sans, CS); eur("touche", "Touché sans l'ACC, pour la même énergie", "renonce", (c, G, t) => `${V.ref("partage", t)}*(${E.ref("tarif", t)}-${E.ref("garde", t)}-${E.ref("vente_marche", t)})`); C.section("Pour le prix minimum"); eur("renonce", "Ce que l'énergie partagée coûte à la centrale", y => y.renonce + y.pmo.contribution + y.gestion_reseau, (c, G) => `${G("touche")}+${G("pmo")}+${G("gestion")}`); L("indexe", "Énergie partagée, avec la hausse du prix", "MWh", y => y.partage_kwh / 1000 * y.indice_acc, (c, G, t) => `${V.ref("partage", t)}*(1+h_acc_pct/100)^(${c}$${C.ou.t}-1)`, "n1"); }
      return C;
    }
    const CS = comptes("Sans opération", "Comptes de la centrale, sans l'opération", "La centrale vend tout au réseau.", r.sans, false), CA = comptes("Avec opération", "Comptes de la centrale, avec l'opération", "Une partie va aux voisins, le reste au réseau.", r.avec, true, CS);

    /* Dans le code, h_part ou p_base ; dans le fichier, l'adresse de la case : tous les tableurs la lisent, tous ne lisent pas les noms. */
    const adresser = lignes => { for (const ligne of lignes) for (const c of ligne) if (c?.f) c.f = c.f.replace(/\b[hp]_[a-z0-9_]+\b/g, k => { if (!noms[k]) throw new Error("Case inconnue : " + k); return noms[k]; }); return lignes; };
    for (const f of [H, V.lignes, E.lignes, O.lignes, ...(Q ? [Q.lignes] : []), CS.lignes, CA.lignes]) adresser(f);
    return { V, E, CS, CA, noms, adresser, h, n, neuve, an0, avertir, feuilles: [{ nom: "Hypothèses" + numero, colonnes: [58, 15, 21, 11, 11, 26, 110], figer: [1, 4], lignes: H, onglet: "C2610C" },
      V.fin({ figer: [1, 0], colonnes: [46, 11, 13, ...Array(Math.max(n, 6)).fill(12)] }), E.fin(), O.fin(), ...(Q ? [{ nom: Q.nom, colonnes: [46, 11, 16], figer: [1, 2], lignes: Q.lignes }] : []), CS.fin(), CA.fin({ onglet: "2B59FF" })] };
  }

  /* Les centrales d'un même propriétaire, additionnées avant l'impôt : il se calcule une fois pour toutes. */
  function reunir(nom, titre, x, avec, l, sans, CS) {
    const { n, an0 } = l[0], C = plier(nom, titre, "La somme de ses centrales, puis l'impôt calculé une seule fois.", n), L = poseur(C, x.annees), eur = (cle, label, v, f, s, z) => L(cle, label, "€", v, f, s, z), feuille = p => avec ? p.CA : p.CS, plus = f => l.map(f).join("+"), de = cle => (c, G, t) => plus(p => feuille(p).ref(cle, t)); dater(C, an0);
    C.section("La somme des centrales"); eur("recettes", "Total des recettes", "recettes", de("recettes")); eur("charges", "Total des charges", y => y.charges + y.charges_acc, de("charges")); eur("ebe", "Excédent d'exploitation (EBE)", "ebe", (c, G) => `${G("recettes")}-${G("charges")}`, "n0 total"); eur("amortissement", "Amortissement", "amortissement", de("amortissement"));
    eur("avant_impot", "Résultat avant impôt", y => y.ebe - y.amortissement, (c, G) => `${G("ebe")}-${G("amortissement")}`);
    finir(C, L, eur, x, { depart: plus(p => feuille(p).ref("flux", 0)), neuve: l.every(p => p.neuve) }); if (avec) ajouter(C, eur, x, sans, CS);
    l[0].adresser(C.lignes); return C;
  }

  function classeur(entree) {
    const { etude, effets, date, exemple, boucle } = entree, r = etude.normal, l = entree.centrales || [entree], seule = l.length === 1, parts = [];
    l.forEach((x, i) => parts.push(batir({ ...entree, ...x }, r.centrales ? r.centrales[i] : r, seule ? "" : ` ${i + 1}`, parts[0])));
    const [p] = parts, { h, n, avertir } = p, neuve = parts.every(p => p.neuve), S = r.sans.annees, plus = f => parts.map(f).join("+"), estimes = l.some(x => x.d.estimes.length);
    const CS = seule ? p.CS : reunir("Sans opération", "Comptes de ses centrales, sans l'opération", r.sans, false, parts), CA = seule ? p.CA : reunir("Avec opération", "Comptes de ses centrales, avec l'opération", r.avec, true, parts, r.sans, CS);

    /* ---------- Synthèse ---------- */
    const z = r.sans, y = r.avec, taux = "h_actualisation/100", van = C => `${C.ref("flux", 0)}+NPV(${taux},${C.plage("flux")})`, JAMAIS = "Pas pendant l'étude", contrat = Math.min(h.duree_ferme, n), ans = contrat > 1 ? `${contrat} ans` : "1 an";
    /* La moyenne par an d'une ligne, sur la durée du contrat. Écrite en dur : l'énergie de chaque voisin vient de l'app, pour cette durée-là. */
    const moyen = (x, f) => x.annees.slice(0, contrat).reduce((s, a) => s + f(a), 0) / contrat, moyenne = (C, cle) => `SUMPRODUCT((${C.plage("t")}<=${contrat})*${C.plage(cle)})/${contrat}`, detail = cle => plus(p => moyenne(p.CA, cle)), gagne = e => moyen(e.avec, a => a.ebe) - moyen(e.sans, a => a.ebe);
    const Y = [[{ v: entree.nom, s: "titre" }], note(`Business plan de ${n} ans, ${seule ? `centrale ${neuve ? "neuve" : "en service"}` : `${parts.length} centrales du même propriétaire`}. ${avertir}`), note("Pour décider, à faire relire par un expert-comptable. Le classeur suit le scénario normal ; l'optimiste est dans la feuille Risques."), []], seul = (label, c, texte = "") => Y.push([label, c, { v: texte, s: "note" }]);
    Y.push(tete([`Le bonus de l'ACC, par an sur ${ans} de contrat`, "Normal"])); const b1 = Y.length + 1;
    seul("Vendu aux voisins", { v: moyen(y, a => a.ventes_acc), f: detail("voisins"), s: "eur" }); seul("Touché sans l'ACC, pour la même énergie", { v: -moyen(y, a => a.renonce), f: `-(${detail("touche")})`, s: "eur" });
    seul("Frais de l'ACC", { v: -moyen(y, a => a.charges_acc), f: `-(${["pmo", "gestion", "impayes"].map(detail).join("+")})`, s: "eur" }, "Gestion, commission, réseau et impayés"); seul("Bonus par an", { v: gagne(r), f: `SUM(B${b1}:B${b1 + 2})`, s: "eur gras" }, "Avant impôt, hors TVA");
    seul("VAN du bonus", { v: r.gain_van, f: `(${van(CA)})-(${van(CS)})`, s: "eur gras" }, "Après impôt, en euros d'aujourd'hui"); if (!neuve) Y.push(note(z.investissement ? `Une de ses centrales est neuve : ${X_EURO(z.investissement)} à investir. Sa VAN et son TRI se lisent hors de la boucle, sur sa propre fiche.` : "L'investissement de départ ne change pas."));
    if (neuve) {
      Y.push([], tete(["Le projet", "Sans ACC", "Normal", "Écart"]));
      const deux = (label, f, s, ecart = true) => { const L = Y.length + 1, a = f(CS, z), b = f(CA, y); Y.push([label, { s, ...a }, { s, ...b }, ecart ? { v: b.v - a.v, f: `C${L}-B${L}`, s } : null]); };
      deux("Investissement", (C, x) => ({ v: x.investissement, f: `-(${C.ref("flux", 0)})` }), "eur"); deux(`VAN du projet, sur ${n} ans`, (C, x) => ({ v: x.van, f: van(C) }), "eur gras"); deux("TRI du projet", (C, x) => ({ v: x.tri === null ? "Aucun" : x.tri / 100, f: `IFERROR(IRR(${C.plage("flux", 0)}),"Aucun")` }), "pc droite", false);
      deux("Temps de retour, en années", (C, x) => ({ v: x.retour ?? JAMAIS, f: `IF(${C.ref("cumul", n)}<0,"${JAMAIS}",MIN(${C.plage("retour")}))` }), "n1 droite", false);
    }
    Y.push([], section("Prix du kWh")); const somme = f => S.reduce((s, x) => s + f(x), 0);
    if (neuve) seul("Coût de production de la centrale", { v: r.cout_kwh, f: `(-(${CS.ref("flux", 0)})+${plus(p => `NPV(${taux},${p.E.plage("entretien")})`)})/(${plus(p => `NPV(${taux},${p.E.plage("production")})`)})`, s: "n1" }, "€/MWh, avant impôt");
    seul("Prix minimum de vente aux voisins", r.prix_min === null ? OBJET : { v: r.prix_min, f: `IFERROR((${plus(p => `NPV(${taux},${p.CA.plage("renonce")})`)})/((${plus(p => `NPV(${taux},${p.CA.plage("indexe")})`)})*(1-h_impayes/100)),"Aucun")`, s: "n1" }, "€/MWh la première année. En dessous, l'opération fait perdre la centrale");
    seul("Prix moyen prévu", S[0].partage_kwh ? { v: S[0].ventes_acc / S[0].partage_kwh * 1000, f: `IF(${plus(p => p.V.ref("partage", 1))}>0,(${plus(p => p.V.ref("ventes", 1))})/(${plus(p => p.V.ref("partage", 1))}),0)`, s: "n1" } : OBJET, "€/MWh la première année"); seul("Production vendue aux voisins, sur la durée", { v: somme(x => x.partage_kwh) / somme(x => x.production), f: `(${plus(p => `SUM(${p.V.plage("partage")})`)})/(${plus(p => `SUM(${p.E.plage("production")})`)})`, s: "pc" });
    Y.push([], section("Contrôles")); const verifier = (label, bon, f) => Y.push([label, { v: bon ? "OK" : "À revoir", f: `IF(${f},"OK","À revoir")`, s: "droite" }]);
    parts.forEach(({ V, E }, i) => {
      const S = (r.centrales?.[i] || r).sans.annees, controle = (t, bon, f) => verifier(t + (seule ? "" : `, ${l[i].nom}`), bon, f);
      controle("L'énergie partagée tient dans la production", S.every(x => x.partage_kwh <= x.production + 1), `SUMPRODUCT((${V.plage("partage")}>${E.plage("production")}+0.001)*1)=0`);
    });
    Y.push([], section("Ce que ce plan ne compte pas"), ...[estimes && !exemple && "Des valeurs réelles : production, prix de vente, factures ou accords sont en partie estimés, voir Hypothèses.", "La TVA, la taxe foncière, le démontage, et la valeur de la centrale après l'étude.", "Les prix proposés aux voisins ne sont pas recalculés ici : change-les dans l'app."].filter(Boolean).map(note));

    /* ---------- Risques ---------- */
    const o = etude.optimiste, K = [[{ v: "Risques", s: "titre" }], note(`Valeurs écrites par l'app le ${jma(date)} : elles ne bougent pas quand tu changes une case.`), [], section("Les scénarios"), tete(["", "Sans ACC", "Normal", "Optimiste"])], cases = (label, l, s) => K.push([label, ...l.map(v => v === null ? OBJET : { v, s })]), trois = (label, f, s) => cases(label, [r.sans, r.avec, o.avec].map(f), s);
    cases(`Bonus par an, sur ${ans} de contrat, avant impôt`, [null, gagne(r), gagne(o)], "eur gras"); cases("VAN du bonus", [null, r.gain_van, o.gain_van], "eur"); if (neuve) { trois("VAN du projet", x => x.van, "eur"); trois("TRI du projet", x => x.tri === null ? null : x.tri / 100, "pc"); trois("Temps de retour, en années", x => x.retour, "n1"); }
    K.push(note("Normal : un voisin pas encore d'accord compte pour moitié. Optimiste : il compte en entier, au prix le plus haut qui lui laisse son gain minimum. D'accord : en entier, à son prix, dans les deux."), [], section("Ce qui peut arriver"), tete(["", neuve ? "VAN du projet" : "VAN du bonus", "Écart avec le normal"]), ...effets.scenarios.map(s => [s.nom, { v: s.van, s: "eur" }, { v: s.ecart, s: "eur" }]));
    K.push([], section(`Ce qui change tout : effet sur la VAN ${neuve ? "du projet" : "du bonus"}`), tete(["Un réglage à la fois, du bas au haut", "Au pire", "Au mieux"]), ...effets.bascules.map(b => [b.nom, { v: b.bas, s: "eur" }, { v: b.haut, s: "eur" }]));

    const graphique = { ...(neuve ? { titre: "Le projet, cumul en euros", series: [{ nom: "Sans ACC", ref: CS.plage("cumul"), couleur: "9AA3B5" }, { nom: "Normal", ref: CA.plage("cumul"), couleur: "2B59FF" }] } : { titre: "Bonus de l'ACC, cumul en euros", series: [{ nom: "Normal", ref: CA.plage("bonus_cumul"), couleur: "2B59FF" }] }), abscisses: CA.plage("annee"), de: [5, 4], a: [13, 24] };
    p.adresser(Y); const reperes = boucle && [[{ v: "La boucle", s: "titre" }], note(`Un business plan par propriétaire. Valeurs écrites par l'app le ${jma(date)} : elles ne bougent pas quand tu changes une case.`), [], tete(["Propriétaire", "Puissance, kW", "Partagé, MWh", "Bonus par an, normal", "Bonus par an, optimiste", "VAN du bonus"]),
      ...[...boucle.proprietaires.map(x => [x.nom, x.kw, x]), ["Toute la boucle", boucle.proprietaires.reduce((s, x) => s + x.kw, 0), boucle.total]].map(([nom, kw, { normal: c, optimiste: o }], i, t) => { const g = i === t.length - 1 ? " total" : ""; return [{ v: nom, s: g.trim() }, { v: kw, s: "n0" + g }, { v: c.avec.annees[0].partage_kwh / 1000, s: "n1" + g }, { v: gagne(c), s: "n0" + g }, { v: gagne(o), s: "n0" + g }, { v: c.gain_van, s: "n0" + g }]; }), note("Partagé : la première année, en scénario normal. Bonus avant impôt, VAN après impôt.")];
    return X.classeur({ titre: `Business plan, ${entree.nom}`, feuilles: [{ nom: "Synthèse", colonnes: [50, 19, 19, 16, 4], lignes: Y, graphique, onglet: "2B59FF" }, ...(reperes ? [{ nom: "La boucle", colonnes: [58, 15, 15, 21, 23, 15], lignes: reperes }] : []), ...(seule ? [] : [CS.fin(), CA.fin({ onglet: "2B59FF" })]), ...parts.flatMap(p => p.feuilles), { nom: "Risques", colonnes: [70, 24, 22, 24], lignes: K }] });
  }

  const court = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 50) || "centrale";
  const fichier = (nom, date, exemple) => `business-plan-complet-${exemple ? "exemple" : court(nom)}-${date}.xlsx`;
  return { classeur, fichier };
})(...(typeof module !== "undefined" ? [require("./excel.js"), require("./bp.js"), require("./finance.js")] : [Excel, Bp, Finance]));
if (typeof module !== "undefined") module.exports = PlanExcel;
