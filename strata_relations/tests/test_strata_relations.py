"""Tests of strata_relations.py on hand-made values and on a small synthetic root.

    python -m unittest discover -s strata_relations/tests -v
"""
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal, rankdata, spearmanr

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
import strata_relations as SR  # noqa: E402

EDGES = [1, 4, 13, 50, 164, 454]
LABELS = ["1 a 3", "4 a 12", "13 a 49", "50 a 163", "164 a 453", "454 o más"]


# ── synthetic data ──────────────────────────────────────────────────────
def her_spearman(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    rx, ry = rankdata(x), rankdata(y)
    dx, dy = rx - rx.mean(), ry - ry.mean()
    return float((dx * dy).sum() / np.sqrt((dx * dx).sum() * (dy * dy).sum()))


def build(root, partner, seed=7):
    rng = np.random.default_rng(seed)
    n = 6000
    names = [f"pkg{i:05d}" for i in range(n)]
    names[17] = "nan"                                     # an npm name pandas would turn into NaN
    scope_size = np.where(rng.random(n) < 0.45, rng.integers(2, 6, n), 0)
    fan_in = np.floor(rng.pareto(1.1, n) * 2 + 1).astype(np.int64)
    fan_in[:40] = rng.integers(454, 3000, 40)
    fan_in[40:100] = rng.integers(164, 454, 60)
    fan_in[100:250] = rng.integers(50, 164, 150)
    fan_in[17] = 600
    clean = fan_in - rng.binomial(fan_in, 0.06)
    clean[rng.random(n) < 0.03] = 0
    clean[17] = 590
    created = pd.Timestamp("2012-01-01") + pd.to_timedelta(rng.integers(0, 365 * 14, n), unit="D")
    n_versions = np.maximum(1, np.round(np.exp(0.5 * np.log(fan_in) + rng.normal(0, 0.6, n)))).astype(np.int64)
    fp = pd.DataFrame({"name": names, "scope_size": scope_size, "created_date": created.date,
                       "created_year": created.year, "fan_in": fan_in,
                       "fan_out": rng.integers(0, 30, n), "fan_in_dev": rng.integers(0, 20, n),
                       "fan_out_dev": rng.integers(0, 40, n), "n_versions": n_versions,
                       "n_maintainers": rng.integers(1, 5, n), "n_keywords": rng.integers(0, 10, n),
                       "has_github": (rng.random(n) < 0.6).astype(float), "deprecated": (rng.random(n) < 0.03).astype(float),
                       "n_peer": rng.integers(0, 3, n), "n_opt": rng.integers(0, 2, n)})
    d = root / "data"
    (d / "07_inclusion_packages").mkdir(parents=True)
    for sub in ("fanin_population", "exploration/fanin_clean", "exploration/fanin_explain",
                "exploration/farms/02_signals"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    fp.to_parquet(d / "fanin_population" / "fanin_population.parquet", index=False)
    # inclusion_flags, read by the population check: the packages above (in A, fan_in > 0), plus two of A
    # with fan_in 0 and one outside A, which must not count (no random draws: the data above is unchanged)
    pd.DataFrame({"name": names + ["zero0", "zero1", "outside0"], "in_A": [True] * n + [True, True, False],
                  "fan_in": [int(x) for x in fan_in] + [0, 0, 5]}).to_parquet(
        d / "07_inclusion_packages" / "inclusion_flags.parquet", index=False)
    pd.DataFrame({"name": names, "fan_in": fan_in, "fan_in_clean": clean}).to_parquet(
        d / "exploration" / "fanin_clean" / "fanin_clean.parquet", index=False)
    g3 = (scope_size < 2) & (clean >= 1)
    u = rng.random(n)
    solo = pd.array([True if x < 0.5 else (pd.NA if x < 0.52 else False) for x in u], dtype="boolean")
    pd.DataFrame({"name": np.array(names)[g3], "solo_mismo_autor": solo[g3]}).to_parquet(
        d / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet", index=False)
    # x3 with families: all of G1 clean; in P1 the same as x3, in P2 its own values (some empty)
    v = rng.random(n)
    fam_only = pd.array([True if x < 0.6 else (pd.NA if x < 0.63 else False) for x in v], dtype="boolean")
    solo_fam = pd.array([solo[i] if scope_size[i] < 2 else fam_only[i] for i in range(n)], dtype="boolean")
    g1 = clean >= 1
    (d / "exploration" / "fanin_explain" / "x3_familias").mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"name": np.array(names)[g1], "tipo": np.where(scope_size[g1] >= 2, "P2", "P1"),
                  "solo_familia_o_autor": solo_fam[g1]}).to_parquet(
        d / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet", index=False)
    sig = pd.DataFrame({"name": names, "mark_direct": rng.random(n) < 0.04, "mark_propagated": rng.random(n) < 0.01})
    for s in SR.SIGNALS:
        sig[f"over_pair_{s}"] = rng.random(n) < 0.02
    sig.to_parquet(d / "exploration" / "farms" / "02_signals" / "signals.parquet", index=False)

    # the partner's files (her formulas, written independently here as the oracle)
    p = partner / "data"
    for sub in ("strata_definition", "strata_population_profile", "strata_jtmetrics_sample"):
        (p / sub).mkdir(parents=True, exist_ok=True)
    rows = [{"configuracion": SR.STRATA_CONFIG, "tramo": i + 1, "fan_in": LABELS[i], "desde": e,
             "hasta": (EDGES[i + 1] - 1 if i + 1 < len(EDGES) else int(fan_in.max()))} for i, e in enumerate(EDGES)]
    rows += [{"configuracion": "7 tramos, con pico", "tramo": 1, "fan_in": "1 a 2", "desde": 1, "hasta": 2}]
    pd.DataFrame(rows).to_csv(p / "strata_definition" / "strata.csv", index=False)
    (p / "strata_definition" / "run_metadata.json").write_text(json.dumps({"edges": {SR.STRATA_CONFIG: EDGES}}))
    g = fp.copy()
    g["age_years"] = (pd.Timestamp("2026-09-18") - pd.to_datetime(g["created_date"])).dt.days / 365.25
    for c in ("has_github", "deprecated"):
        g[c] = g[c].fillna(0).astype(bool).astype(np.int8)
    g["familia"] = (g["scope_size"] >= 2).astype(np.int8)
    g["tramo"] = np.searchsorted(np.array(EDGES), g["fan_in"].values, side="right")
    w = []
    for v in SR.HER_CORR:
        r = {"variable": v, "poblacion": her_spearman(g[v], g["fan_in"])}
        for t in range(1, 7):
            x = g[g["tramo"] == t]
            r[f"tramo_{t}"] = her_spearman(x[v], x["fan_in"])
        w.append(r)
    pd.DataFrame(w).to_csv(p / "strata_population_profile" / "within_strata_spearman.csv", index=False)
    b = []
    for v in SR.HER_NUMERIC:
        h, pv = kruskal(*[x[v].dropna().values for _, x in g.groupby("tramo")])
        b.append({"variable": v, "prueba": "Kruskal-Wallis", "estadistico": h, "p": pv, "efecto": h / (n - 1),
                  "medida_efecto": "épsilon²", "rho_con_tramo": her_spearman(g[v], g["tramo"])})
    for v in SR.HER_BINARY:
        tab = pd.crosstab(g["tramo"], g[v])
        chi2, pv, _, _ = chi2_contingency(tab)
        b.append({"variable": v, "prueba": "Chi-cuadrado", "estadistico": chi2, "p": pv,
                  "efecto": math.sqrt(chi2 / n), "medida_efecto": "V de Cramér",
                  "rho_con_tramo": her_spearman(g[v], g["tramo"])})
    pd.DataFrame(b).to_csv(p / "strata_population_profile" / "between_strata.csv", index=False)
    # her sample: 10 per stratum, the package 'nan' written with an empty name (as in her sample.csv)
    samp = []
    for t in range(1, 7):
        pick = g[g["tramo"] == t].head(10)
        for o, r in enumerate(pick.itertuples(), start=1):
            samp.append({"tramo": t, "order": o, "name": r.name, "fan_in": r.fan_in, "familia": int(r.scope_size >= 2)})
    if not any(s["name"] == "nan" for s in samp):
        samp.append({"tramo": 6, "order": 99, "name": "nan", "fan_in": 600, "familia": 0})
    att = pd.DataFrame(samp)
    att.to_csv(p / "strata_jtmetrics_sample" / "attempts.csv", index=False)
    sm = att.copy()
    sm.loc[sm["name"] == "nan", "name"] = ""
    sm.to_csv(p / "strata_jtmetrics_sample" / "sample.csv", index=False)
    return fp, clean, solo, solo_fam, sig, att


def run_script(root, partner, n_boot=40):
    return subprocess.run([sys.executable, str(PKG / "strata_relations.py"), "--root", str(root),
                           "--entrada-companera", str(partner), "--n-boot", str(n_boot)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


# ── unit checks ─────────────────────────────────────────────────────────
class TestUnit(unittest.TestCase):
    def test_assign_inclusive_lower_bounds(self):
        self.assertEqual(SR.assign([0, 1, 3, 4, 12, 13, 453, 454, 10 ** 6], EDGES).tolist(),
                         [0, 1, 1, 2, 2, 3, 5, 6, 6])

    def test_h_and_rho_from_table_equal_scipy(self):
        rng = np.random.default_rng(3)
        t = rng.integers(1, 7, 3000)
        x = rng.integers(0, 15, 3000) + t                     # many ties
        u, inv = np.unique(x, return_inverse=True)
        m = SR.table(t, inv, 6, len(u))
        h, _ = kruskal(*[x[t == j] for j in range(1, 7)])
        self.assertAlmostEqual(SR.h_from_table(m), h, delta=1e-9 * h)
        self.assertAlmostEqual(SR.rho_from_table(m), spearmanr(x, t)[0], delta=1e-12)

    def test_bonett_wright_by_hand(self):
        lo, hi = SR.bw_interval(0.5, 103)
        se = math.sqrt((1 + 0.125) / 100)
        self.assertAlmostEqual(lo, math.tanh(math.atanh(0.5) - SR.Z * se), places=12)
        self.assertAlmostEqual(hi, math.tanh(math.atanh(0.5) + SR.Z * se), places=12)
        self.assertAlmostEqual(lo, 0.3288, places=3)
        self.assertAlmostEqual(hi, 0.6394, places=3)

    def test_pooled_two_weightings(self):
        r, ci = SR.pooled([0.3, 0.3, 0.3], [100, 500, 1000], "n")
        self.assertAlmostEqual(r, 0.3, places=12)
        rn, _ = SR.pooled([0.1, 0.5], [1003, 103], "n")
        re, _ = SR.pooled([0.1, 0.5], [1003, 103], "equal")
        zn = (1000 * math.atanh(0.1) + 100 * math.atanh(0.5)) / 1100
        ze = (math.atanh(0.1) + math.atanh(0.5)) / 2
        self.assertAlmostEqual(rn, math.tanh(zn), places=12)
        self.assertAlmostEqual(re, math.tanh(ze), places=12)

    def test_readings(self):
        self.assertEqual(SR.read_ld(0.3, (0.2, 0.4), 0.1, (0.05, 0.15)), "se mantiene dentro de los tramos")
        self.assertEqual(SR.read_ld(0.3, (0.2, 0.4), -0.1, (-0.15, -0.05)), "cambia de signo dentro de los tramos")
        self.assertEqual(SR.read_ld(0.3, (0.2, 0.4), 0.01, (-0.02, 0.04)), "la relación es entre tramos")
        self.assertEqual(SR.read_ld(0.01, (-0.02, 0.04), 0.1, (0.05, 0.15)), "aparece solo dentro de los tramos")
        self.assertEqual(SR.read_ld(0.01, (-0.02, 0.04), 0.0, (-0.01, 0.01)), "sin relación")
        self.assertEqual(SR.read_ld_both(0.3, (0.2, 0.4), 0.1, (0.05, 0.15), 0.01, (-0.02, 0.04)),
                         "depende del peso de los tramos")
        self.assertEqual(SR.read_lb((0.001, 0.01), "Versiones"), "más que Versiones")
        self.assertEqual(SR.read_lb((-0.01, -0.001), "Versiones"), "menos que Versiones")
        self.assertEqual(SR.read_lb((0.0, 0.01), "Versiones"), "igual que Versiones")
        self.assertEqual(SR.read_lc((0.0, 0.1)), "sin tendencia")
        self.assertEqual(SR.read_lc((0.01, 0.1)), "sube con el tramo")
        self.assertEqual(SR.read_lc((-0.1, -0.01)), "baja con el tramo")

    def test_stratified_index_keeps_sizes(self):
        rows = [np.arange(0, 5), np.arange(5, 12), np.arange(12, 13)]
        idx = SR.stratified_index(rows, np.random.default_rng(1))
        sizes = [int(((idx >= r[0]) & (idx <= r[-1])).sum()) for r in rows]
        self.assertEqual(sizes, [5, 7, 1])

    def test_recover_names(self):
        sample = pd.DataFrame({"tramo": [6, 1], "order": [263, 1], "name": ["", "a"]})
        attempts = pd.DataFrame({"tramo": [6, 1], "order": [263, 1], "name": ["nan", "a"]})
        s, k = SR.recover_names(sample, attempts)
        self.assertEqual(s["name"].tolist(), ["nan", "a"])
        self.assertEqual(k, 1)

    def test_partner_sample_dir_new_name_first(self):
        tmp = Path(tempfile.mkdtemp(prefix="strata_dirs_"))
        try:
            def make(partner, *subs):
                for sub in subs:
                    (partner / "data" / sub).mkdir(parents=True, exist_ok=True)
                    (partner / "data" / sub / "sample.csv").write_text("tramo,order,name\n", encoding="utf-8")
                return partner
            old = make(tmp / "old", "strata_jtmetrics_sample")
            new = make(tmp / "new", "sample_jtmetrics")
            both = make(tmp / "both", "strata_jtmetrics_sample", "sample_jtmetrics", "sample_jtmetrics_zero")
            self.assertEqual(SR.partner_sample_dir(old).name, "strata_jtmetrics_sample")
            self.assertEqual(SR.partner_sample_dir(new).name, "sample_jtmetrics")
            self.assertEqual(SR.partner_sample_dir(both).name, "sample_jtmetrics")
            self.assertEqual(SR.partner_sample_dir(both, zero=True).name, "sample_jtmetrics_zero")
            with self.assertRaises(FileNotFoundError):
                SR.partner_sample_dir(new, zero=True)
            with self.assertRaises(FileNotFoundError):
                SR.partner_sample_dir(make(tmp / "none"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ── end to end ──────────────────────────────────────────────────────────
class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="strata_rel_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        cls.fp, cls.clean, cls.solo, cls.solo_fam, cls.sig, cls.att = build(cls.root, cls.partner)
        cls.proc = run_script(cls.root, cls.partner)
        cls.out = cls.root / "data" / "strata_relations"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_01_status_and_reproduction(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]))

    def test_02_alignment_counts_equal_oracle(self):
        fp, clean, solo, sig = self.fp, self.clean, self.solo, self.sig
        g3 = fp["scope_size"].to_numpy() < 2
        marked = (sig["mark_direct"] | sig["mark_propagated"]).to_numpy()
        solo_true = np.array([x is True for x in solo.tolist()])
        a = g3 & (clean >= 1)
        b = a & ~solo_true
        c = b & ~marked
        al = pd.read_csv(self.out / "alineacion.csv")
        got = al[al["poblacion"] == "G3"].set_index("columna")["paquetes"].to_dict()
        self.assertEqual(got, {"base": int(g3.sum()), "a": int(a.sum()), "b": int(b.sum()), "c": int(c.sum())})
        moved = int(((SR.assign(clean, EDGES) != SR.assign(fp["fan_in"].to_numpy(), EDGES)) & a).sum())
        self.assertEqual(int(al[(al["poblacion"] == "G3") & (al["columna"] == "a")]["cambian_de_tramo"].iloc[0]), moved)
        # P2 and G1: (b) from x3 with families, (c) on top of (b), and the former (c) on top of (a) as data
        fam_true = np.array([x is True for x in self.solo_fam.tolist()])
        for pop, popm in (("P2", ~g3), ("G1", np.ones_like(g3))):
            a_ = popm & (clean >= 1)
            b_ = a_ & ~fam_true
            want = {"base": int(popm.sum()), "a": int(a_.sum()), "b": int(b_.sum()), "c": int((b_ & ~marked).sum()),
                    "c_sin_b": int((a_ & ~marked).sum())}
            self.assertEqual(al[al["poblacion"] == pop].set_index("columna")["paquetes"].to_dict(), want, pop)
        # in P1 both sources agree, so G1's (b) removes exactly G3's (b) removals plus P2's
        self.assertEqual(int((g3 & (clean >= 1) & fam_true).sum()), int((g3 & (clean >= 1) & solo_true).sum()))
        la = pd.read_csv(self.out / "lectura_alineacion.csv")
        steps = {(r.poblacion, r.de, r.a) for r in la.itertuples()}
        for pop in ("P2", "G1"):
            self.assertTrue({(pop, "base", "a"), (pop, "a", "b"), (pop, "b", "c"), (pop, "a", "c_sin_b")} <= steps)

    def test_08_family_composition_equal_oracle(self):
        fp, clean = self.fp, self.clean
        fam_true = np.array([x is True for x in self.solo_fam.tolist()])
        comp = pd.read_csv(self.out / "composicion.csv")
        sel = (fp["scope_size"].to_numpy() >= 2) & (clean >= 1)
        t = SR.assign(clean[sel], EDGES)
        got = comp[(comp["poblacion"] == "P2") & (comp["columna"] == "a")].set_index("tramo")["pct_solo_autor"]
        for j in range(1, 7):
            self.assertAlmostEqual(got.loc[j], fam_true[sel][t == j].mean(), delta=1e-12)
        g3c = comp[(comp["poblacion"] == "G3") & (comp["columna"] == "a")]["pct_solo_autor"]
        self.assertTrue(g3c.notna().all())

    def test_03_epsilon_and_within_equal_scipy(self):
        fp, clean = self.fp, self.clean
        sel = (fp["scope_size"].to_numpy() < 2) & (clean >= 1)
        t = SR.assign(clean[sel], EDGES)
        x = fp["n_versions"].to_numpy()[sel]
        h, _ = kruskal(*[x[t == j] for j in range(1, 7)])
        bt = pd.read_csv(self.out / "entre_tramos.csv")
        row = bt[(bt["poblacion"] == "G3") & (bt["columna"] == "a") & (bt["variable"] == "n_versions")].iloc[0]
        self.assertAlmostEqual(row["eps2"], h / (sel.sum() - 1), delta=1e-12)
        self.assertEqual(row["lectura_LC"], "sube con el tramo")
        w = pd.read_csv(self.out / "dentro_de_tramos.csv", dtype={"tramo": str})
        r1 = w[(w["poblacion"] == "G3") & (w["columna"] == "a") & (w["eje"] == "Fan-In") &
               (w["variable"] == "n_versions") & (w["tramo"] == "1")].iloc[0]
        self.assertAlmostEqual(r1["rho"], spearmanr(x[t == 1], clean[sel][t == 1])[0], delta=1e-12)
        rs = [w[(w["poblacion"] == "G3") & (w["columna"] == "a") & (w["eje"] == "Fan-In") &
                (w["variable"] == "n_versions") & (w["tramo"] == str(j))].iloc[0] for j in range(1, 7)]
        pn, _ = SR.pooled([r["rho"] for r in rs], [r["n"] for r in rs], "n")
        pc = w[(w["poblacion"] == "G3") & (w["columna"] == "a") & (w["eje"] == "Fan-In") &
               (w["variable"] == "n_versions") & (w["tramo"] == "combinado (n − 3)")].iloc[0]
        self.assertAlmostEqual(pc["rho"], pn, delta=1e-12)

    def test_04_sample_motives_equal_oracle(self):
        sa = pd.read_csv(self.out / "muestra_alineacion.csv", keep_default_na=False, dtype={"name": str})
        self.assertIn("nan", set(sa["name"]))
        info = self.fp.set_index("name")
        cl = dict(zip(self.fp["name"], self.clean))
        solo = dict(zip(self.fp["name"], [x is True for x in self.solo.tolist()]))
        solo_fam = dict(zip(self.fp["name"], [x is True for x in self.solo_fam.tolist()]))
        marked = dict(zip(self.sig["name"], (self.sig["mark_direct"] | self.sig["mark_propagated"]).tolist()))
        n_fam_b = 0
        for r in sa.itertuples():
            c = cl[r.name]
            tc = SR.assign([c], EDGES)[0] if c >= 1 else 0
            fam = info.loc[r.name, "scope_size"] >= 2
            want = ("(a) Fan-In limpio 0" if tc == 0 else f"(a) baja al tramo {tc}" if tc != r.tramo else
                    "(b) usado solo por su autor" if (not fam and solo[r.name]) else
                    "(b) usado solo por su familia o su autor" if (fam and solo_fam[r.name]) else
                    "(c) marcado por v1" if marked[r.name] else "")
            self.assertEqual(r.motivo, want, r.name)
            self.assertEqual(r.b_fuente, "x3 con familias (solo_familia_o_autor)" if fam else "x3 (solo_mismo_autor)")
            n_fam_b += want == "(b) usado solo por su familia o su autor"
        self.assertGreater(n_fam_b, 0)                      # the family branch is exercised

    def test_05_charts_and_report(self):
        for f in ("cajas_por_tramo.png", "rho_dentro_de_tramos.png", "epsilon2_entre_tramos.png", "reporte.md"):
            self.assertTrue((self.out / f).exists(), f)
        text = (self.out / "reporte.md").read_text(encoding="utf-8")
        self.assertIn("Lecturas fijadas antes de correr", text)
        self.assertIn("(b) sin los usados solo por su familia o su autor", text)
        self.assertIn("cuánto de cada tramo usan solo su familia o su autor", text)
        self.assertNotIn("(b) está pendiente", text)

    def test_07_pooled_size_with_interval(self):
        ld = pd.read_csv(self.out / "lecturas_dentro.csv")
        w = pd.read_csv(self.out / "dentro_de_tramos.csv", dtype={"tramo": str})
        for col in ("rho_poblacion_ic_bajo", "rho_combinado_n_ic_bajo", "rho_combinado_igual_ic_alto"):
            self.assertIn(col, ld.columns)
        r = ld[(ld["poblacion"] == "G3") & (ld["columna"] == "c") & (ld["eje"] == "Fan-In") &
               (ld["variable"] == "n_versions")].iloc[0]
        c = w[(w["poblacion"] == "G3") & (w["columna"] == "c") & (w["eje"] == "Fan-In") &
              (w["variable"] == "n_versions") & (w["tramo"] == "combinado (n − 3)")].iloc[0]
        self.assertAlmostEqual(r["rho_combinado_n_ic_bajo"], c["ic_bajo"], delta=1e-12)
        self.assertAlmostEqual(r["rho_combinado_n_ic_alto"], c["ic_alto"], delta=1e-12)
        self.assertIn("no que la relación sea grande", (self.out / "reporte.md").read_text(encoding="utf-8"))

    def test_09_partner_folder_renamed_loads_the_same_sample(self):
        renamed = self.tmp / "partner_renamed"
        shutil.copytree(self.partner, renamed)
        (renamed / "data" / "strata_jtmetrics_sample").rename(renamed / "data" / "sample_jtmetrics")
        a, b = SR.load_partner(self.partner), SR.load_partner(renamed)
        self.assertEqual((a["sample_dir"], b["sample_dir"]), ("data/strata_jtmetrics_sample", "data/sample_jtmetrics"))
        self.assertTrue(a["sample"].equals(b["sample"]) and a["attempts"].equals(b["attempts"]))
        self.assertEqual((a["edges"], a["labels"]), (b["edges"], b["labels"]))

    def test_06_reproduction_fails_on_a_changed_value(self):
        bad = self.tmp / "partner_bad"
        shutil.copytree(self.partner, bad)
        f = bad / "data" / "strata_population_profile" / "within_strata_spearman.csv"
        w = pd.read_csv(f)
        w.loc[0, "tramo_3"] += 1e-6
        w.to_csv(f, index=False)
        root2 = self.tmp / "root2"
        shutil.copytree(self.root, root2, ignore=shutil.ignore_patterns("strata_relations"))
        p = run_script(root2, bad, n_boot=5)
        self.assertNotEqual(p.returncode, 0)
        meta = json.loads((root2 / "data" / "strata_relations" / "run_metadata.json").read_text(encoding="utf-8"))
        bad_checks = [c["check"] for c in meta["checks"] if not c["ok"]]
        self.assertEqual(bad_checks, ["Reproduce within_strata_spearman.csv (G1, Fan-In del registro)"])


if __name__ == "__main__":
    unittest.main()
