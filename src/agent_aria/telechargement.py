"""C1, première partie : télécharger le fichier officiel et prouver qu'il est intact.

La fiche `sources/*.json` décrit le fichier attendu (adresse, taille, empreinte). Le fichier n'apparaît sous son nom
définitif que si tout correspond. Un fichier déjà présent n'est jamais remplacé.
"""

import hashlib
import json
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SOURCE = RACINE / "sources" / "aria-2026-10-21.json"
DOSSIER_BRUT = RACINE / "data" / "brut"
TAILLE_BLOC = 1024 * 1024
DELAI_SECONDES = 60


class FichierInvalide(Exception):
    """Le fichier obtenu n'est pas celui qui est décrit dans la fiche source."""


@dataclass(frozen=True)
class Source:
    url: str
    fichier_local: str
    taille_octets: int
    sha1: str

    @classmethod
    def lire(cls, fiche: Path) -> "Source":
        donnees = json.loads(fiche.read_text(encoding="utf-8"))
        return cls(donnees["url"], donnees["fichier_local"], donnees["taille_octets"], donnees["sha1"])


def empreinte(fichier: Path) -> str:
    # SHA-1 parce que c'est l'empreinte que data.gouv.fr publie. Elle détecte une copie abîmée, pas une attaque.
    calcul = hashlib.sha1(usedforsecurity=False)
    with fichier.open("rb") as flux:
        while bloc := flux.read(TAILLE_BLOC):
            calcul.update(bloc)
    return calcul.hexdigest()


def verifier(fichier: Path, source: Source) -> None:
    taille = fichier.stat().st_size
    if taille != source.taille_octets:
        raise FichierInvalide(f"taille {taille}, attendue {source.taille_octets}")
    obtenue = empreinte(fichier)
    if obtenue != source.sha1:
        raise FichierInvalide(f"empreinte {obtenue}, attendue {source.sha1}")


def telecharger(source: Source, dossier: Path) -> tuple[Path, bool]:
    """Renvoie le chemin du fichier, et True s'il vient d'être téléchargé."""
    final = dossier / source.fichier_local
    if final.exists():
        verifier(final, source)
        return final, False

    dossier.mkdir(parents=True, exist_ok=True)
    partiel = final.with_name(final.name + ".partiel")
    try:
        with urllib.request.urlopen(source.url, timeout=DELAI_SECONDES) as reponse, partiel.open("wb") as sortie:
            recus = 0
            while bloc := reponse.read(TAILLE_BLOC):
                recus += len(bloc)
                if recus > source.taille_octets:
                    raise FichierInvalide(f"plus de {source.taille_octets} octets reçus")
                sortie.write(bloc)
        verifier(partiel, source)
        partiel.replace(final)
    finally:
        partiel.unlink(missing_ok=True)
    return final, True


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    source = Source.lire(SOURCE)
    print(f"Fichier : {source.fichier_local} ({source.taille_octets / 1e6:.1f} Mo)")
    try:
        chemin, nouveau = telecharger(source, DOSSIER_BRUT)
    except (FichierInvalide, OSError) as erreur:
        print(f"ÉCHEC : {erreur}")
        return 1
    print("Téléchargé." if nouveau else "Déjà présent, rien n'a été téléchargé.")
    print(f"Taille et empreinte conformes : {source.sha1}")
    print(f"Emplacement : {chemin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
