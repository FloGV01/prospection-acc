/* Le prix proposé à un voisin : un pour l'hiver, un pour l'été, réglés dans Prospect. Du HTML, rien d'autre : les règles sont dans prix.js et affinage.js. Testé par tests/test_prix_vue.py.
   v : un voisin rendu par Affinage.calculer. deux : [hiver, été], en €/MWh. */
const PrixVue = (K => {
  const { nb, euro, couleur } = K, SAISONS = [["Hiver", "novembre à mars", "hiver"], ["Été", "avril à octobre", "été"]], REPONSE = { recruter: ["", "à recruter"], accord: ["bon", "d'accord"], refus: ["moyen", "refuse"] };
  /* Le prix convenu, sinon celui que l'app propose. Un voisin qui n'y gagne pas assez n'a pas de prix proposé : on part de son gain minimum (gain) sous ce qu'il paie. */
  const actuels = (v, convenu, gain = .1) => convenu ? [convenu.hiver, convenu.ete] : (v.saisons || v.paye_saisons.map(p => p * (1 - gain))).map(p => Math.round(p));
  /* Un prix au-dessus de ce qu'il paie n'a pas de sens. */
  const borner = (v, i, prix) => Math.max(0, Math.min(Math.round(prix), Math.floor(v.paye_saisons[i])));
  /* La même échelle pour les deux saisons, sinon les barres ne se comparent pas. */
  const echelle = v => Math.max(20, Math.ceil(Math.max(...v.paye_saisons) * 1.1 / 5) * 5), part = (x, v) => (x / echelle(v) * 100).toFixed(1) + "%";
  const barres = (v, i, prix) => `<i class="p" style="width:${part(prix, v)}"></i><i class="e" style="left:${part(prix, v)};width:${part(Math.max(0, v.paye_saisons[i] - prix), v)}"></i>`;
  const dit = prix => `${nb(prix, Number.isInteger(prix) ? 0 : 1)} €`;
  function curseurs(v, deux) {
    return SAISONS.map(([nom, mois, mot], i) => { const paye = v.paye_saisons[i], x = paye / echelle(v) * 100;
      return `<div class="saison"><div class="lig"><span>${nom} <span class="cap">${mois}</span></span><b class="nb" data-lu-prix="${i}">${dit(deux[i])}</b></div><div class="glisse"><span data-barres="${i}">${barres(v, i, deux[i])}</span><input type="range" min="0" max="${echelle(v)}" step="1" value="${Math.round(deux[i])}" data-saison="${i}" data-cle="${v.cle}" data-f="prix-${i}-${v.cle}" aria-label="Prix d'${mot}, en euros par MWh" aria-valuetext="${dit(deux[i])}"></div><p class="cap paye"${x > 50 ? ` style="text-align:right;padding-right:${Math.max(0, 100 - x - 4).toFixed(0)}%"` : ` style="padding-left:${Math.max(0, x - 14).toFixed(0)}%"`}>Il paie ${dit(Math.round(paye))}${v.accise ? ", taxe comprise" : ""}${v.paye ? "" : ", estimé"}</p></div>`; }).join("");
  }
  /* Ce qu'il apporte et ce qu'il y gagne, par an. null : inconnu. */
  const bilan = (prod, conso) => { const un = (t, x, note) => `<div><span class="cap">${t}</span><b class="nb${x === null ? "" : couleur(x) ? " " + couleur(x) : ""}">${x === null ? "Inconnu" : euro(x)}</b><span class="cap">${note}</span></div>`; return un("Le producteur gagne", prod, "par an, avant frais fixes") + un("Le voisin économise", conso, "par an"); };
  return { SAISONS, REPONSE, actuels, borner, barres, curseurs, bilan, dit };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = PrixVue;
