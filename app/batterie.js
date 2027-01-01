/* Une batterie commune, payée par un tiers investisseur : qui peut l'héberger, et de quelle taille. Aucun écran ici. Testé par tests/test_batterie.py.
   Règles : docs/specs/2027-01-01-batteries.md. cfg : [batterie] de config.toml. */
const Batterie = (B => {
  /* [prudent, normal, optimiste] pour chaque réglage. Une valeur de Florent, pour cette centrale d'abord, sinon pour toutes, remplace les trois.
     normal_seul : elle ne change que « normal », sinon les trois scénarios deviendraient identiques. */
  const lire = (cfg, corrections, id) => Object.fromEntries(cfg.reglages.map(r => {
    const v = [corrections[id]?.[r.cle], corrections.tous?.[r.cle]].find(x => B.valable(x, r));
    return [r.cle, v === undefined ? [r.prudent, r.normal, r.optimiste] : r.normal_seul ? [r.prudent, v, r.optimiste] : [v, v, v]];
  }));

  /* ---------- Qui peut héberger ---------- */
  /* Ce que le contrat d'une centrale permet, l'année où la batterie démarre. Les règles se lisent dans cet ordre, la première qui convient l'emporte.
     Un appel d'offres se reconnaît à l'origine du prix, jamais au nom du contrat : selon l'année et la taille, il donnait un achat ou un complément. */
  function contrat(x, annee) {
    const { complement, origine, source } = x.plancher || {}, nom = x.contrat || "";
    if (complement || nom === "Vente libre" || x.fin_loi && x.fin_loi <= `${annee}-01-01`) return "possible";
    if (nom === "Obligation d'achat" || x.fin_loi) return "achat";
    if (["appel d'offres", "lauréat"].includes(origine) || source?.startsWith("Appel d'offres simplifié")) return "demander";
    return nom.startsWith("S21") ? "achat" : "demander";
  }

  const ECARTES = ["refus", "retire", "loin", "ailleurs"];
  const auPas = (kw, cfg) => Math.floor(kw / cfg.pas_kw) * cfg.pas_kw;
  /* Une taille écrite, de 10 en 10 : jamais entre zéro et la plus petite batterie. */
  const arrondir = (kw, cfg) => kw < cfg.kw_min / 2 ? 0 : Math.max(cfg.kw_min, auPas(kw, cfg));

  /* permis : ce que dit le contrat de vente. Un voisin n'en a pas. */
  const deCentrale = (p, cfg, annee) => ({ cle: p.id, centrale: true, limite: Math.min(cfg.kw_max, Math.floor(p.kw)), permis: contrat(p, annee), compteurs: null, averifier: false, fixe: false, boucle: true, kwh_an: null, source: null, secteur: null, confiance: null, courbe: false });
  /* La batterie se pose derrière un seul compteur. Une adresse mesurée par Enedis peut en réunir plusieurs ; une vraie courbe vient d'un seul. */
  function deVoisin(v, cfg, moteur, gardes) {
    const courbe = !!v.courbe, compteurs = v.compteurs >= 1 ? v.compteurs : null, sorte = v.signe?.sorte, kw = moteur.talon(v, cfg.talon) / (courbe ? 1 : compteurs ?? 1);
    return { cle: v.cle, centrale: false, limite: Math.min(cfg.kw_max, Math.floor(kw + 1e-6)), permis: "possible", compteurs, averifier: !courbe && compteurs !== 1, fixe: sorte ? sorte === "fixe" : null, boucle: gardes.has(v.cle), kwh_an: v.kwh_an, source: v.source ?? null, secteur: v.secteur ?? null, confiance: v.confiance ?? null, courbe };
  }

  /* e : rendu d'Affinage.calculer, avec le détail. annee : mise en service. tailles : { hôte: kW } écrites pour cette centrale ou ce projet, 0 pour un hôte retiré.
     pris : rendu de pris(). Le groupe de départ ne dépend pas des tailles écrites : retirer un hôte n'en fait entrer aucun autre.
     total : tous les voisins de la centrale, même ceux qui ne sont pas étudiés. reduite : la taille écrite ne tient plus sous la limite. */
  function hotes({ e, moteur, cfg, annee, tailles = {}, pris = {} }) {
    const voisins = [...e.rangs, ...e.hors], gardes = new Set(e.gardes.map(v => v.cle));
    const vus = [
      ...(e.centrale.producteurs || [e.centrale]).map(p => deCentrale(p, cfg, annee)),
      ...voisins.filter(v => !ECARTES.includes(v.etat)).map(v => deVoisin(v, cfg, moteur, gardes)).sort((a, b) => b.limite - a.limite || (a.cle < b.cle ? -1 : 1)),
    ].map(({ permis, ...h }) => ({ ...h, refus: h.limite < cfg.kw_min ? "petit" : permis === "possible" ? null : permis }));
    const libres = vus.filter(h => !h.refus), depart = new Set([...libres.filter(h => h.centrale), ...libres.filter(h => !h.centrale && !pris[h.cle]).slice(0, cfg.voisins_max)].map(h => h.cle));
    const l = vus.map(h => {
      const ecrite = tailles[h.cle] ?? null, voulue = ecrite === null ? null : arrondir(ecrite, cfg), propose = h.refus ? 0 : Math.max(0, ...cfg.tailles.filter(t => t <= h.limite));
      const kw = h.refus ? 0 : voulue === null ? depart.has(h.cle) ? propose : 0 : Math.min(voulue, auPas(h.limite, cfg));
      return { ...h, propose, kw, ecrite, reduite: h.refus === "petit" ? voulue > 0 : !h.refus && ecrite > h.limite, pris: pris[h.cle] ?? null };
    });
    return { possibles: l.filter(h => !h.refus), exclus: l.filter(h => h.refus), total: voisins.length };
  }

  /* ---------- Un site, une batterie ---------- */
  /* Les sites où une batterie est déjà écrite pour une autre centrale : { hôte: cette centrale }. tailles : hors projet, { centrale: { hôte: kW } }.
     centrales : celles de la boucle affichée, e.centrale.producteurs ou la centrale seule. Leurs tailles ne comptent pas, ni un projet archivé ou abandonné. */
  function pris({ tailles, projets, centrales }) {
    const siennes = new Set(centrales.map(c => c.id)), vifs = Object.values(projets).filter(p => !p.archive && p.etape !== "abandonne"), r = {};
    for (const [id, l] of [...Object.entries(tailles), ...vifs.map(p => [p.centrale, p.tailles])]) if (!siennes.has(id)) for (const [hote, kw] of Object.entries(l)) if (kw > 0) r[hote] ??= id;
    return r;
  }
  /* De combien d'autres centrales ce site est voisin. siennes : celles de la boucle affichée. */
  const aussi = (cle, centrales, siennes) => centrales.filter(c => !siennes.some(s => s.id === c.id) && c.voisins.some(([k]) => k === cle)).length;

  /* ---------- Les règles de RTE ---------- */
  /* groupe : les hôtes retenus, kw au-dessus de zéro. essai : une centrale et des voisins réunis. certificats : ceux des voisins s'arrêtent avant la mise en service,
     ou pendant l'étude. petits : aucun site n'atteint la taille que RTE demande à l'un d'eux. */
  function alertes(groupe, annee, cfg) {
    const voisin = groupe.some(h => !h.centrale), essai = voisin && groupe.some(h => h.centrale), avant = an => cfg.certificats_fin <= `${an}-01-01`;
    return { essai, certificats: !voisin ? null : avant(annee) ? "avant" : avant(annee + cfg.duree) ? "pendant" : null, petits: essai && groupe.every(h => h.kw < cfg.groupe_min_kw) };
  }
  return { lire, contrat, hotes, pris, aussi, alertes };
})(typeof module !== "undefined" ? require("./bp.js") : Bp);
if (typeof module !== "undefined") module.exports = Batterie;
