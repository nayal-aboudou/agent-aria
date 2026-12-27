"""Essai F de DOC-07, non gardé : un index où les pluriels sont ramenés au singulier. « vannes » et « vanne » y sont un seul mot.

L'index est construit en mémoire : la base du projet n'est pas modifiée. Durée : environ 40 secondes.
Lancer : uv run python scripts/essai_singulier_pluriel.py
"""

import re
import sqlite3
import sys
import time
from contextlib import closing
from itertools import islice

from mesurer_recherche import charger_lots, rang, singulier_et_pluriel

from agent_aria.recherche import LIMITE_MAX, MOTS_VIDES, Resultat, _resultat, mots, normaliser, ouvrir_base, requete_plein_texte

IRREGULIERS = {"travaux": "travail", "vitraux": "vitrail"}
MOTIF = re.compile(r"[^\W_]+[sx]\b")
ESSAIS = 3


def singulier(mot: str) -> str:
    """Règle simple, la même pour l'index et pour la recherche. Elle peut se tromper (« temps » donne « temp ») sans rien fausser."""
    if mot in IRREGULIERS:
        return IRREGULIERS[mot]
    if len(mot) <= 3 or mot[-1] not in "sx":
        return mot
    if mot.endswith("aux") and not mot.endswith(("eaux", "yaux")):
        return mot[:-3] + "al"
    return mot[:-1]


def au_singulier(texte: str | None) -> str:
    return MOTIF.sub(lambda trouve: singulier(trouve.group()), (texte or "").lower())


def requete_au_singulier(description: str) -> str:
    utiles = [mot for mot in mots(description) if mot not in MOTS_VIDES and len(mot) > 1]
    return " OR ".join(f'"{mot}"' for mot in dict.fromkeys(map(singulier, utiles)))


def construire_index(base: sqlite3.Connection) -> sqlite3.Connection:
    index = sqlite3.connect(":memory:")
    index.execute(
        "CREATE VIRTUAL TABLE accident_fts USING fts5(titre, matieres, contenu, content='', tokenize='unicode61 remove_diacritics 2')"
    )
    index.executemany(
        "INSERT INTO accident_fts(rowid, titre, matieres, contenu) VALUES (?, ?, ?, ?)",
        (
            (numero, *map(au_singulier, textes))
            for numero, *textes in base.execute("SELECT numero_aria, titre, matieres, contenu FROM accident")
        ),
    )
    return index


def chercher_au_singulier(
    base: sqlite3.Connection,
    index: sqlite3.Connection,
    description: str,
    *,
    annee_min: int | None = None,
    annee_max: int | None = None,
    pays: str | None = None,
    limite: int = LIMITE_MAX,
) -> list[Resultat]:
    """Même contrat que `recherche.chercher`, avec le classement de l'index au singulier."""
    requete = requete_au_singulier(description)
    if not requete:
        return []
    permises = {
        numero
        for (numero,) in base.execute(
            "SELECT numero_aria FROM accident WHERE annee >= ? AND annee <= ? AND (? IS NULL OR pays = ?)",
            (annee_min or 0, annee_max or 9999, *[None if pays is None else normaliser(pays).upper().strip()] * 2),
        )
    }
    classees = index.execute("SELECT rowid FROM accident_fts WHERE accident_fts MATCH ? ORDER BY rank", (requete,))
    gardees = islice((numero for (numero,) in classees if numero in permises), max(1, min(limite, LIMITE_MAX)))
    # L'extrait vient du vrai texte : on y cherche les mots sous leurs deux formes, y compris « travail » et « travaux ».
    autres = [pluriel for pluriel, un in IRREGULIERS.items() if f'"{un}"' in requete]
    return [_resultat(base, singulier_et_pluriel(" ".join([description, requete, *autres])), numero) for numero in list(gardees)]


def duree(base: sqlite3.Connection, requete: str) -> float:
    """Classement seul, en millisecondes. Meilleur de trois essais, pour ne pas mesurer un PC occupé ailleurs."""
    temps = []
    for _ in range(ESSAIS):
        debut = time.perf_counter()
        base.execute("SELECT rowid FROM accident_fts WHERE accident_fts MATCH ? ORDER BY rank LIMIT 10", (requete,)).fetchall()
        temps.append((time.perf_counter() - debut) * 1000)
    return min(temps)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    with closing(ouvrir_base()) as base, closing(construire_index(base)) as index:
        lots = charger_lots(base)
        methodes = {"B. gardé": (base, requete_plein_texte), "F. index au singulier": (index, requete_au_singulier)}
        for lot, cas in lots.items():
            for nom, (source, preparer) in methodes.items():
                rangs = [rang(source, preparer(texte), "1, 1, 1", bonnes) for texte, bonnes in cas]
                dix, cinquante = (sum(r is not None and r <= n for r in rangs) for n in (10, 50))
                print(f"{lot:12} {nom:22} 10 premiers : {dix:2}/{len(cas)}   50 premiers : {cinquante:2}/{len(cas)}   {rangs}")
        for nom, (source, preparer) in methodes.items():
            temps = [duree(source, preparer(texte)) for cas in lots.values() for texte, _ in cas]
            print(f"Durée {nom} : {sum(temps) / len(temps):.0f} ms en moyenne, {max(temps):.0f} ms au plus")
    return 0


if __name__ == "__main__":
    sys.exit(main())
