#!/usr/bin/env python3
"""
03b_mal_osv.py -- Stage 3b: cross every package of population A with the OpenSSF
malicious-package entries (MAL-*) of the OSV dump for npm (protocol section 8).
Evidence only: never used by the rule.

Downloads all.zip once into its own folder (kept, with its SHA-256, ETag and
Last-Modified, for reproducibility) and reads it with zipfile + json, without
extracting anything. Withdrawn entries and other ecosystems are left out.

Input : OSV npm dump (config [evidence.osv].url, or --osv-zip FILE),
        data/07_inclusion_packages/population_with_families.parquet (name, latest_p2)
Output: <out_dir>/03b_osv/mal.parquet, mal.csv, reporte.md, run_metadata.json,
        osv_raw/all.zip

    python farms/03b_mal_osv.py [--root PATH] [--osv-zip FILE]
"""
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from common import (Run, atomic_parquet, atomic_write_text, base_parser, finish, input_info, load_config,
                    md_table, n_es, paths, resolve_root, sha256_file, stage_dir, user_agent, verify_protocol)


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    tmp = dest.with_name(dest.name + ".tmp")
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as f:
        shutil.copyfileobj(resp, f, 1 << 20)
        headers = {"etag": resp.headers.get("ETag"), "last_modified": resp.headers.get("Last-Modified")}
    tmp.replace(dest)
    return headers


def affects_version(affected, version):
    """True if the entry lists the version or a range open from 0 without a fix."""
    if version in (affected.get("versions") or []):
        return True
    for rng in affected.get("ranges") or []:
        events = rng.get("events") or []
        intro = [e.get("introduced") for e in events if "introduced" in e]
        fixed = [e for e in events if "fixed" in e or "last_affected" in e]
        if "0" in intro and not fixed:
            return True
    return False


def main():
    parser = base_parser(__doc__)
    parser.add_argument("--osv-zip", help="use this local zip instead of downloading (tests)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    out = stage_dir(root, cfg, "03b_osv")
    raw = out / "osv_raw"
    raw.mkdir(exist_ok=True)
    zpath = raw / "all.zip"
    meta = {}
    if args.osv_zip:
        shutil.copyfile(args.osv_zip, zpath)
        meta = {"source": str(args.osv_zip)}
    elif not zpath.exists():
        meta = {"source": cfg["evidence"]["osv"]["url"], **download(cfg["evidence"]["osv"]["url"], zpath),
                "downloaded_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    else:
        meta = {"source": "existing osv_raw/all.zip"}
    meta["sha256"] = sha256_file(zpath)
    run = Run("03b_osv", __file__, out, protocol, params={"osv": meta},
              inputs={"pop_a": input_info(paths(root)["pop_a"]), "zip": input_info(zpath)})

    pop = pd.read_parquet(paths(root)["pop_a"], columns=["name", "latest_p2"])
    version = dict(zip(pop["name"], pop["latest_p2"]))
    n_entries = n_mal = n_withdrawn = n_other_eco = 0
    hits = {}
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            if not info.filename.endswith(".json"):
                continue
            n_entries += 1
            d = json.loads(z.read(info))
            vid = d.get("id", "")
            if not vid.startswith("MAL-"):
                continue
            n_mal += 1
            if d.get("withdrawn"):
                n_withdrawn += 1
                continue
            for aff in d.get("affected") or []:
                pkg = aff.get("package") or {}
                if pkg.get("ecosystem") != "npm":
                    n_other_eco += 1
                    continue
                name = (pkg.get("name") or "").strip().lower()
                if name not in version:
                    continue
                h = hits.setdefault(name, {"ids": set(), "version_affected": False})
                h["ids"].add(vid)
                h["version_affected"] = h["version_affected"] or affects_version(aff, version[name])
    rows = [{"name": n, "mal_ids": sorted(h["ids"]), "n_mal": len(h["ids"]),
             "version_affected": h["version_affected"]} for n, h in sorted(hits.items())]
    mal = pd.DataFrame(rows, columns=["name", "mal_ids", "n_mal", "version_affected"])
    atomic_parquet(mal, out / "mal.parquet")
    mal.assign(mal_ids=mal["mal_ids"].map(" ".join)).to_csv(out / "mal.csv", index=False, encoding="utf-8")
    if n_mal == 0:
        print("The OSV dump has no MAL-* entries: use the fallback repository "
              f"{cfg['evidence']['osv']['fallback_repo']} (osv/malicious/npm).", file=sys.stderr)
    run.counts.update({"zip_entries": n_entries, "mal_entries": n_mal, "mal_withdrawn_skipped": n_withdrawn,
                       "mal_other_ecosystem_skipped": n_other_eco, "a_packages_with_mal": len(mal),
                       "with_version_affected": int(mal["version_affected"].sum())})
    run.check("El volcado tiene entradas MAL-*", n_mal > 0, f"{n_es(n_mal)} entradas MAL")
    run.check("Solo se cruzan entradas npm no retiradas", True,
              f"{n_es(n_withdrawn)} retiradas y {n_es(n_other_eco)} de otro ecosistema fuera")
    L = ["# Etapa 3b: paquetes maliciosos de la OpenSSF (MAL-ID)\n",
         f"Fuente: `{meta.get('source')}`. SHA-256 del zip: `{meta['sha256']}`."
         + (f" ETag {meta.get('etag')}, Last-Modified {meta.get('last_modified')}." if meta.get("etag") else "") + "\n",
         md_table(["Medida", "Valor"],
                  [["Entradas en el zip", n_es(n_entries)], ["Entradas MAL-*", n_es(n_mal)],
                   ["MAL retiradas (fuera)", n_es(n_withdrawn)],
                   ["Paquetes de otro ecosistema (fuera)", n_es(n_other_eco)],
                   ["Paquetes de A con al menos un MAL-ID", n_es(len(mal))],
                   ["De ellos, con la versión del snapshot afectada", n_es(mal["version_affected"].sum())]]),
         "Este cruce es evidencia de validación: no entra a la regla.\n", run.checks_md()]
    atomic_write_text(out / "reporte.md", "\n".join(L))
    finish(run)


if __name__ == "__main__":
    main()
