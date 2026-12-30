"""Bilan de l'essai d'ADR-0012 : trois formulations par recherche retrouvent-elles plus de fiches qu'une seule ?

L'essai est terminé et l'outil a été retiré le 30/12/2026. Ce programme relit seulement le journal, sans aucun appel à Gemini.
L'outil mesuré et le programme qui posait les questions sont dans le commit 9790bb5.

uv run python scripts/essai_trois_formulations.py
"""

import sys

from mesurer_agent import JournalDeMesure, retrouvee, valables
from verifier_questions import charger_descriptions, charger_nouvelles, charger_questions

NOUVELLE = "T2"  # A : une description et 10 fiches ; T1 : première mise au point ; T2 : pays seulement si la question en nomme un
GAIN_DEMANDE = 6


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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    bilan(valables(JournalDeMesure("journal_trois_formulations.jsonl")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
