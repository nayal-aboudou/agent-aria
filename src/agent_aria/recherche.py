"""C3 : chercher, lire et compter. Avec l'ingestion, c'est le seul endroit du projet qui contient du SQL.

Pour chercher, la description de l'utilisateur est réduite à ses mots, sans les mots vides comme « le » ou « dans ». Une fiche est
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
GROUPES_MAX = 30

# Ce qu'on peut compter ou filtrer. Les colonnes contiennent une seule valeur, les champs à libellés plusieurs.
COLONNES = ("annee", "pays", "departement", "commune")
CHAMPS_A_LIBELLES = {"type_accident": "type_accident", "type_evenement": "type_evenement", "cause": "causes", "consequence": "consequences"}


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


def mots_utiles(description: str) -> list[str]:
    return [mot for mot in mots(description) if mot not in MOTS_VIDES and len(mot) > 1]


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


def requete_plein_texte(description: str) -> str:
    """« Le feu d'un silo » donne « "feu" OR "silo" ». Chaque mot est entre guillemets : ce n'est jamais une commande FTS5."""
    return " OR ".join(f'"{mot}"' for mot in mots_utiles(description))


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


def autre_nombre(base: sqlite3.Connection, description: str) -> dict[str, str]:
    """Mots absents de toutes les fiches, mais présents au pluriel ou au singulier : {"violon": "violons"} (ADR-0011)."""

    def existe(mot: str) -> bool:
        return base.execute("SELECT 1 FROM accident_fts WHERE accident_fts MATCH ? LIMIT 1", (f'"{mot}"',)).fetchone() is not None

    return {mot: autre for mot in mots_utiles(description) if not existe(mot) for autre in formes(mot)[1:] if existe(autre)}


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


def lire(base: sqlite3.Connection, numero: int) -> dict | None:
    """Toutes les colonnes d'une fiche, ou None si ce numéro n'est pas dans la base."""
    curseur = base.execute("SELECT * FROM accident WHERE numero_aria = ?", (numero,))
    ligne = curseur.fetchone()
    return None if ligne is None else dict(zip((c[0] for c in curseur.description), ligne))


def du_jour(base: sqlite3.Connection, mois_jour: str, limite: int = 7) -> tuple[int, list[dict]]:
    """Nombre d'accidents survenus un « 12-30 », toutes années confondues, et les plus hauts sur l'échelle européenne, par année.

    L'échelle est toujours écrite « 5H, 0En, 0Ec, 1M », un seul chiffre par indice : les positions sont fixes. On classe sur
    l'indice le plus haut, puis sur la somme des quatre.
    """
    indices = [f"CAST(substr(echelle, {position}, 1) AS INTEGER)" for position in (1, 5, 10, 15)]
    (total,) = base.execute("SELECT count(*) FROM accident WHERE substr(date, 6) = ?", (mois_jour,)).fetchone()
    curseur = base.execute(
        "SELECT numero_aria, titre, date, commune, pays, echelle, url FROM accident WHERE substr(date, 6) = ? AND echelle IS NOT NULL "
        f"ORDER BY max({', '.join(indices)}) DESC, {' + '.join(indices)} DESC, numero_aria LIMIT ?",
        (mois_jour, limite),
    )
    noms = [colonne[0] for colonne in curseur.description]
    return total, sorted((dict(zip(noms, ligne)) for ligne in curseur), key=lambda fiche: (fiche["date"], fiche["numero_aria"]))


def valeurs(base: sqlite3.Connection, colonne: str) -> list[str]:
    """Valeurs présentes dans la base pour le pays, le département ou la commune."""
    if colonne not in COLONNES:
        raise ValueError(f"colonne inconnue : {colonne}")
    return [v for (v,) in base.execute(f"SELECT DISTINCT {colonne} FROM accident WHERE {colonne} IS NOT NULL ORDER BY 1")]


def provenance(base: sqlite3.Connection) -> tuple[str, str]:
    """Version du fichier officiel et son empreinte SHA-256."""
    return base.execute("SELECT version_source, sha256 FROM ingestion").fetchone()


@dataclass(frozen=True)
class Comptage:
    total: int
    groupes: list[tuple[str | int, int]]  # du plus grand au plus petit
    autres_groupes: int  # nombre de groupes non affichés
    remplissage: dict[str, tuple[int, int]]  # champ -> (fiches où il est renseigné, fiches où il est vide)


def compter(
    base: sqlite3.Connection,
    *,
    annee_min: int | None = None,
    annee_max: int | None = None,
    egal: dict[str, list[str]] | None = None,
    regrouper_par: str | None = None,
) -> Comptage:
    """Nombre de fiches qui remplissent tous les filtres. `egal` associe à chaque champ les écritures acceptées de sa valeur.

    Pour chaque champ utilisé, on compte aussi les fiches où il est vide, sans tenir compte du filtre sur ce champ : c'est la
    règle R4 de DOC-05. « Vide » veut dire non renseigné, jamais « non ».
    """
    conditions = {champ: _condition(champ, len(ecritures)) for champ, ecritures in (egal or {}).items()}
    parametres: dict[str, tuple] = {champ: tuple(ecritures) for champ, ecritures in (egal or {}).items()}
    for nom, condition, valeur in (("annee_min", "annee >= ?", annee_min), ("annee_max", "annee <= ?", annee_max)):
        if valeur is not None:
            conditions[nom], parametres[nom] = condition, (valeur,)

    def filtre(sauf: str | None = None) -> tuple[str, list]:
        gardes = [nom for nom in conditions if nom != sauf]
        return " AND ".join(conditions[nom] for nom in gardes) or "1", [v for nom in gardes for v in parametres[nom]]

    ou, valeurs_ou = filtre()
    (total,) = base.execute(f"SELECT count(*) FROM accident WHERE {ou}", valeurs_ou).fetchone()

    remplissage = {}
    for champ in dict.fromkeys([*(egal or {}), *([regrouper_par] if regrouper_par else [])]):
        if champ == "annee":  # jamais vide
            continue
        sans_lui, valeurs_sans_lui = filtre(sauf=champ)
        colonne = _colonne(champ)
        remplies, toutes = base.execute(f"SELECT count({colonne}), count(*) FROM accident WHERE {sans_lui}", valeurs_sans_lui).fetchone()
        remplissage[champ] = (remplies, toutes - remplies)

    groupes = []
    if regrouper_par in CHAMPS_A_LIBELLES:
        groupes = base.execute(
            f"SELECT libelle, count(*) FROM libelle WHERE champ = ? AND numero_aria IN (SELECT numero_aria FROM accident WHERE {ou}) "
            "GROUP BY libelle ORDER BY 2 DESC, 1",
            [CHAMPS_A_LIBELLES[regrouper_par], *valeurs_ou],
        ).fetchall()
    elif regrouper_par:
        colonne = _colonne(regrouper_par)
        groupes = base.execute(
            f"SELECT {colonne}, count(*) FROM accident WHERE {ou} AND {colonne} IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1", valeurs_ou
        ).fetchall()
    return Comptage(total, groupes[:GROUPES_MAX], max(0, len(groupes) - GROUPES_MAX), remplissage)


def _colonne(champ: str) -> str:
    """Nom de colonne tiré d'une liste fermée : aucun texte reçu de l'extérieur n'entre dans le SQL."""
    if champ in COLONNES:
        return champ
    return CHAMPS_A_LIBELLES[champ]


def _condition(champ: str, nombre: int) -> str:
    marques = ", ".join("?" * nombre)
    if champ in CHAMPS_A_LIBELLES:
        return f"numero_aria IN (SELECT numero_aria FROM libelle WHERE champ = '{CHAMPS_A_LIBELLES[champ]}' AND libelle IN ({marques}))"
    return f"{_colonne(champ)} IN ({marques})"
