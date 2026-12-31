/* « À faire maintenant » : trois actions au plus, une de chaque sorte. Du choix et du HTML, sans écran. Testé par tests/test_afaire.py. */
const AFaire = (() => {
  /* rappels : les personnes à rappeler, la plus en retard d'abord. centrales : dans l'ordre du classement. suivie : retenue ou travaillée.
     question(c) : l'information qui manque le plus, ou null. projet(id) : le projet à ouvrir, ou null. ecartee, contactee : (c) → vrai ou faux. */
  function choisir({ rappels, centrales, suivie, ecartee, contactee, question, nom, quand, projet = () => null }) {
    const l = [], ici = id => centrales.find(c => c.id === id), pris = new Set();
    const r = rappels.find(x => ici(x.centrale));
    if (r) { pris.add(r.centrale); l.push({ sorte: "Rappeler", id: r.centrale, vers: r.id, titre: r.id.startsWith("c_") ? nom(ici(r.centrale)) : r.qui || "Voisin sans nom", dit: quand(r), reste: rappels.length - 1 }); }
    for (const c of centrales) { if (!suivie(c) || ecartee(c) || pris.has(c.id) || c.verdict === "non" && !projet(c.id)) continue;      // un projet a son propre verdict : question() le lit
      const q = question(c); if (!q) continue; pris.add(c.id); l.push({ sorte: "Demander", id: c.id, titre: nom(c), dit: q }); break; }
    /* Aucune centrale intéressante sans complément confirmé : la meilleure à creuser vaut mieux qu'un écran vide. */
    const libre = v => centrales.find(c => c.verdict === v && !suivie(c) && !ecartee(c) && !contactee(c) && !pris.has(c.id)), n = libre("interessant") || libre("creuser");
    if (n) l.push({ sorte: "Regarder", id: n.id, titre: nom(n), dit: "" });
    return l.map(x => ({ ...x, projet: projet(x.id) }));
  }
  const html = (l, { esc, detail }) => !l.length ? "" : `<div class="pan"><h3>À faire maintenant</h3><ul>${l.map(x => `<li><button class="rang" data-id="${esc(x.id)}"${x.projet ? ` data-projet="${esc(x.projet)}"` : ""}${x.vers ? ` data-vers="${esc(x.vers)}"` : ""}><span><span class="cap">${x.sorte}</span><strong><span>${esc(x.titre)}</span></strong><span class="cap">${esc(x.dit || detail(x.id))}${x.reste > 0 ? `. ${x.reste} autre${x.reste > 1 ? "s" : ""} à rappeler` : ""}</span></span></button></li>`).join("")}</ul></div>`;
  return { choisir, html };
})();
if (typeof module !== "undefined") module.exports = AFaire;
