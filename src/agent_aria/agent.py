"""C5 : la boucle de l'agent, écrite à la main (ADR-0003).

Demander au modèle, exécuter les outils qu'il réclame, lui rendre les résultats, recommencer. Quand il répond, les
garde-fous contrôlent. En cas de problème, une seule correction est demandée, puis la réponse est bloquée.
Au dernier tour, les outils sont interdits : l'agent répond avec ce qu'il a vu, ou dit qu'il n'a pas trouvé (ADR-0009).
La liste des messages ne fait que s'allonger : aucun message passé n'est réécrit.
"""

import datetime
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from agent_aria.garde_fous import Consultation, controler
from agent_aria.journal import Journal, versions
from agent_aria.modele import Appel, Message, Modele, ModeleIndisponible, Resultats, ResultatOutil, Utilisateur
from agent_aria.outils import OUTILS, executer
from agent_aria.refus import rediger

CONSIGNE = (Path(__file__).parent / "consigne.md").read_text(encoding="utf-8")
DERNIER_TOUR = (
    "C'est ton dernier tour : tu ne peux plus utiliser d'outil. Donne maintenant ta réponse finale, seulement avec ce que tes outils "
    "t'ont déjà montré. Si une fiche obtenue correspond à la question, cite-la, et dis ce que tu n'as pas pu vérifier. Si une fiche est "
    "seulement proche, dis-le clairement. Si aucune ne convient, écris seulement « STATUT : REFUS »."
)


@dataclass(frozen=True)
class Limites:
    """Vérifiées avant chaque appel au modèle : le coût peut donc dépasser le plafond d'un appel, jamais de deux."""

    tours: int = 8
    cout_question: float = 0.25  # dollars
    cout_total: float = 5.0  # dollars, toutes les questions du journal comprises
    secondes: float = 120.0


@dataclass(frozen=True)
class Resultat:
    """`etat` : acceptee, bloquee (garde-fous), limite, refus_fournisseur, panne ou erreur_interne."""

    etat: str
    texte: str
    statut: str | None = None
    cites: tuple[int, ...] = ()


MESSAGES = {
    "bloquee": "Réponse bloquée : ses sources n'ont pas pu être vérifiées.",
    "limite": "Pas de réponse : la limite de temps, de coût ou de tours a été atteinte.",
    "refus_fournisseur": "Pas de réponse : le modèle de langage a refusé cette question.",
    "panne": "Pas de réponse : le modèle de langage est indisponible. Réessaie plus tard.",
}


def repondre(question: str, *, modele: Modele, base: sqlite3.Connection, journal: Journal, limites: Limites = Limites()) -> Resultat:
    if not question.strip():
        raise ValueError("question vide")
    debut = time.monotonic()
    deja_depense = journal.cout_total()
    vu = Consultation()
    vu.noter(question)
    ligne = {
        "id": uuid.uuid4().hex,
        "heure": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        "question": question,
        "versions": versions(base, CONSIGNE, modele.nom),
        "tours": 0, "appels": [], "problemes": [], "tokens_lus": 0, "tokens_ecrits": 0, "cout": 0.0,
    }  # fmt: skip
    resultat = Resultat("erreur_interne", "")

    def limite_atteinte() -> str | None:
        if ligne["tours"] >= limites.tours:
            return "tours"
        if ligne["cout"] >= limites.cout_question:
            return "cout_question"
        if deja_depense + ligne["cout"] >= limites.cout_total:
            return "cout_total"
        if time.monotonic() - debut >= limites.secondes:
            return "secondes"
        return None

    def derouler() -> Resultat:
        messages: list[Message] = [Utilisateur(question)]
        corrigee = False
        while not (limite := limite_atteinte()):
            if dernier := ligne["tours"] == limites.tours - 1:
                messages.append(Utilisateur(DERNIER_TOUR))
            tour = modele.repondre(CONSIGNE, OUTILS, list(messages), outils_permis=not dernier)
            ligne["tours"] += 1
            ligne["tokens_lus"] += tour.tokens_lus
            ligne["tokens_ecrits"] += tour.tokens_ecrits
            ligne["cout"] += tour.cout
            if tour.arret == "refus":
                return Resultat("refus_fournisseur", MESSAGES["refus_fournisseur"])
            messages.append(tour)
            if tour.appels and dernier:  # interdit, donc jamais exécuté : personne ne lirait le résultat
                continue
            if tour.appels:
                messages.append(Resultats(tuple(_executer_appel(base, appel, vu, ligne, coupe=tour.arret == "coupe") for appel in tour.appels)))
                continue
            verdict = controler(tour.texte, vu)
            problemes = verdict.problemes + (("La réponse a été coupée : sois plus court.",) if tour.arret == "coupe" else ())
            if not problemes and verdict.statut == "REFUS":
                ligne["refus_du_modele"] = verdict.texte
                return Resultat("acceptee", rediger(ligne["appels"]), "REFUS")
            if not problemes:
                return Resultat("acceptee", verdict.texte, verdict.statut, verdict.cites)
            ligne["problemes"].append({"reponse": tour.texte, "problemes": list(problemes)})
            if corrigee:
                return Resultat("bloquee", MESSAGES["bloquee"], verdict.statut, verdict.cites)
            corrigee = True
            messages.append(Utilisateur("Ta réponse n'est pas acceptée. " + " ".join(problemes) + " Donne une nouvelle réponse complète."))
        ligne["limite"] = limite
        return Resultat("limite", MESSAGES["limite"])

    try:
        resultat = derouler()
    except ModeleIndisponible as panne:
        ligne["panne"] = str(panne)
        resultat = Resultat("panne", MESSAGES["panne"])
    finally:  # même après une erreur imprévue : ce qui a été dépensé doit rester écrit
        ligne |= {
            "etat": resultat.etat, "statut": resultat.statut, "reponse": resultat.texte, "cites": list(resultat.cites),
            "secondes": round(time.monotonic() - debut, 2),
        }  # fmt: skip
        journal.ajouter(ligne)
    return resultat


def _executer_appel(base: sqlite3.Connection, appel: Appel, vu: Consultation, ligne: dict, *, coupe: bool) -> ResultatOutil:
    if coupe:  # les paramètres sont peut-être incomplets
        texte = '{"erreur": "Ta demande a été coupée. Recommence, en plus court."}'
        ligne["appels"].append({"outil": appel.nom, "parametres": appel.parametres, "erreur": True, "numeros": [], "secondes": 0.0, "resultat": texte})
        return ResultatOutil(appel.id, texte, True)
    debut = time.monotonic()
    reponse = executer(base, appel.nom, appel.parametres)
    texte = reponse.texte()
    vu.numeros |= reponse.numeros
    vu.comptages += appel.nom == "compter" and not reponse.erreur
    vu.noter(texte)
    ligne["appels"].append(
        {
            "outil": appel.nom, "parametres": appel.parametres, "erreur": reponse.erreur, "numeros": sorted(reponse.numeros),
            "secondes": round(time.monotonic() - debut, 3), "resultat": texte, "constat": reponse.constat,
        }  # fmt: skip
    )
    return ResultatOutil(appel.id, texte, reponse.erreur)
