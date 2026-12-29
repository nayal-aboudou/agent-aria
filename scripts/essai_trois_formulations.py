"""Essai d'ADR-0012 : trois formulations par recherche retrouvent-elles plus de fiches qu'une seule ?

Version A : l'outil d'avant, une description et 10 fiches. Version T : l'outil du projet, trois formulations de 5 fiches.
Sans option, affiche le bilan, sans aucun appel à Gemini. Ce qui a déjà répondu n'est jamais reposé.

uv run python scripts/essai_trois_formulations.py --mise-au-point    T sur les 24 anciennes descriptions, environ 130 appels
uv run python scripts/essai_trois_formulations.py --mesure           A et T sur les 30 nouvelles, puis T sur le réglage, environ 390 appels

Les 30 nouvelles descriptions ne servent qu'une fois : ne lancer --mesure que lorsque l'outil ne doit plus changer.
"""

import copy
import sqlite3
import sys
from contextlib import closing
from unittest.mock import patch

from mesurer_agent import DEMANDE, PANNES_DE_SUITE, Cadence, JournalDeMesure, retrouvee, valables
from verifier_questions import charger_descriptions, charger_nouvelles, charger_questions

from agent_aria import agent, outils
from agent_aria.agent import Limites, repondre
from agent_aria.modele_gemini import lire_cle
from agent_aria.recherche import LIMITE_MAX, ouvrir_base

NOUVELLE = "T2"  # T1 : première mise au point ; T2 : pays seulement si la question en nomme un
GAIN_DEMANDE = 6
DESCRIPTION_MAX = 500

ANCIENS_OUTILS = copy.deepcopy(outils.OUTILS)
ANCIENS_OUTILS[0] |= {
    "description": (
        "Trouve les fiches ARIA dont le texte ressemble à une description. Renvoie au plus 10 fiches, avec un court extrait. "
        "La recherche compare des mots, pas le sens : si rien ne convient, relance-la avec des synonymes ou des termes plus "
        "techniques. Elle renvoie les fiches les plus proches, qui ne sont pas toujours pertinentes : lis l'extrait avant de "
        "t'en servir. Ne sert pas à compter."
    ),
    "parametres": {
        "type": "object",
        "properties": {
            "description": {"type": "string", "description": f"La situation, avec des mots précis. {DESCRIPTION_MAX} caractères au plus."},
            **outils._ANNEES,
            "pays": outils._PAYS,
            "nombre": {"type": "integer", "description": f"Nombre de fiches voulues, de 1 à {LIMITE_MAX}. {LIMITE_MAX} si absent."},
        },
        "required": ["description"],
        "additionalProperties": False,
    },
}


def ancienne_recherche(base: sqlite3.Connection, description: str, nombre: int = LIMITE_MAX, **filtres) -> outils.Reponse:
    if len(description) > DESCRIPTION_MAX:
        raise outils.DemandeInvalide(f"description trop longue : {len(description)} caractères, {DESCRIPTION_MAX} au plus.")
    return outils.chercher_formulations(base, [description], nombre, **filtres)


def ancienne_version():
    """Dans ce bloc `with`, l'agent a l'outil d'avant. Tout le reste est identique : modèle, consigne, base et limites."""
    fonctions = outils._FONCTIONS | {"chercher_accidents": ancienne_recherche}
    return patch.multiple(outils, OUTILS=ANCIENS_OUTILS, _FONCTIONS=fonctions), patch.object(agent, "OUTILS", ANCIENS_OUTILS)


def demandes_a_poser(arguments: list[str]) -> list[tuple[str, str, str]]:
    """Numéro, version, texte. A et T alternent, et celle qui passe en premier change à chaque description."""
    if "--mise-au-point" in arguments:
        return [(d["id"], NOUVELLE, DEMANDE + d["question"]) for d in charger_descriptions()]
    if "--mesure" in arguments:
        paires = [(d, ("A", NOUVELLE) if i % 2 else (NOUVELLE, "A")) for i, d in enumerate(charger_nouvelles())]
        return [(d["id"], v, DEMANDE + d["question"]) for d, versions in paires for v in versions] + [
            (q["id"], NOUVELLE, q["question"]) for q in charger_questions()["reglage"]
        ]
    return []


def compter(lignes: dict, descriptions: list[dict], version: str) -> tuple[int, int, int]:
    """Descriptions posées, fiches retrouvées, fiches visées citées."""
    faites = [(lignes[d["id"], version], d["fiches"]) for d in descriptions if (d["id"], version) in lignes]
    return len(faites), sum(retrouvee(x, f) for x, f in faites), sum(bool(set(f) & set(x["cites"])) for x, f in faites)


def bilan(lignes: dict) -> None:
    for nom, descriptions, versions in (
        ("24 anciennes descriptions", charger_descriptions(), sorted({v for _, v in lignes if v != "A"})),
        ("30 nouvelles descriptions", charger_nouvelles(), ("A", NOUVELLE)),
    ):
        print(f"\n## {nom}")
        for d in descriptions:
            cases = []
            for v in versions:
                if ligne := lignes.get((d["id"], v)):
                    etat = "trouvée" if retrouvee(ligne, d["fiches"]) else "-"
                    cite = "citée" if set(d["fiches"]) & set(ligne["cites"]) else ligne["statut"] or ligne["etat"]
                    cases.append(f"{v} : {etat}, {cite}, {ligne['tours']} tours")
            if cases:
                print(f"{d['id']} {' | '.join(cases)}")
        for v in versions:
            posees, trouvees, citees = compter(lignes, descriptions, v)
            print(f"{v} : {trouvees} retrouvées, {citees} citées, sur {posees}")

    nouvelles = charger_nouvelles()
    (posees_a, trouvees_a, citees_a), (posees_t, trouvees_t, citees_t) = (compter(lignes, nouvelles, v) for v in ("A", NOUVELLE))
    if posees_a == posees_t == len(nouvelles):
        for nom, ecart, seuil in (("1, fiches retrouvées", trouvees_t - trouvees_a, GAIN_DEMANDE), ("2, fiches citées", citees_t - citees_a, 0)):
            print(f"Condition {nom} : {ecart:+}, il faut {seuil:+} au moins -> {'remplie' if ecart >= seuil else 'NON REMPLIE'}")
    for q in charger_questions()["reglage"]:
        if ligne := lignes.get((q["id"], NOUVELLE)):
            print(f"\n{q['id']} {q['question']}\nATTENDU : {q['attendu']}\n[{ligne['statut']}, cités {ligne['cites']}] {ligne['reponse']}")


def main(arguments: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    journal, pannes = JournalDeMesure("journal_trois_formulations.jsonl"), 0
    if demandes := demandes_a_poser(arguments):
        # L'attente entre deux appels ne doit pas compter comme du temps de réponse : la durée est élargie, ici seulement.
        modele, limites, deja = Cadence(lire_cle()), Limites(secondes=600.0), valables(journal)
        with closing(ouvrir_base()) as base:
            for numero, version, texte in (d for d in demandes if d[:2] not in deja):
                journal.etiquette = {"description": numero, "version": version}
                if version == "A":
                    un, deux = ancienne_version()
                    with un, deux:
                        resultat = repondre(texte, modele=modele, base=base, journal=journal, limites=limites)
                else:
                    resultat = repondre(texte, modele=modele, base=base, journal=journal, limites=limites)
                print(numero, version, resultat.etat, resultat.statut or "")
                pannes = pannes + 1 if resultat.etat == "panne" else 0
                if pannes == PANNES_DE_SUITE:
                    print("Trois pannes de suite, arrêt :", journal.lire()[-1]["panne"])
                    return 1
    bilan(valables(journal))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
