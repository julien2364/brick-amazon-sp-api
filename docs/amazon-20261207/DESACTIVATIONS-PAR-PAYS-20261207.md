# Listings désactivés par pays : tableau au 07/12/2026

Fichier : `DESACTIVATIONS-PAR-PAYS-20261207.csv` (séparateur `;`, **48 lignes**).
Colonnes : pays, compte, SKU, ASIN, produit, cause, statut, échéance, action, responsable,
source, preuve.

## Sources

- Le tableau du 05/11 du Drive (`desactivations-par-pays-20261105`, 4 parties, 125 lignes),
  limité ici aux causes GPSR, jouets EN71, marque (Brand Registry / création d'ASIN), WEEE
  et piles. Les 58 SKU PL « Fair Pricing » tiennent en une ligne, qui renvoie à
  `PRIX-PL-FINAL-20261207.csv`.
- Les mails Amazon reçus **après le 06/11**, lus le 07/12 dans Gmail : désactivation de la
  lampe WEEE le 27/11, fer Russell Hobbs WEEE le 10/11, Rowenta piles le 08/11, Asmodee
  B0DHXSRKR4 création d'ASIN UK le 19/11, Crocs en revue « produits restreints » le 14/11,
  Danfoss erreur de prix UK le 06/12, GPSR PL le 14/11.
- Le dépôt GitHub ne contient aucune donnée de listing (bibliothèque SP-API seulement).

## Vérifié ou supposé

| Niveau | Lignes | Sens |
|---|---|---|
| VÉRIFIÉ | 42 | L'ASIN ou le SKU est cité dans un mail Amazon lu (le 05/11 ou le 07/12) |
| SUPPOSÉ | 6 | Corps du mail non lu, liste de SKU absente, ou statut déduit d'une échéance passée (Lexibook) |

**Les SKU des jouets et du GPSR ne figurent pas dans les mails.** Amazon ne cite que des
exemples d'ASIN. La liste exhaustive se trouve uniquement dans Seller Central > Santé du
compte > Conformité réglementaire (export). D'où « à exporter » dans la colonne SKU.

## Points marquants

1. **Les échéances FBA de 30 jours sont dépassées** pour tous les jouets EN71 (du 30/11
   au 04/12) et pour les GPSR d'octobre et novembre. Le stock a peut-être déjà été éliminé.
   À vérifier en premier dans Stocks > Ordres de retrait / Rapports d'élimination.
2. **B09NCBSTS5 (Smoby, UK, compte Dyonysos)** : désactivé pour violation de la politique
   de création d'ASIN (code 5461) ; le retrait FBA était dû vers le 04/12. Seule issue
   pour le réactiver : un recours avec une lettre d'autorisation Smoby ou un contrat de
   distribution. Sinon, retrait. **Ne pas recréer d'ASIN.**
3. **Nouveau cas de marque** : Asmodee B0DHXSRKR4 (UK, compte Dyonysos France, 19/11).
   Amazon le dit non réactivable : retrait FBA avant le **19/12**.
4. **Lampe B0DSJXSGV6** : désactivée en DE le 27/11. Voir `WEEE-DE-ETAT-20261207.md`.
5. Pour les jouets Montessori « Générique » (B0DS…, B0DV…), aucun fabricant n'est
   identifiable. Un rapport EN71 coûterait plus cher que le stock. **Recommandation :
   abandonner ces ASIN dans l'UE et au UK** et faire retirer le stock restant.

## Responsables

- **Julien** : tout ce qui passe par Seller Central (exports, recours, retraits, chargement
  des prix) et les documents (EN71, autorisations de marque, contrat de la personne
  responsable UE).
- **Prestataire personne responsable UE** : couverture des ASIN au titre du GPSR.
- **Claude** : préparation des fichiers (prix PL, ce tableau). Aucun accès à Seller Central.
