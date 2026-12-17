#!/usr/bin/env python3
"""
05_fanin_recount.py -- Stage 5: Fan-In recounted without the dependents marked as farm,
with the logic of check_fanin_clean.py (protocol section 7).

fan_in_clean = fan_in_farmfree + discount_direct + discount_propagated, where the
discounts count the dependents with a direct mark and with a propagated mark only.
The population after the rule is G3 clean without marked packages and with
fan_in_farmfree >= 1; every excluded package gets its reason and band, for the
sampling team. If no level passed §6 bis (D1a), the rule is not applied (D2).

Input : data/pasada2/*.jsonl, data/07_inclusion_packages/inclusion_flags.parquet,
        data/fanin_population, data/exploration/fanin_clean/fanin_clean.parquet,
        <out_dir>/02_signals/signals.parquet, <out_dir>/04_validation/decision.json
Output: <out_dir>/05_fanin/fanin_farmfree.parquet, excluidos.csv, resumen.csv, reporte.md,
        run_metadata.json

    python farms/05_fanin_recount.py [--root PATH]
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from common import (Run, atomic_parquet, atomic_write_text, band_index, band_labels, base_parser,
                    check_fanin_population, edges_in_a, finish, input_info, load_config, md_table, n_es, p_es, paths,
                    population_a, require_stage, resolve_root, stage_dir, verify_protocol)


def signal_label(r):
    """Which signals marked a package: e.g. 'S1 (una señal)', 'S2+S3 (dos señales)', 'E1 (propagación)'."""
    parts = []
    if r.path in ("una_señal", "ambos"):
        parts.append("+".join(f"S{i}" for i in range(1, 6) if getattr(r, f"over_single_s{i}")) + " (una señal)")
    if r.path in ("dos_señales", "ambos"):
        parts.append("+".join(f"S{i}" for i in range(1, 6) if getattr(r, f"over_pair_s{i}")) + " (dos señales)")
    if not parts and r.mark_propagated:
        parts.append("E1 (propagación)")
    return "; ".join(parts)


def recount(n, src, dst, direct, prop):
    clean = np.bincount(dst, minlength=n).astype(np.int64)
    d = np.bincount(dst, weights=direct[src].astype(np.int64), minlength=n).astype(np.int64)
    p = np.bincount(dst, weights=(prop[src] & ~direct[src]).astype(np.int64), minlength=n).astype(np.int64)
    return clean, d, p, clean - d - p


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    require_stage(root, cfg, "02_signals")
    require_stage(root, cfg, "04_validation")
    base = Path(root) / cfg["out_dir"]
    out = stage_dir(root, cfg, "05_fanin")
    P = paths(root)
    decision = json.loads((base / "04_validation" / "decision.json").read_text(encoding="utf-8"))
    applied = decision["d1a"]
    run = Run("05_fanin", __file__, out, protocol,
              params={"rule_applied": applied, "rule_adopted": decision["adopted"]},
              inputs={k: input_info(P[k]) for k in ("pass2", "flags", "fanin_pop", "fanin_clean")})

    a = population_a(root)
    names = a["name"].to_numpy()
    index = {nm: i for i, nm in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    sig = pd.read_parquet(base / "02_signals" / "signals.parquet")
    run.check("signals.parquet tiene el mismo orden que A", np.array_equal(sig["name"].to_numpy(), names))
    zeros = np.zeros(len(a), dtype=bool)
    variants = {"principal": ("mark_direct", "mark_propagated")}
    variants.update({v: (f"{v}_direct", f"{v}_prop") for v in cfg["sensitivity"]["variants"]})
    results = {}
    for v, (cd, cp) in variants.items():
        direct = sig[cd].to_numpy() if applied else zeros
        prop = sig[cp].to_numpy() if applied else zeros
        results[v] = (direct, prop) + recount(len(a), src, dst, direct, prop)

    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in", "fan_in_clean"])
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "scope_size", "created_year"])
    base_df = fp.merge(fc, on="name").merge(pd.DataFrame({"name": names, "i": np.arange(len(a))}), on="name")
    i = base_df["i"].to_numpy()
    clean0, d0, p0, ff0 = recount(len(a), src, dst, zeros, zeros)
    run.check("El recuento sin marcas reproduce fan_in_clean", np.array_equal(clean0[i], base_df["fan_in_clean"]),
              f"{n_es((clean0[i] != base_df['fan_in_clean']).sum())} distintos")
    run.check("Sin marcas, fan_in_farmfree = fan_in_clean", np.array_equal(ff0, clean0))

    direct, prop, clean, disc_d, disc_p, ff = results["principal"]
    df = base_df.drop(columns="i").copy()
    df["fan_in_farmfree"] = ff[i]
    df["discount_direct"] = disc_d[i]
    df["discount_propagated"] = disc_p[i]
    df["mark_direct"] = direct[i]
    df["mark_propagated"] = prop[i] & ~direct[i]
    df["in_g3"] = (df["scope_size"] < 2) & (df["fan_in_clean"] >= 1)
    df["regla_adoptada"] = bool(decision["adopted"])
    marked = df["mark_direct"] | df["mark_propagated"]
    df["in_population_after"] = df["in_g3"] & ~marked & (df["fan_in_farmfree"] >= 1)
    df["reason"] = np.where(~df["in_g3"] | df["in_population_after"], "",
                            np.where(df["mark_direct"], "marca_directa",
                                     np.where(df["mark_propagated"], "marca_propagada", "fan_in_cae_a_0")))
    for v, (dv, pv, _, _, _, ffv) in results.items():
        if v == "principal":
            continue
        df[f"farmfree_{v}"] = ffv[i]
        df[f"in_pop_{v}"] = df["in_g3"] & ~(dv[i] | pv[i]) & (ffv[i] >= 1)
    run.check("fan_in_clean = farmfree + descuento directo + descuento propagado",
              bool((df["fan_in_clean"] == df["fan_in_farmfree"] + df["discount_direct"] + df["discount_propagated"]).all()))
    run.check("fan_in_farmfree ≤ fan_in_clean", bool((df["fan_in_farmfree"] <= df["fan_in_clean"]).all()))
    df = df.sort_values("name").reset_index(drop=True)
    atomic_parquet(df, out / "fanin_farmfree.parquet")

    edges = cfg["bands"]["edges"]
    labels = band_labels(edges)
    exc = df[df["reason"] != ""].copy()
    exc["tramo"] = [labels[b] for b in band_index(exc["fan_in_clean"], edges)]
    exc[["name", "tramo", "reason", "created_year", "fan_in_clean", "fan_in_farmfree", "regla_adoptada"]].rename(
        columns={"reason": "motivo"}).to_csv(out / "excluidos.csv", index=False, encoding="utf-8")
    # Marked G3 packages with the signal that marked them: for sensitivity analyses only.
    sg = sig.set_index("name").loc[df.loc[df["in_g3"] & (df["mark_direct"] | df["mark_propagated"]), "name"]]
    sens = pd.DataFrame({"name": sg.index, "tramo": [labels[b] for b in band_index(sg["f"], edges)],
                         "anio": sg["created_year"].to_numpy(), "senal": [
                             signal_label(r) for r in sg.itertuples()],
                         "uso": "no excluir: solo para análisis de sensibilidad"})
    sens.sort_values("name").to_csv(out / "marcados_para_sensibilidad.csv", index=False, encoding="utf-8")
    run.counts["g3_marked_for_sensitivity_file"] = len(sens)

    g3 = df[df["in_g3"]]
    summ = []
    for v in variants:
        col = "in_population_after" if v == "principal" else f"in_pop_{v}"
        summ.append({"variante": v, "g3_antes": len(g3), "g3_despues": int(g3[col].sum()),
                     "excluidos": int(len(g3) - g3[col].sum())})
    pd.DataFrame(summ).to_csv(out / "resumen.csv", index=False, encoding="utf-8")
    run.counts.update({"g3_before": len(g3), "g3_after": int(g3["in_population_after"].sum()),
                       **{f"excluded_{k}": int(v) for k, v in exc["reason"].value_counts().items()},
                       "discount_direct_total_g3": int(g3["discount_direct"].sum()),
                       "discount_propagated_total_g3": int(g3["discount_propagated"].sum())})
    write_report(out, applied, decision, g3, exc, summ, labels, edges, run)
    finish(run)


def write_report(out, applied, decision, g3, exc, summ, labels, edges, run):
    adopted = decision["adopted"]
    L = ["# Etapa 5: Fan-In sin las granjas" + ("" if adopted else " — regla no adoptada (informativo)") + "\n"]
    if not applied:
        L.append("**Ningún nivel cumplió §6 bis: la regla no se aplica (D2).** El Fan-In queda igual que el limpio.\n")
    elif not adopted:
        L.append(f"**Regla no adoptada (informativo).** D1(b) no se cumple: el lift es "
                 f"{str(round(decision['lift'], 2)).replace('.', ',') if decision['lift'] is not None else '—'}, "
                 "menor que 5 (§10, D2). Las cifras con la regla describen qué pasaría si se aplicara. "
                 "**La lista de excluidos no debe usarse para reemplazar paquetes en la muestra.**\n")
    L.append(md_table(["Medida", "Valor"], [
        ["G3 limpio", n_es(len(g3))], ["Población tras la regla", n_es(g3["in_population_after"].sum())],
        ["Excluidos por marca directa", n_es((exc["reason"] == "marca_directa").sum())],
        ["Excluidos por marca propagada", n_es((exc["reason"] == "marca_propagada").sum())],
        ["Excluidos porque su Fan-In cae a 0", n_es((exc["reason"] == "fan_in_cae_a_0").sum())],
        ["Fan-In descontado por marcas directas (suma en G3)", n_es(g3["discount_direct"].sum())],
        ["Fan-In descontado por propagación (suma en G3)", n_es(g3["discount_propagated"].sum())],
        ["Fan-In limpio total en G3", n_es(g3["fan_in_clean"].sum())]]))
    band = band_index(g3["fan_in_clean"], edges)
    rows = []
    for b, lab in enumerate(labels):
        sel = band == b
        rows.append([lab, n_es(sel.sum()), n_es((sel & g3["in_population_after"].to_numpy()).sum()),
                     n_es(g3.loc[sel, "discount_direct"].sum()), n_es(g3.loc[sel, "discount_propagated"].sum())])
    L += ["## Por tramo de Fan-In limpio\n",
          md_table(["Tramo", "G3", "Quedan", "Descuento directo", "Descuento propagado"], rows),
          "## Sensibilidades\n",
          md_table(["Variante", "G3 antes", "G3 después", "Excluidos"],
                   [[s["variante"], n_es(s["g3_antes"]), n_es(s["g3_despues"]), n_es(s["excluidos"])] for s in summ]),
          "`marcados_para_sensibilidad.csv` lista los marcados de G3 con su tramo, año y la señal que los marcó. "
          "**No excluir: solo para análisis de sensibilidad.**\n",
          ("La lista de excluidos, con su tramo y motivo, está en `excluidos.csv`: cada uno se reemplaza en la "
           "muestra por otro del mismo tramo, con el método de selección que use ese tramo.\n" if adopted else
           "La lista de excluidos está en `excluidos.csv` solo como información (columna `regla_adoptada` = "
           "False): no se aplica a la muestra.\n"), run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))


if __name__ == "__main__":
    main()
