/* Les couches de la carte, un peu comme sur Géoportail. Aucun écran ici. Testé par tests/test_couches.py. */
const Couches = ({ lire, garder }) => {
  const LISTE = [
    { nom: "photo", groupe: "Fond", titre: "Photo aérienne", depart: true },
    { nom: "centrales", groupe: "Production", titre: "Centrales placées", depart: true },
    { nom: "localiser", groupe: "Production", titre: "Centrales à localiser", depart: true },
    { nom: "indice", groupe: "Production", titre: "Indices de panneaux", depart: false },
    { nom: "voisins", groupe: "Consommateurs", titre: "Voisins de la centrale choisie", depart: true },
    { nom: "immeuble", groupe: "Consommateurs", titre: "Immeubles de logements", depart: false },
    { nom: "borne", groupe: "Consommateurs", titre: "Stations de recharge", depart: false },
    { nom: "cadre", groupe: "Futures centrales", titre: "Terrains du document-cadre", depart: false },
    { nom: "friche", groupe: "Futures centrales", titre: "Friches", depart: false },
    { nom: "parking", groupe: "Futures centrales", titre: "Grands parkings", depart: false },
    { nom: "cercle", groupe: "Règles", titre: "Périmètre", depart: true },
    { nom: "sdis", groupe: "Règles", titre: "Pompiers (SDIS)", depart: true },
  ];
  /* La photo est affichée au départ : un ancien « masquée » ne compte plus ; le reste est repris. */
  const { photo, ...anciennes } = lire("couches", null)?.vues || {}, garde = lire("couches-2", null) || { ...(lire("couches", null) || {}), vues: anciennes }, vues = {};
  for (const c of LISTE) vues[c.nom] = typeof garde.vues?.[c.nom] === "boolean" ? garde.vues[c.nom] : c.depart;
  const borner = v => Math.min(1, Math.max(.2, v));
  let force = typeof garde.opacite === "number" ? borner(garde.opacite) : 1;
  const noter = () => garder("couches-2", { vues, opacite: force });

  return {
    liste: () => LISTE, visible: nom => !!vues[nom],
    basculer(nom) { vues[nom] = !vues[nom]; noter(); return vues[nom]; },
    opacite(v) { if (v !== undefined) { force = borner(v); noter(); } return force; },
    /* Sous la souris, le dernier dessiné ; à côté, le plus proche dans la marge du doigt. */
    sous(x, y, objets, marge = 0) {
      let proche = null, d0 = marge;
      for (let i = objets.length - 1; i >= 0; i--) {
        const o = objets[i], d = Math.hypot(o.x - x, o.y - y) - o.r;
        if (d <= 0) return o;
        if (d < d0) { d0 = d; proche = o; }
      }
      return proche;
    },
  };
};
/* Rien ne se cache sur la carte : un compteur s'écarte des centrales, un nom de commune prend la première place libre. */
/* Cochée, la photo se voit toujours ; de loin, elle est adoucie pour laisser lire les points. k : points par kilomètre. */
Couches.fondu = k => Math.min(1, Math.max(.75, .75 + (k - 45) / 260));
/* Le cercle prend 4 cinquièmes de la place libre. */
Couches.echelle = (rayon, large, haut) => Math.min(large, haut) * .8 / (2 * rayon);
/* Des sites au même endroit font un seul point : le plus gros le représente. */
Couches.grouper = (voisins, k, pas = 7) => {
  const cases = new Map();
  for (const v of voisins) { if (v.x === undefined) continue; const cle = Math.round(v.x * k / pas) + "," + Math.round(v.y * k / pas), g = cases.get(cle); cases.set(cle, !g ? { cle: v.cle, x: v.x, y: v.y, kwh_an: v.kwh_an, nombre: 1 } : v.kwh_an > g.kwh_an ? { ...g, cle: v.cle, x: v.x, y: v.y, kwh_an: v.kwh_an, nombre: g.nombre + 1 } : { ...g, nombre: g.nombre + 1 }); }
  return [...cases.values()];
};
const libre = (b, pris) => !pris.some(p => p[0] < b[2] && p[2] > b[0] && p[1] < b[3] && p[3] > b[1]);
Couches.libre = libre;
Couches.degager = (x, y, r, pris) => {
  const va = (dx, dy) => libre([x + dx - r, y + dy - r, x + dx + r, y + dy + r], pris); if (va(0, 0)) return [0, 0];
  for (let d = 8; d <= 44; d += 4) for (let i = 0; i < 16; i++) { const dx = d * Math.cos(i * Math.PI / 8), dy = d * Math.sin(i * Math.PI / 8); if (va(dx, dy)) return [dx, dy]; }
  return [0, 0];
};
/* À côté d'un repère de rayon r : à droite, à gauche, dessous, dessus. */
Couches.autour = (demi, r) => [[demi + r + 5, 0], [-demi - r - 5, 0], [0, r + 11], [0, -r - 11]];
Couches.poser = (x, y, demi, pris, places = [[0, 19], [0, -19], [demi + 14, 0], [-demi - 14, 0], [0, 32], [0, -32]]) => places.find(([dx, dy]) => libre([x + dx - demi, y + dy - 7, x + dx + demi, y + dy + 7], pris)) || null;
/* Centrales placées à moins de 300 m d'un terrain : il est peut-être déjà équipé. */
Couches.deja = (terrain, centrales) => centrales.filter(c => c.localisation !== "à localiser" && Math.hypot(c.x - terrain.x, c.y - terrain.y) < .3);
if (typeof module !== "undefined") module.exports = Couches;
