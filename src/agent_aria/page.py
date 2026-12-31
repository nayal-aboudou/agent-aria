"""C10, seconde version : poser la question depuis une page web, sur ce PC seulement (ADR-0013). Aucune logique ici.

Usage : python -m agent_aria.page [port]
"""

import os
import sqlite3
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from agent_aria.agent import repondre
from agent_aria.ingestion import BASE
from agent_aria.interface import BASE_ABSENTE
from agent_aria.journal import JOURNAL, Journal
from agent_aria.modele import Modele
from agent_aria.modele_gemini import CleAbsente, Gemini, lire_cle
from agent_aria.recherche import compter, du_jour, lire, ouvrir_base, provenance
from agent_aria.rendu import EXEMPLES, QUESTION_MAX, Jour, Vue, page

ADRESSE = "127.0.0.1"  # jamais « 0.0.0.0 » : la page ne doit pas être visible depuis le réseau
PORT = 8765
CORPS_MAX = 10_000  # octets : 500 caractères prennent au plus 6 000 octets dans un formulaire
STATIQUES = {
    chemin: (type_mime, (Path(__file__).parent / "statique" / chemin[1:]).read_bytes())
    for chemin, type_mime in (("/page.css", "text/css; charset=utf-8"), ("/page.js", "text/javascript; charset=utf-8"))
}
ENTETES = {
    "Content-Security-Policy": "default-src 'none'; style-src 'self'; script-src 'self'; img-src data:; form-action 'self'; base-uri 'none'; "
    "frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",  # « no-referrer » ferait envoyer « Origin: null » à notre propre formulaire
    "Cache-Control": "no-store",
}


class JournalSuivi(Journal):
    """Garde la dernière ligne écrite : relire la fin du fichier pourrait donner celle d'un autre programme."""

    derniere: dict

    def ajouter(self, ligne: dict) -> None:
        self.derniere = ligne
        super().ajouter(ligne)


class Serveur(ThreadingHTTPServer):
    """Plusieurs fils pour servir la page, un seul pour l'agent : SQLite veut que sa connexion reste dans le fil qui l'a ouverte."""

    allow_reuse_address = os.name != "nt"  # sous Windows, cette option laisserait deux serveurs prendre le même port

    def __init__(self, port: int, *, modele: Modele, base: Path = BASE, journal: Path = JOURNAL) -> None:
        self.modele, self.journal, self.occupe = modele, JournalSuivi(journal), threading.Lock()
        self._chemin, self._jours = base, {}
        self._fil = ThreadPoolExecutor(max_workers=1)
        self.base = self._fil.submit(ouvrir_base, base).result()
        self.version = self._fil.submit(provenance, self.base).result()[0]
        self.accidents = self._fil.submit(compter, self.base).result().total
        super().__init__((ADRESSE, port), Demande)
        self.hotes = {f"{nom}:{self.server_port}" for nom in (ADRESSE, "localhost")}

    def jour(self, jour: date) -> Jour:
        """Les accidents de cette date. Connexion à part : l'accueil doit s'afficher même quand l'agent travaille."""
        cle = jour.strftime("%m-%d")
        if cle not in self._jours:
            with closing(ouvrir_base(self._chemin)) as base:
                self._jours[cle] = Jour(jour, *du_jour(base, cle))
        return self._jours[cle]

    def poser(self, question: str) -> Vue:
        return self._fil.submit(self._poser, question).result()

    def _poser(self, question: str) -> Vue:
        resultat = repondre(question, modele=self.modele, base=self.base, journal=self.journal)
        fiches = tuple(fiche for numero in resultat.cites if resultat.etat == "acceptee" and (fiche := lire(self.base, numero)))
        return Vue(question, resultat, self.journal.derniere, fiches)

    def server_close(self) -> None:
        super().server_close()
        self._fil.submit(self.base.close)
        self._fil.shutdown()


class Demande(BaseHTTPRequestHandler):
    server: Serveur
    server_version, sys_version = "agent-aria", ""
    timeout = 15  # secondes : une connexion muette est fermée

    def do_GET(self) -> None:
        chemin = urlsplit(self.path).path
        if self.headers.get("Host") not in self.server.hotes:
            self._page(403, erreur="Adresse refusée.")
        elif chemin == "/":
            self._page(200)
        elif chemin in STATIQUES:
            self._envoyer(200, *STATIQUES[chemin])
        else:
            self._page(404, erreur="Cette page n'existe pas.")

    def do_POST(self) -> None:
        annonce = self.headers.get("Content-Length", "")
        taille = int(annonce) if annonce.isascii() and annonce.isdigit() else 0
        corps = self.rfile.read(min(taille, 100 * CORPS_MAX))  # lu même s'il est refusé, sinon Windows coupe avant la réponse
        if taille > CORPS_MAX:
            return self._page(413, erreur="Demande trop longue.")
        if not self._vient_de_la_page():
            return self._page(403, erreur="Demande refusée : elle ne vient pas de cette page.")
        try:
            champs = parse_qs(corps.decode("utf-8"), max_num_fields=5)
            question = EXEMPLES[int(champs["exemple"][0])][1] if "exemple" in champs else " ".join(champs["question"][0].split())
        except (ValueError, LookupError):
            return self._page(400, erreur="Écris une question d'abord.")
        if not question:
            return self._page(400, erreur="Écris une question d'abord.")
        if len(question) > QUESTION_MAX:
            return self._page(400, question=question[:QUESTION_MAX], erreur=f"Question trop longue : {QUESTION_MAX} caractères au plus.")
        if not self.server.occupe.acquire(blocking=False):
            return self._page(409, question=question, erreur="Une question est déjà en cours. Attends sa réponse, puis recommence.")
        try:
            html = self._html(question=question, vue=self.server.poser(question))
        except Exception:  # la page doit répondre quand même ; le détail reste dans le terminal
            traceback.print_exc()
            return self._page(500, question=question, erreur="Erreur interne. Le détail est dans le terminal.")
        finally:
            self.server.occupe.release()
        self._envoyer(200, *html)

    def _vient_de_la_page(self) -> bool:
        """Un navigateur ajoute toujours `Origin` à un formulaire envoyé. Sans cet en-tête, ce n'est pas un navigateur, donc pas un site piégé."""
        origine = self.headers.get("Origin")
        meme_site = origine is None or origine in {f"http://{hote}" for hote in self.server.hotes}
        return self.headers.get("Host") in self.server.hotes and meme_site

    def _html(self, **contenu) -> tuple[str, bytes]:
        if "vue" not in contenu:
            contenu["jour"] = self.server.jour(date.today())
        return "text/html; charset=utf-8", page(self.server.accidents, self.server.version, **contenu).encode("utf-8")

    def _page(self, code: int, **contenu) -> None:
        self._envoyer(code, *self._html(**contenu))

    def _envoyer(self, code: int, type_mime: str, corps: bytes) -> None:
        try:
            self.send_response(code)
            for nom, valeur in {**ENTETES, "Content-Type": type_mime, "Content-Length": str(len(corps))}.items():
                self.send_header(nom, valeur)
            self.end_headers()
            self.wfile.write(corps)
        except ConnectionError:  # l'utilisateur a fermé l'onglet
            pass

    def log_message(self, *_) -> None:
        """Rien dans le terminal : le journal de l'agent garde déjà chaque question."""


def principal(arguments: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(arguments) > 1 or not all(x.isascii() and x.isdigit() and 0 < int(x) < 65536 for x in arguments):
        print(__doc__)
        return 2
    port = int(arguments[0]) if arguments else PORT
    try:
        serveur = Serveur(port, modele=Gemini(lire_cle()))
    except CleAbsente as absente:
        print(absente)
        return 2
    except sqlite3.OperationalError:
        print(BASE_ABSENTE)
        return 2
    except OSError:
        print(f"Le port {port} est déjà pris. Essaie : uv run python -m agent_aria.page {port + 1 if port < 65535 else PORT}")
        return 2
    with serveur:
        print(f"Page ouverte sur http://{ADRESSE}:{port} (Ctrl+C pour arrêter)", flush=True)
        try:
            serveur.serve_forever()
        except KeyboardInterrupt:
            print("Arrêt.")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
