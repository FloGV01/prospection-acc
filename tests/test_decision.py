"""Le haut de la fiche : une question ou une raison, et des barres qui ont toutes la même forme."""
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
CENTRALE = {"id": "c1", "nom": "Toit", "commune": "Blyes", "kw": 4400, "kwh_an": 4_000_000, "localisation": "placée", "origine_production": "registre", "plancher": {"complement": False}}


def cas(quoi, prod, nombre=3, kwh=2_919_000):
    return {"quoi": quoi, "euros": {"prod": prod}, "nombre": nombre, "total_kwh": kwh, "autoconsommation": kwh / 4_000_000}


def e(verdict, *l, **plus):
    un = l[0]
    return {"verdict": verdict, "cas": list(l), "euros": un["euros"], "nombre": un["nombre"], "total_kwh": un["total_kwh"], "autoconsommation": un["autoconsommation"], "accords": 0,
            "prix_donnes": {}, "plancher": [110, 123, 140], "minimums": {"prod": 1000}, "hors": [], "petite": False, "gardes": []} | plus


def lire(etat, seuils=None, mieux=None, c=CENTRALE, oui=None):
    code = (f"const D = require({json.dumps(str(APP / 'decision.js'))}), v = JSON.parse(require('fs').readFileSync(0)), d = D.lire(v.c, v.e, {{ seuils: v.s, mieux: v.m, phrase: 'PHRASE', oui: v.o }});"
            "process.stdout.write(JSON.stringify({ ...d, html: D.html(d, 'comp-1'), dit: D.oui(d) }).replace(/[\\u202f\\u00a0]/g, ' '))")
    r = subprocess.run(["node", "-e", code], input=json.dumps({"c": c, "e": etat, "s": seuils or {}, "m": mieux, "o": oui}), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def texte(d):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", d["html"]))


RIEN = cas("perdu", [0, 0, 0], 0, 0)
COMPLEMENT = e("creuser", RIEN, cas("garde", [-20_000, 14_300, 50_900], 32))


def test_tout_tient_au_complement():
    d = lire(COMPLEMENT); t = texte(d)
    assert d["cas"] == "complement" and "Garde-t-il son complément ?" in t and "+14 300 €" in t and "+50 900 €" in t and "0 €" in t
    assert "73 %" in t and "2 919 MWh" in t and "0 sur 32" in t, "l'énergie et les voisins du cas « gardé », pas zéro"
    assert 'data-z="comp-1"' in d["html"] and "Noter sa réponse" in t


def test_le_complement_passe_avant_si_lui_seul_change_le_verdict():
    d = lire(e("creuser", cas("perdu", [-3000, -1900, -1500], 2, 428_000), cas("garde", [-2000, -100, 6400], 4, 463_000)))
    assert d["cas"] == "complement" and "0 sur 4" in texte(d)


def test_prix_inconnu_deux_seuils():
    d = lire(e("creuser", cas("seul", None, 2, 321_000), plancher=None), {"bon": 7, "possible": 46}); t = texte(d)
    assert d["cas"] == "vente" and "À quel prix vend-il ?" in t and "7 €/MWh ou moins" in t and "46 €/MWh ou moins" in t and "0 sur 2" in t and "Noter sa réponse" in t
    assert re.findall(r"width:(\d+)%", d["html"])[:2] == ["7", "46"], "sur 100 €/MWh"
    assert "0 €" not in t.replace("46 €", "").replace("7 €", ""), "aucun gain inventé sans son prix"


def test_prix_inconnu_un_seul_seuil():
    t = texte(lire(e("creuser", cas("seul", None), plancher=None), {"bon": None, "possible": 46}))
    assert "46 €/MWh" in t and "Intéressant" not in t and "null" not in t


def test_trop_petite_rien_a_demander():
    d = lire(e("non", cas("seul", None, 11, 26_000), plancher=None, petite=True), {}, {"frais": 3000, "gain": 1230}); t = texte(d)
    assert d["cas"] == "petite" and "Les frais dépassent le gain" in t and "3 000 €" in t and "1 200 €" in t
    assert "Noter" not in t and "sur 11" not in t


def test_un_gain_au_dessus_des_frais_mais_sous_le_minimum():
    t = texte(lire(e("non", cas("seul", [0, 0, 500])), {}, {"frais": 3000, "gain": 3500}))
    assert "Le gain ne suffit pas" in t and "dépassent" not in t and "4 000 €" in t


def test_contrat_qui_paie_mieux():
    d = lire(e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}]), {"bon": 16, "possible": 16}); t = texte(d)
    assert d["cas"] == "contrat" and "Son contrat paie déjà mieux" in t and "123 €/MWh" in t and "Supposé" in t and "16 €/MWh ou moins" in t and "Noter" not in t
    assert "Donné par toi" in texte(lire(e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}], prix_donnes={"vente": 123}), {"bon": 16}))


def test_sans_voisin_la_raison_sans_barre():
    d = lire(e("non", RIEN | {"quoi": "seul"}), {}, {"frais": 3000, "gain": 0})
    assert d["cas"] == "phrase" and "PHRASE" in texte(d) and "g-piste" not in d["html"]


def test_une_boucle_garde_sa_phrase():
    """Le producteur qui perd, ou dont le prix manque, se nomme toujours."""
    d = lire(e("creuser", cas("seul", [1000, 5000, 9000]), producteurs=[{"id": "a", "plancher": [1, 2, 3]}]))
    assert "PHRASE" in texte(d) and "+5 000 €" in texte(d)


def test_interessant_normal_et_optimiste():
    d = lire(e("interessant", cas("seul", [500, 4000, 8000], 5))); t = texte(d)
    assert d["cas"] == "gain" and "Gain du producteur" in t and "Normal" in t and "Optimiste" in t and "+4 000 €" in t and "+8 000 €" in t and "0 sur 5" in t
    creuse = e("creuser", cas("seul", [500, 800, 8000], 5))
    assert "Il faut tous les oui, à un bon prix" in texte(lire(creuse)) and "3 oui suffisent" in texte(lire(creuse, oui={"manque": 3, "accords": 0, "quoi": "seul"}))


def test_l_estime_est_dit():
    assert "MWh estimés" in texte(lire(e("interessant", cas("seul", [1, 4000, 8000]), gardes=[{"confiance": "D", "source": "estimé"}])))
    assert "MWh estimés" in texte(lire(e("interessant", cas("seul", [1, 4000, 8000])), c=CENTRALE | {"origine_production": "modèle"}))
    assert "MWh estimés" in texte(lire(e("creuser", RIEN, COMPLEMENT["cas"][1] | {"gardes": [{"confiance": "D", "source": "estimé"}]}))), "l'énergie vient du cas gardé : son origine aussi"
    assert "MWh par an" in texte(lire(e("interessant", cas("seul", [1, 4000, 8000]))))


@pytest.mark.parametrize("etat, seuils, mieux", [(COMPLEMENT, None, None), (e("creuser", cas("seul", None), plancher=None), {"bon": 7, "possible": 46}, None),
                                                 (e("non", cas("seul", None), petite=True), None, {"frais": 3000, "gain": 1230}), (e("non", RIEN | {"quoi": "seul"}), {"bon": 16}, None), (e("interessant", cas("seul", [1, 4000, 8000])), None, None)])
def test_une_seule_forme_de_graphique(etat, seuils, mieux):
    h = lire(etat, seuils, mieux)["html"]
    lignes = re.findall(r"<li>.*?</li>", h)
    assert lignes and all(re.fullmatch(r'<li><span class="g-nom">.*</span><span class="g-val"><b class="nb[^"]*">.*</b>.*</span><span class="g-piste">.*</span></li>', x) for x in lignes)
    assert h.count("g-piste") == len(lignes)


def test_prospect_donne_la_meme_raison_que_l_analyse():
    non = lambda **p: e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}], **p)
    assert "45 €/MWh ou moins, contre environ 123 €/MWh" in lire(non(), {"bon": None, "possible": 45})["dit"][1]
    assert lire(e("non", cas("seul", [0, 0, 500])), {}, {"frais": 3000, "gain": 3500})["dit"][1] == "Le gain ne suffit pas."
    assert lire(e("non", cas("seul", None), petite=True), {}, {"frais": 3000, "gain": 1230})["dit"][1] == "Les frais dépassent le gain."
    assert lire(COMPLEMENT)["dit"][0] == "Son complément d'abord"
    assert "frais" not in " ".join(lire(e("creuser", cas("seul", [500, 800, 8000])))["dit"])


def test_deux_prix_proches_restent_differents():
    t = texte(lire(e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}], prix_donnes={"vente": 40.4}, plancher=[40.4] * 3), {"bon": 40}))
    assert "40,4 €/MWh" in t and "40,0 €/MWh ou moins" in t


def test_sans_voisin_rentable_le_contrat_n_est_pas_accuse():
    """Même au prix de vente le plus bas, personne n'est retenu : ce n'est pas le contrat."""
    d = lire(e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}]), {}, {"frais": 3000, "gain": 0})
    assert d["titre"] == "Aucun voisin n'y gagnerait assez"
    assert "PHRASE" in texte(lire(e("non", RIEN | {"quoi": "seul"}, hors=[{"etat": "prix"}], prix_donnes={"acc": 300}), {}, {"frais": 3000, "gain": 0}))
