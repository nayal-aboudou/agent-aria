"""Contrôle que les documents du projet restent reliés entre eux.

Lecture seule. Code de sortie 0 si tout est cohérent, 1 sinon.
Usage : python scripts/verifier_tracabilite.py [dossier_docs]
"""

import re
import sys
from pathlib import Path


def lire(fichier: Path) -> str:
    return fichier.read_text(encoding="utf-8")


def ids_en_tete_de_ligne(texte: str, motif: str) -> list[str]:
    """Identifiants placés dans la première colonne d'un tableau Markdown."""
    return re.findall(rf"^\| ({motif}) \|", texte, flags=re.MULTILINE)


def doublons(valeurs: list[str]) -> set[str]:
    return {v for v in valeurs if valeurs.count(v) > 1}


def verifier(docs: Path) -> list[str]:
    erreurs: list[str] = []
    registre = lire(docs / "README.md")
    exigences = lire(docs / "02-exigences.md")
    architecture = lire(docs / "03-architecture.md")
    matrice = lire(docs / "04-tracabilite.md")
    fiches = {f"ADR-{f.name[:4]}": f for f in sorted((docs / "decisions").glob("[0-9]*.md"))}

    voulues = ids_en_tete_de_ligne(exigences, r"E(?:N)?F-\d+")
    suivies = ids_en_tete_de_ligne(matrice, r"E(?:N)?F-\d+")
    composants = ids_en_tete_de_ligne(architecture, r"C\d+")

    for nom, liste in (("exigence", voulues), ("ligne de matrice", suivies), ("composant", composants)):
        if not liste:
            erreurs.append(f"aucun identifiant trouvé pour : {nom}")
        erreurs += [f"{nom} en double : {v}" for v in sorted(doublons(liste))]

    erreurs += [f"{e} : absente de la matrice" for e in voulues if e not in suivies]
    erreurs += [f"{e} : dans la matrice mais pas dans les exigences" for e in suivies if e not in voulues]

    lignes = [ligne for ligne in matrice.splitlines() if re.match(r"\| E(?:N)?F-\d+ \|", ligne)]
    composants_cites: set[str] = set()
    adr_citees: set[str] = set()
    tests: list[str] = []
    for ligne in lignes:
        cellules = [c.strip() for c in ligne.strip("|").split("|")]
        exigence = cellules[0]
        lies = re.findall(r"\bC\d+\b", cellules[1])
        decisions = re.findall(r"ADR-\d{4}", cellules[2])
        preuves = re.findall(r"\bT-\d+\b", cellules[3])
        en_attente = cellules[2].startswith("à décider")
        for libelle, trouve in (("composant", lies), ("décision", decisions or en_attente), ("test", preuves)):
            if not trouve:
                erreurs.append(f"{exigence} : aucun {libelle} relié")
        erreurs += [f"{exigence} : composant inconnu {c}" for c in lies if c not in composants]
        erreurs += [f"{exigence} : décision inconnue {d}" for d in decisions if d not in fiches]
        for decision in decisions:
            if decision in fiches and exigence not in lire(fiches[decision]):
                erreurs.append(f"{exigence} cite {decision}, mais la fiche ne cite pas {exigence}")
        composants_cites.update(lies)
        adr_citees.update(decisions)
        tests += preuves

    erreurs += [f"test en double : {t}" for t in sorted(doublons(tests))]
    erreurs += [f"{c} : ne sert aucune exigence" for c in composants if c not in composants_cites]
    for adr, fiche in fiches.items():
        if adr not in adr_citees:
            erreurs.append(f"{adr} : ne sert aucune exigence")
        if adr not in registre:
            erreurs.append(f"{adr} : absente du registre")
        entete = lire(fiche).split("## ", 1)[0]
        for exigence in re.findall(r"E(?:N)?F-\d+", entete):
            ligne = next((x for x in lignes if x.startswith(f"| {exigence} |")), "")
            if adr not in ligne:
                erreurs.append(f"{adr} cite {exigence}, mais la matrice ne les relie pas")

    for fichier in sorted(docs.glob("[0-9]*.md")):
        entete = re.search(r"`(DOC-\d+)` · Version (\S+)", lire(fichier))
        if not entete:
            erreurs.append(f"{fichier.name} : en-tête absent")
            continue
        identifiant, version = entete.groups()
        ligne = re.search(rf"^\| {identifiant} \|[^|]*\| (\S+) \|", registre, flags=re.MULTILINE)
        if not ligne:
            erreurs.append(f"{identifiant} : absent du registre")
        elif ligne.group(1) != version:
            erreurs.append(f"{identifiant} : version {version}, mais {ligne.group(1)} dans le registre")

    for fichier in sorted(docs.rglob("*.md")):
        for cible in re.findall(r"\]\((?!https?:)([^)#]+)", lire(fichier)):
            if not (fichier.parent / cible).exists():
                erreurs.append(f"{fichier.name} : lien cassé vers {cible}")

    if not erreurs:
        print(
            f"OK : {len(voulues)} exigences, {len(composants)} composants, "
            f"{len(fiches)} décisions et {len(tests)} tests prévus sont reliés."
        )
    return erreurs


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dossier = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "docs"
    problemes = verifier(dossier)
    for probleme in problemes:
        print("ERREUR", probleme)
    sys.exit(1 if problemes else 0)
