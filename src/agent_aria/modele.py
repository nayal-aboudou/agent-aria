"""C6, côté agent : ce que la boucle attend d'un modèle de langage, quel que soit le fournisseur.

Changer de fournisseur, c'est écrire une autre classe qui respecte `Modele`. Ni la boucle, ni les outils, ni la recherche
ne changent (ENF-08).
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Appel:
    """Le modèle demande un outil."""

    id: str
    nom: str
    parametres: dict


@dataclass(frozen=True)
class Tour:
    """Une réponse du modèle : du texte final, ou des appels d'outils."""

    texte: str = ""
    appels: tuple[Appel, ...] = ()
    arret: str = "fin"  # « fin », « coupe » (réponse trop longue) ou « refus » (le fournisseur refuse de répondre)
    tokens_lus: int = 0
    tokens_ecrits: int = 0
    cout: float = 0.0  # en dollars
    brut: object = None  # réponse d'origine, à renvoyer telle quelle au fournisseur au tour suivant


@dataclass(frozen=True)
class Utilisateur:
    """La question, ou une demande de correction."""

    texte: str


@dataclass(frozen=True)
class ResultatOutil:
    id: str
    texte: str
    erreur: bool


@dataclass(frozen=True)
class Resultats:
    """Résultats de tous les appels d'un même tour, renvoyés ensemble."""

    liste: tuple[ResultatOutil, ...]


Message = Utilisateur | Tour | Resultats


class ModeleIndisponible(Exception):
    """Panne, délai dépassé ou limite d'appels, après les nouveaux essais. Ce n'est pas une mauvaise réponse."""


class Modele(Protocol):
    nom: str

    def repondre(self, consigne: str, outils: list[dict], messages: list[Message], *, outils_permis: bool = True) -> Tour:
        """Peut lever `ModeleIndisponible`. Ne modifie jamais `messages`.

        `outils_permis=False` : le modèle doit écrire sa réponse, sans demander d'outil. La liste des outils reste envoyée, car
        les messages passés en parlent.
        """
