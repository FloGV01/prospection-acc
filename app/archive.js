/* Ouvrir le fichier d'Enedis, archive .zip ou non, sans rien envoyer. Aucun écran ici. Testé par tests/test_archive.py. */
const Archive = (() => {
  const non = refus => ({ refus }), ABIMEE = "Cette archive est abîmée ou incomplète. Reprends l'original d'Enedis.", GROS = "Fichier trop gros. Demande 12 mois, un seul compteur.";
  const TABLE = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n; });
  const somme = o => { let c = ~0; for (let i = 0; i < o.length; i++) c = TABLE[(c ^ o[i]) & 255] ^ c >>> 8; return ~c >>> 0; };
  const texte = o => { try { return new TextDecoder("utf-8", { fatal: true }).decode(o); } catch { return new TextDecoder("windows-1252").decode(o); } };

  /* S'arrête dès que le contenu dépasse la limite : la taille annoncée par l'archive peut être fausse. */
  async function degonfler(o, maximum) {
    const lecteur = new Blob([o]).stream().pipeThrough(new DecompressionStream("deflate-raw")).getReader(), morceaux = []; let n = 0;
    for (;;) { const { done, value } = await lecteur.read(); if (done) break; n += value.length; if (n > maximum) { lecteur.cancel().catch(() => {}); return null; } morceaux.push(value); }
    const tout = new Uint8Array(n); let i = 0; for (const m of morceaux) { tout.set(m, i); i += m.length; } return tout;
  }

  /* La liste des fichiers est à la fin de l'archive. */
  function sommaire(o) {
    const v = new DataView(o.buffer, o.byteOffset, o.byteLength); let f = o.length - 22; while (f >= 0 && f > o.length - 65558 && v.getUint32(f, true) !== 0x06054b50) f--;
    if (f < 0 || v.getUint32(f, true) !== 0x06054b50) throw new Error("fin absente");
    const l = []; let i = v.getUint32(f + 16, true);
    for (let k = v.getUint16(f + 10, true); k > 0; k--) {
      if (v.getUint32(i, true) !== 0x02014b50) throw new Error("sommaire");
      const nom = v.getUint16(i + 28, true), ou = v.getUint32(i + 42, true), taille = v.getUint32(i + 20, true);
      l.push({ nom: texte(o.subarray(i + 46, i + 46 + nom)), chiffre: !!(v.getUint16(i + 8, true) & 1), methode: v.getUint16(i + 10, true), crc: v.getUint32(i + 16, true), pleine: v.getUint32(i + 24, true),
        lire: () => { const d = ou + 30 + v.getUint16(ou + 26, true) + v.getUint16(ou + 28, true); if (d + taille > o.length) throw new Error("coupé"); return o.subarray(d, d + taille); } });
      i += 46 + nom + v.getUint16(i + 30, true) + v.getUint16(i + 32, true);
    }
    return l;
  }

  /* Enedis range ses fichiers dans des archives, elles-mêmes dans une archive : deux étages, pas plus. */
  async function ouvrir(o, maximum = 80e6, etage = 1) {
    if (o.length > maximum) return non(GROS);
    if (!(o[0] === 80 && o[1] === 75 && o[2] === 3 && o[3] === 4)) return { textes: [texte(o)] };
    try {
      const tous = sommaire(o); if (tous.some(f => f.nom === "[Content_Types].xml")) return non("C'est un classeur Excel. Dépose le fichier d'origine envoyé par Enedis, en .csv, .json ou .zip.");
      const bons = tous.filter(f => /\.(csv|json|txt|zip)$/i.test(f.nom) && !/(^|\/)(\.|__MACOSX\/)/.test(f.nom));
      if (!bons.length) return non("Il n'y a aucun fichier .csv ou .json dans cette archive.");
      if (etage > 1 && bons.some(f => /\.zip$/i.test(f.nom))) return non("Il y a trop d'archives l'une dans l'autre. Ouvre celle-ci, puis dépose celle du dedans.");
      if (bons.some(f => f.chiffre)) return non("Cette archive est protégée par un mot de passe. Ouvre-la sur ton ordinateur, puis dépose le fichier qu'elle contient.");
      if (bons.reduce((s, f) => s + f.pleine, 0) > maximum) return non(GROS);
      const textes = []; let reste = maximum;
      for (const f of bons) {
        if (f.methode !== 0 && f.methode !== 8) return non(ABIMEE);
        const d = f.methode ? await degonfler(f.lire(), reste) : f.lire(); if (!d) return non(GROS);
        if (somme(d) !== f.crc) return non(ABIMEE); 
        if (/\.zip$/i.test(f.nom)) { const dedans = await ouvrir(d, reste, etage + 1); if (dedans.refus) return dedans; textes.push(...dedans.textes); reste -= dedans.octets; }
        else { textes.push(texte(d)); reste -= d.length; }
      }
      return etage > 1 ? { textes, octets: maximum - reste } : { textes };
    } catch (e) { return non(typeof DecompressionStream === "undefined" ? "Ce navigateur ne sait pas ouvrir une archive. Ouvre-la, puis dépose le fichier qu'elle contient." : ABIMEE); }
  }

  /* Une archive peut mêler courbes et comptes rendus : on garde ce qui se lit, et le premier refus si rien ne se lit. */
  function reunir(textes, lire) {
    const lus = textes.map(lire), bons = lus.filter(l => !l.refus);
    return bons.length ? { compteurs: bons.flatMap(l => l.compteurs) } : lus[0];
  }
  return { ouvrir, reunir };
})();
if (typeof module !== "undefined") module.exports = Archive;
