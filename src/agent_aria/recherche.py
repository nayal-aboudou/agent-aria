"""C3 : la recherche. Avec l'ingestion, c'est le seul endroit du projet qui contient du SQL.

La description de l'utilisateur est réduite à ses mots, sans les mots vides comme « le » ou « dans ». Une fiche est
retenue si elle contient au moins un de ces mots. BM25 classe ensuite les fiches : un mot rare compte plus qu'un mot
fréquent, et un texte court plus qu'un texte long. Les réglages essayés et leurs mesures sont dans DOC-07.
"""

import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from agent_aria.ingestion import BASE

LIMITE_MAX = 10
MOTS_EXTRAIT = 40


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, « œ » écrit « oe » comme dans le fichier officiel (DOC-05)."""
    decompose = unicodedata.normalize("NFD", texte.lower().replace("œ", "oe").replace("æ", "ae"))
    return "".join(c for c in decompose if not unicodedata.combining(c))


def mots(texte: str) -> list[str]:
    """Mots du texte, sans doublon, dans l'ordre. Seuls des lettres et des chiffres en sortent."""
    return list(dict.fromkeys(re.findall(r"[a-z0-9]+", normaliser(texte))))


MOTS_VIDES = frozenset(
    mots(
        """a à ai ait au aux avait avec avoir c ce ceci cela ces cet cette ceux d dans de déjà des du elle elles en entre est
        et été étaient était être eu il ils j je l la le les leur leurs lui m ma mais me même mes moi mon n ne ni nos notre
        nous on ont ou par pas peut peuvent plus plusieurs pour pourquoi qu quand que quel quelle quelles quels qui quoi s sa
        sans se ses si sont son sur t ta te tu un une vers vos votre vous y combien comment fait faite faits passe arrive
        accident accidents"""
    )
)


@dataclass(frozen=True)
class Resultat:
    numero_aria: int
    titre: str
    date: str
    lieu: str
    extrait: str


def ouvrir_base(chemin: Path = BASE) -> sqlite3.Connection:
    """Ouvre la base en lecture seule : toute écriture est refusée par SQLite."""
    return sqlite3.connect(f"{chemin.resolve().as_uri()}?mode=ro", uri=True)


def requete_plein_texte(description: str) -> str:
    """« Le feu d'un silo » donne « "feu" OR "silo" ». Chaque mot est entre guillemets : ce n'est jamais une commande FTS5."""
    utiles = [mot for mot in mots(description) if mot not in MOTS_VIDES and len(mot) > 1]
    return " OR ".join(f'"{mot}"' for mot in utiles)


def chercher(
    base: sqlite3.Connection,
    description: str,
    *,
    annee_min: int | None = None,
    annee_max: int | None = None,
    pays: str | None = None,
    limite: int = LIMITE_MAX,
) -> list[Resultat]:
    """Fiches les plus proches de la description, la meilleure d'abord. Liste vide si aucun mot utile n'est trouvé."""
    requete = requete_plein_texte(description)
    if not requete:
        return []
    filtres = {
        "annee >= ?": annee_min,
        "annee <= ?": annee_max,
        "pays = ?": None if pays is None else normaliser(pays).upper().strip(),
    }
    actifs = {condition: valeur for condition, valeur in filtres.items() if valeur is not None}
    # Le « + » impose l'ordre : la recherche d'abord, le filtre ensuite. Sans lui, SQLite relance la recherche pour chaque
    # fiche du filtre, et met des minutes au lieu de millisecondes (DOC-07).
    restriction = f"AND +rowid IN (SELECT numero_aria FROM accident WHERE {' AND '.join(actifs)})" if actifs else ""
    # On classe toutes les fiches trouvées, puis on lit le texte des seules fiches gardées, une par une.
    gardees = base.execute(
        f"SELECT rowid FROM accident_fts WHERE accident_fts MATCH ? {restriction} ORDER BY rank LIMIT ?",
        (requete, *actifs.values(), max(1, min(limite, LIMITE_MAX))),
    ).fetchall()
    return [_resultat(base, requete, numero) for (numero,) in gardees]


def _resultat(base: sqlite3.Connection, requete: str, numero: int) -> Resultat:
    titre, date, commune, pays = base.execute(
        "SELECT titre, date, commune, pays FROM accident WHERE numero_aria = ?", (numero,)
    ).fetchone()
    (extrait,) = base.execute(
        f"SELECT snippet(accident_fts, 2, '', '', ' … ', {MOTS_EXTRAIT}) FROM accident_fts WHERE accident_fts MATCH ? AND rowid = ?",
        (requete, numero),
    ).fetchone()
    lieu = ", ".join(x for x in (commune, pays) if x) or "lieu inconnu"
    return Resultat(numero, titre, date, lieu, " ".join(extrait.split()))
