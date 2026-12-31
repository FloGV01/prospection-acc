/* Le contrat d'électricité probable d'un voisin, tant que sa facture n'est pas connue. Aucun écran ici. Testé par tests/test_contrat.py.
   Sa taille donne le type de contrat, ses heures de consommation le prix au soleil, son activité la taxe. Prix et sources dans config.toml. */
const Contrat = (F => {
  const type = (mwh, p) => p.contrats.find(t => mwh < t.max_mwh) || p.contrats[p.contrats.length - 1];
  /* Sa consommation, en MWh, pour juger sa puissance. « A » : mesuré par Enedis à l'adresse, un fichier réservé aux sites de plus de 36 kVA.
     98, un immeuble de logements : autant de petits compteurs que de foyers. */
  function taille(v, p) {
    const mwh = v.kwh_an / 1000, [petit, moyen] = p.contrats.map(t => t.max_mwh); if (v.naf2 === "98") return 0;
    /* Son vrai raccordement, s'il est connu, l'emporte : il ne reste à juger que la taille dans sa catégorie. */
    switch (v.signe?.raccord) { case "petit": return Math.min(mwh, petit * .999); case "moyen": return Math.min(Math.max(mwh, petit), moyen * .999); case "haut": return Math.max(mwh, moyen); }
    return Math.max(mwh, v.confiance === "A" ? petit : 0);
  }
  const industrie = naf2 => /^\d\d$/.test(naf2) && +naf2 >= 10 && +naf2 <= 33;

  /* Une industrie grosse consommatrice paie une taxe réduite, à demander à l'administration : on la suppose là où c'est la règle, on la dit possible ailleurs. */
  function taxe(t, naf2, p) {
    const [mini, palier] = p.accise_reduite, gros = !["petit", "moyen"].includes(t.cle);
    return !gros || !industrie(naf2) ? [t.accise, t.accise, t.accise] : p.electro_intensifs.includes(naf2) ? [mini, palier, t.accise] : [palier, t.accise, t.accise];
  }

  /* Les heures où ce soleil sert ce voisin : le calcul long, gardé d'une fois sur l'autre. */
  const memoires = new WeakMap();
  function heures(M, centrale, v, t, p, recu) {
    if (recu) return F.auSoleil(M, centrale, v, { prix: t.central, creuses: F.NUIT }, p, recu);
    let m = memoires.get(M); if (!m) memoires.set(M, m = new Map());
    const k = [centrale.production, centrale.dedie_kwh ?? centrale.kwh_an, v.forme, v.kwh_an, Object.keys(t.central).length].join("|");
    if (!m.has(k)) { if (m.size > 100000) m.clear(); m.set(k, F.auSoleil(M, centrale, v, { prix: t.central, creuses: F.NUIT }, p)); }
    return m.get(k);
  }

  /* Ce que Florent a appris de son vrai contrat. Chaque champ est facultatif ; une date abîmée ou une fin avant la signature ne compte pas. */
  const jour = v => typeof v === "string" && /^20\d\d-\d\d-\d\d$/.test(v) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;
  /* Les trois raccordements, en France : 36 et 250 kVA sont les limites d'Enedis, pas un réglage. */
  const RACCORDS = { petit: "36 kVA au plus", moyen: "36 à 250 kVA", haut: "haute tension" };
  const SORTES = { fixe: "Prix fixe", indexe: "Prix indexé" };
  function lire(o) {
    if (!o || typeof o !== "object" || o.signature && o.fin && o.fin <= o.signature) return null;
    const r = { ...(jour(o.signature) ? { signature: o.signature } : {}), ...(jour(o.fin) ? { fin: o.fin } : {}), ...(Object.hasOwn(SORTES, o.sorte) ? { sorte: o.sorte } : {}), ...(typeof o.minimum === "boolean" ? { minimum: o.minimum } : {}),
      ...(Object.hasOwn(RACCORDS, o.raccord) ? { raccord: o.raccord, ...(typeof o.souscrite === "number" && o.souscrite > 0 && o.souscrite <= 1e6 ? { souscrite: o.souscrite } : {}), ...(o.collective === true ? { collective: true } : {}), ...(jour(o.accord_le) ? { accord_le: o.accord_le } : {}) } : {}) };
    return Object.keys(r).length ? r : null;
  }
  /* Un prix fixe garde le marché du jour de sa signature. Hors de ces deux périodes, ou une fois le contrat terminé, on ne sait pas : la fourchette reste. */
  const fini = (s, jour = new Date().toLocaleDateString("sv-SE")) => !!s?.fin && s.fin < jour;
  const epoque = (s, p) => !s?.signature || s.sorte === "indexe" || fini(s) ? null : s.signature >= p.signe_haut ? "haut" : s.signature >= p.signe_bas[0] && s.signature <= p.signe_bas[1] ? "bas" : null;

  /* recu : les heures où il reçoit, quand tous partagent (moteur.js) ; sinon, comme s'il était seul.
     paye et taxe : [bas, central, haut], en €/MWh. Bas : signé en 2025. Haut : signé aujourd'hui. v.signe : son vrai contrat, s'il est connu. */
  function probable(M, centrale, v, p, recu = null) {
    const t = type(taille(v, p), p), soleil = heures(M, centrale, v, t, p, recu), parts = soleil?.parts ?? null, cles = Object.keys(t.central), a = t.accise, taxes = taxe(t, v.naf2, p);
    const moyen = prix => cles.reduce((s, k) => s + prix[k] * (parts ? parts[k] : 1 / cles.length), 0) * p.ajustement, central = moyen(t.central);
    const quand = epoque(v.signe, p), l = [Math.min(moyen(t.bas), central), central, central * p.contrat_neuf], base = quand === "bas" ? t.bas : t.central, fois = quand === "haut" ? p.contrat_neuf : 1, saisons = soleil && [0, 1].map(s => { const l = cles.filter(k => !/[he]$/.test(k) || k === "unique" || k.endsWith(s ? "e" : "h")), poids = l.reduce((x, k) => x + parts[k], 0); return poids ? l.reduce((x, k) => x + base[k] * parts[k], 0) / poids * fois * p.ajustement : null; });
    return { cle: t.cle, nom: t.nom, prix: Object.fromEntries(cles.map(k => [k, base[k] * fois * p.ajustement])), parts, hiver: soleil?.hiver ?? null, saisons, signe: quand, paye: quand === "bas" ? [l[0], l[0], l[1]] : quand === "haut" ? [l[1], l[2], l[2]] : l,
      taxe: taxes, reduite: taxes[1] < a, reglemente: ["petit", "moyen"].includes(t.cle), public: ["84", "85"].includes(v.naf2), foyers: v.naf2 === "98" };
  }
  return { probable, type, taille, lire, fini, SORTES, RACCORDS };
})(typeof module !== "undefined" ? require("./facture.js") : Facture);
if (typeof module !== "undefined") module.exports = Contrat;
