"""La séance de noms : un site à la fois, le plus gros d'abord. Rien n'est nommé sans un geste de Florent, et tout s'annule."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(corps, **v):
    code = (f"const S = require({json.dumps(str(APP / 'seance.js'))}), K = require({json.dumps(str(APP / 'calculs.js'))}), A = require({json.dumps(str(APP / 'affinage.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()) ?? 'null')")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def site(cle="a", kwh=900_000, **champs):
    return {"cle": cle, "nom": None, "mention_nom": "inconnue", "adresse": "650 AVENUE DES BERGERIES", "commune": "Saint-Vulbas", "naf2": "10", "kwh_an": kwh, "precision": "rue", "confiance": "A",
            "candidats": [], "lieux": [], "pistes": [{"nom": "BARILLA", "indice": "même rue", "forte": False}, {"nom": "VANDEMOORTELE", "indice": "même rue, au 760", "forte": False}]} | champs


def texte(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).replace("\u202f", " ").replace("\u00a0", " ").strip()


def test_les_plus_gros_d_abord_et_seulement_ceux_a_portee_d_une_centrale():
    l = [site("petit", 1000), site("gros", 9e6), site("loin", 9e7), site("connu", 8e6, mention_nom="identifiée", nom="X"), site("probable", 5e6, mention_nom="probable", nom="Y"), site("nomme", 7e6)]
    r = js("return S.file(v.l, { nomme: { nom: 'Z' } }, {}, k => k !== 'loin').map(x => x.cle)", l=l)
    assert r == ["gros", "probable", "petit"]


def test_ceux_qu_il_ne_sait_pas_reviennent_a_la_fin():
    r = js("return S.file(v.l, {}, { b: { passe: '2026-12-27' } }, () => true).map(x => x.cle)", l=[site("a", 5), site("b", 9)])
    assert r == ["a", "b"]


def test_je_ne_sais_pas_fait_le_tour_de_tous_les_sites():
    """Une fois tous passés, c'est le plus anciennement passé qui revient, pas toujours le plus gros."""
    r = js("""const q = {}, vus = []; for (let i = 0; i < 7; i++) { const s = S.file(v.l, {}, q, () => true)[0]; vus.push(s.cle); q[s.cle] = { passe: `2026-12-27T10:0${i}:00.000Z` }; } return vus.join("")""", l=[site("A", 9), site("B", 5), site("C", 1)])
    assert r == "ABCABCA"


def test_annuler_ne_defait_que_sa_propre_reponse():
    """Entre la réponse et « Annuler », un autre appareil a pu répondre aussi."""
    r = js("const r = S.non(v.s, 'B', { q_a_ecartes: { valeur: ['A'] } }); return [S.annuler(r, { q_a_ecartes: { valeur: ['A', 'B', 'AILLEURS'] } }), S.annuler(r, { q_a_ecartes: { valeur: ['B'] } })]", s=site())
    assert r == [{"q_a_ecartes": {"valeur": ["A", "AILLEURS"]}}, {"q_a_ecartes": {"valeur": None}}]
    r = js("const r = S.oui(v.s, 'B', { f_a_nom: { valeur: 'AVANT' } }); return [S.annuler(r, r.ecrit), S.annuler(r, { f_a_nom: { valeur: 'AILLEURS' } })]", s=site())
    assert r == [{"f_a_nom": {"valeur": "AVANT"}}, {}]


def test_chaque_bouton_porte_son_site():
    """La base peut se synchroniser pendant l'appui : la réponse va au site affiché, jamais au suivant."""
    h = vue([site("a")])
    assert h.count('data-act="noms-') == h.count('data-cle="a"') - 1 == 5 and '<form class="autre" data-cle="a">' in h


def test_a_qui_un_nom_est_deja_donne_malgre_une_ligne_abimee():
    r = js("return S.pris(v.l, { a: { nom: 3 }, b: { nom: ' Acier ' } })", l=[site("a"), site("b"), site("c", nom="Lait", mention_nom="identifiée"), site("d", nom="Peut-être", mention_nom="probable")])
    assert r == {"acier": "650 Avenue des Bergeries", "lait": "650 Avenue des Bergeries"}


def test_un_nom_commence_n_est_pas_perdu():
    assert 'value="Usi&quot;"' in vue([site()], brouillon='Usi"')


def test_les_reponses_s_ecrivent_et_s_annulent():
    assert js("return S.oui(v.s, 'Barilla', {})", s=site()) == {"ecrit": {"f_a_nom": {"valeur": "Barilla", "qui": "650 Avenue des Bergeries"}}, "avant": {"f_a_nom": {"valeur": None}}}
    r = js("return S.non(v.s, 'BARILLA', { q_a_ecartes: { valeur: ['X'] } })", s=site())
    assert r == {"ecrit": {"q_a_ecartes": {"valeur": ["X", "BARILLA"]}}, "avant": {"q_a_ecartes": {"valeur": ["X"]}}, "retire": "BARILLA"}
    assert js("return S.passer(v.s, '2026-12-27', {})", s=site())["ecrit"] == {"q_a_passe": {"valeur": "2026-12-27"}}


def test_chaque_ligne_ecrite_est_lisible_par_la_base():
    r = js("const l = { ...S.oui(v.s, 'B', {}).ecrit, ...S.non(v.s, 'B', {}).ecrit, ...S.passer(v.s, '2026-12-27', {}).ecrit }; return [Object.entries(l).every(([k, d]) => A.ligneValide(k, d)), A.depuisLignes(l)]", s=site())
    assert r[0] is True and r[1]["questions"] == {"a": {"ecartes": ["B"], "passe": "2026-12-27"}} and r[1]["faits"] == {"a": {"nom": "B"}}


@pytest.mark.parametrize("abime", [None, 3, "x", {"ecartes": 3, "passe": {}}, {"ecartes": [1, None, ""], "passe": "hier"}])
def test_une_ligne_abimee_ne_bloque_rien(abime):
    assert js("return S.lire(v.q)", q=abime) == {"ecartes": [], "passe": None}


def test_un_nom_ecarte_n_est_plus_propose_nulle_part():
    r = js("S.marquer(v.l, { a: { ecartes: ['barilla'] } }); return [K.possibles(v.l[0]), K.peutEtre(v.l[0])]", l=[site(pistes=[{"nom": "BARILLA", "indice": "x", "forte": True}, {"nom": "B2", "indice": "y", "forte": False}])])
    assert r == [[["B2", "y"]], None]


def test_un_nom_probable_ecarte_redevient_inconnu_puis_revient_si_on_annule():
    r = js("const q = { a: { ecartes: ['Y'] } }; S.marquer(v.l, q); const un = [v.l[0].nom, v.l[0].mention_nom, K.possibles(v.l[0]).length]; S.marquer(v.l, {}); return [un, v.l[0].nom, v.l[0].mention_nom]",
           l=[site(nom="Y", mention_nom="probable", pistes=[])])
    assert r == [[None, "inconnue", 0], "Y", "probable"]


def vue(sites, **plus):
    return js("return S.html(v.e)", e={"file": sites, "reste_kwh": sum(s["kwh_an"] for s in sites), "trouves": 0, "revoir": 0, "noms": {}, "dit": None, "lien": None} | plus)


def test_l_ecran_montre_un_site_ses_preuves_et_trois_reponses():
    h = vue([site(), site("b", 5)]); t = texte(h)
    assert "650 Avenue des Bergeries" in t and "Saint-Vulbas" in t and "Industrie alimentaire" in t and "900 MWh" in t
    assert "BARILLA" in t and "Même rue, au 760" in t and h.count("C'est lui") == 2 and h.count("Pas lui") == 2 and h.count("Je ne sais pas") == 1
    assert "2 sites" in t and h.count("<h3") == 1


def test_la_consommation_dit_son_origine_et_la_position_sa_precision():
    assert "estimés" in texte(vue([site(confiance="C")])) and "mesurés" in texte(vue([site()]))
    assert "Position approximative" in texte(vue([site(precision="zone")])) and "Position approximative" not in texte(vue([site(precision="numéro")]))


def test_sans_piste_on_peut_ecrire_le_nom():
    h = vue([site(pistes=[])])
    assert "Aucune piste" in texte(h) and "<input" in h and "C'est lui" not in h


def test_un_nom_deja_donne_ailleurs_se_dit():
    assert "Déjà donné à 760 Avenue des Bergeries" in texte(vue([site()], noms={"vandemoortele": "760 Avenue des Bergeries"}))


def test_un_nom_piege_ne_casse_pas_la_page():
    h = vue([site(pistes=[{"nom": '<img src=x onerror="x">', "indice": "<b>", "forte": True}])])
    assert "<img" not in h and "<b>" not in h


def test_la_fin_de_la_seance():
    assert "Tous les sites" in texte(vue([])) and "Je ne sais pas" not in vue([])


def test_la_seance_dit_si_la_reponse_est_enregistree():
    vue = "return S.html({ file: v.l, reste_kwh: 1, trouves: 0, noms: {}, garde: v.g });"
    assert "Gardé dans ce navigateur seulement." in texte(js(vue, l=[site()], g="Gardé dans ce navigateur seulement."))
    assert "Enregistré" in texte(js(vue, l=[], g="Enregistré, visible sur tous tes appareils."))
