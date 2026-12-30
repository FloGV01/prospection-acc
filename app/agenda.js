/* La vue « Appels » : qui rappeler, toutes centrales réunies, et les voisins dont un seul appel sert à plusieurs centrales.
   Les règles sont dans suivi.js, le bilan de la zone dans assistant.js. */
const Agenda = app => {
const { $, esc, remplacer } = Outils, { nb, minus } = Calculs, MONTRES = 10;
let ouverte = false, z = null, vu = null, panne = false, tout = false, minuteur = 0;
const auj = () => new Date().toLocaleDateString("sv-SE"), nombre = () => Suivi.agenda(app.suivis, auj()).maintenant.length;

function appel(x) {
  const la = app.centrales.some(c => c.id === x.centrale), loin = la ? null : app.ou(x.centrale), producteur = x.id.startsWith("c_"), note = x.appels.at(-1).note;
  const dedans = `<span><strong><span>${esc(producteur && la ? app.nomDe(x.centrale) : x.qui || "Sans nom")}</span></strong><span class="cap">${producteur ? `Producteur${la ? `, ${esc(app.centrales.find(c => c.id === x.centrale).commune)}` : loin ? `, ${esc(app.nomZone(loin))}` : ""}` : la ? `Voisin de ${esc(app.nomDe(x.centrale))}` : loin === null ? "Voisin d'une centrale disparue" : `Voisin d'${esc(app.nomDe(x.centrale))}`}${x.contact ? `. ${esc(x.contact)}` : ""}</span><span class="cap">${esc(Suivi.court(x, auj()))}</span>${note ? `<span class="cap">${esc(note)}</span>` : ""}</span>`;
  return `<li>${la || loin ? `<button class="rang" data-id="${esc(x.centrale)}" data-vers="${esc(x.id)}">${dedans}</button>` : `<div class="rang">${dedans}</div>`}${x.tel ? `<a class="lien nb" href="tel:${x.tel.replace(/[ .]/g, "")}">${esc(x.tel)}</a>` : ""}</li>`;
}
function utile(d) {
  const v = d.voisin, s = Suivi.lire(app.suivis["v_" + d.cle]), piste = Calculs.peutEtre(v);
  return `<li><button class="rang" data-id="${esc(d.centrales[0])}" data-vers="v_${esc(d.cle)}"><span><strong><span>${esc(v.mention_nom === "inconnue" ? minus(v.adresse || "Adresse inconnue") : Calculs.casse(v.nom))}</span></strong>${piste ? `<span class="cap">Peut-être ${esc(piste)}</span>` : ""}<span class="cap">${nb(d.centrales.length)} centrales, dont ${esc(app.nomDe(d.centrales[0]))}</span>${s ? `<span class="cap">${esc(Suivi.court(s, auj()))}</span>` : ""}</span><span class="nb"><b>${nb(v.kwh_an / 1000)} MWh</b><span class="cap">${esc(v.source || "")}</span></span></button></li>`;
}
function dessiner() {
  const el = $("#agenda"); el.hidden = !ouverte || app.cherche(); if (!ouverte) return;
  const a = Suivi.agenda(app.suivis, auj()), bloc = (t, l) => l.length ? `<h4>${t}</h4><ul>${l.map(appel).join("")}</ul>` : "";
  const l = z ? Suivi.utiles(z, app.suivis, app.engages) : [], vus = tout ? l : l.slice(0, MONTRES);
  const partages = !z ? `<p class="cap" role="status">${app.panne || panne ? "Calcul indisponible : recharge la page." : "Calcul en cours…"}</p>`
    : !l.length ? '<p class="cap">Aucun voisin partagé aux prix actuels.</p>'
    : `<p class="cap">${l.length > 1 ? `Ces ${nb(l.length)} voisins peuvent` : "Ce voisin peut"} servir plusieurs centrales. Chacun ne pourra en rejoindre qu'une.</p><ul>${vus.map(utile).join("")}</ul>${l.length > MONTRES ? `<button class="pilule" data-act="agenda-tout" data-f="agenda-tout" aria-expanded="${tout}">${tout ? "Replier" : `Voir les ${nb(l.length - MONTRES)} autres`}</button>` : ""}`;
  remplacer(el, `<div class="pan"><h3>À rappeler</h3>${a.maintenant.length ? `<ul>${a.maintenant.map(appel).join("")}</ul>` : `<p class="cap">Personne aujourd'hui. Note tes appels dans la fiche d'un voisin ou d'un producteur.</p>`}${bloc("Dans les 7 jours", a.semaine)}${bloc("Plus tard", a.plus)}${bloc("Sans date de rappel", a.sans)}</div>
<div class="pan"><h3>Un appel, plusieurs centrales</h3>${partages}</div>`);
}
/* Le bilan de la zone prend une seconde : seulement quand la vue est ouverte, et si une correction l'a changé. */
function calculer() {
  const v = app.dialogue.version(); if (!ouverte || !app.moteur || vu === v) return;
  vu = v; app.zone.bilan().then(r => { if (vu === v) { z = r; panne = false; dessiner(); } }, e => { console.error(e); if (vu === v) { vu = null; panne = true; dessiner(); } });
}
function changer() { if (!ouverte) return; dessiner(); clearTimeout(minuteur); minuteur = setTimeout(calculer, 250); }
function oublier() { z = vu = null; panne = tout = false; clearTimeout(minuteur); }      // on change de zone
return { changer, oublier, nombre, ouverte: () => ouverte, montrer(v) { ouverte = v; tout = false; dessiner(); calculer(); }, actions: { "agenda-tout": () => { tout = !tout; dessiner(); } } };
};
