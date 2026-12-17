#!/usr/bin/env python3
"""
02_signals.py -- Stage 2: structure signals S1-S5 for every package of A, thresholds
from the reference cohorts, direct and propagated marks, acceptance ladder and the
sensitivity variants (protocol sections 3 to 6 bis and 10).

Writes the thresholds once to farms/thresholds.toml; a rerun with the same data
must reproduce them byte for byte, otherwise the stage refuses to overwrite them.

Input : data/07_inclusion_packages/inclusion_flags.parquet, data/pasada2/*.jsonl,
        data/exploration/fanin_clean/fanin_clean.parquet,
        <out_dir>/01_inventory/profile_created.parquet
Output: <out_dir>/02_signals/signals.parquet, señales.csv, aceptacion.csv, señales.md,
        run_metadata.json; farms/thresholds.toml

    python farms/02_signals.py [--root PATH] [--thresholds-out FILE]
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import signals_core as sc
from common import (FARMS_DIR, Run, atomic_parquet, atomic_write_text, band_labels, base_parser,
                    edges_in_a, finish, input_info, load_config, md_table, n_es, p_es, d_es, paths,
                    population_a, require_stage, resolve_root, stage_dir, verify_protocol)

EXIT_THRESHOLDS_CHANGED = 3


def toml_value(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "nan"
    if isinstance(v, bool) or isinstance(v, np.bool_):
        return "true" if v else "false"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        return repr(float(v))
    return '"' + str(v).replace('"', '\\"') + '"'


def thresholds_toml(protocol, chosen, levels):
    L = ["# Thresholds of protocol v1, computed by farms/02_signals.py from the reference cohorts.",
         "# Written once; a rerun must reproduce this file exactly.",
         f"protocol_sha256 = {toml_value(protocol['protocol_sha256'])}",
         f"config_sha256 = {toml_value(protocol['config_sha256'])}",
         f"chosen_level = {toml_value(-1 if chosen is None else chosen)}",
         f"rule_accepted = {toml_value(chosen is not None)}", ""]
    for lv in levels:
        mk = lv["marks"]
        L += ["[[level]]", f"level = {lv['level']}", f"p_pair = {toml_value(lv['p_pair'])}",
              f"p_single = {toml_value(lv['p_single'])}", f"p_e1 = {toml_value(lv['p_e1'])}",
              f"accepted = {toml_value(lv['accepted'])}",
              f"e1_threshold = {toml_value(mk['e1_info']['threshold'])}",
              f"e1_off = {toml_value(mk['e1_info']['off'])}",
              f"e1_n_ref = {toml_value(mk['e1_info']['n_ref'])}"]
        for t, r in lv["rates"].items():
            L.append(f"rate_{t} = {toml_value(r['rate'])}")
            L.append(f"marked_{t} = {toml_value(r['marked'])}")
            L.append(f"n_ref_{t} = {toml_value(r['n_ref'])}")
        L.append("")
    for lv in levels:
        for r in lv["marks"]["rows"]:
            L += ["[[threshold]]", f"level = {lv['level']}", f"path = {toml_value(r['path'])}",
                  f"type = {toml_value(r['type'])}", f"signal = {toml_value(r['signal'])}",
                  f"band = {toml_value(r['band'])}", f"p = {toml_value(r['p'])}",
                  f"n_ref = {toml_value(r['n_ref'])}", f"merged = [{r['merged_lo']}, {r['merged_hi']}]",
                  f"threshold = {toml_value(r['threshold'])}", f"off = {toml_value(r['off'])}", ""]
    return "\n".join(L)


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--thresholds-out", help="where to write thresholds.toml (tests)")
    parser.add_argument("--recalibrate", action="store_true",
                        help="overwrite a different thresholds.toml (only for a protocol v2)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    require_stage(root, cfg, "01_inventory")
    out = stage_dir(root, cfg, "02_signals")
    P = paths(root)
    thr_path = Path(args.thresholds_out) if args.thresholds_out else FARMS_DIR / "thresholds.toml"
    run = Run("02_signals", __file__, out, protocol,
              params={"thresholds_out": str(thr_path)},
              inputs={"flags": input_info(P["flags"]), "pass2": input_info(P["pass2"]),
                      "fanin_clean": input_info(P["fanin_clean"]),
                      "profile_created": input_info(Path(root) / cfg["out_dir"] / "01_inventory" /
                                                    "profile_created.parquet")})

    a = population_a(root)
    names = a["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    created = pd.read_parquet(Path(root) / cfg["out_dir"] / "01_inventory" / "profile_created.parquet")
    created_s = a[["name"]].merge(created, on="name", how="left")["created_s"].to_numpy(dtype=float)
    src, dst, info = edges_in_a(root, index)
    g = sc.Graph(len(a), src, dst)
    run.counts.update({"A": len(a), "edges_with_multiplicity": g.n_edges_multi, "edges": g.n_edges,
                       "repeated_edges": g.n_edges_multi - g.n_edges, **info})

    # self-check: in-degree with multiplicity = fan_in_clean
    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in_clean"])
    fc_full = a[["name"]].merge(fc, on="name", how="left")["fan_in_clean"].fillna(0).astype(np.int64).to_numpy()
    diff = int((g.indeg_multi != fc_full).sum())
    run.check("Grado de entrada = fan_in_clean en todo A", diff == 0, f"{n_es(diff)} distintos")
    # self-check: reading the shards in reverse order gives the same graph
    import common
    shards = common.pass2_shards(root)
    orig = common.pass2_shards
    common.pass2_shards = lambda r: list(reversed(shards))
    try:
        src_r, dst_r, _ = edges_in_a(root, index)
    finally:
        common.pass2_shards = orig
    g_r = sc.Graph(len(a), src_r, dst_r)
    same = (g_r.out != g.out).nnz == 0 and np.array_equal(g_r.indeg_multi, g.indeg_multi)
    run.check("Leer los shards en orden inverso da el mismo grafo", same)
    del g_r, src_r, dst_r

    f = g.indeg_multi
    df, sinfo = sc.compute_signals(g, f, created_s, a["scope_size"].to_numpy(),
                                   a["created_year"].to_numpy(), cfg["signals"]["s3_burst_dependents"]
                                   ["window_hours"] * 3600)
    run.counts.update(sinfo)
    chosen, levels = sc.choose_level(g, df, cfg)
    main_level = levels[chosen] if chosen is not None else levels[-1]
    mk = main_level["marks"]
    variants = sc.variant_marks(g, df, cfg, chosen)

    # self-check: every threshold leaves at most 1 - p of its reference above it
    bad = [r for lv in levels for r in lv["marks"]["rows"]
           if not r["off"] and not np.isnan(r["ref_share_above"]) and r["ref_share_above"] > (1 - r["p"]) + 1e-9]
    run.check("Cada umbral deja a lo más 1 − p de su referencia por encima", not bad, f"{len(bad)} umbrales fallan")

    # thresholds.toml: written once
    text = thresholds_toml(protocol, chosen, levels)
    if thr_path.exists() and thr_path.read_text(encoding="utf-8") != text and not args.recalibrate:
        print(f"ERROR: {thr_path} exists and differs from the recomputed thresholds; refusing to overwrite.",
              file=sys.stderr)
        sys.exit(EXIT_THRESHOLDS_CHANGED)
    atomic_write_text(thr_path, text)

    # outputs
    edges = cfg["bands"]["edges"]
    band = sc.band_index(f, edges)
    sig = pd.DataFrame({"name": names, "type": df["type"], "is_d": df["is_d"], "f": f, "band": band,
                        "scope_size": df["scope_size"], "created_year": df["created_year"],
                        "outdeg": df["outdeg"], "s1": df["s1"], "scc_id": df["scc_id"], "s2": df["s2"],
                        "s2_key": df["s2_key"], "s3": df["s3"], "s4": df["s4"], "s5": df["s5"],
                        "thread_id": df["thread_id"], "e1_share": mk["e1"], "e1_m": mk["m"]})
    for s in sc.SIGNALS:
        sig[f"over_pair_{s}"] = mk["over_pair"][s]
        sig[f"over_single_{s}"] = mk["over_single"][s]
    sig["n_over_pair"] = mk["n_pair"]
    sig["n_active_signals"] = mk["n_active"]
    sig["path"] = mk["path"]
    sig["mark_direct"] = mk["direct"]
    sig["mark_propagated"] = mk["prop"]
    sig["dependents_marked_share"] = sc.dependents_marked_share(g, mk["direct"] | mk["prop"])
    for v, vm in variants.items():
        sig[f"{v}_direct"] = vm["direct"]
        sig[f"{v}_prop"] = vm["prop"]
    sig["s2_key"] = sig["s2_key"].astype("string")
    atomic_parquet(sig, out / "signals.parquet")

    rows = [dict(r, level=lv["level"]) for lv in levels for r in lv["marks"]["rows"]]
    pd.DataFrame(rows).to_csv(out / "señales.csv", index=False, encoding="utf-8")
    acc = [{"level": lv["level"], "type": t, "n_ref": r["n_ref"], "marked": r["marked"], "rate": r["rate"],
            "accepted_level": lv["accepted"]} for lv in levels for t, r in lv["rates"].items()]
    pd.DataFrame(acc).to_csv(out / "aceptacion.csv", index=False, encoding="utf-8")

    marked = mk["direct"] | mk["prop"]
    ygroup = np.where(df["created_year"] < 2024, "antes de 2024",
                      np.where(df["created_year"] == 2024, "2024", "2025–26"))
    run.counts.update({"chosen_level": -1 if chosen is None else chosen,
                       "marked_direct": int(mk["direct"].sum()), "marked_propagated": int(mk["prop"].sum()),
                       "marked_direct_g3": int((mk["direct"] & (df["type"] == "P1")).sum()),
                       **{f"variant_{v}_marked": int((vm["direct"] | vm["prop"]).sum())
                          for v, vm in variants.items()}})
    write_report(out, protocol, cfg, chosen, levels, mk, variants, df, ygroup, marked, run, edges)
    finish(run)


def write_report(out, protocol, cfg, chosen, levels, mk, variants, df, ygroup, marked, run, edges):
    labels = band_labels(edges)
    L = ["# Etapa 2: señales, umbrales y marcas\n",
         f"Protocolo `{protocol['protocol_sha256'][:12]}…`. Los umbrales quedaron en `thresholds.toml`.\n",
         "## Criterio de aceptación (§6 bis)\n",
         md_table(["Nivel", "Percentiles (dos señales / una / E1)", "P1", "P2", "D", "Cumple"],
                  [[lv["level"], f"{d_es(lv['p_pair']*100, 2)} / {d_es(lv['p_single']*100, 2)} / "
                    f"{d_es(lv['p_e1']*100, 2)}"]
                   + [f"{p_es(lv['rates'][t]['rate'], 2)} ({n_es(lv['rates'][t]['marked'])} de "
                      f"{n_es(lv['rates'][t]['n_ref'])})" for t in ("P1", "P2", "D")]
                   + ["sí" if lv["accepted"] else "no"] for lv in levels]),
         ("Nivel elegido: **" + str(chosen) + "**.\n") if chosen is not None else
         "**Ningún nivel cumple: la regla no se acepta (D2).** Las marcas de abajo son del nivel 2, solo como "
         "información.\n",
         "Cada tasa es un límite superior del error: la referencia puede contener spam anterior a 2024.\n",
         "## Umbrales del nivel elegido\n"]
    lv = levels[chosen] if chosen is not None else levels[-1]
    rows = []
    for r in lv["marks"]["rows"]:
        if r["type"] not in ("P1", "P2"):
            continue
        band = "todos" if r["band"] == -1 else labels[r["band"]]
        merged = "" if r["band"] == -1 or (r["merged_lo"] == r["band"] == r["merged_hi"]) else \
            f"{labels[r['merged_lo']]} a {labels[r['merged_hi']]}"
        rows.append([r["path"], r["type"], r["signal"].upper(), band, n_es(r["n_ref"]), merged,
                     "apagada" if r["off"] else d_es(r["threshold"], 3)])
    L.append(md_table(["Camino", "Tipo", "Señal", "Tramo", "Referencia", "Unido con", "Umbral"], rows))
    e1 = mk["e1_info"]
    L.append(f"E1: umbral {('apagado' if e1['off'] else d_es(e1['threshold'], 3))}, referencia "
             f"{n_es(e1['n_ref'])} dependientes de G3 anteriores a 2024.\n")
    L.append("## Marcados por tipo y grupo de año\n")
    rows = []
    for typ, m in (("P1 (G3)", df["type"] == "P1"), ("P2", df["type"] == "P2"), ("D", df["is_d"])):
        for yg in ("antes de 2024", "2024", "2025–26"):
            sel = m.to_numpy() & (ygroup == yg)
            rows.append([typ, yg, n_es(sel.sum()), n_es((mk["direct"] & sel).sum()),
                         n_es((mk["prop"] & sel).sum()), p_es((marked & sel).sum() / sel.sum() if sel.sum() else np.nan, 2)])
    L.append(md_table(["Tipo", "Creados", "Paquetes", "Marca directa", "Marca propagada", "Marcados"], rows))
    path_counts = pd.Series(mk["path"][mk["direct"]]).value_counts()
    L.append("Marca directa por camino: " + ", ".join(f"{k}: {n_es(v)}" for k, v in path_counts.items()) + ".\n")
    L.append("## Sensibilidades (§10)\n")
    L.append(md_table(["Variante", "Marca directa", "Marca propagada", "G3 marcados"],
                      [[v, n_es(vm["direct"].sum()), n_es(vm["prop"].sum()),
                        n_es(((vm["direct"] | vm["prop"]) & (df["type"] == "P1").to_numpy()).sum())]
                       for v, vm in variants.items()]))
    L.append(f"Dependientes sin fecha de creación, fuera de S3: {n_es(run.counts.get('s3_dependents_without_created'))}.\n")
    L.append(run.checks_md())
    atomic_write_text(out / "señales.md", "\n".join(L))


if __name__ == "__main__":
    main()
