"""C5, suite : le texte d'un refus est écrit ici, jamais par le modèle (ADR-0010).

Le modèle dit seulement qu'il ne peut pas répondre. Le programme explique ce qui a été cherché, à partir des appels d'outils. Il
n'affirme une absence que si un outil l'a vérifiée (`constat`).
"""

import json

from agent_aria.outils import FORMULATIONS
from agent_aria.recherche import normaliser

DEBUT = "Je n'ai pas trouvé de réponse à ta question dans la base ARIA."
RAPPEL = (
    "La recherche compare des mots, pas le sens : la fiche que tu cherches existe peut-être, écrite avec d'autres mots. "
    "Essaie une autre description, plus technique ou plus courte."
)
SANS_RECHERCHE = (
    "Je n'ai rien cherché dans la base ARIA pour cette demande. Je sais retrouver un accident à partir d'une description, lire une "
    "fiche à partir de son numéro, et compter des accidents."
)


def rediger(appels: list[dict]) -> str:
    """`appels` : ceux du journal, pour cette question."""
    constats, sans_suite, lues, comptages = [], [], [], []
    for appel in appels:
        if appel.get("constat"):
            constats.append(appel["constat"])
        if appel["erreur"]:
            continue
        parametres, resultat = appel["parametres"], json.loads(appel["resultat"])
        if appel["outil"] == "chercher_accidents" and resultat["resultats"]:
            essais = _sans_doublon([" ".join(parametres[nom].split()) for nom in FORMULATIONS if nom in parametres])
            filtres = {nom: v for nom, v in parametres.items() if nom not in FORMULATIONS}
            sans_suite.append(" puis ".join(f"« {x} »" for x in essais) + _entre_parentheses(filtres))
        elif appel["outil"] == "lire_fiche":
            lues.append(f"ARIA {resultat['numero_aria']} : {resultat['titre']}")
        elif appel["outil"] == "compter":
            comptages.append(f"{resultat['accidents']} accidents{_entre_parentheses(resultat['filtres'])}")
    parties = [
        ("Ce qui est vérifié :", constats),
        ("Mes recherches ont donné des fiches, mais je n'en ai retenu aucune :", sans_suite),
        ("Fiches lues en entier, sans y trouver la réponse :", lues),
        ("Comptages faits, qui ne répondent pas à la question :", comptages),
    ]
    blocs = [titre + "\n" + "\n".join(f"- {x}" for x in _sans_doublon(liste)) for titre, liste in parties if liste]
    if not blocs:
        return SANS_RECHERCHE
    cherche = any(a["outil"] == "chercher_accidents" and not a["erreur"] for a in appels)
    return "\n\n".join([DEBUT, *blocs, *([RAPPEL] if cherche else [])])


def _sans_doublon(lignes: list[str]) -> list[str]:
    """« montgolfière » et « montgolfiere » sont la même recherche : on garde la première écriture."""
    uniques: dict[str, str] = {}
    for ligne in lignes:
        uniques.setdefault(normaliser(ligne), ligne)
    return list(uniques.values())


def _entre_parentheses(filtres: dict) -> str:
    """Les filtres, dans les mots de l'outil."""
    gardes = [f"{nom.replace('_', ' ')} : {v}" for nom, v in filtres.items() if v is not None and nom != "regrouper_par"]
    return f" ({', '.join(gardes)})" if gardes else ""
