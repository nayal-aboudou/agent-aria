"""Mesure les défauts du fichier ARIA brut. Lecture seule : chaque chiffre de DOC-05 vient d'ici.

Lancer : uv run python scripts/profil_donnees.py
"""

import csv
import datetime
import hashlib
import re
import sys
from collections import Counter

from agent_aria.telechargement import DOSSIER_BRUT, SOURCE, Source

LIGNES_AVANT_ENTETE = 7
PERDU = re.compile(r"[a-zà-ÿ]\?[a-zà-ÿ]")
ECHELLE = re.compile(r"\dH, \dEn, \dEc, \dM")


def date_valide(texte: str) -> bool:
    try:
        datetime.datetime.strptime(texte, "%Y/%m/%d")
    except ValueError:
        return False
    return True


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    octets = (DOSSIER_BRUT / Source.lire(SOURCE).fichier_local).read_bytes()
    texte = octets.decode("cp1252")
    lignes = texte.split("\n")
    annonce = int(lignes[1].split(";")[1])
    entete = next(csv.reader([lignes[LIGNES_AVANT_ENTETE]], delimiter=";"))

    fiches, cassees = [], []
    for numero, ligne in enumerate(lignes[LIGNES_AVANT_ENTETE + 1 :], start=LIGNES_AVANT_ENTETE + 2):
        if not ligne:
            continue
        try:
            champs = next(csv.reader([ligne], delimiter=";", strict=True))
        except csv.Error:
            champs = []
        if len(champs) == len(entete):
            fiches.append(dict(zip(entete, champs)))
        else:
            cassees.append(numero)

    def m(nom, valeur):
        print(f"{nom:58} {valeur}")

    n = len(fiches)
    m("SHA-256", hashlib.sha256(octets).hexdigest())
    m("lignes annoncées / lues / cassées", f"{annonce} / {n} / {len(cassees)}")
    m("colonnes", len(entete))
    numeros = Counter(f["ARIA Number"] for f in fiches)
    m("numéros distincts", len(numeros))
    m("numéros en double", {k: v for k, v in numeros.items() if v > 1})
    m("dates impossibles", sum(not date_valide(f["Date"]) for f in fiches))
    m("première et dernière date", f"{min(f['Date'] for f in fiches)} et {max(f['Date'] for f in fiches)}")
    m("fiches avant 1988", sum(f["Date"] < "1988" for f in fiches))
    m("France / étranger ou inconnu", f"{sum(f['Pays'] == 'FRANCE' for f in fiches)} / {sum(f['Pays'] != 'FRANCE' for f in fiches)}")
    m("étranger ou inconnu ET département 00", sum(f["Pays"] != "FRANCE" and f["Department"] == "00" for f in fiches))
    m("France ET département NC ou vide", sum(f["Pays"] == "FRANCE" and f["Department"] in ("00", "NC", "") for f in fiches))
    m("conséquences avec le libellé « MORTS »", sum("MORTS" in f["Consequences"].split(",") for f in fiches))
    m("  dont indice humain H à zéro", sum("MORTS" in f["Consequences"].split(",") and f["European scale"].startswith("0H") for f in fiches))
    m("commune « NC »", sum(f["Town"].strip() == "NC" for f in fiches))
    m("échelle au format attendu", sum(bool(ECHELLE.fullmatch(f["European scale"])) for f in fiches))
    m("échelle entièrement à zéro", sum(f["European scale"] == "0H, 0En, 0Ec, 0M" for f in fiches))
    m("adresse ne finissant pas par /numéro/", sum(not f["URL"].endswith(f"/{f['ARIA Number']}/") for f in fiches))
    titres = "\n".join(f["Titre"] + " " + f["Contenu"] for f in fiches)
    m("« ? » entre deux lettres / fiches touchées", f"{len(PERDU.findall(titres))} / {sum(bool(PERDU.search(f['Titre'] + ' ' + f['Contenu'])) for f in fiches)}")
    m("  dont man?uvre (œ perdu) / œ corrects", f"{len(re.findall('man[?]uv', titres))} / {titres.count('œ')}")
    m("fiches avec tabulation dans le texte", sum("\t" in f["Contenu"] for f in fiches))
    longueurs = sorted(len(f["Contenu"]) for f in fiches)
    m("texte : total, médiane, 90 %, maximum (caractères)", f"{sum(longueurs)}, {longueurs[n // 2]}, {longueurs[n * 9 // 10]}, {longueurs[-1]}")
    m("textes de moins de 100 caractères", sum(x < 100 for x in longueurs))
    textes = Counter(f["Contenu"] for f in fiches)
    m("fiches dont le texte est la copie d'une autre", sum(v - 1 for v in textes.values()))
    m("texte sans ponctuation finale", sum(f["Contenu"].rstrip()[-1:] not in tuple('.!?)»…"') for f in fiches))
    print("\nColonnes : part de fiches vides")
    for colonne in entete:
        vides = sum(not f[colonne].strip() for f in fiches)
        print(f"  {colonne:18} {vides:6}  {vides / n:6.1%}")
    return 0 if annonce == n and not cassees else 1


if __name__ == "__main__":
    sys.exit(main())
