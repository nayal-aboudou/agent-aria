"""T-25 : l'essai d'ADR-0012 compare bien deux versions qui ne diffèrent que par l'outil de recherche."""

from collections import Counter

from conftest import trois
from essai_trois_formulations import NOUVELLE, ancienne_version, compter, demandes_a_poser
from test_agent import base, dit, outil, poser  # noqa: F401  (base et poser sont des fixtures)

from agent_aria import agent

FIN = dit("STATUT : SOURCES\nOui, à Arles (ARIA 11111).")


def test_l_ancienne_version_ne_dure_que_le_temps_du_bloc(poser):  # noqa: F811
    un, deux = ancienne_version()
    with un, deux:
        _, modele, trace = poser(outil("chercher_accidents", description="silo"), FIN)
        assert modele.recus[0][1][0]["parametres"]["required"] == ["description"]
        assert trace["appels"][0]["numeros"] == [11111] and not trace["appels"][0]["erreur"]
    _, modele, trace = poser(outil("chercher_accidents", **trois("silo")), FIN)
    assert modele.recus[0][1] is agent.OUTILS and trace["appels"][0]["numeros"] == [11111]


def test_les_deux_versions_ont_les_memes_descriptions_en_alternance():
    demandes = demandes_a_poser(["--mesure"])
    nouvelles, reglage = demandes[:60], demandes[60:]
    assert Counter(v for _, v, _ in nouvelles) == {"A": 30, NOUVELLE: 30}
    assert all(a[0] == b[0] and a[2] == b[2] and a[1] != b[1] for a, b in zip(nouvelles[::2], nouvelles[1::2]))
    assert Counter(v for _, v, _ in nouvelles[::2]) == {"A": 15, NOUVELLE: 15}
    assert {n[0] for n, _, _ in reglage} == {"R"} and len(reglage) == 15


def test_sans_option_rien_n_est_demande_au_modele():
    assert demandes_a_poser([]) == []
    assert {n[0] for n, _, _ in demandes_a_poser(["--mise-au-point"])} == {"D"}


def test_compte_des_fiches():
    lignes = {
        ("N01", "A"): {"appels": [{"outil": "chercher_accidents", "numeros": [7]}], "cites": []},
        ("N02", "A"): {"appels": [{"outil": "lire_fiche", "numeros": [8]}], "cites": [8]},
    }
    assert compter(lignes, [{"id": "N01", "fiches": [7]}, {"id": "N02", "fiches": [8]}, {"id": "N03", "fiches": [9]}], "A") == (2, 1, 1)
