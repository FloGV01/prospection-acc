"""Les cinq règles de prix validées par Florent le 25/12/2026 (docs/prix-2026-12.md)."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
PRIX = config.charger()["prix"]


def js(expression, **valeurs):
    code = (f"const P = require({json.dumps(str(APP / 'prix.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify({expression} ?? null))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def centrale(kw=250, prix=(88, 100, 114)):
    return {"id": "c", "kw": kw, "plancher": {"prix": prix and list(prix), "complement": kw > 500, "origine": "barème", "source": "S21"}}


# Règle 1 : un plafond par taille de voisin, corrigé par sa vraie facture

CONTRAT = {"paye": [60, 80, 115], "taxe": [5.5, 26.35, 26.35]}


def test_plafond_contrat_probable_plus_la_taxe_evitee():
    assert js("P.plafond(v.c, v.p, v.k)", c=centrale(5000), p=PRIX, k=CONTRAT) == [60, 80, 115]
    assert js("P.plafond(v.c, v.p, v.k)", c=centrale(999), p=PRIX, k=CONTRAT) == pytest.approx([65.5, 106.35, 141.35])
    assert js("P.plafond(v.c, v.p, v.k)", c=centrale(1000), p=PRIX, k=CONTRAT) == [60, 80, 115]      # la taxe n'est évitée que sous 1 MW


def test_la_vraie_facture_remplace_le_prix_suppose_pas_la_taxe():
    assert js("P.plafond(v.c, v.p, v.k, 90)", c=centrale(5000), p=PRIX, k=CONTRAT) == [90, 90, 90]
    assert js("P.plafond(v.c, v.p, v.k, 90)", c=centrale(250), p=PRIX, k=CONTRAT) == pytest.approx([95.5, 116.35, 116.35])


# Règle 2 : le plancher de la centrale

def test_plancher():
    assert js("P.plancher(v.c, v.p)", c=centrale(), p=PRIX) == [88, 100, 114]
    assert js("P.plancher(v.c, v.p, 95)", c=centrale(), p=PRIX) == [95, 95, 95]
    assert js("P.plancher(v.c, v.p)", c=centrale(prix=None), p=PRIX) is None


def test_complement_garde_le_producteur_ne_perd_que_le_prix_de_marche():
    assert js("P.plancher(v.c, v.p, undefined, true)", c=centrale(3000), p=PRIX) == PRIX["marche"]
    assert js("P.plancher(v.c, v.p, 95, true)", c=centrale(3000), p=PRIX) == PRIX["marche"]
    assert js("P.plancher(v.c, v.p, undefined, true)", c=centrale(300), p=PRIX) == [88, 100, 114]


# Règles 3 et 4 : 10 % au moins pour le voisin, le reste à moitié

def test_prix_propose():
    p = js("P.proposer([100, 120, 130], [80, 88, 90], v.p)", p=PRIX)
    assert p == pytest.approx(88 + (108 - 88) / 2) and p <= 120 * .9


@pytest.mark.parametrize("part, attendu", [(0, 88), (1, 108), (.25, 93)])
def test_partage_de_la_marge_reglable(part, attendu):
    assert js("P.proposer([100, 120, 130], [80, 88, 90], v.p)", p=PRIX | {"part_producteur": part}) == pytest.approx(attendu)


def test_voisin_qui_gagnerait_moins_de_dix_pour_cent_non_recrute():
    assert js("P.proposer([90, 100, 110], [90, 90, 95], v.p)", p=PRIX) is None        # 100 × 0,9 = 90 : rien à partager
    assert js("P.proposer([90, 100, 110], [80, 89, 95], v.p)", p=PRIX) == pytest.approx(89.5)
    assert js("P.proposer([90, 100, 110], [80, 95, 99], v.p)", p=PRIX | {"gain_voisin": 0}) == pytest.approx(97.5)


def test_prix_commun_impose():
    assert js("P.proposer([90, 100, 110], [80, 95, 99], v.p, 85)", p=PRIX) == 85
    assert js("P.proposer([90, 100, 110], [80, 95, 99], v.p, 91)", p=PRIX) is None
    assert js("P.proposer([90, 100, 110], null, v.p, 85)", p=PRIX) == 85


def test_sans_plancher_pas_de_prix():
    assert js("P.proposer([90, 100, 110], null, v.p)", p=PRIX) is None


# Euros

VOISINS = [{"cle": "a", "prix": 100, "prix_haut": 108, "haut": [110, 120, 140]}, {"cle": "b", "etat": "accord", "prix": 90, "prix_haut": 90, "haut": [80, 100, 105]}]
ECO = {"duree": 1, "part": .5, "prix": 1, "renonce": 88, "gestion": 3000, "reseau": 100}


def test_euros():
    e = js("P.euros(v.v, { a: 50000, b: 10000 }, [80, 88, 95], v.e)", v=VOISINS, e=ECO)
    assert e["prod"] == pytest.approx([50 * 12 / 2 + 10 * 2 - 3000 - 100] * 2 + [50 * 20 + 10 * 2 - 3000 - 100])        # « b » a dit oui : en entier, à son prix
    assert e["conso"] == pytest.approx([50 * 10 - 10 * 10, 50 * 20 + 10 * 10, 50 * 40 + 10 * 15])


def test_euros_inconnus_plutot_que_faux():
    assert js("P.euros(v.v, { a: 1, b: 1 }, null, v.e)", v=VOISINS, e=ECO)["prod"] is None
    assert js("P.euros(v.v, { a: 1, b: 1 }, null, v.e)", v=[v | {"prix": None} for v in VOISINS], e=ECO) == {"prod": None, "conso": None}


# Règle 5 : au-dessus de 500 kW, deux cas

@pytest.mark.parametrize("kw, dit, attendu", [(500, None, ["seul"]), (501, None, ["perdu", "garde"]), (501, 1, ["garde"]), (501, 0, ["perdu"]), (100, 1, ["seul"])])
def test_cas_a_montrer(kw, dit, attendu):
    assert js("P.cas(v.c, v.d ?? undefined)", c=centrale(kw), d=dit) == attendu


@pytest.mark.parametrize("prods, mot", [
    ([[5, 5, 9]], "interessant"), ([[0, 0, 4]], "creuser"), ([[-5, -5, 0]], "non"), ([None], "creuser"),
    ([[5, 5, 9], [20, 20, 30]], "interessant"), ([[-5, -5, -1], [20, 20, 30]], "creuser"), ([[-5, -5, 3], [-5, -5, 1]], "creuser"),
    ([[-5, -5, -1], [-5, -5, -1]], "non"), ([[-5, -5, -1], [-5, -5, 1]], "creuser")])
def test_verdict(prods, mot):
    assert js("P.juger(v.p.map(prod => ({ euros: { prod } })))", p=prods) == mot


# Participer coûte un peu de gestion au voisin (CRE, délibération 2026-105)

@pytest.mark.parametrize("kwh, attendu", [(20_000, 5), (49_000, 5), (51_000, 66), (760_000, 66), (770_000, 132), (30_000_000, 132)])
def test_gestion_selon_la_puissance_estimee(kwh, attendu):
    assert js("P.gestion(v.k, v.p)", k=kwh, p=PRIX) == attendu


def test_gestion_retiree_au_voisin_seulement():
    f = "P.euros(v.v, { a: 50000, b: 10000 }, [80, 88, 95], v.e)"
    sans, avec = js(f, v=VOISINS, e=ECO), js(f, v=[x | {"gestion": g} for x, g in zip(VOISINS, (132, 5))], e=ECO)
    assert avec["prod"] == sans["prod"] and avec["conso"] == pytest.approx([x - 137 for x in sans["conso"]])


# L'avantage de taxe sous 1 MW : évité aujourd'hui, remis par l'article 68 de la loi de finances 2027 promulguée le 30/12/2026

def test_le_reglage_de_taxe_se_pose_et_se_retire():
    due = js("P.avecTaxe(v.p, v.p, true)", p=PRIX)
    assert due["accise_max_kw"] == 0 and {k: v for k, v in due.items() if k != "accise_max_kw"} == {k: v for k, v in PRIX.items() if k != "accise_max_kw"}
    assert js("P.avecTaxe(v.d, v.p, false)", d=due, p=PRIX) == PRIX, "le seuil de départ revient"
    assert js("[P.taxeDue(v.p, v.p), P.taxeDue(v.d, v.p)]", p=PRIX, d=due) == [False, True]


def test_la_taxe_due_ne_change_que_les_centrales_de_moins_de_1_mw():
    due = PRIX | {"accise_max_kw": 0}
    assert js("P.plafond(v.c, v.d, v.k)", c=centrale(250), d=due, k=CONTRAT) == [60, 80, 115]
    assert js("[250, 999, 1000, 4250].map(kw => P.concernee({ kw }, v.p))", p=PRIX) == [True, True, False, False]


def test_au_depart_la_taxe_est_comptee_comme_payee():
    """Choix de Florent, 26/12/2026 : ne pas promettre un avantage que la loi de finances 2027 retire."""
    assert PRIX["accise_due"] is True and PRIX["accise_max_kw"] == 1000, "le seuil légal reste connu, pour montrer l'autre cas"
    depart = js("P.depart(v.p)", p=PRIX)
    assert depart["accise_max_kw"] == 0 and js("P.taxeDue(v.d, v.p)", d=depart, p=PRIX) is True
    assert js("P.depart(v.p)", p=PRIX | {"accise_due": False})["accise_max_kw"] == 1000
    app = (APP / "app.js").read_text()
    assert "prixGardes(lire(\"prospection-prix\", null), depart)" in app and "prixAGarder(prix, depart)" in app and "structuredClone(depart)" in app


def test_un_gain_arrondi_au_minimum_suffit():
    """L'optimum vise le minimum pile : un prix arrondi le met un centime dessous."""
    assert js("[P.juger([{ euros: { prod: [999.97, 999.97, 999.97] } }], 1000), P.juger([{ euros: { prod: [999.4, 999.4, 999.4] } }], 1000)]") == ["interessant", "non"]


def test_le_seuil_de_1_mw_se_lit_en_puissance_crete():
    """CIBS, L. 312-87 : la puissance crête du site de production, pas son raccordement."""
    assert js("[P.petites({ kw: 900, kwc: 1100 }, 1000), P.petites({ kw: 1200, kwc: 990 }, 1000), P.petites({ kw: 900 }, 1000)]") == [0, 1, 1]
    assert js("P.petites({ kw: 1800, producteurs: [{ kw: 900, kwc: 1100, poids: 1 }, { kw: 900, kwc: 950, poids: 3 }] }, 1000)") == .75


def test_les_prix_regles_d_avant_reviennent():
    """Ce qui est gardé dans le navigateur se compare mot pour mot : une clé de plus dans la base, et les réglages seraient perdus."""
    r = js("[Object.keys(P.depart(v.p)), Object.keys(v.p)]", p=PRIX)
    assert r[0] == r[1]
    assert "accise_seuil_kw: base.accise_max_kw" in (APP / "app.js").read_text(), "le seuil se donne au calcul, sans être gardé"
