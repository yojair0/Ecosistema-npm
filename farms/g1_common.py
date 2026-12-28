"""Shared helpers of the G1 extension (farms/g1_*.py).

Extension to G1 (the population with families), decided after seeing the G3 results.
Same protocol and same thresholds; it changes no decision of protocol v1. The scripts of
the extension write only under <out_dir>/g1_extension/ and never modify a v1 file: they
read the v1 outputs and reuse v1 code by importing it.

Types over population A:
  P1        G3 clean (scope_size < 2, fan_in_clean >= 1), as in v1
  P2        packages with families and dependents (scope_size >= 2, fan_in_clean >= 1), as in v1
  G1        P1 | P2 (G1 clean)
  d_g1      packages of A with at least one dependency in G1 (defined like v1's is_d over G3)
  d_g1_out  d_g1 outside G1: the dependents whose evidence 2c downloads
"""
import importlib.util
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from common import FARMS_DIR, edges_in_a, read_run_metadata, sha256_file

LABEL = ("Extensión a G1 (población con familias), decidida después de ver los resultados de G3. "
         "Mismo protocolo y mismos umbrales; no cambia ninguna decisión de v1.")
EXT = "g1_extension"
STEP1 = "1_inventario"
THRESHOLDS_DEFAULT = FARMS_DIR / "thresholds.toml"  # where stage 2 writes it by default


def ext_dir(root, cfg, name):
    out = Path(root) / cfg["out_dir"] / EXT / name
    out.mkdir(parents=True, exist_ok=True)
    return out


def load_script(path, name):
    """Import a script whose file name is not a valid module name (e.g. 03a_tea_census.py).
    Only its definitions run; its main() is not called."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def v1_validation():
    """farms/04_validation.py as a module (for year_group, account_burst and crosstab)."""
    return load_script(FARMS_DIR / "04_validation.py", "v1_validation")


def thresholds_file(m02):
    """thresholds.toml as recorded by stage 2; if that path no longer exists (data/ copied from
    another PC or restored from a backup), farms/thresholds.toml. thresholds_check still compares
    its content with stage 2, so a wrong file fails the check."""
    stored = Path(m02["params"]["thresholds_out"])
    return stored if stored.exists() else THRESHOLDS_DEFAULT


def thresholds_check(run, root, cfg, protocol):
    """thresholds.toml must be the file stage 2 wrote: the protocol hashes and the chosen level
    inside it, and every threshold row, equal to stage 2 (señales.csv and run_metadata.json).
    Adds one check to run and returns (sha256, path)."""
    base = Path(root) / cfg["out_dir"]
    m02 = read_run_metadata(base / "02_signals")
    path = thresholds_file(m02)
    fallback = path != Path(m02["params"]["thresholds_out"])
    with open(path, "rb") as f:
        thr = tomllib.load(f)
    csv = pd.read_csv(base / "02_signals" / "señales.csv", encoding="utf-8")
    toml_rows = pd.DataFrame(thr["threshold"])
    keys = ["level", "path", "type", "signal", "band", "p"]
    m = toml_rows.merge(csv, on=keys, how="outer", suffixes=("_toml", "_csv"), indicator=True)
    same_rows = bool((m["_merge"] == "both").all()) and len(toml_rows) == len(csv)
    if same_rows:
        # señales.csv rounds some floats in the last digit; thresholds.toml keeps repr(float)
        same_rows = (np.array_equal(m["n_ref_toml"].to_numpy(), m["n_ref_csv"].to_numpy())
                     and bool(np.isclose(m["threshold_toml"].to_numpy(dtype=float),
                                         m["threshold_csv"].to_numpy(dtype=float), rtol=1e-12, atol=0,
                                         equal_nan=True).all())
                     and bool((m["off_toml"].astype(bool) == m["off_csv"].astype(bool)).all()))
    same_head = (thr["protocol_sha256"] == protocol["protocol_sha256"]
                 and thr["config_sha256"] == protocol["config_sha256"]
                 and thr["chosen_level"] == m02["counts"]["chosen_level"])
    sha = sha256_file(path)
    note = "; ruta guardada no existe; se usó farms/thresholds.toml" if fallback else ""
    run.check("thresholds.toml es el que escribió la etapa 2 (huellas, nivel elegido y cada umbral igual a "
              "señales.csv)", same_rows and same_head, f"{len(toml_rows)} umbrales; sha256 {sha[:12]}…{note}")
    return sha, path


def thresholds_same_as_step1(run, root, cfg, sha):
    """Later steps: thresholds.toml has the hash that step 1 recorded."""
    m1 = read_run_metadata(Path(root) / cfg["out_dir"] / EXT / STEP1)
    recorded = None if m1 is None else m1["params"].get("thresholds_sha256")
    run.check("thresholds.toml tiene la misma huella que registró el paso 1", recorded == sha,
              f"paso 1 {str(recorded)[:12]}…, ahora {sha[:12]}…")


def universe(root, cfg, run=None):
    """signals.parquet of stage 2 (one row per package of A, sorted by name) with the types of
    the extension, and the production graph of A (src, dst as int32 arrays, with multiplicity).
    If run is given, checks that the graph's in-degree equals stage 2's Fan-In in all of A."""
    base = Path(root) / cfg["out_dir"]
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet",
                          columns=["name", "type", "is_d", "f", "scope_size", "created_year", "mark_direct",
                                   "mark_propagated"])
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    if run is not None:
        indeg = np.bincount(dst, minlength=len(names))
        run.check("Grado de entrada del grafo = Fan-In limpio de la etapa 2, en todo A",
                  np.array_equal(indeg, sig["f"].to_numpy()), f"{int((indeg != sig['f'].to_numpy()).sum())} distintos")
    typ = sig["type"].to_numpy()
    g1 = (typ == "P1") | (typ == "P2")
    d = np.zeros(len(sig), dtype=bool)
    d[src[g1[dst]]] = True
    sig["in_g1"] = g1
    sig["d_g1"] = d
    sig["d_g1_out"] = d & ~g1
    return sig, src, dst
