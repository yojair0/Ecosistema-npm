"""Shared helpers for the dependency-farm study (farms/).

Importable without side effects. Every stage calls verify_protocol() first.
"""
import argparse
import glob
from array import array
import hashlib
import http.client
import importlib.util
import json
import logging
import os
import socket
import sys
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

FARMS_DIR = Path(__file__).resolve().parent
PROTOCOL_FILES = ("PROTOCOLO.md", "config.toml")
HASH_FILE = "protocol_hash.txt"
EXIT_PROTOCOL_MISMATCH = 2
DEFAULT_USER_AGENT = "UCN-research/1.0 (+https://github.com/yojair0/Ecosistema-npm)"


# ── Protocol freeze ──────────────────────────────────────────────────
def normalized_sha256(path):
    """SHA-256 of a file with CRLF turned into LF, so that git's autocrlf
    conversion on checkout does not change the hash."""
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def protocol_hashes(farms_dir=FARMS_DIR):
    """{'farms/PROTOCOLO.md': hex, 'farms/config.toml': hex} for the files as they are now."""
    farms_dir = Path(farms_dir)
    return {f"farms/{name}": normalized_sha256(farms_dir / name) for name in PROTOCOL_FILES}


def read_hash_file(farms_dir=FARMS_DIR):
    """The hashes stored in protocol_hash.txt, or None if the file does not exist."""
    path = Path(farms_dir) / HASH_FILE
    if not path.exists():
        return None
    stored = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, name = line.split(maxsplit=1)
        stored[name.strip()] = digest
    return stored


def verify_protocol(farms_dir=FARMS_DIR):
    """Exit with code 2 unless both protocol files match protocol_hash.txt.
    Returns {'protocol_sha256': ..., 'config_sha256': ...} for run_metadata.json."""
    stored = read_hash_file(farms_dir)
    if stored is None:
        print(f"ERROR: {Path(farms_dir) / HASH_FILE} does not exist: the protocol is not frozen. "
              "Run farms/00_freeze_protocol.py first.", file=sys.stderr)
        sys.exit(EXIT_PROTOCOL_MISMATCH)
    current = protocol_hashes(farms_dir)
    bad = [name for name in current if stored.get(name) != current[name]]
    if bad:
        print("ERROR: the frozen protocol was modified (hash mismatch): " + ", ".join(bad) +
              ". Stages refuse to run; a change needs a protocol v2.", file=sys.stderr)
        sys.exit(EXIT_PROTOCOL_MISMATCH)
    return {"protocol_sha256": current["farms/PROTOCOLO.md"],
            "config_sha256": current["farms/config.toml"]}


# ── Paths, config and arguments ──────────────────────────────────────
def repo_root():
    """The folder that holds data/07_inclusion_packages: the current one or a parent of farms/."""
    for p in [Path.cwd(), *FARMS_DIR.parents]:
        if (p / "data" / "07_inclusion_packages").is_dir():
            return p
    sys.exit("data/07_inclusion_packages not found: run from the repository root or pass --root")


def load_config(farms_dir=FARMS_DIR):
    with open(Path(farms_dir) / "config.toml", "rb") as f:
        return tomllib.load(f)


def base_parser(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    return parser


def resolve_root(arg):
    root = Path(arg).resolve() if arg else repo_root()
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    return root


def stage_dir(root, cfg, name):
    out = Path(root) / cfg["out_dir"] / name
    out.mkdir(parents=True, exist_ok=True)
    return out


def user_agent():
    """USER_AGENT from the repository's config.py, without importing anything else."""
    path = FARMS_DIR.parent / "config.py"
    try:
        spec = importlib.util.spec_from_file_location("repo_config", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.USER_AGENT
    except Exception:
        return DEFAULT_USER_AGENT


# ── Spanish formatting ───────────────────────────────────────────────
def n_es(v):
    """Integer with dot thousands: 4080297 -> '4.080.297'."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return f"{int(round(v)):,}".replace(",", ".")


def d_es(v, d=3):
    """Decimal with comma, dot thousands: 1234.5 -> '1.234,500'."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    s = f"{v:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def p_es(fraction, d=1):
    """Fraction as percent: 0.0123 -> '1,2%'."""
    if fraction is None or (isinstance(fraction, float) and np.isnan(fraction)):
        return "—"
    return d_es(fraction * 100, d) + "%"


def md_table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


# ── Files and metadata ───────────────────────────────────────────────
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def atomic_write_text(path, text):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_parquet(df, path):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    df.to_parquet(tmp, index=False)
    with open(tmp, "rb+") as f:
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_run_metadata(path):
    path = Path(path)
    if path.is_dir():
        path = path / "run_metadata.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def require_stage(root, cfg, name, allowed=("ok",)):
    """Exit unless the stage's run_metadata.json has one of the allowed statuses."""
    meta = read_run_metadata(Path(root) / cfg["out_dir"] / name)
    if meta is None or meta.get("status") not in allowed:
        status = None if meta is None else meta.get("status")
        sys.exit(f"Stage {name} has status {status!r}; it must be one of {list(allowed)} first.")
    return meta


class Run:
    """Collects checks and counts and writes run_metadata.json at the end of a stage."""

    def __init__(self, stage, script, out, protocol, params=None, inputs=None):
        self.stage, self.script, self.out = stage, Path(script), Path(out)
        self.protocol = protocol
        self.params = params or {}
        self.inputs = inputs or {}
        self.counts = {}
        self.checks = []
        self.started = time.strftime("%Y-%m-%d %H:%M:%S")
        self.t0 = time.time()

    def check(self, label, ok, detail=""):
        self.checks.append({"check": label, "ok": bool(ok), "detail": str(detail)})
        return ok

    @property
    def all_ok(self):
        return all(c["ok"] for c in self.checks)

    def checks_md(self):
        rows = [[c["check"], "ok" if c["ok"] else "FALLA", c["detail"]] for c in self.checks]
        return "## Verificaciones propias\n\n" + md_table(["Verificación", "Resultado", "Detalle"], rows)

    def write(self, status=None, extra=None):
        status = status or ("ok" if self.all_ok else "failed")
        meta = {"stage": self.stage, "status": status,
                "script": str(self.script.relative_to(FARMS_DIR.parent)) if FARMS_DIR.parent in
                self.script.parents else str(self.script),
                "script_sha256": sha256_file(self.script),
                **self.protocol,
                "started_at": self.started, "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "minutes": round((time.time() - self.t0) / 60, 2),
                "params": self.params, "inputs": self.inputs, "counts": self.counts,
                "checks": self.checks}
        if extra:
            meta.update(extra)
        atomic_write_text(self.out / "run_metadata.json",
                          json.dumps(meta, indent=2, ensure_ascii=False, default=_json_default))
        return status


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def input_info(path):
    """Size and modification time of an input file or of the files in a folder."""
    path = Path(path)
    if path.is_dir():
        files = sorted(p for p in path.rglob("*") if p.is_file())
        return {"path": str(path), "files": len(files), "bytes": sum(p.stat().st_size for p in files)}
    if path.exists():
        st = path.stat()
        return {"path": str(path), "bytes": st.st_size,
                "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))}
    return {"path": str(path), "exists": False}


def finish(run, status=None):
    """Write metadata and exit 1 if any check failed."""
    status = run.write(status)
    print(f"Stage {run.stage}: {status} ({len(run.checks)} checks)")
    if status == "failed":
        for c in run.checks:
            if not c["ok"]:
                print(f"  FAILED: {c['check']}: {c['detail']}", file=sys.stderr)
        sys.exit(1)


# ── Data readers ─────────────────────────────────────────────────────
def paths(root):
    root = Path(root)
    d = root / "data"
    return {"flags": d / "07_inclusion_packages" / "inclusion_flags.parquet",
            "pop_a": d / "07_inclusion_packages" / "population_with_families.parquet",
            "fanin_pop": d / "fanin_population" / "fanin_population.parquet",
            "fanin_clean": d / "exploration" / "fanin_clean" / "fanin_clean.parquet",
            "pass2": d / "pasada2",
            "profile": d / "04_profile",
            "curves": d / "presentation" / "fanin_cutoff_curve" / "curvas.csv"}


def pass2_shards(root):
    shards = sorted(glob.glob(str(paths(root)["pass2"] / "*.jsonl")))
    if not shards:
        sys.exit(f"no pass 2 shards in {paths(root)['pass2']}")
    return shards


def iter_pass2(root):
    """(name_lower, record) for every pass 2 record, in shard and line order."""
    for path in pass2_shards(root):
        with open(path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                yield d["name"].strip().lower(), d


def population_a(root):
    """Population A: sorted names and their scope_size and created_year, from inclusion_flags."""
    flags = pd.read_parquet(paths(root)["flags"], columns=["name", "in_A", "scope_size", "created_year"])
    a = flags[flags["in_A"]].drop(columns="in_A").sort_values("name").reset_index(drop=True)
    return a


def g3_clean(root):
    """G3 clean: scope_size < 2 and fan_in_clean >= 1 (names, sorted), with created_year."""
    pop = pd.read_parquet(paths(root)["fanin_pop"], columns=["name", "scope_size", "created_year"])
    clean = pd.read_parquet(paths(root)["fanin_clean"], columns=["name", "fan_in_clean"])
    g = pop.merge(clean, on="name", how="left")
    g["fan_in_clean"] = g["fan_in_clean"].fillna(0).astype("int64")
    g = g[(g["scope_size"] < 2) & (g["fan_in_clean"] >= 1)]
    return g.sort_values("name").reset_index(drop=True)


def edges_in_a(root, index):
    """Production edges src -> dst with both in A, lower case, without self-dependencies,
    with multiplicity (the rule of check_fanin_clean.py). Returns int32 arrays and counts.
    Compact int32 buffers (4 bytes per edge) instead of Python lists: 14 M edges fit in ~115 MB."""
    src, dst = array("i"), array("i")
    n_records = n_skipped = 0
    for name, d in iter_pass2(root):
        n_records += 1
        if "error" in d or d.get("sin_version"):
            n_skipped += 1
            continue
        s = index.get(name)
        if s is None:
            continue
        for dep in d.get("deps") or []:
            dep = dep.strip().lower()
            if dep == name:
                continue
            t = index.get(dep)
            if t is not None:
                src.append(s)
                dst.append(t)
    return (np.frombuffer(src, dtype=np.int32).copy(), np.frombuffer(dst, dtype=np.int32).copy(),
            {"records": n_records, "skipped_error_or_no_version": n_skipped})


# ── Bands ────────────────────────────────────────────────────────────
def band_index(f, edges):
    """Band of each Fan-In value: 0 for the first band, -1 for f < edges[0]."""
    return np.searchsorted(np.asarray(edges), np.asarray(f), side="right") - 1


def band_labels(edges):
    labels = []
    for i, lo in enumerate(edges):
        if i + 1 < len(edges):
            hi = edges[i + 1] - 1
            labels.append(str(lo) if hi == lo else f"{lo}–{hi}")
        else:
            labels.append(f"{lo} o más")
    return labels


# ── HTTP with retries ────────────────────────────────────────────────
class FetchResult:
    def __init__(self, status, code=None, attempts=0, value=None, detail=""):
        self.status, self.code, self.attempts, self.value, self.detail = status, code, attempts, value, detail


class CorruptBody(Exception):
    """The body arrived but could not be parsed (a corrupt gzip or bad JSON)."""


def fetch(url, handler, sec, ua, corrupt_retries=1, sleep=time.sleep):
    """GET url and pass the open response to handler(resp) -> value.
    404/410 -> not_found (no retry); 429 -> waits Retry-After or backoff; 5xx and network
    errors -> backoff; CorruptBody -> retried corrupt_retries times. Never raises."""
    max_retries = sec["max_retries"]
    base, cap, timeout = sec["backoff_base_s"], sec["backoff_max_s"], sec["timeout_s"]
    corrupt = 0
    last = FetchResult("network_error", detail="no attempt")
    for attempt in range(1, max_retries + 1):
        wait = min(cap, base * 2 ** (attempt - 1))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                value = handler(resp)
                return FetchResult("ok", resp.status, attempt, value)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return FetchResult("not_found", e.code, attempt)
            if e.code == 429:
                ra = e.headers.get("Retry-After") if e.headers else None
                try:
                    wait = min(cap, float(ra)) if ra is not None else wait
                except ValueError:
                    pass
                last = FetchResult("http_error", 429, attempt, detail="rate limited")
            elif 500 <= e.code < 600:
                last = FetchResult("http_error", e.code, attempt, detail="server error")
            else:
                return FetchResult("http_error", e.code, attempt, detail="client error")
        except CorruptBody as e:
            corrupt += 1
            last = FetchResult("corrupt", 200, attempt, detail=str(e)[:120])
            if corrupt > corrupt_retries:
                return last
        except (urllib.error.URLError, http.client.HTTPException, socket.timeout, ConnectionError,
                TimeoutError, OSError) as e:
            last = FetchResult("network_error", None, attempt, detail=f"{type(e).__name__}: {str(e)[:100]}")
        if attempt < max_retries:
            sleep(wait)
    return last


# ── Logging ──────────────────────────────────────────────────────────
def setup_logger(name, path):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(path, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger
