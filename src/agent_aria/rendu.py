"""C10, partie affichage : transforme une réponse et sa ligne de journal en page HTML (ADR-0013).

Tout ce qui vient de la question, du modèle ou d'une fiche passe par `escape` : ce sont des données, jamais du HTML.
"""

import json
import re
from dataclasses import dataclass
from datetime import date
from html import escape

from agent_aria.agent import Resultat

SITE_ARIA = "https://www.aria.developpement-durable.gouv.fr/"
QUESTION_MAX = 500  # caractères
EXEMPLES = (
    ("Trouver", "Que retenir des incendies de silos ?"),
    ("Compter", "Combien d'accidents ARIA recense-t-elle à Fos-sur-Mer ?"),
    ("Lire", "Que dit la fiche ARIA 49171 sur les produits touchés et sur les conséquences pour les salariés ?"),
    ("Refuser", "Que s'est-il passé dans l'accident ARIA 70123 ?"),
)
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
AXES = (("M", "Matières dangereuses"), ("H", "Humain et social"), ("En", "Environnement"), ("Ec", "Économie"))
NOTE_ECHELLE = """L'échelle européenne note la gravité de 0 à 6 dans quatre domaines. Elle ne dit pas combien de personnes ont été touchées,
et un 0 peut vouloir dire « non renseigné »."""
BILANS = {
    ("acceptee", "SOURCES"): ("bon", "Réponse avec sources", "Le programme a vérifié que chaque fiche citée existe et que l'agent l'a consultée. "
     "Il ne vérifie pas le sens : avant de t'appuyer sur une phrase, ouvre sa fiche."),
    ("acceptee", "COMPTAGE"): ("bon", "Réponse par comptage", "L'agent a compté dans la base. Ce sont des accidents recensés, pas tous les accidents réels."),
    ("acceptee", "REFUS"): ("neutre", "Pas de réponse trouvée", "L'agent préfère le dire plutôt qu'inventer."),
    "bloquee": ("alerte", "Réponse bloquée", "Le programme a refusé la réponse deux fois. Elle n'est pas affichée."),
    "limite": ("alerte", "Limite atteinte", "L'agent s'arrête seul quand il cherche trop longtemps."),
    "refus_fournisseur": ("alerte", "Question refusée par le modèle", "Le refus vient du fournisseur du modèle, pas de la base."),
    "panne": ("alerte", "Modèle indisponible", "La base fonctionne, mais le modèle de langage ne répond pas."),
    "quota": ("alerte", "Quota du jour atteint", "La version gratuite du modèle a une limite par jour. Le détail dit dans combien de temps elle revient."),
}
_FILTRES = {
    "annee_min": "à partir de {}", "annee_max": "jusqu'en {}", "pays": "pays : {}", "departement": "département : {}", "commune": "commune : {}",
    "type_accident": "type : {}", "type_evenement": "événement : {}", "cause": "cause : {}", "consequence": "conséquence : {}",
    "regrouper_par": "réparti par {}",
}  # fmt: skip
_GRAS = re.compile(r"\*\*(.+?)\*\*")
_CODE = re.compile(r"`([^`]+)`")
_CITATION = re.compile(r"\bARIA\s+(\d+)")
_INDICE = re.compile(r"([0-6])(H|En|Ec|M)\b")
_PARTICULE = re.compile(r"(?<=[-' ])(?:De|Du|Des|La|Le|Les|Sur|Sous|En|Et|Au|Aux|D|L)(?=[-' ])")
_PUCE = re.compile(r"\s*(?:([-*•])|\d+[.)])\s+(.*)")


@dataclass(frozen=True)
class Vue:
    """Ce qu'il faut pour afficher une réponse. `fiches` : les fiches citées, lues dans la base."""

    question: str
    resultat: Resultat
    trace: dict
    fiches: tuple[dict, ...]


@dataclass(frozen=True)
class Jour:
    """Ce qui s'est passé à la même date, toutes années confondues. `fiches` : les plus hautes sur l'échelle européenne."""

    date: date
    total: int
    fiches: list[dict]


def page(accidents: int, version: str, *, question: str = "", vue: Vue | None = None, erreur: str = "", jour: Jour | None = None) -> str:
    titre = f"{question} | Agent ARIA" if question else "Agent ARIA"
    marque = f'<p class="marque"><a href="/">Agent ARIA</a><span>{_nombre(accidents)} fiches, version du {_date(version)}</span></p>'
    if vue:
        corps = _reponse(vue, marque)
    else:
        corps = _accueil(marque, question, erreur, jour)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f58a1f">
<title>{escape(titre)}</title>
<link rel="stylesheet" href="/page.css">
<link rel="icon" href="data:,">
<script src="/page.js" defer></script>
</head>
<body>
<main>
{corps}
</main>
<footer><div class="cadre">
<p><strong>Ce n'est pas un outil de sécurité.</strong> Une réponse fausse reste possible : lis la fiche citée avant d'agir.</p>
<p>Source : BARPI, base ARIA, usage non commercial. Projet personnel, sans lien avec le BARPI.</p>
</div></footer>
</body>
</html>
"""


def _accueil(marque: str, question: str, erreur: str, jour: Jour | None) -> str:
    alerte = f'<p class="erreur" role="alert">{escape(erreur)}</p>' if erreur else ""
    return f"""<div class="plaque"><div class="cadre">
{marque}
<h1 class="accroche">Que <span class="insecable">s’est-il</span> déjà passé&nbsp;?</h1>
{alerte}
{_formulaire("Pose une question sur les accidents industriels. L'agent lit la base publique ARIA et cite ses sources.", question)}
</div></div>
{_ce_jour_la(jour) if jour and jour.fiches else ""}"""


def _ce_jour_la(jour: Jour) -> str:
    quantieme = f"{'1er' if jour.date.day == 1 else jour.date.day} {MOIS[jour.date.month - 1]}"
    nombre = "1 accident recensé" if jour.total == 1 else f"{_nombre(jour.total)} accidents recensés"
    choix = f"Voici les {len(jour.fiches)} qui montent le plus haut sur l'échelle européenne." if len(jour.fiches) > 1 else ""
    premier = " Quand le jour exact est inconnu, une fiche peut être datée du 1er du mois." if jour.date.day == 1 else ""
    return f"""<p class="barre"><span class="cadre"><strong>Un {quantieme}, {nombre}.</strong> {choix}</span></p>
<section class="cadre liste" aria-label="Accidents survenus un {quantieme}">
{_fiches(jour.fiches)}
<p class="note">{NOTE_ECHELLE}{premier}</p>
</section>"""


def _formulaire(libelle: str, question: str = "") -> str:
    return f"""<form method="post" action="/">
<label for="question">{libelle}</label>
<div class="champ"><textarea id="question" name="question" rows="1" maxlength="{QUESTION_MAX}" required>{escape(question)}</textarea>
<button type="submit">Demander</button></div>
<p class="vie">Ta question est envoyée à Google, qui peut la réutiliser : n'y mets rien de personnel.</p>
<p id="attente" role="status" hidden>L'agent cherche dans la base. Souvent une dizaine de secondes, parfois une minute. <span aria-hidden="true"></span></p>
{_exemples()}
</form>"""


def _exemples() -> str:
    boutons = "".join(
        f'<li><button type="submit" name="exemple" value="{i}" formnovalidate><b>{genre}</b> {_typo(texte)}</button></li>'
        for i, (genre, texte) in enumerate(EXEMPLES)
    )
    return f'<ul class="exemples" aria-label="Exemples de questions">{boutons}</ul>'


def _reponse(vue: Vue, marque: str) -> str:
    fin = "quota" if "quota_exceeded" in vue.trace.get("panne", "") else vue.resultat.etat
    ton, titre, explication = BILANS.get((fin, vue.resultat.statut)) or BILANS[fin]
    panne = f"<p class=\"detail\">Détail : {escape(vue.trace['panne'])}</p>" if "panne" in vue.trace else ""
    etapes = "".join(_etapes(vue))
    sources = f"""<section class="cadre liste"><h2 class="grand">Les fiches citées</h2>
{_fiches(vue.fiches, avec_date=True)}
<p class="note">{NOTE_ECHELLE}</p></section>""" if vue.fiches else ""
    return f"""<div class="plaque"><div class="cadre">
{marque}
<h1{' class="long"' if len(vue.question) > 90 else ""}>{_typo(vue.question)}</h1>
</div></div>
<p class="barre {ton}"><span class="cadre"><strong>{titre}.</strong> {explication}</span></p>
<div class="cadre reponse">
<article><div class="texte">{texte_en_html(vue.resultat.texte, _liens(vue.fiches))}</div>{panne}</article>
<aside>
<h2>Ce que l'agent a fait</h2>
{f'<ol class="etapes">{etapes}</ol>' if etapes else "<p>Aucune recherche dans la base.</p>"}
{_mesures(vue.trace)}
</aside>
</div>
{sources}
<section class="plaque suite"><div class="cadre"><h2 class="grand">Une autre question&nbsp;?</h2>
{_formulaire("Chaque question repart de zéro : l'agent ne se souvient pas de la précédente.")}
</div></section>"""


def texte_en_html(texte: str, liens: dict[int, str]) -> str:
    """Paragraphes, listes et gras. Les accents graves, rares et sans utilité ici, sont retirés."""
    blocs: list[tuple[str, list[str]]] = []
    for ligne in texte.splitlines():
        if not ligne.strip():
            blocs.append(("", []))
            continue
        puce = _PUCE.fullmatch(ligne)
        balise = ("ul" if puce[1] else "ol") if puce else "p"
        if not blocs or blocs[-1][0] != balise:
            blocs.append((balise, []))
        blocs[-1][1].append(_en_ligne(puce[2] if puce else ligne, liens))
    return "".join(
        f"<p>{'<br>'.join(lignes)}</p>" if balise == "p" else f"<{balise}>{''.join(f'<li>{x}</li>' for x in lignes)}</{balise}>"
        for balise, lignes in blocs
        if lignes
    )


def _en_ligne(texte: str, liens: dict[int, str]) -> str:
    def citation(trouve: re.Match) -> str:
        return _lien(liens[int(trouve[1])], trouve[0]) if int(trouve[1]) in liens else trouve[0]

    return _CITATION.sub(citation, _GRAS.sub(r"<strong>\1</strong>", _CODE.sub(r"\1", escape(texte))))


def _lien(url: str, contenu: str) -> str:
    """`contenu` est déjà du HTML."""
    return f'<a href="{escape(url)}" target="_blank" rel="noopener">{contenu}</a>'


def _liens(fiches) -> dict[int, str]:
    """Adresse officielle de chaque fiche. Une adresse d'un autre site ne devient jamais un lien."""
    return {f["numero_aria"]: f["url"] for f in fiches if (f["url"] or "").startswith(SITE_ARIA)}


def _fiches(fiches, *, avec_date: bool = False) -> str:
    liens = _liens(fiches)
    noms = "".join(f"<span>{nom}</span>" for _, nom in AXES)
    lignes = "".join(_fiche(f, liens, avec_date) for f in fiches)
    return f'<div class="tetes" aria-hidden="true"><span></span><span></span><div class="echelle">{noms}</div></div>\n<ol class="faits">{lignes}</ol>'


def _fiche(fiche: dict, liens: dict[int, str], avec_date: bool) -> str:
    numero, titre = fiche["numero_aria"], fiche["titre"]
    titre = escape(titre[:1].upper() + titre[1:])
    lieu = ", ".join(escape(_lieu(x)) for x in (fiche["commune"], fiche["pays"]) if x) or "Lieu inconnu"
    quand = f", le {_date(fiche['date'])}" if avec_date else ""
    return (
        f'<li><span class="annee">{escape(fiche["date"][:4])}</span>'
        f'<div class="quoi">{_lien(liens[numero], titre) if numero in liens else titre}<small>{lieu}{quand}. Fiche ARIA {numero}</small></div>'
        f'<div class="echelle">{_echelle(fiche["echelle"])}</div></li>'
    )


def _lieu(nom: str) -> str:
    """« SAINT-VICTOR-DE-CESSIEU » devient « Saint-Victor-de-Cessieu »."""
    return _PARTICULE.sub(lambda trouve: trouve[0].lower(), nom.title())


def _echelle(echelle: str | None) -> str:
    """Les quatre indices en cases pleines. Tout à zéro est dit en toutes lettres : la base ne distingue pas « rien » de « non renseigné »."""
    niveaux = {code: int(niveau) for niveau, code in _INDICE.findall(echelle or "")}
    if not any(niveaux.values()):
        return '<span class="rien">0 partout, ou non renseigné</span>'
    return "".join(_axe(nom, niveaux.get(code, 0)) for code, nom in AXES)


def _axe(nom: str, niveau: int) -> str:
    texte = f'role="img" aria-label="{nom} : {niveau} sur 6"'
    cases = "".join('<i class="plein"></i>' if rang < niveau else "<i></i>" for rang in range(6))
    dessin = f'<span class="cases" {texte}>{cases}</span>' if niveau else f'<span class="zero" {texte}>0</span>'
    return f'<span class="axe"><em aria-hidden="true">{nom}</em>{dessin}</span>'


def _etapes(vue: Vue) -> list[str]:
    etapes = [etape(appel) for appel in vue.trace["appels"]]
    corrigee, etat, statut = bool(vue.trace["problemes"]), vue.resultat.etat, vue.resultat.statut
    if corrigee:
        etapes.append(("Contrôle", "réponse refusée par le programme, correction demandée"))
    if etat == "bloquee":
        etapes.append(("Contrôle", "réponse refusée une seconde fois, donc bloquée"))
    elif etat == "acceptee" and statut == "SOURCES":
        nombre = len(vue.resultat.cites)
        etapes.append(("Contrôle", "1 fiche citée, bien consultée" if nombre == 1 else f"{nombre} fiches citées, toutes consultées"))
    elif etat == "acceptee" and statut == "COMPTAGE":
        etapes.append(("Contrôle", "le comptage a bien été fait dans la base"))
    elif etat == "acceptee":
        etapes.append(("Refus", "texte écrit par le programme, pas par le modèle"))
    return [f"<li><b>{escape(titre)}</b> {escape(detail)}</li>" for titre, detail in etapes]


def etape(appel: dict) -> tuple[str, str]:
    """Un appel d'outil du journal, en français : ce que l'agent a demandé, puis ce qu'il a reçu."""
    parametres = appel["parametres"] if isinstance(appel["parametres"], dict) else {}
    resultat = json.loads(appel["resultat"])
    filtres = ", ".join(_FILTRES[nom].format(str(v).replace("_", " ")) for nom, v in parametres.items() if nom in _FILTRES and v is not None)
    if appel.get("constat") and appel["erreur"]:  # l'outil a prouvé une absence, par exemple un numéro qui n'existe pas
        return "Vérification", appel["constat"]
    if appel["erreur"]:
        return "Demande mal formée", _court(resultat["erreur"])
    if appel["outil"] == "chercher_accidents":
        nombre = len(resultat["resultats"])
        recu = "aucune fiche" if not nombre else "1 fiche trouvée" if nombre == 1 else f"{nombre} fiches trouvées"
        return "Recherche", f"« {_court(' '.join(parametres['description'].split()))} »{f' ({filtres})' if filtres else ''} : {recu}"
    if appel["outil"] == "lire_fiche":
        return "Lecture", f"ARIA {resultat['numero_aria']}, {resultat['titre']}"
    return "Comptage", f"{_nombre(resultat['accidents'])} accidents ({filtres or 'toute la base'})"


def _mesures(trace: dict) -> str:
    versions = trace["versions"]
    lignes = (
        ("Durée", f"{trace['secondes']:.1f} s".replace(".", ",")),
        ("Appels au modèle", str(trace["tours"])),
        ("Coût", f"{trace['cout']:.4f} $".replace(".", ",") if trace["cout"] else "0 $"),
        ("Modèle", versions["modele"]),
        ("Base ARIA", _date(versions["base"]["version"])),
        ("Code", versions["code"]),
        ("Consigne", versions["consigne"]),
    )
    return '<dl class="mesures">' + "".join(f"<div><dt>{nom}</dt><dd>{escape(valeur)}</dd></div>" for nom, valeur in lignes) + "</dl>"


def _typo(texte: str) -> str:
    """Texte échappé, avec une espace insécable avant « ? ! : ; » : le signe ne part jamais seul à la ligne."""
    return re.sub(r" (?=[?!:;](?:\s|$))", "\u00a0", escape(texte))


def _court(texte: str, taille: int = 200) -> str:
    return texte if len(texte) <= taille else texte[: taille - 1].rstrip() + "…"


def _nombre(valeur: int) -> str:
    return f"{valeur:,}".replace(",", "\u202f")


def _date(iso: str) -> str:
    return re.sub(r"\A(\d+)-(\d+)-(\d+)\Z", r"\3/\2/\1", escape(iso))
