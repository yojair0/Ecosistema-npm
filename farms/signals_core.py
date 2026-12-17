"""Core computations of protocol v1 (farms/PROTOCOLO.md, sections 1 and 3 to 6 bis).

Graph, signals S1-S5, thresholds by type and band with merging, direct marks by the
one-signal and two-signal paths, propagation E1, acceptance ladder, sensitivity
variants, and the H3/H4 ratio limits. Pure functions on numpy/pandas/scipy objects,
so the tests can call them on hand-built data.
"""
import hashlib

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

SIGNALS = ("s1", "s2", "s3", "s4", "s5")
BOUNDED = {"s3": 1.0, "s4": 1.0}          # signals whose maximum possible value is fixed
TYPES = ("P1", "P2")
E1_MAX = 1.0


# ── Graph ────────────────────────────────────────────────────────────
class Graph:
    """Production graph of population A. src/dst carry multiplicity (as check_fanin_clean.py
    counts); the matrices are deduplicated."""

    def __init__(self, n, src, dst):
        self.n = int(n)
        self.indeg_multi = np.bincount(dst, minlength=self.n).astype(np.int64)
        m = csr_matrix((np.ones(len(src), dtype=np.int32), (src, dst)), shape=(self.n, self.n))
        m.sum_duplicates()
        self.n_edges_multi = int(len(src))
        self.n_edges = int(m.nnz)
        m.data[:] = 1
        m.sort_indices()
        self.out = m
        inc = m.tocsc()
        inc.sort_indices()
        self.inc = inc
        self.indeg = np.diff(inc.indptr).astype(np.int64)
        self.outdeg = np.diff(m.indptr).astype(np.int64)


# ── Signals ──────────────────────────────────────────────────────────
def s1_cycles(g):
    """Size of the strongly connected component of each node, and its label."""
    _, labels = connected_components(g.out, directed=True, connection="strong")
    sizes = np.bincount(labels)
    return sizes[labels].astype(np.int64), labels.astype(np.int64)


def s2_identical(g):
    """Number of packages of A with exactly the same set of dependents (NaN without
    dependents), and a hex key of that set."""
    ptr = g.inc.indptr
    idx = g.inc.indices.astype(np.int32)
    keys = np.full(g.n, None, dtype=object)
    for j in np.flatnonzero(g.indeg):
        keys[j] = hashlib.blake2b(idx[ptr[j]:ptr[j + 1]].tobytes(), digest_size=16).hexdigest()
    s = pd.Series(keys)
    counts = s.map(s.value_counts())
    out = counts.to_numpy(dtype=float, copy=True)
    out[g.indeg == 0] = np.nan
    return out, keys


def s3_burst(g, created_s, window_s):
    """Largest fraction of a package's dependents created inside one moving window
    [t, t + window). Dependents without a creation time are left out (counted)."""
    ptr, idx = g.inc.indptr, g.inc.indices
    tgt = np.repeat(np.arange(g.n, dtype=np.int64), np.diff(ptr))
    t = created_s[idx]
    ok = ~np.isnan(t)
    n_missing = int((~ok).sum())
    tgt, t = tgt[ok], t[ok].astype(np.int64)
    out = np.full(g.n, np.nan)
    if len(tgt) == 0:
        return out, n_missing
    order = np.lexsort((t, tgt))
    tgt, t = tgt[order], t[order]
    key = tgt * 10_000_000_000 + t
    end = np.searchsorted(key, key + int(window_s) - 1, side="right")
    cnt = end - np.arange(len(key))
    starts = np.flatnonzero(np.r_[True, tgt[1:] != tgt[:-1]])
    mx = np.maximum.reduceat(cnt, starts)
    nvalid = np.diff(np.r_[starts, len(tgt)])
    out[tgt[starts]] = mx / nvalid
    return out, n_missing


def s4_second_order(g):
    """Share of a package's dependents that have fan_in_clean >= 1 themselves."""
    ptr, idx = g.inc.indptr, g.inc.indices
    out = np.full(g.n, np.nan)
    nz = np.flatnonzero(g.indeg)
    if len(nz) == 0:
        return out
    has = (g.indeg[idx] >= 1).astype(np.int64)
    sums = np.add.reduceat(has, ptr[:-1][nz])
    out[nz] = sums / g.indeg[nz]
    return out


def s5_threads(g, f):
    """Size of the thread of each package with f = 1 (NaN otherwise), and its label.
    An edge u -> v is part of a thread if f(u) = 1, f(v) = 1 and v is u's only dependency
    with Fan-In 1."""
    rows = np.repeat(np.arange(g.n, dtype=np.int64), g.outdeg)
    cols = g.out.indices.astype(np.int64)
    f1 = f == 1
    e_f1 = f1[cols]
    cnt1 = np.bincount(rows[e_f1], minlength=g.n)
    keep = e_f1 & f1[rows] & (cnt1[rows] == 1)
    u, v = rows[keep], cols[keep]
    sub = csr_matrix((np.ones(len(u), dtype=np.int8), (u, v)), shape=(g.n, g.n))
    _, lab = connected_components(sub, directed=False)
    sizes = np.bincount(lab)
    out = np.full(g.n, np.nan)
    out[f1] = sizes[lab[f1]]
    return out, lab.astype(np.int64), int(keep.sum())


def compute_signals(g, f, created_s, scope_size, created_year, window_s):
    """One row per package of A with types, band-independent signals and E1 inputs."""
    s1, scc = s1_cycles(g)
    s2, s2key = s2_identical(g)
    s3, n_missing = s3_burst(g, created_s, window_s)
    s4 = s4_second_order(g)
    s5, thread, n_thread_edges = s5_threads(g, f)
    p1 = (f >= 1) & (scope_size < 2)
    p2 = (f >= 1) & (scope_size >= 2)
    rows = np.repeat(np.arange(g.n, dtype=np.int64), g.outdeg)
    to_p1 = p1[g.out.indices]
    is_d = np.bincount(rows[to_p1], minlength=g.n) > 0
    typ = np.where(p1, "P1", np.where(p2, "P2", ""))
    df = pd.DataFrame({"type": typ, "is_d": is_d, "f": f, "scope_size": scope_size,
                       "created_year": created_year, "outdeg": g.outdeg,
                       "s1": s1.astype(float), "scc_id": scc, "s2": s2, "s2_key": s2key,
                       "s3": s3, "s4": s4, "s5": s5, "thread_id": thread})
    # S1 is defined for packages with dependents only (types P1 and P2); S2-S4 need f >= 1,
    # S5 needs f = 1.
    for s in ("s1", "s2", "s3", "s4"):
        df.loc[df["type"] == "", s] = np.nan
    df.loc[df["f"] != 1, "s5"] = np.nan
    info = {"s3_dependents_without_created": n_missing, "thread_edges": n_thread_edges}
    return df, info


# ── Thresholds ───────────────────────────────────────────────────────
def min_reference(p, min_exceedances):
    return int(round(min_exceedances / (1 - p)))


def threshold_value(values, p):
    """Smallest observed v with share(values > v) <= 1 - p; None if there are no values."""
    x = np.sort(np.asarray(values, dtype=float))
    x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return None
    u = np.unique(x)
    greater = n - np.searchsorted(x, u, side="right")
    ok = greater <= (1 - p) * n + 1e-9
    return float(u[np.argmax(ok)])


def band_group(b, n_ref, need):
    """Merge band b with the bands below it (then above) until the reference reaches need.
    Returns (lo, hi, enough)."""
    lo = hi = b
    total = n_ref[b]
    while total < need:
        if lo > 0:
            lo -= 1
            total += n_ref[lo]
        elif hi < len(n_ref) - 1:
            hi += 1
            total += n_ref[hi]
        else:
            break
    return lo, hi, total >= need


def signal_thresholds(df, ref_mask, p, cfg):
    """Threshold of each (type, signal, band) at percentile p.
    Returns {(type, signal): array per band (NaN = off)} and a list of table rows."""
    edges = cfg["bands"]["edges"]
    nb = len(edges)
    need = min_reference(p, cfg["thresholds"]["min_exceedances"])
    band = band_index(df["f"].to_numpy(), edges)
    out, rows = {}, []
    for typ in TYPES:
        for s in SIGNALS:
            spec = cfg["signals"][_signal_key(s)]
            vals = df[s].to_numpy()
            ok = ref_mask & (df["type"].to_numpy() == typ) & ~np.isnan(vals)
            arr = np.full(nb, np.nan)
            if spec["by_band"]:
                n_ref = np.array([int((ok & (band == b)).sum()) for b in range(nb)])
                groups = [(b, *band_group(b, n_ref, need)) for b in range(nb)]
            else:
                groups = [(-1, 0, nb - 1, int(ok.sum()) >= need)]   # one threshold for all bands
            for b, lo, hi, enough in groups:
                sel = ok & (band >= lo) & (band <= hi)
                n = int(sel.sum())
                v = threshold_value(vals[sel], p) if enough else None
                off = v is None or (s in BOUNDED and v >= BOUNDED[s])
                if b == -1:
                    arr[:] = np.nan if off else v
                elif not off:
                    arr[b] = v
                share = float((vals[sel] > v).mean()) if (v is not None and n) else np.nan
                rows.append({"type": typ, "signal": s, "band": b, "p": p, "n_ref": n,
                             "merged_lo": lo, "merged_hi": hi, "threshold": v, "off": off,
                             "enough_reference": enough, "ref_share_above": share})
            out[(typ, s)] = arr
    return out, rows


def _signal_key(s):
    return {"s1": "s1_cycle", "s2": "s2_identical_dependents", "s3": "s3_burst_dependents",
            "s4": "s4_second_order", "s5": "s5_thread"}[s]


def band_index(f, edges):
    return np.searchsorted(np.asarray(edges), np.asarray(f), side="right") - 1


def exceed(df, thr, cfg, s1_min_single=None):
    """Boolean arrays over[s] (value > threshold of its type and band)."""
    band = band_index(df["f"].to_numpy(), cfg["bands"]["edges"])
    typ = df["type"].to_numpy()
    over = {}
    for s in SIGNALS:
        vals = df[s].to_numpy()
        t = np.full(len(df), np.nan)
        for ty in TYPES:
            m = (typ == ty) & (band >= 0)
            t[m] = thr[(ty, s)][band[m]]
        with np.errstate(invalid="ignore"):
            o = (vals > t) & ~np.isnan(vals) & ~np.isnan(t)
        if s == "s1" and s1_min_single is not None:
            o = o & (vals >= s1_min_single)
        over[s] = o
    return over


def active_counts(df, thr, cfg):
    """Number of signals that are defined for the package and not off in its type and band."""
    band = band_index(df["f"].to_numpy(), cfg["bands"]["edges"])
    typ = df["type"].to_numpy()
    n = np.zeros(len(df), dtype=np.int64)
    for s in SIGNALS:
        t = np.full(len(df), np.nan)
        for ty in TYPES:
            m = (typ == ty) & (band >= 0)
            t[m] = thr[(ty, s)][band[m]]
        n += (~np.isnan(df[s].to_numpy()) & ~np.isnan(t)).astype(np.int64)
    return n


def dependents_marked_share(g, marked):
    """Share of each package's dependents (deduplicated) that are marked; NaN without dependents."""
    dm = g.out.T @ marked.astype(np.int64)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(g.indeg > 0, dm / np.maximum(g.indeg, 1), np.nan)


def propagate(g, df, direct, ref_mask_d, p_e1, cfg):
    """E1 = marked dependencies / dependencies in A; propagated mark (one step)."""
    m = g.out @ direct.astype(np.int64)
    out = df["outdeg"].to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        e1 = np.where(out > 0, m / np.maximum(out, 1), np.nan)
    pr = cfg["propagation"]
    need = min_reference(p_e1, cfg["thresholds"]["min_exceedances"])
    ref_vals = e1[ref_mask_d & (out > 0)]
    v = threshold_value(ref_vals, p_e1) if len(ref_vals) >= need else None
    off = v is None or v >= E1_MAX
    if off:
        prop = np.zeros(len(df), dtype=bool)
    else:
        prop = (~direct) & (e1 > v) & (m >= pr["min_marked_deps"]) & (e1 > pr["min_marked_share_exclusive"])
    info = {"p": p_e1, "n_ref": int(len(ref_vals)), "threshold": v, "off": bool(off)}
    return prop, e1, m, info


def marks(g, df, cfg, ref_year, p_pair, p_single, p_e1, variant=None):
    """Direct and propagated marks for one level of exigency and one variant."""
    ref = (df["created_year"].to_numpy() < ref_year)
    thr_pair, rows_pair = signal_thresholds(df, ref, p_pair, cfg)
    thr_single, rows_single = signal_thresholds(df, ref, p_single, cfg)
    over_pair = exceed(df, thr_pair, cfg)
    s1_min = cfg["sensitivity"]["single_path_s1_min_size"] if variant == "single_path_s1_min3" else None
    over_single = exceed(df, thr_single, cfg, s1_min_single=s1_min)
    n_pair = sum(over_pair[s].astype(np.int64) for s in SIGNALS)
    any_single = np.zeros(len(df), dtype=bool)
    for s in SIGNALS:
        any_single |= over_single[s]
    if variant == "two_signals_p99_only":
        direct = n_pair >= cfg["rule"]["pair_min_signals"]
        single_used = np.zeros(len(df), dtype=bool)
    elif variant == "any_signal_p99":
        direct = n_pair >= 1
        single_used = np.zeros(len(df), dtype=bool)
    else:
        direct = any_single | (n_pair >= cfg["rule"]["pair_min_signals"])
        single_used = any_single
    ref_d = ref & df["is_d"].to_numpy()
    if variant == "no_propagation":
        prop = np.zeros(len(df), dtype=bool)
        _, e1, m, e1_info = propagate(g, df, direct, ref_d, p_e1, cfg)
    else:
        prop, e1, m, e1_info = propagate(g, df, direct, ref_d, p_e1, cfg)
    path = np.where(single_used & (n_pair >= 2), "ambos",
                    np.where(single_used, "una_señal", np.where(direct, "dos_señales", "")))
    return {"direct": direct, "prop": prop, "over_pair": over_pair, "over_single": over_single,
            "n_pair": n_pair, "path": path, "e1": e1, "m": m, "e1_info": e1_info,
            "n_active": active_counts(df, thr_pair, cfg),
            "rows": [dict(r, path="dos_señales") for r in rows_pair] +
                    [dict(r, path="una_señal") for r in rows_single]}


def reference_rates(df, mk, ref_year):
    """Share of each reference cohort (P1, P2, D) marked by the full rule."""
    marked = mk["direct"] | mk["prop"]
    ref = df["created_year"].to_numpy() < ref_year
    typ = df["type"].to_numpy()
    out = {}
    for name, m in (("P1", typ == "P1"), ("P2", typ == "P2"), ("D", df["is_d"].to_numpy())):
        sel = ref & m
        out[name] = {"n_ref": int(sel.sum()), "marked": int((marked & sel).sum()),
                     "rate": float(marked[sel].mean()) if sel.any() else np.nan}
    return out


def choose_level(g, df, cfg):
    """Acceptance ladder (section 6 bis): first level whose reference rates are all <= max."""
    ref_year = cfg["population"]["reference_before_year"]
    max_rate = cfg["acceptance"]["max_reference_rate"]
    levels = []
    chosen = None
    for i, (pp, ps, pe) in enumerate(cfg["acceptance"]["levels"]):
        mk = marks(g, df, cfg, ref_year, pp, ps, pe)
        rates = reference_rates(df, mk, ref_year)
        ok = all((not np.isnan(r["rate"])) and r["rate"] <= max_rate + 1e-12 for r in rates.values()
                 if r["n_ref"] > 0)
        levels.append({"level": i, "p_pair": pp, "p_single": ps, "p_e1": pe, "rates": rates,
                       "accepted": ok, "marks": mk})
        if ok and chosen is None:
            chosen = i
    return chosen, levels


def variant_marks(g, df, cfg, chosen_level):
    """Marks of each sensitivity variant (section 10)."""
    levels = cfg["acceptance"]["levels"]
    pp0, _, pe0 = levels[0]
    pp, ps, pe = levels[chosen_level] if chosen_level is not None else levels[0]
    ref_year = cfg["population"]["reference_before_year"]
    out = {}
    for v in cfg["sensitivity"]["variants"]:
        if v == "two_signals_p99_only":
            out[v] = marks(g, df, cfg, ref_year, pp0, ps, pe0, variant=v)
        elif v == "any_signal_p99":
            out[v] = marks(g, df, cfg, ref_year, pp0, ps, pe0, variant=v)
        elif v == "reference_before_2023":
            out[v] = marks(g, df, cfg, cfg["population"]["sensitivity_reference_before_year"],
                           pp, ps, pe)
        else:
            out[v] = marks(g, df, cfg, ref_year, pp, ps, pe, variant=v)
    return out


# ── D1(b) ────────────────────────────────────────────────────────────
def lift_of(rate_marked, rate_unmarked):
    """Evidence rate among marked / among unmarked; inf when no unmarked package has evidence."""
    if rate_marked is None or np.isnan(rate_marked):
        return np.nan
    if rate_unmarked is None or np.isnan(rate_unmarked):
        return np.nan
    if rate_unmarked == 0:
        return np.inf if rate_marked > 0 else np.nan
    return rate_marked / rate_unmarked


def lift_decisions(lift, minimums):
    """{str(minimum): lift >= minimum} for each minimum (D1b and its sensitivity)."""
    return {str(m): bool(not np.isnan(lift) and lift >= m) for m in minimums}


# ── H3 / H4 ratio limits ─────────────────────────────────────────────
def ratio(counts, k, kind):
    if kind == "centered":
        a, x, b = counts.get(k - 1, 0), counts.get(k, 0), counts.get(k + 1, 0)
        return (x / np.sqrt(a * b)) if a and b else np.nan, min(a, x, b)
    a, b, x = counts.get(k - 2, 0), counts.get(k - 1, 0), counts.get(k, 0)
    return (x * a / b ** 2) if a and b else np.nan, min(a, b, x)


def ratio_limit(counts, candidates, min_count, kind="centered"):
    """Largest ratio over the reference candidates whose three counts reach min_count.
    Returns (limit, at, k, table rows); limit is None when k = 0 (not evaluable)."""
    rows, best = [], None
    for c in candidates:
        r, lowest = ratio(counts, c, kind)
        used = (not np.isnan(r)) and lowest >= min_count
        rows.append({"value": c, "ratio": r, "lowest_count": lowest, "reference": used})
        if used and (best is None or r > best[0]):
            best = (r, c)
    k = sum(r["reference"] for r in rows)
    return (best[0] if best else None), (best[1] if best else None), k, rows


def limit_range(counts, candidates, kind, expected, around):
    """Contiguous range of minimum counts, containing `around`, where the limit rounds to expected."""
    hi_scan = max(counts.values()) if counts else 0

    def lim(m):
        v = ratio_limit(counts, candidates, m, kind)[0]
        return None if v is None else round(v, 3)

    if lim(around) != expected:
        return None
    lo = around
    while lo - 1 >= 1 and lim(lo - 1) == expected:
        lo -= 1
    hi = around
    while hi + 1 <= hi_scan and lim(hi + 1) == expected:
        hi += 1
    return [lo, hi]


def h3_candidates(counts, spec, kind):
    years = sorted(counts)
    return [t for t in years if t <= spec["last_reference_year"]
            and t not in spec.get("excluded_years", [])]


def h4_candidates(spec):
    return [k for k in range(spec["fan_in_min"], spec["fan_in_max"] + 1)
            if k not in spec["excluded_values"]]
