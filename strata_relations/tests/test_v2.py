"""Tests of the v2 scripts (plan AA), on hand-made data with known results. Run with:
    python -m unittest discover -s strata_relations/tests -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(PKG.parent / "farms"))
import external_a_sensitivity as EA  # noqa: E402

CONFIG = "6 tramos, con pico"   # the config name the scripts read; here it holds 3 strata
EDGES = [1, 3, 10]              # strata 1-2, 3-9, 10+


def write_partner(partner, edges, sample):
    """A minimal checkout of the partner's version: strata, the 10 CSVs (not read here) and her sample."""
    sd = partner / "data" / "strata_definition"
    sd.mkdir(parents=True)
    labels = [f"{a} a {b - 1}" for a, b in zip(edges, edges[1:])] + [f"{edges[-1]} o más"]
    pd.DataFrame({"configuracion": CONFIG, "tramo": range(1, len(edges) + 1), "fan_in": labels, "desde": edges,
                  "n": [2] * len(edges)}).to_csv(sd / "strata.csv", index=False)
    (sd / "run_metadata.json").write_text(json.dumps({"edges": {CONFIG: edges}}), encoding="utf-8")
    pp = partner / "data" / "strata_population_profile"
    pp.mkdir(parents=True)
    pd.DataFrame({"variable": ["x"]}).to_csv(pp / "within_strata_spearman.csv", index=False)
    pd.DataFrame({"variable": ["x"]}).to_csv(pp / "between_strata.csv", index=False)
    sj = partner / "data" / "sample_jtmetrics"
    sj.mkdir(parents=True)
    sample.to_csv(sj / "sample.csv", index=False)
    sample[["tramo", "order", "name"]].to_csv(sj / "attempts.csv", index=False)


class TestExternalAUnit(unittest.TestCase):
    def test_external_in_a(self):
        x3f = pd.DataFrame({"name": ["a", "b"], "f": [5, 3], "misma_familia": [2, 3]})
        self.assertEqual(list(EA.external_in_a(["a", "b", "c"], x3f)), [3, 0, 0])

    def test_change_kind_and_table(self):
        t0, t1 = [1, 1, 2, 2, 3, 3], [0, 1, 1, 3, 3, 0]
        kind = EA.change_kind(t0, t1)
        self.assertEqual(list(kind), ["externo_A_0", "iguales", "bajan", "suben", "iguales", "externo_A_0"])
        tab = EA.count_table(t0, kind, 3)
        self.assertEqual(tab["n"].tolist(), [2, 2, 2, 6])
        self.assertEqual(tab["externo_A_0"].tolist(), [1, 0, 1, 2])
        self.assertEqual(tab["bajan"].tolist(), [0, 1, 0, 1])
        self.assertEqual(tab["suben"].tolist(), [0, 1, 0, 1])
        self.assertEqual(tab["iguales"].tolist(), [1, 0, 1, 2])


class TestExternalAEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="external_a_"))
        root, partner, hers = cls.tmp / "root", cls.tmp / "partner", cls.tmp / "hers"
        d = root / "data"
        (d / "07_inclusion_packages").mkdir(parents=True)
        # population_with_families: 6 with fan_in_external > 0 and 1 with 0
        pop = pd.DataFrame({
            "name":            ["p1", "p2", "p3", "p4", "p5", "@fam/x", "z1"],
            "scope_size":      [0, 0, 0, 0, 0, 4, 0],
            "fan_in":          [1, 2, 5, 12, 10, 6, 0],
            "fan_in_internal": [0, 0, 0, 0, 0, 3, 0],
            "fan_in_external": [1, 2, 5, 12, 10, 3, 0],
            "keywords":        [["a"], [], ["b", "c"], [], ["d"], [], ["e"]],
            "self_deps":       [0, 0, 1, 0, 0, 0, 0]})      # ours only: her files do not have it
        pop.to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet", index=False)
        flags = pd.DataFrame({"name": ["p1", "p2", "p3", "p4", "p5", "@fam/x", "z1", "@fam/a", "@fam/B", "@fam/c"],
                              "in_A": [True] * 8 + [False, False]})
        flags.to_parquet(d / "07_inclusion_packages" / "inclusion_flags.parquet", index=False)
        x3 = d / "exploration" / "fanin_explain" / "x3_familias"
        x3.mkdir(parents=True)
        # p1 stays (1); p2 is not in x3f (external A 0); p3 drops 5 -> 2; p4 stays; p5 only family (0);
        # @fam/x: external in A 6 - 1 = 5 > her 3 (two family dependents outside A)
        pd.DataFrame({"name": ["p1", "p3", "p4", "p5", "@fam/x"], "f": [1, 4, 12, 3, 6],
                      "misma_familia": [0, 2, 0, 3, 1]}).to_parquet(x3 / "fanin_familia_autor.parquet", index=False)
        p2d = d / "pasada2"
        p2d.mkdir(parents=True)
        recs = [{"name": "@fam/a", "deps": ["@fam/x", "p1"]},
                {"name": "@fam/A", "deps": ["@fam/x"]},                 # same lower-case name: skipped
                {"name": "@fam/B", "deps": ["@fam/x"]},                 # outside A
                {"name": "@fam/c", "deps": ["@FAM/x"]},                 # outside A, capitals in the dependency
                {"name": "@fam/err", "deps": ["@fam/x"], "error": "x"},  # error: skipped, as in 05
                {"name": "@fam/nodeps", "deps": []},
                {"name": "q", "deps": ["@fam/x"]}]                      # not family
        (p2d / "part_0000.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        sample = pd.DataFrame({"tramo": [1, 2, 3], "order": [1, 1, 1], "name": ["p1", "p3", "p5"],
                               "fan_in_external": [1, 5, 10], "in_sample": [1, 1, 1]})
        write_partner(partner, EDGES, sample)
        hers.mkdir()
        h = pop.drop(columns="self_deps")
        h[h["fan_in_external"] > 0].reset_index(drop=True).to_parquet(hers / "fanin_population.parquet", index=False)
        h[h["fan_in_external"] == 0].reset_index(drop=True).to_parquet(hers / "fanin_population_zero.parquet",
                                                                      index=False)
        cls.root, cls.hers = root, hers
        cls.proc = subprocess.run([sys.executable, str(PKG / "external_a_sensitivity.py"), "--root", str(root),
                                   "--entrada-companera", str(partner), "--parquets-companera", str(hers)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        cls.out = root / "data" / "strata_external_a"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_status_and_checks(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]))
        her = [c for c in meta["checks"] if "Sus dos parquets" in c["check"]]
        self.assertEqual(len(her), 1)
        self.assertIn("solo nuestras: self_deps", her[0]["detail"])

    def test_population_counts(self):
        tab = pd.read_csv(self.out / "poblacion.csv")
        self.assertEqual(tab["n"].tolist(), [2, 2, 2, 6])
        self.assertEqual(tab["externo_A_0"].tolist(), [1, 0, 1, 2])   # p2 (not in x3f), p5 (family only)
        self.assertEqual(tab["bajan"].tolist(), [0, 1, 0, 1])         # p3
        self.assertEqual(tab["suben"].tolist(), [0, 0, 0, 0])
        self.assertEqual(tab["iguales"].tolist(), [1, 1, 1, 3])       # p1, @fam/x, p4
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["counts"]["poblacion_fuera_de_x3f"], 1)
        self.assertEqual(meta["counts"]["poblacion_externo_A_0_en_x3f"], 1)

    def test_sample_counts(self):
        tab = pd.read_csv(self.out / "muestra.csv")
        self.assertEqual(tab["n"].tolist(), [1, 1, 1, 3])
        self.assertEqual(tab["bajan"].tolist(), [0, 1, 0, 1])
        self.assertEqual(tab["externo_A_0"].tolist(), [0, 0, 1, 1])

    def test_exception_explained(self):
        exc = pd.read_csv(self.out / "excepciones.csv", keep_default_na=False)
        self.assertEqual(exc["name"].tolist(), ["@fam/x"])
        r = exc.iloc[0]
        self.assertEqual(int(r["familia_en_registro"]), 3)
        self.assertEqual(int(r["familia_fuera_de_A"]), 2)
        self.assertEqual(r["dependientes_familia_fuera_de_A"], "@fam/B @fam/c")
        rep = (self.out / "reporte.md").read_text(encoding="utf-8")
        self.assertIn("`@fam/B`", rep)

    def test_her_parquets_mismatch_detected(self):
        bad = self.tmp / "hers_bad"
        shutil.copytree(self.hers, bad)
        t = pd.read_parquet(bad / "fanin_population.parquet")
        t["keywords"] = [["zz"]] + list(t["keywords"].iloc[1:])
        t.to_parquet(bad / "fanin_population.parquet", index=False)
        ok, detail = EA.her_parquets_match(self.root / "data" / "07_inclusion_packages" /
                                           "population_with_families.parquet", bad)
        self.assertFalse(ok)
        self.assertIn("keywords", detail)


if __name__ == "__main__":
    unittest.main()
