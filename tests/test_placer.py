"""Placer une centrale sur la photo : rien ne s'enregistre sans « C'est ici », et tout s'annule."""
import json
import subprocess

from prospection import config, trace

APP = config.RACINE / "app"
ORIGINE = [5.3, 45.9]
CONTEXTE = {"origine": ORIGINE, "voisins": [], "communes": [{"nom": "Blyes", "d": "M-2 -2L2 -2L2 2L-2 2Z"}, {"nom": "Lagnieu", "d": "M2 -2L6 -2L6 2L2 2Z"}]}
C = {"id": "C1", "nom": "TOIT", "commune": "Blyes", "kw": 1250, "date_service": "2026-03-05", "localisation": "à localiser", "x": 0, "y": 0}
PISTES = [{"x": 1, "y": 0.5, "lat": 45.8955, "lon": 5.3129, "source": "toit", "kwc": 1200, "raison": "Panneaux vus sur photo dès 2024, environ 1 200 kWc"},
          {"x": 3, "y": 0, "lat": 45.9, "lon": 5.3387, "source": "repere", "kwc": None, "raison": "Repéré le 24/12, probable : seul toit restant"}]
DETAIL = {"credit": "Photo © IGN, 2026", "edition": 2026, "communes": {"Blyes": ["a.jpg"]}, "dalles": [{"fichier": "a.jpg", "x0": 0, "y0": 0, "x1": 1, "y1": 1}, {"fichier": "b.jpg", "x0": 9, "y0": 9, "x1": 10, "y1": 10}]}


def js(corps, **valeurs):
    v = {"c": C, "pistes": PISTES, "x": CONTEXTE, "lignes": {}, "detail": DETAIL} | valeurs
    code = ("globalThis.matchMedia = () => ({ matches: false });"
            f"const P = require({json.dumps(str(APP / 'placer.js'))}), O = require({json.dumps(str(APP / 'outils.js'))}), v = JSON.parse(require('fs').readFileSync(0)), ecrits = [];"
            "const neuf = () => P.creer({ centrale: v.c, pistes: v.pistes, contexte: v.x, lignes: () => v.lignes, ecrire: l => ecrits.push(l) });"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_ouvrir_n_enregistre_rien():
    assert js("const p = neuf(); return [ecrits, p.point(), p.confirmer(), ecrits];") == [[], None, None, []]


def test_toucher_un_repere_n_enregistre_rien():
    assert js("const p = neuf(); p.choisir(0); p.poser(0.2, 0.1); p.choisir(1); p.aucun(); return ecrits;") == []


def test_c_est_ici_enregistre_la_position_de_la_piste():
    assert js("const p = neuf(); p.choisir(0); p.confirmer(); return ecrits;") == [{"g_C1_position": {"valeur": {"lat": 45.8955, "lon": 5.3129}}}]


def test_point_libre_enregistre_la_ou_il_est():
    [ligne] = js("const p = neuf(); p.choisir(0); p.poser(-1.25, 0.4); p.confirmer(); return ecrits;")
    v = ligne["g_C1_position"]["valeur"]
    assert trace.km(v["lon"], v["lat"], tuple(ORIGINE)) == [-1.25, 0.4]


def test_annuler_remet_l_ancienne_position():
    """Sans position d'avant, la ligne s'efface ; sinon, l'ancienne revient."""
    assert js("const p = neuf(); p.choisir(0); return p.confirmer();") == {"g_C1_position": {"valeur": None}}
    avant = {"g_C1_position": {"valeur": {"lat": 45.9, "lon": 5.31}, "le": "2026-12-26T10:00:00Z"}}
    assert js("const p = neuf(); p.choisir(0); return p.confirmer();", lignes=avant) == {"g_C1_position": {"valeur": {"lat": 45.9, "lon": 5.31}}}


def test_hors_commune_avertit():
    r = js("const p = neuf(), l = [p.avis()]; p.poser(1, 1); l.push(p.avis()); p.choisir(1); l.push(p.avis()); return [l, !!p.confirmer()];")
    assert r[0][:2] == [None, None] and r[0][2]["bloque"] is False and "Lagnieu" in r[0][2]["texte"] and "Blyes" in r[0][2]["texte"] and r[1] is True


def test_hors_zone_refuse():
    r = js("const p = neuf(); p.poser(50, 50); return [p.avis(), p.confirmer(), ecrits];")
    assert r[0]["bloque"] is True and r[1:] == [None, []]


def test_aucun_ne_convient_retire_les_pistes_et_le_choix():
    assert js("const p = neuf(); p.choisir(0); p.aucun(); return [p.pistes().length, p.point()];") == [0, None]
    assert js("const p = neuf(); p.poser(1, 1); p.aucun(); return p.point();") == {"x": 1, "y": 1}      # le point posé à la main reste


def test_photo_absente_garde_la_carte():
    assert js("return P.dalles(v.detail, 'Blyes').map(d => d.fichier);") == ["a.jpg"]
    assert js("return [P.dalles(null, 'Blyes'), P.dalles(v.detail, 'Ailleurs')];") == [[], []]
    assert "Photo indisponible" in js("return P.panneau(neuf(), { ...O, detail: null, reste: 0 });")
    assert js("const p = neuf(); p.poser(1, 1); return !!p.confirmer();") is True


def test_dit_quand_la_photo_fine_manque_dans_la_commune():
    dire = "return P.panneau(neuf(), { ...O, detail: v.detail, reste: 0 });"
    assert "Photo IGN 2026" in js(dire) and "floute" in js(dire)
    sans = js(dire, detail=DETAIL | {"communes": {}})
    assert "Photo IGN 2026" not in sans and "plus ancienne" in sans and "peut manquer sur la photo" in sans


def test_centrale_recente_peut_manquer_sur_la_photo():
    dire = "return P.panneau(neuf(), { ...O, detail: v.detail, reste: 0 });"
    assert "peut manquer sur la photo" in js(dire)
    assert "peut manquer" not in js(dire, c=C | {"date_service": "2023-03-05"})


def test_nom_avec_html_affiche_comme_texte():
    mauvais = '<img src=x onerror=alert(1)>'
    html = js("const p = neuf(); return P.entete(v.c, O) + P.panneau(p, { ...O, detail: v.detail, reste: 2 });",
              c=C | {"nom": mauvais, "commune": mauvais}, pistes=[PISTES[0] | {"raison": mauvais}])
    assert "<img" not in html and html.count("&lt;img") >= 3


def test_bouton_principal_ferme_tant_que_rien_n_est_choisi():
    r = js("const p = neuf(), dire = () => /data-act=\"placer-ici\"[^>]*disabled/.test(P.panneau(p, { ...O, detail: v.detail, reste: 0 })), l = [dire()]; p.poser(1, 1); l.push(dire()); p.poser(50, 50); l.push(dire()); return l;")
    assert r == [True, False, True]


def test_centrale_suivante_les_plus_puissantes_d_abord():
    l = [C | {"id": "a", "kw": 100}, C | {"id": "b", "kw": 900}, C | {"id": "c", "kw": 500, "localisation": "nom retrouvé"}, C | {"id": "d", "kw": 700}]
    assert js("return [P.suivantes(v.l, new Set()).map(c => c.id), P.suivantes(v.l, new Set(['b'])).map(c => c.id)];", l=l) == [["b", "d", "a"], ["d", "a"]]


def test_centrales_passees_reviennent_a_la_fin():
    l = [{"id": i, "kw": kw, "localisation": "à localiser"} for i, kw in (("a", 300), ("b", 200), ("c", 100))] + [{"id": "z", "kw": 900, "localisation": "toit"}]
    r = js("const s = (...p) => P.suivantes(v.l, new Set(p[0]), p[1]).map(c => c.id).join(''); return [s([]), s(['a']), s(['a', 'b'], 'b'), s(['a', 'b', 'c'], 'c'), s([], 'a')];", l=l)
    assert r == ["abc", "bc", "c", "ab", "bc"]


# Ajouter une centrale

X2 = CONTEXTE | {"baremes": {"tranches": [], "depuis": [], "sans_date": []}, "regles": {"puissance_min_kw": 36, "puissance_max_kw": 5000}}
AJOUT = "const a = P.ajouter({ contexte: v.x2, centrales: v.la || [], ecrire: l => ecrits.push(l) });"


def test_ajouter_n_enregistre_rien_avant_le_geste():
    assert js(AJOUT + "a.poser(0.5, 0.5); a.noter('nom', 'Toit'); a.noter('kw', '250'); a.noter('date', '2024-06-15'); return [ecrits, a.point()];", x2=X2) == [[], {"x": 0.5, "y": 0.5}]


def test_ajouter_enregistre_une_seule_ligne_et_s_annule():
    [ecrits, r] = js(AJOUT + "a.poser(0.5, 0.5); a.noter('nom', ' Toit '); a.noter('kw', '1 250,5'); const r = a.confirmer(); return [ecrits, r];", x2=X2)
    [(cle, ligne)] = ecrits[0].items()
    assert cle == "n_" + r["id"] and r["avant"] == {cle: {"valeur": None}} and len(ecrits) == 1
    v = ligne["valeur"]
    assert (v["nom"], v["kw"], v["mise_en_service"]) == ("Toit", 1250.5, None) and trace.km(v["lon"], v["lat"], tuple(ORIGINE)) == [0.5, 0.5]


def test_ajouter_dit_ce_qui_manque():
    r = js(AJOUT + "const l = [a.confirmer()]; a.poser(0.5, 0.5); l.push(a.confirmer()); a.noter('kw', '20'); l.push(a.confirmer()); a.noter('kw', '40'); a.noter('date', '1890-01-01'); l.push(a.confirmer()); return [l, ecrits];", x2=X2)
    assert [x["champ"] for x in r[0]] == ["lieu", "kw", "kw", "date"] and r[1] == [] and "36" in r[0][2]["erreur"]


def test_un_producteur_sans_nom_est_non_identifie():
    la = [C | {"nom": "Producteur non identifié", "x": 9, "y": 9}]
    f = AJOUT + "a.poser(0.5, 0.5); a.noter('kw', '100'); a.confirmer(); return Object.values(ecrits[0])[0].valeur.nom;"
    assert js(f, x2=X2) == "Producteur non identifié" and js(f, x2=X2, la=la) == "Producteur non identifié 2"


def test_poser_un_voisin_sur_la_photo():
    f = "const a = P.situer({ centrale: { id: 'c', x: 0, y: 0, commune: 'Blyes', ...v.plus }, voisin: { cle: 'x1', nom: 'Four' }, contexte: v.x2 }); const l = [a.confirmer()]; for (const p of v.points) { a.poser(...p); l.push([a.avis(), a.confirmer()]); } return l;"
    r = js(f, x2=X2, plus={}, points=[[.5, 0], [2.5, 0], [50, 50]])
    assert r[0] is None and r[1][0] is None and trace.km(r[1][1]["lon"], r[1][1]["lat"], tuple(ORIGINE)) == [.5, 0]
    assert r[2][0]["bloque"] is False and "2,5 km" in r[2][0]["texte"] and r[2][1]
    assert r[3][0]["bloque"] is True and r[3][1] is None
    rural, urbain = (X2 | {"communes": [k | {"jusqua": j} for k in X2["communes"]]} for j in (20, 2))
    assert js(f, x2=rural, plus={"perimetre": 10}, points=[[2.5, 0]])[1][0] is None
    assert "urbaine" in js(f, x2=urbain, plus={"perimetre": 10}, points=[[2.5, 0]])[1][0]["texte"] and js(f, x2=urbain, plus={"perimetre": 20, "sdis": {}}, points=[[2.5, 0]])[1][0] is None
    html = js("const a = P.situer({ centrale: { id: 'c', x: 0, y: 0 }, voisin: { cle: 'x1', nom: '<b>Four' }, contexte: v.x2 }); return P.entete(a.centrale, O, a.voisin) + P.panneau(a, { ...O, detail: v.detail, reste: 3 });", x2=X2)
    assert "<b>Four" not in html and "&lt;b&gt;Four" in html and "disabled" in html and "Centrale suivante" not in html

def test_ajouter_hors_zone_refuse_et_voisine_avertit():
    la = [C | {"nom": "DEJA LA", "x": 0.1, "y": 0.1, "localisation": "toit"}, C | {"nom": "PERDUE", "x": 0.1, "y": 0.1}]
    r = js(AJOUT + "a.noter('nom', 'T'); a.noter('kw', '40'); a.poser(50, 50); const l = [a.avis(), a.confirmer()]; a.poser(0.2, 0.1); l.push(a.avis(), !!a.confirmer().id); a.poser(3, 0); l.push(a.avis()); return l;", x2=X2, la=la)
    assert r[0]["bloque"] is True and r[1]["champ"] == "lieu"
    assert r[2]["bloque"] is False and "DEJA la" in r[2]["texte"] and "PERDUE" not in r[2]["texte"].split("300 m")[1].split(".")[0] and r[3] is True and r[4] is None


def test_formulaire_garde_le_texte_et_l_echappe():
    html = js(AJOUT + "a.poser(0.5, 0.5); a.noter('nom', '\"><img src=x>'); a.noter('kw', '99'); return P.panneau(a, { ...O, detail: v.detail, reste: 3 });", x2=X2)
    assert "<img" not in html and 'value="99"' in html and "Blyes" in html and "Centrale suivante" not in html and "stim" in html


def test_deplacer_une_centrale_ajoutee_ne_parle_pas_du_registre():
    assert js("const p = neuf(); p.poser(3, 0); return p.avis();", c=C | {"ajoutee": True}) is None


def test_ajouter_previent_si_la_commune_a_des_centrales_a_placer():
    """Elle est peut-être déjà au registre, sans position : la placer évite de la compter deux fois."""
    la = [C | {"id": f"C{i}", "nom": f"PERDUE {i}", "kw": 100 * i} for i in range(1, 6)] + [C | {"nom": "AILLEURS", "commune": "Lagnieu"}, C | {"nom": "SUE", "localisation": "toit", "x": 5, "y": 5}]
    r = js(AJOUT + "a.poser(0.2, 0.1); return a.avis();", x2=X2, la=la)
    assert r["bloque"] is False and "5 centrales" in r["texte"] and "Perdue 5, Perdue 4, Perdue 3" in r["texte"] and "PERDUE 1" not in r["texte"] and "AILLEURS" not in r["texte"] and "SUE" not in r["texte"]


def test_le_curseur_de_prix_n_ecrase_pas_la_liste_des_pistes():
    """Bug du 31/12/2026 : le curseur du lot 1 portait le même nom de style, et le texte des pistes n'avait plus que 44 px."""
    from pathlib import Path
    app = Path(__file__).parent.parent / "app"
    page, vue = (app / "index.html").read_text(), (app / "prix-vue.js").read_text()
    assert ".piste{position:relative" not in page and ".piste input" not in page
    assert 'class="glisse"' in vue and ".glisse{position:relative;height:44px}" in page
