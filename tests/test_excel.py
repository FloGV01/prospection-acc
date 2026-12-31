"""L'Excel du plan complet : de vraies formules, recalculées ici par tableur.py. Chiffres inventés."""
import base64
import io
import json
import subprocess
import zipfile

import openpyxl
import pytest
import tableur

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()


def fabriquer(neuve, corr=None, d="{}"):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), F = require({json.dumps(str(APP / 'finance.js'))}), X = require({json.dumps(str(APP / 'bp-excel.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            f"const d = {{ ...F.exemple(v.neuve), ...{d} }}, l = [...v.bp, ...F.liste(v.fin, d)], hyp = B.lire(l, {{ x: v.c }}, 'x');"
            "const e = F.etudier(d, hyp, l, v.fin), f = F.effets(d, hyp, l, v.fin); process.stdout.write(Buffer.from(X.classeur({ nom: 'Centrale <essai> & co', d, hyp, liste: l, cfg: v.fin, etude: e, effets: f, corrections: v.c, date: '2026-12-29', exemple: true })).toString('base64'));")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"neuve": neuve, "c": corr or {}, "fin": CFG["finance"], "bp": CFG["bp"]["reglages"]}), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return base64.b64decode(r.stdout)


CAS = [(True, None, "{}"), (False, {"commission": 8, "turpe_marche": 10}, "{}"),
       (False, {"duree": 25}, "{ garde: true, complement: true, debut: '2027-07', fin: '2033-03-15', age: 14 }"), (True, {"duree": 12}, "{ voisins: [], partage: () => ({}) }"), (True, {"invest": 400, "tarif_neuf": 110}, "{}")]      # la dernière se rembourse


def lire(octets, **o):
    return openpyxl.load_workbook(io.BytesIO(octets), **o)


@pytest.mark.parametrize("neuve,corr,d", CAS)
def test_le_fichier_est_bien_forme(neuve, corr, d):
    o = fabriquer(neuve, corr, d)
    assert zipfile.ZipFile(io.BytesIO(o)).testzip() is None
    w = lire(o)
    assert w.sheetnames == ["Synthèse", "Hypothèses", "Voisins", "Exploitation", "Frais", *(["Investissement"] if neuve else []), "Sans opération", "Avec opération", "Risques"]
    formules = sum(isinstance(c.value, str) and c.value.startswith("=") for f in w for r in f.iter_rows() for c in r)
    assert formules > 400
    textes = [c.value for f in w for r in f.iter_rows() for c in r if isinstance(c.value, str)]
    assert not any("—" in t or "undefined" in t or "NaN" in t for t in textes)
    assert any("inventés" in t for t in textes)


@pytest.mark.parametrize("neuve,corr,d", CAS)
def test_les_formules_retrouvent_les_chiffres_de_l_app(neuve, corr, d):
    o = fabriquer(neuve, corr, d)
    attendu, vu = lire(o, data_only=True), tableur.recalculer(io.BytesIO(o))
    assert len(vu) > 400
    for (feuille, case), b in vu.items():
        a = attendu[feuille][case].value
        if isinstance(a, (int, float)):
            assert isinstance(b, (int, float)) and b == pytest.approx(a, abs=1e-4, rel=1e-6), (feuille, case, a, b)
        else:
            assert (a or "") == b, (feuille, case, a, b)


def test_changer_des_cases_bleues_change_tout():
    """Le même changement, fait dans le tableur et dans l'app, donne la même synthèse."""
    neuf = {"Construction, hors raccordement": 1000, "Hausse des charges": 3, "Énergie comptée pour un voisin pas encore d'accord": 75, "Impayés": 2}
    w = lire(fabriquer(True))
    for nom, case in w["Hypothèses"].iter_rows(min_col=1, max_col=2):
        if nom.value in neuf:
            case.value = neuf.pop(nom.value)
    assert not neuf
    s = io.BytesIO()
    w.save(s)
    vu, voulu = tableur.recalculer(s), lire(fabriquer(True, {"invest": 1000, "inflation": 3, "part": 75, "impayes": 2}), data_only=True)["Synthèse"]
    lus = {c: v for (f, c), v in vu.items() if f == "Synthèse"}
    assert len(lus) > 18
    for c, v in lus.items():
        assert v == (pytest.approx(voulu[c].value, abs=1e-3, rel=1e-6) if isinstance(voulu[c].value, (int, float)) else voulu[c].value), c


def changer(neuve, **neuf):
    """La synthèse avant et après un changement de cases dans Hypothèses."""
    w, s = lire(fabriquer(neuve)), io.BytesIO()
    for nom, case in w["Hypothèses"].iter_rows(min_col=1, max_col=2):
        if nom.value in neuf:
            case.value = neuf.pop(nom.value)
    assert not neuf
    w.save(s)
    return ({c: v for (f, c), v in tableur.recalculer(x).items() if f == "Synthèse"} for x in (io.BytesIO(fabriquer(neuve)), s))


def test_une_case_de_l_app_ne_fausse_pas_le_bonus():
    """« Les changer ici n'aurait aucun effet » : la durée du contrat déplaçait la moyenne sans déplacer l'énergie."""
    for neuve in (True, False):
        avant, apres = changer(neuve, **{"Durée du contrat": 10})
        assert avant == apres


def test_une_part_a_zero_ne_casse_pas_le_prix_minimum():
    _, apres = changer(False, **{"Énergie comptée pour un voisin pas encore d'accord": 0})
    assert "Aucun" in apres.values()


@pytest.mark.parametrize("neuve", [True, False])
def test_ni_pret_ni_apport_dans_le_fichier(neuve):
    textes = " ".join(c.value for f in lire(fabriquer(neuve)) for r in f.iter_rows() for c in r if isinstance(c.value, str)).lower()
    for mot in ("prêt ", "prêt,", "apport", "dscr", "emprunt", "valeur comptable", "intérêts", "au propriétaire"):
        assert mot not in textes, mot


def test_ce_qui_est_suppose_n_est_pas_dit_connu():
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), B = R('bp'), F = R('finance'), X = R('bp-excel'), v = JSON.parse(require('fs').readFileSync(0));"
            "const d = { ...F.exemple(false), estimes: ['debut', 'vente', 'fin'], vente: 0, fin: '2027-01-01' }, l = [...v.bp, ...F.liste(v.fin, d)], hyp = B.lire(l, {}, 'x');"
            "process.stdout.write(Buffer.from(X.classeur({ nom: 'Essai', d, hyp, liste: l, cfg: v.fin, etude: F.etudier(d, hyp, l, v.fin), effets: F.effets(d, hyp, l, v.fin), date: '2026-12-29', exemple: false })).toString('base64'));")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"fin": CFG["finance"], "bp": CFG["bp"]["reglages"]}), capture_output=True, text=True, timeout=60, check=True)
    lignes = {x[0].value: [c.value for c in x] for x in lire(base64.b64decode(r.stdout))["Hypothèses"].iter_rows()}
    for nom in ("Démarrage de l'étude, année", "Prix de vente actuel", "Fin de son contrat de vente"):
        assert lignes[nom][5] == "Estimé", nom
    assert "marché" in lignes["Prix de vente actuel"][6]


def test_le_calculateur_des_tests_sait_se_tromper():
    """Une formule abîmée doit se voir : sinon les deux tests du dessus ne prouvent rien."""
    w = lire(fabriquer(True))
    f = w["Avec opération"]
    ligne = next(r[0].row for r in f.iter_rows(max_col=1) if r[0].value == "Total des charges")
    f.cell(ligne, 6).value = f.cell(ligne, 6).value.replace("SUM(", "0*SUM(")
    s = io.BytesIO()
    w.save(s)
    attendu, vu = lire(fabriquer(True), data_only=True)["Synthèse"], tableur.recalculer(s)
    assert any(isinstance(v, (int, float)) and abs(v - attendu[c].value) > 100 for (f, c), v in vu.items() if f == "Synthèse")


def test_l_excel_dit_les_trois_scenarios():
    w = lire(fabriquer(False), data_only=True)
    s, k = ([[c.value for c in r] for r in w[n].iter_rows()] for n in ("Synthèse", "Risques"))
    bonus = [r for r in s if str(r[0]).startswith("Bonus par an")][0]
    trois = next(r for r in k if str(r[0]).startswith("Bonus par an, sur 3 ans"))
    assert ["", "Sans ACC", "Normal", "Optimiste"] in [[x or "" for x in r[:4]] for r in k]
    assert bonus[1] == pytest.approx(trois[2]) and trois[1] == "Sans objet" and trois[3] != trois[2]
    noms = [r[0] for r in s if r[0]]
    assert not any("TRI" in str(n) or "Investissement" in str(n) or "Coût" in str(n) for n in noms)      # déjà construite : aucune mise au départ
