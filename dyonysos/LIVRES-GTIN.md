# Livres Odoo -> fiches Amazon.fr (`dyonysos/livres_gtin.py`)

Passage scripté, sans dépendance hors bibliothèque standard Python.

## Ce que fait un passage
1. Lit dans Odoo (API JSON-2, jeton porteur) les livres `LFI-*-PB` publiés, hors variantes `-D2`,
   hors produits dérivés et hors éditions marquées « Non disponible à la commande ».
2. Saute les SKU déjà présents sur Amazon.fr (Listings Items API) : aucun doublon.
3. Construit la fiche `ABIS_BOOK` (textes en français, éditeur « Le Fil Indépendant », expédié par
   le vendeur, délai 10 jours, prix unique 25,99 € TTC par défaut, 39,99 € TTC pour les SKU `LFI-AIPM-*` ; ou `LIVRES_PRIX` / `LIVRES_PRIX_AIPM` d'un fichier `--env`, ou `--prix` / `--prix-aipm`) et la fait valider en `VALIDATION_PREVIEW`.
4. Classe chaque livre : `EN_LIGNE`, `PRET`, `CREE`, `EXEMPTION_GTIN`, `CONFLIT_CATALOGUE`,
   `A_COMPLETER`, `ERREUR`. Rapport TSV ; fichier d'alerte s'il reste des livres bloqués (code 2).
5. Avec `--appliquer` seulement, envoie les fiches `PRET`.

## Limites connues
- L'exemption GTIN ne se demande pas par API : formulaire Seller Central (Ajouter un produit >
  Livre imprimé > marque > « pas d'identifiant »), avec de **vraies photos** d'un exemplaire imprimé
  (toutes les faces, nom de l'éditeur lisible). Les rendus numériques sont refusés.
  Une exemption accordée vaut pour toute la marque dans la catégorie.
- Pages, dimensions et date de publication ne sont pas dans Odoo : fichier `--complements`
  (TSV : `sku pages longueur_cm largeur_cm epaisseur_cm date_publication sujet code_thema`).
- `CONFLIT_CATALOGUE` : Amazon rapproche le titre d'un ASIN existant (autre édition) ; le script
  ne s'y rattache jamais.
- Prix : prix unique du livre neuf (loi Lang), fixé par Julien le 20/12/2026 à 25,99 € TTC sur
  tous les canaux, sauf les 3 livres AIPM à 39,99 € TTC (remplace les 35,99 € du 19/12) ; Odoo est aligné, le rapport garde la colonne `prix_odoo` sans alerte d'écart.

## Lancement
```
python3 dyonysos/livres_gtin.py --env <spapi.env> --env <odoo.env> --env <livres.env> \
  --complements livres-complements.tsv --rapport rapport.tsv --alerte alerte.md [--appliquer]
```
Variables (noms seulement) : `SPAPI_LWA_CLIENT_ID`, `SPAPI_LWA_CLIENT_SECRET`,
`SPAPI_REFRESH_TOKEN`, `SPAPI_SELLER_ID`, `ODOO_URL`, `ODOO_DB`, `ODOO_API_KEY`.

Tests : `python3 -m pytest tests/test_livres_gtin.py`.

## ISBN AFNIL (`dyonysos/isbn_afnil.py`)
Dès que l'AFNIL a attribué le préfixe éditeur (ou une liste d'ISBN) :
```
python3 dyonysos/isbn_afnil.py --prefixe 979-10-XXXXX --debut 0 --titres titres.tsv \
  --registre registre-isbn.tsv --sortie titres-isbn.tsv --odoo --env <odoo.env>      # aperçu
... même commande + --appliquer                                                     # écrit registre + Odoo
```
- Calcule chaque ISBN-13 (numéro de titre complété à gauche, clé modulo 10, poids 1/3) ; `--liste`
  accepte à la place la liste envoyée par l'AFNIL (toute ligne invalide arrête tout).
- Registre TSV des ISBN attribués : un ISBN n'est jamais réattribué, même à un titre abandonné.
- Odoo : écrit `barcode` de `product.template` seulement s'il est vide ; code-barres différent ou
  SKU absent = conflit, rien écrit, code 2.
- Le passage Amazon (`livres_gtin.py`) lit ce champ : le livre passe ensuite sur son ISBN, sans
  exemption GTIN.

Tests : `python3 -m pytest tests/test_isbn_afnil.py`.

## Couvertures : nom d'auteur (`dyonysos/couverture_auteur.py`)

Décision de Julien du 19/12/2026 : l'auteur imprimé de tous les livres est le nom de plume
« Raul Jensen ». Le gabarit d'origine des couvertures n'étant pas versionné, ce script ne repeint
que la zone du nom sur l'image Odoo (`image_1920`) : effacement par interpolation avec le fond,
puis nouveau nom à la même ligne de base, au même corps et dans la même couleur.

    python3 dyonysos/couverture_auteur.py ancienne.jpg neuve.jpg X0 Y0 X1 Y1 --nom "Raul Jensen"

Appliqué le 20/12/2026 à 7 titres (14 fiches Odoo, sites 6 et 106) : ACTIFSIA, AIPM-EXAM,
AIPM-PRAT, AIPM-REF, ELAN, ENTSOLO, GUIDEIA. Anciennes images gardées hors dépôt
(`livres-gtin/couvertures/anciennes/`). Test : `tests/test_couverture_auteur.py`.
