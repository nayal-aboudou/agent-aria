"""C7 : contrôle la réponse finale avant de l'afficher. Aucun modèle ici, seulement des règles (ADR-0005, ADR-0008, ADR-0010).

Une réponse n'est acceptée que si chaque fiche citée a été renvoyée par un outil pendant cette question. Un vrai numéro
jamais consulté est donc refusé : le modèle l'aurait cité de mémoire.
"""

import re
from dataclasses import dataclass, field

STATUTS = ("SOURCES", "COMPTAGE", "REFUS")
_STATUT = re.compile(r"\A\W*STATUT\s*:\W*(\w+)\W*?(?:\n|\Z)", re.IGNORECASE)
_CITATION = re.compile(r"\bARIA[\s*_`\[]*(?:n\s*[°ºo]|num[ée]ro)?[\s*_`\[]*(\d+)", re.IGNORECASE)
_CINQ_CHIFFRES = re.compile(r"(?<!\d)\d{5}(?!\d)")
# « la base ne contient pas », « ARIA ne recense aucun », « aucun accident dans la base ». Pas « ARIA 12345 ne dit pas » : c'est une fiche.
_BASE = r"(?:\b(?:base|banque)(?: de données)?(?: ARIA| du BARPI)?|\bARIA|\bBARPI)"
_ABSENCE = re.compile(
    rf"{_BASE} n(?:e |')(?:\w+ )?\w+[^.;\n]*?\b(?:pas|aucune?|rien|ni|jamais)\b"
    r"|\baucune?\b[^.;\n]*\b(?:dans|de) (?:la|cette) base\b"
    r"|\bn'(?:existe|apparaît|y figure)\w* pas\b[^.;\n]*\bbase\b|\bne figure\w* pas dans (?:la|cette) base\b|\babsente?s? de la base\b"
    r"|\bne (?:couvr|recens|répertori)\w+ (?:pas|aucune?|ni)\b",
    re.IGNORECASE,
)


@dataclass
class Consultation:
    """Ce que les outils ont montré au modèle pendant cette question."""

    numeros: set[int] = field(default_factory=set)  # fiches renvoyées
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


def dit_une_absence(texte: str) -> bool:
    return bool(_ABSENCE.search(texte.replace("’", "'").replace("*", "").replace("\u00a0", " ")))


def controler(reponse: str, vu: Consultation) -> Verdict:
    trouve = _STATUT.match(reponse)
    statut = trouve[1].upper() if trouve and trouve[1].upper() in STATUTS else None
    texte = (reponse[trouve.end() :] if statut else reponse).strip()
    if statut == "REFUS":  # ce texte n'est jamais affiché : le programme écrit le sien (refus.py)
        return Verdict(statut, texte, (), ())
    cites = tuple(dict.fromkeys(int(n) for n in _CITATION.findall(texte)))
    problemes = []
    if statut is None:
        problemes.append(f"La première ligne doit être « STATUT : » suivi de {', '.join(STATUTS[:-1])} ou {STATUTS[-1]}.")
    if not texte:
        problemes.append("La réponse est vide.")

    if inconnus := [n for n in cites if n not in vu.numeros]:
        problemes.append(
            f"Fiche citée mais jamais obtenue avec un outil : {', '.join(f'ARIA {n}' for n in inconnus)}. "
            "Consulte-la avec lire_fiche, ou retire ce qui s'appuie dessus."
        )
    # Un numéro ARIA écrit sans le mot « ARIA » échapperait au contrôle précédent.
    nus = [n for n in dict.fromkeys(_CINQ_CHIFFRES.findall(texte)) if n not in vu.nombres and int(n) not in {*vu.numeros, *inconnus}]
    if nus:
        problemes.append(
            f"Nombre à cinq chiffres absent des résultats d'outils : {', '.join(nus)}. Si c'est une fiche, consulte-la. "
            "Si c'est un calcul, écris-le avec une espace, comme « 12 345 »."
        )
    if statut == "SOURCES" and not cites:
        problemes.append("Le statut SOURCES demande au moins une fiche citée sous la forme « ARIA 12345 ».")
    if statut == "COMPTAGE" and not vu.comptages:
        problemes.append("Le statut COMPTAGE demande un résultat de l'outil compter. Appelle-le avant de donner un nombre.")
    if statut == "SOURCES" and dit_une_absence(texte):
        problemes.append(
            "Tu écris que la base ne contient pas quelque chose. Tu ne peux pas le savoir : la fiche existe peut-être avec d'autres mots. "
            "Dis seulement que tu ne l'as pas trouvé."
        )
    return Verdict(statut, texte, cites, tuple(problemes))
