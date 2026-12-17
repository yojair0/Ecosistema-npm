#!/usr/bin/env python3
"""
g1_1_inventory.py -- G1 extension, step 1: what v1 already has for G1 and for the family
packages (P2), and what is missing. Extension to G1 (population with families), decided
after seeing the G3 results; same protocol and same thresholds; changes no decision of v1.

Read only: it downloads nothing and changes no v1 file. The evidence is reported only as
coverage (how many packages have each piece of evidence observed), never as how many have
evidence: that is step 3.

Input : the v1 outputs under <out_dir> (02_signals, 03a_tea, 03b_osv, 03c_npm_user,
        04_validation, 05_fanin, 06_impact), data/pasada2, data/fanin_population,
        data/exploration/fanin_clean, data/07_inclusion_packages
Output: <out_dir>/g1_extension/1_inventario/reporte.md, piezas.csv, cobertura.csv,
        faltantes.csv, run_metadata.json

    python farms/g1_1_inventory.py [--root PATH]
"""
from pathlib import Path

import numpy as np
import pandas as pd

import g1_common as G
from common import (FARMS_DIR, Run, atomic_write_text, base_parser, check_fanin_population, finish, g3_clean,
                    input_info, load_config, md_table, n_es, p_es, paths, require_stage, resolve_root,
                    verify_protocol)

V1_STAGES = ("02_signals", "03a_tea", "03b_osv", "03c_npm_user", "04_validation", "05_fanin", "06_impact")
CLUSTER_SCRIPT = FARMS_DIR.parent / "cuts" / "checks" / "check_fanin_cluster.py"


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    for st in V1_STAGES:
        require_stage(root, cfg, st)
    base = Path(root) / cfg["out_dir"]
    out = G.ext_dir(root, cfg, G.STEP1)
    P = paths(root)
    run = Run("g1_1_inventario", __file__, out, protocol, params={"label": G.LABEL},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop", "fanin_clean", "pop_a")})
    thr_sha, thr_path = G.thresholds_check(run, root, cfg, protocol)
    run.params.update({"thresholds_sha256": thr_sha, "thresholds_path": str(thr_path)})
    V4 = G.v1_validation()

    sig, src, dst = G.universe(root, cfg, run)
    sig["ygroup"] = V4.year_group(sig["created_year"].to_numpy())
    p1 = (sig["type"] == "P1").to_numpy()
    p2 = (sig["type"] == "P2").to_numpy()
    g1 = sig["in_g1"].to_numpy()
    d_out = sig["d_g1_out"].to_numpy()

    # populations, checked against the v1 inputs (independent of stage 2)
    g3 = set(g3_clean(root)["name"])
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "scope_size"])
    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in_clean"])
    pop = fp.merge(fc, on="name", how="left")
    pop["fan_in_clean"] = pop["fan_in_clean"].fillna(0)
    p2_v1 = set(pop.loc[(pop["scope_size"] >= 2) & (pop["fan_in_clean"] >= 1), "name"])
    run.check("P1 de la etapa 2 = G3 limpio", set(sig.loc[p1, "name"]) == g3, f"{n_es(p1.sum())} y {n_es(len(g3))}")
    run.check("P2 de la etapa 2 = paquetes de familia con Fan-In limpio ≥ 1", set(sig.loc[p2, "name"]) == p2_v1,
              f"{n_es(p2.sum())} y {n_es(len(p2_v1))}")
    run.check("Los dependientes de G3 (is_d de v1) son parte de los dependientes de G1",
              bool((~sig["is_d"] | sig["d_g1"]).all()))

    # evidence already downloaded
    tea = pd.read_parquet(base / "03a_tea" / "tea.parquet", columns=["name", "status"])
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "group", "status", "publisher"])
    mal_meta = run_counts(base / "03b_osv")
    names = sig["name"]
    in_tea = names.isin(set(tea["name"])).to_numpy()
    obs_tea = names.isin(set(tea.loc[tea["status"] == "ok", "name"])).to_numpy()
    in_3c = names.isin(set(nu["name"])).to_numpy()
    obs_3c = names.isin(set(nu.loc[(nu["status"] == "ok") & nu["publisher"].notna(), "name"])).to_numpy()
    run.check("tea.yaml de v1 cubre exactamente G3", set(tea["name"]) == g3)
    d_g3_out = sig["is_d"].to_numpy() & ~p1
    run.check("La lista de 3c es exactamente G3 más sus dependientes fuera de G3",
              set(nu["name"]) == g3 | set(sig.loc[d_g3_out, "name"]),
              f"{n_es(len(nu))} en 3c; {n_es(len(g3) + d_g3_out.sum())} esperados")

    # coverage by evidence, type and year group
    types = (("P1 (G3)", p1), ("P2", p2), ("Dependientes de G1 fuera de G1", d_out))
    ygs = ("todos",) + tuple(V4.YEAR_GROUPS)
    cov = []
    for ev in ("tea.yaml", "MAL-ID", "_npmUser"):
        for tname, tmask in types:
            for yg in ygs:
                sel = tmask & ((sig["ygroup"] == yg).to_numpy() if yg != "todos" else True)
                n = int(sel.sum())
                if ev == "tea.yaml":
                    if tname.startswith("Dependientes"):
                        cov.append({"evidencia": ev, "tipo": tname, "creados": yg, "paquetes": n, "en_lista": None,
                                    "observables": None, "faltan": None, "nota": "no aplica (como en v1)"})
                        continue
                    listed, observed = int((sel & in_tea).sum()), int((sel & obs_tea).sum())
                elif ev == "MAL-ID":
                    listed = observed = n                    # 3b crossed every package of A by name
                else:
                    listed, observed = int((sel & in_3c).sum()), int((sel & obs_3c).sum())
                cov.append({"evidencia": ev, "tipo": tname, "creados": yg, "paquetes": n, "en_lista": listed,
                            "observables": observed, "faltan": n - listed, "nota": ""})
    cov = pd.DataFrame(cov)
    cov.to_csv(out / "cobertura.csv", index=False, encoding="utf-8")
    ok_sum = all(r.en_lista + r.faltan == r.paquetes for r in cov.itertuples() if r.en_lista is not None
                 and not pd.isna(r.en_lista))
    run.check("Cobertura: en la lista + faltan = paquetes, en cada fila", ok_sum)

    # what is missing: 2a (tea.yaml of P2) and 2c (_npmUser of P2 and of the dependents of G1)
    un = pd.read_parquet(P["pop_a"], columns=["name", "unpacked"])
    u = sig[["name"]].merge(un, on="name", how="left")["unpacked"].to_numpy(dtype=float)
    large = cfg["evidence"]["tea"]["large_unpacked_bytes"]
    miss = []
    p2_main = p2 & ~(u > large)
    p2_final = p2 & (u > large)
    for lab, m in (("2a tea.yaml: P2, pase principal", p2_main), ("2a tea.yaml: P2, pase final (más de 50 MB)", p2_final)):
        x = u[m]
        miss.append({"descarga": lab, "paquetes": int(m.sum()), "sin_tamano": int(np.isnan(x).sum()),
                     "descomprimido_gb": float(np.nansum(x) / 1e9),
                     **{yg: int((m & (sig["ygroup"] == yg).to_numpy()).sum()) for yg in V4.YEAR_GROUPS}})
    for lab, m in (("2c _npmUser: P2 que faltan", p2 & ~in_3c),
                   ("2c _npmUser: dependientes de G1 que faltan", d_out & ~in_3c)):
        miss.append({"descarga": lab, "paquetes": int(m.sum()), "sin_tamano": None, "descomprimido_gb": None,
                     **{yg: int((m & (sig["ygroup"] == yg).to_numpy()).sum()) for yg in V4.YEAR_GROUPS}})
    miss = pd.DataFrame(miss)
    miss.to_csv(out / "faltantes.csv", index=False, encoding="utf-8")
    run.check("2a cubre todo P2 (pase principal + pase final)", int(p2_main.sum() + p2_final.sum()) == int(p2.sum()))

    # pieces of v1 and whether they serve G1
    val = pd.read_csv(base / "04_validation" / "validacion.csv", encoding="utf-8")
    vp2 = val[(val["tipo"] == "P2") & (val["medida"] == "regla")]
    tea_obs_p2 = int(vp2.loc[vp2["evidencia"] == "tea.yaml", "observables"].sum())
    acct_obs_p2 = int(vp2.loc[vp2["evidencia"] == "cuenta en ráfaga", "observables"].sum())
    any_obs_p2 = int(vp2.loc[vp2["evidencia"] == "cualquiera", "observables"].sum())
    ff =pd.read_parquet(base / "05_fanin" / "fanin_farmfree.parquet", columns=["name", "fan_in_clean"])
    ffm = sig.loc[g1, ["name", "f"]].merge(ff, on="name", how="left")
    ff_ok = bool(ffm["fan_in_clean"].notna().all() and (ffm["fan_in_clean"] == ffm["f"]).all())
    run.check("fanin_farmfree.parquet (etapa 5) cubre todo G1, con el mismo Fan-In limpio", ff_ok,
              f"{n_es(ffm['fan_in_clean'].notna().sum())} de {n_es(len(ffm))}")
    curves = pd.read_csv(base / "06_impact" / "curvas_con_sin.csv", encoding="utf-8")
    g1_curves = sorted(p for p in curves["population"].unique() if p.startswith("g1"))
    run.check("La etapa 6 tiene las curvas de G1 con y sin marcados", g1_curves == ["g1_con_regla", "g1_sin_regla"],
              ", ".join(g1_curves))
    src_text = CLUSTER_SCRIPT.read_text(encoding="utf-8") if CLUSTER_SCRIPT.exists() else ""
    cluster_ok = '"g1"' in src_text and "--population" in src_text and "--value" in src_text
    marked = (sig["mark_direct"] | sig["mark_propagated"]).to_numpy()
    p2_marked = {yg: int((p2 & marked & (sig["ygroup"] == yg).to_numpy()).sum()) for yg in V4.YEAR_GROUPS}
    pieces = [
        {"pieza": "Etapa 2: marcas (signals.parquet)", "sirve": "sí, tal cual",
         "detalle": f"marcas de todo A; P2 con sus propios umbrales (referencia P2 anterior a 2024). "
                    f"P2 marcados: {n_es(sum(p2_marked.values()))} ("
                    + ", ".join(f"{k}: {n_es(v)}" for k, v in p2_marked.items()) + ")"},
        {"pieza": "Etapa 4: tablas de P2", "sirve": "no, no son interpretables",
         "detalle": f"tea.yaml observable en {n_es(tea_obs_p2)} de {n_es(p2.sum())} P2; cuenta en ráfaga observable "
                    f"en {n_es(acct_obs_p2)}, con el umbral de los dependientes; 'cualquiera' trata como observables a "
                    f"los {n_es(any_obs_p2)}, así que los P2 sin datos cuentan como 'sin evidencia'"},
        {"pieza": "Etapa 5: fanin_farmfree.parquet", "sirve": "sí, tal cual" if ff_ok else "no",
         "detalle": f"Fan-In sin marcados de {n_es(ffm['fan_in_clean'].notna().sum())} de {n_es(g1.sum())} paquetes de G1"},
        {"pieza": "Etapa 6: impacto", "sirve": "en parte",
         "detalle": "están las correlaciones y curvas de G1 con y sin marcados (" + ", ".join(g1_curves) + "); faltan "
                    "por año, r(2024) y su límite, r(9), tramos, retención y sensibilidades"},
        {"pieza": "cuts/checks/check_fanin_cluster.py", "sirve": "sí, con un envoltorio" if cluster_ok else "no",
         "detalle": "acepta --population g1 y --value; escribe en una carpeta fija, usa el Fan-In del registro y no "
                    "deja run_metadata.json"},
    ]
    pd.DataFrame(pieces).to_csv(out / "piezas.csv", index=False, encoding="utf-8")

    run.counts.update({"A": len(sig), "g1": int(g1.sum()), "p1": int(p1.sum()), "p2": int(p2.sum()),
                       "dependents_of_g1": int(sig["d_g1"].sum()), "dependents_of_g1_outside_g1": int(d_out.sum()),
                       "dependents_of_g1_outside_g1_in_3c": int((d_out & in_3c).sum()),
                       "to_download_2a": int(p2.sum()), "to_download_2a_final_pass": int(p2_final.sum()),
                       "to_download_2c_p2": int((p2 & ~in_3c).sum()),
                       "to_download_2c_dependents": int((d_out & ~in_3c).sum()),
                       "mal_entries_3b": mal_meta.get("mal_entries") if mal_meta else None})
    write_report(out, run, sig, p1, p2, g1, d_out, in_3c, cov, miss, pieces)
    finish(run)


def run_counts(stage_path):
    from common import read_run_metadata
    m = read_run_metadata(stage_path)
    return None if m is None else m.get("counts")


def write_report(out, run, sig, p1, p2, g1, d_out, in_3c, cov, miss, pieces):
    L = ["# Extensión a G1, paso 1: inventario\n", f"> {G.LABEL}\n",
         "Solo lectura: no descarga nada ni modifica archivos de v1. La evidencia se informa como cobertura "
         "(cuántos paquetes tienen cada evidencia observada), no como cuántos tienen evidencia: eso es el paso 3.\n",
         "## Poblaciones\n",
         md_table(["Grupo", "Paquetes"], [
             ["G1 limpio (P1 + P2)", n_es(g1.sum())], ["P1 = G3 limpio", n_es(p1.sum())],
             ["P2 = de familia con dependientes", n_es(p2.sum())],
             ["Dependientes de G1 (cualquier paquete de A con una dependencia en G1)", n_es(sig["d_g1"].sum())],
             ["Dependientes de G1 fuera de G1", n_es(d_out.sum())],
             ["… ya descargados en 3c (son dependientes de G3)", n_es((d_out & in_3c).sum())]]),
         "## Qué existe de v1 y si sirve para G1\n",
         md_table(["Pieza", "¿Sirve?", "Detalle"], [[p["pieza"], p["sirve"], p["detalle"]] for p in pieces]),
         "## Cobertura de la evidencia\n",
         "MAL-ID cruzó todo A por nombre en 3b, así que cubre todo. tea.yaml no se busca en los dependientes, como "
         "en v1.\n",
         md_table(["Evidencia", "Tipo", "Creados", "Paquetes", "En la lista", "Observables", "Faltan"],
                  [[r.evidencia, r.tipo, r.creados, n_es(r.paquetes),
                    r.nota if r.nota else n_es(r.en_lista), "" if r.nota else n_es(r.observables),
                    "" if r.nota else n_es(r.faltan)] for r in cov.itertuples()]),
         "## Lo que falta descargar (paso 2)\n",
         md_table(["Descarga", "Paquetes", "Sin tamaño", "Descomprimido (GB)", "Antes de 2024", "2024", "2025–26"],
                  [[r["descarga"], n_es(r["paquetes"]), n_es(r["sin_tamano"]),
                    "—" if r["descomprimido_gb"] is None or pd.isna(r["descomprimido_gb"])
                    else f"{r['descomprimido_gb']:.1f}".replace(".", ","),
                    n_es(r["antes de 2024"]), n_es(r["2024"]), n_es(r["2025–26"])] for _, r in miss.iterrows()]),
         "2a lee los tarballs en streaming y no guarda ninguno; el tamaño descomprimido no es lo que se transfiere "
         "(en 3a se transfirió cerca de un tercio).\n",
         run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))


if __name__ == "__main__":
    main()
