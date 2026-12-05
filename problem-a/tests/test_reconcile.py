"""Run from problem-a/:  python3 -I -m unittest discover -s tests -v"""
import csv
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from reconcile import model  # noqa: E402
from reconcile.blocking import candidates  # noqa: E402
from reconcile.features import NAMES, Featurizer, make_gate  # noqa: E402
from reconcile.normalize import Vocab, city_key, parse_date, raw_tokens, split_name  # noqa: E402
from reconcile.pipeline import name_key_count  # noqa: E402
from reconcile.records import load_pair  # noqa: E402

HEADER = ["record_id", "name", "jurisdiction", "city", "address_line", "incorporated", "registry_ref"]


class Normalise(unittest.TestCase):
    def test_legal_forms_and_abbreviations(self):
        self.assertEqual(split_name("Reliance Industries Ltd."), (["reliance", "industries"], ["ltd"]))
        self.assertEqual(split_name("RELIANCE INDUSTRIES LIMITED"), (["reliance", "industries"], ["ltd"]))
        self.assertEqual(split_name("Reliance Inds"), (["reliance", "industries"], []))
        self.assertEqual(split_name("Acme L.L.C."), (["acme"], ["llc"]))
        self.assertEqual(split_name("Acme O/S Steel KABUSHIKI KAISHA"), (["acme", "overseas", "steel"], ["kk"]))

    def test_and_co_is_part_of_the_name(self):
        self.assertEqual(split_name("Eriith & Co Bearings Pte Ltd")[0], ["eriith", "andco", "bearings"])
        self.assertEqual(split_name("Eriith and Sons Bearings")[0], ["eriith", "sons", "bearings"])
        self.assertEqual(split_name("Mistral Fisheries Co. Ltd"), (["mistral", "fisheries"], ["co", "ltd"]))

    def test_dates(self):
        self.assertEqual(parse_date("1999-08-07"), (1999, frozenset({(8, 7)})))
        self.assertEqual(parse_date("7 Aug 1999"), (1999, frozenset({(8, 7)})))
        self.assertEqual(parse_date("07/08/1999"), (1999, frozenset({(8, 7), (7, 8)})))  # ambiguous
        self.assertEqual(parse_date("25/12/1999"), (1999, frozenset({(12, 25)})))
        self.assertEqual(parse_date("1999"), (1999, frozenset()))
        for junk in ("", "-", "N/A"):
            self.assertIsNone(parse_date(junk))

    def test_city(self):
        self.assertEqual(city_key("Singapore"), city_key("SIN"))
        self.assertEqual(city_key("234 Tower, New York"), city_key("New York"))


class Robustness(unittest.TestCase):
    def test_accents_fold_and_non_latin_names_survive(self):
        self.assertEqual(split_name("Müller Industrie GmbH"), split_name("Muller Industrie GmbH"))
        self.assertEqual(city_key("München"), city_key("Munchen"))
        self.assertTrue(split_name("ООО Ромашка")[0])  # not emptied
        self.assertNotEqual(split_name("ООО Ромашка")[0], split_name("ООО Вектор")[0])

    def test_odd_files_do_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            pa, pb = os.path.join(d, "a.csv"), os.path.join(d, "b.csv")
            with open(pa, "w", encoding="latin-1", newline="") as f:   # not UTF-8, renamed id column
                f.write("id,Name,Jurisdiction,City\nA000001,Caf\xe9 Steel Ltd,FR,Paris\nA000002\n\n")
            with open(pb, "w", encoding="utf-8-sig", newline="") as f:  # byte order mark, short row
                f.write("record_id,name,jurisdiction,city,address_line,incorporated,registry_ref\n"
                        "B000001,Cafe Steel Limited,FR,PAR,,,\nB000002,Other Foods SA\n")
            out = os.path.join(d, "m.csv")
            done = subprocess.run([str(ROOT / "run.sh"), pa, pb, out], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(out, newline="") as f:
                self.assertIn(["A000001", "B000001"], list(csv.reader(f)))


class Repair(unittest.TestCase):
    def setUp(self):
        names = ["Alpha Global Steel Limited", "Beta Imports Finance Pte Ltd", "Gamma and Sons Power Ltda",
                 "Delta Fisheries AG", "Hiraara Alloys LLC", "Niraara Alloys LLC"] * 30
        self.v = Vocab([raw_tokens(n) for n in names])

    def test_typos_move_toward_frequent_words(self):
        self.assertEqual(split_name("Alpha Global Stele Limietd", self.v), (["alpha", "global", "steel"], ["ltd"]))
        self.assertEqual(split_name("Beta Impotrs Finance Pet Ltd", self.v), (["beta", "imports", "finance"], ["pte", "ltd"]))

    def test_broken_spacing(self):
        self.assertEqual(split_name("Gamma an dSons PowerL TDA", self.v), (["gamma", "sons", "power"], ["ltda"]))
        self.assertEqual(split_name("Delta FisheriesA G", self.v), (["delta", "fisheries"], ["ag"]))
        self.assertEqual(split_name("BetaImports FinancePte Ltd", self.v), (["beta", "imports", "finance"], ["pte", "ltd"]))

    def test_two_real_brands_stay_distinct(self):
        self.assertEqual(split_name("Hiraara Alloys LLC", self.v)[0], ["hiraara", "alloys"])
        self.assertEqual(split_name("Niraara Alloys LLC", self.v)[0], ["niraara", "alloys"])


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)


FILLER = ["Oakline", "Brightway", "Norvale", "Castlemere", "Windrow", "Fernhill", "Stonegate", "Marlow"]
SECTORS = ["Steel", "Foods", "Paper", "Cement", "Glass", "Motors"]


def fixture(d):
    a = [["A000001", "Zentara Global Steel Ltd.", "GB", "London", "", "07/08/1999", "A123456789"],
         ["A000002", "Quorvex Imports Paper GmbH", "DE", "Berlin", "", "", ""],
         ["A000003", "Lumidor and Sons Foods LLC", "US", "Chicago", "12 Tower, Chicago", "2001", ""],
         ["A000004", "Pavrel Cement SA", "FR", "Lyon", "", "", ""]]
    b = [["B000001", "ZENTARA GLOBAL STEEL LIMITED", "GB", "LON", "", "1999-08-07", "B123456789"],
         ["B000002", "Quorvex Improts Paper G.m.b.H.", "DE", "Berlin", "", "", ""],
         ["B000003", "Lumidor & Sons Foods L.L.C.", "US", "", "12 Tower, Chicago", "3 Feb 2001", ""],
         ["B000004", "Pavrel Cement SA", "BR", "Curitiba", "", "", ""]]
    n = 5
    for i, word in enumerate(FILLER * 12):
        sector = SECTORS[i % len(SECTORS)]
        a.append([f"A{n:06d}", f"{word}{i} Imports {sector} Ltd", "IN", "Pune", "", "", ""])
        b.append([f"B{n:06d}", f"{word}{i}x Global {sector} Limited", "JP", "Tokyo", "", "", ""])
        n += 1
    pa, pb = os.path.join(d, "a.csv"), os.path.join(d, "b.csv")
    write(pa, a)
    write(pb, b)
    return pa, pb


class EndToEnd(unittest.TestCase):
    def test_run_sh_matches_and_output_is_well_formed(self):
        with tempfile.TemporaryDirectory() as d:
            pa, pb = fixture(d)
            out = os.path.join(d, "matches.csv")
            subprocess.run([str(ROOT / "run.sh"), pa, pb, out], check=True, capture_output=True)
            with open(out, newline="") as f:
                pairs = {tuple(r) for r in csv.reader(f)}
            for want in (("A000001", "B000001"), ("A000002", "B000002"), ("A000003", "B000003")):
                self.assertIn(want, pairs)
            self.assertNotIn(("A000004", "B000004"), pairs)  # same name, different country and city
            chk = subprocess.run([sys.executable, "-I", str(ROOT / "check_format.py"), out], capture_output=True, text=True)
            self.assertEqual(chk.returncode, 0, chk.stdout)

    def test_gate_equals_cheap_logit_plus_upper_bound(self):
        """The fast gate must never drop a pair the full score would keep."""
        with tempfile.TemporaryDirectory() as d:
            pa, pb = fixture(d)
            A, B = load_pair(pa, pb)
            w = model.load(ROOT / "src" / "model.json")["weights"]
            self.assertEqual(len(w), len(NAMES) + 1)
            feat = Featurizer(A, B, name_key_count)
            gate = make_gate(feat, w)
            n_pairs = 0
            for ai, bi, n, o in candidates(A, B):
                f = feat.cheap(ai, bi, n, o)
                bound = model.logit(f, w) + feat.upper_bound(w, f)
                self.assertAlmostEqual(gate(ai, bi, n, o), bound, places=9)
                self.assertLessEqual(model.logit(feat(ai, bi, n, o), w), bound + 1e-9)
                n_pairs += 1
            self.assertGreater(n_pairs, 3)


if __name__ == "__main__":
    unittest.main()
