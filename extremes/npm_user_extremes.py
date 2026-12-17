#!/usr/bin/env python3
"""
npm_user_extremes.py -- publishing account (_npmUser of the snapshot version) of the packages of the extremes
study that no earlier download covers. Only the account name is stored, never the e-mail. Refuses to run unless
the definitions are frozen.

Targets: the packages listed for download (groups A, B and C of 1_definition/download_sample.csv) and the
extremes with Fan-In > 0 (by size, files or Fan-In, and those backfilled from 3a/2a), minus those with an
observed account in 3c, 2c, npm_user_zero or npm_user_v2, and minus those that already answered ok without
_npmUser (not observable; not asked again). Group "retry": listed before without an account (e.g. 404);
"missing": never asked. 3c and 2c are only read; the retry goes to this new folder.
Version: the snapshot version from the tarball URL (as 3c and AA.6), with the name spelled as the registry
spells it (registry_name).

Reuses version_from_tarball and registry_name from strata_relations/sample_zero_npm_user.py, fetch() and
user_agent() from farms/common.py and manifest_handler() from farms/03c_npm_user.py, with the
[evidence.npm_user] parameters of farms/config.toml.

Output: data/extremes/2_accounts/ (npm_user.parquet, npm_user.log, run_metadata.json)

    python -u extremes/npm_user_extremes.py [--workers 16]
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ext_common as E  # noqa: E402
import sample_zero_npm_user as Z  # noqa: E402
from common import (Run, atomic_parquet, fetch, finish, input_info, load_config, resolve_root,  # noqa: E402
                    setup_logger, user_agent)
from ext_common import n_en  # noqa: E402
from g1_common import load_script  # noqa: E402

EXTREME_COLS = ("e_size", "e_files", "e_fanin", "bf_e_size", "bf_e_files")
COLS = ["name", "registry_name", "groups", "group", "version", "status", "http_code", "attempts", "detail",
        "publisher", "n_maintainers_manifest", "checked_at"]


def needed(root):
    """{name: reasons} of every package whose account the study uses."""
    dl = pd.read_csv(Path(root) / E.DOWNLOAD, keep_default_na=False, na_values=[""], dtype={"name": str})
    out = {}
    for n, g in zip(dl["name"], dl["groups"]):
        for x in str(g).split(";"):
            out.setdefault(n, set()).add(x.split("_")[0])           # A, B or C
    fl = pd.read_parquet(Path(root) / E.FLAGS, columns=["name", "population", *EXTREME_COLS])
    fl = fl[fl["population"] == "fan_in_pos"]
    ext = fl[list(EXTREME_COLS)].any(axis=1)
    for n in fl.loc[ext, "name"]:
        out.setdefault(n, set()).add("extreme")
    return out


def targets(need, ok, nopub, listed, pop):
    """Rows to fetch: needed - ok - answered without _npmUser, with version and spelling from the tarball."""
    names = sorted(set(need) - set(ok) - set(nopub))
    p = pop.set_index("name")
    rows = []
    for n in names:
        url = p["tarball"].get(n) if n in p.index else None
        v = Z.version_from_tarball(n, url) or (p["latest_p2"].get(n) if n in p.index else None)
        rows.append({"name": n, "registry_name": Z.registry_name(n, url), "groups": ";".join(sorted(need[n])),
                     "group": "retry" if n in listed else "missing", "version": v})
    return pd.DataFrame(rows, columns=["name", "registry_name", "groups", "group", "version"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--registry", default=Z.REGISTRY, help="registry base URL (tests)")
    parser.add_argument("--workers", type=int, help="threads (default [evidence.npm_user].workers)")
    args = parser.parse_args()
    root = resolve_root(args.root)
    frozen = E.verify_definitions(root)
    sec = load_config()["evidence"]["npm_user"]
    workers = args.workers or sec["workers"]
    out = root / E.D2_ACC
    out.mkdir(parents=True, exist_ok=True)
    log = setup_logger("extremes_npm_user", out / "npm_user.log")
    c3 = load_script(HERE.parent / "farms" / "03c_npm_user.py", "v1_npm_user")

    need = needed(root)
    ok, nopub, listed = E.load_accounts(root, E.ACC_BEFORE)
    pop = pd.read_parquet(root / E.PATHS["population"], columns=["name", "tarball", "latest_p2"])
    pop = pop[pop["name"].isin(set(need))]
    t = targets(need, ok.index, nopub, listed, pop)
    run = Run("extremes_2_accounts", __file__, out, {},
              params={"registry": args.registry, "workers": workers, **frozen,
                      "retries": {k: sec[k] for k in ("max_retries", "backoff_base_s", "backoff_max_s", "timeout_s")}},
              inputs={"download_sample": input_info(root / E.DOWNLOAD), "extremes": input_info(root / E.FLAGS),
                      **{k: input_info(root / E.PATHS[k]) for k in E.ACC_BEFORE}})
    run.check("Every package to fetch is in the population", set(t["name"]) <= set(pop["name"]),
              f"{n_en(len(set(t['name']) - set(pop['name'])))} outside")
    run.check("Every package to fetch has a version", bool(t["version"].notna().all()),
              f"{n_en(int(t['version'].isna().sum()))} without a version")
    log.info(f"_npmUser of the extremes: {len(need):,} packages used, {len(set(need) & set(ok.index)):,} with an "
             f"account, {len(set(need) & nopub):,} answered without one; {len(t):,} to fetch "
             f"({(t['group'] == 'retry').sum():,} retried), {workers} threads.")
    ua = user_agent()

    def one(row):
        url = f"{args.registry.rstrip('/')}/{quote(row.registry_name, safe='@/')}/{quote(str(row.version), safe='')}"
        res = fetch(url, c3.manifest_handler, sec, ua)
        r = {"name": row.name, "registry_name": row.registry_name, "groups": row.groups, "group": row.group,
             "version": row.version, "status": res.status, "http_code": res.code, "attempts": res.attempts,
             "detail": res.detail, "publisher": None, "n_maintainers_manifest": None}
        if res.value:
            r.update(res.value)
        r["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return r

    todo = t[t["version"].notna()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, todo.itertuples(index=False)))
    res = pd.DataFrame(rows, columns=COLS).sort_values("name").reset_index(drop=True)
    atomic_parquet(res, out / "npm_user.parquet")
    status = res["status"].value_counts().to_dict()
    log.info(f"Done: {status}")
    got = set(res.loc[(res["status"] == "ok") & res["publisher"].notna(), "name"])
    run.check("One row per package to fetch", len(res) == len(todo) and res["name"].is_unique,
              f"{n_en(len(res))} rows for {n_en(len(todo))} packages")
    run.check("The statuses add up to the total", sum(status.values()) == len(res), str(status))
    run.check("No column stores e-mails", not any("mail" in c.lower() for c in res.columns), ", ".join(res.columns))
    names = set(need)
    run.counts = {"packages_used": len(names), "with_account_before": len(names & set(ok.index)),
                  "ok_without_account_before": len(names & nopub), "to_fetch": len(t),
                  "retry": int((t["group"] == "retry").sum()),
                  "name_with_capitals_in_registry": int((t["registry_name"] != t["name"]).sum()),
                  "statuses": status, "with_account_after": len(names & (set(ok.index) | got))}
    finish(run)


if __name__ == "__main__":
    main()
