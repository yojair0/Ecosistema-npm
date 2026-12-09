#!/usr/bin/env python3
"""
sample_v2_npm_user.py -- publishing account (_npmUser of the snapshot version) of the packages of the
partner's two final JTMetrics samples (commit 8d2c652) that no earlier download covers (plan AA.6).
Only the account name is stored, never the e-mail.

Targets: the packages of <partner>/data/sample_jtmetrics/sample.csv and
<partner>/data/sample_jtmetrics_zero/sample.csv (in_sample) without an observed account in 3c, 2c or
npm_user_zero (v1's download for the earlier zero sample). Group "faltaba": not listed in any of them;
group "reintento": listed but without an account at the time. 3c, 2c and npm_user_zero are only read.
Version: the snapshot version from the tarball URL in population_with_families.parquet, checked against
the version the earlier downloads used for the sample packages they already have.

Reuses version_from_tarball, registry_name, known_accounts and targets from sample_zero_npm_user.py,
fetch() and user_agent() from farms/common.py and manifest_handler() from farms/03c_npm_user.py, with
the [evidence.npm_user] parameters of farms/config.toml.

Input : <partner>/data/sample_jtmetrics{,_zero}/{sample,attempts}.csv,
        data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/farms/03c_npm_user/npm_user.parquet,
        data/exploration/farms/g1_extension/2c_npm_user/npm_user.parquet,
        data/strata_sample_use/npm_user_zero/npm_user.parquet
Output: data/strata_sample_use_v2/npm_user_v2/ (npm_user.parquet, npm_user.log, run_metadata.json)

    python -u strata_relations/sample_v2_npm_user.py --entrada-companera ..\\Ecosistema-npm-revision [--workers 8]
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "farms"))
sys.path.insert(0, str(HERE))
import sample_zero_npm_user as Z  # noqa: E402
import strata_relations as SR  # noqa: E402
from common import (Run, atomic_parquet, fetch, finish, input_info, load_config, n_es, resolve_root,  # noqa: E402
                    setup_logger, user_agent)
from g1_common import load_script  # noqa: E402

OUT_SUB = Path("data") / "strata_sample_use_v2" / "npm_user_v2"
ZERO_V1 = Path("data") / "strata_sample_use" / "npm_user_zero" / "npm_user.parquet"


def read_sample(partner, zero):
    sd = SR.partner_sample_dir(partner, zero=zero)
    sample = pd.read_csv(sd / "sample.csv", encoding="utf-8", keep_default_na=False, dtype=str)
    attempts = pd.read_csv(sd / "attempts.csv", encoding="utf-8", keep_default_na=False, dtype=str)
    sample, recovered = SR.recover_names(sample, attempts)
    if "in_sample" in sample.columns:
        sample = sample[sample["in_sample"].str.lower().isin(["true", "1"])]
    sample = sample[["tramo", "name"]].copy()
    sample["muestra"] = "sin_fan_in" if zero else "positiva"
    return sample.reset_index(drop=True), recovered, sd


def known_all(root):
    """3c and 2c (as in v1) plus v1's download for the earlier zero sample."""
    known = Z.known_accounts(root)
    path = Path(root) / ZERO_V1
    if path.exists():
        d = pd.read_parquet(path, columns=["name", "status", "publisher", "version"])
        d["fuente"] = "npm_user_zero"
        known = pd.concat([known, d], ignore_index=True)
    return known


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--registry", default=Z.REGISTRY, help="registry base URL (tests)")
    parser.add_argument("--workers", type=int, help="threads (default [evidence.npm_user].workers)")
    args = parser.parse_args()
    root = resolve_root(args.root)
    sec = load_config()["evidence"]["npm_user"]
    workers = args.workers or sec["workers"]
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    log = setup_logger("npm_user_v2", out / "npm_user.log")
    c3 = load_script(HERE.parent / "farms" / "03c_npm_user.py", "v1_npm_user")

    pos, rec_p, sd_p = read_sample(args.entrada_companera, zero=False)
    zer, rec_z, sd_z = read_sample(args.entrada_companera, zero=True)
    sample = pd.concat([pos, zer], ignore_index=True)
    which = dict(zip(sample["name"], sample["muestra"]))
    pop = pd.read_parquet(root / Z.POPULATION, columns=["name", "tarball"])
    pop = pop[pop["name"].isin(set(sample["name"]))]
    versions = {n: Z.version_from_tarball(n, u) for n, u in zip(pop["name"], pop["tarball"])}
    spelled = {n: Z.registry_name(n, u) for n, u in zip(pop["name"], pop["tarball"])}
    known = known_all(root)
    t, ok_before = Z.targets(sample["name"], known, versions, spelled)
    t["muestra"] = t["name"].map(which)
    run = Run("sample_v2_npm_user", __file__, out, {},
              params={"partner_dir": str(Path(args.entrada_companera).resolve()),
                      "partner_sample_dirs": [sd_p.relative_to(Path(args.entrada_companera)).as_posix(),
                                              sd_z.relative_to(Path(args.entrada_companera)).as_posix()],
                      "registry": args.registry, "workers": workers,
                      "retries": {k: sec[k] for k in ("max_retries", "backoff_base_s", "backoff_max_s", "timeout_s")}},
              inputs={"population": input_info(root / Z.POPULATION),
                      **{k: input_info(root / v) for k, v in Z.ACCOUNT_FILES.items()},
                      "npm_user_zero": input_info(root / ZERO_V1)})
    run.check("Las dos muestras tienen todos sus nombres (los vacíos se recuperan de attempts.csv)",
              bool((sample["name"] != "").all()),
              f"{n_es(len(pos))} y {n_es(len(zer))} paquetes; {rec_p + rec_z} recuperados")
    run.check("Ningún paquete está en las dos muestras", not (set(pos["name"]) & set(zer["name"])))
    run.check("Todos los paquetes de las muestras están en population_with_families",
              set(sample["name"]) <= set(pop["name"]), f"{n_es(len(set(sample['name']) - set(pop['name'])))} fuera")
    in_known = known[known["name"].isin(set(sample["name"])) & known["version"].notna()]
    same = [versions.get(n) == v for n, v in zip(in_known["name"], in_known["version"])]
    run.check("La versión tomada del tarball es la misma que usaron las descargas anteriores",
              all(same), f"{n_es(sum(same))} de {n_es(len(same))} iguales")
    run.check("Cada paquete por bajar tiene versión", bool(t["version"].notna().all()),
              f"{n_es(int(t['version'].isna().sum()))} sin versión")
    log.info(f"_npmUser of the v2 samples: {len(t):,} packages to fetch "
             f"({(t['muestra'] == 'positiva').sum():,} of the Fan-In > 0 sample, "
             f"{(t['muestra'] == 'sin_fan_in').sum():,} of the no-Fan-In sample; "
             f"{(t['group'] == 'reintento').sum():,} retried), {workers} threads.")
    ua = user_agent()

    def one(row):
        url = f"{args.registry.rstrip('/')}/{quote(row.registry_name, safe='@/')}/{quote(str(row.version), safe='')}"
        res = fetch(url, c3.manifest_handler, sec, ua)
        r = {"name": row.name, "registry_name": row.registry_name, "muestra": row.muestra, "group": row.group,
             "version": row.version, "status": res.status, "http_code": res.code, "attempts": res.attempts,
             "detail": res.detail, "publisher": None, "n_maintainers_manifest": None}
        if res.value:
            r.update(res.value)
        r["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return r

    todo = t[t["version"].notna()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, todo.itertuples(index=False)))
    cols = ["name", "registry_name", "muestra", "group", "version", "status", "http_code", "attempts", "detail",
            "publisher", "n_maintainers_manifest", "checked_at"]
    res = pd.DataFrame(rows, columns=cols).sort_values("name").reset_index(drop=True)
    atomic_parquet(res, out / "npm_user.parquet")
    status = res["status"].value_counts().to_dict()
    log.info(f"Done: {status}")

    got = set(res.loc[(res["status"] == "ok") & res["publisher"].notna(), "name"])
    run.check("Una fila por paquete por bajar", len(res) == len(todo) and res["name"].is_unique,
              f"{n_es(len(res))} filas para {n_es(len(todo))} paquetes")
    run.check("Los estados suman el total", sum(status.values()) == len(res), str(status))
    run.check("Ninguna columna guarda emails", not any("mail" in c.lower() for c in res.columns), ", ".join(res.columns))
    counts = {"nombre_con_mayusculas_en_el_registro": int((t["registry_name"] != t["name"]).sum()),
              "estados": status}
    for key, part in (("positiva", pos), ("sin_fan_in", zer)):
        names = set(part["name"])
        counts[key] = {"muestra": len(part), "con_cuenta_antes": len(ok_before & names),
                       "por_bajar": int((t["muestra"] == key).sum()),
                       "reintento": int(((t["muestra"] == key) & (t["group"] == "reintento")).sum()),
                       "con_cuenta_despues": len((ok_before | got) & names)}
    run.counts = counts
    finish(run)


if __name__ == "__main__":
    main()
