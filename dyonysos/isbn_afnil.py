#!/usr/bin/env python3
"""Attribution des ISBN-13 du préfixe AFNIL aux livres Le Fil Indépendant, puis écriture dans Odoo.

Dès que l'AFNIL a attribué un préfixe éditeur (ex. « 979-10-12345 ») ou une liste d'ISBN :
  1. calcule les ISBN-13 du segment (numéro de titre + clé de contrôle modulo 10, poids 1/3) ;
  2. les attribue, dans l'ordre du fichier des titres, aux livres qui n'en ont pas encore ;
  3. tient un registre (TSV) des ISBN déjà attribués : un ISBN n'est JAMAIS réattribué,
     même à un titre abandonné (règle AFNIL) ;
  4. écrit l'ISBN dans le champ code-barres (barcode) du modèle product.template d'Odoo
     (seulement avec --appliquer, jamais par-dessus un code-barres différent).
Le passage Amazon (dyonysos/livres_gtin.py) lit ce champ : un livre doté d'un ISBN valide est
ensuite proposé sur son ISBN, sans exemption GTIN.

Aucun secret dans ce fichier. Variables lues (noms seulement) : ODOO_URL, ODOO_DB, ODOO_API_KEY.

Usage :
  python3 dyonysos/isbn_afnil.py --prefixe 979-10-12345 --titres titres.tsv \
      --registre registre-isbn.tsv --sortie titres-isbn.tsv [--env odoo.env --appliquer]
  python3 dyonysos/isbn_afnil.py --liste liste-afnil.txt ...   (liste d'ISBN fournie par l'AFNIL)
Sans --appliquer : aperçu seul (fichiers de sortie écrits, Odoo non modifié, registre non modifié).
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from datetime import date


# ---------------------------------------------------------------- ISBN
def chiffres(texte):
    return re.sub(r"[^0-9]", "", texte or "")


def cle_isbn13(douze):
    """Clé de contrôle d'un ISBN-13 à partir de ses 12 premiers chiffres."""
    if len(douze) != 12 or not douze.isdigit():
        raise ValueError(f"12 chiffres attendus : {douze!r}")
    s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(douze))
    return str((10 - s % 10) % 10)


def isbn_valide(code):
    c = chiffres(code)
    return len(c) == 13 and c[:3] in ("978", "979") and cle_isbn13(c[:12]) == c[12]


def verifier_prefixe(prefixe):
    """Renvoie (préfixe normalisé, nombre de chiffres du numéro de titre)."""
    p = prefixe.strip().strip("-")
    d = chiffres(p)
    if not re.fullmatch(r"[0-9-]+", p) or d[:3] not in ("978", "979"):
        raise ValueError(f"préfixe invalide (978/979 attendu) : {prefixe!r}")
    k = 12 - len(d)
    if k < 1:
        raise ValueError(f"préfixe trop long, aucun numéro de titre possible : {prefixe!r}")
    return p, k


def capacite(prefixe):
    return 10 ** verifier_prefixe(prefixe)[1]


def isbn_du_prefixe(prefixe, numero):
    """ISBN-13 formaté « préfixe-numéro-clé » pour le numéro de titre donné."""
    p, k = verifier_prefixe(prefixe)
    if not 0 <= numero < 10 ** k:
        raise ValueError(f"numéro {numero} hors du segment ({10 ** k} ISBN)")
    titre = str(numero).zfill(k)
    return f"{p}-{titre}-{cle_isbn13(chiffres(p) + titre)}"


def isbn_de_la_liste(chemin):
    """Liste AFNIL (un ISBN par ligne, tirets permis) ; toute ligne invalide arrête tout."""
    res = []
    with open(os.path.expanduser(chemin), encoding="utf-8") as f:
        for n, ligne in enumerate(f, 1):
            ligne = ligne.strip()
            if not ligne or ligne.startswith("#"):
                continue
            if not isbn_valide(ligne):
                raise ValueError(f"ligne {n} : ISBN invalide {ligne!r}")
            res.append(ligne)
    return res


# ---------------------------------------------------------------- fichiers
def lire_tsv(chemin):
    if not chemin or not os.path.exists(os.path.expanduser(chemin)):
        return []
    with open(os.path.expanduser(chemin), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def ecrire_tsv(chemin, lignes, champs):
    with open(os.path.expanduser(chemin), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter="\t", lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)


CHAMPS_REGISTRE = ["isbn", "sku", "titre", "date"]


def attribuer(titres, candidats, registre, aujourd_hui=None, seulement_vendables=False):
    """Attribue les candidats (itérable d'ISBN) aux titres sans ISBN.

    Renvoie (titres mis à jour, nouvelles lignes du registre). Un ISBN présent dans le
    registre ou déjà porté par un titre n'est jamais repris ; un titre déjà enregistré
    retrouve son ISBN du registre.
    """
    jour = aujourd_hui or date.today().isoformat()
    pris = {chiffres(r["isbn"]) for r in registre}
    par_sku = {r["sku"]: r["isbn"] for r in registre}
    for t in titres:
        if t.get("isbn"):
            pris.add(chiffres(t["isbn"]))
    candidats = iter(candidats)
    nouveaux = []
    for t in titres:
        if t.get("isbn"):
            continue
        if t["sku"] in par_sku:
            t["isbn"] = par_sku[t["sku"]]
            continue
        if seulement_vendables and t.get("disponibilite", "vendable") != "vendable":
            continue
        for isbn in candidats:
            if chiffres(isbn) not in pris:
                break
        else:
            raise SystemExit(f"segment épuisé : plus d'ISBN libre pour {t['sku']}")
        pris.add(chiffres(isbn))
        t["isbn"] = isbn
        nouveaux.append({"isbn": isbn, "sku": t["sku"], "titre": t.get("titre", ""), "date": jour})
    return titres, nouveaux


# ---------------------------------------------------------------- Odoo
def charger_env(chemins):
    for chemin in chemins or []:
        with open(os.path.expanduser(chemin), encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if ligne and not ligne.startswith("#") and "=" in ligne:
                    cle, val = ligne.split("=", 1)
                    os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


def env(nom):
    val = (os.environ.get(nom) or "").strip()
    if not val:
        raise SystemExit(f"variable manquante : {nom}")
    return val


def odoo(modele, methode, corps):
    """API JSON-2 d'Odoo (19+) : clé d'API en jeton porteur."""
    url = env("ODOO_URL").rstrip("/") + f"/json/2/{modele}/{methode}"
    req = urllib.request.Request(url, method="POST", data=json.dumps(corps).encode(),
                                 headers={"Authorization": "bearer " + env("ODOO_API_KEY"),
                                          "X-Odoo-Database": env("ODOO_DB"),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def plan_odoo(titres, lecture):
    """Compare avec Odoo ; renvoie [(id, sku, isbn, action)] avec action ECRIRE/DEJA/CONFLIT/ABSENT."""
    skus = [t["sku"] for t in titres if t.get("isbn")]
    actuels = {r["default_code"]: r for r in lecture(skus)}
    plan = []
    for t in titres:
        if not t.get("isbn"):
            continue
        r = actuels.get(t["sku"])
        isbn = chiffres(t["isbn"])
        if not r:
            plan.append((None, t["sku"], isbn, "ABSENT"))
        elif not r.get("barcode"):
            plan.append((r["id"], t["sku"], isbn, "ECRIRE"))
        elif chiffres(r["barcode"]) == isbn:
            plan.append((r["id"], t["sku"], isbn, "DEJA"))
        else:
            plan.append((r["id"], t["sku"], isbn, "CONFLIT"))
    return plan


def lecture_odoo(skus):
    return odoo("product.template", "search_read",
                {"domain": [["default_code", "in", skus]],
                 "fields": ["id", "default_code", "barcode"]})


def ecriture_odoo(ident, isbn):
    odoo("product.template", "write", {"ids": [ident], "vals": {"barcode": isbn}})


# ---------------------------------------------------------------- principal
def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--prefixe", help="préfixe AFNIL, ex. 979-10-12345 (978/979 + groupe + éditeur)")
    src.add_argument("--liste", help="fichier : un ISBN-13 par ligne, fourni par l'AFNIL")
    p.add_argument("--debut", type=int, default=0, help="premier numéro de titre à utiliser (défaut 0)")
    p.add_argument("--titres", required=True, help="TSV avec au moins sku, titre, isbn")
    p.add_argument("--registre", required=True, help="TSV des ISBN déjà attribués (créé si absent)")
    p.add_argument("--sortie", required=True, help="TSV des titres complétés")
    p.add_argument("--seulement-vendables", action="store_true",
                   help="n'attribue pas aux titres dont la colonne disponibilite n'est pas « vendable »")
    p.add_argument("--env", action="append", help="fichier CLE=valeur (Odoo)")
    p.add_argument("--odoo", action="store_true", help="compare avec Odoo (lecture)")
    p.add_argument("--appliquer", action="store_true",
                   help="écrit le registre et les codes-barres Odoo (sinon aperçu)")
    a = p.parse_args(argv)

    if a.prefixe:
        _, k = verifier_prefixe(a.prefixe)
        candidats = (isbn_du_prefixe(a.prefixe, n) for n in range(a.debut, 10 ** k))
    else:
        candidats = isbn_de_la_liste(a.liste)

    titres = lire_tsv(a.titres)
    if not titres or "sku" not in titres[0]:
        raise SystemExit("fichier des titres vide ou sans colonne sku")
    registre = lire_tsv(a.registre)
    titres, nouveaux = attribuer(titres, candidats, registre,
                                 seulement_vendables=a.seulement_vendables)
    ecrire_tsv(a.sortie, titres, list(titres[0].keys()))
    print(f"{len(nouveaux)} ISBN nouveaux ; sortie : {a.sortie}")
    for n in nouveaux:
        print(f"  {n['sku']}\t{n['isbn']}")

    if a.appliquer:
        ecrire_tsv(a.registre, registre + nouveaux, CHAMPS_REGISTRE)
        print(f"registre mis à jour : {a.registre} ({len(registre) + len(nouveaux)} ISBN)")

    if a.odoo or a.appliquer:
        charger_env(a.env)
        plan = plan_odoo(titres, lecture_odoo)
        conflits = [x for x in plan if x[3] in ("CONFLIT", "ABSENT")]
        for ident, sku, isbn, action in plan:
            print(f"  odoo {action}\t{sku}\t{isbn}")
            if a.appliquer and action == "ECRIRE":
                ecriture_odoo(ident, isbn)
        if conflits:
            print(f"{len(conflits)} conflit(s) Odoo : rien écrit pour ces titres", file=sys.stderr)
            return 2
    if not a.appliquer:
        print("aperçu seul : relancer avec --appliquer pour écrire le registre et Odoo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
