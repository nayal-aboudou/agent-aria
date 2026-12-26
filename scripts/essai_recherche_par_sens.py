"""Essai d'ADR-0007 : la recherche par le sens améliore-t-elle la recherche par mots ? Réponse : pas assez, elle n'est pas gardée.

Cas favorable au sens : les mots cherchent dans toute la base, le sens dans 6 000 fiches seulement, qui contiennent les fiches visées.
Environ 5 minutes, plus 135 Mo à télécharger la première fois. Rien de ce fichier n'est utilisé par l'agent. Lancer :

uv run --with onnxruntime==1.32.0 --with tokenizers==1.0.1 --with numpy==2.5.5 python scripts/essai_recherche_par_sens.py
"""

import hashlib
import random
import re
import sys
import urllib.request
from contextlib import closing

import numpy as np
import onnxruntime
from mesurer_recherche import charger_lots
from tokenizers import Tokenizer

from agent_aria.recherche import ouvrir_base, requete_plein_texte
from agent_aria.telechargement import RACINE

DOSSIER = RACINE / "data" / "modeles" / "multilingual-e5-small"
ADRESSE = "https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/"
FICHIERS = {
    "model_qint8_avx512_vnni.onnx": "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}
FICHES_TIREES = 6000
TAILLE_MORCEAU = 300  # caractères
JETONS_MAX = 256
PROFONDEUR = 100
K = 60  # constante habituelle de la fusion par rangs (RRF)


def telecharger_modele() -> None:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    for nom, empreinte in FICHIERS.items():
        chemin = DOSSIER / nom
        if not chemin.exists():
            urllib.request.urlretrieve(ADRESSE + nom, chemin)
        if hashlib.sha256(chemin.read_bytes()).hexdigest() != empreinte:
            sys.exit(f"{chemin} : empreinte inattendue. Supprimer ce fichier et relancer.")


class Encodeur:
    """Transforme un texte en 384 nombres. Deux textes de sens proche donnent un produit proche de 1."""

    def __init__(self) -> None:
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 4
        self.modele = onnxruntime.InferenceSession(DOSSIER / "model_qint8_avx512_vnni.onnx", options, providers=["CPUExecutionProvider"])
        self.jetons = Tokenizer.from_file(str(DOSSIER / "tokenizer.json")).compile()

    def __call__(self, textes: list[str]) -> np.ndarray:
        listes = [e.ids for e in self.jetons.encode_batch(textes)]
        listes = [x if len(x) <= JETONS_MAX else [*x[: JETONS_MAX - 1], x[-1]] for x in listes]  # le dernier marque la fin
        ids = np.full((len(listes), max(map(len, listes))), 1, dtype=np.int64)  # 1 : remplissage
        masque = np.zeros_like(ids)
        for i, x in enumerate(listes):
            ids[i, : len(x)], masque[i, : len(x)] = x, 1
        sortie = self.modele.run(None, {"input_ids": ids, "attention_mask": masque, "token_type_ids": np.zeros_like(ids)})[0]
        moyenne = (sortie * masque[:, :, None]).sum(axis=1) / masque.sum(axis=1, keepdims=True)
        return (moyenne / np.linalg.norm(moyenne, axis=1, keepdims=True)).astype(np.float32)


def morceaux(titre: str, texte: str) -> list[str]:
    """Phrases regroupées en morceaux courts, chacun précédé du titre : une fiche entière dilue le sens."""
    blocs, bloc = [], ""
    for phrase in re.split(r"(?<=[.!?;:])\s*(?=[A-ZÀÉÈÊÎÔ])", " ".join(texte.split())):
        if bloc and len(bloc) + len(phrase) > TAILLE_MORCEAU:
            blocs.append(bloc)
            bloc = ""
        bloc = f"{bloc} {phrase}".strip()
    return [f"passage: {titre}. {x}" for x in [*blocs, bloc]]


def fusionner(*classements: list[int]) -> list[int]:
    """Fusion par rangs : une fiche bien placée dans les deux listes passe devant."""
    points: dict[int, float] = {}
    for classement in classements:
        for place, numero in enumerate(classement[:PROFONDEUR], start=1):
            points[numero] = points.get(numero, 0) + 1 / (K + place)
    return sorted(points, key=lambda numero: (-points[numero], numero))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    telecharger_modele()
    encoder = Encodeur()
    with closing(ouvrir_base()) as base:
        lots = charger_lots(base)
        visees = {n for cas in lots.values() for _, bonnes in cas for n in sorted(bonnes)[:6]}
        numeros = [n for (n,) in base.execute("SELECT numero_aria FROM accident ORDER BY numero_aria")]
        retenues = sorted(visees | set(random.Random(2).sample(numeros, FICHES_TIREES)))
        textes, proprietaire = [], []
        for place, numero in enumerate(retenues):
            blocs = morceaux(*base.execute("SELECT titre, contenu FROM accident WHERE numero_aria = ?", (numero,)).fetchone())
            textes += blocs
            proprietaire += [place] * len(blocs)
        print(f"{len(retenues)} fiches, {len(textes)} morceaux à transformer")
        vecteurs = np.zeros((len(textes), 384), dtype=np.float32)
        ordre = sorted(range(len(textes)), key=lambda i: len(textes[i]))  # des longueurs voisines vont plus vite ensemble
        for debut in range(0, len(ordre), 32):
            lot = ordre[debut : debut + 32]
            vecteurs[lot] = encoder([textes[i] for i in lot])

        for nom_lot, cas in lots.items():
            rangs: dict[str, list[int | None]] = {"mots": [], "sens": [], "fusion": []}
            for texte, bonnes in cas:
                meilleure = np.full(len(retenues), -1.0, dtype=np.float32)  # note du meilleur morceau de chaque fiche
                np.maximum.at(meilleure, proprietaire, vecteurs @ encoder([f"query: {texte}"])[0])
                sens = [retenues[i] for i in np.argsort(-meilleure, kind="stable")]
                requete = "SELECT rowid FROM accident_fts WHERE accident_fts MATCH ? ORDER BY rank LIMIT 1000"
                mots = [n for (n,) in base.execute(requete, (requete_plein_texte(texte),))]
                for nom, classement in {"mots": mots, "sens": sens, "fusion": fusionner(mots, sens)}.items():
                    rangs[nom].append(next((r for r, n in enumerate(classement, start=1) if n in bonnes), None))
            print(f"\nLot « {nom_lot} », {len(cas)} descriptions")
            for nom, places in rangs.items():
                dix, cinquante = (sum(r is not None and r <= n for r in places) for n in (10, 50))
                print(f"  {nom:7} 10 premiers : {dix:2}/{len(cas)}   50 premiers : {cinquante:2}/{len(cas)}   {places}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
