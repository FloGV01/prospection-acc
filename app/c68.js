/* Le fichier « informations techniques et contractuelles » d'Enedis, flux C68 : ce qu'il dit du raccordement d'un voisin. Aucun écran ici.
   Guide Enedis.SGE.GUI.0504, version 1.2.0. Ni nom, ni adresse, ni numéro de compteur ne sortent d'ici. Testé par tests/test_c68.py. */
const C68 = (() => {
  const non = refus => ({ refus }), COURBE = "C'est une courbe de charge. Dépose-la avec « J'ai sa courbe ».", PAS_LUI = "Ce n'est pas le fichier du contrat. Demande à Enedis les informations techniques et contractuelles (C68).";
  const objet = x => x && typeof x === "object" && !Array.isArray(x) ? x : {}, liste = x => Array.isArray(x) ? x : [], dit = x => typeof x === "string" || typeof x === "number" ? String(x).trim() : "";
  const FOIS = { VA: .001, W: .001, KVA: 1, KW: 1, MVA: 1000, MW: 1000 }, SEGMENTS = { C5: "petit", C4: "moyen", C3: "haut", C2: "haut" };
  function puissance(valeur, unite) {
    const m = /^(\d+(?:[.,]\d+)?)\s*([a-zA-Z]*)$/.exec(dit(valeur)), f = m && FOIS[(m[2] || dit(unite) || "kVA").toUpperCase()];
    return f ? Math.round(+m[1].replace(",", ".") * f * 100) / 100 : null;
  }
  /* La tension passe avant le segment : C1 dit seulement que le client a signé avec Enedis. */
  const raccorder = (tension, segment, kva) => /^HT/i.test(tension) ? "haut" : /^BT.*INF/i.test(tension) ? "petit" : /^BT.*SUP/i.test(tension) ? "moyen" : SEGMENTS[segment] || (kva > 250 ? "haut" : null);
  const colle = (raccord, kva) => kva > 0 && (raccord === "haut" || (raccord === "petit" ? kva <= 36 : kva > 36 && kva <= 250));
  function point({ prm, segment, tension, puissances, collective }) {
    const kva = Math.max(0, ...puissances.filter(v => v !== null)), raccord = raccorder(tension, segment, kva);
    return { fin_prm: prm.slice(-4), raccord, ...(colle(raccord, kva) ? { souscrite: kva } : {}), ...(collective && !/^(non|false|0)$/i.test(collective) ? { collective: true } : {}) };
  }

  function depuisJson(t) {
    let f; try { f = JSON.parse(t); } catch { return non("Ce fichier est incomplet ou abîmé. Reprends l'original d'Enedis."); }
    if (Array.isArray(f?.mesures)) return non(f.header?.codeFlux === "R63" ? COURBE : "C'est un relevé de consommation, pas le fichier du contrat. Demande les informations techniques et contractuelles (C68).");
    return conclure(liste(f).map(objet).flatMap(p => liste(p.situationsContractuelles).map(objet).map(s => {
      const tarif = objet(s.structureTarifaire), p1 = objet(tarif.puissanceSouscrite), classes = ["grilleTurpe", "grilleFournisseur"].flatMap(g => liste(objet(tarif[g]).classesTemporelles)).map(k => objet(objet(k).puissance));
      return { prm: dit(p.idPrm), segment: dit(s.segment), tension: dit(objet(objet(p.situationAlimentation).alimentationPrincipale).domaineTension), puissances: [p1, ...classes].map(x => puissance(x.valeur, x.unite)), collective: dit(objet(objet(p.syntheseContractuelle).autoConsommationCollective).libelle) };
    })));
  }

  function depuisCsv(t) {
    const lignes = t.split(/\r?\n/).filter(l => l.trim()), couper = l => l.split(";").map(x => x.replace(/^\s*"|"\s*$/g, "").trim()), tete = couper(lignes[0]).map(x => x.toLowerCase()), ou = nom => tete.indexOf(nom);
    if (/horodate/i.test(lignes.slice(0, 12).join())) return non(COURBE);
    if (ou("prm") < 0 || ou("segment") < 0) return non(PAS_LUI);
    return conclure(lignes.slice(1).map(couper).map(l => { const x = nom => l[ou(nom)] || ""; return { prm: x("prm"), segment: x("segment"), tension: x("domaine de tension"), puissances: [puissance(x("puissance souscrite"))], collective: x("autoconsommation collective") }; }));
  }

  function conclure(tous) {
    if (!tous.length) return non("Il n'y a aucun compteur dans ce fichier.");
    const ici = tous.filter(p => !/^P/i.test(p.segment)); if (!ici.length) return non("C'est le contrat d'un producteur, pas d'un consommateur.");
    const vus = new Set(), points = ici.map(p => ({ prm: p.prm, ...point(p) })).filter(p => { const k = JSON.stringify(p); return p.raccord && !vus.has(k) && vus.add(k); }).map(({ prm, ...p }) => p);
    return points.length ? { points } : non("Ce fichier ne dit ni la tension, ni la puissance souscrite. Choisis-la toi-même.");
  }

  function lire(texte) {
    const t = String(texte ?? "").replace(/^\ufeff/, "").trim();
    return !t ? non("Ce fichier est vide.") : /^[{[]/.test(t) ? depuisJson(t) : depuisCsv(t);
  }
  /* Une archive peut contenir plusieurs fichiers, et un compte rendu. */
  function reunir(textes) { const lus = textes.map(lire), bons = lus.filter(l => l.points); return bons.length ? { points: bons.flatMap(l => l.points) } : lus[0]; }
  return { lire, reunir };
})();
if (typeof module !== "undefined") module.exports = C68;
