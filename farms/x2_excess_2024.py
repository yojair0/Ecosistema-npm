#!/usr/bin/env python3
"""
x2_excess_2024.py -- EXPLORATORY, OUTSIDE PROTOCOL v1: changes no decision.

The excess of G3 packages created in 2024 that rule v1 does not explain. "G3 after the rule"
is G3 without direct or propagated marks and with fan_in_farmfree >= 1 (the population of
stage 6 "with the rule"). There, r(2024) is still well above its limit L3.

Part 1 describes G3 after the rule by creation year and compares 2024 with its two
neighbours, 2023 and 2025 (they control for the age of the package). Six indicators with a
direction that would suggest artificial packages; one is "apart" only if 2024 is more
extreme than both neighbours AND its difference with the nearest neighbour is larger than
two standard errors (difference of two proportions; for M1, a fixed-seed bootstrap of the
difference of medians in log10).

Part 2 recounts the Fan-In without the dependents that have external evidence (MAL-ID by
name, or an account in burst as defined by stage 4, with its function and inputs). It USES
THE EVIDENCE AS THE CRITERION, so it cannot be validated with that same evidence.

The readings are fixed below (READING) before running. Accounts appear in the report as
labels of this analysis; real names go only to cuentas_internas.csv (internal: do not publish).

Input : <out_dir>/02_signals/signals.parquet, 01_inventory/profile_created.parquet,
        03a_tea/tea.parquet, 03b_osv/mal.parquet, 03c_npm_user/npm_user.parquet,
        04_validation/decision.json, 05_fanin/fanin_farmfree.parquet, 06_impact/impacto.csv,
        data/pasada2, data/fanin_population
Output: <out_dir>/x2_excess_2024/reporte.md, por_anio.csv, indicadores.csv,
        evidencia_por_anio.csv, recuento.csv, recuento_resumen.csv, fanin_x2.parquet,
        cuentas_internas.csv (internal), run_metadata.json

    python farms/x2_excess_2024.py [--root PATH]
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import g1_common as G
import signals_core as sc
from common import (Run, atomic_parquet, atomic_write_text, band_index, band_labels, base_parser,
                    check_fanin_population, d_es, edges_in_a, finish, input_info, load_config, md_table, n_es, p_es,
                    paths, require_stage, resolve_root, stage_dir, verify_protocol)
from x1_s1_accounts import BIG_ACCOUNT, SAME_DAY, labels, metrics

FOCUS = 2024
NEIGHBOURS = (2023, 2025)
SEED = 20261118
N_BOOT = 2000
Z_RULE = 2.0           # "apart" needs a difference larger than two standard errors (strict)
Z_CI = 1.96            # 95% interval for the proportions
APART_MIN = 4          # of 6 indicators: "apart"
SIMILAR_MAX = 2        # of 6 indicators: "similar"
Q_MAJOR = 0.50
Q_MINOR = 0.10
TOP_DAYS = 10
TOP = 10

# key, label, kind, direction that would suggest artificial packages
INDICATORS = [("una_version", "% con una sola versión", "prop", +1),
              ("github", "% con GitHub", "prop", -1),
              ("M1", "M1, tamaño mediano de la cuenta en 3c (log10)", "median_log", +1),
              ("M2", "M2, % en cuentas con 100 o más paquetes", "prop", +1),
              ("M3", "M3, % en ráfaga del mismo día", "prop", +1),
              ("diez_dias", "% creado en los 10 días con más creaciones del año", "prop", +1)]

VARIANTS = [("principal", "MAL-ID por nombre o cuenta en ráfaga (principal)"),
            ("solo_mal", "solo MAL-ID por nombre"),
            ("solo_cuenta", "solo cuenta en ráfaga"),
            ("mal_version", "MAL-ID por versión o cuenta en ráfaga"),
            ("cota_superior", "principal + dependientes con la cuenta no observable (cota superior)"),
            ("evidencia_propia", "principal + sin los paquetes de G3 con evidencia propia")]

WARNING_2 = ("**Esta parte usa la evidencia como criterio; no se puede validar con esa misma evidencia.** Además, la "
             "cuenta en ráfaga marca por construcción cerca del 1% de su cohorte de referencia (anterior a 2024), así "
             "que el recuento se hace en todos los años y los demás años sirven de control.")

READING = """\
## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Población.** "G3 tras la regla": G3 sin marca directa ni propagada y con `fan_in_farmfree` ≥ 1, la misma de la
etapa 6 "con la regla". Ahí r(2024) sigue sobre el límite L3.

**Parte 1: ¿los no marcados de 2024 se apartan de sus vecinos?** Se compara 2024 con 2023 y 2025, que controlan la
antigüedad del paquete (x3 mostró que casi todo cambia con lo nuevo que es el paquete).
- Seis indicadores, con la dirección que sugeriría paquetes artificiales: % con una sola versión (↑); % con GitHub
  (↓); M1, tamaño mediano de la cuenta en 3c (↑); M2, % en cuentas con 100 o más paquetes (↑); M3, % en ráfaga del
  mismo día (↑); % creado en los 10 días con más creaciones del año (↑).
- Un indicador **se aparta** solo si se cumplen las dos condiciones: 2024 es más extremo que 2023 **y** que 2025
  en esa dirección, **y** la diferencia con el vecino más cercano (el de los dos cuyo valor queda más cerca del de
  2024) supera estrictamente dos errores estándar.
- **Error estándar.** En las proporciones, el de la diferencia de dos proporciones independientes,
  EE = √(p₁(1−p₁)/n₁ + p₂(1−p₂)/n₂). En M1, un bootstrap de la diferencia de medianas en log10 (se remuestrean los
  paquetes dentro de cada año; 2.000 réplicas; semilla 20261118); EE = desviación estándar de las réplicas.
- Para cada indicador se informa la diferencia de 2024 con cada vecino y su intervalo del 95% (proporciones:
  diferencia ± 1,96 EE; M1: percentiles 2,5 y 97,5 del bootstrap). El criterio de 2 EE es apenas más exigente que
  exigir que ese intervalo no contenga el 0.
- **Lectura:** 4 o más de 6 se apartan → "los no marcados de 2024 se apartan de sus vecinos en la dirección de lo
  artificial"; 2 o menos → "se parecen a sus vecinos"; 3 → "mixto".
- Fuera de la lectura, solo como descripción: el Fan-In (las granjas conocidas tienen Fan-In alto, como la red de
  Fan-In 9, y también bajo, como las cadenas, así que no tiene una dirección) y M4 (depende del tamaño del grupo, y
  2024 tiene el doble de paquetes que sus vecinos).

**Parte 2: ¿los dependientes con evidencia externa explican el exceso que queda?** Usa la evidencia como criterio.
- Evidencia externa de un dependiente: MAL-ID por nombre, o cuenta en ráfaga (definición y umbrales de la etapa 4).
  Un dependiente con la cuenta no observable no cuenta como "sin evidencia": se informa aparte y entra en la cota
  superior.
- Exceso E = n(2024) − √(n(2023)·n(2025)). E0 es el de G3 tras la regla; E1, el del recuento sin esos dependientes,
  cada uno con los n de su propio recuento. q = (E0 − E1) / E0 es la parte del exceso que desaparece.
- **Lectura** (solo la variante principal): r(2024) tras el recuento en o bajo L3 → "lo explican"; si no,
  q ≥ 50% → "explican la mayor parte"; 10% ≤ q < 50% → "explican una parte menor"; q < 10% → "no lo explican".
  10% y 50% son convenciones redondas, fijadas sin mirar los datos. Las demás variantes y la medida por paquete se
  informan como dato.
"""


# ── statistics ──────────────────────────────────────────────────────────
def prop_diff(a, b):
    """2024 minus neighbour for two independent proportions: (difference, standard error, 95% interval)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if not len(a) or not len(b):
        return np.nan, np.nan, (np.nan, np.nan)
    p1, p2 = a.mean(), b.mean()
    se = float(np.sqrt(p1 * (1 - p1) / len(a) + p2 * (1 - p2) / len(b)))
    d = float(p1 - p2)
    return d, se, (d - Z_CI * se, d + Z_CI * se)


def boot_median_diff(a, b, rng, n_boot=N_BOOT):
    """median(a) - median(b), bootstrap standard error and 95% percentile interval; packages are
    resampled within each group (a and b already in log10)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if not len(a) or not len(b):
        return np.nan, np.nan, (np.nan, np.nan)
    d = float(np.median(a) - np.median(b))
    reps = np.empty(n_boot)
    for i in range(n_boot):
        reps[i] = np.median(rng.choice(a, len(a))) - np.median(rng.choice(b, len(b)))
    lo, hi = np.percentile(reps, [2.5, 97.5])
    return d, float(reps.std(ddof=1)), (float(lo), float(hi))


def value_of(x, kind):
    x = np.asarray(x, dtype=float)
    if not len(x):
        return np.nan
    return float(np.median(x)) if kind == "median_log" else float(x.mean())


def evaluate(values, diffs, direction):
    """values: {year: value}; diffs: {neighbour: (d, se, interval)}. Returns (more extreme than both
    neighbours, nearest neighbour, difference beyond two standard errors, apart)."""
    v = values[FOCUS]
    more = all(not np.isnan(values[y]) and direction * (v - values[y]) > 0 for y in NEIGHBOURS) and not np.isnan(v)
    near = min(NEIGHBOURS, key=lambda y: (abs(v - values[y]) if not np.isnan(values[y]) else np.inf, y))
    d, se = diffs[near][0], diffs[near][1]
    beyond = bool(not np.isnan(d) and direction * d > Z_RULE * se)
    return bool(more), near, beyond, bool(more and beyond)


def reading_part1(n_apart):
    if n_apart >= APART_MIN:
        return "los no marcados de 2024 se apartan de sus vecinos en la dirección de lo artificial"
    if n_apart <= SIMILAR_MAX:
        return "los no marcados de 2024 se parecen a sus vecinos"
    return "mixto"


def excess(n_year, year=FOCUS):
    a, x, b = n_year.get(year - 1, 0), n_year.get(year, 0), n_year.get(year + 1, 0)
    return float(x - np.sqrt(a * b))


def reading_part2(r_base, r_after, q, limit):
    if limit is None or np.isnan(r_base):
        return "no evaluable"
    if r_base <= limit:
        return "sin exceso restante: no aplica"
    if r_after <= limit:
        return "lo explican"
    if q >= Q_MAJOR:
        return "explican la mayor parte"
    if q >= Q_MINOR:
        return "explican una parte menor"
    return "no lo explican"


def recount(src, dst, target, removed):
    """Fan-In of each target package counting only dependents not in `removed` (all arrays over A)."""
    keep = target[dst] & ~removed[src]
    return np.bincount(dst[keep], minlength=len(target)).astype(np.int64)


def top_days_flags(created_s, k=TOP_DAYS):
    """For each package with a creation time: whether its UTC day is among the k days with the most
    creations of the group (ties: earlier day first)."""
    day = np.floor(pd.Series(created_s, dtype=float).dropna() / 86400)
    if not len(day):
        return np.array([], dtype=bool)
    vc = day.value_counts().sort_index().sort_values(ascending=False, kind="stable")
    return day.isin(set(vc.index[:k])).to_numpy()


def indicator_arrays(sub):
    pub = sub["publisher"].notna().to_numpy()
    nv = sub["n_versions"]
    return {"una_version": (nv[nv.notna()] == 1).to_numpy(),
            "github": sub["github"].to_numpy(dtype=bool),
            "M1": np.log10(sub["account_size"].to_numpy(dtype=float)[pub]),
            "M2": (sub["account_size"].to_numpy(dtype=float)[pub] >= BIG_ACCOUNT),
            "M3": (sub["same_day"].fillna(0).to_numpy(dtype=float)[pub] >= SAME_DAY),
            "diez_dias": top_days_flags(sub["created_s"])}


# ── main ────────────────────────────────────────────────────────────────
def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    for st in ("01_inventory", "02_signals", "03a_tea", "03b_osv", "03c_npm_user", "04_validation", "05_fanin",
               "06_impact"):
        require_stage(root, cfg, st)
    base = Path(root) / cfg["out_dir"]
    out = stage_dir(root, cfg, "x2_excess_2024")
    P = paths(root)
    v4 = G.v1_validation()
    run = Run("x2_excess_2024", __file__, out, protocol,
              params={"exploratory": True, "focus": FOCUS, "neighbours": list(NEIGHBOURS), "seed": SEED,
                      "n_boot": N_BOOT, "z_rule": Z_RULE, "apart_min": APART_MIN, "similar_max": SIMILAR_MAX,
                      "q_major": Q_MAJOR, "q_minor": Q_MINOR, "top_days": TOP_DAYS},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop")})

    sig = pd.read_parquet(base / "02_signals" / "signals.parquet",
                          columns=["name", "type", "created_year", "f", "mark_direct", "mark_propagated"])
    nA = len(sig)
    names = sig["name"].to_numpy()
    g3 = (sig["type"] == "P1").to_numpy()
    marked = (sig["mark_direct"] | sig["mark_propagated"]).to_numpy()
    year = sig["created_year"].to_numpy()
    ff = pd.read_parquet(base / "05_fanin" / "fanin_farmfree.parquet", columns=["name", "fan_in_farmfree"])
    farmfree = sig[["name"]].merge(ff, on="name", how="left")["fan_in_farmfree"].fillna(0).to_numpy(np.int64)
    after = g3 & ~marked & (farmfree >= 1)                    # G3 after the rule

    # graph
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)

    # evidence: MAL-ID (by name, by version), account in burst (stage 4's function and inputs), tea.yaml
    mal = pd.read_parquet(base / "03b_osv" / "mal.parquet", columns=["name", "version_affected"])
    mal_name = sig["name"].isin(set(mal["name"])).to_numpy()
    mal_ver = sig["name"].isin(set(mal.loc[mal["version_affected"], "name"])).to_numpy()
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "group", "status", "publisher"])
    created = pd.read_parquet(base / "01_inventory" / "profile_created.parquet")
    obs = nu[(nu["status"] == "ok") & nu["publisher"].notna()].merge(created, on="name", how="left")
    obs4 = obs.merge(sig[["name", "created_year"]], on="name", how="left")
    obs4 = obs4[obs4["created_s"].notna()]
    ref_year = cfg["population"]["reference_before_year"]
    acct, acct_thr = v4.account_burst(obs4, cfg["evidence"]["npm_user"]["burst_window_hours"] * 3600, ref_year, 0.99)
    decision = json.loads((base / "04_validation" / "decision.json").read_text(encoding="utf-8"))
    run.check("Los umbrales de cuenta en ráfaga reproducen los de la etapa 4 (decision.json)",
              acct_thr == decision["account_burst_thresholds"],
              "; ".join(f"{k} {d_es(v['threshold'], 0)}" for k, v in acct_thr.items() if v["threshold"] is not None))
    a_idx = sig[["name"]].merge(acct[["name", "acct_burst"]], on="name", how="left")
    burst = a_idx["acct_burst"].fillna(False).to_numpy(dtype=bool)
    acct_obs = a_idx["acct_burst"].notna().to_numpy()
    tea = pd.read_parquet(base / "03a_tea" / "tea.parquet", columns=["name", "status", "tea_any_depth"])
    tea_any = sig["name"].isin(set(tea.loc[(tea["status"] == "ok") & tea["tea_any_depth"].fillna(False).astype(bool),
                                           "name"])).to_numpy()
    own_ev = tea_any | mal_name | burst

    # ── part 1: description by year ────────────────────────────────────
    edges_b = cfg["bands"]["edges"]
    blabs = band_labels(edges_b)
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "n_versions", "has_github"])
    size = obs["publisher"].value_counts()
    x1 = obs[["name", "publisher", "created_s"]].copy()          # x1's account size and same-day burst over all 3c
    x1["day"] = np.floor(x1["created_s"] / 86400)
    x1["account_size"] = x1["publisher"].map(size)
    x1["same_day"] = x1.groupby(["publisher", "day"])["name"].transform("size")
    pk = pd.DataFrame({"name": names[g3], "created_year": year[g3], "after": after[g3], "fan_in_farmfree": farmfree[g3]})
    pk = pk.merge(fp, on="name", how="left").merge(created, on="name", how="left")
    pk = pk.merge(x1[["name", "publisher", "account_size", "same_day"]], on="name", how="left")
    pk["github"] = pk["has_github"].fillna(0).astype(bool)
    pk["tramo"] = [blabs[b] if b >= 0 else "" for b in band_index(pk["fan_in_farmfree"], edges_b)]

    def describe(sub):
        m = metrics(sub)
        ind = indicator_arrays(sub)
        row = {"paquetes": len(sub), "fan_in_mediano": float(sub["fan_in_farmfree"].median()) if len(sub) else np.nan,
               "fan_in_1": float((sub["fan_in_farmfree"] == 1).mean()) if len(sub) else np.nan,
               "versiones_mediana": float(sub["n_versions"].median()) if len(sub) else np.nan,
               "una_version": value_of(ind["una_version"], "prop"), "github": value_of(ind["github"], "prop"),
               "con_publicador": m["con_publicador"], "M1": m["M1_tamano_mediano_cuenta_3c"],
               "M2": m["M2_cuentas_100_o_mas"], "M3": m["M3_rafaga_mismo_dia"], "M4": m["M4_top10_cuentas"],
               "diez_dias": value_of(ind["diez_dias"], "prop")}
        for lab in blabs:
            row[f"tramo_{lab}"] = float((sub["tramo"] == lab).mean()) if len(sub) else np.nan
        return row

    pa = pk[pk["after"]]
    groups = {int(y): pa[pa["created_year"] == y] for y in sorted(pa["created_year"].dropna().unique())}
    rows = [{"grupo": str(y), "anio": y, **describe(sub)} for y, sub in groups.items()]
    all_2023 = pk[pk["created_year"] == NEIGHBOURS[0]]
    rows.append({"grupo": f"{NEIGHBOURS[0]} (todos, con marcados)", "anio": NEIGHBOURS[0], **describe(all_2023)})
    by_year = pd.DataFrame(rows)
    by_year.to_csv(out / "por_anio.csv", index=False, encoding="utf-8")
    run.check("Los años de G3 tras la regla suman toda la población", int(sum(len(s) for s in groups.values()))
              == int(after.sum()), f"{n_es(int(after.sum()))} paquetes")

    # reading of part 1
    rng = np.random.default_rng(SEED)
    arrays = {y: indicator_arrays(groups[y]) if y in groups else indicator_arrays(pa.iloc[0:0])
              for y in (NEIGHBOURS[0], FOCUS, NEIGHBOURS[1])}
    ind_rows = []
    for key, label, kind, direction in INDICATORS:
        values = {y: value_of(arrays[y][key], kind) for y in arrays}
        diffs = {}
        for nb in NEIGHBOURS:
            diffs[nb] = (prop_diff(arrays[FOCUS][key], arrays[nb][key]) if kind == "prop" else
                         boot_median_diff(arrays[FOCUS][key], arrays[nb][key], rng))
        more, near, beyond, apart = evaluate(values, diffs, direction)
        r = {"indicador": key, "etiqueta": label, "direccion": "↑" if direction > 0 else "↓",
             **{f"valor_{y}": values[y] for y in values}, **{f"n_{y}": len(arrays[y][key]) for y in arrays}}
        for nb in NEIGHBOURS:
            d, se, (lo, hi) = diffs[nb]
            r.update({f"dif_{nb}": d, f"ee_{nb}": se, f"ic_bajo_{nb}": lo, f"ic_alto_{nb}": hi})
        r.update({"mas_extremo": more, "vecino_cercano": near, "supera_2ee": beyond, "se_aparta": apart})
        ind_rows.append(r)
    ind = pd.DataFrame(ind_rows)
    ind.to_csv(out / "indicadores.csv", index=False, encoding="utf-8")
    n_apart = int(ind["se_aparta"].sum())
    verdict1 = reading_part1(n_apart)

    # top accounts of G3 after the rule, 2024 (labels; real names only in the internal CSV)
    g24 = groups.get(FOCUS, pa.iloc[0:0])
    vc = g24["publisher"].dropna().value_counts()
    vc = vc.sort_index().sort_values(ascending=False, kind="stable").head(TOP)
    lab = dict(zip(vc.index, [f"cuenta {x}" for x in labels(len(vc))]))
    top_rows = []
    for pub, cnt in vc.items():
        sub = g24[g24["publisher"] == pub]
        first, last = sub["created_s"].min(), sub["created_s"].max()
        top_rows.append([lab[pub], n_es(cnt), n_es(int(size[pub])), _day(first), _day(last),
                         d_es((last - first) / 86400, 1) if pd.notna(first) else "—"])
    pd.DataFrame({"cuenta": list(lab.values()), "publisher": list(lab.keys())}).to_csv(
        out / "cuentas_internas.csv", index=False, encoding="utf-8")

    # ── part 2: dependents with external evidence ──────────────────────
    removed = {"principal": marked | mal_name | burst,
               "solo_mal": marked | mal_name,
               "solo_cuenta": marked | burst,
               "mal_version": marked | mal_ver | burst,
               "cota_superior": marked | mal_name | burst | ~acct_obs,
               "evidencia_propia": marked | mal_name | burst}
    base_count = recount(src, dst, g3, marked)
    run.check("Sin evidencia, el recuento reproduce fan_in_farmfree de la etapa 5 en todo G3",
              bool((base_count[g3] == farmfree[g3]).all()), f"{n_es(int(g3.sum()))} paquetes")
    imp = pd.read_csv(base / "06_impact" / "impacto.csv", encoding="utf-8")
    n_base = {int(y): int(c) for y, c in pd.Series(year[after]).value_counts().items()}
    stage6 = imp[(imp["tabla"] == "anio") & (imp["poblacion"] == "con_regla")]
    stage6 = {int(float(v)): int(float(c)) for v, c in zip(stage6["variable"], stage6["valor"])}
    run.check("G3 tras la regla por año coincide con la etapa 6 (con la regla)", n_base == stage6,
              f"{FOCUS}: {n_es(n_base.get(FOCUS, 0))}")
    hyp = imp[imp["tabla"] == "hipotesis"].set_index(["variable", "poblacion"])["valor"]
    L3 = float(hyp.get(("H3", "limit"), np.nan))
    Lb = float(hyp.get(("H3 (hacia atrás)", "limit"), np.nan))
    r_base = sc.ratio(n_base, FOCUS, "centered")[0]
    rb_base = sc.ratio(n_base, FOCUS, "backward")[0]
    r6 = float(hyp.get(("H3", "r_after"), np.nan))
    run.check("r(2024) de G3 tras la regla coincide con la etapa 6", bool(np.isclose(r_base, r6, atol=1e-9)),
              f"{d_es(r_base)} y {d_es(r6)}")
    E0 = excess(n_base)

    per_year, summary, pop_x = [], [], {}
    for key, label in VARIANTS:
        fx = recount(src, dst, g3, removed[key])
        pop = g3 & ~marked & (fx >= 1)
        if key == "evidencia_propia":
            pop &= ~own_ev
        pop_x[key] = (fx, pop)
        n_x = {int(y): int(c) for y, c in pd.Series(year[pop]).value_counts().items()}
        r_x = sc.ratio(n_x, FOCUS, "centered")[0]
        rb_x = sc.ratio(n_x, FOCUS, "backward")[0]
        E1 = excess(n_x)
        q = (E0 - E1) / E0 if E0 > 0 else np.nan
        verdict = reading_part2(r_base, r_x, q, None if np.isnan(L3) else L3)
        summary.append({"variante": key, "descripcion": label, "n_2023": n_x.get(NEIGHBOURS[0], 0),
                        "n_2024": n_x.get(FOCUS, 0), "n_2025": n_x.get(NEIGHBOURS[1], 0), "r_2024": r_x,
                        "r_b_2024": rb_x, "exceso": E1, "q": q, "lectura": verdict})
        for y in sorted(n_base):
            sel = after & (year == y)
            per_year.append({"variante": key, "anio": y, "n_tras_la_regla": n_base[y], "n": n_x.get(y, 0),
                             "retencion": n_x.get(y, 0) / n_base[y],
                             "cae_a_0": float((fx[sel] == 0).mean()) if sel.any() else np.nan})
    summary = pd.DataFrame(summary)
    summary.to_csv(out / "recuento_resumen.csv", index=False, encoding="utf-8")
    per_year = pd.DataFrame(per_year)
    per_year.to_csv(out / "recuento.csv", index=False, encoding="utf-8")
    principal = summary.iloc[0]
    verdict2 = principal["lectura"]

    fx, pop = pop_x["principal"]
    disc = farmfree - fx
    run.check("fan_in_farmfree = Fan-In sin evidencia + descuento, con descuento ≥ 0 (todo G3)",
              bool((disc[g3] >= 0).all() and (fx[g3] + disc[g3] == farmfree[g3]).all()))
    atomic_parquet(pd.DataFrame({"name": names[g3], "created_year": year[g3], "marcado": marked[g3],
                                 "tras_la_regla": after[g3], "fan_in_farmfree": farmfree[g3],
                                 "descuento_evidencia": disc[g3], "fan_in_sin_evidencia": fx[g3],
                                 "en_poblacion_x2": pop[g3]}),
                   out / "fanin_x2.parquet")

    # evidence among the dependents, by year of the G3 package (G3 after the rule)
    e = after[dst] & ~marked[src]
    ed = pd.DataFrame({"anio": year[dst[e]], "src": src[e], "ev": (mal_name | burst)[src[e]],
                       "unobs": ~acct_obs[src[e]], "w": 1})
    by_edge = ed.groupby("anio").agg(aristas=("w", "size"), con_evidencia=("ev", "mean"), no_observable=("unobs", "mean"))
    dist = ed.drop_duplicates(["anio", "src"]).groupby("anio").agg(dependientes=("w", "size"),
                                                                   dep_con_evidencia=("ev", "mean"))
    ev_year = by_edge.join(dist).reset_index()
    drop0 = per_year[per_year["variante"] == "principal"].set_index("anio")["cae_a_0"]
    ev_year["cae_a_0"] = ev_year["anio"].map(drop0)
    ev_year.to_csv(out / "evidencia_por_anio.csv", index=False, encoding="utf-8")

    run.counts.update({"g3": int(g3.sum()), "g3_after_rule": int(after.sum()), "n_apart": n_apart,
                       "verdict_part1": verdict1, "verdict_part2": verdict2, "E0": E0,
                       "E1": float(principal["exceso"]), "q": None if np.isnan(principal["q"]) else float(principal["q"]),
                       "r_2024_base": float(r_base), "r_2024_after": float(principal["r_2024"]),
                       "dependents_burst": int(burst.sum()), "dependents_mal_name": int(mal_name.sum())})

    # ── report ─────────────────────────────────────────────────────────
    def col(y):
        return by_year[by_year["grupo"] == str(y)].iloc[0] if (by_year["grupo"] == str(y)).any() else None
    focus_cols = [(str(y), col(y)) for y in (NEIGHBOURS[0], FOCUS, NEIGHBOURS[1])]
    focus_cols.append((f"{NEIGHBOURS[0]}, todos", by_year.iloc[-1]))
    desc_rows = []
    for k, lab_k, fmt in (("paquetes", "Paquetes", n_es), ("fan_in_mediano", "Fan-In mediano", lambda v: d_es(v, 1)),
                          ("fan_in_1", "% con Fan-In 1", p_es), ("versiones_mediana", "Versiones (mediana)",
                                                                  lambda v: d_es(v, 1)),
                          ("una_version", "% con una sola versión", p_es), ("github", "% con GitHub", p_es),
                          ("M1", "M1, tamaño mediano de la cuenta en 3c", lambda v: d_es(v, 0)),
                          ("M2", "M2, % en cuentas con 100 o más", p_es), ("M3", "M3, % en ráfaga del mismo día", p_es),
                          ("M4", "M4, % cubierto por las 10 cuentas más grandes", p_es),
                          ("diez_dias", "% en los 10 días con más creaciones", p_es)):
        desc_rows.append([lab_k] + [fmt(c[k]) if c is not None else "—" for _, c in focus_cols])
    band_rows = [[lab_b] + [p_es(c[f"tramo_{lab_b}"]) if c is not None else "—" for _, c in focus_cols]
                 for lab_b in blabs]

    def fmt_diff(r, nb):
        if r["indicador"] == "M1":
            return f"{d_es(r[f'dif_{nb}'])} [{d_es(r[f'ic_bajo_{nb}'])}; {d_es(r[f'ic_alto_{nb}'])}]"
        return (f"{d_es(r[f'dif_{nb}'] * 100, 1)} pp [{d_es(r[f'ic_bajo_{nb}'] * 100, 1)}; "
                f"{d_es(r[f'ic_alto_{nb}'] * 100, 1)}]")

    def fmt_val(r, y):
        v = r[f"valor_{y}"]
        return d_es(v) if r["indicador"] == "M1" else p_es(v)
    ind_md = [[r["etiqueta"], r["direccion"]] + [fmt_val(r, y) for y in (NEIGHBOURS[0], FOCUS, NEIGHBOURS[1])] +
              [fmt_diff(r, nb) for nb in NEIGHBOURS] +
              ["sí" if r["mas_extremo"] else "no", str(r["vecino_cercano"]), "sí" if r["supera_2ee"] else "no",
               "**sí**" if r["se_aparta"] else "no"] for _, r in ind.iterrows()]
    sum_md = [[r["descripcion"], n_es(r["n_2023"]), n_es(r["n_2024"]), n_es(r["n_2025"]), d_es(r["r_2024"]),
               d_es(r["r_b_2024"]), n_es(r["exceso"]), p_es(r["q"])] for _, r in summary.iterrows()]
    py = per_year[per_year["variante"] == "principal"]
    ret_md = [[str(int(r["anio"])), n_es(r["n_tras_la_regla"]), n_es(r["n"]), p_es(r["retencion"]), p_es(r["cae_a_0"])]
              for _, r in py.iterrows()]
    ev_md = [[str(int(r["anio"])), n_es(r["aristas"]), p_es(r["con_evidencia"]), n_es(r["dependientes"]),
              p_es(r["dep_con_evidencia"]), p_es(r["no_observable"]), p_es(r["cae_a_0"])] for _, r in ev_year.iterrows()]
    head = [y for y, _ in focus_cols]
    L = ["# x2: el exceso de 2024 que la regla no explica (exploratorio)\n",
         "**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como etiquetas "
         "propias de este análisis (no son las de x1 ni las de x3); los nombres reales están solo en "
         "`cuentas_internas.csv` (interno, no publicar).\n",
         READING,
         "## Parte 1: G3 tras la regla, 2024 frente a sus vecinos\n",
         f"G3 tras la regla: {n_es(int(after.sum()))} paquetes. La tabla por año completa está en `por_anio.csv`.\n",
         md_table(["Medida"] + head, desc_rows),
         "**Por tramo de Fan-In sin marcados** (descriptivo)\n", md_table(["Tramo"] + head, band_rows),
         "### Aplicación de la lectura de la parte 1\n",
         "Diferencias de 2024 menos cada vecino, con su intervalo del 95% (en las proporciones, en puntos "
         "porcentuales; en M1, en unidades de log10).\n",
         md_table(["Indicador", "Dirección", str(NEIGHBOURS[0]), str(FOCUS), str(NEIGHBOURS[1]),
                   f"2024 − {NEIGHBOURS[0]}", f"2024 − {NEIGHBOURS[1]}", "Más extremo que los dos", "Vecino más cercano",
                   "Supera 2 EE", "Se aparta"], ind_md),
         f"**Lectura de la parte 1: {verdict1}** ({n_apart} de {len(INDICATORS)} indicadores se apartan).\n",
         "- **M2 y M3:** los paquetes de una misma cuenta no son independientes, así que el EE binomial es "
         "**demasiado chico** y el criterio de 2 EE es más fácil de cumplir de lo que parece.\n"
         "- **10 días:** los días se eligen mirando los datos (los 10 con más creaciones), lo que sube más la "
         "proporción en los grupos chicos; el EE binomial no considera esa selección.\n"
         "- Se informan sin corregir. Una alternativa sería un bootstrap por cuenta.\n",
         f"### Las {TOP} cuentas más grandes de G3 tras la regla, {FOCUS} (etiquetas)\n",
         md_table(["Cuenta", f"Paquetes en {FOCUS}", "Paquetes de la cuenta en 3c", "Primera", "Última", "Lapso (días)"],
                  top_rows),
         "## Parte 2: dependientes con evidencia externa\n", WARNING_2 + "\n",
         f"Umbrales de cuenta en ráfaga (de la etapa 4): G3 {d_es(acct_thr['g3']['threshold'], 0)}, dependientes "
         f"{d_es(acct_thr['dependents']['threshold'], 0)} paquetes de la misma cuenta en 24 h. Paquetes de la "
         f"población A con la cuenta en ráfaga: {n_es(int(burst.sum()))}; con MAL-ID por nombre: "
         f"{n_es(int(mal_name.sum()))}.\n",
         "**Evidencia entre los dependientes no marcados de G3 tras la regla, por año del paquete de G3**\n",
         md_table(["Año", "Aristas", "Parte de las aristas con evidencia", "Dependientes distintos",
                   "Parte de ellos con evidencia", "Aristas con la cuenta no observable",
                   "Paquetes que quedan con Fan-In 0"], ev_md),
         "**Recuento sin los dependientes con evidencia**\n",
         f"Sin ese recuento (G3 tras la regla): n(2023) = {n_es(n_base.get(NEIGHBOURS[0], 0))}, n(2024) = "
         f"{n_es(n_base.get(FOCUS, 0))}, n(2025) = {n_es(n_base.get(NEIGHBOURS[1], 0))}; r(2024) = {d_es(r_base)}, "
         f"r_b(2024) = {d_es(rb_base)}; exceso E0 = {n_es(E0)}. Límites: L3 = {d_es(L3)}; hacia atrás, {d_es(Lb)}.\n",
         md_table(["Variante", "n(2023)", "n(2024)", "n(2025)", "r(2024)", "r_b(2024)", "Exceso", "q"], sum_md),
         f"**Lectura de la parte 2 (variante principal): {verdict2}.** r(2024) pasa de {d_es(r_base)} a "
         f"{d_es(principal['r_2024'])} (L3 = {d_es(L3)}); q = {p_es(principal['q'])}.\n",
         "**Retención por año, variante principal** (los demás años son el control)\n",
         md_table(["Año", "G3 tras la regla", "Sin dependientes con evidencia", "Retención",
                   "Quedan con Fan-In 0"], ret_md),
         "## Límites\n",
         "- La evidencia externa no prueba artificialidad: MAL-ID es un aviso de malware, y la cuenta en ráfaga es un "
         "patrón de publicación. Por eso la parte 2 no es un filtro, solo una medida de cuánto del exceso depende de "
         "dependientes con esa evidencia.\n"
         "- La cuenta en ráfaga y el tamaño de cuenta se miden sobre lo descargado en 3c (G3 y sus dependientes); las "
         "cuentas que publican fuera de ese conjunto quedan cortas.\n"
         "- `_npmUser` es la cuenta que publicó la versión del snapshot, no el autor del código.\n"]
    L.append(run.checks_md())
    text = "\n".join(L)
    leaked = [p for p in lab if re.search(r"(?<![\w-])" + re.escape(str(p)) + r"(?![\w-])", text)]
    run.check("reporte.md no contiene nombres reales de cuentas", not leaked, f"{len(leaked)} nombres encontrados")
    atomic_write_text(out / "reporte.md", "\n".join(L[:-1] + [run.checks_md()]))
    finish(run)


def _day(s):
    return "" if pd.isna(s) else pd.Timestamp(s, unit="s", tz="UTC").strftime("%Y-%m-%d")


if __name__ == "__main__":
    main()
