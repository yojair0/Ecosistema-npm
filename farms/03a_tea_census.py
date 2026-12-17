#!/usr/bin/env python3
"""
03a_tea_census.py -- Stage 3a: census of tea.yaml in the current version of every
G3 clean package (protocol section 8). Evidence only: never used by the rule.

Each tarball is streamed (tarfile mode 'r|gz'): only the member names are read, plus
tea.yaml (at most max_tea_bytes) when it exists. Nothing is extracted or saved.
Two passes, both part of the census: the main pass (unpacked <= 50 MB or unknown),
then the final pass (unpacked > 50 MB) with fewer threads.

Resumable: results are written in batches (parts/<pass>_NNNNN.parquet); rerunning the
same command skips finished batches. Ctrl+C keeps every finished batch. The log is
blind: it reports progress and errors, never how many packages have tea.yaml.

Input : data/fanin_population/fanin_population.parquet (tarball, latest_p2),
        data/exploration/fanin_clean/fanin_clean.parquet,
        data/07_inclusion_packages/population_with_families.parquet (unpacked)
Output: <out_dir>/03a_tea/tea.parquet, reporte.md, cobertura.csv, tea_census.log,
        run_metadata.json

    python -u farms/03a_tea_census.py [--root PATH] [--pass all|main|final]
                                      [--retry-errors] [--workers N] [--workers-final N]

--workers and --workers-final are execution parameters (threads), not rules of the study:
they do not touch config.toml or its hash, and the values used go to run_metadata.json.
"""
import gzip
import hashlib
import re
import shutil
import sys
import tarfile
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from common import (CorruptBody, Run, atomic_parquet, atomic_write_text, base_parser, check_fanin_population, fetch,
                    g3_clean, input_info, load_config, md_table, n_es, p_es, paths, resolve_root, setup_logger,
                    stage_dir, user_agent, verify_protocol)

ADDRESS = re.compile(rb"0x[0-9a-fA-F]{40}")
ERROR_STATUSES = ("http_error", "network_error")


class Counting:
    """File-like wrapper that counts the bytes read from the response."""

    def __init__(self, raw):
        self.raw, self.n = raw, 0

    def read(self, size=-1):
        b = self.raw.read(size)
        self.n += len(b)
        return b


def tar_handler(filenames, max_bytes):
    names_lower = {f.lower() for f in filenames}

    def handle(resp):
        w = Counting(resp)
        n_files, tops = 0, set()
        tea_root = tea_any = False
        tea_path = tea_sha = tea_addr = None
        try:
            with tarfile.open(fileobj=w, mode="r|gz") as tf:
                for m in tf:
                    n_files += 1
                    parts = m.name.split("/")
                    tops.add(parts[0])
                    if parts[-1].lower() in names_lower and m.isfile():
                        root_level = len(parts) == 2
                        if (root_level and not tea_root) or tea_path is None:
                            data = tf.extractfile(m).read(max_bytes)
                            tea_path, tea_sha = m.name, hashlib.sha256(data).hexdigest()
                            hit = ADDRESS.search(data)
                            tea_addr = hit.group(0).decode() if hit else None
                        tea_any = True
                        tea_root = tea_root or root_level
        except (tarfile.TarError, zlib.error, EOFError, gzip.BadGzipFile, ValueError) as e:
            raise CorruptBody(f"{type(e).__name__}: {e}")
        return {"n_files": n_files, "top_dir": ",".join(sorted(tops))[:200], "tea_root": tea_root,
                "tea_any_depth": tea_any, "tea_path": tea_path, "tea_sha256": tea_sha,
                "tea_address": tea_addr, "bytes_read": w.n}
    return handle


def targets(root, cfg):
    P = paths(root)
    g3 = g3_clean(root)[["name"]]
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "latest_p2", "tarball"])
    un = pd.read_parquet(P["pop_a"], columns=["name", "unpacked"])
    t = g3.merge(fp, on="name", how="left").merge(un, on="name", how="left")
    large = t["unpacked"] > cfg["evidence"]["tea"]["large_unpacked_bytes"]
    t["pass"] = large.map({True: "final", False: "main"})
    return t.sort_values(["pass", "name"], key=lambda s: s.map({"main": 0, "final": 1}) if s.name == "pass"
                         else s).reset_index(drop=True)


def batches(t, pass_name, size):
    items = t[t["pass"] == pass_name].reset_index(drop=True)
    return [(i // size, items.iloc[i:i + size]) for i in range(0, len(items), size)]


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--pass", dest="which", choices=["all", "main", "final"], default="all")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--workers", type=int,
                        help="threads of the main pass (execution parameter; default [evidence.tea].workers = 8)")
    parser.add_argument("--workers-final", type=int,
                        help="threads of the final pass (default [evidence.tea].large_workers = 2)")
    parser.add_argument("--stop-after-batches", type=int, help="stop after N new batches (tests)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    sec = cfg["evidence"]["tea"]
    root = resolve_root(args.root)
    check_fanin_population(root)
    out = stage_dir(root, cfg, "03a_tea")
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    log = setup_logger("tea", out / "tea_census.log")
    free_gb = shutil.disk_usage(root).free / 1e9
    if free_gb < sec["min_free_disk_gb"]:
        sys.exit(f"Only {free_gb:.1f} GB free; at least {sec['min_free_disk_gb']} GB are required.")
    t = targets(root, cfg)
    ua = user_agent()
    handler = tar_handler(sec["filenames"], sec["max_tea_bytes"])
    total = len(t)
    log.info(f"Census of tea.yaml: {total:,} G3 packages ({(t['pass'] == 'main').sum():,} main pass, "
             f"{(t['pass'] == 'final').sum():,} final pass). Free disk {free_gb:.1f} GB. Log is blind.")

    def one(row, pass_name):
        if not isinstance(row.tarball, str) or not row.tarball:
            r = {"status": "no_tarball", "http_code": None, "attempts": 0}
        else:
            res = fetch(row.tarball, handler, sec, ua)
            r = {"status": res.status, "http_code": res.code, "attempts": res.attempts, "detail": res.detail}
            if res.value:
                r.update(res.value)
        return {"name": row.name, "pass": pass_name, "version": row.latest_p2, "tarball": row.tarball,
                "unpacked": row.unpacked, **r, "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}

    columns = ["name", "pass", "version", "tarball", "unpacked", "status", "http_code", "attempts", "detail",
               "n_files", "top_dir", "tea_root", "tea_any_depth", "tea_path", "tea_sha256", "tea_address",
               "bytes_read", "checked_at"]
    passes = ["main", "final"] if args.which == "all" else [args.which]
    new_batches, t0, last_log, done_now, bytes_now = 0, time.time(), time.time(), 0, 0
    errors = {}
    stop = False
    for pass_name in passes:
        workers = (args.workers_final or sec["large_workers"]) if pass_name == "final" else \
            (args.workers or sec["workers"])
        todo = [(i, b) for i, b in batches(t, pass_name, sec["checkpoint_every"])
                if not (parts / f"{pass_name}_{i:05d}.parquet").exists()]
        remaining = sum(len(b) for _, b in todo)
        log.info(f"Pass {pass_name}: {len(todo)} batches to do ({remaining:,} packages), {workers} threads.")
        pool = ThreadPoolExecutor(max_workers=workers)
        try:
            for i, b in todo:
                rows = []
                for r in pool.map(lambda row: one(row, pass_name), b.itertuples(index=False)):
                    rows.append(r)
                    done_now += 1
                    bytes_now += r.get("bytes_read") or 0
                    if r["status"] != "ok":
                        errors[r["status"]] = errors.get(r["status"], 0) + 1
                    if time.time() - last_log >= 60:
                        el = time.time() - t0
                        rate = done_now / el
                        log.info(f"{pass_name}: {done_now:,}/{remaining:,} this session | {rate:.1f} pkg/s | "
                                 f"{bytes_now / el / 1e6:.2f} MB/s | ETA {(remaining - done_now) / max(rate, 1e-9) / 3600:.1f} h"
                                 f" | errors {errors}")
                        last_log = time.time()
                atomic_parquet(pd.DataFrame(rows, columns=columns), parts / f"{pass_name}_{i:05d}.parquet")
                new_batches += 1
                if args.stop_after_batches and new_batches >= args.stop_after_batches:
                    stop = True
                    break
        except KeyboardInterrupt:
            pool.shutdown(wait=False, cancel_futures=True)
            log.info("Interrupted: finished batches are saved. Run the same command to resume.")
            sys.exit(130)
        pool.shutdown(wait=True)
        if stop:
            break
        remaining = 0
        done_now = 0
        t0 = time.time()

    if args.retry_errors:
        retry_errors(parts, one, sec, args, log)

    finish_stage(root, cfg, t, parts, out, protocol, log, args, stop)


def retry_errors(parts, one, sec, args, log):
    for path in sorted(parts.glob("*.parquet")):
        df = pd.read_parquet(path)
        bad = df["status"].isin(ERROR_STATUSES)
        if not bad.any():
            continue
        pass_name = path.stem.split("_")[0]
        rows = df[bad][["name", "version", "tarball", "unpacked"]].rename(columns={"version": "latest_p2"})
        with ThreadPoolExecutor(max_workers=args.workers or sec["workers"]) as pool:
            redo = list(pool.map(lambda row: one(row, pass_name), rows.itertuples(index=False)))
        redo = pd.DataFrame(redo).set_index("name")
        df = df.set_index("name")
        df.loc[redo.index, redo.columns] = redo
        atomic_parquet(df.reset_index()[list(pd.read_parquet(path).columns)], path)
        log.info(f"Retried {len(redo)} packages in {path.name}.")


def finish_stage(root, cfg, t, parts, out, protocol, log, args, stopped):
    sec = cfg["evidence"]["tea"]
    run = Run("03a_tea", __file__, out, protocol,
              params={"pass": args.which, "workers_main": args.workers or sec["workers"],
                      "workers_final": args.workers_final or sec["large_workers"],
                      "workers_from_command_line": bool(args.workers or args.workers_final), **sec},
              inputs={k: input_info(paths(root)[k]) for k in ("fanin_pop", "fanin_clean", "pop_a")})
    expected = {}
    for pass_name in ("main", "final"):
        n = len(batches(t, pass_name, cfg["evidence"]["tea"]["checkpoint_every"]))
        expected[pass_name] = [parts / f"{pass_name}_{i:05d}.parquet" for i in range(n)]
    done = {p: all(f.exists() for f in fs) for p, fs in expected.items()}
    files = [f for fs in expected.values() for f in fs if f.exists()]
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else \
        pd.DataFrame(columns=["name", "pass", "status"])
    df = df.sort_values("name").reset_index(drop=True)
    complete = all(done.values())
    run.counts.update({"g3_packages": len(t), "processed": len(df),
                       "main_pass_complete": done["main"], "final_pass_complete": done["final"],
                       **{f"status_{k}": int(v) for k, v in df["status"].value_counts().items()}})
    if complete:
        run.check("Una fila por paquete de G3", len(df) == len(t) and df["name"].is_unique
                  and set(df["name"]) == set(t["name"]), f"{n_es(len(df))} filas para {n_es(len(t))} paquetes")
        run.check("Los estados suman el total", int(df["status"].value_counts().sum()) == len(t))
        final = set(t.loc[t["pass"] == "final", "name"])
        run.check("Los paquetes de más de 50 MB se procesaron en el pase final",
                  set(df.loc[df["pass"] == "final", "name"]) == final, f"{n_es(len(final))} en el pase final")
        atomic_parquet(df, out / "tea.parquet")
    cov = df.groupby(["pass", "status"]).size().reset_index(name="paquetes") if len(df) else pd.DataFrame()
    cov.to_csv(out / "cobertura.csv", index=False, encoding="utf-8")
    L = ["# Etapa 3a: censo de tea.yaml (cobertura)\n",
         "Este reporte es ciego: dice cuántos paquetes se pudieron revisar, no cuántos tienen tea.yaml. "
         "Eso se informa en la etapa 4.\n",
         md_table(["Pase", "Estado", "Paquetes"],
                  [[r["pass"], r["status"], n_es(r["paquetes"])] for _, r in cov.iterrows()]) if len(cov) else "",
         f"Pase principal completo: {'sí' if done['main'] else 'no'}. Pase final completo: "
         f"{'sí' if done['final'] else 'no'}.\n",
         run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))
    status = ("ok" if run.all_ok else "failed") if complete else "partial"
    run.write(status)
    log.info(f"Stage 03a: {status}. Processed {len(df):,} of {len(t):,}.")
    if status == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
