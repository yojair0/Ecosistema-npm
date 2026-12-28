"""Tests of the farm study on synthetic data with planted farms and negative controls.

    python -m unittest discover -s farms/tests -v

Builds a seeded synthetic replica of data/ (tests/synthetic.py), runs every stage on it
against a local server, and checks the results against an independent oracle written in
plain Python (Tarjan, sets, windows and percentiles by definition). The case table is
printed and saved to data/exploration/farms/00_pruebas/casos.md and casos.csv in the
repository (not versioned: 00_pruebas/ is listed in data/exploration/farms/.gitignore).

Environment: FARMS_TEST_DIR = where to create the synthetic roots (default: system temp);
FARMS_TEST_KEEP = 1 to keep them.
"""
import bisect
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

TESTS = Path(__file__).resolve().parent
FARMS = TESTS.parent
REPO = FARMS.parent
sys.path.insert(0, str(FARMS))
sys.path.insert(0, str(TESTS))
import signals_core as sc  # noqa: E402
import synthetic as S  # noqa: E402
from common import md_table, n_es, d_es  # noqa: E402


def cuts_script():
    """Same lookup as load_cuts() in farms/06_impact.py: presentation/ first, then cuts/."""
    for path in (REPO / "presentation" / "fanin_cutoff_curve.py", REPO / "cuts" / "fanin_cutoff_curve.py"):
        if path.is_file():
            return path
    raise FileNotFoundError("fanin_cutoff_curve.py no está en presentation/ ni en cuts/")


with open(FARMS / "config.toml", "rb") as _f:
    CFG = tomllib.load(_f)
STATE = {"cases": []}
REF_YEAR = CFG["population"]["reference_before_year"]


def run_stage(script, root, *args, check=True, farms=FARMS):
    p = subprocess.run([sys.executable, str(farms / script), "--root", str(root), *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise AssertionError(f"{script} exit {p.returncode}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return p


def out(root, stage):
    return Path(root) / CFG["out_dir"] / stage


def meta(root, stage):
    return json.loads((out(root, stage) / "run_metadata.json").read_text(encoding="utf-8"))


def case(order, name, expected, obtained, ok):
    STATE["cases"].append({"orden": order, "caso": name, "esperado": expected, "obtenido": obtained,
                           "coincide": "sí" if ok else "NO"})
    return ok


def copy_root(name):
    dst = STATE["tmp"] / name
    shutil.copytree(STATE["root"], dst)
    return dst


def spearmanr_local(x, y):
    from scipy.stats import spearmanr
    return float(spearmanr(x, y)[0])


# ── independent oracle ──────────────────────────────────────────────────
class Oracle:
    def __init__(self, T, cfg):
        pk = T.pkgs
        self.cfg = cfg
        self.A = sorted(n for n, p in pk.items() if p["in_A"])
        A = set(self.A)
        scopes = Counter(pk[n]["scope"] for n in self.A if pk[n]["scope"])
        self.scope_size = {n: scopes[pk[n]["scope"]] if pk[n]["scope"] else 0 for n in self.A}
        self.dep_multi = {n: [d for d in pk[n]["deps"] if d in A and d != n] for n in self.A}
        self.out = {n: set(v) for n, v in self.dep_multi.items()}
        self.f, self.inn = Counter(), defaultdict(set)
        for n in self.A:
            for d in self.dep_multi[n]:
                self.f[d] += 1
            for d in self.out[n]:
                self.inn[d].add(n)
        self.reg_fan_in = Counter(d for n, p in pk.items() for d in p["deps"] if d in A)
        self.year = {n: pk[n]["created"].year for n in self.A}
        self.created = {n: int(pk[n]["created"].timestamp()) for n in self.A}
        self.type = {n: ("P1" if self.scope_size[n] < 2 else "P2") if self.f[n] >= 1 else "" for n in self.A}
        self.is_d = {n: any(self.type[d] == "P1" for d in self.out[n]) for n in self.A}
        self.sig = self.signals()

    # signals
    def signals(self):
        s1 = self.scc_sizes()
        keys = {n: frozenset(self.inn[n]) for n in self.A if self.inn[n]}
        kc = Counter(keys.values())
        w = self.cfg["signals"]["s3_burst_dependents"]["window_hours"] * 3600
        sig = {}
        for n in self.A:
            has = self.type[n] != ""
            s = {"s1": float(s1[n]) if has else np.nan, "s2": np.nan, "s3": np.nan, "s4": np.nan, "s5": np.nan}
            if has and self.inn[n]:
                s["s2"] = float(kc[keys[n]])
                times = sorted(self.created[d] for d in self.inn[n])
                best, j = 0, 0
                for i in range(len(times)):
                    j = max(j, i)
                    while j < len(times) and times[j] < times[i] + w:
                        j += 1
                    best = max(best, j - i)
                s["s3"] = best / len(times)
                s["s4"] = sum(1 for d in self.inn[n] if self.f[d] >= 1) / len(self.inn[n])
            sig[n] = s
        parent = {n: n for n in self.A if self.f[n] == 1}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for u in parent:
            f1 = [v for v in self.out[u] if self.f[v] == 1]
            if len(f1) == 1:
                a, b = find(u), find(f1[0])
                if a != b:
                    parent[a] = b
        size = Counter(find(x) for x in parent)
        for n in parent:
            if self.type[n]:
                sig[n]["s5"] = float(size[find(n)])
        return sig

    def scc_sizes(self):
        index, low, onstack, stack, comp, idx = {}, {}, set(), [], {}, 0
        for s in self.A:
            if s in index:
                continue
            index[s] = low[s] = idx
            idx += 1
            stack.append(s)
            onstack.add(s)
            work = [(s, iter(sorted(self.out[s])))]
            while work:
                v, it = work[-1]
                nxt = next(it, None)
                if nxt is not None:
                    if nxt not in index:
                        index[nxt] = low[nxt] = idx
                        idx += 1
                        stack.append(nxt)
                        onstack.add(nxt)
                        work.append((nxt, iter(sorted(self.out[nxt]))))
                    elif nxt in onstack:
                        low[v] = min(low[v], index[nxt])
                else:
                    work.pop()
                    if work:
                        low[work[-1][0]] = min(low[work[-1][0]], low[v])
                    if low[v] == index[v]:
                        members = []
                        while True:
                            w = stack.pop()
                            onstack.discard(w)
                            members.append(w)
                            if w == v:
                                break
                        for w in members:
                            comp[w] = len(members)
        return comp

    # thresholds and marks, by definition
    @staticmethod
    def threshold(vals, p):
        if not vals:
            return None
        xs = sorted(vals)
        n = len(xs)
        for v in sorted(set(xs)):
            if n - bisect.bisect_right(xs, v) <= (1 - p) * n + 1e-9:
                return v
        return None

    def band(self, f):
        edges = self.cfg["bands"]["edges"]
        return bisect.bisect_right(edges, f) - 1

    def thresholds(self, p, ref_year):
        edges = self.cfg["bands"]["edges"]
        nb = len(edges)
        need = int(round(self.cfg["thresholds"]["min_exceedances"] / (1 - p)))
        thr = {}
        for typ in ("P1", "P2"):
            for s in sc.SIGNALS:
                by_band = self.cfg["signals"][sc._signal_key(s)]["by_band"]
                ref = [n for n in self.A if self.type[n] == typ and self.year[n] < ref_year
                       and not np.isnan(self.sig[n][s])]
                per = defaultdict(list)
                for n in ref:
                    per[self.band(self.f[n])].append(self.sig[n][s])
                for b in range(nb):
                    if by_band:
                        lo = hi = b
                        tot = len(per[b])
                        while tot < need:
                            if lo > 0:
                                lo -= 1
                                tot += len(per[lo])
                            elif hi < nb - 1:
                                hi += 1
                                tot += len(per[hi])
                            else:
                                break
                    else:
                        lo, hi, tot = 0, nb - 1, len(ref)
                    v = self.threshold([x for bb in range(lo, hi + 1) for x in per[bb]], p) if tot >= need else None
                    off = v is None or (s in sc.BOUNDED and v >= 1.0)
                    thr[(typ, s, b)] = None if off else v
        return thr

    def marks(self, level, ref_year=None, variant=None):
        ref_year = ref_year or REF_YEAR
        pp, ps, pe = self.cfg["acceptance"]["levels"][level]
        tp, ts = self.thresholds(pp, ref_year), self.thresholds(ps, ref_year)
        direct = {}
        for n in self.A:
            if not self.type[n]:
                direct[n] = False
                continue
            b = self.band(self.f[n])
            npair, single = 0, False
            for s in sc.SIGNALS:
                x = self.sig[n][s]
                if np.isnan(x):
                    continue
                t = tp[(self.type[n], s, b)]
                npair += t is not None and x > t
                t1 = ts[(self.type[n], s, b)]
                if t1 is not None and x > t1 and not (variant == "single_path_s1_min3" and s == "s1" and x < 3):
                    single = True
            direct[n] = single or npair >= 2
        e1, m = {}, {}
        for n in self.A:
            if self.out[n]:
                m[n] = sum(direct[d] for d in self.out[n])
                e1[n] = m[n] / len(self.out[n])
        need = int(round(self.cfg["thresholds"]["min_exceedances"] / (1 - pe)))
        ref = [e1[n] for n in e1 if self.is_d[n] and self.year[n] < ref_year]
        v = self.threshold(ref, pe) if len(ref) >= need else None
        prop = {n: (v is not None and v < 1.0 and not direct[n] and n in e1 and e1[n] > v and m[n] >= 2
                    and e1[n] > 0.5) for n in self.A}
        return direct, prop

    def chosen_level(self):
        for lv in range(len(self.cfg["acceptance"]["levels"])):
            direct, prop = self.marks(lv)
            ok = True
            for typ in ("P1", "P2", "D"):
                ref = [n for n in self.A if self.year[n] < REF_YEAR and
                       (self.is_d[n] if typ == "D" else self.type[n] == typ)]
                if ref and sum(direct[n] or prop[n] for n in ref) / len(ref) > 0.01 + 1e-12:
                    ok = False
            if ok:
                return lv
        return None

    # populations and limits
    def expected_counts(self):
        fp = [n for n in self.A if self.reg_fan_in[n] > 0]
        g1 = [n for n in fp if self.f[n] >= 1]
        g3 = [n for n in g1 if self.scope_size[n] < 2]
        return {"A": len(self.A), "fanin_population": len(fp), "g1_clean": len(g1), "g3_clean": len(g3),
                "g3_reference": sum(self.year[n] < REF_YEAR for n in g3)}

    @staticmethod
    def limit(counts, cands, minc, kind):
        best, k = None, 0
        for c in cands:
            if kind == "centered":
                a, x, b = counts.get(c - 1, 0), counts.get(c, 0), counts.get(c + 1, 0)
                if not a or not b or min(a, x, b) < minc:
                    continue
                r = x / math.sqrt(a * b)
            else:
                a, b, x = counts.get(c - 2, 0), counts.get(c - 1, 0), counts.get(c, 0)
                if not a or not b or min(a, b, x) < minc:
                    continue
                r = x * a / b ** 2
            k += 1
            best = r if best is None else max(best, r)
        return best, k

    def expected_limits(self):
        g3 = [n for n in self.A if self.type[n] == "P1"]
        ny = Counter(self.year[n] for n in g3)
        nf = Counter(self.f[n] for n in g3)
        d = self.cfg["decision"]
        h3c = [t for t in sorted(ny) if t <= d["h3"]["last_reference_year"] and t not in d["h3"]["excluded_years"]]
        hbc = [t for t in sorted(ny) if t <= d["h3_backward"]["last_reference_year"]]
        h4c = [k for k in range(d["h4"]["fan_in_min"], d["h4"]["fan_in_max"] + 1) if k not in d["h4"]["excluded_values"]]
        res = {}
        for key, counts, cands, minc, kind in (("h3", ny, h3c, d["h3"]["min_count"], "centered"),
                                               ("h3_backward", ny, hbc, d["h3_backward"]["min_count"], "backward"),
                                               ("h4", nf, h4c, d["h4"]["min_count"], "centered"),
                                               ("h4_low_min", nf, h4c, d["h4_low_min"]["min_count"], "centered")):
            lim, k = self.limit(counts, cands, minc, kind)
            res[key] = {"expected_limit": None if lim is None else round(lim, 3), "expected_min_count_range": None,
                        "_k": k}
        return res


# ── module setup: build and run everything once ─────────────────────────
def setUpModule():
    base = os.environ.get("FARMS_TEST_DIR") or None
    STATE["tmp"] = Path(tempfile.mkdtemp(prefix="farms_test_", dir=base))
    root = STATE["tmp"] / "a"
    root.mkdir()
    srv = S.Server(None)
    srv.__enter__()
    STATE["srv"] = srv
    T = S.build(root, srv.base_url)
    srv.truth = T
    STATE.update(root=root, T=T, oracle=Oracle(T, CFG))
    o = STATE["oracle"]
    (root / "expected_counts.json").write_text(json.dumps(o.expected_counts()))
    lim = o.expected_limits()
    STATE["limits"] = lim
    (root / "limits.json").write_text(json.dumps({k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                                                  for k, v in lim.items()}))
    subprocess.run([sys.executable, str(cuts_script())], cwd=root, check=True, capture_output=True)
    run_stage("01_inventory.py", root, "--expected-counts", str(root / "expected_counts.json"))
    run_stage("02_signals.py", root, "--thresholds-out", str(root / "thresholds.toml"))
    run_stage("03a_tea_census.py", root, "--stop-after-batches", "3")          # interrupted on purpose
    STATE["tea_after_stop"] = meta(root, "03a_tea")["status"]
    run_stage("03a_tea_census.py", root)                                        # resumes
    run_stage("03b_mal_osv.py", root, "--osv-zip", str(root / "osv_npm_all.zip"))
    run_stage("03c_npm_user.py", root, "--registry", srv.base_url + "/reg", "--workers", "16")
    run_stage("04_validation.py", root)
    run_stage("05_fanin_recount.py", root)
    run_stage("06_impact.py", root, "--expected-limits", str(root / "limits.json"))


def tearDownModule():
    rows = sorted(STATE["cases"], key=lambda r: r["orden"])
    df = pd.DataFrame(rows)
    dest = REPO / CFG["out_dir"] / "00_pruebas"
    if (REPO / "data" / "07_inclusion_packages").is_dir():
        dest.mkdir(parents=True, exist_ok=True)
        df.to_csv(dest / "casos.csv", index=False, encoding="utf-8")
        text = ("# Punto de control 2: pruebas con datos armados\n\n"
                f"Datos armados: {n_es(len(STATE['oracle'].A))} paquetes en A, semilla {S.SEED}. "
                "Esperado frente a obtenido para cada caso.\n\n"
                + md_table(["Caso", "Esperado", "Obtenido", "Coincide"],
                           [[r["caso"], r["esperado"], r["obtenido"], r["coincide"]] for r in rows]))
        (dest / "casos.md").write_text(text, encoding="utf-8")
        print(f"\nCase table: {dest / 'casos.md'}")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print("\n" + md_table(["Caso", "Esperado", "Obtenido", "Coincide"],
                          [[r["caso"], r["esperado"], r["obtenido"], r["coincide"]] for r in rows]))
    STATE["srv"].__exit__(None, None, None)
    if os.environ.get("FARMS_TEST_KEEP") != "1":
        shutil.rmtree(STATE["tmp"], ignore_errors=True)
    else:
        print(f"Synthetic roots kept in {STATE['tmp']}")


def ladder(no_level_passes=False):
    n = 20000
    s1, s2, s5 = np.ones(n), np.ones(n), np.ones(n)
    s4, s3 = np.zeros(n), np.full(n, np.nan)
    s1[:200], s2[:200] = 3, 10
    s5[200:220] = 50
    s4[220:240] = 1.0
    is_d = np.zeros(n, dtype=bool)
    if no_level_passes:
        s1[:20], s2[:20] = 9, 99
        is_d[:1000] = True
    df = pd.DataFrame({"type": "P1", "is_d": is_d, "f": 1, "scope_size": 0, "created_year": 2015, "outdeg": 0,
                       "s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5})
    g = sc.Graph(n, np.array([], dtype=np.int32), np.array([], dtype=np.int32))
    return sc.choose_level(g, df, CFG)


class TestFarms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = STATE["root"]
        cls.T = STATE["T"]
        cls.o = STATE["oracle"]
        cls.sig = pd.read_parquet(out(cls.root, "02_signals") / "signals.parquet").set_index("name")
        cls.ff = pd.read_parquet(out(cls.root, "05_fanin") / "fanin_farmfree.parquet").set_index("name")

    def marked(self, names, col="mark_direct"):
        return int(self.sig.loc[names, col].sum())

    def test_01_statuses(self):
        for st in ("01_inventory", "02_signals", "03a_tea", "03b_osv", "03c_npm_user", "04_validation",
                   "05_fanin", "06_impact"):
            m = meta(self.root, st)
            self.assertEqual(m["status"], "ok", st)
            self.assertEqual(m["protocol_sha256"][:8], "fd1e5691")
        self.assertEqual(STATE["tea_after_stop"], "partial")
        case(90, "3a interrumpido tras 3 lotes y retomado", "parcial y después completo, igual a la verdad",
             f"{STATE['tea_after_stop']} y después ok", True)
        p3a, p3c = meta(self.root, "03a_tea")["params"], meta(self.root, "03c_npm_user")["params"]
        ok = (p3a["workers_main"] == 8 and p3a["workers_final"] == 2 and not p3a["workers_from_command_line"]
              and p3c["workers_used"] == 16 and p3c["workers_from_command_line"])
        case(90.5, "Hilos en run_metadata: 3a sin --workers, 3c con --workers 16",
             "3a: 8 y 2 por defecto; 3c: 16 por línea de comandos",
             f"3a: {p3a['workers_main']} y {p3a['workers_final']}; 3c: {p3c['workers_used']}", ok)
        self.assertTrue(ok)

    def test_02_signals_match_oracle(self):
        for s in sc.SIGNALS:
            got = self.sig.loc[self.o.A, s].to_numpy(dtype=float)
            exp = np.array([self.o.sig[n][s] for n in self.o.A])
            self.assertTrue(np.allclose(got, exp, equal_nan=True, atol=1e-12), s)
        case(80, "S1 a S5 en todo A, contra el oráculo independiente", "idénticas",
             f"idénticas en {n_es(len(self.o.A))} paquetes", True)

    def test_03_marks_match_oracle(self):
        thr = tomllib.loads(Path(self.root / "thresholds.toml").read_text(encoding="utf-8"))
        chosen = self.o.chosen_level()
        self.assertEqual(thr["chosen_level"], chosen)
        direct, prop = self.o.marks(chosen)
        self.assertTrue(np.array_equal(self.sig.loc[self.o.A, "mark_direct"].to_numpy(),
                                       np.array([direct[n] for n in self.o.A])))
        self.assertTrue(np.array_equal(self.sig.loc[self.o.A, "mark_propagated"].to_numpy(),
                                       np.array([prop[n] for n in self.o.A])))
        case(81, "Umbrales, nivel elegido y marcas, contra el oráculo", f"nivel {chosen}, marcas idénticas",
             f"nivel {thr['chosen_level']}, marcas idénticas", True)

    def test_04_thresholds_only_from_reference(self):
        df = self.sig.reset_index()
        ref = df["created_year"].to_numpy() < REF_YEAR
        a, _ = sc.signal_thresholds(df, ref, 0.99, CFG)
        df2 = df.copy()
        new = df2["created_year"] >= REF_YEAR
        for s in ("s1", "s2", "s5"):
            df2.loc[new, s] = df2.loc[new, s] * 7 + 3
        b, _ = sc.signal_thresholds(df2, ref, 0.99, CFG)
        same = all(np.array_equal(a[k], b[k], equal_nan=True) for k in a)
        self.assertTrue(same)
        case(18, "Umbrales solo desde la referencia", "no cambian al alterar los paquetes de 2024 en adelante",
             "no cambian" if same else "cambian", same)

    def test_05_planted_cases(self):
        G = self.T.groups
        star0_t = [n for n in G["star_targets"] if n.startswith("farm-star00-")]
        star0_e = [n for n in G["star_emitters"] if n.startswith("farm-star00-")]
        vol_t = [n for n in G["star_targets"] if not n.startswith("farm-star00-")]
        vol_e = [n for n in G["star_emitters"] if not n.startswith("farm-star00-")]
        single = lambda ns: int(self.sig.loc[ns, "path"].isin(["una_señal", "ambos"]).sum())
        rows = [
            (1, "Granja 1: anillo de 10", "10 de 10 con marca directa", G["farm_ring"], "mark_direct", 10),
            (2, "Granja 2: estrella en ráfaga, 150 objetivos", "150 de 150 con marca directa", star0_t, "mark_direct", 150),
            (3, "Granja 2: estrella en ráfaga, 9 emisores", "9 de 9 con marca propagada", star0_e, "mark_propagated", 9),
            (4, "Granja 2b: estrella lenta, 150 objetivos", "150 de 150 con marca directa", G["slow_targets"], "mark_direct", 150),
            (5, "Granja 2b: estrella lenta, 9 emisores", "9 de 9 con marca propagada", G["slow_emitters"], "mark_propagated", 9),
            (6, "Granja 3: cadena, 11 con Fan-In 1", "11 de 11 con marca directa", G["chain_members"], "mark_direct", 11),
            (8, "Estrellas de volumen (10), objetivos", "1.500 de 1.500 con marca directa", vol_t, "mark_direct", 1500),
            (9, "Estrellas de volumen (10), emisores", "90 de 90 con marca propagada", vol_e, "mark_propagated", 90),
            (16, "Referencia contaminada: anillo de 2019", "5 de 5 con marca directa", G["ref_ring2019"], "mark_direct", 5),
        ]
        ok_all = True
        for order, name, exp, names, col, k in rows:
            got = self.marked(names, col)
            ok_all &= case(order, name, exp, f"{n_es(got)} de {n_es(len(names))}", got == k)
        s_path = single(G["slow_targets"]) == 150 and single(G["chain_members"]) == 11
        ok_all &= case(7, "Estrella lenta y cadena: por qué camino", "por el camino de una señal (S2 = 150; S5 = 11)",
                       f"S2 = {d_es(self.sig.loc[G['slow_targets'][0], 's2'], 0)}, "
                       f"S5 = {d_es(self.sig.loc[G['chain_members'][0], 's5'], 0)}; camino de una señal: "
                       f"{'sí' if s_path else 'no'}", s_path)
        head = G["chain_head"][0]
        hm = bool(self.sig.loc[head, "mark_direct"] or self.sig.loc[head, "mark_propagated"])
        ok_all &= case(7.5, "Granja 3: cabeza de la cadena (Fan-In 0)", "sin marca (E1 con m = 1)",
                       f"{'marcada' if hm else 'sin marca'} (m = {int(self.sig.loc[head, 'e1_m'])})", not hm)
        # negative controls
        thr = pd.read_csv(out(self.root, "02_signals") / "señales.csv")
        chosen = meta(self.root, "02_signals")["counts"]["chosen_level"]
        p2s1 = thr[(thr["level"] == chosen) & (thr["type"] == "P2") & (thr["signal"] == "s1")]
        t_pair = p2s1[p2s1["path"] == "dos_señales"]["threshold"].iloc[0]
        t_single = p2s1[p2s1["path"] == "una_señal"]["threshold"].iloc[0]
        ctrl = [(10, "Control 1: ciclo de familia (monorepo de 4)", G["control_monorepo"],
                 f"S1 = 4; umbrales de P2: {d_es(t_pair, 0)} y {d_es(t_single, 0)}"),
                (12, "Control 3: aplicación con 1 de 10 dependencias marcadas", G["control_app_1of10"],
                 f"E1 = {d_es(self.sig.loc[G['control_app_1of10'][0], 'e1_share'], 2)}, m = "
                 f"{int(self.sig.loc[G['control_app_1of10'][0], 'e1_m'])}"),
                (13, "Control 3b: aplicación con 2 de 4 marcadas", G["control_app_2of4"],
                 f"E1 = {d_es(self.sig.loc[G['control_app_2of4'][0], 'e1_share'], 2)}, m = "
                 f"{int(self.sig.loc[G['control_app_2of4'][0], 'e1_m'])}"),
                (14, "Control 4: paquete con Fan-In 1", G["control_fanin1"],
                 f"S1 = 1, S5 = {d_es(self.sig.loc['ctl-solo', 's5'], 0)}"),
                (15, "Control 5: par legítimo de 2024", G["control_legit_pair"],
                 f"S1 = 2, S5 = {d_es(self.sig.loc['legit-pair-a', 's5'], 0)}"),
                (15.5, "Pares legítimos de la referencia (45 pares)", G["ref_legit_pairs"], "")]
        for order, name, names, detail in ctrl:
            got = self.marked(names) + self.marked(names, "mark_propagated")
            ok_all &= case(order, name, "sin marca", f"{got} de {len(names)} marcados" + (f" ({detail})" if detail else ""),
                           got == 0)
        pop = self.ff.loc["pop-lib"]
        ok_pop = (not pop["mark_direct"] and not pop["mark_propagated"] and pop["discount_propagated"] == 9
                  and pop["discount_direct"] == 0 and pop["fan_in_farmfree"] == pop["fan_in_clean"] - 9)
        ok_all &= case(11, "Control 2: biblioteca popular", "sin marca; pierde 9 de Fan-In, todos por propagación",
                       f"{'sin marca' if not (pop['mark_direct'] or pop['mark_propagated']) else 'marcada'}; "
                       f"{int(pop['fan_in_clean'])} → {int(pop['fan_in_farmfree'])} (directo "
                       f"{int(pop['discount_direct'])}, propagado {int(pop['discount_propagated'])})", ok_pop)
        bg = self.T.groups["background"]
        nbg = self.marked(bg) + self.marked(bg, "mark_propagated")
        ok_all &= case(17, "Fondo legítimo (45.000 paquetes sin scope)", "a lo más 1% marcados",
                       f"{n_es(nbg)} marcados ({d_es(nbg / len(bg) * 100, 2)}%)", nbg <= 0.01 * len(bg))
        dis = pd.read_csv(out(self.root, "04_validation") / "desacuerdos.csv").set_index("name")
        codes = dis.loc[dis.index.intersection(G["ref_ring2019"]), "codigo"].tolist()
        ok_all &= case(16.5, "Anillo de 2019 en los desacuerdos", "marcado sin evidencia, tipo M-c",
                       ", ".join(sorted(set(codes))) or "no aparece", codes == ["M-c"] * 5)
        self.assertTrue(ok_all)

    def test_06_variants(self):
        G = self.T.groups
        s = self.sig
        v = "two_signals_p99_only"
        m = s[f"{v}_direct"] | s[f"{v}_prop"]
        ring_f1 = [n for n in G["farm_ring"] if self.o.f[n] == 1]
        ok1 = (not m.loc[G["slow_targets"]].any()) and (not m.loc[G["chain_members"]].any()) \
            and m.loc[ring_f1].all() and not m.loc[[n for n in G["farm_ring"] if n not in ring_f1]].any()
        case(25, "Sensibilidad: regla anterior (2 señales en P99)",
             f"estrella lenta y cadena sin marca; del anillo quedan los {len(ring_f1)} con Fan-In 1 (S1 y S5)",
             f"estrella lenta {int(m.loc[G['slow_targets']].sum())}, cadena {int(m.loc[G['chain_members']].sum())}, "
             f"anillo {int(m.loc[G['farm_ring']].sum())} de 10", ok1)
        v = "single_path_s1_min3"
        m = s[f"{v}_direct"] | s[f"{v}_prop"]
        ok2 = (not m.loc[G["control_legit_pair"]].any()) and m.loc[G["farm_ring"]].all() and m.loc[G["ref_ring2019"]].all()
        case(26, "Sensibilidad: S1 de 3 o más en el camino de una señal",
             "par legítimo sin marca; anillo y anillo de 2019 marcados",
             f"par {int(m.loc[G['control_legit_pair']].sum())}, anillo {int(m.loc[G['farm_ring']].sum())}, "
             f"anillo 2019 {int(m.loc[G['ref_ring2019']].sum())}", ok2)
        direct, prop = self.o.marks(meta(self.root, "02_signals")["counts"]["chosen_level"], variant=v)
        same = np.array_equal(s.loc[self.o.A, f"{v}_direct"].to_numpy(), np.array([direct[n] for n in self.o.A]))
        self.assertTrue(ok1 and ok2 and same)

    def test_07_predictions(self):
        rows = {r["variable"] + "|" + r["poblacion"]: r["valor"] for _, r in
                pd.read_csv(out(self.root, "06_impact") / "impacto.csv").iterrows()}
        m = meta(self.root, "06_impact")
        lim = STATE["limits"]
        r_b, r_a = float(rows["H3|r_before"]), float(rows["H3|r_after"])
        ok3 = r_b > lim["h3"]["expected_limit"] and r_a <= lim["h3"]["expected_limit"] and m["counts"]["H3_holds"]
        case(21, "H3 en los datos armados", f"sin regla sobre el límite {d_es(lim['h3']['expected_limit'], 3)}; "
             "con regla en o bajo él", f"{d_es(r_b, 3)} → {d_es(r_a, 3)} (k = {lim['h3']['_k']})", ok3)
        rb_b, rb_a = float(rows["H3 (hacia atrás)|r_before"]), float(rows["H3 (hacia atrás)|r_after"])
        okb = rb_a <= lim["h3_backward"]["expected_limit"] < rb_b
        case(22, "H3 extrapolando con años anteriores", f"límite {d_es(lim['h3_backward']['expected_limit'], 3)}",
             f"{d_es(rb_b, 3)} → {d_es(rb_a, 3)}", okb)
        ok4 = lim["h4"]["expected_limit"] is None and m["counts"]["H4_holds"] is None
        case(23, "H4 con mínimo 1.000", "no evaluable (k = 0)", f"k = {lim['h4']['_k']}, "
             f"{'no evaluable' if m['counts']['H4_holds'] is None else 'evaluado'}", ok4)
        l5 = lim["h4_low_min"]["expected_limit"]
        held = m["counts"]["H4 (mínimo 500)_holds"]
        case(24, "H4 con mínimo 500", "el límite recalculado coincide con el del oráculo",
             f"límite {d_es(l5, 3) if l5 else 'no evaluable'} (k = {lim['h4_low_min']['_k']}); r(9) con regla "
             f"{d_es(float(rows['H4 (mínimo 500)|r_after']), 3)}; {'cumple' if held else 'no cumple' if held is False else 'no evaluable'}",
             all(c["ok"] for c in m["checks"]))
        self.assertTrue(ok3 and okb and ok4 and all(c["ok"] for c in m["checks"]))
        case(20.5, "Curva sin regla frente a cuts/fanin_cutoff_curve.py", "idéntica",
             "idéntica" if any("curvas.csv" in c["check"] and c["ok"] for c in m["checks"]) else "distinta",
             any("curvas.csv" in c["check"] and c["ok"] for c in m["checks"]))

    def test_08_evidence_exact(self):
        T = self.T
        tea = pd.read_parquet(out(self.root, "03a_tea") / "tea.parquet").set_index("name")
        ok = all(tea.loc[n, "status"] == {"404": "not_found", "corrupt": "corrupt"}.get(f, "ok")
                 for n, f in T.tar_fault.items())
        ok &= tea.loc[[n for n, f in T.tar_fault.items() if f == "429x2"], "attempts"].iloc[0] == 3
        root_tea = {n for n, v in T.tea.items() if v == "root"}
        ok &= set(tea.index[tea["tea_root"].fillna(False).astype(bool)]) == root_tea
        deep = set(tea.index[tea["tea_any_depth"].fillna(False).astype(bool)]) - root_tea
        ok &= deep == {n for n, v in T.tea.items() if v == "deep"}
        ok &= set(tea.index[tea["pass"] == "final"]) == set(T.large)
        case(30, "3a: fallas plantadas, tea.yaml y pase final",
             "404, 429×2, 503, gzip corrupto, tea.yaml en raíz y en subcarpeta, 3 paquetes > 50 MB al final",
             "exactos" if ok else "distintos", ok)
        mal = pd.read_parquet(out(self.root, "03b_osv") / "mal.parquet")
        okm = set(mal["name"]) == set(T.mal)
        case(31, "3b: MAL-ID", "exactos, sin la entrada retirada ni la de PyPI", "exactos" if okm else "distintos", okm)
        nu = pd.read_parquet(out(self.root, "03c_npm_user") / "npm_user.parquet")
        okn = not any("mail" in c for c in nu.columns) and set(nu.loc[nu["status"] == "not_found", "name"]) == set(T.manifest_fault)
        case(32, "3c: publicador", "sin emails; 404 exactos", "exacto" if okn else "distinto", okn)
        extra = pd.read_csv(out(self.root, "04_validation") / "adicional_mal_por_version.csv")
        ok_extra = set(extra["evidencia"]) == {"MAL-ID, versión del snapshot", "cualquiera, con MAL-ID por versión"} \
            and "Análisis adicional" in (out(self.root, "04_validation") / "validacion.md").read_text(encoding="utf-8")
        case(31.5, "Etapa 4: tablas adicionales con MAL-ID por versión", "aparte, rotuladas como análisis adicional",
             "presentes" if ok_extra else "faltan", ok_extra)
        dec = json.loads((out(self.root, "04_validation") / "decision.json").read_text())
        okd = dec["adopted"] and all(dec["adopted_with_lift"].values()) and ok_extra
        case(27, "Decisión D1 en los datos armados", "se adopta con lift 3, 5 y 10",
             f"lift {d_es(dec['lift'], 0) if dec['lift'] not in (None, float('inf')) else '∞'}; "
             + ", ".join(f"{d_es(float(k), 0)}: {'sí' if v else 'no'}" for k, v in dec["adopted_with_lift"].items()), okd)
        self.assertTrue(ok and okm and okn and okd)

    def test_09_tea_concurrency(self):
        c = copy_root("concurrency")
        part = out(c, "03a_tea") / "parts" / "main_00000.parquet"
        before = pd.read_parquet(part)
        part.unlink()
        run_stage("03a_tea_census.py", c, "--workers", "2")
        after = pd.read_parquet(part)
        drop = ["checked_at", "attempts", "detail"]
        same = before.drop(columns=drop).equals(after.drop(columns=drop))
        p = meta(c, "03a_tea")["params"]
        recorded = p["workers_main"] == 2 and p["workers_from_command_line"]
        case(91, "3a: un lote rehecho con --workers 2 en vez de 8", "idéntico; run_metadata registra 2 hilos",
             f"{'idéntico' if same else 'distinto'}; registra {p['workers_main']}", same and recorded)
        self.assertTrue(same and recorded)

    def test_10_stage4_needs_final_pass(self):
        c = copy_root("no_final")
        for p in (out(c, "03a_tea") / "parts").glob("final_*.parquet"):
            p.unlink()
        run_stage("03a_tea_census.py", c, "--pass", "main")
        st = meta(c, "03a_tea")["status"]
        r = run_stage("04_validation.py", c, check=False)
        ok = st == "partial" and r.returncode != 0
        case(92, "Etapa 4 sin el pase final de 3a", "3a parcial y la etapa 4 se niega",
             f"3a {st}; etapa 4 sale con código {r.returncode}", ok)
        self.assertTrue(ok)

    def test_11_npm_user_partial(self):
        c = copy_root("partial_3c")
        shutil.rmtree(out(c, "03c_npm_user"))
        run_stage("03c_npm_user.py", c, "--registry", STATE["srv"].base_url + "/reg",
                  "--stop-after-batches", "2", check=False)            # default threads
        st = meta(c, "03c_npm_user")["status"]
        p = meta(c, "03c_npm_user")["params"]
        recorded = p["workers_used"] == 8 and not p["workers_from_command_line"]
        case(93.5, "3c sin --workers", "usa 8 hilos y lo registra", f"registra {p['workers_used']}", recorded)
        self.assertTrue(recorded)
        refused = run_stage("04_validation.py", c, check=False)            # without permission: refuses
        orch_refused = subprocess.run([sys.executable, str(FARMS / "run_all.py"), "--root", str(c), "--until",
                                       "04_validation"], capture_output=True, text=True, encoding="utf-8",
                                      errors="replace")
        ok_refuse = refused.returncode != 0 and orch_refused.returncode != 0
        case(93.2, "Etapa 4 con 3c parcial y sin permiso", "se niega (etapa 4 y orquestador)",
             f"etapa 4 código {refused.returncode}; orquestador código {orch_refused.returncode}", ok_refuse)
        self.assertTrue(ok_refuse)
        orch = subprocess.run([sys.executable, str(FARMS / "run_all.py"), "--root", str(c), "--until", "04_validation",
                               "--allow-partial-3c"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        run_stage("04_validation.py", c, "--allow-partial-3c")
        cov = pd.read_csv(out(c, "03c_npm_user") / "cobertura.csv")
        g3 = cov[(cov["grupo"] == "g3") & (cov["creados"] == "todos")].iloc[0]
        dep = cov[(cov["grupo"] == "dependents") & (cov["creados"] == "todos")].iloc[0]
        dec = json.loads((out(c, "04_validation") / "decision.json").read_text())
        ok = st == "partial" and dec["npm_user_status"] == "partial" and g3["descargados"] == 10000 \
            and dep["descargados"] == 0 and orch.returncode == 0
        case(93, "3c cortado tras 2 lotes", "parcial; G3 primero; la etapa 4 corre e informa la cobertura",
             f"{st}; G3 {n_es(g3['descargados'])} de {n_es(g3['paquetes'])}, dependientes {n_es(dep['descargados'])}; "
             f"etapa 4 con estado {dec['npm_user_status']}", ok)
        self.assertTrue(ok)

    def test_12_hash(self):
        fc = STATE["tmp"] / "farms_copy" / "farms"
        fc.mkdir(parents=True)
        for name in ("common.py", "01_inventory.py", "PROTOCOLO.md", "config.toml", "protocol_hash.txt"):
            shutil.copy(FARMS / name, fc / name)
        c = copy_root("hash")
        cfg_bytes = (fc / "config.toml").read_bytes()
        (fc / "config.toml").write_bytes(cfg_bytes.replace(b"lift_min = 5.0", b"lift_min = 4.0"))
        r1 = run_stage("01_inventory.py", c, "--expected-counts", str(c / "expected_counts.json"), check=False, farms=fc)
        (fc / "config.toml").write_bytes(cfg_bytes.replace(b"\n", b"\r\n"))
        md = (FARMS / "PROTOCOLO.md").read_bytes()
        (fc / "PROTOCOLO.md").write_bytes(md.replace(b"\n", b"\r\n"))
        r2 = run_stage("01_inventory.py", c, "--expected-counts", str(c / "expected_counts.json"), check=False, farms=fc)
        ok = r1.returncode == 2 and r2.returncode == 0
        case(94, "Huella: config.toml con un valor cambiado", "la etapa se niega (código 2)", f"código {r1.returncode}",
             r1.returncode == 2)
        case(95, "Huella: los mismos archivos con finales CRLF", "la etapa corre (código 0)", f"código {r2.returncode}",
             r2.returncode == 0)
        self.assertTrue(ok)

    def test_13_determinism(self):
        c = copy_root("determinism")
        run_stage("01_inventory.py", c, "--expected-counts", str(c / "expected_counts.json"))
        run_stage("02_signals.py", c, "--thresholds-out", str(c / "thresholds.toml"))
        run_stage("03b_mal_osv.py", c, "--osv-zip", str(c / "osv_npm_all.zip"))
        run_stage("04_validation.py", c)
        run_stage("05_fanin_recount.py", c)
        run_stage("06_impact.py", c, "--expected-limits", str(c / "limits.json"))
        files = ["01_inventory/profile_created.parquet", "01_inventory/inventario.csv", "02_signals/signals.parquet",
                 "02_signals/señales.csv", "02_signals/aceptacion.csv", "03b_osv/mal.parquet",
                 "04_validation/validacion.csv", "04_validation/desacuerdos.csv", "04_validation/decision.json",
                 "05_fanin/fanin_farmfree.parquet", "05_fanin/excluidos.csv", "06_impact/impacto.csv",
                 "06_impact/curvas_con_sin.csv"]
        diff = []
        for rel in files:
            a, b = Path(self.root) / CFG["out_dir"] / rel, Path(c) / CFG["out_dir"] / rel
            if rel.endswith(".parquet"):
                if not pd.read_parquet(a).equals(pd.read_parquet(b)):
                    diff.append(rel)
            elif a.read_bytes() != b.read_bytes():
                diff.append(rel)
        if (self.root / "thresholds.toml").read_bytes() != (c / "thresholds.toml").read_bytes():
            diff.append("thresholds.toml")
        case(96, "Determinismo: etapas 1, 2, 3b, 4, 5 y 6 corridas de nuevo", "salidas idénticas",
             "idénticas" if not diff else "distintas: " + ", ".join(diff), not diff)
        self.assertEqual(diff, [])

    def test_14_orchestrator(self):
        r = subprocess.run([sys.executable, str(FARMS / "run_all.py"), "--root", str(self.root)], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        n_skip = r.stdout.count("up to date")
        ok = r.returncode == 0 and n_skip == 8
        case(97, "Orquestador sobre etapas terminadas", "salta las 8 etapas", f"saltó {n_skip}; código {r.returncode}", ok)
        self.assertTrue(ok)

    def test_15_ladder(self):
        chosen, levels = ladder()
        r0 = levels[0]["rates"]["P1"]["rate"]
        ok1 = chosen == 1 and not levels[0]["accepted"] and abs(r0 - 240 / 20000) < 1e-12
        case(19, "Escalera: el nivel 0 marca más del 1% de la referencia", "elige el nivel 1",
             f"nivel 0 marca {d_es(r0 * 100, 2)}%; elige el nivel {chosen}", ok1)
        chosen2, levels2 = ladder(no_level_passes=True)
        ok2 = chosen2 is None and not any(lv["accepted"] for lv in levels2)
        case(20, "Escalera: ningún nivel cumple", "la regla se rechaza",
             "rechazada" if chosen2 is None else f"elige el nivel {chosen2}", ok2)
        self.assertTrue(ok1 and ok2)

    def test_16_limits_real_counts(self):
        years = {2010: 78, 2011: 2352, 2012: 5147, 2013: 11088, 2014: 18904, 2015: 27294, 2016: 31054, 2017: 30196,
                 2018: 25890, 2019: 20828, 2020: 18429, 2021: 19262, 2022: 15074, 2023: 12583, 2024: 34720,
                 2025: 10187, 2026: 11983}
        fanin = {4: 12437, 5: 8068, 6: 5715, 7: 4412, 8: 3863, 9: 7831, 10: 2296, 11: 1902, 12: 1667, 13: 1441,
                 14: 1222, 15: 1158, 16: 1175, 17: 929, 18: 825, 19: 757, 20: 792, 21: 575}
        d = CFG["decision"]
        h3c = sc.h3_candidates(years, d["h3"], "centered")
        lim, at, k, _ = sc.ratio_limit(years, h3c, 1000, "centered")
        ok = round(lim, 3) == 1.156 and at == 2021 and k == 11
        ok &= sc.limit_range(years, h3c, "centered", 1.156, 1000) == [79, 15074]
        ok &= round(sc.ratio_limit(years, h3c, 78, "centered")[0], 3) == 3.712
        hb = [t for t in sorted(years) if t <= 2023]
        ok &= round(sc.ratio_limit(years, hb, 1000, "backward")[0], 3) == 1.181
        ok &= sc.limit_range(years, hb, "backward", 1.181, 1000) == [1, 18429]
        h4c = sc.h4_candidates(d["h4"])
        ok &= round(sc.ratio_limit(fanin, h4c, 1000, "centered")[0], 3) == 1.010
        ok &= sc.limit_range(fanin, h4c, "centered", 1.010, 1000) == [930, 1222]
        ok &= round(sc.ratio_limit(fanin, h4c, 500, "centered")[0], 3) == 1.200
        ok &= sc.ratio_limit({1: 5, 2: 5, 3: 5}, [2], 1000, "centered")[0] is None
        case(28, "Límites de H3 y H4 con los conteos reales", "1,156 (79 a 15.074); 1,181 (hasta 18.429); "
             "1,010 (930 a 1.222); 1,200 con mínimo 500; k = 0 no evaluable", "iguales" if ok else "distintos", ok)
        self.assertTrue(ok)

    def test_18_exploratory_x1(self):
        c = copy_root("x1")
        run_stage("x1_s1_accounts.py", c)
        res = pd.read_csv(out(c, "x1_s1_accounts") / "resumen.csv")
        s1 = res.iloc[0]
        report = (out(c, "x1_s1_accounts") / "reporte.md").read_text(encoding="utf-8")
        internal = pd.read_csv(out(c, "x1_s1_accounts") / "cuentas_internas.csv")
        ok = (s1["paquetes"] == 10 and s1["cuentas"] == 1 and s1["M1_tamano_mediano_cuenta_3c"] == 22
              and s1["M3_rafaga_mismo_dia"] == 1.0 and "ring-acct" not in report
              and "ring-acct" in set(internal["publisher"]) and "Exploratorio, fuera del protocolo v1" in report)
        case(98, "x1 exploratorio: grupo S1 = el anillo de 10", "1 cuenta de 22 paquetes en 3c; 100% en ráfaga del "
             "mismo día; nombre real solo en el CSV interno",
             f"{int(s1['paquetes'])} paquetes, {int(s1['cuentas'])} cuenta de "
             f"{d_es(s1['M1_tamano_mediano_cuenta_3c'], 0)}; ráfaga {d_es(s1['M3_rafaga_mismo_dia'] * 100, 0)}%; "
             f"nombre en reporte: {'sí' if 'ring-acct' in report else 'no'}", ok)
        self.assertTrue(ok)

    def test_19_exploratory_x3(self):
        c = copy_root("x3")
        run_stage("x1_s1_accounts.py", c)          # so that the label correspondence with x1 is tested too
        run_stage("x3_same_author_fanin.py", c)
        d = c / "data" / "exploration" / "fanin_explain"
        got = pd.read_parquet(d / "fanin_mismo_autor.parquet").set_index("name")
        o, T = self.o, self.T
        acct = {n: T.pkgs[n]["account"] for n in o.A if T.manifest_fault.get(n) != "404"}
        want = {}
        edges_of, recv_of, emit_of = Counter(), defaultdict(set), defaultdict(set)
        for n in o.A:
            for t in o.dep_multi[n]:
                if o.type[t] != "P1":
                    continue
                w = want.setdefault(t, [0, 0, 0])
                if n in acct and t in acct:
                    w[0 if acct[n] == acct[t] else 1] += 1
                    if acct[n] == acct[t]:
                        edges_of[acct[t]] += 1
                        recv_of[acct[t]].add(t)
                        emit_of[acct[t]].add(n)
                else:
                    w[2] += 1
        obtained = {n: [int(r.same), int(r.other), int(r.unknown)] for n, r in got.iterrows()}
        report = (d / "reporte.md").read_text(encoding="utf-8")
        internal = pd.read_csv(d / "cuentas_internas.csv")
        meta_x3 = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        ok_parts = (obtained == want and meta_x3["status"] == "ok" and "Exploratorio, fuera del protocolo v1" in report
                    and not any(re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", report)
                                for p in internal["publisher"]))
        tot = [sum(v[i] for v in want.values()) for i in range(3)]
        case(99, "x3 exploratorio: Fan-In del mismo autor en G3", f"por paquete igual al oráculo; mismo / otro / "
             f"desconocido = {n_es(tot[0])} / {n_es(tot[1])} / {n_es(tot[2])}; sin nombres de cuentas en el reporte",
             f"{'igual' if obtained == want else 'distinto'}; estado {meta_x3['status']}", ok_parts)

        # column solo_mismo_autor: True if all from the own account, False if any other account, else NA
        exp_col = {t: (True if w[0] == sum(w) else False if w[1] >= 1 else None) for t, w in want.items()}
        col = got["solo_mismo_autor"]
        got_col = {n: (None if pd.isna(v) else bool(v)) for n, v in col.items()}
        ok_col = got_col == exp_col and str(col.dtype) == "boolean"
        cnt = Counter(exp_col.values())
        case(100, "x3: columna solo_mismo_autor", f"igual al oráculo en cada paquete; sí / no / no se sabe = "
             f"{n_es(cnt[True])} / {n_es(cnt[False])} / {n_es(cnt[None])}",
             f"{'igual' if got_col == exp_col else 'distinto'}; tipo {col.dtype}", ok_col)

        # account A: rank 1 by same-author edges; its packages, years, bands and overlaps by brute force
        pa = internal.loc[internal["cuenta"] == "cuenta A", "publisher"].iloc[0]
        ca = pd.read_csv(d / "cuenta_a.csv", encoding="utf-8")

        def val(table, cat, measure):
            sel = ca[(ca["tabla"] == table) & (ca["categoria"].fillna("") == cat) & (ca["medida"] == measure)]
            return sel["valor"].iloc[0]
        recv = recv_of[pa]
        sig = self.sig
        p1 = sig["type"] == "P1"
        y = sig["created_year"] == 2024
        groups = {"S1": p1 & y & sig["mark_direct"] & sig["over_single_s1"], "S1_amplio": p1 & y & sig["over_pair_s1"],
                  "S5": p1 & y & sig["mark_direct"] & sig["over_single_s5"]}
        labels_x1 = {"S1": "grupo S1 de x1 (G3 de 2024 con marca directa por S1, una señal)",
                     "S1_amplio": "S1 amplio de x1 (G3 de 2024 con S1 sobre P99)",
                     "S5": "grupo S5 de x1 (G3 de 2024 con marca directa por S5, una señal)"}
        exp_overlap = {labels_x1[k]: len(recv & set(sig.index[m.to_numpy()])) for k, m in groups.items()}
        anym = (p1 & (sig["mark_direct"] | sig["mark_propagated"])).to_numpy()
        exp_overlap["cualquier marca de v1"] = len(recv & set(sig.index[anym]))
        got_overlap = {k: int(val("solapamiento", k, "paquetes_de_A_en_el_grupo")) for k in exp_overlap}
        exp_years = Counter(o.year[t] for t in recv)
        got_years = {int(r.categoria): int(r.valor) for r in ca[(ca["tabla"] == "por_anio") &
                                                                (ca["medida"] == "paquetes")].itertuples()}
        labs = [r for r in ca[(ca["tabla"] == "por_tramo") & (ca["medida"] == "paquetes")].itertuples()]
        exp_bands = Counter(got.loc[t, "tramo"] for t in recv)
        got_bands = {r.categoria: int(r.valor) for r in labs}
        x1_int = pd.read_csv(out(c, "x1_s1_accounts") / "cuentas_internas.csv")
        hit = x1_int.loc[x1_int["publisher"] == pa, "cuenta"]
        exp_label = hit.iloc[0] if len(hit) else ""
        got_label = val("correspondencia_x1", "", "etiqueta_x1")
        got_label = "" if pd.isna(got_label) else str(got_label)
        x1_res = pd.read_csv(out(c, "x1_s1_accounts") / "resumen.csv")
        x1_names = set(x1_int["publisher"])
        ok_a = (edges_of[pa] == max(edges_of.values())
                and int(val("resumen", "Paquetes de G3 que reciben aristas del mismo autor de A", "valor")) == len(recv)
                and int(val("resumen", "Aristas del mismo autor de A", "valor")) == edges_of[pa]
                and int(val("resumen", "Dependientes distintos que las emiten", "valor")) == len(emit_of[pa])
                and got_overlap == exp_overlap and got_years == dict(exp_years) and got_bands == dict(exp_bands)
                and got_label == exp_label
                and [int(x) for x in x1_res["paquetes"].iloc[:3]] == [int(m.sum()) for m in groups.values()]
                and "visto después de los resultados" in report
                and not any(re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", report) for p in x1_names))
        case(101, "x3: cuenta A (descriptivo, visto después de los resultados)",
             f"la de más aristas del mismo autor ({n_es(edges_of[pa])}); {n_es(len(recv))} paquetes; años, tramos y "
             f"solapamientos iguales al oráculo; etiqueta de x1 '{exp_label}'",
             f"aristas {n_es(int(val('resumen', 'Aristas del mismo autor de A', 'valor')))}; solapamientos "
             f"{'iguales' if got_overlap == exp_overlap else f'distintos {got_overlap} vs {exp_overlap}'}; años "
             f"{'iguales' if got_years == dict(exp_years) else f'distintos {got_years} vs {dict(exp_years)}'}; "
             f"tramos {'iguales' if got_bands == dict(exp_bands) else f'distintos {got_bands} vs {dict(exp_bands)}'}; "
             f"etiqueta '{got_label}'", ok_a)
        self.assertTrue(ok_parts and ok_col and ok_a)

    def test_20_exploratory_x2(self):
        import x2_excess_2024 as X2
        # ── unit checks with hand-made values ──
        res = {}
        a, b = np.r_[np.ones(300), np.zeros(700)], np.r_[np.ones(250), np.zeros(750)]
        d, se, (lo, hi) = X2.prop_diff(a, b)
        res["EE de dos proporciones (0,30 vs 0,25; n = 1.000)"] = (
            abs(se - math.sqrt(.3 * .7 / 1000 + .25 * .75 / 1000)) < 1e-12 and abs(d - .05) < 1e-12
            and abs(lo - (d - 1.96 * se)) < 1e-12 and d > 2 * se)
        d2, se2, _ = X2.prop_diff(np.r_[np.ones(280), np.zeros(720)], b)
        res["0,28 vs 0,25: más extremo pero no supera 2 EE"] = abs(d2 - .03) < 1e-12 and not d2 > 2 * se2
        vals = {2023: .25, 2024: .30, 2025: .20}
        res["Exactamente 2 EE no se aparta"] = X2.evaluate(vals, {2023: (.04, .02, None), 2025: (.10, .01, None)},
                                                           +1) == (True, 2023, False, False)
        res["Se mide contra el vecino más cercano"] = X2.evaluate(
            vals, {2023: (.05, .03, None), 2025: (.10, .01, None)}, +1) == (True, 2023, False, False)
        res["Se aparta: más extremo y más de 2 EE"] = X2.evaluate(
            vals, {2023: (.05, .02, None), 2025: (.10, .01, None)}, +1) == (True, 2023, True, True)
        gh = {2023: .5, 2024: .3, 2025: .4}
        res["GitHub en dirección inversa"] = (
            X2.evaluate(gh, {2023: (-.2, .01, None), 2025: (-.1, .01, None)}, -1) == (True, 2025, True, True)
            and X2.evaluate(gh, {2023: (-.2, .01, None), 2025: (-.1, .01, None)}, +1)[3] is False)
        res["Lectura 1: 4, 3 y 2 de 6"] = (X2.reading_part1(4).startswith("los no marcados de 2024 se apartan")
                                          and X2.reading_part1(3) == "mixto"
                                          and X2.reading_part1(2) == "los no marcados de 2024 se parecen a sus vecinos")
        rp = X2.reading_part2
        res["Lectura 2 en los bordes"] = (rp(2.0, 1.156, 0.9, 1.156) == "lo explican"
                                         and rp(2.0, 1.2, 0.5, 1.156) == "explican la mayor parte"
                                         and rp(2.0, 1.2, 0.4999, 1.156) == "explican una parte menor"
                                         and rp(2.0, 1.2, 0.1, 1.156) == "explican una parte menor"
                                         and rp(2.0, 1.2, 0.0999, 1.156) == "no lo explican"
                                         and rp(1.1, 1.0, np.nan, 1.156) == "sin exceso restante: no aplica")
        r1 = X2.boot_median_diff(np.log10(np.r_[1, 5, 9, 20, 40]), np.log10(np.r_[2, 3, 8, 30, 50]),
                                 np.random.default_rng(X2.SEED), 500)
        r2 = X2.boot_median_diff(np.log10(np.r_[1, 5, 9, 20, 40]), np.log10(np.r_[2, 3, 8, 30, 50]),
                                 np.random.default_rng(X2.SEED), 500)
        rc = X2.boot_median_diff(np.log10(np.full(50, 10.0)), np.log10(np.full(40, 100.0)),
                                 np.random.default_rng(X2.SEED), 200)
        x = np.random.default_rng(7).normal(0, 1, 400)
        rn = X2.boot_median_diff(x + 0.01, x, np.random.default_rng(X2.SEED), 500)    # shift 0,01, SE about 0,09
        res["Bootstrap: misma semilla, grupos constantes y grupos casi iguales"] = (
            r1 == r2 and rc[0] == -1.0 and rc[1] == 0.0 and rc[2] == (-1.0, -1.0) and not abs(rn[0]) > 2 * rn[1])
        src, dst = np.array([3, 4, 5, 4, 5, 3, 3, 0]), np.array([0, 0, 0, 1, 1, 2, 2, 1])
        tgt = np.array([True, True, True, False, False, False])
        rem = np.array([False, False, False, False, True, False])
        res["Recuento en un grafo armado"] = (X2.recount(src, dst, tgt, rem).tolist() == [2, 2, 2, 0, 0, 0]
                                              and X2.recount(src, dst, tgt, np.zeros(6, bool)).tolist()
                                              == [3, 3, 2, 0, 0, 0])
        day = 86400
        res["Los 10 días: empates por el día más temprano"] = (
            X2.top_days_flags([0, 1, 2, 5 * day, 5 * day + 1, 9 * day, 9 * day + 1], k=2).tolist()
            == [True, True, True, True, True, False, False])
        ok_unit = all(res.values())
        case(102, "x2: criterio de 2 EE, vecino más cercano, bootstrap, lecturas y recuento (valores a mano)",
             "todo según lo calculado a mano", "; ".join(f"{k}: {'ok' if v else 'NO'}" for k, v in res.items()), ok_unit)

        # ── end to end on the synthetic root, against a plain-Python oracle ──
        c = copy_root("x2")
        run_stage("x2_excess_2024.py", c)
        d = out(c, "x2_excess_2024")
        got = pd.read_parquet(d / "fanin_x2.parquet").set_index("name")
        o, T, sig = self.o, self.T, self.sig
        marked = {n: bool(sig.loc[n, "mark_direct"] or sig.loc[n, "mark_propagated"]) for n in o.A}
        group = {n: "g3" if o.type[n] == "P1" else "dependents" for n in o.A if o.type[n] == "P1" or o.is_d[n]}
        seen = {n: g for n, g in group.items() if T.manifest_fault.get(n) != "404"}
        times = defaultdict(list)
        for n in seen:
            times[T.pkgs[n]["account"]].append(o.created[n])
        for v in times.values():
            v.sort()
        half = CFG["evidence"]["npm_user"]["burst_window_hours"] * 3600 // 2
        count = {}
        for n in seen:
            ts, t = times[T.pkgs[n]["account"]], o.created[n]
            count[n] = bisect.bisect_right(ts, t + half) - bisect.bisect_left(ts, t - half)
        thr = {g: o.threshold([count[n] for n in seen if seen[n] == g and o.year[n] < REF_YEAR], 0.99)
               for g in ("g3", "dependents")}
        burst = {n for n in seen if thr[seen[n]] is not None and count[n] > thr[seen[n]]}
        mal = set(T.mal)
        want = Counter()
        for n in o.A:
            if marked[n] or n in mal or n in burst:
                continue
            for t in o.dep_multi[n]:
                if o.type[t] == "P1":
                    want[t] += 1
        g3 = [n for n in o.A if o.type[n] == "P1"]
        obtained = {n: int(got.loc[n, "fan_in_sin_evidencia"]) for n in g3}
        expected = {n: want[n] for n in g3}
        report = (d / "reporte.md").read_text(encoding="utf-8")
        internal = pd.read_csv(d / "cuentas_internas.csv")
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        ok_e2e = (obtained == expected and m["status"] == "ok" and "Exploratorio, fuera del protocolo v1" in report
                  and "usa la evidencia como criterio" in report
                  and not any(re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", report)
                              for p in internal["publisher"]))
        diff = sum(obtained[n] != expected[n] for n in g3)
        case(103, "x2 exploratorio: Fan-In sin dependientes con evidencia externa",
             f"por paquete igual al oráculo ({n_es(len(g3))} de G3; cuentas en ráfaga {n_es(len(burst))}); rótulos; sin "
             "nombres en el reporte", f"{n_es(diff)} distintos; estado {m['status']}; lecturas: "
             f"{m['counts']['verdict_part1']} / {m['counts']['verdict_part2']}", ok_e2e)
        self.assertTrue(ok_unit and ok_e2e)

    def test_21_exploratory_x4(self):
        import x4_author_fanin as X4
        res = {}
        # ── unit checks with hand-made values ──
        loo, n = X4.loo_mean([0, 0, 1, 1, 1, -1], [1, 3, 2, 4, 6, 9])
        res["Promedio de los demás en grupos chicos"] = (np.allclose(loo[:5], [3, 1, 5, 4, 3]) and np.isnan(loo[5])
                                                         and n.tolist() == [2, 2, 3, 3, 3, 0])
        i1 = X4.icc_anova([0, 0, 1, 1], [1, 1, 3, 3])["icc"]
        i2 = X4.icc_anova([0, 0, 1, 1], [1, 3, 1, 3])["icc"]
        i3 = X4.icc_anova([0, 0, 1, 1, 1], [0, 2, 4, 4, 4])
        res["ICC a mano: 1, −1 y 19/22"] = (abs(i1 - 1) < 1e-12 and abs(i2 + 1) < 1e-12
                                            and abs(i3["icc"] - 19 / 22) < 1e-12 and abs(i3["msb"] - 10.8) < 1e-12
                                            and abs(i3["msw"] - 2 / 3) < 1e-12 and abs(i3["n0"] - 2.4) < 1e-12)
        g = np.random.default_rng(1)
        grp = np.repeat(np.arange(300), 10)
        y_eff = g.normal(0, 1, 300)[grp] + g.normal(0, 1, 3000)
        y_null = g.normal(0, 1, 3000)
        ie = X4.icc_anova(grp, y_eff)["icc"]
        pe, _ = X4.null_dist(grp, y_eff, np.zeros(3000, int), np.random.default_rng(2), 200, with_rho=False)
        i0 = X4.icc_anova(grp, y_null)["icc"]
        p0, _ = X4.null_dist(grp, y_null, np.zeros(3000, int), np.random.default_rng(2), 200, with_rho=False)
        res["Efecto conocido (ICC 0,5) y sin efecto"] = (0.40 <= ie <= 0.60 and ie > pe.max()
                                                        and np.percentile(p0, 0.5) <= i0 <= np.percentile(p0, 99.5))
        strata = np.array([0, 0, 0, 1, 1, 2])
        p1 = X4.permute_within(strata, np.random.default_rng(5))
        p2 = X4.permute_within(strata, np.random.default_rng(5))
        res["Permutación dentro del año"] = (sorted(p1.tolist()) == list(range(6)) and (strata[p1] == strata).all()
                                            and (p1 == p2).all())
        rd = X4.reading
        res["Lectura en los bordes"] = (rd((0.0, 0.1), (0.1, 0.2)) == "el autor no explica más que el perfil"
                                        and rd((1e-9, 0.1), (-0.1, 0.2)) == "el autor explica más que el perfil del paquete"
                                        and rd((0.01, 0.1), (0.001, 0.2)) == "el autor explica más que todo lo anterior")
        cl = np.repeat(np.arange(40), 5)
        yv = np.arange(200, dtype=float)
        b1 = X4.cluster_boot(cl, yv, {"a": yv * 2, "b": -yv}, np.random.default_rng(3), 50)
        b2 = X4.cluster_boot(cl, yv, {"a": yv * 2, "b": -yv}, np.random.default_rng(3), 50)
        res["Bootstrap por cuenta: semilla y casos exactos"] = (np.array_equal(b1["a"], b2["a"])
                                                                and np.allclose(b1["a"], 1) and np.allclose(b1["b"], -1))
        ok_unit = all(res.values())
        case(104, "x4: promedio de los demás, ICC, permutación, bootstrap y lectura (valores a mano)",
             "todo según lo calculado a mano", "; ".join(f"{k}: {'ok' if v else 'NO'}" for k, v in res.items()), ok_unit)

        # ── end to end on the synthetic root, against a plain-Python oracle ──
        c = copy_root("x4")
        run_stage("x3_same_author_fanin.py", c)
        run_stage("x4_author_fanin.py", c)
        d = c / "data" / "exploration" / "fanin_explain" / "x4_autor"
        got = pd.read_parquet(d / "x4_paquetes.parquet").set_index("name")
        icc_got = pd.read_csv(d / "icc.csv", encoding="utf-8")
        o, T = self.o, self.T
        acct = {n: T.pkgs[n]["account"] for n in o.A if T.manifest_fault.get(n) != "404"}
        parts = defaultdict(lambda: [0, 0, 0])
        for n in o.A:
            for t in o.dep_multi[n]:
                if o.type[t] == "P1":
                    if n in acct and t in acct:
                        parts[t][0 if acct[n] == acct[t] else 1] += 1
                    else:
                        parts[t][2] += 1
        g3 = [n for n in o.A if o.type[n] == "P1"]
        pops = {"principal": {t: parts[t][1] for t in g3 if parts[t][1] >= 1},
                "secundaria": {t: o.f[t] for t in g3 if t in acct}}

        def oracle(F, key_of):
            groups = defaultdict(list)
            for t, v in F.items():
                groups[key_of(t)].append((t, math.log10(v)))
            loo, ys = {}, []
            for members in groups.values():
                if len(members) < 2:
                    continue
                s = sum(v for _, v in members)
                for t, v in members:
                    loo[t] = (s - v) / (len(members) - 1)
                ys.append([v for _, v in members])
            N = sum(len(m) for m in ys)
            k = len(ys)
            if k < 2:
                return loo, float("nan")
            grand = sum(sum(m) for m in ys) / N
            ssb = sum(len(m) * (sum(m) / len(m) - grand) ** 2 for m in ys)
            ssw = sum(sum((v - sum(m) / len(m)) ** 2 for v in m) for m in ys)
            msb, msw = ssb / (k - 1), ssw / (N - k)
            n0 = (N - sum(len(m) ** 2 for m in ys) / N) / (k - 1)
            return loo, (msb - msw) / (msb + (n0 - 1) * msw)
        ok_e2e, detail = True, []
        for key, F in pops.items():
            for grouping, key_of, col in (("cuenta", lambda t: acct[t], "loo_cuenta"),
                                          ("cuenta × año", lambda t: (acct[t], o.year[t]), "loo_cuenta_anio")):
                loo, icc_o = oracle(F, key_of)
                gl = got[f"{col}_{key}"]
                same_loo = all((t in loo and abs(gl[t] - loo[t]) < 1e-9) or (t not in loo and pd.isna(gl[t]))
                               for t in F) and int(gl.notna().sum()) == len(loo)
                row = icc_got[(icc_got["poblacion"] == key) & (icc_got["agrupacion"] == grouping)
                              & (icc_got["variante"] == "base")]
                same_icc = len(row) == 1 and ((math.isnan(icc_o) and pd.isna(row["icc"].iloc[0]))
                                              or abs(row["icc"].iloc[0] - icc_o) < 1e-9)
                ok_e2e &= same_loo and same_icc
                detail.append(f"{key}, {grouping}: ICC {d_es(icc_o)} {'=' if same_icc else '≠'}; promedios "
                              f"{'iguales' if same_loo else 'distintos'}")
        report = (d / "reporte.md").read_text(encoding="utf-8")
        internal = pd.read_csv(d / "cuentas_internas.csv")
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        ok_e2e &= (m["status"] == "ok" and "Exploratorio, fuera del protocolo v1" in report
                   and all((d / f).exists() for f in ("x4_correlaciones.png", "x4_cuenta_loglog.png",
                                                      "x4_icc_permutacion.png"))
                   and not any(re.search(r"(?<![\w-])" + re.escape(p) + r"(?![\w-])", report)
                               for p in internal["publisher"]))
        case(105, "x4 exploratorio: Fan-In según la cuenta", "promedios de los demás y ICC iguales al oráculo en las dos "
             "poblaciones y las dos agrupaciones; rótulo; 3 gráficos; sin nombres",
             "; ".join(detail) + f"; estado {m['status']}; lectura: {m['counts']['verdict']}", ok_e2e)
        self.assertTrue(ok_unit and ok_e2e)

    def test_22_exploratory_x5_block_b(self):
        from scipy.stats import rankdata
        import x5_author_confirmation as X5
        res = {}
        # ── unit checks with hand-made values ──
        g = np.random.default_rng(11)
        x, yv = g.normal(size=500), g.normal(size=500)
        yv = yv + 0.5 * x
        r2, _ = X5.ols_r2(x[:, None], yv)
        res["R² con una variable = r²"] = abs(r2 - np.corrcoef(x, yv)[0, 1] ** 2) < 1e-12
        grp = np.repeat(np.arange(300), 10)
        X = g.normal(size=(3000, 3))
        y_eff = g.normal(0, 1, 300)[grp] + g.normal(0, 1, 3000)
        y_null = g.normal(0, 1, 3000)
        ok_planted = True
        for yy, expect in ((y_eff, True), (y_null, False)):
            loo = (np.bincount(grp, weights=yy)[grp] - yy) / 9
            r0, r1, res0 = X5.rank_regression(X, loo, yy)
            perm = X5.dr2_null(X5.rank_cols(X), rankdata(yy), r0, grp, yy, np.random.default_rng(5), 200)
            ok_planted &= ((r1 - r0) > perm.max()) == expect and (r1 - r0) >= 0
        res["ΔR² frente a cuentas permutadas: con efecto sí, sin efecto no"] = ok_planted
        # B2 on a hand-made graph: accounts a = {p1, p2}, b = {d1, d2}, c = {e1}, w = {w1, w2}, z not observed
        src = np.array([2, 3, 4, 4, 5, 1, 6, 7])
        dst = np.array([0, 1, 0, 0, 1, 0, 0, 0])
        code = np.array([0, 0, 1, 1, 2, -1, 3, 3])
        tgt = np.array([True, True, False, False, False, False, False, False])
        fb2, lost = X5.exclusive_account_fan_in(src, dst, code, tgt)
        res["Fan-In B2 a mano: p1 = 2, p2 = 0, 1 arista perdida"] = fb2[:2].tolist() == [2, 0] and lost == 1
        cl = np.array([0, 0, 0, 1, 2, 2])
        idx = X5.cluster_index(cl, np.random.default_rng(2))
        sizes = Counter(cl[idx].tolist())
        res["Bootstrap por cuenta: grupos completos"] = all(v % Counter(cl.tolist())[k] == 0 for k, v in sizes.items())
        sy = X5.synthesis
        res["Regla de síntesis"] = (sy(True, None, True).startswith("síntesis pendiente de A1")
                                    and sy(True, True, True) == "confirmado"
                                    and sy(True, True, False) == "confirmado en parte, sin B1"
                                    and sy(True, False, True) == "confirmado en parte"
                                    and sy(False, True, False) == "confirmado en parte"
                                    and sy(False, False, True) == "no confirmado")
        res["Lecturas B1 y criterio doble"] = (
            X5.b1_reading(0.01, 0.001, 0.2, 0.01) == "el autor agrega algo más allá del perfil"
            and X5.b1_reading(0.0005, 0.001, 0.2, 0.01).startswith("el autor agrega algo en parte")
            and X5.b1_reading(0.0005, 0.001, 0.005, 0.01) == "el autor no agrega más allá del perfil"
            and X5.dual_reading({"cond_i": True, "cond_ii": False}, "sin X").startswith("x4 se sostiene en parte")
            and X5.dual_reading({"cond_i": False, "cond_ii": False}, "sin X") == "x4 no se sostiene sin X")
        tmpd = STATE["tmp"] / "x5_freeze"
        tmpd.mkdir()
        h1, s1 = X5.freeze_readings(tmpd)
        h2, s2 = X5.freeze_readings(tmpd)
        (tmpd / X5.LECTURAS).write_text(X5.READING + "x", encoding="utf-8")
        try:
            X5.freeze_readings(tmpd)
            refused = False
        except SystemExit:
            refused = True
        res["Lecturas congeladas: se escriben, se verifican y un cambio se rechaza"] = (h1 == h2 and s1 == "escritas ahora"
                                                                                        and s2 == "verificadas" and refused)
        ok_unit = all(res.values())
        case(106, "x5 bloque B: R² sobre rangos, ΔR² frente a permutación, Fan-In B2, síntesis y lecturas congeladas",
             "todo según lo calculado a mano", "; ".join(f"{k}: {'ok' if v else 'NO'}" for k, v in res.items()), ok_unit)

        # ── end to end on the synthetic root ──
        c = copy_root("x5")
        run_stage("x3_same_author_fanin.py", c)
        run_stage("x5_author_confirmation.py", c, "--bloque", "B", "--n-boot", "40", "--n-perm", "40")
        d = c / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion"
        got = pd.read_parquet(d / "b_paquetes.parquet").set_index("name")
        o, T, sig = self.o, self.T, self.sig
        acct = {n: T.pkgs[n]["account"] for n in o.A if T.manifest_fault.get(n) != "404"}
        other = Counter()
        for n in o.A:
            for t in o.dep_multi[n]:
                if o.type[t] == "P1" and n in acct and t in acct and acct[n] != acct[t]:
                    other[t] += 1
        principal = {t for t in o.A if o.type[t] == "P1" and other[t] >= 1}
        uses = defaultdict(set)
        for n in o.A:
            for t in o.dep_multi[n]:
                if t in principal and n in acct and acct[n] != acct[t]:
                    uses[(acct[n], acct[t])].add(t)
        fb2 = Counter()
        for (b, a), ts in uses.items():
            if len(ts) == 1:
                fb2[next(iter(ts))] += 1
        size = Counter(acct[t] for t in principal)
        # burst accounts by brute force (stage 4's definition)
        group = {n: "g3" if o.type[n] == "P1" else "dependents" for n in o.A if o.type[n] == "P1" or o.is_d[n]}
        seen = {n: gg for n, gg in group.items() if T.manifest_fault.get(n) != "404"}
        times = defaultdict(list)
        for n in seen:
            times[T.pkgs[n]["account"]].append(o.created[n])
        for v in times.values():
            v.sort()
        half = CFG["evidence"]["npm_user"]["burst_window_hours"] * 3600 // 2
        cnt = {n: bisect.bisect_right(times[T.pkgs[n]["account"]], o.created[n] + half)
               - bisect.bisect_left(times[T.pkgs[n]["account"]], o.created[n] - half) for n in seen}
        thr = {gg: o.threshold([cnt[n] for n in seen if seen[n] == gg and o.year[n] < REF_YEAR], 0.99)
               for gg in ("g3", "dependents")}
        burst_acc = {T.pkgs[n]["account"] for n in seen if thr[seen[n]] is not None and cnt[n] > thr[seen[n]]}
        ok_b2 = all(int(got.loc[t, "F_B2"]) == fb2[t] for t in principal)
        ok_size = all(int(got.loc[t, "n_cuenta"]) == size[acct[t]] for t in principal)
        ok_burst = all(bool(got.loc[t, "cuenta_en_rafaga"]) == (acct[t] in burst_acc) for t in principal)
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        report = (d / "reporte.md").read_text(encoding="utf-8")
        ok_e2e = (ok_b2 and ok_size and ok_burst and m["status"] == "ok" and "síntesis pendiente de A1" in report
                  and (d / "lecturas_fijadas.md").exists() and X5.READING.split("\n", 2)[2] in report)
        (d / "lecturas_fijadas.md").write_text(X5.READING.replace("Semilla", "semilla"), encoding="utf-8")
        p = run_stage("x5_author_confirmation.py", c, "--bloque", "B", "--n-boot", "5", "--n-perm", "5", check=False)
        ok_e2e &= p.returncode != 0 and "cambiaron" in (p.stderr + p.stdout)
        case(107, "x5 bloque B de punta a punta", "Fan-In B2, tamaño de cuenta y cuentas en ráfaga iguales al oráculo; "
             "síntesis pendiente de A1; un cambio en las lecturas detiene el script",
             f"B2 {'igual' if ok_b2 else 'distinto'}; tamaños {'iguales' if ok_size else 'distintos'}; ráfaga "
             f"{'igual' if ok_burst else 'distinta'}; estado {m['status']}; cambio rechazado: "
             f"{'sí' if p.returncode != 0 else 'no'}", ok_e2e)
        self.assertTrue(ok_unit and ok_e2e)

    def test_23_exploratory_x5_block_a2(self):
        import x5_author_confirmation as X5
        res = {}
        s, c = X5.earlier_mean([0, 0, 0, 0, 1, 1], [10, 20, 20, 30, 5, 5], [1, 2, 3, 4, 7, 8])
        res["Anteriores con empates, por cuenta"] = (s.tolist() == [0, 1, 1, 6, 0, 0] and c.tolist() == [0, 1, 1, 3, 0, 0])
        # rows p1 (t=1), p2 (t=2), p3 (t=3) of one account; F = 3, 1, 1; dependents d1 -> p1, p2; d2 -> p1; d3 -> p3, p1
        corr, worst = X5.shared_correction([0, 0, 0], [1, 2, 3], [3, 1, 1], [0, 1, 0, 2, 0], [10, 10, 11, 12, 12], 20)
        want = [0.0, math.log10(4) - math.log10(3), math.log10(4) - math.log10(3)]
        pred2 = (math.log10(4) - corr[1]) / 1
        pred3 = (math.log10(4) + math.log10(2) - corr[2]) / 2
        res["Sin compartidos, a mano"] = (np.allclose(corr, want, atol=1e-12) and abs(pred2 - math.log10(3)) < 1e-12
                                          and abs(pred3 - (math.log10(3) + math.log10(2)) / 2) < 1e-12 and worst >= 0)
        res["Lectura con dos ponderaciones"] = (
            X5.a2_final("el autor predice más que el perfil del paquete", "el autor predice más que el perfil del paquete")
            == "el autor predice más que el perfil del paquete"
            and X5.a2_final("el autor predice más que el perfil del paquete", "el autor no predice más que el perfil")
            == "depende del peso de los años"
            and X5.a2_reading((0.01, 0.1), (0.001, 0.2)) == "el autor predice más que todo lo anterior"
            and X5.a2_reading((0.0, 0.1), (0.1, 0.2)) == "el autor no predice más que el perfil")
        g = np.random.default_rng(4)
        yr, Fv, xv = g.integers(0, 3, 300), g.random(300), g.random(300)
        out = X5.year_rhos(yr, Fv, {"x": xv})
        res["ρ por año igual a Spearman en cada año"] = np.allclose(
            out["x"][0], [spearmanr_local(xv[yr == k], Fv[yr == k]) for k in range(3)], atol=1e-12)
        ok_unit = all(res.values())
        case(108, "x5 bloque A2: anteriores con empates, sin compartidos a mano, lectura y ρ por año",
             "todo según lo calculado a mano", "; ".join(f"{k}: {'ok' if v else 'NO'}" for k, v in res.items()), ok_unit)

        # ── end to end against a plain-Python oracle ──
        cr = copy_root("x5a2")
        run_stage("x3_same_author_fanin.py", cr)
        run_stage("x5_author_confirmation.py", cr, "--bloque", "A2", "--n-boot", "30")
        d = cr / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion"
        got = pd.read_parquet(d / "a2_paquetes.parquet").set_index("name")
        o, T = self.o, self.T
        acct = {n: T.pkgs[n]["account"] for n in o.A if T.manifest_fault.get(n) != "404"}
        other = Counter()
        edges_into = defaultdict(Counter)              # q -> {dependent: multiplicity}, other-author only
        for n in o.A:
            for t in o.dep_multi[n]:
                if o.type[t] == "P1" and n in acct and t in acct and acct[n] != acct[t]:
                    other[t] += 1
                    edges_into[t][n] += 1
        principal = [t for t in o.A if o.type[t] == "P1" and other[t] >= 1]
        by_acc = defaultdict(list)
        for t in principal:
            by_acc[acct[t]].append(t)
        want_pred, want_excl = {}, {}
        for p in principal:
            earlier = [q for q in by_acc[acct[p]] if o.created[q] < o.created[p]]
            if not earlier:
                continue
            deps_p = set(edges_into[p])
            want_pred[p] = sum(math.log10(other[q]) for q in earlier) / len(earlier)
            want_excl[p] = sum(math.log10(1 + other[q] - sum(m for dd, m in edges_into[q].items() if dd in deps_p))
                               for q in earlier) / len(earlier)
        same_set = set(got.index) == set(want_pred)
        ok_pred = same_set and all(abs(got.loc[p, "predictor"] - v) < 1e-12 for p, v in want_pred.items())
        ok_excl = same_set and all(abs(got.loc[p, "predictor_sin_compartidos"] - v) < 1e-12 for p, v in want_excl.items())
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        report = (d / "reporte.md").read_text(encoding="utf-8")
        ok_e2e = ok_pred and ok_excl and m["status"] == "ok" and "Lectura A2:" in report and \
            "síntesis pendiente de A1" in report
        # seen-after variants: eligible counts against the oracle, and the fixed sentence in the report
        state = json.loads((d / "bloques.json").read_text(encoding="utf-8"))["bloques"]["A2"]["post_hoc"]
        marked = {n for n in principal if bool(self.sig.loc[n, "mark_direct"] or self.sig.loc[n, "mark_propagated"])}

        def eligible(keep):
            k = [t for t in principal if keep(t)]
            by = defaultdict(list)
            for t in k:
                by[acct[t]].append(t)
            return sum(1 for t in k if any(o.created[q] < o.created[t] for q in by[acct[t]]))
        want_ph = {"sin_2024": eligible(lambda t: o.year[t] != 2024), "sin_marcados": eligible(lambda t: t not in marked)}
        got_ph = {k: state[k]["elegibles"] for k in want_ph}
        ok_ph = got_ph == want_ph and "Estas variantes no cambian ninguna lectura ni la síntesis" in report
        ok_e2e &= ok_ph
        case(110, "x5 A2, visto después: sin 2024 y sin los marcados", f"elegibles {want_ph}; frase fija en el reporte",
             f"elegibles {got_ph}; frase {'presente' if ok_ph else 'ausente o distinta'}", ok_ph)
        case(109, "x5 bloque A2 de punta a punta", f"predictor y predictor sin compartidos iguales al oráculo en "
             f"{n_es(len(want_pred))} paquetes", f"predictor {'igual' if ok_pred else 'distinto'}; sin compartidos "
             f"{'igual' if ok_excl else 'distinto'}; estado {m['status']}", ok_e2e)
        self.assertTrue(ok_unit and ok_e2e)

    def test_24_exploratory_x5_block_c2(self):
        import x5_author_confirmation as X5
        hand = pd.DataFrame({"tramo": [1, 1, 1, 2, 2], "name": list("abcde"), "publisher": ["X", "X", "Y", "X", np.nan]})
        rows = {r["tramo"]: r for r in X5.c2_counts(hand)}
        ok_unit = (rows[1]["cuentas_con_2_o_mas"] == 1 and rows[1]["paquetes_en_esas_cuentas"] == 2
                   and rows[2]["cuentas_con_2_o_mas"] == 0 and rows[2]["sin_cuenta"] == 1
                   and rows["muestra entera"]["cuentas_con_2_o_mas"] == 1
                   and rows["muestra entera"]["paquetes_en_esas_cuentas"] == 3
                   and rows["muestra entera"]["cuentas_en_mas_de_un_tramo"] == 1)
        case(111, "x5 C2: conteo de cuentas en una muestra armada a mano", "tramo 1: 1 cuenta con 2; tramo 2: 0 y 1 sin "
             "cuenta; muestra entera: 1 cuenta con 3, en 2 tramos", "igual" if ok_unit else "distinto", ok_unit)
        # end to end: a sample of synthetic packages (one written with an empty name) and a hand-made 2c file
        cr = copy_root("x5c")
        run_stage("x3_same_author_fanin.py", cr)
        o, T = self.o, self.T
        nu3 = pd.read_parquet(out(cr, "03c_npm_user") / "npm_user.parquet", columns=["name", "status", "publisher"])
        in3c = set(nu3.loc[(nu3["status"] == "ok") & nu3["publisher"].notna(), "name"])
        p2 = [n for n in o.A if o.type[n] == "P2" and n not in in3c][:15]
        g3 = [n for n in o.A if o.type[n] == "P1"][:25]
        names = g3 + p2
        partner = STATE["tmp"] / "partner_c2"
        pd_dir = partner / "data" / "sample_jtmetrics"           # her folder name since e46728a
        pd_dir.mkdir(parents=True)
        samp = pd.DataFrame({"tramo": [1 + i % 3 for i in range(len(names))], "order": range(1, len(names) + 1),
                             "name": names})
        samp.to_csv(pd_dir / "attempts.csv", index=False)
        s2 = samp.copy()
        s2.loc[0, "name"] = ""
        s2.to_csv(pd_dir / "sample.csv", index=False)
        d2c = out(cr, "g1_extension") / "2c_npm_user"
        d2c.mkdir(parents=True)
        pd.DataFrame({"name": p2, "status": "ok", "publisher": [T.pkgs[n]["account"] for n in p2]}).to_parquet(
            d2c / "npm_user.parquet", index=False)
        run_stage("x5_author_confirmation.py", cr, "--bloque", "C", "--entrada-companera", str(partner))
        got = pd.read_csv(cr / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion" /
                          "c2_muestra_cuentas.csv", keep_default_na=False)
        pub = {n: T.pkgs[n]["account"] for n in names if n in in3c or n in set(p2)}
        oracle = pd.DataFrame({"tramo": samp["tramo"], "name": names, "publisher": [pub.get(n, np.nan) for n in names]})
        want = pd.DataFrame(X5.c2_counts(oracle))
        ok_e2e = all(int(got.loc[i, c]) == int(want.loc[i, c]) for i in range(len(want))
                     for c in ("muestra", "con_cuenta", "cuentas_con_2_o_mas", "paquetes_en_esas_cuentas"))
        blocks = json.loads((cr / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion" /
                             "bloques.json").read_text(encoding="utf-8"))
        ok_e2e &= blocks["bloques"]["C"]["carpeta_muestra"] == "data/sample_jtmetrics"
        case(112, "x5 C2 de punta a punta (3c y 2c armado; un nombre vacío recuperado)", "conteos iguales al oráculo",
             "iguales" if ok_e2e else "distintos", ok_e2e)
        self.assertTrue(ok_unit and ok_e2e)

    def test_17_lift(self):
        lift = sc.lift_of(0.4, 0.1)
        dec = sc.lift_decisions(lift, [5.0, 3.0, 10.0])
        ok = abs(lift - 4.0) < 1e-12 and dec == {"5.0": False, "3.0": True, "10.0": False}
        ok &= sc.lift_of(0.5, 0.0) == np.inf and sc.lift_decisions(np.inf, [5.0]) == {"5.0": True}
        case(29, "D1(b) con lift 4 (entre 3 y 5)", "se adopta con 3; no con 5 ni con 10",
             ", ".join(f"{d_es(float(k), 0)}: {'sí' if v else 'no'}" for k, v in dec.items()), ok)
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
