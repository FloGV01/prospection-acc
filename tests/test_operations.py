"""Opérations d'autoconsommation collective déjà en service : leurs centrales et leurs participants sortent du calcul."""
import re
from types import SimpleNamespace as Objet

import pytest

from prospection import config, consommateurs, estimation, localisation, operations, run

ENTETE = "operation,type,id,nom,note,source,vu,zone\n"


def ecrire(tmp_path, *lignes):
    fichier = tmp_path / "operations.csv"
    fichier.write_text(ENTETE + "\n".join(lignes), encoding="utf-8")
    return fichier


def test_centrales_et_participants_sortent_du_calcul(tmp_path):
    f = ecrire(tmp_path, "Op,centrale,c1,,,https://x.fr,2026-12-23,240100883", "Op,siret,12345678900011,Vu,,https://x.fr,2026-12-23,240100883",
               "Op,consommateur,m-000000000002,,,https://x.fr,2026-12-23,240100883", "Op,siret,99999999900011,Caché,,https://x.fr,2026-12-23,240100883")
    centrales = [Objet(id="c1"), Objet(id="c2")]
    consos = [Objet(id="e-1", siret="12345678900011", kwh_an=5), Objet(id="m-000000000002", siret=None, kwh_an=7),
              Objet(id="m-3", siret=None, kwh_an=9)]
    c, k, bilan = operations.retirer(centrales, consos, operations.lire(f))
    assert [x.id for x in c] == ["c2"] and [x.id for x in k] == ["m-3"]
    assert bilan == {"noms": ["Op"], "centrales": 1, "consommateurs": 2, "kwh_an": 12, "introuvables": ["Caché"]}


def test_sans_fichier_rien_ne_change(tmp_path):
    centrales, consos = [Objet(id="c1")], [Objet(id="m-1", siret=None, kwh_an=1)]
    c, k, bilan = operations.retirer(centrales, consos, operations.lire(tmp_path / "absent.csv"))
    assert (c, k) == (centrales, consos) and bilan["noms"] == [] and operations.note(bilan) == []


@pytest.mark.parametrize("ligne", ["Op,centrale,faute,,,https://x.fr,2026-12-23,240100883",
                                   "Op,consommateur,m-00000000abcd,,,https://x.fr,2026-12-23,240100883"])
def test_un_identifiant_disparu_arrete_le_calcul(tmp_path, ligne):
    """L'empreinte m-… change si Enedis réécrit l'adresse : le site qu'on croit retiré reviendrait sans bruit."""
    f = ecrire(tmp_path, ligne)
    with pytest.raises(operations.FichierInvalide, match="faute|abcd"):
        operations.retirer([Objet(id="c1")], [], operations.lire(f))


@pytest.mark.parametrize("ligne", [
    "Op,centrales,c1,,,https://x.fr,2026-12-23,240100883", "Op,siret,12345678900011,,,,2026-12-23,240100883", "Op,siret,12345678900011,,,https://x.fr,,240100883",
    "Op,siret,12345678900011,,,https://x.fr,hier,240100883", ",siret,12345678900011,,,https://x.fr,2026-12-23,240100883",
    'Op,siret,"1,23E+13",,,https://x.fr,2026-12-23,240100883', "Op,siret,1234567890001,,,https://x.fr,2026-12-23,240100883",
    "Op,consommateur,12345678900011,,,https://x.fr,2026-12-23,240100883", "Op;siret;12345678900011;;;https://x.fr;2026-12-23"])
def test_une_ligne_mal_remplie_est_refusee(tmp_path, ligne):
    with pytest.raises(operations.FichierInvalide, match="operations.csv"):
        operations.lire(ecrire(tmp_path, ligne))


def test_un_fichier_en_points_virgules_est_refuse(tmp_path):
    f = tmp_path / "operations.csv"
    f.write_text(ENTETE.replace(",", ";") + "Op;siret;12345678900011;;;https://x.fr;2026-12-23", encoding="utf-8")
    with pytest.raises(operations.FichierInvalide, match="colonnes"):
        operations.lire(f)


def test_les_espaces_d_un_siret_sont_acceptes(tmp_path):
    f = ecrire(tmp_path, "Op,siret, 123 456 789 00011 ,,,https://x.fr,2026-12-23,240100883")
    assert operations.lire(f)[0]["id"] == "12345678900011"


def test_un_fichier_invalide_s_explique_sans_trace_python(capsys):
    def etape(cfg):
        raise operations.FichierInvalide("operations.csv, ligne 3")

    assert run.main(["preparer"], etapes={"preparer": etape}) == 1
    assert "ligne 3" in capsys.readouterr().err


def test_preparer_estime_avec_toutes_les_mesures_puis_retire(monkeypatch):
    """Les sites déjà en opération restent utiles pour estimer les autres : on les retire après."""
    mesures = [Objet(id="m-000000000001", siret=None, kwh_an=5.0), Objet(id="m-000000000002", siret=None, kwh_an=7.0)]
    recu, garde = [], {}
    monkeypatch.setattr(run, "_sources", lambda cfg: {
        "communes": {}, "centrales": [Objet(id="c1"), Objet(id="c2")], "registre": None, "toits": [], "candidats": {},
        "consos": (mesures, {}), "etabs": [], "classes": []})
    monkeypatch.setattr(run, "_reprendre", lambda *a: [])
    monkeypatch.setattr(run, "_garder", lambda cfg, nom, contenu: garde.update({nom: contenu}))
    monkeypatch.setattr(localisation, "localiser", lambda *a: None)
    monkeypatch.setattr(consommateurs, "rapprocher", lambda *a: set())
    monkeypatch.setattr(run.noms, "lire", lambda chemin: [])
    monkeypatch.setattr(run.pistes, "proposer", lambda *a: None)
    monkeypatch.setattr(estimation, "estimer", lambda etabs, couverts, m, *a: (recu.extend(m), ([], {}, {}))[1])
    monkeypatch.setattr(operations, "lire", lambda chemin: [
        {"operation": "Op", "type": "centrale", "id": "c1", "nom": ""},
        {"operation": "Op", "type": "consommateur", "id": "m-000000000001", "nom": ""}])
    run.preparer(config.charger())
    p = garde["prepare.pkl"]
    assert len(recu) == 2
    assert [c.id for c in p["centrales"]] == ["c2"] and [c.id for c in p["consos"]] == ["m-000000000002"]
    assert any("retirés du calcul" in n for n in p["notes"])


@pytest.mark.parametrize("etape", [run.calculer_tout, run.exporter])
def test_une_preparation_d_avant_demande_de_relancer(monkeypatch, etape):
    monkeypatch.setattr(run, "_reprendre", lambda *a: {"registre": None})
    with pytest.raises(FileNotFoundError, match="preparer"):
        etape(config.charger())


def test_la_note_dit_ce_qui_est_retire_et_ce_qui_manque():
    texte = " ".join(operations.note({"noms": ["Astrée Solar"], "centrales": 2, "consommateurs": 8, "kwh_an": 7_100_000, "introuvables": ["Actiserve", "Speichim"]}))
    assert "Astrée Solar" in texte and "2 centrales" in texte and "7,1 GWh" in texte and "Actiserve, Speichim" in texte and "points de consommation" in texte and "probable" in texte and "—" not in texte


def test_le_fichier_du_projet_est_valide():
    lignes = operations.lire(config.RACINE / "donnees" / "operations.csv")
    assert len({l["id"] for l in lignes}) == len(lignes) > 0
    assert all(re.fullmatch(r"\d{14}", l["id"]) for l in lignes if l["type"] == "siret")


def test_une_source_peut_etre_un_article_public_sans_lien(tmp_path):
    assert operations.lire(ecrire(tmp_path, "Op,siret,12345678900011,,,article public,2026-12-23,240100883"))[0]["source"] == "article public"


def test_les_lignes_d_une_autre_zone_ne_s_appliquent_que_si_elles_y_sont(tmp_path):
    f = ecrire(tmp_path, "Op,centrale,c1,,,https://x.fr,2026-12-23,240100883", "Op,siret,99999999900011,Caché,,https://x.fr,2026-12-23,240100883")
    lignes = operations.lire(f)
    _, _, bilan = operations.retirer([Objet(id="c2")], [], lignes, "240100610")
    assert bilan == {"noms": [], "centrales": 0, "consommateurs": 0, "kwh_an": 0, "introuvables": []} and operations.note(bilan) == []
    voisin = Objet(id="e-1", siret="99999999900011", kwh_an=5)      # un participant qui déborde sur la zone voisine en sort aussi
    c, k, bilan = operations.retirer([Objet(id="c2")], [voisin], lignes, "240100610")
    assert k == [] and bilan["noms"] == ["Op"] and bilan["centrales"] == 0 and bilan["introuvables"] == []
    with pytest.raises(operations.FichierInvalide, match="c1"):
        operations.retirer([Objet(id="c2")], [], lignes, "240100883")


def test_une_operation_sans_zone_est_refusee(tmp_path):
    with pytest.raises(operations.FichierInvalide, match="zone"):
        operations.lire(ecrire(tmp_path, "Op,centrale,c1,,,https://x.fr,2026-12-23,"))
