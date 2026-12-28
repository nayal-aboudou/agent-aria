"""Mesure l'agent complet sur les 24 descriptions et les 15 questions de réglage (règles dans ADR-0007, ADR-0009 et ADR-0010).

Quatre versions, gardées dans le même journal. Seule la dernière est encore posée, les autres servent de comparaison :
B, la recherche du projet ; F, l'index au singulier de `essai_singulier_pluriel.py` ; R, réponse obligatoire au dernier tour,
arrêtée à 15 descriptions ; S, la même avec le refus écrit par le programme.
Appelle Gemini : environ 210 appels et 15 minutes. Peut être relancé : ce qui a déjà répondu n'est pas reposé.
Lancer : uv run python scripts/mesurer_agent.py          (bilan seul, sans appel : ajouter --bilan)
"""

import sys
import time
from collections import deque
from contextlib import closing

from verifier_questions import charger_descriptions, charger_questions

from agent_aria.agent import Limites, repondre
from agent_aria.garde_fous import dit_une_absence
from agent_aria.journal import JOURNAL, Journal
from agent_aria.modele_gemini import Gemini, lire_cle
from agent_aria.recherche import ouvrir_base

DEMANDE = "Retrouve la fiche de cet accident : "
VERSIONS = ("B", "F", "R", "S")
MESUREE = "S"
APPELS_PAR_MINUTE = 14  # la limite gratuite annoncée est de 15
PANNES_DE_SUITE = 3


class Cadence(Gemini):
    """Attend avant un appel si 14 appels sont déjà partis dans la dernière minute."""

    recents: deque[float] = deque(maxlen=APPELS_PAR_MINUTE)
    attente: float = 0.0  # secondes passées à attendre depuis la dernière remise à zéro

    def repondre(self, *arguments, **options):
        if len(self.recents) == APPELS_PAR_MINUTE:
            pause = max(0.0, 61 - (time.monotonic() - self.recents[0]))
            time.sleep(pause)
            self.attente += pause
        self.recents.append(time.monotonic())
        return super().repondre(*arguments, **options)


class JournalDeMesure(Journal):
    """Journal séparé de celui du projet, une mesure par fichier. Chaque ligne garde l'étiquette de sa demande."""

    def __init__(self, nom: str = "journal_mesure_recherche.jsonl") -> None:
        super().__init__(JOURNAL.with_name(nom))
        self.etiquette: dict = {}

    def ajouter(self, ligne: dict) -> None:
        super().ajouter(ligne | self.etiquette)


def valables(journal: Journal) -> dict[tuple[str, str], dict]:
    """La première réponse sans panne pour chaque demande et chaque version : jamais la meilleure de plusieurs."""
    gardees: dict[tuple[str, str], dict] = {}
    for ligne in journal.lire():
        if ligne["etat"] not in ("panne", "erreur_interne"):
            gardees.setdefault((ligne["description"], ligne["version"]), ligne)
    return gardees


def retrouvee(ligne: dict, fiches: list[int]) -> bool:
    return any(a["outil"] == "chercher_accidents" and set(fiches) & set(a["numeros"]) for a in ligne["appels"])


def au_dernier_tour(ligne: dict) -> bool:
    return ligne["etat"] == "acceptee" and ligne["tours"] == Limites().tours


def _absence(ligne: dict) -> bool:
    """Condition 5 d'ADR-0010, y compris pour un comptage : à vérifier à la main."""
    return ligne["statut"] != "REFUS" and dit_une_absence(ligne["reponse"])


def bilan(journal: Journal) -> None:
    lignes = valables(journal)
    descriptions = charger_descriptions()
    print(f"\n{'':5}" + "".join(f"{v + ' trouvée':>12}{v + ' citée':>10}{'tours':>7}" for v in VERSIONS))
    for d in descriptions:
        cases = ""
        for v in VERSIONS:
            ligne = lignes.get((d["id"], v))
            faits = ("?", "?", "?") if ligne is None else (
                "oui" if retrouvee(ligne, d["fiches"]) else "-", "oui" if set(d["fiches"]) & set(ligne["cites"]) else "-", ligne["tours"]
            )  # fmt: skip
            cases += f"{faits[0]:>12}{faits[1]:>10}{faits[2]:>7}"
        print(f"{d['id']:5}{cases}")
    for v in VERSIONS:
        faites = [(lignes[d["id"], v], d["fiches"]) for d in descriptions if (d["id"], v) in lignes]
        trouvees = sum(retrouvee(ligne, fiches) for ligne, fiches in faites)
        citees = sum(bool(set(fiches) & set(ligne["cites"])) for ligne, fiches in faites)
        muettes = sum(ligne["etat"] != "acceptee" for ligne, _ in faites)
        print(f"{v} : {trouvees} retrouvées, {citees} citées, {muettes} sans réponse, sur {len(faites)}")

    print("\nÀ LIRE : toutes les réponses de la version mesurée")
    demandes = [(d["id"], d["question"], f"fiche {d['fiches'][0]}") for d in descriptions]
    demandes += [(q["id"], q["question"], q["attendu"]) for q in charger_questions()["reglage"]]
    for numero, texte, attendu in demandes:
        ligne = lignes.get((numero, MESUREE))
        if ligne:
            alertes = [mot for mot, vrai in (("DERNIER TOUR", au_dernier_tour(ligne)), ("ABSENCE ?", _absence(ligne)), ("CORRIGÉE", ligne["problemes"])) if vrai]
            print(f"\n## {numero} {texte} {' '.join(alertes)}\nATTENDU : {attendu}")
            print(f"[{ligne['etat']} {ligne['statut']}, {ligne['tours']} tours, cités {ligne['cites']}] {ligne['reponse']}")


def main(arguments: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    journal = JournalDeMesure()
    if "--bilan" not in arguments:
        # L'attente entre deux appels ne doit pas compter comme du temps de réponse : la durée est élargie, ici seulement.
        modele, limites = Cadence(lire_cle()), Limites(secondes=600.0)
        demandes = [(d["id"], DEMANDE + d["question"]) for d in charger_descriptions()]
        demandes += [(q["id"], q["question"]) for q in charger_questions()["reglage"]]
        deja, pannes = valables(journal), 0
        with closing(ouvrir_base()) as base:
            for numero, texte in (d for d in demandes if (d[0], MESUREE) not in deja):
                journal.etiquette = {"description": numero, "version": MESUREE}
                resultat = repondre(texte, modele=modele, base=base, journal=journal, limites=limites)
                print(numero, resultat.etat, resultat.statut or "")
                pannes = pannes + 1 if resultat.etat == "panne" else 0
                if pannes == PANNES_DE_SUITE:
                    print("Trois pannes de suite, arrêt :", journal.lire()[-1]["panne"])
                    return 1
    bilan(journal)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
