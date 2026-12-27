/* Écrit un PDF en pages A4, sans dépendance : textes, formes simples et une photo. Testé par tests/test_document.py.
   Les mesures partent du haut à gauche, en points. Police Helvetica, présente dans tous les lecteurs. */
const Pdf = (() => {
  const L = 595.28, H = 841.89;
  /* Largeur de chaque caractère, de 32 à 255, en millièmes : table d'Adobe. */
  const table = t => t.match(/.{3}/g).map(h => parseInt(h, 16));
  const MAIGRE = table("11611616322c22c37929b0bf14d14d18524811614d11611622c22c22c22c22c22c22c22c22c22c11611624824824822c3f729b29b2d22d229b26330a2d21161f429b22c3412d230a29b30a2d229b2632d229b3b029b29b2631161161161d522c14d22c22c1f422c22c11622c22c0de0de1f40de34122c22c22c22c14d1f411622c1f42d21f41f41f414e10414e24815e22c15e0de22c14d3e822c22c14d3e829b14d3e815e26315e15e0de0de14d14d15e22c3e814d3e81f414d3b015e1f429b11614d22c22c22c22c10422c14d2e117222c24814d2e114d19024814d14d14d22c21911614d14d16d22c34234234226329b29b29b29b29b29b3e82d229b29b29b29b1161161161162d22d230a30a30a30a30a24830a2d22d22d22d229b29b26322c22c22c22c22c22c3791f422c22c22c22c11611611611622c22c22c22c22c22c22c24826322c22c22c22c1f422c1f4"), GRAS = table("11614d1da22c22c3792d20ee14d14d18524811614d11611622c22c22c22c22c22c22c22c22c22c14d14d2482482482633cf2d22d22d22d229b26330a2d211622c2d22633412d230a29b30a2d229b2632d229b3b029b29b26314d11614d24822c14d22c26322c26322c14d26326311611622c11637926326326326318522c14d26322c30a22c22c1f418511818524815e22c15e11622c1f43e822c22c14d3e829b14d3e815e26315e15e1161161f41f415e22c3e814d3e822c14d3b015e1f429b11614d22c22c22c22c11822c14d2e117222c24814d2e114d19024814d14d14d26322c11614d14d16d22c3423423422632d22d22d22d22d22d23e82d229b29b29b29b1161161161162d22d230a30a30a30a30a24830a2d22d22d22d229b29b26322c22c22c22c22c22c37922c22c22c22c22c11611611611626326326326326326326324826326326326326322c26322c");
  MAIGRE[96] = GRAS[96] = 660;      // « € » : bien des lecteurs le dessinent plus large que la table, et il touchait la lettre suivante
  /* Le jeu de caractères du PDF : celui de Windows. Ce qu'il ne connaît pas devient « ? ». */
  const A_PART = { "€": 128, "…": 133, "Œ": 140, "‘": 145, "’": 146, "“": 147, "”": 148, "•": 149, "–": 150, "œ": 156, "Ÿ": 159, "\u202f": 160, "\u2009": 160, "−": 45 };
  const codes = t => [...String(t).normalize("NFC")].map(c => A_PART[c] ?? (c.codePointAt(0) < 256 && !(c.codePointAt(0) > 126 && c.codePointAt(0) < 160) && c.codePointAt(0) > 31 ? c.codePointAt(0) : 63));
  const largeur = (t, taille, gras) => codes(t).reduce((s, c) => s + (gras ? GRAS : MAIGRE)[c - 32], 0) * taille / 1000;
  /* Des lignes qui tiennent dans la largeur. Un mot trop long passe tout seul. */
  function couper(t, max, taille, gras) {
    const l = []; for (const mot of String(t).split(" ")) { const essai = l.length ? l[l.length - 1] + " " + mot : mot; if (l.length && largeur(essai, taille, gras) <= max) l[l.length - 1] = essai; else l.push(mot); }
    return l;
  }
  const n = v => String(Math.round(v * 100) / 100), teinte = h => [1, 3, 5].map(i => n(parseInt(h.slice(i, i + 2), 16) / 255)).join(" ");
  const octets = t => Uint8Array.from(t, c => c.charCodeAt(0));

  function page(titre) {
    const feuilles = [[]]; let corps = feuilles[0], image = null;
    const chemin = pts => pts.map(([x, y], i) => `${n(x)} ${n(H - y)} ${i ? "l" : "m"}`).join(" ");
    return {
      /* cote : « droite » ou « centre » place le texte par rapport à x. Rend sa largeur. */
      texte(x, y, t, { taille = 10, gras = false, couleur = "#141a2a", cote } = {}) {
        const l = largeur(t, taille, gras), x0 = cote === "droite" ? x - l : cote === "centre" ? x - l / 2 : x;
        const bouts = String(t).split(/(?<=€)/), ecrit = b => codes(b).map(c => (c === 40 || c === 41 || c === 92 ? "\\" : "") + String.fromCharCode(c)).join("");
        corps.push(`BT /F${gras ? 2 : 1} ${n(taille)} Tf ${teinte(couleur)} rg ${n(x0)} ${n(H - y)} Td ${bouts.map((b, i) => `${i ? `${n(largeur(bouts[i - 1], taille, gras))} 0 Td ` : ""}(${ecrit(b)}) Tj`).join(" ")} ET`); return l;
      },
      rect(x, y, l, h, couleur) { corps.push(`${teinte(couleur)} rg ${n(x)} ${n(H - y - h)} ${n(l)} ${n(h)} re f`); },
      aire(pts, couleur) { corps.push(`${teinte(couleur)} rg ${chemin(pts)} h f`); },
      trait(pts, couleur, epais = 1) { corps.push(`${teinte(couleur)} RG ${n(epais)} w 1 J 1 j ${chemin(pts)} S`); },
      photo({ octets, l, h }, x, y, large) { image = { octets, l, h }; const haut = large * h / l; corps.push(`q ${n(large)} 0 0 ${n(haut)} ${n(x)} ${n(H - y - haut)} cm /I1 Do Q`); },
      nouvelle() { corps = []; feuilles.push(corps); },
      /* Repasse sur chaque page une fois leur nombre connu : f(numéro, total). */
      partout(f) { feuilles.forEach((x, i) => { corps = x; f(i + 1, feuilles.length); }); corps = feuilles.at(-1); },
      fin() {
        const flux = feuilles.map(x => octets(x.join("\n"))), suite = image ? 9 : 8, numero = i => i ? suite + 2 * (i - 1) : 3, hexa = "FEFF" + [...titre].flatMap(c => c.split("")).map(c => c.charCodeAt(0).toString(16).padStart(4, "0")).join("").toUpperCase();
        const feuille = i => [[`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${L} ${H}] /Contents ${numero(i) + 1} 0 R /Resources << /Font << /F1 5 0 R /F2 6 0 R >>${image ? " /XObject << /I1 8 0 R >>" : ""} >> >>`], [`<< /Length ${flux[i].length} >>`, flux[i]]];
        const objets = [["<< /Type /Catalog /Pages 2 0 R /Lang (fr-FR) /ViewerPreferences << /DisplayDocTitle true >> >>"], [`<< /Type /Pages /Kids [${feuilles.map((_, i) => `${numero(i)} 0 R`).join(" ")}] /Count ${feuilles.length} >>`],
          ...feuille(0), ...["Helvetica", "Helvetica-Bold"].map(f => [`<< /Type /Font /Subtype /Type1 /BaseFont /${f} /Encoding /WinAnsiEncoding >>`]), [`<< /Title <${hexa}> /Creator (Green'01) >>`],
          ...(image ? [[`<< /Type /XObject /Subtype /Image /Width ${image.l} /Height ${image.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${image.octets.length} >>`, image.octets]] : []), ...flux.slice(1).flatMap((_, i) => feuille(i + 1))];
        const morceaux = [octets("%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")], places = []; let place = morceaux[0].length;
        const ajouter = m => { morceaux.push(m); place += m.length; };
        objets.forEach(([tete, suite], i) => { places.push(place); ajouter(octets(`${i + 1} 0 obj\n${tete}\n`)); if (suite) { ajouter(octets("stream\n")); ajouter(suite); ajouter(octets("\nendstream\n")); } ajouter(octets("endobj\n")); });
        const debut = place; ajouter(octets(`xref\n0 ${objets.length + 1}\n0000000000 65535 f \n${places.map(p => String(p).padStart(10, "0") + " 00000 n \n").join("")}trailer\n<< /Size ${objets.length + 1} /Root 1 0 R /Info 7 0 R >>\nstartxref\n${debut}\n%%EOF\n`));
        const tout = new Uint8Array(place); let i = 0; for (const m of morceaux) { tout.set(m, i); i += m.length; } return tout;
      },
    };
  }
  return { page, largeur, couper, L, H };
})();
if (typeof module !== "undefined") module.exports = Pdf;
