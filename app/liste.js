/* La liste d'appels d'une centrale, pour un tableur français. Testé par tests/test_liste.py.
   Rien n'est recalculé : ce sont les voisins de la fiche, dans l'ordre où les recruter. Ni SIRET, ni compteur, ni code interne. */
const Liste = ((K, A, S) => {
  const NOMS = { inconnue: "inconnu, à trouver", "à trouver": "inconnu, à trouver", probable: "probable, à vérifier", identifiée: "identifié", confirmée: "confirmé par toi" };
  const nombre = (v, d = 0) => typeof v === "number" && isFinite(v) ? v.toFixed(d).replace(/^-(0(\.0+)?)$/, "$1").replace(".", ",") : "";
  const mwh = v => nombre(v / 1000, 1).replace(/,0$/, "");
  const gain = i => r => nombre(r.economie?.[i]);
  const COLONNES = [
    ["Ordre", (r, c, i) => i + 1], ["Nom", r => r.mention_nom === "inconnue" ? "" : r.nom], ["Origine du nom", r => NOMS[r.mention_nom] || NOMS.inconnue], ["Noms possibles, à vérifier", r => r.mention_nom === "inconnue" ? K.possibles(r).map(([n]) => n).join(" ; ") : ""], ["Activité", r => A.activite(r.naf2)],
    ["Adresse", r => K.minus(r.adresse || "")], ["Commune", r => r.commune], ["Distance", (r, c) => K.distance(r, c)],
    ["Consommation (MWh/an)", r => mwh(r.kwh_an)], ["Origine de la consommation", r => r.source], ["Évolution de la consommation", r => r.tendance ? `${nombre(Math.abs(r.tendance.ecart * 100))} % de ${r.tendance.ecart < 0 ? "moins" : "plus"} qu'en ${K.periode(r.tendance)}` : ""], ["Énergie solaire reçue, estimée (MWh/an)", r => mwh(r.recu_kwh)],
    ["Prix proposé, hiver (€/MWh)", r => nombre(r.saisons?.[0])], ["Prix proposé, été (€/MWh)", r => nombre(r.saisons?.[1])], ["Gain estimé, bas (€/an)", gain(0)], ["Gain estimé, milieu (€/an)", gain(1)], ["Gain estimé, haut (€/an)", gain(2)],
    ["État", r => r.etat === "accord" ? "D'accord" : "À recruter"], ["Contact", (r, c, i, s) => s?.contact], ["Téléphone", (r, c, i, s) => s?.tel], ["Appelé le", (r, c, i, s) => s && S.jma(s.appels.at(-1).le)], ["Réponse", (r, c, i, s) => s && S.ISSUES[s.appels.at(-1).issue]], ["À rappeler le", (r, c, i, s) => s?.relance && S.jma(s.relance)], ["Centrale", (r, c) => K.nom(c)],
  ];
  /* Un texte qui commence comme une formule serait exécuté par le tableur : l'apostrophe l'en empêche. Un nombre écrit ici reste un nombre. */
  const cellule = v => { let t = String(v ?? ""); if (/^[=+\-@\t\r]/.test(t) && !/^-\d+(,\d+)?$/.test(t)) t = "'" + t; return /[";\r\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t; };
  const ligne = valeurs => valeurs.map(cellule).join(";") + "\r\n";
  const csv = (c, rangs, suivis = {}) => "\ufeff" + ligne(COLONNES.map(([t]) => t)) + rangs.map((r, i) => ligne(COLONNES.map(([, f]) => f(r, c, i, S.lire(suivis["v_" + r.cle]))))).join("");
  const court = (t, vide) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) || vide;
  const fichier = (c, jour) => `appels-${court(K.nom(c), "centrale")}-${jour}.csv`;
  return { csv, fichier, court };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./affinage.js"), require("./suivi.js")] : [Calculs, Affinage, Suivi]));
if (typeof module !== "undefined") module.exports = Liste;
