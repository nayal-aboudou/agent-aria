"""T-23 : le texte d'un refus vient du programme, et n'affirme une absence que si un outil l'a vérifiée."""

from contextlib import closing

import pytest
from conftest import trois
from test_agent import FauxModele, dit, outil
from test_ingestion import construire, fichier, ligne

from agent_aria.agent import repondre
from agent_aria.journal import Journal
from agent_aria.recherche import ouvrir_base
from agent_aria.refus import RAPPEL, SANS_RECHERCHE

REFUS = dit("STATUT : REFUS\nLa base ne contient aucun accident de ce type, voir ARIA 99999.")


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    chemin, _ = construire(fichier(ligne("11111"), ligne("22222", Titre="Fuite", Contenu="Une fuite de chlore.")), tmp_path_factory.mktemp("refus"))
    with closing(ouvrir_base(chemin)) as connexion:
        yield connexion


@pytest.fixture
def refuser(base, tmp_path):
    journal = Journal(tmp_path / "j.jsonl")

    def lancer(*tours):
        resultat = repondre("Une question ?", modele=FauxModele(*tours, REFUS), base=base, journal=journal)
        assert (resultat.etat, resultat.statut, resultat.cites) == ("acceptee", "REFUS", ())
        assert "aucun accident de ce type" not in resultat.texte and "99999" not in resultat.texte
        assert "aucun accident de ce type" in journal.lire()[-1]["refus_du_modele"]  # gardé pour comprendre après coup
        return resultat.texte

    return lancer


def test_numero_absent(refuser):
    texte = refuser(outil("lire_fiche", numero_aria=70123))
    assert "- Le numéro ARIA 70123 n'existe pas dans la base." in texte and RAPPEL not in texte


def test_lieu_inconnu(refuser):
    assert "- Aucun accident n'est enregistré sous le nom de pays « Comores »." in refuser(outil("compter", pays="Comores"))


def test_mots_absents_de_toutes_les_fiches(refuser):
    recherches = [trois("Montgolfière"), trois("montgolfiere"), trois("ballon, nacelle", annee_min=2010)]
    texte = refuser(*(outil("chercher_accidents", **r) for r in recherches))
    assert "- Aucune fiche ne contient le mot exact « montgolfière »." in texte
    assert "- Aucune fiche ne contient un seul de ces mots exacts : ballon, nacelle, à partir de 2010." in texte
    assert texte.endswith(RAPPEL) and "montgolfiere" not in texte


def test_que_des_mots_vides_ne_prouvent_rien(refuser):
    assert "Aucune fiche" not in refuser(outil("chercher_accidents", **trois("quel accident ?")))


def test_recherche_sans_suite_fiche_lue_et_comptage(refuser):
    chlore = outil("chercher_accidents", **trois("chlore") | {"mots_techniques": "Cl2 toxique"}, pays="France")
    texte = refuser(chlore, chlore, outil("lire_fiche", numero_aria=22222), outil("compter", pays="France"))
    assert texte.count("- « chlore » puis « Cl2 toxique » (pays : France)") == 1
    assert "- ARIA 22222 : Fuite" in texte and "- 2 accidents (pays : FRANCE)" in texte
    assert "Aucune fiche" not in texte and "vérifié" not in texte


def test_demande_mal_formee_non_montree(refuser):
    assert refuser(outil("lire_fiche", numero_aria="abc")) == SANS_RECHERCHE


def test_refus_sans_aucune_recherche(refuser):
    assert refuser() == SANS_RECHERCHE
