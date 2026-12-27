/* Les appels passés et qui rappeler. Testé par tests/test_suivi.py.
   Un suivi vaut pour une personne, pas pour une centrale : « v_<voisin> » ou « c_<centrale> » pour son producteur. Il ne change aucun calcul. */
const Suivi = (() => {
  const ISSUES = { absent: "Pas joint", rappeler: "À rappeler", interesse: "Intéressé", non: "Pas intéressé" };
  const texte = (v, max) => typeof v === "string" ? v.trim().slice(0, max) : "", jour = v => /^\d{4}-\d{2}-\d{2}$/.test(v) && !isNaN(Date.parse(v)) ? v : "";
  const TEL = /^\+?\d[\d .]{7,16}$/, plein = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v));
  const APPELS_MAX = 30;

  function lire(s) {
    const appels = (Array.isArray(s?.appels) ? s.appels : []).map(a => jour(a?.le) && ISSUES[a.issue] ? plein({ le: a.le, issue: a.issue, note: texte(a.note, 300) }) : null).filter(Boolean);
    return appels.length ? { qui: texte(s.qui, 120), ...plein({ centrale: /^[A-Za-z0-9]+$/.test(s.centrale) ? s.centrale : "", contact: texte(s.contact, 120), tel: TEL.test(s.tel) ? s.tel : "", relance: jour(s.relance) }), appels } : null;
  }

  /* Rend le suivi complété, ou ce qui manque : { champ, erreur }. ou : { qui, centrale }. */
  function noter(avant, x, auj, ou) {
    const non = (champ, erreur) => ({ champ, erreur }), tel = texte(x.tel, 20), date = x.issue === "non" ? "" : x.relance, ancien = lire(avant);
    if (!ISSUES[x.issue]) return non("issue", "Choisis comment s'est passé l'appel.");
    if (tel && !TEL.test(tel)) return non("tel", "Écris un numéro, par exemple 04 74 00 00 00.");
    if (x.issue === "rappeler" && !date) return non("relance", "Choisis quand le rappeler.");
    if (date && (!jour(date) || date < auj || +date.slice(0, 4) > +auj.slice(0, 4) + 2)) return non("relance", "Choisis une date à partir d'aujourd'hui, dans les deux ans.");
    return { suivi: { qui: ou.qui, centrale: ou.centrale, ...plein({ contact: texte(x.contact, 120), tel, relance: date }), appels: [...(ancien?.appels || []), plein({ le: auj, issue: x.issue, note: texte(x.note, 300) })].slice(-APPELS_MAX) } };
  }

  /* Des dates toutes prêtes, jamais un samedi ni un dimanche. */
  const iso = d => d.toISOString().slice(0, 10), utc = j => new Date(j + "T00:00:00Z");
  function ouvre(d) { while ([0, 6].includes(d.getUTCDay())) d.setUTCDate(d.getUTCDate() + 1); return iso(d); }
  function dates(auj) {
    const dans = n => { const d = utc(auj); d.setUTCDate(d.getUTCDate() + n); return d; }, demain = ouvre(dans(1));
    const mois = utc(auj), quel = mois.getUTCDate(); mois.setUTCDate(1); mois.setUTCMonth(mois.getUTCMonth() + 1); mois.setUTCDate(Math.min(quel, new Date(Date.UTC(mois.getUTCFullYear(), mois.getUTCMonth() + 1, 0)).getUTCDate()));
    return [[demain === iso(dans(1)) ? "Demain" : "Lundi", demain], ["Dans une semaine", ouvre(dans(7))], ["Dans un mois", ouvre(mois)]];
  }

  /* maintenant : en retard ou pour aujourd'hui. sans : une personne qui n'a pas dit non, mais sans date de rappel. */
  function agenda(suivis, auj) {
    const r = { maintenant: [], semaine: [], plus: [], sans: [] }, d = utc(auj); d.setUTCDate(d.getUTCDate() + 7); const bientot = iso(d);
    for (const [id, brut] of Object.entries(suivis)) {
      const s = lire(brut); if (!s) continue; const x = { id, ...s };
      if (s.relance) r[s.relance <= auj ? "maintenant" : s.relance <= bientot ? "semaine" : "plus"].push(x); else if (s.appels.at(-1).issue !== "non") r.sans.push(x);
    }
    for (const l of Object.values(r)) l.sort((a, b) => (a.relance || a.appels.at(-1).le).localeCompare(b.relance || b.appels.at(-1).le));
    return r;
  }

  /* Un appel sert à plusieurs centrales : z est le bilan de la zone. Il ne pourra en rejoindre qu'une (convention Enedis, article 2). */
  function utiles(z, suivis, engages) {
    const bonnes = new Set(z.lignes.filter(l => l.verdict !== "non").map(l => l.id)), refuse = cle => lire(suivis["v_" + cle])?.appels.at(-1).issue === "non";
    return z.disputes.map(d => ({ ...d, centrales: d.centrales.filter(id => bonnes.has(id)).sort((x, y) => (y === d.a) - (x === d.a)) })).filter(d => d.centrales.length > 1 && !engages[d.cle]?.length && !refuse(d.cle))
      .sort((x, y) => y.centrales.length - x.centrales.length || y.voisin.kwh_an - x.voisin.kwh_an);
  }

  const jma = d => d.split("-").reverse().join("/"), jm = (d, auj) => d.slice(0, 4) === auj.slice(0, 4) ? jma(d).slice(0, 5) : jma(d);
  const quand = (s, auj) => !s.relance ? "" : s.relance === auj ? "À rappeler aujourd'hui" : `À rappeler ${s.relance < auj ? "depuis " : ""}le ${jm(s.relance, auj)}`;
  const dernier = (s, auj) => { const a = s.appels.at(-1); return `${a.issue === "rappeler" ? "Joint" : ISSUES[a.issue]} le ${jm(a.le, auj)}`; };
  const court = (s, auj) => [dernier(s, auj), quand(s, auj)].filter(Boolean).join(". ");
  /* Où en est la boucle, en kWh partagés si tout le monde dit oui. Chaque voisin compte une fois, à sa place la plus avancée.
     refus : il a dit non à un appel, mais n'est pas encore marqué « Refuse ». */
  function avancement(e, suivis, auj) {
    const r = { total: Math.round(e.total_kwh), accord: 0, discussion: 0, relancer: 0, refus: 0, reste: 0 }, par = e.cas[0].par;
    for (const v of e.gardes) {
      const s = lire(suivis["v_" + v.cle]), issue = s?.appels.at(-1).issue;
      r[v.etat === "accord" ? "accord" : !s ? "reste" : issue === "non" ? "refus" : issue === "absent" || !s.relance && issue === "rappeler" || s.relance && s.relance <= auj ? "relancer" : "discussion"] += par[v.cle] || 0;
    }
    return r;
  }
  return { ISSUES, avancement, lire, noter, dates, agenda, utiles, court, quand, dernier, jma };
})();
if (typeof module !== "undefined") module.exports = Suivi;
