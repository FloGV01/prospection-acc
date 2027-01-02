"""La fiche en quatre onglets : l'en-tête qui reste, et ce que range chaque onglet."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(corps, **v):
    code = (f"const O = require({json.dumps(str(APP / 'onglets.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(String((() => {{ {corps} }})()).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(v), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def e(**plus):
    return {"verdict": "interessant", "total_kwh": 2_607_000, "accords": 0, "rangs": [{}] * 16, "euros": {"prod": [-1500, 16642, 33000]}, "cas": [{}]} | plus


def texte(**plus):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", js("return O.bref(v.e);", e=e(**plus))))


@pytest.mark.parametrize("verdict, mot", [("interessant", "Intéressant"), ("creuser", "À creuser"), ("non", "Pas intéressant")])
def test_l_en_tete_ne_dit_que_le_verdict(verdict, mot):
    """L'énergie et les voisins sont dans l'Analyse, avec la question : « 0 MWh, aucun voisin » contredisait le reste."""
    t = texte(verdict=verdict)
    assert mot in t and "estimé" in t and "MWh" not in t and "voisin" not in t


def test_chaque_onglet_a_son_panneau():
    h = js("return O.panneaux({ recruter: '<p>R</p>', prix: '<p>P</p>', parametres: '<p>S</p>', centrale: '<p>C</p>' }, 'prix');")
    assert h.count('role="tabpanel"') == 4 and h.count(" hidden") == 3
    for cle in ("recruter", "prix", "parametres", "centrale"):
        assert f'id="onglet-{cle}"' in h and f'aria-labelledby="o-{cle}"' in h
    assert re.search(r'id="onglet-prix"[^>]*>', h).group(0).count("hidden") == 0


def test_un_onglet_inconnu_ouvre_le_premier():
    assert js("return O.lire('zzz') + O.lire('prix') + O.lire();") == "centraleprixcentrale"
    assert json.loads(js("return JSON.stringify(O.NOMS);")) == [["centrale", "Analyse"], ["recruter", "Prospect"], ["prix", "BP"], ["parametres", "Paramètres"]]


def test_un_texte_ne_cite_que_des_onglets_qui_existent():
    """Un onglet renommé laisse sinon des phrases et des liens vers rien."""
    noms = {t for _, t in json.loads(js("return JSON.stringify(O.NOMS);"))} | {re.sub("<[^>]+>", "", t) for _, t in json.loads(js("return JSON.stringify(O.vues({ appels: 0 }));"))}
    cles = {k for k, _ in json.loads(js("return JSON.stringify(O.NOMS);"))}
    code = "".join((APP / f).read_text() for f in ("fiche.js", "plan.js", "plan-complet.js", "classeur.js", "afaire.js", "batterie-fiche.js", "batterie-vue.js"))
    assert set(re.findall(r"l'onglet ([A-ZÀ-Ý]\w+)", code)) <= noms and not re.search("Prix et BP|onglet Centrale|onglet Recruter", code)
    assert set(re.findall(r'data-fiche="onglet" data-v="(\w+)"', code)) | set(re.findall(r'(?:versOnglet|allerOnglet)\("(\w+)"', code)) <= cles
    assert re.search(r'let onglet = "centrale"', code)


def test_l_analyse_reunit_le_verdict_et_celle_de_claude():
    fiche = (APP / "fiche.js").read_text()
    analyse = fiche[fiche.index("\ncentrale: `"):fiche.index("\nrecruter: `")]
    for i in ("verdict", "etat", "avis", "producteur", "contacts", "corriger", "jour-type"):
        assert f'id="{i}"' in analyse, i


def test_la_page_charge_les_onglets_avant_la_fiche():
    page = (APP / "index.html").read_text()
    assert page.index('src="onglets.js"') < page.index('src="fiche.js"') and 'id="onglets"' in page and 'id="bref"' in page


def test_la_batterie_a_sa_fiche_et_une_seule_carte_dans_celle_de_la_centrale():
    """Une ligne après le verdict, avant « Mon choix ». Elle occupait le bas des quatre onglets, loin de tout (Florent, 02/01/2027)."""
    fiche, page = (APP / "fiche.js").read_text(), (APP / "index.html").read_text()
    panneaux = fiche[fiche.index("Onglets.panneaux({"):fiche.index("}, onglet);")]
    analyse = panneaux[panneaux.index("\ncentrale: `"):panneaux.index("\nrecruter: `")]
    carte = '<div class="bat" id="bat-carte" hidden></div>'
    assert analyse.count(carte) == 1 and analyse.index('id="verdict"') < analyse.index(carte) < analyse.index('class="suivi"') and panneaux.count('class="bat"') == 1
    bloc = page[page.index('<div id="fiche-batterie" hidden>'):page.index('<div id="placer" hidden>')]
    for i in ("bat-titre", "bat-onglets", "bat-annulation", "bat-garde", "bat-corps"):
        assert f'id="{i}"' in bloc, i


def test_la_page_charge_la_batterie_apres_ce_qu_elle_lit():
    page = (APP / "index.html").read_text()
    rang = {n: page.index(f'src="{n}.js"') for n in ("moteur", "finance", "batterie", "schemas", "plan", "batterie-vue", "outils", "onglets", "batterie-liste", "batterie-fiche", "fiche", "app")}
    assert max(rang["moteur"], rang["finance"]) < rang["batterie"] < rang["fiche"]
    assert max(rang["schemas"], rang["plan"], rang["batterie"]) < rang["batterie-vue"] < rang["batterie-liste"]
    assert max(rang["outils"], rang["onglets"]) < min(rang["batterie-liste"], rang["batterie-fiche"]) and max(rang["batterie-liste"], rang["batterie-fiche"], rang["fiche"]) < rang["app"]


def test_chaque_identifiant_est_unique_dans_la_page():
    ids = re.findall(r'\bid="([^"]+)"', (APP / "index.html").read_text())
    assert len(ids) == len(set(ids))


def test_les_onglets_ne_prennent_le_nom_de_rien_d_autre():
    """Un nom déjà pris casse l'autre élément en silence : la flèche de retour et le panneau des prix y sont passés."""
    pris = set(re.findall(r'\bid="([^"]+)"', (APP / "index.html").read_text()))
    miens = re.findall(r'(?:id|aria-labelledby)="([^"]+)"', js("return O.panneaux({}, 'prix');"))
    assert len(set(miens)) == 8 and not pris & set(miens)
    fiche = (APP / "fiche.js").read_text()
    assert not pris & set(re.findall(r'\bid="([a-z-]+)"', fiche))


# L'accueil

def test_l_accueil_a_quatre_onglets_qui_gardent_leur_nom_et_leur_place():
    vues = json.loads(js("return JSON.stringify([O.vues({ appels: 0 }), O.vues({ appels: 2 })]);"))
    assert [k for k, _ in vues[0]] == [k for k, _ in vues[1]] == ["centrales", "batteries", "agenda", "zone"]
    assert [t for _, t in vues[0]] == ["Centrales", "Batteries", "Appels", "Zone"]
    assert [re.sub("<[^>]+>", "", t) for _, t in vues[1]] == ["Centrales", "Batteries", "Appels 2", "Zone"]


def test_aucun_bouton_de_l_accueil_ne_change_de_nom():
    code, page = (APP / "app.js").read_text(), (APP / "index.html").read_text()
    for mot in ("Fermer les projets", "Fermer les noms", "Fermer les idées", "Fermer les appels", "Fermer le bilan"):
        assert mot not in code + page
    assert 'id="rail"' not in page


def test_l_action_a_faire_ecrit_les_noms_lisiblement():
    code = f"const K = require({json.dumps(str(APP / 'calculs.js'))}); process.stdout.write(K.prochaineAction({{ exploitant: {{ nom: 'CENTRALES PHOTOVOLTAIQUES PS 5' }} }}, {{ verdict: 'interessant', nombre: 3 }}))"
    assert "Centrales Photovoltaiques PS 5" in subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20).stdout


def test_les_deux_creations_de_projet_passent_les_tailles():
    """Sans elles, un projet perdrait les tailles de sa centrale sans aucune erreur."""
    for fichier, attendu in (("fiche.js", "app.taillesDe(c))"), ("carte-france.js", "app.tailles[l.id])")):
        code = (APP / fichier).read_text()
        appels = re.findall(r"Projets\.creer\(.*", code)
        assert len(appels) == 1 and attendu in appels[0], fichier
