#!/usr/bin/env python3
"""
check_fanin_cluster.py -- Is the excess of packages with one exact Fan-In
(9 by default) real use or an artificial network?

Population A has about 11,400 packages with exactly 9 dependents, against about
4,400 for each value from 10 to 12, and most of them have no scope. This
script checks three flanks, always against a control group, the packages with
one dependent less and one more (8 and 10):

  1. The excess: how many packages have each exact Fan-In, and how far the
     value stands above what its neighbors predict.
  2. The profile: creation year, versions, GitHub, Fan-Out and a sample of
     names, for the value and for its neighbors.
  3. The dependents, from the pass 2 data:
     - whether many packages share exactly the same set of dependents;
     - whether the dependents belong to the same group (a closed network);
     - whether packages depend back on their own dependents (reciprocity);
     - whether the packages sit in dependency cycles (strongly connected
       components), which legitimate npm code rarely has;
     - whether the dependents passed the cleaning, and when they were created.

The count of dependents is checked against the Fan-In of the population: if
they differ, the report says so before anything else.

Run from the repository root:
    python archive/exploration/check_fanin_cluster.py                   value 9, without families
    python archive/exploration/check_fanin_cluster.py --value 9 --population g1   with families

Input : data/fanin_population/fanin_population.parquet
        data/07_inclusion_packages/inclusion_flags.parquet
        data/pasada2/*.jsonl
Output: data/exploration/fanin_cluster/
          fanin_<value>_<population>.md         the three checks, side by side with the controls
          fanin_<value>_<population>_paquetes.csv   one row per package of the value, for review
"""
import argparse
import collections
import glob
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "farms"))
from common import check_fanin_population  # noqa: E402


def repo_root():
    for p in [Path.cwd(), *Path(__file__).resolve().parents]:
        if (p / "data" / "07_inclusion_packages").is_dir():
            return p
    sys.exit("data/07_inclusion_packages not found: run from the repository root")


BASE = repo_root()
STUDY = BASE / "data" / "fanin_population" / "fanin_population.parquet"
FLAGS = BASE / "data" / "07_inclusion_packages" / "inclusion_flags.parquet"
PASS2 = BASE / "data" / "pasada2"
OUT = BASE / "data" / "exploration" / "fanin_cluster"
SET_MIN = 5            # an identical set of dependents shared by this many packages or more
SAMPLE = 12            # names shown per group
SEED = 0
POPULATIONS = {"g3": "G3, sin familias", "g1": "G1, con familias"}


def n_es(v):
    return "—" if pd.isna(v) else f"{int(round(v)):,}".replace(",", ".")


def p_es(v):
    return "—" if pd.isna(v) else f"{v:.1f}".replace(".", ",") + "%"


def d_es(v, d=1):
    return "—" if pd.isna(v) else f"{v:.{d}f}".replace(".", ",")


def md_table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


# ── 1. The excess ────────────────────────────────────────────────────
def excess_table(pop, v):
    counts = pop["fan_in"].value_counts()
    rows = []
    for k in range(max(1, v - 4), v + 7):
        n = int(counts.get(k, 0))
        prev, nxt = counts.get(k - 1, np.nan), counts.get(k + 1, np.nan)
        expected = np.sqrt(prev * nxt) if k > 1 else np.nan
        rows.append([str(k) + (" ←" if k == v else ""), n_es(n), n_es(expected),
                     d_es(n / expected, 2) if expected and not np.isnan(expected) else "—"])
    n_v = counts.get(v, 0)
    exp_v = np.sqrt(counts.get(v - 1, np.nan) * counts.get(v + 1, np.nan))
    return rows, n_v, exp_v


# ── 2. The profile ───────────────────────────────────────────────────
def profile(g, v):
    fo = g["fan_out"]
    years = g["created_year"]
    return {
        "Paquetes": n_es(len(g)),
        "Creados en 2024": p_es((years == 2024).mean() * 100),
        "Creados en 2025 o 2026": p_es(years.isin([2025, 2026]).mean() * 100),
        "Versiones (mediana)": d_es(g["n_versions"].median()),
        "Con una sola versión": p_es((g["n_versions"] == 1).mean() * 100),
        "En GitHub": p_es(g["has_github"].fillna(0).astype(bool).mean() * 100),
        "Fan-Out (mediana)": d_es(fo.median()),
        f"Fan-Out igual a {v}": p_es((fo == v).mean() * 100),
        "Fan-Out entre 5 y 17": p_es(fo.between(5, 17).mean() * 100),
    }


# ── 3. The dependents ────────────────────────────────────────────────
def read_pass2(targets):
    """Dependents of every target, and the dependencies of every target (same
    rule as pass 3: lower case, records with an error or without a version skipped)."""
    dependents = collections.defaultdict(set)
    deps_of = {}
    shards = sorted(glob.glob(str(PASS2 / "*.jsonl")))
    if not shards:
        sys.exit(f"no pass 2 shards in {PASS2}")
    t0 = time.time()
    for k, path in enumerate(shards, 1):
        with open(path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                if "error" in d or d.get("sin_version"):
                    continue
                src = d["name"].strip().lower()
                deps = {x.strip().lower() for x in d.get("deps") or []} - {src}
                if src in targets:
                    deps_of[src] = deps
                for dst in deps & targets:
                    dependents[dst].add(src)
        if k % 10 == 0 or k == len(shards):
            print(f"  {k}/{len(shards)} shards | {(time.time() - t0) / 60:.1f} min")
    return dependents, deps_of


def cycles_share(members, dependents, deps_of):
    """Share of members inside a strongly connected component of two or more nodes,
    in the graph of the members, their dependents and the members' dependencies."""
    nodes = set(members)
    for m in members:
        nodes |= dependents.get(m, set())
        nodes |= deps_of.get(m, set())
    index = {n: i for i, n in enumerate(nodes)}
    src, dst = [], []
    for m in members:
        for s in dependents.get(m, ()):
            src.append(index[s]); dst.append(index[m])
        for t in deps_of.get(m, ()):
            src.append(index[m]); dst.append(index[t])
    if not src:
        return 0.0, set()
    graph = csr_matrix((np.ones(len(src)), (src, dst)), shape=(len(nodes), len(nodes)))
    _, labels = connected_components(graph, directed=True, connection="strong")
    sizes = np.bincount(labels)
    in_cycle = {m for m in members if sizes[labels[index[m]]] >= 2}
    return len(in_cycle) / len(members) * 100, in_cycle


def dependents_check(members, dependents, deps_of, flags, fan_in):
    members = list(members)
    member_set = set(members)
    mismatch = sum(len(dependents.get(m, ())) != fan_in[m] for m in members)
    sets = collections.Counter(frozenset(dependents.get(m, ())) for m in members)
    shared = {s for s, c in sets.items() if c >= SET_MIN and s}
    in_shared = [m for m in members if frozenset(dependents.get(m, ())) in shared]
    edges = [(s, m) for m in members for s in dependents.get(m, ())]
    inside = sum(s in member_set for s, _ in edges)
    reciprocal = sum(bool(dependents.get(m, set()) & deps_of.get(m, set())) for m in members)
    pct_cycle, in_cycle = cycles_share(members, dependents, deps_of)
    all_dependents = {s for s, _ in edges}
    f = flags[flags["name"].isin(all_dependents)]
    result = {
        "Paquetes revisados": n_es(len(members)),
        "Conteo distinto del Fan-In (debería ser 0)": n_es(mismatch),
        f"En un conjunto de dependientes idéntico compartido por {SET_MIN} o más": p_es(len(in_shared) / len(members) * 100),
        "Conjuntos idénticos así": n_es(len(shared)),
        "Dependientes que son del mismo grupo": p_es(inside / len(edges) * 100 if edges else np.nan),
        "Con al menos una dependencia recíproca": p_es(reciprocal / len(members) * 100),
        "En ciclos de dependencias": p_es(pct_cycle),
        "Dependientes distintos": n_es(len(all_dependents)),
        "Dependientes que pasaron la limpieza (en A)": p_es(f["in_A"].mean() * 100 if len(f) else np.nan),
        "Dependientes creados en 2024": p_es((f["created_year"] == 2024).mean() * 100 if len(f) else np.nan),
    }
    top = sorted(((c, s) for s, c in sets.items() if s in shared), key=lambda x: -x[0])[:5]
    return result, top, set(in_shared), in_cycle


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--value", type=int, default=9, help="exact Fan-In to check")
    parser.add_argument("--population", choices=list(POPULATIONS), default="g3")
    args = parser.parse_args()
    check_fanin_population(BASE)
    v, popkey = args.value, args.population
    t0 = time.time()
    cols = ["name", "scope_size", "created_year", "fan_in", "fan_out", "n_versions", "has_github"]
    pop = pd.read_parquet(STUDY, columns=cols)
    if popkey == "g3":
        pop = pop[pop["scope_size"] < 2]
    pop = pop[pop["fan_in"] >= 1]
    flags = pd.read_parquet(FLAGS, columns=["name", "in_A", "created_year"])
    print(f"Population {POPULATIONS[popkey]}: {len(pop):,} packages; value {v}")

    rows1, n_v, exp_v = excess_table(pop, v)
    groups = {k: pop[pop["fan_in"] == k] for k in (v - 1, v, v + 1)}
    prof = {k: profile(g, v) for k, g in groups.items()}
    rng = np.random.default_rng(SEED)
    samples = {k: sorted(rng.choice(g["name"].to_numpy(), min(SAMPLE, len(g)), replace=False))
               for k, g in groups.items() if len(g)}

    targets = set(pd.concat(list(groups.values()))["name"])
    dependents, deps_of = read_pass2(targets)
    fan_in = dict(zip(pop["name"], pop["fan_in"]))
    checks, tops, shared_v, cycle_v = {}, {}, set(), set()
    for k, g in groups.items():
        res, top, in_shared, in_cycle = dependents_check(g["name"], dependents, deps_of, flags, fan_in)
        checks[k], tops[k] = res, top
        if k == v:
            shared_v, cycle_v = in_shared, in_cycle

    OUT.mkdir(parents=True, exist_ok=True)
    keys = [v - 1, v, v + 1]
    head = ["Medida"] + [f"Fan-In {k}" + (" (el grupo)" if k == v else "") for k in keys]
    L = [f"# Paquetes con Fan-In exactamente {v}: {POPULATIONS[popkey]}\n",
         f"Generado {time.strftime('%Y-%m-%d %H:%M')}. Fan-In del registro. Grupo de control: los paquetes con "
         f"Fan-In {v - 1} y {v + 1}.\n",
         "## 1. ¿Hay un exceso?\n",
         "Lo esperado para cada valor es el promedio geométrico de sus dos vecinos; una razón cercana a 1 es "
         "normal, y muy por encima de 1 es un exceso.\n",
         md_table(["Fan-In", "Paquetes", "Esperado según los vecinos", "Razón"], rows1),
         f"Con Fan-In {v} hay {n_es(n_v)} paquetes, contra {n_es(exp_v)} esperados: un exceso de unos "
         f"{n_es(n_v - exp_v)}.\n",
         "## 2. Su perfil, frente a sus vecinos\n",
         md_table(head, [[m] + [prof[k][m] for k in keys] for m in prof[v]])]
    for k in keys:
        if k in samples:
            L.append(f"Muestra de nombres con Fan-In {k}: " + ", ".join(f"`{n}`" for n in samples[k]) + "\n")
    L += ["## 3. Sus dependientes\n",
          md_table(head, [[m] + [checks[k][m] for k in keys] for m in checks[v]])]
    if tops[v]:
        L.append(f"Los conjuntos idénticos más grandes con Fan-In {v}:\n")
        L.append(md_table(["Paquetes que lo comparten", "Ejemplos de esos paquetes", "Ejemplos de sus dependientes"],
                          [[n_es(c), ", ".join(f"`{x}`" for x in sorted(
                              m for m in groups[v]["name"] if frozenset(dependents.get(m, ())) == s)[:3]),
                            ", ".join(f"`{x}`" for x in sorted(s)[:3])] for c, s in tops[v]]))
    L += ["## Cómo leerlo\n",
          "- **Uso real:** el grupo se parece a sus vecinos en las tres secciones.\n"
          "- **Red artificial:** exceso claro en la sección 1, perfil distinto de los vecinos en la 2, y en la 3 "
          "muchos paquetes con el mismo conjunto de dependientes, dependientes del mismo grupo, dependencias "
          "recíprocas o ciclos, mucho más que en los vecinos.\n"
          "- Si el conteo de la sección 3 difiere del Fan-In, revisar eso antes de interpretar.\n"]
    name = f"fanin_{v}_{popkey}"
    (OUT / f"{name}.md").write_text("\n".join(L), encoding="utf-8")
    g = groups[v].copy()
    g["identical_set"] = g["name"].isin(shared_v)
    g["in_cycle"] = g["name"].isin(cycle_v)
    g["n_dependents_counted"] = g["name"].map(lambda m: len(dependents.get(m, ())))
    g.to_csv(OUT / f"{name}_paquetes.csv", index=False)
    print(f"Done in {(time.time() - t0) / 60:.1f} min: {OUT / (name + '.md')}")


if __name__ == "__main__":
    main()