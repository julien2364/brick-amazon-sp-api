#!/usr/bin/env python3
"""Chaîne « livres Odoo -> fiches Amazon » pour le compte vendeur Dyonysos France.

Pour chaque livre du catalogue Odoo (références LFI-*, hors variantes -D2 et hors
produits dérivés), le passage :
  1. lit le livre dans Odoo (titre, auteur, langue, prix, code-barres/ISBN) ;
  2. regarde si l'offre existe déjà sur Amazon.fr (Listings Items API) : pas de doublon ;
  3. construit la fiche ABIS_BOOK et la fait valider par Amazon en mode
     VALIDATION_PREVIEW (rien n'est créé) ;
  4. classe le livre :
       - EN_LIGNE            : offre déjà présente sur Amazon ;
       - A_COMPLETER         : champs obligatoires manquants (pages, dimensions, date) ;
       - EXEMPTION_GTIN      : pas d'ISBN et Amazon refuse (code 8560) : la marque
                               « Le Fil Indépendant » n'a pas encore d'exemption GTIN ;
                               la demande se fait dans Seller Central avec de vraies
                               photos d'un exemplaire imprimé (pas d'API) ;
       - PRET                : Amazon accepte la fiche ;
       - CREE                : fiche envoyée (seulement avec --appliquer) ;
       - CONFLIT_CATALOGUE   : Amazon rapproche le titre d'un ASIN existant (autre
                               édition) : jamais de rattachement automatique ;
       - ERREUR              : autre refus, message conservé.
  5. écrit un rapport TSV et, s'il reste des livres bloqués, un fichier d'alerte.

Aucun secret dans ce fichier. Variables d'environnement lues (noms seulement) :
  SPAPI_LWA_CLIENT_ID, SPAPI_LWA_CLIENT_SECRET, SPAPI_REFRESH_TOKEN, SPAPI_SELLER_ID
  ODOO_URL, ODOO_DB, ODOO_API_KEY (API JSON-2 d'Odoo, jeton porteur)
Un fichier d'environnement peut être passé par --env (format CLE=valeur).

Usage :
  python3 dyonysos/livres_gtin.py --env ~/Claude/spapi-pont/spapi.env \
      --env ~/.config/dyonysos/odoo.env --complements livres-complements.tsv \
      --rapport rapport.tsv [--appliquer]
Sans --appliquer, rien n'est créé sur Amazon.
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

MP_FR = "A13V1IB3VIYZZH"
SPAPI = "https://sellingpartnerapi-eu.amazon.com"
LWA = "https://api.amazon.com/auth/o2/token"
EDITEUR = "Le Fil Indépendant"
PRIX_DEFAUT = 25.99  # décision Julien du 20/12/2026 : prix unique TTC (loi Lang), tous canaux
PRIX_AIPM_DEFAUT = 39.99  # même décision : les 3 livres AIPM (SKU LFI-AIPM-*)
PREFIXE_AIPM = "LFI-AIPM-"
CODE_SANS_EXEMPTION = "8560"
CODE_CONFLIT = "8541"

LANGUES = {  # code dans la référence LFI -> valeur Amazon
    "FR": "french", "SCOL": "french", "EN": "english", "US": "english",
    "EU": "english", "ZH": "chinese", "DE": "german", "ES": "spanish",
    "NL": "dutch", "PTBR": "portuguese",
}
CHAMPS_COMPLEMENT = ("pages", "longueur_cm", "largeur_cm", "epaisseur_cm",
                     "date_publication")


# ---------------------------------------------------------------- utilitaires
def charger_env(chemins):
    for chemin in chemins or []:
        with open(os.path.expanduser(chemin), encoding="utf-8") as f:
            for ligne in f:
                ligne = ligne.strip()
                if not ligne or ligne.startswith("#") or "=" not in ligne:
                    continue
                cle, val = ligne.split("=", 1)
                os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


def env(nom):
    val = (os.environ.get(nom) or "").strip()
    if not val:
        raise SystemExit(f"variable manquante : {nom}")
    return val


def est_livre(ref):
    """Référence d'un livre LFI de base (ni variante -D2, ni produit dérivé)."""
    return bool(ref) and ref.startswith("LFI-") and ref.endswith("-PB")


def langue_depuis_ref(ref):
    morceaux = ref.split("-")[1:-1]
    for m in reversed(morceaux):
        if m in LANGUES:
            return LANGUES[m]
    return None


def auteur_depuis_html(html):
    texte = re.sub(r"<[^>]+>", " ", html or "")
    m = re.search(r"Auteur\(s\)\s*:\s*(.+?)\s{2,}", texte)
    return m.group(1).strip() if m else None


def isbn_valide(code):
    code = re.sub(r"[^0-9X]", "", (code or "").upper())
    if len(code) == 13 and code.isdigit() and code[:3] in ("978", "979"):
        s = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(code[:12]))
        return (10 - s % 10) % 10 == int(code[12])
    return False


def classer(issues):
    """Statut à partir des problèmes renvoyés par Amazon en VALIDATION_PREVIEW."""
    erreurs = [i for i in issues or [] if i.get("severity") == "ERROR"]
    if not erreurs:
        return "PRET", ""
    if any(str(i.get("code")) == CODE_SANS_EXEMPTION for i in erreurs):
        return "EXEMPTION_GTIN", "marque sans exemption GTIN (code 8560)"
    for i in erreurs:
        m = re.search(r"ASIN (\w{10})", i.get("message", ""))
        if str(i.get("code")) == CODE_CONFLIT and m:
            # Amazon rapproche le livre d'un ASIN existant (souvent une autre édition
            # du même titre). On ne s'y rattache jamais automatiquement.
            return "CONFLIT_CATALOGUE", f"titre rapproché de l'ASIN {m.group(1)} : vérifier l'édition, distinguer le titre"
    return "ERREUR", " / ".join(f"{i.get('code')}: {i.get('message', '')[:120]}"
                                for i in erreurs)


def manquants(livre):
    return [c for c in CHAMPS_COMPLEMENT if not livre.get(c)]


def construire_fiche(livre, prix):
    """Attributs ABIS_BOOK pour Amazon.fr (textes en français, expédié par le vendeur)."""
    mp = MP_FR

    def v(val):
        return [{"value": val, "marketplace_id": mp}]

    def t(val):
        return [{"value": val, "language_tag": "fr_FR", "marketplace_id": mp}]

    def cm(val):
        return {"value": float(val), "unit": "centimeters"}

    attrs = {
        "item_name": t(livre["titre"]),
        "author": t(livre["auteur"]),
        "manufacturer": t(EDITEUR),
        "binding": v("paperback"),
        "language": [{"type": "published", "value": livre["langue"], "marketplace_id": mp}],
        "pages": v(int(livre["pages"])),
        "publication_date": v(livre["date_publication"]),
        "product_description": t(livre["description"] or livre["titre"]),
        "subject": [{"type": "thema_classification", "value": livre.get("sujet") or "Livres",
                     "language_tag": "fr_FR", "marketplace_id": mp}],
        "subject_code": [{"type": "thema_classification", "value": livre.get("code_thema") or "Y",
                          "marketplace_id": mp}],
        "list_price": [{"currency": "EUR", "value_with_tax": prix, "marketplace_id": mp}],
        "country_of_origin": v("FR"),
        "gdpr_risk": v("no_electronic_information_stored"),
        "eu_toys_safety_directive_age_warning": v("no_warning_applicable"),
        "eu_toys_safety_directive_warning": v("no_warning_applicable"),
        "supplier_declared_dg_hz_regulation": v("not_applicable"),
        "item_dimensions": [{"length": cm(livre["longueur_cm"]), "width": cm(livre["largeur_cm"]),
                             "height": cm(livre["epaisseur_cm"]), "marketplace_id": mp}],
        "condition_type": v("new_new"),
        "purchasable_offer": [{"currency": "EUR", "marketplace_id": mp,
                               "our_price": [{"schedule": [{"value_with_tax": prix}]}]}],
        "fulfillment_availability": [{"fulfillment_channel_code": "DEFAULT",
                                      "quantity": int(livre.get("quantite") or 5),
                                      "lead_time_to_ship_max_days": 10}],
    }
    if isbn_valide(livre.get("isbn")):
        attrs["externally_assigned_product_identifier"] = [
            {"type": "isbn", "value": re.sub(r"[^0-9]", "", livre["isbn"]), "marketplace_id": mp}]
    else:
        attrs["supplier_declared_has_product_identifier_exemption"] = v(True)
    return {"productType": "ABIS_BOOK", "requirements": "LISTING", "attributes": attrs}


# ---------------------------------------------------------------- Odoo
def odoo_search_read(modele, domaine, champs):
    """API JSON-2 d'Odoo (19+) : clé d'API en jeton porteur, sans identifiant."""
    url = env("ODOO_URL").rstrip("/") + f"/json/2/{modele}/search_read"
    req = urllib.request.Request(url, method="POST",
                                 data=json.dumps({"domain": domaine, "fields": champs}).encode(),
                                 headers={"Authorization": "bearer " + env("ODOO_API_KEY"),
                                          "X-Odoo-Database": env("ODOO_DB"),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def livre_depuis_odoo(r):
    """Ligne Odoo -> livre, ou None si ce n'est pas un livre vendable."""
    ref = r.get("default_code") or ""
    vente = r.get("description_sale") or ""
    if not est_livre(ref) or "Non disponible" in vente:
        return None
    return {
        "odoo_id": r["id"], "sku": ref, "titre": r["name"],
        "isbn": r.get("barcode") or "", "prix_odoo": r.get("list_price") or 0,
        "description": vente.split(" — ")[0].strip(),
        "auteur": auteur_depuis_html(r.get("website_description")),
        "langue": langue_depuis_ref(ref),
    }


def livres_odoo():
    rows = odoo_search_read("product.template",
                            [["default_code", "=like", "LFI-%"], ["is_published", "=", True]],
                            ["id", "name", "default_code", "barcode", "list_price",
                             "description_sale", "website_description"])
    return sorted((l for l in map(livre_depuis_odoo, rows) if l), key=lambda x: x["sku"])


def appliquer_complements(livres, chemin):
    if not chemin or not os.path.exists(os.path.expanduser(chemin)):
        return livres
    with open(os.path.expanduser(chemin), encoding="utf-8") as f:
        comp = {r["sku"]: r for r in csv.DictReader(f, delimiter="\t")}
    for livre in livres:
        for cle, val in comp.get(livre["sku"], {}).items():
            if val and cle != "sku":
                livre[cle] = val
    return livres


# ---------------------------------------------------------------- SP-API
class SpApi:
    def __init__(self):
        corps = urllib.parse.urlencode({
            "grant_type": "refresh_token", "refresh_token": env("SPAPI_REFRESH_TOKEN"),
            "client_id": env("SPAPI_LWA_CLIENT_ID"),
            "client_secret": env("SPAPI_LWA_CLIENT_SECRET")}).encode()
        self.jeton = json.load(urllib.request.urlopen(LWA, corps, timeout=60))["access_token"]
        self.vendeur = env("SPAPI_SELLER_ID")

    def appel(self, methode, chemin, corps=None):
        req = urllib.request.Request(
            SPAPI + chemin, method=methode,
            data=json.dumps(corps).encode() if corps is not None else None,
            headers={"x-amz-access-token": self.jeton, "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as h:
            try:
                return h.code, json.loads(h.read().decode())
            except ValueError:
                return h.code, {}

    def chemin(self, sku):
        return f"/listings/2021-08-01/items/{self.vendeur}/{urllib.parse.quote(sku, safe='')}"

    def existe(self, sku):
        """True/False ; None si Amazon ne répond pas clairement (429, 401, 5xx...)."""
        st, j = self.appel("GET", self.chemin(sku) + f"?marketplaceIds={MP_FR}&includedData=summaries")
        if st == 200:
            return bool(j.get("summaries"))
        if st == 404:
            return False
        return None

    def envoyer(self, sku, fiche, apercu=True):
        q = f"?marketplaceIds={MP_FR}&includedData=issues"
        if apercu:
            q += "&mode=VALIDATION_PREVIEW"
        return self.appel("PUT", self.chemin(sku) + q, fiche)


# ---------------------------------------------------------------- passage
def apercu(api, sku, fiche):
    """Statut de l'aperçu ; toute réponse HTTP autre que 200 est une ERREUR, jamais PRET."""
    st, j = api.envoyer(sku, fiche, apercu=True)
    if st != 200 or not isinstance(j, dict) or "issues" not in j:
        return "ERREUR", f"aperçu HTTP {st}"
    return classer(j.get("issues"))


def prix_du_livre(sku, prix, prix_aipm=None):
    """Prix unique TTC du titre : celui des AIPM pour LFI-AIPM-*, sinon le prix commun."""
    return prix_aipm if prix_aipm is not None and sku.startswith(PREFIXE_AIPM) else prix


def passage(livres, api, prix_commun, appliquer, prix_aipm=None):
    lignes = []
    for livre in livres:
        prix = prix_du_livre(livre["sku"], prix_commun, prix_aipm)
        ligne = {"sku": livre["sku"], "titre": livre["titre"],
                 "isbn": livre.get("isbn") or "", "prix": prix, "prix_odoo": livre["prix_odoo"]}
        present = api.existe(livre["sku"])
        if present is None:
            ligne.update(statut="ERREUR", detail="lecture de l'offre impossible (HTTP) : rien envoyé")
        elif present:
            ligne.update(statut="EN_LIGNE", detail="")
        elif manquants(livre) or not livre.get("auteur") or not livre.get("langue"):
            manque = manquants(livre) + [c for c in ("auteur", "langue") if not livre.get(c)]
            # Sans complément, la fiche ne peut pas être créée, mais on vérifie quand
            # même l'exemption avec des valeurs de contrôle (rien n'est créé).
            essai = dict(livre, pages=livre.get("pages") or 1,
                         longueur_cm=livre.get("longueur_cm") or 1,
                         largeur_cm=livre.get("largeur_cm") or 1,
                         epaisseur_cm=livre.get("epaisseur_cm") or 1,
                         date_publication=livre.get("date_publication") or "2026-01-01",
                         auteur=livre.get("auteur") or EDITEUR,
                         langue=livre.get("langue") or "french")
            statut, detail = apercu(api, livre["sku"], construire_fiche(essai, prix))
            if statut in ("EXEMPTION_GTIN", "CONFLIT_CATALOGUE"):
                ligne.update(statut=statut, detail=detail + " ; à compléter : " + ",".join(manque))
            else:
                extra = f" ; Amazon : {detail}" if statut == "ERREUR" else ""
                ligne.update(statut="A_COMPLETER", detail=",".join(manque) + extra)
        else:
            fiche = construire_fiche(livre, prix)
            statut, detail = apercu(api, livre["sku"], fiche)
            if statut == "PRET" and appliquer:
                st, j = api.envoyer(livre["sku"], fiche, apercu=False)
                ok = st == 200 and isinstance(j, dict) and j.get("status") == "ACCEPTED"
                statut, detail = ("CREE", j.get("submissionId", "")) if ok else ("ERREUR", f"HTTP {st} {str(j)[:200]}")
            ligne.update(statut=statut, detail=detail)
        lignes.append(ligne)
    return lignes


def ecrire_rapport(lignes, chemin, alerte=None):
    champs = ["sku", "titre", "isbn", "prix", "prix_odoo", "statut", "detail"]
    with open(os.path.expanduser(chemin), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=champs, delimiter="\t")
        w.writeheader()
        w.writerows(lignes)
    bloques = [l for l in lignes if l["statut"] in ("EXEMPTION_GTIN", "CONFLIT_CATALOGUE", "A_COMPLETER", "ERREUR")]
    if alerte and bloques:
        horo = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        with open(os.path.expanduser(alerte), "w", encoding="utf-8") as f:
            f.write(f"# Livres Amazon bloqués — {horo}\n\n")
            for l in bloques:
                f.write(f"- {l['sku']} : {l['statut']} — {l['detail']}\n")
    return bloques


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--env", action="append", help="fichier CLE=valeur (répétable)")
    p.add_argument("--complements", help="TSV sku/pages/longueur_cm/largeur_cm/epaisseur_cm/date_publication/sujet/code_thema")
    p.add_argument("--rapport", required=True)
    p.add_argument("--alerte", help="fichier d'alerte écrit s'il reste des livres bloqués")
    p.add_argument("--prix", type=float, default=None,
                   help=f"prix TTC ; sinon variable LIVRES_PRIX des fichiers --env, sinon {PRIX_DEFAUT}")
    p.add_argument("--prix-aipm", type=float, default=None,
                   help=f"prix TTC des SKU {PREFIXE_AIPM}* ; sinon LIVRES_PRIX_AIPM, sinon {PRIX_AIPM_DEFAUT}")
    p.add_argument("--appliquer", action="store_true", help="crée les fiches prêtes (sinon aperçu)")
    a = p.parse_args(argv)
    charger_env(a.env)
    if a.prix is None:
        a.prix = float(os.environ.get("LIVRES_PRIX") or PRIX_DEFAUT)
    if a.prix_aipm is None:
        a.prix_aipm = float(os.environ.get("LIVRES_PRIX_AIPM") or PRIX_AIPM_DEFAUT)
    livres = appliquer_complements(livres_odoo(), a.complements)
    lignes = passage(livres, SpApi(), a.prix, a.appliquer, prix_aipm=a.prix_aipm)
    bloques = ecrire_rapport(lignes, a.rapport, a.alerte)
    compte = {}
    for l in lignes:
        compte[l["statut"]] = compte.get(l["statut"], 0) + 1
    print(json.dumps(compte, ensure_ascii=False))
    return 2 if bloques else 0


if __name__ == "__main__":
    sys.exit(main())
