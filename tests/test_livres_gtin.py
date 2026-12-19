import importlib.util
import pathlib

_chemin = pathlib.Path(__file__).resolve().parents[1] / "dyonysos" / "livres_gtin.py"
_spec = importlib.util.spec_from_file_location("livres_gtin", _chemin)
lg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lg)


def test_est_livre():
    assert lg.est_livre("LFI-COL36-FR-PB")
    assert not lg.est_livre("LFI-COL36-FR-PB-D2")
    assert not lg.est_livre("LFI-FIN2026-MUG-S6")
    assert not lg.est_livre(False)


def test_langue_depuis_ref():
    assert lg.langue_depuis_ref("LFI-HORLA-SCOL-FR-PB") == "french"
    assert lg.langue_depuis_ref("LFI-ARTWAR-US-PB") == "english"
    assert lg.langue_depuis_ref("LFI-COL-PTBR-PB") == "portuguese"
    assert lg.langue_depuis_ref("LFI-REDBOOK-ZH-PB") == "chinese"


def test_auteur_depuis_html():
    html = "<p> Texte. </p><p>  Auteur(s) :  Darius Lejun, Raul Jensen   Langue :  fr-FR.</p>"
    assert lg.auteur_depuis_html(html) == "Darius Lejun, Raul Jensen"
    assert lg.auteur_depuis_html("") is None


def test_isbn_valide():
    assert lg.isbn_valide("978-2-385290-70-2")
    assert not lg.isbn_valide("9782385290703")
    assert not lg.isbn_valide("")


def test_classer():
    assert lg.classer([]) == ("PRET", "")
    st, _ = lg.classer([{"code": "8560", "severity": "ERROR", "message": "x"}])
    assert st == "EXEMPTION_GTIN"
    st, d = lg.classer([{"code": "90220", "severity": "ERROR", "message": "Sujet"}])
    assert st == "ERREUR" and "90220" in d
    assert lg.classer([{"code": "1", "severity": "WARNING"}])[0] == "PRET"


def _livre(**k):
    base = dict(sku="LFI-COL36-FR-PB", titre="Mon premier livre de coloriage", auteur="A",
                langue="french", pages=48, date_publication="2026-09-30", description="d",
                longueur_cm=29.7, largeur_cm=21, epaisseur_cm=0.5, isbn="")
    base.update(k)
    return base


def test_fiche_sans_isbn_demande_exemption():
    f = lg.construire_fiche(_livre(), 20.0)
    a = f["attributes"]
    assert f["productType"] == "ABIS_BOOK"
    assert a["supplier_declared_has_product_identifier_exemption"][0]["value"] is True
    assert "externally_assigned_product_identifier" not in a
    assert a["purchasable_offer"][0]["our_price"][0]["schedule"][0]["value_with_tax"] == 20.0
    assert a["manufacturer"][0]["value"] == "Le Fil Indépendant"
    assert a["fulfillment_availability"][0]["fulfillment_channel_code"] == "DEFAULT"


def test_fiche_avec_isbn():
    a = lg.construire_fiche(_livre(isbn="9782385290702"), 20.0)["attributes"]
    assert a["externally_assigned_product_identifier"][0]["value"] == "9782385290702"
    assert "supplier_declared_has_product_identifier_exemption" not in a


def test_manquants():
    assert lg.manquants(_livre()) == []
    assert lg.manquants(_livre(pages=None)) == ["pages"]


class FausseApi:
    def __init__(self, existants=(), issues=None, statut_http=200, inconnu=False):
        self.existants, self.issues, self.envois = set(existants), issues or [], []
        self.statut_http, self.inconnu = statut_http, inconnu

    def existe(self, sku):
        return None if self.inconnu else sku in self.existants

    def envoyer(self, sku, fiche, apercu=True):
        self.envois.append((sku, apercu))
        if self.statut_http != 200:
            return self.statut_http, {"errors": [{"code": "QuotaExceeded"}]}
        return 200, {"status": "ACCEPTED", "issues": self.issues}


def test_passage_sans_doublon_et_apercu_seul():
    api = FausseApi(existants={"LFI-A-FR-PB"})
    livres = [dict(_livre(sku="LFI-A-FR-PB"), prix_odoo=20), dict(_livre(sku="LFI-B-FR-PB"), prix_odoo=20)]
    lignes = lg.passage(livres, api, 20.0, appliquer=False)
    assert [l["statut"] for l in lignes] == ["EN_LIGNE", "PRET"]
    assert api.envois == [("LFI-B-FR-PB", True)]


def test_passage_appliquer_et_exemption():
    api = FausseApi()
    l = lg.passage([dict(_livre(), prix_odoo=20)], api, 20.0, appliquer=True)
    assert l[0]["statut"] == "CREE" and api.envois[-1] == ("LFI-COL36-FR-PB", False)
    api = FausseApi(issues=[{"code": "8560", "severity": "ERROR"}])
    l = lg.passage([dict(_livre(pages=None), prix_odoo=40)], api, 20.0, appliquer=True)
    assert l[0]["statut"] == "EXEMPTION_GTIN"
    assert "pages" in l[0]["detail"] and "loi Lang" not in l[0]["detail"]
    assert all(apercu for _, apercu in api.envois)


def test_livre_depuis_odoo_exclut_indisponibles_et_variantes():
    base = {"id": 1, "name": "T", "barcode": False, "list_price": 40,
            "website_description": "<p><strong>Auteur(s) :</strong> Raul Jensen</p><p><strong>Langue :</strong> fr-FR.</p>"}
    ok = lg.livre_depuis_odoo(dict(base, default_code="LFI-X-FR-PB",
                                   description_sale="Résumé. — Impression et expédition sous 10 jours"))
    assert ok["auteur"] == "Raul Jensen" and ok["description"] == "Résumé." and ok["langue"] == "french"
    assert lg.livre_depuis_odoo(dict(base, default_code="LFI-X-US-PB",
                                     description_sale="R. — Non disponible à la commande.")) is None
    assert lg.livre_depuis_odoo(dict(base, default_code="LFI-X-FR-PB-D2", description_sale="R")) is None


def test_classer_conflit_catalogue():
    st, d = lg.classer([{"code": "8541", "severity": "ERROR",
                         "message": "La valeur de item_id fournie correspond à l'ASIN B0HN1GHN7D, mais..."}])
    assert st == "CONFLIT_CATALOGUE" and "B0HN1GHN7D" in d


def test_http_non_200_jamais_pret_ni_cree():
    api = FausseApi(statut_http=429)
    l = lg.passage([dict(_livre(), prix_odoo=20)], api, 20.0, appliquer=True)
    assert l[0]["statut"] == "ERREUR" and api.envois == [("LFI-COL36-FR-PB", True)]


def test_existence_inconnue_rien_envoye():
    api = FausseApi(inconnu=True)
    l = lg.passage([dict(_livre(), prix_odoo=20)], api, 20.0, appliquer=True)
    assert l[0]["statut"] == "ERREUR" and api.envois == []


def test_prix_lu_dans_env(monkeypatch, tmp_path):
    env = tmp_path / "livres.env"
    env.write_text("LIVRES_PRIX=25.99\nLIVRES_PRIX_AIPM=39.99\n", encoding="utf-8")
    vus = {}
    monkeypatch.delenv("LIVRES_PRIX", raising=False)
    monkeypatch.delenv("LIVRES_PRIX_AIPM", raising=False)
    monkeypatch.setattr(lg, "livres_odoo", lambda: [])
    monkeypatch.setattr(lg, "SpApi", lambda: None)
    monkeypatch.setattr(lg, "passage", lambda livres, api, prix, appliquer, prix_aipm=None: vus.update(prix=prix, aipm=prix_aipm) or [])
    assert lg.main(["--env", str(env), "--rapport", str(tmp_path / "r.tsv")]) == 0
    assert vus["prix"] == 25.99 and vus["aipm"] == 39.99
    assert lg.PRIX_DEFAUT == 25.99 and lg.PRIX_AIPM_DEFAUT == 39.99


def test_prix_aipm_par_sku():
    assert lg.prix_du_livre("LFI-AIPM-REF-FR-PB", 25.99, 39.99) == 39.99
    assert lg.prix_du_livre("LFI-ELAN-FR-PB", 25.99, 39.99) == 25.99
    assert lg.prix_du_livre("LFI-AIPM-REF-FR-PB", 25.99) == 25.99


def test_passage_applique_le_prix_aipm():
    class Api:
        def existe(self, sku):
            return True
    l = lg.passage([dict(_livre(sku="LFI-AIPM-EXAM-FR-PB"), prix_odoo=39.99), dict(_livre(sku="LFI-ELAN-FR-PB"), prix_odoo=25.99)],
                   Api(), 25.99, appliquer=False, prix_aipm=39.99)
    assert [x["prix"] for x in l] == [39.99, 25.99]
