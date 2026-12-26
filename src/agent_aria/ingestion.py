"""C1, seconde partie : charger le fichier officiel dans une base SQLite (C2).

Rien ne disparaît en silence : chaque ligne lue est soit chargée, soit rangée dans REJET avec sa raison (règle R1 de
DOC-05). La base ne contient pas l'heure du chargement : deux exécutions donnent donc le même fichier, octet par octet.
"""

import csv
import datetime
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

from agent_aria.telechargement import DOSSIER_BRUT, RACINE, SOURCE

LIBELLES = RACINE / "sources" / "libelles.json"
BASE = RACINE / "data" / "aria.sqlite"
ENCODAGE = "cp1252"
LIGNES_AVANT_ENTETE = 7

# Colonne de la base -> colonne du fichier officiel. Les autres champs demandent un traitement et sont lus à part.
COPIES = {
    "titre": "Titre",
    "type_publication": "Publication type",
    "activite": "NAF Code",
    "type_accident": "Accident type",
    "type_evenement": "Event type",
    "matieres": "Material",
    "equipements": "Equipements",
    "classes_danger": "Danger class",
    "causes": "Root causes",
    "perturbations": "Disturbances",
    "consequences": "Consequences",
    "echelle": "European scale",
    "url": "URL",
    "contenu": "Contenu",
}
LIEUX = {"pays": "Pays", "departement": "Department", "commune": "Town"}
LIEU_INCONNU = {"", "NC", "00"}
ENTETE = {"ARIA Number", "Date", *COPIES.values(), *LIEUX.values()}

SCHEMA = """
CREATE TABLE ingestion (
    version_source TEXT NOT NULL, url TEXT NOT NULL, sha256 TEXT NOT NULL,
    lignes_lues INTEGER NOT NULL, lignes_chargees INTEGER NOT NULL, lignes_rejetees INTEGER NOT NULL
) STRICT;
CREATE TABLE accident (
    numero_aria INTEGER PRIMARY KEY, ligne_source INTEGER NOT NULL UNIQUE,
    date TEXT NOT NULL, annee INTEGER NOT NULL,
    pays TEXT, departement TEXT, commune TEXT,
    titre TEXT NOT NULL, type_publication TEXT, activite TEXT, type_accident TEXT, type_evenement TEXT, matieres TEXT,
    equipements TEXT, classes_danger TEXT, causes TEXT, perturbations TEXT, consequences TEXT, echelle TEXT, url TEXT,
    contenu TEXT NOT NULL
) STRICT;
CREATE INDEX accident_pays_annee ON accident (pays, annee);
CREATE TABLE libelle (
    champ TEXT NOT NULL, libelle TEXT NOT NULL, numero_aria INTEGER NOT NULL REFERENCES accident,
    PRIMARY KEY (champ, libelle, numero_aria)
) STRICT, WITHOUT ROWID;
CREATE TABLE rejet (ligne_source INTEGER PRIMARY KEY, raison TEXT NOT NULL, texte_brut TEXT NOT NULL) STRICT;
CREATE VIRTUAL TABLE accident_fts USING fts5(
    titre, matieres, contenu, content='accident', content_rowid='numero_aria', tokenize='unicode61 remove_diacritics 2'
);
"""


class ChargementImpossible(Exception):
    """Le fichier ne correspond pas à ce qui est attendu : aucune base n'est produite."""


class LigneRefusee(Exception):
    """Une seule ligne pose problème : elle va dans REJET."""


def decouper(valeur: str, francais: list[str], anglais: list[str]) -> list[str]:
    """« Incendie,Rejet prolongé,Fire,Extended Release » donne ["Incendie", "Rejet prolongé"].

    Certains libellés contiennent une virgule : on reconnaît donc des libellés entiers, du plus long au plus court.
    """
    connus = sorted({*francais, *anglais}, key=len, reverse=True)
    trouves, reste = [], valeur
    while reste:
        libelle = next((x for x in connus if reste == x or reste.startswith(x + ",")), None)
        if libelle is None:
            raise ChargementImpossible(f"libellé inconnu au début de « {reste[:80]} »")
        if libelle in francais and libelle not in trouves:
            trouves.append(libelle)
        reste = reste[len(libelle) + 1 :]
    return trouves


def lire_ligne(ligne: str, entete: list[str]) -> dict:
    try:
        champs = next(csv.reader([ligne], delimiter=";", strict=True))
    except csv.Error as erreur:
        raise LigneRefusee(f"CSV mal formé : {erreur}") from erreur
    if len(champs) != len(entete):
        raise LigneRefusee(f"{len(champs)} colonnes au lieu de {len(entete)}")
    brut = dict(zip(entete, champs))
    if not brut["ARIA Number"].isdecimal():
        raise LigneRefusee("numéro ARIA invalide")
    try:
        date = datetime.datetime.strptime(brut["Date"], "%Y/%m/%d").date()
    except ValueError as erreur:
        raise LigneRefusee("date invalide") from erreur
    if not brut["Titre"].strip() or not brut["Contenu"].strip():
        raise LigneRefusee("titre ou texte vide")
    fiche = {"numero_aria": int(brut["ARIA Number"]), "date": date.isoformat(), "annee": date.year}
    fiche |= {colonne: brut[origine] or None for colonne, origine in COPIES.items()}
    fiche |= {colonne: None if brut[origine].strip() in LIEU_INCONNU else brut[origine] for colonne, origine in LIEUX.items()}
    return fiche


def charger(octets: bytes, source: dict, libelles: dict, destination: Path) -> dict:
    """Construit la base à côté, puis la met en place d'un seul coup. Renvoie les trois comptes."""
    empreinte = hashlib.sha256(octets).hexdigest()
    if empreinte != source["sha256"]:
        raise ChargementImpossible(f"empreinte {empreinte}, attendue {source['sha256']}")
    lignes = octets.decode(ENCODAGE).split("\n")
    entete = next(csv.reader([lignes[LIGNES_AVANT_ENTETE]], delimiter=";"))
    if set(entete) != ENTETE or len(entete) != len(ENTETE):
        raise ChargementImpossible(f"colonnes inattendues : {sorted(set(entete) ^ ENTETE)}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    partielle = destination.with_name(destination.name + ".partiel")
    partielle.unlink(missing_ok=True)
    base = sqlite3.connect(partielle)
    try:
        base.executescript(SCHEMA)
        comptes = _remplir(base, lignes, entete, libelles)
        annoncees = int(lignes[1].split(";")[1])
        if comptes["lues"] != annoncees or comptes["chargees"] + comptes["rejetees"] != comptes["lues"]:
            raise ChargementImpossible(f"comptes incohérents : {comptes}, {annoncees} lignes annoncées par le fichier")
        base.execute(
            "INSERT INTO ingestion VALUES (?, ?, ?, ?, ?, ?)",
            (source["version"], source["url"], empreinte, comptes["lues"], comptes["chargees"], comptes["rejetees"]),
        )
        base.execute("INSERT INTO accident_fts(accident_fts) VALUES ('rebuild')")
        base.execute("INSERT INTO accident_fts(accident_fts) VALUES ('optimize')")
        base.commit()
        base.close()
        partielle.replace(destination)
    finally:
        base.close()
        partielle.unlink(missing_ok=True)
    return comptes


def _remplir(base: sqlite3.Connection, lignes: list[str], entete: list[str], libelles: dict) -> dict:
    comptes = {"lues": 0, "chargees": 0, "rejetees": 0}
    deja_vues: dict[int, int] = {}
    decoupes: dict[tuple[str, str], list[str]] = {}  # les mêmes valeurs reviennent des milliers de fois
    for numero_ligne, ligne in enumerate(lignes[LIGNES_AVANT_ENTETE + 1 :], start=LIGNES_AVANT_ENTETE + 2):
        if not ligne:
            continue
        comptes["lues"] += 1
        try:
            fiche = lire_ligne(ligne, entete)
            numero = fiche["numero_aria"]
            if numero in deja_vues:
                raise LigneRefusee(f"numéro ARIA {numero} déjà chargé depuis la ligne {deja_vues[numero]}")
        except LigneRefusee as refus:
            base.execute("INSERT INTO rejet VALUES (?, ?, ?)", (numero_ligne, str(refus), ligne))
            comptes["rejetees"] += 1
            continue
        deja_vues[numero] = numero_ligne
        fiche["ligne_source"] = numero_ligne
        colonnes = ", ".join(fiche)
        base.execute(f"INSERT INTO accident ({colonnes}) VALUES ({', '.join('?' * len(fiche))})", tuple(fiche.values()))
        for champ, listes in libelles.items():
            cle = (champ, fiche[champ] or "")
            if cle not in decoupes:
                decoupes[cle] = decouper(cle[1], listes["fr"], listes["en"])
            base.executemany("INSERT INTO libelle VALUES (?, ?, ?)", [(champ, x, numero) for x in decoupes[cle]])
        comptes["chargees"] += 1
    return comptes


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    libelles = json.loads(LIBELLES.read_text(encoding="utf-8"))
    try:
        comptes = charger((DOSSIER_BRUT / source["fichier_local"]).read_bytes(), source, libelles, BASE)
    except (ChargementImpossible, OSError, sqlite3.Error) as erreur:
        print(f"ÉCHEC, aucune nouvelle base : {erreur}")
        return 1
    print(f"Lignes lues : {comptes['lues']} = {comptes['chargees']} chargées + {comptes['rejetees']} rejetées")
    print(f"Base : {BASE} ({BASE.stat().st_size / 1e6:.0f} Mo)")
    print(f"Empreinte de la base : {hashlib.sha256(BASE.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
