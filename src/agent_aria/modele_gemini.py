"""C6, côté fournisseur : traduit entre la boucle et l'API Gemini de Google. Seul fichier qui connaît Gemini.

Format « Interactions », lu le 26/12/2026 sur https://aistudio.google.com/api-reference/interactions-api/create-interaction.
Google ne garde pas la conversation (`store: false`) : l'historique complet est renvoyé à chaque appel.
"""

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from agent_aria.modele import Appel, Message, ModeleIndisponible, Resultats, Tour, Utilisateur
from agent_aria.telechargement import RACINE

URL = "https://generativelanguage.googleapis.com/v1/interactions"
MODELE = "gemini-3.5-flash-lite"
REFLEXION = "medium"  # niveau conseillé par Google quand le modèle utilise des outils ; « minimal » par défaut
PRIX = (0.0, 0.0)  # dollars par million de tokens lus et écrits. À remplir si la facturation est activée : (0.30, 2.50) le 26/12/2026
TOKENS_ECRITS_MAX = 16_000  # réflexion comprise
DELAI_SECONDES = 60.0  # pour un appel et ses nouveaux essais
PAUSES = (2.0, 8.0, 20.0)  # secondes avant chaque nouvel essai

# https://aistudio.google.com/docs/api-errors
REFUS = {"safety", "recitation", "language", "prohibited_content", "spii", "blocklist", "content_blocked"}
A_RETENTER = {"malformed_function_call", "malformed_tool_call", "unexpected_tool_call"}  # le modèle a mal formé sa demande
STATUTS_A_RETENTER = {408, 429, 500, 502, 503, 504}


class CleAbsente(Exception):
    """Aucune clé d'API. Le message dit quoi faire."""


def lire_cle(fichier: Path = RACINE / ".env") -> str:
    """Variable d'environnement GEMINI_API_KEY, sinon fichier `.env`, que Git ignore."""
    if cle := os.environ.get("GEMINI_API_KEY", "").strip():
        return cle
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
            nom, _, valeur = ligne.partition("=")
            if nom.strip() == "GEMINI_API_KEY" and (cle := valeur.strip().strip("\"'")):
                return cle
    raise CleAbsente(f"Aucune clé Gemini. Écris GEMINI_API_KEY=ta_clé dans {fichier}.")


class Gemini:
    def __init__(self, cle: str, *, url: str = URL, pauses: tuple[float, ...] = PAUSES, delai: float = DELAI_SECONDES) -> None:
        self.nom = f"{MODELE}, réflexion {REFLEXION}"
        self._cle, self._url, self._pauses, self._delai = cle, url, pauses, delai

    def repondre(self, consigne: str, outils: list[dict], messages: list[Message], *, outils_permis: bool = True) -> Tour:
        noms = {e["id"]: e["name"] for m in messages if isinstance(m, Tour) for e in m.brut if e["type"] == "function_call"}
        corps = {
            "model": MODELE,
            "store": False,
            "system_instruction": consigne,
            "generation_config": {"thinking_level": REFLEXION, "max_output_tokens": TOKENS_ECRITS_MAX},
            "tools": [{"type": "function", "name": o["nom"], "description": o["description"], "parameters": o["parametres"]} for o in outils],
            "input": [etape for message in messages for etape in _vers_gemini(message, noms)],
        }
        if not outils_permis:
            corps["generation_config"]["tool_choice"] = "none"
        return self._envoyer(json.dumps(corps, ensure_ascii=False).encode("utf-8"))

    def _envoyer(self, corps: bytes) -> Tour:
        fin = time.monotonic() + self._delai
        for pause in (*self._pauses, None):
            tour, code, detail, retenter = self._essayer(corps, fin - time.monotonic())
            if tour:
                return tour
            if not retenter or pause is None or time.monotonic() + pause >= fin:
                break
            time.sleep(pause)
        raise ModeleIndisponible(f"Gemini : {code}. {detail}"[:500].replace(self._cle, "***"))

    def _essayer(self, corps: bytes, delai: float) -> tuple[Tour | None, str, str, bool]:
        """Un seul appel. Renvoie une réponse, ou bien un code d'erreur, son détail, et s'il vaut la peine de recommencer."""
        entetes = {"Content-Type": "application/json", "x-goog-api-key": self._cle}
        try:
            with urllib.request.urlopen(urllib.request.Request(self._url, corps, entetes), timeout=max(delai, 1.0)) as reponse:
                recu = json.load(reponse)
        except urllib.error.HTTPError as erreur:
            code, detail = _erreur(erreur.read())
            if code in REFUS:
                return Tour(arret="refus"), "", "", False
            # Le quota du jour ne revient pas en quelques secondes : inutile d'insister.
            retenter = code in A_RETENTER or erreur.code in STATUTS_A_RETENTER and code != "quota_exceeded"
            return None, code or f"HTTP {erreur.code}", detail, retenter
        except (OSError, ValueError) as erreur:  # réseau coupé, délai dépassé, réponse illisible
            return None, type(erreur).__name__, str(erreur), True
        if recu.get("status") in ("completed", "requires_action", "incomplete"):
            return _vers_tour(recu), "", "", False
        erreurs = recu.get("errors") or [{}]
        code, detail = str(erreurs[0].get("code") or recu.get("status")), str(erreurs[0].get("message") or "")
        if code in REFUS:
            return _vers_tour(recu, arret="refus"), "", "", False
        return None, code, detail, code in A_RETENTER


def _vers_gemini(message: Message, noms: dict[str, str]) -> list[dict]:
    """`noms` : outil demandé par chaque appel. Google exige ce nom avec le résultat, alors que sa documentation le dit facultatif."""
    if isinstance(message, Utilisateur):
        return [{"type": "user_input", "content": [{"type": "text", "text": message.texte}]}]
    if isinstance(message, Resultats):
        return [
            {"type": "function_result", "call_id": r.id, "name": noms[r.id], "result": [{"type": "text", "text": r.texte}], "is_error": r.erreur}
            for r in message.liste
        ]
    return message.brut  # les étapes du modèle, réflexion signée comprise, repartent telles quelles


def _vers_tour(recu: dict, arret: str | None = None) -> Tour:
    etapes = recu.get("steps") or []
    compte = recu.get("usage") or {}
    lus = compte.get("total_input_tokens", 0)
    ecrits = compte.get("total_output_tokens", 0) + compte.get("total_thought_tokens", 0)
    return Tour(
        texte="".join(bloc.get("text", "") for e in etapes if e["type"] == "model_output" for bloc in e.get("content") or []),
        appels=tuple(Appel(e["id"], e["name"], e["arguments"]) for e in etapes if e["type"] == "function_call"),
        arret=arret or ("coupe" if recu["status"] == "incomplete" else "fin"),
        tokens_lus=lus,
        tokens_ecrits=ecrits,
        cout=(lus * PRIX[0] + ecrits * PRIX[1]) / 1_000_000,
        brut=etapes,
    )


def _erreur(contenu: bytes) -> tuple[str, str]:
    """Deux formats existent : celui de la documentation, et une liste avec un code numérique (constaté avec une clé invalide)."""
    try:
        recu = json.loads(contenu)
        erreur = (recu[0] if isinstance(recu, list) else recu)["error"]
        code = erreur.get("code", "")
        if not isinstance(code, str):
            code = "quota_exceeded" if b"PerDay" in contenu else str(erreur.get("status", code)).lower()
        message = str(erreur.get("message", ""))
        if "per day" in message:  # constaté le 27/12/2026 : le quota du jour arrive aussi avec le code « too_many_requests »
            code = "quota_exceeded"
        return code, message
    except (ValueError, LookupError, TypeError, AttributeError):
        return "", contenu[:200].decode("utf-8", "replace")
