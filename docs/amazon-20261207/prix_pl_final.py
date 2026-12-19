"""Prix Amazon.pl final (décision du 07/12/2026 : « prix public »).

Règle : prix PL = max(prix FR public Amazon.fr ; 15 €) × taux BCE EUR/PLN, en zł,
arrondi au centime (règle BIL du 27/10 + plancher 15 €). Comparaison avec la
proposition V3 (max(15 € ; coût × 2,7) × même taux). Alerte si l'écart dépasse 15 %.

Chaque prix produit passe par le garde-fou ``verifier_prix_pl`` (PR #2) : aucun prix
×100 ni sous le plancher ne peut sortir du script.

Usage (depuis la racine du dépôt) :
    python docs/amazon-20261207/prix_pl_final.py [taux_bce] [date_taux]
Rien n'est envoyé à Amazon : le script écrit seulement un CSV.
"""
import csv
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[1]))

from sp_api.util.price_guard import PriceRejected, prix_pl, verifier_prix_pl  # noqa: E402

TAUX_DEFAUT = Decimal("4.4490")  # BCE, 04/12/2026 (dernier taux publié connu au 07/12 matin)
DATE_TAUX_DEFAUT = "2026-12-04"
MARGE_V3 = Decimal("2.7")
SEUIL_ECART = Decimal("0.15")
CENTIME = Decimal("0.01")


def construire(taux, date_taux):
    sources = {r["asin"]: r for r in csv.DictReader(open(ICI / "prix-fr-publics.csv", encoding="utf-8"))}
    lignes = []
    for r in csv.DictReader(open(ICI / "v3-source-20261105.csv", encoding="utf-8")):
        cout = Decimal(r["cout_eur"])
        v3_eur = max(Decimal("15"), (cout * MARGE_V3).quantize(CENTIME, ROUND_HALF_UP))
        v3_pln = (v3_eur * taux).quantize(CENTIME, ROUND_HALF_UP)
        src = sources.get(r["asin"])
        ligne = {
            "sku": r["sku"], "asin": r["asin"], "produit": r["produit"], "groupe": r["groupe"],
            "prix_aberrant_pln": r["prix_aberrant_pln"],
            "taux_bce_eur_pln": str(taux), "date_taux": date_taux,
            "v3_cout_eur": r["cout_eur"], "v3_prix_pln": str(v3_pln),
            "prix_fr_public_eur": "", "source_prix_fr": "", "date_prix_fr": "",
            "prix_pl_public_pln": "", "ecart_vs_v3": "", "alerte_ecart_15": "",
            "prix_a_charger_pln": "", "statut": "",
        }
        if src is None:
            ligne["statut"] = "BLOQUÉ : prix FR public à relever sur amazon.fr (non lisible depuis la session)"
        else:
            prix = prix_pl(src["prix_fr_eur"], taux)
            verifier_prix_pl(prix, src["prix_fr_eur"], taux)  # garde-fou PR #2
            ecart = (prix - v3_pln) / v3_pln
            alerte = abs(ecart) > SEUIL_ECART
            ligne.update({
                "prix_fr_public_eur": src["prix_fr_eur"], "source_prix_fr": src["source"],
                "date_prix_fr": src["date_releve"], "prix_pl_public_pln": str(prix),
                "ecart_vs_v3": f"{(ecart * 100).quantize(Decimal('1'), ROUND_HALF_UP):+}%",
                "alerte_ecart_15": "OUI" if alerte else "non",
                "prix_a_charger_pln": str(prix),
                "statut": ("PRÊT (à valider : écart > 15 % vs V3)" if alerte else "PRÊT")
                + ("" if src["fiabilite"] == "prix de notre listing FR" else " ; relevé FR ancien à reconfirmer"),
            })
        lignes.append(ligne)
    return lignes


def main():
    taux = Decimal(sys.argv[1]) if len(sys.argv) > 1 else TAUX_DEFAUT
    date_taux = sys.argv[2] if len(sys.argv) > 2 else DATE_TAUX_DEFAUT
    lignes = construire(taux, date_taux)
    sortie = ICI / "PRIX-PL-FINAL-20261207.csv"
    with open(sortie, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";")
        w.writeheader()
        w.writerows(lignes)
    prets = sum(1 for l in lignes if l["prix_a_charger_pln"])
    alertes = sum(1 for l in lignes if l["alerte_ecart_15"] == "OUI")
    print(f"{sortie.name} : {len(lignes)} SKU, {prets} prêts, {len(lignes) - prets} bloqués, {alertes} alertes > 15 %")


if __name__ == "__main__":
    try:
        main()
    except PriceRejected as exc:  # un prix aberrant arrête tout : rien n'est écrit à moitié
        sys.exit(f"Garde-fou : {exc}")
