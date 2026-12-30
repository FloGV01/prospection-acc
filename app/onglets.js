/* La fiche d'une centrale en quatre onglets : on lit dans « Prix et BP », on écrit dans « Paramètres ». L'en-tête reste à l'écran ; un seul onglet est ouvert à la fois. */
const Onglets = (() => {
  const NOMS = [["recruter", "Recruter"], ["prix", "Prix et BP"], ["parametres", "Paramètres"], ["centrale", "Centrale"]];
  const VERDICT = { interessant: ["bon", "Intéressant"], creuser: ["moyen", "À creuser"], non: ["", "Pas intéressant"] };
  const lire = v => NOMS.some(([k]) => k === v) ? v : NOMS[0][0], nb = v => Math.round(v).toLocaleString("fr-FR");
  /* e : rendu d'Affinage.calculer. */
  function bref(e) {
    const [pt, mot] = VERDICT[e.verdict], n = e.rangs.length, fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    return `${fait("Verdict estimé", `<span class="pt ${pt}"></span>${mot}`)}${fait("Énergie partagée", `${nb(e.total_kwh / 1000)} MWh`)}${fait("Voisins d'accord", n ? `${nb(e.accords || 0)} sur ${nb(n)}` : "Aucun voisin")}`;
  }
  const panneaux = (blocs, ouvert) => NOMS.map(([k]) => `<div class="panneau" id="onglet-${k}" role="tabpanel" aria-labelledby="o-${k}"${k === ouvert ? "" : " hidden"}>${blocs[k]}</div>`).join("");
  /* L'accueil : quatre onglets, toujours les mêmes, à la même place. Le nombre dit ce qui attend. */
  const vues = ({ projets, appels }) => [["centrales", "Centrales"], ["projets", "Projets", projets], ["agenda", "Appels", appels], ["zone", "Zone"]].map(([k, t, n]) => [k, n ? `${t} <span class="nb">${nb(n)}</span>` : t]);
  return { NOMS, lire, bref, panneaux, vues };
})();
if (typeof module !== "undefined") module.exports = Onglets;
