"""C7 : contrôle la réponse finale avant de l'afficher. Aucun modèle ici, seulement des règles (ADR-0005, ADR-0008).

Une réponse n'est acceptée que si chaque fiche citée a été renvoyée par un outil pendant cette question. Un vrai numéro
jamais consulté est donc refusé : le modèle l'aurait cité de mémoire.
"""

import re
from dataclasses import dataclass, field

STATUTS = ("SOURCES", "COMPTAGE", "REFUS")
_STATUT = re.compile(r"\A\W*STATUT\s*:\W*(\w+)\W*?(?:\n|\Z)", re.IGNORECASE)
_CITATION = re.compile(r"\bARIA[\s*_`\[]*(?:n\s*[°ºo]|num[ée]ro)?[\s*_`\[]*(\d+)", re.IGNORECASE)
_CINQ_CHIFFRES = re.compile(r"(?<!\d)\d{5}(?!\d)")


@dataclass
class Consultation:
    """Ce que les outils ont montré au modèle pendant cette question."""

    numeros: set[int] = field(default_factory=set)  # fiches renvoyées
    absents: set[int] = field(default_factory=set)  # numéros demandés, et absents de la base
    comptages: int = 0  # comptages réussis
    nombres: set[str] = field(default_factory=set)  # nombres à cinq chiffres lus dans la question ou les résultats

    def noter(self, texte: str) -> None:
        self.nombres.update(_CINQ_CHIFFRES.findall(texte))


@dataclass(frozen=True)
class Verdict:
    statut: str | None
    texte: str  # sans la ligne de statut
    cites: tuple[int, ...]
    problemes: tuple[str, ...]  # vide si la réponse est acceptée ; sinon, messages destinés au modèle


def controler(reponse: str, vu: Consultation) -> Verdict:
    trouve = _STATUT.match(reponse)
    statut = trouve[1].upper() if trouve and trouve[1].upper() in STATUTS else None
    texte = (reponse[trouve.end() :] if statut else reponse).strip()
    cites = tuple(dict.fromkeys(int(n) for n in _CITATION.findall(texte)))
    problemes = []
    if statut is None:
        problemes.append(f"La première ligne doit être « STATUT : » suivi de {', '.join(STATUTS[:-1])} ou {STATUTS[-1]}.")
    if not texte:
        problemes.append("La réponse est vide.")

    permis = vu.numeros | (vu.absents if statut == "REFUS" else set())
    if inconnus := [n for n in cites if n not in permis]:
        problemes.append(
            f"Fiche citée mais jamais obtenue avec un outil : {', '.join(f'ARIA {n}' for n in inconnus)}. "
            "Consulte-la avec lire_fiche, ou retire ce qui s'appuie dessus."
        )
    # Un numéro ARIA écrit sans le mot « ARIA » échapperait au contrôle précédent.
    nus = [n for n in dict.fromkeys(_CINQ_CHIFFRES.findall(texte)) if n not in vu.nombres and int(n) not in {*permis, *inconnus}]
    if nus:
        problemes.append(
            f"Nombre à cinq chiffres absent des résultats d'outils : {', '.join(nus)}. Si c'est une fiche, consulte-la. "
            "Si c'est un calcul, écris-le avec une espace, comme « 12 345 »."
        )
    if statut == "SOURCES" and not cites:
        problemes.append("Le statut SOURCES demande au moins une fiche citée sous la forme « ARIA 12345 ».")
    if statut == "COMPTAGE" and not vu.comptages:
        problemes.append("Le statut COMPTAGE demande un résultat de l'outil compter. Appelle-le avant de donner un nombre.")
    return Verdict(statut, texte, cites, tuple(problemes))
