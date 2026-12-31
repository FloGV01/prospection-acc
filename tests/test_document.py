"""La fiche PDF à laisser au producteur : une page, au logo, sans le nom d'aucun voisin."""
import base64
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
JOUR = {"p": [[[0] * 40 + [100] * 20 + [0] * 36] * 2] * 4, "s": [[[30] * 96] * 2] * 4}

MEME = {"total_kwh": 100_000, "nombre": 3, "autoconsommation": 1 / 3}      # le complément ne change pas les voisins


def rang(cle, **champs):
    return {"cle": cle, "nom": "SECRET SARL", "mention_nom": "identifiée", "adresse": "12 RUE CACHÉE", "commune": "Blyes", "naf2": "10", "source": "mesuré",
            "confiance": "A", "kwh_an": 200_000, "recu_kwh": 60_000, "ajout_kwh": 60_000, "prix": 96, "etat": "recruter"} | champs


def centrale(**champs):
    return {"nom": "Toit d'Été", "commune": "Blyes", "kw": 250, "kwh_an": 300_000, "origine_production": "registre", "localisation": "nom retrouvé",
            "date_service": "2024-05-02", "contrat": "S21 probable", "acc": "oui", "partage_kwh": 1, "plancher": {"prix": [88, 95, 105]}} | champs


def resultat(**champs):
    return {"rangs": [rang("a"), rang("b", naf2="47", recu_kwh=30_000, confiance="D", source="estimé"), rang("c", recu_kwh=10_000)], "nombre": 3, "total_kwh": 100_000,
            "autoconsommation": 1 / 3, "euros": {"prod": [1234, 1234, 3000], "conso": [0, 800, 1600]}, "scenarios": [{"prix": [108, 62]}, {"prix": [115, 66]}], "cas": [{"quoi": "seul", "ecos": [{"commission": 15}]}], "plancher": [88, 95, 105],
            "prix_donnes": {}, "frais": [250, 750, 1500]} | champs


def js(corps, **valeurs):
    code = (f"const D = require({json.dumps(str(APP / 'document.js'))}), P = require({json.dumps(str(APP / 'pdf.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            f"process.stdout.write(JSON.stringify((() => {{ {corps} }})()))")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def textes(brut):
    return re.sub(" +", " ", " ".join(re.sub(r"\\([()\\])", r"\1", m) for m in re.findall(r"\(((?:\\.|[^\\()])*)\) Tj", brut.decode("cp1252"))).replace("\xa0", " "))


def pdf(c=None, e=None, logo=None):
    brut = base64.b64decode(js("return Buffer.from(D.pdf(v.c, v.e, v.jour, '2026-12-26', v.logo && {...v.logo, octets: Buffer.from(v.logo.b64, 'base64')})).toString('base64');",
                               c=c or centrale(), e=e or resultat(), jour=JOUR, logo=logo))
    return brut, textes(brut)


# Le fichier

def test_le_fichier_est_un_pdf_coherent():
    brut, _ = pdf()
    assert brut.startswith(b"%PDF-1.4") and brut.rstrip().endswith(b"%%EOF")
    debut = int(re.search(rb"startxref\n(\d+)", brut)[1])
    assert brut[debut:debut + 4] == b"xref"
    places = [int(x) for x in re.findall(rb"(\d{10}) 00000 n", brut)]
    assert places and all(re.match(rb"%d 0 obj" % (i + 1), brut[p:]) for i, p in enumerate(places))
    for longueur, corps in re.findall(rb"/Length (\d+)[^>]*>>\nstream\n(.*?)\nendstream", brut, re.S):
        assert int(longueur) == len(corps)
    assert brut.count(b"/Type /Page ") == 1


def test_plusieurs_pages():
    code = """const d = P.page('T'); if (v.logo) d.photo({ octets: Buffer.from('JPEG'), l: 10, h: 5 }, 10, 10, 50); d.texte(10, 10, 'un', {}); d.nouvelle(); d.texte(10, 10, 'deux', {}); d.nouvelle();
      d.partout((n, total) => d.texte(10, 800, `Page ${n} sur ${total}`, {})); return Buffer.from(d.fin()).toString('base64');"""
    for logo in (False, True):
        brut = base64.b64decode(js(code, logo=logo))
        debut = int(re.search(rb"startxref\n(\d+)", brut)[1])
        places = [int(x) for x in re.findall(rb"(\d{10}) 00000 n", brut)]
        assert brut[debut:debut + 4] == b"xref" and all(re.match(rb"%d 0 obj" % (i + 1), brut[p:]) for i, p in enumerate(places))
        filles = [int(n) for n in re.search(rb"/Kids \[([^\]]+)\] /Count 3", brut)[1].replace(b" 0 R", b"").split()]
        assert len(filles) == 3
        for n, mots in zip(filles, (["un", "Page 1 sur 3"], ["deux", "Page 2 sur 3"], ["Page 3 sur 3"])):
            objet = brut[places[n - 1]:]
            assert re.match(rb"\d+ 0 obj\n<< /Type /Page /Parent 2 0 R", objet) and (b"/XObject << /I1 8 0 R >>" in objet.split(b"endobj")[0]) == logo
            contenu = int(re.search(rb"/Contents (\d+) 0 R", objet)[1])
            assert textes(brut[places[contenu - 1]:].split(b"endstream")[0]) == " ".join(mots)
        assert brut.count(b"/Subtype /Image") == logo


def test_accents_euro_et_parentheses():
    brut = base64.b64decode(js("const d = P.page('T'); d.texte(10, 10, v.t, {}); return Buffer.from(d.fin()).toString('base64');", t="Été, 5 € (œuf) \\ −3 Ω"))
    assert textes(brut) == "Été, 5 € (œuf) \\ -3 ?"


def test_largeur_et_coupure():
    assert js("return P.largeur('AAA', 10, false);") == pytest.approx(20.01)
    lignes = js("return P.couper('un deux trois quatre cinq', 60, 10, false);")
    assert len(lignes) > 1 and " ".join(lignes) == "un deux trois quatre cinq" and all(js("return P.largeur(v.l, 10, false);", l=l) <= 60 for l in lignes)


def test_logo_embarque():
    brut, _ = pdf(logo={"b64": base64.b64encode(b"\xff\xd8faux\xff\xd9").decode(), "l": 900, "h": 210})
    assert b"/DCTDecode" in brut and b"\xff\xd8faux\xff\xd9" in brut and b"/Width 900" in brut


# Ce qu'il dit

def test_les_chiffres_de_la_fiche():
    _, t = pdf()
    for attendu in ("Toit d'Été", "Blyes, 250 kW", "26/12/2026", "100 MWh", "33 %", "+1 200 €", "3 000 €", "Industrie alimentaire", "Commerce de détail"):
        assert attendu in t, attendu


def test_aucun_voisin_reconnaissable():
    brut, t = pdf()
    assert "SECRET" not in t and "CACH" not in t.upper().replace("CACHER", "") and b"SECRET" not in brut


def test_estimations_dites():
    _, t = pdf(centrale(origine_production="modèle"))
    assert "Estimation avant étude" in t and "ni offre ni engagement" in t and "production estimée" in t.lower()
    assert "2 mesurées, 1 estimée" in t and "supposé" in t


def test_complement_deux_cas():
    e = resultat(cas=[{"quoi": "perdu", "ecos": [{"commission": 15}], "euros": {"prod": [-9000, -5000, -100]}, **MEME}, {"quoi": "garde", "ecos": [{"commission": 15}], "euros": {"prod": [10, 2000, 4000]}, **MEME}], euros={"prod": [-9000, -5000, -100], "conso": None})
    _, t = pdf(e=e)
    assert "Sans complément" in t and "-5 000 €" in t and "S'il est gardé" in t and "+2 000 €" in t


def test_prix_de_vente_inconnu():
    _, t = pdf(centrale(plancher={"prix": None}), resultat(euros={"prod": None, "conso": None}, plancher=None))
    assert "À calculer avec votre prix de vente" in t


def test_beaucoup_d_activites_se_regroupent():
    noms = ["10", "11", "13", "14", "15", "16", "17", "18", "20"]
    _, t = pdf(e=resultat(rangs=[rang(k, naf2=k, recu_kwh=10_000) for k in noms]))
    assert "Autres activités" in t


def test_tout_tient_dans_la_page():
    long = centrale(nom="Centrale photovoltaïque du parc industriel de la plaine de l'Ain, bâtiment logistique numéro 12 nord et extension", contrat="Date de mise en service inconnue", acc="à vérifier", plancher={"prix": [88, 95, 105], "complement": True})
    noms = ["10", "11", "13", "14", "15", "16", "17", "18", "20"]
    e = resultat(rangs=[rang(k, naf2=k, recu_kwh=10_000) for k in noms], cas=[{"quoi": q, "ecos": [{"commission": 15}], "euros": {"prod": [-90_000, -50_000, 1000]}, **MEME} for q in ("perdu", "garde")])
    for t, x, y in js("""const vus = [], page = P.page; const d = D.pdf(v.c, v.e, v.jour, '2026-12-26', null, (t, x, y, l) => vus.push([t, x + l, y])); return vus;""", c=long, e=e, jour=JOUR):
        assert x <= 595.3 - 30 and 20 <= y <= 842 - 20 and (y < 790 or y in (810, 821)), (t, y)


def test_nom_du_fichier():
    assert js("return D.fichier(v.c, '2026-12-26');", c=centrale()) == "acc-toit-d-ete-2026-12-26.pdf"


# La fiche du voisin

def voisin(**champs):
    return rang("a", nom="Martin SA (MARTIN ET FILS) (MSA)", adresse="12 RUE DU PORT", distance_m=1234, prix=81, haut=[62, 91, 131], accise=0, gestion=66, couverture=.5, economie=[-590, 3020, 15356]) | champs


def fiche_voisin(v=None, c=None):
    brut = base64.b64decode(js("return Buffer.from(D.voisin(v.c, v.v, '2026-12-26', null)).toString('base64');", c=c or centrale(nom="Toit SECRET", proprietaire="Producteur SECRET"), v=v or voisin()))
    return textes(brut).replace("€ /", "€/")


def test_fiche_du_voisin():
    t = fiche_voisin()
    for attendu in ("Pour Martin SA, Blyes", "60 MWh", "50 % de votre consommation", "81 €/MWh", "+3 000 €", "de -600 € à +15 400 €", "Vous gardez votre fournisseur", "à environ 1,2 km", "supposé : environ 91 €/MWh", "ni offre ni engagement"):
        assert attendu in t, (attendu, t)


def test_fiche_du_voisin_ne_dit_rien_du_producteur():
    t = fiche_voisin()
    assert "SECRET" not in t and "250 kW" not in t and "95" not in t and "S21" not in t


def test_fiche_du_voisin_nom_incertain():
    for mention in ("probable", "inconnue"):
        t = fiche_voisin(voisin(mention_nom=mention))
        assert "Martin" not in t and "Pour le site du 12 rue du port, Blyes" in t
    assert "Pour votre site de Blyes" in fiche_voisin(voisin(mention_nom="inconnue", adresse=None))


def test_fiche_du_voisin_dit_ce_que_la_loi_peut_changer():
    t = fiche_voisin(voisin(accise=26.35, haut=[88, 117, 157], economie=[0, 4600, 9000]))
    assert "loi de finances 2027" in t and "environ 3 000 €" in t
    assert "loi de finances" not in fiche_voisin()


def test_fiche_du_voisin_avec_sa_facture():
    t = fiche_voisin(voisin(paye=91))
    assert "Prix payé, d'après vous : 91 €/MWh" in t and "supposé" not in t


def test_quand_proposer_la_fiche_du_voisin():
    ok = lambda **c: js("return D.proposable(v.v);", v=voisin(**c))
    assert ok() is True
    assert not ok(prix=None) and not ok(economie=None) and not ok(economie=[-9, 40, 90]) and not ok(naf2="98"), "un immeuble, c'est chaque foyer"
    assert not ok(accise=26.35, economie=[0, 1500, 3000]), "sans l'avantage de taxe, il perdrait"


def test_un_voisin_sans_nom_ne_se_lit_pas_dans_le_fichier():
    r = js("return [D.fichierVoisin({ nom: 'Consommateur non identifié', mention_nom: 'à trouver', ajoute: true, adresse: '', commune: '' }, 'J'), D.fichierVoisin({ nom: 'Four', mention_nom: 'confirmée', ajoute: true, adresse: '', commune: '' }, 'J')];")
    assert r == ["solaire-voisin-J.pdf", "solaire-four-J.pdf"]


def test_nom_du_fichier_du_voisin():
    assert js("return [D.fichierVoisin(v.v, '2026-12-26'), D.fichierVoisin({...v.v, mention_nom: 'inconnue'}, '2026-12-26')];", v=voisin()) == ["solaire-martin-sa-2026-12-26.pdf", "solaire-12-rue-du-port-2026-12-26.pdf"]


def test_aucun_prix_quand_personne_n_est_compte():
    _, t = pdf(e=resultat(scenarios=[{"nom": "normal", "kwh": 0, "gain": 0, "prix": [None, None]}, {"nom": "optimiste", "kwh": 1, "gain": 0, "prix": [90, 50]}]))
    assert "Prix aux voisins" not in t and "null" not in t


def test_l_energie_suit_le_gain_quand_le_complement_change_les_voisins():
    un = {"quoi": "perdu", "ecos": [{"commission": 15}], "euros": {"prod": [-3000, -1900, -1500]}, "total_kwh": 428_000, "nombre": 2, "autoconsommation": .2}
    deux = un | {"quoi": "garde", "euros": {"prod": [-2000, -100, 6400]}, "total_kwh": 463_000, "nombre": 4, "autoconsommation": .25}
    t = pdf(e=resultat(cas=[un, deux], euros=un["euros"], nombre=2, total_kwh=428_000))[1]
    assert "428 à 463 MWh" in t and re.search(r"\b2 à 4(?![,\d])", t) and "20 à 25 %" in t


@pytest.mark.parametrize("champs, attendu", [({"perimetre": 20, "sdis": {"nom": "X"}}, "si les pompiers participent"), ({"perimetre": 10}, "sur dérogation à obtenir")])
def test_un_perimetre_elargi_dit_sa_condition(champs, attendu):
    assert attendu in pdf(c=centrale(**champs))[1] and attendu not in pdf()[1]
