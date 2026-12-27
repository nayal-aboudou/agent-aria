"""C7 : T-04 (pas de réponse sourcée sans source), T-10 (numéro inventé ou jamais consulté bloqué) et T-23 (absence non prouvée)."""

import pytest

from agent_aria.garde_fous import Consultation, controler


def vu(numeros=(), comptages=0, texte=""):
    c = Consultation(set(numeros), comptages)
    c.noter(texte)
    return c


@pytest.mark.parametrize(
    "ligne", ["STATUT : SOURCES", "**STATUT : SOURCES**", "statut: sources", "\nSTATUT\u00a0: `SOURCES`", "# STATUT : SOURCES"]
)
def test_statut_reconnu_et_retire(ligne):
    v = controler(f"{ligne}\nUn feu de silo (ARIA 40643).", vu({40643}))
    assert (v.statut, v.texte, v.cites, v.problemes) == ("SOURCES", "Un feu de silo (ARIA 40643).", (40643,), ())


@pytest.mark.parametrize("texte", ["Un feu de silo (ARIA 40643).", "STATUT : PEUT-ÊTRE\nUn feu (ARIA 40643).", "Voici.\nSTATUT : SOURCES\nARIA 40643"])
def test_statut_absent_ou_inconnu(texte):
    assert "première ligne" in " ".join(controler(texte, vu({40643})).problemes)


@pytest.mark.parametrize(
    "citation", ["ARIA 40643", "aria n° 40643", "ARIA n°40643", "[ARIA 40643]", "ARIA **40643**", "ARIA numéro 40643", "ARIA\n40643", "ARIA 40643."]
)
def test_citation_reconnue_puis_refusee_si_jamais_vue(citation):
    texte = f"STATUT : SOURCES\nUn feu, {citation}"
    assert controler(texte, vu({40643})).problemes == ()
    (probleme,) = controler(texte, vu({11111})).problemes
    assert "jamais obtenue" in probleme and "ARIA 40643" in probleme


@pytest.mark.parametrize(
    "texte", ["la fiche 40643", "ARIA 11111, 40643", "ARIA 11111,40643", "accident n°40643.", "les fiches 11111/40643", "(40643)", "ARIA : 40643"]
)
def test_numero_ecrit_sans_le_mot_aria_ne_passe_pas(texte):
    assert "40643" in " ".join(controler(f"STATUT : SOURCES\nARIA 11111. Voir {texte}", vu({11111})).problemes)


def test_une_seule_mauvaise_citation_suffit():
    v = controler("STATUT : SOURCES\nARIA 11111 et ARIA 7", vu({11111}))
    assert v.cites == (11111, 7) and len(v.problemes) == 1


@pytest.mark.parametrize("texte", ["10 505 accidents", "10\u202f505 accidents", "le 12/03/2019", "200 000 €", "code 12345 lu dans la fiche", "2 698 sur 10505"])
def test_les_autres_nombres_ne_genent_pas(texte):
    assert controler(f"STATUT : COMPTAGE\n{texte}", vu(comptages=1, texte='{"accidents": 10505, "texte": "code 12345"}')).problemes == ()


def test_sources_demande_une_citation():
    assert "au moins une fiche" in " ".join(controler("STATUT : SOURCES\nDes silos ont pris feu.", vu({11111})).problemes)


def test_comptage_demande_un_comptage():
    assert "compter" in " ".join(controler("STATUT : COMPTAGE\n162 explosions.", vu()).problemes)
    assert controler("STATUT : COMPTAGE\n162 explosions.", vu(comptages=1)).problemes == ()


def test_un_numero_absent_n_est_pas_une_source():
    assert controler("STATUT : SOURCES\nARIA 70123 raconte un feu.", vu(texte="Que dit la fiche ARIA 70123 ?")).problemes


@pytest.mark.parametrize("texte", ["", "\n  ", "\nLa base ne contient rien, voir ARIA 99999."])
def test_un_refus_n_a_pas_besoin_de_texte(texte):
    """Ce que le modèle ajoute n'est jamais affiché : il n'y a donc rien à y contrôler, et rien à citer."""
    v = controler(f"STATUT : REFUS{texte}", vu())
    assert (v.statut, v.cites, v.problemes) == ("REFUS", (), ())


def test_reponse_vide():
    assert "vide" in " ".join(controler("STATUT : SOURCES\n  ", vu({11111})).problemes)
    assert controler("", vu()).problemes


@pytest.mark.parametrize(
    "phrase",
    [
        "Cependant, la base ne contient pas d'élément indiquant que des déchets ont coulé.",
        "La base ARIA ne contient aucun accident de montgolfière.",
        "La base de données ARIA ne recense aucun accident de ce type.",
        "La base du BARPI ne recense pas ce cas.",
        "ARIA ne répertorie aucun autre cas.",
        "La base n’a enregistré aucun autre cas.",
        "La **base** ne couvre pas l'aviation.",
        "Il n'y a aucun autre accident dans la base.",
        "Ce cas n'existe pas dans la base.",
        "Aucune fiche de la base ne décrit ce cas.",
        "La base recense les accidents industriels (usines, barrages) et ne couvre pas l'aviation.",
    ],
)
def test_une_absence_non_prouvee_est_refusee(phrase):
    (probleme,) = controler(f"STATUT : SOURCES\nUn feu (ARIA 11111). {phrase}", vu({11111})).problemes
    assert "pas trouvé" in probleme


@pytest.mark.parametrize(
    "phrase",
    [
        "Je n'ai pas trouvé d'autre cas dans la base.",
        "ARIA 11111 ne dit pas pourquoi.",
        "La fiche ne donne aucune cause.",
        "Aucune fuite n'est constatée.",
        "La base contient plusieurs cas proches.",
        "Aucun permis de feu n'avait été établi (ARIA 11111).",
        "D'après la base, l'exploitant n'avait pas de plan.",
    ],
)
def test_les_autres_negations_ne_genent_pas(phrase):
    assert controler(f"STATUT : SOURCES\nUn feu (ARIA 11111). {phrase}", vu({11111})).problemes == ()


def test_un_comptage_nul_peut_etre_annonce():
    assert controler("STATUT : COMPTAGE\nLa base ARIA ne recense aucun accident en 1850.", vu(comptages=1)).problemes == ()
