/* La facture d'un voisin : le prix qu'il paie aux heures où la centrale produit. Aucun écran ici. Testé par tests/test_facture.py.
   Prix de la fourniture seule, en €/MWh hors taxes : { unique }, { hp, hc } ou { hph, hch, hpe, hce } (pleines et creuses, hiver et été). */
const Facture = (() => {
  const TRANCHES = { hph: "Pleines, hiver", hch: "Creuses, hiver", hpe: "Pleines, été", hce: "Creuses, été", hp: "Heures pleines", hc: "Heures creuses", unique: "Prix unique" };
  const SORTES = [["unique"], ["hp", "hc"], ["hph", "hch", "hpe", "hce"]], MIN = 10, MAX = 400, RARE = [30, 250], NUIT = [[22, 6]];
  const bon = v => typeof v === "number" && v >= MIN && v <= MAX, objet = o => o && typeof o === "object" && !Array.isArray(o) ? o : {};
  const jour = v => typeof v === "string" && /^20\d\d-\d\d-\d\d$/.test(v) && !Number.isNaN(Date.parse(v)) && new Date(v).toISOString().slice(0, 10) === v;

  const heure = h => typeof h === "number" && h >= 0 && h <= 24;
  const plages = l => Array.isArray(l) && l.length > 0 && l.length <= 4 && l.every(p => Array.isArray(p) && p.length === 2 && p.every(heure) && p[0] < 24 && p[0] % 24 !== p[1] % 24);

  /* Une ligne abîmée ne donne pas de prix : null. Des heures creuses illisibles redeviennent la nuit. */
  function lire(f) {
    f = objet(f); const prix = objet(f.prix), sorte = SORTES.findLast(s => s.every(k => k in prix)); if (!sorte || !sorte.every(k => bon(prix[k]))) return null;
    return { prix: Object.fromEntries(sorte.map(k => [k, prix[k]])), creuses: plages(f.creuses) ? f.creuses : NUIT, date: jour(f.date) ? f.date : null, ...(Object.hasOwn(UNITES, f.unite) ? { unite: f.unite } : {}), ...(jour(f.accord_le) ? { accord_le: f.accord_le } : {}) };
  }

  /* Chaque prix pèse selon l'énergie que ce voisin reçoit, quart d'heure par quart d'heure. heures : ce qu'il reçoit quand tous partagent
     (moteur.js, partage), 96 cases d'hiver puis 96 d'été ; sinon, ce que la centrale lui donnerait à lui seul.
     hiver : les mois de la saison haute du tarif réseau, dans config.toml. Rend aussi la part de l'hiver, et le prix payé en hiver et en été. */
  function auSoleil(M, centrale, voisin, facture, { hiver }, heures = null) {
    const { prix, creuses } = facture, quatre = "hph" in prix, un = "unique" in prix, nuit = Array.from({ length: 96 }, (_, q) => creuses.some(([a, b]) => a < b ? q >= a * 4 && q < b * 4 : q >= a * 4 || q < b * 4));
    if (!heures) { heures = new Float64Array(192); M.quand(centrale, voisin).forEach((kwh, i) => { heures[(hiver.includes(Math.floor(i / 96) + 1) ? 0 : 96) + i % 96] += kwh; }); }
    const parts = Object.fromEntries(Object.keys(prix).map(k => [k, 0])), somme = [0, 0], verse = [0, 0];
    heures.forEach((kwh, i) => { const s = i < 96 ? 0 : 1, k = un ? "unique" : (nuit[i % 96] ? "hc" : "hp") + (quatre ? s ? "e" : "h" : ""); parts[k] += kwh; somme[s] += kwh; verse[s] += kwh * prix[k]; });
    const total = somme[0] + somme[1]; if (!total) return un ? { paye: prix.unique, parts: { unique: 1 }, hiver: 0, saisons: [prix.unique, prix.unique] } : null;
    for (const k in parts) parts[k] /= total;
    const paye = (verse[0] + verse[1]) / total; return { paye: un ? prix.unique : paye, parts, hiver: somme[0] / total, saisons: [0, 1].map(s => somme[s] ? verse[s] / somme[s] : paye) };      // sans soleil en hiver, pas de prix d'hiver à part
  }

  /* Ce que Florent tape. Une facture écrit le même prix 0,115 €/kWh, 11,5 c€/kWh ou 115 €/MWh : hors de 10 à 400 €/MWh, c'est la mauvaise unité. */
  const UNITES = { eur_kwh: ["€/kWh", 1000], cent_kwh: ["c€/kWh", 10], eur_mwh: ["€/MWh", 1] };
  function lirePrix(texte, unite) {
    const m = /^(\d+(?:[.,]\d+)?)\s*(c?€\/[km]Wh)?$/i.exec(String(texte ?? "").trim()), u = UNITES[unite]; if (!m || !u || m[2] && m[2].toLowerCase() !== u[0].toLowerCase()) return null;
    const v = Math.round(Number(m[1].replace(",", ".")) * u[1] * 1e4) / 1e4; return bon(v) ? v : null;
  }
  const ecrirePrix = (mwh, unite) => String(Math.round(mwh / UNITES[unite][1] * 1e7) / 1e7).replace(".", ",");

  /* « 22 h à 6 h », « 1h30-7h30 et 12h30-14h30 », au quart d'heure le plus proche. */
  const H = String.raw`(\d{1,2})(?:\s*[h:]\s*(\d{2})?)?`, PLAGE = String.raw`(?:de\s+)?${H}\s*(?:à|a|-|–|/)\s*${H}`, PLAGES = new RegExp(String.raw`^${PLAGE}(?:(?:\s*[,;]\s*(?:et\s+)?|\s+et\s+|\s+)${PLAGE})*$`, "i");
  function lireHeures(texte) {
    const t = String(texte ?? "").trim(); if (!PLAGES.test(t)) return null;
    const quart = (a, b) => Number(b || 0) < 60 ? Math.round((Number(a) + Number(b || 0) / 60) * 4) / 4 : NaN;
    const l = [...t.matchAll(new RegExp(PLAGE, "gi"))].map(([, a, b, c, d]) => [quart(a, b), quart(c, d)]);
    return plages(l) ? l : null;
  }
  const dire = h => `${Math.floor(h)} h${h % 1 ? " " + String(Math.round(h % 1 * 60)).padStart(2, "0") : ""}`;
  const ecrireHeures = l => l.map(([a, b]) => `${dire(a)} à ${dire(b)}`).join(", ");

  /* La saisie : { sorte: "1", "2" ou "4", unite, prix: { tranche: texte }, heures, date }. Rend { facture }, ou le champ à revoir et pourquoi.
     Un prix possible mais rare se confirme : « sur » dit lequel, et revient avec la saisie au deuxième essai. */
  const tranches = sorte => SORTES.find(s => s.length === +sorte), dite = date => date.split("-").reverse().join("/");
  function saisir({ sorte, unite, prix, heures, date, sur }, aujourdhui) {
    const lus = {}, exemple = ecrirePrix(115, unite);
    for (const k of tranches(sorte)) {
      const t = String(prix[k] ?? "").trim(), v = lirePrix(t, unite), nom = `« ${TRANCHES[k]} »`; lus[k] = v;
      if (v === null) return { champ: k, erreur: !t ? `Il manque ${nom}, par exemple ${exemple}.` : /^\d+(?:[.,]\d+)?$/.test(t) ? `${nom} : ${t} ${UNITES[unite][0]}, c'est impossible. Vérifie l'unité.` : `${nom} : écris un prix en ${UNITES[unite][0]}, par exemple ${exemple}.` };
    }
    const rares = tranches(sorte).filter(k => lus[k] < RARE[0] || lus[k] > RARE[1]), cle = rares.map(k => k + lus[k]).join();
    if (rares.length && sur !== cle) return { champ: rares[0], sur: cle, erreur: `« ${TRANCHES[rares[0]]} » : ${ecrirePrix(lus[rares[0]], "eur_mwh")} €/MWh, c'est rare. Vérifie l'unité. Si c'est bien écrit ainsi, valide encore une fois.` };
    const creuses = sorte === "1" ? NUIT : lireHeures(heures); if (!creuses) return { champ: "heures", erreur: "Écris les heures creuses ainsi : 22 h à 6 h, 12 h à 14 h." };
    if (date && !jour(date)) return { champ: "date", erreur: "Vérifie la date de la facture." };
    if (date > aujourdhui) return { champ: "date", erreur: "Cette date est dans le futur." };
    return { facture: { prix: lus, creuses, ...(date ? { date } : {}), unite } };
  }
  const enTexte = f => { const unite = f?.unite || (f ? "eur_mwh" : "eur_kwh"), l = Object.entries(f?.prix || {}); return { sorte: String(l.length || 1), unite, prix: Object.fromEntries(l.map(([k, v]) => [k, ecrirePrix(v, unite)])), heures: ecrireHeures(f?.creuses || NUIT), date: f?.date || "" }; };
  const enMots = f => "sa facture" + (f.date ? " du " + dite(f.date) : "");

  return { tranches, saisir, enTexte, enMots, TRANCHES, UNITES, MIN, MAX, NUIT, lire, auSoleil, lirePrix, ecrirePrix, lireHeures, ecrireHeures };
})();
if (typeof module !== "undefined") module.exports = Facture;
