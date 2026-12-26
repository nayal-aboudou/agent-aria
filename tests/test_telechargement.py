"""T-18 : un téléchargement coupé, trop long ou modifié ne produit jamais de fichier.

Un petit serveur local remplace data.gouv.fr : aucun accès à Internet.
"""

import hashlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from agent_aria.telechargement import SOURCE, FichierInvalide, Source, telecharger

CONTENU = "Numéro;Titre\n1;Explosion d'un silo\n".encode("utf-8") * 1000


@pytest.fixture
def serveur():
    class Reponse(BaseHTTPRequestHandler):
        contenu = CONTENU
        annonce = None
        appels = 0

        def do_GET(self):
            type(self).appels += 1
            self.send_response(200)
            self.send_header("Content-Length", str(self.annonce or len(self.contenu)))
            self.end_headers()
            self.wfile.write(self.contenu)

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Reponse)
    fil = threading.Thread(target=http.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    fil.start()
    Reponse.url = f"http://127.0.0.1:{http.server_port}/aria.csv"
    yield Reponse
    http.shutdown()
    http.server_close()


def source_attendue(serveur) -> Source:
    return Source(serveur.url, "aria.csv", len(CONTENU), hashlib.sha1(CONTENU).hexdigest())


def test_fichier_conforme(serveur, tmp_path):
    chemin, nouveau = telecharger(source_attendue(serveur), tmp_path)
    assert nouveau
    assert chemin.read_bytes() == CONTENU
    assert [f.name for f in tmp_path.iterdir()] == ["aria.csv"]


def test_deuxieme_appel_ne_telecharge_pas(serveur, tmp_path):
    telecharger(source_attendue(serveur), tmp_path)
    _, nouveau = telecharger(source_attendue(serveur), tmp_path)
    assert not nouveau
    assert serveur.appels == 1


@pytest.mark.parametrize(
    "recu, message",
    [
        (CONTENU[:-10], "taille"),
        (CONTENU + b"suite", "plus de"),
        (CONTENU[:-1] + b"X", "empreinte"),
    ],
    ids=["trop court", "trop long", "un octet change"],
)
def test_contenu_different_refuse(serveur, tmp_path, recu, message):
    serveur.contenu = recu
    with pytest.raises(FichierInvalide, match=message):
        telecharger(source_attendue(serveur), tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_connexion_coupee(serveur, tmp_path):
    serveur.contenu = CONTENU[:500]
    serveur.annonce = len(CONTENU)
    with pytest.raises((FichierInvalide, OSError)):
        telecharger(source_attendue(serveur), tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_fichier_local_modifie_est_signale_et_conserve(serveur, tmp_path):
    chemin, _ = telecharger(source_attendue(serveur), tmp_path)
    modifie = CONTENU[:-1] + b"X"
    chemin.write_bytes(modifie)
    with pytest.raises(FichierInvalide, match="empreinte"):
        telecharger(source_attendue(serveur), tmp_path)
    assert chemin.read_bytes() == modifie
    assert serveur.appels == 1


def test_la_vraie_fiche_source_est_complete():
    source = Source.lire(SOURCE)
    assert source.url.startswith("https://static.data.gouv.fr/")
    assert source.taille_octets == 86_892_177
    assert len(source.sha1) == 40
