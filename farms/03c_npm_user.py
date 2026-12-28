#!/usr/bin/env python3
"""
03c_npm_user.py -- Stage 3c: the account that published the snapshot version
(_npmUser) of every G3 clean package and of its dependents in A (protocol section 8).
Evidence only: never used by the rule. The e-mail is never stored.

Order is deterministic: first G3 (by name), then the dependents (by name). Resumable in
batches (parts/<group>_NNNNN.parquet). If the run is stopped and not resumed, the stage
stays 'partial' and stage 4 uses what was downloaded, reporting coverage by type.
The log is blind: progress and errors only.

Input : data/pasada2/*.jsonl (versions and dependents), data/fanin_population, fanin_clean,
        data/07_inclusion_packages/inclusion_flags.parquet
Output: <out_dir>/03c_npm_user/npm_user.parquet, cobertura.csv, reporte.md, npm_user.log,
        run_metadata.json

Run after stage 3a has finished:
    python -u farms/03c_npm_user.py [--root PATH] [--retry-errors] [--workers N]
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import pandas as pd

from common import (CorruptBody, Run, atomic_parquet, atomic_write_text, base_parser, check_fanin_population, fetch,
                    g3_clean, input_info, iter_pass2, load_config, md_table, n_es, p_es, paths, population_a,
                    resolve_root, setup_logger, stage_dir, user_agent, verify_protocol)

REGISTRY = "https://registry.npmjs.org"
ERROR_STATUSES = ("http_error", "network_error", "corrupt")


def manifest_handler(resp):
    try:
        d = json.loads(resp.read().decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise CorruptBody(f"{type(e).__name__}: {e}")
    user = d.get("_npmUser") or {}
    return {"publisher": user.get("name") if isinstance(user, dict) else None,
            "n_maintainers_manifest": len(d.get("maintainers") or [])}


def targets(root):
    a = population_a(root)
    a_names = set(a["name"])
    g3 = set(g3_clean(root)["name"])
    latest, dependents = {}, set()
    for name, d in iter_pass2(root):
        if "error" in d or d.get("sin_version") or name not in a_names:
            continue
        latest.setdefault(name, d.get("latest"))
        if name not in g3 and any(x.strip().lower() in g3 for x in d.get("deps") or []
                                  if x.strip().lower() != name):
            dependents.add(name)
    t = pd.DataFrame({"name": sorted(g3), "group": "g3"})
    t = pd.concat([t, pd.DataFrame({"name": sorted(dependents), "group": "dependents"})], ignore_index=True)
    t["version"] = t["name"].map(latest)
    return t.merge(a[["name", "created_year"]], on="name", how="left")


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--registry", default=REGISTRY, help="registry base URL (tests)")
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
    out = stage_dir(root, cfg, "03c_npm_user")
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    log = setup_logger("npm_user", out / "npm_user.log")
    t = targets(root)
    ua = user_agent()
    log.info(f"_npmUser: {len(t):,} packages ({(t['group'] == 'g3').sum():,} G3, then "
             f"{(t['group'] == 'dependents').sum():,} dependents), {args.workers or sec['workers']} threads. "
             "Log is blind.")

    def one(row):
        url = f"{args.registry.rstrip('/')}/{quote(row.name, safe='@/')}/{quote(str(row.version), safe='')}"
        res = fetch(url, manifest_handler, sec, ua)
        r = {"name": row.name, "group": row.group, "version": row.version, "status": res.status,
             "http_code": res.code, "attempts": res.attempts, "detail": res.detail,
             "publisher": None, "n_maintainers_manifest": None}
        if res.value:
            r.update(res.value)
        r["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return r

    size = sec["checkpoint_every"]
    workers = args.workers or sec["workers"]
    done_before = sum(len(pd.read_parquet(p, columns=["name"])) for p in parts.glob("*.parquet"))
    new_batches, t0, last_log, done_now = 0, time.time(), time.time(), 0
    errors = {}
    interrupted = False
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        for group in sec["order"]:
            items = t[t["group"] == group].reset_index(drop=True)
            todo = [(i // size, items.iloc[i:i + size]) for i in range(0, len(items), size)
                    if not (parts / f"{group}_{i // size:05d}.parquet").exists()]
            remaining = sum(len(b) for _, b in todo)
            log.info(f"Group {group}: {len(todo)} batches to do ({remaining:,} packages).")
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
            bad = df["status"].isin(ERROR_STATUSES)
            if bad.any():
                with ThreadPoolExecutor(max_workers=workers) as p2:
                    redo = pd.DataFrame(list(p2.map(one, df[bad].itertuples(index=False))))
                df = pd.concat([df[~bad], redo]).sort_values("name")
                atomic_parquet(df.reset_index(drop=True), path)
                log.info(f"Retried {len(redo)} packages in {path.name}.")
    finish_stage(root, cfg, t, parts, out, protocol, log, workers, bool(args.workers))
    if interrupted:
        sys.exit(130)


def finish_stage(root, cfg, t, parts, out, protocol, log, workers, from_cli):
    run = Run("03c_npm_user", __file__, out, protocol,
              params={**cfg["evidence"]["npm_user"], "workers_used": workers, "workers_from_command_line": from_cli},
              inputs={k: input_info(paths(root)[k]) for k in ("pass2", "fanin_pop", "fanin_clean", "flags")})
    files = sorted(parts.glob("*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else \
        pd.DataFrame(columns=["name", "group", "status", "publisher"])
    df = df.sort_values("name").reset_index(drop=True)
    complete = len(df) == len(t)
    atomic_parquet(df, out / "npm_user.parquet")
    ref_year = cfg["population"]["reference_before_year"]
    cov = []
    for group in ("g3", "dependents"):
        for label, sel in (("todos", t["group"] == group),
                           (f"antes de {ref_year}", (t["group"] == group) & (t["created_year"] < ref_year))):
            names = set(t.loc[sel, "name"])
            got = df[df["name"].isin(names)]
            ok = int((got["status"] == "ok").sum())
            cov.append({"grupo": group, "creados": label, "paquetes": len(names), "descargados": len(got),
                        "con_publicador": ok, "cobertura": ok / len(names) if names else float("nan")})
    cov = pd.DataFrame(cov)
    cov.to_csv(out / "cobertura.csv", index=False, encoding="utf-8")
    run.counts.update({"targets": len(t), "processed": len(df),
                       **{f"status_{k}": int(v) for k, v in df["status"].value_counts().items()}})
    run.check("Una fila por paquete procesado, sin repetidos", df["name"].is_unique, f"{n_es(len(df))} filas")
    run.check("Ninguna columna guarda emails", not any("mail" in c for c in df.columns))
    run.check("Los estados suman lo procesado", int(df["status"].value_counts().sum()) == len(df))
    L = ["# Etapa 3c: cuenta publicadora (_npmUser), cobertura\n",
         "Este reporte es ciego: no dice cuántas cuentas publican en ráfaga. Eso se informa en la etapa 4.\n",
         md_table(["Grupo", "Creados", "Paquetes", "Descargados", "Con publicador", "Cobertura"],
                  [[r["grupo"], r["creados"], n_es(r["paquetes"]), n_es(r["descargados"]),
                    n_es(r["con_publicador"]), p_es(r["cobertura"])] for _, r in cov.iterrows()]),
         f"Completo: {'sí' if complete else 'no (parcial)'}.\n", run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))
    status = ("ok" if run.all_ok else "failed") if complete else ("partial" if run.all_ok else "failed")
    run.write(status)
    log.info(f"Stage 03c: {status}. Processed {len(df):,} of {len(t):,}.")
    if status == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
