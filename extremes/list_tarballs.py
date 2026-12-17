#!/usr/bin/env python3
"""
list_tarballs.py -- part 2 (download) of the extremes study: the list of files of every tarball in
data/extremes/1_definition/download_sample.csv. Refuses to run unless the definitions are frozen.

Each tarball is read in streaming (tarfile mode 'r|gz'); nothing is extracted or written. Per member: path,
size and member type; per regular file also an 8-byte blake2b hash of its content (computed in memory) and,
for the package.json at the root of a package copied under node_modules/, its "version" (at most 64 KB read in
memory). Two passes: the main pass, then the tarballs with unpacked > 50 MB with fewer threads. Results are
written in batches of 2,000 (parts/<pass>_NNNNN_{files,packages}.parquet); rerunning the same command skips
finished batches, and Ctrl+C keeps them.

Reuses fetch() (retries, Retry-After, 404 without retry), user_agent() and the [evidence.tea] retry parameters
of farms/, and the Counting wrapper of farms/03a_tea_census.py.

Output: data/extremes/2_listing/ (files.parquet, packages.parquet, coverage.csv, report.md, listing.log,
        run_metadata.json)

    python -u extremes/list_tarballs.py [--workers 16] [--workers-final 2] [--retry-errors]
"""
import argparse
import gzip
import hashlib
import shutil
import sys
import tarfile
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ext_common as E  # noqa: E402
import rules as R  # noqa: E402
from common import (CorruptBody, Run, atomic_parquet, atomic_write_text, fetch, input_info, load_config,  # noqa: E402
                    md_table, resolve_root, setup_logger, user_agent)
from ext_common import checks_md, n_en  # noqa: E402
from g1_common import load_script  # noqa: E402

REGISTRY = "https://registry.npmjs.org"
BATCH = 2000
MIN_FREE_GB = 5
ERROR_STATUSES = ("http_error", "network_error")
FILE_COLS = ["name", "version", "path", "size", "kind", "hash", "nm_version"]
PKG_COLS = ["name", "version", "groups", "pass", "url", "unpacked", "status", "http_code", "attempts", "detail",
            "n_members", "n_files", "bytes_files", "bytes_read", "checked_at"]


def member_kind(m):
    if m.isfile():
        return "file"
    if m.isdir():
        return "dir"
    if m.issym():
        return "symlink"
    if m.islnk():
        return "link"
    return "other"


def list_handler(counting):
    """handler(resp) -> {'members': [(path, size, kind, hash, nm_version)], 'bytes_read': n}."""
    def handle(resp):
        w = counting(resp)
        rows = []
        try:
            with tarfile.open(fileobj=w, mode="r|gz") as tf:
                for m in tf:
                    kind = member_kind(m)
                    h = ver = None
                    if kind == "file":
                        fobj = tf.extractfile(m)
                        hb = hashlib.blake2b(digest_size=8)
                        nm = R.is_nm_manifest(m.name)
                        head = b""
                        while True:
                            chunk = fobj.read(1 << 20)
                            if not chunk:
                                break
                            hb.update(chunk)
                            if nm and len(head) < R.NM_JSON_MAX:
                                head += chunk[:R.NM_JSON_MAX - len(head)]
                        h = hb.hexdigest()
                        if nm:
                            ver = R.nm_version(head)
                    rows.append((m.name, int(m.size), kind, h, ver))
        except (tarfile.TarError, zlib.error, EOFError, gzip.BadGzipFile, ValueError) as e:
            raise CorruptBody(f"{type(e).__name__}: {e}")
        return {"members": rows, "bytes_read": w.n}
    return handle


def batches(dl, pass_name):
    items = dl[dl["pass"] == pass_name].reset_index(drop=True)
    return [(i // BATCH, items.iloc[i:i + BATCH]) for i in range(0, len(items), BATCH)]


def part_paths(parts, pass_name, i):
    return parts / f"{pass_name}_{i:05d}_files.parquet", parts / f"{pass_name}_{i:05d}_packages.parquet"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--workers", type=int, default=16, help="threads of the main pass (default 16)")
    parser.add_argument("--workers-final", type=int, default=2, help="threads of the final pass (default 2)")
    parser.add_argument("--retry-errors", action="store_true", help="retry the network and HTTP errors at the end")
    parser.add_argument("--stop-after-batches", type=int, help="stop after N new batches (tests)")
    parser.add_argument("--base-url", help="replace https://registry.npmjs.org in the URLs (tests)")
    args = parser.parse_args()
    root = resolve_root(args.root)
    frozen = E.verify_definitions(root)
    sec = load_config()["evidence"]["tea"]
    counting = load_script(HERE.parent / "farms" / "03a_tea_census.py", "v1_tea").Counting
    out = root / E.D2_LIST
    parts = out / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    log = setup_logger("extremes_list", out / "listing.log")
    free_gb = shutil.disk_usage(root).free / 1e9
    if free_gb < MIN_FREE_GB:
        sys.exit(f"Only {free_gb:.1f} GB free; at least {MIN_FREE_GB} are needed.")
    dl = pd.read_csv(root / E.DOWNLOAD, keep_default_na=False, na_values=[""], dtype={"name": str, "version": str})
    if args.base_url:
        dl["url"] = dl["url"].str.replace(REGISTRY, args.base_url.rstrip("/"), regex=False)
    ua = user_agent()
    handler = list_handler(counting)
    log.info(f"Listing {len(dl):,} tarballs ({(dl['pass'] == 'main').sum():,} main pass, "
             f"{(dl['pass'] == 'final').sum():,} final pass). Free disk {free_gb:.1f} GB.")

    def one(row):
        """row: a dict (itertuples cannot be used: 'pass' is a Python keyword)."""
        res = fetch(row["url"], handler, sec, ua)
        members = res.value["members"] if res.value else []
        files = [m for m in members if m[2] == "file"]
        pkg = {"name": row["name"], "version": row["version"], "groups": row["groups"], "pass": row["pass"],
               "url": row["url"], "unpacked": row["unpacked"], "status": res.status, "http_code": res.code,
               "attempts": res.attempts, "detail": res.detail, "n_members": len(members) if res.value else None,
               "n_files": len(files) if res.value else None,
               "bytes_files": sum(m[1] for m in files) if res.value else None,
               "bytes_read": res.value["bytes_read"] if res.value else None,
               "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        return pkg, [(row["name"], row["version"], *m) for m in members]

    def write_batch(pass_name, i, results):
        fa, fp = part_paths(parts, pass_name, i)
        files = pd.DataFrame([r for _, rs in results for r in rs], columns=FILE_COLS)
        atomic_parquet(files, fa)
        atomic_parquet(pd.DataFrame([p for p, _ in results], columns=PKG_COLS), fp)

    new_batches, stop = 0, False
    for pass_name in ("main", "final"):
        workers = args.workers_final if pass_name == "final" else args.workers
        todo = [(i, b) for i, b in batches(dl, pass_name) if not part_paths(parts, pass_name, i)[1].exists()]
        remaining = sum(len(b) for _, b in todo)
        log.info(f"Pass {pass_name}: {len(todo)} batches to do ({remaining:,} tarballs), {workers} threads.")
        t0, last, done, nbytes, errors = time.time(), time.time(), 0, 0, {}
        pool = ThreadPoolExecutor(max_workers=workers)
        try:
            for i, b in todo:
                results = []
                for pkg, rows in pool.map(one, b.to_dict("records")):
                    results.append((pkg, rows))
                    done += 1
                    nbytes += pkg["bytes_read"] or 0
                    if pkg["status"] != "ok":
                        errors[pkg["status"]] = errors.get(pkg["status"], 0) + 1
                    if time.time() - last >= 60:
                        el = time.time() - t0
                        rate = done / el
                        log.info(f"{pass_name}: {done:,}/{remaining:,} | {rate:.2f} tarballs/s | "
                                 f"{nbytes / el / 1e6:.1f} MB/s | ETA {(remaining - done) / max(rate, 1e-9) / 60:.0f} min"
                                 f" | errors {errors}")
                        last = time.time()
                write_batch(pass_name, i, results)
                el = time.time() - t0
                log.info(f"{pass_name}: batch {i} saved ({done:,}/{remaining:,}, {done / max(el, 1e-9):.2f} tarballs/s, "
                         f"{nbytes / max(el, 1e-9) / 1e6:.1f} MB/s, errors {errors})")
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

    if args.retry_errors and not stop:
        for pass_name in ("main", "final"):
            for i, _ in batches(dl, pass_name):
                fa, fp = part_paths(parts, pass_name, i)
                if not fp.exists():
                    continue
                pk = pd.read_parquet(fp)
                bad = pk["status"].isin(ERROR_STATUSES)
                if not bad.any():
                    continue
                rows = dl.set_index(["name", "version"]).loc[list(zip(pk.loc[bad, "name"], pk.loc[bad, "version"]))]
                rows = rows.reset_index()
                with ThreadPoolExecutor(max_workers=args.workers_final if pass_name == "final" else args.workers) as p:
                    redo = list(p.map(one, rows.to_dict("records")))
                old = pd.read_parquet(fa)
                keys = set(zip(rows["name"], rows["version"]))
                keep_f = [k not in keys for k in zip(old["name"], old["version"])]
                keep_p = [k not in keys for k in zip(pk["name"], pk["version"])]
                files = pd.concat([old[keep_f], pd.DataFrame([r for _, rs in redo for r in rs], columns=FILE_COLS)],
                                  ignore_index=True)
                pk = pd.concat([pk[keep_p], pd.DataFrame([p for p, _ in redo], columns=PKG_COLS)], ignore_index=True)
                atomic_parquet(files, fa)
                atomic_parquet(pk[PKG_COLS], fp)
                log.info(f"Retried {len(redo)} tarballs in {fp.name}.")

    finish_stage(root, dl, parts, out, frozen, args, log, stop)


def finish_stage(root, dl, parts, out, frozen, args, log, stopped):
    run = Run("extremes_2_listing", __file__, out, {},
              params={"workers": args.workers, "workers_final": args.workers_final, "batch": BATCH,
                      "base_url": args.base_url, **frozen},
              inputs={"download_sample": input_info(root / E.DOWNLOAD)})
    expected = {p: [part_paths(parts, p, i)[1] for i, _ in batches(dl, p)] for p in ("main", "final")}
    done = {p: all(f.exists() for f in fs) for p, fs in expected.items()}
    pk_files = [f for fs in expected.values() for f in fs if f.exists()]
    pk = pd.concat([pd.read_parquet(f) for f in pk_files], ignore_index=True) if pk_files else \
        pd.DataFrame(columns=PKG_COLS)
    complete = all(done.values())
    status_counts = pk["status"].value_counts().to_dict() if len(pk) else {}
    run.counts = {"tarballs": len(dl), "processed": len(pk), "main_pass_complete": done["main"],
                  "final_pass_complete": done["final"], "statuses": status_counts}
    if complete:
        fa = [part_paths(parts, p, i)[0] for p in ("main", "final") for i, _ in batches(dl, p)]
        files = pd.concat([pd.read_parquet(f) for f in fa], ignore_index=True)
        pk = pk.sort_values(["name", "version"]).reset_index(drop=True)
        files = files.sort_values(["name", "version", "path"], kind="stable").reset_index(drop=True)
        keys_dl = set(zip(dl["name"], dl["version"]))
        keys_pk = list(zip(pk["name"], pk["version"]))
        run.check("One row per name-version pair of the list", len(keys_pk) == len(set(keys_pk)) and
                  set(keys_pk) == keys_dl, f"{n_en(len(pk))} rows for {n_en(len(dl))} pairs")
        run.check("The statuses add up to the total", sum(status_counts.values()) == len(dl), str(status_counts))
        final = set(zip(dl.loc[dl["pass"] == "final", "name"], dl.loc[dl["pass"] == "final", "version"]))
        run.check("Those over 50 MB were listed in the final pass",
                  set(zip(pk.loc[pk["pass"] == "final", "name"], pk.loc[pk["pass"] == "final", "version"])) == final,
                  f"{n_en(len(final))} in the final pass")
        ok = pk[pk["status"] == "ok"]
        n_by = files[files["kind"] == "file"].groupby(["name", "version"]).size()
        got = [int(n_by.get((n, v), 0)) for n, v in zip(ok["name"], ok["version"])]
        run.check("The listed files add up to what each package says", got == [int(x) for x in ok["n_files"]])
        run.check("No column stores file contents", set(files.columns) == set(FILE_COLS), ", ".join(files.columns))
        atomic_parquet(files, out / "files.parquet")
        atomic_parquet(pk, out / "packages.parquet")
        run.counts.update({"files": int((files["kind"] == "file").sum()), "members": len(files)})
    cov = pk.groupby(["pass", "status"]).size().reset_index(name="tarballs") if len(pk) else pd.DataFrame()
    cov.to_csv(out / "coverage.csv", index=False, encoding="utf-8")
    L = ["# Point 3, listing of the tarballs (coverage)\n",
         "Read in streaming only: no file of the packages was extracted or stored.\n",
         md_table(["Pass", "Status", "Tarballs"], [[r["pass"], r["status"], n_en(r["tarballs"])]
                                                  for _, r in cov.iterrows()]) if len(cov) else "",
         f"Main pass complete: {'yes' if done['main'] else 'no'}. Final pass complete: "
         f"{'yes' if done['final'] else 'no'}.\n", checks_md(run)]
    atomic_write_text(out / "report.md", "\n".join(L))
    status = ("ok" if run.all_ok else "failed") if complete else "partial"
    run.write(status)
    log.info(f"Listing: {status}. Processed {len(pk):,} of {len(dl):,}.")
    if status == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
