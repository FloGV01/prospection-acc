/* L'accueil, une seule liste : « Mes projets » en haut (mesprojets.js), les autres centrales dessous. Des règles, sans écran. Testé par tests/test_accueil.py. */
const Accueil = (K => {
  const PREMIERES = 8, verdict = v => c => c.verdict === v;
  const FILTRES = { toutes: () => true, interessant: verdict("interessant"), creuser: verdict("creuser"), localiser: c => !K.placee(c) };
  const plat = t => t.toLowerCase().normalize("NFD").replace(/\p{M}/gu, ""), contient = (q, ...textes) => plat(textes.filter(Boolean).join(" ")).includes(plat(q));
  /* Les centrales déjà montrées dans « Mes projets ». Un projet archivé rend la sienne à la liste. */
  const prises = projets => new Set(Object.values(projets).filter(p => p && !p.archive).map(p => p.centrale));
  /* centrales : déjà triées. trouve : la recherche en cours, qui passe avant le filtre et montre tout. dabord : celles à mettre devant, dans le même ordre. */
  function autres(centrales, { projets, trouve = null, filtre = FILTRES.toutes, dabord = null, tout = false }) {
    const pris = prises(projets), l = centrales.filter(c => !pris.has(c.id) && (trouve || filtre)(c)), rangees = dabord ? [...l.filter(dabord), ...l.filter(c => !dabord(c))] : l;
    const liste = tout || trouve ? rangees : rangees.slice(0, PREMIERES); return { liste, total: l.length, reste: l.length - liste.length };
  }
  return { FILTRES, contient, prises, autres };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = Accueil;
