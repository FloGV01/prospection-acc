/* Le poste électrique probable d'un point, d'après les lignes basse tension d'Enedis. Un indice, jamais une preuve, et sans effet sur le calcul. Testé par tests/test_postes.py. */
const Postes = brut => {
  const PAS = .01, CASE = 10, INCONNU = -1, cases = new Map(), cle = (x, y) => Math.floor(x / CASE) + "|" + Math.floor(y / CASE);
  for (const [poste, ...d] of brut.postes) for (let i = 0, x = 0, y = 0; i < d.length; i += 2) {
    x += d[i]; y += d[i + 1]; const k = cle(x, y); if (!cases.has(k)) cases.set(k, []); cases.get(k).push([x, y, poste]);
  }

  /* x, y : en km, sur la carte. Le poste de la ligne la plus proche ; rien si elle est trop loin, si son poste est inconnu, ou si un autre poste est presque aussi près. */
  function trouver(x, y) {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    const X = x / PAS, Y = y / PAS, portee = (brut.distance_m + brut.marge_m) / 1000 / PAS, n = Math.ceil(portee / CASE), pres = new Map();
    for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) for (const [a, b, p] of cases.get(cle(X + i * CASE, Y + j * CASE)) || []) {
      const m = Math.hypot(a - X, b - Y) * PAS * 1000; if (m < (pres.get(p) ?? Infinity)) pres.set(p, m);
    }
    const [un, deux] = [...pres].sort((a, b) => a[1] - b[1]);
    return !un || un[1] > brut.distance_m || un[0] === INCONNU || deux && deux[1] - un[1] <= brut.marge_m ? null : un[0];
  }

  /* Les voisins derrière le même poste que la centrale ; null si la question ne se pose pas. sur : leur adresse est connue au numéro près.
     Un site en haute tension n'est derrière aucun poste de quartier. */
  function memes(centrale, voisins) {
    const ici = centrale.kw > brut.centrale_max_kw || centrale.localisation === "à localiser" ? null : trouver(centrale.x, centrale.y);
    return ici === null ? null : voisins.filter(v => !["gros", "tres_gros"].includes(v.contrat?.cle) && !["refus", "retire", "ailleurs"].includes(v.etat) && trouver(v.x, v.y) === ici).map(v => ({ cle: v.cle, sur: v.precision === "numéro" }));
  }
  return { trouver, memes };
};
if (typeof module !== "undefined") module.exports = Postes;
