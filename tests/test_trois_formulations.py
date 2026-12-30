"""Le bilan de l'essai d'ADR-0012 compte bien les fiches."""

from essai_trois_formulations import compter


def test_compte_des_fiches():
    lignes = {
        ("N01", "A"): {"appels": [{"outil": "chercher_accidents", "numeros": [7]}], "cites": []},
        ("N02", "A"): {"appels": [{"outil": "lire_fiche", "numeros": [8]}], "cites": [8]},
    }
    assert compter(lignes, [{"id": "N01", "fiches": [7]}, {"id": "N02", "fiches": [8]}, {"id": "N03", "fiches": [9]}], "A") == (2, 1, 1)
