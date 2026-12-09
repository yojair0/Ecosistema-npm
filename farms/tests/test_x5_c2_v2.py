"""Tests of x5_c2_v2.py (plan AA.5, step 4b) on a hand-made sample with counts worked out by hand.

    python -m unittest discover -s farms/tests -p "test_x5_c2_v2.py" -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

FARMS = Path(__file__).resolve().parents[1]

# sample: stratum 1 = a, b, c, d; stratum 2 = e, f, g
SAMPLE = pd.DataFrame({"tramo": [1, 1, 1, 1, 2, 2, 2], "order": [1, 2, 3, 4, 1, 2, 3],
                       "name": ["a", "b", "c", "d", "e", "f", "g"], "fan_in_external": [1, 2, 1, 3, 5, 6, 4],
                       "in_sample": 1})
ACCOUNTS = {  # source folder -> rows (name, status, publisher)
    ("exploration", "farms", "03c_npm_user"): [("a", "ok", "X"), ("b", "ok", "X"), ("e", "ok", "Y"),
                                               ("c", "not_found", None)],
    ("exploration", "farms", "g1_extension", "2c_npm_user"): [("d", "ok", "Z"), ("f", "ok", "X"), ("e", "ok", "Y")],
    ("strata_sample_use", "npm_user_zero"): [("z", "ok", "W")],
    ("strata_sample_use_v2", "npm_user_v2"): [("c", "ok", "Y"), ("g", "ok", "X")]}


def build(root, partner, accounts=ACCOUNTS):
    d = root / "data"
    (d / "07_inclusion_packages").mkdir(parents=True)
    for rel, rows in accounts.items():
        folder = d.joinpath(*rel)
        folder.mkdir(parents=True)
        pd.DataFrame(rows, columns=["name", "status", "publisher"]).to_parquet(folder / "npm_user.parquet", index=False)
    sd = partner / "data" / "sample_jtmetrics"
    sd.mkdir(parents=True)
    SAMPLE.to_csv(sd / "sample.csv", index=False)
    SAMPLE.drop(columns="in_sample").to_csv(sd / "attempts.csv", index=False)


def run(root, partner):
    return subprocess.run([sys.executable, str(FARMS / "x5_c2_v2.py"), "--root", str(root), "--entrada-companera",
                           str(partner), "--commit-esperado", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestX5C2V2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="x5_c2_v2_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        build(cls.root, cls.partner)
        cls.proc = run(cls.root, cls.partner)
        cls.out = cls.root / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion_v2"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_status(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertTrue(all(c["ok"] for c in meta["checks"]), meta["checks"])
        self.assertEqual(meta["counts"]["fuentes"], ["3c", "2c", "npm_user_zero", "npm_user_v2"])
        self.assertFalse((self.root / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion").exists())

    def test_counts_like_x5(self):
        t = pd.read_csv(self.out / "c2_muestra_cuentas.csv", dtype={"tramo": str}).set_index("tramo")
        cols = ["muestra", "con_cuenta", "sin_cuenta", "cuentas", "cuentas_con_2_o_mas", "paquetes_en_esas_cuentas",
                "max_paquetes_por_cuenta"]
        self.assertEqual(t.loc["1", cols].astype(int).tolist(), [4, 3, 1, 2, 1, 2, 2])
        self.assertEqual(t.loc["2", cols].astype(int).tolist(), [3, 2, 1, 2, 0, 0, 1])
        self.assertEqual(t.loc["muestra entera", cols].astype(int).tolist(), [7, 5, 2, 3, 1, 3, 3])
        self.assertEqual(int(t.loc["muestra entera", "cuentas_en_mas_de_un_tramo"]), 1)

    def test_counts_with_downloads(self):
        t = pd.read_csv(self.out / "c2_muestra_cuentas_con_descargas.csv", dtype={"tramo": str}).set_index("tramo")
        cols = ["muestra", "con_cuenta", "sin_cuenta", "cuentas", "cuentas_con_2_o_mas", "paquetes_en_esas_cuentas",
                "max_paquetes_por_cuenta"]
        self.assertEqual(t.loc["1", cols].astype(int).tolist(), [4, 4, 0, 3, 1, 2, 2])
        self.assertEqual(t.loc["2", cols].astype(int).tolist(), [3, 3, 0, 2, 1, 2, 2])
        self.assertEqual(t.loc["muestra entera", cols].astype(int).tolist(), [7, 7, 0, 3, 2, 6, 4])
        self.assertEqual(int(t.loc["muestra entera", "cuentas_en_mas_de_un_tramo"]), 2)

    def test_no_names_in_outputs(self):
        for f in ("c2_muestra_cuentas.csv", "c2_muestra_cuentas_con_descargas.csv"):
            cols = set(pd.read_csv(self.out / f).columns)
            self.assertNotIn("publisher", cols)
            self.assertNotIn("name", cols)

    def test_conflicting_accounts_fail(self):
        acc = dict(ACCOUNTS)
        acc[("strata_sample_use_v2", "npm_user_v2")] = [("a", "ok", "Q"), ("g", "ok", "X")]
        root, partner = self.tmp / "root_bad", self.tmp / "partner_bad"
        build(root, partner, acc)
        p = run(root, partner)
        self.assertNotEqual(p.returncode, 0)
        meta = json.loads((root / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion_v2" /
                           "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual([c["check"] for c in meta["checks"] if not c["ok"]],
                         ["Un paquete que está en varias fuentes tiene la misma cuenta en todas"])


if __name__ == "__main__":
    unittest.main()
