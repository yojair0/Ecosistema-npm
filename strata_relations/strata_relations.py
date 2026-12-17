#!/usr/bin/env python3
"""
strata_relations.py -- relations per Fan-In stratum (exploratory).

The strata are the partner's "6 tramos, con pico" (data/strata_definition/strata.csv, read from
her checkout, never recomputed). On top of her definition (G1, registry Fan-In) come three
alignment columns, each changing one thing with respect to the previous one:
  (a) the same cuts, packages reassigned with the clean Fan-In (fanin_clean.parquet);
  (b) without the packages used only by their own account: in G3, x3's solo_mismo_autor = True;
      in P2 and G1, x3 with families' solo_familia_o_autor = True (used only by their family or
      their account; in P1 it equals solo_mismo_autor, which is checked);
  (c) without the packages marked by farms v1 (direct or propagated), on top of (b).
In P2 and G1 the former "(c) on top of (a)" (computed while (b) was pending) is kept as a data
row. The shared random generator is consumed in the same order as before (G3 base/a/b/c, then
P2 and G1 base/a/(c) on (a)), so those rows do not change; P2's and G1's (b) and (c) use their
own generators.
Populations: G3 (no families, the main one), P2 (families) and G1 (all).

Per stratum: composition, median and IQR of the external variables, Kruskal-Wallis epsilon^2
between strata (95% interval by bootstrap stratified by stratum), trend with the stratum
number, and Spearman within each stratum with the Fan-In and with the Fan-Out (Bonett-Wright
intervals), pooled over the strata in two ways (weights n - 3, and equal weights).
The partner's within_strata_spearman.csv and between_strata.csv are reproduced first.
The readings are fixed below (READING) before running.

Input : <partner>/data/strata_definition/strata.csv,
        <partner>/data/strata_population_profile/{within_strata_spearman,between_strata}.csv,
        <partner>/data/sample_jtmetrics/{sample,attempts}.csv (data/strata_jtmetrics_sample/ before
        her commit e46728a renamed it; the new name is looked up first),
        data/fanin_population/fanin_population.parquet, data/exploration/fanin_clean/fanin_clean.parquet,
        data/exploration/fanin_explain/fanin_mismo_autor.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/exploration/farms/02_signals/signals.parquet
Output: data/strata_relations/ (reporte.md, CSVs, PNGs, run_metadata.json)

    python strata_relations/strata_relations.py --entrada-companera ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal, rankdata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "farms"))
from common import (Run, atomic_write_text, check_fanin_population, d_es, finish, input_info,  # noqa: E402
                    md_table, n_es, p_es)

STRATA_CONFIG = "6 tramos, con pico"
SNAPSHOT_DATE = pd.Timestamp("2026-09-18")
SEED = 20261123
N_BOOT = 1000
Z = 1.959963984540054
FOCUS_YEAR = 2024
SIGNALS = ("s1", "s2", "s3", "s4", "s5")
OUT_SUB = Path("data") / "strata_relations"

# variable, label, log scale in charts, binary
VARS = [("n_versions", "Versiones", True, False), ("n_maintainers", "Mantenedores", True, False),
        ("age_years", "Edad (años)", False, False), ("has_github", "En GitHub", False, True),
        ("n_keywords", "Palabras clave", True, False), ("fan_out_dev", "Dependencias de desarrollo", True, False),
        ("fan_in_dev", "Dependientes de desarrollo", True, False), ("fan_out", "Fan-Out", True, False)]
LABEL = {v: lab for v, lab, _, _ in VARS}
REFS = (("n_versions", "Versiones"), ("fan_in_dev", "Dependientes de desarrollo"))
POPS = (("G3", "G3, sin familias (principal)"), ("P2", "P2, solo familias"), ("G1", "G1, todos"))
COL_LABEL = {"base": "base (la suya: Fan-In del registro)", "a": "(a) Fan-In limpio",
             "b": "(b) sin los usados solo por su autor", "c": "(c) sin los marcados por v1",
             "c_sin_b": "(c) sobre (a), sin aplicar (b) (dato, la de la corrida anterior)"}
COL_LABEL_FAM = {"b": "(b) sin los usados solo por su familia o su autor"}   # P2 and G1
X3F = Path("data") / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet"


def col_label(pop, key):
    return COL_LABEL_FAM.get(key, COL_LABEL[key]) if pop != "G3" else COL_LABEL[key]
# the partner's definitions, for the reproduction only (10_strata_population_profile.py)
HER_NUMERIC = ["n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "fan_out"]
HER_BINARY = ["has_github", "deprecated", "familia"]
HER_CORR = ["n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "has_github",
            "deprecated", "familia"]

READING = """\
## Lecturas fijadas antes de correr

**Exploratorio: no cambia los tramos ni la muestra.** Los cortes son los de `strata.csv` ("6 tramos, con pico":
1, 4, 13, 50, 164 y 454), fijos. Ningún criterio usa un corte convencional de tamaño de efecto: cada uno se apoya en el
intervalo del 95% o en variables de referencia medidas en estos mismos datos.

- **L-B, entre tramos.** Para cada variable, épsilon² de Kruskal-Wallis (H/(n−1)) con intervalo del 95% (bootstrap
  estratificado por tramo, 1.000 réplicas, semilla 20261123). Se compara con **Versiones** y con **Dependientes de
  desarrollo**, con el intervalo de la diferencia de épsilon² en las mismas réplicas: "se separa más que …" si queda
  entero sobre 0, "menos que …" si queda entero bajo 0, "igual que …" si contiene el 0. Las referencias son, en G3
  limpio (x3), la variable del perfil que más se asocia sin ser otra forma de uso (ρ 0,227) y la que más se asocia de
  todas (0,412).
- **L-C, tendencia.** ρ de la variable con el número de tramo (1 a 6), con intervalo por el mismo bootstrap: "sube con
  el tramo" o "baja con el tramo" si el intervalo excluye el 0; si no, "sin tendencia". Se marca, como dato, si las
  medianas no son monótonas.
- **L-D, dentro de los tramos** (con el Fan-In y con el Fan-Out). ρ de Spearman en cada tramo con intervalo de
  Bonett-Wright, y el ρ combinado de los 6 tramos (promedio de z de Fisher) calculado de dos formas: ponderado por
  n − 3, y con los tramos pesando igual. Con el ρ de la población (todos los tramos juntos):
  - "se mantiene dentro de los tramos": el combinado excluye el 0 con el mismo signo que la población, que también
    lo excluye;
  - "la relación es entre tramos": la población excluye el 0 y el combinado no;
  - "cambia de signo dentro de los tramos": los dos excluyen el 0 con signos opuestos;
  - "aparece solo dentro de los tramos": el combinado excluye el 0 y la población no;
  - "sin relación": ninguno excluye el 0.
  La lectura vale solo si las dos formas del combinado coinciden; si no, **"depende del peso de los tramos"**. El
  rango restringido de cada tramo achica ρ, así que los tamaños no se comparan entre tramos; el signo y el intervalo
  sí. Como medida de cuánto achica la restricción por sí sola se informa el cociente combinado / población de
  Dependientes de desarrollo.
- **L-A, alineación.** Una columna de alineación **importa** si cambia alguna lectura L-B, L-C o L-D respecto de la
  columna anterior. Que un valor quede fuera del intervalo de la columna anterior se informa solo como dato.
- **Muestra de JTMetrics.** Un paquete de la muestra que con una columna queda con Fan-In 0 o en otro tramo está fuera
  del diseño de esa columna y necesitaría reemplazo. Es un criterio de diseño, no estadístico.
"""


# ── statistics (pure functions, tested on hand-made data) ────────────────
def assign(f, edges):
    """Stratum 1..k of each Fan-In value (inclusive lower bounds, as the partner); 0 if f < edges[0]."""
    return np.searchsorted(np.asarray(edges), np.asarray(f), side="right")


def spearman(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 3:
        return np.nan
    rx, ry = rankdata(x[m]), rankdata(y[m])
    dx, dy = rx - rx.mean(), ry - ry.mean()
    den = np.sqrt((dx * dx).sum() * (dy * dy).sum())
    return float((dx * dy).sum() / den) if den > 0 else np.nan


def h_from_table(m):
    """Kruskal-Wallis H (with tie correction) from a strata x values count table."""
    m = np.asarray(m, dtype=float)
    m = m[m.sum(1) > 0]
    n_j, c = m.sum(1), m.sum(0)
    n = c.sum()
    if len(n_j) < 2 or n < 2:
        return np.nan
    mid = np.cumsum(c) - (c - 1) / 2
    r = m @ mid
    h = 12 / (n * (n + 1)) * np.sum(r ** 2 / n_j) - 3 * (n + 1)
    corr = 1 - np.sum(c ** 3 - c) / (n ** 3 - n)
    return float(h / corr) if corr > 0 else np.nan


def rho_from_table(m):
    """Spearman between the value (columns) and the stratum number (rows) from a count table."""
    m = np.asarray(m, dtype=float)
    m = m[m.sum(1) > 0]
    n_j, c = m.sum(1), m.sum(0)
    n = c.sum()
    rx = np.cumsum(c) - (c - 1) / 2
    ry = np.cumsum(n_j) - (n_j - 1) / 2
    mu = (n + 1) / 2
    cov = ((ry - mu)[:, None] * (rx - mu)[None, :] * m).sum()
    vx, vy = (c * (rx - mu) ** 2).sum(), (n_j * (ry - mu) ** 2).sum()
    return float(cov / np.sqrt(vx * vy)) if vx > 0 and vy > 0 else np.nan


def table(strata, code, k, kvals):
    return np.bincount(strata * kvals + code, minlength=(k + 1) * kvals).reshape(k + 1, kvals)[1:]


def bw_interval(r, n):
    """95% interval of a Spearman rho (Bonett-Wright: Fisher z with SE sqrt((1 + r^2/2)/(n - 3)))."""
    if n is None or n < 4 or r is None or np.isnan(r) or abs(r) >= 1:
        return (np.nan, np.nan) if (r is None or np.isnan(r) or n is None or n < 4) else (r, r)
    z, se = np.arctanh(r), np.sqrt((1 + r * r / 2) / (n - 3))
    return float(np.tanh(z - Z * se)), float(np.tanh(z + Z * se))


def pooled(rhos, ns, weights="n"):
    """Pooled within-stratum rho (mean of Fisher z), weights n - 3 or equal; with its 95% interval."""
    r, n = np.asarray(rhos, dtype=float), np.asarray(ns, dtype=float)
    ok = ~np.isnan(r) & (n >= 4) & (np.abs(r) < 1)
    r, n = r[ok], n[ok]
    if not len(r):
        return np.nan, (np.nan, np.nan)
    z = np.arctanh(r)
    v = (1 + r * r / 2) / (n - 3)
    w = (n - 3) if weights == "n" else np.ones(len(r))
    zbar = float((w * z).sum() / w.sum())
    se = float(np.sqrt((w ** 2 * v).sum()) / w.sum())
    return float(np.tanh(zbar)), (float(np.tanh(zbar - Z * se)), float(np.tanh(zbar + Z * se)))


def interval(a):
    a = np.asarray(a, dtype=float)
    a = a[~np.isnan(a)]
    return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if len(a) else (np.nan, np.nan)


def excludes_zero(ci):
    return not (np.isnan(ci[0]) or np.isnan(ci[1])) and (ci[0] > 0 or ci[1] < 0)


def read_ld(pop_rho, pop_ci, pool_rho, pool_ci):
    ps, qs = excludes_zero(pop_ci), excludes_zero(pool_ci)
    if ps and qs:
        return ("se mantiene dentro de los tramos" if np.sign(pop_rho) == np.sign(pool_rho)
                else "cambia de signo dentro de los tramos")
    if ps:
        return "la relación es entre tramos"
    if qs:
        return "aparece solo dentro de los tramos"
    return "sin relación"


def read_ld_both(pop_rho, pop_ci, pn, pn_ci, pe, pe_ci):
    a, b = read_ld(pop_rho, pop_ci, pn, pn_ci), read_ld(pop_rho, pop_ci, pe, pe_ci)
    return a if a == b else "depende del peso de los tramos"


def read_lb(diff_ci, ref_label):
    if np.isnan(diff_ci[0]):
        return "—"
    if diff_ci[0] > 0:
        return f"más que {ref_label}"
    if diff_ci[1] < 0:
        return f"menos que {ref_label}"
    return f"igual que {ref_label}"


def read_lc(ci):
    if not excludes_zero(ci):
        return "sin tendencia"
    return "sube con el tramo" if ci[0] > 0 else "baja con el tramo"


def stratified_index(strata_rows, rng):
    return np.concatenate([rows[rng.integers(0, len(rows), len(rows))] for rows in strata_rows if len(rows)])


# ── data ────────────────────────────────────────────────────────────────
def read_partner_csv(path):
    return pd.read_csv(path, encoding="utf-8", keep_default_na=False, na_values=[""])


# Her commit e46728a renamed data/strata_jtmetrics_sample to data/sample_jtmetrics (same packages);
# 3e35e2c added the Fan-In = 0 sample. The new names are looked up first.
SAMPLE_DIRS = ("sample_jtmetrics", "strata_jtmetrics_sample")
ZERO_SAMPLE_DIRS = ("sample_jtmetrics_zero",)


def partner_sample_dir(partner, zero=False):
    data = Path(partner) / "data"
    names = ZERO_SAMPLE_DIRS if zero else SAMPLE_DIRS
    for name in names:
        if (data / name / "sample.csv").is_file():
            return data / name
    raise FileNotFoundError(f"no sample.csv in {data} under any of: {', '.join(names)}")


def load_partner(partner):
    p = Path(partner)
    sample_dir = partner_sample_dir(p)
    strata = pd.read_csv(p / "data" / "strata_definition" / "strata.csv", encoding="utf-8")
    s = strata[strata["configuracion"] == STRATA_CONFIG].sort_values("tramo")
    edges = [int(x) for x in s["desde"]]
    labels = list(s["fan_in"])
    meta = json.loads((p / "data" / "strata_definition" / "run_metadata.json").read_text(encoding="utf-8"))
    within = pd.read_csv(p / "data" / "strata_population_profile" / "within_strata_spearman.csv", encoding="utf-8")
    between = pd.read_csv(p / "data" / "strata_population_profile" / "between_strata.csv", encoding="utf-8")
    sample = pd.read_csv(sample_dir / "sample.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    attempts = pd.read_csv(sample_dir / "attempts.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    try:
        commit = subprocess.run(["git", "-C", str(p), "rev-parse", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
    return {"edges": edges, "labels": labels, "meta_edges": meta["edges"][STRATA_CONFIG], "within": within,
            "between": between, "sample": sample, "attempts": attempts, "commit": commit,
            "sample_dir": sample_dir.relative_to(p).as_posix()}


def recover_names(sample, attempts):
    """Names that pandas turned empty (e.g. the npm package 'nan') are taken from attempts.csv by
    (tramo, order); attempts.csv must also be read with keep_default_na=False."""
    s = sample.copy()
    key = attempts.set_index(["tramo", "order"])["name"]
    empty = s["name"].fillna("") == ""
    s.loc[empty, "name"] = [key.get((t, o), "") for t, o in zip(s.loc[empty, "tramo"], s.loc[empty, "order"])]
    return s, int(empty.sum())


def load_ours(root):
    d = Path(root) / "data"
    fp = pd.read_parquet(d / "fanin_population" / "fanin_population.parquet",
                         columns=["name", "scope_size", "created_date", "created_year", "fan_in", "fan_out",
                                  "fan_in_dev", "fan_out_dev", "n_versions", "n_maintainers", "n_keywords",
                                  "has_github", "deprecated", "n_peer", "n_opt"])
    fp = fp[fp["fan_in"] > 0].reset_index(drop=True)
    fc = pd.read_parquet(d / "exploration" / "fanin_clean" / "fanin_clean.parquet", columns=["name", "fan_in_clean"])
    x3 = pd.read_parquet(d / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet",
                         columns=["name", "solo_mismo_autor"])
    x3f = pd.read_parquet(Path(root) / X3F, columns=["name", "solo_familia_o_autor"])
    sig = pd.read_parquet(d / "exploration" / "farms" / "02_signals" / "signals.parquet",
                          columns=["name", "mark_direct", "mark_propagated"] + [f"over_pair_{s}" for s in SIGNALS])
    df = fp.merge(fc, on="name", how="left").merge(x3, on="name", how="left").merge(sig, on="name", how="left")
    df = df.merge(x3f, on="name", how="left")
    df["en_x3f"] = df["name"].isin(set(x3f["name"]))
    df["age_years"] = (SNAPSHOT_DATE - pd.to_datetime(df["created_date"])).dt.days / 365.25
    for col in ("has_github", "deprecated"):
        df[col] = df[col].fillna(0).astype(bool).astype(np.int8)
    df["familia"] = (df["scope_size"] >= 2).astype(np.int8)
    df["fan_in_clean"] = df["fan_in_clean"].fillna(0).astype(np.int64)
    df["solo"] = df["solo_mismo_autor"].astype("boolean")
    df["solo_fam"] = df["solo_familia_o_autor"].astype("boolean")
    for c in ["mark_direct", "mark_propagated"] + [f"over_pair_{s}" for s in SIGNALS]:
        df[c] = df[c].fillna(False).astype(bool)
    df["marcado"] = df["mark_direct"] | df["mark_propagated"]
    return df


def columns_for(df, pop):
    """The alignment columns of one population, in the order they are computed:
    (key, mask, Fan-In column, previous column, own generator). own generator False = the shared one,
    consumed in the same order as in the first runs; True = a generator of its own."""
    fam = df["scope_size"] >= 2
    popm = {"G3": ~fam, "P2": fam, "G1": pd.Series(True, index=df.index)}[pop].to_numpy()
    base = popm & (df["fan_in"] > 0).to_numpy()
    a = popm & (df["fan_in_clean"] >= 1).to_numpy()
    marked = df["marcado"].to_numpy()
    cols = [("base", base, "fan_in", None, False), ("a", a, "fan_in_clean", "base", False)]
    solo_col = "solo" if pop == "G3" else "solo_fam"
    b = a & ~(df[solo_col] == True).fillna(False).to_numpy(dtype=bool)  # noqa: E712
    if pop == "G3":
        cols += [("b", b, "fan_in_clean", "a", False), ("c", b & ~marked, "fan_in_clean", "b", False)]
    else:
        cols += [("c_sin_b", a & ~marked, "fan_in_clean", "a", False),
                 ("b", b, "fan_in_clean", "a", True), ("c", b & ~marked, "fan_in_clean", "b", True)]
    return cols


DISPLAY = ("base", "a", "b", "c", "c_sin_b")


# ── one population x column ─────────────────────────────────────────────
def is_true(v):
    """True only for a real True (pandas' nullable booleans can be NA)."""
    return v is not pd.NA and not (isinstance(v, float) and np.isnan(v)) and bool(v)


def analyze(df, mask, fcol, edges, rng, n_boot=N_BOOT, solo_ok=True, solo_col="solo"):
    """solo_col: 'solo' (x3, G3) or 'solo_fam' (x3 with families, P2 and G1) for pct_solo_autor."""
    k = len(edges)
    sub = df[mask].reset_index(drop=True)
    F = sub[fcol].to_numpy()
    t = assign(F, edges)
    res = {"n": len(sub), "strata": t, "sub": sub, "F": F}
    # composition
    comp = []
    for j in range(1, k + 1):
        g = sub[t == j]
        row = {"tramo": j, "paquetes": len(g),
               "pct_solo_autor": (float((g[solo_col] == True).sum() / len(g))  # noqa: E712
                                  if (len(g) and solo_ok) else np.nan),
               "pct_marca_directa": float(g["mark_direct"].mean()) if len(g) else np.nan,
               "pct_marca_propagada": float(g["mark_propagated"].mean()) if len(g) else np.nan,
               "pct_2024": float((g["created_year"] == FOCUS_YEAR).mean()) if len(g) else np.nan}
        for s in SIGNALS:
            row[f"pct_{s}_sobre_p99"] = float(g[f"over_pair_{s}"].mean()) if len(g) else np.nan
        comp.append(row)
    res["composition"] = pd.DataFrame(comp)
    # descriptives
    desc = []
    for v, _, _, binary in VARS:
        for j in list(range(1, k + 1)) + [0]:
            x = sub[v].to_numpy(dtype=float) if j == 0 else sub.loc[t == j, v].to_numpy(dtype=float)
            x = x[~np.isnan(x)]
            row = {"variable": v, "tramo": "total" if j == 0 else j, "n": len(x)}
            if binary:
                row["pct_si"] = float(x.mean()) if len(x) else np.nan
            else:
                row.update({"q1": float(np.percentile(x, 25)) if len(x) else np.nan,
                            "mediana": float(np.median(x)) if len(x) else np.nan,
                            "q3": float(np.percentile(x, 75)) if len(x) else np.nan})
            desc.append(row)
    res["descriptives"] = pd.DataFrame(desc)
    # between strata: point estimates and a paired stratified bootstrap
    strata_rows = [np.flatnonzero(t == j) for j in range(1, k + 1)]
    codes = {}
    for v, _, _, _ in VARS:
        u, inv = np.unique(sub[v].to_numpy(dtype=float), return_inverse=True)
        codes[v] = (inv.astype(np.int64), len(u))
    point = {}
    for v, _, _, _ in VARS:
        code, kv = codes[v]
        m = table(t, code, k, kv)
        h = h_from_table(m)
        point[v] = {"H": h, "eps2": h / (len(sub) - 1), "rho_tramo": rho_from_table(m)}
    boot = {v: {"eps2": np.empty(n_boot), "rho": np.empty(n_boot)} for v, _, _, _ in VARS}
    n = len(sub)
    for b in range(n_boot):
        idx = stratified_index(strata_rows, rng)
        tb = t[idx]
        for v, _, _, _ in VARS:
            code, kv = codes[v]
            m = table(tb, code[idx], k, kv)
            boot[v]["eps2"][b] = h_from_table(m) / (n - 1)
            boot[v]["rho"][b] = rho_from_table(m)
    between = []
    for v, lab, _, binary in VARS:
        e_ci, r_ci = interval(boot[v]["eps2"]), interval(boot[v]["rho"])
        row = {"variable": v, "etiqueta": lab, "n": n, "H": point[v]["H"], "eps2": point[v]["eps2"],
               "eps2_ic_bajo": e_ci[0], "eps2_ic_alto": e_ci[1], "rho_tramo": point[v]["rho_tramo"],
               "rho_tramo_ic_bajo": r_ci[0], "rho_tramo_ic_alto": r_ci[1], "lectura_LC": read_lc(r_ci)}
        d = res["descriptives"]
        if binary:
            seq = d[(d["variable"] == v) & (d["tramo"] != "total")]["pct_si"].to_numpy()
        else:
            seq = d[(d["variable"] == v) & (d["tramo"] != "total")]["mediana"].to_numpy()
        diffs = np.diff(seq[~np.isnan(seq)])
        row["medianas_monotonas"] = bool((diffs >= 0).all() or (diffs <= 0).all())
        for ref, rlab in REFS:
            if ref == v:
                row[f"dif_{ref}_ic_bajo"] = row[f"dif_{ref}_ic_alto"] = np.nan
                row[f"LB_{ref}"] = "referencia"
            else:
                dci = interval(boot[v]["eps2"] - boot[ref]["eps2"])
                row[f"dif_{ref}_ic_bajo"], row[f"dif_{ref}_ic_alto"] = dci
                row[f"LB_{ref}"] = read_lb(dci, rlab)
        between.append(row)
    res["between"] = pd.DataFrame(between)
    # within strata, with the Fan-In and with the Fan-Out
    within, readings = [], []
    for axis, ycol in (("Fan-In", F.astype(float)), ("Fan-Out", sub["fan_out"].to_numpy(dtype=float))):
        for v, lab, _, _ in VARS:
            if axis == "Fan-Out" and v == "fan_out":
                continue
            x = sub[v].to_numpy(dtype=float)
            rs, ns = [], []
            for j in range(1, k + 1):
                sel = t == j
                r = spearman(x[sel], ycol[sel])
                ci = bw_interval(r, int(sel.sum()))
                rs.append(r)
                ns.append(int(sel.sum()))
                within.append({"eje": axis, "variable": v, "etiqueta": lab, "tramo": str(j), "n": int(sel.sum()),
                               "rho": r, "ic_bajo": ci[0], "ic_alto": ci[1]})
            pr = spearman(x, ycol)
            pci = bw_interval(pr, n)
            pn, pn_ci = pooled(rs, ns, "n")
            pe, pe_ci = pooled(rs, ns, "equal")
            for name, r, ci in (("combinado (n − 3)", pn, pn_ci), ("combinado (igual)", pe, pe_ci),
                                ("población", pr, pci)):
                within.append({"eje": axis, "variable": v, "etiqueta": lab, "tramo": name, "n": n, "rho": r,
                               "ic_bajo": ci[0], "ic_alto": ci[1]})
            readings.append({"eje": axis, "variable": v, "etiqueta": lab, "rho_poblacion": pr,
                             "rho_combinado_n": pn, "rho_combinado_igual": pe,
                             "LD_n": read_ld(pr, pci, pn, pn_ci), "LD_igual": read_ld(pr, pci, pe, pe_ci),
                             "LD": read_ld_both(pr, pci, pn, pn_ci, pe, pe_ci),
                             "cociente_combinado_poblacion": pn / pr if pr and not np.isnan(pr) else np.nan,
                             "rho_poblacion_ic_bajo": pci[0], "rho_poblacion_ic_alto": pci[1],
                             "rho_combinado_n_ic_bajo": pn_ci[0], "rho_combinado_n_ic_alto": pn_ci[1],
                             "rho_combinado_igual_ic_bajo": pe_ci[0], "rho_combinado_igual_ic_alto": pe_ci[1]})
    res["within"] = pd.DataFrame(within)
    res["ld"] = pd.DataFrame(readings)
    res["point"] = point
    return res


def readings_of(res):
    """All the L-B, L-C and L-D readings of one population x column, as a dict for comparisons."""
    out = {}
    for _, r in res["between"].iterrows():
        for ref, _ in REFS:
            out[("L-B", r["variable"], ref)] = r[f"LB_{ref}"]
        out[("L-C", r["variable"], "")] = r["lectura_LC"]
    for _, r in res["ld"].iterrows():
        out[("L-D", r["variable"], r["eje"])] = r["LD"]
    return out


# ── reproduction of the partner's tables ───────────────────────────────
def reproduce(df, edges, her_within, her_between):
    g = df[df["fan_in"] > 0].reset_index(drop=True)
    t = assign(g["fan_in"].to_numpy(), edges)
    rows, worst_w = [], 0.0
    hw = her_within.set_index("variable")
    for v in HER_CORR:
        mine = [spearman(g[v], g["fan_in"])] + [spearman(g.loc[t == j, v], g.loc[t == j, "fan_in"])
                                                for j in range(1, len(edges) + 1)]
        theirs = hw.loc[v, ["poblacion"] + [f"tramo_{j}" for j in range(1, len(edges) + 1)]].to_numpy(dtype=float)
        dmax = float(np.nanmax(np.abs(np.array(mine) - theirs)))
        worst_w = max(worst_w, dmax)
        rows.append({"archivo": "within_strata_spearman.csv", "variable": v, "max_dif": dmax})
    hb = her_between.set_index("variable")
    worst_b, n = 0.0, len(g)
    g["tramo"] = t
    for v in HER_NUMERIC:
        samples = [x[v].dropna().to_numpy() for _, x in g.groupby("tramo")]
        h, _ = kruskal(*samples)
        mine = {"estadistico": h, "efecto": h / (n - 1), "rho_con_tramo": spearman(g[v], g["tramo"])}
        dmax = max(abs(mine["efecto"] - hb.loc[v, "efecto"]), abs(mine["rho_con_tramo"] - hb.loc[v, "rho_con_tramo"]),
                   abs(mine["estadistico"] - hb.loc[v, "estadistico"]) / max(abs(hb.loc[v, "estadistico"]), 1))
        worst_b = max(worst_b, dmax)
        rows.append({"archivo": "between_strata.csv", "variable": v, "max_dif": float(dmax)})
    for v in HER_BINARY:
        tab = pd.crosstab(g["tramo"], g[v])
        chi2, _, _, _ = chi2_contingency(tab)
        kk = min(tab.shape) - 1
        mine = {"estadistico": chi2, "efecto": np.sqrt(chi2 / (n * kk)), "rho_con_tramo": spearman(g[v], g["tramo"])}
        dmax = max(abs(mine["efecto"] - hb.loc[v, "efecto"]), abs(mine["rho_con_tramo"] - hb.loc[v, "rho_con_tramo"]),
                   abs(mine["estadistico"] - hb.loc[v, "estadistico"]) / max(abs(hb.loc[v, "estadistico"]), 1))
        worst_b = max(worst_b, dmax)
        rows.append({"archivo": "between_strata.csv", "variable": v, "max_dif": float(dmax)})
    # the table-based H used by this analysis must equal scipy's on her data
    worst_h = 0.0
    for v in HER_NUMERIC:
        u, inv = np.unique(g[v].to_numpy(dtype=float), return_inverse=True)
        h_tab = h_from_table(table(t, inv.astype(np.int64), len(edges), len(u)))
        worst_h = max(worst_h, abs(h_tab - hb.loc[v, "estadistico"]) / hb.loc[v, "estadistico"])
    return pd.DataFrame(rows), worst_w, worst_b, worst_h, n


# ── the partner's sample ───────────────────────────────────────────────
def sample_alignment(sample, df, edges):
    s = sample[["tramo", "order", "name", "fan_in", "familia"]].merge(
        df[["name", "fan_in_clean", "solo", "solo_fam", "marcado", "created_year"]], on="name", how="left")
    s["tramo_limpio"] = np.where(s["fan_in_clean"] >= 1, assign(s["fan_in_clean"].fillna(0).to_numpy(), edges), 0)
    motivo = []
    for r in s.itertuples():
        if r.tramo_limpio == 0:
            motivo.append("(a) Fan-In limpio 0")
        elif r.tramo_limpio != r.tramo:
            motivo.append(f"(a) baja al tramo {r.tramo_limpio}")
        elif r.familia == 0 and is_true(r.solo):
            motivo.append("(b) usado solo por su autor")
        elif r.familia == 1 and is_true(r.solo_fam):
            motivo.append("(b) usado solo por su familia o su autor")
        elif r.marcado:
            motivo.append("(c) marcado por v1")
        else:
            motivo.append("")
    s["motivo"] = motivo
    s["b_fuente"] = np.where(s["familia"] == 1, "x3 con familias (solo_familia_o_autor)", "x3 (solo_mismo_autor)")
    return s


# ── charts ─────────────────────────────────────────────────────────────
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
BLUE, ORANGE, AQUA, RED, MID = "#2a78d6", "#eb6834", "#1baf7a", "#e34948", "#f0efec"


def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=7)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def draw_charts(out, results, labels):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"], "text.color": INK,
                         "axes.labelcolor": INK2})
    files = []
    # 1. each variable by stratum: G3 base against G3 (c)
    rb, rc = results[("G3", "base")], results[("G3", "c")]
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.2), dpi=150, facecolor=SURFACE)
    k = len(labels)
    for ax, (v, lab, logs, binary) in zip(axes.flat, VARS):
        _style(ax)
        for off, res, col in ((-0.18, rb, BLUE), (0.18, rc, ORANGE)):
            sub, t = res["sub"], res["strata"]
            if binary:
                vals = [sub.loc[t == j, v].mean() * 100 for j in range(1, k + 1)]
                ax.bar(np.arange(1, k + 1) + off, vals, width=0.32, color=col, edgecolor=SURFACE, linewidth=1)
                continue
            data = [sub.loc[t == j, v].to_numpy(dtype=float) for j in range(1, k + 1)]
            if logs:
                data = [np.log10(d + 1) for d in data]
            bp = ax.boxplot(data, positions=np.arange(1, k + 1) + off, widths=0.3, showfliers=False,
                            patch_artist=True, medianprops={"color": SURFACE, "linewidth": 1.5},
                            whiskerprops={"color": col}, capprops={"color": col}, boxprops={"linewidth": 0})
            for patch in bp["boxes"]:
                patch.set_facecolor(col)
        ax.set_xticks(range(1, k + 1))
        ax.set_xticklabels(labels, rotation=30, fontsize=7)
        ax.set_title(lab + (" (log10(x+1))" if logs else (" (% sí)" if binary else "")), fontsize=9, color=INK,
                     loc="left")
    handles = [Patch(color=BLUE, label=COL_LABEL["base"]), Patch(color=ORANGE, label="G3 " + COL_LABEL["c"])]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.suptitle("G3: cada variable por tramo de Fan-In (sin atípicos), su definición frente a la columna (c)",
                 fontsize=10, x=0.01, ha="left", color=INK)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(out / "cajas_por_tramo.png", facecolor=SURFACE)
    plt.close(fig)
    files.append("cajas_por_tramo.png")

    # 2. heat map of rho within strata, G3 (c), Fan-In and Fan-Out
    w = rc["within"]
    cmap = LinearSegmentedColormap.from_list("div", [RED, MID, BLUE])
    cols = [str(j) for j in range(1, k + 1)] + ["combinado (n − 3)", "combinado (igual)", "población"]
    colnames = labels + ["comb. n−3", "comb. igual", "población"]
    vmax = max(0.1, float(np.ceil(np.nanmax(np.abs(w["rho"])) * 10) / 10))
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.2), dpi=150, facecolor=SURFACE)
    for ax, axis in zip(axes, ("Fan-In", "Fan-Out")):
        sw = w[w["eje"] == axis]
        vars_ = [v for v, _, _, _ in VARS if v in set(sw["variable"])]
        mat = np.array([[sw[(sw["variable"] == v) & (sw["tramo"] == c)]["rho"].iloc[0] for c in cols] for v in vars_])
        im = ax.imshow(mat, cmap=cmap, vmin=-vmax, vmax=vmax, aspect="auto")
        ax.set_xticks(range(len(cols)))
        ax.set_xticklabels(colnames, rotation=30, fontsize=7, color=INK2)
        ax.set_yticks(range(len(vars_)))
        ax.set_yticklabels([LABEL[v] for v in vars_], fontsize=8, color=INK)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if not np.isnan(mat[i, j]):
                    ax.text(j, i, d_es(mat[i, j], 2), ha="center", va="center", fontsize=7,
                            color="#ffffff" if abs(mat[i, j]) > 0.6 * vmax else INK)
        ax.axvline(k - 0.5, color=SURFACE, linewidth=3)
        ax.set_title(f"ρ de Spearman con el {axis}, dentro de cada tramo (G3, columna (c))", fontsize=9, color=INK,
                     loc="left")
        for side in ax.spines.values():
            side.set_visible(False)
        cb = fig.colorbar(im, ax=ax, pad=0.01)
        cb.ax.tick_params(labelsize=7, colors=INK2)
        cb.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "rho_dentro_de_tramos.png", facecolor=SURFACE)
    plt.close(fig)
    files.append("rho_dentro_de_tramos.png")

    # 3. epsilon^2 per variable, small multiples by alignment column (G3)
    keys = ["base", "a", "b", "c"]
    order = results[("G3", "base")]["between"].sort_values("eps2")["variable"].tolist()
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.6), dpi=150, facecolor=SURFACE, sharey=True, sharex=True)
    for ax, key in zip(axes, keys):
        bt = results[("G3", key)]["between"].set_index("variable").loc[order]
        y = np.arange(len(order))
        ax.hlines(y, bt["eps2_ic_bajo"] * 100, bt["eps2_ic_alto"] * 100, color=BLUE, linewidth=2)
        ax.plot(bt["eps2"] * 100, y, "o", color=BLUE, markersize=5, markeredgecolor=SURFACE)
        _style(ax)
        ax.grid(True, axis="x", color=GRID, linewidth=0.6)
        ax.grid(False, axis="y")
        ax.set_yticks(y)
        ax.set_yticklabels([LABEL[v] for v in order], fontsize=8, color=INK)
        ax.set_title(COL_LABEL[key], fontsize=8, color=INK, loc="left")
        ax.set_xlabel("épsilon² × 100 (IC 95%)", fontsize=7)
    fig.suptitle("G3: parte de la variación de cada variable que está entre tramos, por columna de alineación",
                 fontsize=10, x=0.01, ha="left", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out / "epsilon2_entre_tramos.png", facecolor=SURFACE)
    plt.close(fig)
    files.append("epsilon2_entre_tramos.png")
    return files


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--n-boot", type=int, default=N_BOOT)
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    check_fanin_population(root)
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    partner = load_partner(args.entrada_companera)
    edges, labels = partner["edges"], partner["labels"]
    run = Run("strata_relations", __file__, out, {},
              params={"strata_config": STRATA_CONFIG, "edges": edges, "seed": SEED, "n_boot": args.n_boot,
                      "partner_dir": str(Path(args.entrada_companera).resolve()), "partner_commit": partner["commit"],
                      "partner_sample_dir": partner["sample_dir"]},
              inputs={"fanin_population": input_info(root / "data" / "fanin_population" / "fanin_population.parquet"),
                      "fanin_clean": input_info(root / "data" / "exploration" / "fanin_clean" / "fanin_clean.parquet"),
                      "x3": input_info(root / "data" / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet"),
                      "x3_familias": input_info(root / X3F),
                      "signals": input_info(root / "data" / "exploration" / "farms" / "02_signals" / "signals.parquet")})
    run.check("Los cortes de strata.csv coinciden con su run_metadata.json", edges == partner["meta_edges"],
              ", ".join(map(str, edges)))
    rng = np.random.default_rng(SEED)
    df = load_ours(root)

    # reproduction first
    rep, worst_w, worst_b, worst_h, n_rep = reproduce(df, edges, partner["within"], partner["between"])
    rep.to_csv(out / "reproduccion.csv", index=False, encoding="utf-8")
    run.check("Reproduce within_strata_spearman.csv (G1, Fan-In del registro)", worst_w <= 1e-12,
              f"diferencia máxima {worst_w:.1e}; {n_es(n_rep)} paquetes")
    run.check("Reproduce between_strata.csv (H, épsilon², V y ρ con tramo)", worst_b <= 1e-9,
              f"diferencia máxima {worst_b:.1e}")
    run.check("El H por tabla de este análisis es igual al de scipy en sus datos", worst_h <= 1e-9,
              f"diferencia relativa máxima {worst_h:.1e}")

    # x3 with families: covers (a) of G1, and in P1 it says the same as x3
    g1a = (df["fan_in_clean"] >= 1).to_numpy()
    run.check("x3 con familias cubre la columna (a) de P2 y G1 (Fan-In limpio ≥ 1)",
              bool(df.loc[g1a, "en_x3f"].all()) and int(df["en_x3f"].sum()) == int(g1a.sum()),
              f"{n_es(int(df['en_x3f'].sum()))} de {n_es(int(g1a.sum()))}")
    p1a = g1a & (df["scope_size"] < 2).to_numpy()
    s_x3 = df.loc[p1a, "solo"].astype(object).where(df.loc[p1a, "solo"].notna(), "NA")
    s_x3f = df.loc[p1a, "solo_fam"].astype(object).where(df.loc[p1a, "solo_fam"].notna(), "NA")
    run.check("En P1, solo_familia_o_autor (x3 con familias) = solo_mismo_autor (x3), vacíos incluidos",
              bool((s_x3 == s_x3f).all()), f"{n_es(int(p1a.sum()))} paquetes")

    # alignment, analysis per population x column. The shared generator is consumed in the same order as in
    # the first runs; P2's and G1's (b) and (c) use their own generators (see columns_for).
    computed, specs = {}, {}
    for ip, (pop, _) in enumerate(POPS):
        for ic, (key, mask, fcol, prev_key, own) in enumerate(columns_for(df, pop)):
            gen = np.random.default_rng([SEED, ip, ic]) if own else rng
            computed[(pop, key)] = analyze(df, mask, fcol, edges, gen, args.n_boot,
                                           solo_col="solo" if pop == "G3" else "solo_fam")
            specs[(pop, key)] = (mask, fcol, prev_key)
    results = {(pop, k): computed[(pop, k)] for pop, _ in POPS for k in DISPLAY if (pop, k) in computed}
    for (pop, key), (mask, _, prev_key) in specs.items():
        if prev_key is not None and key != "c_sin_b":
            run.check(f"{pop}: la columna {key} está contenida en la {prev_key}",
                      not bool((mask & ~specs[(pop, prev_key)][0]).any()))
    align_rows, matrix_rows = [], []
    for (pop, key), res in results.items():
        mask, fcol, prev_key = specs[(pop, key)]
        row = {"poblacion": pop, "columna": key, "paquetes": res["n"]}
        if prev_key is not None:
            pmask, pfcol, _ = specs[(pop, prev_key)]
            both = pmask & mask
            prev_t = pd.Series(assign(df.loc[pmask, pfcol].to_numpy(), edges), index=df.index[pmask])
            new_t = pd.Series(assign(df.loc[mask, fcol].to_numpy(), edges), index=df.index[mask])
            row["salen"] = int((pmask & ~mask).sum())
            row["entran"] = int((mask & ~pmask).sum())
            common = df.index[both]
            row["cambian_de_tramo"] = int((prev_t.loc[common] != new_t.loc[common]).sum())
            row["suben"] = int((new_t.loc[common] > prev_t.loc[common]).sum())
            ct = pd.crosstab(prev_t.reindex(df.index[pmask]), new_t.reindex(df.index[pmask]).fillna(0).astype(int))
            for i in ct.index:
                for j in ct.columns:
                    if ct.loc[i, j]:
                        matrix_rows.append({"poblacion": pop, "de": prev_key, "a": key, "tramo_antes": int(i),
                                            "tramo_despues": int(j), "paquetes": int(ct.loc[i, j])})
        align_rows.append(row)
    align = pd.DataFrame(align_rows)
    align.to_csv(out / "alineacion.csv", index=False, encoding="utf-8")
    pd.DataFrame(matrix_rows).to_csv(out / "alineacion_matriz.csv", index=False, encoding="utf-8")
    size = {(r["poblacion"], r["columna"]): int(r["paquetes"]) for _, r in align.iterrows()}
    ok_align = all(size[(r["poblacion"], specs[(r["poblacion"], r["columna"])][2])] - int(r["salen"]) +
                   int(r["entran"]) == int(r["paquetes"])
                   for _, r in align.iterrows() if specs[(r["poblacion"], r["columna"])][2] is not None)
    run.check("Alineación: cada columna = la anterior − las que salen + las que entran", ok_align)
    run.check("Con el Fan-In limpio ningún paquete sube de tramo",
              int(align["suben"].fillna(0).sum()) == 0, f"{int(align['suben'].fillna(0).sum())} suben")
    g3a = results[("G3", "a")]["n"]
    n_x3 = len(pd.read_parquet(root / "data" / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet",
                               columns=["name"]))
    run.check("G3 con el Fan-In limpio = las filas de x3 (G3 limpio)", g3a == n_x3, f"{n_es(g3a)} y {n_es(n_x3)}")

    # tables
    def stack(part):
        frames = []
        for (pop, key), res in results.items():
            f = res[part].copy()
            f.insert(0, "columna", key)
            f.insert(0, "poblacion", pop)
            frames.append(f)
        return pd.concat(frames, ignore_index=True)
    comp, desc, betw, with_, ld = (stack(p) for p in ("composition", "descriptives", "between", "within", "ld"))
    comp.to_csv(out / "composicion.csv", index=False, encoding="utf-8")
    desc.to_csv(out / "descriptivos.csv", index=False, encoding="utf-8")
    betw.to_csv(out / "entre_tramos.csv", index=False, encoding="utf-8")
    with_.to_csv(out / "dentro_de_tramos.csv", index=False, encoding="utf-8")
    ld.to_csv(out / "lecturas_dentro.csv", index=False, encoding="utf-8")

    # L-A: does a column change any reading?
    la_rows = []
    for pop, key in results:
        prev_key = specs[(pop, key)][2]
        if prev_key is None:
            continue
        r0, r1 = readings_of(results[(pop, prev_key)]), readings_of(results[(pop, key)])
        changed = [(kk, r0[kk], r1[kk]) for kk in r0 if r0[kk] != r1.get(kk)]
        b0 = results[(pop, prev_key)]["between"].set_index("variable")
        b1 = results[(pop, key)]["between"].set_index("variable")
        outside = int(sum(not (b0.loc[v, "eps2_ic_bajo"] <= b1.loc[v, "eps2"] <= b0.loc[v, "eps2_ic_alto"])
                          for v in b0.index))
        la_rows.append({"poblacion": pop, "de": prev_key, "a": key, "importa": bool(changed),
                        "lecturas_que_cambian": len(changed),
                        "detalle": "; ".join(f"{k[0]} {LABEL.get(k[1], k[1])}{' ' + k[2] if k[2] else ''}: "
                                             f"{a} → {b}" for k, a, b in changed),
                        "eps2_fuera_del_intervalo_anterior": outside})
    la = pd.DataFrame(la_rows)
    la.to_csv(out / "lectura_alineacion.csv", index=False, encoding="utf-8")

    # the sample
    sample, recovered = recover_names(partner["sample"], partner["attempts"])
    run.check("Muestra: nombres vacíos recuperados desde attempts.csv (paquetes como 'nan')",
              (sample["name"] != "").all(), f"{recovered} recuperados")
    sa = sample_alignment(sample, df, edges)
    run.check("Muestra: todos sus paquetes están en la población", sa["fan_in_clean"].notna().all(),
              f"{n_es(len(sa))} paquetes")
    sa.to_csv(out / "muestra_alineacion.csv", index=False, encoding="utf-8")

    figs = draw_charts(out, results, labels)
    run.check("Los gráficos existen", all((out / f).exists() for f in figs), ", ".join(figs))

    # ── report ─────────────────────────────────────────────────────────
    def ci(a, b, d=3):
        return f"[{d_es(a, d)}; {d_es(b, d)}]"
    L = ["# Relaciones por tramo de Fan-In (exploratorio)\n",
         f"**Exploratorio: relaciones por tramo; los cortes son los de `strata.csv` ({STRATA_CONFIG}), fijos.** Lo de tu "
         f"compañera se leyó de `{Path(args.entrada_companera).name}` (commit {(partner['commit'] or '?')[:7]}), sin "
         "modificarlo ni correr sus scripts.\n",
         READING,
         "## 1. Reproducción de sus tablas\n",
         f"Con su población (G1, Fan-In del registro, {n_es(n_rep)} paquetes), sus cortes y sus variables: "
         f"`within_strata_spearman.csv` con diferencia máxima {worst_w:.1e}; `between_strata.csv` con {worst_b:.1e}. "
         f"El H calculado por tabla (el que usa el bootstrap) difiere del de scipy en {worst_h:.1e} relativo.\n"]
    # alignment
    al_md = []
    for _, r in align.iterrows():
        al_md.append([r["poblacion"], col_label(r["poblacion"], r["columna"]), n_es(r["paquetes"]),
                      n_es(r["salen"]) if pd.notna(r.get("salen")) else "—",
                      n_es(r["cambian_de_tramo"]) if pd.notna(r.get("cambian_de_tramo")) else "—"])
    L += ["## 2. Alineación\n",
          md_table(["Población", "Columna", "Paquetes", "Salen respecto de la anterior", "Cambian de tramo"], al_md),
          "Ningún paquete sube de tramo: el Fan-In limpio nunca supera al del registro. La matriz tramo × tramo está en "
          "`alineacion_matriz.csv`. En P2 y G1, (b) saca los paquetes usados solo por su familia o su autor "
          "(`solo_familia_o_autor` = sí, de x3 con familias; los vacíos se quedan), y (c) se calcula sobre (b), como en "
          "G3. En los paquetes sin familia de G1, esa columna es igual a `solo_mismo_autor` de x3 (verificado). La fila "
          "\"(c) sobre (a), sin aplicar (b)\" es la (c) de la corrida anterior, cuando (b) estaba pendiente: queda como "
          "dato, con los mismos números, y se compara con (a).\n"]
    la_md = [[r["poblacion"], f"{r['de']} → {r['a']}" + (" (dato)" if r["a"] == "c_sin_b" else ""),
              "**sí**" if r["importa"] else "no",
              n_es(r["lecturas_que_cambian"]), n_es(r["eps2_fuera_del_intervalo_anterior"])] for _, r in la.iterrows()]
    L += ["**L-A: ¿la columna cambia alguna lectura?**\n",
          md_table(["Población", "Paso", "Importa", "Lecturas que cambian", "Variables con épsilon² fuera del "
                    "intervalo anterior (dato)"], la_md),
          "El detalle de qué lectura cambia está en `lectura_alineacion.csv` y al final de este reporte.\n"]
    # sample
    cnt = sa["motivo"].replace("", "sigue en su tramo").value_counts()
    by_t = sa.assign(fuera=sa["motivo"].str.startswith("(a)")).groupby("tramo").agg(
        muestra=("name", "size"), familia=("familia", "sum"), fuera_a=("fuera", "sum"),
        solo_autor=("motivo", lambda m: int((m == "(b) usado solo por su autor").sum())),
        solo_fam=("motivo", lambda m: int((m == "(b) usado solo por su familia o su autor").sum())),
        marcados=("motivo", lambda m: int((m == "(c) marcado por v1").sum())))
    L += ["## 3. Su muestra de JTMetrics con cada columna\n",
          md_table(["Tramo", "Muestra", "Familia (P2)", "Fuera con (a)", "Salen con (b), sin familia",
                    "Salen con (b), familia", "Salen con (c)"],
                   [[labels[int(t) - 1], n_es(r["muestra"]), n_es(r["familia"]), n_es(r["fuera_a"]),
                     n_es(r["solo_autor"]), n_es(r["solo_fam"]), n_es(r["marcados"])] for t, r in by_t.iterrows()]),
          "Cada paquete cuenta en la primera columna que lo saca. En (b), los paquetes sin familia salen si los usa solo "
          "su autor (x3); los de familia, si los usa solo su familia o su autor (x3 con familias). "
          "Totales: " + "; ".join(f"{k}: {n_es(v)}" for k, v in cnt.items()) + ". La lista completa, con el motivo, "
          "está en `muestra_alineacion.csv` (la columna `b_fuente` dice de dónde sale (b) para cada paquete).\n"]
    # composition (G3)
    comp_md = []
    for key in ("base", "a", "b", "c"):
        c = results[("G3", key)]["composition"]
        for _, r in c.iterrows():
            comp_md.append([COL_LABEL[key], labels[int(r["tramo"]) - 1], n_es(r["paquetes"]), p_es(r["pct_solo_autor"]),
                            p_es(r["pct_marca_directa"]), p_es(r["pct_marca_propagada"]),
                            " / ".join(p_es(r[f"pct_{s}_sobre_p99"]) for s in SIGNALS), p_es(r["pct_2024"])])
    fam_md = []
    for pop in ("P2", "G1"):
        ca = results[(pop, "a")]["composition"].set_index("tramo")
        cb = results[(pop, "b")]["composition"].set_index("tramo")
        for j in ca.index:
            fam_md.append([pop, labels[int(j) - 1], n_es(ca.loc[j, "paquetes"]), p_es(ca.loc[j, "pct_solo_autor"]),
                           n_es(cb.loc[j, "paquetes"]), p_es(cb.loc[j, "pct_marca_directa"] + cb.loc[j, "pct_marca_propagada"]),
                           p_es(cb.loc[j, "pct_2024"])])
    L += ["## 4. Composición de los tramos (G3)\n",
          md_table(["Columna", "Tramo", "Paquetes", "Solo su autor", "Marca directa", "Marca propagada",
                    "S1 / S2 / S3 / S4 / S5 sobre P99", "Creados en 2024"], comp_md),
          "**P2 y G1: cuánto de cada tramo usan solo su familia o su autor.** Con el tramo de la columna (a); los paquetes "
          "que quedan con (b), con su tramo de (b):\n",
          md_table(["Población", "Tramo", "Paquetes en (a)", "Solo su familia o su autor", "Quedan en (b)",
                    "Marcados por v1, en (b)", "Creados en 2024, en (b)"], fam_md),
          "El resto de la composición de P2 y G1 está en `composicion.csv` (en P2 y G1, la columna `pct_solo_autor` es "
          "\"solo su familia o su autor\").\n"]
    # between
    bt_md = []
    for key in ("base", "a", "b", "c"):
        for _, r in results[("G3", key)]["between"].iterrows():
            bt_md.append([COL_LABEL[key], r["etiqueta"], f"{d_es(r['eps2'] * 100, 2)} {ci(r['eps2_ic_bajo'] * 100, r['eps2_ic_alto'] * 100, 2)}",
                          f"{d_es(r['rho_tramo'])} {ci(r['rho_tramo_ic_bajo'], r['rho_tramo_ic_alto'])}",
                          r["LB_n_versions"], r["LB_fan_in_dev"], r["lectura_LC"],
                          "sí" if r["medianas_monotonas"] else "no"])
    L += ["## 5. Entre tramos (G3)\n",
          "![épsilon² entre tramos](epsilon2_entre_tramos.png)\n",
          "![Cajas por tramo](cajas_por_tramo.png)\n",
          md_table(["Columna", "Variable", "épsilon² × 100 [IC 95%]", "ρ con el tramo [IC 95%]", "L-B frente a Versiones",
                    "L-B frente a Dep. de desarrollo", "L-C", "Medianas monótonas"], bt_md)]
    # within
    w_md = []
    for key in ("base", "a", "b", "c"):
        for _, r in results[("G3", key)]["ld"].iterrows():
            w_md.append([COL_LABEL[key], r["eje"], r["etiqueta"],
                         f"{d_es(r['rho_poblacion'])} {ci(r['rho_poblacion_ic_bajo'], r['rho_poblacion_ic_alto'])}",
                         f"{d_es(r['rho_combinado_n'])} {ci(r['rho_combinado_n_ic_bajo'], r['rho_combinado_n_ic_alto'])}",
                         f"{d_es(r['rho_combinado_igual'])} "
                         f"{ci(r['rho_combinado_igual_ic_bajo'], r['rho_combinado_igual_ic_alto'])}", r["LD"]])
    ref_ratio = {}
    for key in ("base", "a", "b", "c"):
        x = results[("G3", key)]["ld"]
        x = x[(x["variable"] == "fan_in_dev") & (x["eje"] == "Fan-In")]
        ref_ratio[key] = float(x["cociente_combinado_poblacion"].iloc[0]) if len(x) else np.nan
    L += ["## 6. Dentro de los tramos (G3)\n",
          "![ρ dentro de los tramos](rho_dentro_de_tramos.png)\n",
          "El tamaño de cada ρ, con su intervalo del 95% (Bonett-Wright), va al lado de la lectura L-D: \"se mantiene "
          "dentro de los tramos\" dice que el intervalo excluye el 0, no que la relación sea grande.\n",
          md_table(["Columna", "Eje", "Variable", "ρ población [IC]", "ρ combinado (n − 3) [IC]",
                    "ρ combinado (igual) [IC]", "L-D"], w_md),
          "Cuánto achica la restricción de rango por sí sola (cociente combinado / población de Dependientes de "
          "desarrollo con el Fan-In): " + "; ".join(f"{k} {d_es(v, 2)}" for k, v in ref_ratio.items()) +
          ". Los ρ de cada tramo, con su intervalo, están en `dentro_de_tramos.csv`.\n"]
    # P2 and G1 readings
    o_md = []
    for pop in ("P2", "G1"):
        for key in [k for (p, k) in results if p == pop]:
            r = results[(pop, key)]
            for _, b in r["between"].iterrows():
                ldf = r["ld"][r["ld"]["variable"] == b["variable"]].set_index("eje")["LD"]
                o_md.append([pop, col_label(pop, key), b["etiqueta"], d_es(b["eps2"] * 100, 2), b["LB_n_versions"],
                             b["LB_fan_in_dev"], b["lectura_LC"], ldf.get("Fan-In", "—"), ldf.get("Fan-Out", "—")])
    L += ["## 7. P2 y G1 (lecturas)\n",
          md_table(["Población", "Columna", "Variable", "épsilon² × 100", "L-B Versiones", "L-B Dep. desarrollo", "L-C",
                    "L-D Fan-In", "L-D Fan-Out"], o_md)]
    L += ["## 8. Qué lectura cambia en cada paso de la alineación\n"] + \
         [f"- **{r['poblacion']}, {r['de']} → {r['a']}:** {r['detalle'] or 'ninguna'}\n" for _, r in la.iterrows()]
    L += ["## Lo que no se pudo calcular\n",
          "- Intervalos que consideren que los paquetes de una misma cuenta se parecen: los de dentro de los tramos "
          "suponen paquetes independientes.\n"
          "- tea.yaml de P2 como composición (2a no ha terminado); las marcas de v1 sí existen.\n"
          "- Las métricas de JTMetrics fuera de su muestra.\n",
          "## Límites\n",
          "- El Fan-Out es el del perfil (`fan_out` de `fanin_population`), como en los análisis de ella y en x3.\n"
          "- épsilon² se calcula con rangos; en una variable binaria (GitHub) no es comparable con la V de Cramér de "
          "ella.\n"
          "- Dentro de un tramo el rango de Fan-In es angosto, y ρ se achica (restricción de rango).\n"]
    L.append(run.checks_md())
    run.counts.update({"G3_a": results[("G3", "a")]["n"], "G3_c": results[("G3", "c")]["n"],
                       "P2_b": results[("P2", "b")]["n"], "P2_c": results[("P2", "c")]["n"],
                       "G1_b": results[("G1", "b")]["n"], "G1_c": results[("G1", "c")]["n"],
                       "sample_out_a": int(sa["motivo"].str.startswith("(a)").sum()),
                       "alignment_matters": {f"{r['poblacion']} {r['de']}→{r['a']}": bool(r["importa"])
                                             for _, r in la.iterrows()}})
    atomic_write_text(out / "reporte.md", "\n".join(L))
    finish(run)


if __name__ == "__main__":
    main()
