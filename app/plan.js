/* L'écran du business plan : un coup d'œil d'abord, tout le détail en dessous. Aucun calcul ici, tout vient de bp.js. Testé par tests/test_plan.py.
   vue : { manque, etude, liste, hyp, corrections, id, portee, ouverts, su, avis, exemple }. */
const Plan = ((K, S) => {
  const { nb, euro } = K, esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const abs = v => euro(v).replace(/^[+−]/, ""), decimales = v => Math.min(3, (String(v).split(".")[1] || "").length), ecrit = v => nb(v, decimales(v));
  const cap = t => t ? `<p class="cap">${t}</p>` : "", ligne = (nom, note, val, piste = "") => `<li><span class="g-nom"><span>${esc(nom)}</span>${note ? `<span class="cap">${note}</span>` : ""}</span><span class="g-val">${val}</span>${piste}</li>`;
  const PREUVE = { texte: "source officielle ou étude", vendeur: "prix de vendeur", "supposé": "hypothèse, sans source", toi: "ton prix de vente" }, grand = t => t[0].toUpperCase() + t.slice(1);

  /* Le gain cumulé : la ligne au central, la bande du pire au meilleur côté de chaque réglage. */
  function cumul(e) {
    const pts = [e.montage, ...e.annees.map(a => a.cumul)], haut = Math.max(0, ...pts.map(p => p[2])), bas = Math.min(0, ...pts.map(p => p[0])), large = haut - bas || 1, L = 300, H = 120;
    const x = i => (i / (pts.length - 1) * L).toFixed(1), y = v => (4 + (haut - v) / large * (H - 8)).toFixed(1), trace = l => l.map(([i, v], n) => `${n ? "L" : "M"}${x(i)} ${y(v)}`).join("");
    const bande = trace([...pts.map((p, i) => [i, p[2]]), ...pts.map((p, i) => [i, p[0]]).reverse()]), pas = L / (pts.length - 1), an = i => i ? e.annees[i - 1].annee : "Au départ", fin = e.annees.at(-1);
    return `<div class="g-cumul"><svg viewBox="0 0 ${L} ${H}" preserveAspectRatio="none" role="img" aria-label="Gain cumulé de la centrale : ${esc(euro(fin.cumul[1]))} en ${fin.annee}, entre ${esc(euro(fin.cumul[0]))} et ${esc(euro(fin.cumul[2]))}."><path d="${bande}Z" fill="var(--g1)" opacity=".18"/><line class="zero" x1="0" x2="${L}" y1="${y(0)}" y2="${y(0)}" stroke="var(--ref)" vector-effect="non-scaling-stroke"/><path d="${trace(pts.map((p, i) => [i, p[1]]))}" fill="none" stroke="var(--g1)" stroke-width="2" vector-effect="non-scaling-stroke"/>
${pts.map((p, i) => `<rect class="an" x="${Math.max(0, i * pas - pas / 2).toFixed(1)}" y="0" width="${pas.toFixed(1)}" height="${H}"><title>${an(i)} : ${euro(p[1])}, entre ${euro(p[0])} et ${euro(p[2])}</title></rect>`).join("")}</svg><span class="zero cap" style="top:${(+y(0) / H * 100).toFixed(1)}%">0 €</span></div>
<p class="cap heures"><span>Départ</span><span>${e.annees[4].annee}</span><span>${fin.annee}</span></p>
<p class="leg"><span><i class="trait pris"></i>Au plus probable, <b class="nb">${euro(fin.cumul[1])}</b> en ${fin.annee}</span><span><i class="pt pale"></i>Entre <b class="nb">${euro(fin.cumul[0])}</b> et <b class="nb">${euro(fin.cumul[2])}</b> si tout va mal ou bien</span></p>`;
  }

  /* Ce que chaque ligne retire à gauche et ajoute à droite. Une seule échelle pour toutes. */
  function ecarts(l) {
    const max = Math.max(1, ...l.flatMap(x => [Math.abs(x.bas), Math.abs(x.haut)])), p = v => Math.abs(v) / max * 50;
    return `<ul class="g-barres g-ecarts">${l.map(x => ligne(x.nom, x.note, x.bas && x.haut ? `<span class="nb">${euro(x.bas)}</span> <span class="nb">${euro(x.haut)}</span>` : Math.round((x.bas || x.haut) / 100) ? `<b class="nb">${euro(x.bas || x.haut)}</b>` : '<span class="cap">Aucun effet</span>', `<span class="g-piste">${x.bas < 0 ? `<i class="perte" style="left:${50 - p(x.bas)}%;width:${p(x.bas)}%"></i>` : ""}${x.haut > 0 ? `<i style="left:50%;width:${p(x.haut)}%"></i>` : ""}<u style="left:50%"></u></span>`)).join("")}</ul>`;
  }

  const chiffre = (t, v, note) => `<div class="g-chiffre"><b class="nb">${v}</b><span class="cap">${t}${note ? `<br>${note}` : ""}</span></div>`;
  const ans = v => v < 1 ? "Moins d'un an" : `${nb(v, 1).replace(",0", "")} an${v >= 2 ? "s" : ""}`;
  /* Un gain moyen sur dix ans cache une opération qui s'arrête au bout de deux : on le dit tout de suite. */
  function departs(l) {
    const p = l.filter(x => x.part).map(x => x.part), der = Math.max(...p), pre = Math.min(...p); if (!p.length) return "";
    return `<p class="bp-depart"><i class="pt moyen"></i><span>${p.length === l.length ? `Dès <b class="nb">${der}</b>, plus aucun voisin n'y gagne au prix prévu : l'opération s'arrête.` : `${p.length} voisin${p.length > 1 ? "s" : ""} sur ${l.length} ${p.length > 1 ? "n'y gagnent" : "n'y gagne"} plus avant la fin, le premier en <b class="nb">${pre}</b>.`}</span></p>`;
  }
  /* Deux curseurs, jamais enregistrés. L'étude reste à côté, pour ne pas prendre l'essai pour elle. */
  const CURSEURS = [["prix", "Prix vendu aux voisins", 30, 1, (x, e) => `${signe(x)} €/MWh${e.prix === null ? "" : `, soit ${nb(Math.max(0, e.prix + x))} en moyenne`}`], ["marche", "Prix de marché de l'électricité", 40, 5, x => `${signe(x)} %`]];
  const signe = x => x > 0 ? `+${nb(x)}` : x < 0 ? `−${nb(-x)}` : "0", bouge = a => !!(a.prix || a.marche);
  const lu = (v, cle) => CURSEURS.find(([k]) => k === cle)[4](v.essai[cle], v.etude);
  function resultat(v) {
    const e = v.etude, x = v.essaye, n = e.voisins.length, voisin = y => y === null ? "Aucune" : euro(y); if (!bouge(v.essai)) return cap("Bouge un curseur : l'étude ne change pas.");
    const l = (t, a, b) => `<div><dt>${t}</dt><dd class="nb"><b>${a}</b></dd><dd class="cap nb">Dans l'étude : ${b}</dd></div>`;
    return `<dl class="essai">${l("Gain de la centrale, par an", euro(x.gain_an), euro(e.gain_an[1]))}${l("Économie d'un voisin, première année", voisin(x.economie_an), voisin(e.economie_an))}${l("Voisins encore là après 10 ans", `${nb(x.restent)} sur ${nb(n)}`, `${nb(n - e.partis.length)} sur ${nb(n)}`)}</dl><button class="lien" data-fiche="bpEtude" data-f="bp-etude">Revenir à l'étude</button>`;
  }
  const essai = v => !v.essaye ? "" : `<div id="essai"><h4>Et si… ?</h4>${CURSEURS.map(([k, t, m, pas]) => `<label class="regle"><span>${t}<output class="nb" data-lu="${k}">${lu(v, k)}</output></span><input type="range" min="${-m}" max="${m}" step="${pas}" value="${v.essai[k]}" data-essai="${k}" data-f="essai-${k}" style="--v:${(v.essai[k] + m) / m / 2 * 100}%"></label>`).join("")}<div id="essai-r" role="status">${resultat(v)}</div></div>`;
  function simple(v) {
    const e = v.etude, n = e.voisins.length, [a, m, b] = e.gain_an, impossible = e.plancher !== null && e.plancher >= e.plafond, boucle = !!e.producteurs, qui = boucle ? "la boucle" : "la centrale";
    const points = [v.avis.complement && "Prime des heures négatives : lis la clause de son contrat, un seul voisin peut la faire perdre", v.avis.taxe && "Taxe sur l'électricité partagée : comptée comme évitée. La loi qui y met fin est votée, pas encore promulguée", "TVA sur la vente aux voisins : à valider avec un comptable", "Statuts, contrats et assurance : demande un devis", "Impayés et départs : aucune statistique publique"].filter(Boolean).slice(0, 3);
    return `<p class="bp-phrase">${impossible ? `Aucun prix ne convient : ${boucle ? "les producteurs ont" : "le producteur a"} besoin de ${nb(e.plancher)} €/MWh, les voisins n'y gagnent qu'en dessous de ${nb(e.plafond)}.` : `Avec ${n} voisin${n > 1 ? "s" : ""}, ${qui} ${m >= 0 ? "gagne" : "perd"} environ <b class="nb">${abs(m)}</b> ${m >= 0 ? "de plus " : ""}par an sur 10 ans.`}</p>${cap(`Entre <span class="nb">${euro(a)}</span> et <span class="nb">${euro(b)}</span> par an selon les réglages, montage compris.`)}${departs(e.voisins)}
<div class="g-chiffres">${chiffre(`Gain de ${qui}`, euro(m), "par an, montage compris")}${chiffre("Économie d'un voisin", e.economie_an === null ? "Aucune" : euro(e.economie_an), "la première année")}${chiffre("Montage remboursé en", e.retour_ans === null ? "Jamais" : ans(e.retour_ans), e.retour_ans === null ? "pas en 10 ans" : "")}${chiffre("Voisins nécessaires", e.minimum === null ? "Pas assez" : nb(e.minimum), e.minimum === null ? `même avec les ${n}` : `sur ${n}, pour gagner`)}</div>
${boucle ? `<h4>Chaque producteur, en 10 ans</h4><ul class="g-barres g-voisins">${e.producteurs.map(p => ligne(p.nom, `Entre <span class="nb">${euro(p.cumul[0])}</span> et <span class="nb">${euro(p.cumul[2])}</span>`, `<b class="nb ${K.couleur(p.cumul[1])}">${euro(p.cumul[1])}</b>`)).join("")}</ul>` : ""}
<h4>Gain cumulé de ${qui}</h4>${cumul(e)}
<h4>Le prix vendu aux voisins</h4>${e.plancher === null || e.plancher > 1000 ? cap("Pas de prix possible avec ces réglages.") : S.prix([{ nom: "Prix moyen", note: `Il faut au moins ${nb(e.plancher)} au producteur, au plus ${nb(e.plafond)} aux voisins`, prix: e.prix, plafond: e.plafond }], e.plancher)}
${essai(v)}${S.points("À confirmer", points, "coches")}`;
  }

  const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"], enMois = d => `${MOIS[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`, jma = d => d ? d.split("-").reverse().join("/") : "";
  /* Tout ce qui entre dans le calcul, avec les vraies valeurs : on relit avant de croire le résultat. */
  function entrees(v) {
    const x = v.entrees, l = v.etude.voisins, E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = t => `<td class="nb">${t}</td>`, fait = (t, d) => `<div><dt>${t}</dt><dd class="nb">${d}</dd></div>`;
    return `<h4>Ce qui entre dans le calcul</h4>${x ? `<dl class="faits">${fait("Démarrage", enMois(x.debut))}${x.production_kwh ? fait("Production mesurée, par an", `${nb(x.production_kwh / 1000)} MWh`) : ""}${(x.producteurs || [x]).map(p => { const de = p.nom ? `, ${esc(p.nom)}` : ""; return fait(`Prix de vente actuel${de}`, p.garde ? "Marché, complément gardé" : `${ecrit(p.vente)} €/MWh`) + fait(`Fin de son contrat${de}`, jma(p.fin) || "Aucune, vente libre"); }).join("")}${fait("Frais de gestion, par an", `${ecrit(x.frais_an)} €`)}</dl>` : ""}
<div class="tableau serre" tabindex="0" role="region" aria-label="Valeurs de chaque voisin"><table><thead><tr>${E("Voisin", 1)}${E("Reçoit, MWh")}${E("Paie, €/MWh")}${E("Prix vendu")}${E("Gestion, €")}${E("Fin de contrat")}</tr></thead><tbody>${l.map(w => `<tr><th scope="row" class="long">${x && !v.exemple ? `<button class="lien" data-fiche="bpVoisin" data-cle="${esc(w.cle)}">${esc(w.nom)}</button>` : esc(w.nom)}</th>${D(nb(w.recu_kwh / 1000, w.recu_kwh < 9950 ? 1 : 0))}${D(nb(w.paye))}${D(nb(w.prix))}${D(nb(w.gestion))}${D(jma(w.fin))}</tr>`).join("")}</tbody></table></div>${cap("La première année. « Paie » : la fourniture aux heures de soleil, taxe évitée comprise s'il y en a une.")}`;
  }
  const alertes = l => !l?.length ? "" : `<h4>À relire dans tes valeurs</h4><ul class="relire">${l.map(a => `<li><i class="pt moyen"></i><span>${esc(a.texte)}${a.voisin ? ` <button class="lien" data-fiche="bpVoisin" data-cle="${esc(a.voisin)}">Ouvrir</button>` : ""}</span></li>`).join("")}</ul>`;

  /* Mène à un autre onglet, et jusqu'au champ à remplir s'il est donné. groupe : la partie des réglages à déplier. */
  const versOnglet = (v, t, champ = "", groupe = "", classe = "lien") => `<button class="${classe}" data-fiche="onglet" data-v="${v}"${champ ? ` data-z="${champ}"` : ""}${groupe ? ` data-groupe="${groupe}"` : ""}>${t}</button>`;
  const CHAMP = { vente: "p-vente", frais_an: "p-frais_an", fin: "bp-fin", ecrit: "bp-ecrit", dit: "comp-" }, AUTRE = { vente: "e-vente", dit: "e-comp-" };      // AUTRE : les mêmes champs, pour un producteur ajouté à la boucle

  const total = t => `<b class="nb">${euro(t)}</b>`;
  function complet(v) {
    const e = v.etude, base = e.cumul[1], vus = e.bascules.slice(0, 6), partis = e.voisins.filter(x => x.part);
    const E = (t, a) => `<th scope="col"${a ? "" : ' class="nb"'}>${t}</th>`, D = x => `<td class="nb">${x}</td>`;
    return `${entrees(v)}<h4>Ce qui change tout</h4>${cap("Effet de chaque réglage sur le gain de 10 ans, un seul à la fois.")}${vus.length ? ecarts(vus.map(b => ({ ...b, bas: Math.min(0, b.bas), haut: Math.max(0, b.haut) }))) : cap("Aucun : tous les réglages sont fixés par toi.")}
<h4>Ce qui peut arriver</h4>${ecarts(e.scenarios.map(s => ({ nom: s.nom, note: `Il resterait <span class="nb">${euro(s.cumul)}</span> en 10 ans${Math.round(s.voisin / 100) < 0 ? `. Un voisin gagne <span class="nb">${abs(s.voisin)}</span> de moins par an` : ""}`, bas: Math.min(0, s.cumul - base), haut: Math.max(0, s.cumul - base) })))}
<h4>Chaque voisin</h4>${cap("Son économie la première année, puis sur 10 ans.")}<ul class="g-barres g-voisins">${e.voisins.map(x => ligne(x.nom, x.part ? `N'y gagne plus en ${x.part}, il s'en va` : `<span class="nb">${euro(x.dix)}</span> en 10 ans`, x.economie === null ? '<span class="cap">Pas de gain</span>' : total(x.economie))).join("")}</ul>${partis.length ? cap("Prudent : son prix pourrait être revu au lieu de le perdre.") : ""}
<h4>Année par année</h4>${v.entrees && !v.entrees.debut.endsWith("-01") ? cap(`Chaque année commence en ${MOIS[+v.entrees.debut.slice(5, 7) - 1]}.`) : ""}<div class="tableau" tabindex="0" role="region" aria-label="Année par année"><table><thead><tr>${E("Année", 1)}${E("Partagé, MWh")}${E("Ventes")}${E("Renoncé")}${E("Frais, impayés")}${E("Gain")}${E("Cumul")}</tr></thead><tbody>${e.annees.map(a => `<tr><th scope="row">${a.annee}</th>${D(nb(a.partage_kwh / 1000))}${D(abs(a.ventes))}${D(euro(-a.perdu))}${D(euro(-a.frais - a.impayes))}${D(euro(a.gain))}${D(euro(a.cumul[1]))}</tr>`).join("")}</tbody></table></div>
<dl class="faits"><div><dt>Valeur d'aujourd'hui, ${nb(e.duree_ferme)} ans fermes</dt><dd class="nb">${euro(e.van.ferme[1])}</dd></div><div><dt>Valeur d'aujourd'hui, 10 ans</dt><dd class="nb">${euro(e.van.dix[1])}</dd></div></dl>${cap("Ce que valent ces gains futurs si on les touchait maintenant, montage payé.")}`;
  }

  /* f et depart : le plan complet a les mêmes réglages, avec ses propres gestes. */
  function reglages(v) {
    const ici = v.corrections[v.portee] || {}, groupes = [...new Set(v.liste.map(r => r.groupe))], regles = v.liste.filter(r => ici[r.cle] !== undefined).length;
    const champ = r => { const sans = r.cle in ici ? null : v.hyp[r.cle], commun = v.portee !== "tous" && v.corrections.tous?.[r.cle] !== undefined, vide = commun ? v.corrections.tous[r.cle] : sans ? sans[1] : r.central;
      return `<label class="reglage"><span>${esc(r.nom)}</span><span class="saisie"><input inputmode="decimal" autocomplete="off" data-bp="${r.cle}" data-f="bp-${r.cle}" value="${ici[r.cle] === undefined ? "" : ecrit(ici[r.cle])}" placeholder="${ecrit(vide)}"><i>${esc(r.unite)}</i></span><span class="cap">${commun ? "Réglé par toi pour toutes les centrales. " : ""}${r.bas === r.haut ? grand(PREUVE[r.preuve]) : `De ${ecrit(r.bas)} à ${ecrit(r.haut)}, ${PREUVE[r.preuve]}`}.</span></label>`; };
    return `<div class="bp-reglages"><h3>Réglages du calcul${v.titre ? `, ${esc(v.titre)}` : ""}</h3>${v.commune ? cap(esc(v.commune)) : ""}${cap(`Champ vide : la valeur en gris est prise.${v.exemple ? " Ce que tu écris ici vaut pour toutes les centrales." : ""}`)}${v.exemple ? "" : `<div class="seg fixe" role="radiogroup" aria-label="Pour quelles centrales">${[[v.id, v.projet ? "Ce projet" : "Cette centrale"], ["tous", "Toutes"]].map(([k, t]) => `<button role="radio" aria-checked="${v.portee === k}" tabindex="${v.portee === k ? 0 : -1}" data-fiche="bpPortee" data-v="${k}" data-f="bp-p-${k === "tous" ? k : "ici"}">${t}</button>`).join("")}</div>`}
${groupes.map(g => { const l = v.liste.filter(r => r.groupe === g), o = v.ouverts.includes(g), n = l.filter(r => ici[r.cle] !== undefined).length; return `<button class="deplier" data-fiche="bpOuvrir" data-v="${esc(g)}" data-f="bp-g-${esc(g)}" aria-expanded="${o}">${esc(g)}${n ? `, ${n} réglé${n > 1 ? "s" : ""} par toi` : ""}</button>${o ? `<div class="reglages">${l.map(champ).join("")}</div>` : ""}`; }).join("")}<p class="err" role="alert"></p>
${regles ? `<div class="gestes"><button class="pilule" data-fiche="bpDepart" data-f="bp-depart">Revenir aux valeurs de départ</button></div>` : ""}</div>`;
  }

  /* Ce que Florent a appris sur le contrat du producteur : seules ces deux dates n'ont pas de place ailleurs. */
  const dates = v => { const de = v.de ? ` data-de="${esc(v.de)}"` : ""; return `<div class="champs"><label>Fin de son contrat de vente<span class="saisie"><input type="date" min="2024-01-01" max="2065-12-31" data-bp="fin"${de} data-f="bp-fin" value="${esc(v.su.fin || "")}"></span></label><label>Accord écrit de son acheteur, reçu le<span class="saisie"><input type="date" min="2020-01-01" max="2065-12-31" data-bp="ecrit"${de} data-f="bp-ecrit" value="${esc(v.su.ecrit || "")}"></span></label>${v.de ? "" : `<label>Démarrage de l'opération<span class="saisie"><input type="date" min="2026-01-01" max="2045-12-31" data-bp="debut" data-f="bp-debut" value="${esc(v.su.debut || "")}"></span></label>`}</div>${v.de || v.su.debut || !v.demarrage ? "" : cap(`Démarrage supposé : ${enMois(v.demarrage)}.`)}${v.su.fin || !v.su.prevue ? "" : cap(`Fin du contrat estimée : ${esc(v.su.prevue)}.`)}<p class="err" role="alert"></p>`; };

  /* Le plan complet est le seul déployé. Celui-ci, plus strict, attend sur une ligne qui dit où il en est. */
  function html(v) {
    const o = v.ouverts.includes("dossier"), n = v.manque.length, a = v.alertes?.length || 0, ou = v.exemple ? "exemple" : !v.etude ? `il manque ${n} valeur${n > 1 ? "s" : ""}` : a ? `${a} point${a > 1 ? "s" : ""} à relire` : "complet";
    return `<h3 class="plier"><button class="deplier" data-fiche="bpOuvrir" data-v="dossier" data-f="bp-dossier" aria-expanded="${o}">Dossier avec de vraies valeurs : ${ou}</button></h3>${o ? contenu(v) : ""}`;
  }
  function contenu(v) {
    if (v.exemple) return `<p class="cap"><b>Exemple, chiffres inventés.</b></p><div class="gestes"><button class="pilule" data-fiche="bpExemple" data-f="bp-exemple">Fermer l'exemple</button></div>${corps(v)}`;
    if (v.etude) return `${cap("Pour décider, pas un dossier de banque.")}${corps(v)}`;
    const qui = [...new Set(v.manque.map(m => m.qui))];
    return `${qui.map(q => { const l = v.manque.filter(m => m.qui === q), cle = l[0].voisin, autre = l[0].centrale, ici = l.find(m => CHAMP[m.cle] && !(autre && m.cle === "frais_an")); return `<div class="manque"><h4>${esc(q)}</h4><ul>${l.map(m => `<li><i class="pt creux"></i>${esc(m.texte)}</li>`).join("")}</ul>${cle ? `<button class="lien" data-fiche="bpVoisin" data-cle="${esc(cle)}">Ouvrir sa fiche</button>` : [ici && (autre ? versOnglet("parametres", "Écrire dans Paramètres", AUTRE[ici.cle] || CHAMP[ici.cle]).replace("<button ", `<button data-de="${esc(autre)}" `) : versOnglet("parametres", "Écrire dans Paramètres", CHAMP[ici.cle])), l.some(m => m.cle === "courbe") && (autre ? `<button class="lien" type="button" data-id="${esc(autre)}">Ouvrir sa fiche, pour sa courbe</button>` : versOnglet("centrale", "Ajouter sa courbe")), l.some(m => m.cle === "accord") && versOnglet("recruter", "Voir qui recruter")].filter(Boolean).join(" ")}</div>`; }).join("")}
<div class="gestes"><button class="pilule" data-fiche="bpExemple" data-f="bp-exemple">Voir un exemple</button></div>`;
  }
  /* Le PDF part de l'étude enregistrée, jamais d'un essai en cours. */
  const enPdf = v => v.pdf ? `<div class="gestes"><button class="pilule" data-fiche="bpPdf" data-f="bp-pdf">${v.exemple ? "Enregistrer l'exemple en PDF" : "Enregistrer en PDF"}</button></div>${cap(`Pour le producteur : aucun voisin n'y est nommé. Les curseurs n'y comptent pas.`)}<p class="cap" id="bp-enregistre" role="status"></p>` : "";
  const corps = v => { const o = v.ouverts.includes("tout"); return `${simple(v)}${alertes(v.alertes)}${enPdf(v)}<button class="deplier" id="bp-tout" data-fiche="bpOuvrir" data-v="tout" data-f="bp-tout" aria-expanded="${o}">${o ? "Replier" : "Tout voir : valeurs, risques, voisins, années"}</button>${o ? complet(v) : ""}`; };
  return { html, versOnglet, dates, cumul, ecarts, resultat, lu, reglages, chiffre, abs, enMois };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./schemas.js")] : [Calculs, Schemas]));
if (typeof module !== "undefined") module.exports = Plan;
