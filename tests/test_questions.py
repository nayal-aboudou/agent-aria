"""T-20 : les 45 questions sont justes selon la base, et le contrôle attrape les erreurs semées exprès."""

import copy
import sqlite3
from contextlib import closing

import pytest
from verifier_questions import charger_descriptions, charger_nouvelles, charger_questions, fiches_acceptees, verifier, verifier_descriptions

from agent_aria.ingestion import BASE

pytestmark = pytest.mark.skipif(not BASE.exists(), reason="base ARIA absente")


@pytest.fixture(scope="module")
def base():
    with closing(sqlite3.connect(f"{BASE.as_uri()}?mode=ro", uri=True)) as connexion:
        yield connexion


def question(lots, lot, genre, cle="id"):
    return next(q for q in lots[lot] if q["type"] == genre and cle in q)


def test_les_45_questions_sont_justes(base):
    assert verifier(charger_questions(), base) == []


ERREURS = {
    "mauvais comptage": (lambda l: question(l, "examen", "compter").update(valeur=1), "la base donne"),
    "preuve inventée": (lambda l: question(l, "examen", "lire")["preuves"].append("licorne"), "preuve absente"),
    "fiche inexistante": (lambda l: question(l, "examen", "trouver", "fiches").update(fiches=[70123]), "absente de la base"),
    "aucune fiche": (lambda l: question(l, "examen", "trouver", "fiches").update(fiches=[]), "absente de la base"),
    "sujet présent": (
        lambda l: question(l, "examen", "rien", "sql_vide").update(sql_vide="SELECT count(*) FROM accident"),
        "contient quelque chose",
    ),
    "question en double": (lambda l: l["examen"][0].update(question=l["reglage"][0]["question"]), "question en double"),
    "numéro en double": (lambda l: l["examen"][0].update(id=l["reglage"][0]["id"]), "id en double"),
    "question manquante": (lambda l: l["examen"].pop(), "répartition par type"),
}


@pytest.mark.parametrize("nom", ERREURS)
def test_une_erreur_semee_est_attrapee(base, nom):
    lots = copy.deepcopy(charger_questions())
    abimer, message = ERREURS[nom]
    abimer(lots)
    assert any(message in erreur for erreur in verifier(lots, base))


def test_une_fiche_du_reglage_ne_revient_pas_dans_l_examen(base):
    lots = copy.deepcopy(charger_questions())
    numero = fiches_acceptees(question(lots, "reglage", "trouver", "fiches"), base)[0]
    question(lots, "examen", "rien").update(attendu=f"Voir la fiche ARIA {numero}.")
    assert f"fiche {numero} utilisée dans les deux lots" in verifier(lots, base)


def test_les_descriptions_de_recherche_sont_justes(base):
    assert verifier_descriptions(charger_descriptions() + charger_nouvelles(), charger_questions(), base) == []


@pytest.mark.parametrize("numero, message", [(70123, "absente de la base"), (15598, "déjà utilisée"), (24846, "deux descriptions")])
def test_une_mauvaise_description_est_attrapee(base, numero, message):
    descriptions = copy.deepcopy(charger_descriptions())
    descriptions[0]["fiches"] = [numero]
    assert any(message in erreur for erreur in verifier_descriptions(descriptions, charger_questions(), base))
