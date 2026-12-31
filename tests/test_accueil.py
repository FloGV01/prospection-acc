"""L'accueil : « Mes projets » en haut, les autres centrales dessous, une seule recherche pour les deux."""
import json
import re
import subprocess

from prospection import config

APP = config.RACINE / "app"


def js(corps, **v):
    code = f"const A = require({json.dumps(str(APP / 'accueil.js'))}), v = JSON.parse(require('fs').readFileSync(0)); process.stdout.write(JSON.stringify((() => {{ {corps} }})()));"
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def autres(n=3, projets=None, **options):
    choix = ", ".join(f"{k}: {t}" for k, t in options.items())
    r = js(f"const r = A.autres(v.c, {{ projets: v.p, {choix} }}); return [r.liste.map(c => c.id), r.total, r.reste];", c=[{"id": f"c{i}", "suivie": i == 2, "verdict": "creuser" if i % 2 else "non"} for i in range(1, n + 1)], p=projets or {})
    return r


def test_une_centrale_en_projet_n_est_pas_montree_deux_fois():
    assert autres(projets={"P1": {"centrale": "c2", "archive": False}}) == [["c1", "c3"], 2, 0]


def test_un_projet_archive_rend_sa_centrale_a_la_liste():
    assert autres(projets={"P1": {"centrale": "c2", "archive": True}})[0] == ["c1", "c2", "c3"]
    assert autres(projets={"P1": {"centrale": "c2", "archive": True}, "P2": {"centrale": "c2", "archive": False}})[0] == ["c1", "c3"]


def test_huit_centrales_puis_un_bouton_dit_combien_il_en_reste():
    assert autres(20)[1:] == [20, 12] and len(autres(20)[0]) == 8
    assert len(autres(20, tout="true")[0]) == 20 and autres(20, tout="true")[2] == 0
    assert autres(9)[1:] == [9, 1] and autres(8)[2] == 0


def test_les_centrales_deja_travaillees_passent_devant():
    assert autres(4, dabord="c => c.suivie")[0] == ["c2", "c1", "c3", "c4"]
    assert autres(20, dabord="c => c.id === 'c19'")[0][0] == "c19"        # même loin dans le classement


def test_le_filtre_compte_ce_qu_il_montre():
    assert autres(4, filtre="A.FILTRES.creuser") == [["c1", "c3"], 2, 0]


def test_la_recherche_ignore_le_filtre_et_montre_tout():
    assert autres(20, filtre="() => false", trouve="() => true")[1:] == [20, 0]


def test_la_recherche_ignore_les_accents_et_les_majuscules():
    assert js("return [A.contient('ambeRIEU', null, 'Ambérieu-en-Bugey'), A.contient('é', 'E'), A.contient('lyon', 'Lagnieu', undefined)];") == [True, True, False]


def test_les_boutons_de_la_page_existent():
    """Le code vise ces éléments par leur nom : un oubli ferait planter l'accueil."""
    page, code = (APP / "index.html").read_text(), (APP / "app.js").read_text()
    pris = re.findall(r'\bid="([^"]+)"', page); assert len(pris) == len(set(pris))
    for cle in ("centrales", "projets", "rangs", "nb-centrales", "b-toutes", "reglages", "b-ajouter"):
        assert cle in pris, cle
    assert "b-idees" not in page + code and "Idées de centrales" not in page + code and '"b-projets"' not in page + code
    assert page.index('src="accueil.js"') < page.index('src="mesprojets.js"')
    assert page.index('id="maintenant"') < page.index('id="projets"') < page.index('id="centrales"')


def test_le_retour_de_la_carte_de_france_refait_la_liste():
    """Un projet créé sur la carte de France doit être là au retour : la liste n'est pas dessinée tant qu'elle est cachée."""
    code = (APP / "app.js").read_text()
    assert "lister()" in re.search(r"revenir: \(\) => \{([^}]*)\}", code).group(1)


def test_un_curseur_de_prix_ne_recalcule_les_projets_qu_a_l_arret():
    """Mesuré le 31/12/2026 : quatre projets recalculés à chaque image, 1 à 2 secondes par cran."""
    code = """
      const fs = require("fs"), vm = require("vm"); let n = 0, fin = null; const html = [];
      const el = { hidden: false, focus() {} };
      const ctx = { console, performance, Map, Object, JSON, Date,
        setTimeout: f => { fin = f; return 1; }, clearTimeout: () => { fin = null; },
        Outils: { $: s => s === "#accueil" ? { hidden: false } : el, remplacer: (_, h) => html.push(h), lire: (_, d) => d, garder() {} },
        Affinage: { calculer: () => ({ verdict: "creuser", euros: { prod: [0, ++n, 0] }, total_kwh: 1 }) },
        Projets: { vue: a => a, plan: b => b, ecart: () => null, defaire: () => ({}) }, Suivi: { avancement: () => null },
        Calculs: { titre: () => "C", nom: () => "C" }, Accueil: { contient: () => true },
        Classeur: { liste: (p, info) => Object.keys(p).map(k => info(k).gain).join() } };
      vm.runInNewContext(fs.readFileSync(process.argv[1], "utf8") + ";globalThis.M = MesProjets;", ctx);
      const app = { prix: 1, moteur: {}, affinages: {}, centrales: [{ id: "c", commune: "X" }], zoneOuverte: "z", zonesEtudiees: [], suivis: {}, boucle: () => null,
        projets: { P1: { zone: "z", centrale: "c" } }, corrections: { etat: () => "ok", tout: () => ({}) } };
      const m = ctx.M(app); m.dessiner();
      for (let i = 2; i < 6; i++) { app.prix = i; m.patienter(); m.dessiner(); }
      const pendant = n; fin(); console.log(JSON.stringify([pendant, n, html[4], html.at(-1)]));
    """
    sortie = subprocess.run(["node", "-e", code, str(APP / "mesprojets.js")], capture_output=True, text=True, check=True).stdout
    assert json.loads(sortie) == [1, 2, "1", "2"]
