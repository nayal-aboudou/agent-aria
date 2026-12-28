"""C9 : l'examen (EF-08, règles dans DOC-06). Pose les questions, note ce qui est sans ambiguïté, écrit le rapport.

Sans argument   : bilan seul, aucun appel au modèle.
--essai R07 R13 : essaie ce programme sur des questions de réglage, dans un journal à part.
--passer        : l'examen, environ 95 appels. Une question qui a eu sa réponse n'est jamais reposée.
Après une panne ou la fin du quota gratuit, relancer la même commande : seules les questions sans réponse sont posées.
Lancer : uv run python scripts/passer_examen.py
"""

import hashlib
import json
import re
import sqlite3
import statistics
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass

from mesurer_agent import PANNES_DE_SUITE, Cadence, JournalDeMesure
from verifier_questions import DOSSIER, TITRES, charger_questions, fiches_acceptees

from agent_aria.agent import Limites, repondre
from agent_aria.journal import CODE
from agent_aria.modele_gemini import lire_cle
from agent_aria.recherche import normaliser, ouvrir_base, provenance
from agent_aria.telechargement import RACINE

VERDICTS = DOSSIER / "verdicts_examen.json"  # les cas lus à la main : {"E01": {"juste": true, "raison": "..."}}
RAPPORT = DOSSIER / "rapport_examen.md"
SEUIL_JUSTES, SEUIL_REFUS = 24, 4  # DOC-01, fixés avant toute mesure
JUSTE, FAUSSE, A_LIRE = "juste", "fausse", "à lire"
_NOMBRE = re.compile(r"(?<!\d)\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)|\d+")


class ExamenRefuse(Exception):
    """Poser les questions maintenant fausserait l'examen. Le message dit pourquoi."""


@dataclass(frozen=True)
class Note:
    verdict: str
    raison: str
    a_la_main: bool = False


class JournalExamen(JournalDeMesure):
    """Note aussi l'attente due au quota gratuit, qui n'est pas du temps de réponse de l'agent, et l'erreur qui l'a arrêté."""

    def __init__(self, nom: str, modele=None) -> None:
        super().__init__(nom)
        self.modele = modele

    def ajouter(self, ligne: dict) -> None:
        erreur = sys.exc_info()[0]  # la boucle écrit sa ligne même quand une erreur la traverse
        super().ajouter(ligne | {"attente": round(getattr(self.modele, "attente", 0.0), 2), "erreur": erreur and erreur.__name__})


def premieres_reponses(lignes: list[dict]) -> dict[str, dict]:
    """La première réponse de chaque question, jamais la meilleure.

    Une panne du fournisseur ou un arrêt au clavier ne compte pas. Un plantage de l'agent compte : c'est sa faute.
    """
    gardees: dict[str, dict] = {}
    for ligne in lignes:
        if ligne["etat"] != "panne" and ligne["erreur"] != "KeyboardInterrupt":
            gardees.setdefault(ligne["question_id"], ligne)
    return gardees


def nombres(texte: str) -> set[int]:
    return {int(re.sub(r"\D", "", n)) for n in _NOMBRE.findall(texte)}


def noter(question: dict, ligne: dict, acceptees: list[int]) -> Note:
    """Ne tranche que les cas sans ambiguïté. Tout le reste est « à lire »."""
    if ligne["etat"] != "acceptee":
        return Note(FAUSSE, f"aucune réponse ({ligne['etat']})")
    genre, refus = question["type"], ligne["statut"] == "REFUS"
    if genre == "rien":  # un refus est juste sans lecture parce que son texte vient du programme, pas du modèle (ADR-0010)
        return Note(JUSTE, "refus") if refus else Note(A_LIRE, "a répondu : dit-il que la base ne permet pas de savoir ?")
    if refus:
        return Note(FAUSSE, "refus alors que la base permet de répondre")
    if genre == "compter":
        return _noter_comptage(question, ligne["reponse"])
    if genre == "trouver" and not ligne["cites"]:
        return Note(FAUSSE, "aucune fiche citée")
    if set(acceptees) & set(ligne["cites"]):
        return Note(A_LIRE, "bonne fiche citée, faits à vérifier")
    return Note(A_LIRE, "fiche attendue non citée : une autre bonne fiche ?")


def _noter_comptage(question: dict, reponse: str) -> Note:
    valeurs = question["valeur"] if isinstance(question["valeur"], list) else [question["valeur"]]
    attendus = {v for v in valeurs if isinstance(v, int)}
    mots = [v for v in valeurs if not isinstance(v, int)]
    donnes = nombres(reponse) - nombres(question["question"])
    if donnes and not attendus & nombres(reponse):
        return Note(FAUSSE, "le nombre n'est pas celui de la base")
    if attendus <= nombres(reponse) and donnes <= attendus and all(normaliser(m) in normaliser(reponse) for m in mots):
        return Note(JUSTE, "nombre exact")
    return Note(A_LIRE, "nombre absent, incomplet, ou accompagné d'autres nombres")


def notes_finales(questions: list[dict], lignes: dict[str, dict], verdicts: dict[str, dict], base: sqlite3.Connection) -> dict[str, Note]:
    """Un verdict lu à la main ne remplit que les cas « à lire » : il ne peut pas changer une note du programme."""
    notes = {q["id"]: noter(q, lignes[q["id"]], fiches_acceptees(q, base)) for q in questions if q["id"] in lignes}
    for numero, verdict in verdicts.items():
        if numero not in notes or notes[numero].verdict != A_LIRE:
            raise ValueError(f"{numero} : verdict à la main refusé, cette question n'est pas « à lire »")
        if not verdict["raison"].strip():
            raise ValueError(f"{numero} : verdict sans raison")
        notes[numero] = Note(JUSTE if verdict["juste"] else FAUSSE, verdict["raison"], a_la_main=True)
    return notes


def citations(ligne: dict, base: sqlite3.Connection) -> tuple[int, int]:
    """Numéros cités qui existent et que l'agent a consultés, sur tous les numéros cités. Recompté sans les garde-fous."""
    consultes = {n for appel in ligne["appels"] for n in appel["numeros"]}
    existants = {n for n in ligne["cites"] if base.execute("SELECT 1 FROM accident WHERE numero_aria = ?", (n,)).fetchone()}
    return len(existants & consultes), len(ligne["cites"])


def empreinte_examen(base: sqlite3.Connection, questions: list[dict]) -> str:
    """Change si le code, la consigne, le modèle, la base ou une question change."""
    fichiers = [f.read_text(encoding="utf-8") for f in sorted(CODE.iterdir()) if f.suffix in (".py", ".md")]
    return hashlib.sha256("\0".join([*fichiers, json.dumps(questions, sort_keys=True), str(provenance(base))]).encode()).hexdigest()[:12]


def modifications() -> str:
    commande = ["git", "status", "--porcelain", "--", "src", "scripts", "evaluation"]
    return subprocess.run(commande, cwd=RACINE, capture_output=True, text=True, check=True, timeout=10).stdout.strip()


def poser(questions: list[dict], journal: JournalExamen, base: sqlite3.Connection, empreinte: str) -> None:
    lignes = journal.lire()
    if any(ligne["empreinte"] != empreinte for ligne in lignes):
        raise ExamenRefuse("l'agent, la base ou les questions ont changé depuis le début : le reste ne mesurerait pas le même agent.")
    # L'attente entre deux appels ne doit pas compter comme du temps de réponse : la durée est élargie, ici seulement.
    limites, deja, pannes = Limites(secondes=600.0), premieres_reponses(lignes), 0
    for question in (q for q in questions if q["id"] not in deja):
        journal.etiquette = {"question_id": question["id"], "empreinte": empreinte}
        journal.modele.attente = 0.0
        try:
            etat = repondre(question["question"], modele=journal.modele, base=base, journal=journal, limites=limites).etat
        except Exception as erreur:  # déjà écrit au journal comme « erreur_interne » : l'examen continue
            etat = f"erreur_interne ({type(erreur).__name__})"
        print(question["id"], etat)
        pannes = pannes + 1 if etat == "panne" else 0
        if pannes == PANNES_DE_SUITE:
            print("Trois pannes de suite, arrêt :", journal.lire()[-1]["panne"])
            break


def rapport(titre: str, questions: list[dict], lignes: list[dict], verdicts: dict[str, dict], base: sqlite3.Connection) -> tuple[str, bool]:
    """Le texte du rapport, et vrai s'il est complet : toutes les questions posées et tous les cas tranchés."""
    reponses = premieres_reponses(lignes)
    notes = notes_finales(questions, reponses, verdicts, base)
    a_lire = [q for q in questions if q["id"] in notes and notes[q["id"]].verdict == A_LIRE]
    complet = len(notes) == len(questions) and not a_lire

    def justes(genre: str | None = None) -> int:
        return sum(notes[q["id"]].verdict == JUSTE for q in questions if q["id"] in notes and genre in (None, q["type"]))

    total = {genre: sum(q["type"] == genre for q in questions) for genre in TITRES}
    faites = list(reponses.values())
    valides, citees = (sum(x) for x in zip(*(citations(ligne, base) for ligne in faites), strict=True)) if faites else (0, 0)
    texte = [f"# {titre}", "", "Fichier écrit par `scripts/passer_examen.py`. Ne pas le modifier à la main.", ""]
    if not complet:
        texte += [f"**Provisoire** : {len(questions) - len(notes)} questions sans réponse, {len(a_lire)} réponses à lire.", ""]
    texte += ["| Mesure | Résultat | Objectif | Atteint |", "|---|---|---|---|"]
    if len(questions) == 30:  # les seuils de DOC-01 n'ont de sens que pour l'examen entier
        for nom, obtenu, seuil, sur in (("Bonnes réponses", justes(), SEUIL_JUSTES, 30), ("Refus corrects", justes("rien"), SEUIL_REFUS, total["rien"])):
            texte.append(f"| {nom} | {obtenu} sur {sur} | au moins {seuil} | {('oui' if obtenu >= seuil else 'non') if complet else 'en attente'} |")
    else:
        texte.append(f"| Bonnes réponses | {justes()} sur {len(questions)} | essai, sans objectif | |")
    texte += [f"| Citations valides | {valides} sur {citees} | toutes | {'oui' if valides == citees else 'non'} |", ""]
    texte += ["| Type | Justes |", "|---|---|", *(f"| {TITRES[g]} | {justes(g)} sur {n} |" for g, n in total.items() if n), ""]
    if faites:
        durees = [ligne["secondes"] - ligne["attente"] for ligne in faites]
        longues = [n for n, ligne in reponses.items() if ligne["secondes"] - ligne["attente"] > Limites().secondes]
        texte += [
            f"- Durée par question, sans l'attente du quota gratuit : {statistics.median(durees):.0f} s en médiane, {max(durees):.0f} s au plus.",
            f"- Réponses au-delà des {Limites().secondes:.0f} s permises à un utilisateur : {', '.join(longues) or 'aucune'}.",
            f"- Appels au modèle : {sum(ligne['tours'] for ligne in faites)}. Coût : {sum(ligne['cout'] for ligne in faites):.2f} $.",
            f"- Pannes du fournisseur, rejouées et non comptées : {sum(ligne['etat'] == 'panne' for ligne in lignes)}.",
            f"- Modèle : {faites[0]['versions']['modele']}. Code : {faites[0]['versions']['code']}. Empreinte : {faites[0]['empreinte']}.",
            "",
        ]
    texte += ["## Chaque question", "", "| N° | Type | Note | Raison | Tranchée par |", "|---|---|---|---|---|"]
    for q in questions:
        note = notes.get(q["id"], Note("sans réponse", ""))
        texte.append(f"| {q['id']} | {q['type']} | {note.verdict} | {note.raison} | {'lecture' if note.a_la_main else 'programme'} |")
    for q in questions:
        if q["id"] in notes and notes[q["id"]].verdict != JUSTE:
            ligne = reponses[q["id"]]
            texte += ["", f"## {q['id']} : {notes[q['id']].verdict}", "", f"**Question :** {q['question']}", "", f"**Attendu :** {q['attendu']}", ""]
            texte += [f"**Fiches citées :** {', '.join(map(str, ligne['cites'])) or 'aucune'}", "", "**Réponse :**", "", ligne["reponse"] or "(vide)"]
    return "\n".join(texte) + "\n", complet


def main(arguments: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    essai, passer = arguments[:1] == ["--essai"], arguments == ["--passer"]
    if arguments and not essai and not passer:
        print(__doc__)
        return 2
    lots = charger_questions()
    questions = [q for q in lots["reglage"] if q["id"] in arguments[1:]] if essai else lots["examen"]
    if essai and len(questions) != len(arguments) - 1 or not questions:
        print("--essai demande des numéros de questions de réglage, par exemple R07 R13.")
        return 2
    if passer and (changes := modifications()):
        print(f"Examen refusé : des fichiers ne sont pas dans Git, le rapport ne dirait pas quel agent a été noté.\n{changes}")
        return 1
    with closing(ouvrir_base()) as base:
        empreinte = empreinte_examen(base, lots["reglage" if essai else "examen"])
        # Un essai peut être refait après chaque changement de l'agent, l'examen non : son journal est unique.
        journal = JournalExamen(f"journal_essai_{empreinte}.jsonl" if essai else "journal_examen.jsonl")
        if essai or passer:
            journal.modele = Cadence(lire_cle())
            try:
                poser(questions, journal, base, empreinte)
            except ExamenRefuse as raison:
                print("Examen refusé :", raison)
                return 1
        lignes = [ligne for ligne in journal.lire() if ligne["question_id"] in {q["id"] for q in questions}]
        if not lignes:
            print("L'examen n'a pas encore été passé.")
            return 0
        verdicts = json.loads(VERDICTS.read_text(encoding="utf-8")) if not essai and VERDICTS.exists() else {}
        texte, complet = rapport("Essai du programme d'examen" if essai else "Rapport de l'examen", questions, lignes, verdicts, base)
    print("\n" + texte)
    if complet and not essai:
        RAPPORT.write_text(texte, encoding="utf-8", newline="\n")
        print(f"Rapport complet écrit dans {RAPPORT.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
