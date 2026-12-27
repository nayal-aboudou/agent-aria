"""La mesure de la recherche avec l'agent compte juste : si le compte était faux, la décision d'ADR-0007 ne vaudrait rien."""

from mesurer_agent import au_dernier_tour, retrouvee, valables

from agent_aria.journal import Journal


def ligne(etat="acceptee", version="B", appels=(), tours=3):
    return {"description": "D01", "version": version, "etat": etat, "tours": tours, "appels": [{"outil": o, "numeros": n} for o, n in appels]}


def test_la_premiere_reponse_sans_panne_compte_pas_la_meilleure(tmp_path):
    journal = Journal(tmp_path / "journal.jsonl")
    panne, premiere, meilleure = ligne("panne"), ligne("limite"), ligne(appels=[("chercher_accidents", [7])])
    for posee in (panne, premiere, meilleure, ligne(version="F")):
        journal.ajouter(posee)
    assert valables(journal) == {("D01", "B"): premiere, ("D01", "F"): ligne(version="F")}


def test_une_fiche_est_retrouvee_seulement_par_une_recherche():
    assert retrouvee(ligne(appels=[("chercher_accidents", [1, 2]), ("chercher_accidents", [7])]), [7])
    assert not retrouvee(ligne(appels=[("chercher_accidents", [1, 2]), ("lire_fiche", [7])]), [7])


def test_les_reponses_du_dernier_tour_sont_reperees():
    assert au_dernier_tour(ligne(tours=8))
    assert not au_dernier_tour(ligne(tours=7)) and not au_dernier_tour(ligne("limite", tours=8))
