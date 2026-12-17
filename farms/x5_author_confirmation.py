#!/usr/bin/env python3
"""
x5_author_confirmation.py -- EXPLORATORY-CONFIRMATORY: confirms x4 with new data and designs;
changes no decision.

x4 found that the Fan-In of a package resembles the Fan-In of the other packages of its account.
x5 tests it with designs and data x4 did not use, and against the obvious threats. It runs in
blocks, one at a time (--bloque), and stops after each one:

  B   threats in x4's main population: B1 beyond the profile (rank regression, incremental R^2,
      residual ICC), B2 joint use at account level, B3 by account size, B4 without burst accounts
  A2  forward prediction: the mean log Fan-In of the account's EARLIER packages
  C   C1 is done in strata_relations; C2 counts accounts in the partner's JTMetrics sample
  A1  replication in families (after x3 with families); A3 replication with downloads (design)

All the readings are written to lecturas_fijadas.md before the first run and frozen by their
SHA-256 (lecturas_fijadas.sha256); every block refuses to run if the text changed.

Input : data/exploration/fanin_explain/fanin_mismo_autor.parquet (x3), <out_dir>/02_signals,
        03c_npm_user, 01_inventory/profile_created.parquet, data/fanin_population, data/pasada2
Output: data/exploration/fanin_explain/x5_autor_confirmacion/

    python farms/x5_author_confirmation.py --bloque B [--root PATH]
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

import g1_common as G
from common import (FARMS_DIR, Run, atomic_parquet, atomic_write_text, check_fanin_population, d_es, edges_in_a,
                    finish, input_info, load_config, md_table, n_es, p_es, paths, read_run_metadata, require_stage,
                    resolve_root, verify_protocol)
from x1_s1_accounts import labels  # noqa: F401  (kept for later blocks)
from x4_author_fanin import (build_pop, cluster_boot, compact, icc_anova, interval, null_dist, pval, rank_corr,
                             spearman)

SR = G.load_script(FARMS_DIR.parent / "strata_relations" / "strata_relations.py", "strata_relations_for_x5")

SEED = 20261124
N_BOOT = 1000
N_PERM = 1000
X3_SUB = Path("data") / "exploration" / "fanin_explain"
OUT_SUB = X3_SUB / "x5_autor_confirmacion"
LECTURAS = "lecturas_fijadas.md"
LECTURAS_SHA = "lecturas_fijadas.sha256"
SIZE_BANDS = [(2, 3, "2 a 3"), (4, 10, "4 a 10"), (11, 100, "11 a 100"), (101, 10 ** 12, "más de 100")]
BLOCKS = ("B", "A2", "C", "A1")
LABEL_RULE = ("Exploratorio-confirmatorio: confirma x4 con datos y diseños nuevos; no cambia ninguna decisión")

READING = """\
# x5: lecturas fijadas antes de correr

**Exploratorio-confirmatorio: confirma x4 con datos y diseños nuevos; no cambia ninguna decisión.**

Este texto se escribió y se congeló (SHA-256 en `lecturas_fijadas.sha256`) antes de correr cualquier bloque. No se
cambia después. Lo que se vea después de correr va en la sección "Visto después, sin prueba" del reporte.

**Población principal (la de x4):** G3 limpio con algún dependiente de otra cuenta (`solo_mismo_autor` = no), con el
Fan-In de otros autores. **Medida 1:** ρ de Spearman entre el Fan-In del paquete y el promedio del log del Fan-In de los
demás paquetes de su cuenta, con intervalo del 95% por bootstrap por cuenta (1.000 réplicas). **Medida 2:** ICC del
log del Fan-In entre cuentas, frente a 1.000 permutaciones. Semilla 20261124.

**Criterio doble** (B2, B4, A1 y A3): (i) el ICC supera el máximo de las 1.000 permutaciones; (ii) el intervalo del
95% de |ρ de la medida 1| − |ρ de Versiones| (mismo subconjunto, mismas réplicas) queda entero sobre 0.

## Regla global de síntesis
- A2 se cumple si su lectura es "el autor predice más que el perfil del paquete" o "el autor predice más que todo lo
  anterior" ("depende del peso de los años" no se cumple). A1 se cumple solo con "se replica". B1 se cumple con "el
  autor agrega algo más allá del perfil".
- **"Confirmado"**: se cumplen A2, A1 y B1.
- **"Confirmado en parte"**: se cumple solo una de A1 o A2. Si se cumplen A1 y A2 pero no B1: **"confirmado en
  parte, sin B1"**.
- **"No confirmado"**: fallan A1 y A2.
- B2, B3 y B4 se informan como robustez y no entran en la regla.
- Mientras A1 esté pendiente, el reporte dice **"síntesis pendiente de A1"** y muestra solo lo que ya se cumple.

## B. Amenazas, en la población principal (subconjunto con cuentas de 2 o más paquetes)
**B1, más allá del perfil.** Regresión lineal sobre rangos (rangos promedio). Modelo 0: rango del Fan-In sobre las 7
variables del perfil y el Fan-Out. Modelo 1: lo mismo más la medida 1 (el promedio de los demás paquetes de la
cuenta). ΔR² = R²₁ − R²₀. Referencia: 1.000 permutaciones de las cuentas; en cada una, la medida 1 se recalcula con
cuentas al azar (mismos tamaños) y se reajusta el modelo 1. Como dato, el intervalo de ΔR² por bootstrap por cuenta
(con modelos anidados ΔR² no puede ser negativo, así que ese intervalo no sirve como criterio; se cambió antes de
congelar estas lecturas). ICC por cuenta de los residuos del modelo 0, frente a 1.000 permutaciones.
- "el autor agrega algo más allá del perfil": el ΔR² observado supera el máximo de las permutaciones **y** el ICC
  residual supera el máximo de su permutación.
- Si se cumple solo una: "el autor agrega algo en parte" (se dice cuál). Si ninguna: "el autor no agrega más allá
  del perfil".

**B2, uso conjunto a nivel de cuenta.** El Fan-In B2 de un paquete p de la cuenta a cuenta las cuentas dependientes
distintas b (observadas, b ≠ a) cuyo conjunto de paquetes depende de un solo paquete de a, que es p. Población: la
principal con Fan-In B2 ≥ 1. Con el criterio doble: las dos, "x4 se sostiene sin el uso conjunto"; una, "x4 se
sostiene en parte sin el uso conjunto"; ninguna, "x4 no se sostiene sin el uso conjunto". **Que x4 no se sostenga sin
el uso conjunto no prueba que el efecto sea artificial: usar varios paquetes del mismo autor también puede ser
confianza en el autor. B2 es una cota conservadora.**

**B3, por tamaño de cuenta** (paquetes de la cuenta en la población: 2 a 3, 4 a 10, 11 a 100, más de 100). Medidas 1
y 2 dentro de cada banda, con la permutación dentro de la banda. **Descriptivo, sin lectura.** La banda de más de 100
paquetes (37 cuentas) se informa sin interpretarla.

**B4, sin cuentas en ráfaga** (definición y umbrales de la etapa 4). Salen todos los paquetes de las cuentas con algún
paquete en ráfaga en 3c. Con el criterio doble: "x4 se sostiene sin las cuentas en ráfaga", "x4 se sostiene en parte
sin las cuentas en ráfaga" o "x4 no se sostiene sin las cuentas en ráfaga". Como dato: sacar solo los paquetes en
ráfaga.

## A2. Predicción hacia adelante (población principal)
Predictor: el promedio del log del Fan-In de otros autores de los paquetes de su cuenta en la población creados
**estrictamente antes** que él (por `created_s`; los creados en el mismo segundo no se cuentan entre sí). **El Fan-In
de los anteriores es el de hoy, no el del momento de publicar el paquete.** ρ de Spearman con el Fan-In del paquete
dentro de cada año de creación (años con n ≥ 4), combinado con z de Fisher de dos formas: ponderado por n − 3 y con
los años pesando igual. Referencias: Versiones y Dependientes de desarrollo, con el mismo combinado. Intervalos por
bootstrap por cuenta, pareados.
- "el autor predice más que el perfil del paquete": el intervalo de |ρ del predictor| − |ρ de Versiones| queda entero
  sobre 0; "el autor predice más que todo lo anterior": además supera a Dependientes de desarrollo; si no supera a
  Versiones: "el autor no predice más que el perfil". La lectura vale solo si las dos ponderaciones coinciden; si no,
  **"depende del peso de los años"**.
- Sensibilidad, como dato: el promedio de los anteriores sin los dependientes que también usan el paquete que se
  predice (con log(1 + ·), y el predictor principal también con log(1 + ·) al lado).

## A3. Réplica con descargas (diseño; se corre cuando existan las descargas de la VM)
Medidas 1 y 2 de x4 en la población principal, con log(1 + descargas) en lugar del Fan-In. Con el criterio doble: las
dos, "se replica con descargas"; una, "se replica en parte con descargas"; ninguna, "no se replica con descargas".

## A1. Réplica en familias (P2, después de x3 con familias)
x4 en P2 con el Fan-In "otros" (ni de la misma familia ni de la misma cuenta). Predicción: (i) el ICC entre cuentas
supera el máximo de 1.000 permutaciones; (ii) la medida 1 supera a Versiones, con el intervalo de la diferencia
entero sobre 0. Las dos: **"se replica"**; una: **"se replica en parte"**; ninguna: **"no se replica"**. Riesgo
declarado ahora: en P2 la cuenta y la familia casi coinciden y el uso conjunto puede pesar más que en G3; por eso se
informa también A1 con la definición de B2, como dato.

## C. Otras verificaciones
**C1** (en `strata_relations`): el tamaño del ρ combinado dentro de los tramos, con su intervalo, al lado de L-D; no
cambia ninguna lectura. **C2**: cuentas con 2 o más paquetes en la muestra de JTMetrics, por tramo, con las cuentas
de 3c y 2c; solo conteos, sin nombres.
"""


# ── frozen readings ─────────────────────────────────────────────────────
def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def freeze_readings(out):
    """First run: write the readings and their hash. Later runs: refuse if the file, the hash or the
    text in this script changed."""
    f, h = out / LECTURAS, out / LECTURAS_SHA
    if not f.exists() and not h.exists():
        atomic_write_text(f, READING)
        atomic_write_text(h, sha(READING) + "  " + LECTURAS + "\n")
        return sha(READING), "escritas ahora"
    if not (f.exists() and h.exists()):
        sys.exit(f"{LECTURAS} o {LECTURAS_SHA} falta: las lecturas no se pueden verificar.")
    stored = h.read_text(encoding="utf-8").split()[0]
    current = sha(f.read_text(encoding="utf-8"))
    if stored != current or current != sha(READING):
        sys.exit("Las lecturas fijadas cambiaron (la huella no coincide): x5 se niega a correr.")
    return stored, "verificadas"


# ── statistics (pure, tested on hand-made data) ─────────────────────────
def cluster_index(cluster, rng):
    """Row indices of one bootstrap resample of whole clusters."""
    c = compact(cluster)
    order = np.argsort(c, kind="stable")
    k = int(c.max()) + 1
    counts = np.bincount(c[order], minlength=k)
    starts = np.r_[0, np.cumsum(counts)[:-1]]
    pick = rng.integers(0, k, k)
    lens = counts[pick]
    return order[np.repeat(starts[pick] - np.r_[0, np.cumsum(lens)[:-1]], lens) + np.arange(lens.sum())]


def rank_cols(m):
    m = np.asarray(m, dtype=float)
    return np.column_stack([rankdata(m[:, j]) for j in range(m.shape[1])]) if m.ndim == 2 else rankdata(m)


def ols_r2(X, y):
    """R^2 and residuals of OLS of y on X with an intercept."""
    A = np.column_stack([np.ones(len(y)), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ coef
    tss = float(((y - y.mean()) ** 2).sum())
    return (1 - float(res @ res) / tss if tss > 0 else np.nan), res


def rank_regression(X, extra, y):
    """R^2 of the rank model without and with the extra column; residuals of the model without it."""
    rx, re_, ry = rank_cols(X), rankdata(extra), rankdata(y)
    r0, res0 = ols_r2(rx, ry)
    r1, _ = ols_r2(np.column_stack([rx, re_]), ry)
    return r0, r1, res0


def exclusive_account_fan_in(src, dst, code, target, keep=None):
    """Fan-In B2: distinct dependent ACCOUNTS b (observed, b != a) whose packages, together, depend on
    exactly one package of the target's account a, namely the target. Returns (fan_in_b2,
    edges lost because the dependent's account is not observed). keep: optional bool mask over the
    edges (A1 uses it to leave out the edges inside the same family); None keeps them all (B2)."""
    e = target[dst] if keep is None else (target[dst] & keep)
    s, d = src[e], dst[e]
    cs, cd = code[s], code[d]
    lost = int(((cs < 0) & (cd >= 0)).sum())
    other = (cs >= 0) & (cd >= 0) & (cs != cd)
    pairs = pd.DataFrame({"b": cs[other], "a": cd[other], "p": d[other]}).drop_duplicates(["b", "p"])
    uses = pairs.groupby(["b", "a"])["p"].transform("size").to_numpy()
    keep = pairs[uses == 1]
    return np.bincount(keep["p"].to_numpy(), minlength=len(target)).astype(np.int64), lost


def dual(p, rng, strata_col=None, n_boot=N_BOOT, n_perm=N_PERM):
    """Measures 1 and 2 on the rows whose account has >= 2 packages, with the double criterion."""
    q = p[p["n_cuenta"] >= 2]
    out = {"paquetes": len(q), "cuentas": int(q["acc"].nunique()) if len(q) else 0}
    if out["cuentas"] < 2:
        return {**out, "nota": "no evaluable (menos de 2 cuentas)"}
    b = cluster_boot(q["acc"], q["F"], {"m1": q["loo_cuenta"], "versiones": q["n_versions"]}, rng, n_boot)
    icc = icc_anova(q["acc"], q["y"])
    strata = np.zeros(len(q), dtype=np.int64) if strata_col is None else q[strata_col].to_numpy()
    perms, _ = null_dist(q["acc"].to_numpy(), q["y"].to_numpy(), strata, rng, n_perm, with_rho=False)
    dci = interval(np.abs(b["m1"]) - np.abs(b["versiones"]))
    out.update({"rho_m1": spearman(q["F"], q["loo_cuenta"]), "rho_m1_ic": interval(b["m1"]),
                "rho_versiones": spearman(q["F"], q["n_versions"]), "dif_versiones_ic": dci,
                "icc": icc["icc"], "perm_media": float(perms.mean()), "perm_p999": float(np.percentile(perms, 99.9)),
                "perm_max": float(perms.max()), "p": pval(icc["icc"], perms)})
    out["cond_i"] = bool(icc["icc"] > perms.max())
    out["cond_ii"] = bool(dci[0] > 0)
    return out


def dual_reading(res, what):
    if "cond_i" not in res:
        return "no evaluable"
    i, ii = res["cond_i"], res["cond_ii"]
    if i and ii:
        return f"x4 se sostiene {what}"
    if i or ii:
        return f"x4 se sostiene en parte {what} (se cumple {'(i)' if i else '(ii)'})"
    return f"x4 no se sostiene {what}"


def dr2_null(rx, ry, r0, acc, y, rng, n_perm=N_PERM):
    """Delta R^2 of measure 1 when the accounts are permuted (same sizes): measure 1 recomputed from the
    true log Fan-In inside random accounts, model 1 refitted; the profile model is unchanged."""
    c = compact(acc)
    n = np.bincount(c).astype(float)
    y = np.asarray(y, dtype=float)
    out = np.empty(n_perm)
    for r in range(n_perm):
        cp = c[rng.permutation(len(c))]
        s = np.bincount(cp, weights=y)
        loo = (s[cp] - y) / (n[cp] - 1)
        r1, _ = ols_r2(np.column_stack([rx, rankdata(loo)]), ry)
        out[r] = r1 - r0
    return out


def b1_reading(dr2, dr2_perm_max, icc_res, perm_max):
    a, b = dr2 > dr2_perm_max, icc_res > perm_max
    if a and b:
        return "el autor agrega algo más allá del perfil"
    if a or b:
        return ("el autor agrega algo en parte (se cumple "
                + ("el R² incremental" if a else "el ICC residual") + ")")
    return "el autor no agrega más allá del perfil"


def earlier_mean(acc, t, y):
    """Sum and count of y over the rows of the same account with a STRICTLY earlier t (rows with the
    same t do not count each other). Returns (sum_before, count_before) in the input order."""
    d = pd.DataFrame({"acc": np.asarray(acc), "t": np.asarray(t, dtype=float), "y": np.asarray(y, dtype=float)})
    g = d.groupby(["acc", "t"], sort=True)["y"].agg(["sum", "count"]).reset_index()
    g["s_before"] = g.groupby("acc")["sum"].cumsum() - g["sum"]
    g["c_before"] = g.groupby("acc")["count"].cumsum() - g["count"]
    m = d.merge(g[["acc", "t", "s_before", "c_before"]], on=["acc", "t"], how="left")
    return m["s_before"].to_numpy(dtype=float), m["c_before"].to_numpy(dtype=np.int64)


def shared_correction(acc, t, F, dep_rows, dep_cols, n_cols, block=500):
    """For each row p: sum over the earlier rows q of its account of
    log10(1 + F_q) - log10(1 + F_q - S_pq), where S_pq counts the edges into q from dependents that also
    depend on p. dep_rows/dep_cols: one entry per dependent edge (row of the target, dependent id).
    Returns (correction, smallest F_q - S_pq seen)."""
    from scipy.sparse import coo_matrix
    acc, t, F = np.asarray(acc), np.asarray(t, dtype=float), np.asarray(F, dtype=float)
    n = len(acc)
    order = np.lexsort((t, acc))
    pos = np.empty(n, dtype=np.int64)
    pos[order] = np.arange(n)
    D = coo_matrix((np.ones(len(dep_rows)), (pos[np.asarray(dep_rows)], np.asarray(dep_cols))),
                   shape=(n, n_cols)).tocsr()
    D.sum_duplicates()
    B = D.copy()
    B.data[:] = 1.0
    a_s, t_s, F_s = acc[order], t[order], F[order]
    corr_s = np.zeros(n)
    worst = np.inf
    bounds = np.flatnonzero(np.r_[True, a_s[1:] != a_s[:-1], True])
    for r0, r1 in zip(bounds[:-1], bounds[1:]):
        if r1 - r0 < 2:
            continue
        Da = D[r0:r1]
        for b0 in range(r0, r1, block):
            b1 = min(b0 + block, r1)
            S = (B[b0:b1] @ Da.T).tocoo()
            if not S.nnz:
                continue
            pi, qj, s = S.row + b0, S.col + r0, S.data
            keep = t_s[qj] < t_s[pi]
            if not keep.any():
                continue
            pi, qj, s = pi[keep], qj[keep], s[keep]
            left = F_s[qj] - s
            worst = min(worst, float(left.min()))
            np.add.at(corr_s, pi, np.log10(1 + F_s[qj]) - np.log10(1 + np.maximum(left, 0)))
    corr = np.empty(n)
    corr[order] = corr_s
    return corr, worst


def year_rhos(year, F, cols, min_n=4):
    """Spearman of F with each column inside each year (years with n >= min_n): {name: (rhos, ns)}."""
    year = np.asarray(year)
    order = np.argsort(year, kind="stable")
    ys = year[order]
    starts = np.flatnonzero(np.r_[True, ys[1:] != ys[:-1]])
    ends = np.r_[starts[1:], len(ys)]
    Fo = np.asarray(F, dtype=float)[order]
    co = {k: np.asarray(v, dtype=float)[order] for k, v in cols.items()}
    out = {k: ([], []) for k in cols}
    for s0, s1 in zip(starts, ends):
        if s1 - s0 < min_n:
            continue
        rf = rankdata(Fo[s0:s1])
        for k, x in co.items():
            out[k][0].append(rank_corr(rankdata(x[s0:s1]), rf))
            out[k][1].append(s1 - s0)
    return out


def a2_reading(diff_v, diff_d):
    if diff_v[0] > 0:
        return "el autor predice más que todo lo anterior" if diff_d[0] > 0 else \
            "el autor predice más que el perfil del paquete"
    return "el autor no predice más que el perfil"


def a2_final(reading_n, reading_eq):
    return reading_n if reading_n == reading_eq else "depende del peso de los años"


def synthesis(a2, a1, b1):
    """a2, a1, b1: True, False or None (pending)."""
    if a1 is None:
        met = [n for n, v in (("A2", a2), ("B1", b1)) if v]
        return "síntesis pendiente de A1" + (f" (ya se cumple: {', '.join(met)})" if met else "")
    if a2 is None:
        return "síntesis pendiente de A2"
    if a1 and a2:
        return "confirmado" if b1 else "confirmado en parte, sin B1"
    if a1 or a2:
        return "confirmado en parte"
    return "no confirmado"


# ── data ────────────────────────────────────────────────────────────────
def load_frame(root, cfg):
    base = Path(root) / cfg["out_dir"]
    P = paths(root)
    x3 = pd.read_parquet(Path(root) / X3_SUB / "fanin_mismo_autor.parquet")
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "status", "publisher"])
    obs = nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]]
    created = pd.read_parquet(base / "01_inventory" / "profile_created.parquet")
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "created_date", "fan_out", "fan_in_dev", "fan_out_dev",
                                                  "n_versions", "n_maintainers", "n_keywords", "has_github"])
    df = x3.merge(obs, on="name", how="left").merge(fp, on="name", how="left").merge(created, on="name", how="left")
    df["age_years"] = (pd.Timestamp("2026-09-18") - pd.to_datetime(df["created_date"])).dt.days / 365.25
    df["has_github"] = df["has_github"].fillna(0).astype(bool).astype(np.int8)
    principal = (df["solo_mismo_autor"] == False).fillna(False).to_numpy(dtype=bool)  # noqa: E712
    return df, principal, obs, created


# ── block B ─────────────────────────────────────────────────────────────
def block_b(root, cfg, out, run, rng, profile_vars, n_boot=N_BOOT, n_perm=N_PERM):
    base = Path(root) / cfg["out_dir"]
    df, principal, obs, created = load_frame(root, cfg)
    pop = build_pop(df, principal, "other")
    q = pop[pop["n_cuenta"] >= 2].reset_index(drop=True)
    res = {"principal": int(principal.sum()), "subconjunto": len(q), "cuentas": int(q["acc"].nunique())}

    # B1
    X = q[profile_vars].to_numpy(dtype=float)
    ok = ~np.isnan(X).any(1) & ~q["loo_cuenta"].isna().to_numpy()
    qq, Xo = q[ok].reset_index(drop=True), X[ok]
    r0, r1, res0 = rank_regression(Xo, qq["loo_cuenta"].to_numpy(), qq["F"].to_numpy())
    d = np.empty(n_boot)
    for i in range(n_boot):
        idx = cluster_index(qq["acc"].to_numpy(), rng)
        a, b, _ = rank_regression(Xo[idx], qq["loo_cuenta"].to_numpy()[idx], qq["F"].to_numpy()[idx])
        d[i] = b - a
    dci = interval(d)
    perm_dr2 = dr2_null(rank_cols(Xo), rankdata(qq["F"].to_numpy()), r0, qq["acc"].to_numpy(), qq["y"].to_numpy(),
                        rng, n_perm)
    icc_res = icc_anova(qq["acc"], res0)["icc"]
    perms_res, _ = null_dist(qq["acc"].to_numpy(), res0, np.zeros(len(qq), dtype=np.int64), rng, n_perm,
                             with_rho=False)
    icc_raw = icc_anova(qq["acc"], qq["y"])["icc"]
    res["B1"] = {"paquetes": len(qq), "fuera_por_vacios": int((~ok).sum()), "r2_perfil": r0, "r2_con_cuenta": r1,
                 "dr2": r1 - r0, "dr2_ic": dci, "dr2_perm_media": float(perm_dr2.mean()),
                 "dr2_perm_max": float(perm_dr2.max()), "icc_crudo": icc_raw, "icc_residual": icc_res,
                 "perm_media": float(perms_res.mean()), "perm_p999": float(np.percentile(perms_res, 99.9)),
                 "perm_max": float(perms_res.max()), "p": pval(icc_res, perms_res)}
    res["B1"]["lectura"] = b1_reading(r1 - r0, perm_dr2.max(), icc_res, perms_res.max())
    res["B1"]["se_cumple"] = res["B1"]["lectura"] == "el autor agrega algo más allá del perfil"

    # x4 base, recomputed with this seed (reference row for B2-B4)
    rows = []
    base_row = dual(pop, rng, n_boot=n_boot, n_perm=n_perm)
    rows.append({"variante": "x4, población principal (referencia)", **base_row})

    # B2: account-level joint use
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet", columns=["name", "type", "created_year"])
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    pub_a = sig[["name"]].merge(obs, on="name", how="left")["publisher"]
    code_a = pd.Series(pd.factorize(pub_a, use_na_sentinel=True)[0]).to_numpy()
    target = np.zeros(len(names), dtype=bool)
    ia = pd.Series(np.arange(len(names)), index=names).loc[df["name"]].to_numpy()
    target[ia[principal]] = True
    f_b2_a, lost = exclusive_account_fan_in(src, dst, code_a, target)
    df["F_B2"] = f_b2_a[ia]
    run.check("B2: el Fan-In B2 nunca supera al Fan-In de otros autores", bool((df.loc[principal, "F_B2"] <=
                                                                                  df.loc[principal, "other"]).all()))
    b2_mask = principal & (df["F_B2"] >= 1).to_numpy()
    p_b2 = build_pop(df, b2_mask, "F_B2")
    r = dual(p_b2, rng, n_boot=n_boot, n_perm=n_perm)
    r["lectura"] = dual_reading(r, "sin el uso conjunto")
    r["quedan_en_0"] = int((principal & (df["F_B2"] == 0).to_numpy()).sum())
    r["aristas_cuenta_no_observable"] = lost
    rows.append({"variante": "B2: uso conjunto a nivel de cuenta", **r})

    # B3: by account size (packages of the account in the population)
    for lo, hi, lab in SIZE_BANDS:
        m = principal.copy()
        sizes = pop.set_index("name")["n_cuenta"]
        n_acc = df["name"].map(sizes).fillna(0).to_numpy()
        m &= (n_acc >= lo) & (n_acc <= hi)
        r = dual(build_pop(df, m, "other"), rng, n_boot=n_boot, n_perm=n_perm)
        r["lectura"] = "sin interpretar" if lo > 100 else "descriptivo"
        rows.append({"variante": f"B3: cuentas de {lab} paquetes", **r})

    # B4: without burst accounts (stage 4's function and thresholds)
    v4 = G.v1_validation()
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "group", "status", "publisher"])
    o4 = nu[(nu["status"] == "ok") & nu["publisher"].notna()].merge(created, on="name", how="left")
    o4 = o4.merge(sig[["name", "created_year"]], on="name", how="left")
    o4 = o4[o4["created_s"].notna()]
    acct, thr = v4.account_burst(o4, cfg["evidence"]["npm_user"]["burst_window_hours"] * 3600,
                                 cfg["population"]["reference_before_year"], 0.99)
    decision = json.loads((base / "04_validation" / "decision.json").read_text(encoding="utf-8"))
    run.check("B4: los umbrales de cuenta en ráfaga reproducen los de la etapa 4", thr ==
              decision["account_burst_thresholds"])
    burst_accounts = set(acct.loc[acct["acct_burst"], "publisher"])
    burst_pkgs = set(acct.loc[acct["acct_burst"], "name"])
    in_burst_acc = df["publisher"].isin(burst_accounts).to_numpy()
    r = dual(build_pop(df, principal & ~in_burst_acc, "other"), rng, n_boot=n_boot, n_perm=n_perm)
    r["lectura"] = dual_reading(r, "sin las cuentas en ráfaga")
    r["cuentas_en_rafaga_3c"] = len(burst_accounts)
    r["paquetes_principales_que_salen"] = int((principal & in_burst_acc).sum())
    rows.append({"variante": "B4: sin las cuentas en ráfaga", **r})
    r = dual(build_pop(df, principal & ~df["name"].isin(burst_pkgs).to_numpy(), "other"), rng, n_boot=n_boot,
             n_perm=n_perm)
    r["lectura"] = "dato"
    rows.append({"variante": "B4, dato: sin solo los paquetes en ráfaga", **r})
    res["medidas"] = rows

    # per-package file (no account names)
    sizes = pop.set_index("name")["n_cuenta"]
    pk = pd.DataFrame({"name": df["name"], "principal": principal,
                       "cuenta_id": pd.Series(pd.factorize(df["publisher"], use_na_sentinel=True)[0]).to_numpy(),
                       "F_otros": df["other"], "F_B2": df["F_B2"],
                       "n_cuenta": df["name"].map(sizes).fillna(0).astype(int),
                       "cuenta_en_rafaga": in_burst_acc, "paquete_en_rafaga": df["name"].isin(burst_pkgs).to_numpy()})
    pk["banda"] = ""
    for lo, hi, lab in SIZE_BANDS:
        pk.loc[(pk["n_cuenta"] >= lo) & (pk["n_cuenta"] <= hi), "banda"] = lab
    atomic_parquet(pk, out / "b_paquetes.parquet")
    return res


# ── block A2 ────────────────────────────────────────────────────────────
A2_VARS = (("pred", "Predictor: los anteriores de la cuenta"), ("versiones", "Versiones"),
           ("dev", "Dependientes de desarrollo"), ("pred_log1p", "Predictor con log(1 + ·) (dato)"),
           ("pred_excl", "Predictor sin dependientes compartidos (dato)"))


def a2_variant(p, acc, keep, rng, n_boot=N_BOOT):
    """A2 recomputed on a sub-population: the excluded packages leave both as predicted packages and as
    earlier packages. Returns the eligible count and, per weighting, the pooled rho of the predictor and of
    Versiones with their intervals and the interval of |rho predictor| - |rho Versiones|."""
    pp = p[keep].reset_index(drop=True)
    a = np.asarray(acc)[keep]
    F = pp["other"].to_numpy(dtype=float)
    s_log, c = earlier_mean(a, pp["created_s"].to_numpy(dtype=float), np.log10(F))
    elig = c >= 1
    q = pp[elig]
    cols = {"pred": s_log[elig] / c[elig], "versiones": q["n_versions"].to_numpy(dtype=float)}
    year, Fq, aq = q["created_year"].to_numpy(), F[elig], a[elig]
    point = year_rhos(year, Fq, cols)
    boots = {k: {w: np.empty(n_boot) for w in ("n", "equal")} for k in cols}
    for b in range(n_boot):
        idx = cluster_index(aq, rng)
        yr = year_rhos(year[idx], Fq[idx], {k: v[idx] for k, v in cols.items()})
        for k in cols:
            for w in ("n", "equal"):
                boots[k][w][b] = SR.pooled(*yr[k], weights=w)[0]
    rows = []
    for w, wlab in (("n", "ponderado por n − 3"), ("equal", "años con igual peso")):
        rows.append({"ponderacion": wlab, "rho_pred": SR.pooled(*point["pred"], weights=w)[0],
                     "rho_pred_ic": interval(boots["pred"][w]),
                     "rho_versiones": SR.pooled(*point["versiones"], weights=w)[0],
                     "rho_versiones_ic": interval(boots["versiones"][w]),
                     "dif_versiones_ic": interval(np.abs(boots["pred"][w]) - np.abs(boots["versiones"][w]))})
    return {"elegibles": int(elig.sum()), "filas": rows}


def block_a2(root, cfg, out, run, rng, n_boot=N_BOOT):
    base = Path(root) / cfg["out_dir"]
    df, principal, obs, _ = load_frame(root, cfg)
    p = df[principal].reset_index(drop=True)
    p = p[p["created_s"].notna()].reset_index(drop=True)
    acc = compact(p["publisher"])
    F = p["other"].to_numpy(dtype=float)
    t = p["created_s"].to_numpy(dtype=float)
    s_log, c_bef = earlier_mean(acc, t, np.log10(F))
    s_l1p, _ = earlier_mean(acc, t, np.log10(1 + F))
    elig = c_bef >= 1
    pred = np.where(elig, s_log / np.maximum(c_bef, 1), np.nan)
    pred_l1p = np.where(elig, s_l1p / np.maximum(c_bef, 1), np.nan)

    # sensitivity: the earlier packages' Fan-In without the dependents that also use the predicted package
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet", columns=["name"])
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    pub_a = sig[["name"]].merge(obs, on="name", how="left")["publisher"]
    code_a = pd.Series(pd.factorize(pub_a, use_na_sentinel=True)[0]).to_numpy()
    row_of = np.full(len(names), -1, dtype=np.int64)
    row_of[pd.Series(np.arange(len(names)), index=names).loc[p["name"]].to_numpy()] = np.arange(len(p))
    e = row_of[dst] >= 0
    s_, d_ = src[e], dst[e]
    other = (code_a[s_] >= 0) & (code_a[d_] >= 0) & (code_a[s_] != code_a[d_])
    s_, d_ = s_[other], d_[other]
    check_f = np.bincount(row_of[d_], minlength=len(p))
    run.check("A2: las aristas de otros autores reproducen el Fan-In de x3", bool((check_f == F).all()),
              f"{n_es(len(p))} paquetes")
    corr, worst = shared_correction(acc, t, F, row_of[d_], s_, len(names))
    run.check("A2: el Fan-In de los anteriores sin compartidos nunca queda negativo", worst >= 0 or worst == np.inf,
              f"mínimo {worst}")
    pred_excl = np.where(elig, (s_l1p - corr) / np.maximum(c_bef, 1), np.nan)

    q = p[elig].reset_index(drop=True)
    cols = {"pred": pred[elig], "versiones": q["n_versions"].to_numpy(dtype=float),
            "dev": q["fan_in_dev"].to_numpy(dtype=float), "pred_log1p": pred_l1p[elig], "pred_excl": pred_excl[elig]}
    year, Fq, accq = q["created_year"].to_numpy(), q["other"].to_numpy(dtype=float), acc[elig]
    point = year_rhos(year, Fq, cols)
    pooled_pt = {k: {w: SR.pooled(*point[k], weights=w)[0] for w in ("n", "equal")} for k in cols}
    boots = {k: {w: np.empty(n_boot) for w in ("n", "equal")} for k in cols}
    for b in range(n_boot):
        idx = cluster_index(accq, rng)
        yr = year_rhos(year[idx], Fq[idx], {k: v[idx] for k, v in cols.items()})
        for k in cols:
            for w in ("n", "equal"):
                boots[k][w][b] = SR.pooled(*yr[k], weights=w)[0]
    summary, readings = [], {}
    for w, wlab in (("n", "ponderado por n − 3"), ("equal", "años con igual peso")):
        dv = interval(np.abs(boots["pred"][w]) - np.abs(boots["versiones"][w]))
        dd = interval(np.abs(boots["pred"][w]) - np.abs(boots["dev"][w]))
        readings[w] = a2_reading(dv, dd)
        row = {"ponderacion": wlab, "dif_versiones_ic": dv, "dif_dev_ic": dd, "lectura": readings[w]}
        for k in cols:
            row[f"rho_{k}"] = pooled_pt[k][w]
            row[f"rho_{k}_ic"] = interval(boots[k][w])
        summary.append(row)
    final = a2_final(readings["n"], readings["equal"])
    years = sorted(set(year.tolist()))
    by_year = []
    for yv in years:
        sel = year == yv
        r = {"anio": int(yv), "n": int(sel.sum())}
        for k in cols:
            r[f"rho_{k}"] = spearman(Fq[sel], cols[k][sel]) if sel.sum() >= 4 else np.nan
        by_year.append(r)
    pd.DataFrame(by_year).to_csv(out / "a2_por_anio.csv", index=False, encoding="utf-8")
    pd.DataFrame([{k: (str(v) if isinstance(v, (list, tuple)) else v) for k, v in r.items()} for r in summary]).to_csv(
        out / "a2_resumen.csv", index=False, encoding="utf-8")
    atomic_parquet(pd.DataFrame({"name": q["name"], "anio": year, "cuenta_id": accq, "n_anteriores": c_bef[elig],
                                 "predictor": pred[elig], "predictor_log1p": pred_l1p[elig],
                                 "predictor_sin_compartidos": pred_excl[elig]}), out / "a2_paquetes.parquet")

    # seen after the results, no test: A2 without the 2024 packages and without v1's marked packages. They
    # use their own random generator, so the main bootstrap above consumes exactly the same numbers as before.
    marks = pd.read_parquet(base / "02_signals" / "signals.parquet", columns=["name", "mark_direct", "mark_propagated"])
    mk = p[["name"]].merge(marks, on="name", how="left")
    marked = (mk["mark_direct"].fillna(False) | mk["mark_propagated"].fillna(False)).to_numpy(dtype=bool)
    rng_ph = np.random.default_rng([SEED, 10])
    post = {"sin_2024": a2_variant(p, acc, (p["created_year"] != 2024).to_numpy(), rng_ph, n_boot),
            "sin_marcados": a2_variant(p, acc, ~marked, rng_ph, n_boot)}
    return {"elegibles": int(elig.sum()), "principal_con_fecha": len(p), "anios": len(years), "post_hoc": post,
            "anios_usados": int(sum(1 for r in by_year if r["n"] >= 4)), "resumen": summary, "por_anio": by_year,
            "lectura": final, "lecturas_por_ponderacion": readings,
            "se_cumple": final in ("el autor predice más que el perfil del paquete",
                                   "el autor predice más que todo lo anterior")}


# ── block A1 ────────────────────────────────────────────────────────────
X3F_SUB = X3_SUB / "x3_familias"


def a1_reading(res):
    if "cond_i" not in res:
        return "no evaluable"
    i, ii = res["cond_i"], res["cond_ii"]
    return "se replica" if (i and ii) else ("se replica en parte" if (i or ii) else "no se replica")


def account_scope_overlap(frame, label):
    """How much accounts and scopes coincide: accounts publishing in more than one scope, and scopes with
    more than one account (packages with an observed account only)."""
    f = frame[frame["publisher"].notna()]
    per_acc = f.groupby("publisher")["scope"].nunique()
    per_scope = f.groupby("scope")["publisher"].nunique()
    multi_acc, multi_scope = per_acc[per_acc > 1].index, per_scope[per_scope > 1].index
    return {"grupo": label, "paquetes": len(f), "cuentas": int(per_acc.size), "cuentas_en_mas_de_un_scope":
            int(multi_acc.size), "paquetes_de_esas_cuentas": int(f["publisher"].isin(set(multi_acc)).sum()),
            "scopes": int(per_scope.size), "scopes_con_mas_de_una_cuenta": int(multi_scope.size),
            "paquetes_de_esos_scopes": int(f["scope"].isin(set(multi_scope)).sum()),
            "pares_cuenta_scope": int(f.groupby(["publisher", "scope"]).ngroups)}


def block_a1(root, cfg, out, run, rng, n_boot=N_BOOT, n_perm=N_PERM):
    from x3f_family_author_fanin import scope_of
    base = Path(root) / cfg["out_dir"]
    m3f = read_run_metadata(Path(root) / X3F_SUB)
    if m3f is None or m3f.get("status") != "ok":
        raise SystemExit("x3 with families (x3f_family_author_fanin.py) must have status ok first.")
    fam = pd.read_parquet(Path(root) / X3F_SUB / "fanin_familia_autor.parquet",
                          columns=["name", "tipo", "f", "otros", "created_year"])
    frames = []
    for path in (base / "03c_npm_user" / "npm_user.parquet", base / G.EXT / "2c_npm_user" / "npm_user.parquet"):
        nu = pd.read_parquet(path, columns=["name", "status", "publisher"])
        frames.append(nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]])
    acc = pd.concat(frames, ignore_index=True).drop_duplicates("name")
    fp = pd.read_parquet(paths(root)["fanin_pop"], columns=["name", "n_versions"])
    df = fam.merge(acc, on="name", how="left").merge(fp, on="name", how="left")
    df["scope"] = scope_of(df["name"].to_numpy())
    mask = ((df["tipo"] == "P2") & (df["otros"] >= 1)).to_numpy()
    run.check("A1: todo paquete de P2 con Fan-In \"otros\" ≥ 1 tiene la cuenta observada",
              bool(df.loc[mask, "publisher"].notna().all()), f"{n_es(int(mask.sum()))} paquetes")
    pop = build_pop(df, mask, "otros")
    main = dual(pop, rng, n_boot=n_boot, n_perm=n_perm)
    main["lectura"] = a1_reading(main)
    rng_d = np.random.default_rng([SEED, 30])          # data rows: their own generator, the reading's is untouched
    by_scope = dual(build_pop(df.assign(publisher=df["scope"]), mask, "otros"), rng_d, n_boot=n_boot, n_perm=n_perm)
    by_scope["lectura"] = "dato"

    # data: B2's definition in P2, without the edges inside the same family (coherent with "otros")
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet", columns=["name"])
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    code_a = pd.Series(pd.factorize(sig[["name"]].merge(acc, on="name", how="left")["publisher"],
                                    use_na_sentinel=True)[0]).to_numpy()
    sc_a = pd.Series(pd.factorize(pd.Series(scope_of(names)).replace("", np.nan), use_na_sentinel=True)[0]).to_numpy()
    same_family = (sc_a[src] >= 0) & (sc_a[src] == sc_a[dst])
    ia = pd.Series(np.arange(len(names)), index=names).loc[df["name"]].to_numpy()
    target = np.zeros(len(names), dtype=bool)
    target[ia[mask]] = True
    fb2, lost = exclusive_account_fan_in(src, dst, code_a, target, keep=~same_family)
    df["F_B2"] = fb2[ia]
    run.check("A1, dato B2: el Fan-In B2 nunca supera al Fan-In \"otros\"",
              bool((df.loc[mask, "F_B2"] <= df.loc[mask, "otros"]).all()))
    b2 = dual(build_pop(df, mask & (df["F_B2"] >= 1).to_numpy(), "F_B2"), rng_d, n_boot=n_boot, n_perm=n_perm)
    b2["lectura"] = "dato"
    b2["quedan_en_0"] = int((mask & (df["F_B2"] == 0).to_numpy()).sum())

    overlap = [account_scope_overlap(df[df["tipo"] == "P2"], "P2 (todos con cuenta observada)"),
               account_scope_overlap(df[mask], "Población de A1 (P2 con Fan-In \"otros\" ≥ 1)")]
    rows = [{"variante": "A1: P2 por cuenta, Fan-In \"otros\" (lectura)", **main},
            {"variante": "Dato: P2 agrupando por scope en vez de por cuenta", **by_scope},
            {"variante": "Dato: P2 con la definición de B2, sin aristas de la misma familia", **b2}]
    pd.DataFrame([{k: (str(v) if isinstance(v, (list, tuple)) else v) for k, v in r.items()} for r in rows]).to_csv(
        out / "a1_medidas.csv", index=False, encoding="utf-8")
    pd.DataFrame(overlap).to_csv(out / "a1_superposicion.csv", index=False, encoding="utf-8")
    post = a1_largest_account(root, df, pop, mask, n_boot, n_perm)
    return {"poblacion": int(mask.sum()), "medidas": rows, "superposicion": overlap, "lectura": main["lectura"],
            "se_cumple": main["lectura"] == "se replica", "aristas_cuenta_no_observable_b2": lost, "post_hoc": post}


def a1_largest_account(root, df, pop, mask, n_boot, n_perm):
    """Seen after the results, no test: the largest account of A1's comparison subset (ties: by name), A1
    without it, and where it publishes in all of P2. Counts only; the name is compared in memory with x3's
    internal table and only x3's label is kept. Own random generator: the rows of A1 are not touched."""
    q = pop[pop["n_cuenta"] >= 2]
    if q.empty:
        return None
    sizes = q.groupby("publisher").size().rename("n").reset_index().sort_values(
        ["n", "publisher"], ascending=[False, True], kind="stable")
    top = sizes["publisher"].iloc[0]
    mine = q[q["publisher"] == top]
    label = None
    internal = Path(root) / X3_SUB / "cuentas_internas.csv"
    if internal.exists():
        x3i = pd.read_csv(internal)
        hit = x3i.loc[x3i["publisher"] == top, "cuenta"]
        label = str(hit.iloc[0]) if len(hit) else "no está en la tabla de x3"
    rest = dual(build_pop(df, mask & (df["publisher"] != top).to_numpy(), "otros"),
                np.random.default_rng([SEED, 31]), n_boot=n_boot, n_perm=n_perm)
    p2 = df[(df["tipo"] == "P2") & (df["publisher"] == top)]
    per_scope = p2.groupby("scope").size()
    return {"subconjunto": len(q), "paquetes": int(sizes["n"].iloc[0]), "parte": float(sizes["n"].iloc[0] / len(q)),
            "siguiente_parte": float(sizes["n"].iloc[1] / len(q)) if len(sizes) > 1 else None,
            "scopes_subconjunto": int(mine["scope"].nunique()), "loo_de": float(mine["loo_cuenta"].std(ddof=0)),
            "etiqueta_x3": label, "sin_la_cuenta": rest,
            "p2_paquetes": len(p2), "p2_scopes": int(per_scope.size), "p2_anios": int(p2["created_year"].nunique()),
            "p2_anio_min": int(p2["created_year"].min()), "p2_anio_max": int(p2["created_year"].max()),
            "por_scope_mediana": float(per_scope.median()), "por_scope_max": int(per_scope.max())}


def block_a1_md(res, ref):
    L = ["## A1. Réplica en familias (P2)\n",
         f"Población: los {n_es(res['poblacion'])} paquetes de P2 con algún dependiente \"otros\" (ni de su familia ni "
         "de su cuenta), con ese Fan-In. Cuentas de 3c y 2c. Las filas \"Dato\" no cambian la lectura.\n",
         "![A1](a1_familias.png)\n"]
    rows = []
    for r in res["medidas"] + ([{**ref, "variante": "Referencia: G3, población principal (bloque B)"}] if ref else []):
        if "cond_i" not in r:
            rows.append([r["variante"], n_es(r["paquetes"]), n_es(r["cuentas"]), "—", "—", "—", "—", "—",
                         r.get("nota", "")])
            continue
        rows.append([r["variante"], n_es(r["paquetes"]), n_es(r["cuentas"]),
                     f"{d_es(r['rho_m1'])} {fmt_ci(r['rho_m1_ic'])}", d_es(r["rho_versiones"]),
                     fmt_ci(r["dif_versiones_ic"]), d_es(r["icc"]), f"{d_es(r['perm_media'])} / {d_es(r['perm_max'])}",
                     r.get("lectura", "")])
    L.append(md_table(["Variante", "Paquetes", "Grupos", "ρ medida 1 [IC]", "ρ Versiones",
                       "|ρ m1| − |ρ Versiones|, IC", "ICC", "Permutación: media / máx.", "Lectura"], rows))
    L.append(f"**Lectura A1: {res['lectura']}.** (En la fila por scope, los grupos son scopes; en las demás, cuentas.)\n")
    ov = [[o["grupo"], n_es(o["cuentas"]), f"{n_es(o['cuentas_en_mas_de_un_scope'])} ({n_es(o['paquetes_de_esas_cuentas'])} "
           f"paquetes)", n_es(o["scopes"]), f"{n_es(o['scopes_con_mas_de_una_cuenta'])} "
           f"({n_es(o['paquetes_de_esos_scopes'])} paquetes)", n_es(o["pares_cuenta_scope"])] for o in res["superposicion"]]
    b2 = res["medidas"][2]
    L += ["**Dato: cuánto se superponen cuenta y scope en P2**\n",
          md_table(["Grupo", "Cuentas", "Cuentas en más de un scope", "Scopes", "Scopes con más de una cuenta",
                    "Pares cuenta–scope"], ov),
          f"Dato B2: {n_es(b2.get('quedan_en_0', 0))} paquetes quedan con Fan-In B2 = 0 y salen; "
          f"{n_es(res['aristas_cuenta_no_observable_b2'])} aristas no cuentan porque la cuenta del dependiente no es "
          "observable.\n"]
    return L


def charts_a1(out, res, ref):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"], "text.color": INK,
                         "axes.labelcolor": INK2})
    rows = [r for r in res["medidas"] if "cond_i" in r]
    if ref and "cond_i" in ref:
        rows = rows + [{**ref, "variante": "Referencia: G3 (bloque B)"}]
    fig, axes = plt.subplots(1, 2, figsize=(13, 0.55 * len(rows) + 1.8), dpi=150, facecolor=SURFACE, sharey=True)
    y = np.arange(len(rows))[::-1]

    def fin(*v):                                        # NaN is stored as None (e.g. a constant Fan-In: rho undefined)
        return all(x is not None and np.isfinite(x) for x in v)

    for i, r in zip(y, rows):
        col = BLUE if r.get("lectura") not in ("dato",) and not r["variante"].startswith("Referencia") else MUTED
        if fin(*r["rho_m1_ic"]):
            axes[0].plot(r["rho_m1_ic"], [i, i], color=col, linewidth=2)
        if fin(r["rho_m1"]):
            axes[0].plot(r["rho_m1"], i, "o", color=col, markersize=6, markeredgecolor=SURFACE)
        else:
            axes[0].annotate("ρ indefinido", (0, i), xytext=(4, 0), textcoords="offset points", va="center",
                             fontsize=7, color=MUTED)
        if fin(r["rho_versiones"]):
            axes[0].plot(r["rho_versiones"], i, "|", color=INK2, markersize=10, markeredgewidth=2)
        if fin(r["perm_media"], r["perm_max"]):
            axes[1].plot([r["perm_media"], r["perm_max"]], [i, i], color=AXIS, linewidth=2)
        if fin(r["icc"]):
            axes[1].plot(r["icc"], i, "o", color=col, markersize=6, markeredgecolor=SURFACE)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([r["variante"] for r in rows], fontsize=8, color=INK)
    axes[0].set_title("Medida 1: ρ con IC 95% (raya: ρ de Versiones)", fontsize=9, loc="left", color=INK)
    axes[1].set_title("Medida 2: ICC (gris claro: permutación, de la media al máximo)", fontsize=9, loc="left", color=INK)
    for ax in axes:
        ax.axvline(0, color=AXIS, linewidth=1)
        _style(ax)
    handles = [Line2D([], [], marker="o", color=BLUE, linestyle="", markersize=6, label="A1 (lectura)"),
               Line2D([], [], marker="o", color=MUTED, linestyle="", markersize=6, label="dato y referencia")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out / "a1_familias.png", facecolor=SURFACE)
    plt.close(fig)
    return ["a1_familias.png"]


# ── block C ─────────────────────────────────────────────────────────────
def c2_counts(sample):
    """sample: tramo, name, publisher (NaN if not observed). Counts only, no names."""
    rows = []
    for t, g in list(sample.groupby("tramo", sort=True)) + [("muestra entera", sample)]:
        obs = g[g["publisher"].notna()]
        per = obs.groupby("publisher").size()
        multi = per[per >= 2]
        row = {"tramo": t, "muestra": len(g), "con_cuenta": len(obs), "sin_cuenta": len(g) - len(obs),
               "cuentas": int(per.size), "cuentas_con_2_o_mas": int(multi.size),
               "paquetes_en_esas_cuentas": int(multi.sum()), "max_paquetes_por_cuenta": int(per.max()) if len(per) else 0}
        if t == "muestra entera":
            spans = obs[obs["publisher"].isin(set(multi.index))].groupby("publisher")["tramo"].nunique()
            row["cuentas_en_mas_de_un_tramo"] = int((spans > 1).sum())
        rows.append(row)
    return rows


def block_c(root, cfg, out, run, partner):
    base = Path(root) / cfg["out_dir"]
    pdir = SR.partner_sample_dir(partner)  # data/sample_jtmetrics first, then data/strata_jtmetrics_sample
    sample = pd.read_csv(pdir / "sample.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    attempts = pd.read_csv(pdir / "attempts.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    sample, recovered = SR.recover_names(sample, attempts)
    run.check("C2: la muestra tiene todos sus nombres (los vacíos se recuperan de attempts.csv)",
              bool((sample["name"] != "").all()), f"{n_es(len(sample))} paquetes; {recovered} recuperados")
    frames = []
    for label, path in (("3c", base / "03c_npm_user" / "npm_user.parquet"),
                        ("2c", base / "g1_extension" / "2c_npm_user" / "npm_user.parquet")):
        if path.exists():
            nu = pd.read_parquet(path, columns=["name", "status", "publisher"])
            nu = nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]]
            nu["fuente"] = label
            frames.append(nu)
    acc = pd.concat(frames, ignore_index=True)
    both = acc[acc.duplicated("name", keep=False)]
    same = both.groupby("name")["publisher"].nunique().le(1).all() if len(both) else True
    run.check("C2: un paquete que está en 3c y en 2c tiene la misma cuenta en las dos", bool(same),
              f"{n_es(both['name'].nunique())} paquetes en las dos")
    acc = acc.drop_duplicates("name")
    s = sample[["tramo", "name"]].merge(acc[["name", "publisher"]], on="name", how="left")
    rows = c2_counts(s)
    pd.DataFrame(rows).to_csv(out / "c2_muestra_cuentas.csv", index=False, encoding="utf-8")
    return {"filas": rows, "fuentes": sorted({f["fuente"].iloc[0] for f in frames if len(f)}),
            "commit_companera": partner_commit(partner), "carpeta_muestra": pdir.relative_to(Path(partner)).as_posix()}


def partner_commit(partner):
    try:
        import subprocess
        return subprocess.run(["git", "-C", str(partner), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def block_c_md(res):
    rows = [[str(r["tramo"]), n_es(r["muestra"]), n_es(r["con_cuenta"]), n_es(r["sin_cuenta"]), n_es(r["cuentas"]),
             n_es(r["cuentas_con_2_o_mas"]), n_es(r["paquetes_en_esas_cuentas"]), n_es(r["max_paquetes_por_cuenta"])]
            for r in res["filas"]]
    tot = res["filas"][-1]
    return ["## C. Otras verificaciones\n",
            "**C1** está en `data/strata_relations/reporte.md`, sección 6: el ρ de la población y los dos ρ combinados "
            "dentro de los tramos, con su intervalo, al lado de la lectura L-D (y en `lecturas_dentro.csv`). No cambia "
            "ninguna lectura.\n",
            f"**C2. Cuentas en la muestra de JTMetrics** (cuentas de {' y '.join(res['fuentes'])}; muestra del commit "
            f"{(res['commit_companera'] or '?')[:7]}). Solo conteos, sin nombres.\n",
            md_table(["Tramo", "Muestra", "Con cuenta observada", "Sin cuenta", "Cuentas distintas",
                      "Cuentas con 2 o más paquetes", "Paquetes en esas cuentas", "Máximo de paquetes de una cuenta"],
                     rows),
            f"En la muestra entera, {n_es(tot['cuentas_en_mas_de_un_tramo'])} de las cuentas con 2 o más paquetes "
            "aparecen en más de un tramo.\n"]


# ── report ─────────────────────────────────────────────────────────────
def fmt_ci(ci, d=3):
    return f"[{d_es(ci[0], d)}; {d_es(ci[1], d)}]"


def block_b_md(res):
    b1 = res["B1"]
    L = ["## B. Amenazas (población principal)\n",
         f"Población principal: {n_es(res['principal'])} paquetes; subconjunto con cuentas de 2 o más: "
         f"{n_es(res['subconjunto'])} paquetes en {n_es(res['cuentas'])} cuentas.\n",
         "### B1. Más allá del perfil\n",
         "![B1](b1_perfil.png)\n",
         md_table(["Medida", "Valor"], [
             ["Paquetes (sin vacíos en el perfil)", n_es(b1["paquetes"])],
             ["R² modelo 0 (perfil y Fan-Out, en rangos)", d_es(b1["r2_perfil"])],
             ["R² modelo 1 (más la medida 1)", d_es(b1["r2_con_cuenta"])],
             ["ΔR²", d_es(b1["dr2"], 4)],
             ["ΔR² con cuentas permutadas: media / máximo", f"{d_es(b1['dr2_perm_media'], 4)} / "
                                                           f"{d_es(b1['dr2_perm_max'], 4)}"],
             ["ΔR², IC 95% por bootstrap por cuenta (dato)", fmt_ci(b1["dr2_ic"], 4)],
             ["ICC del Fan-In sin ajustar (dato)", d_es(b1["icc_crudo"])],
             ["ICC de los residuos del modelo 0", d_es(b1["icc_residual"])],
             ["Permutación: media / P99,9 / máximo", f"{d_es(b1['perm_media'])} / {d_es(b1['perm_p999'])} / "
                                                     f"{d_es(b1['perm_max'])}"]]),
         f"**Lectura B1: {b1['lectura']}.**\n",
         "### B2 a B4. Las medidas de x4 con cada amenaza\n",
         "![B2 a B4](b_robustez.png)\n"]
    rows = []
    for r in res["medidas"]:
        if "cond_i" not in r:
            rows.append([r["variante"], n_es(r["paquetes"]), n_es(r["cuentas"]), "—", "—", "—", "—", "—",
                         r.get("nota", "")])
            continue
        rows.append([r["variante"], n_es(r["paquetes"]), n_es(r["cuentas"]),
                     f"{d_es(r['rho_m1'])} {fmt_ci(r['rho_m1_ic'])}", d_es(r["rho_versiones"]),
                     fmt_ci(r["dif_versiones_ic"]), d_es(r["icc"]),
                     f"{d_es(r['perm_media'])} / {d_es(r['perm_max'])}", r.get("lectura", "")])
    L.append(md_table(["Variante", "Paquetes", "Cuentas", "ρ medida 1 [IC]", "ρ Versiones",
                       "|ρ m1| − |ρ Versiones|, IC", "ICC", "Permutación: media / máx.", "Lectura"], rows))
    b2 = next(r for r in res["medidas"] if r["variante"].startswith("B2"))
    b4 = next(r for r in res["medidas"] if r["variante"].startswith("B4:"))
    L.append(f"B2: {n_es(b2['quedan_en_0'])} paquetes quedan con Fan-In B2 = 0 y salen; "
             f"{n_es(b2['aristas_cuenta_no_observable'])} aristas no cuentan porque la cuenta del dependiente no es "
             "observable. **Que x4 no se sostenga sin el uso conjunto no prueba que el efecto sea artificial: usar "
             "varios paquetes del mismo autor también puede ser confianza en el autor. B2 es una cota "
             f"conservadora.** B4: {n_es(b4['cuentas_en_rafaga_3c'])} cuentas de 3c con algún paquete en ráfaga; "
             f"salen {n_es(b4['paquetes_principales_que_salen'])} paquetes de la población principal. B3 es "
             "descriptivo; la banda de más de 100 paquetes se informa sin interpretar.\n")
    return L


def block_a2_md(res):
    L = ["## A2. Predicción hacia adelante\n",
         f"Paquetes con al menos un paquete anterior de su cuenta en la población: {n_es(res['elegibles'])} (de "
         f"{n_es(res['principal_con_fecha'])}); años con n ≥ 4: {res['anios_usados']} de {res['anios']}. **El Fan-In de "
         "los anteriores es el de hoy, no el del momento de publicar el paquete.**\n",
         "![A2](a2_prediccion.png)\n"]
    rows = []
    for r in res["resumen"]:
        rows.append([r["ponderacion"], f"{d_es(r['rho_pred'])} {fmt_ci(r['rho_pred_ic'])}",
                     f"{d_es(r['rho_versiones'])} {fmt_ci(r['rho_versiones_ic'])}",
                     f"{d_es(r['rho_dev'])} {fmt_ci(r['rho_dev_ic'])}", fmt_ci(r["dif_versiones_ic"]),
                     fmt_ci(r["dif_dev_ic"]), r["lectura"]])
    L.append(md_table(["Ponderación", "ρ predictor [IC]", "ρ Versiones [IC]", "ρ Dependientes de desarrollo [IC]",
                       "Diferencia con Versiones, IC", "Diferencia con Dep. desarrollo, IC", "Lectura"], rows))
    L.append(f"**Lectura A2: {res['lectura']}.**\n")
    ph = res.get("post_hoc", {}).get("sin_2024")
    if ph:
        eq = next(r for r in ph["filas"] if r["ponderacion"] == "años con igual peso")
        nn = next(r for r in ph["filas"] if r["ponderacion"] == "ponderado por n − 3")
        if res["se_cumple"] and nn["dif_versiones_ic"][0] > 0 and eq["dif_versiones_ic"][0] <= 0:
            L.append("*Visto después, sin prueba:* A2 se cumple según la regla fijada; sin 2024 la ventaja sobre "
                     "Versiones es chica y, con igual peso, no queda establecida (ver \"Visto después, sin prueba\"). "
                     "No cambia la lectura.\n")
        else:
            L.append(f"*Visto después, sin prueba:* sin 2024, la diferencia con Versiones es "
                     f"{fmt_ci(nn['dif_versiones_ic'])} (n − 3) y {fmt_ci(eq['dif_versiones_ic'])} (igual peso) "
                     "(ver \"Visto después, sin prueba\"). No cambia la lectura.\n")
    sens = [[r["ponderacion"], f"{d_es(r['rho_pred_log1p'])} {fmt_ci(r['rho_pred_log1p_ic'])}",
             f"{d_es(r['rho_pred_excl'])} {fmt_ci(r['rho_pred_excl_ic'])}"] for r in res["resumen"]]
    L += ["**Sensibilidad (dato, no cambia la lectura):** el promedio de los anteriores sin los dependientes que también "
          "usan el paquete que se predice. Las dos columnas usan log(1 + ·) para compararse en la misma escala.\n",
          md_table(["Ponderación", "ρ predictor con log(1 + ·) [IC]", "ρ sin dependientes compartidos [IC]"], sens)]
    yr = [[str(r["anio"]), n_es(r["n"]), d_es(r["rho_pred"]), d_es(r["rho_versiones"]), d_es(r["rho_dev"]),
           d_es(r["rho_pred_excl"])] for r in res["por_anio"]]
    L += ["**Por año de creación del paquete predicho**\n",
          md_table(["Año", "n", "ρ predictor", "ρ Versiones", "ρ Dep. desarrollo", "ρ sin compartidos (dato)"], yr)]
    return L


def post_hoc(done):
    """Observations made after seeing the results: labelled, computed from the data, never readings."""
    notes = []
    if "A2" in done:
        yrs = [r for r in done["A2"]["por_anio"] if r["n"] >= 100 and r["rho_pred"] is not None
               and r["rho_pred_excl"] is not None]
        if yrs:
            r = max(yrs, key=lambda x: abs(x["rho_pred"] - x["rho_pred_excl"]))
            k = done["A2"]["anios_usados"]
            notes.append(f"- **A2, visto después, sin prueba:** el año en que más cambia el predictor al quitar los "
                         f"dependientes compartidos es {r['anio']} ({n_es(r['n'])} paquetes): ρ del predictor "
                         f"{d_es(r['rho_pred'])}, sin compartidos {d_es(r['rho_pred_excl'])}, Versiones "
                         f"{d_es(r['rho_versiones'])}, Dependientes de desarrollo {d_es(r['rho_dev'])}. Con los años "
                         f"pesando igual, ese año pesa 1/{k} del combinado; ponderado por n − 3 pesa más.\n")
        ph = done["A2"].get("post_hoc")
        if ph:
            rows = []
            for r in done["A2"]["resumen"]:
                rows.append([f"A2 tal como se fijó ({n_es(done['A2']['elegibles'])} paquetes)", r["ponderacion"],
                             f"{d_es(r['rho_pred'])} {fmt_ci(r['rho_pred_ic'])}",
                             f"{d_es(r['rho_versiones'])} {fmt_ci(r['rho_versiones_ic'])}", fmt_ci(r["dif_versiones_ic"])])
            for key, lab in (("sin_2024", "sin los paquetes de 2024"), ("sin_marcados", "sin los marcados por v1")):
                v = ph[key]
                for r in v["filas"]:
                    rows.append([f"{lab} ({n_es(v['elegibles'])} paquetes)", r["ponderacion"],
                                 f"{d_es(r['rho_pred'])} {fmt_ci(r['rho_pred_ic'])}",
                                 f"{d_es(r['rho_versiones'])} {fmt_ci(r['rho_versiones_ic'])}",
                                 fmt_ci(r["dif_versiones_ic"])])
            notes += ["- **A2 sin 2024 y sin los marcados por v1 (visto después, sin prueba).** Los paquetes excluidos "
                      "salen de la población por completo: no se predicen ni cuentan como anteriores. Cuando dije que "
                      "con igual peso la lectura no cambia, me refería a la ponderación de los años (con igual peso, "
                      "2024 cuenta como uno de los años), no a sacar 2024; sacar 2024 es la variante de esta tabla. "
                      "**Estas variantes no cambian ninguna lectura ni la síntesis, cualquiera sea su resultado.**\n",
                      md_table(["Población", "Ponderación", "ρ predictor [IC]", "ρ Versiones [IC]",
                                "|ρ predictor| − |ρ Versiones|, IC"], rows)]
    ph = done.get("A1", {}).get("post_hoc")
    if ph:
        who = (f"la \"{ph['etiqueta_x3']}\" de x3" if ph["etiqueta_x3"] and ph["etiqueta_x3"].startswith("cuenta")
               else f"una cuenta que {ph['etiqueta_x3'] or 'no se pudo comparar con x3 (falta su tabla interna)'}")
        nxt = (f"; la que le sigue reúne el {p_es(ph['siguiente_parte'])}" if ph["siguiente_parte"] is not None else "")
        rows = []
        for lab, r in (("A1 tal como se fijó", done["A1"]["medidas"][0]), ("A1 sin esa cuenta", ph["sin_la_cuenta"])):
            if "cond_i" not in r:
                rows.append([lab, n_es(r["paquetes"]), n_es(r["cuentas"]), "—", "—", "—", "—"])
                continue
            rows.append([lab, n_es(r["paquetes"]), n_es(r["cuentas"]), f"{d_es(r['rho_m1'])} {fmt_ci(r['rho_m1_ic'])}",
                         d_es(r["rho_versiones"]), fmt_ci(r["dif_versiones_ic"]),
                         f"{d_es(r['icc'])} ({d_es(r['perm_max'])})"])
        notes += [f"- **A1, la cuenta más grande (visto después, sin prueba).** La cuenta con más paquetes en el "
                  f"subconjunto de comparación de A1 es {who} (comparada en memoria con la tabla interna de x3; aquí "
                  f"solo va la etiqueta). Reúne {n_es(ph['paquetes'])} de los {n_es(ph['subconjunto'])} paquetes "
                  f"({p_es(ph['parte'])}), en {n_es(ph['scopes_subconjunto'])} scopes{nxt}. Dentro de ella, el promedio "
                  f"de los demás paquetes casi no varía (desviación estándar {d_es(ph['loo_de'], 4)}), así que cuántas "
                  "veces entra en cada réplica del bootstrap por cuenta mueve mucho a ρ: por eso el intervalo de A1 es "
                  "ancho. La fila sin esa cuenta usa su propio generador aleatorio. **No cambia ninguna lectura ni la "
                  "síntesis.**\n",
                  md_table(["Población", "Paquetes", "Cuentas", "ρ medida 1 [IC]", "ρ Versiones",
                            "|ρ m1| − |ρ Versiones|, IC", "ICC (máx. permutación)"], rows),
                  f"- **Esa cuenta en todo P2 (visto después, sin prueba).** Entre los paquetes de P2 con la cuenta "
                  f"observada, publica {n_es(ph['p2_paquetes'])} paquetes en {n_es(ph['p2_scopes'])} scopes y en "
                  f"{n_es(ph['p2_anios'])} años de creación distintos (de {ph['p2_anio_min']} a {ph['p2_anio_max']}). "
                  f"Por scope tiene una mediana de {d_es(ph['por_scope_mediana'], 1)} paquetes y un máximo de "
                  f"{n_es(ph['por_scope_max'])}. Solo conteos, sin nombres. **No cambia ninguna lectura ni la "
                  "síntesis.**\n"]
    return notes or ["Sin observaciones por ahora.\n"]


def write_report(out, run, state):
    L = [f"# x5: confirmación de x4 (exploratorio-confirmatorio)\n",
         f"**{LABEL_RULE}.** Lecturas: `{LECTURAS}`, huella `{state['sha'][:16]}…` ({state['sha_estado']}).\n",
         READING.split("\n", 2)[2]]
    done = state["bloques"]
    b1_ok = done.get("B", {}).get("B1", {}).get("se_cumple") if "B" in done else None
    a2_ok = done.get("A2", {}).get("se_cumple") if "A2" in done else None
    a1_ok = done.get("A1", {}).get("se_cumple") if "A1" in done else None
    L += ["# Resultados\n", "## Síntesis\n", f"**{synthesis(a2_ok, a1_ok, b1_ok)}.** Bloques corridos: "
          + (", ".join(k for k in BLOCKS if k in done) or "ninguno") + ".\n"]
    L += block_b_md(done["B"]) if "B" in done else ["## B. Amenazas\n", "Pendiente.\n"]
    L += block_a2_md(done["A2"]) if "A2" in done else ["## A2. Predicción hacia adelante\n", "Pendiente.\n"]
    L += block_c_md(done["C"]) if "C" in done else ["## C. Otras verificaciones\n", "Pendiente.\n"]
    ref = done["B"]["medidas"][0] if "B" in done else None
    L += block_a1_md(done["A1"], ref) if "A1" in done else ["## A1. Réplica en familias\n", "Pendiente.\n"]
    L += ["## A3. Réplica con descargas\n", "Pendiente: no existen los datos de descargas.\n",
          "## Visto después, sin prueba\n"] + post_hoc(done) + [
          "## Límites\n",
          "- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona.\n"
          "- Las cuentas en ráfaga y el tamaño de cuenta se miden sobre lo descargado en 3c.\n"
          "- ΔR² y las ρ miden asociación, no causa.\n"]
    L.append(run.checks_md())
    atomic_write_text(out / "reporte.md", "\n".join(L))


# ── charts ─────────────────────────────────────────────────────────────
SURFACE, INK, INK2, MUTED, GRID, AXIS, BLUE = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#2a78d6"


def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.grid(True, axis="x", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def charts_b(out, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"], "text.color": INK,
                         "axes.labelcolor": INK2})
    b1 = res["B1"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.4), dpi=150, facecolor=SURFACE)
    ax = axes[0]
    ax.barh([1, 0], [b1["r2_perfil"], b1["r2_con_cuenta"]], color=[MUTED, BLUE], height=0.5)
    for y, v in ((1, b1["r2_perfil"]), (0, b1["r2_con_cuenta"])):
        ax.annotate(d_es(v), (v, y), xytext=(4, -3), textcoords="offset points", fontsize=8, color=INK)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["Perfil y Fan-Out", "Más la medida 1"], fontsize=8, color=INK)
    ax.set_title(f"R² sobre rangos; ΔR² = {d_es(b1['dr2'], 4)} (máximo con cuentas permutadas: "
                 f"{d_es(b1['dr2_perm_max'], 4)})", fontsize=9, loc="left", color=INK)
    _style(ax)
    ax = axes[1]
    ax.plot([b1["perm_media"], b1["perm_max"]], [0, 0], color=MUTED, linewidth=2)
    ax.plot([b1["icc_residual"]], [0], "o", color=BLUE, markersize=8, markeredgecolor=SURFACE)
    ax.plot([b1["icc_crudo"]], [1], "o", color=BLUE, markersize=8, markeredgecolor=SURFACE)
    for y, v in ((0, b1["icc_residual"]), (1, b1["icc_crudo"])):
        ax.annotate(d_es(v), (v, y), xytext=(6, 4), textcoords="offset points", fontsize=8, color=INK)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(["Fan-In sin ajustar", "Residuos del perfil"], fontsize=8, color=INK)
    ax.set_ylim(-0.6, 1.6)
    ax.axvline(0, color=AXIS, linewidth=1)
    ax.set_title("ICC por cuenta (gris: permutación, de la media al máximo)", fontsize=9, loc="left", color=INK)
    _style(ax)
    fig.tight_layout()
    fig.savefig(out / "b1_perfil.png", facecolor=SURFACE)
    plt.close(fig)

    rows = [r for r in res["medidas"] if "cond_i" in r]
    fig, axes = plt.subplots(1, 2, figsize=(13, 0.5 * len(rows) + 1.6), dpi=150, facecolor=SURFACE, sharey=True)
    y = np.arange(len(rows))[::-1]
    for i, r in zip(y, rows):
        axes[0].plot(r["rho_m1_ic"], [i, i], color=BLUE, linewidth=2)
        axes[0].plot(r["rho_m1"], i, "o", color=BLUE, markersize=6, markeredgecolor=SURFACE)
        axes[0].plot(r["rho_versiones"], i, "|", color=MUTED, markersize=10, markeredgewidth=2)
        axes[1].plot([r["perm_media"], r["perm_max"]], [i, i], color=MUTED, linewidth=2)
        axes[1].plot(r["icc"], i, "o", color=BLUE, markersize=6, markeredgecolor=SURFACE)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([r["variante"] for r in rows], fontsize=8, color=INK)
    axes[0].set_title("Medida 1: ρ con IC 95% (gris: ρ de Versiones)", fontsize=9, loc="left", color=INK)
    axes[1].set_title("Medida 2: ICC (gris: permutación, de la media al máximo)", fontsize=9, loc="left", color=INK)
    for ax in axes:
        ax.axvline(0, color=AXIS, linewidth=1)
        _style(ax)
    handles = [Line2D([], [], marker="o", color=BLUE, linestyle="", markersize=6, label="observado"),
               Line2D([], [], color=MUTED, linewidth=2, label="referencia gris")]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(out / "b_robustez.png", facecolor=SURFACE)
    plt.close(fig)
    return ["b1_perfil.png", "b_robustez.png"]


def charts_a2(out, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"], "text.color": INK,
                         "axes.labelcolor": INK2})
    colors = {"pred": BLUE, "versiones": "#eb6834", "dev": "#1baf7a"}
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4), dpi=150, facecolor=SURFACE,
                             gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    yr = [r for r in res["por_anio"] if r["n"] >= 4]
    xs = [r["anio"] for r in yr]
    for k, lab in A2_VARS[:3]:
        ax.plot(xs, [r[f"rho_{k}"] for r in yr], "-o", color=colors[k], linewidth=2, markersize=4, label=lab)
    ax.axhline(0, color=AXIS, linewidth=1)
    _style(ax)
    ax.grid(True, axis="y", color=GRID, linewidth=0.6)
    ax.set_title("ρ con el Fan-In dentro de cada año de creación", fontsize=9, loc="left", color=INK)
    ax.legend(frameon=False, fontsize=8, loc="best")
    ax = axes[1]
    rows = []
    for w_i, r in enumerate(res["resumen"]):
        for k, lab in A2_VARS:
            rows.append((f"{lab.split(' (')[0]}{' (dato)' if k in ('pred_log1p', 'pred_excl') else ''}, "
                         f"{'n − 3' if w_i == 0 else 'igual peso'}", r[f"rho_{k}"], r[f"rho_{k}_ic"],
                         colors.get(k, MUTED)))
    y = np.arange(len(rows))[::-1]
    for yy, (lab, rho, ci, col) in zip(y, rows):
        ax.plot(ci, [yy, yy], color=col, linewidth=2)
        ax.plot(rho, yy, "o", color=col, markersize=5, markeredgecolor=SURFACE)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=7, color=INK)
    ax.axvline(0, color=AXIS, linewidth=1)
    _style(ax)
    ax.set_title("ρ combinado de los años, con IC 95% (gris: sensibilidades, dato)", fontsize=9, loc="left",
                 color=INK)
    fig.tight_layout()
    fig.savefig(out / "a2_prediccion.png", facecolor=SURFACE)
    plt.close(fig)
    return ["a2_prediccion.png"]


# ── main ───────────────────────────────────────────────────────────────
def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, float) and np.isnan(o):
        return None
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bloque", required=True, choices=list(BLOCKS))
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--n-boot", type=int, default=N_BOOT)
    parser.add_argument("--n-perm", type=int, default=N_PERM)
    parser.add_argument("--entrada-companera", help="checkout of the partner's version (read only), for block C")
    args = parser.parse_args()
    if args.bloque == "C" and not args.entrada_companera:
        parser.error("el bloque C necesita --entrada-companera")
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    if args.bloque != "C":            # blocks B, A2 and A1 read fanin_population
        check_fanin_population(root)
    for st in ("01_inventory", "02_signals", "03c_npm_user", "04_validation"):
        require_stage(root, cfg, st)
    m3 = read_run_metadata(Path(root) / X3_SUB)
    if m3 is None or m3.get("status") != "ok":
        raise SystemExit("x3 (x3_same_author_fanin.py) must have status ok first.")
    out = Path(root) / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    readings_sha, readings_state = freeze_readings(out)
    v6 = G.load_script(FARMS_DIR / "06_impact.py", "v1_impact")
    cuts = v6.load_cuts()
    profile_vars = [v for v, _ in cuts.PROFILE] + ["fan_out"]
    P = paths(root)
    run = Run("x5_author_confirmation", __file__, out, protocol,
              params={"exploratory_confirmatory": True, "block": args.bloque, "seed": SEED, "n_boot": args.n_boot,
                      "n_perm": args.n_perm, "readings_sha256": readings_sha},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop")})
    run.check("Las lecturas fijadas no cambiaron (huella)", True, f"{readings_sha[:16]}… ({readings_state})")
    state_f = out / "bloques.json"
    state = json.loads(state_f.read_text(encoding="utf-8")) if state_f.exists() else {"bloques": {}}
    rng = np.random.default_rng([SEED, BLOCKS.index(args.bloque)])
    if args.bloque == "B":
        res = block_b(root, cfg, out, run, rng, profile_vars, args.n_boot, args.n_perm)
        state["bloques"]["B"] = _jsonable(res)
        rows = [{k: (str(v) if isinstance(v, (list, tuple)) else v) for k, v in r.items()} for r in res["medidas"]]
        pd.DataFrame(rows).to_csv(out / "b_medidas.csv", index=False, encoding="utf-8")
        pd.DataFrame([{k: (str(v) if isinstance(v, (list, tuple)) else v) for k, v in res["B1"].items()}]).to_csv(
            out / "b1_regresion.csv", index=False, encoding="utf-8")
        figs = charts_b(out, res)
        run.check("Los gráficos del bloque B existen", all((out / f).exists() for f in figs), ", ".join(figs))
    elif args.bloque == "A2":
        res = block_a2(root, cfg, out, run, rng, args.n_boot)
        state["bloques"]["A2"] = _jsonable(res)
        figs = charts_a2(out, res)
        run.check("El gráfico del bloque A2 existe", all((out / f).exists() for f in figs), ", ".join(figs))
    elif args.bloque == "C":
        res = block_c(root, cfg, out, run, args.entrada_companera)
        state["bloques"]["C"] = _jsonable(res)
    elif args.bloque == "A1":
        res = block_a1(root, cfg, out, run, rng, args.n_boot, args.n_perm)
        state["bloques"]["A1"] = _jsonable(res)
        ref = state["bloques"]["B"]["medidas"][0] if "B" in state["bloques"] else None
        figs = charts_a1(out, state["bloques"]["A1"], ref)
        run.check("El gráfico del bloque A1 existe", all((out / f).exists() for f in figs), ", ".join(figs))
    else:
        raise SystemExit(f"El bloque {args.bloque} todavía no está implementado (se hace después de revisar B).")
    state["sha"], state["sha_estado"] = readings_sha, readings_state
    atomic_write_text(state_f, json.dumps(_jsonable(state), indent=2, ensure_ascii=False))
    run.counts.update({"block": args.bloque, "synthesis": synthesis(
        state["bloques"].get("A2", {}).get("se_cumple") if "A2" in state["bloques"] else None,
        state["bloques"].get("A1", {}).get("se_cumple") if "A1" in state["bloques"] else None,
        state["bloques"].get("B", {}).get("B1", {}).get("se_cumple") if "B" in state["bloques"] else None)})
    write_report(out, run, state)
    text = (out / "reporte.md").read_text(encoding="utf-8")
    run.check("El reporte abre con las lecturas fijadas, tal cual", READING.split("\n", 2)[2] in text)
    write_report(out, run, state)
    finish(run)


if __name__ == "__main__":
    main()
