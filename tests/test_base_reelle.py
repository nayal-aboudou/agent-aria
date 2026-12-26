"""T-19 : la vraie base contient exactement le fichier officiel.

Le fichier est relu ici d'une autre façon que dans le chargement (d'un seul bloc, sans ses fonctions). Ces tests sont
ignorés tant que les données n'ont pas été téléchargées et chargées.
"""

import csv
import io
import re
import sqlite3
from contextlib import closing

import pytest

from agent_aria.ingestion import BASE, COPIES
from agent_aria.telechargement import DOSSIER_BRUT, SOURCE, Source

FICHIER = DOSSIER_BRUT / Source.lire(SOURCE).fichier_local
pytestmark = pytest.mark.skipif(not (BASE.exists() and FICHIER.exists()), reason="données ARIA absentes")


@pytest.fixture(scope="module")
def base():
    with closing(sqlite3.connect(f"{BASE.as_uri()}?mode=ro", uri=True)) as connexion:
        connexion.row_factory = sqlite3.Row
        yield connexion


@pytest.fixture(scope="module")
def officiel():
    texte = FICHIER.read_bytes().decode("cp1252")
    fiches = {}
    for fiche in csv.DictReader(io.StringIO(texte[texte.index("Titre;") :], newline=""), delimiter=";"):
        fiches.setdefault(int(fiche["ARIA Number"]), fiche)
    return fiches


def test_chaque_valeur_vient_du_fichier(base, officiel):
    vues = 0
    for accident in base.execute("SELECT * FROM accident"):
        brut = officiel[accident["numero_aria"]]
        for colonne, origine in COPIES.items():
            assert (accident[colonne] or "") == brut[origine], (accident["numero_aria"], colonne)
        assert accident["date"].replace("-", "/") == brut["Date"]
        assert accident["annee"] == int(brut["Date"][:4])
        for colonne, origine in (("pays", "Pays"), ("departement", "Department"), ("commune", "Town")):
            assert accident[colonne] == (None if brut[origine] in ("", "NC", "00") else brut[origine])
        vues += 1
    assert vues == len(officiel) == 65_760


def test_ligne_source_mene_a_la_bonne_ligne(base):
    lignes = FICHIER.read_bytes().split(b"\n")
    for numero, ligne in base.execute("SELECT numero_aria, ligne_source FROM accident"):
        assert f";{numero};".encode() in lignes[ligne - 1]


def test_rejets(base):
    rejets = base.execute("SELECT raison FROM rejet").fetchall()
    assert len(rejets) == 2
    assert all("64720" in r["raison"] for r in rejets)


@pytest.mark.parametrize(
    "champ, origine, libelle",
    [
        ("type_evenement", "Event type", "Incendie"),
        ("type_evenement", "Event type", "Explosion"),
        ("type_accident", "Accident type", "TMDROUTE"),
        ("causes", "Root causes", "Organisation des contrôles"),
        ("consequences", "Consequences", "MORTS"),
    ],
)
def test_comptage_par_libelle(base, officiel, champ, origine, libelle):
    attendu = sum(libelle in fiche[origine].split(",") for fiche in officiel.values())
    obtenu = base.execute("SELECT count(*) FROM libelle WHERE champ = ? AND libelle = ?", (champ, libelle)).fetchone()[0]
    assert obtenu == attendu > 0


def test_toute_valeur_remplie_a_un_libelle(base):
    for champ in ("type_evenement", "type_accident", "causes", "consequences"):
        remplies = base.execute(f"SELECT count(*) FROM accident WHERE {champ} IS NOT NULL").fetchone()[0]
        etiquetees = base.execute("SELECT count(DISTINCT numero_aria) FROM libelle WHERE champ = ?", (champ,)).fetchone()[0]
        assert remplies == etiquetees


def test_index_plein_texte_complet(base, officiel):
    trouves = base.execute("SELECT count(*) FROM accident_fts WHERE accident_fts MATCH '\"methaniseur\"'").fetchone()[0]
    mot = re.compile(r"\bm[eé]thaniseur\b", re.IGNORECASE)
    attendu = sum(any("thaniseur" in fiche[c].lower() and mot.search(fiche[c]) for c in ("Titre", "Material", "Contenu")) for fiche in officiel.values())
    assert trouves == attendu > 0
