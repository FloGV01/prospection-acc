"""Analyse par Claude : il lit des faits déjà calculés, et aucun chiffre étranger à la fiche ne s'affiche."""
import json
import subprocess

import pytest

from prospection import config

ANALYSE = config.RACINE / "app" / "analyse.js"


def js(expression, **valeurs):
    code = (f"const A = require({json.dumps(str(ANALYSE))}); const v = {json.dumps(valeurs)};"
            f"process.stdout.write(JSON.stringify({expression}))")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def consommateur(**champs):
    return {"cle": "u", "nom": "GEORG UTZ SARL", "mention_nom": "identifiée", "adresse": "RUE X", "source": "mesuré", "etat": "recruter",
            "kwh_an": 4_990_000, "ajout_kwh": 1_815_000, "part": 0.7, "couverture": 0.54, "distance_m": 1200,
            "prix": 100, "haut": [98, 115, 124], "economie": [1, 27_200, 3]} | champs


def centrale(**champs):
    return {"rang": 6, "id": "a", "nom": "Toit A", "commune": "Blyes", "kw": 2365, "contrat": "Appel d'offres probable",
            "acc": "à vérifier", "date_service": "2022-11-23", "localisation": "placée à la main", "confiance": "A",
            "kwh_an": 2_700_000, "origine_production": "registre", "partage_kwh": 2_605_000, "autoconsommation": 0.965,
            "plancher": {"prix": [56, 62, 68], "source": "Lauréat probable : Sainte-Julie", "complement": True, "origine": "lauréat"}, "prix_plancher": [56, 62, 68],
            "euros": {"prod": [-9800, 23_100, 52_000], "conso": [10_000, 39_100, 60_000]}, "cas": [{"quoi": "seul"}], "frais": [2000, 3000, 5000],
            "nb_consommateurs": 12, "alertes": [], "derogations": {}, "rangs": [consommateur()]} | champs


def test_les_faits_reprennent_les_chiffres_de_l_ecran():
    faits = js("A.faits(v.c)", c=centrale())
    for attendu in ("2\u202f365 kW", "23/11/2022", "2\u202f605 MWh", "Georg UTZ SARL", "4\u202f990 MWh", "54 %", "gain de 23\u202f100 €"):
        assert attendu in faits


def test_les_faits_disent_ce_qui_est_estime_ou_suppose():
    faits = js("A.faits(v.c)", c=centrale(
        origine_production="modèle", localisation="à localiser", nom=None,
        rangs=[consommateur(mention_nom="inconnue", nom=None, adresse="AVENUE DES BERGERIES", source="estimé")]))
    ligne = {l.split(" :")[0]: l for l in faits.splitlines()}
    assert "estimée" in ligne["- Production"] and "mesurée" not in ligne["- Production"]
    assert "pas vérifié" in ligne["- Contrat supposé"]
    assert "centre de la commune" in faits and "sans nom au registre" in faits
    assert "Site à identifier, Avenue des Bergeries" in faits and "(estimé)" in faits


def test_une_production_estimee_se_dit_partout():
    c = centrale(origine_production="estimé", derogations={"10": {"partage_kwh": 2_700_000}})
    lignes = js("A.faits(v.c)", c=c).splitlines()
    for debut in ("- Énergie partageable", "- Sur dérogation", "- Producteur,", "- Consommateurs, tous"):
        ligne = next(l for l in lignes if l.startswith(debut))
        assert "production estimée" in ligne, ligne
    assert "production estimée" not in js("A.faits(v.c)", c=centrale())


def test_une_perte_est_dite_comme_une_perte():
    f = js("A.faits(v.c)", c=centrale(partage_kwh=0, euros={"prod": [-5000, -5000, 2000], "conso": None}))
    assert "perte de 5\u202f000 € par an en scénario normal, gain de 2\u202f000 € en scénario optimiste" in f


@pytest.mark.parametrize("texte, attendu", [
    ("9 851 MWh et 9\u202f851 MWh", [9851, 9851]), ("98,5 % dans 2 km", [98.5, 2]), ("le 23/11/2022", [23, 11, 2022]),
    ("contrat S21, A42, CRE4", []), ("−3 200 € puis 1.5", [3200, 1.5]), ("aucun chiffre", []), ("12MWh.", [12])])
def test_lecture_des_nombres(texte, attendu):
    assert js("A.nombres(v.t)", t=texte) == attendu


@pytest.mark.parametrize("phrase, sure", [
    ("Le prix est de 100 €/MWh", True), ("Un prix entre 56 et 68 €/MWh", True), ("100 euros par MWh", True),
    ("Un gain de 100 k€", False), ("2 GWh à partager", False), ("Dans un rayon de 2 km", True), ("À 2 kilomètres", True),
    ("Le producteur gagne 23 100 € par an", True), ("Le producteur perd 23 100 € par an", False), ("−23 100 € par an", False),
    ("Deux fois plus de soleil", False), ("Un gain de 1 milliard", False), ("Des milliards à gagner", False), ("Quinze MWh par an", False), ("Un tiers du potentiel", False), ("Un tiers de confiance organise tout", True), ("Compté par quart d'heure", True), ("La moitié de la production", False), ("Trois MWh par jour", False),
    ("Les deux premiers sites sont proches", True), ("Le meilleur consommateur est à 1,2 km", True), ("54 % de ses besoins", True),
    ("Il a 54 consommateurs", False), ("Il a 12 consommateurs", True), ("70 % du potentiel avec lui", True)])
def test_un_chiffre_est_controle_avec_son_unite_et_son_sens(phrase, sure):
    r = js("A.nettoyer({ resume: 'Oui.', pour: [v.t] }, A.faits(v.c))", t=phrase, c=centrale())
    assert (r["pour"] == [phrase]) is sure


def test_les_phrases_avec_un_chiffre_etranger_sont_retirees():
    faits = js("A.faits(v.c)", c=centrale())
    r = js("A.nettoyer(v.r, v.f)", f=faits, r={
        "resume": "Bon prospect avec 2 605 MWh partageables. Il gagnera 42 000 € par an.",
        "pour": ["12 voisins gardés", "Environ 2,6 GWh à vendre"], "contre": [], "questions": ["Quel est votre contrat ?"]})
    assert r == {"resume": "Bon prospect avec 2 605 MWh partageables.", "pour": ["12 voisins gardés"], "contre": [],
                 "questions": ["Quel est votre contrat ?"], "retires": 2}


@pytest.mark.parametrize("reponse", [None, [], "texte", {}, {"resume": 3}, {"resume": "", "pour": ["a"]}])
def test_reponse_mal_formee_refusee(reponse):
    assert js("A.nettoyer(v.r, '')", r=reponse) is None


def test_reponse_ramenee_au_format_attendu():
    r = js("A.nettoyer(v.r, '')", r={"resume": "Oui — appelle.", "pour": ["a", 3, "b", "c", "d"], "contre": "non"})
    assert r == {"resume": "Oui, appelle.", "pour": ["a", "b", "c"], "contre": [], "questions": [], "retires": 0}


def test_la_consigne_interdit_le_calcul_et_contient_les_faits():
    consigne = js("A.consigne(A.faits(v.c))", c=centrale())
    assert "Ne calcule" in consigne and "Georg UTZ SARL" in consigne and "JSON" in consigne


def test_les_faits_portent_les_corrections_de_florent():
    c = centrale(rangs=[consommateur(source="confirmé par toi", etat="accord")], exclus=2,
                 depart={"total_kwh": 2_000_000, "euros": {"prod": [-1000, 9000, 20_000]}}, corrige=True, prix_donnes={"vente": 95})
    faits = js("A.faits(v.c)", c=c)
    for attendu in ("(confirmé par toi)", "déjà d'accord", "2 voisins refusent, sont retirés ou d'accord avec une autre centrale", "Estimation de départ", "2\u202f000 MWh", "confirmé pour cette centrale"):
        assert attendu in faits, attendu
    assert "Estimation de départ" not in js("A.faits(v.c)", c=centrale())


def test_sans_voisin_les_faits_le_disent():
    assert "Aucun voisin retenu" in js("A.faits(v.c)", c=centrale(rangs=[], nb_consommateurs=0, partage_kwh=0, autoconsommation=0))


# Défauts trouvés à la relecture du 25/12/2026

GARDE = {"cas": [{"quoi": "garde"}], "prix_plancher": [40, 42, 52]}


def test_le_prix_de_marche_n_est_pas_le_contrat_du_producteur():
    lignes = js("A.faits(v.c)", c=centrale(**GARDE, prix_donnes={"vente": 95, "complement": 1})).splitlines()
    marche, vente = (next(l for l in lignes if l.startswith(d)) for d in ("- Prix de marché", "- Prix de vente actuel"))
    assert "42 €/MWh" in marche and "confirmé" not in marche and "Lauréat" not in marche
    assert "95 €/MWh" in vente and "confirmé" in vente and "42" not in vente
    vente = next(l for l in js("A.faits(v.c)", c=centrale(**GARDE)).splitlines() if l.startswith("- Prix de vente actuel"))
    assert "62 €/MWh" in vente and "Lauréat" in vente and "42" not in vente


def test_la_facture_est_dite_telle_que_saisie():
    f = js("A.faits(v.c)", c=centrale(rangs=[consommateur(paye=115, haut=[141.35] * 3, accise=26.35)]))
    assert "115 €/MWh sur sa facture" in f and "26 €/MWh de taxe évitée" in f and "141" not in f


def test_claude_recoit_le_resultat_de_la_facture_pas_ses_lignes():
    facture = {"prix": {"hp": 157, "hc": 63}, "creuses": [[12, 14]], "date": "2026-11-30"}
    f = js("A.faits(v.c)", c=centrale(rangs=[consommateur(paye=115.2, haut=[115.2] * 3, facture=facture, parts={"hp": .55, "hc": .45}, gestion=66)]))
    assert "115 €/MWh aux heures de soleil, prix lu sur sa facture du 30/11/2026" in f and "gestion déduite" in f
    assert "157" not in f and "63 €" not in f and "creuses" not in f


def test_la_derogation_se_compare_sur_la_meme_base():
    f = js("A.faits(v.c)", c=centrale(partage_kwh=1_249_000, base_kwh=9_546_000, derogations={"10": {"partage_kwh": 9_569_000}}))
    ligne = next(l for l in f.splitlines() if l.startswith("- Sur dérogation"))
    assert "9\u202f569 MWh" in ligne and "9\u202f546 MWh" in ligne and "sans tenir compte des prix" in ligne


def test_claude_connait_le_perimetre_choisi():
    f = js("A.faits(v.c)", c=centrale(perimetre=10, origines={"perimetre": "confirmée par toi"}, a_recalculer=True))
    assert "- Périmètre : 10 km, choisi par le prospecteur, possible seulement avec une dérogation du ministère" in f
    assert "partageable à 10 km" in f and "dans le calcul, à 10 km" in f and "à 2 km" not in f and "à recalculer" not in f
    assert "gain sans doute surestimé" in f and "surestimé" not in js("A.faits(v.c)", c=centrale())
    assert "- Périmètre : 2 km, la règle sans dérogation" in js("A.faits(v.c)", c=centrale())


def test_claude_sait_quand_la_gestion_mange_le_gain():
    trop = [consommateur(), consommateur(perdant=True)]
    l = [x for x in js("A.faits(v.c)", c=centrale(chers=2, trop=trop)).splitlines() if ": écarté" in x]
    assert ["frais de gestion" in x for x in l] == [False, True]
def test_le_voisin_ne_gagne_pas_toujours():
    assert "toujours" not in js("A.faits(v.c)", c=centrale())


# Le contrat probable (26/12/2026)

CONTRAT = {"cle": "gros", "nom": "gros site, en haute tension", "paye": [56, 83, 120], "taxe": [.5, 5.5, 26.35], "reduite": True, "public": False, "reglemente": False}


def test_le_contrat_probable_est_dit_suppose():
    f = js("A.faits(v.c)", c=centrale(rangs=[consommateur(contrat=CONTRAT, haut=[56.5, 88.5, 146.35], accise=5.5)]))
    assert "83 €/MWh supposés d'après son contrat probable (gros site, en haute tension), de 56 €/MWh à 120 €/MWh selon la date de signature" in f
    assert "5,5 €/MWh de taxe évitée, supposée réduite pour cette industrie" in f
    vraie = js("A.faits(v.c)", c=centrale(rangs=[consommateur(contrat=CONTRAT, paye=115, haut=[141.35] * 3, accise=26.35)]))
    assert "115 €/MWh sur sa facture" in vraie and "supposés d'après" not in vraie


def test_les_voisins_possibles_si_le_complement_est_garde():
    f = js("A.faits(v.c)", c=centrale(partage_kwh=0, nb_consommateurs=0, rangs=[], cas=[{"quoi": "perdu", "total_kwh": 0, "nombre": 0, "euros": {"prod": [0, 0, 0]}}, {"quoi": "garde", "total_kwh": 8e6, "nombre": 34, "euros": {"prod": [1, 170_000, 3]}}]))
    assert "8\u202f000 MWh par an avec 34 voisins" in f and "le cas le plus prudent" in f


def test_claude_sait_ce_qui_est_mesure_sans_recevoir_la_courbe():
    courbe = {"forme": "SECRET" * 1536, "kwh_an": 80_000, "debut": "2025-12-01", "fin": "2026-11-30", "accord_le": "2026-12-20"}
    f = js("A.faits(v.c)", c=centrale(rangs=[consommateur(source="mesuré sur sa courbe", courbe=courbe, signe={"signature": "2025-06-01", "fin": "2028-05-31", "sorte": "fixe", "minimum": True})],
                                      courbe=courbe, origines={"courbe": "confirmée par toi"}, origine_production="mesurée sur sa courbe"))
    assert "SECRET" not in f and "mesuré sur sa courbe" in f and "mesurée sur la vraie courbe de la centrale" in f
    assert "contrat signé le 01/06/2025, jusqu'au 31/05/2028, prix fixe, volume minimum à acheter" in f


def test_courbes_types_et_mesurees_sont_dites():
    types, une = (js("A.faits(v.c)", c=centrale(rangs=[consommateur(**k), consommateur()])) for k in ({}, {"courbe": {"kwh_an": 1}}))
    assert "calcul sur des courbes types" in types and "vraies courbes" not in types
    assert "de vraies courbes pour 1 voisin" in une
    assert "de vraies courbes pour la centrale" in js("A.faits(v.c)", c=centrale(courbe={"kwh_an": 1}))


def test_epoque_du_contrat_connue_dans_les_faits():
    k = {"nom": "site moyen", "paye": [50, 50, 70], "taxe": [0, 0, 0], "signe": "bas"}
    f = js("A.faits(v.c)", c=centrale(rangs=[consommateur(contrat=k, haut=[50, 50, 70], paye=None)]))
    assert "selon la date de signature" not in f and "signé quand le marché était bas" in f


def test_les_faits_disent_la_dependance_a_un_voisin():
    faits = js("A.faits(v.c)", c=centrale(fragiles=[{**consommateur(), "ref": "V1", "perte_kwh": 1_200_000, "part": .461}]))
    assert "- Si V1, Georg UTZ SARL s'en va sans être remplacé : 1\u202f200 MWh partagés de moins par an, 46 % du total" in faits
    assert "s'en va" not in js("A.faits(v.c)", c=centrale())


def test_les_faits_disent_une_forte_baisse():
    baisse = {"ecart": -.45, "de": "2022", "a": "2024", "alerte": True}
    assert "consommation en baisse de 45 % par rapport à la moyenne de 2022 à 2024" in js("A.faits(v.c)", c=centrale(rangs=[consommateur(tendance=baisse)]))
    assert "en baisse de" not in js("A.faits(v.c)", c=centrale(rangs=[consommateur(tendance=baisse | {"alerte": False})]))


def test_les_faits_disent_la_fin_de_contrat():
    assert "- Fin du contrat de vente : vers 11/2042, estimée à 20 ans après la mise en service" in js("A.faits(v.c)", c=centrale())
    assert "Fin du contrat" not in js("A.faits(v.c)", c=centrale(date_service=None))


def test_claude_sait_si_la_taxe_est_comptee():
    evitee, due, grosse = (js("A.faits(v.c)", c=centrale(taxe=t)) for t in ("evitee", "due", None))
    assert "- Taxe sur l'électricité partagée (accise) : évitée" in evitee and "loi de finances 2027" in evitee
    assert "- Taxe sur l'électricité partagée (accise) : comptée comme due" in due
    assert "accise" not in grosse


def test_claude_recoit_les_totaux_du_business_plan():
    bp = {"voisins": 4, "gain_an": [-1000, 2300, 5000], "cumul": [-10_000, 23_000, 50_000], "duree": 3, "minimum": 3, "plancher": 87, "prix": 95, "plafond": 128, "bascules": ["Frais de gestion", "Impayés"]}
    f = js("A.faits(v.c)", c=centrale(bp=bp)).replace("\u202f", " ").replace("\xa0", " ")
    assert "Business plan sur 3 ans" in f and "gain de 2 300 €" in f and "Frais de gestion, Impayés" in f and "3 voisins" in f
    assert "Business plan" not in js("A.faits(v.c)", c=centrale())


def test_une_centrale_trop_petite_ne_fait_pas_demander_son_prix():
    inconnu = {"prix_plancher": None, "cas": [{"quoi": "seul"}], "euros": {"prod": None, "conso": None}, "plancher": {"prix": None, "source": "Tarif inconnu : à demander au producteur", "complement": False}}
    faits = lambda **p: js("A.faits(v.c)", c=centrale(**inconnu, **p))
    assert "à demander au producteur" in faits() and "à demander" not in faits(petite=True) and "ne pas le demander" in faits(petite=True)
