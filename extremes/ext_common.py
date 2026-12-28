"""Shared paths, formatting and checks of extremes/. Not frozen: only rules.py is.

verify_definitions() is called first by every script that runs after part 1: it exits with code 2 unless
data/extremes/frozen_definitions.md matches its .sha256 and the hashes written inside it (rules.py and
1_definition/download_sample.csv) match the files as they are now.

Reports use English number format (4,080,297; 0.286; 1.7%); farms/common.py formats in Spanish, so its
n_es/d_es/p_es and Run.checks_md() are not used here.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "farms"))
sys.path.insert(0, str(HERE.parent / "strata_relations"))
from common import md_table, normalized_sha256  # noqa: E402

OUT = Path("data") / "extremes"
DEF_MD = OUT / "frozen_definitions.md"
DEF_SHA = OUT / "frozen_definitions.sha256"
D1 = OUT / "1_definition"
D2_LIST = OUT / "2_listing"
D2_ACC = OUT / "2_accounts"
D3 = OUT / "3_description"
SECTIONS = D3 / "sections"
DOWNLOAD = D1 / "download_sample.csv"
FLAGS = D1 / "extremes.parquet"
SAMPLE_FLAGS = D1 / "sample_extremes.csv"
RULES = HERE / "rules.py"
EXIT_FROZEN = 2

PATHS = {"population": Path("data") / "07_inclusion_packages" / "population_with_families.parquet",
         "tea_3a": Path("data") / "exploration" / "farms" / "03a_tea" / "tea.parquet",
         "tea_2a": Path("data") / "exploration" / "farms" / "g1_extension" / "2a_tea_p2" / "tea.parquet",
         "x3_families": Path("data") / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet",
         "x3_accounts": Path("data") / "exploration" / "fanin_explain" / "cuentas_internas.csv",
         "signals": Path("data") / "exploration" / "farms" / "02_signals" / "signals.parquet",
         "mal": Path("data") / "exploration" / "farms" / "03b_osv" / "mal.parquet",
         "farmfree": Path("data") / "exploration" / "farms" / "05_fanin" / "fanin_farmfree.parquet",
         "acc_3c": Path("data") / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet",
         "acc_2c": Path("data") / "exploration" / "farms" / "g1_extension" / "2c_npm_user" / "npm_user.parquet",
         "acc_zero": Path("data") / "strata_sample_use" / "npm_user_zero" / "npm_user.parquet",
         "acc_v2": Path("data") / "strata_sample_use_v2" / "npm_user_v2" / "npm_user.parquet",
         "acc_ext": D2_ACC / "npm_user.parquet"}
ACC_BEFORE = ("acc_3c", "acc_2c", "acc_zero", "acc_v2")
ACC_ALL = ACC_BEFORE + ("acc_ext",)

RULES_LINE = re.compile(r"Hash of `extremes/rules\.py`: `([0-9a-f]{64})`")
DOWNLOAD_LINE = re.compile(r"Hash of `1_definition/download_sample\.csv`: `([0-9a-f]{64})`")


# ── English number format ──────────────────────────────────────────────
def _missing(v):
    return v is None or (isinstance(v, float) and np.isnan(v))


def n_en(v):
    """Integer with comma thousands: 4080297 -> '4,080,297'."""
    if _missing(v):
        return "—"
    return f"{int(round(v)):,}"


def d_en(v, d=3):
    """Decimal with point, comma thousands: 1234.5 -> '1,234.500'."""
    if _missing(v):
        return "—"
    return f"{v:,.{d}f}"


def p_en(fraction, d=1):
    """Fraction as percent: 0.0123 -> '1.2%'."""
    if _missing(fraction):
        return "—"
    return d_en(fraction * 100, d) + "%"


def checks_md(run):
    """The run's own checks as a Markdown table, in English."""
    rows = [[c["check"], "ok" if c["ok"] else "FAILED", c["detail"]] for c in run.checks]
    return "## Own checks\n\n" + md_table(["Check", "Result", "Detail"], rows)


# ── frozen definitions ─────────────────────────────────────────────────
def frozen_hashes(root):
    """(definitions, rules, download) hashes stored, or None if the definitions are not frozen."""
    md, sha = Path(root) / DEF_MD, Path(root) / DEF_SHA
    if not md.exists() or not sha.exists():
        return None
    text = md.read_text(encoding="utf-8")
    r, d = RULES_LINE.search(text), DOWNLOAD_LINE.search(text)
    return {"definitions": sha.read_text(encoding="utf-8").split()[0], "rules": r.group(1) if r else None,
            "download": d.group(1) if d else None}


def verify_definitions(root):
    """Exit 2 unless the frozen definitions, rules.py and download_sample.csv are unchanged."""
    stored = frozen_hashes(root)
    if stored is None:
        print(f"ERROR: {Path(root) / DEF_MD} does not exist: the definitions are not frozen. "
              "Run extremes/define_extremes.py first.", file=sys.stderr)
        sys.exit(EXIT_FROZEN)
    now = {"definitions": normalized_sha256(Path(root) / DEF_MD), "rules": normalized_sha256(RULES),
           "download": normalized_sha256(Path(root) / DOWNLOAD) if (Path(root) / DOWNLOAD).exists() else None}
    bad = [k for k in now if stored.get(k) != now[k]]
    if bad:
        print("ERROR: a frozen file changed (" + ", ".join(bad) + "): frozen_definitions.md, rules.py or "
              "download_sample.csv. The scripts refuse to run.", file=sys.stderr)
        sys.exit(EXIT_FROZEN)
    return {f"sha256_{k}": v for k, v in now.items()}


# ── publishing accounts ────────────────────────────────────────────────
def load_accounts(root, sources=ACC_ALL):
    """(publisher by name, names answered ok without _npmUser, names listed anywhere). The first source
    that has an account wins (they never disagree; checked in v1)."""
    frames = []
    for k in sources:
        p = Path(root) / PATHS[k]
        if p.exists():
            d = pd.read_parquet(p, columns=["name", "status", "publisher"])
            d["source"] = k
            frames.append(d)
    if not frames:
        return pd.Series(dtype=object), set(), set()
    a = pd.concat(frames, ignore_index=True)
    ok = a[(a["status"] == "ok") & a["publisher"].notna()].drop_duplicates("name")
    nopub = set(a.loc[(a["status"] == "ok") & a["publisher"].isna(), "name"]) - set(ok["name"])
    return ok.set_index("name")["publisher"], nopub, set(a["name"])


def account_a(root):
    """The real name of x3's account A, kept in memory only (never written)."""
    p = Path(root) / PATHS["x3_accounts"]
    if not p.exists():
        return None
    c = pd.read_csv(p, keep_default_na=False, dtype=str)
    row = c[c["cuenta"].str.strip().isin(["A", "cuenta A"])]       # x3 (in Spanish) writes "cuenta A"
    return row["publisher"].iloc[0] if len(row) else None
