"""Les écrans de la batterie commune, dans les quatre onglets. L'argent, les tailles et les alertes viennent des vraies règles de batterie.js ; les noms et l'énergie sont écrits ici."""
import html as balises
import json
import re
import subprocess
from html.parser import HTMLParser

import pytest

from prospection import config

APP = config.RACINE / "app"
CFG = config.charger()["batterie"]
# Les prix et les coûts d'avant le 02/01/2027 : des cas limites s'y trouvent (une part de 0, deux fois le même prix), et s'y vérifient à la main.
ANCIENS = {"bat_depart": {"prudent": 283, "normal": 283, "optimiste": 283}, "bat_baisse": {"normal": 28, "optimiste": 15}} | {k: {"prudent": 0, "normal": 0, "optimiste": 0} for k in ("bat_reseau", "bat_abonnement", "bat_raccordement", "bat_inflation", "bat_impot")}
ANCIEN = {"reglages": [r | ANCIENS.get(r["cle"], {}) for r in CFG["reglages"]], "partage": [[1, 0]]}
ONGLETS = ("analyse", "prospect", "bp", "parametres")

# Le moteur est remplacé par la puissance écrite sur chaque voisin : seule l'énergie a besoin du vrai, et elle est donnée toute faite.
# o.tailles, o.pris et o.lignes : ceux de hotes. o.regles : les réglages écrits pour cette centrale. o.v : ce qui change dans la vue.
MONTER = """
function monter(o) {
  const cfg = { ...CFG, ...o.cfg }, hyp = B.lire(cfg, { c1: o.regles || {} }, "c1"), annee = hyp.bat_annee[1], l = o.voisins, dedans = l.filter(x => ["recruter", "accord"].includes(x.etat)), producteurs = o.centrale.producteurs || [o.centrale];
  const h = B.hotes({ e: { centrale: o.centrale, rangs: dedans, gardes: dedans, hors: l.filter(x => !dedans.includes(x)) }, moteur: { talon: x => x.kw }, cfg, annee, tailles: o.tailles || {}, pris: o.pris || {}, lignes: o.lignes || {} });
  const groupe = h.possibles.filter(x => x.kw > 0).map(x => ({ ...x, ...(o.groupe || {})[x.cle] }));
  return { ...h, groupe, hyp, cfg, etude: { ...B.etudier(groupe, hyp, cfg), ...o.etude }.kw ? { ...B.etudier(groupe, hyp, cfg), ...o.etude } : null, energie: o.energie === undefined ? ENERGIE : o.energie && { annee: 2025, ...o.energie }, alertes: B.alertes(groupe, annee, cfg),
    contrats: producteurs.map(p => ({ cle: p.id, contrat: B.contrat(p, annee), suppose: B.suppose(p) })), nom: cle => (o.noms || {})[cle] || "Voisin " + cle.toUpperCase(), aussi: cle => (o.aussi || {})[cle] || 0, centrale_de: id => "Centrale " + id, zone_de: () => "", portee: "c1", id: "c1", projet: false, propres: false, ecrits: false, ouvert: false, tout: false, crete_inconnue: false, ...o.v };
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
    code = (f"const R = n => require({json.dumps(str(APP))} + '/' + n + '.js'), V = R('batterie-vue'), B = R('batterie'), CFG = {json.dumps(CFG)}, ENERGIE = {json.dumps({'gardes': GARDES, 'tous': TOUS, 'annee': 2025})};"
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


LIGNES = {"barre": r'<li><span class="g-nom">.*?</li>', "question": r"<li><span>.*?</li>", "chiffre": r"<div><dt>.*?</div>", "voisin": r"<tr>.*?</tr>", "règle": r'<div class="bp-depart">.*?</div></div>',
          "curseur": r'<label class="regle">.*?</label><p class="cap">.*?</p>', "choix": r'<div class="ligne-choix">.*?</div></div>'}


def listes(h):
    """Chaque ligne chiffrée ou nommée, sous le titre qui la précède : { titre: [(nom, valeur, note), ...] }.
    Chercher un nombre dans toute la page ne dit pas s'il est en face du bon nom : ici, deux valeurs échangées se voient."""
    sortie, titre = {}, None
    for m in re.finditer(r"<h[34][^>]*>.*?</h[34]>|" + "|".join(LIGNES.values()), h, re.S):
        mots = tuple(x.strip() for x in texte(m[0]).split("\n") if x.strip())
        if m[0].startswith("<h"):
            titre = mots[0]
        else:
            sortie.setdefault(titre, []).append(mots)
    return sortie


def dessins(h):
    """Chaque graphique sous son titre : ses barres (début, largeur, couleur), None sans barre, et la place du trait orange, None sans trait. En % de la piste."""
    sortie, titre = {}, None
    for m in re.finditer(r'<h[34][^>]*>(.*?)</h[34]>|<ul class="g-barres g-mesures">(.*?)</ul>', h, re.S):
        if m[2] is None:
            titre = texte(m[1])
            continue
        pistes = m[2].split("<li>")[1:]
        barres = [re.findall(r'<i(?: class="(\w+)")? style="left:([\d.]+)%;width:([\d.]+)%">', x) for x in pistes]
        places = {tuple(re.findall(r'<u class="repere" style="left:([\d.]+)%">', x)) for x in pistes}
        assert len(places) == 1 and all(len(x) < 2 for x in barres)      # le même trait partout, une barre au plus par ligne
        place = places.pop()
        sortie[titre] = ([(float(x[0][1]), float(x[0][2]), x[0][0]) if x else None for x in barres], float(place[0]) if place else None)
    return sortie


def attendu(valeurs, sortes=None, repere=None, bout=None):
    """Le dessin de ces valeurs, à une même échelle, qui va au moins jusqu'au trait."""
    bas, haut = min(0, *valeurs), max(0, *(valeurs if bout is None else [bout]), repere or 0)
    place = lambda x: (x - bas) / (haut - bas) * 100
    barres = [(pytest.approx(place(min(x, 0)), abs=.06), pytest.approx(place(max(x, 0)) - place(min(x, 0)), abs=.06), sorte) if x else None for x, sorte in zip(valeurs, sortes or [""] * len(valeurs), strict=True)]
    return barres, None if repere is None else pytest.approx(place(repere), abs=.06)


@pytest.fixture(scope="module")
def reference():
    return ecrans()


@pytest.fixture(scope="module")
def etude():
    return appeler("return v.etude;")


SCENARIOS = [("Prudent", "−57 500 €", "Jamais remboursée"), ("Normal", "0 €", "0 % par an"), ("Optimiste", "+85 700 €", "17,1 % par an")]
TOUCHENT = [("Centrale", "+7 100 €"), ("Voisin A", "+1 800 €"), ("Voisin B", "+1 100 €")]
PARTS = [("Prudent", "Rien"), ("Normal", "Rien"), ("Optimiste", "39 %", "des recettes")]


def test_les_chiffres_de_reference_dans_l_analyse(reference):
    t = texte(reference["analyse"])
    assert listes(reference["analyse"]) == {
        "Une batterie commune ?": SCENARIOS,
        "Trois batteries, pilotées comme une seule": [("Centrale", "1 000 kW", "71 % du groupe"), ("Voisin A", "250 kW", "18 %, taille estimée"), ("Voisin B", "150 kW", "11 %, taille estimée")],
        "Ce que touchent les hôtes, en normal": TOUCHENT,
        "Ce qui ferait entrer l'investisseur": [("Batteries achetées une par une", "0 %"), ("Achetées ensemble, à 300 €/kWh", "2 %"), ("126 k€ par MW garantis 7 ans", "2,2 %"), ("Les deux", "4,1 %")],
        "Où la règle le permet": [("Chez les voisins", "Elle se charge librement sur le réseau. La réserve s'ouvre par un agrégateur."),
            ("À la centrale, si elle vend au marché", "Complément de rémunération, vente libre ou ancien contrat arrêté. Possible avec un comptage séparé. Si elle se charge sur le réseau, ce qu'elle rend ne compte plus dans la boucle. C'est le cas ici, d'après un contrat supposé, à confirmer."),
            ("À la centrale, sur la ligne du solaire", "Ajoutée sur devis d'Enedis, sans ligne neuve, tant que le tout ne dépasse pas la puissance de raccordement actuelle : un appareil bride la batterie quand le solaire prend la place. En basse tension, solaire et batterie réunis s'arrêtent à 250 kW."),
            ("À la centrale, en obligation d'achat", "Charge au solaire seulement, donc hors du groupe : il ne reste que les voisins.")]}
    assert re.findall(r'<i class="pt (\w+)">', reference["analyse"]) == ["bon", "moyen", "moyen", "non"]
    assert manquants(t, "En normal, 0 % par an pour l'investisseur. Il faudrait 8 %.",
        "Solde par an pour l'investisseur, sur 15 ans, achat compris, 10 % des recettes laissés aux hôtes. 1 400 kW, 2 800 kWh, 918 000 €. Après impôt et frais de réseau, inflation comprise, estimé.",
        "Marché instable, règle provisoire. La réserve a baissé de 29 % de 2025 à 2026 hors inflation. La réserve par batterie est ouverte à titre d'essai : les certificats s'arrêtent au 01/10/2027, avant la mise en service. Réunir une centrale et des voisins est aussi un essai de RTE.",
        "Une seule pour le marché. Trois pour Enedis : chacune reste derrière son compteur.",
        "Par an, en moyenne sur 15 ans. Un tiers investisseur paie tout. Les hôtes ne paient rien et se partagent 10 % des recettes, selon les kWh installés chez chacun.", "Voir le plan", "Changer la part",
        "Rendement par an, en normal, 10 % laissés aux hôtes. Ligne orange : 8 %, notre repère de départ.", "126 : contrat de 7 ans en Allemagne selon Aurora, 10/2025, lu en extrait. Aucun prix français trouvé : à demander à un agrégateur. Dans BP, l'offre à demander est calculée en prudent : elle peut être plus haute.",
        "Sources : photovoltaique.info, 06/10/2026. CRE, 05/03/2026. Enedis, 25/08/2026. Règles de RTE, 01/01/2026.") == []
    assert "Contrat à demander" not in t and "250 kW : la règle" not in t


def test_les_chiffres_de_reference_dans_prospect(reference):
    t = texte(reference["prospect"])
    assert listes(reference["prospect"]) == {
        "Qui peut rejoindre la batterie commune": [("Voisin", "Batterie", "Il touche"),
            ("1", "Voisin A, industrie", "4 990 MWh par an, mesurés. Hors de la boucle", "250 kW", "+1 800 €"),
            ("2", "Voisin B, industrie", "2 612 MWh par an, mesurés. Compteurs à vérifier. Hors de la boucle", "150 kW", "+1 100 €"),
            ("Trop petits aujourd'hui",), ("3", "Voisin C, tertiaire", "1 214 MWh par an, mesurés", "93 kW", "trop petit")],
        "Ce que chaque site consomme 90 % du temps": [("Voisin A", "343 kW"), ("Voisin B", "160 kW"), ("Voisin C", "93 kW")],
        "À demander à Voisin A": [("S'il accepte d'héberger", "1 800 € par an en moyenne sur 15 ans, en normal : plus au début, moins à la fin. De 600 à 3 900 € selon le marché. Il ne paie rien."), ("Son accord écrit", "RTE le demande pour mettre son site dans un groupe de réserve."),
            ("Qui paie l'électricité de la batterie", "La batterie passe par son compteur : sa facture change. L'investisseur doit la compenser, c'est à écrire au contrat."),
            ("Son contrat d'électricité", "À prix fixe, un opérateur peut quand même vendre ses décalages de consommation. À confirmer avec lui."),
            ("Combien de compteurs à son adresse", "La batterie se pose derrière un seul. Enedis ne publie que le total."), ("Sa vraie courbe de consommation", "Elle confirme les 343 kW, donc la taille de la batterie."),
            ("Sa puissance de raccordement", "En se chargeant, la batterie s'ajoute à sa consommation. Écris-la dans Paramètres : la taille s'adapte."), ("Sa puissance souscrite", "Si la recharge la dépasse, son abonnement monte : environ 15 € par kW et par an, non comptés ici."), ("Une place dehors", "7 m entre deux blocs dans le projet de règle, pas encore paru."), ("L'avis de son assureur", "Aucun critère français publié trouvé.")]}
    assert manquants(t, "2 voisins sur 17", "Il faut un site qui consomme au moins 100 kW presque tout le temps. Sinon la batterie renverrait du courant sur le réseau.", "Voir les 14 autres", "Changer les tailles",
        "Par an, en normal, en moyenne sur 15 ans, sans rien acheter : sa part des 10 % laissés aux hôtes, selon les kWh posés chez lui. La centrale touche 7 100 €. Estimé : marché instable, règle provisoire.",
        "Hors de la boucle : au prix du solaire actuel, il n'y gagne pas assez. Il peut quand même héberger une batterie.",
        "Ligne orange : 100 kW, la taille minimum étudiée. Courbes types, pas leurs vraies courbes.", "Les mêmes questions valent pour Voisin B.") == []
    assert "Possibles aussi" not in t and "Aussi voisin" not in t and "l'optimum choisi" not in t


def test_les_chiffres_de_reference_dans_bp(reference):
    t, moyenne = texte(reference["bp"]), "en moyenne, avant l'agrégateur"
    assert listes(reference["bp"]) == {
        "L'investisseur, par an": [("Prudent", "−57 500 €", "Jamais remboursée"), ("Normal", "0 €", "0 % par an, remboursée en 2042"), ("Optimiste", "+85 700 €", "17,1 % par an, remboursée en 2032")],
        "Centrale, 1 000 kW": [("Prudent", "+2 500 €"), ("Normal", "+7 100 €"), ("Optimiste", "+15 800 €")],
        "Voisin A, 250 kW, taille estimée": [("Prudent", "+600 €"), ("Normal", "+1 800 €"), ("Optimiste", "+3 900 €")],
        "Voisin B, 150 kW, taille estimée": [("Prudent", "+400 €"), ("Normal", "+1 100 €"), ("Optimiste", "+2 400 €")],
        "Combien peut-il laisser aux hôtes ?": PARTS,
        "Combien faut-il gagner ?": [("Pour se rembourser", "121", moyenne), ("Pour gagner 8 %", "185", moyenne), ("À demander, garanti 7 ans", "221", "net de l'agrégateur, pour 8 %")],
        "Ce que le marché paierait, en normal": [("2026, estimé", "349"), ("2028", "220"), ("2029", "182"), ("2030", "154"), ("2032", "121"), ("2035", "101"), ("2042", "100")],
        "Ce que le marché aurait payé en 2026": [("Réserve secondaire, puissance (aFRR)", "186", "calculé"), ("Réserve secondaire, énergie appelée (aFRR)", "54", "Solmeria"), ("Revente jour et nuit, veille (SPOT)", "54", "calculé"), ("Réserve primaire (FCR)", "27", "calculé"),
            ("Réserve tertiaire (mFRR)", "15", "calculé"), ("Prime de capacité (MECAPA)", "9", "enchère de RTE"), ("Revente le jour même (INTRADAY)", "4", "Solmeria")],
        "Selon la saison, marchés calculés seulement": [("Janvier à mars", "170"), ("Avril à juin", "329"), ("Juillet à septembre", "438"), ("Octobre à décembre", "187")],
        "La première année, en normal": [("Réserve et marché", "308 300 €", "220 k€ par MW"), ("Place laissée au solaire", "−8 500 €", "Une seule ligne pour les deux"), ("Part de l'agrégateur", "−59 900 €", "20 %"), ("Frais de réseau", "−14 400 €", "Énergie et puissance souscrite"), ("Part des hôtes", "−22 500 €", "10 % du reste"), ("Entretien et assurance", "−20 200 €"),
            ("Achat, étalé sur 15 ans", "−61 200 €"), ("Impôt", "−30 400 €", "25 % du bénéfice"), ("Reste à l'investisseur", "+91 100 €")],
        "Effet sur la boucle": [("En réserve", "0 MWh", "L'énergie partagée ne change pas"), ("En solaire partagé seulement", "+541 MWh par an", "Sur 792 partagés aujourd'hui")]}
    assert manquants(t, "918 000 €, départ en 2028. Après impôt et frais de réseau, inflation comprise, estimé. Marché instable, règle provisoire.", "Si les voisins paient un prix fixe : −59 600, −1 800 et +84 200 € par an. Il faut alors un opérateur qui vende leurs décalages.",
        "En moyenne sur 15 ans. Ils ne paient rien. La part commune est divisée selon les kWh installés. Avant leur impôt, inflation comprise.", "Centrale, 1 000 kW\n\n71 % de la part commune", "Voisin A, 250 kW, taille estimée\n\n18 % de la part commune", "Voisin B, 150 kW, taille estimée\n\n11 % de la part commune",
        "La plus grande part qui lui laisse 8 % par an. « Rien » : il n'atteint pas 8 %, même sans rien laisser. Avec 126 k€ garantis 7 ans et un achat groupé : rien, rien et 21 %.", "En k€ par MW et par an, 10 % laissés aux hôtes. Les deux premiers sont calculés en normal, l'offre en prudent.", "Une offre est comptée sans hausse avec l'inflation. Ces prix couvrent les frais de réseau, que l'investisseur paie en plus de l'agrégateur.",
        "221 garantis pendant 7 ans suffisent si le marché suit ensuite le scénario prudent : au moins 56 k€ par MW, plus l'inflation. Avec un achat groupé : 203. Autre voie, sans garantie, si le marché suit le scénario normal : acheter à 230 €/kWh, au lieu de 328 en moyenne.",
        "k€ par MW et par an. Ligne orange : 185. La réserve baisse de 29 % par an, comme de 2025 à 2026 hors inflation, jusqu'au plancher de 72 : revente jour et nuit, plus la prime de capacité. L'inflation s'ajoute, 2 % par an.",
        "349 k€ par MW et par an en tout, avant la part de l'agrégateur.", "k€ par MW, comme si toute l'année ressemblait à la saison.", CFG["marche_source"], "Ensuite le marché baisse et la batterie perd 2,2 points de capacité par an.",
        "Avec les 5 voisins de la boucle et la seule batterie de la centrale. Voisin A et Voisin B n'y sont pas. Barre entière : 1 988 MWh de surplus par an. Les deux usages ne s'additionnent pas.",
        "Ce solaire se vendait déjà 62 €/MWh. Partagé, il rapporterait au plus 8 100 € par an, pour 53 200 € de coût : il ne paie pas la batterie.",
        "Si les 17 voisins entraient", "2 608 MWh partagés sans aucune batterie. Il ne resterait que 172 MWh de surplus : les trois batteries en rattraperaient 144.", "Estimé, année 2025.") == []


def test_l_ordre_des_blocs_du_plan(reference):
    """Celui de la maquette validée : ce que chacun gagne, puis ce qu'il faut demander, puis les explications."""
    assert re.findall(r"<h3>(.*?)</h3>", reference["bp"]) == ["L'investisseur, par an", "Les hôtes, par an", "Combien peut-il laisser aux hôtes\u00a0?", "Combien faut-il gagner\u00a0?", "Ce que le marché aurait payé en 2026",
                                                                "La première année, en normal", "Effet sur la boucle"]


def test_les_chiffres_de_reference_dans_parametres():
    h = ecrans(v={"ouvert": True})["parametres"]
    t, r = texte(h), {x["cle"]: re.sub(r"\s+", " ", x["source"]) for x in CFG["reglages"]}
    assert listes(h) == {
        "L'investisseur, par an": SCENARIOS, "Les hôtes, en normal": TOUCHENT, "La plus grande part possible pour les hôtes": PARTS,
        "Le partage": [("Ces réglages valent pour", "Cette centrale", "Toutes"), ("Part laissée aux hôtes", "10 %", r["bat_hotes"]), ("Rendement visé par l'investisseur", "8 %", r["bat_rendement"])],
        "Les batteries": [("À la centrale", "1 000 kW", "De 100 à 1 000 kW, sur le raccordement du solaire, déjà en place. 0 : pas de batterie ici."), ("Chez Voisin A", "250 kW", "343 kW au plus, pour ne rien renvoyer sur le réseau. Taille estimée."), ("Chez Voisin B", "150 kW", "160 kW au plus, pour ne rien renvoyer sur le réseau. Taille estimée."),
            ("Prix d'achat", "Séparées", "Ensemble"), ("Travaux de raccordement", "0 €/kW", r["bat_raccordement"]), ("Mise en service", "2027", "2028", "2029")],
        "Le marché": [("Contrat des voisins : inconnu, compté au prix du marché", "Il s'écrit dans la fiche du voisin, onglet Prospect de la centrale. À prix fixe, on retire 7 k€ par MW chez lui."),
            ("Baisse de la réserve, par an", "29 %", r["bat_baisse"]), ("Plancher", "72 k€ par MW", r["bat_plancher"]), ("Part de l'agrégateur", "20 %", r["bat_agregateur"])],
        "Autres hypothèses": [(x["nom"], lu, r[x["cle"]]) for cle, lu in (("bat_depart", "349 k€ par MW"), ("bat_reseau", "14 €/MWh"), ("bat_abonnement", "7,5 €/kW par an"), ("bat_inflation", "2 %"), ("bat_impot", "25 %"), ("bat_entretien", "2,2 %"), ("bat_usure", "2,2 points par an"), ("bat_fixe", "7 k€ par MW")) for x in CFG["reglages"] if x["cle"] == cle],
        "Une offre d'agrégateur ?": [(x["nom"], lu, r[x["cle"]]) for cle, lu in (("bat_garanti", "Aucune offre"), ("bat_garanti_duree", "7 ans")) for x in CFG["reglages"] if x["cle"] == cle]}
    assert manquants(t, "Par an, en moyenne sur 15 ans, sans rien acheter.", "Pour que l'investisseur garde 8 % par an. Sinon, offre à demander, calculée en prudent : 221 k€ par MW et par an, garantis 7 ans, part déduite.", "Les tailles des batteries restent propres à cette centrale.", "Groupe de 1 400 kW, achat", "918 000 €", "Son raccordement : facultatif. Sa consommation et la recharge doivent y tenir ensemble. Vide, rien n'est vérifié.",
        "€/kWh", r["bat_prix"], r["bat_annee"], r["bat_groupe"], "Elle remplace l'estimation pendant la durée garantie. Laisse à 0 si tu n'en as pas.", "Revenir aux valeurs de départ") == []
    ferme = lus()["parametres"]
    assert "Autres hypothèses" in ferme and not re.search("fourchette|Ramenée|retiré|Entretien", ferme)


def test_le_dessin_de_reference(reference, etude):
    """Chaque barre a la longueur de son chiffre, et le trait orange est là où il faut, sur chaque graphique qui en parle."""
    soldes, tris, courbe, viser, un = [s["solde"] for s in etude["scenarios"]], [x["tri"] for x in etude["leviers"]], [x for _, x in etude["courbe"]], etude["necessaire"]["viser"], etude["un"]
    assert [x["cle"] for x in etude["leviers"]] == ["seules", "ensemble", "garanti", "deux"] and viser == pytest.approx(184.9, abs=.1)
    scenarios = attendu(soldes, ["perte", "", "vert"])
    assert dessins(reference["analyse"]) == {"Une batterie commune ?": scenarios, "Trois batteries, pilotées comme une seule": attendu([1000, 250, 150]), "Ce qui ferait entrer l'investisseur": attendu([x if x and x > 0 else 0 for x in tris], repere=8)}      # un rendement négatif n'a pas de barre
    assert dessins(reference["prospect"]) == {"Ce que chaque site consomme 90 % du temps": attendu([343, 160, 93], ["", "", "gris"], repere=100)}
    assert dessins(reference["bp"]) == {
        "L'investisseur, par an": scenarios, "Ce que le marché paierait, en normal": attendu(courbe, ["gris", *[""] * 6], repere=viser), "Ce que le marché aurait payé en 2026": attendu([186, 54, 54, 27, 15, 9, 4]), "Selon la saison, marchés calculés seulement": attendu([170, 329, 438, 187]),
        "La première année, en normal": attendu([un[k] for k in ("brut", "place", "agregateur", "reseau", "hotes", "entretien", "achat", "impot", "reste")], ["", *["gris"] * 7, "vert"]), "Effet sur la boucle": attendu([0, 541], bout=1988)}
    assert all(h.count("Ligne orange") == sum(x[1] is not None for x in dessins(h).values()) for h in reference.values())


def test_sans_reponse_pas_de_trait():
    """Aucun prix n'atteint le rendement visé : ni trait ni légende, sur les deux graphiques du marché."""
    etude = appeler("return v.etude;")
    etude["necessaire"]["viser"] = None
    h = ecrans(etude=etude)["bp"]
    assert "Ligne orange" not in h and all(x[1] is None for x in dessins(h).values()) and ("Pour gagner 8 %", "Aucun") in listes(h)["Combien faut-il gagner ?"]


def test_sous_chaque_reglage_sa_source():
    """Le nom, puis sa source : chacune sous son curseur, pas sous celui d'à côté."""
    h = ecrans(v={"ouvert": True})["parametres"]
    dites = {x[0]: x[-1] for l in listes(h).values() for x in l}
    sources = {r["nom"]: re.sub(r"\s+", " ", r["source"]) for r in CFG["reglages"] if "choix" not in r and r["cle"] != "bat_prix"}
    assert {k: dites.get(k) for k in sources} == sources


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
    assert bloc.count('<p class="err" role="alert"></p>') == 3 and re.findall(r'data-bat="bat_ligne" data-site="(\w+)" data-f="([\w-]+)" value=""', h) == [("a", "bat-l-a"), ("b", "bat-l-b")] and len(set(re.findall(r'data-f="([^"]+)"', h))) == h.count("data-f=")


def test_la_valeur_en_face_de_chaque_curseur():
    """Ce que fiche.js réécrit pendant qu'on tire un curseur : le même texte que celui de départ."""
    h = ecrans(v={"ouvert": True})["parametres"]
    dessines = dict(re.findall(r'data-lu="([^"]+)">([^<]*)<', h))
    assert dessines == appeler(f"return Object.fromEntries({json.dumps(list(dessines))}.map(k => [k, V.lu(v, k)]));")
    assert set(dessines) == {"c1", "a", "b", "bat_kw", "bat_achat"} | {r["cle"] for r in CFG["reglages"] if "choix" not in r and r["cle"] != "bat_prix"}
    lu = appeler("return ['bat_garanti', 'bat_garanti_duree', 'bat_rendement', 'bat_usure'].map(k => V.lu(v, k));", regles={"bat_garanti": 144, "bat_garanti_duree": 1, "bat_rendement": 8.5, "bat_usure": 1})
    assert lu == ["144\u00a0k€ par MW", "1\u00a0an", "8,5\u00a0%", "1\u00a0point par an"]


@pytest.mark.parametrize("regles, dit", [
    ({}, "Après impôt et frais de réseau, inflation comprise, estimé."), ({"bat_reseau": 0}, "Après impôt et frais de réseau, inflation comprise, estimé."),
    ({"bat_reseau": 0, "bat_abonnement": 0}, "Après impôt, hors frais de réseau, inflation comprise, estimé."), ({"bat_raccordement": 50}, "Après impôt, travaux de raccordement et frais de réseau, inflation comprise, estimé."),
    ({"bat_impot": 0}, "Avant impôt, après frais de réseau, inflation comprise, estimé."), ({"bat_impot": 0, "bat_raccordement": 50}, "Avant impôt, après travaux de raccordement et frais de réseau, inflation comprise, estimé."),
    ({"bat_impot": 0, "bat_reseau": 0, "bat_abonnement": 0}, "Avant impôt, hors frais de réseau, inflation comprise, estimé."), ({"bat_inflation": 0}, "Après impôt et frais de réseau, estimé.")])
def test_ce_que_le_resultat_compte(regles, dit):
    """Un coût mis à zéro n'est pas compté : la phrase le dit, et sa ligne disparaît de la première année."""
    h = ecrans(regles=regles)
    lignes = [x[0] for x in listes(h["bp"])["La première année, en normal"]]
    assert all(dit in texte(h[k]) for k in ("analyse", "bp")) and ("Impôt" in lignes, "Frais de réseau" in lignes) == ("bat_impot" not in regles, "bat_abonnement" not in regles)
    assert ("Ces prix couvrent les frais de réseau" in texte(h["bp"])) == ("bat_abonnement" not in regles)
    raccorde = "bat_raccordement" in regles      # à zéro il ne manque rien : derrière le compteur, pas de raccordement neuf
    assert ("de raccordement. " in texte(h["analyse"]), "Achat et raccordement, étalés sur 15 ans" in lignes, "achat et raccordement" in texte(h["parametres"])) == (raccorde,) * 3 and ("Achat, étalé sur 15 ans" in lignes) == (not raccorde)


def test_sans_inflation():
    r = lus(regles={"bat_inflation": 0}, v={"ouvert": False})
    assert "au moins 56 k€ par MW. " in r["bp"] and "nflation" not in r["bp"].replace("hors inflation", "") and "inflation comprise" not in r["analyse"] and "achat compris, part des hôtes payée. " in r["parametres"]


def test_une_offre_possible_seulement_en_groupe():
    """Achetées une par une, aucune offre ne suffit ; ensemble, si. Ce que ce prix compte se dit aussi."""
    t = lus(regles={"bat_garanti_duree": 1, "bat_raccordement": 0, "bat_rendement": 10})["bp"]
    assert "En prudent, aucune offre garantie ne suffit. Avec un achat groupé," in t and "Une offre est comptée sans hausse avec l'inflation. Ces prix couvrent" in t


def test_un_marche_echappe_une_seule_fois():
    h = ecrans(cfg={"marches": [["Jour & nuit", 349, "l'un & l'autre"]], "marche": [["Été & hiver", 1]]})["bp"]
    assert "Jour &amp; nuit" in h and "l'un &amp; l'autre" in h.replace("&#39;", "'") and "Été &amp; hiver" in h and "&amp;amp;" not in h


def test_deux_prix_egaux_par_hasard():
    """144 à tenir sur 15 ans, 144 garantis 7 ans : deux calculs différents, l'écran le dit."""
    assert "l'offre en prudent. Les deux 144 sont égaux par hasard : l'un sur 15 ans, l'autre sur 7." in lus(cfg=ANCIEN)["bp"] and "par hasard" not in lus()["bp"]


def test_le_prix_refuse_se_dit():
    assert texte(appeler("return V.refus(v.cfg);")) == "Écris un prix de 1 à 2 000 €/kWh."


def test_un_devis_ecrit():
    h = ecrans(regles={"bat_prix": 260.5})
    assert 'value="260,5"' in h["parametres"] and manquants(texte(h["bp"]), "au lieu de 261 en moyenne") == []
    assert "Avec un achat groupé" not in texte(h["bp"]) and "Avec un achat groupé" not in lus(regles={"bat_groupe": 1})["bp"]


SEULE = {"voisins": [C, *PETITS], "energie": {"gardes": GARDES, "tous": TOUS}}


def test_la_centrale_seule():
    r = lus(**SEULE)
    assert manquants(r["analyse"], "\nUne batterie\n", "Ce que touche l'hôte, en normal", "L'hôte ne paie rien et reçoit 10 % des recettes.", "10 % des recettes laissés à l'hôte", "126 k€ par MW garantis 7 ans", "Marché instable, règle provisoire.", "La réserve par batterie est ouverte à titre d'essai") == []
    assert not re.search("pilotées|pour Enedis|essai de RTE|taille estimée|% du groupe|aux hôtes|une par une|Les deux|Achetées", r["analyse"])
    assert "Aucun voisin sur 15" in r["prospect"] and "À demander à" not in r["prospect"] and "sa part des" not in r["prospect"] and "Hors de la boucle" not in r["prospect"]
    assert manquants(r["bp"], "L'hôte, par an", "En moyenne sur 15 ans. Il ne paie rien.", "Marché instable, règle provisoire.", "Combien peut-il laisser à l'hôte ?", "et la batterie de la centrale.", "la batterie en rattraperait 144.") == []
    assert not re.search("n'y sont pas|n'y est pas|prix fixe|achat groupé|aux hôtes|Les hôtes", r["bp"])
    assert "Contrat d" not in r["parametres"] and "Batterie de 1 000 kW, achat\n" in r["parametres"] and "aux hôtes" not in r["parametres"].replace("Part laissée aux hôtes", "")


def test_un_seul_voisin_sans_la_centrale():
    r = lus(centrale=ACHAT, voisins=[A], energie={"gardes": None, "tous": TOUS | {"nombre": 1}})
    assert manquants(r["analyse"], "\nUne batterie\n", "donc hors du groupe : il ne reste que les voisins. C'est le cas ici, d'après un contrat supposé, à confirmer.", "les certificats s'arrêtent au 01/10/2027") == [] and "Réunir une centrale" not in r["analyse"]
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
    r = lus(voisins=[A, C, PETITS[0]], regles={"bat_garanti_duree": 1, "bat_raccordement": 0}, energie={"gardes": GARDES | {"nombre": 1}, "tous": TOUS}, aussi={"a": 1})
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
    ({"contrat": "Obligation d'achat", "plancher": {"complement": False}, "origines": {"contrat": 1}}, "il ne reste que les voisins. C'est le cas ici."),
    ({"contrat": "S21 ou S17", "plancher": {"complement": False}, "origines": {"kw": 1}}, "il ne reste que les voisins. C'est le cas ici, d'après un contrat supposé, à confirmer."),
    ({"contrat": "Appel d'offres probable", "plancher": {"complement": False, "origine": "lauréat"}}, "Contrat à demander au producteur avant d'y poser une batterie.")])
def test_ce_que_permet_son_contrat(contrat, attendu):
    t = lus(centrale=CENTRALE | contrat)["analyse"]
    assert attendu in t and "dans la boucle. C'est le cas ici" not in t and t.count("C'est le cas ici") == ("cas ici" in attendu) and t.count("contrat supposé") == ("supposé" in attendu) and "Réunir une centrale" not in t


def test_un_contrat_ecrit_par_florent_n_est_plus_suppose():
    """Écrit à la main, ou ancien contrat que Florent dit arrêté. Avec plusieurs centrales, on dit laquelle reste à confirmer."""
    ecrit, arrete = {"origines": {"contrat": 1}}, {"contrat": "Ancien contrat, arrêté le 01/07/2027", "fin_loi": "2027-07-01", "plancher": {}}
    for champs in (ecrit, arrete):
        t = lus(centrale=CENTRALE | champs)["analyse"]
        assert "dans la boucle. C'est le cas ici." in t and "supposé" not in t
    noms = {"c1": "Parking nord", "c2": "Entrepôt sud", "c3": "Aire est"}
    t = lus(centrale={"id": "c1", "producteurs": [CENTRALE | ecrit, CENTRALE | {"id": "c2"}, ACHAT | ecrit | {"id": "c3"}]}, noms=noms)["analyse"]
    assert manquants(t, "C'est le cas de Parking nord, et d'Entrepôt sud, d'après un contrat supposé, à confirmer.", "C'est le cas d'Aire est.") == []
    bloquees = lambda a, b: lus(centrale={"id": "c1", "producteurs": [ACHAT | a, ACHAT | b | {"id": "c2"}]}, voisins=[C], noms=noms)["analyse"]
    assert "À la centrale, en obligation d'achat : charge au solaire" in bloquees(ecrit, ecrit)
    assert "en obligation d'achat d'après un contrat supposé pour Entrepôt sud, à confirmer : charge" in bloquees(ecrit, {}) and "d'après des contrats supposés, à confirmer : charge" in bloquees({}, {})


BASSE = "En basse tension, solaire et batterie réunis s'arrêtent à 250 kW."


def test_une_petite_centrale_garde_un_peu_de_place():
    r = lus(centrale=CENTRALE | {"kw": 130})
    assert manquants(r["parametres"], f"De 100 à 120 kW, sur le raccordement du solaire, déjà en place. 0 : pas de batterie ici. {BASSE}") == [] and f"{BASSE}\n" in r["analyse"] and BASSE not in lus()["parametres"]


def test_plus_de_place_en_basse_tension():
    """L'écran dit ce qui bloque, pas « trop petite » : la centrale ne l'est pas. Une taille déjà écrite se retire, et c'est dit."""
    petite = CENTRALE | {"kw": 200}
    r = lus(centrale=petite)
    assert manquants(r["analyse"], f"{BASSE} Ici, il ne reste que 50 kW, moins que la plus petite batterie étudiée.") == [] and "À la centrale" not in r["parametres"] and "moins de 100 kW" not in r["analyse"] + r["parametres"]
    seule = lus(centrale=petite, voisins=PETITS, energie=None)["analyse"]
    assert manquants(seule, "Aucun voisin assez gros pour une batterie.", f"À la centrale : {BASSE} Ici, il ne reste que 50 kW, moins que la plus petite batterie étudiée.") == []
    r = lus(centrale=petite, tailles={"c1": 150})
    assert "Centrale : retirée, avec le solaire, elle dépasserait 250 kW." in r["parametres"] and "Retirée : avec le solaire, elle dépasserait 250 kW." in r["prospect"]
    lignes = listes(ecrans(centrale=petite, tailles={"c1": 150})["prospect"])["Qui peut rejoindre la batterie commune"]
    assert [x[-2:] for x in lignes if x[-1] in ("de place", "trop petite")] == [("50 kW", "de place")]
    deux = lus(centrale={"id": "c1", "producteurs": [CENTRALE, petite | {"id": "c2"}]}, noms={"c1": "Parking nord", "c2": "Entrepôt sud"})["analyse"]
    assert f"{BASSE} Il reste trop peu de place pour Entrepôt sud." in deux


def test_plusieurs_centrales():
    """Chacune garde son nom : « la centrale » ne dirait pas laquelle."""
    deux = {"id": "c1", "producteurs": [CENTRALE, CENTRALE | {"id": "c2", "kw": 300}, ACHAT | {"id": "c3"}]}
    r = lus(centrale=deux, noms={"c1": "Parking nord", "c2": "Entrepôt sud", "c3": "Aire est"}, energie={"gardes": GARDES | {"batteries": 2}, "tous": TOUS})
    assert manquants(r["analyse"], "Parking nord", "Entrepôt sud", "C'est le cas de Parking nord et Entrepôt sud, d'après des contrats supposés, à confirmer.", "C'est le cas d'Aire est, d'après un contrat supposé, à confirmer.") == [] and "C'est le cas ici" not in r["analyse"]
    assert "Parking nord touche" in r["prospect"] and "Entrepôt sud touche" in r["prospect"] and "La centrale touche" not in r["prospect"]
    assert manquants(r["bp"], "et les seules batteries de Parking nord et d'Entrepôt sud.", "il ne paie pas les batteries.") == []
    assert manquants(r["parametres"], "À la centrale, Parking nord", "De 100 à 300 kW, sur le raccordement du solaire, déjà en place. 0 : pas de batterie ici.") == []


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


def test_l_annee_de_l_energie_vient_du_moteur():
    assert "Estimé, année 2031." in lus(energie={"gardes": GARDES, "tous": TOUS, "annee": 2031})["bp"]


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
    cfg = {"kw_min": 120, "kw_max": 800, "groupe_min_kw": 900, "certificats_fin": "2030-06-15", "repere": {"garanti": 140, "ans": 5, "source": "contrat italien, 11/2026"}, "talon": 20, "duree": 12, "annee_prix": 2027, "tailles": [120, 300, 800], "marche": [["Toute l'année", 199]], "marches": [["Un seul marché", 231, "relevé"]], "marche_source": "Relevé de 2028."}
    r = lus(cfg=cfg)
    assert manquants(r["analyse"], "s'arrêtent au 15/06/2030, pendant l'étude.", "Tous les sites font moins de 900 kW : la règle de RTE exclut ce groupe.", "140 k€ par MW garantis 5 ans", "140 : contrat italien, 11/2026.", "sur 12 ans") == []
    assert manquants(r["prospect"], "au moins 120 kW", "Ce que chaque site consomme 80 % du temps", "Ligne orange : 120 kW") == []
    assert manquants(r["bp"], "Avec 140 k€ garantis 5 ans", "Achat, étalé sur 12 ans", "Ce que le marché aurait payé en 2027", "2027, estimé", "Toute l'année", "Un seul marché", "231 k€ par MW et par an en tout", "\nRelevé de 2028.\n") == [] and "enchères" not in r["bp"] and "De 120 à 800 kW, sur le raccordement du solaire, déjà en place." in r["parametres"]
    prix = re.sub(r"\s+", " ", next(x["source"] for x in CFG["reglages"] if x["cle"] == "bat_prix"))      # le barème y cite ses propres tailles
    for k in ONGLETS:
        assert not re.search(r"\b100 kW|01/10/2027|\b126\b|15 ans|90 % du temps", r[k].replace(prix, "")), k


def test_le_rendement_vise_par_florent():
    r = lus(regles={"bat_rendement": 5.5, "bat_baisse": 30, "bat_depart": 270, "bat_prix": 250})
    assert manquants(r["analyse"], "Il faudrait 5,5 %.", "Ligne orange : 5,5 %, ton rendement visé.") == []
    assert manquants(r["bp"], "La réserve baisse de 30 % par an, jusqu'au plancher de 72", "Pour gagner 5,5 %", "2026, ton chiffre") == []


def test_l_investisseur_y_arrive():
    h = ecrans(regles={"bat_garanti": 170, "bat_groupe": 1})
    assert re.search(r"En normal, [\d,]+ % par an pour l'investisseur, au-dessus des 8 % visés\.", texte(h["analyse"])) and 'class="pt bon"' in h["analyse"]
    assert manquants(texte(h["bp"]), "Offre garantie", "170 k€ par MW", "Déjà déduite", "Garantie pendant 7 ans. Ensuite le marché baisse") == [] and "Réserve et marché" not in texte(h["bp"])


@pytest.mark.parametrize("tri, dit", [(8, "8 % par an pour l'investisseur : il atteint les 8 % visés."), (8.04, "8 % par an pour l'investisseur : il atteint les 8 % visés."), (8.06, "8,1 % par an pour l'investisseur, au-dessus des 8 % visés.")])
def test_au_dessus_ou_juste_atteint(tri, dit):
    """« 8 %, au-dessus des 8 % visés » se contredit à l'écran."""
    etude = appeler("return v.etude;")
    etude["scenarios"][1] |= {"tri": tri, "retour": 2040}
    h = ecrans(etude=etude)["analyse"]
    assert f"En normal, {dit}" in texte(h) and 'class="pt bon"' in h


@pytest.mark.parametrize("tri, attendu", [(7.96, "7,9 %"), (8.04, "8 %"), (-0.04, "0 %")])
def test_un_arrondi_ne_fait_pas_atteindre_le_rendement(tri, attendu):
    etude = appeler("return v.etude;")
    etude["scenarios"][1] |= {"tri": tri, "retour": 2042}
    assert f"En normal, {attendu} par an pour l'investisseur" in lus(etude=etude)["analyse"]


def test_jamais_rembourse():
    """Aucun rendement, ou un rendement négatif : sur la durée étudiée, il perd. Même si l'arrondi donnerait 0 %."""
    etude = appeler("return v.etude;")
    etude["scenarios"][1] |= {"tri": None, "retour": None, "solde": -12_000}
    etude["leviers"] = [{"cle": k, "tri": x} for k, x in (("seules", None), ("ensemble", -3.21), ("garanti", -.04), ("deux", 9))]
    h = ecrans(etude=etude)["analyse"]
    t = texte(h)
    assert "En normal, l'investisseur ne récupère pas sa mise." in t and listes(h)["Une batterie commune ?"][1] == ("Normal", "−12 000 €", "Jamais remboursée")
    assert [x[1] for x in listes(h)["Ce qui ferait entrer l'investisseur"]] == ["Jamais remboursée"] * 3 + ["9 %"]
    assert dessins(h)["Ce qui ferait entrer l'investisseur"] == attendu([0, 0, 0, 9], ["", "", "", "vert"], repere=8)
    assert re.findall(r'<b class="([^"]+)">', h[h.index("Ce qui ferait entrer"):].split("</ul>")[0]) == ["nb neg"] * 3 + ["nb pos"]


def test_sans_signe():
    r = ecrans()
    for k in ONGLETS:
        assert not re.search(r"\+(918 000|53 200|308 300|8 500|14 400|30 400|61 200)", texte(r[k]))
    assert '<b class="nb pos">+85\u202f700' in r["bp"] and '<b class="nb neg">−57\u202f500' in r["bp"] and '<b class="nb">−59\u202f900' in r["bp"] and '<b class="nb">308\u202f300' in r["bp"]


@pytest.mark.parametrize("regles, tons", [({}, ["neg", "", "pos"]), ({"bat_raccordement": 50}, ["neg", "neg", "pos"]), ({"bat_prix": 250}, ["neg", "", "pos"]), ({"bat_prix": 270, "bat_depart": 250, "bat_rendement": 15}, ["neg", "", ""]), ({"bat_garanti": 250, "bat_groupe": 1}, ["pos", "pos", "pos"])])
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


def test_son_raccordement_limite_la_batterie():
    """Le champ suit le curseur de son site. La taille proposée tient avec sa consommation, et l'écran dit pourquoi."""
    h = ecrans(lignes={"a": 500, "b": 900}, tailles={"a": 300})
    r = {k: texte(x) for k, x in h.items()}
    assert re.findall(r'data-site="(\w+)" data-f="[\w-]+" value="([^"]*)"', h["parametres"]) == [("b", "900"), ("a", "500")]      # du plus gros au plus petit
    assert manquants(r["parametres"], "156 kW au plus, pour tenir avec sa consommation dans ses 500 kW. Taille estimée. Ramenée à 150 kW : son raccordement ne permet pas plus.", "160 kW au plus, pour ne rien renvoyer sur le réseau.") == []
    assert "343 kW" in r["prospect"] and "Sa puissance de raccordement" not in r["prospect"] and "Sa puissance souscrite" in r["prospect"]      # ce qu'il consomme ne change pas


def test_un_site_que_son_raccordement_ecarte():
    """Il garde son champ : une faute de frappe se corrige au même endroit, même quand plus personne ne peut héberger."""
    h = ecrans(lignes={"a": 360})
    assert manquants(texte(h["prospect"]), "Avec sa consommation, elle dépasserait son raccordement de 360 kW.", "de place") == []
    assert "Voisin A : avec sa consommation, elle dépasserait son raccordement de 360 kW." in texte(h["parametres"]) and 'data-site="a"' in h["parametres"] and 'data-hote="a"' not in h["parametres"]
    seul = ecrans(centrale=ACHAT, voisins=[A], lignes={"a": 360}, energie=None)["parametres"]
    assert "Aucun site ne peut en héberger une aujourd'hui." in texte(seul) and seul.count('data-site="a"') == 1 and "batDepart" not in seul
    sorti = ecrans(lignes={"a": 360}, tailles={"a": 250})["parametres"]
    assert "Voisin A : retiré, avec sa consommation, elle dépasserait son raccordement de 360 kW." in texte(sorti) and sorti.count('data-site="a"') == 1


def test_le_refus_d_un_champ():
    assert appeler("return [V.refus(CFG), V.refus(CFG, 'bat_ligne')];") == ["Écris un prix de 1 à 2\u202f000\u00a0€/kWh.", "Écris un raccordement de 1 à 40\u202f000\u00a0kW."]


def test_une_taille_ramenee():
    r = lus(tailles={"a": 500, "c1": 900}, centrale=CENTRALE | {"kw": 604})
    assert manquants(r["parametres"], "Ramenée à 340 kW : il consomme moins qu'avant.", "Ramenée à 600 kW : la centrale est moins puissante qu'avant.", "De 100 à 600 kW, sur le raccordement du solaire, déjà en place.") == []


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
    r = lus(pris={"a": "c9"})
    assert manquants(r["prospect"], "Possibles aussi", "Une batterie est déjà prévue chez lui, pour Centrale c9.") == [] and "dans un projet pour" not in r["analyse"] + r["parametres"]


def test_la_centrale_deja_hote_dans_le_projet_d_une_autre():
    """Elle reste proposée : c'est Florent qui choisit le projet. Mais sa fiche le dit, même sans aucune batterie choisie."""
    for o in ({}, {"tailles": {"c1": 0, "a": 0, "b": 0}, "energie": None}):
        r = lus(pris={"c1": "c9"}, **o)
        assert r["analyse"].count("Une batterie est déjà prévue à la centrale, dans un projet pour Centrale c9. Une seule est possible par site.") == 1
        assert "De 100 à 1 000 kW, sur le raccordement du solaire, déjà en place. 0 : pas de batterie ici. Une batterie y est déjà prévue, dans un projet pour Centrale c9." in r["parametres"] and ("1 000 kW\n" in r["parametres"]) == (not o)
    deux = {"id": "c1", "producteurs": [CENTRALE, CENTRALE | {"id": "c2", "kw": 300}]}
    t = lus(centrale=deux, pris={"c2": "c9"}, noms={"c1": "Parking nord", "c2": "Entrepôt sud"})["analyse"]
    assert "Une batterie est déjà prévue sur Entrepôt sud, dans un projet pour Centrale c9." in t and t.count("déjà prévue") == 1
    assert "déjà prévue" not in lus(centrale=ACHAT, pris={"c1": "c9"})["analyse"]      # son contrat l'exclut ici : rien à partager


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
    r = lus(voisins=[A | {"compteurs": 2}])
    assert "2 compteurs : limite divisée" in r["prospect"] and "171 kW" in r["prospect"] and "à vérifier" not in r["prospect"]
    assert "171 kW au plus, pour ne rien renvoyer sur le réseau. Taille estimée, pour un compteur sur 2." in r["parametres"]


def test_une_consommation_confirmee_a_plusieurs_compteurs():
    """Florent a confirmé le total de l'adresse : il doit voir que la taille n'en prend qu'une part. Une vraie courbe, elle, vient d'un seul compteur."""
    confirme = A | {"compteurs": 3, "source": "confirmé par toi"}
    r = lus(voisins=[confirme])
    assert "4 990 MWh par an, confirmés par toi. Taille calculée pour un compteur sur 3. Hors de la boucle" in r["prospect"] and "limite divisée" not in r["prospect"]
    assert "114 kW au plus, pour ne rien renvoyer sur le réseau. Taille estimée, pour un compteur sur 3." in r["parametres"]
    r = lus(voisins=[confirme | {"courbe": {"kwh_an": 1}}])
    assert "pour un compteur" not in r["prospect"] + r["parametres"] and "343 kW au plus, pour ne rien renvoyer sur le réseau.\n" in r["parametres"] and "Voisin A, 250 kW\n" in r["bp"]


def test_au_dessus_de_la_plus_grande_taille():
    """La limite s'arrête à 1 000 kW : ce n'est pas ce que le site consomme."""
    r = lus(voisins=[voisin("a", 1500)])
    assert "1 000 kW ou plus" in r["prospect"] and "1 000 kW au plus, la plus grande batterie étudiée. Taille estimée." in r["parametres"]
    assert "Elle confirme qu'il consomme au moins 1 000 kW, donc la taille de la batterie." in r["prospect"] and "Elle confirme les" not in r["prospect"]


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


@pytest.mark.parametrize("regles, dit", [({}, True), ({"bat_garanti": 150}, True), ({"bat_garanti": 150, "bat_garanti_duree": 15}, False), ({"bat_fixe": 0}, False)])
def test_le_prix_fixe_ne_se_dit_que_s_il_change_un_montant(regles, dit):
    """Une offre sur toute l'étude : il répétait les trois montants écrits juste au-dessus."""
    t = lus(regles=regles)["bp"]
    assert ("Si les voisins paient un prix fixe" in t) == dit == ("vende leurs décalages" in t)


def test_le_marche_normal_sort_de_la_fourchette():
    assert "Ton marché normal sort de la fourchette prudent à optimiste." in lus(regles={"bat_baisse": 0, "bat_plancher": 120})["parametres"]


class Relecture(HTMLParser):
    """Lit la page comme un navigateur : ce qui s'affiche, les balises et les attributs."""
    def __init__(self, h):
        super().__init__()
        self.textes, self.balises, self.attributs = [], set(), []
        self.feed(h)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.balises.add(tag)
        self.attributs += attrs

    def handle_data(self, data):
        self.textes.append(data)


def piege(x):
    """Un nom qui ouvrirait une balise dans un texte, ou un attribut entre guillemets."""
    return f'{x}" data-mal="1"><x-mal> & fils'


def test_tout_ce_qui_arrive_en_texte_est_echappe():
    """Chaque voisin, chaque producteur, la centrale qui a déjà prévu une batterie, les clés, l'adresse de la page et les textes de config.toml."""
    demander, cle = {"plancher": {"origine": "lauréat"}}, piege("k")
    centrale = {"id": "c1", "producteurs": [CENTRALE, CENTRALE | {"id": "c2", "kw": 300}, ACHAT | {"id": "c3"}, CENTRALE | demander | {"id": "c4"}, CENTRALE | {"id": "c5", "kw": 80}]}
    fixe = {"signe": {"sorte": "fixe"}}
    l = [A | {"etat": "recruter"} | fixe, B, voisin("d", 130, courbe={"kwh_an": 1}), voisin("f", 120, etat="optimum"), voisin(cle, 110), C, *PETITS]
    cfg = {"repere": CFG["repere"] | {"source": piege("repère")}, "marche": [[piege("mois"), 100]], "marche_source": piege("marché"), "reglages": [r | {"nom": piege("nom " + r["cle"]), "source": piege("source " + r["cle"])} | ({"mesure": piege("mesure")} if "mesure" in r else {}) for r in CFG["reglages"]]}
    o = {"centrale": centrale, "voisins": l, "cfg": cfg, "noms": {x: piege(x.upper()) for x in ("c1", "c2", "c3", "c4", "c5", "a", "b", "c", "d", "f", "p0", "p2")}, "pris": {"f": piege("c9")}, "tailles": {"c1": 100, "c2": 300, "c5": 100, "p2": 150, "d": 120},
         "aussi": {"a": 2}, "energie": {"gardes": GARDES | {"batteries": 3}, "tous": TOUS, "annee": 2025}}
    pages = ecrans(**o, v={"tout": True, "ouvert": True, "id": piege("id"), "portee": piege("id")})
    for k, h in pages.items():
        r = Relecture(h)
        lu = "".join(r.textes)
        assert "x-mal" not in r.balises and "data-mal" not in {x for x, _ in r.attributs}, k
        assert not re.search("&(amp|lt|gt|quot);", lu + "".join(y or "" for _, y in r.attributs)), k      # échappé deux fois
        t = re.sub(r"[ \u00a0\u202f]+", " ", lu)
        noms = {"analyse": ("repère",), "prospect": ("C1", "C5", "A", "B", "D", "F", "C", "P0", "P2", "Centrale c9"), "bp": ("C1", "C2", "A", "B", "D", "mois", "marché", "mesure"),
                "parametres": ("C1", "C2", "A", "B", "D", "F", "C5", "P2", *("nom " + x["cle"] for x in CFG["reglages"] if x["cle"] != "bat_groupe"), *("source " + x["cle"] for x in CFG["reglages"]))}[k]
        assert manquants(t, *map(piege, noms)) == [], k
    t = re.sub(r"[ \u00a0\u202f]+", " ", "".join(Relecture(pages["analyse"]).textes))
    assert manquants(t, f"C'est le cas de {piege('C1')}, {piege('C2')} et {piege('C5')}, d'après", f"C'est le cas de {piege('C3')}, d'après", f"Contrat de {piege('C4')} à demander au producteur") == []
    t = re.sub(r"[ \u00a0\u202f]+", " ", "".join(Relecture(pages["bp"]).textes))
    assert manquants(t, f"Si {piege('B')} et {piege('D')} paient un prix fixe", f"de {piege('C1')}, ", f"{piege('B')} et {piege('D')} n'y sont pas.") == []
    assert ("data-hote", cle) in Relecture(pages["parametres"]).attributs and ("data-v", piege("id")) in Relecture(pages["parametres"]).attributs
    tailles = Relecture(ecrans(centrale=ACHAT, voisins=[voisin(cle, 110)])["prospect"])      # le lien vers le premier curseur
    assert "x-mal" not in tailles.balises and "data-mal" not in dict(tailles.attributs) and ("data-z", "bat-h-" + cle) in tailles.attributs
    seul = ecrans(**o | {"centrale": ACHAT | {"id": "c3"}, "voisins": [C], "tailles": {"c": 150}})["analyse"]      # personne n'est retenu : le seul endroit où le nom se lit
    assert "x-mal" not in Relecture(seul).balises and piege("C") + " : retiré" in re.sub("[\u00a0\u202f]", " ", "".join(Relecture(seul).textes))
    hors = ecrans(**o | {"centrale": ACHAT | {"id": "c3"}, "voisins": [A | {"etat": "refus"}], "tailles": {}})["analyse"]
    assert "x-mal" not in Relecture(hors).balises and piege("A") + " est assez gros, mais il refuse." in "".join(Relecture(hors).textes)


def test_aucun_hote():
    r = ecrans(centrale=ACHAT | {"kw": 60}, voisins=[C, *PETITS])
    assert "Aucun site assez gros pour une batterie." in texte(r["analyse"]) and "Aucun voisin" not in texte(r["analyse"]) and "contrat" not in texte(r["analyse"]) and r["analyse"].count('class="pan"') == 1
    assert [r[k] for k in ("prospect", "bp", "parametres")] == ["", "", ""]
    t = lus(centrale=ACHAT, voisins=[C], tailles={"c": 150})["analyse"]
    assert "Voisin C : retiré, il ne consomme plus 100 kW 90 % du temps." in t      # seul endroit où le dire


def test_aucun_hote_a_cause_du_contrat():
    """La centrale est assez grosse, c'est son contrat qui bloque : on ne dit pas qu'aucun site ne l'est."""
    ecarte, attente = "À la centrale, en obligation d'achat d'après un contrat supposé, à confirmer : charge au solaire seulement, donc hors du groupe.", "Contrat à demander au producteur avant d'y poser une batterie."
    demander, petite = CENTRALE | {"plancher": {"origine": "lauréat"}}, CENTRALE | {"id": "c2", "kw": 60}
    for centrale, raison, autre in ((ACHAT, ecarte, attente), (demander, attente, ecarte), ({"id": "c1", "producteurs": [petite, ACHAT]}, ecarte, attente)):
        r = ecrans(centrale=centrale, voisins=[C, *PETITS])
        t = texte(r["analyse"])
        assert "Aucun voisin assez gros pour une batterie." in t and "Aucun site" not in t and raison in t and autre not in t
        assert t.index("Aucun voisin") < t.index(raison) and r["analyse"].count('class="pan"') == 1 and [r[k] for k in ("prospect", "bp", "parametres")] == ["", "", ""]


DIT = {"refus": "est assez gros, mais il refuse.", "retire": "est assez gros, mais tu l'as retiré du calcul.", "loin": "est assez gros, mais il est hors du cercle.", "ailleurs": "est assez gros, mais il est d'accord avec une autre centrale."}


@pytest.mark.parametrize("etat", DIT)
def test_le_seul_voisin_assez_gros_est_hors_du_calcul(etat):
    """Il consomme assez : dire « aucun voisin assez gros » serait faux. L'écran donne la vraie raison, dans Analyse, et dans Prospect quand la centrale est seule."""
    l = [A | {"etat": etat}, C, *PETITS]
    for centrale, raison in ((ACHAT, "À la centrale, en obligation d'achat"), (ACHAT | {"kw": 60}, "")):
        r = ecrans(centrale=centrale, voisins=l)
        t = texte(r["analyse"])
        assert manquants(t, "Aucun site disponible pour une batterie.", f"Voisin A {DIT[etat]}", raison) == [] and "assez gros pour une batterie" not in t and "Voisin C" not in t
        assert r["analyse"].count('class="pan"') == 1 and [r[k] for k in ("prospect", "bp", "parametres")] == ["", "", ""]
    r = lus(voisins=l)
    assert "Aucun voisin sur 16" in r["prospect"] and f"Voisin A {DIT[etat]}" in r["prospect"] and "assez gros, mais" not in r["analyse"]
    assert "assez gros, mais" not in lus(voisins=[*l, B])["prospect"]      # il en reste un : rien de faux à corriger


def test_plusieurs_voisins_hors_du_calcul():
    t = lus(centrale=ACHAT, voisins=[A | {"etat": "refus"}, B | {"etat": "refus"}, voisin("d", 130, etat="retire"), voisin("f", 120, etat="retire"), voisin("g", 110, etat="ailleurs")])["analyse"]
    assert manquants(t, "Voisin A et Voisin B sont assez gros, mais ils refusent.", "Voisin D et Voisin F sont assez gros, mais tu les as retirés du calcul.", f"Voisin G {DIT['ailleurs']}") == []
    t = lus(centrale=ACHAT, voisins=[voisin(k, 130, etat=e) for k, e in (("d", "loin"), ("f", "loin"), ("g", "ailleurs"), ("h", "ailleurs"))])["analyse"]
    assert manquants(t, "Voisin D et Voisin F sont assez gros, mais ils sont hors du cercle.", "Voisin G et Voisin H sont assez gros, mais ils sont d'accord avec d'autres centrales.") == []


def test_tout_retire():
    r = ecrans(tailles={"c1": 0, "a": 0, "b": 0}, energie=None)
    for k in ("analyse", "prospect", "parametres"):
        assert "Aucune batterie choisie." in texte(r[k]), k
    assert 'data-z="bat-h-c1"' in r["analyse"] and 'data-z="bat-h-c1"' in r["prospect"] and r["parametres"].count('data-bat="h"') == 3 and r["bp"] == ""
    assert "Où la règle le permet" in r["analyse"] and not re.search(r"\b0 €(?!/kW)", texte(r["parametres"])) and "À demander" not in r["prospect"]
    assert "Possibles" in texte(r["prospect"]) and "Possibles aussi" not in r["prospect"]      # personne d'autre n'est retenu


def test_part_rien():
    h = ecrans(cfg=ANCIEN)
    for k in ("bp", "parametres"):
        assert h[k].count('<dd class="nb neg">Rien</dd>') == 2 and '<dd class="nb pos">21,5\u00a0%</dd>' in h[k]
    etude = appeler("return v.etude;") | {"part": [None, 0, 3], "part_deux": [None, None, 4]}
    r = lus(etude=etude)
    assert "0 %" not in r["bp"].split("\n") and "un achat groupé : rien, rien et 4 %." in r["bp"]


PAS, JUSTE = "il n'atteint pas 8 %, même sans rien laisser.", "il atteint 8 % seulement s'il ne laisse rien."


@pytest.mark.parametrize("part, dit", [
    ([1, 2, 3], ""), ([None, None, 3], f"« Rien » : {PAS} "), ([0, 5, 9], f"« Rien » : {JUSTE} "), ([0, 0, 0], f"« Rien » : {JUSTE} "),
    ([None, 0, 3], f"« Rien » en prudent : {PAS} « Rien » en normal : {JUSTE} "), ([None, None, 0], f"« Rien » en prudent et normal : {PAS} « Rien » en optimiste : {JUSTE} ")])
def test_ce_que_rien_veut_dire(part, dit):
    """null : il n'y arrive jamais. 0 : il y arrive, mais seulement s'il ne laisse rien. Les deux à la fois : on dit dans quel cas, sinon les deux phrases se contredisent."""
    t = lus(etude=appeler("return v.etude;") | {"part": part})["bp"]
    assert f"La plus grande part qui lui laisse 8 % par an. {dit}Avec 126 k€ garantis" in t


def test_rien_au_rendement_de_six_pour_cent():
    """Groupe de référence, achat groupé : [null, 0, 33,5]."""
    regles = {"bat_rendement": 6, "bat_groupe": 1}
    assert appeler("return v.etude.part;", regles=regles, cfg=ANCIEN) == [None, 0, 33.5]
    h = ecrans(regles=regles, cfg=ANCIEN)["bp"]
    assert listes(h)["Combien peut-il laisser aux hôtes ?"] == [("Prudent", "Rien"), ("Normal", "Rien"), ("Optimiste", "33,5 %", "des recettes")]
    assert "« Rien » en prudent : il n'atteint pas 6 %, même sans rien laisser. « Rien » en normal : il atteint 6 % seulement s'il ne laisse rien." in texte(h)


@pytest.mark.parametrize("ans, fourchette, suite", [(7, "2 400 € par an en moyenne sur 15 ans, en normal : plus au début, moins à la fin. De 2 200 à 2 800 € selon le marché.", True), (14, "3 600 € par an en moyenne sur 15 ans, en normal : plus au début, moins à la fin.", True),
                                                  (15, "3 800 € par an en moyenne sur 15 ans, en normal.", False)])
def test_une_offre_sur_toute_la_duree(ans, fourchette, suite):
    """150 pendant les 15 ans étudiés : plus de marché, donc ni fourchette ni « ensuite ». Pendant 14, un an de marché ne change pas le montant affiché."""
    r = lus(regles={"bat_garanti": 150, "bat_garanti_duree": ans}, cfg=ANCIEN)
    assert ("Ensuite le marché baisse" in r["bp"], "Ensuite" in r["bp"], "si le marché suit ensuite le scénario prudent : au moins 56 k€ par MW." in r["bp"]) == (suite, suite, suite) and f"Garantie pendant {ans} ans." in r["bp"]
    assert f"\n{fourchette} Il ne paie rien.\n" in r["prospect"]
    # plus de marché : il n'est plus instable pour ce groupe, et rien n'est calculé « en prudent ». La règle, elle, reste provisoire.
    assert ["marché instable" in r[k].lower() for k in ONGLETS] == [suite] * 4 and all("règle provisoire" in r[k].lower() for k in ONGLETS)
    assert [("calculée en prudent" in r["analyse"]), ("calculée en prudent" in r["parametres"]), ("l'offre en prudent" in r["bp"])] == [suite] * 3 and ("garantis pendant 15 ans suffisent. Avec" in r["bp"]) == (not suite)


@pytest.mark.parametrize("regles, dit", [({}, " : au moins 56 k€ par MW, plus l'inflation"), ({"bat_inflation": 0}, " : au moins 56 k€ par MW"), ({"bat_depart": 40}, " : au moins 40 k€ par MW, plus l'inflation"), ({"bat_depart": 40, "bat_plancher": 100}, " : au moins 40 k€ par MW, plus l'inflation"), ({"bat_depart": 0}, "")])
def test_la_condition_d_une_offre_suit_le_marche_prudent(regles, dit):
    """Un marché qui part sous le plancher ne descend jamais plus bas que son départ. Le plancher réglé à la main ne vaut qu'en normal."""
    t = lus(regles=regles)["bp"]
    assert re.search(rf"garantis pendant 7 ans suffisent si le marché suit ensuite le scénario prudent{dit}\.", t), t


def test_ce_que_dit_l_avis():
    """Sans mesure dans les réglages, on ne la cite pas. Un essai seul n'est pas « aussi » un essai."""
    reglages = [{k: y for k, y in x.items() if k != "mesure"} for x in CFG["reglages"]]
    assert "Marché instable, règle provisoire. La réserve par batterie est ouverte" in lus(cfg={"reglages": reglages})["analyse"]
    tard = {"certificats_fin": "2050-01-01"}
    assert "de 2025 à 2026 hors inflation. Réunir une centrale et des voisins est un essai de RTE." in lus(cfg=tard)["analyse"]
    r = lus(cfg=tard, **SEULE)
    assert "Marché instable. La réserve a baissé" in r["analyse"] and "règle provisoire" not in "".join(r.values()).lower() and "estimé. Marché instable.\n" in r["bp"]
    sans_doute = lus(cfg=tard, regles={"bat_garanti": 150, "bat_garanti_duree": 15}, **SEULE)      # ni marché, ni essai : plus rien à dire
    assert not re.search("instable|provisoire", "".join(sans_doute.values())) and "estimé.\n" in sans_doute["bp"]


@pytest.mark.parametrize("regles, dit", [
    ({}, "La réserve baisse de 28 % par an, comme de 2025 à 2026 hors inflation, jusqu'au plancher de 72"), ({"bat_baisse": 0}, "La réserve ne baisse pas. Plancher de 72"),
    ({"bat_depart": 72}, "Le marché reste au plancher de 72"), ({"bat_depart": 72, "bat_baisse": 0}, "Le marché reste au plancher de 72"),
    ({"bat_depart": 60}, "Le marché part de 60, sous le plancher, et remonte vers 72"), ({"bat_depart": 60, "bat_baisse": 0}, "Le marché reste à 60, sous le plancher de 72")])
def test_ce_que_fait_le_marche(regles, dit):
    """Un prix de départ au plancher ou dessous ne baisse pas jusqu'à lui."""
    h = ecrans(regles=regles, cfg=ANCIEN)["bp"]
    t, valeurs = texte(h), [int(x[1]) for x in listes(h)["Ce que le marché paierait, en normal"]]
    assert f"{dit} : revente jour et nuit, plus la prime de capacité." in t and t.count("La réserve baisse") == ("baisse de" in dit)
    assert (valeurs[0] > valeurs[-1], valeurs[0] < valeurs[-1]) == ("baisse de" in dit, "remonte" in dit)


@pytest.mark.parametrize("mesure, dit", [("de 2026 à 2027", "31 % par an, comme de 2026 à 2027, jusqu'au"), (None, "31 % par an, jusqu'au")])
def test_la_periode_mesuree_vient_des_reglages(mesure, dit):
    """Écrite à côté de la baisse : les deux changent ensemble. Des données préparées avant elle n'en disent rien."""
    reglages = [x if x["cle"] != "bat_baisse" else {k: y for k, y in x.items() if k != "mesure"} | {"normal": 31} | ({"mesure": mesure} if mesure else {}) for x in CFG["reglages"]]
    t = lus(cfg={"reglages": reglages})["bp"]
    assert f"La réserve baisse de {dit} plancher de 72" in t and "2025 à 2026" not in t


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
    assert "offre à demander, calculée en prudent : aucun prix ne suffit." in r["parametres"]
    t = lus(etude=etude | {"offre_groupe": 130, "prix_max": 251})["bp"]
    assert "En prudent, aucune offre garantie ne suffit. Avec un achat groupé, 130 garantis pendant 7 ans suffisent si le marché suit ensuite le scénario prudent : au moins 56 k€ par MW, plus l'inflation. Autre voie, sans garantie, si le marché suit le scénario normal : acheter à 251 €/kWh" in t and "Aucun prix ne suffit" not in t
    assert "Sans garantie, si le marché suit le scénario normal, un achat jusqu'à 400 €/kWh suffit : c'est 328 en moyenne ici." in lus(etude=etude | {"prix_max": 400})["bp"]
    r = lus(etude=etude | {"necessaire": {"rembourser": None, "viser": None}})
    assert "Ligne orange" not in r["bp"] and "Ce que le marché paierait" in r["bp"]


def test_le_resultat_de_l_investisseur_reste_seul_en_haut():
    """La carte figée le nomme et tient en trois chiffres ; le reste défile dessous."""
    for o in ({}, {"tailles": {"c1": 0, "a": 0, "b": 0}, "energie": None}):
        h = appeler("return V.resultat(v);", **o)
        figee, *reste = re.split(r'(?=<div class="pan)', h)[1:]
        assert figee.startswith('<div class="pan bat-fige"><h3>L\'investisseur') and h.count("bat-fige") == 1 and f'<div id="bat-resultat">{h}</div>' in ecrans(**o)["parametres"]
        if not o:
            assert listes(figee) == {"L'investisseur, par an": SCENARIOS} and '<p' not in figee and "avis" not in figee and len(reste) == 1
            assert "Solde par an pour l'investisseur, sur 15 ans, achat compris, part des hôtes payée, inflation comprise." in texte(reste[0])
        else:
            assert reste == [] and "Aucune batterie choisie." in texte(figee)
    css = (APP / "index.html").read_text()
    assert ".bat .bat-fige{position:sticky;top:0;" in css and "#bat-resultat{display:contents}" in css
    assert re.search(r"#bat-corps:has\(\.bat-fige\) :is\(input,button\)\{scroll-margin-top:170px\}", css)      # au clavier, un champ de la batterie s'arrête sous la carte, avec son nom


def test_sans_reglages_de_batterie():
    assert appeler("return ['analyse', 'prospect', 'bp', 'parametres'].map(k => V[k]({ cfg: null }));") == [""] * 4


def test_la_zone_donne_ses_reglages_a_la_fiche():
    """Rien ne reste de la zone d'avant : des données pas encore refaites effacent les réglages."""
    installer = (APP / "app.js").read_text().split("\nfunction installer(", 1)[1].split("\n}\n", 1)[0]
    assert "app.batterie = Batterie.reglages(p.batterie);" in installer


def test_un_projet_qui_n_a_que_des_tailles_peut_les_effacer():
    """Le bouton vivait dans « Estimation de départ », que seules les corrections montrent."""
    code = (APP / "fiche.js").read_text()
    bloc = code.split("\nfunction direDepart(", 1)[1].split("\n}\n", 1)[0]
    alui = re.search(r"const aLui = .*", code).group(0)
    r = appeler(f"""{alui} function direDepart({bloc}\n}}
      const vide = {{ choix: {{}}, prix: {{}}, bp: {{}} }}, p = {{ ...vide, tailles: {{ a: 0 }} }}; return [[{{ corrige: false }}, p], [{{ corrige: false }}, vide], [{{ corrige: false }}, null], [{{ corrige: true }}, p], [{{ corrige: true }}, vide], [{{ corrige: true, a_effacer: true }}, null], [{{ corrige: true }}, null]].map(([x, p]) => direDepart(x, p, "Estimation"));""")
    effacer, revenir = ("Effacer les choix du projet" in h for h in r), ["Revenir au départ" in h for h in r]
    assert list(effacer) == [True, False, False, True, False, False, False] and revenir == [False] * 5 + [True, False]
    assert ["Estimation" in h for h in r] == [False] * 3 + [True] * 4 and r[1] == r[2] == "" and r[0].startswith('<p class="depart"><span>Ce projet a ses propres choix.</span>')
    # et le verdict le montre, même sans aucune correction
    verdict = code.split("\nfunction verdict(", 1)[1].split("\n}\n", 1)[0]
    r = appeler(f"""{alui} function direDepart({bloc}\n}}
      const e = {{ depart: {{ total_kwh: 0, euros: {{}} }}, hors: [], prix_donnes: {{}}, corrige: false, verdict: "non" }}, A = R("affinage"), c = {{ id: "c1" }}, app = {{ affinage: () => null, leProjet: la => la === c && {{ choix: {{}}, prix: {{}}, bp: {{}}, tailles: {{ a: 0 }} }} }};
      const decision = () => ({{ lignes: [], cas: "contrat" }}), versGarde = () => ({{}}), resserrer = () => "", Calculs = {{ connu: () => false }}, Decision = {{ html: () => "" }}; function verdict({verdict}\n}} return verdict();""")
    assert "Effacer les choix du projet" in r


# ---------- L'en-tête, la carte de la fiche solaire et l'accueil ----------

TITRE = "return [V.titre({ ...v, sujet: 'Lac' }), V.titre({ ...v, sujet: '', zone: true })].map(l => l.map(t => t.replace(/[\\u00a0\\u202f]/g, ' ')));"


@pytest.mark.parametrize("tailles, sien, zone", [
    ({}, ["Batterie commune, 3 sites", "Lac, 1 400 kW"], "Voisin C1, Voisin A et Voisin B, 1 400 kW"),
    ({"c1": 0, "b": 0}, ["Batterie, un site", "Lac, 250 kW"], "Voisin A, 250 kW"),
    ({"c1": 0, "a": 0, "b": 0}, ["Batterie", "Lac, aucune batterie choisie"], "Ton groupe de sites")])
def test_l_en_tete_dit_combien_de_sites_et_lesquels(tailles, sien, zone):
    assert appeler(TITRE, tailles=tailles) == [sien, [sien[0], zone]]


def test_l_en_tete_ne_nomme_que_deux_sites_d_un_grand_groupe():
    l = [voisin(x, 300 - i) for i, x in enumerate("defgh")]
    assert appeler(TITRE, voisins=l, tailles={x: 250 for x in "defgh"} | {"c1": 0})[1] == ["Batterie commune, 5 sites", "Voisin D, Voisin E et trois autres, 1 250 kW"]


@pytest.mark.parametrize("o, lu, bouton", [
    ({}, ["1 400 kW possibles ici, sur la ligne du solaire et chez deux voisins.", "En normal, 0 % par an pour l'investisseur. Il faudrait 8 %. Estimé : marché instable, règle provisoire."], True),
    ({"tailles": {"c1": 0, "b": 0}}, ["250 kW possibles ici, chez un voisin.", "En normal, 0,1 % par an pour l'investisseur. Il faudrait 8 %. Estimé : marché instable, règle provisoire."], True),
    ({"tailles": {"c1": 0, "a": 0, "b": 0}}, ["Aucune batterie choisie."], True),
    ({"centrale": ACHAT, "voisins": PETITS}, None, False),
    ({"centrale": ACHAT, "voisins": PETITS, "v": {"ecrits": True}}, None, True)])
def test_la_carte_de_la_fiche_solaire(o, lu, bouton):
    """Une ligne et un chemin. Sans aucun hôte ni rien d'écrit, le bouton ne mènerait qu'à un écran vide."""
    h = appeler("return V.carte({ ...v, court: B.bref(v.groupe, v.hyp, v.cfg) });", **o)
    lignes = [x for x in texte(h).split("\n") if x]
    assert lignes[0] == "Et une batterie ?" and (lignes[1:1 + len(lu)] == lu if lu else lignes[1].startswith("Aucun ")) and ("Ouvrir la batterie" in h) == bouton


ACCUEIL = """const z = B.zone({ voisins: o.voisins, centrales: o.centrales || [], moteur: { talon: x => x.kw }, cfg: CFG, annee: 2028, tailles: o.tailles || {}, pris: o.pris || {}, lignes: o.raccordes || {} }), l = B.classer(z.possibles, v.hyp, CFG), s = l.filter(x => !x.centrale);
  return V.accueil({ ...v, sites: s, centrales: l.filter(x => x.centrale), exclues: z.exclus.filter(x => x.centrale), revoir: z.exclus.filter(x => x.ecrite !== null || x.refus === "ligne"), a_part: !!o.a_part, compte: o.compte || B.compter(s, v.hyp), seuls: o.seuls ?? 0, filtre: o.filtre || "tous", tout: !!o.tout, toutes: false, lieu: () => "Lagnieu" });"""


@pytest.mark.parametrize("compte, n, phrase", [
    ({"atteignent": 0, "positifs": 0}, 3, "Aucun site n'atteint 8 % en normal. Aucun sur 3 ne finit au-dessus de zéro."),
    ({"atteignent": 1, "positifs": 1}, 3, "Un site atteint 8 % en normal. 1 sur 3 finit au-dessus de zéro."),
    ({"atteignent": 2, "positifs": 3}, 3, "2 sites atteignent 8 % en normal. 3 sur 3 finissent au-dessus de zéro."),
    (None, 0, "Aucun consommateur ne prend 100 kW 90 % du temps.")])
def test_la_phrase_de_l_accueil(compte, n, phrase):
    t = texte(appeler(ACCUEIL, voisins=[voisin(f"x{i}", 300 + i) for i in range(n)], compte=compte))
    assert phrase in t and ("Consommateurs assez gros" in t) == (n > 0) and "Centrales possibles" not in t


def test_un_site_coche_reste_visible_plus_bas_dans_la_liste():
    """Dix d'abord, du meilleur au moins bon, et ceux que Florent a choisis : sinon on ne pourrait plus les décocher."""
    l = [voisin(f"x{i:02}", 400 - i) for i in range(14)]
    h = appeler(ACCUEIL, voisins=l, tailles={"x12": 100})
    vus = re.findall(r'data-site="(\w+)"[^>]*?( checked)?>', h)
    assert len(vus) == 11 and [x for x, c in vus if c] == ["x12"] and "Voir les 3 autres" in texte(h) and 'aria-expanded="false"' in h
    assert len(re.findall("data-site=", appeler(ACCUEIL, voisins=l, tout=True))) == 14
    assert "Voir le dernier" in texte(appeler(ACCUEIL, voisins=l[:11]))


def test_l_accueil_dit_pourquoi_une_centrale_ne_peut_pas():
    centrales = [CENTRALE, ACHAT | {"id": "c2"}, CENTRALE | {"id": "c3", "kw": 240}, CENTRALE | {"id": "c4", "kw": 36}]
    t = texte(appeler(ACCUEIL, centrales=centrales, pris={"c1": "c9"}))
    assert "Les autres ne peuvent pas : 1 sans place en basse tension, 1 trop petite et 1 en obligation d'achat." in t and "Une batterie y est déjà prévue, dans un projet pour Centrale c9." in t


def test_l_accueil_garde_ceux_qui_ne_tiennent_plus():
    """Sans cela, un site choisi devenu impossible ne se décoche plus, et un raccordement mal tapé fait disparaître un site pour de bon."""
    h = appeler(ACCUEIL, voisins=[voisin("a", 300), voisin("b", 300), voisin("c", 60), voisin("d", 60)], centrales=[ACHAT | {"id": "c2"}], tailles={"b": 150, "c": 100, "c2": 500}, raccordes={"a": 310, "b": 310})
    t = texte(h.split("Centrales possibles")[0])
    assert re.search(r"À revoir\s+4", t) and "Voisin A : avec sa consommation, elle dépasserait son raccordement de 310 kW." in t and "Voisin D" not in t
    for mot in ("Avec sa consommation, elle dépasserait son raccordement de 310 kW.", "Il ne consomme plus 100 kW 90 % du temps.", "En obligation d'achat, la batterie se chargerait au solaire seulement."):
        assert mot in t, mot
    assert sorted(re.findall(r'data-site="(\w+)"[^>]*? checked>', h)) == ["b", "c", "c2"] and re.findall(r'data-act="bat-ligne" data-v="(\w+)"', h) == ["a", "b"]
    assert "À revoir" not in appeler(ACCUEIL, voisins=[voisin("a", 300), voisin("d", 60)])


def test_l_accueil_dit_une_taille_a_zero_et_des_reglages_a_part():
    h = appeler(ACCUEIL, voisins=[voisin("a", 300)], tailles={"a": 0}, a_part=True)
    assert "Dans ton groupe, taille à 0 : pas de batterie ici." in texte(h) and re.search(r'data-site="a"[^>]*? checked>', h) and "ils comptent dans la barre, pas dans cette liste" in texte(h)
    assert "ils comptent dans la barre" not in texte(appeler(ACCUEIL, voisins=[voisin("a", 300)]))


@pytest.mark.parametrize("court, n, ecrits, lu", [
    ({"kw": 2000, "tri": 5.2, "retour": 2037}, 2, 2, ["Groupe de 2 sites, 2 000 kW", "5,2 % par an en normal, estimé", "Ouvrir"]),
    ({"kw": 150, "tri": None, "retour": None}, 1, 1, ["Un site, 150 kW", "Jamais remboursée en normal, estimé", "Ouvrir"]),
    (None, 0, 1, ["Ton groupe, aucune batterie", "Un site choisi, à revoir", "Ouvrir"]), (None, 0, 3, ["Ton groupe, aucune batterie", "3 sites choisis, à revoir", "Ouvrir"]), (None, 0, 0, [])])
def test_la_barre_du_groupe(court, n, ecrits, lu):
    h = appeler(f"return V.barre(v, {json.dumps({'court': court, 'n': n, 'ecrits': ecrits})});")
    assert [x for x in texte(h).split("\n") if x] == lu
