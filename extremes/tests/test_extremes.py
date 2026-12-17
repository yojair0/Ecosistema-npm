"""Tests of the extremes study, on hand-made data with known results. Run with:
    python -m unittest discover -s extremes/tests -v

The end-to-end class builds a small root and a partner checkout, serves tarballs and manifests from a local
HTTP server (a 404, a 429 that then answers, a corrupt gzip, a capitalised name, a version different from
the graph's, two packages over 50 MB in the profile), and checks every script against pure-Python oracles.
"""
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import numpy as np
import pandas as pd

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
import ext_common as E  # noqa: E402
import rules as R  # noqa: E402

CONFIG = "6 tramos, con pico"
EDGES = [1, 4, 19, 70, 207, 502]
REG = "https://registry.npmjs.org"
EMAIL = "secret.person@example.org"
ACC_A = "acct-alpha"


# ── unit tests of rules.py ─────────────────────────────────────────────
class TestFence(unittest.TestCase):
    def test_exact_border(self):
        # Q1 = 1 and Q3 = 4 in natural scale: the cut is 4 * 4^1.5 = 32; 32 is not extreme, 33 is
        vals = [1, 1, 1, 1, 4, 4, 4, 4]
        fe, q1, q3 = R.fence_log(vals)
        self.assertAlmostEqual(q1, 0.0)
        self.assertAlmostEqual(q3, math.log10(4))
        self.assertAlmostEqual(10 ** fe, 32.0, places=9)
        self.assertEqual(list(R.extreme_mask([32, 33, 31.9], fe)), [False, True, False])

    def test_known_values(self):
        vals = [10, 100, 1000, 10000, 100000]          # log10: 1..5; Q1 2, Q3 4; cut 4 + 3 = 7
        fe, q1, q3 = R.fence_log(vals)
        self.assertEqual((q1, q3), (2.0, 4.0))
        self.assertAlmostEqual(fe, 7.0)
        self.assertAlmostEqual(R.fence_log(vals, k=3.0)[0], 10.0)

    def test_nonpositive_ignored(self):
        a = R.fence_log([10, 100, 1000, 10000, 100000])
        b = R.fence_log([0, -5, np.nan, 10, 100, 1000, 10000, 100000])
        self.assertEqual(a, b)
        self.assertEqual(list(R.extreme_mask([0, -1, np.nan], 0.0)), [False, False, False])

    def test_weighted_quantile(self):
        # equal weights: cumulative midpoints .125 .375 .625 .875 -> median 2.5 (Hazen)
        self.assertAlmostEqual(R.wquantile_mid([4, 1, 3, 2], [1, 1, 1, 1], 0.5), 2.5)
        self.assertAlmostEqual(R.wquantile_mid([1, 2, 3, 4], [1, 1, 1, 1], 0.125), 1.0)
        # a heavier value pulls the quantile: weights 1 1 1 5 -> midpoints .0625 .1875 .3125 .6875
        self.assertAlmostEqual(R.wquantile_mid([1, 2, 3, 4], [1, 1, 1, 5], 0.5), 3 + (0.5 - 0.3125) / 0.375)

    def test_draw_and_top(self):
        names = [f"n{i:02d}" for i in range(50)]
        a = R.draw_names(list(reversed(names)), 10, 99)
        b = R.draw_names(names, 10, 99)
        self.assertEqual(a, b)                          # the candidates are sorted first
        self.assertEqual(a, sorted(a))
        self.assertEqual(len(set(a)), 10)
        idx = np.sort(np.random.default_rng(99).choice(50, 10, replace=False))
        self.assertEqual(a, [names[i] for i in idx])
        self.assertEqual(R.draw_names(names[:5], 10, 1), names[:5])
        self.assertEqual(R.top_names(["b", "a", "c"], [5, 5, 7], 2), ["c", "a"])

    def test_wilson(self):
        lo, hi = R.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.4038, places=4)
        self.assertAlmostEqual(hi, 0.5962, places=4)
        self.assertAlmostEqual(R.wilson(0, 10)[0], 0.0)


class TestCategories(unittest.TestCase):
    CASES = {
        "package/node_modules/a/index.min.js": "third_party", "package/vendor/x.js": "third_party",
        "package/bower_components/b/b.css": "third_party", "package/third_party/z.c": "third_party",
        "package/test/types.d.ts": "tests", "package/src/foo.test.js": "tests", "package/lib/a.spec.ts": "tests",
        "package/__tests__/a.js": "tests", "package/fixtures/data.json": "tests",
        "package/dist/index.d.ts.map": "source_maps", "package/dist/index.js.map": "source_maps",
        "package/index.d.ts": "types", "package/index.d.mts": "types", "package/lib/a.js.flow": "types",
        "package/dist/app.min.js": "minified", "package/dist/app-min.js": "minified",
        "package/dist/app.min.css": "minified", "package/build/x.wasm": "binaries", "package/bin/x.node": "binaries",
        "package/a.tgz": "binaries", "package/assets/logo.png": "media", "package/fonts/a.woff2": "media",
        "package/doc.pdf": "media", "package/locales/es.js": "data", "package/data/x.json": "data",
        "package/x.yml": "data", "package/package.json": "other", "package/docs/guide.js": "docs",
        "package/README": "docs", "package/LICENSE": "docs", "package/CHANGELOG.md": "docs",
        "package/notes.txt": "docs", "package/styles/main.css": "styles", "package/a.scss": "styles",
        "package/index.js": "code", "package/src/App.tsx": "code", "package/x.vue": "code",
        "package/Makefile": "other", "package/.npmignore": "other", "package/x.sh": "other",
        "index.js": "code",
    }

    def test_cases(self):
        for path, cat in self.CASES.items():
            self.assertEqual(R.category(path), cat, path)
        self.assertEqual(len(self.CASES), 41)


class TestSameModule(unittest.TestCase):
    def test_module_key(self):
        for p in ("package/dist/cjs/foo.js", "package/dist/esm/foo.mjs", "package/dist/umd/foo.min.js",
                  "package/src/foo.ts"):
            self.assertEqual(R.module_key(p), "foo", p)
        self.assertEqual(R.module_key("package/cjs/react.development.js"),
                         R.module_key("package/cjs/react.production.min.js"))
        self.assertNotEqual(R.module_key("package/a/index.js"), R.module_key("package/b/index.js"))

    def test_r1(self):
        files = [("package/dist/cjs/foo.js", 1000, "code"), ("package/dist/esm/foo.mjs", 900, "code"),
                 ("package/dist/umd/foo.min.js", 400, "minified"), ("package/src/foo.ts", 800, "code"),
                 ("package/lib/bar.js", 1000, "code"), ("package/bar.js", 100, "code")]   # 10% < 20%: no copy
        r = R.r1(files)
        self.assertEqual(r["r1_repeated_modules"], 1)
        self.assertEqual(r["r1_repeated_bytes"], 900 + 800)
        self.assertEqual((r["r1_with_src"], r["r1_build_only"], r["r1"]), (1, 0, True))
        self.assertEqual(R.r1_repeated_paths(files), {"package/dist/esm/foo.mjs", "package/src/foo.ts"})
        self.assertFalse(R.r1([("package/lib/bar.js", 1000, "code"), ("package/bar.js", 100, "code")])["r1"])

    def test_r2(self):
        r = R.r2([("package/vendor/jquery-1.11.3.js", 500), ("package/vendor/jquery-3.6.0.js", 600),
                  ("package/es2015/index.js", 10), ("package/esm2020/index.js", 10)])
        self.assertEqual((r["r2_paths"], r["r2_extra_bytes"], r["r2"]), (1, 500.0, True))
        self.assertFalse(R.r2([("package/es2015/index.js", 10)])["r2"])

    def test_r3(self):
        files = [("package/node_modules/a/package.json", "1.0.0"), ("package/node_modules/a/index.js", None),
                 ("package/node_modules/b/node_modules/a/package.json", "2.0.0"),
                 ("package/node_modules/b/package.json", "1.2.0"),
                 ("package/node_modules/@s/c/package.json", "3.0.0"), ("package/node_modules/loose.js", None)]
        r = R.r3(files)
        self.assertEqual((r["r3_packages"], r["r3_multi_paths"], r["r3_multi_versions"], r["r3"]), (3, 1, 1, True))
        self.assertEqual(R.nm_package("package/node_modules/@s/c/package.json"), ("node_modules/@s/c", "@s/c"))
        self.assertEqual(R.nm_package("package/node_modules/loose.js"), (None, None))
        self.assertTrue(R.is_nm_manifest("package/node_modules/b/node_modules/a/package.json"))
        self.assertFalse(R.is_nm_manifest("package/node_modules/a/lib/package.json"))
        self.assertEqual(R.nm_version(b'{"version": "1.2.3"}'), "1.2.3")
        self.assertIsNone(R.nm_version(b"not json"))

    def test_r4(self):
        r = R.r4([(10, "h1"), (10, "h1"), (10, "h1"), (5, "h2"), (7, "h3"), (7, "h3"), (0, "h4"), (0, "h4")])
        self.assertEqual((r["r4_groups"], r["r4_files"], r["r4_repeated_bytes"]), (2, 5, 27.0))
        self.assertTrue(R.same_module_several_versions({"r1": False}, {"r2": False}, {"r3": True}))


# ── synthetic data ─────────────────────────────────────────────────────
def make_tgz(members):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for path, kind, data in members:
            ti = tarfile.TarInfo(path)
            if kind == "dir":
                ti.type = tarfile.DIRTYPE
                tf.addfile(ti)
            elif kind == "symlink":
                ti.type, ti.linkname = tarfile.SYMTYPE, data
                tf.addfile(ti)
            else:
                ti.size = len(data)
                tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


RICH = [("package/package.json", "file", b'{"name": "rich", "version": "1.0.0"}', None),
        ("package/dist", "dir", None, None),
        ("package/dist/cjs/foo.js", "file", b"a" * 1000, None),
        ("package/dist/esm/foo.mjs", "file", b"b" * 900, None),
        ("package/dist/umd/foo.min.js", "file", b"c" * 400, None),
        ("package/src/foo.ts", "file", b"d" * 800, None),
        ("package/vendor/jquery-1.11.3.js", "file", b"e" * 500, None),
        ("package/vendor/jquery-3.6.0.js", "file", b"f" * 600, None),
        ("package/node_modules/a/package.json", "file", b'{"version": "1.0.0"}', "1.0.0"),
        ("package/node_modules/a/index.js", "file", b"g" * 30, None),
        ("package/node_modules/b/package.json", "file", b'{"version": "1.2.0"}', "1.2.0"),
        ("package/node_modules/b/node_modules/a/package.json", "file", b'{"version": "2.0.0"}', "2.0.0"),
        ("package/test/x.test.js", "file", b"h" * 70, None),
        ("package/a/dup.txt", "file", b"same content", None),
        ("package/b/dup.txt", "file", b"same content", None),
        ("package/link", "symlink", "index.js", None)]


def spec(name):
    """(path, kind, content, version read from node_modules) of the tarball of each package."""
    if name.split("/")[-1] in ("p030", "p045"):
        return RICH
    body = ("// " + name + "\n").encode() * (len(name) % 7 + 1)
    return [("package/package.json", "file", json.dumps({"name": name}).encode(), None),
            ("package/lib", "dir", None, None), ("package/lib/index.js", "file", body, None),
            ("package/README.md", "file", b"# " + name.encode(), None)]


# categories of the planted files, written by hand (independent of rules.category); the two code copies of 'foo'
# that are not the largest are "repeated_builds"
RICH_CAT = {"package/package.json": "other", "package/dist/cjs/foo.js": "code",
            "package/dist/esm/foo.mjs": "repeated_builds", "package/dist/umd/foo.min.js": "minified",
            "package/src/foo.ts": "repeated_builds", "package/vendor/jquery-1.11.3.js": "third_party",
            "package/vendor/jquery-3.6.0.js": "third_party", "package/node_modules/a/package.json": "third_party",
            "package/node_modules/a/index.js": "third_party", "package/node_modules/b/package.json": "third_party",
            "package/node_modules/b/node_modules/a/package.json": "third_party", "package/test/x.test.js": "tests",
            "package/a/dup.txt": "docs", "package/b/dup.txt": "docs"}
SIMPLE_CAT = {"package/package.json": "other", "package/lib/index.js": "code", "package/README.md": "docs"}


def expected_composition(name):
    """(bytes by category, r1, r2, r3, r4 groups, r4 bytes) of the tarball of a package, by hand."""
    cats = RICH_CAT if spec(name) is RICH else SIMPLE_CAT
    out = {}
    for path, kind, data, _ in spec(name):
        if kind == "file":
            out[cats[path]] = out.get(cats[path], 0) + len(data)
    rich = spec(name) is RICH
    return out, rich, rich, rich, (1 if rich else 0), (12 if rich else 0)


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def o_spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return num / math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))


def expected_members(name):
    out = []
    for path, kind, data, ver in spec(name):
        if kind == "file":
            out.append((path, len(data), "file", hashlib.blake2b(data, digest_size=8).hexdigest(), ver))
        else:
            out.append((path, 0, kind, None, None))
    return out


def q_lin(vals, q):
    v = sorted(vals)
    h = (len(v) - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (h - lo) * (v[hi] - v[lo])


def o_fence(vals, k=1.5):
    lv = [math.log10(x) for x in vals if x is not None and not (isinstance(x, float) and math.isnan(x)) and x > 0]
    q1, q3 = q_lin(lv, 0.25), q_lin(lv, 0.75)
    return q3 + k * (q3 - q1)


def o_ext(x, fe):
    return x is not None and not (isinstance(x, float) and math.isnan(x)) and x > 0 and math.log10(x) > fe + 1e-9


def build(root, partner, seed=7):
    rng = np.random.default_rng(seed)
    NP, NZ = 320, 200
    heavy = [40, 60, 80, 120, 150, 210, 260, 300, 400, 520, 700, 900, 1500, 3000, 5000]
    pn = [f"@fam{i % 20}/p{i:03d}" if i % 5 == 0 else f"p{i:03d}" for i in range(NP)]
    pn[7] = "cappkg"
    zn = [f"z{i:03d}" for i in range(NZ)]
    names = pn + zn
    n = NP + NZ
    fe = np.floor(rng.pareto(1.3, NP) * 1.5 + 1).astype(int)
    fe[10:25] = heavy
    internal = np.array([rng.integers(0, 4) if nm.startswith("@") else 0 for nm in pn])
    year = np.concatenate([rng.integers(2012, 2027, NP), rng.integers(2012, 2027, NZ)])
    unp = np.round(10 ** rng.normal(4.6, 0.5, n))
    fc = np.maximum(1, np.round(10 ** rng.normal(1.1, 0.35, n)))
    unp[30:42] = np.round(10 ** rng.uniform(7.3, 7.6, 12))
    unp[40], unp[41] = 6e7, 9e7                               # final pass
    fc[45:60] = np.round(10 ** rng.uniform(3.0, 3.8, 15))
    fc[30], fc[31] = 5000, 7000                               # extremes by both measures
    unp[60:80], fc[60:80] = np.nan, np.nan                    # group D (before 2018)
    year[60:80] = rng.integers(2013, 2017, 20)
    unp[NP:NP + 6] = np.round(10 ** rng.uniform(7.3, 7.6, 6))  # Fan-In 0 extremes
    fc[NP + 6:NP + 12] = np.round(10 ** rng.uniform(3.0, 3.5, 6))
    latest = ["1.0.0"] * n
    for i in (30, 31, 32):
        latest[i] = "2.0.0"
    reg = [("CapPkg" if nm == "cappkg" else nm) for nm in names]
    tarball = [f"{REG}/{r}/-/{r.split('/')[-1]}-1.0.0.tgz" for r in reg]
    scope = [3 if nm.startswith("@") else 0 for nm in names]
    fan_in_ext = np.concatenate([fe, np.zeros(NZ, dtype=int)])
    fan_in = np.concatenate([fe + internal, np.zeros(NZ, dtype=int)])
    pop = pd.DataFrame({"name": names, "scope_size": scope, "created_date": [f"{y}-06-01" for y in year],
                        "created_year": year, "latest": latest, "latest_p2": ["1.0.0"] * n, "tarball": tarball,
                        "fan_in": fan_in, "fan_in_internal": fan_in - fan_in_ext, "fan_in_external": fan_in_ext,
                        "fan_out": rng.integers(0, 30, n), "fan_in_dev": rng.integers(0, 20, n),
                        "fan_out_dev": rng.integers(0, 40, n), "n_versions": rng.integers(1, 60, n),
                        "n_maintainers": rng.integers(1, 5, n), "n_keywords": rng.integers(0, 10, n),
                        "has_github": rng.random(n) < 0.6, "deprecated": rng.random(n) < 0.03,
                        "n_peer": rng.integers(0, 3, n), "n_opt": rng.integers(0, 2, n),
                        "unpacked": unp, "file_count": fc})
    d = root / "data"
    (d / "07_inclusion_packages").mkdir(parents=True)
    pop.to_parquet(d / "07_inclusion_packages" / "population_with_families.parquet", index=False)

    # 3a and 2a: ratio packages, and the group D
    tea = []
    for i in range(100, 200):
        tea.append({"name": pn[i], "version": "1.0.0", "status": "ok", "n_files": int(fc[i]),
                    "bytes_read": float(round(unp[i] * 0.3 * (1 + 0.1 * rng.normal())))})
    for i in range(60, 75):
        nf = 3000 if i in (63, 64) else 20
        br = 2e7 if i == 65 else 10000.0
        tea.append({"name": pn[i], "version": "1.0.0", "status": "ok", "n_files": nf, "bytes_read": br})
    tea.append({"name": pn[75], "version": "1.0.0", "status": "not_found", "n_files": None, "bytes_read": None})
    tea = pd.DataFrame(tea)
    for k, rows in (("tea_3a", tea[~tea["name"].isin(pn[150:200])]), ("tea_2a", tea[tea["name"].isin(pn[150:200])])):
        (root / E.PATHS[k]).parent.mkdir(parents=True, exist_ok=True)
        rows.to_parquet(root / E.PATHS[k], index=False)

    # x3 with families, x3, signals, MAL, farmfree
    ext = fe - rng.binomial(fe, 0.1)
    ext[12] = 2                                               # stops being an extreme counted only in A
    ext[90] = 0
    f = ext + internal
    u = rng.random(NP)
    otros = np.where(ext == 0, 0, np.where(u < 0.3, 0, np.where(u < 0.95, np.maximum(1, ext // 2), 0)))
    nsc = np.where((ext >= 1) & (u >= 0.95), 1, 0)
    maf = ext - otros - nsc
    solo = pd.array([True if (o == 0 and s == 0) else (False if o >= 1 else pd.NA) for o, s in zip(otros, nsc)],
                    dtype="boolean")
    inx = f >= 1
    x3dir = d / "exploration" / "fanin_explain" / "x3_familias"
    x3dir.mkdir(parents=True)
    pd.DataFrame({"name": np.array(pn)[inx], "f": f[inx], "misma_familia": internal[inx],
                  "mismo_autor_fuera": maf[inx], "otros": otros[inx], "no_se_sabe": nsc[inx],
                  "scope_size": np.array(scope[:NP])[inx], "solo_familia_o_autor": solo[inx]}).to_parquet(
        x3dir / "fanin_familia_autor.parquet", index=False)
    g3 = inx & np.array([not nm.startswith("@") for nm in pn])
    pd.DataFrame({"name": np.array(pn)[g3], "solo_mismo_autor": solo[g3]}).to_parquet(
        d / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet", index=False)
    s2 = np.concatenate([np.where(inx, rng.integers(1, 4, NP), np.nan), np.full(NZ, np.nan)])
    sig = pd.DataFrame({"name": names, "mark_direct": rng.random(n) < 0.06, "mark_propagated": rng.random(n) < 0.02,
                        "s2": s2})
    for s in ("s1", "s2", "s3", "s4", "s5"):
        sig[f"over_pair_{s}"] = rng.random(n) < 0.02
    (root / E.PATHS["signals"]).parent.mkdir(parents=True, exist_ok=True)
    sig.to_parquet(root / E.PATHS["signals"], index=False)
    (root / E.PATHS["mal"]).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"name": [names[i] for i in (11, 33, 47, NP + 2)], "mal_ids": ["MAL-1"] * 4,
                  "n_mal": [1, 1, 2, 1], "version_affected": [True] * 4}).to_parquet(root / E.PATHS["mal"], index=False)
    dd = rng.binomial(np.maximum(f, 0), 0.05)
    dp = rng.binomial(np.maximum(f - dd, 0), 0.03)
    (root / E.PATHS["farmfree"]).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"name": pn, "fan_in_clean": f, "fan_in_farmfree": f - dd - dp, "discount_direct": dd,
                  "discount_propagated": dp}).to_parquet(root / E.PATHS["farmfree"], index=False)

    # accounts (3c): ok with a publisher, 404, ok without _npmUser, or never asked
    acc = []
    for i, nm in enumerate(names):
        r = rng.random()
        if nm == "cappkg" or (i >= NP and r > 0.3):
            continue
        if i < NP and r > 0.93:
            continue
        status, pub = "ok", (ACC_A if rng.random() < 0.2 else f"acct-{rng.integers(0, 40):02d}")
        if i < NP and r > 0.88:
            status, pub = "not_found", None
        elif i < NP and r > 0.85:
            pub = None
        acc.append({"name": nm, "version": "1.0.0", "status": status, "publisher": pub})
    (root / E.PATHS["acc_3c"]).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(acc).to_parquet(root / E.PATHS["acc_3c"], index=False)
    pd.DataFrame({"cuenta": ["cuenta A", "cuenta B"], "publisher": [ACC_A, "acct-03"]}).to_csv(
        root / E.PATHS["x3_accounts"], index=False)

    # the partner: strata and the two samples
    tr = np.searchsorted(np.array(EDGES), fe, side="right")
    sd = partner / "data" / "strata_definition"
    sd.mkdir(parents=True)
    pd.DataFrame({"configuracion": CONFIG, "tramo": range(1, 7), "desde": EDGES,
                  "fan_in": [f"{a} a {b - 1}" for a, b in zip(EDGES, EDGES[1:])] + ["502 o más"],
                  "n": [int((tr == j).sum()) for j in range(1, 7)]}).to_csv(sd / "strata.csv", index=False)
    rows, allo = [], []
    for j in range(1, 7):
        cand = sorted(np.array(pn)[tr == j])
        pick = sorted(rng.choice(cand, size=min(4, len(cand)), replace=False))
        for o, nm in enumerate(pick, start=1):
            rows.append({"tramo": j, "order": o, "name": nm})
        allo.append({"tramo": j, "N_h": len(cand), "n_h": len(pick), "e_h": 0.05})
    zpick = sorted(rng.choice(zn[20:], size=8, replace=False))
    for label, sub, rr, al in (("sample_jtmetrics", "positive", rows, allo),
                               ("sample_jtmetrics_zero", "zero",
                                [{"tramo": 0, "order": o, "name": nm} for o, nm in enumerate(zpick, start=1)],
                                [{"tramo": 0, "N_h": NZ, "n_h": 8, "e_h": 0.05}])):
        sj = partner / "data" / label
        sj.mkdir(parents=True)
        s = pd.DataFrame(rr)
        m = len(s)
        s["in_sample"] = 1
        s["familia"] = [int(x.startswith("@")) for x in s["name"]]
        s["fan_in"] = 1
        s["fan_in_external"] = 1
        for c in ("lines_dts", "lines_supported", "lines_min_js"):
            s[c] = rng.integers(0, 1000, m)
        s["files_in_tarball"] = [sum(1 for _, k, _, _ in spec(nm) if k == "file") for nm in s["name"]]
        s["files_skipped"] = 0
        s["node_modules_files"] = 0
        s.to_csv(sj / "sample.csv", index=False)
        s[["tramo", "order", "name"]].assign(status="ok").to_csv(sj / "attempts.csv", index=False)
        loc = np.round(10 ** rng.normal(3.5, 0.5, m))
        nf = np.maximum(1, np.round(10 ** rng.normal(1.2, 0.4, m)))
        loc[0], nf[1] = 10 ** 7, 20000
        pd.DataFrame({"name": s["name"], "tramo": s["tramo"], "loc": loc, "n_files": nf,
                      "edges_per_file": np.round(rng.random(m) * 2, 3), "coupled_files_pct": rng.random(m) * 100,
                      "instability_mean": rng.random(m), "centrality_median": rng.random(m) / 10}).to_csv(
            sj / "package_metrics.csv", index=False)
        pd.DataFrame(al).to_csv(sj / "allocation.csv", index=False)
    return {"pop": pop, "NP": NP, "tea": tea, "acc": pd.DataFrame(acc), "x3f_ext": dict(zip(pn, ext)),
            "misma": dict(zip(pn, internal)), "pos_sample": [r["name"] for r in rows], "zero_sample": list(zpick)}


def oracle(b):
    """Extremes, D completion and the download list, computed independently with pure Python."""
    pop = b["pop"]
    rec = pop.to_dict("records")
    pos = [r for r in rec if r["fan_in_external"] > 0]
    zero = [r for r in rec if r["fan_in_external"] == 0]
    ft, ff, fi = (o_fence([r[c] for r in pos]) for c in ("unpacked", "file_count", "fan_in_external"))
    et = {r["name"] for r in pos if o_ext(r["unpacked"], ft)}
    ef = {r["name"] for r in pos if o_ext(r["file_count"], ff)}
    ei = {r["name"] for r in pos if o_ext(r["fan_in_external"], fi)}
    tea = b["tea"]
    tea_ok = {r["name"]: r for r in tea.to_dict("records") if r["status"] == "ok"}
    ratios = sorted(tea_ok[r["name"]]["bytes_read"] / r["unpacked"] for r in pos
                    if r["name"] in tea_ok and r["latest"] == r["latest_p2"] and o_ext(r["unpacked"], -100))
    med = q_lin(ratios, 0.5)
    missing = [r for r in pos if not (r["unpacked"] > 0) or math.isnan(r["file_count"])]
    cov = [r for r in missing if r["name"] in tea_ok]
    d_f = {r["name"] for r in cov if o_ext(float(tea_ok[r["name"]]["n_files"]), ff)}
    d_t = {r["name"] for r in cov if o_ext(tea_ok[r["name"]]["bytes_read"] / med, ft)}
    hasv = {r["name"] for r in pos if o_ext(r["unpacked"], -100)}
    rest = hasv - et - ef
    by = {r["name"]: r for r in rec}
    pairs = {(nm, by[nm]["latest"]) for nm in et | ef | rest}
    pairs |= {(nm, "1.0.0") for nm in b["pos_sample"] + b["zero_sample"]}
    exp = {"population_A": len(rec), "pos": len(pos), "zero": len(zero), "with_value_pos": len(hasv),
           "cut_size": 10 ** ft, "cut_files": 10 ** ff, "cut_fanin": 10 ** fi,
           "e_size": len(et), "e_files": len(ef), "e_fanin": len(ei), "e_union": len(et | ef),
           "e_both": len(et & ef), "zero_e_size": sum(o_ext(r["unpacked"], ft) for r in zero),
           "zero_e_files": sum(o_ext(r["file_count"], ff) for r in zero),
           "bf_missing": len(missing), "bf_covered": len(cov), "bf_e_files": len(d_f), "bf_e_size": len(d_t),
           "bf_union": len(d_f | d_t), "frame_rest": len(rest), "A": len(et | ef), "C": len(rest),
           "B": len(set(b["pos_sample"]) | set(b["zero_sample"])), "pairs": len(pairs),
           "A_large": sum(1 for nm in et | ef if by[nm]["unpacked"] > 5e7)}
    final = {(nm, v) for nm, v in pairs if by[nm]["unpacked"] > 5e7}
    return {"exp": exp, "et": et, "ef": ef, "ei": ei, "d_f": d_f, "d_t": d_t, "rest": rest, "pairs": pairs,
            "final": final, "by": by, "fi": fi}


class Stub(BaseHTTPRequestHandler):
    routes, manifests, hits = {}, {}, {}
    lock = threading.Lock()

    def do_GET(self):  # noqa: N802
        p = unquote(self.path)
        with self.lock:
            Stub.hits[p] = Stub.hits.get(p, 0) + 1
            hit = Stub.hits[p]
        if "/-/" in p:
            r = Stub.routes.get(p)
            if r == "429" and hit == 1:
                self.send_response(429)
                self.send_header("Retry-After", "0")
                self.end_headers()
                return
            if r is None:
                self.send_response(404)
                self.end_headers()
                return
            body = b"this is not a gzip" if r == "corrupt" else (r if isinstance(r, bytes) else Stub.routes[p + "#ok"])
        else:
            m = Stub.manifests.get(p)
            if m is None:
                self.send_response(404)
                self.end_headers()
                return
            body = json.dumps(m).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def run_py(script, *args):
    return subprocess.run([sys.executable, str(PKG / script), *map(str, args)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="extremes_"))
        cls.root, cls.partner = cls.tmp / "root", cls.tmp / "partner"
        (cls.root / "data" / "07_inclusion_packages").parent.mkdir(parents=True)
        cls.b = build(cls.root, cls.partner)
        cls.o = oracle(cls.b)
        exp = {k: v for k, v in cls.o["exp"].items()}
        (cls.tmp / "expected.json").write_text(json.dumps(exp), encoding="utf-8")
        cls.p1 = run_py("define_extremes.py", "--root", cls.root, "--partner-dir", cls.partner,
                        "--expected", cls.tmp / "expected.json")
        cls.p1b = run_py("define_extremes.py", "--root", cls.root, "--partner-dir", cls.partner,
                         "--expected", cls.tmp / "expected.json")
        # the local registry: tarballs of every pair, with planted failures, and manifests
        by = cls.o["by"]
        rest = sorted(cls.o["rest"] - set(cls.b["pos_sample"]) - set(cls.b["zero_sample"]))
        cls.special = {"404": rest[0], "429": rest[1], "corrupt": rest[2]}
        for nm, v in cls.o["pairs"]:
            reg = "CapPkg" if nm == "cappkg" else nm
            path = f"/{reg}/-/{reg.split('/')[-1]}-{v}.tgz"
            tgz = make_tgz([(p, k, c) for p, k, c, _ in spec(nm)])
            if nm == cls.special["404"]:
                continue
            if nm == cls.special["429"]:
                Stub.routes[path], Stub.routes[path + "#ok"] = "429", tgz
            elif nm == cls.special["corrupt"]:
                Stub.routes[path] = "corrupt"
            else:
                Stub.routes[path] = tgz
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.l1 = run_py("list_tarballs.py", "--root", cls.root, "--base-url", cls.url, "--workers", 4,
                        "--stop-after-batches", 1)
        cls.meta_partial = json.loads((cls.root / E.D2_LIST / "run_metadata.json").read_text(encoding="utf-8"))
        cls.l2 = run_py("list_tarballs.py", "--root", cls.root, "--base-url", cls.url, "--workers", 4)
        # accounts: who should be asked, by an independent oracle
        acc = cls.b["acc"]
        ok = set(acc.loc[(acc["status"] == "ok") & acc["publisher"].notna(), "name"])
        nopub = set(acc.loc[(acc["status"] == "ok") & acc["publisher"].isna(), "name"]) - ok
        need = {nm for nm, _ in cls.o["pairs"]} | cls.o["et"] | cls.o["ef"] | cls.o["ei"] | cls.o["d_f"] | cls.o["d_t"]
        cls.acc_targets = need - ok - nopub
        cls.acc_404 = sorted(cls.acc_targets - {"cappkg"})[0]
        for nm in cls.acc_targets - {cls.acc_404}:
            reg = "CapPkg" if nm == "cappkg" else nm
            Stub.manifests[f"/{reg}/1.0.0"] = {"_npmUser": {"name": f"acct-new-{nm[-2:]}", "email": EMAIL},
                                               "maintainers": [{"name": "m", "email": EMAIL}]}
        cls.a1 = run_py("npm_user_extremes.py", "--root", cls.root, "--registry", cls.url, "--workers", 4)
        cls.d1 = run_py("describe_extremes.py", "--root", cls.root, "--partner-dir", cls.partner,
                        "--part", "3,4")
        cls.d2 = run_py("describe_extremes.py", "--root", cls.root, "--partner-dir", cls.partner,
                        "--part", "all")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def meta(self, sub):
        return json.loads((self.root / sub / "run_metadata.json").read_text(encoding="utf-8"))

    # part 1
    def test_01_definitions_frozen(self):
        self.assertEqual(self.p1.returncode, 0, self.p1.stderr + self.p1.stdout)
        self.assertIn("frozen now", self.p1.stdout)
        m = self.meta(E.D1)
        self.assertEqual(m["status"], "ok", [c for c in m["checks"] if not c["ok"]])
        self.assertTrue((self.root / E.DEF_MD).exists() and (self.root / E.DEF_SHA).exists())
        self.assertIsNotNone(E.frozen_hashes(self.root)["rules"])

    def test_02_rerun_reproduces(self):
        self.assertEqual(self.p1b.returncode, 0, self.p1b.stderr + self.p1b.stdout)
        self.assertIn("reproduces them byte for byte", self.p1b.stdout)

    def test_03_flags_equal_oracle(self):
        fl = pd.read_parquet(self.root / E.FLAGS)
        pos = fl[fl["population"] == "fan_in_pos"]
        for col, key in (("e_size", "et"), ("e_files", "ef"), ("e_fanin", "ei"), ("bf_e_files", "d_f"),
                         ("bf_e_size", "d_t")):
            self.assertEqual(set(pos.loc[pos[col].astype(bool), "name"]), self.o[key], col)
        self.assertTrue(self.o["d_f"] and self.o["d_t"] and len(self.o["et"] & self.o["ef"]) >= 2)

    def test_04_download_list(self):
        dl = pd.read_csv(self.root / E.DOWNLOAD, keep_default_na=False, na_values=[""], dtype=str)
        self.assertEqual(set(zip(dl["name"], dl["version"])), self.o["pairs"])
        self.assertEqual(set(zip(dl.loc[dl["pass"] == "final", "name"], dl.loc[dl["pass"] == "final", "version"])),
                         self.o["final"])
        cap = dl[dl["name"] == "cappkg"]
        if len(cap):
            self.assertTrue(cap["url"].str.contains("/CapPkg/-/CapPkg-").all())
        ch = dl[(dl["name"] == "@fam10/p030") & (dl["version"] == "2.0.0")]
        self.assertEqual(list(ch["url_how"]), ["swapped"])
        self.assertTrue(ch["url"].iloc[0].endswith("/@fam10/p030/-/p030-2.0.0.tgz"))
        self.assertIn("cappkg", set(dl["name"]))

    # listing
    def test_05_listing_resumed(self):
        self.assertEqual(self.meta_partial["status"], "partial")
        self.assertEqual(self.l2.returncode, 0, self.l2.stderr[-2000:] + self.l2.stdout[-2000:])
        self.assertEqual(self.meta(E.D2_LIST)["status"], "ok")

    def test_06_listing_equal_oracle(self):
        pk = pd.read_parquet(self.root / E.D2_LIST / "packages.parquet")
        st = dict(zip(pk["name"], pk["status"]))
        self.assertEqual(st[self.special["404"]], "not_found")
        self.assertEqual(st[self.special["corrupt"]], "corrupt")
        self.assertEqual(st[self.special["429"]], "ok")
        self.assertEqual(int(pk.loc[pk["name"] == self.special["429"], "attempts"].iloc[0]), 2)
        bad = {self.special["404"], self.special["corrupt"]}
        self.assertTrue((pk.loc[~pk["name"].isin(bad), "status"] == "ok").all())
        fa = pd.read_parquet(self.root / E.D2_LIST / "files.parquet")
        for (nm, v), g in fa.groupby(["name", "version"]):
            got = sorted((r.path, int(r.size), r.kind, r.hash if isinstance(r.hash, str) else None,
                          r.nm_version if isinstance(r.nm_version, str) else None) for r in g.itertuples())
            self.assertEqual(got, sorted(expected_members(nm)), nm)
        ok_pairs = set(zip(pk.loc[pk["status"] == "ok", "name"], pk.loc[pk["status"] == "ok", "version"]))
        self.assertEqual(set(zip(fa["name"], fa["version"])), ok_pairs)
        self.assertEqual(set(zip(pk.loc[pk["pass"] == "final", "name"], pk.loc[pk["pass"] == "final", "version"])),
                         self.o["final"])

    # accounts
    def test_07_accounts(self):
        self.assertEqual(self.a1.returncode, 0, self.a1.stderr + self.a1.stdout)
        res = pd.read_parquet(self.root / E.D2_ACC / "npm_user.parquet")
        self.assertEqual(set(res["name"]), self.acc_targets)
        self.assertEqual(res.loc[res["name"] == self.acc_404, "status"].iloc[0], "not_found")
        self.assertTrue((res.loc[res["name"] != self.acc_404, "status"] == "ok").all())
        if "cappkg" in self.acc_targets:
            self.assertEqual(res.loc[res["name"] == "cappkg", "registry_name"].iloc[0], "CapPkg")
        for p in (self.root / E.D2_ACC).iterdir():
            if p.is_file():
                self.assertNotIn(EMAIL.encode(), p.read_bytes(), p.name)

    # parts 3 and 4
    def test_08_describe(self):
        self.assertEqual(self.d1.returncode, 0, self.d1.stderr[-3000:] + self.d1.stdout[-3000:])
        m = self.meta(E.D3)
        self.assertEqual(m["status"], "ok", [c for c in m["checks"] if not c["ok"]])
        out = self.root / E.D3
        rep = (out / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Definitions fixed before looking at the packages", rep)
        self.assertIn("## Part 3. Where they are", rep)
        self.assertIn("## Part 4. The ones with the most Fan-In", rep)
        self.assertIn("## Pending items of other points", rep)
        self.assertEqual(rep.count("Translated to English; rules and results unchanged (re-run verified)."), 1)
        for f in list(out.iterdir()) + list((out / "sections").iterdir()):
            if f.is_file() and f.suffix in (".md", ".csv", ".json") and f.name != "internal_accounts.csv":
                self.assertNotIn(ACC_A, f.read_text(encoding="utf-8"), f.name)
        self.assertIn(ACC_A, (out / "internal_accounts.csv").read_text(encoding="utf-8"))

    def test_09_where_equal_oracle(self):
        where = pd.read_csv(self.root / E.D3 / "where.csv", keep_default_na=False, na_values=[""])
        acc = self.b["acc"]
        pubs = dict(zip(acc.loc[(acc["status"] == "ok") & acc["publisher"].notna(), "name"],
                        acc.loc[(acc["status"] == "ok") & acc["publisher"].notna(), "publisher"]))
        res = pd.read_parquet(self.root / E.D2_ACC / "npm_user.parquet")
        pubs.update({nm: p for nm, p, s in zip(res["name"], res["publisher"], res["status"]) if s == "ok" and p})
        by = self.o["by"]
        for key, names in (("e_size", self.o["et"]), ("e_files", self.o["ef"]), ("e_fanin", self.o["ei"])):
            g = where[where["group"] == key]
            get = (lambda v, c: g[(g["variable"] == v) & (g["category"] == c)].iloc[0])
            self.assertEqual(int(get("family", "yes")["k"]), sum(by[x]["scope_size"] >= 2 for x in names))
            self.assertEqual(int(get("family", "yes")["n"]), len(names))
            self.assertEqual(int(get("year", "2024")["k"]), sum(by[x]["created_year"] == 2024 for x in names))
            with_acc = [x for x in names if x in pubs]
            self.assertEqual(int(get("account", "with_account")["k"]), len(with_acc))
            self.assertEqual(int(get("account", "account_A")["k"]), sum(pubs[x] == ACC_A for x in with_acc))
            self.assertEqual(int(get("account", "distinct_accounts")["value"]), len({pubs[x] for x in with_acc}))
            tr = [int(get("stratum", str(t))["k"]) for t in range(1, 7)]
            self.assertEqual(tr, [sum(1 for x in names if t == sum(by[x]["fan_in_external"] >= e for e in EDGES))
                                  for t in range(1, 7)])
        labels = set(where["account_label"].dropna())
        self.assertTrue(all(x == "A" or x == "—" or (x.startswith("X") and x[1:].isdigit()) for x in labels), labels)

    def test_10_fanin_equal_oracle(self):
        top = pd.read_csv(self.root / E.D3 / "top_fanin.csv", keep_default_na=False, na_values=[""])
        by = self.o["by"]
        exp = sorted((r for r in by.values() if r["fan_in_external"] > 0),
                     key=lambda r: (-r["fan_in_external"], r["name"]))[:50]
        self.assertEqual(list(top["name"]), [r["name"] for r in exp])
        fx = pd.read_csv(self.root / E.D3 / "fanin_extremes.csv")
        row = fx[(fx["group"] == "extremes") & (fx["variable"] == "external_A") &
                 (fx["statistic"] == "stop_being_extreme")]
        ext = self.b["x3f_ext"]
        gone = sum(1 for nm in self.o["ei"] if not o_ext(float(ext.get(nm, 0)), self.o["fi"]))
        self.assertEqual(int(float(row["value"].iloc[0])), gone)
        self.assertGreaterEqual(gone, 1)                       # p012 is planted to stop being an extreme
        jt = pd.read_csv(self.root / E.D3 / "fanin_jtmetrics.csv")
        n_in = sum(1 for nm in self.b["pos_sample"] if nm in self.o["ei"])
        got = jt[(jt["metric"] == "loc") & (jt["group"] == "extremes") & (jt["stratum"] == "all (weighted)")]
        self.assertEqual(int(got["n"].iloc[0]), n_in)

    # parts 2 and 5
    def test_12_all_parts(self):
        self.assertEqual(self.d2.returncode, 0, self.d2.stderr[-3000:] + self.d2.stdout[-3000:])
        m = self.meta(E.D3)
        self.assertEqual(m["status"], "ok", [c for c in m["checks"] if not c["ok"]])
        out = self.root / E.D3
        rep = (out / "report.md").read_text(encoding="utf-8")
        for h in ("## Part 2. What they are made of", "## Part 3. Where they are", "## Part 4. The ones with the most Fan-In",
                  "## Part 5. Are the largest also the most used?", "**No clear difference.**",
                  "In the draw of extremes by files, the largest package", "Point 4, `loc` and repeated builds"):
            self.assertIn(h, rep)
        self.assertNotIn("Missing parts", rep)
        for png in ("cuts.png", "composition.png", "size_fanin.png"):
            self.assertGreater((out / png).stat().st_size, 10000, png)
        for f in list(out.iterdir()) + list((out / "sections").iterdir()):
            if f.is_file() and f.suffix in (".md", ".csv") and f.name != "internal_accounts.csv":
                self.assertNotIn(ACC_A, f.read_text(encoding="utf-8"), f.name)

    def test_13_composition_equal_oracle(self):
        dl = pd.read_csv(self.root / E.DOWNLOAD, keep_default_na=False, na_values=[""], dtype=str)
        bad = {self.special["404"], self.special["corrupt"]}
        comp = pd.read_csv(self.root / E.D3 / "composition.csv")
        rules = pd.read_csv(self.root / E.D3 / "same_module.csv")
        for key in ("A_size", "A_files", "C_rest"):
            names = [nm for nm, g in zip(dl["name"], dl["groups"]) if key in g.split(";") and nm not in bad]
            tot, by = 0, {}
            for nm in names:
                cb, *_ = expected_composition(nm)
                for c, b in cb.items():
                    by[c] = by.get(c, 0) + b
                    tot += b
            got = comp[comp["group"] == key].set_index("category")
            self.assertEqual(int(got["packages"].iloc[0]), len(names), key)
            for c in got.index:
                self.assertAlmostEqual(float(got.loc[c, "share_of_total"]), by.get(c, 0) / tot, places=12,
                                       msg=f"{key} {c}")
            rr = rules[rules["group"] == key].set_index("measure")
            n_rich = sum(1 for nm in names if spec(nm) is RICH)
            for k in ("r1", "r1_src", "r2", "r3", "r4", "same_module"):
                self.assertEqual(int(float(rr.loc[k, "k"])), n_rich, f"{key} {k}")
            self.assertEqual(int(float(rr.loc["r1_build", "k"])), 0)
            self.assertEqual(int(float(rr.loc["with_nm", "k"])), n_rich)
            self.assertAlmostEqual(float(rr.loc["bytes_r1_share_of_total", "value"]), 1700 * n_rich / tot, places=12)
            self.assertAlmostEqual(float(rr.loc["bytes_r4_share_of_total", "value"]), 12 * n_rich / tot, places=12)
        rich = [nm for nm, g in zip(dl["name"], dl["groups"]) if spec(nm) is RICH and "A_files" in g]
        self.assertTrue(rich)                                    # the planted case is in the draw
        lv = pd.read_csv(self.root / E.D3 / "listing_vs_profile.csv")
        self.assertEqual(float(lv["sample_exact"].iloc[0]), 1.0)

    def test_14_relation_equal_oracle(self):
        rel = pd.read_csv(self.root / E.D3 / "relation.csv")
        by = self.o["by"]
        pos = [r for r in by.values() if r["fan_in_external"] > 0]
        has = [r for r in pos if o_ext(r["unpacked"], -100)]
        co = rel[(rel["table"] == "overlap") & (rel["variant"] == "without")].set_index("measure")
        self.assertEqual(int(co.loc["size", "frame"]), len(has))
        self.assertEqual(int(co.loc["size", "extremes_measure"]), len(self.o["et"]))
        nF = sum(1 for r in has if r["name"] in self.o["ei"])
        both = len(self.o["et"] & self.o["ei"])
        self.assertEqual(int(co.loc["size", "both"]), both)
        self.assertAlmostEqual(float(co.loc["size", "expected"]), len(self.o["et"]) * nF / len(has), places=9)
        rho = rel[(rel["table"] == "rho") & (rel["variant"] == "without") & (rel["measure"] == "size")].iloc[0]
        exp = o_spearman([r["unpacked"] for r in has], [r["fan_in_external"] for r in has])
        self.assertAlmostEqual(float(rho["rho"]), exp, places=9)
        sh = rel[(rel["table"] == "fanin_pos_vs_zero") & (rel["measure"] == "size")].set_index("variant")
        zero = [r for r in by.values() if r["fan_in_external"] == 0]
        self.assertEqual(int(sh.loc["Fan-In 0", "k"]), self.o["exp"]["zero_e_size"])
        self.assertEqual(int(sh.loc["Fan-In 0", "n"]), sum(1 for r in zero if o_ext(r["unpacked"], -100)))

    # frozen definitions
    def test_11_refuses_when_frozen_changes(self):
        for what in ("md", "rules"):
            r2 = self.tmp / f"root_{what}"
            shutil.copytree(self.root / "data" / "extremes", r2 / "data" / "extremes")
            (r2 / "data" / "07_inclusion_packages").mkdir(parents=True)
            md = r2 / E.DEF_MD
            text = md.read_text(encoding="utf-8")
            if what == "md":
                md.write_text(text + "\none more line\n", encoding="utf-8")
            else:
                h = E.frozen_hashes(r2)["rules"]
                md.write_text(text.replace(h, "0" * 64), encoding="utf-8")
                (r2 / E.DEF_SHA).write_text(f"{E.normalized_sha256(md)}  frozen_definitions.md\n", encoding="utf-8")
            r = run_py("list_tarballs.py", "--root", r2, "--base-url", self.url)
            self.assertEqual(r.returncode, 2, what + r.stderr)
            r = run_py("describe_extremes.py", "--root", r2, "--partner-dir", self.partner, "--part", "3")
            self.assertEqual(r.returncode, 2, what + r.stderr)


if __name__ == "__main__":
    unittest.main()
