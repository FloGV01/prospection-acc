/* Le business plan en PDF, à laisser au producteur : le coup d'œil, puis les valeurs et leur origine, puis les années et les risques.
   Aucun voisin n'est nommé. Aucun calcul ici, tout vient de bp.js. Testé par tests/test_bp_pdf.py.
   v : la vue de plan.js { etude, entrees, liste, hyp, corrections, id, avis, exemple }. L'essai des curseurs n'y entre pas. */
const PlanPdf = ((K, P, F, B, L) => {
  const { nb, euro } = K, { MARGE, DROITE, LARGE, ENCRE, GRIS, FILET, BLEU, PALE, VERT, ROUGE } = F, BAS = 780;
  const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  const jma = d => d.split("-").reverse().join("/"), abs = v => euro(v).replace(/^[+−]/, ""), ecrit = v => nb(v, Math.min(3, (String(v).split(".")[1] || "").length)), mwh = v => `${nb(v / 1000, v < 9950 ? 1 : 0)} MWh`;
  const ORIGINE = { texte: "source officielle ou étude", vendeur: "prix de vendeur", "supposé": "hypothèse, sans source" }, teinte = v => Math.round(v / 100) < 0 ? ROUGE : Math.round(v / 100) > 0 ? VERT : ENCRE;
  const depart = d => typeof d === "number" ? [d, 0] : [+d.slice(0, 4), +d.slice(5, 7) - 1];
  /* Des graduations rondes, quatre ou cinq. */
  const pas = large => { const d = 10 ** Math.floor(Math.log10(large / 4)); return [1, 2, 5, 10].map(x => x * d).find(x => large / x <= 5); };

  /* Une moyenne ne dit rien d'un site quand trois au moins sont servis et qu'aucun ne pèse 85 % : la règle du secret statistique. Sinon, rien de ce qui dépend du prix payé. */
  const secret = l => { const s = l.map(w => w.recu_kwh).filter(k => k > 0), total = s.reduce((a, b) => a + b, 0); return s.length < 3 || Math.max(...s) >= .85 * total; };
  const connu = c => c.nom || c.proprietaire;

  /* logo, date, suivre : comme dans document.js. suivre reçoit aussi le numéro de la page. */
  function pdf(c, v, date, logo, suivre) {
    const e = v.etude, x = v.entrees || B.exemple(), n = e.voisins.length, discret = secret(e.voisins), [an0, mois0] = depart(x.debut), titre = v.exemple ? "Exemple de business plan" : connu(c) || `Votre centrale de ${c.commune}`, d = P.page(v.exemple ? titre : `${titre}, business plan`);
    let feuille = 1; const { t, lignes, points, trait } = F.plume(d, suivre && ((s, a, b, l) => suivre(s, a, b, l, feuille))), droite = (a, y, s, o = {}) => t(a, y, s, { ...o, cote: "droite" });
    let y;
    const entete = () => { if (logo) d.photo(logo, MARGE, 34, 110); else t(MARGE, 52, "Green'01", { taille: 16, gras: true }); droite(DROITE, 50, `Business plan du ${jma(date)}`, { couleur: GRIS }); };
    const suite = () => { d.nouvelle(); feuille++; entete(); y = 96; }, place = h => { if (y + h > BAS) suite(); };
    const partie = (s, h = 40) => { place(h); t(MARGE, y, s, { taille: 13, gras: true }); y += 17; }, note = s => { y = lignes(MARGE, y, s, LARGE, { taille: 9, couleur: GRIS }, 12); };

    /* 1. Le coup d'œil */
    entete(); y = lignes(MARGE, 104, titre, LARGE, { taille: 20, gras: true }, 24);
    y = lignes(MARGE, y - 2, v.exemple ? "Centrale, voisins et prix inventés. Ce document montre ce que contient un vrai dossier." : `${c.commune}, ${nb(c.kw)} kW. Vendre une partie de votre production à vos voisins, sur ${B.DUREE} ans. Étude pour décider, pas un dossier de financement.`, LARGE, { taille: 11, couleur: GRIS }, 14) + 6; trait(y); y += 22;
    const [bas, milieu, haut] = e.gain_an, bloque = e.plancher !== null && e.plancher >= e.plafond, impossible = e.plancher === null || e.plancher > 1000;
    y = lignes(MARGE, y, impossible ? "Pas de prix possible avec ces valeurs." : bloque ? "Aucun prix ne convient à la fois à vous et à vos voisins." : `Avec ${n} voisin${n > 1 ? "s" : ""}, votre centrale ${milieu >= 0 ? "gagne" : "perd"} environ ${abs(milieu)}${milieu >= 0 ? " de plus" : ""} par an, en moyenne sur ${B.DUREE} ans.`, LARGE, { taille: 13, gras: true }, 17);
    const partis = e.voisins.filter(w => w.part).map(w => w.part);
    if (partis.length) note(partis.length === n && discret ? "Au prix prévu, l'opération s'arrête avant la fin." : partis.length === n ? `Dès ${Math.max(...partis)}, plus aucun voisin n'y gagne au prix prévu : l'opération s'arrête.` : `${partis.length} voisin${partis.length > 1 ? "s" : ""} sur ${n} ${partis.length > 1 ? "n'y gagnent" : "n'y gagne"} plus avant la fin${discret ? "" : `, le premier en ${Math.min(...partis)}`}.`);
    y += 14; const quart = LARGE / 4, retour = e.retour_ans, ans = retour === null ? "Jamais" : retour < 1 ? "Moins d'un an" : `${nb(retour, 1).replace(",0", "")} an${retour >= 2 ? "s" : ""}`;
    [["Votre gain par an", euro(milieu), [`de ${euro(bas)} à ${euro(haut)}`, `sur ${B.DUREE} ans, avec montage`], teinte(milieu)],
      discret ? ["Énergie vendue", mwh(e.annees[0].partage_kwh), ["la première année"]] : ["Économie d'un voisin", e.economie_an === null ? "Aucune" : euro(e.economie_an), ["la première année,", "en moyenne"]],
      ["Montage remboursé en", ans, retour === null ? [`pas en ${B.DUREE} ans`] : []], ["Voisins nécessaires", e.minimum === null ? "Pas assez" : nb(e.minimum), [e.minimum === null ? n > 1 ? `même avec les ${n}` : "même avec lui" : `sur ${n}, pour gagner`]]]
      .forEach(([nom, val, notes, couleur = ENCRE], i) => { const a = MARGE + i * quart; t(a, y, nom, { taille: 9.5, couleur: GRIS }); t(a, y + 23, val, { taille: val.length > 11 ? 12 : 17, gras: true, couleur }); notes.forEach((s, k) => t(a, y + 37 + k * 11, s, { taille: 8.5, couleur: GRIS })); });
    y += 66; trait(y); y += 26;

    partie(`Gain cumulé de votre centrale sur ${B.DUREE} ans`); const pts = [e.montage, ...e.annees.map(a => a.cumul)], max = Math.max(0, ...pts.map(p => p[2])), min = Math.min(0, ...pts.map(p => p[0])), large = max - min || 1, G = 150, x0 = MARGE + 52, X = i => x0 + i / (pts.length - 1) * (DROITE - x0 - 8), Y = z => y + (max - z) / large * G, saut = pas(large);
    d.aire([...pts.map((p, i) => [X(i), Y(p[2])]), ...pts.map((p, i) => [X(i), Y(p[0])]).reverse()], PALE);
    for (let z = Math.ceil(min / saut) * saut; z <= max + 1e-6; z += saut) { d.trait([[x0, Y(z)], [DROITE, Y(z)]], Math.abs(z) < 1e-6 ? GRIS : FILET, Math.abs(z) < 1e-6 ? .9 : .5); droite(x0 - 6, Y(z) + 3, `${nb(Math.round(z) || 0)} €`, { taille: 8, couleur: GRIS }); }
    d.trait(pts.map((p, i) => [X(i), Y(p[1])]), BLEU, 1.8); y += G + 14; pts.forEach((_, i) => { const s = i ? String(e.annees[i - 1].annee) : "Départ", l = P.largeur(s, 8, false); t(Math.min(X(i) - l / 2, DROITE - l), y, s, { taille: 8, couleur: GRIS }); });
    const fin = e.annees.at(-1); y += 18; d.rect(x0, y - 4, 10, 2, BLEU); const l1 = t(x0 + 15, y, `Au plus probable : ${euro(fin.cumul[1])} en ${fin.annee}`, { taille: 9 }); d.rect(x0 + l1 + 33, y - 7, 10, 7, PALE); t(x0 + l1 + 48, y, `Si tout va mal ou bien : de ${euro(fin.cumul[0])} à ${euro(fin.cumul[2])}`, { taille: 9 });

    y += 30; partie("Le prix vendu aux voisins", 90);
    if (impossible) note("Pas de prix possible avec ces valeurs.");
    else {
      const barres = [["Il vous faut au moins", e.plancher, "#b9c2d0"], ["Prix prévu, en moyenne", e.prix, BLEU], ...(discret ? [] : [["Ils n'y gagnent plus au-dessus de", e.plafond, "#b9c2d0"]])], plus = Math.max(1, ...barres.map(b => b[1]));
      y += 2; for (const [nom, prix, couleur] of barres) { t(MARGE, y, nom, { taille: 9.5 }); d.rect(MARGE + 178, y - 8, Math.max(1, Math.max(0, prix) / plus * (LARGE - 250)), 10, couleur); droite(DROITE, y, `${nb(prix)} €/MWh`, { taille: 9.5, gras: true }); y += 17; }
    }
    y += 14; const reste = [v.avis.complement && "La prime des heures négatives : une clause de votre contrat peut la faire perdre", v.avis.taxe && "La taxe sur l'électricité partagée : comptée comme évitée. La loi qui y met fin est votée, pas encore promulguée", "La TVA sur la vente aux voisins, avec votre comptable", "Les statuts, les contrats et l'assurance, sur devis"].filter(Boolean);
    place(30 + reste.length * 15); y = points(MARGE, y, "Ce qui reste à confirmer", reste, LARGE);

    /* 2. Les valeurs et leur origine */
    suite(); partie("Ce qui entre dans le calcul"); y += 2; const vendu = e.annees[0].partage_kwh, moyen = f => e.voisins.reduce((s, w) => s + f(w) * w.recu_kwh, 0) / (e.voisins.reduce((s, w) => s + w.recu_kwh, 0) || 1), dit = s => v.exemple ? "exemple" : s;
    for (const [nom, val, origine] of [["Démarrage", `${MOIS[mois0]} ${an0}`, v.su && !v.su.debut ? "supposé, dans six mois" : "date prévue"], ...(x.production_kwh ? [["Votre production", `${mwh(x.production_kwh)} par an`, "mesurée, votre courbe"]] : []),
      ["Votre prix de vente actuel", x.garde ? "Marché, complément gardé" : `${ecrit(x.vente)} €/MWh`, x.garde ? "accord écrit de votre acheteur" : "votre contrat"], ["Fin de votre contrat", x.fin ? jma(x.fin) : "Aucune, vente libre", "votre contrat"], ["Frais de gestion", `${ecrit(x.frais_an)} € par an`, "devis"],
      ["Voisins d'accord", nb(n), "leur réponse"], ["Énergie vendue, première année", mwh(vendu), "calculée, courbes de 12 mois"], ...(discret ? [] : [["Ils paient aujourd'hui, en moyenne", `${nb(moyen(w => w.paye))} €/MWh`, x.voisins.some(w => w.accise > 0) ? "factures, taxe évitée comprise" : "leurs factures"]])]) { t(MARGE, y, nom, { taille: 9.5 }); t(MARGE + 200, y, val, { taille: 9.5, gras: true }); droite(DROITE, y, dit(origine), { taille: 9, couleur: GRIS }); y += 14; }
    y += 14; partie("Les hypothèses"); note("La valeur retenue, puis la fourchette essayée pour calculer le pire et le meilleur cas."); y += 6;
    const fixe = r => [v.id, "tous"].some(k => v.corrections[k]?.[r.cle] !== undefined), A = MARGE + 240, O = MARGE + 408;
    for (const g of [...new Set(v.liste.map(r => r.groupe))]) {
      place(34); y += 3; t(MARGE, y, g, { taille: 9.5, gras: true }); y += 13;
      for (const r of v.liste.filter(r => r.groupe === g)) {
        const nom = P.couper(r.nom, 236, 9, false); place(nom.length * 11 + 2); const [a, m, b] = v.hyp[r.cle]; nom.forEach((s, i) => t(MARGE, y + i * 11, s, { taille: 9 })); t(A, y, `${ecrit(m)} ${r.unite}`, { taille: 9, gras: true });
        if (a !== b) t(A + 82, y, `de ${ecrit(a)} à ${ecrit(b)}`, { taille: 9, couleur: GRIS }); t(O, y, fixe(r) ? "retenu par Green'01" : ORIGINE[r.preuve], { taille: 8.5, couleur: GRIS }); y += (nom.length - 1) * 11 + 12.5;
      }
    }

    /* 3. Les années et les risques */
    suite(); partie("Année par année"); if (mois0) { note(`Chaque année commence en ${MOIS[mois0]}.`); y += 4; }
    const COL = [["Énergie", "vendue, MWh"], ["Ventes", "aux voisins"], ["Vente actuelle", "remplacée"], ["Frais et", "impayés"], ["Votre gain", ""], ["Gain", "cumulé"]], C = i => MARGE + 70 + (i + 1) * (LARGE - 70) / COL.length;
    t(MARGE, y, "Année", { taille: 8.5, couleur: GRIS }); COL.forEach((l, i) => l.forEach((s, k) => s && droite(C(i), y + k * 10, s, { taille: 8.5, couleur: GRIS }))); y += 16; trait(y); y += 13;
    for (const a of e.annees) { t(MARGE, y, String(a.annee), { taille: 9.5 }); [nb(a.partage_kwh / 1000), abs(a.ventes), euro(-a.perdu), euro(-a.frais - a.impayes), euro(a.gain), euro(a.cumul[1])].forEach((s, i) => droite(C(i), y, s, { taille: 9.5, gras: i === 4 })); y += 15; }
    const impot = v.hyp.impot[1]; y += 2; note(`Le cumul part du montage, ${euro(e.montage[1])}. ${impot ? `Gain après ${ecrit(impot)} % d'impôt. ` : "Avant impôt. "}Euros arrondis à la centaine, hors TVA.`);
    y += 10; for (const [nom, val] of [[`Valeur d'aujourd'hui, ${nb(e.duree_ferme)} an${e.duree_ferme > 1 ? "s" : ""} ferme${e.duree_ferme > 1 ? "s" : ""}`, e.van.ferme[1]], [`Valeur d'aujourd'hui, ${B.DUREE} ans`, e.van.dix[1]]]) { t(MARGE, y, nom, { taille: 9.5 }); t(MARGE + 200, y, euro(val), { taille: 9.5, gras: true }); y += 14; }
    note("Ce que valent ces gains futurs si vous les touchiez maintenant, montage payé.");

    const ecarts = l => {
      const plus = Math.max(1, ...l.flatMap(r => [Math.abs(r.bas), Math.abs(r.haut)])), M = MARGE + 318, demi = 62;
      for (const r of l) {
        const nom = P.couper(r.nom, 236, 9.5, false); place(nom.length * 11 + 14); nom.forEach((s, i) => t(MARGE, y + i * 11, s, { taille: 9.5 })); d.trait([[M, y - 9], [M, y + 3]], GRIS, .6);
        if (r.bas < 0) d.rect(M - Math.abs(r.bas) / plus * demi, y - 7, Math.abs(r.bas) / plus * demi, 8, ROUGE); if (r.haut > 0) d.rect(M, y - 7, r.haut / plus * demi, 8, BLEU);
        const rien = z => !Math.round(z / 100); droite(DROITE, y, rien(r.bas) && rien(r.haut) ? "Aucun effet" : rien(r.bas) ? euro(r.haut) : rien(r.haut) ? euro(r.bas) : `${euro(r.bas)} ou ${euro(r.haut)}`, { taille: 9.5, gras: true });
        y += (nom.length - 1) * 11; if (r.note) { y += 11; t(MARGE, y, r.note, { taille: 8.5, couleur: GRIS }); } y += 16;
      }
    }, borne = r => ({ ...r, bas: Math.min(0, r.bas), haut: Math.max(0, r.haut) }), base = e.cumul[1];
    if (discret) { y += 18; partie("Les risques"); note("Avec si peu de voisins, leur détail laisserait deviner ce que paie l'un d'eux aujourd'hui. Il n'est donc pas écrit ici."); }
    else {
      y += 18; partie("Ce qui change le plus"); note(`Effet de chaque hypothèse sur le gain de ${B.DUREE} ans, une seule à la fois.`); y += 7; const vus = e.bascules.slice(0, 6); if (vus.length) ecarts(vus.map(borne)); else note("Aucune : toutes les hypothèses sont fixées.");
      y += 12; partie("Ce qui peut arriver", 60); y += 2; ecarts(e.scenarios.map(s => borne({ nom: s.cle === "plus_gros" ? "Le plus gros voisin part l'année 2" : s.nom, note: `Il resterait ${euro(s.cumul)} en ${B.DUREE} ans${Math.round(s.voisin / 100) < 0 ? `. Un voisin gagne ${abs(s.voisin)} de moins par an` : ""}`, bas: s.cumul - base, haut: s.cumul - base })));
    }

    d.partout((i, total) => { feuille = i; trait(796); t(MARGE, 810, v.exemple ? "Exemple, chiffres inventés." : "Prévision : ni offre ni engagement. Les noms des voisins ne sont pas communiqués.", { taille: 8, couleur: GRIS }); droite(DROITE, 810, `Page ${i} sur ${total}`, { taille: 8, couleur: GRIS }); t(MARGE, 821, "Autoconsommation collective, article L. 315-2 du code de l'énergie.", { taille: 8, couleur: GRIS }); });
    return d.fin();
  }
  const fichier = (c, date, exemple) => `business-plan-${exemple ? "exemple" : L.court(connu(c) || c.commune, "centrale")}-${date}.pdf`;
  return { pdf, fichier };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./pdf.js"), require("./document.js"), require("./bp.js"), require("./liste.js")] : [Calculs, Pdf, Fiches, Bp, Liste]));
if (typeof module !== "undefined") module.exports = PlanPdf;
