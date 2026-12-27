/* La tournée : les voisins à voir, rue par rue. Aucun écran ici. Testé par tests/test_tournee.py. */
const Tournee = (() => {
  const LONG = { ALL: "ALLEE", AV: "AVENUE", AVE: "AVENUE", BD: "BOULEVARD", BLD: "BOULEVARD", CHE: "CHEMIN", CHEM: "CHEMIN", IMP: "IMPASSE", PL: "PLACE", RTE: "ROUTE", R: "RUE" };
  const VOIE = "(?:RUE|AVENUE|AVE?|ALLEE|ALL|BOULEVARD|BL?D|CHEMIN|CHEM?|IMPASSE|IMP|PLACE|PL|ROUTE|RTE|QUAI|SQUARE|COURS|MONTEE|PASSAGE)\\.?";
  const NUMERO = "(\\d+(?:\\s*[-/]\\s*\\d+)?)\\s*(BIS|TER|QUATER|[A-Z])?";
  const AVEC = new RegExp(`(?:^|[^\\d])${NUMERO}\\s+(${VOIE}\\s.+)$`), SANS = new RegExp(`(?:^|\\s)(${VOIE}\\s.+)$`), AUTRE = /^(\d+(?:-\d+)?)(),?\s+(.+)$/;
  const simple = s => String(s || "").normalize("NFD").replace(/\p{M}/gu, "").toUpperCase().replace(/\s+/g, " ").trim();

  /* « ZA EN POINT BOEUF 10 RUE DES FRERES SALVEZ 01500 AMBERIEU » : le numéro, et la rue écrite toujours pareil. */
  function couper(adresse) {
    const s = simple(adresse).replace(/ \d{5} .*$/, ""), m = AVEC.exec(s), n = !m && SANS.exec(s), a = !m && !n && AUTRE.exec(s);
    const rue = m ? m[3] : n ? n[1] : a ? a[3] : s, numero = m || a;
    return { numero: numero ? (numero[1].replace(/\s/g, "").replace(/^0+(?=\d)/, "") + (numero[2] ? " " + numero[2].toLowerCase() : "")) : "", rue: rue.replace(/^([A-Z]+)\.? /, (t, v) => (LONG[v] || v) + " ").replace(/ BAT(?:IMENT)? \S+$/, "").replace(/[\s-]+$/, "") };
  }

  /* L'itinéraire s'ouvre dans Google Maps : seule l'adresse y va, jamais le nom de l'entreprise. */
  const lien = v => `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent([v.adresse, v.commune].filter(Boolean).join(", "))}`;

  /* depart : { x, y } en km. Chaque rue une seule fois, toujours la plus proche de la précédente ; les numéros dans l'ordre. km : à vol d'oiseau. */
  function grouper(voisins, depart) {
    const rues = new Map();
    for (const v of voisins) {
      const { numero, rue } = couper(v.adresse), cle = rue && rue + "|" + simple(v.commune); if (!rues.has(cle)) rues.set(cle, { rue, commune: rue ? v.commune : "", l: [] }); rues.get(cle).l.push({ v, numero });
    }
    const n = x => x.numero ? parseInt(x.numero, 10) : Infinity, moyenne = (l, k) => l.reduce((s, x) => s + x.v[k], 0) / l.length;
    const reste = [...rues.values()].map(r => ({ ...r, l: r.l.sort((a, b) => n(a) === n(b) ? 0 : n(a) - n(b)), x: moyenne(r.l, "x"), y: moyenne(r.l, "y") })), perdues = reste.filter(r => !r.rue || !Number.isFinite(r.x)), aller = reste.filter(r => !perdues.includes(r));
    const arret = (r, km) => ({ rue: r.rue, commune: r.commune, km, lien: r.rue ? lien(r.l[0].v) : null, voisins: r.l.map(x => ({ cle: x.v.cle, numero: x.numero })) }), tour = [];
    let ici = depart;
    while (aller.length) {
      const d = r => Math.hypot(r.x - ici.x, r.y - ici.y), r = aller.reduce((a, b) => d(b) < d(a) ? b : a); tour.push(arret(r, d(r))); ici = r; aller.splice(aller.indexOf(r), 1);
    }
    return [...tour, ...perdues.map(r => arret(r, null))];
  }
  return { couper, grouper };
})();
if (typeof module !== "undefined") module.exports = Tournee;
