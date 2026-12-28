#!/usr/bin/env python3
"""
x4_author_fanin.py -- EXPLORATORY, OUTSIDE PROTOCOL v1: changes no decision.

How much of the Fan-In goes with the publishing account (_npmUser) and with the maintainers?

Populations (from x3, data/exploration/fanin_explain/fanin_mismo_autor.parquet):
  principal   G3 with solo_mismo_autor == False, Fan-In from other authors (x3's `other`)
  secondary   all G3 with an observed account, clean Fan-In
The comparison subset is the packages whose account has 2 or more packages in the population.

Measures: (1) Spearman of each package's Fan-In with the mean log Fan-In of the OTHER packages
of its account (leave-one-out, no circularity), with a 95% interval from a bootstrap that
resamples accounts; (2) intraclass correlation of log Fan-In between accounts (one-way ANOVA
estimator for unequal groups) against account permutations; (3) both with groups account x
creation year and a permutation within year; (4) account size and age in 3c; (5) maintainers
from the profile and from the 3c manifest. Sensitivities, as data only: without the 10 largest
accounts, without v1's marked packages, and (principal) without shared dependents.

The reading is fixed below (READING) before running. Accounts appear in the report as labels of
this analysis; real names go only to cuentas_internas.csv (internal: do not publish).

Input : data/exploration/fanin_explain/fanin_mismo_autor.parquet (x3), correlaciones.csv (x3),
        <out_dir>/02_signals/signals.parquet, 03c_npm_user/npm_user.parquet,
        01_inventory/profile_created.parquet, data/fanin_population, data/pasada2
Output: data/exploration/fanin_explain/x4_autor/reporte.md, correlaciones.csv, lectura.csv,
        icc.csv, mantenedores.csv, cuentas_top.csv, x4_paquetes.parquet,
        cuentas_internas.csv (internal), x4_correlaciones.png, x4_cuenta_loglog.png,
        x4_icc_permutacion.png, run_metadata.json

    python farms/x4_author_fanin.py [--root PATH]
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import g1_common as G
from common import (FARMS_DIR, Run, atomic_parquet, atomic_write_text, base_parser, check_fanin_population, d_es,
                    edges_in_a, finish, input_info, load_config, md_table, n_es, p_es, paths, read_run_metadata,
                    require_stage, resolve_root, verify_protocol)
from x1_s1_accounts import labels

SEED = 20261119
N_BOOT = 1000
N_PERM = 1000
TOP = 10
X3_SUB = Path("data") / "exploration" / "fanin_explain"
OUT_SUB = X3_SUB / "x4_autor"
REFERENCES = (("n_versions", "Versiones"), ("fan_in_dev", "Dependientes de desarrollo"))
POPS = (("principal", "Principal: Fan-In de otros autores"), ("secundaria", "Secundaria: Fan-In limpio"))

# chart tokens (reference palette, light mode; first three categorical slots validate all-pairs)
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
KIND_COLOR = {"perfil": "#2a78d6", "cuenta": "#eb6834", "mantenedores": "#1baf7a"}
SEQ_BLUE = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf",
            "#1c5cab", "#184f95", "#104281", "#0d366b"]

READING = """\
## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Poblaciones.** Principal: G3 con algún dependiente de otra cuenta (`solo_mismo_autor` = no, de x3), con el Fan-In de
otros autores. Secundaria: todo G3 con la cuenta observada, con el Fan-In limpio. Todas las ρ de la lectura se calculan
en el **subconjunto de comparación**: los paquetes cuya cuenta tiene 2 o más paquetes en la población.

**Medida 1, sin circularidad.** ρ de Spearman entre el Fan-In de cada paquete y el promedio del log del Fan-In de los
**demás** paquetes de su cuenta. Intervalo del 95% con un bootstrap que remuestrea cuentas (1.000 réplicas, semilla
20261119), porque los paquetes de una cuenta no son independientes; el mismo método para todas las variables.

**Lectura** (población principal). Referencias, en el mismo subconjunto y las mismas réplicas: Versiones (la mejor
variable del perfil que no es otra forma de uso) y Dependientes de desarrollo (la mejor de todas). "Supera" quiere decir
que el intervalo del 95% de la diferencia |ρ de la medida 1| − |ρ de la referencia| queda entero sobre 0.
- Si supera a Versiones: **"el autor explica más que el perfil del paquete"**.
- Si además supera a Dependientes de desarrollo: **"el autor explica más que todo lo anterior"**.
- Si no supera a Versiones: **"el autor no explica más que el perfil"**.
- La versión estricta (los dos intervalos de |ρ| sin tocarse) se informa como dato. La misma regla se informa, como
  dato, para la población secundaria y para los grupos cuenta × año.

**Medida 2.** Correlación intraclase (ICC) del log del Fan-In entre cuentas, estimador ANOVA para grupos desiguales,
frente a 1.000 permutaciones de las cuentas. Frase fijada: "la variación entre cuentas supera la de la permutación" si
el ICC observado supera el máximo de las permutaciones; si no, se informa p.

**Medida 3, por época.** Lo mismo con grupos cuenta × año de creación; la permutación se hace **dentro de cada año**,
así que lo que da la permutación ya incluye el efecto de la época.

Es una **asociación descriptiva: no dice por qué importa el autor.** La medida 1 recoge todo lo que comparten los
paquetes de una cuenta: el autor, el tema o ecosistema, la época (la medida 3 la separa) y los dependientes
compartidos (una sensibilidad los separa). Que la cuenta no explique más que el perfil también es un hallazgo posible.
"""


# ── statistics (pure functions, tested on hand-made data) ────────────────
def loo_mean(group, y):
    """Leave-one-out mean of y inside each group. group: int codes, -1 = no group.
    Returns (loo, n): loo is NaN where the group has fewer than 2 members."""
    g = np.asarray(group, dtype=np.int64)
    y = np.asarray(y, dtype=float)
    ok = g >= 0
    loo = np.full(len(g), np.nan)
    n = np.zeros(len(g), dtype=np.int64)
    if not ok.any():
        return loo, n
    cnt = np.bincount(g[ok])
    s = np.bincount(g[ok], weights=y[ok])
    n[ok] = cnt[g[ok]]
    m = ok & (n >= 2)
    loo[m] = (s[g[m]] - y[m]) / (n[m] - 1)
    return loo, n


def compact(group):
    return pd.factorize(pd.Series(group))[0].astype(np.int64)


def icc_anova(group, y):
    """One-way ANOVA ICC(1) for unequal group sizes. All rows must belong to groups of >= 2."""
    c = compact(group)
    y = np.asarray(y, dtype=float)
    n = np.bincount(c).astype(float)
    s = np.bincount(c, weights=y)
    N, k = float(len(y)), len(n)
    if k < 2 or N - k < 1:
        return {"N": int(N), "k": k, "n0": np.nan, "ssb": np.nan, "ssw": np.nan, "sst": np.nan, "msb": np.nan,
                "msw": np.nan, "icc": np.nan}
    grand = y.mean()
    sst = float(((y - grand) ** 2).sum())
    ssw = float((y ** 2).sum() - (s ** 2 / n).sum())
    ssb = float((n * (s / n - grand) ** 2).sum())
    msb, msw = ssb / (k - 1), ssw / (N - k)
    n0 = (N - (n ** 2).sum() / N) / (k - 1)
    icc = (msb - msw) / (msb + (n0 - 1) * msw) if (msb + (n0 - 1) * msw) > 0 else np.nan
    return {"N": int(N), "k": k, "n0": float(n0), "ssb": ssb, "ssw": ssw, "sst": sst, "msb": msb, "msw": msw,
            "icc": float(icc)}


def permute_within(strata, rng):
    """A permutation that only moves positions inside their stratum (y_perm = y[perm])."""
    strata = np.asarray(strata)
    n = len(strata)
    base = np.lexsort((np.arange(n), strata))
    shuf = np.lexsort((rng.random(n), strata))
    perm = np.empty(n, dtype=np.int64)
    perm[base] = shuf
    return perm


def rank_corr(rx, ry):
    dx, dy = rx - rx.mean(), ry - ry.mean()
    den = np.sqrt((dx * dx).sum() * (dy * dy).sum())
    return float((dx * dy).sum() / den) if den > 0 else np.nan


def spearman(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 3:
        return np.nan
    return rank_corr(rankdata(x[m]), rankdata(y[m]))


def null_dist(group, y, strata, rng, n_perm=N_PERM, with_rho=True):
    """ICC and measure-1 rho under permutations of y inside strata (groups fixed)."""
    c = compact(group)
    n = np.bincount(c).astype(float)
    y = np.asarray(y, dtype=float)
    ry = rankdata(y)
    iccs, rhos = np.empty(n_perm), np.full(n_perm, np.nan)
    for r in range(n_perm):
        p = permute_within(strata, rng)
        yp = y[p]
        iccs[r] = icc_anova(c, yp)["icc"]
        if with_rho:
            s = np.bincount(c, weights=yp)
            loo = (s[c] - yp) / (n[c] - 1)
            rhos[r] = rank_corr(ry[p], rankdata(loo))
    return iccs, rhos


def cluster_boot(cluster, y, cols, rng, n_boot=N_BOOT):
    """Spearman rho of y with each column over resamples of whole clusters (accounts).
    Returns {name: array of n_boot rhos}."""
    c = compact(cluster)
    order = np.argsort(c, kind="stable")
    cs = c[order]
    k = int(cs.max()) + 1
    counts = np.bincount(cs, minlength=k)
    starts = np.r_[0, np.cumsum(counts)[:-1]]
    ys = np.asarray(y, dtype=float)[order]
    xs = {name: np.asarray(v, dtype=float)[order] for name, v in cols.items()}
    full = {name: not np.isnan(v).any() for name, v in xs.items()}
    out = {name: np.empty(n_boot) for name in cols}
    for b in range(n_boot):
        pick = rng.integers(0, k, k)
        lens = counts[pick]
        idx = np.repeat(starts[pick] - np.r_[0, np.cumsum(lens)[:-1]], lens) + np.arange(lens.sum())
        yy = ys[idx]
        ry = rankdata(yy)
        for name, x in xs.items():
            xx = x[idx]
            if full[name]:
                out[name][b] = rank_corr(rankdata(xx), ry)
            else:
                m = ~np.isnan(xx)
                out[name][b] = rank_corr(rankdata(xx[m]), rankdata(yy[m])) if m.sum() >= 3 else np.nan
    return out


def interval(a):
    a = np.asarray(a, dtype=float)
    a = a[~np.isnan(a)]
    return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if len(a) else (np.nan, np.nan)


def reading(diff_versions, diff_dev):
    """diff_*: 95% interval (low, high) of |rho measure 1| - |rho reference|."""
    if diff_versions[0] > 0:
        if diff_dev[0] > 0:
            return "el autor explica más que todo lo anterior"
        return "el autor explica más que el perfil del paquete"
    return "el autor no explica más que el perfil"


def icc_phrase(obs, perms):
    if obs > np.max(perms):
        return "la variación entre cuentas supera la de la permutación"
    return f"la variación entre cuentas no supera la de la permutación (p = {d_es(pval(obs, perms))})"


def pval(obs, perms):
    return (1 + int((np.asarray(perms) >= obs).sum())) / (len(perms) + 1)


def exclusive_fan_in(src, dst, code, target):
    """Fan-In from other-author dependents that use only ONE package of the target's account.
    code: account code per package of A (-1 = not observed); target: bool over A."""
    e = target[dst]
    s, d = src[e], dst[e]
    cs, cd = code[s], code[d]
    other = (cs >= 0) & (cd >= 0) & (cs != cd)
    s, d, cd = s[other], d[other], cd[other]
    pairs = pd.DataFrame({"s": s, "d": d, "a": cd})
    uses = pairs.drop_duplicates(["s", "d"]).groupby(["s", "a"]).size().rename("uses").reset_index()
    pairs = pairs.merge(uses, on=["s", "a"], how="left")
    keep = pairs["uses"].to_numpy() == 1
    return (np.bincount(d[keep], minlength=len(target)).astype(np.int64),
            np.bincount(d, minlength=len(target)).astype(np.int64))


# ── per-population analysis ─────────────────────────────────────────────
def build_pop(df, mask, fcol):
    p = df[mask].copy().reset_index(drop=True)
    p["F"] = p[fcol].astype(float)
    p["y"] = np.log10(p["F"])
    p["acc"] = compact(p["publisher"])
    p["acc_year"] = compact(p["publisher"].astype(str) + "|" + p["created_year"].astype(str))
    p["loo_cuenta"], p["n_cuenta"] = loo_mean(p["acc"], p["y"])
    p["loo_cuenta_anio"], p["n_cuenta_anio"] = loo_mean(p["acc_year"], p["y"])
    return p


def measure_block(p, rng, strata_col=None, group_col="acc", loo_col="loo_cuenta", n_col="n_cuenta", boot=True):
    """rho of measure 1 (with bootstrap interval by account), ICC and permutation null on rows with n >= 2."""
    q = p[p[n_col] >= 2]
    icc0 = icc_anova(q[group_col], q["y"]) if len(q) else {"k": 0, "icc": np.nan}
    if np.isnan(icc0["icc"]):
        return {"paquetes": len(q), "grupos": icc0["k"], "rho_m1": spearman(q["F"], q[loo_col]) if len(q) else np.nan,
                "rho_ic_bajo": np.nan, "rho_ic_alto": np.nan, "rho_nulo_media": np.nan, "rho_nulo_p999": np.nan,
                "N": len(q), "k": icc0["k"], "n0": np.nan, "icc": np.nan, "perm_media": np.nan, "perm_p95": np.nan,
                "perm_p999": np.nan, "perm_max": np.nan, "p": np.nan, "frase": "no evaluable (menos de 2 grupos)",
                "_sst_ok": True}
    strata = np.zeros(len(q), dtype=np.int64) if strata_col is None else q[strata_col].to_numpy()
    rho = spearman(q["F"], q[loo_col])
    ic = interval(cluster_boot(q["acc"], q["F"], {"m1": q[loo_col]}, rng)["m1"]) if boot else (np.nan, np.nan)
    icc = icc_anova(q[group_col], q["y"])
    iccs, rhos = null_dist(q[group_col].to_numpy(), q["y"].to_numpy(), strata, rng)
    return {"paquetes": len(q), "grupos": icc["k"], "rho_m1": rho, "rho_ic_bajo": ic[0], "rho_ic_alto": ic[1],
            "rho_nulo_media": float(np.nanmean(rhos)), "rho_nulo_p999": float(np.nanpercentile(rhos, 99.9)),
            "N": icc["N"], "k": icc["k"], "n0": icc["n0"], "icc": icc["icc"], "perm_media": float(iccs.mean()),
            "perm_p95": float(np.percentile(iccs, 95)), "perm_p999": float(np.percentile(iccs, 99.9)),
            "perm_max": float(iccs.max()), "p": pval(icc["icc"], iccs), "frase": icc_phrase(icc["icc"], iccs),
            "_sst_ok": bool(np.isclose(icc["sst"], icc["ssb"] + icc["ssw"], rtol=1e-9, atol=1e-9))}


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    for st in ("01_inventory", "02_signals", "03c_npm_user"):
        require_stage(root, cfg, st)
    x3_dir = Path(root) / X3_SUB
    m3 = read_run_metadata(x3_dir)
    if m3 is None or m3.get("status") != "ok":
        raise SystemExit("x3 (x3_same_author_fanin.py) must have status ok first.")
    base = Path(root) / cfg["out_dir"]
    out = Path(root) / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    P = paths(root)
    v6 = G.load_script(FARMS_DIR / "06_impact.py", "v1_impact")
    cuts = v6.load_cuts()
    run = Run("x4_author_fanin", __file__, out, protocol,
              params={"exploratory": True, "seed": SEED, "n_boot": N_BOOT, "n_perm": N_PERM,
                      "references": [r[0] for r in REFERENCES]},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop")})
    rng = np.random.default_rng(SEED)

    # ── data ───────────────────────────────────────────────────────────
    x3 = pd.read_parquet(x3_dir / "fanin_mismo_autor.parquet")
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet",
                         columns=["name", "status", "publisher", "n_maintainers_manifest"])
    obs = nu[(nu["status"] == "ok") & nu["publisher"].notna()]
    created = pd.read_parquet(base / "01_inventory" / "profile_created.parquet")
    acc_size = obs["publisher"].value_counts()
    first = obs[["name", "publisher"]].merge(created, on="name", how="left").groupby("publisher")["created_s"].min()
    snapshot_s = pd.Timestamp(cuts.SNAPSHOT_DATE).tz_localize("UTC").timestamp()
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "created_date", "fan_out", "fan_in_dev", "fan_out_dev",
                                                  "n_versions", "n_maintainers", "n_keywords", "has_github"])
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet",
                          columns=["name", "type", "mark_direct", "mark_propagated"])
    df = x3.merge(obs[["name", "publisher", "n_maintainers_manifest"]], on="name", how="left")
    df = df.merge(fp, on="name", how="left")
    df = df.merge(sig[["name", "mark_direct", "mark_propagated"]], on="name", how="left")
    df["marcado_v1"] = (df["mark_direct"].fillna(False) | df["mark_propagated"].fillna(False)).astype(bool)
    df["age_years"] = (pd.Timestamp(cuts.SNAPSHOT_DATE) - pd.to_datetime(df["created_date"])).dt.days / 365.25
    df["has_github"] = df["has_github"].fillna(0).astype(bool).astype(np.int8)
    df["tamano_cuenta_3c"] = df["publisher"].map(acc_size).astype(float)
    df["antiguedad_cuenta"] = (snapshot_s - df["publisher"].map(first)) / 86400 / 365.25

    # shared dependents (principal): Fan-In from other-author dependents that use one package of the account
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    pub_a = sig[["name"]].merge(obs[["name", "publisher"]], on="name", how="left")["publisher"]
    code_a = pd.Series(pd.factorize(pub_a, use_na_sentinel=True)[0]).to_numpy()
    g3_a = (sig["type"] == "P1").to_numpy()
    excl_a, other_a = exclusive_fan_in(src, dst, code_a, g3_a)
    pos = sig.reset_index().set_index("name")["index"]
    ia = pos.loc[df["name"]].to_numpy()
    df["F_exclusivo"] = excl_a[ia]
    run.check("El Fan-In de otros autores recalculado desde el grafo coincide con x3 en todo G3",
              bool((other_a[ia] == df["other"].to_numpy()).all()), f"{n_es(len(df))} paquetes")
    run.check("Fan-In sin dependientes compartidos ≤ Fan-In de otros autores", bool((df["F_exclusivo"] <= df["other"]).all()))

    principal_mask = (df["solo_mismo_autor"] == False).fillna(False).to_numpy(dtype=bool)  # noqa: E712
    second_mask = df["publisher"].notna().to_numpy()
    run.check("Población principal = paquetes con solo_mismo_autor = no (x3)", int(principal_mask.sum()) ==
              int((x3["solo_mismo_autor"] == False).sum()), n_es(int(principal_mask.sum())))  # noqa: E712
    run.check("Secundaria + sin cuenta observada = todo G3", int(second_mask.sum()) + int((~second_mask).sum()) ==
              len(x3), f"{n_es(int(second_mask.sum()))} + {n_es(int((~second_mask).sum()))}")
    pops = {"principal": build_pop(df, principal_mask, "other"), "secundaria": build_pop(df, second_mask, "f")}

    # full-population profile correlations must reproduce x3
    x3c = pd.read_csv(x3_dir / "correlaciones.csv", encoding="utf-8").set_index("variable")
    var8 = cuts.PROFILE + [("fan_out", "Fan-Out")]
    full_rows, same = [], True
    allg3 = df.copy()
    for key, fmask, fcol, x3col in (("principal", principal_mask, "other", "solo_otros"),
                                    ("secundaria", np.ones(len(df), dtype=bool), "f", "actual")):
        sub = allg3[fmask]
        for v, lab in var8:
            r = spearman(sub[fcol], sub[v])
            same &= bool(np.isclose(r, x3c.loc[lab, x3col], atol=1e-9))
            full_rows.append({"poblacion": key, "subconjunto": "completa", "variable": v, "etiqueta": lab,
                              "n": len(sub), "rho": r})
    run.check("Las ρ del perfil en la población completa reproducen x3 (solo otros autores y actual)", same,
              "8 variables × 2 poblaciones")

    # ── measure 1 + all variables on the comparison subset (bootstrap by account) ──
    VARS = [(v, lab, "mantenedores" if v == "n_maintainers" else "perfil") for v, lab in var8] + [
        ("loo_cuenta", "Medida 1: los demás paquetes de la cuenta", "cuenta"),
        ("loo_cuenta_anio", "Medida 1 por año (misma cuenta y año)", "cuenta"),
        ("tamano_cuenta_3c", "Paquetes de la cuenta en 3c", "cuenta"),
        ("antiguedad_cuenta", "Antigüedad de la cuenta", "cuenta"),
        ("n_maintainers_manifest", "Mantenedores (manifiesto)", "mantenedores")]
    corr_rows, read_rows, boots = list(full_rows), [], {}
    for key, _ in POPS:
        p = pops[key]
        q = p[p["n_cuenta"] >= 2]
        b = cluster_boot(q["acc"], q["F"], {v: q[v] for v, _, _ in VARS}, rng)
        boots[key] = b
        for v, lab, kind in VARS:
            r = spearman(q["F"], q[v])
            lo, hi = interval(b[v])
            alo, ahi = interval(np.abs(b[v]))
            nn = int((~q[v].isna()).sum())
            corr_rows.append({"poblacion": key, "subconjunto": "comparacion", "variable": v, "etiqueta": lab,
                              "tipo": kind, "n": nn, "rho": r, "ic_bajo": lo, "ic_alto": hi, "abs_ic_bajo": alo,
                              "abs_ic_alto": ahi, "metodo": "bootstrap por cuenta"})
        # reading: measure 1 against the references (paired), on the account subset
        diffs = {}
        for ref, rlab in REFERENCES:
            dlt = np.abs(b["loo_cuenta"]) - np.abs(b[ref])
            lo, hi = interval(dlt)
            a1, a2 = interval(np.abs(b["loo_cuenta"])), interval(np.abs(b[ref]))
            diffs[ref] = (lo, hi)
            read_rows.append({"poblacion": key, "agrupacion": "cuenta", "referencia": rlab,
                              "rho_m1": spearman(q["F"], q["loo_cuenta"]), "rho_ref": spearman(q["F"], q[ref]),
                              "dif_ic_bajo": lo, "dif_ic_alto": hi, "supera": lo > 0, "estricta_supera": a1[0] > a2[1]})
        for r in read_rows:
            if r["poblacion"] == key and r["agrupacion"] == "cuenta":
                r["lectura"] = reading(diffs["n_versions"], diffs["fan_in_dev"])
        # same rule with account x year groups (data only), its own subset and paired resamples
        qy = p[p["n_cuenta_anio"] >= 2]
        if qy["acc_year"].nunique() < 2:
            for ref, rlab in REFERENCES:
                read_rows.append({"poblacion": key, "agrupacion": "cuenta × año", "referencia": rlab, "rho_m1": np.nan,
                                  "rho_ref": np.nan, "dif_ic_bajo": np.nan, "dif_ic_alto": np.nan, "supera": False,
                                  "estricta_supera": False, "lectura": "no evaluable (menos de 2 grupos)"})
            continue
        by = cluster_boot(qy["acc"], qy["F"], {"m1": qy["loo_cuenta_anio"], **{r: qy[r] for r, _ in REFERENCES}}, rng)
        dy = {}
        for ref, rlab in REFERENCES:
            dlt = np.abs(by["m1"]) - np.abs(by[ref])
            lo, hi = interval(dlt)
            a1, a2 = interval(np.abs(by["m1"])), interval(np.abs(by[ref]))
            dy[ref] = (lo, hi)
            read_rows.append({"poblacion": key, "agrupacion": "cuenta × año", "referencia": rlab,
                              "rho_m1": spearman(qy["F"], qy["loo_cuenta_anio"]), "rho_ref": spearman(qy["F"], qy[ref]),
                              "dif_ic_bajo": lo, "dif_ic_alto": hi, "supera": lo > 0, "estricta_supera": a1[0] > a2[1]})
        for r in read_rows:
            if r["poblacion"] == key and r["agrupacion"] == "cuenta × año":
                r["lectura"] = reading(dy["n_versions"], dy["fan_in_dev"])
    corr = pd.DataFrame(corr_rows)
    corr.to_csv(out / "correlaciones.csv", index=False, encoding="utf-8")
    lect = pd.DataFrame(read_rows)
    lect.to_csv(out / "lectura.csv", index=False, encoding="utf-8")
    verdict = lect[(lect["poblacion"] == "principal") & (lect["agrupacion"] == "cuenta")]["lectura"].iloc[0]

    # ── measures 2 and 3, and the sensitivities ────────────────────────
    icc_rows = []

    def add_icc(key, grouping, variant, p, null, **kw):
        res = measure_block(p, rng, **kw)
        icc_rows.append({"poblacion": key, "agrupacion": grouping, "variante": variant, "nulo": null,
                         **{k: v for k, v in res.items() if not k.startswith("_")}})
        return res
    sst_ok = True
    for key, _ in POPS:
        p = pops[key]
        r1 = add_icc(key, "cuenta", "base", p, "global", boot=False)
        r2 = add_icc(key, "cuenta × año", "base", p, "dentro del año", strata_col="created_year", group_col="acc_year",
                     loo_col="loo_cuenta_anio", n_col="n_cuenta_anio", boot=False)
        sst_ok &= r1["_sst_ok"] and r2["_sst_ok"]
        # without the 10 largest accounts (by packages in the population; ties by name)
        sizes = p.groupby("publisher").size()
        top10 = set(sizes.sort_index().sort_values(ascending=False, kind="stable").index[:TOP])
        add_icc(key, "cuenta", "sin las 10 cuentas más grandes", build_pop(p, ~p["publisher"].isin(top10).to_numpy(),
                                                                          "F"), "global")
        add_icc(key, "cuenta", "sin los marcados por v1", build_pop(p, ~p["marcado_v1"].to_numpy(), "F"), "global")
        if key == "principal":
            pe = df[principal_mask & (df["F_exclusivo"] >= 1).to_numpy()]
            add_icc(key, "cuenta", "sin dependientes compartidos",
                    build_pop(pe, np.ones(len(pe), dtype=bool), "F_exclusivo"), "global")
    run.check("ICC: SST = SSB + SSW en los casos base", sst_ok)
    icc = pd.DataFrame(icc_rows)
    # attach bootstrap interval of measure 1 to the base rows (from the main bootstrap)
    for key, _ in POPS:
        lo, hi = interval(boots[key]["loo_cuenta"])
        sel = (icc["poblacion"] == key) & (icc["agrupacion"] == "cuenta") & (icc["variante"] == "base")
        icc.loc[sel, "rho_ic_bajo"], icc.loc[sel, "rho_ic_alto"] = lo, hi
        lo, hi = interval(boots[key]["loo_cuenta_anio"])
        sel = (icc["poblacion"] == key) & (icc["agrupacion"] == "cuenta × año") & (icc["variante"] == "base")
        icc.loc[sel, "rho_ic_bajo"], icc.loc[sel, "rho_ic_alto"] = lo, hi
    icc.to_csv(out / "icc.csv", index=False, encoding="utf-8")

    # 2-package accounts: the leave-one-out mean is the other package's log Fan-In
    two_ok = True
    for key, _ in POPS:
        p = pops[key]
        t = p[p["n_cuenta"] == 2]
        partner = t.groupby("acc")["y"].transform("sum") - t["y"]
        two_ok &= bool(np.allclose(t["loo_cuenta"], partner, atol=1e-12))
    run.check("En cuentas de 2 paquetes, el promedio de los demás es el log del otro", two_ok)

    # ── measure 4 extra and measure 5 ──────────────────────────────────
    acc_age_rho = {key: spearman(pops[key]["antiguedad_cuenta"], pops[key]["age_years"]) for key, _ in POPS}
    mrows = []
    for key, _ in POPS:
        p = pops[key]
        prof, man = p["n_maintainers"], p["n_maintainers_manifest"]
        both = prof.notna() & man.notna()
        row = {"poblacion": key, "paquetes": len(p), "iguales": int((both & (prof == man)).sum()),
               "mas_en_perfil": int((both & (prof > man)).sum()), "mas_en_manifiesto": int((both & (prof < man)).sum()),
               "falta_alguno": int((~both).sum()), "manifiesto_0": int((man == 0).sum()),
               "rho_perfil_F": spearman(p["F"], prof), "rho_manifiesto_F": spearman(p["F"], man),
               "rho_entre_fuentes": spearman(prof, man)}
        mrows.append(row)
    maint = pd.DataFrame(mrows)
    maint.to_csv(out / "mantenedores.csv", index=False, encoding="utf-8")
    run.check("Mantenedores: iguales + más en el perfil + más en el manifiesto + falta alguno = población",
              all(r["iguales"] + r["mas_en_perfil"] + r["mas_en_manifiesto"] + r["falta_alguno"] == r["paquetes"]
                  for r in mrows))

    # ── top accounts (labels) and per-package parquet ──────────────────
    pp = pops["principal"]
    qp = pp[pp["n_cuenta"] >= 2]
    vc = qp.groupby("publisher").size()
    vc = vc.sort_index().sort_values(ascending=False, kind="stable").head(TOP)
    lab = dict(zip(vc.index, [f"cuenta {x}" for x in labels(len(vc))]))
    top = []
    for pub, cnt in vc.items():
        sub = qp[qp["publisher"] == pub]
        top.append({"cuenta": lab[pub], "paquetes": int(cnt), "parte_del_subconjunto": cnt / len(qp),
                    "F_mediano": float(sub["F"].median()), "promedio_log10_F": float(sub["y"].mean()),
                    "paquetes_en_3c": int(acc_size.get(pub, 0))})
    top = pd.DataFrame(top)
    top.to_csv(out / "cuentas_top.csv", index=False, encoding="utf-8")
    pd.DataFrame({"cuenta": list(lab.values()), "publisher": list(lab.keys())}).to_csv(
        out / "cuentas_internas.csv", index=False, encoding="utf-8")

    pk = df[["name", "created_year", "other", "f", "F_exclusivo", "tamano_cuenta_3c", "antiguedad_cuenta",
             "n_maintainers", "n_maintainers_manifest", "marcado_v1"]].rename(
        columns={"other": "F_otros", "n_maintainers": "n_maintainers_perfil",
                 "n_maintainers_manifest": "n_maintainers_manifiesto"})
    pk.insert(1, "cuenta_id", pd.Series(pd.factorize(df["publisher"], use_na_sentinel=True)[0]).to_numpy())
    pk["en_principal"], pk["en_secundaria"] = principal_mask, second_mask
    for key, _ in POPS:
        p = pops[key].set_index("name")
        for c in ("n_cuenta", "loo_cuenta", "n_cuenta_anio", "loo_cuenta_anio"):
            pk[f"{c}_{key}"] = pk["name"].map(p[c])
    atomic_parquet(pk, out / "x4_paquetes.parquet")

    # ── charts ─────────────────────────────────────────────────────────
    figs = draw_charts(out, corr, pops, icc, {r[0] for r in REFERENCES})
    run.check("Los 3 gráficos existen", all((out / f).exists() for f in figs), ", ".join(figs))

    run.counts.update({"principal": int(principal_mask.sum()), "secundaria": int(second_mask.sum()),
                       "verdict": verdict,
                       "icc_principal": float(icc[(icc["poblacion"] == "principal") & (icc["agrupacion"] == "cuenta")
                                                  & (icc["variante"] == "base")]["icc"].iloc[0])})

    # ── report ─────────────────────────────────────────────────────────
    def fr(r):
        return f"{d_es(r['rho'])} [{d_es(r['ic_bajo'])}; {d_es(r['ic_alto'])}]"
    pop_rows = []
    for key, title in POPS:
        p = pops[key]
        q = p[p["n_cuenta"] >= 2]
        pop_rows.append([title, n_es(len(p)), n_es(p["acc"].nunique()), n_es(q["acc"].nunique()), n_es(len(q)),
                         n_es(int((p["n_cuenta_anio"] >= 2).sum()))])
    lr = lect.copy()
    lect_md = [[r["poblacion"], r["agrupacion"], r["referencia"], d_es(r["rho_m1"]), d_es(r["rho_ref"]),
                f"[{d_es(r['dif_ic_bajo'])}; {d_es(r['dif_ic_alto'])}]", "sí" if r["supera"] else "no",
                "sí" if r["estricta_supera"] else "no"] for _, r in lr.iterrows()]
    cc = corr[corr["subconjunto"] == "comparacion"].copy()
    cc["abs"] = cc["rho"].abs()
    var_md = []
    for key, title in POPS:
        s = cc[cc["poblacion"] == key].sort_values("abs", ascending=False)
        for _, r in s.iterrows():
            var_md.append([key, r["etiqueta"], r["tipo"], n_es(r["n"]), fr(r)])
    icc_md = [[r["poblacion"], r["agrupacion"], r["variante"], n_es(r["N"]), n_es(r["k"]), d_es(r["icc"]),
               f"{d_es(r['perm_media'])} / {d_es(r['perm_p999'])} / {d_es(r['perm_max'])}", r["frase"],
               d_es(r["rho_m1"]) + (f" [{d_es(r['rho_ic_bajo'])}; {d_es(r['rho_ic_alto'])}]"
                                    if pd.notna(r.get("rho_ic_bajo")) else ""),
               f"{d_es(r['rho_nulo_media'])} / {d_es(r['rho_nulo_p999'])}"] for _, r in icc.iterrows()]
    m_md = [[r["poblacion"], n_es(r["paquetes"]), n_es(r["iguales"]), n_es(r["mas_en_perfil"]),
             n_es(r["mas_en_manifiesto"]), n_es(r["falta_alguno"]), n_es(r["manifiesto_0"]), d_es(r["rho_perfil_F"]),
             d_es(r["rho_manifiesto_F"]), d_es(r["rho_entre_fuentes"])] for _, r in maint.iterrows()]
    top_md = [[r["cuenta"], n_es(r["paquetes"]), p_es(r["parte_del_subconjunto"]), d_es(r["F_mediano"], 0),
               d_es(r["promedio_log10_F"]), n_es(r["paquetes_en_3c"])] for _, r in top.iterrows()]
    acc_md = []
    for key, _ in POPS:
        s = cc[(cc["poblacion"] == key) & cc["variable"].isin(["tamano_cuenta_3c", "antiguedad_cuenta"])]
        for _, r in s.iterrows():
            acc_md.append([key, r["etiqueta"], fr(r)])
    pe_n = int((principal_mask & (df["F_exclusivo"] < 1).to_numpy()).sum())
    L = ["# x4: el Fan-In según la cuenta y los mantenedores (exploratorio)\n",
         "**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas "
         "propias de este análisis (no son las de x1, x2 ni x3); los nombres reales están solo en `cuentas_internas.csv` "
         "(interno, no publicar).\n",
         READING,
         "## Poblaciones\n",
         md_table(["Población", "Paquetes", "Cuentas", "Cuentas con 2 o más", "Subconjunto de comparación",
                   "En grupos cuenta × año de 2 o más"], pop_rows),
         "## Medida 1 y lectura\n",
         "Diferencia = |ρ de la medida 1| − |ρ de la referencia|, con su intervalo del 95% (bootstrap por cuenta, mismas "
         "réplicas). \"Estricta\" = los dos intervalos de |ρ| no se tocan (dato).\n",
         md_table(["Población", "Grupos", "Referencia", "ρ medida 1", "ρ referencia", "Diferencia, IC 95%", "Supera",
                   "Estricta"], lect_md),
         f"**Lectura (población principal, por cuenta): {verdict}.** Es una asociación descriptiva: no dice por qué "
         "importa el autor.\n",
         "Lectura con la misma regla, como dato: " + "; ".join(
             f"{r['poblacion']}, {r['agrupacion']}: {r['lectura']}" for _, r in
             lect.drop_duplicates(["poblacion", "agrupacion"]).iterrows()
             if not (r["poblacion"] == "principal" and r["agrupacion"] == "cuenta")) + ".\n",
         "## Todas las variables, en el subconjunto de comparación\n",
         "![Correlaciones](x4_correlaciones.png)\n",
         md_table(["Población", "Variable", "Tipo", "n", "ρ [IC 95%]"], var_md),
         "La medida 1 por año usa solo los paquetes en grupos cuenta × año de 2 o más. Las ρ del perfil en la población "
         "completa (que reproducen x3) están en `correlaciones.csv`.\n",
         "![Fan-In frente a los demás paquetes de la cuenta](x4_cuenta_loglog.png)\n",
         "## Medidas 2 y 3: variación entre cuentas frente a la permutación\n",
         "![ICC frente a la permutación](x4_icc_permutacion.png)\n",
         md_table(["Población", "Grupos", "Variante", "Paquetes", "Grupos (k)", "ICC", "Permutación: media / P99,9 / "
                   "máx.", "Frase fijada", "ρ medida 1", "ρ nula: media / P99,9"], icc_md),
         "En los grupos cuenta × año, la permutación es dentro del año: su ICC ya incluye el efecto de la época. Las "
         "variantes distintas de \"base\" son sensibilidades (dato): sin las 10 cuentas más grandes, sin los marcados "
         f"por v1, y sin dependientes compartidos (solo la principal; salen {n_es(pe_n)} paquetes que quedan con Fan-In "
         "0 al contar solo los dependientes que usan un único paquete de la cuenta).\n",
         "## Medida 4: la cuenta\n",
         md_table(["Población", "Variable", "ρ [IC 95%]"], acc_md),
         "La antigüedad de la cuenta y la edad del paquete correlacionan " + ", ".join(
             f"{d_es(v)} ({k})" for k, v in acc_age_rho.items()) + ": miden en parte lo mismo. El tamaño y la "
         "antigüedad se cuentan sobre lo descargado en 3c (G3 y sus dependientes), así que quedan cortos para las cuentas "
         "que publican fuera de ese conjunto.\n",
         "## Medida 5: mantenedores\n",
         md_table(["Población", "Paquetes", "Iguales", "Más en el perfil", "Más en el manifiesto", "Falta alguno",
                   "Manifiesto con 0", "ρ perfil–Fan-In", "ρ manifiesto–Fan-In", "ρ entre fuentes"], m_md),
         "El perfil cuenta los mantenedores del paquete en la copia del registro; el manifiesto, en general, los que "
         "quedaron registrados en la versión del snapshot al publicarla.\n",
         f"## Las {TOP} cuentas más grandes del subconjunto principal (etiquetas)\n",
         md_table(["Cuenta", "Paquetes", "Parte del subconjunto", "Fan-In mediano", "Promedio de log10 Fan-In",
                   "Paquetes en 3c"], top_md),
         "## Límites\n",
         "- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona ni el autor del código.\n"
         "- La medida 1 recoge todo lo que comparten los paquetes de una cuenta, no solo al autor.\n"
         "- Las ρ pesan por paquete: una cuenta con miles de paquetes pesa más (por eso la sensibilidad sin las 10 más "
         "grandes).\n"
         "- El bootstrap por cuenta trata a las cuentas como independientes; dependientes compartidos entre cuentas "
         "distintas no se modelan.\n"]
    L.append(run.checks_md())
    text = "\n".join(L)
    leaked = [p for p in lab if re.search(r"(?<![\w-])" + re.escape(str(p)) + r"(?![\w-])", text)]
    run.check("reporte.md no contiene nombres reales de cuentas", not leaked, f"{len(leaked)} nombres encontrados")
    atomic_write_text(out / "reporte.md", "\n".join(L[:-1] + [run.checks_md()]))
    finish(run)


# ── charts ──────────────────────────────────────────────────────────────
def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def draw_charts(out, corr, pops, icc, refs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"], "text.color": INK,
                         "axes.labelcolor": INK2})

    # 1. all variables by |rho| with 95% interval, two panels
    cc = corr[corr["subconjunto"] == "comparacion"].copy()
    cc["abs"] = cc["rho"].abs()
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.4), dpi=150, facecolor=SURFACE)
    for ax, (key, title) in zip(axes, POPS):
        s = cc[(cc["poblacion"] == key) & cc["rho"].notna()].sort_values("abs", ascending=True).reset_index(drop=True)
        for i, r in s.iterrows():
            col = KIND_COLOR[r["tipo"]]
            ax.plot([r["ic_bajo"], r["ic_alto"]], [i, i], color=col, linewidth=2, solid_capstyle="round")
            ax.plot(r["rho"], i, "o", color=col, markersize=6, markeredgecolor=SURFACE, markeredgewidth=1.5)
        ax.set_yticks(range(len(s)))
        ax.set_yticklabels(s["etiqueta"], fontsize=8)
        for t, v in zip(ax.get_yticklabels(), s["variable"]):
            t.set_color(INK)
            if v in refs or v == "loo_cuenta":
                t.set_fontweight("bold")
        ax.axvline(0, color=AXIS, linewidth=1)
        _style(ax)
        ax.grid(False, axis="y")
        ax.set_xlabel("ρ de Spearman con el Fan-In (IC 95%, bootstrap por cuenta)", fontsize=8)
        q = pops[key]
        ax.set_title(f"{title}\n{n_es(int((q['n_cuenta'] >= 2).sum()))} paquetes en cuentas con 2 o más",
                     fontsize=9, color=INK, loc="left")
    handles = [Line2D([], [], marker="o", color=c, linewidth=2, markersize=6, label=k) for k, c in KIND_COLOR.items()]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.suptitle("Variables ordenadas por |ρ| (en negrita: la medida 1 y las dos referencias de la lectura)",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(out / "x4_correlaciones.png", facecolor=SURFACE)
    plt.close(fig)

    # 2. Fan-In against the geometric mean of the other packages of the account, density
    cmap = LinearSegmentedColormap.from_list("seq_blue", SEQ_BLUE)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4), dpi=150, facecolor=SURFACE)
    for ax, (key, title) in zip(axes, POPS):
        q = pops[key]
        q = q[q["n_cuenta"] >= 2]
        x, y = 10 ** q["loo_cuenta"].to_numpy(), q["F"].to_numpy()
        top_exp = np.log10(max(x.max(), y.max())) + 0.1          # same range on both axes: regular hexagons
        hb = ax.hexbin(x, y, xscale="log", yscale="log", bins="log", gridsize=45, cmap=cmap, mincnt=1,
                       linewidths=0, extent=(-0.1, top_exp, -0.1, top_exp))
        ax.plot([1, 10 ** top_exp], [1, 10 ** top_exp], color=MUTED, linewidth=1, linestyle="--")
        ax.set_xlim(10 ** -0.1, 10 ** top_exp)
        ax.set_ylim(10 ** -0.1, 10 ** top_exp)
        ax.set_aspect("equal")
        _style(ax)
        ax.set_xlabel("Promedio geométrico del Fan-In de los demás paquetes de la cuenta", fontsize=8)
        ax.set_ylabel("Fan-In del paquete", fontsize=8)
        rho = q[["F", "loo_cuenta"]].corr(method="spearman").iloc[0, 1]
        ax.set_title(f"{title}\n{n_es(len(q))} paquetes; ρ = {d_es(rho)}; línea punteada: y = x", fontsize=9,
                     color=INK, loc="left")
        cb = fig.colorbar(hb, ax=ax, pad=0.01)
        cb.set_label("paquetes por hexágono (escala log)", fontsize=8, color=INK2)
        cb.ax.tick_params(labelsize=7, colors=INK2)
        cb.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(out / "x4_cuenta_loglog.png", facecolor=SURFACE)
    plt.close(fig)

    # 3. ICC against the permutation range
    base = icc[icc["variante"] == "base"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 3.6), dpi=150, facecolor=SURFACE)
    ylab = []
    for i, r in base.iterrows():
        if pd.isna(r["icc"]):
            ax.annotate("no evaluable (menos de 2 grupos)", (0, i), xytext=(6, -3), textcoords="offset points",
                        fontsize=8, color=INK2)
            ylab.append(f"{r['poblacion']}, {r['agrupacion']}\n(nulo {r['nulo']})")
            continue
        ax.plot([r["perm_media"], r["perm_max"]], [i, i], color=MUTED, linewidth=2, solid_capstyle="round")
        ax.plot(r["perm_p999"], i, "|", color=MUTED, markersize=10, markeredgewidth=2)
        ax.plot(r["icc"], i, "o", color=KIND_COLOR["perfil"], markersize=8, markeredgecolor=SURFACE,
                markeredgewidth=1.5)
        ax.annotate(f"{d_es(r['icc'])}", (r["icc"], i), xytext=(6, 4), textcoords="offset points", fontsize=8,
                    color=INK)
        ylab.append(f"{r['poblacion']}, {r['agrupacion']}\n(nulo {r['nulo']})")
    ax.set_yticks(range(len(base)))
    ax.set_yticklabels(ylab, fontsize=8)
    for t in ax.get_yticklabels():
        t.set_color(INK)
    ax.axvline(0, color=AXIS, linewidth=1)
    _style(ax)
    ax.grid(False, axis="y")
    ax.set_ylim(-0.6, len(base) - 0.4)
    ax.set_xlabel("ICC del log del Fan-In (parte de la variación que está entre grupos)", fontsize=8)
    handles = [Line2D([], [], marker="o", color=KIND_COLOR["perfil"], linestyle="", markersize=8, label="observado"),
               Line2D([], [], color=MUTED, linewidth=2, label="permutación: de la media al máximo"),
               Line2D([], [], marker="|", color=MUTED, linestyle="", markersize=10, markeredgewidth=2,
                      label="permutación: P99,9")]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8)
    ax.set_title("Variación entre cuentas frente a 1.000 permutaciones", fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(out / "x4_icc_permutacion.png", facecolor=SURFACE)
    plt.close(fig)
    return ["x4_correlaciones.png", "x4_cuenta_loglog.png", "x4_icc_permutacion.png"]


if __name__ == "__main__":
    main()
