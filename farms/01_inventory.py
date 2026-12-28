#!/usr/bin/env python3
"""
01_inventory.py -- Stage 1: inventory of the data the farm study can use.

Lists every input (columns, rows, formats), says which signals the data allows
(maintainer names, version dates, downloads), checks the population counts and the
consistency between sources, and caches the creation timestamp of each package of
population A for stage 2 (profile_created.parquet).

Input : data/07_inclusion_packages/{inclusion_flags,population_with_families}.parquet
        data/fanin_population/fanin_population.parquet
        data/exploration/fanin_clean/fanin_clean.parquet
        data/pasada2/*.jsonl, data/04_profile/part*/*.jsonl
Output: <out_dir>/01_inventory/inventario.md, inventario.csv, profile_created.parquet,
        run_metadata.json

    python farms/01_inventory.py [--root PATH] [--expected-counts FILE.json]
"""
import collections
import glob
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import (Run, atomic_parquet, atomic_write_text, base_parser, check_fanin_population, finish, g3_clean,
                    input_info, iter_pass2, load_config, md_table, n_es, paths, population_a, resolve_root, stage_dir,
                    verify_protocol)

# Counts of the real data (project notes and protocol section 0).
REAL_EXPECTED = {"A": 4_080_297, "fanin_population": 680_373, "g1_clean": 668_424,
                 "g3_clean": 295_069, "g3_reference": 238_179}


def parquet_rows(path):
    if not Path(path).exists():
        return None, []
    f = pq.ParquetFile(path)
    return f.metadata.num_rows, [(fld.name, str(fld.type)) for fld in f.schema_arrow]


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--expected-counts", help="JSON with the expected counts (tests)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    out = stage_dir(root, cfg, "01_inventory")
    P = paths(root)
    expected = json.loads(Path(args.expected_counts).read_text()) if args.expected_counts else REAL_EXPECTED
    run = Run("01_inventory", __file__, out, protocol, params={"expected_counts": expected},
              inputs={k: input_info(v) for k, v in P.items()})

    inv = []      # rows of inventario.csv

    # ── parquet files ──
    for key in ("flags", "pop_a", "fanin_pop", "fanin_clean"):
        rows, cols = parquet_rows(P[key])
        rel = P[key].relative_to(root).as_posix()
        for c, t in cols:
            inv.append({"archivo": rel, "filas": rows, "columna": c, "tipo": t, "disponible": True, "nota": ""})
        if rows is None:
            inv.append({"archivo": rel, "filas": None, "columna": "", "tipo": "", "disponible": False,
                        "nota": "no existe"})

    # ── populations ──
    a = population_a(root)
    a_names = set(a["name"])
    flags = pd.read_parquet(P["flags"], columns=["name", "in_A", "fan_in"])
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "scope_size", "created_year", "tarball"])
    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in_clean"])
    g1 = fp.merge(fc, on="name", how="left")
    g1 = g1[g1["fan_in_clean"].fillna(0) >= 1]
    g3 = g3_clean(root)
    ref_year = cfg["population"]["reference_before_year"]
    counts = {"A": len(a), "fanin_population": len(fp), "g1_clean": len(g1), "g3_clean": len(g3),
              "g3_reference": int((g3["created_year"] < ref_year).sum())}
    run.counts.update(counts)
    for k, v in counts.items():
        run.check(f"Conteo {k} = {n_es(expected.get(k))}", v == expected.get(k), f"obtenido {n_es(v)}")
    n_flag_pop = int((flags["in_A"] & (flags["fan_in"] > 0)).sum())
    run.check("fanin_population tiene los paquetes de A con fan_in > 0", n_flag_pop == len(fp),
              f"{n_es(n_flag_pop)} en inclusion_flags, {n_es(len(fp))} en fanin_population")
    run.check("fanin_clean tiene los mismos nombres que fanin_population",
              set(fc["name"]) == set(fp["name"]), f"{n_es(len(fc))} filas")
    no_tar = g3.merge(fp[["name", "tarball"]], on="name", how="left")["tarball"].fillna("").eq("").sum()
    run.check("Todo G3 limpio tiene tarball", no_tar == 0, f"{n_es(no_tar)} sin tarball")

    # ── pass 2 ──
    kinds = collections.Counter()
    seen = collections.Counter()
    shards = sorted(glob.glob(str(P["pass2"] / "*.jsonl")))
    first = None
    for name, d in iter_pass2(root):
        first = first or d
        kinds["error" if "error" in d else "sin_version" if d.get("sin_version") else "con_dependencias"] += 1
        if "error" not in d and not d.get("sin_version"):
            seen[name] += 1
    dup_all = sum(1 for v in seen.values() if v > 1)
    dup_a = sum(1 for n, v in seen.items() if v > 1 and n in a_names)
    run.counts.update({"pass2_shards": len(shards), "pass2_records": sum(kinds.values()),
                       **{f"pass2_{k}": v for k, v in kinds.items()}, "pass2_repeated_names": dup_all})
    run.check("Ningún nombre de A se repite en pasada2", dup_a == 0, f"{n_es(dup_a)} repetidos en A "
              f"({n_es(dup_all)} en todo pasada2)")
    for k in (first or {}):
        inv.append({"archivo": "data/pasada2/*.jsonl", "filas": sum(kinds.values()), "columna": k,
                    "tipo": "json", "disponible": True, "nota": ""})

    # ── profile: one record per name of A, creation timestamp ──
    prof_files = sorted(glob.glob(str(P["profile"] / "part*" / "*.jsonl")))
    created, nrec, keys = {}, collections.Counter(), set()
    for path in prof_files:
        with open(path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                if not keys:
                    keys = set(d)
                n = d["name"].strip().lower()
                if n in a_names:
                    nrec[n] += 1
                    created[n] = d.get("created")
    missing = len(a_names) - len(nrec)
    repeated = sum(1 for v in nrec.values() if v > 1)
    run.check("Cada paquete de A tiene exactamente un registro en 04_profile", missing == 0 and repeated == 0,
              f"{n_es(missing)} sin registro, {n_es(repeated)} con más de uno")
    for k in sorted(keys):
        inv.append({"archivo": "data/04_profile/part*/*.jsonl", "filas": None, "columna": k, "tipo": "json",
                    "disponible": True, "nota": ""})
    cr = pd.DataFrame({"name": sorted(created)})
    cr["created"] = cr["name"].map(created)
    ts = pd.to_datetime(cr["created"], utc=True, errors="coerce", format="ISO8601")
    # seconds since the epoch, whatever unit pandas infers for the timestamps (ms, us or ns)
    cr["created_s"] = np.floor((ts - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds())
    lo_s = pd.Timestamp("2009-01-01", tz="UTC").timestamp()
    hi_s = (pd.Timestamp(cfg["snapshot_date"], tz="UTC") + pd.Timedelta(days=1)).timestamp()
    out_range = int(((cr["created_s"] < lo_s) | (cr["created_s"] > hi_s)).sum())
    run.check("Las fechas de creación, en segundos, caen entre 2009 y el snapshot", out_range == 0,
              f"{n_es(out_range)} fuera de rango")
    cr["created_day"] = cr["created"].str[:10]
    pa_dates = pd.read_parquet(P["pop_a"], columns=["name", "created_date"])
    pa_dates["created_date"] = pa_dates["created_date"].astype(str)
    cmp = pa_dates.merge(cr[["name", "created_day"]], on="name", how="left")
    mism = int((cmp["created_date"] != cmp["created_day"]).sum())
    run.check("created_date del parquet = fecha de `created` en 04_profile, en todo A", mism == 0,
              f"{n_es(mism)} distintos")
    run.counts.update({"profile_files": len(prof_files), "a_without_created": int(cr["created_s"].isna().sum())
                       + missing})
    atomic_parquet(cr[["name", "created_s"]], out / "profile_created.parquet")

    # ── what the data allows ──
    d = root / "data"
    has_names = "maintainers" in keys
    has_version_dates = "time" in keys
    aristas = d / "aristas.jsonl"
    aristas_first = aristas.open(encoding="utf-8").readline().strip() if aristas.exists() else None
    free_gb = shutil.disk_usage(root).free / 1e9
    run.counts["disk_free_gb"] = round(free_gb, 1)
    availability = [
        ["Nombres de mantenedores o publicador", "sí" if has_names else "no",
         "El perfil solo trae `n_maintainers` (un conteo)." if not has_names else ""],
        ["Muestra con nombres de cuentas (`data/audit_sample.jsonl`)",
         "sí" if (d / "audit_sample.jsonl").exists() else "no", "Muestra al azar de 10.000: no sirve para un censo."],
        ["Fecha de cada versión", "sí" if has_version_dates else "no", "Solo `created` y `modified` del paquete."],
        ["Descargas (`data/downloads/`)", "sí" if (d / "downloads").exists() else "no",
         "La señal Fan-In frente a descargas queda pendiente." if not (d / "downloads").exists() else ""],
        ["Versión vigente y tarball", "sí", "`latest_p2` y `tarball` en fanin_population."],
        ["Perfil antiguo (`data/profile/`)", "sí" if (d / "profile").exists() else "no", "No se usa."],
        ["Aristas (`data/aristas.jsonl`)", "sí" if aristas.exists() else "no",
         f"Primera línea: `{aristas_first}`. No se usa." if aristas_first else ""],
    ]
    for item, avail, note in availability:
        inv.append({"archivo": "(disponibilidad)", "filas": None, "columna": item, "tipo": "",
                    "disponible": avail == "sí", "nota": note})

    pd.DataFrame(inv).to_csv(out / "inventario.csv", index=False, encoding="utf-8")
    files = [[P[k].relative_to(root).as_posix(), n_es(parquet_rows(P[k])[0]), len(parquet_rows(P[k])[1])]
             for k in ("flags", "pop_a", "fanin_pop", "fanin_clean")]
    L = ["# Etapa 1: inventario de datos\n",
         f"Protocolo `{protocol['protocol_sha256'][:12]}…`, configuración `{protocol['config_sha256'][:12]}…`. "
         f"Raíz de datos: `{root}`.\n",
         "## Archivos parquet\n", md_table(["Archivo", "Filas", "Columnas"], files),
         "Las columnas de cada archivo están en `inventario.csv`.\n",
         "## Poblaciones\n",
         md_table(["Población", "Paquetes", "Esperado"],
                  [[k, n_es(v), n_es(expected.get(k))] for k, v in counts.items()]),
         "## pasada2\n",
         md_table(["Tipo de registro", "Registros"], [[k, n_es(v)] for k, v in sorted(kinds.items())]),
         f"{len(shards)} shards. Nombres repetidos en minúsculas: {n_es(dup_all)}, de ellos en A: {n_es(dup_a)}.\n",
         "## 04_profile\n",
         f"{len(prof_files)} shards. Campos: {', '.join(f'`{k}`' for k in sorted(keys))}.\n",
         "## Qué permiten los datos\n", md_table(["Dato", "Existe", "Nota"], availability),
         f"Espacio libre en disco: {str(round(free_gb, 1)).replace('.', ',')} GB.\n",
         run.checks_md()]
    atomic_write_text(out / "inventario.md", "\n".join(L))
    finish(run)


if __name__ == "__main__":
    main()
