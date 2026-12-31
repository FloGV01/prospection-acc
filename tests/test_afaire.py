"""« À faire maintenant » : au plus trois actions, une de chaque sorte, jamais deux fois la même centrale."""
import json
import subprocess

from prospection import config

FICHIER = config.RACINE / "app" / "afaire.js"


def js(centrales, rappels=(), questions=None):
    code = f"""const X = require({json.dumps(str(FICHIER))}), v = JSON.parse(require('fs').readFileSync(0));
    const l = X.choisir({{ rappels: v.r, centrales: v.c, suivie: c => !!c.suivie, ecartee: c => !!c.ecartee, contactee: c => !!c.contactee, question: c => v.q[c.id] || null, nom: c => 'N' + c.id, quand: () => 'en retard' }});
    process.stdout.write(JSON.stringify({{ l, html: X.html(l, {{ esc: t => String(t).replace(/</g, '&lt;'), detail: id => 'fiche ' + id }}) }}))"""
    r = subprocess.run(["node", "-e", code], input=json.dumps({"c": centrales, "r": list(rappels), "q": questions or {}}), capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def c(ident, verdict="interessant", **plus):
    return {"id": ident, "verdict": verdict} | plus


def test_une_de_chaque_sorte():
    r = js([c("1", suivie=True), c("2", suivie=True), c("3"), c("4")], [{"id": "c_1", "centrale": "1"}, {"id": "v_x", "centrale": "2", "qui": "X"}], {"1": "Q1 ?", "2": "Q2 ?"})
    assert [(x["sorte"], x["id"]) for x in r["l"]] == [("Rappeler", "1"), ("Demander", "2"), ("Regarder", "3")]
    assert "1 autre à rappeler" in r["html"] and 'data-vers="c_1"' in r["html"]


def test_premiere_ouverture_une_centrale_a_regarder():
    r = js([c("1", "creuser"), c("2", ecartee=True), c("3", contactee=True), c("4")])
    assert [(x["sorte"], x["id"]) for x in r["l"]] == [("Regarder", "4")] and "fiche 4" in r["html"]


def test_rappel_d_une_centrale_disparue_passe():
    assert js([c("1", "non")], [{"id": "v_x", "centrale": "9", "qui": "X"}]) == {"l": [], "html": ""}


def test_ni_non_ni_sans_question():
    assert js([c("1", "non", suivie=True), c("2", suivie=True)], (), {"1": "Q ?"})["l"] == []


def test_sans_centrale_interessante_on_regarde_la_meilleure_a_creuser():
    """L'accueil disait « Rien à faire » alors que 21 centrales étaient à creuser."""
    r = js([c("1", "non"), c("2", "creuser"), c("3", "creuser")])
    assert [(x["sorte"], x["id"]) for x in r["l"]] == [("Regarder", "2")]
    assert js([c("1", "creuser"), c("2")])["l"][0]["id"] == "2"


def test_une_centrale_en_projet_ouvre_son_projet():
    code = f"""const X = require({json.dumps(str(FICHIER))}), l = X.choisir({{ rappels: [], centrales: [{{ id: 'c1', verdict: 'creuser' }}], suivie: () => true, ecartee: () => false, contactee: () => false, question: () => 'Q ?', nom: () => 'N', quand: () => '', projet: id => id === 'c1' ? 'Pabc' : null }});
    process.stdout.write(X.html(l, {{ esc: String, detail: () => '' }}))"""
    assert 'data-id="c1" data-projet="Pabc"' in subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20).stdout


def test_un_projet_a_creuser_est_propose_meme_si_la_centrale_ne_l_est_pas():
    code = f"""const X = require({json.dumps(str(FICHIER))}), l = X.choisir({{ rappels: [], centrales: [{{ id: 'c1', verdict: 'non' }}, {{ id: 'c2', verdict: 'non' }}], suivie: () => true, ecartee: () => false, contactee: () => false, question: () => 'Q ?', nom: () => 'N', quand: () => '', projet: id => id === 'c2' ? 'P' : null }});
    process.stdout.write(l.map(x => x.id).join())"""
    assert subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=20).stdout == "c2"
