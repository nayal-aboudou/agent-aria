"""C10, première version : poser une question en ligne de commande. Aucune logique ici.

Usage : python -m agent_aria.interface "Que retenir des incendies de silos ?"
"""

import sys
from contextlib import closing

from agent_aria.agent import repondre
from agent_aria.journal import Journal
from agent_aria.modele_gemini import CleAbsente, Gemini, lire_cle
from agent_aria.recherche import lire, ouvrir_base


def principal(arguments: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    question = " ".join(arguments).strip()
    if not question:
        print(__doc__)
        return 2
    try:
        modele = Gemini(lire_cle())
    except CleAbsente as absente:
        print(absente)
        return 2
    journal = Journal()
    with closing(ouvrir_base()) as base:
        resultat = repondre(question, modele=modele, base=base, journal=journal)
        print(f"\n[{resultat.etat}{f', {resultat.statut}' if resultat.statut else ''}]\n\n{resultat.texte}\n")
        for numero in resultat.cites:
            if fiche := lire(base, numero):
                print(f"ARIA {numero} : {fiche['titre']} ({fiche['date']}) {fiche['url'] or ''}")
    trace = journal.lire()[-1]
    print(
        f"\n{trace['tours']} tours, {len(trace['appels'])} appels d'outils, {trace['tokens_lus']} tokens lus, "
        f"{trace['tokens_ecrits']} écrits, {trace['cout']:.4f} $, {trace['secondes']} s. Source : BARPI, base ARIA."
    )
    if "panne" in trace:
        print(trace["panne"])
    return 0 if resultat.etat == "acceptee" else 1


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
