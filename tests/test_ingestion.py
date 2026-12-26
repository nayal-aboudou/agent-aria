"""T-07 : le chargement est rejouable, et aucune ligne ne disparaît sans trace."""

import csv
import hashlib
import io
import json
import sqlite3
from contextlib import closing

import pytest

from agent_aria.ingestion import LIBELLES, ChargementImpossible, charger, decouper

ENTETE = [
    "Titre", "Publication type", "Date", "ARIA Number", "NAF Code", "Pays", "Department", "Town", "Accident type", "Event type",
    "Material", "Equipements", "Danger class", "Root causes", "Disturbances", "Consequences", "European scale", "URL", "Contenu",
]  # fmt: skip
LISTES = json.loads(LIBELLES.read_text(encoding="utf-8"))


def ligne(numero="1", **valeurs) -> str:
    fiche = dict.fromkeys(ENTETE, "") | {
        "Titre": "Feu de silo", "Date": "2020/02/29", "ARIA Number": numero, "Pays": "FRANCE", "Department": "13",
        "Town": "ARLES", "Contenu": "Un silo prend feu.",
    }  # fmt: skip
    sortie = io.StringIO()
    csv.writer(sortie, delimiter=";", lineterminator="").writerow((fiche | valeurs).values())
    return sortie.getvalue()


def fichier(*lignes: str, annonce: int | None = None, entete=ENTETE) -> bytes:
    debut = ['"Search criterias";"Result count"', f"Values;{len(lignes) if annonce is None else annonce}", "", "", "", "", ""]
    return "\n".join([*debut, ";".join(entete), *lignes, ""]).encode("cp1252")


def construire(octets: bytes, dossier, nom="aria.sqlite"):
    source = {"version": "test", "url": "https://exemple.test/aria.csv", "sha256": hashlib.sha256(octets).hexdigest()}
    chemin = dossier / nom
    return chemin, charger(octets, source, LISTES, chemin)


def lire(chemin, requete, *parametres):
    with closing(sqlite3.connect(chemin)) as base:
        return base.execute(requete, parametres).fetchall()


def test_deux_executions_donnent_le_meme_fichier(tmp_path):
    octets = fichier(ligne("1"), ligne("2", **{"Event type": "Incendie,Fire"}), ligne("2"))
    un, _ = construire(octets, tmp_path, "un.sqlite")
    deux, _ = construire(octets, tmp_path, "deux.sqlite")
    assert un.read_bytes() == deux.read_bytes()


def test_lignes_refusees_gardees_avec_leur_raison(tmp_path):
    mauvaises = [
        ligne("1"),
        "trop;court",
        ligne("abc"),
        ligne("3", Date="2021/02/29"),
        ligne("4", Contenu=" "),
        '"guillemet" mal ferme;x',
    ]
    chemin, comptes = construire(fichier(ligne("1"), *mauvaises), tmp_path)
    assert comptes == {"lues": 7, "chargees": 1, "rejetees": 6}
    rejets = lire(chemin, "SELECT ligne_source, raison, texte_brut FROM rejet ORDER BY ligne_source")
    assert [texte for _, _, texte in rejets] == mauvaises
    assert [numero for numero, _, _ in rejets] == [10, 11, 12, 13, 14, 15]
    raisons = " | ".join(raison for _, raison, _ in rejets)
    for attendu in ("déjà chargé depuis la ligne 9", "2 colonnes", "numéro", "date", "texte vide", "CSV mal formé"):
        assert attendu in raisons


def test_vides_et_lieux_inconnus_deviennent_null(tmp_path):
    octets = fichier(
        ligne("1", Pays="NC", Department="NC", Town="NC"),
        ligne("2", Pays="CHINE", Department="00", Town="TIANJIN"),
        ligne("3"),
    )
    chemin, _ = construire(octets, tmp_path)
    assert lire(chemin, "SELECT pays, departement, commune, causes FROM accident ORDER BY numero_aria") == [
        (None, None, None, None),
        ("CHINE", None, "TIANJIN", None),
        ("FRANCE", "13", "ARLES", None),
    ]


def test_texte_garde_tel_quel(tmp_path):
    texte = "Rupture d?un réservoir :\tfausse man?uvre, 3\xa0h ; « fin »  "
    chemin, _ = construire(fichier(ligne("1", Contenu=texte)), tmp_path)
    assert lire(chemin, "SELECT contenu FROM accident") == [(texte,)]


def test_recherche_sans_accents(tmp_path):
    chemin, _ = construire(fichier(ligne("7", Contenu="Rupture d?un réservoir."), ligne("8")), tmp_path)
    assert lire(chemin, "SELECT rowid FROM accident_fts WHERE accident_fts MATCH ?", "RESERVOIR") == [(7,)]


@pytest.mark.parametrize(
    "valeur, attendu",
    [
        ("", []),
        ("Incendie,Rejet prolongé,Fire,Extended Release", ["Incendie", "Rejet prolongé"]),
        ("Incendie,Fire,Rejet prolongé,Extended Release", ["Incendie", "Rejet prolongé"]),
        ("Explosion,Explosion", ["Explosion"]),
        ("Incendie", ["Incendie"]),
        (
            "Rejet de matières dangereuses , polluantes,Incendie,Release of hazardous materials, pollutants,Fire",
            ["Rejet de matières dangereuses , polluantes", "Incendie"],
        ),
    ],
    ids=["vide", "langues groupees", "langues alternees", "meme mot", "francais seul", "virgule dans le libelle"],
)
def test_decoupage_des_libelles(valeur, attendu):
    assert decouper(valeur, **{"francais": LISTES["type_evenement"]["fr"], "anglais": LISTES["type_evenement"]["en"]}) == attendu


@pytest.mark.parametrize(
    "octets, message",
    [
        (fichier(ligne("1"), annonce=2), "comptes incohérents"),
        (fichier(ligne("1"), entete=[*ENTETE[:-1], "Texte"]), "colonnes inattendues"),
        (fichier(ligne("1", **{"Event type": "Tsunami"})), "libellé inconnu"),
    ],
    ids=["ligne manquante", "colonne renommee", "libelle nouveau"],
)
def test_fichier_inattendu_ne_remplace_pas_la_base(tmp_path, octets, message):
    chemin, _ = construire(fichier(ligne("1")), tmp_path)
    avant = chemin.read_bytes()
    with pytest.raises(ChargementImpossible, match=message):
        construire(octets, tmp_path)
    assert chemin.read_bytes() == avant
    assert [f.name for f in tmp_path.iterdir()] == ["aria.sqlite"]


def test_mauvaise_empreinte_refusee(tmp_path):
    with pytest.raises(ChargementImpossible, match="empreinte"):
        charger(fichier(ligne("1")), {"sha256": "0" * 64}, LISTES, tmp_path / "aria.sqlite")
    assert list(tmp_path.iterdir()) == []
