# HANDOFF — Amazon Seller Dyonysos — 07/12/2026 (session cloud)

Mission : arrêter les désactivations. Rien n'a été soumis à Amazon, rien n'a été payé,
aucun mail n'a été envoyé à un tiers et rien n'a été supprimé.

## RÉSULTAT

| Volet | État | Livrable |
|---|---|---|
| A. PR #2 : garde-fou prix Amazon.pl | **fait** : rebasée sur `master` (après la fusion de la PR #1), 22/22 tests du garde-fou verts, sans conflit | `sp_api/util/price_guard.py`, `tests/util/test_price_guard.py` |
| B. Prix PL « prix public » | **partiel** : 8 SKU sur 35 prêts, 27 bloqués faute de prix FR public lisible | `docs/amazon-20261207/PRIX-PL-FINAL-20261207.csv` + `.md` + `prix_pl_final.py` |
| C. WEEE Allemagne | **fait** (état, pièces, formulaire, plan lampe, à signer et à payer) | `docs/amazon-20261207/WEEE-DE-ETAT-20261207.md` |
| D. Désactivations par pays | **fait** : 48 lignes, chacune marquée vérifié ou supposé | `docs/amazon-20261207/DESACTIVATIONS-PAR-PAYS-20261207.csv` + `.md` |

## VALIDATION (preuves)

- `python -m pytest -q tests/util` : **22 passed**.
- Suite complète : 136 échecs, **identiques sur `master` et sur la branche** (comparaison
  triée des listes `FAILED`). Ils sont tous préexistants : `MissingCredentials:
  lwa_app_id, lwa_client_secret`, des tests qui appellent le bac à sable SP-API sans
  identifiants.
- `python docs/amazon-20261207/prix_pl_final.py` affiche : `35 SKU, 8 prêts, 27 bloqués,
  7 alertes > 15 %`. Chaque prix produit est passé par `verifier_prix_pl` sans être refusé.
- WEEE : le mail Amazon du 27/11 confirme la désactivation des 4 SKU de la lampe en DE
  (Gmail, fil 1a21d1e107ca8236).
- Les mails du 08/11 au 06/12 (Gmail) ont été lus pour mettre à jour le tableau D.

## ÉTAT EXACT

- Branche `claude/correctif-prix-pl-20261105`, PR #2 en brouillon vers `master`, non
  fusionnée. Historique : la PR #1 (fusionnée en squash) est en base, suivie des deux
  commits PL de la PR #2 et d'un commit de documents.
- Taux BCE retenu : **4,4490 (04/12/2026)**, trouvé par recherche web, le site de la BCE
  étant bloqué depuis la session. Taux du 07/12 non encore publié au moment du travail.
- Prix FR publics : amazon.fr est injoignable depuis la session (DNS bloqué). Les sources
  utilisées sont l'export des offres Dyonysos France du 06/11 (3 ASIN) et les relevés FR
  d'août à octobre (5 ASIN).

## LIMITES

- **27 SKU PL sans prix public** : il faut relever 18 prix sur amazon.fr. La V3 n'est
  **pas** proposée en repli : elle dépasse le prix public pour 6 des 7 cas vérifiables
  (risque « Fair Pricing »).
- Les montants WEEE et les délais de l'ear viennent de recherches web du 05/11, non
  revérifiés (stiftung-ear.de bloqué).
- Pas d'accès à Seller Central : les listes exhaustives des SKU jouets et GPSR, l'état du
  stock FBA et l'éventuelle élimination déjà faite sont inconnus.
- Le job qui a écrit les prix ×100 n'a toujours pas été identifié (cf.
  `docs/HANDOFF-job-prix-pl-20261105.md`). Le garde-fou ne protège que le code qui l'appelle.
- Copie Drive faite dans ECHANGE-ORCHESTRATEURS : HANDOFF, PRIX-PL-FINAL (.csv et .md), WEEE-DE-ETAT, DESACTIVATIONS-PAR-PAYS.csv.

## SUITE (pour Julien, par ordre d'urgence)

1. **Avant le 19/12** : retrait FBA UK d'Asmodee B0DHXSRKR4 (non réactivable).
2. Vérifier dans Seller Central si le stock des jouets EN71 et GPSR a déjà été éliminé
   (échéances du 30/11 au 05/12 dépassées). Si non : créer les ordres de retrait.
3. Lampe B0DSJXSGV6 : exclusion BIL vers la DE, fermeture de l'offre DE, désinscription
   Pan-UE, retrait du stock DE (`WEEE-DE-ETAT-20261207.md` § 5). Aucun paiement.
4. Prix PL : revérifier le taux BCE, relever les 18 prix FR manquants, relancer le
   script, valider les 7 alertes puis charger le fichier « Prix et quantité » PL.
5. B09NCBSTS5 Smoby UK : recours avec autorisation de la marque, ou retrait.
6. Fusionner la PR #2, puis brancher `verifier_prix_pl()` devant tout futur envoi de prix.
7. Recommandation sécurité (reprise du 05/11) : faire tourner les clés en clair du
   scénario Make 9689842.

## Hypothèses prises seul (autonomie demandée)

- « Prix public » = prix affiché de notre offre sur Amazon.fr ; à défaut, relevé public FR récent.
- V3 recalculée au même taux que le prix public, pour comparer les méthodes et non les taux.
- Lampe : retrait de la DE recommandé plutôt qu'un mandataire WEEE (coût sans rapport
  avec un seul produit générique).
- Jouets Montessori génériques : abandon recommandé plutôt que des tests EN71.
