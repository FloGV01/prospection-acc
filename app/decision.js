/* Le haut de l'Analyse : la question qui décide, ou la raison du refus, et les seuls chiffres qui servent à trancher. Testé par tests/test_decision.py.
   Rien n'est calculé ici : e vient d'affinage.js, les seuils aussi. Tous les graphiques ont la même forme (Schemas.mesures). */
const Decision = ((K, S) => {
  const { nb, euro } = K, somme = v => euro(v).replace(/^\+/, ""), prix = (v, d = 0) => `${nb(v, d)} €/MWh`;
  /* La centrale n'atteint son minimum que si le producteur garde son complément : c'est la première question, avant toute facture. */
  const tient = e => { const [un, deux] = e.cas, ok = g => K.assez(g, e.minimums?.prod || 0); return !e.producteurs && e.verdict === "creuser" && !!un.euros.prod && !!deux?.euros.prod && (ok(deux.euros.prod[1]) || !ok(un.euros.prod[2]) && ok(deux.euros.prod[2])); };

  const gain = (nom, x) => !x.nombre ? { nom, val: "0 €", cap: "Pas d'opération", de: 0 } : { nom, val: euro(x.euros.prod[1]), ton: K.couleur(x.euros.prod[1]), de: x.euros.prod[1], ...(x.euros.prod[2] - x.euros.prod[1] < 50 ? {} : { a: x.euros.prod[2], cap: `Jusqu'à ${euro(x.euros.prod[2])}` }) };
  const scenarios = g => g[2] - g[1] < 50 ? [{ nom: "Par an", val: euro(g[1]), ton: K.couleur(g[1]), de: g[1] }] : [["Normal", g[1]], ["Optimiste", g[2]]].map(([nom, v]) => ({ nom, val: euro(v), ton: K.couleur(v), de: v }));
  const gains = e => e.cas.length > 1 ? [gain("S'il garde son complément", e.cas[1]), gain("Sans complément", e.cas[0])] : scenarios(e.euros.prod);

  /* r : Affinage.suffisent(e). */
  const suffit = r => !r.manque ? "Assez de oui" : r.manque === 1 ? `Un ${r.accords ? "" : "seul "}oui${r.accords ? " de plus" : ""} suffit` : `${nb(r.manque)} oui${r.accords ? " de plus" : ""} suffisent`;
  /* Pour Prospect, quand aucun nombre de oui ne suffit : la même raison que dans l'Analyse. Rend [titre, détail]. */
  const REPONSE = "Le nombre de oui dépend de sa réponse.";
  const oui = d => d.cas === "complement" ? ["Son complément d'abord", REPONSE] : d.cas === "vente" ? ["Son prix de vente d'abord", REPONSE] : d.cas === "gain" ? ["Il faut tous les oui, à un bon prix", "Aux prix proposés, le producteur n'a pas son minimum."]
    : ["Aucun nombre de oui ne suffit", d.detail || d.titre.replace(/\.?$/, ".")];

  /* c : la centrale vue des voisins. seuils : { bon, possible }, les prix de vente limites. mieux : { frais, gain }. phrase : Affinage.phrase(e). oui : Affinage.suffisent. */
  function lire(c, e, { seuils = {}, mieux = null, phrase = "", oui = null } = {}) {
    const { bon, possible } = seuils || {}, mini = e.minimums?.prod || 0;
    const parts = (x, note = "") => [{ nom: "Vendu aux voisins", val: `${nb(x.autoconsommation * 100)} %`, cap: `${nb(x.total_kwh / 1000)} MWh ${K.estimee(c) || (x.gardes || []).some(K.suppose) ? "estimés" : "par an"}${note}`, de: x.autoconsommation * 100 }, { nom: "Voisins d'accord", val: `${nb(e.accords || 0)} sur ${nb(x.nombre)}`, de: x.nombre ? (e.accords || 0) / x.nombre * 100 : 0 }];
    const rendre = (cas, titre, lignes = [], plus = {}) => ({ cas, titre, lignes, parts: [], demande: false, ...plus }), parlee = (dit = phrase) => rendre("phrase", dit, e.nombre && e.euros.prod ? gains(e) : [], { parts: e.nombre ? parts(e) : [] });
    if (e.producteurs) return e.verdict === "interessant" ? rendre("gain", "Gain des producteurs, ensemble", gains(e), { parts: parts(e) }) : parlee();
    if (e.verdict === "non") {
      const il = bon ?? possible;
      if (!e.petite && il && e.plancher && e.plancher[1] > il) {
        const su = e.prix_donnes.vente !== undefined, fin = Math.round(e.plancher[1]) === Math.round(il) ? 1 : 0, sien = prix(e.plancher[1], fin), faut = `${prix(il, fin)} ou moins`;
        return rendre("contrat", "Son contrat paie déjà mieux", [{ nom: "Son prix", val: sien, cap: su ? "Donné par toi" : "Supposé", de: e.plancher[1] }, { nom: "Il faudrait", val: faut, de: il }], { detail: `Il faudrait un prix de vente de ${faut}, contre ${su ? "" : "environ "}${sien}${su ? "" : ", supposé"}.` });
      }
      if (!il && !e.nombre && e.prix_donnes.acc === undefined && e.hors.some(v => v.etat === "prix")) return parlee("Aucun voisin n'y gagnerait assez");
      if (il || !mieux || !(mieux.gain > 0) || mieux.gain >= mieux.frais + mini) return parlee();
      return mieux.gain < mieux.frais ? rendre("petite", "Les frais dépassent le gain", [{ nom: "Frais par an", val: somme(mieux.frais), de: mieux.frais }, { nom: "Gain au mieux, avant ces frais", val: somme(mieux.gain), de: mieux.gain }])
        : rendre("petite", "Le gain ne suffit pas", [{ nom: "Frais et minimum du producteur, par an", val: somme(mieux.frais + mini), de: mieux.frais + mini }, { nom: "Gain au mieux, avant ces frais", val: somme(mieux.gain), de: mieux.gain }]);
    }
    if (!e.euros.prod) return !e.nombre || !(bon ?? possible) ? parlee() : rendre("vente", "À quel prix vend-il ?", [["Intéressant", bon], ["À creuser", possible === bon ? null : possible]].filter(([, v]) => v).map(([nom, v]) => ({ nom, val: `${prix(v)} ou moins`, de: v })), { parts: parts(e), demande: true, max: Math.max(100, bon || 0, possible || 0) });
    if (tient(e)) return rendre("complement", "Garde-t-il son complément ?", [gain("Oui", e.cas[1]), gain("Non", e.cas[0])], { parts: parts(e.cas[1], ", s'il le garde"), demande: true });
    return rendre("gain", e.verdict === "interessant" || oui && (!oui.manque || oui.quoi === "garde") ? "Gain du producteur" : oui ? suffit(oui) : "Il faut tous les oui, à un bon prix", gains(e), { parts: parts(e) });
  }

  /* champ : là où la réponse s'écrit, dans Paramètres. */
  const html = (d, champ) => `<h3>${S.esc(d.titre)}</h3>${S.mesures(d.lignes, d.max)}${d.demande ? `<p class="gestes"><button class="pilule" data-fiche="onglet" data-v="parametres" data-z="${champ}" data-f="reponse">Noter sa réponse</button></p>` : ""}${d.parts.length ? `<div class="parts">${S.mesures(d.parts, 100)}</div>` : ""}`;
  return { tient, suffit, oui, lire, html };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./schemas.js")] : [Calculs, Schemas]));
if (typeof module !== "undefined") module.exports = Decision;
