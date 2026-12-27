/* Le tri des centrales, partagé entre appareils : un usage de depot.js. Testé par tests/test_garde.py.
   « À étudier » s'enregistre comme les autres : effacer la ligne ferait revenir un vieux choix. */
const Garde = (D => ({ lire, garder, change, ...reste }) => {
  const ETATS = ["retenue", "ecartee", "etude"], local = lire("maquette-tri", {});
  let tri, recu = false;
  const refaire = () => {
    const lignes = depot.tout();
    tri = recu ? {} : { ...local };
    for (const [id, d] of Object.entries(lignes)) tri[id] = d.etat;
    for (const id in tri) if (tri[id] === "etude") delete tri[id];
    garder("maquette-tri", tri);
  };
  const depot = D({
    nom: "tri", lire, garder, ...reste, valider: (id, d) => ETATS.includes(d.etat), change() { refaire(); change(); },
    premiere(distant, modifier) {
      recu = true;
      if (lire("tri-repris", false)) return;      // choix faits avant que la base existe : sans date, tout autre choix les bat
      modifier(a => { for (const [id, etat] of Object.entries(local)) if (!(id in distant) && !(id in a)) a[id] = { etat, le: "" }; });
      garder("tri-repris", true);
    },
  });
  refaire();
  return { tri: () => ({ ...tri }), brancher: depot.brancher, reessayer: depot.reessayer, etat: depot.etat, choisir: (id, etat) => depot.ecrire({ [id]: { etat } }) };
})(typeof module !== "undefined" ? require("./depot.js") : Depot);
if (typeof module !== "undefined") module.exports = Garde;
