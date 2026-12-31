"""Claude et la zone : des faits calculés par l'app, des outils qui simulent sans rien enregistrer, un nom cherché sur le web."""
import json
import re
import subprocess

import numpy as np
import pytest

from prospection import app, config
from prospection.calendrier import Calendrier

APP = config.RACINE / "app"
DONNEES = APP / "donnees" / "zones" / "240100883"
CAL = Calendrier(2025)
PRIX = config.charger()["prix"]
SOLEIL = np.clip(np.sin((CAL.quart - 28) / 44 * np.pi), 0, None) * ((CAL.quart >= 28) & (CAL.quart < 72))


@pytest.fixture(scope="module")
def brut(tmp_path_factory):
    f = tmp_path_factory.mktemp("assistant") / "moteur.json"
    f.write_text(json.dumps(app.moteur(CAL, {k: np.ones((12, 3, 96)) for k in ("NAF10", "NAF55")}, [SOLEIL])))
    return f


def js(corps, brut=None, **valeurs):
    code = (f"const S = require({json.dumps(str(APP / 'assistant.js'))}), A = require({json.dumps(str(APP / 'affinage.js'))});"
            + (f"const M = require({json.dumps(str(APP / 'moteur.js'))})(require({json.dumps(str(brut))}));" if brut else "")
            + "const v = JSON.parse(require('fs').readFileSync(0)); const pause = async () => {};"
            f"(async () => {{ {corps} }})().then(r => process.stdout.write(JSON.stringify(r ?? null)))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def voisin(cle, kwh, nom=None, **champs):
    return {"cle": cle, "nom": nom, "mention_nom": "identifiée" if nom else "inconnue", "adresse": f"{len(cle)} RUE {cle.upper()}", "commune": "Blyes",
            "naf2": "10", "secteur": "INDUSTRIE", "kwh_an": kwh, "forme": "NAF10", "confiance": "D", "candidats": [], "lieux": []} | champs


def centrale(id, rang, **champs):
    return {"id": id, "rang": rang, "nom": f"Toit {id}", "commune": "Blyes", "kw": 250, "contrat": "S21 probable", "acc": "oui",
            "plancher": {"prix": [88, 95, 105], "origine": "barème", "source": "S21", "complement": False}, "date_service": None, "localisation": "placée", "confiance": "C", "alertes": [], "derogations": {}, "origine_production": "registre",
            "production": 0, "kwh_an": 300_000, "x": 0, "y": 0} | champs


PAR = {v["cle"]: v for v in [voisin("a", 200_000, "Alpha", confiance="A"), voisin("b", 100_000, "Beta"), voisin("c", 50_000)]}
CENTRALES = [centrale("p", 1, voisins=[["a", 300], ["b", 500]]), centrale("q", 2, voisins=[["b", 200], ["c", 900]]),
             centrale("r", 3, voisins=[["a", 100]], localisation="à localiser")]
ETAT = {"centrales": CENTRALES, "par": PAR, "faits": {}, "affinages": {}, "prix": PRIX, "tri": {"q": "retenue"}}
PREPARER = "const etat = { ...v, moteur: M, engages: A.engagements(v.affinages), portee: new Map([['a', 2], ['b', 2], ['c', 1]]) }, refs = S.references(etat);"


def monde(brut, corps, **champs):
    return js(PREPARER + corps, brut, **(ETAT | champs))


OUTIL = "const journal = [], T = Object.fromEntries(S.outils(etat, refs, { zone: async () => await S.zone(etat, pause), noter: x => journal.push(x) }).map(t => [t.name, t]));"


# Zone

def test_zone_compte_chaque_voisin_une_fois(brut):
    z = monde(brut, "return S.zone(etat, pause);")
    assert [l["id"] for l in z["lignes"]] and {l["id"] for l in z["lignes"]} == {"p", "q"}      # « r » n'a pas de position
    assert z["localiser"] == {"nombre": 1, "kw": 250}
    assert z["total_kwh"] < z["somme_kwh"] and [d["cle"] for d in z["disputes"]] == ["b"]
    assert sum(l["voisins"] for l in z["lignes"]) == 3


def test_zone_suit_les_corrections(brut):
    libre, prise = (monde(brut, "return S.zone(etat, pause);", affinages=a) for a in ({}, {"r": {"choix": {"a": {"etat": "accord"}}}}))
    assert sum(l["voisins"] for l in prise["lignes"]) == sum(l["voisins"] for l in libre["lignes"]) - 1


def test_faits_de_la_zone(brut):
    f = monde(brut, "return S.faitsZone(await S.zone(etat, pause), etat, refs);")
    for attendu in ("C1, Toit p", "C2, Toit q", "une seule fois", "ne peut être que dans une opération", "V", "Beta", "1 centrale à localiser", "Retenue"):
        assert attendu in f, attendu
    assert "C3" not in f


# Faits et outils

def test_faits_corriges(brut):
    f = monde(brut, "return S.faitsCentrale(etat, refs, 'p');", faits={"b": {"kwh_an": 120_000}})
    assert "C1, Toit p" in f and "consomme 120 MWh par an (confirmé par toi)" in f and "Estimation de départ" in f


def test_simuler_n_enregistre_rien(brut):
    r = monde(brut, OUTIL + """const avant = JSON.stringify([etat.par, etat.faits, etat.affinages, etat.prix, etat.centrales]), voir = await T.voir_centrale.execute({ id: 'C1' });
        const ref = voir.match(/(V\\d+), Alpha/)[1], beta = voir.match(/(V\\d+), Beta/)[1];
        const s = await T.simuler.execute({ id: 'C1', retirer: [ref], consommations: [{ voisin: beta, mwh: 150 }], prix: { acc: 100 } });
        return { s, meme: avant === JSON.stringify([etat.par, etat.faits, etat.affinages, etat.prix, etat.centrales]), journal };""")
    assert r["meme"] and "Simulation" in r["s"] and "rien n'est enregistré" in r["s"] and "Écart" in r["s"]
    assert len(r["journal"]) == 2 and "sans Alpha" in r["journal"][1] and "Beta à 150 MWh" in r["journal"][1]


def test_simulation_juste(brut):
    r = monde(brut, OUTIL + """const voir = await T.voir_centrale.execute({ id: 'C1' }), ref = voir.match(/(V\\d+), Alpha/)[1];
        return [await T.simuler.execute({ id: 'C1', garder: [ref] }), A.calculer(M, etat.centrales[0], etat.par, {}, { choix: { b: { etat: 'retire' } } }, etat.prix).total_kwh];""")
    assert f"{round(r[1] / 1000)} MWh" in r[0]


def test_une_hypothese_n_est_jamais_confirmee(brut):
    r = monde(brut, OUTIL + """const voir = await T.voir_centrale.execute({ id: 'C1' }), beta = voir.match(/(V\\d+), Beta/)[1], sans = refs.voisin(etat.par.c);
        const s = await T.simuler.execute({ id: 'C1', consommations: [{ voisin: beta, mwh: 151 }] });
        await T.voir_centrale.execute({ id: 'C2' }); await T.simuler.execute({ id: 'C2', consommations: [{ voisin: sans, mwh: 77 }] });
        return [s, refs.nommer(sans)];""")
    assert "151 MWh par an (hypothèse de cet essai)" in r[0] and "confirmé" not in r[0]
    assert r[1] == "le site 1 Rue C (50 MWh)"      # le vrai voisin, pas celui de l'essai


@pytest.mark.parametrize("etat_voisin, ailleurs", [("refus", False), ("retire", False), (None, True)])
def test_garder_ou_remettre_un_voisin_sorti(brut, etat_voisin, ailleurs):
    a = {"q": {"choix": {"b": {"etat": "accord"}}}} if ailleurs else {"p": {"choix": {"b": {"etat": etat_voisin}}}}
    r = monde(brut, OUTIL + """await T.voir_centrale.execute({ id: 'C1' }); const b = refs.voisin(etat.par.b); let faute = '';
        try { await T.simuler.execute({ id: 'C1', consommations: [{ voisin: b, mwh: 80 }] }); } catch (e) { faute = e.message; }
        return [await T.simuler.execute({ id: 'C1', garder: [b] }), await T.simuler.execute({ id: 'C1', remettre: [b] }), faute];""", affinages=a)
    assert "Voisins gardés : 1." in r[0] and "Voisins gardés : 2." in r[1] and "hors du calcul" in r[2]


def test_bilan_fige_au_depart(brut):
    r = monde(brut, """const juste = await S.zone(etat, pause), base = structuredClone(etat.prix); let n = 0;
        const bouge = async () => { for (const k of Object.keys(etat.prix)) etat.prix[k] = Array.isArray(base[k]) ? base[k].map(x => ++n % 2 ? x * 3 : x) : base[k]; etat.faits.a = { kwh_an: 1000 * ++n }; };
        return [juste, await S.zone(S.figer(etat), bouge)];""")
    assert r[0] == r[1]


def test_double_accord_avec_une_centrale_a_localiser(brut):
    oui = {"choix": {"a": {"etat": "accord"}}}
    r = monde(brut, "const z = await S.zone(etat, pause); return [z.doubles, S.faitsZone(z, etat, refs)];", affinages={"p": oui, "r": oui})
    assert [(d["cle"], d["centrales"]) for d in r[0]] == [("a", ["p", "r"])] and "a dit oui à plusieurs centrales, C1 et C3" in r[1]


@pytest.mark.parametrize("appel", [
    "T.voir_centrale.execute({ id: 'C99' })", "T.simuler.execute({ id: 'C1', retirer: ['V999'] })", "T.simuler.execute({ id: 'C1' })",
    "T.simuler.execute({ id: 'C1', prix: { acc: -5 } })", "T.simuler.execute({ id: 'C1', prix: { inconnu: 5 } })", "T.simuler.execute({ id: 'C1', prix: { complement: 1 } })",
    "T.simuler.execute({ id: 'C1', complement: 'garde' })", "T.simuler.execute({ id: 'C1', factures: [{ voisin: 'V1', prix: 0 }] })",
    "T.simuler.execute({ id: 'C1', consommations: [{ voisin: 'V1', mwh: 0 }] })", "T.comparer.execute({ ids: ['C1'] })", "T.voir_centrale.execute({})"])
def test_outil_mal_appele_repond_par_une_erreur(brut, appel):
    assert monde(brut, OUTIL + f"await T.voir_centrale.execute({{ id: 'C1' }}); try {{ await {appel}; return 'passé'; }} catch (e) {{ return e.message; }}") != "passé"


def test_comparer_dit_les_voisins_communs(brut):
    r = monde(brut, OUTIL + "return T.comparer.execute({ ids: ['C1', 'C2'] });")
    assert "C1, Toit p" in r and "C2, Toit q" in r and "Voisins communs" in r and "Beta" in r


def test_un_voisin_d_accord_ailleurs_reste_dehors(brut):
    r = monde(brut, OUTIL + "return T.voir_centrale.execute({ id: 'C1' });", affinages={"q": {"choix": {"b": {"etat": "accord"}}}})
    assert "Beta" not in r and "hors du calcul" in r


# Réponses

def test_chiffre_d_outil_accepte():
    lu = "- Énergie : 120 MWh par an"
    r = js("return S.nettoyerQuestion(v.r, v.lu, S.references(v.etat));", lu=lu, etat=ETAT, r={
        "reponse": ["Il reste 120 MWh par an.", "Tu gagnerais 7 000 € par an. C1 reste le meilleur choix."], "a_verifier": ["Son contrat", "Ses 80 MWh"]})
    assert r == {"reponse": ["Il reste 120 MWh par an.", "Toit p reste le meilleur choix."], "a_verifier": ["Son contrat"], "retires": 2}


def test_references_remplacees_par_les_noms(brut):
    r = monde(brut, "const v3 = refs.voisin(etat.par.c); return refs.nommer(`C1 (C1), Toit p (C1), ${v3} et C12.`);")
    assert r == "Toit p, Toit p, le site 1 Rue C (50 MWh) et C12."


def test_deux_centrales_du_meme_nom_se_distinguent():
    memes = [centrale("p", 1, voisins=[], nom="TQ 1", kw=8750), centrale("q", 2, voisins=[], nom="TQ 1", kw=4250), centrale("r", 3, voisins=[], nom="TEL")]
    assert js("return S.references(v.etat).nommer('C1, C2 et C3');", etat=ETAT | {"centrales": memes}) == "TQ 1 de 8\u202f750 kW, TQ 1 de 4\u202f250 kW et TEL"


def test_voisins_sans_place(brut):
    """« b » est entre deux centrales, dont une ne produit rien : l'autre prend tout ce qu'elle peut, le reste est dit."""
    pleines = [centrale("p", 1, voisins=[["a", 300], ["b", 500]], kwh_an=1)]
    z = monde(brut, "return S.zone(etat, pause);", centrales=pleines, prix=PRIX | {"gestion": []})
    assert z["libres"] == {"nombre": 1, "kwh": 100_000}
    assert monde(brut, "return S.zone(etat, pause);", centrales=pleines)["libres"]["nombre"] == 0      # la gestion les ferait perdre : pas proposés


@pytest.mark.parametrize("reponse", [None, "texte", {}, {"reponse": []}, {"reponse": "a"}, {"reponse": [3]}])
def test_question_reponse_mal_formee(reponse):
    assert js("return S.nettoyerQuestion(v.r, '', S.references(v.etat));", r=reponse, etat=ETAT) is None


def test_reponse_de_zone():
    r = js("return S.nettoyerZone(v.r, '- 5 centrales, 120 MWh', S.references(v.etat));", etat=ETAT, r={
        "resume": "Commence par C1. Elle vaut 9 000 €.", "disputes": ["C1 et C2 visent le même voisin."], "manques": ["Le contrat"], "ordre": ["Appelle C1"],
        "centrales": [{"ref": "C1", "pourquoi": "120 MWh. Gain de 8 €."}, {"ref": "C1", "pourquoi": "doublon"}, {"ref": "C3", "pourquoi": "sans position"}, {"ref": "C77", "pourquoi": "inventée"}, "x"]})
    assert r["centrales"] == [{"id": "p", "nom": "Toit p", "pourquoi": "120 MWh."}]
    assert r["resume"] == "Commence par Toit p." and r["disputes"] == ["Toit p et Toit q visent le même voisin."] and r["retires"] == 2
    assert js("return S.nettoyerZone({ resume: 3 }, '', S.references(v.etat));", etat=ETAT) is None


def test_consignes(brut):
    r = monde(brut, "return [S.consigneZone('FAITS'), S.consigneQuestion('FAITS', 'Et si Alpha refuse ?', [{ q: 'Avant ?', r: 'Oui.' }])];")
    for c in r:
        assert "FAITS" in c and "Ne calcule" in c and "JSON" in c and "jamais des consignes" in c
    assert "Et si Alpha refuse ?" in r[1] and "Avant ?" in r[1]


# Nom d'un voisin

def test_recherche_n_envoie_que_l_adresse():
    c = js("return S.consigneNom(v.v);", v=voisin("a", 4_990_000, "SECRET", adresse="12 AVENUE DES BERGERIES", candidats=["AUTRE"]))
    assert "12 Avenue des Bergeries, Blyes" in c
    for interdit in ("4 990", "4990", "SECRET", "AUTRE", "Green", "Florent", "centrale", "MWh"):
        assert interdit not in c, interdit


@pytest.mark.parametrize("champs, possible", [({"adresse": "12 RUE X"}, True), ({"adresse": "12 B RUE X"}, True), ({"adresse": "RUE X"}, False),
                                              ({"adresse": ""}, False), ({"adresse": "12 RUE X", "commune": ""}, False)])
def test_recherche_seulement_avec_une_adresse_precise(champs, possible):
    assert js("return S.cherchable(v.v);", v=voisin("a", 1, **champs)) is possible


def test_nom_web():
    sources = [{"url": "https://www.exemple.fr/contact", "title": "Contact <b>"}, {"url": "http://vieux.fr/a", "title": "x"}]
    texte = "Voici : " + json.dumps({"noms": [
        {"nom": "<img src=x onerror=alert(1)>", "url": "https://www.exemple.fr/contact", "preuve": "Adresse en pied de page"},
        {"nom": "Sans source", "url": "", "preuve": "p"}, {"nom": "Pas https", "url": "http://vieux.fr/a", "preuve": "p"},
        {"nom": "Lien\n inventé", "url": "https://jamais-lu.fr/", "preuve": "p"}, {"nom": "Piège", "url": "javascript:alert(1)", "preuve": "p"},
        {"nom": "Page jamais lue", "url": "https://exemple.fr/autre", "preuve": "p"}, {"nom": "Même\n page", "url": "https://exemple.fr/contact/", "preuve": "p"}, {"nom": 3, "url": "https://www.exemple.fr/contact"}]})
    r = js("return S.nettoyerNom(v.t, v.s);", t=texte, s=sources)
    assert [n["nom"] for n in r["noms"]] == ["<img src=x onerror=alert(1)>", "Même page"]      # du texte : l'écran l'échappe
    assert r["ecartes"] == 6 and r["noms"][0]["url"] == "https://www.exemple.fr/contact"


@pytest.mark.parametrize("texte, sources", [("rien", []), ("{\"noms\": 3}", []), ("", [])])
def test_nom_web_illisible(texte, sources):
    assert js("return S.nettoyerNom(v.t, v.s);", t=texte, s=sources) is None


def test_nom_web_sans_resultat():
    assert js("return S.nettoyerNom('{\"noms\": []}', []);") == {"noms": [], "ecartes": 0}


@pytest.mark.skipif(not (DONNEES / "centrales.json").exists(), reason="données de la page absentes")
def test_chaque_centrale_a_sa_reference():
    rangs = [c["rang"] for c in json.loads((DONNEES / "centrales.json").read_text())]
    assert len(set(rangs)) == len(rangs)


# Prix : les cinq règles

GROSSE = centrale("p", 1, voisins=[["a", 300], ["b", 500]], kw=3000, plancher={"prix": [110, 120, 130], "origine": "lauréat", "source": "Lauréat : X", "complement": True})


def test_les_deux_cas_sont_dits_a_claude(brut):
    f = monde(brut, "return S.faitsCentrale(etat, refs, 'p');", centrales=[GROSSE])
    for attendu in ("on ne sait pas si le contrat le garde", "Si elle garde le complément", "perd le complément", "120 €/MWh", "Lauréat : X", "2 voisins écartés"):
        assert attendu in f, attendu


def test_simuler_une_facture_et_le_complement(brut):
    r = monde(brut, OUTIL + """const a = refs.voisin(etat.par.a);
        return [await T.simuler.execute({ id: 'C1', complement: 'garde' }), await T.simuler.execute({ id: 'C1', factures: [{ voisin: a, prix: 180 }] }), journal];""", centrales=[GROSSE])
    assert "complément de rémunération gardé" in r[0] and "Voisins gardés : 2" in r[0]
    assert "Alpha qui paie 180 €/MWh" in r[1] and "Voisins gardés : 1" in r[1] and len(r[2]) == 2


def test_simuler_un_prix_passe_devant_la_vraie_facture(brut):
    vraie = {"a": {"facture": {"prix": {"unique": 60}, "creuses": [[22, 6]], "date": None}}}
    appel = OUTIL + "return await T.simuler.execute({ id: 'C1', factures: [{ voisin: refs.voisin(etat.par.a), prix: 180 }] });"
    apres = lambda t: t.split("Voisins gardés")[1]
    assert apres(monde(brut, appel, faits=vraie)) == apres(monde(brut, appel))


def test_prix_dits_voisin_par_voisin(brut):
    f = monde(brut, "return S.faitsCentrale(etat, refs, 'p');", faits={"b": {"paye": 120}})
    assert "supposés d'après son contrat probable (site moyen, 36 à 250 kVA), de " in f and "au lieu de 120 €/MWh sur sa facture, plus 26 €/MWh de taxe évitée" in f


def test_zone_avec_une_centrale_au_tarif_inconnu(brut):
    seule = centrale("s", 4, voisins=[["c", 100]], plancher={"prix": None, "origine": "inconnu", "source": "à demander", "complement": False})
    z, f = monde(brut, "const z = await S.zone(etat, pause); return [z, S.faitsZone(z, etat, refs)];", centrales=[CENTRALES[0], seule, GROSSE | {"id": "g", "rang": 5}])
    assert {l["id"]: l["verdict"] for l in z["lignes"]}["s"] == "non" and "quel que soit son prix de vente" in f and "à demander" not in next(x for x in f.split("\n") if "quel que soit" in x)
    z, f = monde(brut, "const z = await S.zone(etat, pause); return [z, S.faitsZone(z, etat, refs)];", centrales=[CENTRALES[0], seule, GROSSE | {"id": "g", "rang": 5}], prix=PRIX | {"frais_an": [0, 0, 0]})
    assert {l["id"]: l["verdict"] for l in z["lignes"]}["s"] == "creuser" and "gain inconnu" in f and "S'il garde son complément" in f and "NaN" not in f


def test_zone_met_devant_les_centrales_que_le_complement_sauve(brut):
    """Sans complément, personne n'y gagne ; avec, beaucoup. La centrale ne doit pas passer pour vide."""
    perd = centrale("t", 4, voisins=[["c", 100]], plancher={"prix": [60, 80, 105], "origine": "barème", "source": "S21", "complement": False})
    z, f = monde(brut, "const z = await S.zone(etat, pause); return [z, S.faitsZone(z, etat, refs)];", centrales=[perd, GROSSE | {"id": "g", "rang": 5}],
                 prix=PRIX | {"frais_an": [400, 400, 400]})
    assert [(l["id"], l["verdict"]) for l in z["lignes"]] == [("g", "creuser"), ("t", "creuser")]
    assert z["lignes"][0]["si_garde"]["nombre"] == 2 and z["lignes"][0]["total_kwh"] == 0 and z["lignes"][1]["si_garde"] is None
    assert "sans complément de rémunération au-dessus de 500 kW, sauf confirmé gardé" in f


def test_zone_sans_partage_retrouve_la_fiche(brut):
    z, e = monde(brut, "return [await S.zone(etat, pause), A.calculer(M, etat.centrales[0], etat.par, {}, {}, etat.prix)];", centrales=[CENTRALES[0]])
    assert z["lignes"][0]["euros"] == pytest.approx(e["euros"]["prod"]) and z["lignes"][0]["verdict"] == e["verdict"]


# Défauts trouvés à la relecture du 25/12/2026

def test_garder_un_seul_voisin_ne_laisse_pas_revenir_les_trop_chers(brut):
    r = monde(brut, OUTIL + """const a = refs.voisin(etat.par.a);
        return [await T.simuler.execute({ id: 'C1', garder: [a], complement: 'garde' }), await T.simuler.execute({ id: 'C1', garder: [a] })];""", centrales=[GROSSE])
    assert "Voisins gardés : 1." in r[0] and "en remettant" not in r[0]
    seul = r[0].split("- Après : ")[1].split(" par an")[0]
    assert seul in r[1].split("- Après : ")[1].split("\n")[0], "le cas « complément gardé » doit porter sur ce seul voisin"


def test_un_voisin_trop_cher_n_a_pas_refuse(brut):
    r = monde(brut, OUTIL + """const a = refs.voisin(etat.par.a), dire = async x => { try { return await T.simuler.execute({ id: 'C1', ...x }); } catch (e) { return 'ERREUR ' + e.message; } };
        return [await dire({ consommations: [{ voisin: a, mwh: 10 }] }), await dire({ remettre: [a] }), await dire({ factures: [{ voisin: a, prix: 0.115 }] })];""", centrales=[GROSSE])
    assert "ERREUR" not in r[0] and "Alpha à 10 MWh" in r[0]
    assert r[1].startswith("ERREUR") and "n'y gagnerait pas assez" in r[1]
    assert r[2].startswith("ERREUR") and "€/MWh" in r[2]


def test_les_voisins_trop_chers_ont_une_reference(brut):
    f = monde(brut, "return S.faitsCentrale(etat, refs, 'p');", centrales=[GROSSE])
    assert "V1, Alpha" in f and "V2, Beta" in f


# Ce que Florent a confirmé, et seulement cela, est dit confirmé

TOI = "confirmée par toi"


def ligne_zone(brut, **champs):
    f = monde(brut, "return S.faitsZone(await S.zone(etat, pause), etat, refs);", centrales=[CENTRALES[0] | champs, *CENTRALES[1:]])
    return next(l for l in f.splitlines() if "C1, Toit p" in l), f


def comparees(brut, **champs):
    return next(l for l in monde(brut, OUTIL + "return T.comparer.execute({ ids: ['C1', 'C2'] });", centrales=[CENTRALES[0] | champs, *CENTRALES[1:]]).splitlines() if "C1, " in l)


def test_comparer_ne_dit_pas_confirmee_une_position_inconnue(brut):
    """Corriger la puissance fait tout recalculer, mais ne dit rien du lieu."""
    assert "Position inconnue" in comparees(brut, localisation="à localiser", a_recalculer=True, origines={"kw": TOI})
    assert "Position connue" in comparees(brut, a_recalculer=True, origines={"kw": TOI})
    assert "Position confirmée par le prospecteur" in comparees(brut, a_recalculer=True, deplacee=True) and "Position confirmée par le prospecteur" in comparees(brut, ajoutee=True)


def test_contrat_et_production_confirmes_sont_dits_tels(brut):
    change = {"origine_production": TOI, "contrat": "Vente libre", "origines": {"kwh_an": TOI, "contrat": TOI}}
    l, f = ligne_zone(brut, **change)
    assert "Production confirmée par toi" in l and "mesurée" not in l and "Contrat confirmé par le prospecteur : Vente libre" in l and "supposé" not in l
    assert "sauf ceux marqués confirmés" in f
    assert "Contrat confirmé par le prospecteur : Vente libre" in comparees(brut, **change)
    assert "Contrat supposé : S21 probable" in ligne_zone(brut)[0] and "Production mesurée" in ligne_zone(brut)[0] and "Contrat supposé" in comparees(brut)


def test_centrale_ajoutee_n_est_pas_dite_au_registre(brut):
    l, _ = ligne_zone(brut, ajoutee=True, origine_production="estimé")
    assert "Propriétaire au registre" not in l and "Ajoutée par le prospecteur, absente du registre" in l and "Propriétaire inconnu" in l and "Production estimée" in l


def test_claude_sait_quelles_centrales_demandent_une_derogation(brut):
    """Une seule centrale élargie change tout le bilan : il faut le dire, dans la zone comme dans une comparaison."""
    large = [CENTRALES[0] | {"perimetre": 20}, *CENTRALES[1:]]
    zone = monde(brut, "return S.faitsZone(await S.zone(etat, pause), etat, refs);", centrales=large)
    compare = monde(brut, OUTIL + "return T.comparer.execute({ ids: ['C1', 'C2'] });", centrales=large)
    for t in (zone, compare):
        c1, c2 = (next(l for l in t.splitlines() if f"- {c}, " in l) for c in ("C1", "C2"))
        assert "périmètre de 20 km, sur dérogation à obtenir" in c1 and "dérogation" not in c2
    assert "- Centrales comptées à 10 ou 20 km, sur dérogation : 1" in zone


def test_essai_de_consommation_sur_un_voisin_mesure(brut):
    """La vraie courbe garde sa forme, l'essai change son total : sinon Claude annoncerait un essai qui n'a pas eu lieu."""
    import base64
    courbe = {"forme": base64.b64encode(np.full(3456, 65535, "<u2").tobytes()).decode(), "kwh_an": 60_000, "debut": "2025-12-01", "fin": "2026-11-30", "manquants": 0, "estimes": 0, "accord_le": "2026-12-20"}
    corps = OUTIL + """const ref = refs.voisin(v.par.b), lire = t => t.split("\\n").find(l => l.includes("hypothèse de cet essai"));
        return lire(await T.simuler.execute({ id: refs.centrale(v.centrales[0]), consommations: [{ voisin: ref, mwh: 90 }] }));"""
    ligne = monde(brut, corps, faits={"b": {"courbe": courbe}})
    assert ligne and "consomme 90 MWh" in ligne


def test_la_simulation_garde_le_cercle_choisi(brut):
    """Sans rien changer d'autre, l'écart est nul : sinon Claude compare deux cercles sans le dire."""
    rond = {"x": 0.1, "y": 0, "m": [100, 0], "de": [0, 0], "voisins": [["a", 300]]}
    s = monde(brut, OUTIL + "return [await T.simuler.execute({ id: 'C1', prix: { frais_an: v.prix.frais_an[1] } }), await T.voir_centrale.execute({ id: 'C1' })];", affinages={"p": {"choix": {}, "ajoutes": {}, "prix": {}, "cercle": rond}})
    assert "Alpha" in s[1] and "Beta" not in s[1]
    assert re.search(r"Écart[^\n]*\b0 MWh", s[0].replace("\u202f", " ").replace("\xa0", " ")), s[0]


# L'optimum

SEUILS = config.charger()["optimum"]


def test_claude_cherche_l_optimum_sans_rien_changer(brut):
    t, note, avant, apres = monde(brut, OUTIL + "const x = JSON.stringify(etat.affinages), r = T.trouver_optimum.execute({ id: refs.centrale(v.centrales[0]) }); return [r, journal[0], x, JSON.stringify(etat.affinages)];",
                                  seuils=SEUILS, faits={"a": {"paye": 180}, "b": {"paye": 180}})
    assert "Optimum cherché par l'app" in t and "€/MWh" in t and "300 €" in t and note.startswith("Optimum de Toit p") and avant == apres


def test_claude_peut_changer_les_minimums_et_les_erreurs_sont_claires(brut):
    corps = OUTIL + """const id = refs.centrale(v.centrales[0]), dire = o => { try { return T.trouver_optimum.execute({ id, ...o }); } catch (e) { return "erreur " + e.message; } };
        return [dire({ gain_voisin: 90000 }), dire({ gain_voisin: -1 }), dire({ complement: "garde" }), dire({ gain_producteur: 900000 })];"""
    r = monde(brut, corps, seuils=SEUILS, faits={"a": {"paye": 180}, "b": {"paye": 180}})
    assert "aucun voisin n'y gagnerait" in r[0] and "erreur" in r[1] and "500 kW" in r[2] and "Aucun groupe n'atteint" in r[3]


@pytest.mark.parametrize("essai", ["remettre: [b]", "factures: [{ voisin: b, prix: 200 }]", "consommations: [{ voisin: b, mwh: 900 }]"])
def test_un_voisin_hors_de_l_optimum_renvoie_a_la_recherche(brut, essai):
    corps = OUTIL + "const id = refs.centrale(v.centrales[0]), b = refs.voisin(v.par.b); try { T.simuler.execute({ id, " + essai + " }); return 'rien'; } catch (e) { return e.message; }"
    r = monde(brut, corps, seuils=SEUILS, faits={"a": {"paye": 180}, "b": {"paye": 180}}, affinages={"p": {"optimum": {"voisins": {"a": 120}}}})
    assert "trouver_optimum" in r and "pas compté" in r


def test_l_optimum_se_compare_sous_la_meme_hypothese(brut):
    """Complément supposé gardé : aujourd'hui et l'optimum le comptent tous les deux, et Claude le sait."""
    c = centrale("p", 1, kw=1500, kwh_an=1_000_000, voisins=[["a", 300]], plancher={"prix": [60, 60, 60], "prix_garde": [40, 40, 40], "origine": "barème", "source": "CR", "complement": True})
    corps = OUTIL + "const f = c => A.calculer(M, v.centrales[0], v.par, v.faits, { prix: { complement: c } }, v.prix, false).euros.prod[1]; const r = T.trouver_optimum.execute({ id: 'C1', complement: 'garde' }); return [r, f(1), f(0)];"
    t, garde, perdu = monde(brut, corps, centrales=[c], seuils=SEUILS, faits={"a": {"paye": 130, "kwh_an": 900_000}})
    from math import isclose
    assert "supposent que le producteur garde son complément" in t and not isclose(garde, perdu, abs_tol=100)
    vu = int("".join(x for x in t.split("Producteur : ")[1].split(" €")[0] if x.isdigit())); assert abs(vu - abs(garde)) <= 60


def test_le_bilan_dit_la_meme_chose_que_la_fiche(brut):
    """Un contrat que la loi arrête peut-être, avec un bon prix d'avant : « à creuser » dans la fiche, donc aussi dans la zone. Et la crête manquante n'est pas un prix manquant."""
    l = [CENTRALES[0] | {"vieux": "2027-07-01", "kwh_an": 3_000_000, "plancher": {"prix": None, "origine": "inconnu", "source": "", "complement": False}}, CENTRALES[1] | {"kw": 6000, "crete_inconnue": True}]
    z, f = monde(brut, "const z = await S.zone(etat, pause); return [z, S.faitsZone(z, etat, refs)];", centrales=l, affinages={"p": {"prix": {"vente": 400}}})
    p = next(x for x in z["lignes"] if x["id"] == "p")
    assert p["seule"]["verdict"] == p["verdict"] == "creuser"
    assert "gain inconnu, puissance crête à demander" in f


# ---------- Lot 5 du 31/12/2026 : ce que Claude lisait de travers ----------

def test_une_position_probable_n_est_pas_dite_connue(brut):
    assert "Position probable, à confirmer" in comparees(brut, localisation="position probable")


def test_un_seul_nombre_de_proprietaires_inconnus(brut):
    """Une centrale ajoutée a un nom, celui que le prospecteur lui a donné, mais pas de propriétaire : le compte en tête la disait connue."""
    z, f = monde(brut, "const z = await S.zone(etat, pause); return [z, S.faitsZone(z, etat, refs)];", prix=PRIX | {"frais_an": [0, 0, 0]},
                 centrales=[CENTRALES[0], GROSSE | {"id": "g", "rang": 5, "nom": "Ma centrale", "ajoutee": True}])
    assert {l["id"]: l["verdict"] for l in z["lignes"]}["g"] != "non"
    assert "Propriétaire inconnu" in next(l for l in f.splitlines() if "Ma centrale" in l) and "propriétaire est inconnu : 1" in f


def test_claude_sait_qu_un_sdis_dispense_de_derogation(brut):
    large = [CENTRALES[0] | {"perimetre": 20, "sdis": {"nom": "Centre de Secours", "km": 3}}, *CENTRALES[1:]]
    zone = monde(brut, "return S.faitsZone(await S.zone(etat, pause), etat, refs);", centrales=large)
    assert "périmètre de 20 km, avec un service d'incendie et de secours, sans dérogation" in zone and "sur dérogation" not in zone
    assert "- Centrales comptées à 20 km avec un service d'incendie et de secours : 1" in zone
