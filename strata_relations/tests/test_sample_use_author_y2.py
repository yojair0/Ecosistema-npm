"""Tests of sample_use_author.py, stage y2 (plan Y2-2): frozen readings, weighted Cliff's delta, readings rules,
and an end-to-end run with planted effects checked against brute-force oracles.

    python -m unittest discover -s strata_relations/tests -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(PKG.parent / "farms"))
import sample_use_author as U  # noqa: E402


def brute_delta(x, y, wx=None, wy=None):
    wx = [1.0] * len(x) if wx is None else wx
    wy = [1.0] * len(y) if wy is None else wy
    num = sum(a * b * (int(xi > yj) - int(xi < yj)) for (xi, a), (yj, b) in product(zip(x, wx), zip(y, wy)))
    return num / (sum(wx) * sum(wy))


class TestUnitY2(unittest.TestCase):
    def test_weighted_delta_equals_brute_force(self):
        rng = np.random.default_rng(1)
        for _ in range(20):
            x, y = rng.integers(0, 6, 15).astype(float), rng.integers(0, 6, 11).astype(float)   # many ties
            wx, wy = rng.integers(0, 4, 15).astype(float), rng.integers(0, 4, 11).astype(float)
            if wx.sum() == 0 or wy.sum() == 0:
                continue
            self.assertAlmostEqual(U.wdelta(x, wx, y, wy), brute_delta(list(x), list(y), list(wx), list(wy)), places=12)
        self.assertEqual(U.wdelta([5, 6], [1, 1], [1, 2], [1, 1]), 1.0)
        self.assertEqual(U.wdelta([1, 2], [1, 1], [1, 2], [1, 1]), 0.0)

    def test_readings(self):
        self.assertEqual(U.lu1_reading((0.1, 0.3), (0.05, 0.2)), ("difiere dentro de los tramos", "más"))
        self.assertEqual(U.lu1_reading((-0.3, -0.1), (-0.2, -0.01)), ("difiere dentro de los tramos", "menos"))
        self.assertEqual(U.lu1_reading((0.1, 0.3), (-0.05, 0.2))[0], "depende del peso de los tramos")
        self.assertEqual(U.lu1_reading((-0.1, 0.3), (-0.05, 0.2))[0], "no difiere")
        self.assertEqual(U.lu1_reading((0.0, 0.3), (0.01, 0.2))[0], "depende del peso de los tramos")   # 0 is not excluded
        for k, want in ((5, "sí"), (4, "sí"), (3, "mixto"), (2, "no"), (0, "no")):
            self.assertEqual(U.global_reading(k, "sí", "no"), want)
        self.assertEqual(U.with_account_a("sí", "sí"), "sí")
        self.assertEqual(U.with_account_a("sí", "mixto"), "depende de la cuenta A")
        blocks = {m: {"mas_cerca": c} for m, c in zip("abcde", ["interno"] * 4 + ["externo"])}
        self.assertEqual(U.l0_reading(blocks)[1], 4)
        blocks["a"]["mas_cerca"] = "empate"
        self.assertEqual(U.l0_reading(blocks)[0], "mixto")

    def test_filters_and_helpers(self):
        d = pd.DataFrame({"n_files": [1, 2, 3, 4], "edges_per_file": [0, 0, 0.5, 1.0],
                          "coupled_files_pct": [0, 0, 50, 60], "instability_mean": [np.nan, 1.0, 0.4, 0.5],
                          "loc": [10, 20, 30, 40]})
        self.assertEqual(U.metric_mask(d, "coupled_files_pct").tolist(), [False, True, True, True])
        self.assertEqual(U.metric_mask(d, "instability_mean").tolist(), [False, False, True, True])
        self.assertEqual(U.metric_mask(d, "loc").tolist(), [True] * 4)
        codes = U.cluster_codes(pd.Series(["a", None, "a", None, "b"]))
        self.assertEqual(codes[0], codes[2])
        self.assertEqual(len(set(codes)), 4)                       # each missing account is its own cluster
        self.assertEqual(U.wquantile([1, 2, 3, 4], [1, 1, 1, 1], 0.5), 2.0)
        self.assertEqual(U.wquantile([1, 2, 3, 4], [0, 0, 1, 1], 0.5), 3.0)

    def test_freeze_and_verify(self):
        tmp = Path(tempfile.mkdtemp(prefix="freeze_"))
        try:
            self.assertEqual(U.freeze_readings(tmp), "congeladas ahora")
            self.assertEqual(U.freeze_readings(tmp), "ya estaban congeladas")
            U.verify_readings(tmp)
            p = U.readings_path(tmp)
            p.write_text(U.READING + "cambio", encoding="utf-8")
            with self.assertRaises(SystemExit):
                U.verify_readings(tmp)
            with self.assertRaises(SystemExit):
                U.freeze_readings(tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def build(root, partner):
    """Two strata of 120 (60 internal, 60 external), a zero sample of 60. Planted: internal packages have more
    lines of code (loc) in every stratum; every other metric has the same values in both groups; n_files depends
    on the account (an account effect); the largest account is the "cuenta A" of the internal table."""
    d = root / "data"
    for sub in ("07_inclusion_packages", "exploration/fanin_clean", "exploration/fanin_explain/x3_familias",
                "exploration/farms/02_signals", "exploration/farms/03b_osv", "exploration/farms/03c_npm_user"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    rows, att, zrows, zatt, acc, solo = [], [], [], [], [], {}
    pattern = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    for t in (1, 2):
        for k in range(120):
            interno = k < 60
            j = k % 60
            name = f"t{t}{'i' if interno else 'e'}{j:02d}"
            account = "acctA" if (t == 1 and j < 15) else f"acc{t}{j // 3:02d}"   # acctA: 30 packages, the largest
            aid = 99 if account == "acctA" else int(account[3:])
            n_files = 2 + (aid % 7) * 3
            edges = 0.5 if j % 2 == 0 else 0.0
            rows.append({"name": name, "tramo": t, "fan_in": 5, "familia": 0, "coverage": 1, "dts_files": j % 3,
                         "min_js_files": 0, "raw_file": f"{name}.json.gz", "n_files": n_files,
                         "loc": (300 if interno else 100) + j, "n_functions": 5, "edges_per_file": edges,
                         "coupled_files_pct": 10 * (j % 10), "cyclic_files_pct": 0,
                         "instability_mean": pattern[j % 10] + 0.05 if edges > 0 else np.nan,
                         "centrality_median": 0.0 if edges == 0 else pattern[j % 10]})
            att.append({"tramo": t, "order": k + 1, "name": name, "fan_in": 5, "familia": 0, "status": "ok", "valid": 1,
                        "in_sample": True, "lines_supported": 100, "lines_dts": 10 * (j % 3), "lines_min_js": 0})
            acc.append((name, account))
            solo[name] = interno
    for j in range(60):
        name = f"z{j:02d}"
        edges = 0.5 if j % 2 == 0 else 0.0
        zrows.append({"name": name, "tramo": 0, "fan_in": 0, "familia": 0, "coverage": 1, "dts_files": 0,
                      "min_js_files": 0, "raw_file": f"{name}.json.gz", "n_files": 2 + (j % 7) * 3,
                      "loc": 300 + j, "n_functions": 5, "edges_per_file": edges, "coupled_files_pct": 10 * (j % 10),
                      "cyclic_files_pct": 0, "instability_mean": pattern[j % 10] + 0.05 if edges > 0 else np.nan,
                      "centrality_median": 0.0 if edges == 0 else pattern[j % 10]})
        zatt.append({"tramo": 0, "order": j + 1, "name": name, "fan_in": 0, "familia": 0, "status": "ok", "valid": 1,
                     "in_sample": True, "lines_supported": 100, "lines_dts": 0, "lines_min_js": 0})
        acc.append((name, f"zacc{j // 2:02d}"))
    pos_names = [r["name"] for r in rows]
    zero_names = [r["name"] for r in zrows]
    allnames = pos_names + zero_names
    pd.DataFrame({"name": allnames, "created_year": 2019, "fan_in": [5] * len(pos_names) + [0] * len(zero_names),
                  "scope_size": 1}).to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet")
    pd.DataFrame({"name": pos_names, "fan_in_clean": 5}).to_parquet(d / "exploration" / "fanin_clean" / "fanin_clean.parquet")
    pd.DataFrame({"name": pos_names, "solo_familia_o_autor": pd.array([solo[n] for n in pos_names], dtype="boolean")}).to_parquet(
        d / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet")
    pd.DataFrame({"name": allnames, "mark_direct": False, "mark_propagated": False}).to_parquet(
        d / "exploration" / "farms" / "02_signals" / "signals.parquet")
    pd.DataFrame({"name": ["z00"], "n_mal": [1]}).to_parquet(d / "exploration" / "farms" / "03b_osv" / "mal.parquet")
    acc = [(a, b) for a, b in acc if a != "t2e59"]                     # one package without an observed account
    pd.DataFrame({"name": [a for a, _ in acc], "status": "ok", "publisher": [b for _, b in acc]}).to_parquet(
        d / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet")
    pd.DataFrame({"cuenta": ["cuenta A"], "publisher": ["acctA"]}).to_csv(
        d / "exploration" / "fanin_explain" / "cuentas_internas.csv", index=False)
    for sub, r, a in (("sample_jtmetrics", rows, att), ("sample_jtmetrics_zero", zrows, zatt)):
        p = partner / "data" / sub
        p.mkdir(parents=True)
        pd.DataFrame(r).to_csv(p / "package_metrics.csv", index=False)
        pd.DataFrame(a).to_csv(p / "attempts.csv", index=False)
        pd.DataFrame(a).to_csv(p / "sample.csv", index=False)
    pd.DataFrame({"tramo": [1, 2], "N_h": [1200, 600], "n_h": [120, 120], "e_h": 0.05}).to_csv(
        partner / "data" / "sample_jtmetrics" / "allocation.csv", index=False)
    return pd.DataFrame(rows), pd.DataFrame(zrows)


def run(root, partner, stage):
    return subprocess.run([sys.executable, str(PKG / "sample_use_author.py"), "--etapa", stage, "--root", str(root),
                           "--entrada-companera", str(partner)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


class TestEndToEndY2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="sample_use_y2_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        cls.pos, cls.zer = build(cls.root, cls.partner)
        cls.before_freeze = run(cls.root, cls.partner, "y2")
        cls.freeze = run(cls.root, cls.partner, "congelar")
        cls.proc = run(cls.root, cls.partner, "y2")
        cls.out = cls.root / "data" / "strata_sample_use"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_refuses_without_frozen_readings_then_runs(self):
        self.assertNotEqual(self.before_freeze.returncode, 0)
        self.assertEqual(self.freeze.returncode, 0, self.freeze.stderr[-2000:])
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]), meta["checks"])

    def test_02_planted_loc_difference_and_oracle(self):
        w = pd.read_csv(self.out / "dentro_tramos.csv")
        p = w[w["variante"] == "principal"].set_index("metrica")
        self.assertEqual(p.loc["loc", "lectura"], "difiere dentro de los tramos")
        self.assertEqual(p.loc["loc", "sentido"], "más")
        self.assertAlmostEqual(p.loc["loc", "delta_n"], 1.0)
        for m in ("edges_per_file", "coupled_files_pct", "instability_mean"):
            self.assertEqual(p.loc[m, "lectura"], "no difiere", m)
            self.assertAlmostEqual(p.loc[m, "delta_n"], 0.0, places=12)
        # brute-force oracle for n_files (account effect, groups differ by construction of accounts)
        d = self.pos
        ds, ns = [], []
        for t in (1, 2):
            g = d[d["tramo"] == t]
            i, e = g[g["name"].str[2] == "i"]["n_files"].tolist(), g[g["name"].str[2] == "e"]["n_files"].tolist()
            ds.append(brute_delta(i, e))
            ns.append(len(i) + len(e))
        self.assertAlmostEqual(p.loc["n_files", "delta_n"], sum(a * b for a, b in zip(ds, ns)) / sum(ns), places=12)

    def test_03_account_effect_and_l0(self):
        icc = pd.read_csv(self.out / "icc.csv")
        main = icc[icc["agrupacion"] == "cuenta"].set_index("metrica")
        self.assertTrue(bool(main.loc["n_files", "se_agrupa"]))
        l0 = pd.read_csv(self.out / "sin_fanin_tramo1.csv")
        lp = l0[l0["variante"] == "principal"].set_index("metrica")
        self.assertEqual(lp.loc["loc", "mas_cerca"], "interno")
        t1 = self.pos[self.pos["tramo"] == 1]
        want = brute_delta(self.zer["loc"].tolist(), t1[t1["name"].str[2] == "i"]["loc"].tolist())
        self.assertAlmostEqual(lp.loc["loc", "delta_interno"], want, places=12)
        report = (self.out / "reporte.md").read_text(encoding="utf-8")
        self.assertIn("paquetes con código", report)
        self.assertNotIn("acctA", report)
        self.assertTrue((self.out / "y2_dentro_tramos.png").exists() and (self.out / "y2_sin_fanin.png").exists())

    def test_04_refuses_when_readings_change(self):
        tmp2 = self.tmp / "root_changed"
        shutil.copytree(self.root, tmp2)
        p = tmp2 / "data" / "strata_sample_use" / "lecturas_fijadas.md"
        p.write_text(p.read_text(encoding="utf-8") + "\nuna línea más", encoding="utf-8")
        self.assertNotEqual(run(tmp2, self.partner, "y2").returncode, 0)


if __name__ == "__main__":
    unittest.main()
