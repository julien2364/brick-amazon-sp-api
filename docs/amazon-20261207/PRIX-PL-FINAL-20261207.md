# Prix Amazon.pl : fichier final (07/12/2026)

Fichier : `PRIX-PL-FINAL-20261207.csv` (séparateur `;`, 35 SKU, une ligne par SKU).
Script qui le produit : `prix_pl_final.py` (rejouable avec un autre taux).
**Rien n'a été envoyé à Amazon.** Julien charge le fichier lui-même.

## Règle appliquée (décision de Julien du 07/12)

```
prix PL (zł) = max(prix FR public Amazon.fr ; 15 €) × taux BCE EUR/PLN, arrondi au centime
```

- Prix FR public : le prix affiché sur le listing Amazon.fr (règle BIL « identique au site
  d'origine » du 27/10).
- Taux : **4,4490 zł pour 1 € (BCE, 04/12/2026)**. C'est le dernier taux publié avant le
  lundi 07/12 au matin ; celui du 07/12 sort vers 16 h. Le site de la BCE est bloqué depuis
  la session : le taux vient d'une recherche web (graphique BCE et banque de Lituanie, qui
  le republie). **Il faut le revérifier avant de charger les prix.** Pour régénérer le
  fichier : `python docs/amazon-20261207/prix_pl_final.py 4.xxxx 2026-12-07`.
- Plancher : 15 € × 4,4490 = **66,74 zł**.
- Chaque prix passe par le garde-fou `verifier_prix_pl` de la PR #2 : le script s'arrête
  si un prix est 3 fois au-dessus de la référence ou sous le plancher.
- Comparaison avec la V3 : **max(15 € ; coût × 2,7) × le même taux**. La V3 est recalculée
  au taux du jour pour que l'écart vienne seulement de la méthode, pas du taux. La valeur
  V3 d'origine (taux 4,399) reste dans `v3-source-20261105.csv`.
- Une alerte se déclenche quand |prix public − V3| / V3 dépasse 15 %.

## Résultat

| | SKU |
|---|---|
| Prix prêt à charger | **8** |
| …dont écart de plus de 15 % avec la V3 | **7** |
| Bloqués : prix FR public introuvable | **27** |

### Les 8 SKU prêts

| SKU | ASIN | Prix FR € | Source du prix FR | PL public (zł) | V3 (zł) | Écart |
|---|---|---|---|---|---|---|
| DV-7VBR-ZLMI | B0D2LK3KNX | 24,99 | notre offre FR, 06/11 | 111,18 | 112,92 | −2 % |
| 8H-DJDL-W1PQ | B0BRYLGVDC | 34,88 | notre offre FR, 06/11 | 155,18 | 120,12 | **+29 %** |
| NH-WLKR-QD7O | B0D7PTQ4Y5 | 16,49 | notre offre FR, 06/11 | 73,36 | 99,70 | **−26 %** |
| 3R-8ZMW-KD16 | B073ZG6YJ4 | 8,35 → plancher 15 | relevé FR août–oct | 66,74 | 107,98 | **−38 %** |
| Y7-0QCB-QAEX | B0BBRYHTPS | 9,49 → plancher 15 | relevé FR août–oct | 66,74 | 84,09 | **−21 %** |
| 1S-94J9-BVM3 | B0CFW17QG2 | 24,90 | relevé FR août–oct | 110,78 | 156,65 | **−29 %** |
| XR-C5H0-QK66 | B0DHSCQVLP | 30,94 | relevé FR août–oct | 137,65 | 196,65 | **−30 %** |
| DU-UWP1-7G3X | B00MGOR2B8 | 23,80 | relevé FR août–oct | 105,89 | 156,16 | **−32 %** |

Le prix public est le plus souvent **sous** la V3 : le coefficient 2,7 place ces produits
au-dessus du marché, ce que signalait déjà le HANDOFF du 05/11. C'est un argument pour
la règle « prix public ».

Pour la tondeuse Remington et le LEGO 31134, le plancher de 15 € s'applique : le prix FR
est plus bas, à 8,35 € et 9,49 €. Vérifier que ces deux SKU restent rentables : leur coût
est de 8,99 € et 7 €, hors frais FBA.

### Les 27 SKU bloqués

Le prix FR public de ces ASIN n'existe dans aucun fichier lisible. amazon.fr est bloqué
depuis la session (erreur DNS) et Dyonysos (.be) n'a pas d'export d'offres FR dans le Drive.
Pour les débloquer :

1. relever le prix affiché sur `amazon.fr/dp/<ASIN>` (18 ASIN distincts, listés dans le CSV) et
   l'ajouter dans `prix-fr-publics.csv` ;
2. relancer `python docs/amazon-20261207/prix_pl_final.py` ;
3. charger la colonne `prix_a_charger_pln` dans le modèle « Prix et quantité » de
   Seller Central PL.

Tant qu'un SKU est bloqué, **ne pas charger le prix V3 à sa place** : il est au-dessus
du marché pour 6 SKU sur 7 vérifiables, donc exposé à une nouvelle désactivation
« Fair Pricing ».

## Hypothèses

- Le prix de notre offre FR exporté le 06/11 compte comme « prix public » : c'est le prix
  affiché aux clients sur Amazon.fr pour notre offre.
- Les relevés FR d'août à octobre (HANDOFF du 05/11, « v3 nuit ») servent faute de mieux :
  ils sont marqués « à reconfirmer » dans la colonne `statut`.
- Prix TTC, en zł et non en grosz.
