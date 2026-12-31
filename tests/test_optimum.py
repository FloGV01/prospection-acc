"""L'optimum : le groupe de voisins, un prix pour chacun et la clé de répartition."""
import json
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
CFG = config.charger()
PRIX = CFG["prix"]
SEUILS = CFG["optimum"]
CAL = Calendrier(2025)
MATIN, SOIR = np.zeros((12, 3, 96)), np.zeros((12, 3, 96))
MATIN[:, :, :50], SOIR[:, :, 50:] = 1, 1
FORMES = {"PLAT": np.ones((12, 3, 96)), "NAF10": np.ones((12, 3, 96)), "MATIN": MATIN, "SOIR": SOIR}
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("optimum") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [SOLEIL])))
    return f


def js(corps, brut, **valeurs):
    code = (f"const A = require({json.dumps(str(APP / 'affinage.js'))}), O = require({json.dumps(str(APP / 'optimum.js'))}), P = require({json.dumps(str(APP / 'prix.js'))});"
            f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh, paye, forme="PLAT", **champs):
    return {"cle": cle, "nom": cle.upper(), "mention_nom": "confirmée", "adresse": "RUE X", "naf2": "10", "secteur": "INDUSTRIE", "kwh_an": kwh,
            "forme": forme, "confiance": "D", "candidats": [], "lieux": [], "paye": paye} | champs


def lancer(brut, voisins, seuils=SEUILS, affinage=None, vente=60, kwh=1_000_000, corps="return r;", complement=False, **centrale):
    c = {"id": "c1", "nom": "Toit", "commune": "Blyes", "kw": 1500, "contrat": "S21 probable", "production": 0, "kwh_an": kwh,
         "plancher": {"prix": [vente] * 3, "origine": "barème", "source": "S21", "complement": complement} if vente else {"prix": None, "source": "", "complement": False},
         "voisins": [[v["cle"], 300] for v in voisins]} | centrale
    faits = {v["cle"]: {"paye": v["paye"]} for v in voisins}
    return js("const calc = aff => A.calculer(M, v.c, v.par, v.faits, aff, P.depart(v.prix)); const e = calc(v.aff), r = O.chercher(M, v.c, e, P.depart(v.prix), v.s);" + corps,
              brut, c=c, par={v["cle"]: v for v in voisins}, faits=faits, aff=affinage or {}, prix=PRIX, s=seuils)


# ---------- Les clés, dans le moteur ----------

def cle(brut, corps):
    return js("const c = { id: 'x', production: 0, kwh_an: 100000 }, l = [{ cle: 'a', forme: 'PLAT', kwh_an: 300000 }, { cle: 'b', forme: 'PLAT', kwh_an: 100000 }], s = [{ cle: 'a', forme: 'MATIN', kwh_an: 100000 }, { cle: 'b', forme: 'SOIR', kwh_an: 100000 }];" + corps, brut)


def test_une_part_fixe_a_la_main(brut):
    """Production deux fois plus forte que les besoins de « b » : une part de 1 lui donne min(besoin, production), rien à « a »."""
    seul, r = cle(brut, "return [M.partage(c, [l[1]]), M.fixe(c, l, { b: 1 })];")
    assert r["par"]["a"] == 0 and r["par"]["b"] == pytest.approx(seul["total_kwh"])


def test_le_non_consomme_retourne_au_producteur(brut):
    """Un voisin le matin, l'autre l'après-midi : la moitié promise à l'absent est perdue pour le partage ; par quart d'heure, non."""
    p, fixe, prevue = cle(brut, "return [M.partage(c, s), M.fixe(c, s, { a: .5, b: .5 }), M.prevue(c, s)].map(r => r.total_kwh);")
    assert fixe < p * .8 and prevue == pytest.approx(p)


def test_la_priorite_sert_le_premier_d_abord(brut):
    p, r, doux = cle(brut, "return [M.partage(c, l), M.prevue(c, l), M.prevue(c, l, .5)];")
    assert r["par"]["a"] > doux["par"]["a"] > p["par"]["a"] and r["par"]["b"] < doux["par"]["b"] < p["par"]["b"] and r["total_kwh"] <= p["total_kwh"] + 1


def test_le_soleil_imprevu_fait_perdre_de_l_energie(tmp_path):
    """Un jour sur deux sans nuage, l'autre à moitié : promise sur le soleil moyen, la part dépasse ou manque le besoin."""
    nuages = SOLEIL * np.where(np.arange(len(SOLEIL)) // 96 % 2, 1, .4); f = tmp_path / "m.json"; f.write_text(json.dumps(app.moteur(CAL, FORMES, [nuages])))
    p, r = cle(f, "return [M.partage(c, l), M.prevue(c, l)].map(r => r.total_kwh);")
    assert r < p * .995


# ---------- Le groupe et les prix ----------

def test_chacun_atteint_son_minimum_et_le_producteur_aussi(brut):
    r = lancer(brut, [voisin("a", 900_000, 95), voisin("b", 700_000, 80), voisin("c", 3_000, 90)])
    assert r["etat"] == "trouve" and {v["cle"] for v in r["groupe"]} == {"a", "b"}        # c est trop petit pour y gagner 300 €
    assert all(v["gain"] >= 299.9 and 60 <= v["prix"] < v["haut"][1] for v in r["groupe"]) and r["gain_prod"] >= 999


def test_les_dix_pour_cent_valent_aussi_dans_l_optimum(brut):
    """65 €/MWh payés pour 60 touchés : pas 10 % à lui laisser, donc pas proposé, comme dans la liste et la fiche."""
    r = lancer(brut, [voisin("a", 6_000_000, 65)], corps="return [e.nombre, r];")
    assert r == [0, {"etat": "rien", "raison": "voisin"}]
    r = lancer(brut, [voisin("a", 6_000_000, 75)])
    assert r["groupe"][0]["prix"] <= 75 * .9 + .01


def test_les_seuils_changent_le_groupe(brut):
    l = [voisin("a", 900_000, 95), voisin("b", 40_000, 95)]
    assert len(lancer(brut, l, SEUILS | {"min_voisin": 50, "perte_max": 0})["groupe"]) == 2 and len(lancer(brut, l, SEUILS | {"min_voisin": 1000})["groupe"]) == 1


def test_le_plus_petit_groupe_a_un_pour_cent_pres(brut):
    l = [voisin("a", 3_300_000, 95), voisin("b", 900_000, 95)]
    seul, deux = lancer(brut, l), lancer(brut, l, SEUILS | {"perte_max": 0})
    assert [v["cle"] for v in seul["groupe"]] == ["a"] and len(deux["groupe"]) == 2 and .99 <= seul["total_kwh"] / deux["total_kwh"] < 1


def test_un_petit_qui_paie_cher_n_est_pas_remplace_par_un_gros(brut):
    r = lancer(brut, [voisin("a", 1_500_000, 130), voisin("b", 6_000_000, 75)])
    assert {v["cle"] for v in r["groupe"]} == {"a", "b"}


def test_un_accord_reste_dans_le_groupe(brut):
    l = [voisin("a", 20_000_000, 95), voisin("petit", 2_000, 95)]
    r = lancer(brut, l, affinage={"choix": {"petit": {"etat": "accord"}}})
    assert {v["cle"] for v in r["groupe"]} == {"a", "petit"}


def test_un_voisin_qui_refuse_n_est_pas_propose(brut):
    r = lancer(brut, [voisin("a", 900_000, 95), voisin("b", 900_000, 95)], affinage={"choix": {"a": {"etat": "refus"}}})
    assert [v["cle"] for v in r["groupe"]] == ["b"]


def test_le_producteur_passe_avant_l_energie(brut):
    """b prend du soleil à a en payant à peine plus que le contrat, ses 10 % gardés : sans lui, le producteur atteint son minimum."""
    l = [voisin("a", 900_000, 85), voisin("b", 20_000_000, 70)]
    r = lancer(brut, l, SEUILS | {"min_voisin": 100, "min_prod": 2000})
    assert r["etat"] == "trouve" and [v["cle"] for v in r["groupe"]] == ["a"] and r["gain_prod"] >= 1999


def test_rien_a_proposer_dit_pourquoi(brut):
    assert lancer(brut, [voisin("a", 900_000, 50)]) == {"etat": "rien", "raison": "prix"}
    r = lancer(brut, [voisin("a", 100_000, 75)])
    assert r["etat"] == "rien" and r["raison"] == "seuil" and r["manque"] > 0
    assert lancer(brut, [voisin("a", 900_000, 95)], vente=None)["etat"] == "inconnu"


# ---------- La clé conseillée ----------

def test_la_cle_choisie_sert_ceux_qui_paient_le_plus(brut):
    r = lancer(brut, [voisin("a", 1_500_000, 130), voisin("b", 6_000_000, 75)], SEUILS | {"perte_max": 0})
    k = r["cles"]["choisie"]
    assert k["ordre"] == ["a", "b"] and k["gain"] >= 1000 and k["total_kwh"] <= r["total_kwh"] + 1 and k["gain"] == pytest.approx(k["valeur"] - r["cles"]["prorata"]["valeur"])
    assert r["cles"]["fixe"]["total_kwh"] <= r["total_kwh"] + 1 and r["cles"]["prorata"]["valeur"] == pytest.approx(r["gain_prod"] + r["gain_voisins"], abs=2)


def test_prorata_conseille_quand_la_cle_ne_change_rien(brut):
    assert lancer(brut, [voisin("a", 900_000, 95), voisin("b", 900_000, 95)])["cles"]["choisie"] is None
    assert lancer(brut, [voisin("a", 100_000, 160), voisin("b", 100_000, 145)])["cles"]["choisie"] is None        # assez de soleil pour tous


# ---------- Le prendre ----------

PRENDRE = "const o = O.choix(r), f = calc({ ...v.aff, optimum: o }); "


def test_une_fois_pris_la_fiche_donne_les_memes_chiffres(brut):
    r, f = lancer(brut, [voisin("a", 900_000, 95), voisin("b", 700_000, 75), voisin("c", 3_000, 90)], corps=PRENDRE + "return [r, f];")
    assert f["total_kwh"] == pytest.approx(r["total_kwh"]) and f["euros"]["prod"][1] == pytest.approx(r["gain_prod"], abs=1) and f["euros"]["conso"][1] == pytest.approx(r["gain_voisins"], abs=1)
    assert f["optimum"] and [v["cle"] for v in f["hors"] if v["etat"] == "optimum" and v["prix"] is None] == ["c"] and f["corrige"]


def test_un_prix_commun_tape_ensuite_l_emporte(brut):
    f = lancer(brut, [voisin("a", 900_000, 95), voisin("b", 700_000, 90)], corps="const o = O.choix(r); return calc({ optimum: o, prix: { acc: 70 } });")
    assert {v["prix"] for v in f["gardes"]} == {70}


def test_un_voisin_ajoute_apres_compte_et_un_ajout_ecarte_reste_dehors(brut):
    ajout = {"nom": "Neuf", "kwh_an": 500_000, "naf2": "10", "paye": 95}
    f = lancer(brut, [voisin("a", 900_000, 95)], corps="const o = O.choix(r); return [calc({ optimum: o, ajoutes: { x1: v.aff.x } }), calc({ optimum: { voisins: { ...o.voisins, x1: 0 } }, ajoutes: { x1: v.aff.x } })].map(f => f.gardes.map(g => g.cle));", affinage={"x": ajout})
    assert f == [["a", "x1"], ["a"]]


def test_un_optimum_abime_est_ignore(brut):
    for mauvais in ({"voisins": {"a<b": 70}}, {"voisins": {"a": -1}}, {"voisins": []}, {"voisins": {"a": "70"}}, 3):
        assert lancer(brut, [voisin("a", 900_000, 95)], corps="return A.lireAffinage(v.aff).optimum ?? null;", affinage={"optimum": mauvais}) is None


def test_les_seuils_de_la_centrale_ne_sont_pas_une_correction(brut):
    f = lancer(brut, [voisin("a", 900_000, 95)], corps="return calc({ prix: { min_voisin: 500, min_prod: 0 } });")
    g = lancer(brut, [voisin("a", 900_000, 95)], corps="return calc({});")
    assert f["prix_donnes"] == {"min_voisin": 500, "min_prod": 0} and f["affine"] == g["affine"] and f["total_kwh"] == g["total_kwh"]


def test_les_lignes_de_la_base(brut):
    r = js("const o = { voisins: { a: 70 } }, l = { [A.ligne.optimum('c1')]: { valeur: o }, [A.ligne.optimum('Pabcdefgh')]: { valeur: o }, j_Pabcdefgh_nom: { valeur: 'Un' }, j_Pabcdefgh_centrale: { valeur: 'c1' } }, d = A.depuisLignes(l);"
           "return [Object.entries(l).every(([k, x]) => A.ligneValide(k, x)), d.affinages.c1.optimum, d.projets.Pabcdefgh.optimum];", brut)
    assert r == [True, {"voisins": {"a": 70}}, {"voisins": {"a": 70}}]


def test_le_texte_pour_claude_cite_les_chiffres_du_calcul(brut):
    t = lancer(brut, [voisin("a", 1_500_000, 130), voisin("b", 6_000_000, 75)], SEUILS | {"perte_max": 0}, corps="return O.faits(r, v => v.nom, v.s);")
    assert "A" in t and "€/MWh" in t and "300 €" in t and "À confirmer" in t and "moins d'énergie" in t and "prorata" in t.lower() and "—" not in t


# ---------- Un accord, un minimum relevé, un optimum périmé ----------

AB = [voisin("a", 3_000_000, 95), voisin("b", 700_000, 75)]
OUI = {"choix": {"b": {"etat": "accord"}}}


def test_un_accord_garde_son_prix(brut):
    """« b » a dit oui à 49,5 €/MWh, sous le prix de vente : l'optimum ne le renchérit pas, le producteur en porte le coût."""
    l = [voisin("a", 3_000_000, 95), voisin("b", 700_000, 55)]
    e, r, f = lancer(brut, l, affinage=OUI, corps=PRENDRE + "return [e, r, f];")
    avant, apres, pris = ({v["cle"]: v for v in x}["b"]["prix"] for x in (e["gardes"], r["groupe"], f["gardes"]))
    assert avant == pytest.approx(49.5) and apres == avant and pris == avant
    b = next(v for v in r["groupe"] if v["cle"] == "b")
    assert b["gain"] > 0 and r["gain_prod"] >= 999 and f["euros"]["prod"][1] == pytest.approx(r["gain_prod"], abs=1)


def test_un_accord_au_prix_commun_le_garde_aussi(brut):
    """Le prix commun disparaît quand on prend l'optimum, pas le prix promis."""
    r = lancer(brut, AB, affinage=OUI | {"prix": {"acc": 72}}, corps="const { acc, ...p } = v.aff.prix; return O.chercher(M, v.c, calc({ ...v.aff, prix: p }), P.depart(v.prix), v.s, e);")
    assert {v["cle"]: v["prix"] for v in r["groupe"]}["b"] == 72


def test_relever_un_minimum_redonne_une_proposition(brut):
    """Même groupe, prix à refaire : ce n'est pas « déjà le meilleur »."""
    corps = PRENDRE + "const de_nouveau = s => { const x = { ...v.s, ...s }; return O.pareil(O.chercher(M, v.c, e, P.depart(v.prix), x, f)); }; return [O.pareil(r), de_nouveau({}), de_nouveau({ min_voisin: 5000 }), de_nouveau({ min_prod: Math.round(r.gain_prod) + 100 })];"
    assert lancer(brut, AB, SEUILS | {"perte_max": 0}, corps=corps) == [True, True, False, False]        # l'app compte déjà les 10 % et les 300 € de chacun


def test_d_autres_voisins_en_meme_nombre_ne_sont_pas_le_meme_groupe(brut):
    r = lancer(brut, AB, SEUILS | {"perte_max": 0}, corps=PRENDRE + "const g = O.chercher(M, v.c, e, P.depart(v.prix), v.s, f); return [O.pareil(g), O.pareil({ ...g, avant: { ...g.avant, cles: ['a', 'z'] } })];")
    assert r == [True, False]


def test_un_optimum_perime_se_dit(brut):
    corps = (PRENDRE + "const x = O.lireSeuils(v.s), o2 = (plus, faits) => O.tenir(A.calculer(M, { ...v.c, ...(plus.c || {}) }, v.par, { ...v.faits, ...faits }, { ...v.aff, optimum: o, ...plus }, P.depart(v.prix)), x);"
             "return [O.tenir(f, x), o2({ prix: { vente: 90 } }), o2({}, { a: { paye: 40 } }), o2({ choix: { a: { etat: 'refus' } } }), o2({ ajoutes: { x1: { nom: 'Gros', kwh_an: 40000000, naf2: '10', paye: 95 } } })];")
    sain, vente, facture, refus, ajout = lancer(brut, AB, SEUILS | {"perte_max": 0}, corps=corps)
    assert sain is None and vente["prod"] and facture["partis"] == 1 and refus["partis"] == 1 and ajout["sous"] >= 1


def test_un_accord_donne_apres_coup_est_compte(brut):
    f = lancer(brut, [voisin("a", 900_000, 95), voisin("c", 3_000, 90)], corps=PRENDRE + "return [f, calc({ optimum: o, choix: { c: { etat: 'accord' } } })].map(x => x.gardes.map(g => g.cle));")
    assert f == [["a"], ["a", "c"]]


def test_un_prix_au_dessus_de_ce_que_paie_le_voisin_ne_compte_plus(brut):
    f = lancer(brut, [voisin("a", 900_000, 95)], corps="const x = calc({ optimum: { voisins: { a: 99 } } }); return [x.nombre, x.hors.map(h => [h.etat, !!h.perdant])];")
    assert f == [0, [["prix", False]]]        # c'est le prix qui l'écarte, pas les frais de gestion


def test_les_minimums_de_la_centrale_l_emportent(brut):
    l = [voisin("a", 900_000, 95), voisin("b", 40_000, 95)]
    r = lancer(brut, l, affinage={"prix": {"min_voisin": 50}}, seuils=SEUILS | {"perte_max": 0}); assert len(r["groupe"]) == 2
    assert lancer(brut, l, affinage={"prix": {"min_prod": 900_000}})["raison"] == "seuil"


def test_un_ajout_non_retenu_est_enregistre_a_zero(brut):
    ajout = {"ajoutes": {"x1": {"nom": "Petit", "kwh_an": 2_000, "naf2": "10", "paye": 90}}}
    o, f = lancer(brut, [voisin("a", 900_000, 95)], affinage=ajout, corps=PRENDRE + "return [o, f.gardes.map(g => g.cle)];")
    assert o["voisins"]["x1"] == 0 and f == ["a"]


def test_aucun_voisin_assez_gros_ne_parle_pas_d_argent_manquant(brut):
    assert lancer(brut, [voisin("a", 2_000, 95)], SEUILS | {"min_prod": 0}) == {"etat": "rien", "raison": "voisin"}


def test_un_ecarte_de_trop_est_repris(brut):
    """Cas trouvé par tirage au sort : sans reprendre un voisin écarté trop tôt, il ne resterait personne."""
    l = [voisin("a", 294_000, 95, "SOIR"), voisin("b", 110_000, 107), voisin("c", 204_000, 105, "MATIN"), voisin("d", 58_000, 90, "SOIR"), voisin("e", 1_113_000, 74, "MATIN")]
    r = lancer(brut, l, SEUILS | {"min_voisin": 2000, "min_prod": 0, "perte_max": 0}, kwh=302_000)
    assert r["etat"] == "trouve" and r["total_kwh"] > 190_000 and all(v["gain"] >= 1999 for v in r["groupe"])


def test_reduire_le_groupe_garde_le_minimum_du_producteur(brut):
    """À 30 % de perte admise, « b » partirait, mais le producteur passerait sous son minimum."""
    l = [voisin("a", 6_000_000, 72), voisin("b", 600_000, 95)]
    plein = lancer(brut, l, SEUILS | {"perte_max": 0, "min_prod": 0}, corps="const g = r.groupe.reduce((s, x) => s + x.recu_kwh / 1000 * (x.haut[1] - 60) - x.gestion - Math.max(v.s.min_voisin, x.recu_kwh / 1000 * x.haut[1] * .1 - x.gestion), 0) - e.frais[1]; return [r.groupe.length, g];")
    assert plein[0] == 2
    r = lancer(brut, l, SEUILS | {"perte_max": .3, "min_prod": round(plein[1]) - 50})
    assert len(r["groupe"]) == 2 and r["gain_prod"] >= plein[1] - 60
