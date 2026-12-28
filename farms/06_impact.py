#!/usr/bin/env python3
"""
06_impact.py -- Stage 6: impact of the rule (protocol sections 1 and 10): Spearman
correlations of the profile with the Fan-In, cut curves, packages per band, retention
by creation year, and the H3/H4 predictions against their pre-registered limits.

Reuses spearman, curve and fit_xmin from cuts/fanin_cutoff_curve.py (imported, not
modified). Self-check: the G3 curve without the rule must reproduce g3_clean of
data/presentation/fanin_cutoff_curve/curvas.csv. The H3/H4 limits are recomputed from
the counts without the rule and must equal config.toml (and their declared ranges of
minimum counts); the limits recomputed after the rule are reported only as information.

Input : <out_dir>/05_fanin/fanin_farmfree.parquet, data/fanin_population/fanin_population.parquet,
        data/presentation/fanin_cutoff_curve/curvas.csv
Output: <out_dir>/06_impact/impacto.md, impacto.csv, curvas_con_sin.csv, g3_por_anio.png,
        run_metadata.json

    python farms/06_impact.py [--root PATH] [--expected-limits FILE.json]
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

import signals_core as sc
from common import (FARMS_DIR, Run, atomic_write_text, band_index, band_labels, base_parser, check_fanin_population,
                    d_es, finish, input_info, load_config, md_table, n_es, p_es, paths, require_stage, resolve_root,
                    stage_dir, verify_protocol)

CLASSIC = [1, 10, 100, 1000]


# origin/main 6a691f8 moved the script from cuts/ to presentation/ without changes; look there first.
CUTS_CANDIDATES = (FARMS_DIR.parent / "presentation" / "fanin_cutoff_curve.py",
                   FARMS_DIR.parent / "cuts" / "fanin_cutoff_curve.py")


def cuts_script():
    for path in CUTS_CANDIDATES:
        if path.is_file():
            return path
    raise FileNotFoundError("fanin_cutoff_curve.py no está en presentation/ ni en cuts/: "
                            + ", ".join(str(p) for p in CUTS_CANDIDATES))


def load_cuts():
    path = cuts_script()
    spec = importlib.util.spec_from_file_location("fanin_cutoff_curve", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frame(cuts, fp, fi_col, rows):
    """Same columns as populations() in cuts/fanin_cutoff_curve.py."""
    used = rows[rows[fi_col] >= 1]
    return pd.DataFrame({"fi": used[fi_col].to_numpy(), "fo": used["fan_out"].to_numpy(),
                         **{v: used[v].to_numpy() for v, _ in cuts.PROFILE}})


def limit_block(name, counts_before, counts_after, spec, kind, candidates, evaluated, expect):
    lim, at, k, rows = sc.ratio_limit(counts_before, candidates, spec["min_count"], kind)
    lim_after, at_after, k_after, _ = sc.ratio_limit(counts_after, candidates, spec["min_count"], kind)
    r_before = sc.ratio(counts_before, evaluated, kind)[0]
    r_after = sc.ratio(counts_after, evaluated, kind)[0]
    exp = expect.get("expected_limit")
    rng_exp = expect.get("expected_min_count_range")
    rng = sc.limit_range(counts_before, candidates, kind, exp, spec["min_count"]) if (exp is not None and lim) else None
    return {"name": name, "limit": lim, "at": at, "k": k, "p_exceed": 1 / (k + 1) if k else None,
            "expected_limit": exp, "limit_matches": (lim is None and exp is None) or
            (lim is not None and exp is not None and round(lim, 3) == round(exp, 3)),
            "range": rng, "expected_range": rng_exp,
            "range_matches": rng_exp is None or rng == list(rng_exp),
            "r_before": r_before, "r_after": r_after,
            "holds": None if lim is None else bool(r_after <= lim + 1e-12),
            "limit_after_rule": lim_after, "rows": rows}


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--expected-limits", help="JSON overriding the expected H3/H4 limits (tests)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    require_stage(root, cfg, "05_fanin")
    base = Path(root) / cfg["out_dir"]
    out = stage_dir(root, cfg, "06_impact")
    P = paths(root)
    decision = json.loads((base / "04_validation" / "decision.json").read_text(encoding="utf-8"))
    adopted = bool(decision["adopted"])
    run = Run("06_impact", __file__, out, protocol, params={"rule_adopted": adopted},
              inputs={"curves": input_info(P["curves"])})
    cuts = load_cuts()
    dec = cfg["decision"]
    expect = {k: dict(dec[k]) for k in ("h3", "h3_backward", "h4", "h4_low_min")}
    if args.expected_limits:
        for k, v in json.loads(Path(args.expected_limits).read_text()).items():
            expect[k].update(v)

    ff = pd.read_parquet(base / "05_fanin" / "fanin_farmfree.parquet")
    cols = ["name", "created_date", "fan_out", "fan_in_dev", "fan_out_dev", "n_versions", "n_maintainers",
            "n_keywords", "has_github"]
    fp = pd.read_parquet(P["fanin_pop"], columns=cols)
    df = ff.merge(fp, on="name")
    df["age_years"] = (pd.Timestamp(cuts.SNAPSHOT_DATE) - pd.to_datetime(df["created_date"])).dt.days / 365.25
    df["has_github"] = df["has_github"].fillna(0).astype(bool).astype(np.int8)
    marked = df["mark_direct"] | df["mark_propagated"]
    g3 = df[df["in_g3"]]
    g3_after = df[df["in_population_after"]]
    g1 = df[df["fan_in_clean"] >= 1]
    g1_after = df[(df["fan_in_clean"] >= 1) & ~marked & (df["fan_in_farmfree"] >= 1)]
    pops = {"g3_sin_regla": frame(cuts, fp, "fan_in_clean", g3),
            "g3_con_regla": frame(cuts, fp, "fan_in_farmfree", g3_after),
            "g1_sin_regla": frame(cuts, fp, "fan_in_clean", g1),
            "g1_con_regla": frame(cuts, fp, "fan_in_farmfree", g1_after)}

    curves, long_rows = {}, []
    for key, pop in pops.items():
        fit = cuts.fit_xmin(pop["fi"].to_numpy())
        t = cuts.curve(pop, "fan_in", fit[0] if fit else None)
        curves[key] = t
        for r in t.itertuples():
            for v in [v for v, _ in cuts.PROFILE] + ["fo"]:
                long_rows.append({"population": key, "cut": r.cut, "is_xmin": r.xmin, "n": r.n,
                                  "variable": v, "rho": getattr(r, v)})
    long = pd.DataFrame(long_rows)
    long.to_csv(out / "curvas_con_sin.csv", index=False, encoding="utf-8")

    # self-check against the existing curve
    if P["curves"].exists():
        ref = pd.read_csv(P["curves"])
        ref = ref[(ref["measure"] == "fan_in") & (ref["population"] == "g3_clean")]
        mine = long[long["population"] == "g3_sin_regla"]
        m = ref.merge(mine, on=["cut", "variable"], suffixes=("_ref", "_mine"))
        ok = len(m) == len(ref) == len(mine) and bool((m["n_ref"] == m["n_mine"]).all()) and \
            bool(np.allclose(m["rho_ref"], m["rho_mine"], atol=1e-9, equal_nan=True))
        run.check("La curva de G3 sin regla reproduce g3_clean de curvas.csv", ok,
                  f"{len(m)} celdas comparadas de {len(ref)}")
    else:
        run.check("La curva de G3 sin regla reproduce g3_clean de curvas.csv", False, "curvas.csv no existe")

    # bands and years
    edges = cfg["bands"]["edges"]
    rows_band = []
    for name, eds in (("configuración", edges), ("clásicos", CLASSIC)):
        labs = band_labels(eds)
        b0 = band_index(g3["fan_in_clean"], eds)
        b1 = band_index(g3_after["fan_in_farmfree"], eds)
        for b, lab in enumerate(labs):
            rows_band.append({"tramos": name, "tramo": lab, "sin_regla": int((b0 == b).sum()),
                              "con_regla": int((b1 == b).sum())})
    years = sorted(set(g3["created_year"]))
    by_year = pd.DataFrame({"anio": years,
                            "sin_regla": [int((g3["created_year"] == y).sum()) for y in years],
                            "con_regla": [int((g3_after["created_year"] == y).sum()) for y in years]})
    by_year["retencion"] = by_year["con_regla"] / by_year["sin_regla"]

    # H3 and H4
    ny0 = dict(zip(by_year["anio"], by_year["sin_regla"]))
    ny1 = dict(zip(by_year["anio"], by_year["con_regla"]))
    nf0 = g3["fan_in_clean"].value_counts().to_dict()
    nf1 = g3_after["fan_in_farmfree"].value_counts().to_dict()
    h3c = sc.h3_candidates(ny0, dec["h3"], "centered")
    hb = dict(dec["h3_backward"])
    h3b_c = [t for t in sorted(ny0) if t <= hb["last_reference_year"]]
    h4c = sc.h4_candidates(dec["h4"])
    blocks = [limit_block("H3", ny0, ny1, dec["h3"], "centered", h3c, dec["h3"]["evaluated_year"], expect["h3"]),
              limit_block("H3 (hacia atrás)", ny0, ny1, hb, "backward", h3b_c, dec["h3"]["evaluated_year"],
                          expect["h3_backward"]),
              limit_block("H4", nf0, nf1, dec["h4"], "centered", h4c, dec["h4"]["evaluated_value"], expect["h4"]),
              limit_block("H4 (mínimo 500)", nf0, nf1, {**dec["h4"], **dec["h4_low_min"]}, "centered", h4c,
                          dec["h4"]["evaluated_value"], expect["h4_low_min"])]
    for b in blocks:
        run.check(f"{b['name']}: el límite recalculado coincide con el fijado", b["limit_matches"],
                  f"recalculado {d_es(b['limit'], 4) if b['limit'] else 'no evaluable'}, fijado "
                  f"{d_es(b['expected_limit'], 3) if b['expected_limit'] is not None else 'no evaluable'}")
        if b["expected_range"] is not None:
            run.check(f"{b['name']}: el rango de mínimos declarado coincide", b["range_matches"],
                      f"recalculado {b['range']}, declarado {b['expected_range']}")

    # variants: G3 after and the evaluated ratios
    var_rows = []
    for v in cfg["sensitivity"]["variants"]:
        sel = df[f"in_pop_{v}"] & df["in_g3"]
        cy = df.loc[sel, "created_year"].value_counts().to_dict()
        cf = df.loc[sel, f"farmfree_{v}"].value_counts().to_dict()
        var_rows.append({"variante": v, "g3_despues": int(sel.sum()),
                         "r2024": sc.ratio(cy, dec["h3"]["evaluated_year"], "centered")[0],
                         "r9": sc.ratio(cf, dec["h4"]["evaluated_value"], "centered")[0]})

    # correlations (first cut = all packages)
    corr = []
    for v, label in cuts.PROFILE + [("fo", "Fan-Out")]:
        r = {"variable": label}
        for key, t in curves.items():
            r[key] = float(t[v].iloc[0]) if len(t) else np.nan
        corr.append(r)
    corr = pd.DataFrame(corr)

    impact = pd.concat([
        corr.melt(id_vars="variable", var_name="poblacion", value_name="valor").assign(tabla="correlacion"),
        pd.DataFrame(rows_band).melt(id_vars=["tramos", "tramo"], var_name="poblacion", value_name="valor")
        .assign(tabla="tramos", variable=lambda x: x["tramos"] + ": " + x["tramo"]).drop(columns=["tramos", "tramo"]),
        by_year.melt(id_vars="anio", var_name="poblacion", value_name="valor").assign(tabla="anio")
        .rename(columns={"anio": "variable"}),
        pd.DataFrame([{"tabla": "hipotesis", "variable": b["name"], "poblacion": k, "valor": b[k]}
                      for b in blocks for k in ("limit", "r_before", "r_after", "limit_after_rule")]),
        pd.DataFrame(var_rows).melt(id_vars="variante", var_name="poblacion", value_name="valor")
        .assign(tabla="sensibilidad").rename(columns={"variante": "variable"})], ignore_index=True)
    impact.to_csv(out / "impacto.csv", index=False, encoding="utf-8")
    draw_years(by_year, out / "g3_por_anio.png")
    run.counts.update({"g3_before": len(g3), "g3_after": len(g3_after),
                       **{f"{b['name']}_holds": b["holds"] for b in blocks}})
    write_report(out, corr, rows_band, by_year, blocks, var_rows, run, adopted, decision)
    finish(run)


def draw_years(by_year, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)
    x = np.arange(len(by_year))
    ax.bar(x - 0.2, by_year["sin_regla"], 0.4, label="Sin la regla", color="#9ca3af")
    ax.bar(x + 0.2, by_year["con_regla"], 0.4, label="Con la regla", color="#2563eb")
    ax.set_xticks(x)
    ax.set_xticklabels(by_year["anio"], rotation=45)
    ax.set_ylabel("Paquetes de G3")
    ax.set_title("G3 por año de creación, sin y con la regla", loc="left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def write_report(out, corr, rows_band, by_year, blocks, var_rows, run, adopted, decision):
    con = "Con la regla" if adopted else "Con los marcados excluidos (regla no adoptada)"
    L = ["# Etapa 6: impacto de la regla" + ("" if adopted else " — regla no adoptada (informativo)") + "\n"]
    if not adopted:
        lift = decision.get("lift")
        L.append("**Regla no adoptada (informativo).** D1(b) no se cumple"
                 + (f" (lift {str(round(lift, 2)).replace('.', ',')}, menor que 5)" if lift is not None else "")
                 + ", así que la regla v1 no se adopta (§10, D2). Las columnas \"con la regla\" describen qué pasaría "
                 "si se excluyeran los marcados. H3, H4 y las correlaciones se informan igual (D3).\n")
    L += ["## Predicciones (H3 y H4)\n",
         md_table(["Hipótesis", "Límite fijado", "Recalculado", "k", "P(normal lo supera)", "Sin la regla",
                   con, "¿Queda en o bajo el límite?", "Límite recalculado tras la regla (dato)"],
                  [[b["name"], d_es(b["expected_limit"], 3) if b["expected_limit"] is not None else "no evaluable",
                    d_es(b["limit"], 4) if b["limit"] else "no evaluable", b["k"],
                    p_es(b["p_exceed"]) if b["p_exceed"] else "—", d_es(b["r_before"], 3), d_es(b["r_after"], 3),
                    "no evaluable" if b["holds"] is None else ("sí" if b["holds"] else "no"),
                    d_es(b["limit_after_rule"], 3) if b["limit_after_rule"] else "—"] for b in blocks]),
         "## Correlaciones de Spearman con el Fan-In (todos los paquetes de cada población)\n",
         md_table(["Variable", "G3 sin regla", "G3 " + ("con regla" if adopted else "sin marcados (no adoptada)"),
                   "Diferencia", "G1 sin regla", "G1 " + ("con regla" if adopted else "sin marcados (no adoptada)")],
                  [[r["variable"], d_es(r["g3_sin_regla"]), d_es(r["g3_con_regla"]),
                    d_es(r["g3_con_regla"] - r["g3_sin_regla"]), d_es(r["g1_sin_regla"]), d_es(r["g1_con_regla"])]
                   for _, r in corr.iterrows()]),
         "La curva de cortes completa, con y sin la regla, está en `curvas_con_sin.csv`.\n",
         "## Paquetes por tramo de Fan-In (G3)\n",
         md_table(["Tramos", "Tramo", "Sin la regla", "Con la regla"],
                  [[r["tramos"], r["tramo"], n_es(r["sin_regla"]), n_es(r["con_regla"])] for r in rows_band]),
         "## Retención por año de creación (G3)\n",
         md_table(["Año", "Sin la regla", "Con la regla", "Retención"],
                  [[int(r["anio"]), n_es(r["sin_regla"]), n_es(r["con_regla"]), p_es(r["retencion"])]
                   for _, r in by_year.iterrows()]),
         "## Sensibilidades\n",
         md_table(["Variante", "G3 con la variante", "r(2024)", "r(9)"],
                  [[r["variante"], n_es(r["g3_despues"]), d_es(r["r2024"]), d_es(r["r9"])] for r in var_rows]),
         "Un filtro se justifica con evidencia de artificialidad (etapa 4), nunca porque mejore una correlación.\n",
         run.checks_md()]
    atomic_write_text(out / "impacto.md", "\n".join(L))


if __name__ == "__main__":
    main()
