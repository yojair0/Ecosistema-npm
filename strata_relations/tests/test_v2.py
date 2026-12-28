"""Tests of the v2 scripts (plan AA), on hand-made data with known results. Run with:
    python -m unittest discover -s strata_relations/tests -v
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal, rankdata

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(PKG.parent / "farms"))
import external_a_sensitivity as EA  # noqa: E402
import strata_relations as SR  # noqa: E402
import strata_relations_v2 as SR2  # noqa: E402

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


class TestReview05(unittest.TestCase):
    """03 keeps the last record of each lower-case name, 05 the first with deps. Expected values by hand."""
    RECORDS = [
        {"name": "@s/a", "deps": ["@s/t", "x"]},
        {"name": "@s/B", "deps": ["@s/t", "@s/u", "@s/v", "@s/w", "@s/k"]},   # 05 uses this one for @s/b
        {"name": "@s/b", "deps": ["@s/u"]},                                    # 03 uses this one
        {"name": "@s/C", "sin_version": 1},
        {"name": "@s/c", "deps": ["@s/t"]},                                    # both use this one
        {"name": "@s/D", "deps": ["@s/t"]},                                    # 05
        {"name": "@s/d", "deps": ["@s/t", "@s/t"]},                            # 03: one more than 05
        {"name": "@s/t", "deps": ["@s/t"]},                                    # self-dependency
        {"name": "@s/u", "deps": []}, {"name": "@s/v", "deps": []}, {"name": "@s/w", "deps": []},
        {"name": "@s/k", "deps": []},
        {"name": "x", "deps": ["@s/t"]}, {"name": "y", "deps": ["@s/w"]}, {"name": "z", "deps": ["@s/w"]},
        {"name": "q", "deps": ["@s/w"]}, {"name": "m", "deps": ["@s/k"]},
        {"name": "@s/e", "error": "500 server"},                               # in 05's universe, not a node
        {"name": "@s/f", "deps": ["@s/e", "@s/t"]},
        {"name": "@s/g", "error": "404 not found"}]
    # name: fan_in, fan_in_internal, fan_in_external (what 03 and 05 give)
    POP = {"@s/t": (6, 5, 1), "@s/u": (1, 1, 0), "@s/v": (0, 1, 0), "@s/w": (3, 1, 2), "@s/k": (1, 1, 0),
           "x": (1, 0, 1)}

    @classmethod
    def setUpClass(cls):
        import review_05_internal as R
        cls.R = R
        cls.tmp = Path(tempfile.mkdtemp(prefix="review05_"))
        root, partner = cls.tmp / "root", cls.tmp / "partner"
        d = root / "data"
        (d / "07_inclusion_packages").mkdir(parents=True)
        names = list(cls.POP)
        pd.DataFrame({"name": names, "scope_size": [5 if n.startswith("@") else 0 for n in names],
                      "fan_in": [cls.POP[n][0] for n in names], "fan_in_internal": [cls.POP[n][1] for n in names],
                      "fan_in_external": [cls.POP[n][2] for n in names]}).to_parquet(
            d / "07_inclusion_packages" / "population_with_families.parquet", index=False)
        (d / "pasada2").mkdir()
        (d / "pasada2" / "part_0000.jsonl").write_text("\n".join(json.dumps(r) for r in cls.RECORDS) + "\n",
                                                       encoding="utf-8")
        write_partner(partner, EDGES, pd.DataFrame({"tramo": [1], "order": [1], "name": ["@s/w"],
                                                    "fan_in_external": [2], "in_sample": [1]}))
        zd = partner / "data" / "sample_jtmetrics_zero"
        zd.mkdir(parents=True)
        z = pd.DataFrame({"tramo": [0], "order": [1], "name": ["@s/k"], "in_sample": [1]})
        z.to_csv(zd / "sample.csv", index=False)
        z.to_csv(zd / "attempts.csv", index=False)
        cls.proc = subprocess.run([sys.executable, str(PKG / "review_05_internal.py"), "--root", str(root),
                                   "--entrada-companera", str(partner)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        cls.out = root / "data" / "strata_external_a" / "revision_05"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_select_records(self):
        self.assertEqual(self.R.select_records([(True, []), (False, ["a"]), (False, ["b"])]), (["a"], ["b"]))
        self.assertEqual(self.R.select_records([(False, []), (True, [])]), (None, []))
        self.assertEqual(self.R.select_records([(True, [])]), (None, None))

    def test_reproduces_and_counts(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertTrue(all(c["ok"] for c in meta["checks"]), meta["checks"])
        c = meta["counts"]
        self.assertEqual(c["names_with_several_records"], 3)        # @s/b, @s/c, @s/d
        self.assertEqual(c["con_sobra"], 4)                         # @s/t, @s/v, @s/w, @s/k
        self.assertEqual(c["con_falta"], 1)                         # @s/t
        self.assertEqual(c["externo_negativo_antes_del_recorte"], 1)  # @s/v: 0 - 1
        self.assertEqual(c["externo_corregido_negativo"], 0)
        self.assertEqual(c["autodependencias_distintas_03_05"], 0)

    def test_summary(self):
        r = pd.read_csv(self.out / "resumen.csv").set_index("grupo")
        o = r.loc["sobra"]
        self.assertEqual(o["en_su_poblacion_positiva"], 2)           # @s/t, @s/w
        self.assertEqual(o["en_su_poblacion_cero"], 2)               # @s/v, @s/k
        self.assertEqual(o["en_su_muestra_positiva"], 1)
        self.assertEqual(o["en_su_muestra_sin_fan_in"], 1)
        self.assertEqual(o["cambio_externo_suma"], 2)                # @s/w +1, @s/k +1
        self.assertEqual(o["cambian_de_tramo"], 2)
        self.assertEqual(o["de_0_a_mayor"], 1)                       # @s/k
        self.assertEqual(o["suben_de_tramo"], 1)                     # @s/w: external 2 -> 3, stratum 1 -> 2
        p = pd.read_csv(self.out / "paquetes.csv").set_index("name")
        self.assertEqual(p.loc["@s/t", "familia_en_fan_in"], 5)
        self.assertEqual(p.loc["@s/w", "externo_corregido"], 3)
        rep = (self.out / "reporte.md").read_text(encoding="utf-8")
        self.assertIn("Revisión del 05 de la compañera", rep)


V2_EDGES = [1, 4, 19, 70, 207, 502]


def her_rho(x, y):
    rx, ry = rankdata(np.asarray(x, dtype=float)), rankdata(np.asarray(y, dtype=float))
    dx, dy = rx - rx.mean(), ry - ry.mean()
    return float((dx * dy).sum() / np.sqrt((dx * dx).sum() * (dy * dy).sum()))


def build_v2(root, partner, seed=11):
    """A synthetic root and partner checkout for strata_relations_v2.py. Her 10 CSVs are computed here with her
    formulas (10_strata_population_profile.py at 8d2c652). External in A never exceeds fan_in_external, so
    external_a_sensitivity.py needs no pass 2."""
    rng = np.random.default_rng(seed)
    n = 4000
    fam = rng.random(n) < 0.45
    names = [f"@s{i % 300}/q{i:05d}" if fam[i] else f"q{i:05d}" for i in range(n)]
    scope_size = np.where(fam, rng.integers(2, 6, n), 0)
    fe = np.floor(rng.pareto(1.1, n) * 2 + 1).astype(np.int64)
    fe[:60], fe[60:130] = rng.integers(502, 3000, 60), rng.integers(207, 502, 70)
    fe[130:260], fe[260:500] = rng.integers(70, 207, 130), rng.integers(19, 70, 240)
    fe[rng.random(n) < 0.08] = 0                                   # outside her population
    internal = np.where(fam, rng.integers(0, 5, n), 0)
    created = pd.Timestamp("2012-01-01") + pd.to_timedelta(rng.integers(0, 365 * 14, n), unit="D")
    pw = pd.DataFrame({"name": names, "scope_size": scope_size, "created_date": created.date,
                       "created_year": created.year, "fan_in": fe + internal, "fan_in_internal": internal,
                       "fan_in_external": fe, "fan_out": rng.integers(0, 30, n), "fan_in_dev": rng.integers(0, 20, n),
                       "fan_out_dev": rng.integers(0, 40, n),
                       "n_versions": np.maximum(1, np.round(np.exp(0.4 * np.log(fe + 1) + rng.normal(0, 0.6, n)))).astype(int),
                       "n_maintainers": rng.integers(1, 5, n), "n_keywords": rng.integers(0, 10, n),
                       "has_github": rng.random(n) < 0.6, "deprecated": rng.random(n) < 0.03,
                       "n_peer": rng.integers(0, 3, n), "n_opt": rng.integers(0, 2, n)})
    # x3 with families: external in A = fan_in_external minus a few registry-only dependents, sometimes 0
    ext = fe - rng.binomial(fe, 0.05)
    ext[rng.random(n) < 0.03] = 0
    misma = internal.copy()
    f = ext + misma
    u = rng.random(n)
    otros = np.where(ext == 0, 0, np.where(u < 0.30, 0, np.where(u < 0.95, np.maximum(1, ext // 2), 0)))
    nsc = np.where((ext >= 1) & (u >= 0.95), 1, 0)
    maf = ext - otros - nsc
    solo = pd.array([True if (o == 0 and s == 0) else (False if o >= 1 else pd.NA) for o, s in zip(otros, nsc)],
                    dtype="boolean")
    inx = f >= 1
    d = root / "data"
    (d / "07_inclusion_packages").mkdir(parents=True)
    pw.to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet", index=False)
    x3dir = d / "exploration" / "fanin_explain" / "x3_familias"
    x3dir.mkdir(parents=True)
    pd.DataFrame({"name": np.array(names)[inx], "f": f[inx], "misma_familia": misma[inx], "mismo_autor_fuera": maf[inx],
                  "otros": otros[inx], "no_se_sabe": nsc[inx], "scope_size": scope_size[inx],
                  "solo_familia_o_autor": solo[inx]}).to_parquet(x3dir / "fanin_familia_autor.parquet", index=False)
    g3 = inx & ~fam
    pd.DataFrame({"name": np.array(names)[g3], "solo_mismo_autor": solo[g3]}).to_parquet(
        d / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet", index=False)
    sig = pd.DataFrame({"name": names, "mark_direct": rng.random(n) < 0.04, "mark_propagated": rng.random(n) < 0.01})
    for s in SR.SIGNALS:
        sig[f"over_pair_{s}"] = rng.random(n) < 0.02
    (d / "exploration" / "farms" / "02_signals").mkdir(parents=True)
    sig.to_parquet(d / "exploration" / "farms" / "02_signals" / "signals.parquet", index=False)

    # the partner: strata, her 10 (her formulas) and her sample
    g = pw[pw["fan_in_external"] > 0].reset_index(drop=True).copy()
    g["age_years"] = (pd.Timestamp("2026-09-18") - pd.to_datetime(g["created_date"])).dt.days / 365.25
    for c in ("has_github", "deprecated"):
        g[c] = g[c].fillna(False).astype(bool).astype(np.int8)
    g["familia"] = (g["scope_size"] >= 2).astype(np.int8)
    g["tramo"] = np.searchsorted(np.array(V2_EDGES), g["fan_in_external"].to_numpy(), side="right")
    sd = partner / "data" / "strata_definition"
    sd.mkdir(parents=True)
    labels = [f"{a} a {b - 1}" for a, b in zip(V2_EDGES, V2_EDGES[1:])] + [f"{V2_EDGES[-1]} o más"]
    pd.DataFrame({"configuracion": CONFIG, "tramo": range(1, 7), "fan_in": labels, "desde": V2_EDGES,
                  "n": [int((g["tramo"] == j).sum()) for j in range(1, 7)]}).to_csv(sd / "strata.csv", index=False)
    (sd / "run_metadata.json").write_text(json.dumps({"edges": {CONFIG: V2_EDGES}}), encoding="utf-8")
    pp = partner / "data" / "strata_population_profile"
    pp.mkdir(parents=True)
    groups = [(j, g[g["tramo"] == j]) for j in range(1, 7)] + [("Total", g)]
    rows = []
    for v in ["fan_in_external", "n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "fan_out"]:
        for st, m in groups:
            x = m[v].dropna()
            rows.append({"variable": v, "tramo": st, "n": len(x), "media": x.mean(), "q1": x.quantile(0.25),
                         "mediana": x.median(), "q3": x.quantile(0.75), "max": x.max()})
    for v in ("has_github", "deprecated", "familia"):
        for st, m in groups:
            rows.append({"variable": v, "tramo": st, "n": len(m), "pct_si": 100 * m[v].mean()})
    pd.DataFrame(rows).to_csv(pp / "descriptives.csv", index=False)
    ng = len(g)
    b = []
    for v in ("n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "fan_out"):
        h, pv = kruskal(*[x[v].dropna().values for _, x in g.groupby("tramo")])
        b.append({"variable": v, "prueba": "Kruskal-Wallis", "estadistico": h, "p": pv, "efecto": h / (ng - 1),
                  "medida_efecto": "épsilon²", "rho_con_tramo": her_rho(g[v], g["tramo"])})
    for v in ("has_github", "deprecated", "familia"):
        tab = pd.crosstab(g["tramo"], g[v])
        chi2, pv, _, _ = chi2_contingency(tab)
        b.append({"variable": v, "prueba": "Chi-cuadrado", "estadistico": chi2, "p": pv,
                  "efecto": math.sqrt(chi2 / ng), "medida_efecto": "V de Cramér", "rho_con_tramo": her_rho(g[v], g["tramo"])})
    pd.DataFrame(b).to_csv(pp / "between_strata.csv", index=False)
    w = []
    for v in ("n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "has_github",
              "deprecated", "familia"):
        r = {"variable": v, "poblacion": her_rho(g[v], g["fan_in_external"])}
        for j in range(1, 7):
            x = g[g["tramo"] == j]
            r[f"tramo_{j}"] = her_rho(x[v], x["fan_in_external"])
        w.append(r)
    pd.DataFrame(w).to_csv(pp / "within_strata_spearman.csv", index=False)
    samp = []
    for j in range(1, 7):
        pick = g[g["tramo"] == j].sample(12, random_state=j)
        for o, r in enumerate(pick.itertuples(), start=1):
            samp.append({"tramo": j, "order": o, "name": r.name, "fan_in": r.fan_in,
                         "fan_in_external": r.fan_in_external, "familia": int(r.scope_size >= 2)})
    att = pd.DataFrame(samp)
    sj = partner / "data" / "sample_jtmetrics"
    sj.mkdir(parents=True)
    att.to_csv(sj / "attempts.csv", index=False)
    att.assign(in_sample=1).to_csv(sj / "sample.csv", index=False)
    ext_by = dict(zip(names, ext))
    return {"pw": pw, "ext": ext_by, "solo": dict(zip(names, solo.tolist())),
            "marked": dict(zip(names, (sig["mark_direct"] | sig["mark_propagated"]).tolist())), "sample": att}


def run_v2(root, partner, n_boot=20):
    return subprocess.run([sys.executable, str(PKG / "strata_relations_v2.py"), "--root", str(root),
                           "--entrada-companera", str(partner), "--n-boot", str(n_boot), "--commit-esperado", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestStrataRelationsV2Unit(unittest.TestCase):
    def test_use_group(self):
        self.assertEqual(SR2.use_group(0, True), "externo_A_0")        # used only by its family: no group
        self.assertEqual(SR2.use_group(np.nan, None), "externo_A_0")
        self.assertEqual(SR2.use_group(3, True), "interno")
        self.assertEqual(SR2.use_group(3, np.True_), "interno")
        self.assertEqual(SR2.use_group(3, False), "externo")
        self.assertEqual(SR2.use_group(3, pd.NA), "no_se_sabe")

    def test_reading_only_changes_the_cuts(self):
        r = SR2.reading_v2(V2_EDGES)
        self.assertIn("1, 4, 19, 70, 207 y 502", r)
        self.assertNotIn("1, 4, 13, 50, 164 y 454", r)
        self.assertEqual(r.replace("1, 4, 19, 70, 207 y 502", "1, 4, 13, 50, 164 y 454"), SR.READING)

    def test_compare_descriptives(self):
        hers = pd.DataFrame({"variable": ["x", "x", "g"], "tramo": ["1", "Total", "1"], "n": [3, 5, 3],
                             "media": [1.5, 2.0, np.nan], "q1": [1.0, 1.0, np.nan], "mediana": [1.5, 2, np.nan],
                             "q3": [2.0, 3.0, np.nan], "max": [2, 4, np.nan], "pct_si": [np.nan, np.nan, 50.0]})
        mine = hers.assign(tramo=["1", "Total", "1"])
        r = SR2.compare_descriptives(mine, hers)
        self.assertTrue(r["same_rows"] and r["same_n"] and r["same_empty"])
        self.assertEqual(max(r["by_variable"].values()), 0.0)
        r = SR2.compare_descriptives(mine.assign(media=[1.5, 2.0 + 1e-6, np.nan]), hers)
        self.assertAlmostEqual(r["by_variable"]["x"], 1e-6 / 2, delta=1e-15)
        self.assertEqual(r["by_variable"]["g"], 0.0)
        self.assertFalse(SR2.compare_descriptives(mine.assign(n=[3, 4, 3]), hers)["same_n"])
        self.assertFalse(SR2.compare_descriptives(mine.assign(pct_si=[1.0, np.nan, 50.0]), hers)["same_empty"])
        self.assertFalse(SR2.compare_descriptives(mine.iloc[:2], hers)["same_rows"])

    def test_changes_by_stratum(self):
        leave, down = SR2.changes_by_stratum([1, 1, 2, 2, 3, 3, 3], [0, 1, 1, 2, 0, 2, 3], 3)
        self.assertEqual((leave, down), ([1, 0, 1], [0, 1, 1]))


class TestStrataRelationsV2EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="strata_rel_v2_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        cls.truth = build_v2(cls.root, cls.partner)
        cls.proc_ea = subprocess.run([sys.executable, str(PKG / "external_a_sensitivity.py"), "--root", str(cls.root),
                                      "--entrada-companera", str(cls.partner)],
                                     capture_output=True, text=True, encoding="utf-8", errors="replace")
        cls.proc = run_v2(cls.root, cls.partner)
        cls.out = cls.root / "data" / "strata_relations_v2"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_status_and_checks(self):
        self.assertEqual(self.proc_ea.returncode, 0, self.proc_ea.stdout[-2000:] + self.proc_ea.stderr[-2000:])
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]), [c for c in meta["checks"] if not c["ok"]])
        names = " | ".join(c["check"] for c in meta["checks"])
        for must in ("Reproduce descriptives.csv", "Reproduce within_strata_spearman.csv",
                     "sensibilidad AA.4", "Ningún paquete sube de tramo"):
            self.assertIn(must, names)
        self.assertFalse((self.root / "data" / "strata_relations").exists())     # v1's folder is not written

    def test_02_alignment_equal_oracle(self):
        pw = self.truth["pw"]
        pw = pw[pw["fan_in_external"] > 0]
        ext = np.array([self.truth["ext"][n] for n in pw["name"]])
        interno = (ext >= 1) & np.array([self.truth["solo"][n] is True for n in pw["name"]])
        marked = np.array([self.truth["marked"][n] for n in pw["name"]])
        fam = pw["scope_size"].to_numpy() >= 2
        al = pd.read_csv(self.out / "alineacion.csv")
        for pop, popm in (("G3", ~fam), ("P2", fam), ("G1", np.ones_like(fam))):
            a = popm & (ext >= 1)
            b = a & ~interno
            want = {"base": int(popm.sum()), "a": int(a.sum()), "b": int(b.sum()), "c": int((b & ~marked).sum())}
            self.assertEqual(al[al["poblacion"] == pop].set_index("columna")["paquetes"].to_dict(), want, pop)
        t0 = SR.assign(pw["fan_in_external"].to_numpy(), V2_EDGES)
        t1 = np.where(ext >= 1, SR.assign(ext, V2_EDGES), 0)
        moved = int(((t0 != t1) & (t1 > 0)).sum())
        g1a = al[(al["poblacion"] == "G1") & (al["columna"] == "a")].iloc[0]
        self.assertEqual(int(g1a["cambian_de_tramo"]), moved)
        self.assertEqual(int(g1a["salen"]), int((t1 == 0).sum()))

    def test_03_sample_groups_and_motives(self):
        sa = pd.read_csv(self.out / "muestra_alineacion.csv", keep_default_na=False, dtype={"name": str})
        self.assertEqual(len(sa), 72)
        seen = set()
        for r in sa.itertuples():
            e, s = self.truth["ext"][r.name], self.truth["solo"][r.name]
            te = SR.assign([e], V2_EDGES)[0] if e >= 1 else 0
            grp = "externo_A_0" if e < 1 else ("no_se_sabe" if s is pd.NA else ("interno" if s else "externo"))
            self.assertEqual(r.grupo, grp, r.name)
            self.assertEqual(int(r.tramo_externo_A), te, r.name)
            want = ("(a) externo en A 0" if te == 0 else f"(a) baja al tramo {te}" if te < r.tramo else
                    "(b) interno" if grp == "interno" else "(c) marcado por v1" if self.truth["marked"][r.name] else "")
            self.assertEqual(r.motivo, want, r.name)
            seen.add(grp)
        self.assertGreaterEqual(seen, {"externo", "interno", "externo_A_0"})
        g = pd.read_csv(self.out / "muestra_grupos.csv")
        self.assertEqual(int(g[list(SR2.GROUPS)].to_numpy().sum()), 72)

    def test_04_report(self):
        text = (self.out / "reporte.md").read_text(encoding="utf-8")
        self.assertIn("1, 4, 19, 70, 207 y 502", text)
        self.assertIn("Qué cambia respecto de la versión anterior", text)
        self.assertIn("(b) sin los internos", text)
        for f in ("cajas_por_tramo.png", "rho_dentro_de_tramos.png", "epsilon2_entre_tramos.png"):
            self.assertTrue((self.out / f).exists(), f)
        comp = pd.read_csv(self.out / "composicion.csv")
        self.assertIn("pct_interno", comp.columns)

    def test_05_descriptives_change_is_detected(self):
        bad = self.tmp / "partner_bad"
        shutil.copytree(self.partner, bad)
        f = bad / "data" / "strata_population_profile" / "descriptives.csv"
        d = pd.read_csv(f)
        d.loc[d["variable"] == "n_versions", "mediana"] = d.loc[d["variable"] == "n_versions", "mediana"] + 0.5
        d.to_csv(f, index=False)
        root2 = self.tmp / "root2"
        shutil.copytree(self.root, root2, ignore=shutil.ignore_patterns("strata_relations_v2"))
        p = run_v2(root2, bad, n_boot=5)
        self.assertNotEqual(p.returncode, 0)
        meta = json.loads((root2 / "data" / "strata_relations_v2" / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual([c["check"] for c in meta["checks"] if not c["ok"]],
                         ["Reproduce descriptives.csv (mismas filas, mismos n y celdas vacías, valores)"])


Y1_METRICS_SRC = '''def per_package(raw, files, row):
    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])
    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)
'''


class TestSampleUseAuthorV2Y1(unittest.TestCase):
    """Stage y1 of sample_use_author_v2.py on planted data; the expected values are worked out here."""

    @classmethod
    def setUpClass(cls):
        import sample_use_author as U
        cls.U = U
        cls.tmp = Path(tempfile.mkdtemp(prefix="sample_use_v2_y1_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        root, partner = cls.root, cls.partner
        rng = np.random.default_rng(5)
        pos_names = [f"p{i:02d}" for i in range(40)]
        zero_names = [f"z{i:02d}" for i in range(12)]
        allnames = pos_names + zero_names + ["pbad1", "pbad2", "zbad1"]
        year = {n: (2024 if i % 4 == 0 else 2019) for i, n in enumerate(allnames)}
        solo = {n: (i % 3 == 0) for i, n in enumerate(pos_names)}
        cls.group = {n: ("interno" if solo[n] else "externo") for n in pos_names}
        cls.group["p39"], cls.group["p38"] = "externo_A_0", "no_se_sabe"   # p39: only its family uses it in A
        d = root / "data"
        for sub in ("07_inclusion_packages", "exploration/fanin_explain/x3_familias", "exploration/farms/02_signals",
                    "exploration/farms/03b_osv", "exploration/farms/03c_npm_user", "strata_relations_v2"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        fam_only_zero = {"z00", "z01"}                                         # fan_in > 0, fan_in_external 0
        pd.DataFrame({"name": allnames, "created_year": [year[n] for n in allnames],
                      "fan_in": [5 if n.startswith("p") else (3 if n in fam_only_zero else 0) for n in allnames],
                      "fan_in_external": [5 if n.startswith("p") else 0 for n in allnames],
                      "scope_size": 1}).to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet")
        sv = pd.array([None if n == "p38" else solo[n] for n in pos_names], dtype="boolean")
        pd.DataFrame({"name": pos_names, "f": [2 if n == "p39" else 5 for n in pos_names],
                      "misma_familia": [2 if n == "p39" else 0 for n in pos_names],
                      "solo_familia_o_autor": sv}).to_parquet(
            d / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet")
        pd.DataFrame({"name": allnames, "mark_direct": [n in ("p05", "z03") for n in allnames],
                      "mark_propagated": [n == "p10" for n in allnames]}).to_parquet(
            d / "exploration" / "farms" / "02_signals" / "signals.parquet")
        pd.DataFrame({"name": ["p07", "z05", "pbad2", "zbad1"], "n_mal": 1}).to_parquet(
            d / "exploration" / "farms" / "03b_osv" / "mal.parquet")
        pd.DataFrame({"name": pos_names[:30] + zero_names[:6], "status": "ok", "publisher": "acct"}).to_parquet(
            d / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet")

        def metrics(name, i, tramo, fe):
            kind = i % 3                     # 0: single file, 1: 2+ without imports, 2: 2+ with imports
            n_files = 1 if kind == 0 else 4
            return {"name": name, "tramo": tramo, "fan_in": fe, "fan_in_external": fe, "familia": i % 2,
                    "coverage": 1, "dts_files": i % 2, "min_js_files": 0, "raw_file": f"{name}.json.gz",
                    "n_files": n_files, "loc": 100 + i, "edges_per_file": 0.0 if kind < 2 else 0.5,
                    "coupled_files_pct": 0 if kind < 2 else 50,
                    "instability_mean": np.nan if kind < 2 else round(float(rng.uniform(0.05, 0.95)), 3),
                    "centrality_median": 0.0 if kind < 2 else round(float(rng.uniform(0.1, 0.9)), 3)}

        def attempt(tramo, order, name, fe, status, valid, fam=0, dts=0, n_files=1):
            return {"tramo": tramo, "order": order, "name": name, "fan_in": fe, "fan_in_external": fe, "familia": fam,
                    "status": status, "valid": valid, "in_sample": int(valid), "lines_supported": 100 if valid else 0,
                    "lines_dts": 20 * dts, "lines_min_js": 0, "files_in_tarball": n_files + dts + 2}
        pos_rows = [metrics(n, i, 1 + i // 20, 5) for i, n in enumerate(pos_names)]
        pos_att = [attempt(1 + i // 20, i % 20 + 1 + (2 if i % 20 >= 3 else 0), n, 5, "ok", 1, i % 2, i % 2,
                           pos_rows[i]["n_files"]) for i, n in enumerate(pos_names)]
        pos_att += [attempt(1, 4, "pbad1", 5, "no_files_measured", 0), attempt(1, 5, "pbad2", 5, "low_coverage", 0)]
        zero_rows = [metrics(n, i, 0, 0) for i, n in enumerate(zero_names)]
        zero_att = [attempt(0, i + 1, n, 0, "ok", 1, i % 2, i % 2, zero_rows[i]["n_files"])
                    for i, n in enumerate(zero_names)]
        zero_att.insert(0, attempt(0, 0, "zbad1", 0, "no_code", 0))
        for sub, rows, att in (("sample_jtmetrics", pos_rows, pos_att), ("sample_jtmetrics_zero", zero_rows, zero_att)):
            sd = partner / "data" / sub
            sd.mkdir(parents=True)
            pd.DataFrame(att).to_csv(sd / "attempts.csv", index=False)
            pd.DataFrame([r for r in att if r["in_sample"]]).to_csv(sd / "sample.csv", index=False)
            pd.DataFrame(rows).to_csv(sd / "package_metrics.csv", index=False)
        (partner / "jtmetrics").mkdir(parents=True)
        (partner / "jtmetrics" / "sample_metrics.py").write_text(Y1_METRICS_SRC, encoding="utf-8")
        pd.DataFrame([{"tramo": r["tramo"], "order": r["order"], "name": r["name"], "grupo": cls.group[r["name"]]}
                      for r in pos_att if r["in_sample"]]).to_csv(
            d / "strata_relations_v2" / "muestra_alineacion.csv", index=False)
        # v1's y1 result: the default flags its criteria give on these same metrics
        v1 = d / "strata_sample_use" / "y1_diagnostico"
        v1.mkdir(parents=True)
        for metric, exact, cons, fname in (("instability_mean", 0.5, "any", "inestabilidad.csv"),
                                           ("centrality_median", 0.0, "zero", "centralidad.csv")):
            rows = []
            for label, mr in ((U.POSITIVE, pos_rows), (U.ZERO, zero_rows)):
                m = pd.DataFrame(mr)
                m["tipo"] = [U.package_type(a, b) for a, b in zip(m["n_files"], m["edges_per_file"])]
                for ptype in U.TYPES:
                    flag, why = U.default_flag(ptype, U.distribution(m.loc[m["tipo"] == ptype, metric], exact), exact,
                                               cons)
                    rows.append({"muestra": label, "tipo": ptype, "valor_por_defecto": flag, "motivo": why})
            pd.DataFrame(rows).to_csv(v1 / fname, index=False)
        cls.pos_rows, cls.pos_att, cls.zero_att = pos_rows, pos_att, zero_att
        cls.proc = cls.run_y1(root, partner)
        cls.out = root / "data" / "strata_sample_use_v2" / "y1_diagnostico"

    @staticmethod
    def run_y1(root, partner):
        return subprocess.run([sys.executable, str(PKG / "sample_use_author_v2.py"), "--etapa", "y1", "--root", str(root),
                               "--entrada-companera", str(partner), "--commit-esperado", "-"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_status_and_checks(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertTrue(all(c["ok"] for c in meta["checks"]), [c for c in meta["checks"] if not c["ok"]])
        c = meta["counts"]
        self.assertEqual(c["cuentas"], {self.U.POSITIVE: [30, 40], self.U.ZERO: [6, 12]})
        self.assertTrue(c["criterio_igual_que_v1"])
        zero_check = [x for x in meta["checks"] if x["check"].startswith("Sin Fan-In")][0]
        self.assertIn("2 con fan_in > 0", zero_check["detail"])
        self.assertFalse((self.root / "data" / "strata_sample_use" / "y1_diagnostico" / "diagnostico.md").exists())

    def test_02_groups_and_composition(self):
        c = pd.read_csv(self.out / "composicion.csv")
        pos = c[c["muestra"] == self.U.POSITIVE]
        for g in ("interno", "externo", "externo_A_0", "no_se_sabe"):
            want = sum(1 for gg in self.group.values() if gg == g)
            self.assertEqual(int(pos.loc[pos["grupo"] == g, "paquetes"].sum()), want, g)
        self.assertEqual(int(pos["marcados_v1"].sum()), 2)
        z = c[c["muestra"] == self.U.ZERO]
        self.assertEqual((int(z["paquetes"].sum()), int(z["mal_id"].sum()), int(z["marcados_v1"].sum())), (12, 1, 1))

    def test_03_dts_attempts_and_report(self):
        dts = pd.read_csv(self.out / "dts_tarball.csv")
        allpos = dts[(dts["muestra"] == self.U.POSITIVE) & (dts["tramo"].astype(str) == "todos")].iloc[0]
        smp = [r for r in self.pos_att if r["in_sample"]]
        want = sum(r["dts_files"] for r in self.pos_rows) / sum(r["files_in_tarball"] for r in smp)
        self.assertAlmostEqual(allpos["parte_archivos_tarball_agregada"], want)
        at = pd.read_csv(self.out / "intentos.csv")
        t1 = at[(at["muestra"] == self.U.POSITIVE) & (at["tramo"] == 1)].iloc[0]
        self.assertEqual((t1["invalidos"], t1["invalidos_consumidos"], t1["motivo_no_files_measured"]), (2, 2, 1))
        rep = (self.out / "diagnostico.md").read_text(encoding="utf-8")
        for must in ("no medidos", "medido al menos un archivo", "Da lo mismo que en la versión anterior",
                     "fuera de la familia"):
            self.assertIn(must, rep)

    def test_04_different_defaults_are_reported(self):
        root2 = self.tmp / "root_diff"
        shutil.copytree(self.root, root2, ignore=shutil.ignore_patterns("strata_sample_use_v2"))
        f = root2 / "data" / "strata_sample_use" / "y1_diagnostico" / "centralidad.csv"
        c = pd.read_csv(f, keep_default_na=False)
        flagged = c["valor_por_defecto"].astype(str) == "True"
        self.assertTrue(flagged.any())
        c.loc[flagged, "valor_por_defecto"] = False
        c.loc[flagged, "motivo"] = ""
        c.to_csv(f, index=False)
        p = self.run_y1(root2, self.partner)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr[-2000:])
        out = root2 / "data" / "strata_sample_use_v2" / "y1_diagnostico"
        meta = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertIs(meta["counts"]["criterio_igual_que_v1"], False)
        self.assertIn("Da distinto que en la versión anterior", (out / "diagnostico.md").read_text(encoding="utf-8"))


def brute_delta(x, y):
    return sum((xi > yj) - (xi < yj) for xi in x for yj in y) / (len(x) * len(y))


Y2_CODE = {"interno": "i", "externo": "e", "externo_A_0": "x", "no_se_sabe": "n"}


def build_y2(root, partner):
    """Two strata of 130 (60 internal, 60 external, 5 with external in A = 0, 5 unknown) and a zero sample of 60.
    Planted: internal packages have more lines of code in every stratum; n_files depends on the account; the largest
    account (acctA, 15 packages of stratum 1 and 4 of the zero sample) is x3's cuenta A. Returns the truth."""
    import sample_use_author as U
    d = root / "data"
    for sub in ("07_inclusion_packages", "exploration/fanin_explain/x3_familias", "exploration/farms/02_signals",
                "exploration/farms/03b_osv", "exploration/farms/03c_npm_user", "strata_relations_v2"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    pattern = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    rows, att, zrows, zatt, acc, group, year, fam_only = [], [], [], [], [], {}, {}, set()

    def metric_row(name, tramo, j, n_files, fam, loc):
        edges = 0.5 if j % 2 == 0 else 0.0
        return {"name": name, "tramo": tramo, "fan_in": 5 if tramo else 0, "fan_in_external": 5 if tramo else 0,
                "familia": fam, "coverage": 1, "dts_files": j % 3, "min_js_files": 0, "raw_file": f"x{j}.json.gz",
                "n_files": n_files, "loc": loc, "n_functions": 5, "edges_per_file": edges,
                "coupled_files_pct": 10 * (j % 10), "cyclic_files_pct": 0,
                "instability_mean": pattern[j % 10] + 0.05 if edges > 0 else np.nan,
                "centrality_median": 0.0 if edges == 0 else pattern[j % 10]}

    def attempt_row(m, order, status="ok", valid=1):
        j = int(m["raw_file"][1:-8])
        return {"tramo": m["tramo"], "order": order, "name": m["name"], "fan_in": m["fan_in"],
                "fan_in_external": m["fan_in_external"], "familia": m["familia"], "status": status, "valid": valid,
                "in_sample": valid, "lines_supported": 100, "lines_dts": 10 * (j % 3), "lines_min_js": 0,
                "files_in_tarball": m["n_files"] + j % 3 + 1}
    for t in (1, 2):
        for k in range(130):
            grp = "interno" if k < 60 else "externo" if k < 120 else "externo_A_0" if k < 125 else "no_se_sabe"
            j = k % 60
            fam = int(t == 2 and grp == "externo" and j < 20)
            name = (f"@sc{j // 4}/" if fam else "") + f"t{t}{Y2_CODE[grp]}{k:03d}"
            account = "acctA" if (t == 1 and k < 15) else f"acc{t}{k // 3:03d}"
            aid = 99 if account == "acctA" else int(account[3:])
            m = metric_row(name, t, j, 2 + (aid % 7) * 3, fam, (300 if grp == "interno" else 100) + j)
            rows.append(m)
            att.append(attempt_row(m, k + 1))
            acc.append((name, account))
            group[name], year[name] = grp, (2024 if k % 5 == 0 else 2019)
    bad = [("t1bad0", 1, 2024, "low_coverage"), ("t1bad1", 1, 2019, "no_code"), ("t2bad0", 2, 2024, "no_files_measured")]
    for i, (name, t, y, status) in enumerate(bad):
        att.append({**attempt_row(metric_row(name, t, 0, 2, 0, 50), 200 + i, status, 0)})
        year[name] = y
    for j in range(60):
        name = f"z{j:02d}"
        m = metric_row(name, 0, j, 2 + (j % 7) * 3, int(j < 5), 300 + j)
        zrows.append(m)
        zatt.append(attempt_row(m, j + 1))
        acc.append((name, "acctA" if j < 4 else f"zacc{j // 2:02d}"))
        year[name] = 2019
        if j < 5:
            fam_only.add(name)
    pos_names, zero_names = [r["name"] for r in rows], [r["name"] for r in zrows]
    allnames = pos_names + [b[0] for b in bad] + zero_names
    pd.DataFrame({"name": allnames, "created_year": [year[n] for n in allnames],
                  "fan_in": [0 if n.startswith("z") and n not in fam_only else 3 if n in fam_only else 5 for n in allnames],
                  "fan_in_external": [0 if n.startswith("z") else 5 for n in allnames], "scope_size": 1}).to_parquet(
        d / "07_inclusion_packages" / "population_with_families.parquet")
    solo = pd.array([None if group[n] == "no_se_sabe" else group[n] == "interno" for n in pos_names], dtype="boolean")
    pd.DataFrame({"name": pos_names, "f": [2 if group[n] == "externo_A_0" else 5 for n in pos_names],
                  "misma_familia": [2 if group[n] == "externo_A_0" else 0 for n in pos_names],
                  "solo_familia_o_autor": solo}).to_parquet(
        d / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet")
    pd.DataFrame({"name": allnames, "mark_direct": False, "mark_propagated": False}).to_parquet(
        d / "exploration" / "farms" / "02_signals" / "signals.parquet")
    pd.DataFrame({"name": ["z00"], "n_mal": [1]}).to_parquet(d / "exploration" / "farms" / "03b_osv" / "mal.parquet")
    acc = [(a, b) for a, b in acc if a != "t2e119"]                    # one package without an observed account
    pd.DataFrame({"name": [a for a, _ in acc], "status": "ok", "publisher": [b for _, b in acc]}).to_parquet(
        d / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet")
    pd.DataFrame({"cuenta": ["cuenta A"], "publisher": ["acctA"]}).to_csv(
        d / "exploration" / "fanin_explain" / "cuentas_internas.csv", index=False)
    pd.DataFrame([{"tramo": r["tramo"], "order": r["order"], "name": r["name"], "grupo": group[r["name"]]}
                  for r in att if r["valid"]]).to_csv(d / "strata_relations_v2" / "muestra_alineacion.csv", index=False)
    for sub, r, a in (("sample_jtmetrics", rows, att), ("sample_jtmetrics_zero", zrows, zatt)):
        p = partner / "data" / sub
        p.mkdir(parents=True)
        pd.DataFrame(r).to_csv(p / "package_metrics.csv", index=False)
        pd.DataFrame(a).to_csv(p / "attempts.csv", index=False)
        pd.DataFrame([x for x in a if x["valid"]]).to_csv(p / "sample.csv", index=False)
    pd.DataFrame({"tramo": [1, 2], "N_h": [1300, 650], "n_h": [130, 130], "e_h": 0.05}).to_csv(
        partner / "data" / "sample_jtmetrics" / "allocation.csv", index=False)
    sd = partner / "data" / "strata_definition"
    sd.mkdir(parents=True)
    pd.DataFrame({"configuracion": CONFIG, "tramo": [1, 2], "fan_in": ["1 a 9", "10 o más"], "desde": [1, 10],
                  "n": [1300, 650]}).to_csv(sd / "strata.csv", index=False)
    (partner / "jtmetrics").mkdir(parents=True)
    (partner / "jtmetrics" / "sample_metrics.py").write_text(Y1_METRICS_SRC, encoding="utf-8")
    # v1: its frozen text and its y1 default flags on these same metrics
    v1 = d / "strata_sample_use" / "y1_diagnostico"
    v1.mkdir(parents=True)
    (d / "strata_sample_use" / "lecturas_fijadas.sha256").write_text(
        __import__("hashlib").sha256(U.READING.encode("utf-8")).hexdigest() + "\n", encoding="utf-8")
    for metric, exact, cons, fname in (("instability_mean", 0.5, "any", "inestabilidad.csv"),
                                       ("centrality_median", 0.0, "zero", "centralidad.csv")):
        out = []
        for label, mr in ((U.POSITIVE, rows), (U.ZERO, zrows)):
            m = pd.DataFrame(mr)
            m["tipo"] = [U.package_type(a, b) for a, b in zip(m["n_files"], m["edges_per_file"])]
            for ptype in U.TYPES:
                flag, why = U.default_flag(ptype, U.distribution(m.loc[m["tipo"] == ptype, metric], exact), exact, cons)
                out.append({"muestra": label, "tipo": ptype, "valor_por_defecto": flag, "motivo": why})
        pd.DataFrame(out).to_csv(v1 / fname, index=False)
    facts = {"descartados_2024": "66,7%", "aceptados_2024": "20,0%", "tramo1_interno": 60, "tramo1_externo": 60,
             "sin_fanin_solo_familia": 5, "cortes": [1, 10]}
    return pd.DataFrame(rows), pd.DataFrame(zrows), group, facts


def run_v2_stage(root, partner, stage, facts=None):
    cmd = [sys.executable, str(PKG / "sample_use_author_v2.py"), "--etapa", stage, "--root", str(root),
           "--entrada-companera", str(partner), "--commit-esperado", "-"]
    if facts is not None:
        cmd += ["--cifras-prueba", json.dumps(facts)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestSampleUseAuthorV2Y2(unittest.TestCase):
    """Stages congelar and y2 of sample_use_author_v2.py on planted data, against brute-force oracles."""

    @classmethod
    def setUpClass(cls):
        import sample_use_author_v2 as V
        cls.V = V
        cls.tmp = Path(tempfile.mkdtemp(prefix="sample_use_v2_y2_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        cls.pos, cls.zer, cls.group, cls.facts = build_y2(cls.root, cls.partner)
        cls.y1 = run_v2_stage(cls.root, cls.partner, "y1")
        cls.before_freeze = run_v2_stage(cls.root, cls.partner, "y2", cls.facts)
        cls.freeze_real_figures = run_v2_stage(cls.root, cls.partner, "congelar")      # FACTS of the real data
        cls.frozen_after_bad = cls.V.readings_path(cls.root).exists()
        cls.freeze = run_v2_stage(cls.root, cls.partner, "congelar", cls.facts)
        cls.proc = run_v2_stage(cls.root, cls.partner, "y2", cls.facts)
        cls.out = cls.root / "data" / "strata_sample_use_v2"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def groups_of(self, d):
        return d["name"].map(self.group)

    def test_01_stages_and_checks(self):
        self.assertEqual(self.y1.returncode, 0, self.y1.stdout[-2000:] + self.y1.stderr[-2000:])
        self.assertNotEqual(self.before_freeze.returncode, 0)
        self.assertNotEqual(self.freeze_real_figures.returncode, 0)
        self.assertIn("No se congela", self.freeze_real_figures.stderr)
        self.assertFalse(self.frozen_after_bad)
        self.assertEqual(self.freeze.returncode, 0, self.freeze.stderr[-2000:])
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-3000:] + self.proc.stderr[-3000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]), [c for c in meta["checks"] if not c["ok"]])
        self.assertEqual(meta["counts"]["cuenta_a"], {self.V.POSITIVE: 15, self.V.ZERO: 4})
        self.assertEqual(meta["counts"]["cuenta_a_por_tramo"], {"1": 15})

    def test_02_frozen_text(self):
        text = self.V.readings_path(self.root).read_text(encoding="utf-8")
        self.assertEqual(text, self.V.reading_text(self.facts))
        sha = self.V.readings_path(self.root).with_suffix(".sha256").read_text(encoding="utf-8").strip()
        self.assertEqual(sha, __import__("hashlib").sha256(text.encode("utf-8")).hexdigest())
        for must in ("60 internos y 60 externos", "66,7%", "20,0%", "(1 y 10)", "`fan_in_external` = 0",
                     "sin el uso por la familia", "Sale la robustez de `loc` y `n_files` sin los `.d.ts`"):
            self.assertIn(must, text)
        for gone in ("47,6%", "Fan-In 0 en el registro (commit 3e35e2c)", "`loc` − `lines_dts`"):
            self.assertNotIn(gone, text)

    def test_03_planted_loc_and_oracles(self):
        w = pd.read_csv(self.out / "dentro_tramos.csv")
        p = w[w["variante"] == "principal"].set_index("metrica")
        self.assertEqual(p.loc["loc", "lectura"], "difiere dentro de los tramos")
        self.assertEqual(p.loc["loc", "sentido"], "más")
        self.assertAlmostEqual(p.loc["loc", "delta_n"], 1.0)
        for variant, drop_a in (("principal", False), ("sin la cuenta A", True)):
            row = w[(w["variante"] == variant) & (w["metrica"] == "n_files")].iloc[0]
            ds, ns = [], []
            for t in (1, 2):
                g = self.pos[(self.pos["tramo"] == t)]
                if drop_a:                                             # acctA: t1i000 to t1i014
                    g = g[~g["name"].isin({f"t1i{k:03d}" for k in range(15)})]
                gg = self.groups_of(g)
                i, e = g.loc[gg == "interno", "n_files"].tolist(), g.loc[gg == "externo", "n_files"].tolist()
                ds.append(brute_delta(i, e))
                ns.append(len(i) + len(e))
            self.assertAlmostEqual(row["delta_n"], sum(a * b for a, b in zip(ds, ns)) / sum(ns), places=12, msg=variant)
        icc = pd.read_csv(self.out / "icc.csv")
        self.assertTrue(bool(icc[icc["agrupacion"] == "cuenta"].set_index("metrica").loc["n_files", "se_agrupa"]))

    def test_04_l0_groups_and_tarball(self):
        l0 = pd.read_csv(self.out / "sin_fanin_tramo1.csv")
        lp = l0[l0["variante"] == "principal"].set_index("metrica")
        t1 = self.pos[self.pos["tramo"] == 1]
        want = brute_delta(self.zer["loc"].tolist(), t1.loc[self.groups_of(t1) == "interno", "loc"].tolist())
        self.assertAlmostEqual(lp.loc["loc", "delta_interno"], want, places=12)
        self.assertEqual(lp.loc["loc", "mas_cerca"], "interno")
        rob = pd.read_csv(self.out / "robustez.csv")
        self.assertEqual(set(zip(rob["lectura"], rob["variante"])),
                         {("L-U", "cuentas con igual peso"), ("L-U", "solo sin familia"), ("L-0", "solo sin familia")})
        self.assertFalse(any(".d.ts" in v for v in pd.read_csv(self.out / "dentro_tramos.csv")["variante"]))
        g = pd.read_csv(self.out / "grupos.csv")
        self.assertEqual(int(g[(g["grupo"] == "externo en A = 0 (dato)") & (g["metrica"] == "loc")]["paquetes"].iloc[0]), 10)
        dts = pd.read_csv(self.out / "dts_grupos.csv").set_index("grupo")
        att = pd.read_csv(self.partner / "data" / "sample_jtmetrics" / "sample.csv")
        inter = self.pos[self.groups_of(self.pos) == "interno"]
        files = att.set_index("name").loc[inter["name"], "files_in_tarball"].sum()
        self.assertAlmostEqual(dts.loc["interno", "parte_archivos_tarball_agregada"], inter["dts_files"].sum() / files)
        ca = pd.read_csv(self.out / "cuenta_a_por_tramo.csv").set_index("tramo")
        self.assertEqual((int(ca.loc[1, "cuenta_a"]), int(ca.loc[2, "cuenta_a"]), int(ca.loc[1, "cuenta_a_interno"])),
                         (15, 0, 15))

    def test_05_report(self):
        rep = (self.out / "reporte.md").read_text(encoding="utf-8")
        for must in ("paquetes con código", "nuevo significado", "66,7%", "Sin la cuenta A", "Lectura final (ajuste 1)"):
            self.assertIn(must, rep)
        self.assertNotIn("acctA", rep)
        self.assertTrue((self.out / "y2_dentro_tramos.png").exists() and (self.out / "y2_sin_fanin.png").exists())
        self.assertFalse((self.root / "data" / "strata_sample_use" / "reporte.md").exists())

    def test_06_refuses_when_readings_or_figures_change(self):
        root2 = self.tmp / "root_changed"
        shutil.copytree(self.root, root2)
        p = root2 / "data" / "strata_sample_use_v2" / "lecturas_fijadas.md"
        p.write_text(p.read_text(encoding="utf-8") + "\nuna línea más", encoding="utf-8")
        self.assertNotEqual(run_v2_stage(root2, self.partner, "y2", self.facts).returncode, 0)
        self.assertNotEqual(run_v2_stage(self.root, self.partner, "y2").returncode, 0)   # text quotes other figures


EMAIL = "secret.person@example.org"
V2_MANIFESTS ={"/p2/2.0.0": "acc2", "/p3/3.0.0": "acc3", "/@sc/p4/4.0.0": "acc4", "/z2/2.0.1": "acc5"}


class V2Stub(BaseHTTPRequestHandler):
    hits = {}

    def do_GET(self):  # noqa: N802
        path = unquote(self.path)
        V2Stub.hits[path] = V2Stub.hits.get(path, 0) + 1
        if path == "/z2/2.0.1" and V2Stub.hits[path] == 1:
            self.send_response(429)
            self.send_header("Retry-After", "0")
            self.end_headers()
            return
        if path in V2_MANIFESTS:
            body = json.dumps({"_npmUser": {"name": V2_MANIFESTS[path], "email": EMAIL},
                               "maintainers": [{"name": "m1", "email": EMAIL}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, *a):
        pass


class TestSampleV2NpmUser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="v2_npm_user_"))
        root, partner = cls.tmp / "root", cls.tmp / "partner"
        vers = {"p1": "1.0.0", "p2": "2.0.0", "p3": "3.0.0", "@sc/p4": "4.0.0", "z1": "1.0.1", "z2": "2.0.1",
                "z3": "3.0.1"}
        d = root / "data"
        (d / "07_inclusion_packages").mkdir(parents=True)
        pd.DataFrame({"name": list(vers),
                      "tarball": [f"https://registry.npmjs.org/{n}/-/{n.split('/')[-1]}-{v}.tgz"
                                  for n, v in vers.items()]}).to_parquet(
            d / "07_inclusion_packages" / "population_with_families.parquet", index=False)
        for rel, frame in (
                (("exploration", "farms", "03c_npm_user"),
                 {"name": ["p1", "p2"], "status": ["ok", "not_found"], "publisher": ["acc1", None],
                  "version": ["1.0.0", "2.0.0"]}),
                (("exploration", "farms", "g1_extension", "2c_npm_user"),
                 {"name": ["other"], "status": ["ok"], "publisher": ["x"], "version": ["9"]}),
                (("strata_sample_use", "npm_user_zero"),
                 {"name": ["z1"], "status": ["ok"], "publisher": ["accz"], "version": ["1.0.1"]})):
            folder = d.joinpath(*rel)
            folder.mkdir(parents=True)
            pd.DataFrame(frame).to_parquet(folder / "npm_user.parquet", index=False)
        for sub, tramo, names in (("sample_jtmetrics", 1, ["p1", "p2", "p3", "@sc/p4"]),
                                  ("sample_jtmetrics_zero", 0, ["z1", "z2", "z3"])):
            sd = partner / "data" / sub
            sd.mkdir(parents=True)
            s = pd.DataFrame({"tramo": tramo, "order": range(1, len(names) + 1), "name": names, "in_sample": 1})
            s.to_csv(sd / "sample.csv", index=False)
            s.to_csv(sd / "attempts.csv", index=False)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), V2Stub)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.proc = subprocess.run([sys.executable, str(PKG / "sample_v2_npm_user.py"), "--root", str(root),
                                   "--entrada-companera", str(partner), "--registry", url, "--workers", "2"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        cls.out = root / "data" / "strata_sample_use_v2" / "npm_user_v2"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_rows_and_counts(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertTrue(all(c["ok"] for c in meta["checks"]), meta["checks"])
        r = pd.read_parquet(self.out / "npm_user.parquet").set_index("name")
        self.assertEqual(sorted(r.index), ["@sc/p4", "p2", "p3", "z2", "z3"])
        self.assertEqual(r.loc["p2", "group"], "reintento")
        self.assertEqual(r["status"].to_dict(), {"@sc/p4": "ok", "p2": "ok", "p3": "ok", "z2": "ok", "z3": "not_found"})
        self.assertEqual(r.loc["z2", "attempts"], 2)
        self.assertEqual(set(r.loc[["z2", "z3"], "muestra"]), {"sin_fan_in"})
        c = meta["counts"]
        self.assertEqual(c["positiva"], {"muestra": 4, "con_cuenta_antes": 1, "por_bajar": 3, "reintento": 1,
                                         "con_cuenta_despues": 4})
        self.assertEqual(c["sin_fan_in"], {"muestra": 3, "con_cuenta_antes": 1, "por_bajar": 2, "reintento": 0,
                                           "con_cuenta_despues": 2})

    def test_no_email_stored(self):
        for f in self.out.iterdir():
            self.assertNotIn(EMAIL.encode(), f.read_bytes(), f.name)


# ── compare_v1_v2 (AA.7) ────────────────────────────────────────────────
import compare_v1_v2 as CMP  # noqa: E402


def _w(path, rows, cols=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=cols).to_csv(path, index=False, encoding="utf-8")


def _j(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


C2_HEAD = ["tramo", "muestra", "con_cuenta", "sin_cuenta", "cuentas", "cuentas_con_2_o_mas",
           "paquetes_en_esas_cuentas", "max_paquetes_por_cuenta", "cuentas_en_mas_de_un_tramo"]
EXT_HEAD = ["tramo", "n", "externo_A_0", "bajan", "suben", "iguales"]
ZERO_TEXT = "los paquetes sin Fan-In y con código "


def build_compare(root):
    """Two small versions (3 strata each) with planted sames and changes; returns nothing, the
    expected rows are written out in TestCompareV1V2."""
    (root / "data" / "07_inclusion_packages").mkdir(parents=True)
    fx = root / "data" / "exploration" / "fanin_explain"
    spec = {
        "v1": dict(sr="strata_relations", sua="strata_sample_use", c2dir=fx / "x5_autor_confirmacion",
                   edges=[1, 3, 10], g1=[50, 30, 20], g3a=[20, 10, 5],
                   alin=[["G3", "base", 40, "", "", "", ""], ["G3", "a", 35, 5, 0, 2, 0], ["G3", "b", 20, 15, 0, 0, 0],
                         ["G1", "base", 100, "", "", "", ""], ["G1", "a", 90, 10, 0, 4, 0],
                         ["P2", "c_sin_b", 50, 1, 0, 0, 0]],
                   muestra=[[1, "a1", "(a) Fan-In limpio 0"], [1, "a2", ""], [2, "a3", "(a) baja al tramo 1"],
                            [2, "a4", ""], [3, "a5", ""], [3, "nan", ""]],
                   entre=[["G3", "a", "n_maintainers", "Mantenedores", "sube con el tramo", "menos que Versiones", "x", 0.01],
                          ["G3", "a", "n_versions", "Versiones", "sube con el tramo", "", "x", 0.02],
                          ["G1", "c_sin_b", "n_versions", "Versiones", "sin tendencia", "", "x", 0.03]],
                   dentro=[["G3", "a", "Fan-In", "n_versions", "Versiones", "se mantiene dentro de los tramos", 0.1],
                           ["G3", "b", "Fan-Out", "age_years", "Edad (años)", "depende del peso de los tramos", -0.05]],
                   la=[["G3", "base", "a", False], ["G3", "a", "b", True]],
                   counts={"lu": {"principal": ["no se asocia", 2], "sin la cuenta A": ["no se asocia", 2],
                                  "final": "no se asocia"},
                           "lk": {"principal": ["la estructura interna se agrupa por cuenta", 5],
                                  "sin la cuenta A": ["la estructura interna se agrupa por cuenta", 5],
                                  "final": "la estructura interna se agrupa por cuenta"},
                           "ls": {"principal": ["no se agrupa", 0], "sin la cuenta A": ["no se agrupa", 1],
                                  "final": "no se agrupa"},
                           "l0": {"principal": ["se parecen más a los usados por otros", 1],
                                  "sin la cuenta A": ["se parecen más a los usados por otros", 2],
                                  "final": "se parecen más a los usados por otros"},
                           "cuenta_a": {"Fan-In > 0": 2, "sin Fan-In": 1}},
                   robust=[["L-U", "solo sin familia", "no se asocia", 0, "se sostiene"],
                           ["L-0", "loc y n_files sin .d.ts", "se parecen más a los usados por otros", 1, "se sostiene"]],
                   lu1=[["principal", "loc", "no difiere", 0.03], ["principal", "n_files", "difiere dentro de los tramos", 0.15],
                        ["loc y n_files sin .d.ts", "loc_sin_dts", "no difiere", 0.0]],
                   icc=[["cuenta", "loc", 0.4, True], ["cuenta, sin la cuenta A", "loc", 0.45, True],
                        ["scope", "loc", 0.2, False]],
                   l0m=[["principal", "loc", "externo", -0.14, 0.02]],
                   pos=[("a1", 1, True), ("a2", 1, False), ("a3", 2, False), ("a4", 2, False), ("a5", 3, True),
                        ("nan", 3, False)],
                   zero=[("z1", True), ("z2", False), ("z3", False)],
                   y1_cov={"Fan-In > 0": [5, 6], "sin Fan-In y con código": [3, 3]},
                   y1_comp=[["Fan-In > 0", 1, "interno", 0, 1], ["Fan-In > 0", 1, "fanin_limpio_0", 0, 1],
                            ["Fan-In > 0", 2, "externo", 0, 2], ["Fan-In > 0", 3, "externo", 1, 2],
                            ["sin Fan-In y con código", 1, "sin_fanin", 0, 3]],
                   c2=[[1, 2, 2, 0, 2, 0, 0, 1, ""], [2, 2, 1, 1, 1, 1, 1, 1, ""], [3, 2, 2, 0, 1, 1, 2, 2, ""],
                       ["muestra entera", 6, 5, 1, 4, 1, 2, 2, 1]]),
        "v2": dict(sr="strata_relations_v2", sua="strata_sample_use_v2", c2dir=fx / "x5_autor_confirmacion_v2",
                   edges=[1, 4, 12], g1=[40, 25, 15], g3a=[18, 12, 5],
                   alin=[["G3", "base", 40, "", "", "", ""], ["G3", "a", 35, 5, 0, 3, 0], ["G3", "b", 20, 15, 0, 0, 0],
                         ["G1", "base", 80, "", "", "", ""], ["G1", "a", 70, 6, 0, 4, 0]],
                   muestra=[[1, "a1", "(a) externo en A 0"], [1, "b1", ""], [2, "a2", "(a) baja al tramo 1"],
                            [2, "b2", "(b) interno"], [3, "b3", ""], [3, "b4", "(a) baja al tramo 2"]],
                   entre=[["G3", "a", "n_maintainers", "Mantenedores", "sube con el tramo", "igual que Versiones", "x", 0.015],
                          ["G3", "a", "n_versions", "Versiones", "sube con el tramo", "", "x", 0.025],
                          ["P2", "b", "n_versions", "Versiones", "sin tendencia", "", "x", 0.01]],
                   dentro=[["G3", "a", "Fan-In", "n_versions", "Versiones", "depende del peso de los tramos", 0.08],
                           ["G3", "b", "Fan-Out", "age_years", "Edad (años)", "depende del peso de los tramos", -0.04]],
                   la=[["G3", "base", "a", True], ["G3", "a", "b", True]],
                   counts={"lu": {"principal": ["no se asocia", 0], "sin la cuenta A": ["no se asocia", 0],
                                  "final": "no se asocia"},
                           "lk": {"principal": ["mixto", 3],
                                  "sin la cuenta A": ["la estructura interna se agrupa por cuenta", 5],
                                  "final": "depende de la cuenta A"},
                           "ls": {"principal": ["no se agrupa", 0], "sin la cuenta A": ["no se agrupa", 1],
                                  "final": "no se agrupa"},
                           "l0": {"principal": [ZERO_TEXT + "se parecen más a los usados por otros", 1],
                                  "sin la cuenta A": [ZERO_TEXT + "se parecen más a los de uso solo interno", 4],
                                  "final": ZERO_TEXT + "se parecen más a los usados por otros"},
                           "cuenta_a": {"Fan-In > 0": 3, "sin Fan-In y con código": 0},
                           "cuentas": {"Fan-In > 0": [6, 6], "sin Fan-In y con código": [2, 2]}},
                   robust=[["L-U", "solo sin familia", "no se asocia", 0, "se sostiene"],
                           ["L-U", "cuentas con igual peso", "no se asocia", 0, "se sostiene"]],
                   lu1=[["principal", "loc", "no difiere", -0.01], ["principal", "n_files", "no difiere", 0.02]],
                   icc=[["cuenta", "loc", 0.42, True], ["cuenta, sin la cuenta A", "loc", 0.45, True],
                        ["scope", "loc", 0.35, True]],
                   l0m=[["principal", "loc", "interno", -0.01, -0.06]],
                   pos=[("a1", 1, True), ("b1", 1, False), ("a2", 2, False), ("b2", 2, True), ("b3", 3, True),
                        ("b4", 3, False)],
                   zero=[("z1", False), ("z4", False)],
                   y1_cov={"Fan-In > 0": [5, 6], "sin Fan-In y con código": [1, 2]},
                   y1_comp=[["Fan-In > 0", 1, "interno", 0, 1], ["Fan-In > 0", 1, "externo_A_0", 0, 1],
                            ["Fan-In > 0", 2, "externo", 0, 1], ["Fan-In > 0", 2, "interno", 1, 1],
                            ["Fan-In > 0", 3, "externo", 0, 2], ["sin Fan-In y con código", 1, "sin_fanin", 0, 2]],
                   c2=[[1, 2, 2, 0, 2, 0, 0, 1, ""], [2, 2, 2, 0, 1, 1, 2, 2, ""], [3, 2, 2, 0, 2, 0, 0, 1, ""],
                       ["muestra entera", 6, 6, 0, 4, 1, 2, 2, 0]]),
    }
    for v, s in spec.items():
        sr, sua = root / "data" / s["sr"], root / "data" / s["sua"]
        _j(sr / "run_metadata.json", {"status": "ok", "params": {"edges": s["edges"]}})
        _w(sr / "composicion.csv", [["G1", "base", t + 1, n] for t, n in enumerate(s["g1"])] +
           [["G3", "a", t + 1, n] for t, n in enumerate(s["g3a"])], ["poblacion", "columna", "tramo", "paquetes"])
        _w(sr / "alineacion.csv", s["alin"], ["poblacion", "columna", "paquetes", "salen", "entran", "cambian_de_tramo",
                                             "suben"])
        _w(sr / "muestra_alineacion.csv", s["muestra"], ["tramo", "name", "motivo"])
        _w(sr / "entre_tramos.csv", s["entre"], ["poblacion", "columna", "variable", "etiqueta", "lectura_LC",
                                                 "LB_n_versions", "LB_fan_in_dev", "eps2"])
        _w(sr / "lecturas_dentro.csv", s["dentro"], ["poblacion", "columna", "eje", "variable", "etiqueta", "LD",
                                                     "rho_combinado_n"])
        _w(sr / "lectura_alineacion.csv", s["la"], ["poblacion", "de", "a", "importa"])
        _j(sua / "run_metadata.json", {"status": "ok", "counts": s["counts"]})
        _w(sua / "robustez.csv", s["robust"], ["lectura", "variante", "global", "difieren", "frente_a_la_principal"])
        _w(sua / "dentro_tramos.csv", s["lu1"], ["variante", "metrica", "lectura", "delta_n"])
        _w(sua / "icc.csv", s["icc"], ["agrupacion", "metrica", "icc", "se_agrupa"])
        _w(sua / "sin_fanin_tramo1.csv", s["l0m"], ["variante", "metrica", "mas_cerca", "delta_interno",
                                                    "delta_externo"])
        pk = pd.DataFrame([(n, "Fan-In > 0", t, a) for n, t, a in s["pos"]] +
                          [(n, "sin Fan-In y con código", 1, a) for n, a in s["zero"]],
                          columns=["name", "muestra", "tramo", "es_cuenta_a"])
        pk.to_parquet(sua / "paquetes.parquet", index=False)
        _j(sua / "y1_diagnostico" / "run_metadata.json", {"status": "ok", "counts": {"cuentas": s["y1_cov"]}})
        _w(sua / "y1_diagnostico" / "composicion.csv", s["y1_comp"], ["muestra", "tramo", "grupo", "familia", "paquetes"])
        _w(s["c2dir"] / "c2_muestra_cuentas.csv", s["c2"], C2_HEAD)
    v2 = spec["v2"]
    _w(v2["c2dir"] / "c2_muestra_cuentas_con_descargas.csv",
       v2["c2"][:-1] + [["muestra entera", 6, 6, 0, 5, 1, 2, 2, 0]], C2_HEAD)
    ext = root / "data" / "strata_external_a"
    _w(ext / "poblacion.csv", [[1, 40, 6, 0, 0, 34], [2, 25, 0, 2, 0, 23], [3, 15, 0, 2, 0, 13],
                               ["total", 80, 6, 4, 0, 70]], EXT_HEAD)
    _w(ext / "muestra.csv", [[1, 2, 1, 0, 0, 1], [2, 2, 0, 1, 0, 1], [3, 2, 0, 1, 0, 1], ["total", 6, 1, 2, 0, 3]],
       EXT_HEAD)
    _w(root / "data" / v2["sua"] / "cuenta_a_por_tramo.csv", [[1, 2, 1], [2, 2, 1], [3, 2, 1]],
       ["tramo", "muestra", "cuenta_a"])
    # G3 base (40 packages without family) has fan_in_external = fan_in; family packages do not
    pwf = pd.DataFrame({"name": [f"g{i}" for i in range(43)] + [f"@f/p{i}" for i in range(5)],
                        "scope_size": [1] * 43 + [5] * 5, "fan_in": [i % 7 + 1 for i in range(40)] + [0, 0, 0] + [2] * 5,
                        "fan_in_external": [i % 7 + 1 for i in range(40)] + [0, 0, 0] + [1] * 5})
    pwf.to_parquet(root / "data" / "07_inclusion_packages" / "population_with_families.parquet", index=False)
    return spec


def run_compare(root):
    return subprocess.run([sys.executable, str(PKG / "compare_v1_v2.py"), "--root", str(root)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestCompareV1V2Unit(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(CMP.ranges([1, 4, 19]), ["1 a 3", "4 a 18", "19 o más"])
        self.assertEqual(CMP.ranges([1, 2, 5]), ["1", "2 a 4", "5 o más"])

    def test_reading_key(self):
        self.assertEqual(CMP.reading_key(ZERO_TEXT + "se parecen más a los usados por otros"),
                         CMP.reading_key("se parecen más a los usados por otros"))
        self.assertNotEqual(CMP.reading_key(ZERO_TEXT + "se parecen más a los de uso solo interno"),
                            CMP.reading_key("se parecen más a los usados por otros"))

    def test_state(self):
        self.assertEqual(CMP.state(1, 1), "igual")
        self.assertEqual(CMP.state(1, 2), "cambia")
        self.assertEqual(CMP.state(0.1, 0.2, continuous=True), "dato")
        self.assertEqual(CMP.state(float("nan"), float("nan")), "igual")
        self.assertEqual(CMP.state(float("nan"), 3), "cambia")
        self.assertEqual(CMP.row("s", "e", None, 3)["estado"], "solo en v2")
        self.assertEqual(CMP.row("s", "e", 3, None)["estado"], "solo en v1")

    def test_keyed_rows(self):
        a = pd.DataFrame({"k": ["x", "y", "z"], "v": ["p", "", "q"]})
        b = pd.DataFrame({"k": ["x", "y", "w"], "v": ["p", "", "r"]})
        rows = CMP.keyed_rows("s", a, b, ("k",), "v", lambda r: r["k"])
        got = {r["elemento"]: r["estado"] for r in rows}
        self.assertEqual(got, {"x": "igual", "z": "solo en v1", "w": "solo en v2"})   # y: blank in both, skipped

    def test_group_counts(self):
        comp = pd.DataFrame({"muestra": ["Fan-In > 0"] * 3 + ["sin Fan-In y con código"],
                             "tramo": [1, 1, 2, 1], "grupo": ["interno", "fanin_limpio_0", "externo_A_0", "sin_fanin"],
                             "familia": [0, 1, 0, 0], "paquetes": [3, 2, 4, 7]})
        g, z = CMP.group_counts(comp)
        self.assertEqual(g, {(1, "interno"): 3, (1, "fuera"): 2, (2, "fuera"): 4})
        self.assertEqual(z, 7)


class TestCompareV1V2EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.root = Path(cls.tmp)
        build_compare(cls.root)
        cls.proc = run_compare(cls.root)
        out = cls.root / "data" / "strata_v2_comparison"
        cls.meta = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))
        cls.comp = pd.read_csv(out / "comparacion.csv", keep_default_na=False, dtype=str)
        cls.report = (out / "reporte.md").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, elemento):
        r = self.comp[self.comp["elemento"] == elemento]
        self.assertEqual(len(r), 1, elemento)
        return tuple(r.iloc[0][["v1", "v2", "estado"]])

    def test_status_ok(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout + self.proc.stderr)
        self.assertEqual(self.meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in self.meta["checks"]))

    def test_population_and_alignment(self):
        self.assertEqual(self.get("cortes (6 tramos, con pico)"), ("1, 3, 10", "1, 4, 12", "cambia"))
        self.assertEqual(self.get("tramo 2: rango de Fan-In"), ("3 a 9", "4 a 11", "cambia"))
        self.assertEqual(self.get("tramo 3: paquetes de G3 (a), los mismos en las dos versiones"), ("5", "5", "igual"))
        self.assertEqual(self.get("G3 a: salen"), ("5", "5", "igual"))
        self.assertEqual(self.get("G3 a: cambian_de_tramo"), ("2", "3", "cambia"))
        self.assertEqual(self.get("P2 c_sin_b: paquetes"), ("50", "", "solo en v1"))
        self.assertTrue(self.comp[self.comp["elemento"] == "G3 base: salen"].empty)   # blank in both
        self.assertTrue(self.meta["counts"]["g3_mismos_tamanos"])
        self.assertIn("lo que cambia entre versiones se debe solo a los cortes", self.report)

    def test_samples_and_sensitivity(self):
        self.assertEqual(self.get("Fan-In > 0, total"), ("6", "6", "igual"))
        self.assertEqual(self.get("Fan-In > 0, paquetes que están en las dos versiones"), ("2", "2", "dato"))
        self.assertEqual(self.get("sin Fan-In y con código, total"), ("3", "2", "cambia"))
        self.assertEqual(self.get("sin Fan-In y con código, paquetes que están en las dos versiones"), ("1", "1", "dato"))
        self.assertEqual(self.get("muestra: salen"), ("1", "1", "igual"))
        self.assertEqual(self.get("muestra: bajan"), ("1", "2", "cambia"))
        self.assertEqual(self.get("muestra, tramo 3: bajan"), ("0", "1", "cambia"))
        self.assertEqual(self.get("población G1: bajan de tramo"), ("4", "4", "igual"))

    def test_groups_and_accounts(self):
        self.assertEqual(self.get("tramo 1: Fuera (v1: Fan-In limpio 0; v2: externo en A = 0)"), ("1", "1", "igual"))
        self.assertEqual(self.get("tramo 2: Interno"), ("0", "1", "cambia"))
        self.assertEqual(self.get("total: Externo"), ("4", "3", "cambia"))
        self.assertEqual(self.get("Fan-In > 0: paquetes con cuenta"), ("5", "6", "cambia"))   # v1 from y1, v2 from y2
        self.assertEqual(self.get("sin Fan-In y con código: paquetes con cuenta"), ("3", "2", "cambia"))
        self.assertEqual(self.get("cuenta A: paquetes en la muestra sin Fan-In"), ("1", "0", "cambia"))
        self.assertEqual(self.get("cuenta A: paquetes en el tramo 2"), ("0", "1", "cambia"))
        self.assertEqual(self.get("C2 (3c y 2c), muestra entera: cuentas_en_mas_de_un_tramo"), ("1", "0", "cambia"))
        self.assertTrue(self.comp[self.comp["elemento"] == "C2 (3c y 2c), 1: cuentas_en_mas_de_un_tramo"].empty)
        self.assertEqual(self.get("C2 con las descargas, muestra entera: cuentas"), ("", "5", "solo en v2"))

    def test_strata_readings(self):
        self.assertEqual(self.get("L-A G3 base → a: importa"), ("False", "True", "cambia"))
        self.assertEqual(self.get("L-A G3 a → b: importa"), ("True", "True", "igual"))
        self.assertEqual(self.get("L-B frente a Versiones: G3 a, Mantenedores"),
                         ("menos que Versiones", "igual que Versiones", "cambia"))
        self.assertTrue(self.comp[self.comp["elemento"] == "L-B frente a Versiones: G3 a, Versiones"].empty)
        self.assertEqual(self.get("L-C: G1 c_sin_b, Versiones")[2], "solo en v1")
        self.assertEqual(self.get("L-C: P2 b, Versiones")[2], "solo en v2")
        self.assertEqual(self.get("L-D: G3 a, Versiones con Fan-In"),
                         ("se mantiene dentro de los tramos", "depende del peso de los tramos", "cambia"))
        self.assertEqual(self.get("L-D: G3 b, Edad (años) con Fan-Out")[2], "igual")
        self.assertEqual(self.get("épsilon²: G3 a, Versiones"), ("0.02", "0.025", "dato"))

    def test_sample_readings(self):
        self.assertEqual(self.get("L-0, principal: lectura"),       # equal once v2's group name is dropped
                         ("se parecen más a los usados por otros", "se parecen más a los usados por otros", "igual"))
        self.assertEqual(self.get("L-0: lectura final")[2], "igual")
        self.assertEqual(self.get("L-0, sin la cuenta A: lectura")[2], "cambia")
        self.assertEqual(self.get("L-K: lectura final"),
                         ("la estructura interna se agrupa por cuenta", "depende de la cuenta A", "cambia"))
        self.assertEqual(self.get("L-U, principal: lectura")[2], "igual")
        self.assertEqual(self.get("L-U, principal: métricas"), ("2", "0", "cambia"))
        self.assertEqual(self.get("robustez L-0, loc y n_files sin .d.ts: lectura")[2], "solo en v1")
        self.assertEqual(self.get("robustez L-U, cuentas con igual peso: lectura")[2], "solo en v2")
        self.assertEqual(self.get("ICC scope, Líneas de código (loc): se agrupa"), ("False", "True", "cambia"))
        self.assertEqual(self.get("L-0 principal, Líneas de código (loc): más cerca de"), ("externo", "interno", "cambia"))
        self.assertEqual(self.get("L-U1 loc y n_files sin .d.ts, loc sin .d.ts")[2], "solo en v1")
        self.assertEqual(self.get("ICC: cuenta, Líneas de código (loc)"), ("0.4", "0.42", "dato"))

    def test_states_and_report(self):
        self.assertTrue(set(self.comp["estado"]) <= set(CMP.STATES))
        self.assertFalse(self.comp.duplicated(["seccion", "elemento"]).any())
        self.assertIn("Dato, sin lectura", self.report)
        self.assertIn("## Verificaciones propias", self.report)
        checks = {c["check"]: c["ok"] for c in self.meta["checks"]}
        self.assertTrue(checks["Sin familia (scope_size < 2), fan_in_external = fan_in en todos los paquetes, así que "
                               "G3 base es el mismo conjunto en las dos versiones"])
        # per population, readings present in both versions: G3 has 3 L-B (Mantenedores against both references,
        # Versiones against Dependientes de desarrollo; one changes), 2 L-C (none) and 2 L-D (one)
        self.assertIn("| G3 | 1 de 3 | 0 de 2 | 1 de 2 |", self.report)
        self.assertIn("| L-D: G3 a, Versiones con Fan-In | se mantiene dentro de los tramos | depende del peso de los "
                      "tramos |", self.report)

    def test_failed_check_on_inconsistent_inputs(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            build_compare(tmp)
            _w(tmp / "data" / "strata_external_a" / "muestra.csv",
               [[1, 2, 1, 0, 0, 1], [2, 2, 0, 1, 0, 1], [3, 2, 0, 1, 0, 1], ["total", 6, 2, 2, 0, 2]], EXT_HEAD)
            proc = run_compare(tmp)
            meta = json.loads((tmp / "data" / "strata_v2_comparison" / "run_metadata.json").read_text(encoding="utf-8"))
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(meta["status"], "failed")
            failed = [c["check"] for c in meta["checks"] if not c["ok"]]
            self.assertEqual(failed, ["v2: la muestra de strata_relations_v2 reproduce la muestra de AA.4"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
