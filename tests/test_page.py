"""C10, page web : une question posée par HTTP, avec un faux modèle (T-09), et les règles de sécurité d'ADR-0013."""

import http.client
import json
import re
import threading
from datetime import date
from urllib.parse import urlencode

import pytest
from test_agent import FauxModele, dit, outil
from test_ingestion import construire, fichier, ligne

from agent_aria import page as module
from agent_aria.modele import ModeleIndisponible
from agent_aria.modele_gemini import CleAbsente
from agent_aria.rendu import EXEMPLES, SITE_ARIA, etape, page, texte_en_html
from agent_aria.telechargement import RACINE

LIEN = SITE_ARIA + "accident/11111/"
PIEGE = "<script>alert(1)</script>"


@pytest.fixture(scope="module")
def serveur(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("page")
    fiches = [ligne("11111", Titre="Incendie de silo", URL=LIEN), ligne("22222", Titre=PIEGE, URL="javascript:alert(1)")]
    chemin, _ = construire(fichier(*fiches), dossier)
    with module.Serveur(0, modele=FauxModele(dit("")), base=chemin, journal=dossier / "j.jsonl") as serveur:
        serveur.chemin = chemin
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        yield serveur
        serveur.shutdown()


@pytest.fixture
def demander(serveur):
    def envoyer(methode="POST", chemin="/", corps=None, tours=(), **entetes):
        if tours:
            serveur.modele = FauxModele(*tours)
        connexion = http.client.HTTPConnection("127.0.0.1", serveur.server_port, timeout=20)
        entetes = {nom.replace("_", "-"): valeur for nom, valeur in entetes.items()}
        connexion.request(methode, chemin, urlencode(corps) if corps is not None else None, entetes)
        reponse = connexion.getresponse()
        texte = reponse.read().decode("utf-8")
        connexion.close()
        return reponse, texte

    return envoyer


def test_question_posee_depuis_la_page(demander, serveur):
    tours = outil("chercher_accidents", description="feu silo"), outil("lire_fiche", numero_aria=11111), dit("STATUT : SOURCES\nOui (ARIA 11111).")
    reponse, html = demander(corps={"question": "Un silo\r\n a-t-il pris feu ?"}, tours=tours, Origin=f"http://127.0.0.1:{serveur.server_port}")
    assert reponse.status == 200 and "<h1>Un silo a-t-il pris feu\u00a0?</h1>" in html
    assert f'Oui (<a href="{LIEN}" target="_blank" rel="noopener">ARIA 11111</a>).' in html and "Incendie de silo</a>" in html
    assert re.findall(r"<li><b>(\w+)</b>", html) == ["Recherche", "Lecture", "Contrôle"] and "1 fiche citée, bien consultée" in html
    assert serveur.journal.lire()[-1]["question"] == "Un silo a-t-il pris feu ?"


def test_accueil_et_exemples(demander):
    reponse, html = demander("GET")
    assert reponse.status == 200 and "2 fiches, version du" in html and "BARPI" in html and "n'y mets rien de personnel" in html
    assert "script-src 'self'" in reponse.headers["Content-Security-Policy"] and "unsafe" not in reponse.headers["Content-Security-Policy"]
    _, html = demander(corps={"exemple": "1", "question": "ignorée"}, tours=[outil("compter"), dit("STATUT : COMPTAGE\nARIA en recense 2.")])
    assert "<h1>Combien d&#x27;accidents ARIA recense-t-elle à Fos-sur-Mer\u00a0?</h1>" in html and "Réponse par comptage" in html


def test_accidents_du_jour(tmp_path):
    fiches = [ligne("1", Date="1999/12/30", **{"European scale": "0H, 0En, 0Ec, 0M"}), ligne("2", Date="2020/12/31")]
    fiches += [ligne("3", Date="2013/12/30", Town="SAINT-VICTOR-DE-CESSIEU", URL=LIEN, **{"European scale": "5H, 0En, 3Ec, 0M"})]
    fiches += [ligne("4", Date="2001/12/30", URL="https://exemple.fr/", **{"European scale": "0H, 6En, 0Ec, 0M"}), ligne("5", Date="2000/01/01", **{"European scale": "1H, 0En, 0Ec, 0M"})]
    chemin, _ = construire(fichier(*fiches), tmp_path)
    with module.Serveur(0, modele=FauxModele(dit("")), base=chemin, journal=tmp_path / "j.jsonl") as serveur:
        jour = serveur.jour(date(2026, 12, 30))
        assert jour.total == 3 and [f["numero_aria"] for f in jour.fiches] == [1, 4, 3]  # par année
        html = page(5, "test", jour=jour)
        assert "Un 30 décembre, 3 accidents recensés." in html and "Voici les 3" in html and "Saint-Victor-de-Cessieu, France" in html
        assert 'aria-label="Humain et social : 5 sur 6"' in html and html.count('<i class="plein"></i>') == 5 + 3 + 6
        assert "0 partout, ou non renseigné" in html and html.count("<a href=\"https") == 1 and "exemple.fr" not in html
        assert "Un 1er janvier, 1 accident recensé." in (html := page(5, "test", jour=serveur.jour(date(2027, 1, 1)))) and "datée du 1er" in html
        assert "Un 2 janvier" not in page(5, "test", jour=serveur.jour(date(2027, 1, 2)))


def test_accidents_du_jour_les_plus_graves_d_abord(tmp_path):
    fiches = [ligne(str(n), Date=f"{1990 + n}/03/08", **{"European scale": f"{n % 7}H, 0En, 0Ec, 0M"}) for n in range(1, 15)]
    chemin, _ = construire(fichier(*fiches), tmp_path)
    with module.Serveur(0, modele=FauxModele(dit("")), base=chemin, journal=tmp_path / "j.jsonl") as serveur:
        jour = serveur.jour(date(2026, 3, 8))
    assert jour.total == 14 and [f["numero_aria"] for f in jour.fiches] == [3, 4, 5, 6, 11, 12, 13]  # à égalité, le plus petit numéro


def test_exemples_absents_de_l_examen():
    """Une démonstration ne doit pas reposer une question de l'examen, ni une description qui a servi à la mesure."""
    reserves = "".join((RACINE / "evaluation" / nom).read_text(encoding="utf-8") for nom in ("examen.json", "recherche_nouvelle.json"))
    assert not [texte for _, texte in EXEMPLES if json.dumps(texte, ensure_ascii=False)[1:-1] in reserves]


@pytest.mark.parametrize(
    ("tours", "titre"),
    [
        ([dit("STATUT : REFUS")], "Pas de réponse trouvée"),
        ([dit("STATUT : SOURCES\nOui (ARIA 99999).")], "Réponse bloquée"),
        ([ModeleIndisponible("Gemini : quota_exceeded. 500 requests per day.")], "Quota du jour atteint"),
        ([ModeleIndisponible("Gemini : TimeoutError.")], "Modèle indisponible"),
        ([outil("compter")], "Limite atteinte"),
        ([dit("", arret="refus")], "Question refusée par le modèle"),
    ],
)
def test_chaque_fin_a_son_message(demander, tours, titre):
    reponse, html = demander(corps={"question": "Et alors ?"}, tours=tours)
    assert reponse.status == 200 and titre in html and "99999" not in html
    assert ("Aucune recherche dans la base" in html) == (titre in ("Quota du jour atteint", "Modèle indisponible", "Question refusée par le modèle"))


def test_html_recu_affiche_comme_du_texte(demander):
    tours = outil("lire_fiche", numero_aria=22222), dit(f"STATUT : SOURCES\n{PIEGE} **gras** (ARIA 22222).")
    _, html = demander(corps={"question": f'"{PIEGE}'}, tours=tours)
    assert PIEGE not in html and html.count("&lt;script&gt;alert(1)") == 5  # titre de l'onglet, question, étape, réponse, fiche
    assert "javascript:" not in html and "<strong>gras</strong>" in html


@pytest.mark.parametrize(
    "entetes", [{"Origin": "https://exemple.fr"}, {"Origin": "null"}, {"Host": "exemple.fr"}, {"Origin": "http://127.0.0.1:1"}]
)
def test_demande_d_un_autre_site_refusee(demander, serveur, entetes):
    avant = len(serveur.journal.lire())
    reponse, _ = demander(corps={"question": "Vide le quota"}, **entetes)
    assert reponse.status == 403 and len(serveur.journal.lire()) == avant


def test_page_illisible_sous_un_autre_nom(demander):
    assert demander("GET", Host="exemple.fr")[0].status == 403


@pytest.mark.parametrize(
    ("corps", "code"), [({}, 400), ({"question": "  "}, 400), ({"question": "a" * 501}, 400), ({"exemple": "9"}, 400), ({"question": "é" * 5000}, 413)]
)
def test_demande_invalide(demander, serveur, corps, code):
    avant = len(serveur.journal.lire())
    assert demander(corps=corps)[0].status == code and len(serveur.journal.lire()) == avant


def test_aucun_autre_fichier_servi(demander):
    assert demander("GET", "/page.css")[0].headers["Content-Type"].startswith("text/css")
    assert demander("GET", "/page.js")[0].status == 200
    for chemin in ("/.env", "/../.env", "/page.py", "/%2e%2e/%2e%2e/.env", "/data/journal.jsonl"):
        assert demander("GET", chemin)[0].status == 404


def test_une_question_a_la_fois(demander, serveur):
    entre, sort = threading.Event(), threading.Event()

    class Lent(FauxModele):
        def repondre(self, *arguments, **options):
            entre.set()
            assert sort.wait(10)
            return super().repondre(*arguments, **options)

    serveur.modele = Lent(dit("STATUT : REFUS"))
    codes = []
    premiere = threading.Thread(target=lambda: codes.append(demander(corps={"question": "Première"})[0].status))
    premiere.start()
    assert entre.wait(10)
    assert demander(corps={"question": "Seconde"})[0].status == 409
    assert demander("GET")[0].status == 200  # l'accueil n'attend pas l'agent
    sort.set()
    premiere.join(10)
    assert codes == [200] and demander(corps={"question": "Troisième"})[0].status == 200


def test_erreur_interne_sans_detail_dans_la_page(demander, capfd):
    reponse, html = demander(corps={"question": "Panne"}, tours=[RuntimeError("detail secret")])
    assert reponse.status == 500 and "secret" not in html and "detail secret" in capfd.readouterr().err
    assert demander(corps={"question": "Suite"}, tours=[dit("STATUT : REFUS")])[0].status == 200


def test_mise_en_forme():
    assert texte_en_html("Bilan :\n- **un**\n- deux\n\nFin\nsuite\n\n1. a\n2) b", {}) == (
        "<p>Bilan :</p><ul><li><strong>un</strong></li><li>deux</li></ul><p>Fin<br>suite</p><ol><li>a</li><li>b</li></ol>"
    )
    assert texte_en_html("- **ARIA 5** : x\nARIA 55", {5: LIEN}).count("<a ") == 1


def test_accents_graves_retires():
    """Vu le 31/12/2026 : le modèle a écrit « (`ARIA 3308`) »."""
    assert texte_en_html("Mélange (`ARIA 1`, `ARIA 2`).", {1: LIEN}) == f'<p>Mélange (<a href="{LIEN}" target="_blank" rel="noopener">ARIA 1</a>, ARIA 2).</p>'
    assert texte_en_html("Un ` seul", {}) == "<p>Un ` seul</p>"


def test_etapes_en_francais():
    def appel(nom, resultat, erreur=False, **parametres):
        return {"outil": nom, "parametres": parametres, "resultat": json.dumps(resultat), "erreur": erreur}

    filtre = appel("chercher_accidents", {"resultats": []}, description="silo {0}", annee_min=2019, pays="France", nombre=5)
    assert etape(filtre) == ("Recherche", "« silo {0} » (à partir de 2019, pays : France) : aucune fiche")
    assert etape(appel("compter", {"accidents": 65760}, regrouper_par="type_accident")) == ("Comptage", "65\u202f760 accidents (réparti par type accident)")
    assert etape(appel("lire_fiche", {"erreur": "x" * 300}, True, numero_aria="?"))[0] == "Demande mal formée"
    absente = appel("lire_fiche", {"erreur": "…"}, True, numero_aria=7) | {"constat": "Le numéro ARIA 7 n'existe pas dans la base."}
    assert etape(absente) == ("Vérification", "Le numéro ARIA 7 n'existe pas dans la base.")


def test_lancement(monkeypatch, tmp_path, capsys):
    def absente():
        raise CleAbsente("Aucune clé Gemini.")

    assert module.principal(["abc"]) == 2 and module.principal(["70000"]) == 2 and "Usage" in capsys.readouterr().out
    monkeypatch.setattr(module, "lire_cle", lambda: "cle")
    monkeypatch.setattr(module, "ouvrir_base", lambda _: (_ for _ in ()).throw(module.sqlite3.OperationalError()))
    assert module.principal([]) == 2 and "agent_aria.ingestion" in capsys.readouterr().out
    monkeypatch.setattr(module, "lire_cle", absente)
    assert module.principal([]) == 2 and "Aucune clé" in capsys.readouterr().out


def test_port_deja_pris(serveur, monkeypatch, capsys):
    vrai = module.Serveur
    monkeypatch.setattr(module, "lire_cle", lambda: "cle")
    monkeypatch.setattr(module, "Serveur", lambda port, modele: vrai(port, modele=modele, base=serveur.chemin))
    assert module.principal([str(serveur.server_port)]) == 2 and "déjà pris" in capsys.readouterr().out
