/* Jusqu'où une boucle peut aller : les cinq cas de l'arrêté du 21/11/2019 modifié le 21/02/2025. Aucun écran ici. Testé par tests/test_perimetre_app.py.
   regles : [perimetre] de config.toml. Un participant : { x, y (km), kw (producteur seulement), jusqua (2, 10 ou 20 : le plus grand périmètre de sa commune), epci, statut, perdue (à localiser) }.
   statut : commune (ou intercommunalité), public (école, hôpital, SEML…), pompiers, prive, ou rien si on ne sait pas. */
const Perimetre = (() => {
  const STATUTS = { commune: "Commune ou intercommunalité", public: "Autre organisme public", pompiers: "Pompiers", prive: "Privé" };
  const km = v => `${(Math.ceil(v * 10 - 1e-9) / 10).toLocaleString("fr-FR")} km`, mw = kw => `${(kw / 1000).toLocaleString("fr-FR")} MW`, ecart = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  const etendue = l => { let max = 0; for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) max = Math.max(max, ecart(l[i], l[j])); return max; };
  const puissance = l => l.reduce((s, p) => s + (p.kw || 0), 0);

  /* Rend [{ cle, nom, km, max_kw, derogation, permis: "oui", "non" ou "à confirmer", raison }]. */
  function cas(participants, r) {
    const d = etendue(participants), kw = puissance(participants), public_ = p => ["commune", "public", "pompiers"].includes(p.statut);
    const un = (cle, nom, loin, max_kw, derogation, refus) => { const raison = refus || (loin && d > loin + 1e-9 ? `${km(d)} entre les plus éloignés` : kw >= max_kw ? `${mw(kw)} : il faut moins de ${mw(max_kw)}` : ""); return { cle, nom, km: loin, max_kw, derogation, permis: raison ? "non" : "oui", raison }; };
    const dense = loin => participants.some(p => p.jusqua < loin) ? "Une commune est trop urbaine" : "";
    const prives = participants.filter(p => p.statut === "prive").length, flous = participants.filter(p => !public_(p) && p.statut !== "prive").length;
    const chez = participants.find(p => p.statut === "commune")?.epci, dehors = chez && participants.some(p => p.epci && p.epci !== chez), perdus = participants.filter(p => !chez || !p.epci).length;
    const epci = un("epci", "Toute l'intercommunalité, entre publics", null, r.puissance_epci_kw, true, !participants.some(p => p.statut === "commune") ? "Aucune commune ne participe" : prives ? "Un participant est privé" : dehors ? "Un participant est hors de l'intercommunalité" : "");
    return [
      un("defaut", "2 km", r.diametre_km, r.puissance_kw, false), un("periurbain", "10 km", 10, r.puissance_kw, true, dense(10)), un("rural", "20 km", 20, r.puissance_kw, true, dense(20)),
      un("pompiers", "20 km avec les pompiers", r.pompiers_km, r.puissance_kw, false, participants.some(p => p.statut === "pompiers") ? "" : "Aucun service de secours ne participe"),
      epci.permis === "oui" && flous ? { ...epci, permis: "à confirmer", raison: `Statut de ${flous} participant${flous > 1 ? "s" : ""} à confirmer` } : epci.permis === "oui" && perdus ? { ...epci, permis: "à confirmer", raison: "Territoire à confirmer" } : epci,
    ];
  }

  /* Un producteur de plus : null s'il peut entrer, sinon la raison. producteurs : ceux de la boucle. loin : 2, 10 ou 20 km. */
  function peut(producteurs, x, loin, r) {
    if (x.perdue) return "À localiser d'abord";
    const d = etendue([...producteurs, x]); if (d > loin + 1e-9) return `Trop loin : ${km(d)}`;
    if (loin > r.diametre_km && x.jusqua < loin) return "Commune trop urbaine";
    return puissance([...producteurs, x]) >= r.puissance_kw ? `La boucle atteindrait ${mw(r.puissance_kw)}` : null;
  }
  return { cas, peut, etendue, puissance, STATUTS };
})();
if (typeof module !== "undefined") module.exports = Perimetre;
