"""Une centrale placée par Florent : mêmes voisins que Python, et la fiche de départ toujours récupérable."""
import json
import re
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest

from prospection import app, classement, config, trace
from prospection.calendrier import Calendrier
from prospection.centrales import Centrale

APP = config.RACINE / "app"
DONNEES = APP / "donnees" / "zones" / "240100883"
ORIGINE = [5.3, 45.9]
CAL = Calendrier(2025)


def js(corps, **valeurs):
    code = (f"const I = require({json.dumps(str(APP / 'implantation.js'))}), A = require({json.dumps(str(APP / 'affinage.js'))});"
            "const v = JSON.parse(require('fs').readFileSync(0));"
            f"Promise.resolve((() => {{ {corps} }})()).then(r => process.stdout.write(JSON.stringify(r)))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


CARRE = {"nom": "Blyes", "d": "M-2 -2L2 -2L2 2L-2 2Z"}
VOISINE = {"nom": "Lagnieu", "d": "M2 -2L6 -2L6 2L2 2Z"}
CONTEXTE = {"origine": ORIGINE, "communes": [CARRE, VOISINE],
            "voisins": [{"cle": "a", "x": 0.1, "y": 0, "kwh_an": 1000}, {"cle": "b", "x": 1.0, "y": 0, "kwh_an": 5000}, {"cle": "loin", "x": 5, "y": 0, "kwh_an": 9e6}]}
BASE = {"id": "C1", "nom": "TOIT", "commune": "Blyes", "kw": 250, "lat": 45.9, "lon": 5.3, "x": 0, "y": 0, "localisation": "à localiser", "confiance": "D",
        "voisins": [["z", 100]], "derogations": {"10": {"partage_kwh": 5}, "20": None}, "alertes": []}


def test_l_exploitant_suit_la_position():
    """Lu au cadastre à un endroit : si Florent déplace la centrale, il ne vaut plus, sauf si elle est posée sur un terrain loué connu."""
    e, loue = {"nom": "A"}, {"x": 1, "y": 1, "exploitant": {"nom": "LOCATAIRE"}}
    r = js("return [I.exploitant({ exploitant: v.e }, []), I.exploitant({ deplacee: true, x: 1.1, y: 1, exploitant: v.e }, [v.l]), I.exploitant({ deplacee: true, x: 3, y: 1, exploitant: v.e }, [v.l]), I.exploitant({ deplacee: true, x: 1, y: 1 }, undefined)]", e=e, l=loue)
    assert r == [e, {"nom": "LOCATAIRE"}, None, None]
    r = js("return I.exploitant({ deplacee: true, x: 5.005, y: 2, depart: { x: 5, y: 2, exploitant: v.e } }, [])", e=e)
    assert r == e, "remise à la main à sa place, à quelques mètres près"


def test_centrale_non_corrigee_inchangee():
    assert js("return I.appliquer(v.c, undefined, v.x);", c=BASE, x=CONTEXTE) == BASE


def test_position_confirmee():
    lon, lat = trace.degres(0.5, 0.2, tuple(ORIGINE))
    r = js("return I.appliquer(v.c, { position: v.p }, v.x);", c=BASE, x=CONTEXTE, p={"lat": lat, "lon": lon})
    assert (r["x"], r["y"]) == (0.5, 0.2) and r["localisation"] == "placée par toi"
    assert {k for k, _ in r["voisins"]} == {"a", "b"} and r["origines"] == {"position": "confirmée par toi"}
    assert r["derogations"] == {} and r["a_recalculer"] is True            # jamais l'ancien chiffre à 10 et 20 km
    assert {k: r[k] for k in ("id", "nom", "kw", "commune")} == {k: BASE[k] for k in ("id", "nom", "kw", "commune")}


@pytest.mark.parametrize("p", [None, 3, {}, {"lat": "45.9", "lon": 5.3}, {"lat": None, "lon": 5.3}, {"lat": 12, "lon": 5.3}, {"lat": 45.9, "lon": 9.0}])
def test_ligne_illisible_ou_hors_zone_ignoree(p):
    assert js("return I.appliquer(v.c, { position: v.p }, v.x);", c=BASE, x=CONTEXTE, p=p) == BASE


def test_commune_du_point():
    f = "return [[0,0],[3,0],[2.05,2.1],[9,9]].map(p => I.commune(...p, v.x.communes));"
    assert js(f, x=CONTEXTE) == ["Blyes", "Lagnieu", "Lagnieu", None]       # un point juste au bord reste dans la zone


def test_corrections_par_centrale():
    lignes = {"g_C1_position": {"valeur": {"lat": 45.9, "lon": 5.3}}, "g_C2_position": {"valeur": None}, "f_a_kwh_an": {"valeur": 1000},
              "c_C1_a": {"valeur": {"etat": "refus"}}, "a_C1_x1": {"valeur": {"nom": "N", "kwh_an": 1, "naf2": "10"}}, "p_C1_vente": {"valeur": 90}}
    r = js("return A.depuisLignes(v.l);", l=lignes)
    assert r["implantations"] == {"C1": {"position": {"lat": 45.9, "lon": 5.3}}}
    assert r["faits"] == {"a": {"kwh_an": 1000}} and r["affinages"]["C1"]["choix"] == {"a": {"etat": "refus"}} and r["affinages"]["C1"]["prix"] == {"vente": 90}
    assert js("return Object.entries(v.l).map(([i, d]) => A.ligneValide(i, d));", l=lignes) == [True] * 6
    assert js("return ['g_C1_autre', 'g_C1', 'g_C<_position'].map(i => A.ligneValide(i, { valeur: 1 }));") == [False] * 3
    assert js("return A.ligne.implantation('C1', 'position');") == "g_C1_position"


@pytest.mark.skipif(not (DONNEES / "moteur.json").exists(), reason="données absentes")
def test_memes_voisins_que_python():
    """La page refait le cercle de 2 km à partir de positions au mètre près : un voisin pile au bord peut entrer ou sortir.
    Sept centrales sur 103 au 29/12/2026, avec 1,4 % d'écart au plus sur l'énergie partagée. Pour les autres, 0,2 % au plus."""
    centrales = json.loads((DONNEES / "centrales.json").read_text())
    voisins = json.loads((DONNEES / "voisins.json").read_text())
    r = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(DONNEES / 'moteur.json'))})), par = Object.fromEntries(v.v.map(x => [x.cle, x]));"
           "return v.c.map(c => { const l = I.voisins(c.x, c.y, v.v, v.o); const r = I.cercle(c.x, c.y, v.v, v.o), o = r.centre, tous = new Set([...r.voisins, ...c.voisins].map(x => x[0]));"
           "return [l, M.partage(c, l.map(([k]) => par[k])).total_kwh, Math.min(...[...tous].map(k => Math.abs(Math.hypot(par[k].x - o.x, par[k].y - o.y) * 1000 - 1000)))]; });",
           c=centrales, v=voisins, o=json.loads((DONNEES / "reglages.json").read_text())["origine"])
    ecarts = []
    for c, (l, kwh, du_bord) in zip(centrales, r):
        a, b = dict(c["voisins"]), dict(l)
        assert all(abs(a[k] - b[k]) <= 2 for k in a.keys() & b.keys()), c["id"]
        if a.keys() != b.keys():
            ecarts.append((c["id"], sorted(a.keys() ^ b.keys()), kwh / max(1, c["partage_kwh"]) - 1))
            assert du_bord <= 3, ecarts[-1]       # un voisin pile au bord du cercle retenu fait pencher le choix
            assert kwh == pytest.approx(c["partage_kwh"], rel=0.02, abs=2), ecarts[-1]
            continue
        assert kwh == pytest.approx(c["partage_kwh"], rel=0.002, abs=2), ecarts
    print(*ecarts, sep="\n")
    assert len(ecarts) <= 8, ecarts


@pytest.mark.parametrize("parts", [
    [("A", 60, "numéro"), ("D", 40, "numéro")], [("A", 30, "numéro"), ("C", 40, "numéro"), ("D", 30, "numéro")], [("D", 90, "numéro"), ("A", 10, "numéro")],
    [("A", 90, "zone"), ("B", 10, "numéro")], [("B", 50, "numéro"), ("D", 50, "zone")], [], [("A", 0, "numéro")]])
def test_note_de_confiance_comme_python(parts):
    c = Centrale("C1", None, "01047", "Blyes", 250, None, None, localisation="placée à la main")
    retenus = [(SimpleNamespace(confiance=n, precision=p), kwh) for n, kwh, p in parts]
    attendu = {"note": classement.confiance_centrale(c, retenus), "flou": classement.alerte_position(retenus)}
    assert js("return I.confiance(v.p);", p=[{"confiance": n, "kwh": k, "precision": p} for n, k, p in parts]) == attendu


@pytest.mark.skipif(not (DONNEES / "moteur.json").exists(), reason="données absentes")
def test_meme_energie_note_et_alerte_que_python():
    """Le bilan d'une centrale déplacée, essayé sur les centrales déjà calculées par Python."""
    centrales = [c for c in json.loads((DONNEES / "centrales.json").read_text()) if c["localisation"] != "à localiser"]
    r = js(f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(DONNEES / 'moteur.json'))})), par = Object.fromEntries(v.v.map(x => [x.cle, x]));"
           "return v.c.map(c => I.completer(M, { ...c, a_recalculer: true }, par));", c=centrales, v=json.loads((DONNEES / "voisins.json").read_text()))
    for c, x in zip(centrales, r):
        assert x["partage_kwh"] == pytest.approx(c["partage_kwh"], rel=2e-3, abs=2), c["id"]
        assert (x["confiance"], sorted(x["alertes"])) == (c["confiance"], sorted(c["alertes"])), c["id"]


def test_completer_ne_touche_pas_une_centrale_non_deplacee():
    assert js("return I.completer(null, v.c, {});", c=BASE) == BASE


def test_choix_gardes_apres_deplacement():
    """Un accord noté avant le déplacement reste enregistré ; trop loin, il est signalé et ne retient plus ce voisin ailleurs."""
    a = {"C1": {"choix": {"a": {"etat": "accord", "qui": "Usine A"}, "loin": {"etat": "accord", "qui": "Usine L"}}}}
    assert js("return A.engagements(v.a, new Map([['C1', new Set(['a', 'b'])]]));", a=a) == {"a": ["C1"]}
    assert js("return A.engagements(v.a, new Map([['C1', new Set(['a', 'loin'])]]));", a=a) == {"a": ["C1"], "loin": ["C1"]}


def test_un_accord_proche_mais_hors_du_cercle_retient_toujours_le_voisin():
    """Le cercle de 2 km peut laisser dehors un voisin tout proche : il n'est pas trop loin, il a dit oui."""
    v = [{"cle": "pres", "x": 0.3, "y": 0}, {"cle": "loin", "x": 2.4, "y": 0}, {"cle": "gros", "x": -0.9, "y": 0}]
    c = {"id": "C1", "x": 0, "y": 0, "localisation": "placée par toi", "voisins": [["gros", 900]]}
    assert sorted(js("return I.portee(v.c, v.v);", c=c, v=v)) == ["gros", "pres"]
    assert js("return I.portee({ ...v.c, localisation: 'à localiser' }, v.v);", c=c, v=v) == ["gros"]


def groupes(*l):
    """Des voisins à l'est ou à l'ouest : trop loin les uns des autres pour un seul cercle."""
    return [{"cle": k, "x": x, "y": 0, "kwh_an": kwh} for k, x, kwh in l]


def test_le_cercle_garde_d_abord_les_voisins_d_accord():
    f = "return I.voisins(0, 0, v.v, v.o, new Set(v.a)).map(([k]) => k).sort();"
    v = groupes(("est", 1.7, 10), ("est2", 1.6, 5), ("ouest", -1.7, 500))
    assert js(f, v=v, o=ORIGINE, a=["est"]) == ["est", "est2"]
    assert js(f, v=v, o=ORIGINE, a=[]) == js(f, v=v, o=ORIGINE, a=["absent"]) == ["ouest"]
    v = groupes(("est", 1.7, 10), ("usine", 1.7, 900), ("ouest", -1.7, 20))
    assert js(f, v=v, o=ORIGINE, a=["est", "ouest"]) == ["ouest"]             # deux accords incompatibles : le plus gros


def test_le_cercle_suit_les_accords_et_revient_sans_eux():
    x = CONTEXTE | {"voisins": groupes(("est", 1.7, 10), ("ouest", -1.7, 500), ("loin", 5, 9e6))}
    c = BASE | {"localisation": "placée par toi", "voisins": [["ouest", 1700]], "partage_kwh": 40}
    r = js("return [['est'], ['ouest'], ['loin'], []].map(a => I.garderAccords(v.c, a, v.x));", c=c, x=x)
    assert [k for k, _ in r[0]["voisins"]] == ["est"] and r[0]["partage_kwh"] is None and r[0]["a_recalculer"] is True
    assert r[0]["depart"] == c                                               # l'estimation de départ reste visible
    assert r[1] == r[2] == r[3] == c                                         # déjà dedans, trop loin, ou aucun accord : rien ne bouge
    perdue = c | {"localisation": "à localiser"}
    assert js("return I.garderAccords(v.c, ['est'], v.x);", c=perdue, x=x) == perdue


def test_un_voisin_pose_entre_dans_le_cercle_ou_reste_dehors():
    """Posé dans le cercle, il y entre sans le déplacer. À l'opposé, il attend d'avoir dit oui."""
    l = groupes(("ouest", -1.7, 500_000)); lieu = lambda x: js("return I.enDegres(v.x, 0, v.o);", x=x, o=ORIGINE)
    c = BASE | {"x": 0, "y": 0, "localisation": "toit", "voisins": [["ouest", 1700]], "partage_kwh": 40}
    f = """const s = I.poses({ x1: v.a }, v.x), x = { ...v.x, voisins: [...v.x.voisins, ...s] }, r = I.accueillir(v.c, s, x), g = I.garderAccords(r, v.oui, x);
        return [r.voisins.map(([k]) => k), g.voisins.map(([k]) => k), Object.keys(r.poses), r.depart, I.rond(r, x), I.rond(v.c, v.x)];"""
    a = {"nom": "Four", "kwh_an": 9_000, "naf2": "10"}
    dedans = js(f, c=c, x=CONTEXTE | {"voisins": l}, a=a | lieu(-.5), oui=[])
    assert dedans[0] == ["ouest", "x1"] == dedans[1] and dedans[2] == ["x1"] and dedans[3] == c and dedans[4] == dedans[5]
    dehors = js(f, c=c, x=CONTEXTE | {"voisins": l}, a=a | lieu(1.7), oui=[])
    assert dehors[0] == ["ouest"] == dehors[1] and dehors[2] == ["x1"]
    assert js(f, c=c, x=CONTEXTE | {"voisins": l}, a=a | lieu(1.7), oui=["x1"])[1] == ["x1"]


def test_sans_lieu_rien_ne_change_et_hors_commune_la_distance_compte():
    a = {"nom": "Four", "kwh_an": 9_000, "naf2": "10"}
    r = js("return [I.poses({ x1: v.a, x2: { ...v.a, lat: 48, lon: 2 } }, v.x), I.accueillir(v.c, [], v.x)];", a=a, c=BASE, x=CONTEXTE)
    assert [(p["cle"], p["jusqua"]) for p in r[0]] == [("x2", 2)] and r[1] == BASE


def test_une_centrale_a_localiser_garde_ses_voisins_poses():
    c = BASE | {"x": 0, "y": 0, "localisation": "à localiser"}
    assert js("return I.accueillir(v.c, [{ cle: 'x1', x: 9, y: 9, kwh_an: 1 }], v.x);", c=c, x=CONTEXTE) == c


def test_le_cercle_lit_les_consommations_corrigees():
    x = CONTEXTE | {"voisins": groupes(("est", 1.7, 10_000), ("ouest", -1.7, 20_000))}
    c = BASE | {"localisation": "placée par toi", "voisins": [["z", 100]]}
    f = "return I.garderAccords(v.c, ['est', 'ouest'], v.x, v.f).voisins.map(([k]) => k);"
    assert js(f, c=c, x=x, f={}) == ["ouest"]
    assert js(f, c=c, x=x, f={"est": 40_000}) == ["est"]
    assert js("return A.consommations({ a: { kwh_an: 5 }, b: { nom: 'B' }, c: { kwh_an: -3 }, d: null });") == {"a": 5}


# Périmètre de 10 ou 20 km, sur dérogation

RURAL = CONTEXTE | {"communes": [CARRE | {"jusqua": 20}, VOISINE | {"jusqua": 10}], "voisins": [
    {"cle": "pres", "x": .5, "y": 0, "kwh_an": 1000, "jusqua": 20}, {"cle": "ville", "x": .6, "y": 0, "kwh_an": 9e6, "jusqua": 2},
    {"cle": "bourg", "x": 4.9, "y": 0, "kwh_an": 5000, "jusqua": 10}, {"cle": "loin", "x": 0, "y": 9.9, "kwh_an": 7000, "jusqua": 20},
    {"cle": "dehors", "x": 10.2, "y": 0, "kwh_an": 7000, "jusqua": 20}]}


def elargir(km, **c):
    return js("return I.elargir(v.c, v.km, v.x);", c=BASE | c, km=km, x=RURAL)


def test_a_10_et_20_km_seules_les_communes_admises():
    """Tous les participants doivent être dans des communes admises : 10 km pour le périurbain et le rural, 20 km pour le rural."""
    dix, vingt = elargir(10), elargir(20)
    assert [k for k, _ in dix["voisins"]] == ["pres", "bourg"] and [k for k, _ in vingt["voisins"]] == ["pres", "loin"]
    assert dix["perimetre"] == 10 and dix["rayon"] == 5 and dix["centre"] == {"x": 0, "y": 0}
    assert dix["origines"] == {"perimetre": "confirmée par toi"} and dix["depart"] == BASE and dix["a_recalculer"] is True


def test_les_voisins_a_2_km_restent_connus():
    """« Revenir au départ » n'efface que ce qui touche ces voisins-là, pas les 300 du grand cercle."""
    assert elargir(20)["proches"] == BASE["voisins"]


def test_perimetre_refuse_si_la_commune_n_y_a_pas_droit():
    assert elargir(20, commune="Lagnieu") == BASE | {"commune": "Lagnieu"}       # périurbaine : 10 km au plus
    assert [elargir(km) == BASE for km in (2, None, 50, "10")] == [True] * 4
    assert js("return [I.jusqua(v.a, v.x.communes), I.jusqua(v.b, v.x.communes), I.jusqua({ commune: 'Ailleurs' }, v.x.communes)];",
              a=BASE, b=BASE | {"commune": "Lagnieu"}, x=RURAL) == [20, 10, 2]


def test_une_centrale_deplacee_suit_sa_nouvelle_commune():
    c = BASE | {"deplacee": True, "x": 3, "y": 0}
    assert js("return I.jusqua(v.c, v.x.communes);", c=c, x=RURAL) == 10


def test_a_10_km_un_accord_hors_du_perimetre_ne_retient_plus_le_voisin():
    f = "return I.portee(I.elargir(v.c, 10, v.x), v.x.voisins);"
    assert js(f, c=BASE | {"localisation": "placée"}, x=RURAL) == ["pres", "bourg"]


def test_le_cercle_de_2_km_dit_ou_il_est():
    x = CONTEXTE | {"voisins": [{"cle": "est", "x": 1.7, "y": 0, "kwh_an": 1000}]}
    r = js("return I.cercle(0, 0, v.x.voisins, v.x.origine);", x=x)
    assert [k for k, _ in r["voisins"]] == ["est"] and .69 < r["centre"]["x"] < 1.01 and abs(r["centre"]["y"]) < .35
    assert js("return I.rond(v.c, v.x);", c=BASE | {"localisation": "placée"}, x=x)["rayon"] == 1


def test_perimetre_enregistre_par_centrale():
    assert js("return ['g_C1_perimetre', 'g_C1_perimetres'].map(i => A.ligneValide(i, { valeur: 10 }));") == [True, False]


def test_accords_par_centrale():
    a = {"C1": {"choix": {"b": {"etat": "accord"}, "a": {"etat": "accord"}, "z": {"etat": "refus"}}}, "C2": {"choix": {"a": {"etat": "refus"}}}, "C3": None}
    assert js("return A.accords(v.a);", a=a) == {"C1": ["a", "b"]}


def test_un_accord_qui_perd_face_a_un_autre_reste_signale(moteur):
    r = suite(moteur, """const w = (k, x, kwh) => ({ ...par.a, cle: k, x, y: 0, kwh_an: kwh }), l = [w('est', 1.7, 10000), w('ouest', -1.7, 20000)], P = Object.fromEntries(l.map(w => [w.cle, w]));
        const c = I.garderAccords({ ...placee, x: 0, y: 0, voisins: [['est', 1700]] }, ['est', 'ouest'], { ...v.x, voisins: l }), oui = k => ({ etat: 'accord', qui: k });
        const e = A.calculer(M, c, P, {}, { choix: { est: oui('Est'), ouest: oui('Ouest') } }, v.prix); return [c.voisins.map(([k]) => k), e.accords, e.eloignes.map(x => x.nom)];""")
    assert r == [["ouest"], 1, ["Est"]]


def test_aucun_siret():
    if (DONNEES / "voisins.json").exists():
        assert not re.search(r"\b\d{14}\b", (DONNEES / "voisins.json").read_text() + (DONNEES / "indices.json").read_text())


# Le reste de l'app : classement, zone, Claude

SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))
VOISIN = {"nom": "Usine A", "mention_nom": "identifiée", "adresse": "RUE A", "commune": "Blyes", "naf2": "10", "secteur": "INDUSTRIE", "forme": "NAF10",
          "confiance": "A", "precision": "numéro", "candidats": [], "lieux": []}
FICHE = BASE | {"voisins": [], "rang": 1, "contrat": "S21 probable", "acc": "oui", "origine_production": "registre", "production": 0, "kwh_an": 300_000, "date_service": None,
                "partage_kwh": 0, "autoconsommation": 0, "plancher": {"prix": [88, 95, 105], "origine": "barème", "source": "S21", "complement": False}}


@pytest.fixture(scope="module")
def moteur(tmp_path_factory):
    f = tmp_path_factory.mktemp("implantation") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {"NAF10": np.ones((12, 3, 96))}, [SOLEIL])))
    return f


def suite(moteur, corps):
    """La fiche de départ, au centre de sa commune et sans voisin, puis la même placée près de l'usine."""
    lon, lat = trace.degres(0.5, 0.2, tuple(ORIGINE))
    x = CONTEXTE | {"voisins": [VOISIN | {"cle": "a", "x": 0.6, "y": 0.2, "kwh_an": 200_000}]}
    code = (f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(moteur))})), S = require({json.dumps(str(APP / 'assistant.js'))}), N = require({json.dumps(str(APP / 'analyse.js'))}), K = require({json.dumps(str(APP / 'calculs.js'))});"
            "const par = Object.fromEntries(v.x.voisins.map(w => [w.cle, w])), placee = I.completer(M, I.appliquer(v.c, { position: v.p }, v.x), par);"
            "const calcul = c => A.calculer(M, c, par, {}, undefined, v.prix), faits = c => N.faits(A.vue(c, calcul(c), new Map()));")
    return js(code + corps, c=FICHE, x=x, p={"lat": lat, "lon": lon}, prix=config.charger()["prix"])


def test_centrale_placee_entre_dans_le_classement(moteur):
    avant, apres, action = suite(moteur, "const l = [v.c, placee].map(calcul); return [l[0].total_kwh, l[1].total_kwh, [v.c, placee].map((c, i) => K.prochaineAction(c, l[i]))];")
    assert avant == 0 and apres > 50_000
    assert "Placer la centrale" in action[0] and "Placer" not in action[1]


def test_eloignes_disent_leur_vraie_distance(moteur):
    r = suite(moteur, """const pres = { ...par.a, cle: 'p', x: placee.x + .34, y: placee.y }, loin = { ...par.a, cle: 'l', x: placee.x, y: placee.y + 3.4 };
        return A.calculer(M, placee, { ...par, p: pres, l: loin }, {}, { choix: { p: { etat: 'accord', qui: 'CEVA' }, l: { etat: 'refus', qui: 'Loin' } } }, v.prix).eloignes;""")
    assert [(e["nom"], round(e["km"], 2)) for e in r] == [("CEVA", 0.34), ("Loin", 3.4)]


def test_le_rang_suit_la_nouvelle_energie():
    """Mêmes règles que classement.trier : tranche d'énergie, contrat, confiance, énergie."""
    L = lambda i, rang, mwh, **p: {"id": i, "rang": rang, "partage_kwh": mwh * 1000, "interet": 2, "confiance": "B"} | p
    code = "const K = require(" + json.dumps(str(APP / "calculs.js")) + "); return K.classer(v.l, [50, 150, 400]).map(c => c.id).join('');"
    assert js(code, l=[L("a", 1, 900), L("b", 2, 500), L("c", 3, 200), L("d", 4, 20)]) == "abcd"
    assert js(code, l=[L("a", 1, 100), L("b", 2, 500), L("c", 3, 200), L("d", 4, 20)]) == "bcad"
    assert js(code, l=[L("a", 1, 500), L("b", 2, 450, interet=3), L("c", 3, 460, confiance="A")]) == "bca"
    assert js(code, l=[L("a", 2, 500), L("b", 1, 500)]) == "ba"
    assert js(code, l=[L("a", 1, 500), {**L("b", 2, 0), "partage_kwh": None}, L("c", 3, 600)]) == "abc"      # calcul pas fini : ordre de départ
    donnees = DONNEES / "centrales.json"
    if donnees.exists():
        l, r = json.loads(donnees.read_text()), json.loads((DONNEES / "reglages.json").read_text())
        assert js(code.replace("[50, 150, 400]", "v.t").replace("c.id).join('')", "c.rang)"), l=l, t=r["tranches_mwh"]) == [c["rang"] for c in l]


def test_repartition_de_zone_avec_la_nouvelle_position(moteur):
    r = suite(moteur, "const etat = c => ({ centrales: [c], moteur: M, par, faits: {}, affinages: {}, engages: {}, prix: v.prix, tri: {}, portee: new Map() }); return Promise.all([v.c, placee].map(c => S.zone(etat(c), async () => {})));")
    assert [z["localiser"]["nombre"] for z in r] == [1, 0]
    assert r[0]["lignes"] == [] and [(l["id"], l["voisins"]) for l in r[1]["lignes"]] == [("C1", 1)]


def test_claude_lit_position_confirmee(moteur):
    f = suite(moteur, "return faits(placee);")
    assert "- Position : confirmée par le prospecteur" in f and "10 ou 20 km : à recalculer" in f and "A, consommation mesurée" in f


def test_centrale_a_localiser_reste_douteuse(moteur):
    f = suite(moteur, "return faits(v.c);")
    assert "- Position : inconnue" in f and "D, douteuse" in f and "confirmée" not in f


# ---------- Le meilleur cercle : celui qui rapporte le plus au producteur ----------
# a et b ne tiennent pas dans un même cercle de 2 km : le cercle habituel prend b, le plus gros consommateur.
DEUX = CONTEXTE | {"voisins": [{"cle": "a", "x": -1.2, "y": 0, "kwh_an": 1000}, {"cle": "b", "x": 1.2, "y": 0, "kwh_an": 5000}]}
ICI = BASE | {"localisation": "placée par toi", "voisins": [["b", 1200]]}
JUGER = "const juger = l => [l.some(([k]) => k === 'a') ? 1000 : l.length ? 10 : 0, 0];"


def optimiser(c=ICI, x=DEUX, accords=()):
    return js(JUGER + "return I.optimiser(v.c, v.x, new Set(v.a), juger, 200);", c=c, x=x, a=list(accords))


def test_le_meilleur_cercle_est_celui_qui_rapporte_pas_celui_qui_consomme():
    r = optimiser()
    assert [k for k, _ in r["voisins"]] == ["a"] and r["gain"] == [1000, 0] and r["avant"] == [10, 0]
    assert r["de"] == [0, 0] and r["x"] < 0 and r["x"] ** 2 + r["y"] ** 2 <= 1.001      # la centrale reste dans le cercle


def test_un_accord_reste_dans_le_cercle_propose():
    assert optimiser(accords=["b"]) is None


def test_rien_a_proposer_sans_gain_en_plus_ni_pour_une_centrale_mal_placee():
    assert js("return I.optimiser(v.c, v.x, new Set(), () => [10, 0], 200);", c=ICI, x=DEUX) is None
    assert js("return I.optimiser(v.c, v.x, new Set(), () => null, 200);", c=ICI, x=DEUX) is None
    assert optimiser(c=ICI | {"localisation": "à localiser"}) is None and optimiser(c=ICI | {"commune_seule": True}) is None
    assert optimiser(c=ICI | {"perimetre": 10}) is None


def test_a_gain_egal_dans_le_cas_prudent_le_complement_garde_departage():
    r = js("return I.optimiser(v.c, v.x, new Set(), l => [0, l.some(([k]) => k === 'a') ? 500 : 1], 200);", c=ICI, x=DEUX)
    assert [k for k, _ in r["voisins"]] == ["a"] and r["gain"] == [0, 500]


def test_un_gain_de_moins_de_200_euros_par_an_ne_vaut_pas_un_deplacement():
    r = js("return I.optimiser(v.c, v.x, new Set(), l => [l.some(([k]) => k === 'a') ? 209 : 10, 0], 200);", c=ICI, x=DEUX)
    assert r is None


def test_passer_d_une_perte_a_aucun_voisin_n_est_pas_un_gain():
    """Une perte, on ne la subit pas : on ne monte pas l'opération. La remplacer par zéro n'apporte rien."""
    r = js("return I.optimiser(v.c, v.x, new Set(), l => l.some(([k]) => k === 'a') ? [0, 10100] : [-2592, 10774], 200);", c=ICI, x=DEUX)
    assert r is None


def test_tous_les_cercles_differents_sont_essayes():
    loin = [{"cle": f"g{i}", "x": 1.9 * np.cos(i / 40 * 6.283), "y": 1.9 * np.sin(i / 40 * 6.283), "kwh_an": 9000 - i} for i in range(40)]
    x = DEUX | {"voisins": loin + [{"cle": "a", "x": -1.2, "y": 0.0, "kwh_an": 1}]}
    r = js("let n = 0; const vus = new Set(); I.optimiser(v.c, v.x, new Set(), l => { vus.add(l.map(q => q[0]).join()); return [0, 0]; }, 200); return vus.size;", c=ICI | {"voisins": []}, x=x)
    assert r > 61


def test_les_voisins_se_retrouvent_depuis_le_centre_garde():
    """La liste enregistrée n'est qu'une image : au calcul suivant, un nouveau voisin dans le cercle doit y entrer."""
    neuf = DEUX | {"voisins": DEUX["voisins"] + [{"cle": "neuf", "x": -1.0, "y": 0.1, "kwh_an": 10}]}
    r = js(JUGER + "const o = I.optimiser(v.c, v.x, new Set(), juger, 200); return [o.voisins, I.recercler(o, v.c, v.x).voisins, I.recercler(o, v.c, v.n).voisins, I.recercler(o, { ...v.c, x: 3 }, v.n) === o, I.recercler({ m: 'x' }, v.c, v.x)];", c=ICI, x=DEUX, n=neuf)
    assert r[0] == r[1] and sorted(k for k, _ in r[2]) == ["a", "neuf"] and r[3] and r[4] == {"m": "x"}


def test_un_accord_pese_sa_consommation_corrigee():
    """Deux accords qui ne tiennent pas ensemble : on garde celui que la fiche garde, avec la consommation que tu as notée."""
    r = js("return ['a', 'b'].map(k => I.optimiser(v.c, v.x, new Set(['a', 'b']), l => [l.some(([q]) => q === k) ? 1000 : 10, 0], 200, { [k]: 9e6 })?.voisins.map(q => q[0]));", c=ICI | {"voisins": []}, x=DEUX)
    assert "a" in r[0] and "b" in r[1] and "b" not in r[0]


def test_position_probable_plafonne_la_note_recalculee():
    """La même règle que Python : une position seulement probable ne dépasse pas C, confirmée elle retrouve sa note."""
    code = """const M = { partage: (c, v) => ({ total_kwh: 10, autoconsommation: 1, par: { a: 10 } }) }, par = { a: { cle: 'a', confiance: 'A', precision: 'numéro' } };
    return ['position probable', 'placée par toi', 'à localiser'].map(localisation => I.completer(M, { a_recalculer: true, voisins: [['a', 10]], alertes: [], localisation }, par).confiance);"""
    assert js(code) == ["C", "A", "D"]


# ---------- 20 km avec un service d'incendie et de secours, sans dérogation (L. 315-2 du code de l'énergie) ----------

SDIS = RURAL | {"casernes": [{"nom": "Centre de Secours de Lagnieu", "x": 3, "y": 0}, {"nom": "Loin", "x": 10.2, "y": 0}], "regles": {"perimetre": {"diametre_km": 2, "puissance_kw": 5000, "pompiers_km": 20}}}


def test_un_sdis_ouvre_vingt_kilometres_dans_toute_commune():
    """Sans condition de commune : même les voisins d'une commune trop urbaine entrent."""
    c = js("return I.elargir(v.c, 'sdis', v.x);", c=BASE | {"commune": "Lagnieu"}, x=SDIS)
    assert c["perimetre"] == 20 and c["rayon"] == 10 and c["sdis"]["nom"] == "Centre de Secours de Lagnieu" and c["sdis"]["km"] == 3
    assert {v[0] for v in c["voisins"]} == {"pres", "ville", "bourg", "loin"}


def test_sans_sdis_assez_proche_on_reste_a_deux_kilometres():
    """Les participants les plus éloignés : 20 km. Une caserne à plus de 10 km de la centrale sort du cercle."""
    for casernes in ([], [SDIS["casernes"][1]], None):
        assert js("return I.elargir(v.c, 'sdis', v.x);", c=BASE, x=SDIS | {"casernes": casernes}) == BASE


def test_une_derogation_ne_porte_pas_de_sdis():
    assert "sdis" not in js("return I.elargir(v.c, 20, v.x);", c=BASE, x=SDIS)


def test_dans_une_boucle_le_sdis_vaut_pour_tous_les_producteurs():
    a, b = BASE | {"commune": "Lagnieu", "localisation": "confirmée"}, BASE | {"id": "C2", "commune": "Lagnieu", "localisation": "confirmée", "x": 4}
    f = "const c = I.elargir(v.a, v.km, v.x), r = I.former(c, [v.b], {}, v.x); return [r.producteurs.length, r.hors.map(h => h.raison), (r.voisins || []).map(l => l[0]).sort()];"
    assert js(f, a=a, b=b, km="sdis", x=SDIS) == [2, [], ["bourg", "loin", "pres", "ville"]]
    assert js(f, a=a, b=b, km=None, x=SDIS)[0] == 1      # à 2 km, le second est trop loin
    loin = SDIS | {"casernes": [{"nom": "Ouest", "x": -9.5, "y": 0}]}      # la caserne doit tenir dans le cercle de la boucle
    assert js(f, a=a, b=b | {"x": 12}, km="sdis", x=loin)[0] == 1


def test_le_perimetre_se_dit_sans_derogation_avec_un_sdis():
    assert js("const K = require('%s'); return [K.droit({ perimetre: 20, sdis: { nom: 'X' } }), K.droit({ perimetre: 10 }), K.droit({})];" % (APP / "calculs.js")) == [
        "avec un service d'incendie et de secours, sans dérogation", "sur dérogation", ""]


BOUCLE_SDIS = "const c = I.elargir(v.a, 'sdis', v.x), r = I.former(c, [v.b], {}, v.x); return { n: r.producteurs.length, raison: r.hors.map(h => h.raison), sdis: r.sdis?.nom, km: r.sdis?.km, centre: r.centre };"


def en_boucle(xb, *casernes):
    a, b = (BASE | {"id": i, "commune": "Lagnieu", "localisation": "confirmée", "x": x} for i, x in (("C1", 0), ("C2", xb)))
    return js(BOUCLE_SDIS, a=a, b=b, x=SDIS | {"casernes": [{"nom": n, "x": x, "y": 0} for n, x in casernes]})


def test_la_caserne_nommee_est_dans_le_cercle_de_la_boucle():
    """La plus proche de la première centrale peut sortir du cercle quand la boucle le décale."""
    r = en_boucle(16, ("Ouest", -4), ("Est", 9))
    assert (r["n"], r["sdis"], r["km"]) == (2, "Est", 9) and abs(r["centre"]["x"] - 8) < .1


def test_le_cercle_se_decale_pour_prendre_la_caserne():
    r = en_boucle(12, ("Ouest", -7))      # 19 km entre les deux plus éloignés : permis
    assert (r["n"], r["sdis"]) == (2, "Ouest") and abs(r["centre"]["x"] - 2.5) < .1


def test_une_boucle_trop_large_pour_les_pompiers_le_dit():
    assert en_boucle(12, ("Ouest", -9))["raison"] == ["Trop loin des pompiers : 20 km au plus entre tous"]
    assert en_boucle(21, ("Est", 5))["raison"] == ["Trop loin : 21 km"]


def test_la_boucle_porte_sa_caserne():
    r = js("const B = require('%s'); const p = { ...v.a, plancher: {}, production: 1 }; return B.assembler({ reunir: () => 1 }, { ...p, sdis: { nom: 'Ouest' } }, { producteurs: [p, { ...p, id: 'C2' }], voisins: [], centre: {}, rayon: 10, sdis: { nom: 'Est' } }).sdis.nom;" % (APP / "boucle.js"), a=BASE)
    assert r == "Est"
