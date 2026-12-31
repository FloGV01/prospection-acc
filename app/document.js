/* Les fiches d'une page au logo de Green'01, à laisser au producteur ou à un voisin. Testé par tests/test_document.py.
   Celle du producteur ne nomme aucun voisin, celle d'un voisin ne dit rien du producteur. Aucun chiffre n'est calculé ici. */
const Fiches = ((K, A, P, L, Px) => {
  const { nb, euro } = K, MARGE = 44, DROITE = P.L - MARGE, LARGE = DROITE - MARGE, ENCRE = "#141a2a", GRIS = "#5a6579", FILET = "#dfe4ec", BLEU = "#3f74e6", PALE = "#d9e4fb", VERT = "#15803d", ROUGE = "#c8202f";
  const mwh = v => `${nb(v / 1000, v < 9950 ? 1 : 0)} MWh`, jma = d => d.split("-").reverse().join("/"), COMPLEMENT = { perdu: "Sans complément", garde: "S'il est gardé" };
  const eur = ([a, b, c]) => `${nb(b)} €/MWh${nb(a) === nb(c) ? "" : ` (${nb(a)} à ${nb(c)})`}`;

  /* L'énergie partagée par activité, les plus grosses d'abord. Au-delà de six, le reste est réuni. */
  function activites(rangs, max = 6) {
    const m = new Map(); for (const r of rangs) { const t = A.activite(r.naf2), x = m.get(t) || { nom: t[0].toUpperCase() + t.slice(1), nombre: 0, kwh: 0 }; x.nombre++; x.kwh += r.recu_kwh; m.set(t, x); }
    const l = [...m.values()].sort((a, b) => b.kwh - a.kwh); if (l.length <= max) return l;
    const reste = l.slice(max - 1); return [...l.slice(0, max - 1), { nom: "Autres activités", nombre: reste.reduce((s, x) => s + x.nombre, 0), kwh: reste.reduce((s, x) => s + x.kwh, 0) }];
  }

  /* De quoi écrire sur une page. suivre : pour les tests, chaque texte posé. */
  function plume(d, suivre) {
    const t = (x, y, s, o = {}) => { const l = d.texte(x, y, s, o); suivre?.(s, o.cote === "droite" ? x - l : x, y, l); return l; };
    const lignes = (x, y, s, large, o = {}, pas = 13) => { for (const l of P.couper(s, large, o.taille || 10, o.gras)) { t(x, y, l, o); y += pas; } return y; };
    const points = (x, y, titre, liste, large) => { t(x, y, titre, { taille: 13, gras: true }); y += 17; for (const s of liste) { d.rect(x, y - 5, 3, 3, BLEU); y = lignes(x + 10, y, s, large - 10, { taille: 9.5 }, 12) + 3; } return y; };
    const entete = (logo, date) => { if (logo) d.photo(logo, MARGE, 34, 150); else t(MARGE, 56, "Green'01", { taille: 18, gras: true }); t(DROITE, 52, `Estimation du ${jma(date)}`, { cote: "droite", couleur: GRIS }); };
    const trait = y => d.trait([[MARGE, y], [DROITE, y]], FILET);
    const pied = sources => { trait(796); t(MARGE, 810, "Estimation avant étude : ni offre ni engagement. Autoconsommation collective, article L. 315-2 du code de l'énergie.", { taille: 8, couleur: GRIS }); t(MARGE, 821, `Données publiques : ${sources}.`, { taille: 8, couleur: GRIS }); };
    const case_ = (y, i, nom, valeur, notes, couleur = ENCRE) => { const x = MARGE + i * LARGE / 3; t(x, y, nom, { couleur: GRIS }); t(x, y + 26, valeur, { taille: valeur.length > 14 ? 12 : 21, gras: true, couleur }); notes.forEach((n, k) => t(x, y + 42 + k * 12, n, { taille: 9, couleur: GRIS })); };
    return { t, lignes, points, entete, trait, pied, case_ };
  }

  /* logo : { octets, l, h } d'une image JPEG, ou rien. jour : la journée type du moteur. suivre : pour les tests, chaque texte posé. */
  function pdf(c, e, jour, date, logo, suivre) {
    const d = P.page(`${K.titre(c)}, vendre une partie de la production aux voisins`);
    const { t, lignes, points, entete, trait, pied, case_ } = plume(d, suivre), estimee = K.estimee(c), titre = (y, s) => t(MARGE, y, s, { taille: 13, gras: true });

    entete(logo, date);
    let y = lignes(MARGE, 104, K.titre(c), LARGE, { taille: 20, gras: true }, 24);
    y = lignes(MARGE, y - 2, `${c.commune}, ${nb(c.kw)} kW. Vendre une partie de votre production à vos voisins.`, LARGE, { taille: 11, couleur: GRIS }, 14);

    y += 6; trait(y); y += 20;
    const col = LARGE / 3, deux = e.cas.length > 1;
    /* Le complément change les voisins retenus : l'énergie se lit alors comme le gain, d'un cas à l'autre. */
    const entre = (lire, dire) => { const l = deux ? e.cas.map(lire).sort((a, b) => a - b).map(dire) : [dire(lire(e))]; return [...new Set(l)].join(" à "); };
    const vert = v => ({ pos: VERT, neg: ROUGE })[K.couleur(v)] || ENCRE;
    case_(y, 0, "Énergie vendue aux voisins", entre(x => x.total_kwh, v => nb(v / 1000, v < 9950 ? 1 : 0)) + " MWh", ["par an", `${entre(x => x.autoconsommation, v => nb(v * 100))} % de votre production`]);
    case_(y, 1, "Voisins à contacter", entre(x => x.nombre, v => nb(v)), ["dans un périmètre de " + (c.perimetre || 2) + " km", c.sdis ? "si les pompiers participent" : c.perimetre ? "sur dérogation à obtenir" : "un par un, dans l'ordre"]);
    if (!e.euros.prod) case_(y, 2, "Votre gain", "À calculer", ["À calculer avec votre prix de vente"]);
    else if (deux) { t(MARGE + 2 * col, y, "Votre gain par an", { couleur: GRIS }); e.cas.forEach((x, i) => { const g = x.euros.prod[1]; t(MARGE + 2 * col, y + 18 + i * 28, euro(g), { taille: 14, gras: true, couleur: vert(g) }); t(MARGE + 2 * col, y + 29 + i * 28, COMPLEMENT[x.quoi], { taille: 9, couleur: GRIS }); }); }
    else case_(y, 2, "Votre gain par an", euro(e.euros.prod[1]), [...(e.euros.prod[2] - e.euros.prod[1] < 50 ? [] : [`jusqu'à ${euro(e.euros.prod[2]).replace("+", "")} si tous disent oui`]), "par rapport à votre contrat actuel"], vert(e.euros.prod[1]));
    y += 78; trait(y); y += 28;

    titre(y, "Un jour de semaine, en été"); y += 14;
    const p = jour.p[2][0], s = jour.s[2][0], haut = Math.max(1, Math.max(...p) * 1.08, Math.min(Math.max(...s), Math.max(...p) * 1.5)), G = 118, x0 = MARGE + 34, X = i => x0 + i / 95 * (DROITE - x0), Y = v => y + G - Math.min(v, haut) / haut * G;
    for (const f of [0, .5, 1]) { const v = haut / 1.08 * f; d.trait([[x0, Y(v)], [DROITE, Y(v)]], FILET, .6); t(x0 - 6, Y(v) + 3, nb(v), { taille: 8, couleur: GRIS, cote: "droite" }); }
    d.aire([[x0, y + G], ...p.map((v, i) => [X(i), Y(v)]), [DROITE, y + G]], PALE); d.trait(p.map((v, i) => [X(i), Y(v)]), BLEU, 1.6); d.trait(s.map((v, i) => [X(i), Y(v)]), ENCRE, 1.4);
    for (const h of [0, 6, 12, 18, 24]) t(h === 24 ? DROITE : x0 + h / 24 * (DROITE - x0), y + G + 13, `${h} h`, { taille: 8, couleur: GRIS, cote: h === 24 ? "droite" : undefined });
    y += G + 28; d.rect(x0, y - 7, 10, 7, BLEU); let x = x0 + 15 + t(x0 + 15, y, "Votre production, en kW", { taille: 9 }) + 18; d.rect(x, y - 4.5, 10, 2, ENCRE); t(x + 15, y, `Consommation de ces voisins${Math.max(...s) > haut ? `, jusqu'à ${nb(Math.max(...s))} kW` : ""}`, { taille: 9 });

    y += 32; titre(y, "Qui pourrait acheter"); y += 18;
    const l = activites(e.rangs), max = Math.max(...l.map(a => a.kwh), 1);
    for (const a of l) { t(MARGE, y, a.nom, { taille: 9.5 }); t(MARGE + 178, y, `${nb(a.nombre)} ${a.nombre > 1 ? "sites" : "site"}`, { taille: 9, couleur: GRIS }); d.rect(MARGE + 222, y - 7, Math.max(2, a.kwh / max * (LARGE - 290)), 8, BLEU); t(DROITE, y, mwh(a.kwh), { taille: 9.5, gras: true, cote: "droite" }); y += 16; }

    y += 18; const demi = LARGE / 2 - 14;
    const mesures = e.rangs.filter(r => r.confiance === "A" || /mesuré|confirmé/.test(r.source)).length, estimes = e.rangs.length - mesures, vente = e.prix_donnes.vente, prix = e.scenarios?.[0].prix, commission = e.cas[0].ecos[0].commission;
    const bas = points(MARGE, y, "Sur quoi repose ce calcul", [
      `${estimee ? "Production estimée" : "Production connue"} : ${mwh(c.kwh_an)} par an`, ...(c.dedie_kw && !c.crete_inconnue ? [`Part dédiée : ${nb(c.dedie_kw)} kWc sur ${nb(c.kwc ?? c.kw)}, ${c.fin_loi ? "le reste se vend au marché" : "le reste garde votre contrat"}`] : []),
      `Consommations : ${nb(mesures)} mesurée${mesures > 1 ? "s" : ""}, ${nb(estimes)} estimée${estimes > 1 ? "s" : ""}`,
      c.fin_loi ? `Votre contrat s'arrête le ${c.fin_loi.split("-").reverse().join("/")} : ensuite, le prix du marché` : vente !== undefined ? `Votre prix de vente : ${nb(vente)} €/MWh` : c.plancher?.prix ? `Votre prix de vente, supposé : ${eur(c.plancher.prix)}` : "Votre prix de vente : inconnu",
      ...(prix && (prix[0] ?? prix[1]) !== null ? [`Prix aux voisins : ${prix[0] === null ? "" : `${nb(prix[0])} €/MWh l'hiver`}${prix[0] === null || prix[1] === null ? "" : ", "}${prix[1] === null ? "" : `${nb(prix[1])}${prix[0] === null ? " €/MWh" : ""} l'été`}`] : []), ...(e.frais ? [`Frais déduits : ${nb(e.frais[1])} € par an${commission ? `, et ${nb(commission)} €/MWh vendu aux voisins` : ""}`] : []), "Prix hors TVA"], demi);
    const bas2 = points(MARGE + LARGE / 2 + 14, y, "Pour confirmer, il nous faut", ["Votre contrat de vente : prix, indexation, date de fin", ...(c.plancher?.complement ? ["L'écrit de votre acheteur sur le complément de rémunération"] : c.acc === "oui" ? [] : ["L'accord écrit de votre acheteur pour vendre une partie à vos voisins"]), "Votre courbe de production sur 12 mois", "Les factures des voisins intéressés"], demi);
    y = Math.max(bas, bas2);

    pied("registre national des installations, Enedis, INSEE, CRE");
    return d.fin();
  }
  /* Les euros s'affichent à la centaine : sous 50, la fiche dirait 0 €. Rien à laisser à quelqu'un qui n'y gagne pas, ou qui n'y gagne que par un avantage de taxe menacé. Un immeuble, c'est chaque foyer. */
  const proposable = v => v.prix !== null && !!v.economie && v.economie[1] >= 50 && Px.sansTaxe(v) >= 50 && v.naf2 !== "98";
  const nomme = v => v.mention_nom !== "à trouver" && v.ajoute || ["identifiée", "confirmée"].includes(v.mention_nom), rue = v => K.minus(v.adresse || "").toLowerCase(), seul = v => v.nom.replace(/\s*\(.*$/, "") || v.nom;

  /* La fiche d'un voisin : son prix et son économie. Rien sur le producteur, son contrat ou les autres voisins. */
  function voisin(c, v, date, logo, suivre) {
    const d = P.page("De l'électricité solaire produite à côté de chez vous"), { t, lignes, points, entete, trait, pied, case_ } = plume(d, suivre), demi = LARGE / 2 - 14;
    entete(logo, date);
    let y = lignes(MARGE, 104, "De l'électricité solaire produite à côté de chez vous", LARGE, { taille: 20, gras: true }, 24);
    y = lignes(MARGE, y - 2, nomme(v) ? `Pour ${[seul(v), v.commune].filter(Boolean).join(", ")}` : rue(v) ? `Pour le site du ${rue(v)}, ${v.commune}` : `Pour votre site${v.commune ? ` de ${v.commune}` : ""}`, LARGE, { taille: 11, couleur: GRIS }, 14);
    y += 6; trait(y); y += 20;
    case_(y, 0, "Électricité solaire pour vous", mwh(v.recu_kwh), ["par an", `${nb(v.couverture * 100)} % de votre consommation`]);
    const deux = v.saisons && Math.abs(v.saisons[0] - v.saisons[1]) >= 1; case_(y, 1, deux ? "Prix proposé, hiver et été" : "Prix proposé", deux ? `${nb(v.saisons[0])} et ${nb(v.saisons[1])} €/MWh` : `${nb(v.prix)} €/MWh`, ["l'énergie seule, hors TVA", deux ? "hiver : novembre à mars" : `soit ${nb(v.prix / 10, 1)} centimes le kWh`]);
    case_(y, 2, "Votre économie par an", euro(v.economie[1]), [`de ${euro(v.economie[0])} à ${euro(v.economie[2])}`, ...(v.gestion ? ["frais de gestion déduits"] : [])], VERT);
    y += 78; trait(y); y += 28;

    const paye = v.haut[1] - v.accise, plus = Math.max(paye, v.prix, 1), barre = (nom, prix, couleur) => { t(MARGE, y, nom, { taille: 9.5 }); d.rect(MARGE + 178, y - 8, prix / plus * (LARGE - 250), 10, couleur); t(DROITE, y, `${nb(prix)} €/MWh`, { taille: 9.5, gras: true, cote: "droite" }); y += 20; };
    t(MARGE, y, "Le prix de l'énergie", { taille: 13, gras: true }); y += 20; barre(v.paye ? "Aujourd'hui, aux heures de soleil" : "Aujourd'hui, supposé", paye, "#b9c2d0"); barre(deux ? "Solaire d'à côté, en moyenne" : "Solaire d'à côté", v.prix, BLEU);
    y += 22; t(MARGE, y, "D'où viendrait votre électricité", { taille: 13, gras: true }); y += 14; const part = Math.min(1, Math.max(0, v.couverture)) * LARGE;
    d.rect(MARGE, y, LARGE, 14, "#dfe4ec"); d.rect(MARGE, y, part, 14, BLEU); y += 30; t(MARGE, y, `Solaire d'à côté : ${nb(v.couverture * 100)} %`, { taille: 9.5 }); t(DROITE, y, `Votre fournisseur actuel : ${nb(100 - Math.round(v.couverture * 100))} %`, { taille: 9.5, cote: "droite" });

    y += 38; const loin = v.distance_m ? `à environ ${nb(v.distance_m / 1000, 1)} km` : "proche de chez vous";
    y = points(MARGE, y, "Comment ça marche", [c?.producteurs ? `Plusieurs centrales solaires, la plus proche ${loin}, vendent une partie de leur production à leurs voisins.` : `Une centrale solaire ${loin} vend une partie de sa production à ses voisins.`, "Vous gardez votre fournisseur pour le reste de votre électricité.", "Rien à installer et rien à investir : votre compteur communicant fait le partage.", "Vous payez toujours l'acheminement et l'abonnement à votre fournisseur.", "Un site ne peut participer qu'à une seule opération de ce type à la fois."], LARGE) + 18;
    const mesuree = v.confiance === "A" || /mesuré|confirmé/.test(v.source);
    points(MARGE, y, "Sur quoi repose ce calcul", [`Votre consommation, ${mesuree ? "mesurée" : "estimée"} : ${mwh(v.kwh_an)} par an`, v.paye ? `Prix payé, d'après vous : ${nb(v.paye)} €/MWh` : `Prix payé aujourd'hui, supposé : environ ${nb(paye)} €/MWh`,
      ...(v.accise ? [`Une taxe évitée (accise), ${nb(v.accise)} €/MWh. La loi de finances 2027, promulguée le 30/12/2026, la remet : votre économie serait alors d'environ ${euro(Px.sansTaxe(v)).replace("+", "")} par an`] : []), "Prix hors TVA"], demi);
    points(MARGE + LARGE / 2 + 14, y, "Pour confirmer, il nous faut", ["Une facture d'électricité récente", "La date de fin de votre contrat, et s'il impose un volume minimum", "Votre accord écrit pour lire votre courbe de consommation"], demi);
    pied("Enedis, INSEE, CRE");
    return d.fin();
  }
  const fichierVoisin = (v, date) => `solaire-${L.court(nomme(v) ? seul(v) : rue(v) || v.commune, "voisin")}-${date}.pdf`;
  const fichier = (c, date) => `acc-${L.court(K.nom(c), "centrale")}-${date}.pdf`;
  return { pdf, fichier, activites, voisin, fichierVoisin, proposable, plume, MARGE, DROITE, LARGE, ENCRE, GRIS, FILET, BLEU, PALE, VERT, ROUGE };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./affinage.js"), require("./pdf.js"), require("./liste.js"), require("./prix.js")] : [Calculs, Affinage, Pdf, Liste, Prix]));
if (typeof module !== "undefined") module.exports = Fiches;
