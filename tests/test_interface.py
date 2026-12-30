"""C10 : la commande affiche la réponse, ses fiches et son coût."""

import pytest
from test_agent import FauxModele, dit, outil
from test_ingestion import construire, fichier, ligne

from agent_aria import interface
from agent_aria.journal import Journal
from agent_aria.modele_gemini import CleAbsente
from agent_aria.recherche import ouvrir_base


@pytest.fixture
def poser(monkeypatch, tmp_path):
    chemin, _ = construire(fichier(ligne("11111", Titre="Incendie de silo")), tmp_path)
    monkeypatch.setattr(interface, "ouvrir_base", lambda: ouvrir_base(chemin))
    monkeypatch.setattr(interface, "Journal", lambda: Journal(tmp_path / "j.jsonl"))
    monkeypatch.setattr(interface, "lire_cle", lambda: "cle")

    def lancer(*tours):
        monkeypatch.setattr(interface, "Gemini", lambda cle: FauxModele(*tours))
        return interface.principal(["Un silo", "a-t-il pris feu ?"])

    return lancer


def test_reponse_affichee_avec_ses_fiches(poser, capsys):
    assert poser(outil("lire_fiche", numero_aria=11111), dit("STATUT : SOURCES\nOui (ARIA 11111).")) == 0
    sortie = capsys.readouterr().out
    assert "[acceptee, SOURCES]" in sortie and "ARIA 11111 : Incendie de silo" in sortie and "2 tours, 1 appels" in sortie and "BARPI" in sortie


def test_reponse_bloquee(poser, capsys):
    assert poser(dit("STATUT : SOURCES\nOui (ARIA 99999).")) == 1
    assert "99999" not in capsys.readouterr().out


def test_sans_cle_ni_question(monkeypatch, capsys):
    def absente():
        raise CleAbsente("Aucune clé Gemini.")

    monkeypatch.setattr(interface, "lire_cle", absente)
    assert interface.principal(["question"]) == 2 and "Aucune clé" in capsys.readouterr().out
    assert interface.principal([]) == 2 and "Usage" in capsys.readouterr().out


def test_sans_base(poser, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(interface, "ouvrir_base", lambda: ouvrir_base(tmp_path / "absente.sqlite"))
    assert poser() == 2
    sortie = capsys.readouterr().out
    assert "agent_aria.telechargement" in sortie and "agent_aria.ingestion" in sortie
    assert not (tmp_path / "absente.sqlite").exists()
