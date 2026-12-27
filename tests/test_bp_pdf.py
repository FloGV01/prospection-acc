"""Le business plan en PDF, à laisser au producteur : plusieurs pages, sans le nom d'aucun voisin. Chiffres inventés."""
import base64
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
LISTE = config.charger()["bp"]["reglages"]
CENTRALE = {"nom": "Toit d'Été", "commune": "Blyes", "kw": 250, "kwh_an": 300_000, "origine_production": "registre", "localisation": "nom retrouvé", "plancher": {}}


def js(corps, **v):
    code = (f"const B = require({json.dumps(str(APP / 'bp.js'))}), D = require({json.dumps(str(APP / 'bp-pdf.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            """const vue = (plus = {}, change = {}) => { const corr = v.corr || {}, hyp = B.lire(v.l, corr, 'x'), d = { ...B.exemple(), debut: '2027-07', ...change }; d.voisins = d.voisins.slice(0, v.n || 12).map((x, i) => ({ ...x, nom: 'SECRET ' + i, ...v.voisin }));
              return { etude: B.etudier(d, hyp, v.l), entrees: { ...d, production_kwh: 900000 }, liste: v.l, hyp, corrections: corr, id: 'x', avis: {}, exemple: false, ...plus }; };"""
            "const lire = (p, c = v.c) => Buffer.from(D.pdf(c, p, '2026-12-27', null)).toString('base64');"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"l": LISTE, "c": CENTRALE} | v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def textes(b64):
    brut = base64.b64decode(b64)
    mots = re.findall(r"\(((?:\\.|[^\\()])*)\) Tj", brut.decode("cp1252"))
    return re.sub(" +", " ", " ".join(re.sub(r"\\([()\\])", r"\1", m) for m in mots).replace("\xa0", " ")).replace("€ /", "€/")


def test_les_trois_parties():
    t = textes(js("return lire(vue());"))
    for mot in ("Business plan du 27/12/2026", "Toit d'Été", "Blyes", "Gain cumulé", "Le prix vendu aux voisins", "Ce qui entre dans le calcul", "Année par année", "Ce qui change le plus", "Ce qui peut arriver", "Page 1 sur 3", "Page 3 sur 3"):
        assert mot in t, mot
    assert "Page 4" not in t and "ni offre ni engagement" in t


def test_les_chiffres_sont_ceux_de_l_ecran():
    r = js("const p = vue(), K = require(v.k); return { t: lire(p), an: p.etude.annees.map(a => [a.annee, K.euro(a.gain), K.euro(a.cumul[1])]), gain: K.euro(p.etude.gain_an[1]), van: K.euro(p.etude.van.dix[1]) };", k=str(APP / "calculs.js"))
    t, net = textes(r["t"]), lambda s: re.sub(r"[\s\u202f\u00a0]+", " ", s).replace("−", "-").strip()
    for annee, gain, cumul in r["an"]:
        assert re.search(rf"{annee} .{{0,60}}{re.escape(net(gain))} {re.escape(net(cumul))}", t), annee
    assert net(r["gain"]) in t and net(r["van"]) in t


def test_l_axe_ne_dit_pas_moins_zero():
    for exemple in ("true", "false"):
        assert not re.search(r"-0 €", textes(js(f"return lire(vue({{ exemple: {exemple} }}, {{ debut: 2027 }}));")))


def test_aucun_voisin_nomme():
    t = textes(js("return lire(vue());"))
    assert "SECRET" not in t and "Le plus gros voisin part l'année 2" in t


@pytest.mark.parametrize("n, montre", [(1, False), (2, False), (3, True)])
def test_peu_de_voisins_ne_trahit_pas_leur_prix(n, montre):
    """Avec un ou deux voisins, une moyenne dit presque ce que chacun paie aujourd'hui."""
    t = textes(js("return lire(vue());", n=n))
    assert ("Économie d'un voisin" in t) == montre and ("n'y gagnent plus au-dessus" in t) == montre and ("Ils paient aujourd'hui" in t) == montre
    assert "Énergie vendue" in t


@pytest.mark.parametrize("n", [1, 2])
def test_le_prix_paye_ne_change_rien_au_document(n):
    """Deux prix payés différents, mêmes départs : le producteur ne doit voir aucune différence."""
    a, b = (textes(js("return lire(vue());", n=n, voisin={"paye": p, "fin": "2036-12-31"})) for p in (98, 101))
    assert a == b and "Ce qui change le plus" not in a and "Ce qui peut arriver" not in a and "laisserait deviner" in a


def test_le_depart_d_un_voisin_seul_n_est_pas_date():
    t = textes(js("return lire(vue());", n=1, voisin={"paye": 88, "fin": "2036-12-31"}))
    assert "l'opération s'arrête avant la fin" in t and not re.search(r"Dès 20\d\d", t)


@pytest.mark.parametrize("parts, montre", [([500, 0, 0], False), ([900, 50, 50], False), ([600, 200, 200], True)])
def test_un_seul_gros_site_ne_se_devine_pas(parts, montre):
    """La règle du secret statistique : trois sites servis au moins, aucun à 85 % ou plus."""
    t = textes(js("const d = { partage: cles => Object.fromEntries(cles.map(k => [k, v.parts[+k.slice(1)] * 1000])) }; return lire(vue({}, d));", n=3, parts=parts, voisin={"gestion": 0}))
    assert ("Ils paient aujourd'hui" in t) == montre and ("Économie d'un voisin" in t) == montre


def test_la_moyenne_dit_sur_combien_d_annees():
    t = textes(js("return lire(vue());"))
    assert "par an, en moyenne sur 10 ans" in t


def test_un_demarrage_suppose_se_dit():
    assert "supposé, dans six mois" in textes(js("return lire(vue({ su: {} }));")) and "date prévue" in textes(js("return lire(vue({ su: { debut: '2027-07-01' } }));"))


def test_la_taxe_evitee_se_dit_a_part():
    sans, avec = (textes(js("return lire(vue());", voisin={"accise": a})) for a in (0, 26))
    assert "leurs factures" in sans and "taxe évitée comprise" not in sans and "factures, taxe évitée comprise" in avec
    assert re.search(r"Un voisin gagne [\d ]+ € de moins par an", avec)


def test_une_centrale_au_nom_incertain():
    for c in ({"nom": None}, {"nom": None, "exploitant": {"nom": "SOCIETE X", "preuve": "cadastre"}}):
        t = textes(js("return lire(vue());", c=CENTRALE | c))
        assert "Votre centrale de Blyes" in t and "Sans nom" not in t and "probable)" not in t and "SOCIETE X" not in t


def test_chaque_valeur_dit_son_origine():
    t = textes(js("return lire(vue());", corr={"x": {"montage": 4321}}))
    assert "900 MWh par an" in t and "mesurée" in t and "votre contrat" in t and "devis" in t
    assert re.search(r"Montage de l'opération 4 321 € retenu par Green'01", t)
    assert re.search(r"Impayés 1 % des ventes de 0,3 à 2 hypothèse", t) and "source officielle ou étude" in t and "prix de vendeur" in t
    for r in LISTE:
        assert r["nom"].split(" (")[0].split(",")[0][:24] in t, r["cle"]


def test_l_exemple_le_dit_sur_chaque_page():
    r = js("const p = vue({ exemple: true, entrees: null }); return [lire(p), D.fichier(v.c, '2026-12-27', true), D.fichier(v.c, '2026-12-27')];")
    t = textes(r[0])
    assert "Centrale, voisins et prix inventés" in t and t.count("Exemple, chiffres inventés") >= 3 and "Toit d'Été" not in t and "Blyes" not in t
    assert r[1] == "business-plan-exemple-2026-12-27.pdf" and r[2] == "business-plan-toit-d-ete-2026-12-27.pdf"


def test_une_perte_se_dit():
    t = textes(js("return lire(vue());", voisin={"prix": 57}))
    assert "votre centrale perd environ" in t and "de plus par an" not in t
    assert "Aucun prix ne convient à la fois" in textes(js("return lire(vue({}, { vente: 300 }));"))


def test_sans_prix_possible():
    t = textes(js("return lire(vue());", corr={"tous": {"impayes": 100}}))
    assert "Pas de prix possible" in t and "null" not in t and "NaN" not in t


def test_le_depart_des_voisins_est_dit():
    r = js("const p = vue(); return [lire(p), p.etude.voisins.filter(x => x.part).length];", voisin={"paye": 86, "gestion": 66})
    assert r[1] == 12 and "l'opération s'arrête" in textes(r[0])


def test_ce_qui_reste_a_confirmer():
    t = textes(js("return lire(vue({ avis: { complement: true, taxe: true } }));"))
    assert "prime des heures négatives" in t.lower() and "pas encore promulguée" in t and "TVA" in t


@pytest.mark.parametrize("n", [1, 12])
@pytest.mark.parametrize("corr", [{}, {"tous": {"montage": 900_000, "impot": 25}}, {"tous": {"impayes": 100}}])
def test_tout_tient_dans_les_pages(n, corr):
    long = CENTRALE | {"nom": "Centrale photovoltaïque du parc industriel de la plaine de l'Ain, bâtiment logistique numéro 12 nord et extension"}
    pages = js("""const vus = []; D.pdf(v.c, vue({ avis: { complement: true, taxe: true } }), '2026-12-27', null, (t, x, y, l) => vus.push([t, x, x + l, y])); return vus;""", c=long, n=n, corr=corr)
    assert len(pages) > 80
    for t, x0, x1, y in pages:
        assert x0 >= 30 and x1 <= 595.3 - 30 and 20 <= y <= 822 and (y <= 786 or y in (810, 821)), (t, x0, x1, y)


def test_aucun_texte_n_en_recouvre_un_autre():
    poses = js("const vus = []; D.pdf(v.c, vue({ avis: { complement: true, taxe: true } }), '2026-12-27', null, (t, x, y, l, page) => vus.push([page, t, x, x + l, y])); return vus;")
    lignes = {}
    for page, t, x0, x1, y in poses:
        lignes.setdefault((page, round(y, 1)), []).append((x0, x1, t))
    for cle, l in lignes.items():
        l.sort()
        for (a0, a1, t), (b0, b1, u) in zip(l, l[1:]):
            assert a1 <= b0 + .5, (cle, t, u)
