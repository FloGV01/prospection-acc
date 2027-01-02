"""L'app : calculs JavaScript identiques à ceux de Python, et données exportées."""
import base64
import json
import re
import shutil
import subprocess

import numpy as np

import pytest

from prospection import app, config, perimetre
from prospection.calendrier import Calendrier

CFG = config.charger()
PRIX = CFG["prix"]
APP = config.RACINE / "app"
CALCULS = APP / "calculs.js"


def js(expression, **valeurs):
    """Évalue une expression JavaScript avec app/calculs.js chargé sous le nom K."""
    assert shutil.which("node"), "node est nécessaire pour tester l'app"
    code = (f"const K = require({json.dumps(str(CALCULS))}); const v = {json.dumps(valeurs)};"
            f"process.stdout.write(JSON.stringify({expression}))")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def centrale(**champs):
    return {"rang": 1, "id": "a", "nom": "Toit A", "commune": "Blyes", "kw": 250, "contrat": "S21 probable", "acc": "oui",
            "localisation": "toit détecté", "confiance": "A", "partage_kwh": 100_000} | champs


# Réglages de prix

def test_deplacer_un_prix_garde_l_ecart_sans_passer_sous_zero():
    assert js("K.decaler([90, 100, 110], 85)") == [75, 85, 95]
    assert js("K.decaler([2000, 3000, 5000], 0)") == [0, 0, 2000]


def test_prix_gardes_seulement_s_ils_ont_bouge():
    assert js("K.prixAGarder(v.b, v.b)", b=PRIX) is None
    regle = PRIX | {"part_producteur": .3}
    assert js("K.prixGardes(K.prixAGarder(v.r, v.b), v.b)", r=regle, b=PRIX) == regle


@pytest.mark.parametrize("garde", [None, {}, {"acc": 85}, {"base": "autre", "prix": {"acc": 85}},
                                   {"base": None, "prix": None}])
def test_prix_de_config_priment_sur_une_vieille_version(garde):
    assert js("K.prixGardes(v.g, v.b)", g=garde, b=PRIX) == PRIX


def test_nouveau_prix_dans_config_efface_l_ancien_reglage():
    regle, nouveau = PRIX | {"part_producteur": .3}, PRIX | {"marche": [30, 41, 52]}
    assert js("K.prixGardes(K.prixAGarder(v.r, v.b), v.n)", r=regle, b=PRIX, n=nouveau) == nouveau


@pytest.mark.parametrize("montant, texte", [(95_511, "+95\u202f500 €"), (-5_082, "−5\u202f100 €"), (40, "0 €"),
                                            (-40, "0 €"), (0, "0 €")])
def test_montants_affiches(montant, texte):
    assert js("K.euro(v.m)", m=montant) == texte


# Tri de la liste

@pytest.mark.parametrize("montant, couleur", [(260, "pos"), (40, ""), (0, ""), (-40, ""), (-260, "neg")])
def test_un_montant_affiche_zero_n_a_pas_de_couleur(montant, couleur):
    assert js("K.couleur(v.m)", m=montant) == couleur


def test_titre_sans_repeter_la_puissance():
    assert js("K.titre(v.c)", c={"nom": "", "kw": 2365}) == "Sans nom"
    assert js("K.titre(v.c)", c={"nom": "", "proprietaire": "GSE", "kw": 2365}) == "GSE"


def test_tris():
    liste = [centrale(id="a", rang=1, kw=100, partage_kwh=9, confiance="D", e={"prod": [0, 5, 0]}),
             centrale(id="b", rang=2, kw=300, partage_kwh=5, confiance="A", e={"prod": [0, 9, 0]}),
             centrale(id="c", rang=3, kw=200, partage_kwh=7, confiance="A", e={"prod": [0, 9, 0]})]
    r = js("Object.fromEntries(Object.keys(K.TRIS).map(t => [t, K.trier(v.l, t).map(c => c.id).join('')]))", l=liste)
    assert r == {"rang": "abc", "gain": "bca", "energie": "acb", "puissance": "bca", "confiance": "bca"}


def test_trier_par_energie_suit_ce_que_la_liste_affiche():
    """« Jusqu'à 9 000 MWh » si le complément est gardé : pas en bas de liste avec 0."""
    liste = [centrale(id="a", rang=1, kwh=2e6), centrale(id="b", rang=2, kwh=0, si_garde={"kwh": 9e6, "nombre": 34}), centrale(id="c", rang=3, kwh=0)]
    assert js("K.trier(v.l, 'energie').map(c => c.id)", l=liste) == ["b", "a", "c"]


def test_trier_ne_modifie_pas_la_liste():
    liste = [centrale(id="a", kw=1, rang=1), centrale(id="b", kw=2, rang=2)]
    assert js("(K.trier(v.l, 'puissance'), v.l.map(c => c.id))", l=liste) == ["a", "b"]


# Prochaine action : une règle écrite, pas un avis de Claude

GAIN = {"prod": [1, 2, 3], "conso": [1, 2, 3]}
DEUX = [{"quoi": "perdu", "euros": GAIN}, {"quoi": "garde", "euros": GAIN}]


@pytest.mark.parametrize("champs, calcul, debut", [
    ({"localisation": "à localiser"}, {"verdict": "interessant"}, "Placer la centrale sur la photo"),
    ({}, {"verdict": "non"}, "Ne pas appeler"),
    ({"nom": None}, {"verdict": "interessant"}, "Trouver le propriétaire"),
    ({"nom": None}, {"verdict": "creuser", "euros": {"prod": None}}, "Trouver le propriétaire"),
    ({"nom": None}, {"verdict": "creuser", "cas": DEUX}, "Trouver le propriétaire"),
    ({}, {"verdict": "creuser", "euros": {"prod": None}}, "Demander au producteur son prix de vente actuel : il n'est"),
    ({}, {"verdict": "creuser", "cas": DEUX}, "Demander au producteur s'il garde son complément"),
    ({}, {"verdict": "creuser", "cas": DEUX, "nombre": 0, "hors": [{"etat": "prix"}]}, "Demander au producteur s'il garde son complément"),
    ({}, {"verdict": "creuser"}, "Demander au producteur son prix de vente"),
    ({"acc": "à vérifier"}, {"verdict": "interessant"}, "Demander au producteur son contrat"),
    ({}, {"verdict": "interessant"}, "Appeler le producteur"),
])
def test_prochaine_action(champs, calcul, debut):
    assert js("K.prochaineAction(v.c, v.e)", c=centrale(**champs), e={"nombre": 3, "euros": GAIN} | calcul).startswith(debut)


def test_prochaine_action_sans_voisin():
    """Tous refusés : le problème est l'absence de voisins, pas le contrat du producteur."""
    e = {"verdict": "non", "nombre": 0, "euros": GAIN}
    assert js("K.prochaineAction(v.c, v.e)", c=centrale(), e=e).startswith("Trouver des voisins")
    assert js("K.prochaineAction(v.c, v.e)", c=centrale(), e=e | {"hors": [{"etat": "prix"}]}).startswith("Ne pas appeler")


def test_retenues_lues_dans_le_tri():
    """« tri » seul désignerait le menu <select id="tri"> : le repère des retenues disparaîtrait sans erreur."""
    code = (APP / "app.js").read_text(encoding="utf-8")
    assert re.search(r"(?<![.\w$])tri\[", code) is None and 'app.tri[c.id] === "retenue") { ctx' in code


# Une estimation ne doit jamais passer pour une mesure

@pytest.mark.parametrize("precision, localisation, attendu", [
    ("numéro", "nom retrouvé", "0,4 km"), ("rue", "nom retrouvé", "environ 0,4 km"), ("zone", "nom retrouvé", "environ 0,4 km"),
    ("lieu-dit", "placée à la main", "environ 0,4 km"), ("numéro", "à localiser", "environ 0,4 km"), (None, "nom retrouvé", "environ 0,4 km")])
def test_distance_approximative_dite(precision, localisation, attendu):
    v = {"distance_m": 412, "precision": precision}
    assert js("K.distance(v.v, v.c)", v=v, c=centrale(localisation=localisation)) == attendu


def test_distance_inconnue_non_affichee():
    assert js("K.distance(v.v, v.c)", v={"distance_m": None}, c=centrale()) == ""


@pytest.mark.parametrize("note, mot", [("A", "mesurés"), ("B", "relevés"), ("C", "estimés"), ("D", "très incertain")])
def test_origine_de_la_consommation(note, mot):
    assert mot in js("K.origine(v.n)", n=note)


# Export

SIRET = "12345678900011"
PLANCHER = {"prix": [88.6, 105.2, 114.1], "origine": "barème", "source": "S21", "complement": False}


@pytest.fixture
def sortie(tmp_path):
    fiche = centrale() | {
        "insee": "01047", "date_service": "2024-05-02", "interet": 1, "kwh_an": 1, "origine_production": "registre",
        "lat": 45.9, "lon": 5.3, "autoconsommation": 1, "autoproduction": None, "nb_consommateurs": 1,
        "bons_consommateurs": 1, "plancher": PLANCHER, "derogations": {"10": None, "20": None}, "meilleurs": [],
        "retenus": [{"id": "m-1", "partage_kwh": 5}, {"id": "e-" + SIRET, "partage_kwh": 2}], "alertes": [], "production": 0}
    conso = {"id": "m-1", "nom": "RUE X", "mention_nom": "inconnue", "naf2": "10", "secteur": "INDUSTRIE", "insee": "01047",
             "adresse": "RUE X", "lat": 45.91, "lon": 5.3, "precision": "rue", "kwh_an": 1234.5, "kwh_bas": 1, "kwh_haut": 2,
             "confiance": "A", "origine": "mesurée", "cle_courbe": "NAF10", "candidats": ["DUPONT"], "siret": None, "compteurs": 4}
    ecrire = lambda nom, o: (tmp_path / nom).write_text(json.dumps(o), encoding="utf-8")
    ecrire("centrales.json", [fiche | {"rang": 2, "id": "b", "nom": "Toit B"}, fiche])
    ecrire("consommateurs.json", [
        conso, conso | {"id": "e-" + SIRET, "nom": "MARTIN", "mention_nom": "identifiée", "siret": SIRET, "confiance": "D",
                        "candidats": [], "adresse": f"2 RUE Y {SIRET}"},
        conso | {"id": "loin"}])
    ecrire("infos.json", {"calcule_le": "2026-12-23", "part_facteur_2": 0.56, "sources": ["S"], "rendements": [1]})
    ecrire("moteur.json", {"n": 35040})
    return tmp_path


COMMUNES = {"01047": "Blyes"}
LIEUX = {"m-1": [{"nom": "Stade", "nature": "Stade", "distance_m": 12}]}


def donnees(sortie):
    return app.donnees(sortie, PRIX, (5.3, 45.9), COMMUNES, LIEUX, densite={"01047": 6})


def test_donnees_exportees(sortie):
    d = donnees(sortie)
    a, b = d["centrales"]
    assert (a["id"], b["id"]) == ("a", "b")              # dans l'ordre du classement
    assert (a["x"], a["y"], a["production"], a["plancher"]) == (0, 0, 0, PLANCHER)
    v = {x["cle"]: x for x in d["voisins"]}
    assert len(v) == 2 and [k for k, _ in a["voisins"]] == list(v)          # « loin » n'est autour de personne
    m = v[app.cle_publique("m-1")]
    assert m["y"] == pytest.approx(-1.113, abs=0.01)     # 0,01° au nord : vers le haut de l'écran
    assert a["voisins"][0][1] == pytest.approx(1112, abs=5)
    assert (m["nom"], m["adresse"], m["commune"], m["forme"]) == (None, "RUE X", "Blyes", "NAF10")
    assert m["candidats"] == ["DUPONT"] and m["lieux"] == LIEUX["m-1"] and m["kwh_an"] == 1234
    assert v[app.cle_publique("e-" + SIRET)]["nom"] == "MARTIN"
    assert m["compteurs"] == 4
    assert d["moteur"] == {"n": 35040} and d["reglages"]["rendements"] == [1]
    assert d["reglages"]["prix"] == PRIX and d["reglages"]["calcule_le"] == "2026-12-23"


def test_le_nombre_de_compteurs_inconnu_sort_tel_quel(sortie):
    """Enedis ne le donne pas : null. Une ligne préparée avant ce champ ne l'a pas. Jamais 1 : la page lit les deux comme inconnus et le dit."""
    f = sortie / "consommateurs.json"
    mesure, estime, loin = json.loads(f.read_text(encoding="utf-8"))
    vieille = {k: x for k, x in estime.items() if k != "compteurs"}
    f.write_text(json.dumps([mesure | {"compteurs": None}, vieille, loin]), encoding="utf-8")
    v = {x["cle"]: x for x in donnees(sortie)["voisins"]}
    assert v[app.cle_publique("m-1")]["compteurs"] is None and "compteurs" not in v[app.cle_publique("e-" + SIRET)]


def test_les_reglages_de_la_batterie():
    b = CFG["batterie"]
    r = {x["cle"]: x for x in b["reglages"]}
    # La page et les lignes enregistrées lisent ces noms : en changer un fait perdre ce que Florent a écrit.
    assert [x["cle"] for x in b["reglages"]] == ["bat_hotes", "bat_rendement", "bat_groupe", "bat_prix", "bat_raccordement", "bat_annee", "bat_baisse", "bat_plancher", "bat_agregateur", "bat_garanti", "bat_garanti_duree",
                                                 "bat_depart", "bat_reseau", "bat_abonnement", "bat_inflation", "bat_impot", "bat_entretien", "bat_usure", "bat_fixe"]
    assert set(b) == {"kw_min", "kw_max", "pas_kw", "tailles", "heures", "rendement", "talon", "pointe", "ligne_max", "voisins_max", "groupe_min_kw", "certificats_fin", "annee_prix", "duree", "seuil_bt_kw", "partage", "charge_solaire", "cout", "repere", "cycles", "marches", "marche", "marche_source", "reglages"}
    assert [k for k, x in r.items() if x.get("normal_seul")] == ["bat_baisse", "bat_plancher"] and r["bat_baisse"]["mesure"] in r["bat_baisse"]["source"]
    assert [r["bat_baisse"][k] for k in ("prudent", "normal", "optimiste")] == [65, 29, 9]      # la baisse mesurée est de 28 % en euros courants ; l'inflation s'ajoute à part
    assert [r["bat_plancher"][k] for k in ("prudent", "normal", "optimiste", "min")] == [56, 72, 95, 20]      # 20 : pour essayer le mauvais cas, 24 avant 2021
    assert "Chez un voisin, sur les pertes seulement" in r["bat_reseau"]["source"] and "On en retire les frais de réseau" in r["bat_garanti"]["source"]
    assert all(re.search(r"20\d\d|datée", x["source"]) for x in r.values()) and re.search(r"20\d\d", b["marche_source"])      # une source porte sa date
    assert all(x["preuve"] in ("texte", "vendeur", "supposé", "toi") for x in r.values())
    assert all(x["min"] <= x[k] <= x["max"] for x in r.values() for k in ("prudent", "normal", "optimiste"))


def test_jusqu_ou_une_commune_peut_aller(sortie):
    """Dérogation : 20 km si la commune est rurale, 10 si elle est périurbaine, sinon la règle de 2 km."""
    assert [perimetre.jusqua(n) for n in (1, 2, 3, 4, 5, 6, 7, None)] == [2, 2, 10, 10, 20, 20, 20, 2]
    assert {v["jusqua"] for v in donnees(sortie)["voisins"]} == {20}


def test_cle_stable_et_sans_siret(sortie):
    assert app.cle_publique("m-1") == app.cle_publique("m-1") != app.cle_publique("m-2")
    assert re.fullmatch(r"[0-9a-f]{12}", app.cle_publique("e-" + SIRET))
    d = donnees(sortie)
    assert not re.search(r"(?<!\d)\d{14}(?!\d)", json.dumps([d["voisins"], d["centrales"]]))


def test_deux_voisins_ne_partagent_jamais_une_cle(sortie, monkeypatch):
    monkeypatch.setattr(app, "cle_publique", lambda ident: "x")
    with pytest.raises(ValueError, match="clé"):
        donnees(sortie)


def relire(code):
    return np.frombuffer(base64.b64decode(code["v"]), "<u2") * code["max"] / 65535


def test_courbes_relues():
    cal, alea = Calendrier(2025), np.random.default_rng(1)
    formes = {"NAF10": alea.random((12, 3, 96)) + 0.01}
    production = alea.random(cal.n) ** 6 * 3
    m = app.moteur(cal, formes, [production])
    idx = np.frombuffer(base64.b64decode(m["idx"]), "<u2")
    assert m["n"] == cal.n and (idx == cal.idx).all()
    forme = relire(m["formes"]["NAF10"])
    vraie = formes["NAF10"].reshape(-1) / formes["NAF10"].reshape(-1)[cal.idx].sum()
    assert np.abs(forme - vraie).max() <= 1e-4 * vraie.max()
    assert forme[idx].sum() == pytest.approx(1, rel=1e-4)
    p = relire(m["productions"][0])
    assert np.abs(p - production / production.sum()).max() <= 1e-4 * p.max() and p.sum() == pytest.approx(1, rel=1e-4)
    assert m["petits"]["84"] == "PRO8411" and m["petit_max_mwh"] == CFG["charge"]["petit_max_mwh"]
    assert m["activites"]["10"] == "NAF10" and m["bornes_kva"] == CFG["charge"]["bornes_kva"]


def test_carte():
    carre = [[5.2, 45.8], [5.4, 45.8], [5.4, 46.0], [5.2, 46.0], [5.2, 45.8]]
    communes = [{"nom": "Blyes", "population": 1000, "centre": {"coordinates": [5.3, 45.9]},
                 "contour": {"type": "Polygon", "coordinates": [carre]}}]
    ligne = lambda nom, pts: {"properties": {"toponyme": nom}, "geometry": {"type": "LineString", "coordinates": pts}}
    traces = {"fleuves": [ligne("le Rhône", [[5.1, 45.9], [5.5, 45.9]]), ligne("loin", [[9, 45], [9, 46]])], "routes": []}
    c = app.carte(communes, traces, app.origine(communes))
    assert c["communes"][0]["nom"] == "Blyes" and c["communes"][0]["p"] == [0, 0]
    assert c["communes"][0]["d"].startswith("M") and c["communes"][0]["d"].endswith("Z")
    assert c["fleuves"].count("M") == 1 and c["routes"] == ""


def test_exporter_ecrit_les_fichiers(sortie, tmp_path, monkeypatch):
    carre = [[5.2, 45.8], [5.4, 45.8], [5.4, 46.0], [5.2, 45.8]]
    commune = {"code": "01047", "nom": "Blyes", "population": 1000, "centre": {"coordinates": [5.3, 45.9]},
               "contour": {"type": "Polygon", "coordinates": [carre]}}
    monkeypatch.setattr(app.plancher, "charger", lambda tarifs=app.plancher.charger(): tarifs)
    monkeypatch.setattr(config, "RACINE", tmp_path)
    monkeypatch.setattr(app, "telecharger_carte", lambda cfg: ([commune], {"routes": []}))
    monkeypatch.setattr(app.localisation, "communes_zone", lambda cfg: {"01047": {"nom": "Blyes"}})
    monkeypatch.setattr(app.lieux, "telecharger", lambda cfg, communes: [])
    monkeypatch.setattr(app.terrains, "exporter", lambda cfg, communes, origine: {"sources": {}, "objets": []})
    monkeypatch.setattr(app.fonds, "exporter", lambda cfg, zone, origine, dossier: {"credit": "", "dalles": []})
    monkeypatch.setattr(app.fonds, "exporter_detail", lambda cfg, communes, points, origine, dossier: ({"edition": 2026, "communes": {}, "dalles": []}, []))
    monkeypatch.setattr(app, "emplacements", lambda cfg, communes, fiches, origine, objets, loues: {"sites": [], "source": "Indices, earthpv", "propositions": {}})
    monkeypatch.setattr(app.proprietaires, "lire", lambda codes, cfg: [])
    monkeypatch.setattr(app.proprietaires, "parcelle", lambda *a: None)
    monkeypatch.setattr(app.perimetre, "lire_densite", lambda: {"01047": 5})
    monkeypatch.setattr(app.autres, "exporter", lambda *a: [])
    monkeypatch.setattr(app.postes, "exporter", lambda *a: {"postes": []})
    cfg = CFG | {"chemins": {"sortie": ".", "app": "app/donnees/zones/240100883"}}
    app.exporter(cfg)
    reglages = json.loads((tmp_path / "app/donnees/zones/240100883/reglages.json").read_text())
    assert reglages["finance"] == CFG["finance"] and reglages["bp"] == CFG["bp"]["reglages"]
    assert reglages["batterie"] == CFG["batterie"]
    assert reglages["regles"] == CFG["regles"] | {"puissance_min_kw": 36, "perimetre": CFG["perimetre"]}
    assert json.loads((tmp_path / "app/donnees/zones/240100883/baremes.json").read_text())["tranches"] == ["100", "500", "plus"]
    assert json.loads((tmp_path / "app/donnees/zones/240100883/carte.json").read_text())["communes"][0]["jusqua"] == 20
    assert reglages["replie_mwh"] == 10 and reglages["dependance"] == 0.3 and reglages["gain_cercle_min"] == 200 and reglages["optimum"]["min_voisin"] == 300 and reglages["baisse"] == 0.3 and reglages["sources"][-1] == "Indices, earthpv"      # leurs licences demandent de les citer
    assert sorted(f.name for f in (tmp_path / "app/donnees/zones/240100883").iterdir()) == [
        "autres.json", "baremes.json", "carte.json", "centrales.json", "cles.json", "detail.json", "fonds.json", "indices.json", "moteur.json", "postes.json", "reglages.json", "terrains.json", "voisins.json"]
    assert [z["epci"] for z in json.loads((tmp_path / "app/donnees/zones.json").read_text())] == ["240100883"]
    (tmp_path / "infos.json").unlink()
    with pytest.raises(FileNotFoundError, match="exporter"):
        app.exporter(cfg)


def test_ecrire_app(sortie, tmp_path):
    dest = tmp_path / "page"
    app.ecrire(dest, {"centrales": [{"id": "a"}, {"id": "é"}], "moteur": {}})
    texte = (dest / "centrales.json").read_text(encoding="utf-8")
    assert json.loads(texte) == [{"id": "a"}, {"id": "é"}] and len(texte.splitlines()) == 4   # une fiche par ligne


def test_chaque_script_de_la_page_se_lit_sans_nom_en_double():
    """Un nom déclaré deux fois empêche toute la page de démarrer, sans que les autres tests le voient."""
    scripts = re.findall(r'<script src="([\w.]+)"', (APP / "index.html").read_text())
    assert "app.js" in scripts
    code = "const vm = require('vm'), fs = require('fs'); for (const f of process.argv.slice(1)) new vm.Script(fs.readFileSync(f, 'utf8'), { filename: f });"
    r = subprocess.run(["node", "-e", code, *(str(APP / s) for s in scripts)], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr


# Fin du contrat de vente

@pytest.mark.parametrize("date, contrat, attendu", [
    ("2012-06-15", "Contrat antérieur au S21", "06/2032"), ("2026-02-28", "S21 probable", "02/2046"), ("2022-11-23", "Appel d'offres probable", "11/2042"),
    (None, "S21 probable", None), ("2012-06-15", "Vente libre", None), ("pas une date", "S21 probable", None)])
def test_fin_de_contrat(date, contrat, attendu):
    assert js("K.finContrat(v.c)", c={"date_service": date, "contrat": contrat}) == attendu


# Tendance : ce que le site consommait les années d'avant

def test_tendance_compare_a_la_moyenne_d_avant():
    t = js("K.tendance({annees: v.a}, .3)", a={"2022": 100, "2023": 120, "2024": 80, "2025": 55})
    assert t == {"annees": [["2022", 100], ["2023", 120], ["2024", 80], ["2025", 55]], "ecart": pytest.approx(-.45), "de": "2022", "a": "2024", "alerte": True}
    assert js("K.tendance({annees: v.a}, .3)", a={"2024": 100, "2025": 71})["alerte"] is False
    assert js("K.tendance({annees: v.a}, .3)", a={"2024": 100, "2025": 180})["alerte"] is False


@pytest.mark.parametrize("annees", [None, {}, {"2025": 50}])
def test_pas_de_tendance_sans_annee_d_avant(annees):
    assert js("K.tendance({annees: v.a}, .3)", a=annees) is None


PISTES = [{"nom": "BISCUITS SA", "indice": "même rue, même activité", "forte": True}, {"nom": "STADE", "indice": "même activité, à 0,2 km", "forte": False}]


def test_les_noms_possibles_vont_dans_la_page_sans_siret(sortie):
    p = sortie / "consommateurs.json"
    l = json.loads(p.read_text(encoding="utf-8"))
    l[0]["pistes"] = [PISTES[0] | {"nom": "BISCUITS SA " + SIRET}]
    p.write_text(json.dumps(l), encoding="utf-8")
    vus = {v["nom"]: v for v in donnees(sortie)["voisins"]}
    assert vus[None]["pistes"] == PISTES[:1] and "pistes" not in vus["MARTIN"]


def test_noms_possibles_avec_leur_raison():
    v = {"mention_nom": "inconnue", "lieux": [{"nom": "Stade", "distance_m": 12}], "candidats": ["DUPONT"], "pistes": PISTES}
    assert js("K.possibles(v.v)", v=v) == [["BISCUITS SA", "même rue, même activité"], ["DUPONT", "SIRENE, même adresse"], ["Stade", "IGN, à 12 m"]]
    double = v | {"precision": "rue", "candidats": ["AUTRE", "DUPONT"], "pistes": [{"nom": "Dupont", "indice": "même rue, au 760, site classé", "forte": False}], "lieux": []}
    assert js("K.possibles(v.v)", v=double) == [["DUPONT", "même rue, au 760, site classé"], ["AUTRE", "SIRENE, même rue"]], "la raison la plus précise, et ce nom d'abord"
    deux = double | {"candidats": ["B", "A"], "pistes": [{"nom": "A", "indice": "a", "forte": False}, {"nom": "B", "indice": "b", "forte": False}]}
    assert js("K.possibles(v.v)", v=deux) == [["A", "a"], ["B", "b"]], "dans l'ordre des pistes, celui dont la justesse est mesurée"
    assert js("K.possibles(v.v)", v=v | {"mention_nom": "confirmée"}) == [] and js("K.possibles(v.v)", v=v | {"ajoute": True}) == []
    assert js("K.possibles(v.v)", v={"mention_nom": "probable", "nom": "Y", "lieux": [], "candidats": []}) == [["Y", "registre"]]


def test_peut_etre_seulement_si_la_piste_est_forte():
    v = {"mention_nom": "inconnue", "lieux": [], "candidats": [], "pistes": PISTES}
    assert js("K.peutEtre(v.v)", v=v) == "BISCUITS SA"
    assert js("K.peutEtre(v.v) ?? null", v=v | {"pistes": PISTES[1:]}) is None and js("K.peutEtre(v.v) ?? null", v=v | {"mention_nom": "confirmée"}) is None
    assert js("K.peutEtre(v.v) ?? null", v={"mention_nom": "inconnue"}) is None


# Exploitant probable d'une centrale sans nom

EXPLOITANT = {"nom": "SOLEIL 1", "role": "locataire", "mere": "GRAND GROUPE", "preuve": "Loue le terrain par un bail de longue durée. Propriétaires du cadastre, DGFiP 2026"}


def test_un_exploitant_probable_remplace_sans_nom_et_se_dit_probable():
    c = {"nom": "", "kw": 2405, "exploitant": EXPLOITANT}
    assert js("[K.titre(v.c), K.nom(v.c)]", c=c) == ["Soleil 1 (probable)"] * 2
    assert js("K.titre(v.c)", c=c | {"proprietaire": "GSE"}) == "GSE" and js("K.titre(v.c)", c=c | {"nom": "Toit A"}) == "Toit A"


def test_un_exploitant_probable_reste_a_verifier():
    c = centrale(nom="", exploitant=EXPLOITANT)
    assert js("K.prochaineAction(v.c, { verdict: 'oui', nombre: 3, euros: { prod: [1, 2, 3] } })", c=c) == "Vérifier que Soleil 1 exploite bien la centrale."


def test_les_exploitants_ne_concernent_que_les_centrales_placees_et_sans_nom(monkeypatch):
    connues = {"111111111": {"nom": "SOLEIL 1", "naf": "35.11Z", "personne": False, "mere": None}}
    droits = [{"insee": "01047", "section": "B", "numero": 12, "siren": "111111111", "nom": "SOLEIL 1", "droit": "E", "m2": 9000}]
    monkeypatch.setattr(app.proprietaires, "parcelle", lambda lat, lon, cfg: ("01047", "B", 12) if lat == 45.8 else None)
    monkeypatch.setattr(app.proprietaires, "entites", lambda sirens, cfg: connues)
    f = lambda i, **k: {"id": i, "nom": "", "lat": 45.8, "lon": 5.2, "localisation": "toit détecté"} | k
    fiches = [f("a"), f("b", nom="Toit"), f("c", localisation="à localiser"), f("d", lat=45.9)]
    r = app.exploitants(CFG, fiches, droits)
    assert list(r) == ["a"] and r["a"]["nom"] == "SOLEIL 1" and "111111111" not in json.dumps(r)


def test_les_terrains_loues_sont_des_pistes_de_position(monkeypatch):
    baux = [{"insee": "01047", "section": "B", "numero": 12, "m2": 9000, "nom": "SOLEIL 1", "mere": "GRAND GROUPE"}]
    monkeypatch.setattr(app.proprietaires, "baux", lambda droits, connues: baux)
    monkeypatch.setattr(app.proprietaires, "entites", lambda sirens, cfg: {})
    monkeypatch.setattr(app.proprietaires, "centre", lambda *a: (45.8, 5.2))
    [b] = app.terrains_loues(CFG, [])
    assert b == {"insee": "01047", "lat": 45.8, "lon": 5.2, "texte": "Terrain loué par SOLEIL 1, groupe GRAND GROUPE, bail de longue durée (DGFiP 2026)", "nom": False, "bail": True,
                 "exploitant": EXPLOITANT}


def test_un_nom_trouve_montre_sa_preuve():
    assert js("K.possibles({ nom: 'Bell', mention_nom: 'probable', preuve: 'seule usine du lieu-dit' })") == [["Bell", "seule usine du lieu-dit"]]
    assert js("K.possibles({ nom: 'X', mention_nom: 'probable' })") == [["X", "registre"]]


@pytest.mark.parametrize("brut, lisible", [
    ("CENTRALES PHOTOVOLTAIQUES PS 5", "Centrales Photovoltaiques PS 5"), ("PARKING STVA AMBRONAY", "Parking STVA Ambronay"),
    ("EDF CNPE BUGEY - RTE", "EDF CNPE Bugey - RTE"), ("COMPAGNIE NATIONALE DU RHONE", "Compagnie Nationale du Rhone"),
    ("SPV_CBN_ST VULBAS", "SPV_CBN_ST Vulbas"), ("GEFCO Blyes Parking 1 - 5107500", "Gefco Blyes Parking 1 - 5107500"),
    ("CRE4-1795", "CRE4-1795"), ("Sonepar (Sonelog)", "Sonepar (Sonelog)"), ("SYNDICAT DE LA PLAINE DE L'AIN (SYMPA)", "Syndicat de la Plaine de l'Ain (SYMPA)"),
    ("DEPOUM01", "DEPOUM01"), ("LA FINE BOUCHE", "La Fine Bouche"), ("", "")])
def test_un_nom_tout_en_capitales_devient_lisible(brut, lisible):
    """Les sigles et les références restent tels quels ; le nom enregistré ne change pas."""
    assert js("K.casse(v.n)", n=brut) == lisible


def test_le_titre_d_une_centrale_est_lisible():
    assert js("[K.titre(v.c), K.nom(v.c)]", c={"nom": "PARKING STVA AMBRONAY"}) == ["Parking STVA Ambronay"] * 2


def test_sur_la_carte_etroite_les_distances_ne_couvrent_ni_les_couches_ni_le_credit():
    """Bug vu le 31/12/2026 : le crédit photo passe sur deux ou trois lignes, et « Couches » monte à 52 px du bas."""
    css = (APP / "index.html").read_text()
    bas = lambda quoi: int(re.search("\n" + quoi + r"{position:absolute;[^}]*bottom:(\d+)px", css).group(1))
    haut = int(re.search(r"\n#b-couches{[^}]*height:(\d+)px", css).group(1))
    assert bas("#perimetre") >= max(bas("#b-couches") + haut, bas("#credit") + 3 * 16 + 6)


# Ouvrir et fermer une fiche

# o.ecrit : ce que fait l'enregistrement du champ quitté. Il refait les centrales, comme implanter() ; il peut aussi en découvrir une de moins, supprimée ailleurs.
PAGE = """
const vus = [], rien = () => {}, [rester, retrouver, legender, animer, carteAnim, lister, toutVoir, evaluer] = Array(8).fill(rien), Z = {}, $ = s => Z[s] ||= { hidden: false, scrollTop: 0, setAttribute(k, v) { this[k] = v; }, focus() { cibles.push(s); } }, cibles = [], CSS = { escape: x => x };
const mobile = { matches: false }, feuille = { aller: rien }, cam = { foc: { vers: rien } }, placer = { fermer: rien }, app = { projet: "Pabcdefgh", france: { fermer: rien }, ficheBatterie: { de: null, ouvrir(epci) { this.de = epci || "centrale"; }, fermer() { this.de = null; }, ouverte() { return !!this.de; }, seule() { return !!this.de && this.de !== "centrale"; } } }; Z["#fiche-batterie"] = { hidden: true }; let libre = false, supprimee = null;
let C = ["a", "b"].map(id => ({ id, kw: 2365, commune: "Blyes" })), choisie = C[0]; const vieilles = [...C], jour = c => [c?.id, c?.kw, C.includes(c)];
const fiche = { ouvrir: c => vus.push(["ouvre", ...jour(c)]), fermer: () => vus.push(["ferme"]), vers: v => vus.push(["vers", v]) }, viserCentrale = c => vus.push(["cadre", ...jour(c)]), introuvable = id => vus.push(["introuvable", id]);
const implanter = ids => { C = C.filter(c => ids.includes(c.id)).map(c => ({ ...c, kw: 250 })); const n = C.find(c => c.id === choisie?.id); if (choisie && !n) { supprimee ||= { nom: choisie.id }; fermer(); } else choisie = n || null; };
const champ = ids => document.activeElement = { closest: s => s.split(",").includes("#fiche"), blur() { document.activeElement = null; vus.push(["écrit", choisie?.id, app.projet]); implanter(ids); } }, document = { activeElement: null };
"""


def page(corps):
    """ouvrir, fermer, viserBut et la batterie posée dessus, tels qu'ils sont dans app.js."""
    code = (APP / "app.js").read_text(encoding="utf-8")
    vraies = [re.search(r"^const quitterChamp = .*$", code, re.M)[0], re.search(r"^function viserBut.*$", code, re.M)[0], *(f"function {n}(" + code.split(f"\nfunction {n}(", 1)[1].split("\n}\n", 1)[0] + "\n}" for n in ("ouvrir", "fermer", "ouvrirBatterie", "fermerBatterie"))]
    r = subprocess.run(["node", "-e", "\n".join([PAGE, *vraies, f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()));"])], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.parametrize("geste", ["ouvrir(vieilles[I])", "ouvrir(vieilles[I], 'Pautreprj')", "viserBut({ id: vieilles[I].id })"])
@pytest.mark.parametrize("touchee", [0, 1])
def test_une_centrale_refaite_par_la_saisie_s_ouvre_a_jour(touchee, geste):
    """Le champ quitté s'enregistre d'abord, sur sa centrale et son projet, et refait les centrales : celle que la carte a touchée est déjà vieille. La fiche montrait 2 365 kW, la liste 250."""
    vus, choisie, projet = page(f"champ(['a', 'b']); {geste.replace('I', str(touchee))}; return [vus, jour(choisie), app.projet];")
    c = ["ab"[touchee], 250, True]
    assert vus == [["écrit", "a", "Pabcdefgh"], ["ouvre", *c], ["cadre", *c]] and choisie == c
    assert projet == ("Pautreprj" if "Pautreprj" in geste else "Pabcdefgh" if touchee == 0 else None)


def test_sans_saisie_la_centrale_touchee_s_ouvre_telle_quelle():
    assert page("ouvrir(C[1]); return [vus, choisie === vieilles[1], app.projet];") == [[["ouvre", "b", 2365, True], ["cadre", "b", 2365, True]], True, None]
    assert page("ouvrir(undefined); return [vus, choisie.id];") == [[], "a"]


def test_une_centrale_disparue_pendant_la_saisie_ne_s_ouvre_pas():
    """Supprimée sur un autre appareil : l'enregistrement du champ le découvre."""
    etat = "return [vus, choisie?.id ?? null, supprimee, app.projet];"
    ecrit = ["écrit", "a", "Pabcdefgh"]
    assert page(f"champ(['a']); ouvrir(vieilles[1]); {etat}") == [[ecrit], "a", None, "Pabcdefgh"]      # la fiche ouverte reste
    assert page(f"champ(['a']); viserBut({{ id: 'b', vers: 'v_1' }}); {etat}") == [[ecrit, ["introuvable", "b"]], "a", None, "Pabcdefgh"]      # et ne cherche pas chez elle le voisin d'une autre
    assert page(f"champ(['b']); ouvrir(vieilles[0]); {etat}") == [[ecrit, ["ferme"]], None, {"nom": "a"}, None]      # l'accueil dit qu'elle n'existe plus
    assert page(f"champ(['b']); ouvrir(vieilles[1]); {etat}") == [[ecrit, ["ferme"], ["ouvre", "b", 250, True], ["cadre", "b", 250, True]], "b", None, None]


def test_fermer_une_fiche_dont_la_centrale_disparait_pendant_la_saisie():
    """Quitter le champ la ferme déjà : rien ne reste à fermer, et aucune erreur n'arrête la page."""
    assert page("champ(['b']); fermer(); return [vus, choisie];") == [[["écrit", "a", "Pabcdefgh"], ["ferme"]], None]
    assert page("champ(['a', 'b']); fermer(); return [vus, choisie, app.projet];") == [[["écrit", "a", "Pabcdefgh"], ["ferme"]], None, None]



ECRANS = "const voir = () => [['#accueil', '#fiche', '#fiche-batterie'].filter(s => !$(s).hidden), $('#panneau')['aria-label']];"


def test_la_batterie_se_pose_sur_la_fiche_et_la_rend_comme_elle_etait():
    """Revenir ramène à la même centrale, à la même hauteur, sur le même bouton."""
    r = page(f"{ECRANS} $('#accueil').hidden = true; $('#fiche .defile').scrollTop = 640; ouvrirBatterie(); const dedans = voir(); $('#fiche .defile').scrollTop = 0; const rendu = fermerBatterie(); return [dedans, rendu, voir(), $('#fiche .defile').scrollTop, cibles, choisie.id, fermerBatterie(), vus];")
    assert r == [[["#fiche-batterie"], "Batterie"], True, [["#fiche"], "Fiche de la centrale"], 640, ["#bat-titre h2", "#bat-carte button"], "a", False, []]
    # sans centrale ouverte, la carte n'existe pas : rien ne s'ouvre
    assert page(f"{ECRANS} choisie = null; $('#fiche').hidden = true; ouvrirBatterie(); return voir()[0];") == ["#accueil"]


def test_le_groupe_de_la_zone_se_pose_sur_l_accueil():
    r = page(f"{ECRANS} choisie = null; $('#fiche').hidden = true; ouvrirBatterie('240100883'); const dedans = [voir(), app.ficheBatterie.de]; fermerBatterie(); return [dedans, voir(), cibles.at(-1)];")
    assert r == [[[["#fiche-batterie"], "Batterie"], "240100883"], [["#accueil"], "Choisir une centrale"], "#b-batteries"]


@pytest.mark.parametrize("geste, ecran, centrale", [("ouvrir(C[1])", "#fiche", "b"), ("fermer()", "#accueil", None)])
@pytest.mark.parametrize("epci", ["", "'240100883'"])
def test_changer_d_ecran_ferme_d_abord_la_batterie(geste, ecran, centrale, epci):
    """La carte reste là, à côté : toucher une autre centrale ne doit pas laisser la batterie de la première par-dessus."""
    avant = "choisie = null; $('#fiche').hidden = true;" if epci else "$('#accueil').hidden = true;"
    assert page(f"{ECRANS} {avant} ouvrirBatterie({epci}); {geste}; return [voir()[0], app.ficheBatterie.de, choisie?.id ?? null];") == [[ecran], None, centrale]


def test_une_centrale_supprimee_ailleurs_ferme_aussi_sa_batterie():
    """Le prix d'un devis quitté s'enregistre, et apprend que la centrale n'existe plus : les deux fiches se ferment, une seule fois."""
    for geste in ("fermerBatterie()", "fermer()"):
        r = page(f"{ECRANS} $('#accueil').hidden = true; ouvrirBatterie(); champ(['b']); document.activeElement.closest = s => s.split(',').includes('#fiche-batterie'); {geste}; return [voir(), vus, supprimee];")
        assert r == [[["#accueil"], "Choisir une centrale"], [["écrit", "a", "Pabcdefgh"], ["ferme"]], {"nom": "a"}], geste