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


if __name__ == "__main__":
    unittest.main()
