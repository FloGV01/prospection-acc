/* Placer une centrale sur la photo aérienne. Placement : les règles et le texte, testés par tests/test_placer.py. Placer : l'écran.
   Rien ne s'enregistre avant « C'est ici ». */
const Placement = ((I, A, K, X, J) => {
  const HORS = "Hors de la zone étudiée : l'app n'a pas les voisins de cet endroit.";
  /* pistes : les emplacements possibles de cette centrale. lignes : ce qui est déjà enregistré. ecrire : le dépôt. */
  function creer({ centrale, pistes = [], contexte, lignes, ecrire }) {
    let point = null, choix = null, libres = false;
    const ou = () => point && I.commune(point.x, point.y, contexte.communes);
    const avis = () => {
      if (!point) return null; const ici = ou();
      return ici === null ? { bloque: true, texte: HORS } : ici !== centrale.commune && !centrale.ajoutee ? { bloque: false, texte: `Ce point est à ${ici}, alors que le registre dit ${centrale.commune}. Vérifie avant de confirmer.` } : null;
    };
    return {
      centrale, avis, point: () => point && { x: point.x, y: point.y }, choix: () => choix, pistes: () => libres ? [] : pistes, sans: () => libres,
      choisir(i) { choix = i; point = pistes[i]; }, poser(x, y) { choix = null; point = { x, y }; },
      aucun() { libres = true; if (choix !== null) { choix = null; point = null; } },
      /* Rend de quoi annuler, ou null si rien n'a été enregistré. */
      confirmer() {
        if (!point || avis()?.bloque) return null;
        const id = A.ligne.implantation(centrale.id, "position"), avant = lignes()[id], { lat, lon } = choix === null ? I.enDegres(point.x, point.y, contexte.origine) : point;
        ecrire({ [id]: { valeur: { lat, lon } } }); return { [id]: { valeur: avant?.valeur ?? null } };
      },
    };
  }

  /* Une centrale absente du registre : même geste sur la photo, avec son nom et sa puissance. */
  function ajouter({ contexte, centrales = [], ecrire }) {
    let point = null; const champs = { nom: "", kw: "", date: "" };
    const ou = () => point && I.commune(point.x, point.y, contexte.communes), non = (champ, erreur) => ({ champ, erreur });
    const avis = () => {
      if (!point) return null; if (ou() === null) return { bloque: true, texte: HORS };
      const deja = X.deja(point, centrales).map(K.nom), l = centrales.filter(c => !K.placee(c) && c.commune === ou()).sort((a, b) => b.kw - a.kw), reste = l.length - 3, dits = [];
      if (deja.length) dits.push(`Déjà une centrale à moins de 300 m : ${deja.join(", ")}. Vérifie que ce n'est pas la même.`);
      /* Au registre, mais sans position : l'ajouter la compterait deux fois. */
      if (l.length) dits.push(`${l.length > 1 ? `${l.length} centrales du registre sont` : "Une centrale du registre est"} encore à placer à ${ou()} : ${l.slice(0, 3).map(K.nom).join(", ")}${reste > 0 ? ` et ${reste} autre${reste > 1 ? "s" : ""}` : ""}. Si c'est ${l.length > 1 ? "l'une d'elles" : "elle"}, place-la plutôt.`);
      return dits.length ? { bloque: false, texte: dits.join(" ") } : null;
    };
    return {
      centrale: { neuve: true }, champs, ou, avis, point: () => point && { x: point.x, y: point.y }, choix: () => null, pistes: () => [], sans: () => true,
      choisir() {}, poser(x, y) { point = { x, y }; }, aucun() {}, noter(k, v) { champs[k] = v; },
      /* Rend l'identifiant et de quoi annuler, ou ce qui manque. */
      confirmer() {
        if (!point) return non("lieu", "Touche d'abord l'endroit sur la photo."); if (avis()?.bloque) return non("lieu", HORS);
        const p = I.lirePuissance(champs.kw, contexte.regles); if (p.erreur) return non("kw", p.erreur);
        if (champs.date && !I.valable("date_service", champs.date)) return non("date", "Écris une date entre 1990 et 2035, ou laisse vide.");
        const id = I.identifiant(), ligne = A.ligne.nouvelle(id), { lat, lon } = I.enDegres(point.x, point.y, contexte.origine);
        ecrire({ [ligne]: { valeur: { lat, lon, kw: p.kw, nom: champs.nom.trim().slice(0, 120) || J.nomLibre("Producteur non identifié", centrales), mise_en_service: champs.date || null, ...(contexte.zone ? { zone: contexte.zone } : {}) } } }); return { id, avant: { [ligne]: { valeur: null } } };
      },
    };
  }

  /* Un voisin ajouté à la main : son point donne sa distance. confirmer rend { lat, lon }, ou null. */
  function situer({ centrale, voisin, contexte, producteurs = [centrale] }) {
    let point = null; const max = centrale.perimetre ? centrale.perimetre / 2 : 2;
    const avis = () => {
      if (!point) return null; const ici = I.commune(point.x, point.y, contexte.communes); if (ici === null) return { bloque: true, texte: HORS };
      if (centrale.perimetre && !centrale.sdis && (contexte.communes.find(k => k.nom === ici)?.jusqua || 2) < centrale.perimetre) return { bloque: false, texte: `${ici} est trop urbaine pour ${centrale.perimetre} km : il ne comptera pas.` };
      const km = Math.min(...producteurs.map(c => Math.hypot(point.x - c.x, point.y - c.y))); return km > max ? { bloque: false, texte: `À ${K.nb(km, 1)} km de la centrale, ${max} km au plus : il ne comptera pas.` } : null;
    };
    return {
      centrale, voisin, avis, point: () => point && { x: point.x, y: point.y }, choix: () => null, pistes: () => [], sans: () => true, choisir() {}, poser(x, y) { point = { x, y }; }, aucun() {},
      confirmer: () => !point || avis()?.bloque ? null : I.enDegres(point.x, point.y, contexte.origine),
    };
  }

  /* Les plus puissantes d'abord, sans celle qui est à l'écran. Une fois toutes passées, elles reviennent. */
  function suivantes(centrales, passees, sauf) {
    const l = centrales.filter(c => !K.placee(c) && c.id !== sauf).sort((a, b) => b.kw - a.kw), neuves = l.filter(c => !passees.has(c.id)); return neuves.length ? neuves : l;
  }
  const dalles = (detail, commune) => { const l = new Set(detail?.communes?.[commune] || []); return (detail?.dalles || []).filter(d => l.has(d.fichier)); };

  const jour = d => d.split("-").reverse().join("/");
  const entete = (c, { esc, ico }, voisin) => `<button class="rond" data-act="placer-annuler" aria-label="Annuler le placement">${ico("retour", "width:16px")}</button><div>${voisin ? `<h2 tabindex="-1">${esc(voisin.nom)}</h2><p class="cap">Voisin ajouté par toi</p></div>` : c.neuve ? '<h2 tabindex="-1">Ajouter une centrale</h2><p class="cap">Absente du registre national</p></div>' : `<h2 tabindex="-1">${esc(K.titre(c))}</h2><p class="cap">${esc(c.commune)}, ${K.nb(c.kw)} kW${c.date_service ? `, en service le ${jour(c.date_service)}` : ""}</p></div>`}`;
  function formulaire(p, { esc, ico, detail }) {
    const avis = p.avis(), { nom, kw, date } = p.champs, ou = p.ou(), champ = (k, t, v, plus, u = "", large = "") => `<label${large}>${t}<span class="saisie"><input autocomplete="off" data-ajout="${k}" data-f="ajout-${k}" value="${esc(v)}" ${plus}>${u}</span></label>`;
    return `<div class="pan"><h3>Où est-elle ?</h3><p role="status">${p.point() ? `Point posé${ou ? ` à ${esc(ou)}` : ""}. Fais-le glisser pour l'ajuster.` : "Zoome, puis touche l'endroit exact sur la photo."}</p>${avis ? `<div class="avis" role="alert">${ico("triangle")}<div>${esc(avis.texte)}</div></div>` : ""}
<div class="champs">${champ("nom", "Nom", nom, 'placeholder="Producteur non identifié"', "", ' class="large"')}${champ("kw", "Puissance", kw, 'inputmode="decimal" placeholder="250"', "<i>kW</i>")}${champ("date", "Mise en service, si tu la connais", date, 'type="date" min="1990-01-01" max="2035-12-31"')}</div><p class="err" role="alert"></p>
<div class="gestes"><button class="pilule pleine" data-act="placer-ajouter" data-f="ajouter"${avis?.bloque ? " disabled" : ""}>Ajouter</button><button class="pilule" data-act="placer-annuler" data-f="annuler">Annuler</button></div>
<p class="cap">Rien n'est enregistré avant « Ajouter ». Production estimée plein sud, à 30°. Contrat et prix de vente supposés, inconnus sans date.</p><p class="cap">${detail === null ? "Photo indisponible : place-la sur le dessin de la carte." : "Photo récente près des grands toits, plus ancienne et moins nette ailleurs."}</p></div>`;
  }
  function lieuVoisin(p, { esc, ico, detail }) {
    const avis = p.avis(), pose = p.point();
    return `<div class="pan"><h3>Où est-il ?</h3><p role="status">${pose ? "Point posé. Fais-le glisser pour l'ajuster." : "Zoome, puis touche l'endroit exact sur la photo."}</p>${avis ? `<div class="avis" role="alert">${ico("triangle")}<div>${esc(avis.texte)}</div></div>` : ""}
<div class="gestes"><button class="pilule pleine" data-act="placer-ici" data-f="ici"${!pose || avis?.bloque ? " disabled" : ""}>C'est ici</button><button class="pilule" data-act="placer-annuler" data-f="annuler">Annuler</button></div>${detail === null ? '<p class="cap">Photo indisponible : place-le sur le dessin de la carte.</p>' : ""}</div>`;
  }
  function panneau(p, { esc, ico, detail, reste, panne }) {
    if (p.voisin) return lieuVoisin(p, { esc, ico, detail });
    if (p.centrale.neuve) return formulaire(p, { esc, ico, detail });
    const c = p.centrale, avis = p.avis(), l = p.pistes(), vide = !p.point(), recente = detail && c.date_service && +c.date_service.slice(0, 4) >= detail.edition;
    const etat = p.choix() !== null ? `Piste ${p.choix() + 1} choisie. Fais glisser le repère pour l'ajuster.` : !vide ? "Point posé par toi. Fais-le glisser pour l'ajuster." : l.length ? "Touche une piste, ou l'endroit exact sur la photo." : "Touche l'endroit exact sur la photo.";
    return `<div class="pan"><h3>Où sont ses panneaux ?</h3><p role="status">${etat}</p>${avis ? `<div class="avis" role="alert">${ico("triangle")}<div>${esc(avis.texte)}</div></div>` : ""}
<div class="gestes"><button class="pilule pleine" data-act="placer-ici" data-f="ici"${vide || avis?.bloque ? " disabled" : ""}>C'est ici</button>${l.length ? '<button class="pilule" data-act="placer-aucun" data-f="aucun">Aucun ne convient</button>' : ""}<button class="pilule" data-act="placer-annuler" data-f="annuler">Annuler</button></div>
<p class="cap">Rien n'est enregistré avant « C'est ici ».</p></div>
<div class="pan"><h3>${l.length > 1 ? `${l.length} pistes, à vérifier` : l.length ? "Une piste, à vérifier" : "Aucune piste"}</h3>${l.length ? `<ol id="pistes">${l.map((x, i) => `<li><button class="piste" data-piste="${i}" data-f="piste-${i}" aria-pressed="${p.choix() === i}"><b class="nb">${i + 1}</b><span>${esc(x.raison)}</span></button></li>`).join("")}</ol>` : `<p class="cap">${p.sans() ? "Cherche ses panneaux sur la photo, puis touche l'endroit." : panne ? "Pistes injoignables pour l'instant. Tu peux quand même placer la centrale." : "Aucune source ne montre de panneaux de cette taille dans la commune."}</p>`}
<p class="cap">${detail ? `${dalles(detail, c.commune).length ? `Photo IGN ${esc(detail.edition)} près des grands toits, plus ancienne et moins nette ailleurs.` : "Photo plus ancienne et moins nette : la récente manque pour cette commune."} L'IGN floute les sites sensibles.` : detail === undefined ? "Photo en cours…" : "Photo indisponible : place-la sur le dessin de la carte."}${recente ? ` Mise en service en ${c.date_service.slice(0, 4)}, elle peut manquer sur la photo.` : ""}</p></div>
${reste ? `<button class="pilule" data-act="placer-suivante" data-f="suivante">Centrale suivante <span class="cap">${K.nb(reste)} à placer</span></button>` : ""}`;
  }
  return { creer, ajouter, situer, suivantes, dalles, entete, panneau };
})(...(typeof module !== "undefined" ? [require("./implantation.js"), require("./affinage.js"), require("./calculs.js"), require("./couches.js"), require("./projets.js")] : [Implantation, Affinage, Calculs, Couches, Projets]));

/* carte : ce que app.js prête, { charger(), cadrer(c), approcher(point), montrer(actif), ouvrir(c) }. */
const Placer = (app, carte) => {
  const { $, esc, ico, remplacer } = Outils;
  let p = null, detail, recent = null, attendue = null; const passees = new Set(), RIEN = new Set();
  const reste = () => Placement.suivantes(app.centrales, RIEN, p?.centrale.id).length;
  function dessiner() { if (!p) return; remplacer($("#placer-c"), Placement.panneau(p, { esc, ico, detail, reste: reste(), panne: app.indices.panne })); app.redessiner(); }
  function ouvrir(c, essaye) {
    /* Sans les pistes, l'écran dirait à tort qu'il n'y en a pas. Si une autre fiche s'ouvre pendant l'attente, on n'ouvre plus rien. */
    if (!essaye && (!app.indices || app.indices.panne)) { attendue = c.id; return carte.charger().then(() => { if (attendue === c.id) ouvrir(c, true); }); }
    attendue = null;    recent = null; passees.delete(c.id);
    p = Placement.creer({ centrale: c, pistes: app.indices.propositions[c.id], contexte: app.contexte(), lignes: () => app.corrections.tout(), ecrire: l => app.fiche.ecrire(l) });
    $("#placer-t").innerHTML = Placement.entete(c, { esc, ico }); $("#placer .defile").scrollTop = 0; carte.montrer(true); dessiner(); carte.cadrer(c); $("#placer h2").focus({ preventScroll: true });
  }
  function fermer() { attendue = null; if (!p) return; p = null; carte.montrer(false); }
  const fiche = id => { carte.ouvrir(app.centrales.find(c => c.id === id)); $("#titre h2")?.focus({ preventScroll: true }); };
  /* pour : la boucle d'où l'on vient, { id, projet }. autour : la centrale à garder au milieu de la carte. */
  const large = () => !!p && (!!p.centrale.neuve || !!p.voisin), autour = () => p?.voisin ? p.centrale : p?.pour ? app.centrales.find(c => c.id === p.pour.id) : null;
  const rouvrir = ({ id, projet }) => { fermer(); carte.ouvrir(app.centrales.find(c => c.id === id), projet); };
  function montrer() { $("#placer-t").innerHTML = Placement.entete(p.centrale, { esc, ico }, p.voisin); $("#placer .defile").scrollTop = 0; carte.montrer(true); dessiner(); carte.cadrer(p.centrale); $("#placer h2").focus({ preventScroll: true }); }
  function neuve(pour) {
    carte.fermer(); attendue = null; recent = null;
    p = Object.assign(Placement.ajouter({ contexte: app.contexte(), centrales: app.centrales, ecrire: l => app.corrections.ecrire(l) }), { pour }); montrer();
  }
  function situer(c, voisin, producteurs) { attendue = null; recent = null; p = Placement.situer({ centrale: c, voisin, producteurs, contexte: app.contexte() }); p.rond = carte.rond(c); montrer(); }
  const quitter = () => { if (p.pour) return rouvrir(p.pour); if (p.voisin) { const { cle } = p.voisin; fermerVers(p.centrale.id); return app.fiche.montrer(cle); } const { id, neuve } = p.centrale; if (neuve) return carte.fermer(); fermer(); fiche(id); };
  const fermerVers = id => { fermer(); fiche(id); };
  /* Le texte tapé est noté au fur et à mesure : toucher la photo redessine le panneau sans rien perdre. */
  $("#placer").addEventListener("input", e => { const k = e.target.dataset.ajout; if (!k || !p) return; p.noter(k, e.target.value); if (e.target.getAttribute("aria-invalid") === "true") { e.target.removeAttribute("aria-invalid"); $("#placer .err").textContent = ""; } });
  $("#placer").addEventListener("keydown", e => { if (e.key === "Enter" && e.target.dataset.ajout) { e.preventDefault(); $("#placer [data-act=placer-ajouter]").click(); } });
  const suivante = () => { if (p) passees.add(p.centrale.id); const [c] = Placement.suivantes(app.centrales, passees, p?.centrale.id); if (c) ouvrir(c); };
  const choisir = i => { p.choisir(i); dessiner(); carte.approcher(p.point()); };
  $("#placer").addEventListener("click", e => { const b = e.target.closest("[data-piste]"); if (b && p) choisir(+b.dataset.piste); });
  return {
    ouvrir, fermer, quitter, neuve: large, autour, rond: () => p?.rond, situer, ajouterA: neuve, choisir, actif: () => !!p, centrale: () => p?.centrale, point: () => p?.point() ?? null, choix: () => p?.choix() ?? null, pistes: () => p?.pistes() || [],
    poser(x, y) { p.poser(x, y); dessiner(); if (large() && carte.loin()) carte.approcher(p.point()); }, dalles: () => !p ? [] : large() ? detail?.dalles || [] : Placement.dalles(detail, p.centrale.commune), credit() { return this.dalles().length ? detail.credit : ""; },
    charger(d) { detail = d; dessiner(); }, reste,
    /* Un carré de photo injoignable : la photo récente n'est plus annoncée. */
    manque(fichier) { if (!detail) return; detail = { ...detail, dalles: detail.dalles.filter(d => d.fichier !== fichier) }; dessiner(); },
    oublier() { recent = null; },
    /* On change de zone : la photo récente est celle de l'autre. */
    vider() { detail = undefined; recent = attendue = null; passees.clear(); },
    recent: id => recent?.id === id ? recent.quoi : null,
    actions: {
      placer: b => { const c = app.centrales.find(c => c.id === b.dataset.centrale); if (!c) return; ouvrir(c); if (attendue) { b.textContent = "Ouverture…"; b.setAttribute("aria-busy", "true"); } }, "placer-annuler": quitter, "placer-aucun": () => { p.aucun(); dessiner(); carte.cadrer(p.centrale); }, "placer-suivante": suivante,
      "placer-ici": () => { if (p.voisin) { const lieu = p.confirmer(), { cle } = p.voisin; if (!lieu) return; quitter(); return app.fiche.situer(cle, lieu); } const { id } = p.centrale, avant = p.confirmer(); if (!avant) return; recent = { id, avant, quoi: "place" }; quitter(); },
      ajouter: () => neuve(),
      "placer-ajouter": () => {
        const r = p.confirmer(), zone = r.erreur && $(`#placer [data-ajout="${r.champ}"]`); if (r.erreur) { $("#placer .err").textContent = r.erreur; zone?.setAttribute("aria-invalid", "true"); zone?.focus(); return; }
        if (p.pour) { rouvrir(p.pour); return app.fiche.adopter(r.id); }
        recent = { ...r, quoi: "ajout" }; fermer(); fiche(r.id);
      },
      "placer-retour": () => { const r = recent; recent = null; if (r?.quoi === "ajout") { carte.fermer(); app.corrections.ecrire(Affinage.supprimer(app.corrections.tout(), r.id).efface); }      // avec les corrections faites depuis
        else if (r) { app.fiche.ecrire(r.avant); fiche(r.id); } },
      "placer-depart": b => {
        const id = b.dataset.centrale, l = Affinage.ligne.implantation(id, "position"), avant = app.corrections.tout()[l]; if (!avant) return;
        recent = { id, avant: { [l]: { valeur: avant.valeur } }, quoi: "depart" }; app.fiche.ecrire({ [l]: { valeur: null } }); fiche(id);
      },
    },
  };
};
if (typeof module !== "undefined") module.exports = Placement;
