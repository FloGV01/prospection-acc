/* Petits outils d'écran partagés par app.js et fiche.js. */
const Outils = (() => {
const $ = s => document.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ico = (n, s = "") => `<svg class="i" style="${s}" aria-hidden="true"><use href="#${n}"/></svg>`;
const mobile = matchMedia("(max-width:860px)"), calme = matchMedia("(prefers-reduced-motion:reduce)");
const borne = (v, a, b) => Math.min(b, Math.max(a, v));
const lire = (cle, def) => { try { return JSON.parse(localStorage.getItem(cle)) ?? def; } catch { return def; } };
const garder = (cle, v) => { try { localStorage.setItem(cle, JSON.stringify(v)); } catch {} };

/* Ressort : part toujours de la valeur affichée et garde sa vitesse (amortissement 1 = sans rebond). */
class Ressort {
  constructor(x) { this.x = this.but = x; this.v = 0; this.z = 1; this.r = 0.38; }
  vers(but, { v, z = 1, r = 0.38 } = {}) { this.but = but; this.z = z; this.r = r; if (v !== undefined) this.v = v; if (calme.matches) this.poser(but); }
  poser(x) { this.x = this.but = x; this.v = 0; }
  pas(dt, fin) {
    const w = 2 * Math.PI / this.r;
    for (let n = Math.ceil(dt / 0.004), h = dt / n; n--;) { this.v += (w * w * (this.but - this.x) - 2 * this.z * w * this.v) * h; this.x += this.v * h; }
    if (Math.abs(this.but - this.x) < fin && Math.abs(this.v) < fin * 20) { this.poser(this.but); return false; }
    return true;
  }
}
const elan = (v, d = 0.998) => v / 1000 * d / (1 - d);
const boucle = new Set(); let avant = 0, id = 0;
const animer = f => { boucle.add(f); if (!id) { avant = performance.now(); id = requestAnimationFrame(tour); } };
const tour = t => { const dt = borne((t - avant) / 1000, 0.001, 0.032); avant = t; for (const f of [...boucle]) if (!f(dt)) boucle.delete(f); id = boucle.size ? requestAnimationFrame(tour) : 0; };
const vitesse = () => { let h = []; return { note(...p) { const t = performance.now(); h.push([t, ...p]); h = h.filter(e => t - e[0] < 90); }, lue(i) { const a = h[0], b = h[h.length - 1]; return !a || b[0] - a[0] < 8 || performance.now() - b[0] > 60 ? 0 : (b[i] - a[i]) / (b[0] - a[0]) * 1000; } }; };

/* ---------- Segments : la pastille active glisse d'un choix à l'autre ---------- */
function segments(el, options, valeur, choisir, { role = "radio", etat = "aria-checked", plus = () => "" } = {}) {
  el.innerHTML = "<i></i>" + options.map(([v, t]) => `<button role="${role}" data-v="${v}"${plus(v)}>${t}</button>`).join("");
  const i = el.firstChild, x = new Ressort(0), l = new Ressort(0);
  const poser = () => { i.style.transform = `translateX(${x.x}px)`; i.style.width = l.x + "px"; };
  const caler = (v, sec) => {
    $$("button", el).forEach(b => { const a = b.dataset.v == v; b.setAttribute(etat, a); b.tabIndex = a ? 0 : -1; if (a) { if (sec) { x.poser(b.offsetLeft); l.poser(b.offsetWidth); poser(); } else { x.vers(b.offsetLeft, { r: .3 }); l.vers(b.offsetWidth, { r: .3 }); animer(f); } } });
  };
  const f = dt => { const a = x.pas(dt, .1), b = l.pas(dt, .1); poser(); return a || b; };
  el.onclick = e => { const b = e.target.closest("button"); if (b) { caler(b.dataset.v); choisir(b.dataset.v); } };
  el.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!d) return; e.preventDefault(); const B = $$("button", el).filter(b => !b.disabled), b = B[(B.findIndex(b => b.getAttribute(etat) === "true") + d + B.length) % B.length]; b.focus(); b.click(); };
  caler(valeur, true); el.caler = caler; new ResizeObserver(() => caler($$("button", el).find(b => b.getAttribute(etat) === "true")?.dataset.v, true)).observe(el);
}


/* Un doigt ou une souris appuie : on ne remplace rien avant le clic, sinon le bouton visé disparaît sous la main.
   Cas courant : taper une consommation, puis cliquer aussitôt sur « D'accord ». */
const attente = new Map(); let appui = 0;
const relacher = () => { appui = 0; setTimeout(() => { if (!appui) for (const [el, x] of [...attente]) if (typeof x === "function") { attente.delete(el); x(); } else remplacer(el, x); }); };
if (typeof addEventListener === "function") {
  addEventListener("pointerdown", e => { if (e.target.closest?.("#panneau")) appui++; }, true);   // la carte, elle, redessine sans attendre
  addEventListener("click", relacher, true);                       // après le clic, ou un peu plus tard s'il n'y en a pas
  for (const t of ["pointerup", "pointercancel"]) addEventListener(t, () => { const n = appui; setTimeout(() => { if (appui === n) relacher(); }, 80); }, true);
}
/* Une fiche entière à redessiner : même attente. « cle » : la dernière demande remplace les autres. */
const patienter = (cle, faire) => { if (appui) attente.set(cle, faire); else faire(); };
/* Remplace un contenu sans gêner la saisie : le champ en cours garde son texte, son curseur et sa place à l'écran.
   « repris » : ce texte n'est pas encore enregistré, et le navigateur ne le signalera plus de lui-même en quittant le champ. */
function remplacer(el, html) {
  if (appui) return void attente.set(el, html);
  attente.delete(el); if (el.dernier === html) return; el.dernier = html; enPlace(el, () => el.innerHTML = html);
}
function enPlace(el, faire) {
  const a = el.contains(document.activeElement) ? document.activeElement : null, cle = a?.dataset.f, defile = el.closest(".defile"), haut = a?.getBoundingClientRect().top;
  const saisie = a?.matches('input:not([type=file]),textarea') ? { v: a.value, d: a.selectionStart, f: a.selectionEnd, neuve: a.value !== a.defaultValue } : null;
  if (a) a.repris = false;
  faire(); if (!cle) return;
  const n = el.querySelector(`[data-f="${CSS.escape(cle)}"]`); if (!n) return;
  if (saisie?.neuve) { n.value = saisie.v; n.repris = true; }
  n.focus({ preventScroll: true }); if (saisie && n.value === saisie.v && n.setSelectionRange) try { n.setSelectionRange(saisie.d, saisie.f); } catch {}
  if (defile) defile.scrollTop += n.getBoundingClientRect().top - haut;
}
/* Une phrase sous un champ refusé ; vide, elle s'efface. */
const dire = (zone, texte) => { zone.closest("form,.dans,.edit,.bp-reglages,.pan").querySelector(".err").textContent = texte; zone.setAttribute("aria-invalid", !!texte); };
/* Les flèches passent d'un choix à l'autre dans un groupe de boutons écrit en HTML, comme dans segments(). */
const fleches = el => el.addEventListener("keydown", x => {
  const d = { ArrowRight: 1, ArrowLeft: -1 }[x.key], g = x.target.closest(".seg.fixe"); if (!d || !g) return; x.preventDefault();
  const B = $$("button", g), b = B[(B.indexOf(x.target) + d + B.length) % B.length]; b.focus(); b.click();
});
/* Où en est l'enregistrement, dit partout de la même façon. */
const ENREGISTRE = { visiteur: "Gardé dans ce navigateur : la base de l'app est réservée à son propriétaire.", navigateur: "Gardé dans ce navigateur. Ouvre l'app sur claude.ai pour le retrouver sur tous tes appareils.", panne: "Gardé ici, pas encore enregistré. Nouvel essai à ton retour sur la page.", envoi: "Enregistrement…", ok: "Enregistré sur tous tes appareils.", attente: "", copie: "Enregistrements injoignables : ces corrections peuvent être anciennes.", volatil: "Pas enregistré : tes changements seront perdus si tu fermes la page." };
return { ENREGISTRE, $, $$, esc, ico, mobile, calme, borne, lire, garder, Ressort, elan, animer, vitesse, segments, remplacer, enPlace, patienter, dire, fleches };
})();
if (typeof module !== "undefined") module.exports = Outils;
