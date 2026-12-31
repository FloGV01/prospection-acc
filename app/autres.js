/* Immeubles de logements et stations de recharge autour d'une centrale. Testé par tests/test_autres.py.
   Hors calcul tant que Florent ne les ajoute pas : un immeuble demande l'accord de chaque foyer, et la consommation d'une borne est inconnue. */
const Autres = (K => {
  const { nb } = K, des = (n, un, plusieurs) => `${nb(n)} ${n > 1 ? plusieurs : un}`;
  const nom = a => a.type === "immeuble" ? K.minus(a.adresse) : a.nom;
  const detail = a => a.type === "immeuble" ? `${nb(a.logements)} logements, ${nb(a.kwh_an / 1000)} MWh mesurés par Enedis` : `${des(a.points, "point", "points")} de recharge, ${nb(a.kw)} kW. Consommation inconnue`;
  /* deja : les clés de ceux que Florent a ajoutés à cette centrale. */
  function autour(liste, c, deja) {
    const max = c.perimetre ? c.perimetre / 2 : 2, pris = new Set(deja);
    return liste.map(a => ({ ...a, distance_m: Math.round(Math.hypot(a.x - c.x, a.y - c.y) * 1000) })).filter(a => a.distance_m <= max * 1000 && !pris.has(a.cle))
      .sort((a, b) => (b.kwh_an || 0) - (a.kwh_an || 0) || (b.kw || 0) - (a.kw || 0));
  }
  /* Dans la fiche : les plus gros des deux sortes. Le reste se voit sur la carte. */
  const montres = l => ["immeuble", "borne"].flatMap(t => l.filter(a => a.type === t).slice(0, t === "borne" ? 4 : 8));
  const combien = l => { const n = l.filter(a => a.type === "immeuble").length, m = l.length - n; return [n && des(n, "immeuble", "immeubles"), m && des(m, "station de recharge", "stations de recharge")].filter(Boolean).join(", "); };
  /* Ce qui préremplit « Ajouter un voisin ». Rien n'est enregistré avant qu'il valide. */
  const saisie = a => a.type === "immeuble"
    ? { nom: `Immeuble, ${nom(a)}`, conso: nb(a.kwh_an / 1000, 1), naf2: "98", de: a.cle, x: a.x, y: a.y, aide: `${nb(a.logements)} logements : chaque foyer doit dire oui. Ne garde que la part qui accepterait.` }
    : { nom: a.nom, conso: "", naf2: "47", de: a.cle, x: a.x, y: a.y, aide: `Consommation à demander à ${[a.operateur || "son exploitant", a.tel].filter(Boolean).join(", ")}. L'activité « commerce » donne la courbe la plus proche.` };
  return { autour, combien, detail, montres, nom, saisie };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = Autres;
