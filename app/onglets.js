/* La fiche d'une centrale en quatre onglets : on lit dans « BP », on écrit dans « Paramètres ». L'en-tête reste à l'écran ; un seul onglet est ouvert à la fois. */
const Onglets = (() => {
  const NOMS = [["centrale", "Analyse"], ["recruter", "Prospect"], ["prix", "BP"], ["parametres", "Paramètres"]];
  const VERDICT = { interessant: ["bon", "Intéressant"], creuser: ["moyen", "À creuser"], non: ["", "Pas intéressant"] };
  const lire = v => NOMS.some(([k]) => k === v) ? v : NOMS[0][0], nb = v => Math.round(v).toLocaleString("fr-FR");
  /* e : rendu d'Affinage.calculer. */
  function bref(e) {
    const [pt, mot] = VERDICT[e.verdict];
    return `<span class="pt ${pt}"></span><span class="sr">Verdict estimé : </span>${mot}`;
  }
  const panneaux = (blocs, ouvert) => NOMS.map(([k]) => `<div class="panneau" id="onglet-${k}" role="tabpanel" aria-labelledby="o-${k}"${k === ouvert ? "" : " hidden"}>${blocs[k]}</div>`).join("");
  /* L'accueil : quatre onglets, toujours les mêmes, à la même place. Le nombre dit ce qui attend. */
  const vues = ({ appels }) => [["centrales", "Centrales"], ["batteries", "Batteries"], ["agenda", "Appels", appels], ["zone", "Zone"]].map(([k, t, n]) => [k, n ? `${t} <span class="nb">${nb(n)}</span>` : t]);
  return { NOMS, lire, bref, panneaux, vues };
})();
if (typeof module !== "undefined") module.exports = Onglets;
