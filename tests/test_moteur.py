"""Le moteur de la page refait le partage de Python, quart d'heure par quart d'heure."""
import base64
import json
import subprocess

import numpy as np
import pytest

from prospection import app, bilan, config
from prospection.calendrier import Calendrier

MOTEUR = config.RACINE / "app" / "moteur.js"
DONNEES = config.RACINE / "app" / "donnees" / "zones" / "240100883"
CAL = Calendrier(2025)
ALEA = np.random.default_rng(3)
FORMES = {k: ALEA.random((12, 3, 96)) ** 2 + 0.02 for k in ("F1", "F2", "F3")}
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72)) * (1 + (CAL.mois % 7))


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("moteur") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [SOLEIL])))
    return f


def js(fichier, corps, **valeurs):
    code = (f"const M = require({json.dumps(str(MOTEUR))})(require({json.dumps(str(fichier))}));"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, forme, kwh, **champs):
    return {"cle": cle, "forme": forme, "kwh_an": kwh, "confiance": "A"} | champs


def charge(v):
    u = FORMES[v["forme"]].reshape(-1)[CAL.idx]
    return u / u.sum() * v["kwh_an"]


CENTRALE = {"production": 0, "kwh_an": 300_000}
P = SOLEIL / SOLEIL.sum() * 300_000
VOISINS = [voisin("a", "F1", 90_000), voisin("b", "F2", 400_000), voisin("c", "F1", 30_000), voisin("d", "F3", 150_000),
           voisin("e", "F2", 5_000)]


def test_meme_partage_que_python(brut):
    r = js(brut, "return M.partage(v.c, v.l);", c=CENTRALE, l=VOISINS)
    attendu = bilan.partager(P, np.array([charge(v) for v in VOISINS]))
    assert r["total_kwh"] == pytest.approx(attendu.total_kwh, rel=1e-3)
    assert r["autoconsommation"] == pytest.approx(attendu.autoconsommation, rel=1e-3)
    assert [r["par"][v["cle"]] for v in VOISINS] == pytest.approx(list(attendu.par_conso), rel=1e-3)


def test_ordre_ajoute_le_plus(brut):
    ordre = js(brut, "return M.ordre(v.c, v.l);", c=CENTRALE, l=VOISINS)
    reste, somme = {v["cle"]: v for v in VOISINS}, np.zeros(CAL.n)
    for rang in ordre:
        base = np.minimum(P, somme).sum()
        ajouts = {k: np.minimum(P, somme + charge(v)).sum() - base for k, v in reste.items()}
        assert rang["ajout_kwh"] == pytest.approx(max(ajouts.values()), rel=2e-3, abs=5)
        assert ajouts[rang["cle"]] == pytest.approx(max(ajouts.values()), rel=2e-3, abs=5)
        somme += charge(reste.pop(rang["cle"]))
        assert rang["cumul_kwh"] == pytest.approx(np.minimum(P, somme).sum(), rel=1e-3)
    assert not reste


def test_ordre_finit_au_partage_total(brut):
    r = js(brut, "return [M.ordre(v.c, v.l).at(-1).cumul_kwh, M.partage(v.c, v.l).total_kwh];", c=CENTRALE, l=VOISINS)
    assert r[0] == pytest.approx(r[1], rel=1e-6)


def test_accords_en_tete(brut):
    liste = [v | {"accord": v["cle"] in "ec"} for v in VOISINS]
    assert [r["cle"] for r in js(brut, "return M.ordre(v.c, v.l);", c=CENTRALE, l=liste)][:2] == ["c", "e"]


def test_a_egalite_la_mieux_connue_d_abord(brut):
    liste = [voisin("a", "F1", 9_000, confiance="D"), voisin("z", "F1", 9_000, confiance="B")]
    assert [r["cle"] for r in js(brut, "return M.ordre(v.c, v.l);", c=CENTRALE, l=liste)] == ["z", "a"]


@pytest.mark.parametrize("liste", [[], [voisin("a", "F1", 0)]])
def test_sans_consommation_rien_n_est_partage(brut, liste):
    r = js(brut, "return [M.partage(v.c, v.l), M.ordre(v.c, v.l)];", c=CENTRALE, l=liste)
    assert (r[0]["total_kwh"], r[0]["autoconsommation"]) == (0, 0) and all(x == 0 for x in r[0]["par"].values())
    assert [x["ajout_kwh"] for x in r[1]] == [0] * len(liste)


def test_journee_type(brut):
    r = js(brut, "return M.journee(v.c, v.l);", c=CENTRALE, l=VOISINS)
    assert np.shape(r["p"]) == np.shape(r["s"]) == (4, 2, 96)
    charges = sum(charge(v) for v in VOISINS)
    for s, mois in enumerate([(11, 0, 1), (2, 3, 4), (5, 6, 7), (8, 9, 10)]):
        for w in (0, 1):
            choix = np.isin(CAL.mois, mois) & ((CAL.type_jour != 0) == bool(w)) & (CAL.quart == 50)
            assert r["p"][s][w][50] == pytest.approx(P[choix].mean() * 4, rel=1e-3)
            assert r["s"][s][w][50] == pytest.approx(charges[choix].mean() * 4, rel=1e-3)


@pytest.mark.parametrize("naf2, secteur, mwh, attendu", [
    ("10", "INDUSTRIE", 10, "NAF10"), ("84", "TERTIAIRE", 900, "NAF8411"), ("25", "INDUSTRIE", 50, "I:P1"),
    ("71", "TERTIAIRE", 600, "T:P2"), ("70", "TERTIAIRE", 600, "NAF7010"), ("84", "TERTIAIRE", 49, "PRO8411"), ("87", "TERTIAIRE", 20, "PRO8790"), ("87", "TERTIAIRE", 50, "T:P1"), ("01", "AGRICULTURE", 1500, "G:P4"), ("25", "INDUSTRIE", 90_000, "I:P6")])
def test_meme_choix_de_courbe_que_python(brut, naf2, secteur, mwh, attendu):
    from prospection import courbes
    assert courbes.cle(naf2, secteur, mwh, 1) == attendu
    assert js(brut, "return M.forme(v.n, v.s, v.k);", n=naf2, s=secteur, k=mwh * 1000) == attendu


@pytest.mark.skipif(not (DONNEES / "moteur.json").exists(), reason="données de la page absentes")
def test_toutes_les_vraies_centrales():
    corps = f"""const D = {json.dumps(str(DONNEES))}, C = require(D + '/centrales.json'), par = Object.fromEntries(require(D + '/voisins.json').map(x => [x.cle, x]));
      return C.map(c => {{ const l = c.voisins.map(([k]) => par[k]), t = performance.now(), o = M.ordre(c, l), ms = performance.now() - t;
        return [c.id, c.partage_kwh, M.partage(c, l).total_kwh, o.at(-1).cumul_kwh, ms, l.length]; }});"""
    r = js(DONNEES / "moteur.json", corps)
    assert len(r) > 90
    for ident, python, total, cumul, ms, n in r:
        assert total == pytest.approx(python, rel=1e-3, abs=2), ident
        assert cumul == pytest.approx(total, rel=1e-6, abs=0.1), ident
    assert max(x[4] for x in r) < 400


# Répartir les voisins dans la zone : un site ne peut être que dans une opération à la fois.

ZONE = {
    "centrales": [{"id": "X", "production": 0, "kwh_an": 300_000}, {"id": "Y", "production": 0, "kwh_an": 200_000}],
    "voisins": {"X": [voisin("a", "F1", 90_000), voisin("b", "F2", 400_000)],
                "Y": [voisin("b", "F2", 400_000), voisin("c", "F1", 30_000)]}}
REPARTIR = "return M.repartir(v.centrales, v.voisins, v.verdicts);"


def zone(brut, verdicts, **champs):
    return js(brut, REPARTIR, **(ZONE | {"verdicts": verdicts} | champs))


def test_un_voisin_une_centrale(brut):
    r = zone(brut, {"X": "interessant", "Y": "interessant"})
    assert set(r["attribue"]) == {"a", "b", "c"} and r["attribue"]["a"] == "X" and r["attribue"]["c"] == "Y"
    assert sorted(sum((p["voisins"] for p in r["par"].values()), [])) == ["a", "b", "c"]
    assert r["disputes"] == [{"cle": "b", "centrales": ["X", "Y"]}]


def test_accord_respecte(brut):
    voisins = {"X": ZONE["voisins"]["X"], "Y": [voisin("b", "F2", 400_000, accord=True), voisin("c", "F1", 30_000)]}
    assert zone(brut, {"X": "interessant", "Y": "non"}, voisins=voisins)["attribue"]["b"] == "Y"


def test_deux_accords_pour_un_seul_site_sont_signales(brut):
    voisins = {i: [voisin("b", "F2", 400_000, accord=True)] for i in "XY"}
    r = zone(brut, {"X": "non", "Y": "non"}, voisins=voisins)
    assert r["attribue"] == {"b": "X"} and r["doubles"] == [{"cle": "b", "centrales": ["X", "Y"]}]


def test_verdict_avant_energie(brut):
    assert zone(brut, {"X": "creuser", "Y": "interessant"})["attribue"]["b"] == "Y"      # X en aurait tiré plus
    assert zone(brut, {"X": "interessant", "Y": "interessant"})["attribue"]["b"] == "X"


def test_total_sous_la_somme(brut):
    r = zone(brut, {"X": "interessant", "Y": "creuser"})
    seules = {i: js(brut, "return M.partage(v.c, v.l);", c=c, l=ZONE["voisins"][i])["total_kwh"]
              for i, c in (("X", ZONE["centrales"][0]), ("Y", ZONE["centrales"][1]))}
    assert all(r["par"][i]["total_kwh"] <= seules[i] + 1 for i in "XY")
    assert sum(p["total_kwh"] for p in r["par"].values()) < sum(seules.values())
    exact = js(brut, "return M.partage(v.c, v.l);", c=ZONE["centrales"][0], l=[v for v in ZONE["voisins"]["X"] if r["attribue"][v["cle"]] == "X"])
    assert r["par"]["X"]["total_kwh"] == pytest.approx(exact["total_kwh"], rel=1e-6)


def test_voisin_que_personne_ne_peut_servir(brut):
    """Une centrale déjà pleine ne gagne rien de plus : le voisin reste libre."""
    r = js(brut, REPARTIR, centrales=[{"id": "X", "production": 0, "kwh_an": 0}], voisins={"X": [voisin("a", "F1", 10)]}, verdicts={})
    assert r["attribue"] == {} and r["par"]["X"] == {"total_kwh": 0, "voisins": []}


def test_repartir_par_morceaux_donne_le_meme_resultat(brut):
    code = "const g = M.repartition(v.centrales, v.voisins, v.verdicts); let p = 0, e; while (!(e = g.next()).done) p++; return { p, r: e.value };"
    r = js(brut, code, **ZONE, verdicts={"X": "interessant"})
    assert r["p"] >= 1 and r["r"] == zone(brut, {"X": "interessant"})


@pytest.mark.skipif(not (DONNEES / "voisins.json").exists(), reason="données de la page absentes")
def test_toute_la_zone_en_moins_de_trois_secondes():
    r = js(DONNEES / "moteur.json", f"""
        const C = require({json.dumps(str(DONNEES / "centrales.json"))}), V = Object.fromEntries(require({json.dumps(str(DONNEES / "voisins.json"))}).map(x => [x.cle, x]));
        const par = Object.fromEntries(C.map(c => [c.id, c.voisins.map(([k]) => V[k])]));
        const t = Date.now(), g = M.repartition(C, par, {{}}); let long = 0, u = t, e;
        while (!(e = g.next()).done) {{ const n = Date.now(); long = Math.max(long, n - u); u = n; }}
        return {{ ms: Date.now() - t, long, somme: Object.values(e.value.par).reduce((s, p) => s + p.total_kwh, 0), seules: C.reduce((s, c) => s + c.partage_kwh, 0), disputes: e.value.disputes.length }};""")
    assert r["ms"] < 3000 and r["long"] < 250 and r["somme"] < r["seules"] and r["disputes"] > 100


# Les vraies courbes

def b64(valeurs):
    v = np.asarray(valeurs, float).reshape(-1)
    return base64.b64encode(np.round(v / v.max() * 65535).astype("<u2").tobytes()).decode()


def test_une_courbe_mesuree_egale_a_la_type_donne_le_meme_partage(brut):
    a, b = js(brut, "const k = M.ajouter(v.f); return [M.partage(v.c, [v.w]).total_kwh, M.partage(v.c, [{ ...v.w, forme: k }]).total_kwh];",
              c=CENTRALE, w=voisin("a", "F2", 200_000), f=b64(FORMES["F2"]))
    assert b == pytest.approx(a, rel=1e-3)


def test_une_courbe_ajoutee_deux_fois_garde_sa_cle(brut):
    a, b, c = js(brut, "return [M.ajouter(v.f), M.ajouter(v.f), M.ajouter(v.g)];", f=b64(FORMES["F1"]), g=b64(FORMES["F2"]))
    assert a == b != c


def test_la_courbe_entiere_se_partage_aussi(brut):
    serie = ALEA.random(CAL.n)
    r = js(brut, "return M.partage(v.c, [{ ...v.w, forme: M.poser(v.s) }]).total_kwh;", c=CENTRALE, w=voisin("a", "F2", 200_000), s=list(serie))
    assert r == pytest.approx(np.minimum(P, serie / serie.sum() * 200_000).sum(), rel=1e-3)


def test_le_profil_mesure_de_la_centrale_garde_les_nuages(brut):
    """Une centrale tournée vers l'ouest : le total par mois et quart d'heure suit la mesure, l'écart d'un jour à l'autre reste."""
    profil = np.zeros((12, 96))
    profil[:, 40:76] = 1 + np.arange(12)[:, None] % 5
    c = CENTRALE | {"production": "0ouest", "profil": b64(profil), "soleil": 0}
    p, s = js(brut, "const j = M.journee(v.c, []); return [j.p, M.partage(v.c, [{ ...v.w, kwh_an: 1e9 }]).total_kwh];", c=c, w=voisin("a", "F1", 1))
    assert s == pytest.approx(300_000, rel=1e-3)
    ete = np.array(p[2][0])
    assert ete[41:75].min() > 0 and ete[:40].max() == 0 and ete[76:].max() == 0


def test_le_profil_mesure_ne_change_pas_la_centrale_de_depart(brut):
    profil = np.zeros((12, 96))
    profil[:, 40:76] = 1
    a, b = js(brut, "const avant = M.partage(v.c, [v.w]).total_kwh; M.partage(v.d, [v.w]); return [avant, M.partage(v.c, [v.w]).total_kwh];",
              c=CENTRALE, d=CENTRALE | {"production": "0x", "profil": b64(profil), "soleil": 0}, w=voisin("a", "F1", 90_000))
    assert a == b


def test_plus_de_36_kva_comme_python(brut):
    from prospection import courbes
    assert js(brut, "return M.forme('84', 'TERTIAIRE', 20000, true);") == courbes.cle("84", "TERTIAIRE", 20, 1, plus_36=True) == "NAF8411"


# ---------- Plusieurs producteurs dans une boucle (convention Enedis-MOP-CF_037E, version 2, annexe 7) ----------

EST = np.roll(SOLEIL, -12) * ((CAL.quart >= 20) & (CAL.quart < 60))      # une centrale tournée vers l'est, en avance de trois heures
SUD_EST = [{"id": "sud", "production": 0, "kwh_an": 300_000}, {"id": "est", "production": 1, "kwh_an": 150_000}]


@pytest.fixture(scope="module")
def deux(tmp_path_factory):
    f = tmp_path_factory.mktemp("moteur") / "deux.json"
    f.write_text(json.dumps(app.moteur(CAL, FORMES, [SOLEIL, EST])))
    return f


def boucle(fichier, producteurs, voisins=VOISINS):
    return js(fichier, "return M.partageBoucle(v.p, v.v);", p=producteurs, v=voisins)


def test_un_seul_producteur_partage_comme_avant(deux):
    seul, r = js(deux, "return M.partage(v.c, v.v);", c=CENTRALE, v=VOISINS), boucle(deux, [CENTRALE | {"id": "A"}])
    assert r["total_kwh"] == pytest.approx(seul["total_kwh"], abs=1e-6) and r["producteurs"]["A"]["total_kwh"] == pytest.approx(seul["total_kwh"], abs=1e-6)
    for k, x in seul["par"].items():
        assert r["par"][k] == pytest.approx(x, abs=1e-6) and r["producteurs"]["A"]["par"][k] == pytest.approx(x, abs=1e-6)


def test_deux_producteurs_identiques_font_moitie_moitie(deux):
    r = boucle(deux, [CENTRALE | {"id": "A"}, CENTRALE | {"id": "B"}])
    a, b = r["producteurs"]["A"], r["producteurs"]["B"]
    assert a["total_kwh"] == pytest.approx(b["total_kwh"]) and a["total_kwh"] + b["total_kwh"] == pytest.approx(r["total_kwh"])
    assert r["total_kwh"] == pytest.approx(js(deux, "return M.partage(v.c, v.v).total_kwh;", c=CENTRALE | {"kwh_an": 600_000}, v=VOISINS))


def test_le_partage_suit_la_regle_de_l_annexe_7(deux):
    """À chaque quart d'heure, part de P1 = P1 × min(1, consommation / production du groupe) : pas une part fixe."""
    r = boucle(deux, SUD_EST)
    p = {"sud": SOLEIL / SOLEIL.sum() * 300_000, "est": EST / EST.sum() * 150_000}
    total, conso = p["sud"] + p["est"], sum(charge(v) for v in VOISINS)
    taux = np.where(total > 0, np.minimum(1, conso / np.where(total > 0, total, 1)), 0)
    for k, x in p.items():
        assert r["producteurs"][k]["total_kwh"] == pytest.approx((x * taux).sum(), rel=1e-4)
        assert r["producteurs"][k]["surplus_kwh"] == pytest.approx((x * (1 - taux)).sum(), rel=1e-3)
        for v in VOISINS:
            assert r["producteurs"][k]["par"][v["cle"]] == pytest.approx((x * taux * charge(v) / conso).sum(), rel=1e-4)
    assert abs(r["producteurs"]["sud"]["total_kwh"] / 300_000 - r["producteurs"]["est"]["total_kwh"] / 150_000) > .005
    assert sum(x["total_kwh"] for x in r["producteurs"].values()) == pytest.approx(sum(r["par"].values()))
    assert all(r["par"][v["cle"]] <= v["kwh_an"] for v in VOISINS)


def test_un_producteur_a_zero_ne_casse_rien(deux):
    r = boucle(deux, [CENTRALE | {"id": "A"}, {"id": "B", "production": 1, "kwh_an": 0}])
    assert r["producteurs"]["B"]["total_kwh"] == 0 and r["producteurs"]["A"]["total_kwh"] == pytest.approx(r["total_kwh"])
    vide = boucle(deux, [CENTRALE | {"id": "A"}, {"id": "B", "production": 1, "kwh_an": 100}], [])
    assert vide["total_kwh"] == 0 and vide["producteurs"]["A"]["surplus_kwh"] == pytest.approx(300_000)


def test_les_productions_reunies_servent_partout(deux):
    """La production de la boucle est une production comme une autre : ordre, journée type et clés marchent dessus."""
    r = js(deux, "const c = { production: M.reunir(v.p), kwh_an: 450000 }; return { p: M.partage(c, v.v), o: M.ordre(c, v.v), f: M.fixe(c, v.v, { b: 1 }), j: M.journee(c, v.v).p[2][0].reduce((a, x) => a + x, 0), m: M.reunir(v.p) === c.production };",
           p=SUD_EST, v=VOISINS)
    b = boucle(deux, SUD_EST)
    assert r["p"]["total_kwh"] == pytest.approx(b["total_kwh"], abs=1e-3) and r["o"][-1]["cumul_kwh"] == pytest.approx(b["total_kwh"], abs=1e-3)
    assert r["f"]["total_kwh"] <= b["total_kwh"] and r["j"] > 0 and r["m"]


def test_essayer_beaucoup_de_boucles_garde_le_meme_resultat(deux):
    """Seules les dernières boucles restent en mémoire : une ancienne se refait, avec les mêmes chiffres."""
    avant, apres = js(deux, "const faire = () => M.partage({ production: M.reunir(v.p), kwh_an: 450000 }, v.v).total_kwh, a = faire(); for (let i = 1; i < 20; i++) M.partage({ production: M.reunir([v.p[0], { ...v.p[1], kwh_an: 1000 * i }]), kwh_an: 300000 + 1000 * i }, v.v); return [a, faire()];", p=SUD_EST, v=VOISINS)
    assert avant == apres


def test_cinq_producteurs_et_cent_voisins_restent_rapides(deux):
    ps = [{"id": f"p{i}", "production": i % 2, "kwh_an": 100_000 * (i + 1)} for i in range(5)]
    vs = [voisin(f"v{i}", f"F{i % 3 + 1}", 5_000 * (i + 1)) for i in range(100)]
    ms = js(deux, "M.partageBoucle(v.p, v.v); const t = performance.now(); M.partageBoucle(v.p, v.v); return performance.now() - t;", p=ps, v=vs)
    assert ms < 300
