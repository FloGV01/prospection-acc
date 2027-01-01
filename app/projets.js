/* Un projet de boucle : une vue posée sur une centrale. Aucun écran ici. Testé par tests/test_projets.py.
   Ce que Florent apprend (consommations, factures, accords, refus, voisins ajoutés) est commun à tous les projets ;
   ce qu'il choisit (voisins écartés, prix, réglages du business plan) est propre à chacun. Un projet s'archive ou se supprime ; les deux s'annulent. */
const Projets = ((K, Z, B) => {
  const ETAPES = { idee: "Idée", contact: "Contact pris", qualification: "En qualification", pret: "Prêt à présenter", abandonne: "Abandonné" };
  const VERDICT = { interessant: "Intéressant", creuser: "À creuser", non: "Pas intéressant" }, NOM_MAX = 120, NOTE_MAX = 2000, LIEU_MAX = 200;
  /* La fin du contrat et l'accord de l'acheteur sont des faits, lus sur un papier : ils ne dépendent pas du projet. */
  const FAITS_BP = ["fin", "ecrit", "neuve", "support"], estProjet = id => /^P[A-Za-z0-9]{8}$/.test(id);
  const objet = o => o && typeof o === "object" && !Array.isArray(o) ? o : {}, nombre = v => typeof v === "number" && Number.isFinite(v);
  const texte = (v, max) => typeof v === "string" && v.trim() && v.trim().length <= max ? v.trim() : "";
  /* Une taille de batterie, en kW : 0 (hôte retiré exprès) à 1 000. Filtre de forme, lu avant les réglages, partagé avec affinage.js : si kw_max monte dans config.toml, le monter ici aussi. */
  const TAILLE_MAX = 1000, estTaille = v => nombre(v) && v >= 0 && v <= TAILLE_MAX, lireTailles = o => Object.fromEntries(Object.entries(objet(o)).filter(([, v]) => estTaille(v)));
  const jour = v => typeof v === "string" && /^20\d\d-\d\d-\d\d$/.test(v);
  const sauf = (o, cles) => Object.fromEntries(Object.entries(objet(o)).filter(([k]) => !cles.includes(k)));
  const ecartes = choix => Object.fromEntries(Object.entries(objet(choix)).filter(([, v]) => objet(v).etat === "retire").map(([k, v]) => [k, { etat: "retire", ...(v.qui ? { qui: v.qui } : {}) }]));
  /* Écarté de la version de travail, un voisin peut avoir dit oui ou non pour de bon : « commun » garde sa réponse pour les projets. */
  const COMMUNS = ["accord", "refus"], reponse = v => objet(v).etat !== "retire" ? v : COMMUNS.includes(v.commun) ? { etat: v.commun, ...(v.qui ? { qui: v.qui } : {}) } : null;

  const identifiant = () => { const L = "abcdefghijkmnpqrstuvwxyz23456789"; return "P" + [...crypto.getRandomValues(new Uint32Array(8))].map(n => L[n % L.length]).join(""); };
  function lireRepere(r) {
    r = objet(r); if (!jour(r.le) || !VERDICT[r.verdict] || !nombre(r.kwh) || !nombre(r.voisins)) return null;
    return { le: r.le, verdict: r.verdict, kwh: r.kwh, gain: Array.isArray(r.gain) && r.gain.length === 3 && r.gain.every(nombre) ? r.gain : null, voisins: r.voisins, ...(typeof r.reglages === "string" && r.reglages.length <= 2000 ? { reglages: r.reglages } : {}) };
  }
  /* brut : les lignes de la base, rangées par champ. Sans nom ni centrale, ce n'est pas un projet. */
  function lire(brut) {
    const nom = texte(brut.nom, NOM_MAX), centrale = /^[A-Za-z0-9]+$/.test(brut.centrale) && typeof brut.centrale === "string" ? brut.centrale : ""; if (!nom || !centrale) return null;
    return { nom, centrale, zone: Z.de(brut.zone), lieu: texte(brut.lieu, LIEU_MAX), etape: Object.hasOwn(ETAPES, brut.etape) ? brut.etape : "idee", note: texte(brut.note, NOTE_MAX), archive: brut.archive === true, repere: lireRepere(brut.repere), choix: ecartes(brut.choix), prix: objet(brut.prix), cercle: objet(brut.cercle).voisins ? brut.cercle : null, optimum: objet(brut.optimum).voisins ? brut.optimum : null, bp: sauf(brut.bp, FAITS_BP), tailles: lireTailles(brut.tailles), producteurs: B.lire(brut.producteurs) };
  }

  /* ---------- Écrire ---------- */
  const champ = (id, quoi, valeur) => ({ [`j_${id}_${quoi}`]: { valeur } });
  /* Un producteur de la boucle, en plus de la centrale du projet : v à null pour le retirer. */
  const producteur = (id, centrale, v) => ({ [`e_${id}_${centrale}`]: { valeur: v } });
  const lignes = (id, p) => ({
    ...Object.assign({}, ...Object.entries(p.producteurs || {}).map(([k, v]) => producteur(id, k, v))),
    ...champ(id, "nom", p.nom), ...champ(id, "centrale", p.centrale), ...champ(id, "zone", Z.de(p.zone)), ...(p.lieu ? champ(id, "lieu", p.lieu.slice(0, LIEU_MAX)) : {}), ...champ(id, "etape", p.etape || "idee"), ...(p.note ? champ(id, "note", p.note) : {}), ...(p.repere ? champ(id, "repere", p.repere) : {}),
    ...(p.cercle ? { [`o_${id}_cercle`]: { valeur: p.cercle } } : {}), ...(p.optimum ? { [`o_${id}_optimum`]: { valeur: p.optimum } } : {}),
    ...Object.fromEntries([...Object.entries(p.choix).map(([k, v]) => [`c_${id}_${k}`, v]), ...Object.entries(p.prix).map(([k, v]) => [`p_${id}_${k}`, v]), ...Object.entries(p.bp).map(([k, v]) => [`b_${id}_${k}`, v]), ...Object.entries(lireTailles(p.tailles)).map(([k, v]) => [`h_${id}_${k}`, v])].map(([k, valeur]) => [k, { valeur }])),
  });
  /* affinage, bp et tailles : ce qui est déjà choisi pour la centrale, copié tel quel. lieu : la commune et l'intercommunalité, tant que la zone n'est pas prête. */
  function creer(id, { nom, centrale, zone, lieu }, affinage, bp, repere, tailles = {}) {
    const a = objet(affinage), retires = Object.entries(objet(a.ajoutes)).filter(([, x]) => objet(x).etat === "retire").map(([k]) => [k, { etat: "retire" }]);
    return lignes(id, { nom, centrale, zone, lieu, repere, choix: { ...ecartes(a.choix), ...Object.fromEntries(retires) }, prix: objet(a.prix), cercle: a.cercle, optimum: a.optimum, bp: sauf(bp, FAITS_BP), tailles });
  }
  /* Seulement ce qui a changé depuis l'ouverture de la saisie : un autre appareil a pu modifier le reste. */
  function changements(id, avant, apres) {
    const net = p => ({ nom: p.nom.trim(), etape: p.etape, note: p.note.trim() || null }), a = net(avant), b = net(apres);
    return Object.assign({}, ...Object.keys(b).filter(k => a[k] !== b[k]).map(k => champ(id, k, b[k])));
  }
  /* Ses lignes à lui, jamais celles de sa centrale ni de ses voisins. remet : de quoi annuler. */
  function supprimer(lignes, id) {
    const siennes = Object.entries(lignes).filter(([k, d]) => /^[jcpboeh]_/.test(k) && k.split("_")[1] === id && d.valeur !== null);
    return { efface: Object.fromEntries(siennes.map(([k]) => [k, { valeur: null }])), remet: Object.fromEntries(siennes.map(([k, { valeur }]) => [k, { valeur }])) };
  }
  /* Défait un geste { ecrit, remet }, et lui seul : ce qu'un autre appareil a écrit entre-temps reste. Vide : plus rien à défaire. */
  const defaire = (g, lignes) => Object.fromEntries(Object.entries(g.remet).filter(([k]) => JSON.stringify(lignes[k]?.valeur ?? null) === JSON.stringify(g.ecrit[k]?.valeur ?? null)));
  const dupliquer = (id, projet, nom) => lignes(id, { ...projet, nom });

  /* Écarter un voisin ne vaut que pour le projet. commun : l'accord ou le refus s'écrit aussi sur la centrale. */
  function choisir(id, projet, cle, etat, qui) {
    const k = `c_${id}_${cle}`, ecarte = !!projet.choix[cle];
    if (etat === "retire") return { lignes: { [k]: { valeur: { etat, qui } } }, commun: false };
    return { lignes: ecarte ? { [k]: { valeur: null } } : {}, commun: etat !== "recruter" || !ecarte };
  }

  /* Ce que lit Affinage.calculer quand un projet est ouvert : accords, refus et ajouts communs, puis ce que le projet écarte et ses prix. Un prix convenu avec un voisin est commun, comme son accord. */
  function vue(affinage, projet) {
    const a = objet(affinage), communs = Object.fromEntries(Object.entries(objet(a.choix)).map(([k, v]) => [k, reponse(v)]).filter(([, v]) => v));
    const ajoutes = Object.fromEntries(Object.entries(objet(a.ajoutes)).map(([k, x]) => [k, projet.choix[k] ? { ...x, etat: "retire" } : objet(x).etat === "retire" ? { ...x, etat: reponse(x)?.etat || "recruter" } : x]));
    /* Un voisin ajouté à la main, puis supprimé : rien à écarter. */
    const siens = Object.fromEntries(Object.entries(projet.choix).filter(([k]) => !/^x\d+$/.test(k) || ajoutes[k]));
    return { choix: { ...communs, ...siens }, ajoutes, prix: projet.prix, convenus: objet(a.convenus), ...(projet.cercle ? { cercle: projet.cercle } : {}), ...(projet.optimum ? { optimum: projet.optimum } : {}) };
  }
  /* Les réglages du business plan vus depuis le projet : les siens, les communs, et les faits de la centrale. */
  const plan = (bp, projet) => ({ ...bp, [projet.centrale]: { ...Object.fromEntries(FAITS_BP.filter(k => bp[projet.centrale]?.[k] !== undefined).map(k => [k, bp[projet.centrale][k]])), ...projet.bp } });

  /* ---------- Ce qui a changé depuis l'enregistrement ---------- */
  /* reglages : les prix généraux changés sur cet appareil, en texte. Ils ne quittent pas le navigateur : deux appareils peuvent différer. */
  const memesPrix = (r, reglages) => (r.reglages || "") === (reglages || "");
  const repere = (e, le, reglages) => ({ le, verdict: e.verdict, kwh: Math.round(e.total_kwh), gain: e.euros.prod ? e.euros.prod.map(Math.round) : null, voisins: e.nombre, ...(reglages ? { reglages } : {}) });
  /* Créé depuis la carte de France, un projet n'a pas encore de chiffres : les premiers calculés servent de repère. etat : celui de la base. Tant qu'elle n'a pas répondu, un autre appareil a pu les poser. */
  function premier(id, projet, e, le, reglages, etat) { const r = repere(e, le, reglages); return projet.repere || !["ok", "navigateur"].includes(etat) || !lireRepere(r) ? {} : champ(id, "repere", r); }
  /* On compare ce qui s'affiche : un écart invisible à l'écran n'en est pas un. */
  const MONTRE = [["Verdict", r => VERDICT[r.verdict]], ["Gain du producteur", r => r.gain ? K.euro(r.gain[1]) : "à demander"], ["Énergie partagée", r => `${K.nb(r.kwh / 1000)} MWh`], ["Voisins", r => K.nb(r.voisins)]];
  function ecart(avant, e) {
    if (!avant) return null; const apres = repere(e, avant.le), l = MONTRE.map(([nom, f]) => ({ nom, avant: f(avant), apres: f(apres) })).filter(x => x.avant !== x.apres);
    return l.length ? l : null;
  }

  /* ---------- Ranger ---------- */
  function ranger(projets) {
    const l = Object.entries(projets).map(([id, p]) => ({ id, ...p })).sort((a, b) => a.nom.localeCompare(b.nom, "fr", { numeric: true })), vifs = l.filter(p => !p.archive);
    return { etapes: Object.entries(ETAPES).map(([cle, nom]) => ({ cle, nom, projets: vifs.filter(p => p.etape === cle) })).filter(x => x.projets.length), archives: l.filter(p => p.archive) };
  }
  /* Le projet d'une centrale, hors archives. Le premier par son nom s'il y en a plusieurs : la fiche montre les autres. */
  const sien = (centrale, projets) => Object.entries(projets).filter(([, p]) => p.centrale === centrale && !p.archive).sort(([, a], [, b]) => a.nom.localeCompare(b.nom, "fr", { numeric: true }))[0]?.[0] || null;
  function nomLibre(base, projets) {
    const pris = new Set(Object.values(projets).map(p => p.nom)), b = base.trim().slice(0, 110); if (!pris.has(b)) return b;
    let n = 2; while (pris.has(`${b} ${n}`)) n++; return `${b} ${n}`;
  }
  return { ETAPES, VERDICT, NOM_MAX, NOTE_MAX, FAITS_BP, TAILLE_MAX, estTaille, estProjet, identifiant, lire, champ, producteur, creer, changements, dupliquer, supprimer, defaire, choisir, vue, plan, repere, premier, memesPrix, ecart, ranger, sien, nomLibre };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./zones.js"), require("./boucle.js")] : [Calculs, Zones, Boucle]));
if (typeof module !== "undefined") module.exports = Projets;
