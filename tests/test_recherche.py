"""C3 : T-01 (la bonne fiche sort), T-13 (assez vite), et une description ne peut jamais devenir une commande."""

import sqlite3
import time
from contextlib import closing

import pytest
from essai_singulier_pluriel import au_singulier, requete_au_singulier, singulier
from mesurer_recherche import charger_lots, formes
from test_ingestion import construire, fichier, ligne
from verifier_questions import charger_questions, fiches_acceptees

from agent_aria.ingestion import BASE
from agent_aria.recherche import LIMITE_MAX, chercher, normaliser, ouvrir_base, requete_plein_texte

avec_base = pytest.mark.skipif(not BASE.exists(), reason="base ARIA absente")


@pytest.fixture(scope="module")
def petite(tmp_path_factory):
    fiches = [
        ligne("1", Titre="Feu de silo", Contenu="Un silo de blé prend feu après une manoeuvre.", Date="1999/01/01"),
        ligne("2", Titre="Fuite", Contenu="Une fuite de chlore à l'usine.", Pays="ETATS-UNIS", Town="NC"),
        ligne("3", Titre="Fuite", Contenu="Une fuite de chlore dans un entrepôt.", Date="2021/05/04"),
        *(ligne(str(n), Titre="Pollution", Contenu="Une nappe de fioul.") for n in range(10, 30)),
    ]
    chemin, _ = construire(fichier(*fiches), tmp_path_factory.mktemp("recherche"))
    with closing(ouvrir_base(chemin)) as base:
        yield base


@pytest.fixture(scope="module")
def vraie():
    with closing(ouvrir_base()) as base:
        yield base


def numeros(resultats):
    return [r.numero_aria for r in resultats]


def test_accents_majuscules_et_oe():
    assert normaliser("MANŒUVRE à l'Été") == "manoeuvre a l'ete"


def test_mots_vides_retires():
    assert requete_plein_texte("Le feu d'un silo, dans le silo") == '"feu" OR "silo"'


def test_trouve_malgre_accents_et_oe(petite):
    assert numeros(chercher(petite, "Une manœuvre près d'un SILO de blè")) == [1]


def test_resultat_complet(petite):
    (r,) = chercher(petite, "silo")
    assert (r.titre, r.date, r.lieu) == ("Feu de silo", "1999-01-01", "ARLES, FRANCE")
    assert r.extrait == "Un silo de blé prend feu après une manoeuvre."


@pytest.mark.parametrize(
    "filtres, attendu",
    [
        ({}, {2, 3}),
        ({"pays": "france"}, {3}),
        ({"pays": "États-Unis"}, {2}),
        ({"annee_min": 2021}, {3}),
        ({"annee_max": 2020}, {2}),
        ({"annee_min": 2020, "annee_max": 2020}, {2}),
        ({"pays": "Comores"}, set()),
    ],
)
def test_filtres(petite, filtres, attendu):
    assert set(numeros(chercher(petite, "chlore", **filtres))) == attendu


@pytest.mark.parametrize("texte", ["", "le de la", "!!! ???", "zzzz"])
def test_rien_a_chercher_donne_une_liste_vide(petite, texte):
    assert chercher(petite, texte) == []


@pytest.mark.parametrize(
    "piege", ['silo" OR "fuite', "titre:silo NOT feu", "silo*", "NEAR(silo feu)", "silo'; DROP TABLE accident; --", '"', "silo) OR (1=1"]
)
def test_une_description_n_est_jamais_une_commande(petite, piege):
    chercher(petite, piege)
    assert petite.execute("SELECT count(*) FROM accident").fetchone() == (23,)


@pytest.mark.parametrize("demande, obtenu", [(3, 3), (500, LIMITE_MAX), (0, 1), (-5, 1)])
def test_nombre_de_resultats_borne(petite, demande, obtenu):
    assert len(chercher(petite, "fioul", limite=demande)) == obtenu


def test_lecture_seule(petite):
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        petite.execute("DELETE FROM accident")


@pytest.mark.parametrize(
    "un, plusieurs",
    [("lapin", "lapins"), ("cheval", "chevaux"), ("eau", "eaux"), ("tuyau", "tuyaux"), ("feu", "feux"), ("travail", "travaux")],
)
def test_essai_singulier_et_pluriel_ne_font_qu_un_mot(un, plusieurs):
    """Essais E et F de DOC-07, non gardés : si ces règles étaient fausses, la mesure ne voudrait rien dire."""
    assert singulier(un) == singulier(plusieurs) == un
    assert requete_au_singulier(plusieurs) == f'"{un}"' and au_singulier(f"Des {plusieurs}.") == f"des {un}."
    assert un == "travail" or set(formes(un)) == set(formes(plusieurs)) == {un, plusieurs}


@avec_base
def test_les_recherches_de_l_agent_viennent_du_reglage(vraie):
    """Jamais de l'examen : chaque recherche vise une question « trouver » du réglage, sans doublon."""
    recherches = [texte for texte, bonnes in charger_lots(vraie)["agent"] if bonnes]
    assert len(recherches) == len(set(recherches)) == 18


@avec_base
def test_bonne_fiche_dans_les_dix_premiers(vraie):
    """T-01, sur les 6 questions « trouver » du réglage."""
    for q in (q for q in charger_questions()["reglage"] if q["type"] == "trouver"):
        assert set(numeros(chercher(vraie, q["question"]))) & set(fiches_acceptees(q, vraie)), q["id"]


@avec_base
@pytest.mark.parametrize("filtres", [{}, {"pays": "France"}, {"pays": "Comores"}, {"annee_min": 2010, "annee_max": 2020}])
def test_moins_de_200_ms(vraie, filtres):
    """T-13. Meilleur de trois essais, pour ne pas mesurer un PC occupé ailleurs."""
    for q in (q for q in charger_questions()["reglage"] if q["type"] == "trouver"):
        temps = []
        for _ in range(3):
            debut = time.perf_counter()
            chercher(vraie, q["question"], **filtres)
            temps.append(time.perf_counter() - debut)
        assert min(temps) < 0.2, q["id"]
