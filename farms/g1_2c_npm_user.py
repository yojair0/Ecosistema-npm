#!/usr/bin/env python3
"""
g1_2c_npm_user.py -- G1 extension, step 2c: the account that published the snapshot
version (_npmUser) of the family packages with dependents (P2) and of the dependents of
G1 outside G1 that stage 3c did not download. Extension to G1 (population with families),
decided after seeing the G3 results; same protocol and same thresholds; changes no
decision of v1. Evidence only. The e-mail is never stored.

Same method as stage 3c: one request per package for its pass 2 version
(registry/<name>/<version>), parameters of [evidence.npm_user], batches of 5.000, blind
log, resumable. It reuses manifest_handler and ERROR_STATUSES of farms/03c_npm_user.py
(imported, not modified) and fetch/user_agent of common.py; the loop is its own because
3c's loop is tied to its groups 'g3' and 'dependents'.

List (rules of 3c's targets(): pass 2 records without error or sin_version, names in A,
dependencies in lower case without the package itself), without the names already in
v1's 03c_npm_user/npm_user.parquet. Order: group 'p2' (by name), then 'dependientes_g1'
(by name). If stopped and not resumed, the step stays 'partial'.

Input : data/pasada2/*.jsonl, data/fanin_population, data/exploration/fanin_clean,
        data/07_inclusion_packages/inclusion_flags.parquet, <out_dir>/03c_npm_user/npm_user.parquet
Output: <out_dir>/g1_extension/2c_npm_user/npm_user.parquet, cobertura.csv, reporte.md,
        npm_user.log, run_metadata.json

    python -u farms/g1_2c_npm_user.py [--root PATH] [--workers N] [--retry-errors] [--stop-after-batches N]
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import pandas as pd

import g1_common as G
from common import (FARMS_DIR, Run, atomic_parquet, atomic_write_text, base_parser, check_fanin_population, fetch,
                    input_info, iter_pass2, load_config, md_table, n_es, p_es, paths, population_a, require_stage,
                    resolve_root, setup_logger, user_agent, verify_protocol)

STEP = "2c_npm_user"
GROUPS = ("p2", "dependientes_g1")
V3C = G.load_script(FARMS_DIR / "03c_npm_user.py", "v1_npm_user")


def targets(root, cfg):
    a = population_a(root)
    a_names = set(a["name"])
    P = paths(root)
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "scope_size"])
    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in_clean"])
    g = fp.merge(fc, on="name", how="left")
    g["fan_in_clean"] = g["fan_in_clean"].fillna(0)
    g = g[g["fan_in_clean"] >= 1]
    p2 = set(g.loc[g["scope_size"] >= 2, "name"])
    g1 = set(g["name"])
    latest, dependents = {}, set()
    for name, d in iter_pass2(root):
        if "error" in d or d.get("sin_version") or name not in a_names:
            continue
        latest.setdefault(name, d.get("latest"))
        if name not in g1 and any(x.strip().lower() in g1 for x in d.get("deps") or []
                                  if x.strip().lower() != name):
            dependents.add(name)
    done_v1 = set(pd.read_parquet(Path(root) / cfg["out_dir"] / "03c_npm_user" / "npm_user.parquet",
                                  columns=["name"])["name"])
    t = pd.concat([pd.DataFrame({"name": sorted(p2 - done_v1), "group": GROUPS[0]}),
                   pd.DataFrame({"name": sorted(dependents - done_v1), "group": GROUPS[1]})], ignore_index=True)
    t["version"] = t["name"].map(latest)
    info = {"p2": len(p2), "p2_in_v1": len(p2 & done_v1), "dependents_of_g1_outside_g1": len(dependents),
            "dependents_in_v1": len(dependents & done_v1)}
    return t.merge(a[["name", "created_year"]], on="name", how="left"), done_v1, info


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--registry", default=V3C.REGISTRY, help="registry base URL (tests)")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--workers", type=int,
                        help="threads (execution parameter; default [evidence.npm_user].workers = 8)")
    parser.add_argument("--stop-after-batches", type=int, help="stop after N new batches (tests)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    sec = cfg["evidence"]["npm_user"]
    root = resolve_root(args.root)
    check_fanin_population(root)
    require_stage(root, cfg, "03c_npm_user")
    out = G.ext_dir(root, cfg, STEP)
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    log = setup_logger("g1_npm_user", out / "npm_user.log")
    t, done_v1, info = targets(root, cfg)
    ua = user_agent()
    workers = args.workers or sec["workers"]
    log.info(f"_npmUser (G1 extension): {len(t):,} packages ({(t['group'] == GROUPS[0]).sum():,} P2, then "
             f"{(t['group'] == GROUPS[1]).sum():,} dependents of G1), {workers} threads. Log is blind.")

    def one(row):
        url = f"{args.registry.rstrip('/')}/{quote(row.name, safe='@/')}/{quote(str(row.version), safe='')}"
        res = fetch(url, V3C.manifest_handler, sec, ua)
        r = {"name": row.name, "group": row.group, "version": row.version, "status": res.status,
             "http_code": res.code, "attempts": res.attempts, "detail": res.detail,
             "publisher": None, "n_maintainers_manifest": None}
        if res.value:
            r.update(res.value)
        r["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return r

    size = sec["checkpoint_every"]
    done_before = sum(len(pd.read_parquet(p, columns=["name"])) for p in parts.glob("*.parquet"))
    new_batches, t0, last_log, done_now = 0, time.time(), time.time(), 0
    errors = {}
    interrupted = False
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for group in GROUPS:
            items = t[t["group"] == group].reset_index(drop=True)
            todo = [(i // size, items.iloc[i:i + size]) for i in range(0, len(items), size)
                    if not (parts / f"{group}_{i // size:05d}.parquet").exists()]
            log.info(f"Group {group}: {len(todo)} batches to do ({sum(len(b) for _, b in todo):,} packages).")
            for i, b in todo:
                rows = []
                for r in pool.map(one, b.itertuples(index=False)):
                    rows.append(r)
                    done_now += 1
                    if r["status"] != "ok":
                        errors[r["status"]] = errors.get(r["status"], 0) + 1
                    if time.time() - last_log >= 60:
                        rate = done_now / (time.time() - t0)
                        left = len(t) - done_before - done_now
                        log.info(f"{group}: {done_now:,} this session | {rate:.1f} pkg/s | "
                                 f"ETA {left / max(rate, 1e-9) / 3600:.1f} h | errors {errors}")
                        last_log = time.time()
                atomic_parquet(pd.DataFrame(rows), parts / f"{group}_{i:05d}.parquet")
                new_batches += 1
                if args.stop_after_batches and new_batches >= args.stop_after_batches:
                    raise StopIteration
    except (KeyboardInterrupt, StopIteration) as e:
        interrupted = True
        pool.shutdown(wait=False, cancel_futures=True)
        log.info("Stopped: finished batches are saved. Run the same command to resume." if
                 isinstance(e, KeyboardInterrupt) else "Stopped after the requested batches.")
    else:
        pool.shutdown(wait=True)
    if args.retry_errors and not interrupted:
        for path in sorted(parts.glob("*.parquet")):
            df = pd.read_parquet(path)
            bad = df["status"].isin(V3C.ERROR_STATUSES)
            if bad.any():
                with ThreadPoolExecutor(max_workers=workers) as p2:
                    redo = pd.DataFrame(list(p2.map(one, df[bad].itertuples(index=False))))
                df = pd.concat([df[~bad], redo]).sort_values("name")
                atomic_parquet(df.reset_index(drop=True), path)
                log.info(f"Retried {len(redo)} packages in {path.name}.")
    finish_stage(root, cfg, t, done_v1, info, parts, out, protocol, log, workers, bool(args.workers))
    if interrupted:
        sys.exit(130)


def finish_stage(root, cfg, t, done_v1, info, parts, out, protocol, log, workers, from_cli):
    P = paths(root)
    run = Run("g1_2c_npm_user", __file__, out, protocol,
              params={"label": G.LABEL, **cfg["evidence"]["npm_user"], "groups": list(GROUPS),
                      "workers_used": workers, "workers_from_command_line": from_cli},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop", "fanin_clean", "flags")})
    files = sorted(parts.glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else \
        pd.DataFrame(columns=["name", "group", "status", "publisher"])
    df = df.sort_values("name").reset_index(drop=True)
    complete = len(df) == len(t)
    atomic_parquet(df, out / "npm_user.parquet")
    ref_year = cfg["population"]["reference_before_year"]
    cov = []
    for group in GROUPS:
        for label, sel in (("todos", t["group"] == group),
                           (f"antes de {ref_year}", (t["group"] == group) & (t["created_year"] < ref_year))):
            names = set(t.loc[sel, "name"])
            got = df[df["name"].isin(names)]
            ok = int((got["status"] == "ok").sum())
            cov.append({"grupo": group, "creados": label, "paquetes": len(names), "descargados": len(got),
                        "con_publicador": ok, "cobertura": ok / len(names) if names else float("nan")})
    cov = pd.DataFrame(cov)
    cov.to_csv(out / "cobertura.csv", index=False, encoding="utf-8")
    run.counts.update({"targets": len(t), "processed": len(df), **{f"list_{k}": v for k, v in info.items()},
                       **{f"status_{k}": int(v) for k, v in df["status"].value_counts().items()}})
    run.check("Una fila por paquete procesado, sin repetidos", df["name"].is_unique, f"{n_es(len(df))} filas")
    run.check("Ninguno de la lista estaba ya en 3c de v1", not (set(t["name"]) & done_v1))
    run.check("Ninguna columna guarda emails", not any("mail" in c for c in df.columns))
    run.check("Los estados suman lo procesado", int(df["status"].value_counts().sum()) == len(df))
    run.check("Todos los procesados son de la lista", set(df["name"]) <= set(t["name"]))
    L = ["# Extensión a G1, paso 2c: cuenta publicadora (_npmUser), cobertura\n", f"> {G.LABEL}\n",
         "Mismo método que la etapa 3c (versión del snapshot, mismos parámetros); solo los paquetes que 3c no "
         "descargó: los P2 y los dependientes de G1 fuera de G1. Este reporte es ciego: no dice cuántas cuentas "
         "publican en ráfaga. Eso se informa en el paso 3.\n",
         md_table(["Grupo", "Creados", "Paquetes", "Descargados", "Con publicador", "Cobertura"],
                  [[r["grupo"], r["creados"], n_es(r["paquetes"]), n_es(r["descargados"]),
                    n_es(r["con_publicador"]), p_es(r["cobertura"])] for _, r in cov.iterrows()]),
         f"Completo: {'sí' if complete else 'no (parcial)'}.\n", run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))
    status = ("ok" if run.all_ok else "failed") if complete else ("partial" if run.all_ok else "failed")
    run.write(status)
    log.info(f"Step g1 2c: {status}. Processed {len(df):,} of {len(t):,}.")
    if status == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
