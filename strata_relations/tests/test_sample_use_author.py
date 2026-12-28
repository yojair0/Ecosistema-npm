"""Tests of sample_use_author.py, stage y1 (plan Y2-1), with planted data and hand-computed oracles.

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
import sample_use_author as U  # noqa: E402

METRICS_SRC = '''def per_package(raw, files, row):
    row["density"] = 0
    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])

    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)
'''


class TestUnit(unittest.TestCase):
    def test_use_group(self):
        self.assertEqual(U.use_group(0, True), "fanin_limpio_0")
        self.assertEqual(U.use_group(None, False), "fanin_limpio_0")
        self.assertEqual(U.use_group(3, True), "interno")
        self.assertEqual(U.use_group(3, False), "externo")
        self.assertEqual(U.use_group(3, None), "no_se_sabe")

    def test_package_type(self):
        self.assertEqual(U.package_type(1, 0), U.TYPES[0])
        self.assertEqual(U.package_type(4, 0), U.TYPES[1])
        self.assertEqual(U.package_type(4, 0.5), U.TYPES[2])
        self.assertEqual(U.package_type(np.nan, 0), "sin dato")

    def test_distribution_counts_empty_values(self):
        s = U.distribution([0.5, 0.5, np.nan, 1.0, 0.0], 0.5)
        self.assertEqual((s["n"], s["vacios"], s["con_valor"]), (5, 1, 4))
        self.assertAlmostEqual(s["pct_exacto"], 0.5)
        self.assertAlmostEqual(s["pct_0"], 0.25)
        self.assertAlmostEqual(s["pct_1"], 0.25)

    def test_default_flags(self):
        many_half = U.distribution([0.5] * 95 + [0.3] * 5, 0.5)
        self.assertTrue(U.default_flag(U.TYPES[2], many_half, 0.5, "any")[0])            # > 90% exactly 0,50
        spread = U.distribution(np.linspace(0.01, 0.99, 100), 0.5)
        self.assertFalse(U.default_flag(U.TYPES[2], spread, 0.5, "any")[0])
        noimp_value = U.distribution([0.2, np.nan], 0.5)
        self.assertTrue(U.default_flag(U.TYPES[1], noimp_value, 0.5, "any")[0])          # no imports, still a value
        noimp_empty = U.distribution([np.nan, np.nan], 0.5)
        self.assertFalse(U.default_flag(U.TYPES[1], noimp_empty, 0.5, "any")[0])
        cz = U.distribution([0.0] * 10, 0.0)
        self.assertTrue(U.default_flag(U.TYPES[1], cz, 0.0, "zero")[0])                  # 0 by construction
        half_zero = U.distribution([0.0] * 50 + [0.2] * 50, 0.0)
        self.assertFalse(U.default_flag(U.TYPES[2], half_zero, 0.0, "zero")[0])
        self.assertTrue(U.default_flag(U.TYPES[2], U.distribution([0.0] * 91 + [0.2] * 9, 0.0), 0.0, "zero")[0])

    def test_replacement_rate_by_hand(self):
        # stratum 1: orders 1..12; invalid at 3 and 5 (consumed) and at 12 (after completion); sample = 9 valid
        att = pd.DataFrame({"tramo": 1, "order": range(1, 13),
                            "valid": ["0" if o in (3, 5, 12) else "1" for o in range(1, 13)],
                            "status": ["no_code" if o in (3, 12) else "low_coverage" if o == 5 else "ok" for o in range(1, 13)]})
        keys = {(1, o) for o in range(1, 12) if o not in (3, 5)}
        r = U.replacement(att, keys)[0]
        self.assertEqual((r["intentos"], r["invalidos"], r["n_h"], r["invalidos_consumidos"]), (12, 3, 9, 2))
        self.assertAlmostEqual(r["tasa_reemplazo"], 2 / 9)
        self.assertEqual((r["motivo_no_code"], r["motivo_low_coverage"]), (2, 1))

    def test_code_lines(self):
        tmp = Path(tempfile.mkdtemp(prefix="code_lines_"))
        try:
            f = tmp / "sample_metrics.py"
            f.write_text(METRICS_SRC, encoding="utf-8")
            a, b, txt = U.code_lines(f, 'raw.get("import-instability")', 'row["instability_mean"]')
            self.assertEqual((a, b), (3, 7))
            self.assertTrue(txt.startswith("    # Instability") and txt.rstrip().endswith("> 0])"))
            a, b, _ = U.code_lines(f, 'raw.get("dependency-centrality")', 'row["centrality_median"]', before=0)
            self.assertEqual((a, b), (9, 11))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


def write_partner_sample(d, rows, attempts):
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(attempts).to_csv(d / "attempts.csv", index=False)
    s = pd.DataFrame([r for r in attempts if r["in_sample"]])
    s.to_csv(d / "sample.csv", index=False)
    pd.DataFrame(rows).to_csv(d / "package_metrics.csv", index=False)


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="sample_use_y1_"))
        root, partner = cls.tmp / "root", cls.tmp / "partner"
        rng = np.random.default_rng(5)
        pos_names = [f"p{i:02d}" for i in range(40)]
        zero_names = [f"z{i:02d}" for i in range(12)]
        bad_names = ["pbad1", "pbad2", "zbad1"]
        allnames = pos_names + zero_names + bad_names
        year = {n: (2024 if i % 4 == 0 else 2019) for i, n in enumerate(allnames)}
        year["pbad1"], year["zbad1"] = 2024, 2024
        # groups: interno (i % 3 == 0), externo (else), clean Fan-In 0 for p39, unknown for p38
        solo = {n: (i % 3 == 0) for i, n in enumerate(pos_names)}
        cls.group = {n: ("interno" if solo[n] else "externo") for n in pos_names}
        cls.group["p39"], cls.group["p38"] = "fanin_limpio_0", "no_se_sabe"
        d = root / "data"
        for sub in ("07_inclusion_packages", "exploration/fanin_clean", "exploration/fanin_explain/x3_familias",
                    "exploration/farms/02_signals", "exploration/farms/03b_osv", "exploration/farms/03c_npm_user",
                    "strata_relations"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"name": allnames, "created_year": [year[n] for n in allnames],
                      "fan_in": [5 if n.startswith("p") else 0 for n in allnames],
                      "scope_size": 1}).to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet")
        pd.DataFrame({"name": pos_names + ["pbad1", "pbad2"],
                      "fan_in_clean": [0 if n == "p39" else 5 for n in pos_names] + [5, 5]}).to_parquet(
            d / "exploration" / "fanin_clean" / "fanin_clean.parquet")
        sv = pd.array([None if n == "p38" else solo[n] for n in pos_names], dtype="boolean")
        pd.DataFrame({"name": pos_names, "solo_familia_o_autor": sv}).to_parquet(
            d / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet")
        cls.marked = {"p05", "p10", "z03"}
        pd.DataFrame({"name": allnames, "mark_direct": [n in ("p05", "z03") for n in allnames],
                      "mark_propagated": [n == "p10" for n in allnames]}).to_parquet(
            d / "exploration" / "farms" / "02_signals" / "signals.parquet")
        cls.mal = {"p07", "z05", "pbad2", "zbad1"}
        pd.DataFrame({"name": sorted(cls.mal), "n_mal": 1}).to_parquet(d / "exploration" / "farms" / "03b_osv" / "mal.parquet")
        pd.DataFrame({"name": pos_names[:30] + zero_names[:6], "status": "ok", "publisher": "acct"}).to_parquet(
            d / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet")

        def metrics(name, i, tramo):
            kind = i % 3                     # 0: single file, 1: 2+ without imports, 2: 2+ with imports
            n_files = 1 if kind == 0 else 4
            epf = 0.0 if kind < 2 else 0.5
            inst = np.nan if kind < 2 else round(float(rng.uniform(0.05, 0.95)), 3)
            cent = 0.0 if kind < 2 else round(float(rng.uniform(0.1, 0.9)), 3)
            return {"name": name, "tramo": tramo, "fan_in": 5, "familia": i % 2, "coverage": 1, "dts_files": i % 2,
                    "min_js_files": 0, "raw_file": f"{name}.json.gz", "n_files": n_files, "loc": 100 + i,
                    "edges_per_file": epf, "coupled_files_pct": 0 if kind < 2 else 50, "instability_mean": inst,
                    "centrality_median": cent}
        pos_rows, pos_att = [], []
        for i, n in enumerate(pos_names):
            t = 1 + i // 20
            pos_rows.append(metrics(n, i, t))
            pos_att.append({"tramo": t, "order": i % 20 + 1 + (2 if i % 20 >= 3 else 0), "name": n, "fan_in": 5,
                            "familia": i % 2, "status": "ok", "valid": 1, "in_sample": True,
                            "lines_supported": 100, "lines_dts": 20 * (i % 2), "lines_min_js": 0})
        # tramo 1: invalid attempts at orders 4 and 5 (consumed) and one after completion
        for o, n, st in ((4, "pbad1", "no_code"), (5, "pbad2", "low_coverage")):
            pos_att.append({"tramo": 1, "order": o, "name": n, "fan_in": 5, "familia": 0, "status": st, "valid": 0,
                            "in_sample": False, "lines_supported": 0, "lines_dts": 0, "lines_min_js": 0})
        pos_att.append({"tramo": 1, "order": 99, "name": "p03", "fan_in": 5, "familia": 0, "status": "timeout",
                        "valid": 0, "in_sample": False, "lines_supported": 0, "lines_dts": 0, "lines_min_js": 0})
        pos_att = [r for r in pos_att if not (r["order"] == 99)]   # keep the sample keys unique by name
        zero_rows = [metrics(n, i, 0) for i, n in enumerate(zero_names)]
        zero_att = [{"tramo": 0, "order": i + 1, "name": n, "fan_in": 0, "familia": i % 2, "status": "ok", "valid": 1,
                     "in_sample": True, "lines_supported": 100, "lines_dts": 20 * (i % 2), "lines_min_js": 0}
                    for i, n in enumerate(zero_names)]
        zero_att.insert(0, {"tramo": 0, "order": 0, "name": "zbad1", "fan_in": 0, "familia": 0, "status": "no_code",
                            "valid": 0, "in_sample": False, "lines_supported": 0, "lines_dts": 0, "lines_min_js": 0})
        write_partner_sample(partner / "data" / "sample_jtmetrics", pos_rows, pos_att)
        write_partner_sample(partner / "data" / "sample_jtmetrics_zero", zero_rows, zero_att)
        (partner / "jtmetrics").mkdir(parents=True)
        (partner / "jtmetrics" / "sample_metrics.py").write_text(METRICS_SRC, encoding="utf-8")
        al = pd.DataFrame([{"tramo": r["tramo"], "order": r["order"], "name": r["name"],
                            "fan_in_clean": 0 if r["name"] == "p39" else 5,
                            "solo_fam": "" if r["name"] == "p38" else str(solo[r["name"]])}
                           for r in pos_att if r["in_sample"]])
        al.to_csv(d / "strata_relations" / "muestra_alineacion.csv", index=False)
        cls.pos_rows, cls.zero_rows, cls.pos_att = pos_rows, zero_rows, pos_att
        cls.proc = subprocess.run([sys.executable, str(PKG / "sample_use_author.py"), "--etapa", "y1", "--root", str(root),
                                   "--entrada-companera", str(partner)], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
        cls.out = root / "data" / "strata_sample_use" / "y1_diagnostico"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_status(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]), meta["checks"])
        self.assertEqual(meta["counts"]["cuentas"], {U.POSITIVE: [30, 40], U.ZERO: [6, 12]})

    def test_02_composition_equals_oracle(self):
        c = pd.read_csv(self.out / "composicion.csv")
        pos = c[c["muestra"] == U.POSITIVE]
        for g in ("interno", "externo", "fanin_limpio_0", "no_se_sabe"):
            want = sum(1 for n, gg in self.group.items() if gg == g)
            self.assertEqual(int(pos.loc[pos["grupo"] == g, "paquetes"].sum()), want, g)
        self.assertEqual(int(pos["marcados_v1"].sum()), 2)
        self.assertEqual(int(pos["mal_id"].sum()), 1)
        z = c[c["muestra"] == U.ZERO]
        self.assertEqual((int(z["paquetes"].sum()), int(z["mal_id"].sum()), int(z["marcados_v1"].sum())), (12, 1, 1))
        self.assertEqual(int(z["creados_2024"].sum()), sum(1 for i in range(40, 52) if i % 4 == 0))

    def test_03_single_files_and_types(self):
        s = pd.read_csv(self.out / "un_archivo.csv")
        self.assertEqual(int(s.loc[s["muestra"] == U.POSITIVE, "un_archivo"].sum()),
                         sum(1 for r in self.pos_rows if r["n_files"] == 1))
        inst = pd.read_csv(self.out / "inestabilidad.csv")
        cent = pd.read_csv(self.out / "centralidad.csv")
        self.assertFalse(inst["valor_por_defecto"].any())                    # empty where there are no imports
        flagged = cent[cent["valor_por_defecto"]]
        self.assertEqual(set(flagged["tipo"]), set(U.TYPES[:2]))            # 0 by construction without imports
        self.assertNotIn("grupo", inst.columns)
        report = (self.out / "diagnostico.md").read_text(encoding="utf-8")
        self.assertIn("ajuste 7", report)
        self.assertIn('row["instability_mean"]', report)
        self.assertIn("sin Fan-In y con código", report)

    def test_04_dts_and_attempts(self):
        dts = pd.read_csv(self.out / "dts.csv")
        self.assertNotIn("grupo", dts.columns)                               # adjustment 5
        allpos = dts[(dts["muestra"] == U.POSITIVE) & (dts["tramo"] == "todos")].iloc[0]
        files = sum(r["dts_files"] for r in self.pos_rows) / sum(r["n_files"] for r in self.pos_rows)
        self.assertAlmostEqual(allpos["parte_archivos_agregada"], files)
        lines = sum(r["lines_dts"] for r in self.pos_att if r["in_sample"])
        den = sum(r["lines_supported"] + r["lines_dts"] for r in self.pos_att if r["in_sample"])
        self.assertAlmostEqual(allpos["parte_lineas_agregada"], lines / den)
        at = pd.read_csv(self.out / "intentos.csv")
        t1 = at[(at["muestra"] == U.POSITIVE) & (at["tramo"] == 1)].iloc[0]
        self.assertEqual((t1["invalidos"], t1["invalidos_consumidos"], t1["n_h"]), (2, 2, 20))
        disc = pd.read_csv(self.out / "descartados.csv", keep_default_na=False)
        dp = disc[(disc["muestra"] == U.POSITIVE) & (disc["intentos"] == "descartados")].iloc[0]
        self.assertEqual((dp["paquetes"], dp["mal_id"], dp["creados_2024"]), (2, 1, 1))
        dz = disc[(disc["muestra"] == U.ZERO) & (disc["intentos"] == "descartados")].iloc[0]
        self.assertEqual((dz["paquetes"], dz["mal_id"], dz["creados_2024"]), (1, 1, 1))


if __name__ == "__main__":
    unittest.main()
