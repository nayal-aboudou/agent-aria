"""Mesure la recherche seule, sans IA, et compare les réglages essayés (résultats commentés dans DOC-07).

Trois lots, jamais l'examen : les 6 questions « trouver » du réglage, les recherches que l'agent a écrites pour ces 6 questions
(`evaluation/recherches_agent.json`), et les 24 descriptions de `evaluation/recherche.json`.
Lancer : uv run python scripts/mesurer_recherche.py
"""

import json
import sqlite3
import sys
import time
from collections.abc import Callable
from contextlib import closing

from verifier_questions import DOSSIER, charger_descriptions, charger_questions, fiches_acceptees

from agent_aria.recherche import MOTS_VIDES, chercher, mots, ouvrir_base, requete_plein_texte

PROFONDEUR = 1000
FINS = "issements issement ations ation ements ement euses euse eurs eur ees ee es er ez ent e s x".split()


def tous_les_mots(texte: str) -> str:
    return " OR ".join(f'"{mot}"' for mot in mots(texte))


def debuts_de_mots(texte: str) -> str:
    """« chaudières » cherche tout ce qui commence par « chaudier » : les fins de mots françaises sont coupées."""
    morceaux = []
    for mot in (m for m in mots(texte) if m not in MOTS_VIDES and len(m) > 1):
        fin = next((f for f in FINS if mot.endswith(f) and len(mot) - len(f) >= 4), "")
        morceaux.append(f'"{mot[: len(mot) - len(fin)]}"*' if len(mot) > 4 else f'"{mot}"')
    return " OR ".join(dict.fromkeys(morceaux))


def formes(mot: str) -> list[str]:
    """Le mot, puis son autre nombre : « lapin » et « lapins », « cheval » et « chevaux », « tuyau » et « tuyaux »."""
    if mot.isdigit():
        return [mot]
    if mot.endswith(("eaux", "yaux")):
        return [mot, mot[:-1]]
    if mot.endswith("aux"):
        return [mot, mot[:-3] + "al"]
    if mot.endswith("al"):
        return [mot, mot[:-2] + "aux"]
    if mot[-1] in "sx":
        return [mot, mot[:-1]] if len(mot) > 3 else [mot]
    return [mot, mot + ("x" if mot.endswith(("au", "eu")) else "s")]


def singulier_et_pluriel(texte: str) -> str:
    utiles = [mot for mot in mots(texte) if mot not in MOTS_VIDES and len(mot) > 1]
    return " OR ".join(f'"{forme}"' for forme in dict.fromkeys(f for mot in utiles for f in formes(mot)))


REGLAGES: dict[str, tuple[Callable[[str], str], str]] = {
    "A. tous les mots": (tous_les_mots, "1, 1, 1"),
    "B. sans mots vides (gardé)": (requete_plein_texte, "1, 1, 1"),
    "C. B + débuts de mots": (debuts_de_mots, "1, 1, 1"),
    "D. B + titre compté 3 fois": (requete_plein_texte, "3, 1, 1"),
    "E. B + singulier et pluriel": (singulier_et_pluriel, "1, 1, 1"),
}


def rang(base: sqlite3.Connection, requete: str, poids: str, bonnes: set[int]) -> int | None:
    lignes = base.execute(
        f"SELECT rowid FROM accident_fts WHERE accident_fts MATCH ? ORDER BY bm25(accident_fts, {poids}) LIMIT {PROFONDEUR}", (requete,)
    )
    return next((place for place, (numero,) in enumerate(lignes, start=1) if numero in bonnes), None)


def charger_lots(base: sqlite3.Connection) -> dict[str, list[tuple[str, set[int]]]]:
    reglage = [q for q in charger_questions()["reglage"] if q["type"] == "trouver"]
    acceptees = {q["id"]: set(fiches_acceptees(q, base)) for q in reglage}
    recherches = json.loads((DOSSIER / "recherches_agent.json").read_text(encoding="utf-8"))
    return {
        "réglage": [(q["question"], acceptees[q["id"]]) for q in reglage],
        "agent": [(r["description"], acceptees[r["question"]]) for r in recherches],
        "autres mots": [(q["question"], set(q["fiches"])) for q in charger_descriptions()],
    }


def durees(base: sqlite3.Connection, descriptions: list[str], **filtres) -> list[float]:
    temps = []
    for description in descriptions:
        debut = time.perf_counter()
        chercher(base, description, **filtres)
        temps.append((time.perf_counter() - debut) * 1000)
    return temps


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    with closing(ouvrir_base()) as base:
        lots = charger_lots(base)
        for lot, cas in lots.items():
            print(f"\nLot « {lot} », {len(cas)} descriptions : place de la bonne fiche")
            for nom, (preparer, poids) in REGLAGES.items():
                rangs = [rang(base, preparer(texte), poids, bonnes) for texte, bonnes in cas]
                dix, cinquante = (sum(r is not None and r <= n for r in rangs) for n in (10, 50))
                print(f"  {nom:28} 10 premiers : {dix:2}/{len(cas)}   50 premiers : {cinquante:2}/{len(cas)}   {rangs}")
        descriptions = [texte for cas in lots.values() for texte, _ in cas]
        durees(base, descriptions)  # premier passage : le disque remplit la mémoire
        for nom, filtres in {"sans filtre": {}, "France, 2010 à 2020": {"pays": "France", "annee_min": 2010, "annee_max": 2020}}.items():
            temps = durees(base, descriptions, **filtres)
            print(f"\nDurée {nom} : {sum(temps) / len(temps):.0f} ms en moyenne, {max(temps):.0f} ms au plus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
