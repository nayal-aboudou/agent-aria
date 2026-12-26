"""C8 : une ligne JSON par question, ajoutée à la fin du fichier et jamais modifiée (DOC-03, partie 9).

Chaque ligne contient les quatre versions qui permettent d'expliquer la réponse après coup : la base, le code, la consigne et
le modèle. Le journal sert aussi de livre de comptes : le plafond total additionne les coûts déjà écrits.
"""

import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path

from agent_aria.recherche import provenance
from agent_aria.telechargement import RACINE

JOURNAL = RACINE / "data" / "journal.jsonl"
CODE = Path(__file__).parent


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:12]


def version_code() -> str:
    """Commit Git, suivi de « +modifié » si un fichier suivi a changé depuis. Sans Git, empreinte des fichiers du paquet."""

    def git(*commande: str) -> str:
        return subprocess.run(["git", *commande], cwd=RACINE, capture_output=True, text=True, check=True, timeout=10).stdout.strip()

    try:
        return git("rev-parse", "--short=12", "HEAD") + ("+modifié" if git("status", "--porcelain", "--", "src") else "")
    except (OSError, subprocess.SubprocessError):
        return "hors-git-" + empreinte("".join(f.read_text(encoding="utf-8") for f in sorted(CODE.glob("*.py"))))


def versions(base: sqlite3.Connection, consigne: str, modele: str) -> dict:
    version_source, sha256 = provenance(base)
    return {
        "base": {"version": version_source, "sha256_source": sha256},
        "code": version_code(),
        "consigne": empreinte(consigne),
        "modele": modele,
    }


class Journal:
    def __init__(self, chemin: Path = JOURNAL) -> None:
        self.chemin = chemin

    def ajouter(self, ligne: dict) -> None:
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        with self.chemin.open("a", encoding="utf-8", newline="\n") as fichier:
            fichier.write(json.dumps(ligne, ensure_ascii=False) + "\n")

    def lire(self) -> list[dict]:
        if not self.chemin.exists():
            return []
        return [json.loads(x) for x in self.chemin.read_text(encoding="utf-8").splitlines() if x]

    def cout_total(self) -> float:
        return sum(ligne["cout"] for ligne in self.lire())
