#!/usr/bin/env python3
"""
sample_zero_npm_user.py -- publishing account (_npmUser of the snapshot version) of the packages of the
partner's Fan-In = 0 JTMetrics sample that 3c and 2c do not cover (plan Y2, step E4). Only the account
name is stored, never the e-mail.

Targets: the packages of <partner>/data/sample_jtmetrics_zero/sample.csv (in_sample) without an observed
account in 3c or 2c. Group "faltaba": not listed in 3c or 2c; group "reintento": listed there but
without an account (404 or error at the time).
Version: the snapshot version, taken from the tarball URL in population_with_families.parquet. It is
checked against the version 3c and 2c used for the sample packages they already have.

Reuses fetch() and user_agent() from farms/common.py and manifest_handler() from farms/03c_npm_user.py,
with the [evidence.npm_user] parameters of farms/config.toml (retries, backoff, Retry-After).

Input : <partner>/data/sample_jtmetrics_zero/{sample,attempts}.csv,
        data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/farms/03c_npm_user/npm_user.parquet,
        data/exploration/farms/g1_extension/2c_npm_user/npm_user.parquet
Output: data/strata_sample_use/npm_user_zero/ (npm_user.parquet, npm_user.log, run_metadata.json)

    python -u strata_relations/sample_zero_npm_user.py --entrada-companera ..\\Ecosistema-npm-revision [--workers 8]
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
import strata_relations as SR  # noqa: E402
from common import (Run, atomic_parquet, fetch, finish, input_info, load_config, n_es, resolve_root,  # noqa: E402
                    setup_logger, user_agent)
from g1_common import load_script  # noqa: E402

REGISTRY = "https://registry.npmjs.org"
OUT_SUB = Path("data") / "strata_sample_use" / "npm_user_zero"
ACCOUNT_FILES = {"3c": Path("data") / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet",
                 "2c": Path("data") / "exploration" / "farms" / "g1_extension" / "2c_npm_user" / "npm_user.parquet"}
POPULATION = Path("data") / "07_inclusion_packages" / "population_with_families.parquet"


def version_from_tarball(name, url):
    """'https://registry.npmjs.org/@s/pkg/-/pkg-1.2.3.tgz' -> '1.2.3' (None if the URL has another form).
    Case-insensitive: our names are lower-cased, but a few legacy packages keep capitals in the registry
    (e.g. jquery-asImagePicker)."""
    if not isinstance(url, str) or not url:
        return None
    base = name.split("/")[-1].lower() + "-"
    fname = url.rsplit("/", 1)[-1]
    if fname.lower().startswith(base) and fname.lower().endswith(".tgz") and len(fname) > len(base) + 4:
        return fname[len(base):-4]
    return None


def registry_name(name, url):
    """The name as the registry spells it, taken from the tarball URL ('…/jquery-asImagePicker/-/…');
    the registry is case-sensitive for these legacy names, so the lower-cased name gives 404."""
    if isinstance(url, str) and "/-/" in url:
        path = url.split("/-/", 1)[0].split("registry.npmjs.org/", 1)[-1]
        if path.lower() == name.lower():
            return path
    return name


def zero_sample(partner):
    sd = SR.partner_sample_dir(partner, zero=True)
    sample = pd.read_csv(sd / "sample.csv", encoding="utf-8", keep_default_na=False, dtype=str)
    attempts = pd.read_csv(sd / "attempts.csv", encoding="utf-8", keep_default_na=False, dtype=str)
    sample, recovered = SR.recover_names(sample, attempts)
    if "in_sample" in sample.columns:
        sample = sample[sample["in_sample"].str.lower().isin(["true", "1"])]
    return sample.reset_index(drop=True), recovered, sd


def known_accounts(root):
    frames = []
    for label, rel in ACCOUNT_FILES.items():
        path = Path(root) / rel
        if path.exists():
            d = pd.read_parquet(path, columns=["name", "status", "publisher", "version"])
            d["fuente"] = label
            frames.append(d)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(
        columns=["name", "status", "publisher", "version", "fuente"])


def targets(names, known, versions, spelled=None):
    ok = set(known.loc[(known["status"] == "ok") & known["publisher"].notna(), "name"])
    listed = set(known["name"])
    spelled = spelled or {}
    rows = [{"name": n, "registry_name": spelled.get(n, n), "group": "reintento" if n in listed else "faltaba",
             "version": versions.get(n)} for n in sorted(set(names) - ok)]
    return pd.DataFrame(rows, columns=["name", "registry_name", "group", "version"]), ok


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--registry", default=REGISTRY, help="registry base URL (tests)")
    parser.add_argument("--workers", type=int, help="threads (default [evidence.npm_user].workers)")
    args = parser.parse_args()
    root = resolve_root(args.root)
    sec = load_config()["evidence"]["npm_user"]
    workers = args.workers or sec["workers"]
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    log = setup_logger("npm_user_zero", out / "npm_user.log")
    c3 = load_script(HERE.parent / "farms" / "03c_npm_user.py", "v1_npm_user")

    sample, recovered, sdir = zero_sample(args.entrada_companera)
    pop = pd.read_parquet(root / POPULATION, columns=["name", "tarball"])
    pop = pop[pop["name"].isin(set(sample["name"]))]
    versions = {n: version_from_tarball(n, u) for n, u in zip(pop["name"], pop["tarball"])}
    spelled = {n: registry_name(n, u) for n, u in zip(pop["name"], pop["tarball"])}
    known = known_accounts(root)
    t, ok_before = targets(sample["name"], known, versions, spelled)
    run = Run("sample_zero_npm_user", __file__, out, {},
              params={"partner_dir": str(Path(args.entrada_companera).resolve()),
                      "partner_sample_dir": sdir.relative_to(Path(args.entrada_companera)).as_posix(),
                      "registry": args.registry, "workers": workers,
                      "retries": {k: sec[k] for k in ("max_retries", "backoff_base_s", "backoff_max_s", "timeout_s")}},
              inputs={"population": input_info(root / POPULATION),
                      **{k: input_info(root / v) for k, v in ACCOUNT_FILES.items()}})
    run.check("La muestra sin Fan-In tiene todos sus nombres (los vacíos se recuperan de attempts.csv)",
              bool((sample["name"] != "").all()), f"{n_es(len(sample))} paquetes; {recovered} recuperados")
    in_sample_known = known[known["name"].isin(set(sample["name"])) & known["version"].notna()]
    same = [versions.get(n) == v for n, v in zip(in_sample_known["name"], in_sample_known["version"])]
    run.check("La versión tomada del tarball es la misma que usaron 3c y 2c en los paquetes que ya tenían",
              all(same), f"{n_es(sum(same))} de {n_es(len(same))} iguales")
    run.check("Cada paquete por bajar tiene versión", bool(t["version"].notna().all()),
              f"{n_es(int(t['version'].isna().sum()))} sin versión")
    log.info(f"_npmUser of the Fan-In = 0 sample: {len(t):,} packages to fetch "
             f"({(t['group'] == 'faltaba').sum():,} missing, {(t['group'] == 'reintento').sum():,} retried), "
             f"{workers} threads.")
    ua = user_agent()

    def one(row):
        url = f"{args.registry.rstrip('/')}/{quote(row.registry_name, safe='@/')}/{quote(str(row.version), safe='')}"
        res = fetch(url, c3.manifest_handler, sec, ua)
        r = {"name": row.name, "registry_name": row.registry_name, "group": row.group, "version": row.version,
             "status": res.status,
             "http_code": res.code, "attempts": res.attempts, "detail": res.detail,
             "publisher": None, "n_maintainers_manifest": None}
        if res.value:
            r.update(res.value)
        r["checked_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return r

    todo = t[t["version"].notna()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(one, todo.itertuples(index=False)))
    cols = ["name", "registry_name", "group", "version", "status", "http_code", "attempts", "detail", "publisher",
            "n_maintainers_manifest", "checked_at"]
    res = pd.DataFrame(rows, columns=cols).sort_values("name").reset_index(drop=True)
    atomic_parquet(res, out / "npm_user.parquet")
    status = res["status"].value_counts().to_dict()
    log.info(f"Done: {status}")

    got = set(res.loc[(res["status"] == "ok") & res["publisher"].notna(), "name"])
    run.check("Una fila por paquete por bajar", len(res) == len(todo) and res["name"].is_unique,
              f"{n_es(len(res))} filas para {n_es(len(todo))} paquetes")
    run.check("Los estados suman el total", sum(status.values()) == len(res), str(status))
    run.check("Ninguna columna guarda emails", not any("mail" in c.lower() for c in res.columns), ", ".join(res.columns))
    run.counts = {"muestra": len(sample), "con_cuenta_antes": len(ok_before & set(sample["name"])),
                  "nombre_con_mayusculas_en_el_registro": int((t["registry_name"] != t["name"]).sum()),
                  "por_bajar": len(t), "faltaba": int((t["group"] == "faltaba").sum()),
                  "reintento": int((t["group"] == "reintento").sum()), "estados": status,
                  "con_cuenta_despues": len((ok_before & set(sample["name"])) | got)}
    finish(run)


if __name__ == "__main__":
    main()
