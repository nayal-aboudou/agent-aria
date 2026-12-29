"""C4 : les trois outils de l'agent (ADR-0004). Chaque paramètre est contrôlé ici, avant d'approcher la base.

Le modèle ne reçoit jamais une erreur Python. Il reçoit un message clair, qui lui dit comment corriger sa demande. Les
définitions `OUTILS` suivent JSON Schema, un format commun aux fournisseurs de modèles : C6 les traduira.
"""

import difflib
import json
import re
import sqlite3
from dataclasses import dataclass
from functools import cache
from itertools import zip_longest

from agent_aria.ingestion import LIBELLES, decouper
from agent_aria.recherche import (
    CHAMPS_A_LIBELLES,
    COLONNES,
    Resultat,
    autre_nombre,
    chercher,
    compter,
    lire,
    mots_utiles,
    normaliser,
    provenance,
    valeurs,
)

TEXTE_MAX = 6000  # caractères : la plus longue fiche actuelle en fait 5 960
FORMULATION_MAX = 150  # caractères : trois formulations plus longues approchent de 200 ms
PAR_FORMULATION = 5  # fiches gardées pour chaque formulation, donc 15 au plus par recherche
ENTIER_MAX = 10**9
NON_RENSEIGNE = "non renseigné"
LISTES = json.loads(LIBELLES.read_text(encoding="utf-8"))

_ANNEES = {
    "annee_min": {"type": "integer", "description": "Première année gardée, incluse."},
    "annee_max": {"type": "integer", "description": "Dernière année gardée, incluse."},
}
_PAYS = {"type": "string", "description": "Nom du pays en français, par exemple « France » ou « États-Unis »."}
# Trois façons de dire la même situation, cherchées séparément (ADR-0012). Un seul texte ne suffit pas : l'agent y répète les mots
# de l'utilisateur, alors que la fiche emploie ceux d'un rapport.
FORMULATIONS = {
    "mots_utilisateur": "Les mots importants de la question, tels quels.",
    "mots_techniques": (
        "La même situation avec les mots d'un rapport d'accident : noms exacts des lieux, des produits, des équipements et des "
        "dégâts. N'y répète aucun mot de mots_utilisateur. Exemple : « péniche coulée » devient « bateau de transport fluvial naufrage »."
    ),
    "lieu_et_produit": "Le type d'établissement ou d'équipement, puis la matière en cause, avec d'autres synonymes que les deux premiers textes.",
}


def _liste(champ: str, description: str) -> dict:
    return {"type": "string", "enum": LISTES[CHAMPS_A_LIBELLES[champ]]["fr"], "description": description}


OUTILS = [
    {
        "nom": "chercher_accidents",
        "description": (
            "Trouve les fiches ARIA dont le texte ressemble à une situation. La recherche compare des mots, pas le sens : tu écris donc "
            f"la situation de trois façons différentes, et chacune est cherchée séparément. Renvoie au plus {PAR_FORMULATION * len(FORMULATIONS)} "
            "fiches, avec un court extrait. Si rien ne convient, relance-la avec de nouveaux mots. Elle renvoie les fiches les plus "
            "proches, qui ne sont pas toujours pertinentes : lis l'extrait avant de t'en servir. Ne sert pas à compter."
        ),
        "parametres": {
            "type": "object",
            "properties": {
                **{nom: {"type": "string", "description": f"{role} {FORMULATION_MAX} caractères au plus."} for nom, role in FORMULATIONS.items()},
                **_ANNEES,
                # Sans cette précision, le modèle ajoute « France » de lui-même et cache les accidents étrangers (constaté, ADR-0012).
                "pays": _PAYS | {"description": f"À remplir seulement si la question nomme un pays. Sinon, n'écris rien ici. {_PAYS['description']}"},
            },
            "required": list(FORMULATIONS),
            "additionalProperties": False,
        },
    },
    {
        "nom": "lire_fiche",
        "description": (
            "Donne la fiche complète d'un accident à partir de son numéro ARIA : texte entier, causes, conséquences, matières. "
            "À utiliser avant d'affirmer un détail, car l'extrait d'une recherche est incomplet. « non renseigné » veut dire que "
            "l'information manque, pas que la réponse est non."
        ),
        "parametres": {
            "type": "object",
            "properties": {"numero_aria": {"type": "integer", "description": "Le numéro ARIA, par exemple 49171."}},
            "required": ["numero_aria"],
            "additionalProperties": False,
        },
    },
    {
        "nom": "compter",
        "description": (
            "Compte les accidents de la base qui remplissent tous les filtres donnés, et peut les répartir en groupes. Seul moyen "
            "d'obtenir un nombre exact. Compte des accidents, jamais des victimes. Pour chaque champ utilisé, indique dans combien "
            "de fiches il est renseigné ou vide : une fiche vide n'est pas un « non ». Ne sait pas compter selon un mot du texte."
        ),
        "parametres": {
            "type": "object",
            "properties": {
                **_ANNEES,
                "pays": _PAYS,
                "departement": {"type": "string", "description": "Code du département français : « 13 », « 2A », « 974 »."},
                "commune": {"type": "string", "description": "Nom de la commune. Ajoute le département si plusieurs communes ont ce nom."},
                "type_accident": _liste(
                    "type_accident",
                    "IC : installation classée (usine, entrepôt, élevage). ASP : équipement sous pression. TMDROUTE, TMDRAIL, TMDMER, "
                    "TMDFLUV : transport de matières dangereuses par route, rail, mer ou fleuve. CANATMD : canalisation de matières "
                    "dangereuses. CANATRANSGAZ et CANADISTRIGAZ : transport et distribution de gaz. UTILGAZ : gaz chez l'utilisateur. "
                    "CANAVAPES : réseau de vapeur ou d'eau surchauffée. OUVRAGES HYDRAULIQUES : barrages et digues. ACCIRGIE : mines et "
                    "carrières. STOCKSOUT : stockage souterrain. AUTREX : autre.",
                ),
                "type_evenement": _liste("type_evenement", "Ce qui s'est produit."),
                "cause": _liste("cause", "Cause profonde retenue par l'analyse. Vide dans plus de la moitié des fiches."),
                "consequence": _liste("consequence", "« MORTS » : accidents avec au moins un mort, et non le nombre de morts."),
                "regrouper_par": {
                    "type": "string",
                    "enum": [*COLONNES, *CHAMPS_A_LIBELLES],
                    "description": "Répartit le total selon ce champ, du plus grand groupe au plus petit.",
                },
            },
            "required": [],
            "additionalProperties": False,
        },
    },
]


@dataclass(frozen=True)
class Reponse:
    """`numeros` : fiches que le modèle a vraiment vues. Le garde-fou n'accepte que ces citations (ADR-0005).

    `constat` : une absence vérifiée par le programme, écrite pour l'utilisateur. Elle est affichée si l'agent refuse (ADR-0010).
    """

    contenu: dict
    numeros: frozenset[int] = frozenset()
    erreur: bool = False
    constat: str = ""

    def texte(self) -> str:
        """En JSON, le texte d'une fiche reste une donnée entre guillemets : il ne peut pas se mêler au reste du message."""
        return json.dumps(self.contenu, ensure_ascii=False)


class DemandeInvalide(Exception):
    """La demande du modèle ne peut pas être exécutée. Le message lui est destiné, le constat va à l'utilisateur."""

    def __init__(self, message: str, constat: str = "") -> None:
        super().__init__(message)
        self.constat = constat


def executer(base: sqlite3.Connection, nom: str, parametres: dict) -> Reponse:
    """Seule porte d'entrée des outils."""
    try:
        if nom not in _FONCTIONS:
            raise DemandeInvalide(f"L'outil « {nom} » n'existe pas. Outils disponibles : {', '.join(_FONCTIONS)}.")
        return _FONCTIONS[nom](base, **_controler(nom, parametres))
    except DemandeInvalide as refus:
        return Reponse({"erreur": str(refus)}, erreur=True, constat=refus.constat)


def _controler(nom: str, parametres: dict) -> dict:
    schema = next(outil["parametres"] for outil in OUTILS if outil["nom"] == nom)
    if not isinstance(parametres, dict):
        raise DemandeInvalide("Les paramètres doivent être un objet JSON.")
    donnes = {cle: valeur for cle, valeur in parametres.items() if valeur is not None}
    if inconnus := [str(cle) for cle in donnes if cle not in schema["properties"]]:
        raise DemandeInvalide(f"Paramètre inconnu : {', '.join(inconnus)}. Paramètres possibles : {', '.join(schema['properties'])}.")
    if absents := [cle for cle in schema["required"] if cle not in donnes]:
        raise DemandeInvalide(f"Paramètre obligatoire absent : {', '.join(absents)}.")
    propres = {cle: _valeur(cle, valeur, schema["properties"][cle]) for cle, valeur in donnes.items()}
    if propres.get("annee_min", 0) > propres.get("annee_max", ENTIER_MAX):
        raise DemandeInvalide("annee_min est après annee_max.")
    return propres


def _valeur(cle: str, valeur: object, regle: dict) -> int | str:
    if regle["type"] == "integer":
        if isinstance(valeur, str) and re.fullmatch(r"[0-9]{1,9}", valeur.strip()):
            valeur = int(valeur)
        if not isinstance(valeur, int) or isinstance(valeur, bool) or not 0 <= valeur <= ENTIER_MAX:
            raise DemandeInvalide(f"{cle} doit être un nombre entier positif.")
        return valeur
    if not isinstance(valeur, str) or not _cle(valeur):
        raise DemandeInvalide(f"{cle} doit être un texte non vide.")
    if "enum" not in regle:
        return valeur
    for permise in regle["enum"]:
        if _cle(permise) == _cle(valeur):
            return permise
    raise DemandeInvalide(f"« {valeur} » n'est pas une valeur de {cle}. Valeurs possibles : {' ; '.join(regle['enum'])}.")


def _cle(texte: str) -> str:
    """« États-Unis » et « ETATS UNIS » donnent la même clé."""
    return " ".join(re.findall(r"[a-z0-9]+", normaliser(texte)))


@cache
def _ecritures(base: sqlite3.Connection, colonne: str) -> dict[str, list[str]]:
    """Clé -> écritures exactes. La base est en lecture seule : cette liste ne change pas pendant la connexion."""
    par_cle: dict[str, list[str]] = {}
    for valeur in valeurs(base, colonne):
        par_cle.setdefault(_cle(valeur), []).append(valeur)
    return par_cle


def _reconnaitre(base: sqlite3.Connection, colonne: str, valeur: str) -> list[str]:
    """Écritures exactes de ce lieu. Il peut y en avoir deux : la base contient « SAINT LOUIS » et « SAINT-LOUIS »."""
    connues, cle = _ecritures(base, colonne), _cle(valeur)
    if cle in connues:
        return connues[cle]
    if colonne == "departement":
        raise DemandeInvalide(f"Aucun département « {valeur} » dans la base. Donne son code : « 13 », « 2A » ou « 974 ».")
    proches = " ; ".join(connues[x][0] for x in difflib.get_close_matches(cle, connues, n=5, cutoff=0.7))
    raise DemandeInvalide(
        f"La base ne contient aucun accident dont le champ {colonne} est « {valeur} »."
        + (f" Noms qui ressemblent, au cas où il serait mal écrit : {proches}." if proches else ""),
        f"Aucun accident n'est enregistré sous le nom de {colonne} « {valeur} »." + (f" Noms proches : {proches}." if proches else ""),
    )


def _chercher_accidents(base: sqlite3.Connection, pays: str | None = None, **parametres) -> Reponse:
    formulations = {nom: parametres.pop(nom) for nom in FORMULATIONS}
    for nom, texte in formulations.items():
        if len(texte) > FORMULATION_MAX:
            raise DemandeInvalide(f"{nom} est trop long : {len(texte)} caractères, {FORMULATION_MAX} au plus.")
    return chercher_formulations(base, list(formulations.values()), PAR_FORMULATION, pays, **parametres)


def chercher_formulations(base: sqlite3.Connection, formulations: list[str], limite: int, pays: str | None = None, **annees) -> Reponse:
    """Cherche chaque formulation à part, puis alterne les résultats : la première fiche de chacune, puis les deuxièmes, etc."""
    if pays is not None:
        (pays,) = _reconnaitre(base, "pays", pays)
    classements = [chercher(base, texte, pays=pays, limite=limite, **annees) for texte in formulations]
    uniques: dict[int, Resultat] = {}
    for resultat in (r for rang in zip_longest(*classements) for r in rang if r):
        uniques.setdefault(resultat.numero_aria, resultat)
    trouvees, description = list(uniques.values()), " ".join(formulations)
    conseils = [f"Le mot « {mot} » n'est dans aucune fiche, mais « {autre} » y est." for mot, autre in autre_nombre(base, description).items()]
    conseil = {"conseil": " ".join([*conseils, "Relance la recherche avec cette écriture."])} if conseils else {}
    if not trouvees:
        contenu = {"resultats": [], "message": "Aucune fiche ne contient ces mots avec ces filtres. Essaie d'autres mots."}
        return Reponse(contenu | conseil, constat=_mots_absents(description, pays, **annees))
    return Reponse(conseil | {"resultats": [vars(r) for r in trouvees]}, frozenset(r.numero_aria for r in trouvees))


def _mots_absents(description: str, pays: str | None, annee_min: int | None = None, annee_max: int | None = None) -> str:
    """« Mot exact » est important : la recherche ne voit pas « lapins » quand on cherche « lapin »."""
    ecrits = {normaliser(mot): mot.lower() for mot in re.findall(r"[^\W_]+", description)}
    cherches = [ecrits.get(mot, mot) for mot in mots_utiles(description)]  # avec leurs accents, pour l'affichage
    if not cherches:  # que des mots comme « le » ou « accident » : rien n'a été cherché, donc rien n'est prouvé
        return ""
    filtres = {"pays": pays, "à partir de": annee_min, "jusqu'en": annee_max}
    ou = "".join(f", {nom} {valeur}" for nom, valeur in filtres.items() if valeur is not None)
    if len(cherches) == 1:
        return f"Aucune fiche ne contient le mot exact « {cherches[0]} »{ou}."
    return f"Aucune fiche ne contient un seul de ces mots exacts : {', '.join(cherches)}{ou}."


def _lire_fiche(base: sqlite3.Connection, numero_aria: int) -> Reponse:
    fiche = lire(base, numero_aria)
    if fiche is None:
        absence = f"Le numéro ARIA {numero_aria} n'existe pas dans la base."
        return Reponse({"erreur": absence}, erreur=True, constat=absence)
    for champ in CHAMPS_A_LIBELLES.values():  # sans la traduction anglaise
        fiche[champ] = decouper(fiche[champ] or "", LISTES[champ]["fr"], LISTES[champ]["en"])
    texte = fiche.pop("contenu")
    contenu = {
        "numero_aria": fiche["numero_aria"],
        "titre": fiche["titre"],
        "date": fiche["date"],
        "commune": fiche["commune"] or "inconnue",
        "departement": fiche["departement"] or "hors France ou inconnu",
        "pays": fiche["pays"] or "inconnu",
        **{champ: fiche[champ] or NON_RENSEIGNE for champ in ("activite", *CHAMPS_A_LIBELLES.values(), "matieres", "equipements", "perturbations")},
        "echelle_europeenne": fiche["echelle"] or NON_RENSEIGNE,
        "note_echelle": "Niveaux de gravité, jamais un nombre de victimes. Zéro peut vouloir dire « non renseigné ».",
        "texte": texte if len(texte) <= TEXTE_MAX else texte[:TEXTE_MAX] + " [texte coupé]",
        "url": fiche["url"] or NON_RENSEIGNE,
    }
    return Reponse(contenu, frozenset({numero_aria}))


def _compter(
    base: sqlite3.Connection, regrouper_par: str | None = None, annee_min: int | None = None, annee_max: int | None = None, **egal: str
) -> Reponse:
    ecritures = {champ: _reconnaitre(base, champ, v) if champ in COLONNES else [v] for champ, v in egal.items()}
    annees = {"annee_min": annee_min, "annee_max": annee_max}
    resultat = compter(base, egal=ecritures, regrouper_par=regrouper_par, **annees)
    remarques = [f"Accidents recensés dans la base ARIA du {provenance(base)[0]}, qui n'est pas exhaustive. Ce nombre n'est pas un nombre de victimes."]
    if "commune" in ecritures and "departement" not in ecritures:
        lieux = compter(base, egal=ecritures, regrouper_par="departement", **annees).groupes
        if ailleurs := resultat.total - sum(n for _, n in lieux):
            lieux.append(("hors France ou inconnu", ailleurs))
        if len(lieux) > 1:
            detail = ", ".join(f"{departement} ({n})" for departement, n in lieux)
            remarques.append(f"Plusieurs communes portent ce nom. Départements : {detail}.")
    contenu = {
        "accidents": resultat.total,
        "filtres": {nom: v for nom, v in annees.items() if v is not None} | {champ: " ou ".join(v) for champ, v in ecritures.items()},
        "remplissage": {champ: {"fiches_renseignees": oui, "fiches_vides": non} for champ, (oui, non) in resultat.remplissage.items()},
    }
    if regrouper_par:
        contenu["groupes"] = [{regrouper_par: valeur, "accidents": n} for valeur, n in resultat.groupes]
        contenu["groupes_non_affiches"] = resultat.autres_groupes
        if regrouper_par in CHAMPS_A_LIBELLES:
            remarques.append("Une fiche peut être dans plusieurs groupes : ne pas additionner les groupes.")
    return Reponse(contenu | {"remarques": remarques})


_FONCTIONS = {"chercher_accidents": _chercher_accidents, "lire_fiche": _lire_fiche, "compter": _compter}
