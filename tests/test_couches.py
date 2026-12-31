"""Les couches de la carte : ce qui est affiché, retenu d'une visite à l'autre, et ce qu'on touche."""
import json
import subprocess

from prospection import config

COUCHES = config.RACINE / "app" / "couches.js"


def js(corps):
    code = (f"const Couches = require({json.dumps(str(COUCHES))}); const memoire = {{}};"
            "const neuf = () => Couches({ lire: (k, d) => k in memoire ? JSON.parse(memoire[k]) : d, garder: (k, v) => { memoire[k] = JSON.stringify(v); } });"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_au_depart_les_futures_centrales_sont_masquees():
    vues = js("const c = neuf(); return Object.fromEntries(c.liste().map(x => [x.nom, c.visible(x.nom)]));")
    assert vues == {"photo": True, "centrales": True, "localiser": True, "voisins": True, "cercle": True, "sdis": True,
                    "indice": False, "cadre": False, "friche": False, "parking": False, "immeuble": False, "borne": False}


def test_couches_retenues():
    assert js("const a = neuf(); a.basculer('friche'); a.basculer('centrales'); a.opacite(0.4); const b = neuf();"
              "return [b.visible('friche'), b.visible('centrales'), b.visible('cadre'), b.opacite()];") == [True, False, False, 0.4]


def test_memoire_abimee_ignoree():
    assert js("memoire['couches-2'] = JSON.stringify({ vues: { friche: 'oui', inconnue: true, cadre: true }, opacite: 'x' }); const c = neuf();"
              "return [c.visible('friche'), c.visible('cadre'), c.visible('inconnue'), c.opacite()];") == [False, True, False, 1]
    assert js("memoire['couches-2'] = '[]'; return neuf().visible('centrales');") is True


def test_opacite_bornee():
    assert js("const c = neuf(); c.opacite(7); const a = c.opacite(); c.opacite(0); return [a, c.opacite()];") == [1, 0.2]


def test_clic_prend_l_objet_du_dessus():
    """Dessinés dans l'ordre de la liste : le dernier est au-dessus."""
    assert js("const o = [{ id: 'grand', x: 0, y: 0, r: 30 }, { id: 'petit', x: 5, y: 0, r: 6 }];"
              "const c = neuf(); return [c.sous(6, 0, o)?.id, c.sous(-20, 0, o)?.id, c.sous(200, 0, o)];") == ["petit", "grand", None]


def test_doigt_a_cote_prend_le_plus_proche():
    assert js("const o = [{ id: 'a', x: 0, y: 0, r: 5 }, { id: 'b', x: 30, y: 0, r: 5 }];"
              "const c = neuf(); return [c.sous(12, 0, o, 12)?.id, c.sous(12, 0, o)];") == ["a", None]


def test_centrale_deja_la():
    """Un parking peut déjà avoir ses ombrières : on le dit. Une centrale à localiser ne prouve rien."""
    assert js("const C = [{ nom: 'STVA', x: 1, y: 1, localisation: 'placée' }, { nom: 'Vague', x: 1, y: 1.1, localisation: 'à localiser' }];"
              "return [Couches.deja({ x: 1.2, y: 1 }, C).map(c => c.nom), Couches.deja({ x: 2, y: 1 }, C)];") == [["STVA"], []]


def test_un_compteur_s_ecarte_des_centrales():
    pris = [[-12, -12, 12, 12]]
    dx, dy = js(f"return Couches.degager(0, 0, 9, {pris});")
    assert max(abs(dx), abs(dy)) >= 21 and (dx ** 2 + dy ** 2) ** .5 <= 44
    assert js(f"return Couches.degager(100, 0, 9, {pris});") == [0, 0]


def test_un_compteur_sans_place_reste_chez_lui():
    assert js("return Couches.degager(0, 0, 9, [[-500, -500, 500, 500]]);") == [0, 0]


def test_un_nom_prend_la_premiere_place_libre():
    pris = [[-10, 10, 10, 30]]
    assert js(f"return Couches.poser(0, 0, 30, {pris});") == [0, -19]
    assert js("return Couches.poser(0, 0, 30, []);") == [0, 19]
    assert js("return Couches.poser(0, 0, 30, [[-500, -500, 500, 500]]);") is None


def test_la_photo_cochee_se_voit_a_tous_les_zooms():
    """Couche cochée = photo visible, même sur toute la zone ou à 20 km. De loin, elle est seulement adoucie."""
    assert js("return [5, 12, 45, 77.5, 110, 400].map(k => +Couches.fondu(k).toFixed(3));") == [0.75, 0.75, 0.75, 0.875, 1, 1]


def test_le_cercle_remplit_l_ecran():
    """2 km de large sur un écran de 500 points : le cercle en prend 4 cinquièmes."""
    assert js("return [Couches.echelle(1, 500, 700), Couches.echelle(5, 500, 700), Couches.echelle(1, 375, 240)];") == [200, 40, 96]


def test_les_voisins_au_meme_endroit_font_un_seul_point():
    """Dix entreprises placées au milieu de la même rue ne s'empilent plus en taches grises."""
    r = js("return Couches.grouper([{ cle: 'a', x: 1, y: 1, kwh_an: 5 }, { cle: 'b', x: 1.004, y: 1, kwh_an: 9 }, { cle: 'c', x: 2, y: 1, kwh_an: 3 }, { cle: 'sans' }], 200)"
           ".map(g => [g.cle, g.nombre, g.x]);")
    assert r == [["b", 2, 1.004], ["c", 1, 2]]


def test_un_groupe_ne_change_pas_l_ordre_recu():
    assert js("const l = [{ cle: 'a', x: 1, y: 1, kwh_an: 1 }, { cle: 'b', x: 1, y: 1, kwh_an: 2 }]; Couches.grouper(l, 10); return l.map(v => v.cle);") == ["a", "b"]


def test_photo_visible_au_depart():
    assert js("return neuf().visible('photo');") is True


def test_les_anciens_choix_sont_repris_sauf_la_photo():
    assert js("memoire.couches = JSON.stringify({ vues: { friche: true, photo: false }, opacite: .5 }); const c = neuf(); return [c.visible('friche'), c.visible('photo'), c.opacite()];") == [True, True, 0.5]
