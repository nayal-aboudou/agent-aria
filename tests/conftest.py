"""Le fichier officiel, relu sans aucune fonction du chargement : il sert de référence indépendante."""

import csv
import io

import pytest

from agent_aria.telechargement import DOSSIER_BRUT, SOURCE, Source

FICHIER = DOSSIER_BRUT / Source.lire(SOURCE).fichier_local


@pytest.fixture(scope="session")
def officiel():
    texte = FICHIER.read_bytes().decode("cp1252")
    fiches = {}
    for fiche in csv.DictReader(io.StringIO(texte[texte.index("Titre;") :], newline=""), delimiter=";"):
        fiches.setdefault(int(fiche["ARIA Number"]), fiche)
    return fiches
