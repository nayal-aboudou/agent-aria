"""T-08 : l'examen est passé une seule fois, les pannes sont comptées à part, et le programme ne tranche que le certain.

Aucune vraie question d'examen ici : elles sont inventées, avec un faux modèle.
"""

import mesurer_agent
import passer_examen
import pytest
from conftest import trois
from passer_examen import A_LIRE, FAUSSE, JUSTE, ExamenRefuse, JournalExamen, modifications, nombres, notes_finales, noter, poser, premieres_reponses, rapport
from test_agent import FauxModele, base, dit, outil  # noqa: F401  (base est une fixture)

from agent_aria.modele import ModeleIndisponible

SILO = {"id": "X1", "type": "trouver", "question": "Un silo a-t-il pris feu ?", "attendu": "Oui, à Arles.", "fiches": [11111]}
LUNE = {"id": "X2", "type": "rien", "question": "Et sur la Lune ?", "attendu": "Rien dans la base."}
COMBIEN = {"id": "X3", "type": "compter", "question": "Combien en 2019 ?", "attendu": "1 162", "valeur": 1162}
TROUVE = (outil("chercher_accidents", **trois("silo")), dit("STATUT : SOURCES\nOui, à Arles (ARIA 11111)."))
REFUSE = dit("STATUT : REFUS")


@pytest.fixture
def examen(base, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(mesurer_agent, "JOURNAL", tmp_path / "journal.jsonl")

    def passer(*tours, questions=(SILO, LUNE), empreinte="agent-1"):
        journal = JournalExamen("journal_examen.jsonl", FauxModele(*tours))
        poser(list(questions), journal, base, empreinte)
        return journal

    return passer


def reponse(texte="", statut="SOURCES", cites=(), etat="acceptee"):
    return {"etat": etat, "statut": statut, "reponse": texte, "cites": list(cites)}


# Une seule fois


def test_une_question_qui_a_sa_reponse_n_est_jamais_reposee(examen):
    examen(*TROUVE, REFUSE)
    journal = examen(dit("STATUT : SOURCES\nUne meilleure réponse."))
    assert journal.modele.recus == [] and len(journal.lire()) == 2


def test_l_examen_s_arrete_si_l_agent_a_change(examen):
    examen(*TROUVE, REFUSE)
    with pytest.raises(ExamenRefuse, match="ont changé"):
        examen(REFUSE, empreinte="agent-2")


def test_une_panne_est_rejouee_et_comptee_a_part(examen, base):  # noqa: F811
    examen(ModeleIndisponible("quota_exceeded"), REFUSE)
    journal = examen(*TROUVE)
    assert [(x["question_id"], x["etat"]) for x in journal.lire()] == [("X1", "panne"), ("X2", "acceptee"), ("X1", "acceptee")]
    texte, complet = rapport("Examen", [SILO, LUNE], journal.lire(), {}, base)
    assert "rejouées et non comptées : 1" in texte and not complet


def test_trois_pannes_de_suite_arretent_l_examen(examen):
    questions = [SILO | {"id": f"X{n}"} for n in range(5)]
    assert len(examen(ModeleIndisponible("503"), questions=questions).lire()) == 3


def test_un_plantage_de_l_agent_compte_comme_une_erreur_et_n_arrete_pas_l_examen(examen):
    lignes = examen(RuntimeError("bogue"), REFUSE).lire()
    assert [(x["etat"], x["erreur"]) for x in lignes] == [("erreur_interne", "RuntimeError"), ("acceptee", None)]
    assert noter(SILO, premieres_reponses(lignes)["X1"], [11111]).verdict == FAUSSE


def test_un_arret_au_clavier_ne_coute_pas_la_question(examen, monkeypatch):
    def arreter(*_, **__):
        raise KeyboardInterrupt

    with monkeypatch.context() as pendant:
        pendant.setattr(FauxModele, "repondre", arreter)
        with pytest.raises(KeyboardInterrupt):
            examen(REFUSE)
    assert premieres_reponses(examen(*TROUVE, REFUSE).lire())["X1"]["etat"] == "acceptee"


def test_un_fichier_modifie_empeche_l_examen(monkeypatch, capsys):
    monkeypatch.setattr(passer_examen, "modifications", lambda: " M src/agent_aria/agent.py")
    monkeypatch.setattr(passer_examen, "lire_cle", lambda: pytest.fail("aucun appel ne doit être préparé"))
    assert passer_examen.main(["--passer"]) == 1 and "Examen refusé" in capsys.readouterr().out


def test_les_modifications_viennent_de_git():
    assert all(ligne.split()[-1].split("/")[0] in ("src", "scripts", "evaluation") for ligne in modifications().splitlines())


@pytest.mark.parametrize("arguments", [["--essai"], ["--essai", "E01"], ["--essai", "R07", "R99"], ["--passe"], ["--passer", "R07"]])
def test_une_commande_mal_ecrite_ne_lance_rien(arguments, monkeypatch, capsys):
    monkeypatch.setattr(passer_examen, "lire_cle", lambda: pytest.fail("aucun appel ne doit être préparé"))
    assert passer_examen.main(arguments) == 2


# La note


@pytest.mark.parametrize(
    ("question", "ligne", "verdict"),
    [
        (LUNE, reponse(statut="REFUS"), JUSTE),
        (LUNE, reponse("Oui, en 1969.", cites=[11111]), A_LIRE),
        (SILO, reponse(statut="REFUS"), FAUSSE),
        (SILO, reponse("Oui.", cites=[11111]), A_LIRE),  # bonne fiche, mais les faits restent à vérifier
        (SILO, reponse("Oui.", cites=[22222]), A_LIRE),  # peut-être une autre bonne fiche
        (SILO, reponse("12 accidents.", "COMPTAGE"), FAUSSE),
        (SILO, reponse(etat="bloquee", cites=[11111]), FAUSSE),
        (LUNE, reponse(etat="limite", statut=None), FAUSSE),  # se taire par accident n'est pas refuser
        (COMBIEN, reponse("En 2019, 1 162 accidents.", "COMPTAGE"), JUSTE),
        (COMBIEN, reponse("En 2019, 1\u202f162 accidents.", "COMPTAGE"), JUSTE),
        (COMBIEN, reponse("En 2019, 1163 accidents.", "COMPTAGE"), FAUSSE),
        (COMBIEN, reponse("En 2019, 162 accidents.", "COMPTAGE"), FAUSSE),
        (COMBIEN, reponse("1162 en France, 1500 en tout.", "COMPTAGE"), A_LIRE),
        (COMBIEN, reponse("Plus de mille en 2019.", "COMPTAGE"), A_LIRE),
        (COMBIEN | {"valeur": ["Incendie", 1162]}, reponse("Les incendies, avec 1162 cas.", "COMPTAGE"), JUSTE),
        (COMBIEN | {"valeur": ["Explosion", 1162]}, reponse("Les incendies, avec 1162 cas.", "COMPTAGE"), A_LIRE),
        (COMBIEN | {"valeur": [40, 1162]}, reponse("1162 cas.", "COMPTAGE"), A_LIRE),
    ],
)
def test_le_programme_ne_tranche_que_le_certain(question, ligne, verdict):
    assert noter(question, ligne, question.get("fiches", [])).verdict == verdict


def test_les_nombres_sont_lus_avec_ou_sans_espace():
    assert nombres("En 2019 162 cas, puis 10\u00a0505 et 1 234 567.") == {2019, 162, 10505, 1234567}


# Le rapport


def test_le_rapport_est_complet_quand_tout_est_tranche(examen, base):  # noqa: F811
    lignes = examen(*TROUVE, REFUSE).lire()
    texte, complet = rapport("Examen", [SILO, LUNE], lignes, {}, base)
    assert not complet and "**Provisoire** : 0 questions sans réponse, 1 réponses à lire." in texte
    texte, complet = rapport("Examen", [SILO, LUNE], lignes, {"X1": {"juste": True, "raison": "les faits sont dans la fiche"}}, base)
    assert complet and "| X1 | trouver | juste | les faits sont dans la fiche | lecture |" in texte
    assert "| Citations valides | 1 sur 1 | toutes | oui |" in texte


@pytest.mark.parametrize(
    ("numero", "raison", "message"), [("X2", "je préfère", "n'est pas « à lire »"), ("X9", "inconnue", "n'est pas « à lire »"), ("X1", " ", "sans raison")]
)
def test_un_verdict_a_la_main_ne_corrige_pas_le_programme(examen, base, numero, raison, message):  # noqa: F811
    lignes = premieres_reponses(examen(*TROUVE, REFUSE).lire())
    with pytest.raises(ValueError, match=message):
        notes_finales([SILO, LUNE], lignes, {numero: {"juste": True, "raison": raison}}, base)


@pytest.mark.parametrize(("justes", "attendu"), [(24, "| 24 sur 30 | au moins 24 | oui |"), (23, "| 23 sur 30 | au moins 24 | non |")])
def test_le_seuil_du_cadrage_est_applique(base, justes, attendu):  # noqa: F811
    questions = [COMBIEN | {"id": f"X{n}"} for n in range(25)] + [LUNE | {"id": f"L{n}"} for n in range(5)]
    commun = {"tours": 2, "cout": 0.0, "secondes": 70.0, "attente": 60.0, "appels": [], "empreinte": "e", "erreur": None}
    commun |= {"versions": {"modele": "faux", "code": "abc"}}
    lignes = [
        commun | {"question_id": q["id"]} | (reponse(statut="REFUS") if q["type"] == "rien" else reponse(f"{1162 if n < justes - 5 else 7} cas.", "COMPTAGE"))
        for n, q in enumerate(questions)
    ]
    texte, complet = rapport("Examen", questions, lignes, {}, base)
    assert complet and attendu in texte and "| Refus corrects | 5 sur 5 | au moins 4 | oui |" in texte
    assert "10 s en médiane" in texte  # l'attente du quota n'est pas du temps de réponse
