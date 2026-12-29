"""C6 : le client Gemini, face à un faux serveur local qui rend des réponses au format de la documentation. Aucun appel à Google."""

import json
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from conftest import trois
from test_ingestion import construire, fichier, ligne

from agent_aria.agent import CONSIGNE, repondre
from agent_aria.journal import Journal
from agent_aria.modele import Appel, ModeleIndisponible, Resultats, ResultatOutil, Tour, Utilisateur
from agent_aria.modele_gemini import MODELE, CleAbsente, Gemini, lire_cle
from agent_aria.outils import OUTILS
from agent_aria.recherche import ouvrir_base

CLE = "cle-de-test"
QUESTION = [Utilisateur("Un silo a-t-il pris feu ?")]
USAGE = {"total_input_tokens": 100, "total_output_tokens": 25, "total_thought_tokens": 40, "total_tokens": 165}
PENSEE = {"type": "thought", "signature": "abc=="}


def texte(contenu, statut="completed"):
    return 200, {"status": statut, "steps": [PENSEE, {"type": "model_output", "content": [{"type": "text", "text": contenu}]}], "usage": USAGE}


def appel(nom, _id="a1", **arguments):
    return 200, {"status": "requires_action", "steps": [PENSEE, {"type": "function_call", "id": _id, "name": nom, "arguments": arguments}], "usage": USAGE}


def erreur(statut, code):
    return statut, {"error": {"code": code, "message": f"Détail avec {CLE}"}}


def ancienne_erreur(statut, etat, **details):
    """Format réellement reçu de Google le 26/12/2026 avec une clé invalide."""
    return statut, [{"error": {"code": statut, "message": "Détail", "status": etat, "details": [details]}}]


@pytest.fixture
def serveur():
    """`serveur(reponse, ...)` donne un client branché sur un serveur qui rend ces réponses dans l'ordre, puis répète la dernière."""
    recus = []

    class Faux(BaseHTTPRequestHandler):
        def do_POST(self):
            recus.append((dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            statut, contenu = reponses.pop(0) if len(reponses) > 1 else reponses[0]
            if any(e["type"] == "function_result" and not e.get("name") for e in recus[-1][1]["input"]):
                statut, contenu = erreur(400, "invalid_request")  # Google refuse, constaté le 26/12/2026, alors que sa documentation dit « facultatif »
            octets = contenu if isinstance(contenu, bytes) else json.dumps(contenu).encode()
            self.send_response(statut)
            self.send_header("Content-Length", str(len(octets)))
            self.end_headers()
            self.wfile.write(octets)

        def log_message(self, *_):
            pass

    reponses = []
    http = HTTPServer(("127.0.0.1", 0), Faux)
    threading.Thread(target=http.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def brancher(*liste, **options):
        reponses[:] = liste
        return Gemini(CLE, url=f"http://127.0.0.1:{http.server_port}/", **{"pauses": (0.0, 0.0), **options})

    brancher.recus = recus
    yield brancher
    http.shutdown()
    http.server_close()


def test_demande_envoyee(serveur):
    serveur(texte("Oui.")).repondre(CONSIGNE, OUTILS, QUESTION)
    entetes, corps = serveur.recus[0]
    assert entetes["X-Goog-Api-Key"] == CLE and CLE not in json.dumps(corps)
    assert (corps["model"], corps["store"], corps["system_instruction"]) == (MODELE, False, CONSIGNE)
    assert corps["input"] == [{"type": "user_input", "content": [{"type": "text", "text": "Un silo a-t-il pris feu ?"}]}]
    assert [(o["type"], o["name"]) for o in corps["tools"]] == [("function", o["nom"]) for o in OUTILS]
    assert corps["tools"][1]["parameters"] == OUTILS[1]["parametres"]


def test_outils_interdits_mais_toujours_decrits(serveur):
    """Les messages passés parlent des outils : leur liste doit rester la même, seul le choix change."""
    client = serveur(texte("Oui."))
    client.repondre(CONSIGNE, OUTILS, QUESTION)
    client.repondre(CONSIGNE, OUTILS, QUESTION, outils_permis=False)
    libre, interdit = (corps for _, corps in serveur.recus)
    assert "tool_choice" not in libre["generation_config"]
    assert interdit["generation_config"].pop("tool_choice") == "none" and interdit == libre


def test_reponse_traduite(serveur):
    tour = serveur(texte("Oui.")).repondre(CONSIGNE, OUTILS, QUESTION)
    assert (tour.texte, tour.appels, tour.arret) == ("Oui.", (), "fin")
    assert (tour.tokens_lus, tour.tokens_ecrits, tour.cout) == (100, 65, 0.0)  # la réflexion compte comme des tokens écrits
    tour = serveur(appel("lire_fiche", numero_aria=11111)).repondre(CONSIGNE, OUTILS, QUESTION)
    assert (tour.texte, tour.appels) == ("", (Appel("a1", "lire_fiche", {"numero_aria": 11111}),))


def test_cout_calcule_si_la_facturation_est_activee(serveur, monkeypatch):
    monkeypatch.setattr("agent_aria.modele_gemini.PRIX", (1000.0, 10_000.0))
    assert serveur(texte("Oui.")).repondre(CONSIGNE, OUTILS, QUESTION).cout == pytest.approx(0.1 + 0.65)


def test_reponse_coupee(serveur):
    assert serveur(texte("Le début", "incomplete")).repondre(CONSIGNE, OUTILS, QUESTION).arret == "coupe"


def test_etapes_du_modele_renvoyees_telles_quelles(serveur):
    """Google refuse la suite si la signature de la réflexion a changé."""
    etapes = [PENSEE, {"type": "function_call", "id": "a1", "name": "lire_fiche", "arguments": {"numero_aria": 1}, "champ_futur": 1}]
    resultats = Resultats((ResultatOutil("a1", '{"erreur": "absent"}', True),))
    serveur(texte("Non.")).repondre(CONSIGNE, OUTILS, [*QUESTION, Tour(brut=etapes), resultats])
    envoye = serveur.recus[0][1]["input"]
    assert envoye[1:3] == etapes
    contenu = [{"type": "text", "text": '{"erreur": "absent"}'}]
    assert envoye[3] == {"type": "function_result", "call_id": "a1", "name": "lire_fiche", "result": contenu, "is_error": True}


@pytest.mark.parametrize("panne", [erreur(429, "rate_limit_exceeded"), erreur(503, "service_unavailable"), erreur(400, "malformed_function_call"), (200, b"<html>")])
def test_panne_passagere_puis_reussite(serveur, panne):
    assert serveur(panne, texte("Oui.")).repondre(CONSIGNE, OUTILS, QUESTION).texte == "Oui."
    assert len(serveur.recus) == 2


@pytest.mark.parametrize(
    ("reponse", "essais", "code"),
    [
        (erreur(503, "service_unavailable"), 3, "service_unavailable"),
        (erreur(429, "quota_exceeded"), 1, "quota_exceeded"),
        ((429, {"error": {"code": "too_many_requests", "message": "Rate limit exceeded (limit: 500 requests per day)."}}), 1, "quota_exceeded"),
        (erreur(401, "authentication"), 1, "authentication"),
        (erreur(400, "invalid_request"), 1, "invalid_request"),
        (ancienne_erreur(400, "INVALID_ARGUMENT"), 1, "invalid_argument. Détail"),
        (ancienne_erreur(429, "RESOURCE_EXHAUSTED"), 3, "resource_exhausted"),
        (ancienne_erreur(429, "RESOURCE_EXHAUSTED", quotaId="RequestsPerDay-FreeTier"), 1, "quota_exceeded"),
        ((502, b"passerelle en panne"), 3, "HTTP 502"),
        ((200, {"status": "failed", "steps": [], "errors": [{"code": "api_error", "message": "x"}]}), 1, "api_error"),
    ],
)
def test_panne_durable(serveur, reponse, essais, code):
    with pytest.raises(ModeleIndisponible, match=code) as panne:
        serveur(reponse).repondre(CONSIGNE, OUTILS, QUESTION)
    assert len(serveur.recus) == essais
    assert CLE not in str(panne.value)  # le journal garde ce message


def test_pas_de_nouvel_essai_apres_le_delai(serveur):
    with pytest.raises(ModeleIndisponible):
        serveur(erreur(503, "service_unavailable"), pauses=(5.0,), delai=2.0).repondre(CONSIGNE, OUTILS, QUESTION)
    assert len(serveur.recus) == 1


def test_serveur_injoignable():
    with pytest.raises(ModeleIndisponible):
        Gemini(CLE, url="http://127.0.0.1:9/", pauses=(), delai=5.0).repondre(CONSIGNE, OUTILS, QUESTION)


@pytest.mark.parametrize("reponse", [erreur(400, "safety"), (200, {"status": "failed", "steps": [], "errors": [{"code": "prohibited_content"}], "usage": USAGE})])
def test_refus_du_fournisseur(serveur, reponse):
    assert serveur(reponse).repondre(CONSIGNE, OUTILS, QUESTION).arret == "refus"
    assert len(serveur.recus) == 1


def test_question_complete_avec_la_boucle(serveur, tmp_path):
    chemin, _ = construire(fichier(ligne("11111")), tmp_path)
    modele = serveur(appel("chercher_accidents", **trois("silo")), texte("STATUT : SOURCES\nOui, à Arles (ARIA 11111)."))
    with closing(ouvrir_base(chemin)) as base:
        resultat = repondre("Un silo a-t-il pris feu ?", modele=modele, base=base, journal=Journal(tmp_path / "j.jsonl"))
    assert (resultat.etat, resultat.cites) == ("acceptee", (11111,))
    assert [e["type"] for e in serveur.recus[1][1]["input"]] == ["user_input", "thought", "function_call", "function_result"]


def test_cle(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(CleAbsente, match="GEMINI_API_KEY"):
        lire_cle(env)
    env.write_text("GEMINI_API_KEY=\n", encoding="utf-8")
    with pytest.raises(CleAbsente):
        lire_cle(env)
    env.write_text('GEMINI_API_KEY = "abc"\nAUTRE=1\n', encoding="utf-8-sig")  # le Bloc-notes peut ajouter une marque invisible
    assert lire_cle(env) == "abc"
    monkeypatch.setenv("GEMINI_API_KEY", "prioritaire")
    assert lire_cle(env) == "prioritaire"
