#!/usr/bin/env python3
"""
04_validation.py -- Stage 4: validation of every signal and of the rule against the
independent evidence (tea.yaml, MAL-ID, account in burst), over the whole population
(protocol sections 8 to 10). Lists every disagreement with its type and evaluates the
decision rule D1 (with lift 5, and 3 and 10 as sensitivity).

Account in burst: for each package with a known publisher, the number of packages of
the same account, inside the downloaded set, created in the 24-hour window centred on
the package (t - 12 h, t + 12 h). Threshold: strict P99 of that count in the reference
cohort of its group (G3 or dependents) created before 2024.

Input : <out_dir>/02_signals/signals.parquet, aceptacion.csv;
        03a_tea/tea.parquet (complete), 03b_osv/mal.parquet, 03c_npm_user/npm_user.parquet
        (complete or partial); 01_inventory/profile_created.parquet
Output: <out_dir>/04_validation/validacion.md, validacion.csv, desacuerdos.csv,
        desacuerdos.parquet, decision.json, run_metadata.json

    python farms/04_validation.py [--root PATH]
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import signals_core as sc
from common import (Run, atomic_parquet, atomic_write_text, base_parser, finish, load_config, md_table,
                    n_es, p_es, d_es, require_stage, resolve_root, stage_dir, verify_protocol)

YEAR_GROUPS = ("antes de 2024", "2024", "2025–26")


def year_group(y):
    return np.where(y < 2024, YEAR_GROUPS[0], np.where(y == 2024, YEAR_GROUPS[1], YEAR_GROUPS[2]))


def account_burst(df, window_s, ref_year, p):
    """Centred 24 h same-account count, and whether it exceeds the strict P99 of its group's
    reference. df has name, group, publisher, created_s, created_year (only observable rows)."""
    df = df.sort_values(["publisher", "created_s"]).reset_index(drop=True)
    pub_code = pd.factorize(df["publisher"])[0].astype(np.int64)
    t = df["created_s"].to_numpy().astype(np.int64)
    key = pub_code * 10_000_000_000 + t
    half = window_s // 2
    lo = np.searchsorted(key, key - half, side="left")
    hi = np.searchsorted(key, key + half, side="right")
    df["acct_count"] = hi - lo
    df["acct_burst"] = False
    thresholds = {}
    for group in ("g3", "dependents"):
        sel = df["group"] == group
        ref = sel & (df["created_year"] < ref_year)
        v = sc.threshold_value(df.loc[ref, "acct_count"].to_numpy(), p)
        thresholds[group] = {"threshold": v, "n_ref": int(ref.sum())}
        if v is not None:
            df.loc[sel, "acct_burst"] = df.loc[sel, "acct_count"] > v
    return df, thresholds


def crosstab(frame, measures, evidences):
    rows = []
    for mname, mcol in measures:
        for ename, ecol, ocol in evidences:
            for typ, tmask in (("P1", frame["type"] == "P1"), ("P2", frame["type"] == "P2"),
                               ("D", frame["is_d"])):
                for yg in YEAR_GROUPS:
                    sel = tmask & (frame["ygroup"] == yg)
                    obs = sel & frame[ocol]
                    marked = frame[mcol] & obs
                    ev = frame[ecol] & obs
                    n, nm = int(obs.sum()), int(marked.sum())
                    em, eu = int((ev & marked).sum()), int((ev & ~frame[mcol]).sum())
                    r_m = em / nm if nm else np.nan
                    r_u = eu / (n - nm) if n - nm else np.nan
                    lift = (r_m / r_u) if (nm and r_u and r_u > 0) else (np.inf if (nm and em and r_u == 0) else np.nan)
                    rows.append({"medida": mname, "evidencia": ename, "tipo": typ, "creados": yg,
                                 "paquetes": int(sel.sum()), "observables": n, "no_observables": int(sel.sum()) - n,
                                 "marcados": nm, "con_evidencia": int(ev.sum()), "marcados_con_evidencia": em,
                                 "precision": r_m, "cobertura": em / int(ev.sum()) if ev.sum() else np.nan,
                                 "tasa_no_marcados": r_u, "lift": lift})
    return pd.DataFrame(rows)


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--allow-partial-3c", action="store_true",
                        help="run with a partial 3c (the protocol allows it; the decision is taken by hand)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    m02 = require_stage(root, cfg, "02_signals")
    require_stage(root, cfg, "03a_tea")
    require_stage(root, cfg, "03b_osv")
    partial_ok = cfg["evidence"]["npm_user"]["allow_partial_for_stage4"] and args.allow_partial_3c
    m03c = require_stage(root, cfg, "03c_npm_user", allowed=("ok", "partial") if partial_ok else ("ok",))
    base = Path(root) / cfg["out_dir"]
    out = stage_dir(root, cfg, "04_validation")
    run = Run("04_validation", __file__, out, protocol,
              params={"decision": cfg["decision"], "npm_user_status": m03c["status"],
                      "allow_partial_3c": bool(args.allow_partial_3c)},
              inputs={"signals": str(base / "02_signals" / "signals.parquet")})

    sig = pd.read_parquet(base / "02_signals" / "signals.parquet")
    uni = sig[(sig["type"] != "") | sig["is_d"]].copy()
    tea = pd.read_parquet(base / "03a_tea" / "tea.parquet",
                          columns=["name", "status", "tea_root", "tea_any_depth"])
    mal = pd.read_parquet(base / "03b_osv" / "mal.parquet", columns=["name", "n_mal", "version_affected"])
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "group", "status", "publisher"])
    created = pd.read_parquet(base / "01_inventory" / "profile_created.parquet")

    uni = uni.merge(tea.rename(columns={"status": "tea_status"}), on="name", how="left")
    uni["tea_obs"] = uni["tea_status"].eq("ok")
    uni["tea_any"] = uni["tea_any_depth"].fillna(False).astype(bool) & uni["tea_obs"]
    uni["tea_root"] = uni["tea_root"].fillna(False).astype(bool) & uni["tea_obs"]
    uni["mal"] = uni["name"].isin(set(mal["name"]))
    uni["mal_obs"] = True
    # account in burst
    ref_year = cfg["population"]["reference_before_year"]
    obs = nu[(nu["status"] == "ok") & nu["publisher"].notna()].merge(created, on="name", how="left")
    obs = obs.merge(sig[["name", "created_year"]], on="name", how="left")
    obs = obs[obs["created_s"].notna()]
    acct, acct_thr = account_burst(obs, cfg["evidence"]["npm_user"]["burst_window_hours"] * 3600, ref_year, 0.99)
    uni = uni.merge(acct[["name", "acct_count", "acct_burst"]], on="name", how="left")
    uni["acct_obs"] = uni["acct_count"].notna()
    uni["acct_burst"] = uni["acct_burst"].fillna(False).astype(bool)
    uni["any_ev"] = uni["tea_any"] | uni["mal"] | uni["acct_burst"]
    uni["any_obs"] = True
    uni["ygroup"] = year_group(uni["created_year"].to_numpy())
    uni["rule"] = uni["mark_direct"] | uni["mark_propagated"]
    uni["path_single"] = uni["path"].isin(["una_señal", "ambos"])
    uni["path_pair"] = uni["n_over_pair"] >= 2
    measures = [(s.upper(), f"over_pair_{s}") for s in sc.SIGNALS] + \
               [("E1 (marca propagada)", "mark_propagated"), ("camino de una señal", "path_single"),
                ("camino de dos señales", "path_pair"), ("marca directa", "mark_direct"), ("regla", "rule")]
    for v in cfg["sensitivity"]["variants"]:
        uni[f"rule_{v}"] = uni[f"{v}_direct"] | uni[f"{v}_prop"]
        measures.append((f"regla ({v})", f"rule_{v}"))
    evidences = [("tea.yaml", "tea_any", "tea_obs"), ("MAL-ID", "mal", "mal_obs"),
                 ("cuenta en ráfaga", "acct_burst", "acct_obs"), ("cualquiera", "any_ev", "any_obs")]
    ct = crosstab(uni, measures, evidences)
    ct.to_csv(out / "validacion.csv", index=False, encoding="utf-8")
    # Additional descriptive analysis (not in the protocol; changes no decision): MAL-ID only
    # when the snapshot version is among the affected versions.
    uni["mal_version"] = uni["name"].isin(set(mal.loc[mal["version_affected"], "name"]))
    uni["any_ev_version"] = uni["tea_any"] | uni["mal_version"] | uni["acct_burst"]
    ct_extra = crosstab(uni, measures, [("MAL-ID, versión del snapshot", "mal_version", "mal_obs"),
                                        ("cualquiera, con MAL-ID por versión", "any_ev_version", "any_obs")])
    ct_extra.to_csv(out / "adicional_mal_por_version.csv", index=False, encoding="utf-8")

    # D1
    chosen = m02["counts"]["chosen_level"]
    d1a = chosen >= 0
    g3_new = uni[(uni["type"] == "P1") & (uni["created_year"] >= cfg["decision"]["lift_from_year"])]
    nm = int(g3_new["rule"].sum())
    r_m = g3_new.loc[g3_new["rule"], "any_ev"].mean() if nm else np.nan
    r_u = g3_new.loc[~g3_new["rule"], "any_ev"].mean() if (~g3_new["rule"]).any() else np.nan
    lift = sc.lift_of(r_m, r_u)
    lifts = [cfg["decision"]["lift_min"]] + list(cfg["decision"]["lift_sensitivity"])
    d1b = sc.lift_decisions(lift, lifts)
    decision = {"chosen_level": chosen, "d1a": bool(d1a), "lift": None if np.isnan(lift) else float(lift),
                "rate_marked": None if np.isnan(r_m) else float(r_m),
                "rate_unmarked": None if np.isnan(r_u) else float(r_u), "g3_from_year_marked": nm,
                "g3_from_year": int(len(g3_new)), "d1b": d1b,
                "adopted": bool(d1a and d1b[str(cfg["decision"]["lift_min"])]),
                "adopted_with_lift": {k: bool(d1a and v) for k, v in d1b.items()},
                "account_burst_thresholds": acct_thr, "npm_user_status": m03c["status"]}
    atomic_write_text(out / "decision.json", json.dumps(decision, indent=2, ensure_ascii=False,
                                                        default=lambda o: None if o == np.inf else o))

    # disagreements
    ev_scc = set(uni.loc[uni["any_ev"] & (uni["s1"] >= 2), "scc_id"])
    ev_key = set(uni.loc[uni["any_ev"] & (uni["s2"] >= 2), "s2_key"].dropna())
    shares = (uni["s1"].ge(2) & uni["scc_id"].isin(ev_scc)) | (uni["s2"].ge(2) & uni["s2_key"].isin(ev_key))
    p1 = uni["type"] == "P1"
    unobs = (p1 & (~uni["tea_obs"] | ~uni["acct_obs"])) | (~p1 & uni["is_d"] & ~uni["acct_obs"])
    mark_no_ev = uni["rule"] & ~uni["any_ev"]
    m_code = np.select([shares, unobs, uni["created_year"] < ref_year,
                        uni["mark_propagated"] & ~uni["mark_direct"]], ["M-a", "M-b", "M-c", "M-d"], "M-e")
    ev_no_mark = uni["any_ev"] & ~uni["rule"]
    e_code = np.select([uni["n_active_signals"].fillna(0) == 0, uni["n_over_pair"] == 1,
                        uni["dependents_marked_share"].fillna(0) < 0.5,
                        uni["tea_any"] & ~uni["tea_root"] & ~uni["mal"] & ~uni["acct_burst"]],
                       ["E-a", "E-b", "E-c", "E-d"], "E-e")
    over_list = pd.Series("", index=uni.index)
    for s in sc.SIGNALS:
        over_list = over_list.where(~uni[f"over_pair_{s}"], over_list + s.upper() + ",")
    over_list = over_list.str.rstrip(",")
    dis = pd.DataFrame({"name": uni["name"], "tipo_paquete": np.where(p1, "P1", np.where(uni["type"] == "P2", "P2", "D")),
                        "created_year": uni["created_year"],
                        "desacuerdo": np.where(mark_no_ev, "marcado sin evidencia",
                                               np.where(ev_no_mark, "con evidencia y sin marca", "")),
                        "codigo": np.where(mark_no_ev, m_code, np.where(ev_no_mark, e_code, "")),
                        "marca": np.where(uni["mark_direct"], "directa",
                                          np.where(uni["mark_propagated"], "propagada", "")),
                        "camino": uni["path"], "senales_superadas": over_list,
                        "tea_yaml": np.where(uni["tea_root"], "raíz", np.where(uni["tea_any"], "otra profundidad",
                                             np.where(uni["tea_obs"], "no", "no observable"))),
                        "mal_id": uni["mal"], "cuenta_rafaga": np.where(uni["acct_obs"], uni["acct_burst"].astype(str),
                                                                         "no observable")})
    dis = dis[dis["desacuerdo"] != ""].sort_values(["desacuerdo", "codigo", "name"]).reset_index(drop=True)
    atomic_parquet(dis, out / "desacuerdos.parquet")
    dis.to_csv(out / "desacuerdos.csv", index=False, encoding="utf-8")

    n_dis = int(mark_no_ev.sum() + ev_no_mark.sum())
    run.check("Cada desacuerdo tiene exactamente un tipo", len(dis) == n_dis and dis["codigo"].ne("").all())
    g3_rows = ct[(ct["tipo"] == "P1") & (ct["medida"] == "regla") & (ct["evidencia"] == "cualquiera")]
    run.check("Las tablas de G3 suman todo G3", int(g3_rows["paquetes"].sum()) == int(p1.sum()),
              f"{n_es(g3_rows['paquetes'].sum())} de {n_es(p1.sum())}")
    run.check("tea.yaml cubre todo G3", int(uni.loc[p1, "tea_status"].notna().sum()) == int(p1.sum()))
    run.counts.update({"universe": len(uni), "g3": int(p1.sum()), "disagreements": len(dis),
                       **{f"dis_{k}": int(v) for k, v in dis["codigo"].value_counts().items()},
                       "lift": decision["lift"], "adopted": decision["adopted"]})
    run.counts["mal_version_affected_in_universe"] = int(uni["mal_version"].sum())
    write_report(out, cfg, decision, ct, dis, acct_thr, m03c, nu, run, ct_extra)
    finish(run)


def write_report(out, cfg, decision, ct, dis, acct_thr, m03c, nu, run, ct_extra):
    lift = decision["lift"]
    lift_s = ("infinito (ningún no marcado tiene evidencia)" if lift is not None and np.isinf(lift)
              else "—" if lift is None else d_es(lift, 2))
    L = ["# Etapa 4: validación contra la evidencia independiente\n",
         "## Decisión (§10)\n",
         md_table(["Condición", "Resultado"],
                  [["D1(a): algún nivel de exigencia cumple §6 bis",
                    f"{'sí' if decision['d1a'] else 'no'} (nivel {decision['chosen_level']})"],
                   ["Lift de cualquier evidencia, G3 creados desde " + str(cfg["decision"]["lift_from_year"]),
                    f"{lift_s} ({p_es(decision['rate_marked'])} en marcados, "
                    f"{p_es(decision['rate_unmarked'])} en no marcados)"]]
                  + [[f"D1(b) con lift mínimo {d_es(float(k), 0)}", "cumple" if v else "no cumple"]
                     for k, v in decision["d1b"].items()]
                  + [["**Se adopta la regla (lift 5)**", "**sí**" if decision["adopted"] else "**no**"]]),
         "Con lift 3 y 10 la decisión se informa como sensibilidad; la regla principal usa 5.\n",
         "## Regla principal contra cada evidencia, en G3 (P1)\n"]
    sub = ct[(ct["medida"] == "regla") & (ct["tipo"] == "P1")]
    L.append(md_table(["Evidencia", "Creados", "Observables", "Marcados", "Con evidencia", "Precisión",
                       "Cobertura", "Lift", "No observables"],
                      [[r["evidencia"], r["creados"], n_es(r["observables"]), n_es(r["marcados"]),
                        n_es(r["con_evidencia"]), p_es(r["precision"]), p_es(r["cobertura"]),
                        "∞" if r["lift"] == np.inf else d_es(r["lift"], 2), n_es(r["no_observables"])]
                       for _, r in sub.iterrows()]))
    L.append("## Cada señal y cada camino contra cualquier evidencia, G3 creados en 2024\n")
    sub = ct[(ct["evidencia"] == "cualquiera") & (ct["tipo"] == "P1") & (ct["creados"] == "2024")]
    L.append(md_table(["Medida", "Marcados", "Precisión", "Cobertura", "Lift"],
                      [[r["medida"], n_es(r["marcados"]), p_es(r["precision"]), p_es(r["cobertura"]),
                        "∞" if r["lift"] == np.inf else d_es(r["lift"], 2)] for _, r in sub.iterrows()]))
    L.append("## Desacuerdos (lista completa en `desacuerdos.csv`)\n")
    tab = dis.groupby(["desacuerdo", "codigo", "tipo_paquete"]).size().reset_index(name="n")
    L.append(md_table(["Desacuerdo", "Tipo", "Paquete", "Paquetes"],
                      [[r["desacuerdo"], r["codigo"], r["tipo_paquete"], n_es(r["n"])] for _, r in tab.iterrows()]))
    L.append("Tipos: M-a comparte componente o conjunto idéntico con un paquete con evidencia; M-b evidencia no "
             "observable; M-c creado antes de 2024; M-d solo marca propagada; M-e resto. E-a sin señales activas; "
             "E-b superó exactamente una señal; E-c la mayoría de sus dependientes no está marcada; E-d tea.yaml "
             "fuera de la raíz; E-e resto.\n")
    L.append("## Cuenta en ráfaga\n")
    L.append(md_table(["Grupo", "Referencia", "Umbral (P99 estricto)"],
                      [[g, n_es(v["n_ref"]), "—" if v["threshold"] is None else d_es(v["threshold"], 0)]
                       for g, v in acct_thr.items()]))
    L.append(f"Estado de la descarga de `_npmUser`: **{m03c['status']}**. Cobertura en "
             f"`03c_npm_user/cobertura.csv`. Ventana de 24 h centrada en cada paquete.\n")
    L.append("## Análisis adicional: MAL-ID solo si afecta a la versión del snapshot\n")
    L.append("**Dato descriptivo, fuera del protocolo: no cambia D1 ni ninguna otra decisión.** El protocolo cruza "
             "MAL-ID por nombre; aquí solo cuenta si la versión del snapshot está entre las afectadas. Tabla "
             "completa en `adicional_mal_por_version.csv`.\n")
    sub = ct_extra[(ct_extra["medida"] == "regla") & (ct_extra["tipo"].isin(["P1", "D"]))]
    L.append(md_table(["Evidencia", "Tipo", "Creados", "Observables", "Marcados", "Con evidencia", "Precisión",
                       "Cobertura", "Lift"],
                      [[r["evidencia"], r["tipo"], r["creados"], n_es(r["observables"]), n_es(r["marcados"]),
                        n_es(r["con_evidencia"]), p_es(r["precision"]), p_es(r["cobertura"]),
                        "∞" if r["lift"] == np.inf else d_es(r["lift"], 2)] for _, r in sub.iterrows()]))
    L.append(run.checks_md())
    atomic_write_text(out / "validacion.md", "\n".join(L))


if __name__ == "__main__":
    main()
