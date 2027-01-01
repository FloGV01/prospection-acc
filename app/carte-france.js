/* L'écran de la carte de France : les départements, puis les centrales de l'un d'eux. Les règles sont dans france.js.
   La carte est un dessin à part, posé sur celle de la zone : la zone ouverte reste chargée dessous. */
const CarteFrance = (app, { lireFichier, ouvrirPanneau, visible, revenir, ouvrirProjet, voirProjets }) => {
  const { $, $$, esc, ico, mobile, remplacer } = Outils, { nb, casse } = Calculs, PAGE = 50;
  let ouverte = false, index = null, panne = false, dep = null, lignes = [], attendu = null, q = "", communes = null, taille = "plafond", combien = PAGE, depliee = null, jeton = 0, bornes = [], dateAvant = "";
  const boites = {};

  const deps = () => index.departements, leDep = code => deps().find(d => d.code === code);
  const zoneDe = l => app.zonesEtudiees.find(z => z.epci === l.epci), projetDe = l => Projets.sien(l.id, app.projets);

  /* ---------- Lire ---------- */
  function charger() {
    if (index) return Promise.resolve();
    panne = false; dessiner();
    return lireFichier("donnees/france/index.json").then(i => {
      index = i; bornes = France.classes(i.departements.filter(d => d.etudiables).map(d => d.etudiables));
      for (const d of i.departements) { const n = d.d.match(/-?[\d.]+/g).map(Number), X = n.filter((_, k) => k % 2 === 0), Y = n.filter((_, k) => k % 2); boites[d.code] = [Math.min(...X), Math.min(...Y), Math.max(...X), Math.max(...Y)]; }
      peindre(); dessiner();
    }).catch(e => { console.error(e); panne = true; dessiner(); });
  }
  /* Une réponse qui arrive après un autre choix est oubliée. */
  function choisir(code) {
    if (!leDep(code)) return;
    const n = ++jeton; attendu = code; panne = false; q = ""; communes = null; combien = PAGE; depliee = null; dep = null; lignes = [];
    dessiner(); cadrer(); $("#france .defile").scrollTop = 0; $("#france h2").focus({ preventScroll: true });
    lireFichier(`donnees/france/${code}.json`).then(x => { if (n !== jeton) return; dep = code; lignes = France.lire(x); dessiner(); }, e => { if (n !== jeton) return; console.error(e); panne = true; dessiner(); });
  }
  function remonter() { const d = attendu; jeton++; attendu = dep = null; lignes = []; q = ""; communes = null; panne = false; depliee = null; dessiner(); cadrer(); $(`#france [data-dep="${d}"]`)?.focus(); }

  /* ---------- Panneau ---------- */
  const plafond = () => index?.plafond_kw ?? 5000, choix = () => France.trier(lignes, { ...France.TAILLES[taille][1], commune: q, insee: communes });
  const nomDe = l => l.nom ? casse(l.nom) : `Centrale à ${l.commune}`, mwh = v => `${nb(v)} MWh`;
  function barres(l) {
    const max = Math.max(l.mwh, l.autour ?? 0) || 1;
    const pas = France.surplus(l, index.surplus_kwh_par_kw) ? "Au registre. Sans doute un surplus : le reste est consommé sur place" : "Au registre national";
    const une = (nom, v, note, plus = "") => `<li><span class="g-nom"><span>${nom}</span><span class="cap">${note}</span></span><span class="nb">${v === null ? "Inconnue" : plus + mwh(v)}</span><span class="g-piste"><i style="width:${(v ?? 0) / max * 100}%"></i></span></li>`;
    return `<ul class="g-barres">${l.origine === "registre" ? une("Énergie injectée par an", l.mwh, pas) : une("Production par an", l.mwh, "Estimée d'après le département")}${une("Entreprises autour", l.autour, `Commune et voisines à ${index.rayon_km} km, Enedis ${index.annee}${l.partiel && l.autour !== null ? ". Certaines ne sont pas publiées" : ""}`, l.partiel ? "Au moins " : "")}</ul>`;
  }
  function geste(l) {
    const zone = zoneDe(l), projet = projetDe(l), quoi = France.geste(l, { zone: !!zone, connue: app.centrales.some(c => c.id === l.id) || !!app.ou(l.id), projet });
    const cap = t => `<p class="cap">${t}</p>`, bouton = (t, plus, classe = "pilule pleine") => `<button class="${classe}" ${plus} data-f="fr-geste">${t}</button>`, attend = `Zone à préparer avec Claude${l.interco ? ` : ${esc(l.interco)}` : ""}.`;
    if (quoi === "isolee") return cap("Commune sans intercommunalité connue : pas de projet possible.");
    if (quoi === "absente") return cap(`Zone prête (${esc(zone.nom)}), mais centrale absente de ses données.${projet ? ` Le projet « ${esc(app.projets[projet].nom)} » est gardé.` : ""}`);
    if (quoi === "ouvrir") return bouton("Ouvrir le projet", `data-id="${esc(l.id)}" data-projet="${esc(projet)}"`) + cap(`« ${esc(app.projets[projet].nom)} »`);
    if (quoi === "attendre") { const e = app.corrections.etat(`j_${projet}_nom`); return bouton("Voir mes projets", 'data-act="france-projets"', "pilule") + cap(`<b>Projet créé.</b> ${attend}${e === "ok" ? "" : ` ${Outils.ENREGISTRE[e] || ""}`}`); }
    if (quoi === "creer") return `<div class="gestes">${bouton("Créer un projet", 'data-act="france-creer"')}${zone ? `<button class="lien" data-id="${esc(l.id)}" data-f="fr-fiche">Ouvrir sa fiche</button>` : ""}</div>${cap(zone ? `Zone prête : ${esc(zone.nom)}.` : attend)}`;
    return "";
  }
  function rang(l) {
    const dit = France.mention(l, plafond()), vue = depliee === l.id;
    return `<li><button class="rang" data-act="france-deplier" data-centrale="${esc(l.id)}" data-f="fr-${esc(l.id)}" aria-expanded="${vue}"><span><strong><span>${esc(nomDe(l))}</span>${projetDe(l) ? ico("signet") + '<span class="sr">projet créé</span>' : ""}</strong><span class="cap">${l.nom ? esc(l.commune) + ", " : ""}${nb(l.kw)} kW${l.annee ? `, ${l.annee}` : ""}${dit ? `<br>${dit}` : ""}</span></span><span>${l.potentiel === null ? "" : `<em class="nb">${mwh(l.potentiel)}</em><span class="cap">${France.auMoins(l) ? "au moins, estimé" : "estimé"}</span>`}</span></button>${vue ? `<div class="fr-detail">${barres(l)}${geste(l)}</div>` : ""}</li>`;
  }
  function dessinerDepartement(d) {
    const L = choix(), vus = L.slice(0, combien);
    $("#fr-tri").hidden = false; $("#fr-taille").value = taille; points(vus);
    return `<p class="cap fr-note"><b class="nb">${nb(L.length)}</b> ${L.length > 1 ? "centrales" : "centrale"}${(t => t && (t.startsWith("dont") ? ", " : " ") + t)(France.compte(L, taille))}. ${L.length > 1 ? "Triées" : "Triée"} par énergie partageable : le plus petit de la production et de la consommation des entreprises autour.</p>`
      + (vus.length ? `<ul class="fr-liste">${vus.map(rang).join("")}</ul>${L.length > combien ? `<button class="deplier" data-act="france-plus" data-f="fr-plus">Voir ${nb(Math.min(PAGE, L.length - combien))} centrales de plus</button>` : ""}` : `<p class="vide"><b>Aucune centrale</b>${q ? `Rien pour « ${esc(q)} » dans ${esc(d.nom)}, à cette puissance.` : "Change la puissance."}</p>`);
  }
  function dessinerPays() {
    $("#fr-tri").hidden = true; points([]);
    const s = France.simple(q), L = deps().filter(d => !s || France.simple(d.nom).includes(s) || d.code.toLowerCase().startsWith(s)).sort((a, b) => b.etudiables - a.etudiables);
    return L.length ? `<ul class="fr-liste">${L.map(d => `<li><button class="rang" data-act="france-departement" data-dep="${d.code}" data-f="fr-d-${d.code}"><span><strong><span>${esc(d.nom)}</span></strong><span class="cap">${d.code}</span></span><span>${d.etudiables ? `<em class="nb">${nb(d.etudiables)}</em>` : '<span class="cap">Hors Enedis</span>'}</span></button></li>`).join("")}</ul>` : '<p class="vide"><b>Aucun département</b>Essaie un autre nom, ou un numéro.</p>';
  }
  function dessiner() {
    if (!ouverte) return;
    const d = attendu && leDep(attendu);
    $("#france h2").textContent = d ? d.nom : "Carte de France";
    $("#fr-sous").textContent = !index ? "" : d ? `${nb(d.etudiables)} centrales sur le réseau Enedis` : `${nb(deps().reduce((s, x) => s + x.etudiables, 0))} centrales sur le réseau Enedis, dès 36 kW`;
    $("#france [data-act=france-retour]").setAttribute("aria-label", d ? "Retour à la France" : "Retour à la zone");
    const champ = $("#fr-q"); champ.placeholder = d ? "Commune ou nom de la centrale" : "Département"; if (champ.value !== q) champ.value = q;
    $("#fr-chercher").hidden = !index || (d && !dep); if (!d || !dep) $("#fr-tri").hidden = true;
    remplacer($("#fr-contenu"), panne ? `<div class="avis">${ico("triangle")}<div>Impossible de charger ${d ? esc(d.nom) : "la carte de France"}. <button class="lien" data-act="france-reessayer">Réessayer</button></div></div>` : !index || d && !dep ? '<p class="cap fr-note" role="status">Chargement…</p>' : d ? dessinerDepartement(d) : dessinerPays());
    legender();
  }

  /* ---------- Carte ---------- */
  const NS = "http://www.w3.org/2000/svg", svg = $("#carte-france"), bulle = $("#fr-bulle");
  let vue = null;
  function peindre() {
    svg.innerHTML = `<g id="fr-monde"><g>${deps().map(d => `<path d="${d.d}" data-dep="${d.code}" class="${d.etudiables ? "c" + France.classe(d.etudiables, bornes) : "sans"}"/>`).join("")}</g><g id="fr-points"></g></g>`;
    cadrer(true);
  }
  function cadrer(sec) {
    if (!ouverte || !index) return;
    const L = svg.clientWidth, H = svg.clientHeight - visible(), code = attendu, B = code ? [boites[code]] : Object.values(boites); if (!L || H < 120) return;
    const x0 = Math.min(...B.map(b => b[0])), y0 = Math.min(...B.map(b => b[1])), x1 = Math.max(...B.map(b => b[2])), y1 = Math.max(...B.map(b => b[3])), haut = mobile.matches ? code ? 76 : 122 : 16, bas = 16;
    const k = Math.min((L - 32) / (x1 - x0), (H - haut - bas) / (y1 - y0)), g = $("#fr-monde"); vue = { k };
    g.classList.toggle("sec", !!sec); g.style.transform = `translate(${L / 2 - (x0 + x1) / 2 * k}px,${haut + (H - haut - bas) / 2 - (y0 + y1) / 2 * k}px) scale(${k})`;
    svg.classList.toggle("un", !!code); for (const p of $$("path", svg)) if (p.classList.toggle("vu", p.dataset.dep === code)) p.parentNode.append(p);      // son contour passe au-dessus des voisins
    bulle.hidden = true;
    points(dep ? choix().slice(0, combien) : []);
  }
  /* Un rond par commune, pour les centrales affichées dans la liste : la carte et la liste disent la même chose. */
  function points(L) {
    const el = $("#fr-points"); if (!el || !vue) return;
    const par = new Map();
    for (const l of L) if (l.x !== null) { const c = par.get(l.x + "," + l.y) || { commune: l.commune, insee: new Set(), x: l.x, y: l.y, total: 0, n: 0, vue: false }; c.insee.add(l.insee); c.total += l.potentiel ?? 0; c.n++; c.vue ||= l.id === depliee; par.set(l.x + "," + l.y, c); }      // les arrondissements d'une ville partagent un point
    const T = [...par.values()], max = Math.max(1, ...T.map(c => c.total));
    el.replaceChildren(...T.sort((a, b) => a.vue - b.vue || b.total - a.total).map(c => {
      const o = document.createElementNS(NS, "circle"); for (const [a, v] of [["cx", c.x], ["cy", c.y], ["r", (4 + 9 * Math.sqrt(c.total / max)) / vue.k]]) o.setAttribute(a, v);
      o.dataset.commune = c.insee.size > 1 ? c.commune.replace(/ \d+er? Arrondissement$/, "") : c.commune; o.dataset.insee = [...c.insee].join(); o.dataset.n = c.n; o.classList.toggle("vu", c.vue); return o;
    }));
  }
  function legender() {
    const el = $("#fr-legende"); el.hidden = !index || !!attendu; if (el.hidden || el.dataset.fait) return;
    el.dataset.fait = "1"; el.innerHTML = "<b>Centrales à étudier</b>" + bornes.map((b, i) => `<span><i class="c${i}"></i><em>${i ? nb(bornes[i - 1] + 1) + " à " : "Jusqu'à "}${nb(b)}</em></span>`).join("") + '<span><i class="sans"></i>Hors Enedis</span>';
  }
  svg.addEventListener("pointermove", e => {
    const t = e.target, d = t.dataset?.dep && leDep(t.dataset.dep), c = t.dataset?.commune; if (e.pointerType === "touch" || !d && !c) return void (bulle.hidden = true);
    const r = svg.getBoundingClientRect(), moitie = () => bulle.offsetWidth / 2 + 8;
    bulle.textContent = c ? `${c}, ${t.dataset.n > 1 ? t.dataset.n + " centrales" : "1 centrale"}` : `${d.nom}, ${d.etudiables ? nb(d.etudiables) + " centrales" : "hors Enedis"}`; bulle.hidden = false;
    bulle.style.left = Math.min(Math.max(e.clientX - r.left, moitie()), r.width - moitie()) + "px"; bulle.style.top = Math.max(e.clientY - r.top - 14, 40) + "px";
  });
  svg.addEventListener("pointerleave", () => bulle.hidden = true);
  svg.addEventListener("click", e => { const { dep: code, commune } = e.target.dataset || {}; if (commune) filtrer(commune, e.target.dataset.insee.split(",")); else if (code && code !== attendu) choisir(code); });
  new ResizeObserver(() => cadrer(true)).observe(svg);

  /* ---------- Gestes ---------- */
  function filtrer(t, exactes = null) { communes = exactes; q = $("#fr-q").value = t; combien = PAGE; depliee = null; dessiner(); $("#france .defile").scrollTop = 0; }
  $("#fr-q").oninput = e => { q = e.target.value; communes = null; combien = PAGE; depliee = null; dessiner(); };
  $("#fr-q").onkeydown = e => { if (e.key === "Enter") $("#fr-contenu .rang")?.click(); if (e.key === "Escape" && q) { e.stopPropagation(); filtrer(""); } };
  $("#fr-taille").innerHTML = Object.entries(France.TAILLES).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join("");
  $("#fr-taille").onchange = e => { taille = e.target.value; combien = PAGE; depliee = null; dessiner(); $("#france .defile").scrollTop = 0; };
  /* Le projet reprend ce qui est déjà choisi pour la centrale, comme depuis sa fiche. Zone prête : il s'ouvre. Sinon il attend, et garde le nom du lieu. */
  let cree = -Infinity;
  function creer() {
    const l = lignes.find(l => l.id === depliee); if (!l || projetDe(l)) return;
    const id = Projets.identifiant(), zone = zoneDe(l), nom = Projets.nomLibre(l.nom ? casse(l.nom) : `${l.commune} ${nb(l.kw)} kW`, app.projets);
    app.corrections.ecrire(Projets.creer(id, { nom, centrale: l.id, zone: l.epci, lieu: zone ? "" : [l.commune, l.interco].filter(Boolean).join(", ") }, app.affinages[l.id], app.bp[l.id], undefined, app.tailles[l.id]));
    if (zone) ouvrirProjet(l.epci, l.id, id); else cree = performance.now();
  }

  function ouvrir() {
    if (ouverte) return;
    ouverte = true; ouvrirPanneau(); dateAvant = $("#date").textContent; document.body.classList.add("en-france");
    $("#accueil").hidden = true; $("#france").hidden = $("#monde-france").hidden = false; $("#panneau").setAttribute("aria-label", "Carte de France"); $("#date").textContent = "France métropolitaine";
    dessiner(); cadrer(true); $("#france h2").focus({ preventScroll: true });
    charger().then(() => { if (ouverte && index) $("#date").textContent = `France métropolitaine, registre du ${index.registre.split("-").reverse().join("/")}`; });
  }
  function fermer() {
    if (!ouverte) return;
    ouverte = false; document.body.classList.remove("en-france"); $("#france").hidden = $("#monde-france").hidden = true; $("#accueil").hidden = false; $("#date").textContent = dateAvant; $("#panneau").setAttribute("aria-label", "Choisir une centrale"); revenir();
  }
  /* Échap ou le bouton retour : du département à la France, puis à la zone. */
  function retour() { if (attendu) remonter(); else { fermer(); $("#b-france").focus({ preventScroll: true }); } }
  const actions = {
    france: ouvrir, "france-retour": retour, "france-reessayer": () => attendu ? choisir(attendu) : charger(), "france-departement": b => choisir(b.dataset.dep),
    "france-deplier": b => { depliee = depliee === b.dataset.centrale ? null : b.dataset.centrale; dessiner(); },
    "france-plus": () => { const n = combien; combien += PAGE; dessiner(); $$("#fr-contenu .rang")[n]?.focus({ preventScroll: true }); },
    "france-creer": creer, "france-projets": () => { if (performance.now() - cree < 500) return; fermer(); voirProjets(); },      // le second clic d'un double clic
  };
  return { actions, dessiner, cadrer, fermer, retour, ouverte: () => ouverte, chercher: () => { $("#fr-q").focus(); $("#fr-q").select(); } };
};
