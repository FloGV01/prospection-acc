"""Lot 4 : des calculs faux dans des cas particuliers. Chiffres inventés."""
import pytest

from test_affinage import CENTRALE, CHERS, PAR, js as affiner, brut as brut_affinage  # noqa: F401
from test_boucle import UN, brut, centrale, js as boucler, PRIX, SEUILS, VOISINS  # noqa: F401
from test_bp import LISTE, ZERO, dossier, etudier, voisin


def test_deux_centrales_jumelles_ne_se_confondent_pas(brut):
    """Même lieu, même production, noms différents : la seconde boucle reprenait le partage de la première, et plantait."""
    a, b = centrale("j1", "Jumelle 1", 150_000, 95, production=1), centrale("j2", "Jumelle 2", 150_000, 95, production=1)
    r = boucler(brut, "const f = x => A.calculer(M, v.c, v.par, {}, { boucle: { producteurs: [v.c, x], reglages: {}, voisins: v.voisins, centre: { x: 0, y: 0 }, rayon: 1 } }, v.prix, true, {}); return [f(v.a), f(v.b)].map(e => e.producteurs.map(p => [p.id, p.total_kwh]));",
                c=UN, a=a, b=b, par={x["cle"]: x for x in VOISINS}, voisins=[["a", 300], ["b", 500], ["c", 900]], prix=PRIX, seuils=SEUILS)
    assert [p[0] for p in r[0]] == ["c1", "j1"] and [p[0] for p in r[1]] == ["c1", "j2"]
    assert [p[1] for p in r[0]] == pytest.approx([p[1] for p in r[1]])


def test_la_courbe_suit_la_consommation_corrigee(brut_affinage):
    """La courbe type dépend de la taille du site : corriger ses kWh la change aussi, sauf s'ils ne changent pas."""
    def forme(kwh, depart="PRO5510"):
        par = PAR | {"b": PAR["b"] | {"naf2": "55", "kwh_an": 20_000, "forme": depart, "confiance": "D"}}
        e = affiner("return A.calculer(M, v.c, v.par, { b: { kwh_an: v.k } }, {}, v.prix);", brut_affinage, c=CENTRALE, par=par, prix=CHERS, k=kwh)
        return next(r for r in e["rangs"] + e["hors"] if r["cle"] == "b")["forme"]
    assert forme(400_000) == "NAF55" and forme(20_000) == "PRO5510" and forme(21_000) == "PRO5510"
    assert forme(21_000, "RES") == "RES"      # plusieurs sites à l'adresse : la préparation en sait plus que l'app


def test_un_seul_voisin_suffit():
    """Le tri par « prix moins ancien contrat » mettait les plus gros en dernier quand l'ancien contrat était haut, même si le producteur touche le marché."""
    d = dossier([voisin("petit", 1_000, 95), voisin("moyen", 5_000, 95), voisin("grand", 300_000, 95)], vente=140, fin="2027-01-01", frais_an=2000)
    marche = {"marche_2027": 50, "marche_2028": 50, "marche_2029": 50, "marche_2030": 50, "capture_2027": 100, "capture_2030": 100}
    assert etudier(d, {"tous": {r["cle"]: (ZERO | marche)[r["cle"]] for r in LISTE}})["minimum"] == 1
