"""Les écrans de la batterie commune, dans les quatre onglets. L'argent, les tailles et les alertes viennent des vraies règles de batterie.js ; les noms et l'énergie sont écrits ici."""
import html as balises
import json
import re
import subprocess

import pytest

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()["batterie"]
ONGLETS = ("analyse", "prospect", "bp", "parametres")

# Le moteur est remplacé par la puissance écrite sur chaque voisin : seule l'énergie a besoin du vrai, et elle est donnée toute faite.
# o.tailles et o.pris : ceux de hotes. o.regles : les réglages écrits pour cette centrale. o.v : ce qui change dans la vue.
MONTER = """
function monter(o) {
  const cfg = { ...CFG, ...o.cfg }, hyp = B.lire(cfg, { c1: o.regles || {} }, "c1"), annee = hyp.bat_annee[1], l = o.voisins, dedans = l.filter(x => ["recruter", "accord"].includes(x.etat)), producteurs = o.centrale.producteurs || [o.centrale];
  const h = B.hotes({ e: { centrale: o.centrale, rangs: dedans, gardes: dedans, hors: l.filter(x => !dedans.includes(x)) }, moteur: { talon: x => x.kw }, cfg, annee, tailles: o.tailles || {}, pris: o.pris || {} });
  const groupe = h.possibles.filter(x => x.kw > 0).map(x => ({ ...x, ...(o.groupe || {})[x.cle] }));
  return { ...h, groupe, hyp, cfg, etude: { ...B.etudier(groupe, hyp, cfg), ...o.etude }.kw ? { ...B.etudier(groupe, hyp, cfg), ...o.etude } : null, energie: o.energie === undefined ? ENERGIE : o.energie, alertes: B.alertes(groupe, annee, cfg),
    contrats: producteurs.map(p => ({ cle: p.id, contrat: B.contrat(p, annee) })), nom: cle => (o.noms || {})[cle] || "Voisin " + cle.toUpperCase(), aussi: cle => (o.aussi || {})[cle] || 0, centrale_de: id => "Centrale " + id, portee: "c1", id: "c1", projet: false, propres: false, ouvert: false, tout: false, crete_inconnue: false, ...o.v };
}
"""


def voisin(cle, kw, **champs):
    return {"cle": cle, "kw": kw, "kwh_an": kw * 8760, "etat": "prix", "secteur": "INDUSTRIE", "source": "mesuré", "confiance": "A", "compteurs": 1} | champs


CENTRALE = {"id": "c1", "kw": 2365, "contrat": "Appel d'offres probable", "plancher": {"complement": True, "origine": "appel d'offres"}}
ACHAT = CENTRALE | {"contrat": "Obligation d'achat", "plancher": {"complement": False}}
A, B, C = voisin("a", 343.1, kwh_an=4_990_000), voisin("b", 160.6, kwh_an=2_612_000, compteurs=None), voisin("c", 93.99, kwh_an=1_214_000, secteur="TERTIAIRE")
PETITS = [voisin(f"p{i}", 50 - i, etat="recruter" if i < 5 else "prix") for i in range(14)]
GARDES = {"nombre": 5, "batteries": 1, "deja_mwh": 792, "surplus_mwh": 1988, "plus_mwh": 541, "prix": 79, "vente": 62, "gain": 8_104, "cout_an": 53_200}
TOUS = {"nombre": 17, "deja_mwh": 2608, "surplus_mwh": 172, "plus_mwh": 144}
REFERENCE = {"centrale": CENTRALE, "voisins": [A, B, C, *PETITS]}


def appeler(corps, **o):
    """Exécute le corps avec la vue sous le nom V, les règles sous le nom B et v, monté d'après o."""
    o = REFERENCE | o
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), V = R('batterie-vue'), B = R('batterie'), CFG = {json.dumps(CFG)}, ENERGIE = {json.dumps({'gardes': GARDES, 'tous': TOUS})};"
            f"{MONTER} const o = JSON.parse(require('fs').readFileSync(0)), v = monter(o); process.stdout.write(JSON.stringify((() => {{ {corps} }})()));")
    r = subprocess.run(["node", "-e", code], input=json.dumps(o), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def ecrans(**o):
    """Le HTML des quatre onglets. Aucun trou ni tiret long, quel que soit le cas."""
    r = appeler("return Object.fromEntries(['analyse', 'prospect', 'bp', 'parametres'].map(k => [k, V[k](v)]));", **o)
    for h in r.values():
        assert not re.search(r"—|–|NaN|Infinity|undefined|\bnull\b|\[object", h)
        assert h == "" or re.match(r'<div (class="pan"|id="bat-resultat")', h)
        for balise in ("div", "p", "ul", "ol", "li", "span", "button", "label", "dl", "h3", "h4", "b"):
            assert len(re.findall(rf"<{balise}[ >]", h)) == h.count(f"</{balise}>"), balise
    return r


def texte(h):
    """Ce qui se lit, une ligne par morceau collé, espaces insécables remises en espaces."""
    t = balises.unescape(re.sub(r"</?(?:b|i|u)(?: [^>]*)?>", "", h))
    return re.sub(r"[ \u00a0\u202f]+", " ", re.sub(r"<[^>]*>", "\n", t)).replace("\n ", "\n")


def lus(**o):
    return {k: texte(h) for k, h in ecrans(**o).items()}


def manquants(t, *attendus):
    return [x for x in attendus if x not in t]


@pytest.fixture(scope="module")
def reference():
    return lus()


def test_les_chiffres_de_reference_dans_l_analyse(reference):
    t = reference["analyse"]
    assert manquants(t, "Une batterie commune ?", "En normal, 1,3 % par an pour l'investisseur. Il faudrait 8 %.", "−30 800 €", "Jamais remboursée", "+4 700 €", "1,3 % par an", "+50 000 €", "11,8 % par an",
        "Solde par an pour l'investisseur, sur 15 ans, achat compris, 10 % des recettes laissés aux hôtes. 1 400 kW, 2 800 kWh, 918 000 €. Avant impôt, hors raccordement, estimé.",
        "Règle provisoire. Réunir une centrale et des voisins en réserve est un essai de RTE. La réserve est ouverte aux voisins à titre d'essai : leurs certificats s'arrêtent au 01/10/2027, avant la mise en service.",
        "Trois batteries, pilotées comme une seule", "1 000 kW", "71 % du groupe", "250 kW", "18 %, taille estimée", "150 kW", "11 %, taille estimée", "Une seule pour le marché. Trois pour Enedis : chacune reste derrière son compteur.",
        "Ce que touchent les hôtes, en normal", "+6 800 €", "+1 700 €", "+1 000 €", "Un tiers investisseur paie tout. Les hôtes ne paient rien et se partagent 10 % des recettes, selon les kWh installés chez chacun.", "Voir le plan", "Changer la part",
        "Ce qui ferait entrer l'investisseur", "Batteries achetées une par une", "Achetées ensemble, à 300 €/kWh", "3,4 %", "126 k€ par MW garantis 7 ans", "6,5 %", "Les deux", "8,8 %",
        "Rendement par an, en normal, 10 % laissés aux hôtes. Ligne orange : 8 %, notre repère de départ.", "126 : contrat de 7 ans en Allemagne selon Aurora, 10/2025, lu en extrait. Aucun prix français trouvé : à demander à un agrégateur.",
        "Où la règle le permet", "Elle se charge librement sur le réseau. La réserve s'ouvre par un agrégateur.", "ce qu'elle rend ne compte plus dans la boucle. C'est le cas ici.", "Charge au solaire seulement, donc hors du groupe : il ne reste que les voisins.",
        "Sources : photovoltaique.info, 06/10/2026. CRE, 05/03/2026. Règles de RTE, 01/01/2026.") == []
    assert t.count("C'est le cas ici.") == 1 and "Contrat à demander" not in t and "250 kW : la règle" not in t


def test_les_chiffres_de_reference_dans_prospect(reference):
    t = reference["prospect"]
    assert manquants(t, "Qui peut rejoindre la batterie commune", "2 voisins sur 17", "Il faut un site qui consomme au moins 100 kW presque tout le temps. Sinon la batterie renverrait du courant sur le réseau.",
        "Voisin A, industrie", "4 990 MWh par an, mesurés. Hors de la boucle", "250 kW", "+1 700 €", "Voisin B, industrie", "2 612 MWh par an, mesurés. Compteurs à vérifier. Hors de la boucle", "150 kW", "+1 000 €",
        "Trop petits aujourd'hui", "Voisin C, tertiaire", "1 214 MWh par an, mesurés", "93 kW", "trop petit", "Voir les 14 autres", "Changer les tailles",
        "Par an, en normal, sans rien acheter : sa part des 10 % laissés aux hôtes, selon les kWh posés chez lui. La centrale touche 6 800 €. Estimé.",
        "Hors de la boucle : au prix du solaire actuel, il n'y gagne pas assez. Il peut quand même héberger une batterie.",
        "Ce que chaque site consomme 90 % du temps", "343 kW", "160 kW", "Ligne orange : 100 kW, la taille minimum étudiée. Courbes types, pas leurs vraies courbes.",
        "À demander à Voisin A", "S'il accepte d'héberger", "1 700 € par an en normal, de 1 000 à 2 600 € selon le marché. Il ne paie rien.", "Elle confirme les 343 kW, donc la taille de la batterie.", "L'avis de son assureur", "Les mêmes questions valent pour Voisin B.") == []
    assert "Possibles aussi" not in t and "Aussi voisin" not in t and "l'optimum choisi" not in t


def test_les_chiffres_de_reference_dans_bp(reference):
    t = reference["bp"]
    assert manquants(t, "L'investisseur, par an", "1,3 % par an, remboursée en 2040", "11,8 % par an, remboursée en 2033", "918 000 €, départ en 2028. Avant impôt",
        "Si les voisins paient un prix fixe : −32 500, +2 900 et +48 300 € par an. Il faut alors un opérateur qui vende leurs décalages.",
        "Les hôtes, par an", "Ils ne paient rien. La part commune est divisée selon les kWh installés.", "Centrale, 1 000 kW", "71 % de la part commune", "+4 000 €", "+6 800 €", "+10 400 €", "Voisin A, 250 kW", "18 % de la part commune", "+2 600 €", "Voisin B, 150 kW", "+600 €", "+1 600 €",
        "Combien peut-il laisser aux hôtes ?", "21,5 %", "des recettes", "La plus grande part qui lui laisse 8 % par an. « Rien » : il n'atteint pas 8 %, même sans rien laisser. Avec 126 k€ garantis 7 ans et un achat groupé : 7,5, 12,5 et 22 %.",
        "Combien faut-il gagner ?", "Pour se rembourser", "\n95\n", "en moyenne, avant l'agrégateur", "Pour gagner 8 %", "\n144\n", "À demander, garanti 7 ans", "net de l'agrégateur, pour 8 %", "En k€ par MW et par an, 10 % laissés aux hôtes.",
        "Les deux 144 sont égaux par hasard : le premier sur 15 ans, le second sur 7.", "144 garantis pendant 7 ans suffisent, même si le marché s'effondre ensuite. Avec un achat groupé : 130. Autre voie, sans garantie : acheter à 251 €/kWh, au lieu de 328 en moyenne.",
        "Ce que le marché paierait, en normal", "2026, calculé", "283", "2028", "181", "2029", "151", "2030", "129", "2032", "101", "2035", "83", "2042", "73",
        "k€ par MW et par an. Ligne orange : 144. La réserve baisse de 28 % par an, comme de 2025 à 2026, jusqu'au plancher de 72 : revente jour et nuit, plus la prime de capacité.",
        "Ce que le marché aurait payé en 2026", "Janvier à mars", "177", "381", "207", "138", "Ligne orange : 144, la moyenne à tenir 15 ans pour que l'investisseur gagne 8 % par an.",
        "La première année, en normal", "Réserve et marché", "253 900 €", "181 k€ par MW", "−50 800 €", "20 %", "−20 300 €", "10 % du reste", "−20 200 €", "Achat, étalé sur 15 ans", "−61 200 €", "Reste à l'investisseur", "+101 400 €", "Ensuite le marché baisse et la batterie perd 2,2 points de capacité par an.",
        "Effet sur la boucle", "L'énergie partagée ne change pas", "+541 MWh par an", "Sur 792 partagés aujourd'hui", "Avec les 5 voisins de la boucle et la seule batterie de la centrale. Voisin A et Voisin B n'y sont pas. Barre entière : 1 988 MWh de surplus par an. Les deux usages ne s'additionnent pas.",
        "Ce solaire se vendait déjà 62 €/MWh. Partagé, il rapporterait au plus 8 100 € par an, pour 53 200 € de coût : il ne paie pas la batterie.", "Si les 17 voisins entraient", "2 608 MWh partagés sans aucune batterie. Il ne resterait que 172 MWh de surplus : les trois batteries en rattraperaient 144.", "Estimé, année 2025.") == []
    assert t.count("Rien") == 3      # prudent et normal, puis la phrase qui l'explique


def test_les_chiffres_de_reference_dans_parametres(reference):
    t = reference["parametres"]
    assert manquants(t, "−30 800 €", "+4 700 €", "+50 000 €", "Jamais remboursée", "Les hôtes, en normal", "+6 800 €", "+1 700 €", "+1 000 €", "Sans rien acheter", "La plus grande part possible pour les hôtes", "Rien", "21,5 %",
        "Pour que l'investisseur garde 8 % par an. Sinon, offre à demander : 144 k€ par MW et par an, garantis 7 ans, part déduite.",
        "Le partage", "Ces réglages valent pour", "Cette centrale", "Toutes", "Les tailles des batteries restent propres à cette centrale.", "Part laissée aux hôtes", "10 %", "Rendement visé par l'investisseur", "8 %",
        "Les batteries", "À la centrale", "De 100 à 1 000 kW. 0 : pas de batterie ici.", "Chez Voisin A", "343 kW au plus, pour ne rien renvoyer sur le réseau.", "Chez Voisin B", "160 kW au plus", "Groupe de 1 400 kW, achat", "918 000 €",
        "Prix d'achat", "Séparées", "Ensemble", "€/kWh", "Mise en service", "2027", "2028", "2029",
        "Le marché", "Contrat des voisins : inconnu, compté au prix du marché", "Baisse de la réserve, par an", "28 %", "Plancher", "72 k€ par MW", "Part de l'agrégateur", "20 %", "Autres hypothèses",
        "Une offre d'agrégateur ?", "Elle remplace l'estimation pendant la durée garantie. Laisse à 0 si tu n'en as pas.", "Aucune offre", "7 ans", "Revenir aux valeurs de départ") == []
    assert "fourchette" not in t and "Ramenée" not in t and "retiré" not in t and "Entretien" not in t


def test_sous_chaque_reglage_sa_source():
    t = lus(v={"ouvert": True})["parametres"]
    assert manquants(t, *(re.sub(r"\s+", " ", r["source"]) for r in CFG["reglages"])) == []
    assert manquants(t, "283 k€ par MW", "2,2 %", "2,2 points par an", "7 k€ par MW") == []


def test_les_commandes_de_parametres():
    """Chaque champ a son nom, sa valeur dite, et la clé que fiche.js attend."""
    h = ecrans(v={"ouvert": True})["parametres"]
    curseurs = re.findall(r'<input type="range"[^>]*>', h)
    regles = [r["cle"] for r in CFG["reglages"] if "choix" not in r and r["cle"] != "bat_prix"]
    assert sorted(re.findall(r'data-bat="(bat_\w+)" data-f="([\w-]+)"', "".join(curseurs))) == sorted((k, "bat-" + k[4:]) for k in regles)
    assert re.findall(r'data-bat="h" data-hote="(\w+)" data-f="([\w-]+)"', h) == [(k, f"bat-h-{k}") for k in ("c1", "a", "b")]
    assert all("aria-valuetext=" in c for c in curseurs) and h.count('<label class="regle">') == len(curseurs)
    assert 'aria-valuetext="250\u00a0kW"' in h and 'aria-valuetext="Aucune offre"' in h
    assert [re.search(r'max="(\d+)"', c).group(1) for c in curseurs if "data-hote" in c] == ["1000", "340", "160"]
    assert re.findall(r'aria-checked="true"[^>]*data-fiche="(\w+)"[^>]*data-v="(\w+)"', h) == [("batPortee", "c1"), ("batRegler", "0"), ("batRegler", "2028")]
    assert 'data-bat="bat_prix" data-f="bat-prix" value="" placeholder="328"' in h
    assert 'data-fiche="batOuvrir"' in h and 'data-fiche="batDepart"' in h and 'aria-expanded="true"' in h
    bloc = re.search(r'<div class="pan"><h3>Les batteries</h3>.*?(?=<div class="pan">)', h, re.S).group(0)
    assert bloc.count('<p class="err" role="alert"></p>') == 1 and len(set(re.findall(r'data-f="([^"]+)"', h))) == h.count("data-f=")


def test_la_valeur_en_face_de_chaque_curseur():
    """Ce que fiche.js réécrit pendant qu'on tire un curseur : le même texte que celui de départ."""
    h = ecrans(v={"ouvert": True})["parametres"]
    dessines = dict(re.findall(r'data-lu="([^"]+)">([^<]*)<', h))
    assert dessines == appeler(f"return Object.fromEntries({json.dumps(list(dessines))}.map(k => [k, V.lu(v, k)]));")
    assert set(dessines) == {"c1", "a", "b", "bat_kw", "bat_achat"} | {r["cle"] for r in CFG["reglages"] if "choix" not in r and r["cle"] != "bat_prix"}
    lu = appeler("return ['bat_garanti', 'bat_garanti_duree', 'bat_rendement', 'bat_usure'].map(k => V.lu(v, k));", regles={"bat_garanti": 144, "bat_garanti_duree": 1, "bat_rendement": 8.5, "bat_usure": 1})
    assert lu == ["144\u00a0k€ par MW", "1\u00a0an", "8,5\u00a0%", "1\u00a0point par an"]


def test_le_prix_refuse_se_dit():
    assert texte(appeler("return V.refus(v.cfg);")) == "Écris un prix de 1 à 2 000 €/kWh."


def test_un_devis_ecrit():
    h = ecrans(regles={"bat_prix": 260.5})
    assert 'value="260,5"' in h["parametres"] and manquants(texte(h["bp"]), "au lieu de 261 en moyenne") == []
    assert "Avec un achat groupé" not in texte(h["bp"]) and "Avec un achat groupé" not in lus(regles={"bat_groupe": 1})["bp"]


SEULE = {"voisins": [C, *PETITS], "energie": {"gardes": GARDES, "tous": TOUS}}


def test_la_centrale_seule():
    r = lus(**SEULE)
    assert manquants(r["analyse"], "\nUne batterie\n", "Ce que touche l'hôte, en normal", "L'hôte ne paie rien et reçoit 10 % des recettes.", "10 % des recettes laissés à l'hôte", "126 k€ par MW garantis 7 ans") == []
    assert not re.search("pilotées|Enedis|Règle provisoire|taille estimée|% du groupe|aux hôtes|une par une|Les deux|Achetées", r["analyse"])
    assert "Aucun voisin sur 15" in r["prospect"] and "À demander à" not in r["prospect"] and "sa part des" not in r["prospect"] and "Hors de la boucle" not in r["prospect"]
    assert manquants(r["bp"], "L'hôte, par an", "Il ne paie rien.", "Combien peut-il laisser à l'hôte ?", "et la batterie de la centrale.", "la batterie en rattraperait 144.") == []
    assert not re.search("n'y sont pas|n'y est pas|prix fixe|achat groupé|aux hôtes|Les hôtes", r["bp"])
    assert "Contrat d" not in r["parametres"] and "Batterie de 1 000 kW, achat" in r["parametres"] and "aux hôtes" not in r["parametres"].replace("Part laissée aux hôtes", "")


def test_un_seul_voisin_sans_la_centrale():
    r = lus(centrale=ACHAT, voisins=[A], energie={"gardes": None, "tous": TOUS | {"nombre": 1}})
    assert manquants(r["analyse"], "\nUne batterie\n", "donc hors du groupe : il ne reste que les voisins. C'est le cas ici.", "leurs certificats s'arrêtent au 01/10/2027") == [] and "Réunir une centrale" not in r["analyse"]
    assert manquants(r["prospect"], "1 voisin sur 1", "À demander à Voisin A", "Courbe type, pas sa vraie courbe.") == [] and "Les mêmes questions" not in r["prospect"] and "La centrale touche" not in r["prospect"] and "Trop petits" not in r["prospect"]
    assert manquants(r["bp"], "Si le voisin paie un prix fixe", "qui vende ses décalages", "Cette batterie n'est pas dans la boucle au prix actuel.", "Si le seul voisin entrait") == []
    assert "Contrat du voisin : inconnu" in r["parametres"] and "À la centrale" not in r["parametres"]


def test_une_centrale_et_un_voisin():
    r = lus(voisins=[A])
    assert "Deux batteries, pilotées comme une seule" in r["analyse"] and "Deux pour Enedis" in r["analyse"]
    assert "Les mêmes questions" not in r["prospect"] and manquants(r["bp"], "Si le voisin paie un prix fixe", "Voisin A n'y est pas.", "les deux batteries en rattraperaient") == []


def test_trois_voisins_hotes():
    r = lus(voisins=[A, B, voisin("d", 130), voisin("f", 120)])
    assert manquants(r["analyse"], "Quatre batteries, pilotées comme une seule", "Voisin D", "Quatre pour Enedis") == [] and "Voisin F" not in r["analyse"]
    assert manquants(r["prospect"], "4 voisins sur 4", "Les mêmes questions valent pour Voisin B et Voisin D.", "Possibles aussi", "Voisin F, industrie") == []
    assert manquants(r["bp"], "Voisin A, Voisin B et Voisin D n'y sont pas.", "les quatre batteries en rattraperaient") == []
    assert "Chez Voisin F" in r["parametres"] and "0 kW" in r["parametres"]


def test_les_variantes_de_nombre():
    """Un an, un voisin de la boucle, un autre trop petit, une seule autre centrale."""
    r = lus(voisins=[A, C, PETITS[0]], regles={"bat_garanti_duree": 1}, energie={"gardes": GARDES | {"nombre": 1}, "tous": TOUS}, aussi={"a": 1})
    assert manquants(r["bp"], "pendant 1 an suffisent", "À demander, garanti 1 an", "Avec le seul voisin de la boucle et la seule batterie") == [] and "garantis 1 an," in r["parametres"]
    assert manquants(r["prospect"], "Voir le dernier", "Voisin A. Aussi voisin d'une autre centrale : une seule batterie possible par site.") == []
    assert "Aussi voisin de 3 autres centrales : une seule batterie possible par site." in lus(aussi={"b": 3})["prospect"]
    assert manquants(lus(regles={"bat_hotes": 1})["analyse"], "1 % des recettes laissé aux hôtes") == []


def test_le_plus_gros_hote_est_celui_a_qui_demander():
    """La plus grosse batterie, pas le plus gros site."""
    t = lus(tailles={"a": 100})["prospect"]
    assert manquants(t, "À demander à Voisin B", "Les mêmes questions valent pour Voisin A.", "Elle confirme les 160 kW") == []


def test_voir_tous_les_petits():
    t = lus(v={"tout": True})
    assert "Replier" in t["prospect"] and "Voisin P13" in t["prospect"] and "Voir les" not in t["prospect"] and "37 kW" in t["prospect"]


@pytest.mark.parametrize("contrat, attendu", [
    ({"contrat": "Obligation d'achat", "plancher": {"complement": False}}, "il ne reste que les voisins. C'est le cas ici."),
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": False, "origine": "lauréat"}}, "Contrat à demander au producteur avant d'y poser une batterie.")])
def test_ce_que_permet_son_contrat(contrat, attendu):
    t = lus(centrale=CENTRALE | contrat)["analyse"]
    assert attendu in t and "dans la boucle. C'est le cas ici." not in t and t.count("C'est le cas ici.") == ("cas ici" in attendu) and "Réunir une centrale" not in t


def test_plusieurs_centrales():
    """Chacune garde son nom : « la centrale » ne dirait pas laquelle."""
    deux = {"id": "c1", "producteurs": [CENTRALE, CENTRALE | {"id": "c2", "kw": 300}, ACHAT | {"id": "c3"}]}
    r = lus(centrale=deux, noms={"c1": "Parking nord", "c2": "Entrepôt sud", "c3": "Aire est"}, energie={"gardes": GARDES | {"batteries": 2}, "tous": TOUS})
    assert manquants(r["analyse"], "Parking nord", "Entrepôt sud", "C'est le cas de Parking nord et Entrepôt sud.", "C'est le cas d'Aire est.") == [] and "C'est le cas ici" not in r["analyse"]
    assert "Parking nord touche" in r["prospect"] and "Entrepôt sud touche" in r["prospect"] and "La centrale touche" not in r["prospect"]
    assert manquants(r["bp"], "et les seules batteries de Parking nord et d'Entrepôt sud.", "il ne paie pas les batteries.") == []
    assert manquants(r["parametres"], "À la centrale, Parking nord", "De 100 à 300 kW. 0 : pas de batterie ici.") == []


SANS = "Aucun voisin n'est dans la boucle au prix actuel : la batterie ne change rien au solaire partagé."


@pytest.mark.parametrize("gardes, tous, dit, tait", [
    (None, TOUS, [SANS, "En réserve", "Si les 17 voisins entraient"], "se vendait déjà|Barre entière"),
    (None, None, [SANS], "Si les|entrai"),
    (GARDES, TOUS | {"nombre": 5}, ["+541 MWh par an"], "entraient"),
    (GARDES | {"gain": -2_000}, TOUS, ["Ce solaire se vendait déjà 62 €/MWh. Partagé, il rapporterait moins que vendu."], "au plus|ne paie pas"),
    (GARDES | {"gain": 60_000}, TOUS, ["au plus 60 000 € par an, pour 53 200 € de coût."], "ne paie pas"),
    (GARDES | {"gain": None, "vente": None}, TOUS, ["Gain inconnu : il manque son prix de vente."], "au plus|se vendait|crête"),
    (GARDES | {"gain": None, "prix": None, "deja_mwh": 0, "plus_mwh": 0}, TOUS, ["Gain inconnu : ses voisins ne reçoivent aucun solaire."], "au plus|prix de vente|déjà partagé"),
    (GARDES | {"gain": None, "prix": None, "deja_mwh": 0, "surplus_mwh": 0, "plus_mwh": 0}, None, ["Gain inconnu : ses voisins ne reçoivent aucun solaire."], "déjà partagé"),
    (GARDES | {"surplus_mwh": 0, "plus_mwh": 0, "gain": 0}, TOUS, ["Tout le solaire est déjà partagé : une batterie n'ajouterait rien."], "se vendait|au plus|de coût"),
    (GARDES, TOUS | {"surplus_mwh": 0, "plus_mwh": 0}, ["2 608 MWh partagés sans aucune batterie, et plus rien à rattraper."], "Il ne resterait"),
])
def test_l_effet_sur_la_boucle(gardes, tous, dit, tait):
    t = lus(energie={"gardes": gardes, "tous": tous})["bp"]
    t = t[t.index("Effet sur la boucle"):]
    assert manquants(t, "L'énergie partagée ne change pas", "Estimé, année 2025.", *dit) == [] and not re.search(tait, t)


def test_gain_inconnu_faute_de_puissance_crete():
    t = lus(energie={"gardes": GARDES | {"gain": None, "vente": None}, "tous": TOUS}, v={"crete_inconnue": True})["bp"]
    assert "Gain inconnu : il manque la puissance crête de la centrale." in t and "prix de vente" not in t


def test_aucune_batterie_dans_la_boucle():
    t = lus(centrale=ACHAT, energie={"gardes": None, "tous": TOUS})["bp"]
    assert "Aucune de ces batteries n'est dans la boucle au prix actuel." in t and SANS not in t


def test_toutes_les_batteries_dans_la_boucle():
    dedans = [A | {"etat": "recruter"}, B | {"etat": "accord"}]
    r = lus(voisins=dedans, energie={"gardes": GARDES | {"nombre": 2, "batteries": 3}, "tous": TOUS | {"nombre": 2}})
    assert "Avec les 2 voisins de la boucle et les trois batteries." in r["bp"] and not re.search("n'y sont pas|n'y est pas", r["bp"]) and "Hors de la boucle" not in r["prospect"]


def test_les_seuils_viennent_des_reglages():
    cfg = {"kw_min": 120, "kw_max": 800, "groupe_min_kw": 900, "certificats_fin": "2030-06-15", "repere": {"garanti": 140, "ans": 5, "source": "contrat italien, 11/2026"}, "talon": 20, "duree": 12, "annee_prix": 2027, "tailles": [120, 300, 800]}
    r = lus(cfg=cfg)
    assert manquants(r["analyse"], "s'arrêtent au 15/06/2030, pendant l'étude.", "Tous les sites font moins de 900 kW : la règle de RTE exclut ce groupe.", "140 k€ par MW garantis 5 ans", "140 : contrat italien, 11/2026.", "sur 12 ans") == []
    assert manquants(r["prospect"], "au moins 120 kW", "Ce que chaque site consomme 80 % du temps", "Ligne orange : 120 kW") == []
    assert manquants(r["bp"], "Avec 140 k€ garantis 5 ans", "Achat, étalé sur 12 ans", "Ce que le marché aurait payé en 2027", "2027, calculé") == [] and "De 120 à 800 kW." in r["parametres"]
    prix = re.sub(r"\s+", " ", next(x["source"] for x in CFG["reglages"] if x["cle"] == "bat_prix"))      # le barème y cite ses propres tailles
    for k in ONGLETS:
        assert not re.search(r"\b100 kW|01/10/2027|\b126\b|15 ans|90 % du temps", r[k].replace(prix, "")), k


def test_le_rendement_vise_par_florent():
    r = lus(regles={"bat_rendement": 5.5, "bat_baisse": 30, "bat_depart": 270})
    assert manquants(r["analyse"], "Il faudrait 5,5 %.", "Ligne orange : 5,5 %, ton rendement visé.") == []
    assert manquants(r["bp"], "La réserve baisse de 30 % par an, jusqu'au plancher de 72", "Pour gagner 5,5 %", "2026, ton chiffre") == []


def test_l_investisseur_y_arrive():
    h = ecrans(regles={"bat_garanti": 150, "bat_groupe": 1})
    assert re.search(r"En normal, [\d,]+ % par an pour l'investisseur, au-dessus des 8 % visés\.", texte(h["analyse"])) and 'class="pt bon"' in h["analyse"]
    assert manquants(texte(h["bp"]), "Offre garantie", "150 k€ par MW", "Déjà déduite", "Garantie pendant 7 ans. Ensuite le marché baisse") == [] and "Réserve et marché" not in texte(h["bp"])


@pytest.mark.parametrize("tri, attendu", [(7.96, "7,9 %"), (8.04, "8 %"), (-0.04, "0 %")])
def test_un_arrondi_ne_fait_pas_atteindre_le_rendement(tri, attendu):
    etude = appeler("return v.etude;")
    etude["scenarios"][1]["tri"] = tri
    assert f"En normal, {attendu} par an pour l'investisseur" in lus(etude=etude)["analyse"]


def test_jamais_rembourse():
    """Aucun rendement, ou un rendement négatif : les barres suivent, sans chiffre inventé."""
    etude = appeler("return v.etude;")
    etude["scenarios"][1] |= {"tri": None, "retour": None, "solde": -12_000}
    etude["leviers"] = [{"cle": k, "tri": x} for k, x in (("seules", None), ("ensemble", -3.21), ("garanti", 2), ("deux", 9))]
    h = ecrans(etude=etude)["analyse"]
    t = texte(h)
    assert manquants(t, "En normal, l'investisseur ne récupère pas sa mise.", "−3,2 %") == [] and t.count("Jamais remboursée") == 3
    ligne = next(x for x in h.split("<li>") if "une par une" in x)
    assert "<i" not in ligne and 'class="repere"' in ligne and 'class="perte"' in next(x for x in h.split("<li>") if "à 300" in texte(x))


def test_sans_signe():
    r = ecrans()
    for k in ONGLETS:
        assert not re.search(r"\+(918 000|53 200|253 900|8 100|61 200)", texte(r[k]))
    assert '<b class="nb">+4\u202f700' in r["bp"] and '<b class="nb neg">−30\u202f800' in r["bp"] and '<b class="nb">−50\u202f800' in r["bp"] and '<b class="nb">253\u202f900' in r["bp"]


@pytest.mark.parametrize("regles, tons", [({}, ["neg", "", "pos"]), ({"bat_rendement": 12}, ["neg", "", ""]), ({"bat_garanti": 150, "bat_groupe": 1}, ["pos", "pos", "pos"])])
def test_la_couleur_du_resultat(regles, tons):
    """Vert seulement si l'investisseur gagne ce qu'il vise, rouge s'il perd, neutre entre les deux. La même chose dans les trois écrans. Un hôte, qui ne paie rien, reste en vert."""
    r = ecrans(regles=regles)
    attendu = ["nb" + (" " + t if t else "") for t in tons]
    for k in ("analyse", "bp"):
        barres = r[k][r[k].index("g-mesures"):].split("</ul>")[0]
        assert re.findall(r'<b class="([^"]+)">', barres) == attendu, k
        assert [("vert" in x) for x in barres.split("<li>")[1:]] == [t == "pos" for t in tons]
    trios = re.findall(r'<dl class="trio">.*?</dl>', r["parametres"], re.S)
    assert re.findall(r'<dd class="(nb[^"]*)">', trios[0]) == attendu and set(re.findall(r'<dd class="(nb[^"]*)">', trios[1])) == {"nb pos"}


def test_une_taille_ramenee():
    r = lus(tailles={"a": 500, "c1": 900}, centrale=CENTRALE | {"kw": 604})
    assert manquants(r["parametres"], "Ramenée à 340 kW : il consomme moins qu'avant.", "Ramenée à 600 kW : la centrale est moins puissante qu'avant.", "De 100 à 600 kW.") == []


def test_un_hote_sorti():
    """Retiré parce qu'il est devenu trop petit : dit dans Prospect, même s'il n'est pas le plus gros des petits, et dans Paramètres."""
    r = lus(tailles={"p2": 150})
    assert manquants(r["prospect"], "Retiré : il ne consomme plus 100 kW 90 % du temps.", "Voisin P2", "Voisin C", "Voir les 13 autres") == []
    assert "Voisin P2 : retiré, il ne consomme plus 100 kW 90 % du temps." in r["parametres"]


def test_une_centrale_sortie():
    r = lus(centrale=CENTRALE | {"kw": 80}, tailles={"c1": 500})
    assert "Retirée : elle fait moins de 100 kW." in r["prospect"] and "Voir les 14 autres" in r["prospect"] and "Centrale : retirée, elle fait moins de 100 kW." in r["parametres"]
    assert "ne consomme plus" not in r["prospect"] + r["parametres"]


def test_deja_prevu_ailleurs():
    t = lus(pris={"a": "c9"})["prospect"]
    assert manquants(t, "Possibles aussi", "Une batterie est déjà prévue chez lui pour Centrale c9.") == []


@pytest.mark.parametrize("champs, attendu", [
    ({"source": "relevé sur un DPE", "confiance": "B"}, "relevés sur un DPE"), ({"source": "estimé", "confiance": "D"}, "estimés"), ({"source": "confirmé par toi"}, "confirmés par toi"), ({"source": "ajouté par toi", "confiance": "C"}, "donnés par toi"),
    ({"source": None, "confiance": "B"}, "relevés sur un DPE"), ({"source": None, "confiance": "C"}, "estimés"), ({"source": None}, "mesurés")])
def test_estime_se_dit(champs, attendu):
    r = lus(voisins=[A | champs])
    assert f"4 990 MWh par an, {attendu}." in r["prospect"] and "26 %, taille estimée" not in r["analyse"] and "20 %, taille estimée" in r["analyse"]


def test_une_vraie_courbe():
    r = lus(voisins=[A | {"courbe": {"kwh_an": 1}, "source": "mesuré sur sa courbe", "compteurs": 2}, B])
    assert r["analyse"].count("taille estimée") == 1 and "4 990 MWh par an, mesurés sur sa courbe. Hors de la boucle" in r["prospect"]
    assert "Courbes types, sauf pour Voisin A : sa vraie courbe est connue." in r["prospect"] and "Sa vraie courbe de consommation" not in r["prospect"] and "Combien de compteurs" not in r["prospect"]
    assert "D'après sa vraie courbe." in lus(voisins=[A | {"courbe": {"kwh_an": 1}}])["prospect"]


def test_plusieurs_compteurs():
    t = lus(voisins=[A | {"compteurs": 2}])["prospect"]
    assert "2 compteurs : limite divisée" in t and "171 kW" in t and "à vérifier" not in t


def test_au_dessus_de_la_plus_grande_taille():
    """La limite s'arrête à 1 000 kW : ce n'est pas ce que le site consomme."""
    r = lus(voisins=[voisin("a", 1500)])
    assert "1 000 kW ou plus" in r["prospect"] and "1 000 kW au plus, la plus grande taille étudiée." in r["parametres"]


def test_hors_de_l_optimum():
    t = lus(voisins=[A | {"etat": "optimum"}, B])["prospect"]
    assert manquants(t, "Hors de la boucle : l'optimum choisi ne le retient pas. Il peut quand même héberger une batterie.", "Hors de la boucle : au prix du solaire actuel") == []


@pytest.mark.parametrize("fixes, dit, bp", [
    ((True, True), "Contrat des voisins : à prix fixe", None), ((False, False), "Contrat des voisins : au prix du marché", None),
    ((True, None), "Contrat des voisins : à prix fixe pour Voisin A, inconnu et compté au prix du marché pour Voisin B", "Si Voisin B paie un prix fixe")])
def test_le_contrat_des_voisins(fixes, dit, bp):
    signe = lambda f: {} if f is None else {"signe": {"sorte": "fixe" if f else "indexe"}}
    r = lus(voisins=[A | signe(fixes[0]), B | signe(fixes[1])])
    assert dit in r["parametres"] and (bp in r["bp"] if bp else "un prix fixe :" not in r["bp"])


def test_le_marche_normal_sort_de_la_fourchette():
    assert "Ton marché normal sort de la fourchette prudent à optimiste." in lus(regles={"bat_baisse": 0, "bat_plancher": 120})["parametres"]


def test_pas_de_tiret_long_et_noms_echappes():
    r = ecrans(noms={"a": "<b>A</b>", "b": 'B" onclick="x', "c": "<img src=x>", "c9": "<i>"}, pris={"b": "c9"}, tailles={"b": 150}, v={"tout": True}, aussi={"a": 2})
    for k in ONGLETS:
        assert "<b>A</b>" not in r[k] and "<img" not in r[k] and 'B" onclick' not in r[k] and "&amp;lt;" not in r[k] and "&amp;quot;" not in r[k]
    assert "&lt;b&gt;A&lt;/b&gt;" in r["prospect"]


def test_aucun_hote():
    r = ecrans(centrale=ACHAT | {"kw": 60}, voisins=[C, *PETITS])
    assert "Aucun site assez gros pour une batterie." in texte(r["analyse"]) and "Aucun voisin" not in texte(r["analyse"]) and "contrat" not in texte(r["analyse"]) and r["analyse"].count('class="pan"') == 1
    assert [r[k] for k in ("prospect", "bp", "parametres")] == ["", "", ""]
    t = lus(centrale=ACHAT, voisins=[C], tailles={"c": 150})["analyse"]
    assert "Voisin C : retiré, il ne consomme plus 100 kW 90 % du temps." in t      # seul endroit où le dire


def test_aucun_hote_a_cause_du_contrat():
    """La centrale est assez grosse, c'est son contrat qui bloque : on ne dit pas qu'aucun site ne l'est."""
    ecarte, attente = "À la centrale, en obligation d'achat : charge au solaire seulement, donc hors du groupe.", "Contrat à demander au producteur avant d'y poser une batterie."
    demander, petite = CENTRALE | {"plancher": {"origine": "lauréat"}}, CENTRALE | {"id": "c2", "kw": 60}
    for centrale, raison, autre in ((ACHAT, ecarte, attente), (demander, attente, ecarte), ({"id": "c1", "producteurs": [petite, ACHAT]}, ecarte, attente)):
        r = ecrans(centrale=centrale, voisins=[C, *PETITS])
        t = texte(r["analyse"])
        assert "Aucun voisin assez gros pour une batterie." in t and "Aucun site" not in t and raison in t and autre not in t
        assert t.index("Aucun voisin") < t.index(raison) and r["analyse"].count('class="pan"') == 1 and [r[k] for k in ("prospect", "bp", "parametres")] == ["", "", ""]


def test_tout_retire():
    r = ecrans(tailles={"c1": 0, "a": 0, "b": 0}, energie=None)
    for k in ("analyse", "prospect", "parametres"):
        assert "Aucune batterie choisie." in texte(r[k]), k
    assert 'data-z="bat-h-c1"' in r["analyse"] and 'data-z="bat-h-c1"' in r["prospect"] and r["parametres"].count('data-bat="h"') == 3 and r["bp"] == ""
    assert "Où la règle le permet" in r["analyse"] and not re.search(r"\b0 €", texte(r["parametres"])) and "À demander" not in r["prospect"]
    assert "Possibles" in texte(r["prospect"]) and "Possibles aussi" not in r["prospect"]      # personne d'autre n'est retenu


def test_part_rien():
    h = ecrans()
    for k in ("bp", "parametres"):
        assert h[k].count('<dd class="nb neg">Rien</dd>') == 2 and '<dd class="nb pos">21,5\u00a0%</dd>' in h[k]
    etude = appeler("return v.etude;") | {"part": [None, 0, 3], "part_deux": [None, None, 4]}
    r = lus(etude=etude)
    assert "0 %" not in r["bp"].split("\n") and "un achat groupé : rien, rien et 4 %." in r["bp"]
    assert "« Rien »" not in lus(etude=etude | {"part": [1, 2, 3]})["bp"]


def test_toutes_les_centrales():
    t = lus(v={"portee": "tous", "propres": True})["parametres"]
    assert "Cette centrale a ses propres réglages : ils passent avant." in t
    assert "propres réglages" not in lus(v={"portee": "tous"})["parametres"] and "propres réglages" not in lus(v={"propres": True})["parametres"]


def test_dans_un_projet():
    t = lus(v={"projet": True, "portee": "tous", "propres": True})["parametres"]
    assert manquants(t, "\nCe projet\n", "Les tailles des batteries restent propres à ce projet.", "Ce projet a ses propres réglages : ils passent avant.") == [] and "Cette centrale" not in t


def test_sans_offre_possible():
    etude = appeler("return v.etude;") | {"offre": None, "offre_groupe": None, "prix_max": None}
    r = lus(etude=etude)
    t = r["bp"][r["bp"].index("Combien faut-il gagner"):r["bp"].index("Ce que le marché paierait")]
    assert "Aucun prix ne suffit." in t and not re.search("garantis pendant|Autre voie|acheter à|achat groupé|hasard", t)
    assert "offre à demander : aucun prix ne suffit." in r["parametres"]
    t = lus(etude=etude | {"offre_groupe": 130, "prix_max": 251})["bp"]
    assert "Aucune offre garantie ne suffit. Avec un achat groupé : 130. Autre voie, sans garantie : acheter à 251 €/kWh" in t and "Aucun prix ne suffit" not in t
    assert "Sans garantie, un achat jusqu'à 400 €/kWh suffit : c'est 328 en moyenne ici." in lus(etude=etude | {"prix_max": 400})["bp"]
    r = lus(etude=etude | {"necessaire": {"rembourser": None, "viser": None}})
    assert "Ligne orange" not in r["bp"] and "Ce que le marché paierait" in r["bp"]


def test_sans_reglages_de_batterie():
    assert appeler("return ['analyse', 'prospect', 'bp', 'parametres'].map(k => V[k]({ cfg: null }));") == [""] * 4
