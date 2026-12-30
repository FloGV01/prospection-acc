/* La carte de France : toutes les centrales dès 36 kW, triées par un potentiel grossier. Aucun écran ici. Testé par tests/test_france_app.py.
   Fichiers préparés par src/prospection/france.py : un par département, lus un seul à la fois. */
const France = (() => {
  const EPCI = /^\d{9}$/, ID = /^[A-Za-z0-9]+$/, RANG = { ok: 0, sans_injection: 1, inconnu: 2, hors_enedis: 3, rte: 4 };
  const TAILLES = { plafond: ["Moins de 5 MW", { max_kw: 5000 }], petites: ["36 à 500 kW", { max_kw: 500 }], moyennes: ["500 kW à 5 MW", { min_kw: 500, max_kw: 5000 }], grandes: ["5 MW et plus", { min_kw: 5000 }], toutes: ["Toutes les puissances", {}] };
  const simple = t => String(t ?? "").toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^a-z0-9]+/g, " ").trim();

  const lire = d => d.lignes.map(([id, nom, insee, kw, annee, mwh, origine, potentiel, etat]) => {
    const [commune, epci, x, y, autour, partiel] = d.communes[insee];
    return { id, nom, insee, commune, epci, interco: d.epcis[epci] || null, x, y, autour, partiel, kw, annee, mwh, origine, potentiel, etat };
  });

  /* min_kw compris, max_kw non compris : une opération doit rester sous 5 MW. commune : un bout du nom de la commune, ou de la centrale. insee : des communes exactes, choisies sur la carte. */
  function trier(lignes, { min_kw = 0, max_kw = Infinity, commune = "", insee = null } = {}) {
    const q = insee ? "" : simple(commune);
    return lignes.filter(l => l.kw >= min_kw && l.kw < max_kw && (!insee || insee.includes(l.insee)) && (!q || simple(l.commune).includes(q) || simple(l.nom).includes(q)))
      .sort((a, b) => RANG[a.etat] - RANG[b.etat] || (b.potentiel ?? 0) - (a.potentiel ?? 0) || b.kw - a.kw);
  }

  /* Ce qu'il faut savoir avant de demander une étude. Hors Enedis n'est pas inéligible : la loi vise tout réseau public de distribution. */
  const mention = (l, plafond) => l.etat === "rte" ? "Réseau de transport : inéligible" : l.etat === "hors_enedis" ? "Hors Enedis, non étudiée" : l.kw >= plafond ? "Au-dessus du plafond habituel de 5 MW" : l.etat === "sans_injection" ? "Aucune injection au registre : peut-être tout consommé sur place" : l.etat === "inconnu" ? "Consommation autour inconnue" : "";
  const enedis = l => ["ok", "sans_injection", "inconnu"].includes(l.etat), etudiable = l => enedis(l) && EPCI.test(l.epci);
  /* Le potentiel est limité par une consommation dont il manque des communes : c'est un minimum. */
  const auMoins = l => l.partiel && l.potentiel !== null && l.potentiel < l.mwh;
  /* L'énergie du registre n'est sans doute que ce qui reste après une consommation sur place. */
  const surplus = (l, seuil) => l.origine === "registre" && l.mwh * 1000 / l.kw < seuil;

  /* Cinq teintes, autant de départements dans chacune : la borne haute de chaque classe. */
  function classes(nombres) { const t = [...nombres].sort((a, b) => a - b); return t.length ? [...new Set([1, 2, 3, 4, 5].map(i => t[Math.ceil(t.length * i / 5) - 1]))] : []; }
  const classe = (n, bornes) => { const i = bornes.findIndex(b => n <= b); return i < 0 ? bornes.length - 1 : i; };

  /* Une étude porte sur toute l'intercommunalité : une ligne par intercommunalité, avec les centrales qui l'ont motivée. */
  const cle = epci => `z_${epci}_demande`;
  function lireUne(v) {
    const centrales = Array.isArray(v?.centrales) ? [...new Set(v.centrales.filter(x => typeof x === "string" && ID.test(x)))].slice(0, 200) : [];
    return centrales.length ? { centrales, ...(typeof v.nom === "string" && v.nom.trim() ? { nom: v.nom.trim().slice(0, 120) } : {}) } : null;
  }
  const demandes = brutes => Object.fromEntries(Object.entries(brutes || {}).filter(([e]) => EPCI.test(e)).map(([e, v]) => [e, lireUne(v)]).filter(([, v]) => v));
  function demande(epci, id, deja = {}, nom) {
    if (!EPCI.test(epci) || !ID.test(id)) return null;
    const avant = deja[epci], n = nom || avant?.nom;
    return { [cle(epci)]: { valeur: { centrales: [...new Set([...(avant?.centrales || []), id])], ...(n ? { nom: n } : {}) } } };
  }
  function retirer(epci, id, deja = {}) {
    const avant = deja[epci], reste = (avant?.centrales || []).filter(x => x !== id);
    return { [cle(epci)]: { valeur: reste.length ? { ...avant, centrales: reste } : null } };
  }
  return { cle, TAILLES, simple, lire, trier, mention, enedis, etudiable, auMoins, surplus, classes, classe, demandes, demande, retirer };
})();
if (typeof module !== "undefined") module.exports = France;
