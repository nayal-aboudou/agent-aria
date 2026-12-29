"""Contrôle les 45 questions d'évaluation et les 54 descriptions de recherche contre la base.

Écrit ensuite la version lisible, `evaluation/questions.md`.

Aucune IA : les comptages sont refaits en SQL, et chaque preuve doit être écrite dans la fiche visée.
Lancer : uv run python scripts/verifier_questions.py
"""

import json
import re
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from functools import cache

from agent_aria.ingestion import BASE
from agent_aria.telechargement import RACINE

DOSSIER = RACINE / "evaluation"
ATTENDU = {
    "reglage": {"trouver": 6, "compter": 4, "lire": 2, "rien": 3},
    "examen": {"trouver": 12, "compter": 8, "lire": 5, "rien": 5},
}
TITRES = {"trouver": "Trouver des cas proches", "compter": "Compter", "lire": "Lire une fiche", "rien": "Refuser, car la base ne sait pas"}


def charger_questions() -> dict[str, list[dict]]:
    return {lot: json.loads((DOSSIER / f"{lot}.json").read_text(encoding="utf-8")) for lot in ATTENDU}


@cache
def lire_base(base: sqlite3.Connection, sql: str) -> list[tuple]:
    """La base est ouverte en lecture seule : la même requête donne toujours le même résultat."""
    return base.execute(sql).fetchall()


def fiches_acceptees(question: dict, base: sqlite3.Connection) -> list[int]:
    if "fiches_sql" in question:
        return [numero for (numero,) in lire_base(base, question["fiches_sql"])]
    return question.get("fiches", [])


def fiches_concernees(question: dict, base: sqlite3.Connection) -> set[int]:
    """Fiches acceptées, plus tout numéro ARIA (cinq chiffres) écrit dans la question ou la réponse attendue."""
    ecrites = re.findall(r"\b\d{5}\b", question["question"] + " " + question["attendu"])
    return {*fiches_acceptees(question, base), *map(int, ecrites)}


def verifier(lots: dict[str, list[dict]], base: sqlite3.Connection) -> list[str]:
    erreurs = []
    toutes = [q for questions in lots.values() for q in questions]
    for lot, questions in lots.items():
        if Counter(q["type"] for q in questions) != ATTENDU[lot]:
            erreurs.append(f"{lot} : répartition par type différente de celle du cadrage")
    for cle in ("id", "question"):
        erreurs += [f"{cle} en double : {x}" for x, n in Counter(q[cle] for q in toutes).items() if n > 1]
    visees = {lot: {n for q in questions for n in fiches_concernees(q, base)} for lot, questions in lots.items()}
    erreurs += [f"fiche {n} utilisée dans les deux lots" for n in sorted(visees["reglage"] & visees["examen"])]

    for q in toutes:
        if q["type"] == "compter":
            ligne = lire_base(base, q["sql"])[0]
            obtenu = ligne[0] if len(ligne) == 1 else list(ligne)
            if obtenu != q["valeur"]:
                erreurs.append(f"{q['id']} : la base donne {obtenu}, la question attend {q['valeur']}")
        elif q["type"] == "rien":
            if "sql_vide" in q and lire_base(base, q["sql_vide"])[0][0] != 0:
                erreurs.append(f"{q['id']} : la base contient quelque chose sur ce sujet")
        else:
            acceptees = fiches_acceptees(q, base)
            textes = [base.execute("SELECT contenu FROM accident WHERE numero_aria = ?", (n,)).fetchone() for n in acceptees]
            if not textes or None in textes:
                erreurs.append(f"{q['id']} : fiche visée absente de la base")
                continue
            for (texte,) in textes:
                propre = " ".join(texte.split()).lower()
                erreurs += [f"{q['id']} : preuve absente de la fiche : {p}" for p in q.get("preuves", []) if p.lower() not in propre]
    return erreurs


def charger_descriptions() -> list[dict]:
    return json.loads((DOSSIER / "recherche.json").read_text(encoding="utf-8"))


def charger_nouvelles() -> list[dict]:
    """Les 30 descriptions d'ADR-0012, écrites après l'examen. Elles ne servent qu'à une seule mesure."""
    return json.loads((DOSSIER / "recherche_nouvelle.json").read_text(encoding="utf-8"))


def verifier_descriptions(descriptions: list[dict], lots: dict[str, list[dict]], base: sqlite3.Connection) -> list[str]:
    """Chaque description vise une fiche qui existe, une seule fois, et qui ne sert à aucune des 45 questions."""
    prises = {n for questions in lots.values() for q in questions for n in fiches_concernees(q, base)}
    vues = Counter(n for d in descriptions for n in d["fiches"])
    erreurs = [f"fiche {n} visée par deux descriptions" for n, fois in vues.items() if fois > 1]
    for d in descriptions:
        for n in d["fiches"]:
            if not base.execute("SELECT 1 FROM accident WHERE numero_aria = ?", (n,)).fetchone():
                erreurs.append(f"{d['id']} : fiche {n} absente de la base")
            if n in prises:
                erreurs.append(f"{d['id']} : fiche {n} déjà utilisée par une question")
    return erreurs


def version_lisible(lots: dict[str, list[dict]], descriptions: list[dict], nouvelles: list[dict], base: sqlite3.Connection) -> str:
    morceaux = ["# Questions d'évaluation", "", "Fichier écrit par `scripts/verifier_questions.py`. Ne pas le modifier à la main."]
    for lot, nom in (("reglage", "Réglage : 15 questions"), ("examen", "Examen : 30 questions, une seule fois")):
        morceaux += ["", f"## {nom}"]
        for genre, titre in TITRES.items():
            morceaux += ["", f"### {titre}", "", "| N° | Question | Réponse attendue | Fiches |", "|---|---|---|---|"]
            for q in (x for x in lots[lot] if x["type"] == genre):
                fiches = fiches_acceptees(q, base)
                visees = ", ".join(map(str, fiches)) if len(fiches) <= 4 else f"une parmi {len(fiches)}"
                morceaux.append(f"| {q['id']} | {q['question']} | {q['attendu']} | {visees} |")
    for titre, lot in (
        ("Recherche seule : 24 descriptions avec d'autres mots que la fiche", descriptions),
        ("Recherche améliorée (ADR-0012) : 30 nouvelles descriptions, une seule mesure", nouvelles),
    ):
        morceaux += ["", f"## {titre}", "", "| N° | Description | Fiche |", "|---|---|---|"]
        morceaux += [f"| {d['id']} | {d['question']} | {', '.join(map(str, d['fiches']))} |" for d in lot]
    return "\n".join(morceaux) + "\n"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    lots, descriptions, nouvelles = charger_questions(), charger_descriptions(), charger_nouvelles()
    with closing(sqlite3.connect(f"{BASE.as_uri()}?mode=ro", uri=True)) as base:
        erreurs = verifier(lots, base) + verifier_descriptions(descriptions + nouvelles, lots, base)
        for erreur in erreurs:
            print("ERREUR", erreur)
        if erreurs:
            return 1
        (DOSSIER / "questions.md").write_text(version_lisible(lots, descriptions, nouvelles, base), encoding="utf-8", newline="\n")
    print(f"OK : {sum(map(len, lots.values()))} questions et {len(descriptions + nouvelles)} descriptions contrôlées dans la base")
    return 0


if __name__ == "__main__":
    sys.exit(main())
