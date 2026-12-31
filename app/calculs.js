/* Règles et calculs de l'app, sans écran : testés par tests/test_app.py. Aucun chiffre n'est calculé ailleurs. */
const Calculs = (() => {
  const NOTES = "ABCD";
  const placee = c => c.localisation !== "à localiser", probablePlace = c => c.localisation === "position probable";
  /* Tout ce qui n'est ni mesuré ni confirmé est estimé : dans le doute, l'app ne promet rien. */
  const production = c => ({ registre: "mesurée", "confirmée par toi": "confirmée par toi", "mesurée sur sa courbe": "mesurée sur sa courbe" })[c.origine_production] || "estimée", estimee = c => production(c) === "estimée";
  /* Un voisin dont la consommation n'est ni mesurée, ni donnée par Florent. */
  const suppose = v => !v.courbe && !v.ajoute && v.confiance !== "A" && v.source !== "confirmé par toi";
  /* Un exploitant lu au cadastre n'est jamais sûr : le locataire d'un terrain, ou son propriétaire. */
  /* Un nom tout en capitales se lit mal. Les sigles (4 lettres au plus), les références et ce qui est entre parenthèses ne bougent pas. */
  const PETITS = new Set(["DE", "DU", "DES", "LA", "LE", "LES", "ET", "EN", "SUR", "AU", "AUX"]), COURTS = new Set(["AIN", "RAIL", "PARC", "ZONE", "BOIS", "GARE", "SITE", "TOIT", "FINE", "NORD", "SUD", "EST"]);
  const casse = s => String(s ?? "").replace(/\([^)]*\)|[\p{L}\p{N}_.]+/gu, (m, i) => m[0] === "(" || !/^\p{Lu}+$/u.test(m) ? m : PETITS.has(m) ? (i ? m.toLowerCase() : m[0] + m.slice(1).toLowerCase()) : m === "L" || m === "D" ? (s[i + 1] === "'" && i ? m.toLowerCase() : m) : m.length > 4 || COURTS.has(m) ? m[0] + m.slice(1).toLowerCase() : m);
  const probable = c => c.exploitant ? `${c.exploitant.nom} (probable)` : "";
  /* « Consommateur non identifié », « Producteur non identifié » : l'app l'a écrit faute de mieux, ce n'est pas un nom. */
  const anonyme = s => /^(Consommateur|Producteur) non identifié( \d+)?$/.test(s || ""), connu = c => (!anonyme(c.nom) && c.nom) || c.proprietaire;
  const nom = c => casse(c.nom || c.proprietaire || probable(c)) || `Sans nom, ${nb(c.kw)} kW`;
  /* Quand la puissance est écrite juste à côté. */
  const titre = c => casse(c.nom || c.proprietaire || probable(c)) || "Sans nom";
  const lieu = m => m.mention_nom === "inconnue" ? "Site à identifier" : casse(m.nom) + (m.mention_nom === "probable" ? " (nom probable)" : "");
  const minus = s => s.toLowerCase().replace(/(^|\s|-|')(\p{L})/gu, (_, a, b) => a + b.toUpperCase()).replace(/ (De|Du|Des|La|Le|Les|Et|D'|L')(?=[\s'])/g, s => s.toLowerCase());
  const MOTS = { A: "consommation mesurée", B: "consommation relevée sur un DPE", C: "estimée, ou position approximative", D: "douteuse" };

  const nb = (v, d = 0) => v.toLocaleString("fr-FR", { maximumFractionDigits: d, minimumFractionDigits: d }).replace("-", "−");
  /* À la centaine : au-delà, la précision serait fausse. */
  const euro = v => { const r = Math.round(v / 100) * 100; return r === 0 ? "0 €" : (r > 0 ? "+" : "") + nb(r) + " €"; };

  /* La couleur suit le montant affiché : un gain arrondi à 0 € n'est ni vert ni rouge. */
  const couleur = v => { const r = Math.round(v / 100); return r > 0 ? "pos" : r < 0 ? "neg" : ""; };

  /* Déplace une fourchette autour d'un nouveau prix central, en gardant les écarts. */
  const decaler = (fourchette, central) => fourchette.map(v => Math.max(0, v + central - fourchette[1]));

  /* Prix réglés à la main : gardés seulement s'ils ont bougé, et oubliés dès que ceux de config.toml changent. */
  const prixAGarder = (prix, base) => {
    const touches = Object.keys(base).filter(k => JSON.stringify(prix[k]) !== JSON.stringify(base[k]));
    return touches.length ? { base: JSON.stringify(base), prix: Object.fromEntries(touches.map(k => [k, prix[k]])) } : null;
  };
  const prixGardes = (garde, base) => garde?.prix && garde.base === JSON.stringify(base) ? { ...base, ...garde.prix } : { ...base };

  /* Plus grand d'abord, puis le rang du classement en cas d'égalité. */
  const TRIS = {
    rang: ["Classement", () => 0],
    gain: ["Gain du producteur", c => c.e?.prod?.[1] ?? -Infinity],
    energie: ["Énergie partageable", c => c.si_garde?.kwh ?? c.kwh ?? c.partage_kwh],
    puissance: ["Puissance", c => c.kw],
    confiance: ["Confiance", c => -NOTES.indexOf(c.confiance)],
  };
  const trier = (liste, tri) => [...liste].sort((a, b) => (TRIS[tri][1](b) - TRIS[tri][1](a)) || (a.place ?? a.rang) - (b.place ?? b.rang));

  /* L'ordre du classement, refait quand une centrale est placée. Portage de classement.trier : tranche d'énergie, contrat, confiance, énergie.
     Tant qu'une énergie n'est pas recalculée, l'ordre de départ reste. */
  function classer(centrales, tranches) {
    const depart = [...centrales].sort((a, b) => a.rang - b.rang); if (centrales.some(c => c.partage_kwh === null)) return depart;
    const t = c => tranches.filter(b => c.partage_kwh >= b * 1000).length;
    return depart.sort((a, b) => t(b) - t(a) || b.interet - a.interet || NOTES.indexOf(a.confiance) - NOTES.indexOf(b.confiance) || b.partage_kwh - a.partage_kwh);
  }

  /* Le producteur a-t-il son minimum ? À 50 centimes près : un prix arrondi ne change pas un verdict. Sans minimum, il lui faut un gain. */
  const assez = (gain, minimum = 0) => minimum ? gain >= minimum - .5 : gain > 0;
  /* e : le calcul de la fiche (affinage.js), dont on lit le verdict, le nombre de voisins et les cas de prix. */
  function prochaineAction(c, { verdict, nombre, cas = [], euros, hors = [], producteurs, proprietaires, minimums = {}, prix_donnes = {}, petite, centrale }) {
    const mini = minimums.prod || 0;
    if (!placee(c)) return "Placer la centrale sur la photo : le calcul se refait tout seul.";
    if (petite && nombre) return "Ne pas appeler le producteur : aucun prix de vente ne rendrait cette centrale intéressante.";
    const joint = connu(c);
    if (c.crete_inconnue && joint) return "Demander au producteur sa puissance crête, en kWc.";
    const vieille = ancienne(producteurs ? centrale : c);
    if (vieille && (joint || producteurs) && verdict !== "non") return `Demander ${producteurs ? "à " + vieille.titre : "au producteur"} si son contrat date de 2006 ou de 2010.`;
    const muet = producteurs?.find(p => !p.plancher), perd = nombre && euros?.prod?.[1] > 0 && proprietaires?.find(p => p.euros && !assez(p.euros[1], mini));
    if (muet) return `Demander son prix de vente actuel à ${muet.nom} : il n'est dans aucun barème connu.`;
    if (perd) return `Vérifier le prix de vente ${de(perd.nom)} : c'est lui qui bloque la boucle.`;
    if (euros && !euros.prod && joint) return "Demander au producteur son prix de vente actuel : il n'est dans aucun barème connu.";
    if (nombre === 0 && !hors.some(v => v.etat === "prix")) return "Trouver des voisins : aucun n'est retenu pour cette centrale.";
    if (verdict === "non") return "Ne pas appeler le producteur pour l'instant. Une vraie facture de voisin peut tout changer.";
    if (!joint && c.exploitant) return `Vérifier que ${casse(c.exploitant.nom)} exploite bien la centrale.`;
    if (!joint) return "Trouver le propriétaire de la centrale.";
    if (cas[1]?.euros.prod && assez(cas[1].euros.prod[2])) return "Demander au producteur s'il garde son complément de rémunération sur l'énergie vendue à ses voisins.";
    if (verdict === "creuser" && prix_donnes.vente !== undefined) return "Obtenir des oui : chaque accord rapproche le producteur de son minimum.";
    if (verdict === "creuser") return "Demander au producteur son prix de vente actuel : c'est lui qui fait basculer le résultat.";
    if (c.acc !== "oui") return c.origines?.contrat ? "Demander au producteur si son contrat autorise l'ACC." : "Demander au producteur son contrat de vente, et s'il autorise l'ACC.";
    return "Appeler le producteur.";
  }

  /* Ce que le site consommait avant, mesuré à la même adresse. L'écart se lit contre la moyenne d'avant : une seule année chaude ou froide ne suffit pas. */
  function tendance(v, seuil) {
    const annees = Object.entries(v.annees || {}).sort(([a], [b]) => a - b), avant = annees.slice(0, -1); if (!avant.length) return null;
    const ecart = annees[annees.length - 1][1] / (avant.reduce((s, [, k]) => s + k, 0) / avant.length) - 1;
    return { annees, ecart, de: avant[0][0], a: avant[avant.length - 1][0], alerte: ecart <= -seuil };
  }
  const periode = t => t.de === t.a ? t.de : `${t.de} à ${t.a}`;

  /* Obligation d'achat, complément de rémunération : 20 ans dans les deux cas. Toujours une estimation, la vraie date est dans le contrat. */
  /* La centrale dont il faut demander la date du contrat : elle-même, ou un producteur de la boucle. */
  const ancienne = c => c?.producteurs ? c.producteurs.find(p => p.vieux) : c?.vieux ? c : null;
  const finContrat = c => { if (c.fin_loi) return `${c.fin_loi.slice(5, 7)}/${c.fin_loi.slice(0, 4)}`; const m = /^(\d{4})-(\d{2})-\d{2}$/.exec(c.date_service || ""); return m && c.contrat !== "Vente libre" ? `${m[2]}/${+m[1] + 20}` : null; };

  /* Distance maximale entre deux participants : 2 km, ou 10 ou 20 km quand Florent l'a choisi, sur dérogation. */
  const km = c => c.perimetre || 2;
  /* À quel titre une centrale dépasse 2 km. */
  const droit = c => c.sdis ? "avec un service d'incendie et de secours, sans dérogation" : c.perimetre ? "sur dérogation" : "";

  /* Une position prise au milieu d'une rue, d'une zone ou d'une commune ne donne qu'une distance approchée. */
  const distance = (v, c) => typeof v.distance_m !== "number" ? "" : `${v.precision === "numéro" && placee(c) ? "" : "environ "}${nb(v.distance_m / 1000, 1)} km`;

  const ORIGINES = { A: "mesurés", B: "relevés sur un DPE", C: "estimés", D: "estimés, très incertain" };
  const origine = note => ORIGINES[note];

  /* D'où vient la forme des courbes du calcul : types partout, ou vraies pour certains. */
  const courbes = c => { const n = (c.rangs || []).filter(r => r.courbe).length, vraies = [c.courbe && "la centrale", n && `${n} ${n > 1 ? "voisins" : "voisin"}`].filter(Boolean).join(" et "); return "des courbes types" + (vraies ? `, avec de vraies courbes pour ${vraies}` : ""); };

  /* Noms possibles d'un voisin, avec leur raison, sans doublon. Rien n'est sûr tant que Florent n'a pas confirmé. */
  function possibles(v, max = 6) {
    if (v.ajoute || v.mention_nom === "confirmée") return [];
    const cle = t => t.toLowerCase(), indice = new Map((v.pistes || []).map(p => [cle(p.nom), p.indice])), ici = v.precision === "rue" ? "SIRENE, même rue" : "SIRENE, même adresse", non = new Set((v.ecartes || []).map(cle));
    const noms = [...indice.keys()], rang = n => indice.has(cle(n)) ? noms.indexOf(cle(n)) : noms.length;
    const candidats = [...(v.candidats || [])].sort((a, b) => rang(a) - rang(b));      // retrouvé par deux chemins : d'abord, avec sa raison la plus précise
    const l = [...(v.mention_nom === "inconnue" ? [] : [[v.nom, v.preuve || "registre"]]), ...(v.pistes || []).filter(p => p.forte).map(p => [p.nom, p.indice]), ...candidats.map(n => [n, indice.get(cle(n)) || ici]),
      ...(v.lieux || []).map(l => [l.nom, `IGN, à ${l.distance_m} m`]), ...(v.pistes || []).map(p => [p.nom, p.indice])];
    return l.filter(([n], i) => !non.has(cle(n)) && l.findIndex(x => cle(x[0]) === cle(n)) === i).slice(0, max);
  }
  /* Assez probable pour le dire dans la liste : loin devant les autres. */
  const peutEtre = v => v.mention_nom === "inconnue" ? (v.pistes || []).find(p => p.forte && !(v.ecartes || []).some(n => n.toLowerCase() === p.nom.toLowerCase()))?.nom : undefined;

  const de = nom => (/^[aeiouyàâéèêîôû]/i.test(nom) ? "d'" : "de ") + nom;
  return { assez, droit, de, possibles, peutEtre, courbes, km, nb, euro, couleur, decaler, prixAGarder, prixGardes, TRIS, trier, classer, prochaineAction, distance, origine, tendance, periode, finContrat, ancienne, placee, probablePlace, estimee, suppose, production, anonyme, connu, nom, titre, lieu, minus, casse, MOTS };
})();
if (typeof module !== "undefined") module.exports = Calculs;
