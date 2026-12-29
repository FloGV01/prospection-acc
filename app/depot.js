/* Ce que Florent enregistre, dans la base de la page. Testé par tests/test_depot.py et tests/test_garde.py.
   Une ligne par élément, datée au clic : la plus récente gagne, et deux appareils ne s'écrasent pas. Chaque ligne reste
   dans le navigateur (« <nom>-attente ») tant que la base ne l'a pas confirmée. On n'efface jamais une ligne : une
   absence ferait revenir une vieille valeur, on écrit donc « plus rien » par-dessus. */
const Depot = ({ nom, valider = () => true, premiere, lire, garder, change, delai = () => 2000 + Math.random() * 1000, patience = 10000, maintenant = () => new Date().toISOString() }) => {
  const ATTENTE = nom + "-attente", COPIE = nom + "-copie";
  const enCours = new Set(), echecs = new Set();
  let base = null, distant = null, branche = false, sansBase = false, coupe = false, refus = false, attente = lire(ATTENTE, {}), copie = lire(COPIE, {});

  const plusRecent = (a, b) => (a?.le || "") > (b?.le || "");
  const bon = (id, d) => !!d && typeof d === "object" && valider(id, d);
  /* Relire avant d'écrire : un autre onglet a pu y mettre sa propre ligne. */
  const modifier = f => { attente = { ...(lire(ATTENTE, null) || attente) }; f(attente); garder(ATTENTE, attente); };
  const oublier = (id, le) => modifier(a => { if (a[id] && !(a[id].le > le)) delete a[id]; });
  function tout() {
    const lignes = { ...(distant || copie) };
    for (const [id, d] of Object.entries(attente)) if (!plusRecent(distant?.[id], d)) lignes[id] = d;
    return lignes;
  }
  const noter = () => { if (distant) garder(COPIE, copie = tout()); change(); };

  async function envoyer(id, dernier = false) {
    if (!branche || !distant || enCours.has(id)) return;
    enCours.add(id);
    try {
      while (attente[id]) {
        const ligne = attente[id], doc = base.doc(nom + "/" + id), lu = await doc.get();   // un autre appareil a pu écrire depuis
        if (lu.metadata?.fromCache) throw { code: "unavailable" };
        const enBase = lu.exists ? lu.data() : null;
        if (plusRecent(enBase, ligne)) { if (bon(id, enBase)) distant[id] = enBase; }
        else { await doc.set(ligne); distant[id] = ligne; refus = false; }
        oublier(id, ligne.le);
      }
      echecs.delete(id);
    } catch (e) {
      echecs.add(id); refus = e?.code === "invalid_argument" && !Object.keys(distant).length;      // un visiteur : la base lui paraît vide et refuse d'écrire
      if (!dernier && e?.code === "unavailable") setTimeout(() => envoyer(id, true), delai());
    }
    enCours.delete(id); noter();
  }
  const toutEnvoyer = () => Object.keys(attente).forEach(id => envoyer(id));

  function abonner() {
    let premier = true;
    branche = true;
    const montre = setTimeout(() => { coupe = true; change(); }, patience);
    base.collection(nom).onSnapshot(cliche => {
      if (cliche.metadata.fromCache) return;      // une copie locale peut être plus vieille que la base
      clearTimeout(montre); coupe = false;
      distant = Object.fromEntries(cliche.docs.map(d => [d.id, d.data()]).filter(([id, d]) => bon(id, d)));
      premiere?.(distant, modifier);
      noter();
      if (premier) { premier = false; toutEnvoyer(); }   // pas à chaque cliché : un refus tournerait en boucle
    }, () => { clearTimeout(montre); branche = false; coupe = true; change(); });
  }

  /* volatil : ni base ni stockage. navigateur : pas de base ici. visiteur : la base est réservée à Florent. panne : gardé, pas encore enregistré.
     copie : base injoignable, valeurs peut-être anciennes. envoi, attente : en cours. ok : enregistré. */
  const etat = id => {
    if (id in attente) return !lire(ATTENTE, null) && !branche ? "volatil" : sansBase ? "navigateur" : refus ? "visiteur" : coupe || echecs.has(id) ? "panne" : "envoi";
    return sansBase ? "navigateur" : coupe ? "copie" : distant ? "ok" : "attente";
  };
  return {
    tout, etat,
    /* L'état le plus inquiétant de toutes les lignes en attente, sinon celui de la base. */
    bilan() { const e = Object.keys(attente).map(etat); return ["volatil", "panne", "envoi", "visiteur", "navigateur"].find(x => e.includes(x)) || etat(""); },
    brancher(b) { if (!b) { sansBase = true; return change(); } base = b; abonner(); },
    /* Au retour du réseau ou sur la page. */
    reessayer() { if (!base) return; if (!branche) abonner(); toutEnvoyer(); },
    ecrire(lignes) {
      const heure = maintenant();
      modifier(a => { for (const [id, valeur] of Object.entries(lignes)) {
        /* Une horloge en retard ne doit pas rendre ce clic plus vieux que la valeur affichée. */
        const avant = [distant?.[id]?.le, a[id]?.le].filter(Boolean).sort().pop();
        a[id] = { ...valeur, le: avant && avant >= heure ? new Date(Date.parse(avant) + 1).toISOString() : heure };
      } });
      noter(); Object.keys(lignes).forEach(id => envoyer(id));
    },
  };
};
if (typeof module !== "undefined") module.exports = Depot;
