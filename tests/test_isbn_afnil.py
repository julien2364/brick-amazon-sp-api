import importlib.util
import pathlib

import pytest

_chemin = pathlib.Path(__file__).resolve().parents[1] / "dyonysos" / "isbn_afnil.py"
_spec = importlib.util.spec_from_file_location("isbn_afnil", _chemin)
ia = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ia)


def test_cle_isbn13_exemple_connu():
    assert ia.cle_isbn13("978030640615") == "7"
    assert ia.isbn_valide("978-0-306-40615-7")
    assert not ia.isbn_valide("978-0-306-40615-8")
    assert not ia.isbn_valide("123-0-306-40615-7")


def test_isbn_du_prefixe_format_et_cle():
    isbn = ia.isbn_du_prefixe("979-10-12345", 7)
    assert isbn.startswith("979-10-12345-07-")
    assert ia.isbn_valide(isbn)
    assert ia.capacite("979-10-12345") == 100
    assert ia.capacite("978-2-12345") == 1000


def test_prefixe_invalide_ou_numero_hors_segment():
    with pytest.raises(ValueError):
        ia.verifier_prefixe("977-10-12345")
    with pytest.raises(ValueError):
        ia.verifier_prefixe("979-10-123456789")
    with pytest.raises(ValueError):
        ia.isbn_du_prefixe("979-10-12345", 100)


def test_tous_les_isbn_du_segment_sont_valides_et_distincts():
    tous = [ia.isbn_du_prefixe("979-10-12345", n) for n in range(100)]
    assert len(set(tous)) == 100
    assert all(ia.isbn_valide(x) for x in tous)


def test_attribuer_ne_reutilise_jamais_un_isbn():
    titres = [{"sku": "A", "titre": "a", "isbn": ""},
              {"sku": "B", "titre": "b", "isbn": ""},
              {"sku": "C", "titre": "c", "isbn": ""}]
    cand = [ia.isbn_du_prefixe("979-10-12345", n) for n in range(5)]
    # n°0 déjà attribué à un titre abandonné : jamais repris ; B déjà enregistré
    registre = [{"isbn": cand[0], "sku": "ABANDON", "titre": "x", "date": "2026-12-19"},
                {"isbn": cand[3], "sku": "B", "titre": "b", "date": "2026-12-19"}]
    titres, nouveaux = ia.attribuer(titres, iter(cand), registre, aujourd_hui="2026-12-20")
    assert [t["isbn"] for t in titres] == [cand[1], cand[3], cand[2]]
    assert [n["sku"] for n in nouveaux] == ["A", "C"]


def test_attribuer_seulement_vendables_et_segment_epuise():
    titres = [{"sku": "A", "isbn": "", "disponibilite": "non disponible (Odoo)"},
              {"sku": "B", "isbn": "", "disponibilite": "vendable"}]
    cand = [ia.isbn_du_prefixe("978-2-1234567", n) for n in range(1)]
    titres, nouveaux = ia.attribuer(titres, iter(cand), [], seulement_vendables=True)
    assert titres[0]["isbn"] == "" and titres[1]["isbn"] == cand[0]
    with pytest.raises(SystemExit):
        ia.attribuer([{"sku": "Z", "isbn": ""}], iter([]), [])


def test_liste_afnil_refuse_une_ligne_invalide(tmp_path):
    bon = ia.isbn_du_prefixe("979-10-12345", 1)
    f = tmp_path / "liste.txt"
    f.write_text(f"# liste\n{bon}\n", encoding="utf-8")
    assert ia.isbn_de_la_liste(str(f)) == [bon]
    faux = bon[:-1] + str((int(bon[-1]) + 1) % 10)
    f.write_text(f"{bon}\n{faux}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ia.isbn_de_la_liste(str(f))


def test_plan_odoo_jamais_par_dessus_un_code_barres_different():
    titres = [{"sku": "A", "isbn": "979-10-12345-01-0"}, {"sku": "B", "isbn": "9791012345027"},
              {"sku": "C", "isbn": "9791012345034"}, {"sku": "D", "isbn": "9791012345041"},
              {"sku": "E", "isbn": ""}]
    odoo = [{"id": 1, "default_code": "A", "barcode": False},
            {"id": 2, "default_code": "B", "barcode": "9791012345027"},
            {"id": 3, "default_code": "C", "barcode": "1234567890123"}]
    plan = ia.plan_odoo(titres, lambda skus: odoo)
    assert [(s, act) for _, s, _, act in plan] == [
        ("A", "ECRIRE"), ("B", "DEJA"), ("C", "CONFLIT"), ("D", "ABSENT")]


def test_main_apercu_n_ecrit_pas_le_registre(tmp_path):
    titres = tmp_path / "t.tsv"
    titres.write_text("sku\ttitre\tisbn\nA\ta\t\nB\tb\t\n", encoding="utf-8")
    reg, sortie = tmp_path / "r.tsv", tmp_path / "s.tsv"
    rc = ia.main(["--prefixe", "979-10-12345", "--debut", "1", "--titres", str(titres),
                  "--registre", str(reg), "--sortie", str(sortie)])
    assert rc == 0 and not reg.exists()
    lignes = ia.lire_tsv(str(sortie))
    assert [l["isbn"] for l in lignes] == [ia.isbn_du_prefixe("979-10-12345", 1),
                                         ia.isbn_du_prefixe("979-10-12345", 2)]
