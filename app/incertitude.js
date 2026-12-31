/* L'information qui changerait le plus le gain du producteur, et la question à poser pour l'avoir. Testé par tests/test_incertitude.py.
   Une inconnue à la fois varie entre ses deux bornes, les autres restent au centre. Rien n'est inventé : les bornes sont celles du calcul. */
const Incertitude = ((A, K, D) => {
  const GROS = 3, { de } = K;
  /* e : le calcul de la fiche. Rend [{ quoi, titre, question, a, gain: [bas, haut], poids }], la plus lourde en tête. */
  function peser(M, c, par, faits, affinage, base, engages, e) {
    if (e.petite || !e.nombre && !e.cas[1]?.nombre && !e.douteux) return [];
    const ps = e.producteurs, garants = (ps && e.centrale.producteurs || []).filter(p => p.plancher.complement), creux = ps?.find(p => !p.plancher), lui = !ps ? "" : `, ${(creux || ps[0]).nom}`, VENTE = { quoi: "vente", titre: "Son prix de vente actuel" + lui, a: "producteur", question: "À quel prix vendez-vous votre électricité aujourd'hui, en €/MWh ?" };
    if (c.crete_inconnue) return [{ quoi: "crete", titre: "Sa puissance crête", a: "producteur", question: "Quelle est la puissance crête de votre centrale, en kWc ?", gain: null, poids: Infinity }];
    if (K.ancienne(e.centrale || c)) return [{ quoi: "ancien", titre: "La date de son contrat", a: "producteur", question: "Votre contrat d'achat date-t-il de 2006 ou de 2010 ?", gain: null, poids: Infinity }];
    if (!e.euros.prod) return [{ ...VENTE, gain: null, poids: Infinity }];      // dans aucun barème : rien à chiffrer sans lui
    const prix = e.prix_donnes, l = [], refaire = (p, f = faits) => A.calculer(M, c, par, f, { ...affinage, prix: { ...prix, ...p } }, base, false, engages).cas[0].euros.prod?.[1];
    const noter = (quoi, x, y, plus) => { if (Number.isFinite(x) && Number.isFinite(y)) l.push({ quoi, ...plus, gain: [Math.min(x, y), Math.max(x, y)], poids: Math.abs(y - x) }); };
    if (e.cas.length > 1) noter("complement", e.cas[0].euros.prod?.[1], e.cas[1].euros.prod?.[1], { titre: garants.length > 1 ? "Le complément de rémunération de chacun" : garants[0] ? `Le complément de rémunération ${de(garants[0].nom || ps.find(p => p.id === garants[0].id)?.nom || "la centrale")}` : "Son complément de rémunération", a: "producteur", question: "Gardez-vous votre complément de rémunération sur l'électricité vendue à vos voisins ?" });
    if (prix.vente === undefined && e.plancher && e.cas[0].quoi !== "garde") noter("vente", refaire({ vente: (ps ? ps[0].plancher : e.plancher)[0] }), refaire({ vente: (ps ? ps[0].plancher : e.plancher)[2] }), VENTE);
    if (prix.frais_an === undefined) noter("frais_an", refaire({ frais_an: e.frais[0] }), refaire({ frais_an: e.frais[2] }), { titre: "Les frais de gestion", a: "organisateur", question: "Combien coûte la gestion de l'opération par an ?" });
    for (const v of [...e.gardes].sort((a, b) => e.cas[0].par[b.cle] - e.cas[0].par[a.cle]).slice(0, GROS)) {
      if (v.ajoute || v.paye !== undefined || v.facture) continue; const essai = x => refaire({}, { ...faits, [v.cle]: { ...faits?.[v.cle], paye: x } });
      noter("facture", essai(v.contrat.paye[0]), essai(v.contrat.paye[2]), { cle: v.cle, titre: `La facture ${de(v.mention_nom === "inconnue" ? K.minus(v.adresse || "ce voisin") : K.lieu(v))}`, a: "voisin", question: "Quel prix du kWh lisez-vous sur votre dernière facture d'électricité ?" });
    }
    const premier = D.tient(e) ? "complement" : null;      // elle décide seule du verdict
    return l.filter(x => x.poids >= 100 || x.quoi === premier).sort((a, b) => (b.quoi === premier) - (a.quoi === premier) || b.poids - a.poids);
  }
  return { peser };
})(...(typeof module !== "undefined" ? [require("./affinage.js"), require("./calculs.js"), require("./decision.js")] : [Affinage, Calculs, Decision]));
if (typeof module !== "undefined") module.exports = Incertitude;
