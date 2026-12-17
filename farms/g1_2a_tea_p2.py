#!/usr/bin/env python3
"""
g1_2a_tea_p2.py -- G1 extension, step 2a: census of tea.yaml in the family packages with
dependents (P2), with exactly the method of stage 3a. Extension to G1 (population with
families), decided after seeing the G3 results; same protocol and same thresholds;
changes no decision of v1.

Reuses farms/03a_tea_census.py without modifying it: imports it, replaces in memory only
two of its functions -- targets() (the P2 list, same columns and passes) and stage_dir()
(the output folder) -- and calls its main(). Streaming read, no tarball saved, final pass
for unpacked > 50 MB, retries, checkpoints, blind log and the same options:

    python -u farms/g1_2a_tea_p2.py [--root PATH] [--workers N] [--workers-final N]
                                    [--pass all|main|final] [--retry-errors] [--stop-after-batches N]

Texts inherited from 3a (the log line "G3 packages", the check "Una fila por paquete de G3",
"Etapa 3a" in reporte.md, stage name in run_metadata.json) refer to the list given here,
which is P2. reporte_g1.md and extension.json state the label and the list.

Input : data/fanin_population, data/exploration/fanin_clean, data/07_inclusion_packages
Output: <out_dir>/g1_extension/2a_tea_p2/ (parts/, tea_census.log, tea.parquet, cobertura.csv,
        reporte.md, run_metadata.json from 3a's code; extension.json, reporte_g1.md)
"""
import json
import sys
from pathlib import Path

import pandas as pd

import g1_common as G
from common import (FARMS_DIR, atomic_write_text, check_fanin_population, load_config, md_table, n_es, paths,
                    read_run_metadata, resolve_root, sha256_file, verify_protocol)

STEP = "2a_tea_p2"


def p2_targets(root, cfg):
    """Same columns and order as 03a's targets(), for P2 = scope_size >= 2 and fan_in_clean >= 1."""
    P = paths(root)
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "scope_size", "latest_p2", "tarball"])
    fc = pd.read_parquet(P["fanin_clean"], columns=["name", "fan_in_clean"])
    g = fp.merge(fc, on="name", how="left")
    g["fan_in_clean"] = g["fan_in_clean"].fillna(0)
    p2 = g[(g["scope_size"] >= 2) & (g["fan_in_clean"] >= 1)][["name", "latest_p2", "tarball"]]
    un = pd.read_parquet(P["pop_a"], columns=["name", "unpacked"])
    t = p2.merge(un, on="name", how="left")
    large = t["unpacked"] > cfg["evidence"]["tea"]["large_unpacked_bytes"]
    t["pass"] = large.map({True: "final", False: "main"})
    return t.sort_values(["pass", "name"], key=lambda s: s.map({"main": 0, "final": 1}) if s.name == "pass"
                         else s).reset_index(drop=True)


def root_from_argv():
    if "--root" in sys.argv:
        return sys.argv[sys.argv.index("--root") + 1]
    return None


def main():
    verify_protocol()                # 03a's main() checks it again
    cfg = load_config()
    root = resolve_root(root_from_argv())
    check_fanin_population(root)
    out = G.ext_dir(root, cfg, STEP)
    t = p2_targets(root, cfg)
    ext = {"label": G.LABEL, "wrapper": "farms/g1_2a_tea_p2.py", "wrapper_sha256": sha256_file(__file__),
           "reused": "farms/03a_tea_census.py", "reused_sha256": sha256_file(FARMS_DIR / "03a_tea_census.py"),
           "replaced_in_memory": ["targets", "stage_dir"],
           "targets": "P2: scope_size >= 2 and fan_in_clean >= 1",
           "packages": len(t), "main_pass": int((t["pass"] == "main").sum()),
           "final_pass": int((t["pass"] == "final").sum()), "argv": sys.argv[1:]}
    atomic_write_text(out / "extension.json", json.dumps(ext, indent=2, ensure_ascii=False))

    v3a = G.load_script(FARMS_DIR / "03a_tea_census.py", "v1_tea_census")
    v3a.targets = lambda r, c: p2_targets(r, c)
    v3a.stage_dir = lambda r, c, name: G.ext_dir(r, c, STEP)
    v3a.main()                       # exits by itself on Ctrl+C (130) or a failed check (1)

    meta = read_run_metadata(out) or {}
    cov = pd.read_csv(out / "cobertura.csv") if (out / "cobertura.csv").exists() else pd.DataFrame()
    L = ["# Extensión a G1, paso 2a: censo de tea.yaml en P2\n", f"> {G.LABEL}\n",
         f"Mismo método que la etapa 3a: este paso ejecuta el código de `farms/03a_tea_census.py` sin "
         f"modificarlo, con la lista de P2 ({n_es(len(t))} paquetes: {n_es(ext['main_pass'])} en el pase principal "
         f"y {n_es(ext['final_pass'])} en el pase final). Los textos \"G3\" del log, de `reporte.md` y de "
         "`run_metadata.json` vienen de 3a y se refieren a esta lista.\n",
         "Este reporte es ciego: dice cuántos paquetes se pudieron revisar, no cuántos tienen tea.yaml. Eso se "
         "informa en el paso 3.\n",
         f"Estado: **{meta.get('status', '—')}**.\n",
         md_table(["Pase", "Estado", "Paquetes"], [[r["pass"], r["status"], n_es(r["paquetes"])]
                                                   for _, r in cov.iterrows()]) if len(cov) else ""]
    atomic_write_text(out / "reporte_g1.md", "\n".join(L))
    print(f"Step g1 2a: {meta.get('status')} ({out})")


if __name__ == "__main__":
    main()
