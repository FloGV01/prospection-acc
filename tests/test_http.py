import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from prospection import http


@pytest.fixture
def serveur():
    """Petit serveur local : 500 sur /panne, réponse coupée au premier /coupure, 200 sinon."""
    appels = []

    class Reponse(BaseHTTPRequestHandler):
        def do_GET(self):
            appels.append(self.path)
            self.send_response(500 if self.path.startswith("/panne") else 200)
            if self.path == "/coupure" and len(appels) == 1:
                self.send_header("Content-Length", "100")  # annonce plus que ce qui est envoyé
            self.end_headers()
            self.wfile.write(b'{"v": 1}')

        def log_message(self, *args):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), Reponse)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}", appels
    s.shutdown()


def test_deuxieme_appel_sans_reseau(serveur, tmp_path):
    base, appels = serveur
    assert http.get_json(base + "/ok", tmp_path) == {"v": 1}
    assert http.get_json(base + "/ok", tmp_path) == {"v": 1}
    assert len(appels) == 1


def test_erreur_ne_laisse_pas_de_fichier(serveur, tmp_path):
    base, appels = serveur
    with pytest.raises(http.SourceIndisponible) as erreur:
        http.get_json(base + "/panne", tmp_path)
    assert base + "/panne" in str(erreur.value)
    assert len(appels) == 3
    assert list(tmp_path.iterdir()) == []


def test_reponse_coupee_redemandee(serveur, tmp_path):
    base, appels = serveur
    assert http.get_json(base + "/coupure", tmp_path) == {"v": 1}
    assert len(appels) == 2


def test_telechargement_ne_recommence_pas(serveur, tmp_path):
    base, appels = serveur
    dest = tmp_path / "sous" / "fichier.bin"
    assert http.telecharger(base + "/ok", dest) == dest
    assert http.telecharger(base + "/ok", dest).read_bytes() == b'{"v": 1}'
    assert len(appels) == 1


def test_envoi_de_fichier_garde_la_reponse(tmp_path):
    recus = []

    class Echo(BaseHTTPRequestHandler):
        def do_POST(self):
            recus.append(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"id,latitude\n1,45.9\n")

        def log_message(self, *args):
            pass

    s = ThreadingHTTPServer(("127.0.0.1", 0), Echo)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}/csv"
    for _ in range(2):
        reponse = http.envoyer_fichier(url, {"columns": "adresse"}, b"id,adresse\n1,rue A\n", tmp_path)
    s.shutdown()
    assert reponse == "id,latitude\n1,45.9\n"
    assert len(recus) == 1 and b'name="columns"' in recus[0] and b"rue A" in recus[0]
