/* La consommation d'un voisin en images : sa journée face à la centrale, ses mois, son week-end. Reçoit les chiffres du moteur. Testé par tests/test_profil.py. */
const Profil = (K => {
  const { nb } = K, kw = v => nb(v, v < 10 ? 1 : 0) + " kW", MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"];
  const heure = i => `${i >> 2} h${i % 4 ? " " + String(i % 4 * 15).padStart(2, "0") : ""}`, max = l => Math.max(...l.flat(2));
  const trait = (l, y, L = 240) => l.map((v, i) => `${i ? "L" : "M"}${(i / 95 * L).toFixed(1)} ${y(v)}`).join("");

  /* Une seule échelle pour toutes les saisons, à la mesure du voisin : une grosse centrale sort du cadre plutôt que de l'écraser. */
  const echelle = d => { const s = max(d.s); return Math.max(.1, s * 1.15, Math.min(max(d.p) * 1.05, s * 1.8)); };
  /* d : { s, p } de Moteur.journee, pour ce voisin seul. i : le quart d'heure survolé, ou null. */
  function legende(d, saison, jour, i = null) {
    const val = l => i === null ? `jusqu'à ${kw(Math.max(...l))}` : kw(l[i]);
    return `<span><i class="pt" style="background:var(--g2)"></i>Lui <b class="nb">${val(d.s[saison][jour])}</b></span><span><i class="pt" style="background:var(--g1)"></i>La centrale <b class="nb">${val(d.p[saison][jour])}</b></span>${i === null ? "" : `<span class="nb">à ${heure(i)}</span>`}`;
  }
  function journee(d, saison, jour) {
    const s = d.s[saison][jour], p = d.p[saison][jour], haut = echelle(d), y = v => (120 - Math.min(v / haut, 1.05) * 116).toFixed(1), ferme = "L240 120L0 120Z";
    const pas = 10 ** Math.floor(Math.log10(haut)), u = [.2, .5, 1, 2, 5].map(n => n * pas).find(n => haut / n <= 3.5) || pas, crans = []; for (let v = u; v < haut * .97; v += u) crans.push(v);
    const lus = l => `jusqu'à ${kw(Math.max(...l))}, au plus bas ${kw(Math.min(...l))}`;
    return `<div class="face"><div class="jc" data-face><svg viewBox="0 0 240 120" preserveAspectRatio="none" role="img" aria-label="Lui : ${lus(s)}. La centrale : jusqu'à ${kw(Math.max(...p))}.">
<path d="${trait(p, y)}${ferme}" fill="var(--g1)" opacity=".16"/><path d="${trait(p.map((v, i) => Math.min(v, s[i])), y)}${ferme}" fill="var(--g1)" opacity=".34"/><path class="lui" d="${trait(s, y)}" fill="none" stroke="var(--g2)" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>
${crans.map(v => `<span class="cran nb" style="top:${(y(v) / 1.2).toFixed(1)}%">${kw(v).replace(/ kW$/, v === crans[crans.length - 1] ? " kW" : "")}</span>`).join("")}<u hidden></u></div><p class="cap heures"><span>0 h</span><span>6 h</span><span>12 h</span><span>18 h</span><span>24 h</span></p>
<p class="leg" data-legende>${legende(d, saison, jour)}</p></div>`;
  }

  /* De 9 h à 17 h, sur l'année. Un écart de moins de 15 % ne se dit pas. */
  function weekend(s) {
    const jour = w => s.reduce((t, a) => t + a[w].slice(36, 68).reduce((x, v) => x + v, 0), 0), semaine = jour(0); if (!semaine) return "";
    const e = Math.round((jour(1) / semaine - 1) * 100); return Math.abs(e) < 15 ? "" : `<p class="we"><i class="pt ${e < 0 ? "moyen" : "bon"}"></i>Le week-end, ${nb(Math.abs(e))} % de ${e < 0 ? "moins" : "plus"} en journée</p>`;
  }

  /* solaire à null : ce voisin ne partage rien ici, on ne montre que ses besoins. */
  function mois({ besoin, solaire }) {
    const haut = Math.max(...besoin) || 1, pc = v => nb(v * 100, 1).replace(",", ".").replace(/\.0$/, ""), mwh = v => nb(v / 1000, v < 9950 ? 1 : 0) + " MWh";
    return `<div class="g-mois" role="img" aria-label="${solaire ? "Solaire et besoins" : "Besoins"} par mois. ${MOIS.map((m, i) => `${m} : ${solaire ? mwh(solaire[i]) + " sur " : ""}${mwh(besoin[i])}`).join(". ")}.">${MOIS.map((m, i) => `<span title="${m} : ${solaire ? mwh(solaire[i]) + " de solaire sur " : ""}${mwh(besoin[i])}"><i style="height:${pc(besoin[i] / haut)}%">${solaire ? `<b style="height:${pc(besoin[i] ? solaire[i] / besoin[i] : 0)}%"></b>` : ""}</i><em>${m[0]}</em></span>`).join("")}</div>
<p class="leg">${solaire ? '<span><i class="pt bleu"></i>Solaire</span>' : ""}<span><i class="pt pale"></i>${solaire ? "Autre électricité" : "Ses besoins"}</span></p>`;
  }

  /* Dans la liste : sa journée sur les heures de soleil, sans chiffre. */
  const mini = (jour, soleil) => { const y = v => (24 - v * 22).toFixed(1), h = Math.max(...soleil) || 1; return `<svg class="mini" viewBox="0 0 72 24" preserveAspectRatio="none" aria-hidden="true"><path d="${trait(soleil.map(v => v / h), y, 72)}L72 24L0 24Z" fill="var(--g1)" opacity=".18"/><path d="${trait(jour, y, 72)}" fill="none" stroke="var(--g2)" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>`; };

  const origine = v => v.courbe ? "Sa vraie courbe." : v.source === "confirmé par toi" || v.ajoute ? "Total donné par toi, forme type de son activité." : v.confiance === "A" ? "Total mesuré, forme type de son activité." : v.confiance === "B" ? "Total tiré d'un diagnostic énergétique, forme type de son activité." : "Total et forme estimés d'après son activité.";
  return { journee, legende, weekend, mois, mini, origine, heure };
})(typeof module !== "undefined" ? require("./calculs.js") : Calculs);
if (typeof module !== "undefined") module.exports = Profil;
