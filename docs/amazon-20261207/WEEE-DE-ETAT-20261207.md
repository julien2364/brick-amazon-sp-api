# WEEE Allemagne : état au 07/12/2026

*Ce document de travail n'est pas un avis juridique. Rien n'a été signé, payé ni envoyé.*

## 1. Où en est-on

| Fait | Statut | Preuve |
|---|---|---|
| L'échéance Amazon du 27/11 est passée | — | mail Amazon du 28/10 |
| **La lampe B0DSJXSGV6 est désactivée sur Amazon.de depuis le 27/11** (4 SKU : R7-218V-FDBQ, YE-HFAD-IEXV, LF-65WT-BU63, ZN-5XZX-QC5W, compte Dyonysos .be) | **vérifié** | mail Amazon du 27/11 13:07 UTC « Listings deactivated on Amazon.de due to missing WEEE registration numbers » (Gmail, fil 1a21d1e107ca8236) |
| Aucun mandataire choisi et aucun numéro WEEE-Reg.-Nr. obtenu | supposé (aucun mail ni document ne dit le contraire) | Drive, Gmail |
| D'autres offres DE du compte Dyonysos France sont désactivées : WEEE pour 4G-J511-TL4J, DA-DVOU-7PO2 et STK-FR-FEUILLE1-0027 (fer Russell Hobbs, mail du 10/11), piles pour STK-BE-DIVERS-0033 (Rowenta, mail du 08/11) ; le Lexibook STK-BE-DIVERS-0010 avait pour échéance le 04/12 | vérifié, sauf le Lexibook (supposé désactivé) | voir `DESACTIVATIONS-PAR-PAYS-20261207.csv` |

Amazon a appliqué la désactivation à notre place. Le risque n'est plus la désactivation :
c'est (a) une **recréation** de l'offre DE par la synchronisation FR → DE, qui serait
désactivée de nouveau, et (b) le **stock FBA en Allemagne**, qui reste bloqué.

## 2. Ce qui est requis (stiftung ear, ElektroG)

1. DYONYSOS vend depuis la France directement à des consommateurs allemands. La société
   est donc « Hersteller » au sens du § 3 n° 9 d) ElektroG, d'autant plus pour une lampe
   « Générique », sans marque d'un fabricant enregistré.
2. Une société étrangère ne peut pas s'enregistrer elle-même. Elle doit désigner un
   **mandataire autorisé (Bevollmächtigter, § 8 ElektroG) établi en Allemagne**, par un
   mandat écrit en allemand d'au moins 3 mois.
3. L'enregistrement se fait **par marque × type d'appareil**. Pour la lampe : marque
   « Générique » (ou la nôtre), catégorie 3 (lampes) ou 5 (petits appareils/luminaires),
   à faire trancher par le mandataire.
4. Une **garantie insolvabilité B2C** est obligatoire. Elle est souvent fournie par le
   mandataire.
5. Délai annoncé par l'ear : 2 à 4 semaines, parfois 6 à 7, une fois le dossier complet.
6. Une fois le numéro visible au registre public ear : Seller Central (Allemagne) >
   Conformité EPR > WEEE > saisir le numéro, puis rouvrir les offres.
7. Les piles relèvent d'une obligation séparée (BattDG, depuis le 07/10/2025). Elle
   concerne la Rowenta STK-BE-DIVERS-0033, déjà désactivée pour cette raison.

Sources et montants détaillés dans le Drive : `DOSSIER-WEEE-ALLEMAGNE.md`. Les montants
viennent de recherches web et doivent être **revérifiés** sur stiftung-ear.de, qui n'est
pas joignable depuis la session.

## 3. Pièces à réunir (Julien)

Kbis de moins de 3 mois · SIREN/SIRET · TVA intracommunautaire FR (et n° fiscal DE s'il
existe) · adresse du siège · email et téléphone de conformité · pièce d'identité du
président · liste des produits électriques vendus en DE (ASIN, marque, type, poids
emballé, volume annuel) · mode d'expédition (FBM / FBA / Pan-UE) · n° DEEE France s'il
existe · présence de piles · copie des mails Amazon.

## 4. Formulaire pré-rempli (demande de devis / mandat)

| Champ (FR / DE) | Valeur |
|---|---|
| Raison sociale / Firmenname | DYONYSOS |
| Forme juridique / Rechtsform | SASU |
| Pays / Sitzland | France (pas d'établissement en DE → Bevollmächtigter obligatoire) |
| Représentant légal / Gesetzlicher Vertreter | Julien Daures, Président |
| Adresse, SIREN, TVA, email, téléphone | **À COMPLÉTER PAR JULIEN** (non inventés) |
| Canal / Vertriebsweg | Fernabsatz via Amazon.de an Endverbraucher (B2C) |
| Rôle présumé | Hersteller § 3 Nr. 9 d) ElektroG (à confirmer) |
| N° WEEE DE existant | aucun |
| Produit 1 | Lampe de bureau LED dimmable, ASIN B0DSJXSGV6, marque « Générique », cat. 3 ou 5 (à trancher), B2C, poids : à peser, volume/an : à fournir |
| Produit 2 (si l'on garde la DE) | Lexibook MFG040 B00CL43JOW (marque Lexibook : demander d'abord au fabricant s'il est enregistré en DE) |
| Produit 3 (si l'on garde la DE) | Russell Hobbs fer 23060 B01GFPWTI4 : **prise UK, à retirer de l'UE de toute façon** |
| Option piles (BattDG) | devis demandé (Rowenta TN1410) |
| Prestation | Bevollmächtigung + Registrierung ear + B2C-Garantie + Mengenmeldungen + Rücknahme |
| Signataire | Julien Daures |
| Langue du mandat | allemand (traduction FR pour information) |

Version tableur : Drive `formulaire-prerempli` (05/11), toujours valable.

## 5. Plan pour la lampe B0DSJXSGV6

**Recommandation : retirer la lampe d'Amazon.de pour de bon, sans enregistrement WEEE pour
le moment.** Un mandataire coûte environ 650 à 1 400 € la première année (estimation non
vérifiée) pour un seul produit générique : sans chiffre de ventes DE qui le justifie, ce
n'est pas rentable. On réévaluera si d'autres produits électriques doivent être vendus en DE.

| # | Étape | Où | Qui |
|---|---|---|---|
| 1 | Vérifier le mode d'expédition des 4 SKU (FBM ou FBA) et faire une capture de l'état des offres DE, FR et autres pays | Seller Central .be > Gérer toutes les offres, filtre ASIN | Julien |
| 2 | **Exclure les 4 SKU de la synchronisation « Créer des offres internationales » pour la cible DE**, pour qu'Amazon ne recrée pas l'offre | Stocks > Vendre dans le monde > Créer des offres internationales > Exclusions | Julien |
| 3 | Fermer l'offre (« Fermer l'offre », pas « Supprimer ») sur la ligne **Allemagne** des 4 SKU. Elle est déjà inactive, mais la fermeture évite une réactivation automatique | Gérer toutes les offres, boutique DE | Julien |
| 4 | Désinscrire l'ASIN du Pan-UE (l'ASIN seulement, pas tout le compte) | Stocks > Stock FBA paneuropéen | Julien |
| 5 | Stock FBA situé en DE : **ordre de retrait** vers la BE/FR, ou laisser partir via EFN vers la FR (point à confirmer avec le Support) | Stocks > Gérer l'inventaire FBA > Créer un ordre de retrait | Julien |
| 6 | J+1 et J+7 : DE inactif, FR actif, aucune recréation | Gérer toutes les offres | Julien |
| 7 | Vérifier que le compte Dyonysos France ne vend pas cet ASIN en DE | Seller Central France | Julien |

La procédure détaillée, avec les libellés de menus et les risques, est dans le Drive :
`RETRAIT-LAMPE-B0DSJXSGV6-AMAZON-DE.md`. Elle reste valable ; seule l'étape « avant le 27/11 »
est dépassée.

## 6. Ce que Julien doit signer ou payer

| Scénario | À signer | À payer |
|---|---|---|
| **Recommandé : retrait de la DE** | rien | frais de retrait FBA du stock DE (selon le volume ; tarif de la boutique d'origine) |
| Enregistrement WEEE | contrat du mandataire + **mandat en allemand (Vollmacht)** + adhésion à la garantie B2C + KYC (Kbis, pièce d'identité) | mandataire ≈ 300–1 000 €/an ; frais ear ≈ 9,50 € par enregistrement + 32,80 €/trimestre par numéro + 50,60 € pour la confirmation du mandataire ; garantie et reprise au kg (devis) ; option piles ≈ 379 € la 1re année. **Total ≈ 650–1 400 € la 1re année, à revérifier** |

Aucun devis n'a été demandé : un mail à un tiers sort du cadre de la mission. Le
comparatif des 3 mandataires est dans le Drive : `COMPARATIF-MANDATAIRES-WEEE.md`.
