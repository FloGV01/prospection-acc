"""L'écran de l'optimum, et l'outil donné à Claude."""
import json
import re
import subprocess

from prospection import config

APP = config.RACINE / "app"
SEUILS = {"min_voisin": 300, "min_prod": 1000}
CLES = {"prorata": {"total_kwh": 900_000, "valeur": 20_000}, "fixe": {"total_kwh": 890_000, "valeur": 19_500}, "choisie": None}
CHOISIE = CLES | {"choisie": {"total_kwh": 820_000, "valeur": 28_000, "gain": 8_000, "ordre": ["a", "b", "c", "d"]}}
R = {"etat": "trouve", "total_kwh": 900_000, "autoconsommation": .9, "gain_prod": 9_000, "gain_voisins": 11_000, "cas": "seul", "cles": CLES, "dehors": [],
     "avant": {"total_kwh": 300_000, "nombre": 12, "gain_prod": -600, "gain_voisins": 2_000},
     "groupe": [{"cle": k, "recu_kwh": 150_000, "prix": 70.4, "gain": 1_800} for k in "abcdefg"]}


def html(**o):
    code = (f"const O = require({json.dumps(str(APP / 'optimum-vue.js'))}), v = JSON.parse(require('fs').readFileSync(0));"
            "process.stdout.write(O.html(v, k => 'Usine <' + k + '>').replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"seuils": SEUILS} | o), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout


def texte(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).strip()


def test_le_depart_et_l_attente():
    assert 'data-fiche="optChercher"' in html(etat="propose") and "Recherche" in html(etat="attente") and html(etat="autre") == ""


def test_la_proposition_montre_avant_apres_et_attend_un_clic():
    h = html(etat="trouve", r=R); t = texte(h)
    assert "300 MWh devient 900 MWh , 90 % de la production" in t and "−600 € devient +9 000 €" in t and "12 devient 7" in t
    assert "150 MWh à 70 €/MWh" in t and "Usine &lt;a&gt;" in h and "les 2 autres" in t and "300 € par an pour chaque voisin" in t
    assert 'data-fiche="optPrendre"' in h and 'data-fiche="optGarder"' in h and "optExpliquer" not in h and "—" not in h
    assert "les 2 autres" not in texte(html(etat="trouve", r=R, tout=True)) and "optExpliquer" in html(etat="trouve", r=R, claude=True)


def test_un_chiffre_qui_ne_bouge_pas_le_dit():
    assert "Énergie partagée 900 MWh , inchangé, 90 % de la production" in texte(html(etat="trouve", r=R | {"avant": R["avant"] | {"total_kwh": 900_000}}))


def test_le_prorata_est_conseille_sans_cle_choisie():
    t = texte(html(etat="trouve", r=R))
    assert "Prorata, conseillée" in t and "Choisie" not in t


def test_la_cle_choisie_dit_ce_qu_elle_perd_et_reste_a_confirmer():
    t = texte(html(etat="trouve", r=R | {"cles": CHOISIE}))
    assert "Choisie rapporte plus, à confirmer" in t and "Environ 8 000 €" in t and "80 MWh partagés en moins" in t and "7 jours ouvrés" in t and "retourne au producteur" in t
    assert "Prorata, pour démarrer" in t and "conseillée" not in t and "<d>" not in t


def test_un_voisin_qui_porte_presque_tout_se_dit():
    assert "porte 64 % de l'énergie" in texte(html(etat="trouve", r=R, seul={"cle": "a", "part": .64}))


def test_rien_a_proposer_dit_pourquoi_et_montre_le_complement():
    t = texte(html(etat="rien", r={"raison": "prix"}, garde={"kwh": 9_800_000, "nombre": 10}))
    assert "ne paie plus que" in t and "9 800 MWh avec 10 voisins" in t and "Gardé" in t
    assert "il manque 700 € par an" in texte(html(etat="rien", r={"raison": "seuil", "manque": 700})) and "prix de vente" in texte(html(etat="inconnu"))


def test_deja_au_mieux_et_deja_pris():
    assert "déjà le meilleur groupe" in texte(html(etat="pareil", r=R))
    h = html(etat="pris", pris={"nombre": 7, "commun": True}); t = texte(h)
    assert "7 voisins" in t and "prix commun remplace" in t and "clé au prorata" in t and 'data-fiche="optQuitter"' in h


def test_un_optimum_perime_demande_a_etre_refait():
    t = texte(html(etat="pris", pris={"nombre": 2, "commun": False, "alerte": {"partis": 1, "sous": 2, "prod": True}}))
    assert "À refaire" in t and "1 voisin du groupe est sorti" in t and "2 voisins n'atteignent pas leur minimum" in t and "le producteur n'atteint pas le sien" in t
    assert "À refaire" not in texte(html(etat="pris", pris={"nombre": 2, "commun": False, "alerte": None}))


def test_accord_retour_et_voisins_trop_petits():
    assert "déjà d'accord, garde son prix" in texte(html(etat="trouve", r=R | {"groupe": [R["groupe"][0] | {"etat": "accord"}]}))
    assert "optQuitter" in html(etat="pareil", r=R, deja=True) and "optQuitter" not in html(etat="pareil", r=R)
    assert "Aucun voisin n'y gagnerait 300 € par an" in texte(html(etat="rien", r={"raison": "voisin"})) and "complément de rémunération gardé" in texte(html(etat="trouve", r=R | {"cas": "garde"}))


def test_sans_la_crete_on_ne_demande_pas_le_prix():
    h = html(etat="inconnu", crete=True)
    assert "puissance crête" in h and 'data-z="g-kwc"' in h and "prix de vente" not in h
