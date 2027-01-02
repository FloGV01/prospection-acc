"""Les graphiques des analyses : dessinés avec les chiffres de l'app, jamais avec ceux de Claude."""
import json
import re
import subprocess

from prospection import config

SCHEMAS = config.RACINE / "app" / "schemas.js"


def js(expression, **v):
    r = subprocess.run(["node", "-e", f"const S = require({json.dumps(str(SCHEMAS))}), v = {json.dumps(v)}; process.stdout.write({expression})"],
                       capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return r.stdout


def largeurs(html):
    return [float(x) for x in re.findall(r"width:([\d.]+)%", html)]


def test_barres_a_la_meme_echelle():
    h = js("S.barres(v.l)", l=[{"nom": "A", "kwh": 50_000, "avant": 100_000, "gain": 1000}, {"nom": "B", "kwh": 25_000, "avant": 25_000, "gain": -500}])
    assert largeurs(h) == [100, 50, 25, 25] and "50 MWh" in h and "−500 €" in h


def test_origine_dite_sur_chaque_graphique():
    h = js("S.barres(v.b) + S.escalier(v.r, 100) + S.liens(v.d)", b=[{"nom": "A", "kwh": 1, "origine": "Production estimée"}],
           r=[{"nom": "V", "ajout_kwh": 60, "cumul_kwh": 60, "origine": "estimé"}], d=[{"nom": "W", "kwh": 5000, "origine": "mesuré", "a": None, "centrales": [{"id": "p", "nom": "P"}]}])
    assert "Production estimée" in h and "Besoin estimé" in h and "5 MWh</span>, mesuré" in h


def test_escalier_part_de_la_marche_d_avant():
    r = [{"nom": n, "ajout_kwh": a, "cumul_kwh": c} for n, a, c in (("A", 60, 60), ("B", 30, 90), ("C", 10, 100))]
    h = js("S.escalier(v.r, 100, 2)", r=r)
    assert re.findall(r"left:([\d.]+)%", h)[:3] == ["0", "60", "90"] and "Un autre voisin" in h


def test_liens_epais_pour_la_centrale_retenue():
    h = js("S.liens(v.d)", d=[{"nom": "V", "kwh": 1000, "a": "p", "centrales": [{"id": "p", "nom": "P"}, {"id": "q", "nom": "Q"}]},
                              {"nom": "W", "kwh": 500, "a": None, "centrales": [{"id": "q", "nom": "Q"}]}])
    assert h.count("<path") == 3 and h.count('class="pris"') == 1 and "Sans place" in h


def test_avant_apres():
    h = js("S.avantApres(v.s)", s={"avant": {"kwh": 100_000, "gain": 900}, "apres": {"kwh": 50_000, "gain": -100}})
    assert largeurs(h) == [100, 50] and "Avant" in h and "Après" in h


def test_noms_echappes_et_zeros_sans_nan():
    x = "<img src=x onerror=alert(1)>"
    h = js("S.barres(v.l) + S.escalier(v.r, 0, 5) + S.liens(v.d) + S.avantApres(v.s) + S.barres([]) + S.liens([])",
           l=[{"nom": x, "kwh": 0, "avant": 0, "gain": 0, "note": x}], r=[{"nom": x, "ajout_kwh": 0, "cumul_kwh": 0}],
           d=[{"nom": x, "kwh": 0, "a": None, "centrales": [{"id": "p", "nom": x}]}], s={"avant": {"kwh": 0, "gain": 0}, "apres": {"kwh": 0, "gain": 0}})
    assert "<img" not in h and "NaN" not in h and "Infinity" not in h


def test_un_gain_arrondi_a_zero_reste_neutre():
    h = js("S.barres(v.l)", l=[{"nom": "A", "kwh": 1000, "gain": 30}])
    assert "0 €" in h and "pos" not in h and "neg" not in h


def test_la_consommation_disputee_peut_passer_a_la_ligne():
    h = js("S.liens(v.d)", d=[{"nom": "W", "kwh": 5000, "origine": "mesuré", "a": None, "centrales": [{"id": "p", "nom": "P"}]}])
    assert '<span class="cap"><span class="nb">5 MWh</span>, mesuré. Sans place</span>' in h


def test_tranches_de_la_facture():
    h = js("S.tranches(v.p, v.x)", p={"hpe": 0.75, "hce": 0.25}, x={"hpe": 90, "hce": 60})
    assert largeurs(h) == [75, 25] and "Pleines, été" in h and "75 %" in h and "90 €/MWh" in h
    assert js("S.tranches({ unique: 1 }, { unique: 100 })") == ""             # un seul prix : rien à comparer


# Le contrat probable (26/12/2026)

QUATRE = {"cle": "gros", "nom": "gros site, en haute tension", "prix": {"hph": 121, "hch": 81, "hpe": 67, "hce": 61}, "parts": {"hph": .2, "hch": .01, "hpe": .75, "hce": .04},
          "paye": [56, 83, 120], "taxe": [.5, 5.5, 26.35], "reduite": True, "public": False, "reglemente": False}
UN = QUATRE | {"cle": "petit", "nom": "petit site, 36 kVA au plus", "prix": {"unique": 91}, "parts": {"unique": 1}, "paye": [72, 91, 131], "reduite": False, "public": True, "reglemente": True}


def test_contrat_probable():
    h = js("S.contrat(v.c, 5.5)", c=QUATRE)
    assert "Contrat probable, estimé" in h and "Gros site, en haute tension" in h and "environ <b class=\"nb\">83 €/MWh</b>" in h
    assert largeurs(h) == [20, 1, 75, 4] and "56 €/MWh" in h and "120 €/MWh" in h
    assert "réduite" in h and "À lui demander" in h and "réglementé" not in h and "groupé" not in h


def test_contrat_probable_d_un_petit_site_public():
    h = js("S.contrat(v.c, 0)", c=UN)
    assert "g-barres" not in h and "aux heures de soleil" not in h.lower() and "réglementé" in h and "SIEA" in h and "Taxe" not in h
    assert "NaN" not in js("S.contrat(v.c, 0)", c=QUATRE | {"parts": None})
    assert largeurs(js("S.contrat(v.c, 0)", c=QUATRE | {"parts": {"hph": .33, "hch": .002, "hpe": .668, "hce": 0}})) == [33, 66.8]      # la nuit, pas de soleil : pas de ligne à 0 %


def test_contrat_connu_dit_son_epoque_et_ne_redemande_pas():
    h = js("S.contrat({ ...v.c, signe: 'bas' }, 0, { signature: '2025-06-01', fin: '2028-05-31' })", c=QUATRE)
    assert "s'il a signé en 2025" not in h and "marché était bas" in h and "Date de fin" not in h and "Date de signature" not in h and "Prix fixe ou indexé" in h
    assert "octobre 2026" in js("S.contrat({ ...v.c, signe: 'haut' }, 0, { signature: '2026-12-01' })", c=QUATRE)
    assert "À lui demander" not in js("S.contrat(v.c, 0, { signature: '2024-06-01', fin: '2028-05-31', sorte: 'fixe', minimum: false, raccord: 'moyen' })", c=QUATRE)
    assert "sa vraie courbe" in js("S.contrat(v.c, 0, {}, true)", c=QUATRE)


def test_un_contrat_en_mots():
    assert js("S.engagement(v.s)", s={"signature": "2025-06-01", "fin": "2028-05-31", "sorte": "indexe", "minimum": True}) == "Signé le 01/06/2025, jusqu'au 31/05/2028. Prix indexé. Volume minimum à acheter."
    assert js("S.engagement(v.s)", s={"fin": "2028-05-31", "minimum": False}) == "Jusqu'au 31/05/2028. Pas de volume minimum."


def test_la_vraie_puissance_est_dite():
    assert js("S.engagement(v.s)", s={"raccord": "haut", "souscrite": 1250, "sorte": "fixe"}).replace("\u202f", " ") == "Haute tension, 1 250 kW souscrits. Prix fixe."
    assert js("S.engagement(v.s)", s={"raccord": "moyen", "collective": True}) == "36 à 250 kVA. Enedis signale une autoconsommation collective, à vérifier avec lui."
    demande, connu = js("S.contrat(v.c, 0, {})", c=QUATRE), js("S.contrat(v.c, 0, { raccord: 'moyen', fin: '2020-01-01' })", c=QUATRE)
    assert "Puissance souscrite" in demande and "type confirmé" not in demande
    assert "Puissance souscrite" not in connu and "type confirmé" in connu and "Date de fin" in connu
    assert "Puissance souscrite" not in js("S.contrat({ ...v.c, foyers: true }, 0, {})", c=QUATRE)


def test_journees_a_l_echelle_du_voisin():
    """Une centrale de 900 kW à côté d'un voisin de 10 kW : on voit le voisin, et le dessin dit que la centrale sort du cadre."""
    h = js("S.journees(v.l, ['Lui', 'La centrale'])", l=[{"nom": "Été", "a": [10] * 96, "b": [0] * 40 + [900] * 20 + [0] * 36}, {"nom": "Hiver", "a": [5] * 96, "b": [0] * 96}])
    assert h.count("<svg") == 2 and "Été" in h and "Lui" in h and "NaN" not in h and "900 kW" in h and "sort du cadre" in h
    assert "sort du cadre" not in js("S.journees(v.l, ['Lui', 'La centrale'])", l=[{"nom": "Été", "a": [10] * 96, "b": [9] * 96}])


def test_un_contrat_termine_est_dit():
    assert js("S.engagement(v.s, '2026-12-26')", s={"signature": "2025-01-15", "fin": "2025-12-31"}) == "Signé le 15/01/2025, terminé le 31/12/2025. Son nouveau contrat est à demander."
    assert "Date de signature" in js("S.contrat(v.c, 0, v.s)", c=QUATRE, s={"signature": "2024-01-15", "fin": "2024-12-31", "sorte": "fixe", "minimum": False})


def test_annees_de_consommation():
    t = {"annees": [["2024", 200_000], ["2025", 90_000]], "ecart": -.55, "de": "2024", "a": "2024", "alerte": True}
    html = js("S.annees(v.t)", t=t)
    assert "2024" in html and "200 MWh" in html and "width:45%" in html and "−55 % par rapport à 2024" in html and "ce qui a changé" in html
    assert js("S.annees(null)") == "" and "Stable" in js("S.annees(v.t)", t=t | {"ecart": .001, "alerte": False})


def test_contrat_d_un_immeuble_parle_des_foyers():
    h = js("S.contrat(v.c, 0)", c=UN | {"reglemente": True, "foyers": True})
    assert "Tarif réglementé possible pour chaque foyer" in h and "10 salariés" not in h


def test_l_avancement_dit_chaque_part_en_mwh():
    h = js("S.avancement(v.a)", a={"total": 100_000, "accord": 40_000, "discussion": 20_000, "relancer": 0, "refus": 0, "reste": 40_000}).replace("\u202f", " ").replace("\u00a0", " ")
    t = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h))
    assert "D'accord 40 MWh" in t and "En discussion 20 MWh" in t and "À contacter 40 MWh" in t and "À relancer" not in t and largeurs(h) == [40, 20]


def test_l_avancement_sans_energie_ne_dessine_rien():
    assert js("S.avancement({ total: 0, accord: 0, discussion: 0, relancer: 0, refus: 0, reste: 0 })") == ""


def test_mesures_meme_echelle_et_perte_a_gauche_du_zero():
    h = js("S.mesures([{ nom: 'Oui', val: '+10', de: 10, a: 30 }, { nom: 'Non', val: '−10', de: -10 }])")
    assert largeurs(h) == [75, 25, 25] and h.count("left:25%") == 4 and h.count('class="perte"') == 1
    assert largeurs(js("S.mesures([{ nom: 'Part', val: '71 %', de: 71 }], 100)")) == [71]
    assert "<i" not in js("S.mesures([{ nom: 'Rien', val: '0', de: 0 }], 10)")


def test_le_repere():
    """Un trait à la valeur qu'il faut atteindre, sur chaque barre, et toujours dans l'échelle."""
    l = [{"nom": "A", "val": "200", "de": 200}, {"nom": "B", "val": "50", "de": 50}]
    temoin = ('<ul class="g-barres g-mesures"><li><span class="g-nom"><span>A</span></span><span class="g-val"><b class="nb">200</b></span><span class="g-piste"><i style="left:0%;width:100%"></i></span></li>'
              '<li><span class="g-nom"><span>B</span></span><span class="g-val"><b class="nb">50</b></span><span class="g-piste"><i style="left:0%;width:25%"></i></span></li></ul>')
    assert js("S.mesures(v.l)", l=l) == js("S.mesures(v.l, undefined, null)", l=l) == temoin
    h = js("S.mesures(v.l, undefined, 100)", l=l)
    assert h == temoin.replace("</i></span>", '</i><u class="repere" style="left:50%"></u></span>')
    haut = js("S.mesures(v.l, undefined, 400)", l=l)
    assert largeurs(haut) == [50, 12.5] and haut.count('class="repere" style="left:100%"') == 2
    assert js("S.mesures(v.l, 300, 400)", l=l) == haut and 'class="repere" style="left:25%"' in js("S.mesures(v.l, 400, 100)", l=l)
    perte = js("S.mesures(v.l, undefined, 100)", l=[{"nom": "A", "val": "x", "de": -100}, {"nom": "B", "val": "y", "de": 0}])
    assert perte.count('<u style="left:50%"></u>') == 2 and perte.count('class="repere" style="left:100%"') == 2 and largeurs(perte) == [50]
