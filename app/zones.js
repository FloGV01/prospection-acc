/* Les zones étudiées : une intercommunalité, ses fichiers, et ce qui vit dans une autre. Aucun écran ici. Testé par tests/test_zones_app.py.
   Une seule zone est chargée à la fois. Tout ce qui date d'avant les zones appartient à la première. */
const Zones = (() => {
  const PREMIERE = "240100883", valide = epci => typeof epci === "string" && /^\d{9}$/.test(epci), de = epci => valide(epci) ? epci : PREMIERE;
  /* La zone gardée sur cet appareil, sinon la première. */
  const lire = (liste, voulue) => liste.find(z => z.epci === voulue) || liste[0] || null;
  function dossier(epci) { if (!valide(epci)) throw new Error("Zone illisible"); return `donnees/zones/${epci}/`; }
  /* cles : { zone: { centrales, voisins } }, pour les zones déjà lues. nouvelles : les centrales ajoutées à la main.
     zone(id) : le code de l'autre zone où vit cette centrale, "" si on ne sait pas encore, null si elle est ici ou nulle part. */
  function ailleurs(liste, ici, cles, nouvelles = {}) {
    const autres = liste.filter(z => z.epci !== ici), pret = autres.every(z => cles[z.epci]), centrales = new Map(), voisins = new Set();
    for (const z of autres) { const c = cles[z.epci]; if (!c) continue; for (const id of c.centrales) centrales.set(id, z.epci); for (const cle of c.voisins) voisins.add(cle); }
    const siennes = new Set(cles[ici]?.centrales || []);
    return { pret, voisin: cle => !pret || voisins.has(cle),
      zone(id) { const n = nouvelles[id]; if (n) { const z = de(n.zone); return z === ici ? null : z; } return siennes.has(id) ? null : centrales.get(id) ?? (pret ? null : ""); } };
  }
  return { PREMIERE, de, lire, dossier, ailleurs };
})();
if (typeof module !== "undefined") module.exports = Zones;
