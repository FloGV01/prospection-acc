"""Contacts : ce qui vient de la base est contrôlé, et chaque message dit d'où vient le contact."""
import json
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"


def js(expression, **valeurs):
    code = (f"const M = require({json.dumps(str(APP / 'contacts.js'))}); const K = require({json.dumps(str(APP / 'calculs.js'))});"
            f"const A = require({json.dumps(str(APP / 'analyse.js'))}); const v = {json.dumps(valeurs)};"
            f"process.stdout.write(JSON.stringify({expression}) ?? 'null')")
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def contact(**champs):
    return {"nom": "Société X", "role": "exploitant de la centrale", "tel": "01 40 90 23 00", "mail": "contact@x.fr",
            "adresse": "1 rue A, 92000 Nanterre", "source": "mentions légales de x.fr", "url": "https://x.fr/mentions",
            "vu": "2026-12-23"} | champs


def dossier(**champs):
    return {"societe": "Société X", "certitude": "probable", "preuves": [{"texte": "Même lieu-dit", "url": "https://x.fr"}],
            "contacts": [contact()]} | champs


def centrale(**champs):
    return {"rang": 13, "id": "a", "nom": None, "commune": "Lagnieu", "kw": 2405, "date_service": "2020-10-01",
            "contrat": "Appel d'offres probable", "acc": "à vérifier", "localisation": "placée à la main",
            "origine_production": "registre", "kwh_an": 2_669_890, "partage_kwh": 171_000, "nb_consommateurs": 3, "potentiel": {"kwh": 2_669_890, "nombre": 14},
            "bons_consommateurs": 3, "meilleurs": [{"nom": "ST GOBAIN"}]} | champs


# Lecture de la base

def test_un_dossier_complet_est_garde_tel_quel():
    r = js("M.lire(v.d)", d=dossier())
    assert r["societe"] == "Société X" and r["contacts"][0]["tel"] == "01 40 90 23 00" and r["contacts"][0]["url"] == "https://x.fr/mentions"


@pytest.mark.parametrize("doc", [None, {}, [], {"societe": 3}, {"societe": "  "}])
def test_un_dossier_sans_societe_est_ignore(doc):
    assert js("M.lire(v.d)", d=doc) is None


def test_un_contact_sans_source_ou_sans_date_n_est_pas_montre():
    r = js("M.lire(v.d)", d=dossier(contacts=[contact(source=""), contact(vu=None), contact(url="javascript:alert(1)"), contact(nom="Bon"), 3]))
    assert [c["nom"] for c in r["contacts"]] == ["Bon"]


def test_un_telephone_ou_un_mail_mal_forme_est_retire():
    r = js("M.lire(v.d)", d=dossier(contacts=[contact(tel="javascript:1", mail="x@y?bcc=z@t.fr")]))["contacts"][0]
    assert r["tel"] == "" and r["mail"] == ""


def test_seuls_les_champs_prevus_sont_lus():
    r = js("M.lire(v.d)", d=dossier(contacts=[contact(naissance="1970", contexte="remarque")]))["contacts"][0]
    assert "naissance" not in r and "contexte" not in r


def test_ce_qui_est_ecarte_est_compte():
    r = js("M.lire(v.d)", d=dossier(contacts=[contact(), contact(url="http://x.fr"), contact(tel="+33 (0)1 40")], preuves=[{"texte": "Sans lien"}]))
    assert r["ecartes"] == 3 and r["preuves"] == [] and len(r["contacts"]) == 2
    assert js("M.lire(v.d)", d=dossier())["ecartes"] == 0


def test_sans_preuve_un_proprietaire_n_est_jamais_sur():
    assert js("M.proprietaire(M.lire(v.d))", d=dossier(certitude="sûr", preuves=[])) == "Société X (probable)"


def test_deux_contacts_de_meme_nom_ont_chacun_leur_message():
    assert js("M.cle('a', v.x) !== M.cle('a', v.y) && M.cle('a', v.x) !== M.cle('b', v.x)", x=contact(), y=contact(role="autre service")) is True


def test_le_contrat_reste_suppose_dans_les_faits():
    consigne = js("M.consigne(v.c, M.lire(v.d), M.lire(v.d).contacts[0])", c=centrale(acc="oui"), d=dossier())
    assert "contrat supposé" in consigne and "à confirmer" in consigne


# Propriétaire retrouvé

def test_le_proprietaire_retrouve_remplace_sans_nom_et_dit_qu_il_est_probable():
    c = centrale(proprietaire="Société X (probable)")
    assert js("K.nom(v.c)", c=c) == "Société X (probable)"
    assert js("K.nom(v.c)", c=centrale()).startswith("Sans nom")
    assert js("K.nom(v.c)", c=centrale(nom="Registre", proprietaire="Autre")) == "Registre"
    assert js("K.prochaineAction(v.c, 100)", c=c).startswith("Demander au producteur")


@pytest.mark.parametrize("certitude, attendu", [("probable", "Société X (probable)"), ("sûr", "Société X"), (None, "Société X (probable)")])
def test_sans_preuve_formelle_le_proprietaire_est_probable(certitude, attendu):
    assert js("M.proprietaire(M.lire(v.d))", d=dossier(certitude=certitude)) == attendu


# Message

def test_claude_ne_recoit_ni_euros_ni_nom_de_consommateur():
    consigne = js("M.consigne(v.c, M.lire(v.d), M.lire(v.d).contacts[0])", c=centrale(), d=dossier())
    assert "€" not in consigne and "GOBAIN" not in consigne and "Lagnieu" in consigne and "Société X" in consigne
    assert "probable" in consigne and "01 40 90" not in consigne and "contact@x.fr" not in consigne


@pytest.mark.parametrize("mail, mot", [("contact@x.fr", "e-mail"), ("", "appel")])
def test_sans_mail_on_prepare_un_appel(mail, mot):
    d = dossier(contacts=[contact(mail=mail)])
    assert mot in js("M.consigne(v.c, M.lire(v.d), M.lire(v.d).contacts[0])", c=centrale(), d=d).split("\n")[0]


def message(reponse, certitude="sûr", **champs):
    return js("M.nettoyer(v.r, v.c, M.lire(v.d), M.lire(v.d).contacts[0])", r=reponse, c=centrale(**champs), d=dossier(certitude=certitude))


@pytest.mark.parametrize("phrase", ["Je suis Florent, de GREEN'01, bureau d'études en énergie.", "Je travaille chez GREEN’01.",
                                    "Des voisins pourraient absorber environ 2 670 MWh par an.", "Quel est votre contrat de vente ?"])
def test_une_phrase_juste_reste_dans_le_message(phrase):
    r = message({"objet": "Échange avec GREEN'01", "message": phrase})
    assert phrase in r["texte"] and r["retires"] == 0 and r["objet"] == "Échange avec GREEN'01"


@pytest.mark.parametrize("phrase", ["Vos voisins peuvent absorber 2 670 MWh par an.", "Vous y gagnerez à coup sûr.", "Un revenu en plus, garanti."])
def test_une_estimation_affirmee_ou_une_promesse_est_retiree(phrase):
    r = message({"objet": "a", "message": "Bonjour. " + phrase})
    assert phrase not in r["texte"] and r["retires"] == 1


@pytest.mark.parametrize("phrase", ["Vous exploitez la centrale de Lagnieu.", "Votre centrale fait 2 405 kW."])
def test_un_exploitant_probable_n_est_jamais_affirme(phrase):
    r = message({"objet": "Votre centrale", "message": "Bonjour. " + phrase}, certitude="probable")
    assert phrase not in r["texte"] and "Votre centrale" not in r["objet"]
    assert "Pouvez-vous me confirmer qui exploite cette centrale ?" in r["texte"]


def test_la_question_sur_l_exploitant_n_est_pas_posee_deux_fois():
    r = message({"objet": "a", "message": "Bonjour. Exploitez-vous la centrale de Lagnieu ?"}, certitude="probable")
    assert "Exploitez-vous la centrale de Lagnieu ?" in r["texte"] and "Pouvez-vous me confirmer" not in r["texte"]


def test_le_message_dit_toujours_la_source_et_le_droit_de_refus():
    r = message({"objet": "Votre centrale", "message": "Bonjour,\n\nVotre centrale fait 2 405 kW."})
    assert r["texte"].startswith("Bonjour,\n\nVotre centrale fait 2 405 kW.\n\n")
    assert "mentions légales de x.fr" in r["texte"] and "je les efface" in r["texte"] and r["texte"].endswith("GREEN'01")
    assert r["retires"] == 0


def test_les_chiffres_inventes_et_les_euros_sont_retires_du_message():
    r = message({"objet": "Gagnez 30 000 €", "message": "Bonjour,\n\nJ'étudie votre centrale. Vous gagnerez 30 000 € par an.\n\n15 minutes suffisent."})
    assert r["retires"] == 3 and "30 000" not in r["texte"] + r["objet"] and "15" not in r["texte"].split("J'ai trouvé")[0]
    assert "J'étudie votre centrale." in r["texte"] and "Lagnieu" in r["objet"]


@pytest.mark.parametrize("reponse", [None, "texte", {}, {"objet": "a"}, {"objet": "a", "message": "  "}, {"objet": "a", "message": "Gagnez 9 €."}])
def test_message_mal_forme_ou_vide_refuse(reponse):
    assert message(reponse) is None


def test_une_energie_estimee_le_reste_dans_les_faits_du_message():
    assert "production estimée" in js("M.consigne(v.c, M.lire(v.d), M.lire(v.d).contacts[0])", c=centrale(origine_production="estimé"), d=dossier())


def test_l_analyse_connait_le_proprietaire_retrouve():
    c = centrale(proprietaire="Société X (probable)", autoconsommation=1, confiance="C", derogations={}, alertes=[], rangs=[])
    faits = js("A.faits(v.c)", c=c | {"euros": {"prod": None, "conso": None}})
    assert "Société X (probable)" in faits and "propriétaire inconnu" not in faits


def test_le_message_compte_les_voisins_reperes_pas_ceux_gardes_par_les_prix():
    t = js("M.consigne(v.c, M.lire(v.d), v.k)", c=centrale(), d=dossier(), k=contact())
    assert "repérés à 2 km : 14" in t and "2\u202f670 MWh" in t and "171 MWh" not in t


def test_le_message_dit_le_perimetre_et_la_derogation():
    t = js("M.consigne(v.c, M.lire(v.d), v.k)", c=centrale(perimetre=20), d=dossier(), k=contact())
    assert "repérés à 20 km" in t and "dérogation" in t and "à 2 km" not in t
    assert "dérogation" not in js("M.consigne(v.c, M.lire(v.d), v.k)", c=centrale(), d=dossier(), k=contact())


def test_les_vraies_courbes_ne_sont_pas_dites_types():
    assert "courbes types" in js("M.consigne(v.c, v.d, v.k)", c=centrale(), d=dossier(), k=contact())
    f = js("M.consigne(v.c, v.d, v.k)", c=centrale(courbe={"kwh_an": 1}), d=dossier(), k=contact())
    assert "calculé sur des courbes types," not in f and "vraie courbe de la centrale" in f
