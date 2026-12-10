"""Synthetic replica of data/ with planted farms and negative controls (seeded).

build(root, base_url) writes the inputs of every stage under root/data and returns a
Truth object with the planted sets. Server(truth) serves tarballs (/tar/<name>.tgz)
and version manifests (/reg/<name>/<version>) with planted failures. The OSV zip is
written to root/osv_npm_all.zip.

Background: unscoped packages whose G3 count per year is fixed (QUOTA), so the
expected H3 ratios are known: 1.500 per year, 1.650 in 2017 (ratio 1,10).
"""
import gzip
import io
import json
import tarfile
import threading
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

import numpy as np
import pandas as pd

SEED = 20261114
YEARS = list(range(2012, 2027))
BG_PER_YEAR = 3000
QUOTA = {y: 1500 for y in YEARS}
QUOTA[2017] = 1650
N_SCOPES = 1000
N_LEGIT_PAIRS = 45
N_BURST_STARS = 11
STAR_TARGETS = 150
STAR_EMITTERS = 9
LARGE_UNPACKED = 60_000_000


def ts(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=timezone.utc)


class Truth:
    def __init__(self):
        self.pkgs = {}                  # name -> dict
        self.groups = defaultdict(list)  # label -> names
        self.tar_fault = {}
        self.manifest_fault = {}
        self.tea = {}                   # name -> 'root' | 'deep'
        self.mal = []                   # names with a MAL entry
        self.mal_withdrawn = []
        self.large = []
        self.expected_limits = {}

    def add(self, name, created, deps=(), scope="", in_a=True, account=None, label=None,
            n_versions=None):
        assert name not in self.pkgs, name
        self.pkgs[name] = {"name": name, "scope": scope, "created": created, "deps": list(deps),
                           "in_A": in_a, "account": account or "user-x", "n_versions": n_versions}
        if label:
            self.groups[label].append(name)
        return name

    def to_json(self):
        return {"groups": {k: sorted(v) for k, v in self.groups.items()},
                "tar_fault": self.tar_fault, "manifest_fault": self.manifest_fault, "tea": self.tea,
                "mal": sorted(self.mal), "mal_withdrawn": self.mal_withdrawn, "large": self.large,
                "expected_limits": self.expected_limits}


def build(root, base_url, seed=SEED):
    rng = np.random.default_rng(seed)
    root = Path(root)
    T = Truth()

    # ── planted structures ────────────────────────────────────────────
    # popular library (2013) with 400 legit dependents spread over the years
    T.add("pop-lib", ts(2013, 3, 1, 12), label="control_popular", account="user-pop")
    # legit mutual pairs in the reference (2012-2023)
    for p in range(N_LEGIT_PAIRS):
        y = 2012 + p % 12
        t0 = ts(y, 1 + p % 12, 1 + p % 27, 8)
        a, b = f"legit-pair{p:02d}-a", f"legit-pair{p:02d}-b"
        T.add(a, t0, [b], label="ref_legit_pairs", account=f"pair{p}")
        T.add(b, t0 + timedelta(days=3), [a], label="ref_legit_pairs", account=f"pair{p}")
    # spam ring of 5 in 2019 (contaminates the reference)
    for i in range(5):   # distinct accounts: marked without evidence, so it must show as M-c
        T.add(f"farm-ring2019-{i}", ts(2019, 5, 1, 9, i), [f"farm-ring2019-{(i + 1) % 5}"],
              label="ref_ring2019", account=f"ring2019-acct{i}", n_versions=1)
    # farm 1: ring of 10 (2024)
    for i in range(10):
        T.add(f"farm-ring-{i}", ts(2024, 3, 7, 10, i), [f"farm-ring-{(i + 1) % 10}"],
              label="farm_ring", account="ring-acct", n_versions=1)
    # farm 2: stars in burst (2024); star 00 is the case, the others give H3 volume
    for s in range(N_BURST_STARS):
        day = ts(2024, 3, 8) + timedelta(days=4 * s)
        targets = [T.add(f"farm-star{s:02d}-t{j:03d}", day + timedelta(minutes=j),
                         label=f"star_targets", account=f"burst{s}", n_versions=1)
                   for j in range(STAR_TARGETS)]
        for j in range(STAR_EMITTERS):
            deps = targets + (["pop-lib"] if s == 0 else [])
            T.add(f"farm-star{s:02d}-e{j}", day + timedelta(hours=3, minutes=20 * j), deps,
                  label="star_emitters", account=f"burst{s}", n_versions=1)
    # farm 2b: slow star (emitters spread over 2024-2025)
    slow_t = [T.add(f"farm-slow-t{j:03d}", ts(2024, 6, 1) + timedelta(minutes=j),
                    label="slow_targets", account="slow-acct", n_versions=1) for j in range(STAR_TARGETS)]
    for j in range(STAR_EMITTERS):
        T.add(f"farm-slow-e{j}", ts(2024, 1, 15) + timedelta(days=80 * j), slow_t,
              label="slow_emitters", account="slow-acct", n_versions=1)
    # farm 3: chain of 12 (head with Fan-In 0, then 11 with Fan-In 1)
    for i in range(12):
        T.add(f"farm-chain-{i:02d}", ts(2024, 5, 2, 8) + timedelta(minutes=10 * i),
              [f"farm-chain-{i + 1:02d}"] if i < 11 else [],
              label="chain_head" if i == 0 else "chain_members", account="ring-acct", n_versions=1)
    # control 1: monorepo cycle of 4 (each with 2 dependents in the scope)
    mono = {"a": "bc", "b": "cd", "c": "da", "d": "ab"}
    for i, (k, deps) in enumerate(mono.items()):
        T.add(f"@mono/{k}", ts(2024, 2, 1, 9 + i), [f"@mono/{x}" for x in deps], scope="@mono",
              label="control_monorepo", account="mono-acct")
    # control 5: legit pair (2024)
    T.add("legit-pair-a", ts(2024, 6, 10, 9), ["legit-pair-b"], label="control_legit_pair", account="pair-x")
    T.add("legit-pair-b", ts(2024, 6, 10, 15), ["legit-pair-a"], label="control_legit_pair", account="pair-x")
    # control 4: package with Fan-In 1 (its only dependent is an app with Fan-In 0)
    T.add("ctl-solo", ts(2024, 7, 1, 10), label="control_fanin1", account="solo-acct")

    # ── background ────────────────────────────────────────────────────
    planted_g3_by_year = Counter()
    for label in ("control_popular", "ref_legit_pairs", "ref_ring2019", "control_legit_pair",
                  "control_fanin1"):
        for n in T.groups[label]:
            planted_g3_by_year[T.pkgs[n]["created"].year] += 1
    bg = []
    for y in YEARS:
        end = ts(y, 9, 1) if y == 2026 else ts(y + 1, 1, 1)
        span = (end - ts(y, 1, 1)).total_seconds()
        secs = np.sort(rng.uniform(0, span, BG_PER_YEAR))
        for i, s in enumerate(secs):
            bg.append((f"bg-{y}-{i:04d}", ts(y, 1, 1) + timedelta(seconds=float(s))))
    bg.sort(key=lambda x: x[1])
    names_bg = [n for n, _ in bg]
    created_bg = [c for _, c in bg]
    year_bg = np.array([c.year for c in created_bg])
    nbg = len(bg)
    # used packages (future G3), per year, never among the last 2% of the timeline
    is_u = np.zeros(nbg, dtype=bool)
    cutoff = int(nbg * 0.98)
    for y in YEARS:
        cand = np.flatnonzero((year_bg == y) & (np.arange(nbg) < cutoff))
        k = QUOTA[y] - planted_g3_by_year[y]
        is_u[rng.choice(cand, size=k, replace=False)] = True
    attract = rng.pareto(1.2, nbg) + 1.0
    attract[~is_u] = 0.0
    cum = np.cumsum(attract)
    deps_bg = [[] for _ in range(nbg)]
    for i in range(1, nbg):
        if cum[i - 1] <= 0:
            continue
        k = min(int(rng.poisson(1.8)), 8)
        if k:
            picks = np.searchsorted(cum[:i], rng.uniform(0, cum[i - 1], k), side="right")
            deps_bg[i] = sorted({int(j) for j in picks if j < i and is_u[j]})
    has_dep = np.zeros(nbg, dtype=bool)
    for i in range(nbg):
        for j in deps_bg[i]:
            has_dep[j] = True
    for j in np.flatnonzero(is_u & ~has_dep):        # every used package gets a dependent
        later = int(rng.integers(j + 1, nbg))
        deps_bg[later] = sorted(set(deps_bg[later]) | {int(j)})
    for i, (n, c) in enumerate(bg):
        T.add(n, c, [names_bg[j] for j in deps_bg[i]], account=f"user{i % 3000:04d}",
              label="background")
    # 400 dependents of pop-lib, spread from 2013 to 2026
    after = [i for i in range(nbg) if created_bg[i] > T.pkgs["pop-lib"]["created"]]
    for i in sorted(rng.choice(after, size=400, replace=False)):
        T.pkgs[names_bg[i]]["deps"].append("pop-lib")
    # dependents of the planted controls
    used_idx = np.flatnonzero(is_u)
    T.add("ctl-solo-app", ts(2024, 8, 1, 10), ["ctl-solo"], label="control_fanin1_app", account="solo-acct")
    legit_libs = [names_bg[i] for i in used_idx[:40]]
    T.add("ctl-app-1of10", ts(2024, 9, 1, 10), ["farm-ring-0"] + legit_libs[:9],
          label="control_app_1of10", account="app-acct")
    T.add("ctl-app-2of4", ts(2024, 9, 2, 10), ["farm-ring-1", "farm-ring-2"] + legit_libs[9:11],
          label="control_app_2of4", account="app-acct")
    # legit pairs and the 2019 ring get no other dependents: nothing to add

    # ── families ──────────────────────────────────────────────────────
    starts = sorted(rng.uniform(ts(2012, 1, 1).timestamp(), ts(2026, 8, 1).timestamp(), N_SCOPES))
    bg_ts = np.array([c.timestamp() for c in created_bg])
    cyc_budget = 0
    for sc, st in enumerate(starts):
        scope = f"@sc{sc:04d}"
        day = datetime.fromtimestamp(st, tz=timezone.utc)
        members = [f"{scope}/p{i}" for i in range(10)]
        older_u = int(np.searchsorted(bg_ts, st))
        for i, n in enumerate(members):
            deps = [members[i - 1]] if i else []
            if i >= 2 and rng.random() < 0.5:
                deps.append(members[int(rng.integers(0, i - 1))])
            if older_u and cum[older_u - 1] > 0:
                for pick in np.searchsorted(cum[:older_u], rng.uniform(0, cum[older_u - 1],
                                                                       int(rng.integers(0, 3))), side="right"):
                    if pick < older_u and is_u[pick]:
                        deps.append(names_bg[int(pick)])
            T.add(n, day + timedelta(hours=i), sorted(set(deps)), scope=scope, account=f"fam{sc}",
                  label="family")
        # cycles of size 2-6 in about 6% of the pre-2024 scopes (3% of P2 reference packages)
        if day.year < 2024 and rng.random() < 0.06:
            k = int(rng.integers(2, 7))
            T.pkgs[members[0]]["deps"] = sorted(set(T.pkgs[members[0]]["deps"]) | {members[k - 1]})
            T.groups["family_cycle"].extend(members[:k])
            cyc_budget += k

    # ── excluded packages (not in A) and broken records ─────────────────
    for i in range(300):
        j = int(rng.choice(used_idx))
        T.add(f"excl-{i:03d}", created_bg[j] + timedelta(days=30), [names_bg[j]], in_a=False,
              label="excluded")

    # ── evidence and failures ─────────────────────────────────────────
    g3_bg = [names_bg[i] for i in used_idx]
    pick = list(rng.choice(g3_bg, size=20, replace=False))
    for n in pick[:5]:
        T.tea[n] = "root"
    T.tea[pick[5]] = "deep"
    for n in T.groups["star_targets"] + T.groups["slow_targets"]:
        T.tea[n] = "root"
    for n in pick[6:9]:
        T.tar_fault[n] = "404"
    T.tar_fault[pick[9]] = "429x2"
    T.tar_fault[pick[10]] = "503x1"
    T.tar_fault[pick[11]] = "corrupt"
    T.large = sorted(pick[12:15])
    T.manifest_fault[pick[15]] = "404"
    T.manifest_fault[pick[16]] = "404"
    T.mal = T.groups["farm_ring"] + T.groups["chain_members"] + list(pick[17:20])
    T.mal_withdrawn = [next(n for n in g3_bg if n not in set(pick))]

    _write(root, T, base_url, rng)
    return T


def _write(root, T, base_url, rng):
    d = root / "data"
    for sub in ("07_inclusion_packages", "fanin_population", "exploration/fanin_clean", "pasada2",
                "04_profile/part1"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    names = sorted(T.pkgs)
    in_a = {n for n in names if T.pkgs[n]["in_A"]}
    scope_size = Counter(T.pkgs[n]["scope"] for n in in_a if T.pkgs[n]["scope"])
    fan_in, fan_in_clean, fan_in_int = Counter(), Counter(), Counter()
    for n in names:
        for dep in T.pkgs[n]["deps"]:
            fan_in[dep] += 1
            if n in in_a:
                fan_in_clean[dep] += 1
            if T.pkgs[n]["scope"] and T.pkgs[n]["scope"] == T.pkgs.get(dep, {}).get("scope"):
                fan_in_int[dep] += 1
    tar_url = {n: f"{base_url}/tar/{quote(n, safe='')}.tgz" for n in names}

    # pass 2: two shards, plus broken records
    lines = [json.dumps({"name": n, "latest": "1.0.0", "deps": T.pkgs[n]["deps"], "dev_deps": [],
                         "tarball": tar_url[n]}) for n in names]
    lines += [json.dumps({"name": "err-1", "error": "http 500"}), json.dumps({"name": "err-2", "error": "x"}),
              json.dumps({"name": "nover-1", "sin_version": True})]
    half = len(lines) // 2
    (d / "pasada2" / "shard_00000.jsonl").write_text("\n".join(lines[:half]) + "\n", encoding="utf-8")
    (d / "pasada2" / "shard_00001.jsonl").write_text("\n".join(lines[half:]) + "\n", encoding="utf-8")

    rows = []
    for n in names:
        p = T.pkgs[n]
        sc = p["scope"]
        ss = scope_size[sc] if sc else 0
        nv = p["n_versions"] or int(rng.integers(1, 25))
        unpacked = LARGE_UNPACKED if n in T.large else (None if rng.random() < 0.25 else int(rng.integers(500, 900_000)))
        rows.append({"name": n, "scope": sc or None, "scope_size": ss, "created": p["created"],
                     "in_A": p["in_A"], "fan_in": fan_in[n], "fan_in_clean": fan_in_clean[n],
                     "fan_in_internal": fan_in_int[n], "fan_out": len(p["deps"]),
                     "n_versions": nv, "n_maintainers": int(rng.integers(1, 4)),
                     "n_keywords": int(rng.integers(0, 12)), "has_github": bool(rng.random() < 0.6),
                     "fan_in_dev": int(rng.poisson(1.0)), "fan_out_dev": int(rng.poisson(3.0)),
                     "unpacked": unpacked, "tarball": tar_url[n]})
    df = pd.DataFrame(rows)
    df["created_date"] = pd.to_datetime(df["created"]).dt.date
    df["created_year"] = pd.to_datetime(df["created"]).dt.year.astype("int32")
    df["fan_in_external"] = df["fan_in"] - df["fan_in_internal"]
    df["fan_out_internal"] = 0
    df["fan_out_external"] = df["fan_out"]
    for c in ("scope_size", "fan_in", "fan_in_internal", "fan_in_external", "fan_out", "fan_out_internal",
              "fan_out_external", "n_versions", "n_maintainers", "n_keywords", "fan_in_dev", "fan_out_dev"):
        df[c] = df[c].astype("int32")
    df["in_B"] = df["in_A"] & (df["scope_size"] < 2)
    extra = pd.DataFrame({"name": ["err-1", "err-2", "nover-1"]})
    flags = pd.concat([df, extra], ignore_index=True)
    flags["in_A"] = flags["in_A"].fillna(False).astype(bool)
    flags["in_B"] = flags["in_B"].fillna(False).astype(bool)
    for c in ("scope_size", "created_year", "fan_in", "fan_in_external", "fan_out", "fan_out_external"):
        flags[c] = flags[c].fillna(0).astype("int32")
    flags["self_deps"] = np.int32(0)
    for c in ("no_graph", "no_profile", "name_collision", "no_version", "pre2010", "no_date",
              "post_snapshot", "types_only", "platform_binary", "security_placeholder", "bad_dependency"):
        flags[c] = False
    flags["family"] = flags["scope_size"] >= 2
    flags[["name", "scope", "scope_size", "created_year", "fan_in", "fan_in_external", "fan_out",
           "fan_out_external", "self_deps", "no_graph", "no_profile", "name_collision", "no_version",
           "pre2010", "no_date", "post_snapshot", "types_only", "platform_binary", "security_placeholder",
           "bad_dependency", "family", "in_A", "in_B"]].to_parquet(
        d / "07_inclusion_packages" / "inclusion_flags.parquet", index=False)
    a = df[df["in_A"]].copy()
    a["latest"] = "1.0.0"
    a["latest_p2"] = "1.0.0"
    a["dep_hash"] = ""
    a["deprecated"] = False
    a["keywords"] = [[] for _ in range(len(a))]
    a["n_peer"] = np.int32(0)
    a["n_opt"] = np.int32(0)
    a["file_count"] = 3.0
    cols = ["name", "scope", "scope_size", "created_date", "created_year", "latest", "latest_p2", "tarball",
            "dep_hash", "fan_in", "fan_in_internal", "fan_in_external", "fan_out", "fan_out_internal",
            "fan_out_external", "fan_in_dev", "fan_out_dev", "n_versions", "n_maintainers", "deprecated",
            "has_github", "n_keywords", "keywords", "n_peer", "n_opt"]
    a[cols + ["file_count", "unpacked"]].to_parquet(
        d / "07_inclusion_packages" / "population_with_families.parquet", index=False)
    fp = a[a["fan_in"] > 0]
    fp[cols].to_parquet(d / "fanin_population" / "fanin_population.parquet", index=False)
    fp[["name", "fan_in", "fan_in_clean", "in_B"]].assign(
        fan_in_clean=lambda x: x["fan_in_clean"].astype("int32")).to_parquet(
        d / "exploration" / "fanin_clean" / "fanin_clean.parquet", index=False)
    # profile (04_profile), one record per package
    with open(d / "04_profile" / "part1" / "shard_00000.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            c = r["created"].strftime("%Y-%m-%dT%H:%M:%S.000Z")
            f.write(json.dumps({"name": r["name"], "latest": "1.0.0", "n_maintainers": r["n_maintainers"],
                                "created": c, "modified": c, "n_versions": r["n_versions"]}) + "\n")
    # OSV zip
    with zipfile.ZipFile(root / "osv_npm_all.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for i, n in enumerate(sorted(T.mal)):
            z.writestr(f"MAL-2024-{i:04d}.json", json.dumps(
                {"id": f"MAL-2024-{i:04d}", "affected": [{"package": {"ecosystem": "npm", "name": n},
                                                         "versions": ["1.0.0"]}]}))
        for n in T.mal_withdrawn:
            z.writestr("MAL-2023-9999.json", json.dumps(
                {"id": "MAL-2023-9999", "withdrawn": "2024-01-01T00:00:00Z",
                 "affected": [{"package": {"ecosystem": "npm", "name": n}, "versions": ["1.0.0"]}]}))
        z.writestr("MAL-2024-8888.json", json.dumps(
            {"id": "MAL-2024-8888", "affected": [{"package": {"ecosystem": "PyPI", "name": names[0]}}]}))
        z.writestr("GHSA-xxxx-yyyy-zzzz.json", json.dumps(
            {"id": "GHSA-xxxx-yyyy-zzzz", "affected": [{"package": {"ecosystem": "npm", "name": names[1]}}]}))
    (root / "truth.json").write_text(json.dumps(T.to_json(), indent=1), encoding="utf-8")


# ── local server ──────────────────────────────────────────────────────
def make_tarball(name, tea):
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as tf:
            files = {"package/package.json": json.dumps({"name": name, "version": "1.0.0"}).encode(),
                     "package/index.js": b"module.exports = 1;\n"}
            if tea == "root":
                files["package/tea.yaml"] = b"---\nversion: 1.0.0\ncodeOwners:\n  - '0x" + b"ab" * 20 + b"'\n"
            elif tea == "deep":
                files["package/sub/tea.yaml"] = b"codeOwners:\n  - '0x" + b"cd" * 20 + b"'\n"
            for path, data in files.items():
                info = tarfile.TarInfo(path)
                info.size = len(data)
                info.mtime = 0
                tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


class Server:
    def __init__(self, truth):
        self.truth = truth
        self.hits = Counter()
        self.lock = threading.Lock()
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                server.handle(self)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()

    def _send(self, h, code, body=b"", headers=None):
        h.send_response(code)
        for k, v in (headers or {}).items():
            h.send_header(k, v)
        h.send_header("Content-Length", str(len(body)))
        h.end_headers()
        h.wfile.write(body)

    def handle(self, h):
        path = h.path
        T = self.truth
        if path.startswith("/tar/") and path.endswith(".tgz"):
            name = unquote(path[5:-4])
            with self.lock:
                self.hits[("tar", name)] += 1
                hit = self.hits[("tar", name)]
            fault = T.tar_fault.get(name)
            if name not in T.pkgs or fault == "404":
                return self._send(h, 404)
            if fault == "429x2" and hit <= 2:
                return self._send(h, 429, headers={"Retry-After": "1"})
            if fault == "503x1" and hit <= 1:
                return self._send(h, 503)
            if fault == "corrupt":
                return self._send(h, 200, b"\x1f\x8b\x08\x00garbage-not-a-gzip" * 4)
            return self._send(h, 200, make_tarball(name, T.tea.get(name)))
        if path.startswith("/reg/"):
            rest = unquote(path[5:])
            name, _, version = rest.rpartition("/")
            with self.lock:
                self.hits[("reg", name)] += 1
            if name not in T.pkgs or T.manifest_fault.get(name) == "404":
                return self._send(h, 404)
            acct = T.pkgs[name]["account"]
            body = json.dumps({"name": name, "version": version,
                               "_npmUser": {"name": acct, "email": f"{acct}@example.invalid"},
                               "maintainers": [{"name": acct, "email": f"{acct}@example.invalid"}]})
            return self._send(h, 200, body.encode(), {"Content-Type": "application/json"})
        return self._send(h, 404)
