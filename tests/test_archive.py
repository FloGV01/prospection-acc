"""Ouvrir l'archive .zip envoyée par Enedis, sur l'appareil. Toutes les archives sont inventées ici."""
import base64
import io
import json
import struct
import subprocess
import zipfile

import pytest

from prospection import config

APP = config.RACINE / "app"


def archive(fichiers, methode=zipfile.ZIP_DEFLATED):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", methode) as z:
        for nom, contenu in fichiers:
            z.writestr(nom, contenu)
    return b.getvalue()


def js(expression, octets, **valeurs):
    code = (f"const A = require({json.dumps(str(APP / 'archive.js'))}); const v = JSON.parse(require('fs').readFileSync(0));"
            "const o = new Uint8Array(Buffer.from(v.o, 'base64'));"
            f"(async () => process.stdout.write(JSON.stringify(await ({expression}))))()")
    r = subprocess.run(["node", "-e", code], input=json.dumps(valeurs | {"o": base64.b64encode(octets).decode()}), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def ouvrir(octets, maximum=80_000_000):
    return js("A.ouvrir(o, v.max)", octets, max=maximum)


@pytest.mark.parametrize("methode", [zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED])
def test_une_archive_s_ouvre(methode):
    texte = '{"a":"é"}' * 5000
    assert ouvrir(archive([("R63.json", texte)], methode)) == {"textes": [texte]}


def test_un_fichier_simple_passe_tel_quel():
    assert ouvrir("Horodate;Valeur\né;1".encode()) == {"textes": ["Horodate;Valeur\né;1"]}


def test_les_accents_d_un_vieux_csv_sont_lus():
    assert ouvrir("Unité;1".encode("latin-1")) == {"textes": ["Unité;1"]}


def test_seuls_les_fichiers_de_donnees_sont_lus():
    r = ouvrir(archive([("dossier/", ""), ("dossier/a.csv", "A"), ("__MACOSX/._a.csv", "x"), (".cache.csv", "x"), ("lisez-moi.pdf", "x"), ("b.JSON", "B")]))
    assert r == {"textes": ["A", "B"]}


def test_les_refus_sont_expliques():
    assert "Excel" in ouvrir(archive([("[Content_Types].xml", "x"), ("xl/workbook.xml", "x")]))["refus"]
    assert "aucun fichier" in ouvrir(archive([("a.pdf", "x")]))["refus"]
    assert "abîmée" in ouvrir(archive([("a.csv", "x" * 5000)])[:60])["refus"]


def test_les_archives_d_enedis_sont_rangees_l_une_dans_l_autre():
    """Une archive primaire contient 1 à 10 archives secondaires : guide du flux C68, partie 2."""
    dedans = archive([("a.csv", "A"), ("a.json", "B")])
    assert ouvrir(archive([("1.zip", dedans), ("2.zip", archive([("b.csv", "C")])), ("cr.csv", "D")])) == {"textes": ["A", "B", "C", "D"]}
    assert "trop d'archives" in ouvrir(archive([("a.zip", archive([("b.zip", dedans)]))]))["refus"]
    assert "Excel" in ouvrir(archive([("a.zip", archive([("[Content_Types].xml", "x")]))]))["refus"]
    assert "trop gros" in ouvrir(archive([("1.zip", archive([("a.csv", "0" * 60_000)])), ("2.zip", archive([("a.csv", "0" * 60_000)]))]), 100_000)["refus"]


def test_une_archive_chiffree_est_dite():
    o = bytearray(archive([("a.csv", "x" * 100)]))
    i = o.find(b"PK\x01\x02")
    o[i + 8] |= 1
    assert "mot de passe" in ouvrir(bytes(o))["refus"]


def test_une_archive_qui_gonfle_trop_est_arretee():
    o = archive([("a.csv", "0" * 300_000)])
    assert "trop gros" in ouvrir(o, 100_000)["refus"]
    menteur = bytearray(o)          # la taille annoncée ment
    i = menteur.find(b"PK\x01\x02")
    menteur[i + 24:i + 28] = struct.pack("<I", 10)
    assert "refus" in ouvrir(bytes(menteur), 100_000)


def test_un_contenu_modifie_est_vu():
    o = bytearray(archive([("a.csv", "abcdefgh")], zipfile.ZIP_STORED))
    o[o.find(b"abcdefgh")] = ord("z")
    assert "abîmée" in ouvrir(bytes(o))["refus"]


# Plusieurs fichiers de courbe dans la même archive

LIRE = "t => t === 'non' ? { refus: 'index' } : { compteurs: t.split(',').map(fin_prm => ({ fin_prm })) }"


@pytest.mark.parametrize("textes, attendu", [
    (["1111"], {"compteurs": [{"fin_prm": "1111"}]}), (["1111", "2222,3333"], {"compteurs": [{"fin_prm": "1111"}, {"fin_prm": "2222"}, {"fin_prm": "3333"}]}),
    (["non", "1111"], {"compteurs": [{"fin_prm": "1111"}]}), (["non", "non"], {"refus": "index"})])
def test_reunir_les_courbes(textes, attendu):
    assert js(f"A.reunir(v.t, {LIRE})", b"", t=textes) == attendu
