#!/usr/bin/env python3
"""
external_a_sensitivity.py -- sensitivity of the partner's final strata to the external Fan-In
counted only with dependents in A (plan AA.4; counts only).

Her strata (commit 8d2c652) use fan_in_external: production dependents outside the package's scope,
counted over the whole registry. Here the same cuts ("6 tramos, con pico") are applied to
    external in A = f - misma_familia     (x3 with families: dependents in A outside its family),
which is 0 when the package is not in x3 with families (clean Fan-In 0). For her population
(population_with_families.parquet with fan_in_external > 0, 402.326 packages) and her sample
(2.284), per stratum: how many would have external-in-A 0 (they would move to the no-Fan-In group),
and how many would change stratum.

Packages whose external-in-A exceeds fan_in_external are listed with their family dependents outside
A, read from pass 2. The cause is in review_05_internal.py: 05 counts fan_in_internal with the first
record of each lower-case name that has deps, and fan_in comes from 03, which keeps the last one.

Input : <partner>/data/strata_definition/{strata.csv,run_metadata.json},
        <partner>/data/sample_jtmetrics/{sample,attempts}.csv,
        data/07_inclusion_packages/{population_with_families,inclusion_flags}.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/pasada2/*.jsonl (only if there are exceptions)
        [--parquets-companera DIR]: her fanin_population.parquet and fanin_population_zero.parquet,
        read only, to check they equal population_with_families split by fan_in_external
Output: data/strata_external_a/ (reporte.md, poblacion.csv, muestra.csv, matriz.csv,
        excepciones.csv, run_metadata.json)

    python strata_relations/external_a_sensitivity.py --entrada-companera ..\\Ecosistema-npm-revision
        [--parquets-companera DIR] [--root PATH]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "farms"))
import strata_relations as SR  # noqa: E402
from common import Run, finish, input_info, iter_pass2, md_table, n_es, p_es  # noqa: E402

OUT_SUB = Path("data") / "strata_external_a"
X3F = SR.X3F
POP_COLS = ["name", "scope_size", "fan_in", "fan_in_internal", "fan_in_external"]
HER_FILES = {"positivo": "fanin_population.parquet", "cero": "fanin_population_zero.parquet"}
CHANGES = ("externo_A_0", "bajan", "suben", "iguales")
LABEL = ("**Sensibilidad, solo conteos.** Aplica sus cortes finales al Fan-In externo contado solo con "
         "dependientes de A. No cambia sus tramos, su población ni su muestra.")


# ── pure functions (tested on hand-made data) ───────────────────────────
def external_in_a(names, x3f):
    """f - misma_familia per name; 0 for names not in x3 with families."""
    m = x3f.set_index("name")
    e = (m["f"] - m["misma_familia"]).reindex(pd.Index(names))
    return e.fillna(0).astype(np.int64).to_numpy()


def change_kind(t0, t1):
    """Per package: externo_A_0 (new stratum 0), bajan, suben or iguales."""
    t0, t1 = np.asarray(t0), np.asarray(t1)
    return np.select([t1 == 0, t1 < t0, t1 > t0], ["externo_A_0", "bajan", "suben"], "iguales")


def count_table(t0, kind, k):
    """Rows per stratum 1..k with n and the four changes, plus a total row."""
    df = pd.DataFrame({"tramo": t0, "cambio": kind})
    ct = pd.crosstab(df["tramo"], df["cambio"]).reindex(index=range(1, k + 1), columns=list(CHANGES), fill_value=0)
    ct.insert(0, "n", ct.sum(axis=1))
    ct = ct.reset_index()
    total = ct.drop(columns="tramo").sum().to_dict()
    total["tramo"] = "total"
    return pd.concat([ct, pd.DataFrame([total])], ignore_index=True)


def matrix_rows(scope, t0, t1):
    ct = pd.crosstab(pd.Series(t0, name="a"), pd.Series(t1, name="b"))
    return [{"alcance": scope, "tramo_suyo": int(i), "tramo_externo_A": int(j), "paquetes": int(ct.loc[i, j])}
            for i in ct.index for j in ct.columns if ct.loc[i, j]]


def scope_of(name):
    return name.split("/")[0] if name.startswith("@") else ""


# ── data ────────────────────────────────────────────────────────────────
def her_parquets_match(pwf_path, her_dir):
    """Column by column (pyarrow): her two files equal population_with_families split by
    fan_in_external > 0 and == 0, same columns, row order and values. Returns (ok, detail)."""
    pwf = pq.ParquetFile(pwf_path)
    fe = pq.read_table(pwf_path, columns=["fan_in_external"]).column(0)
    masks = {"positivo": pc.greater(fe, 0), "cero": pc.equal(fe, 0)}
    details, ok = [], True
    for key, fname in HER_FILES.items():
        path = Path(her_dir) / fname
        if not path.is_file():
            return False, f"no existe {fname}"
        hers = pq.ParquetFile(path)
        cols_h, cols_o = hers.schema_arrow.names, pwf.schema_arrow.names
        # all her columns must be ours, in the same order; ours may have more (e.g. self_deps)
        subset = [c for c in cols_o if c in cols_h] == cols_h
        bad = []
        for c in [c for c in cols_h if c in cols_o]:
            a = pq.read_table(pwf_path, columns=[c]).column(0).filter(masks[key])
            b = pq.read_table(path, columns=[c]).column(0)
            if len(a) != len(b) or not a.equals(b):
                bad.append(c)
        ok = ok and subset and not bad
        extra = [c for c in cols_o if c not in cols_h]
        details.append(f"{key}: {n_es(hers.metadata.num_rows)} filas, "
                       f"{len(cols_h)} columnas{' (todas en la nuestra, mismo orden)' if subset else ' (no todas en la nuestra)'}"
                       f"{', difieren: ' + ', '.join(bad) if bad else ', mismos valores y orden de filas'}"
                       f"{'; solo nuestras: ' + ', '.join(extra) if extra else ''}")
    return ok, "; ".join(details)


def explain_exceptions(root, exc, a_lower):
    """For each package with external-in-A > fan_in_external: its family dependents in pass 2,
    with 05's rules for fan_in_internal (skip records with error or without deps, first record of
    each lower-case name, same scope), and which of them are not in A."""
    targets = {n.lower(): n for n in exc["name"]}
    fam = {n: [] for n in exc["name"]}
    seen = set()
    for name, rec in iter_pass2(root):
        if rec.get("error"):
            continue
        deps = rec.get("deps") or []
        if not deps or name in seen:
            continue
        seen.add(name)
        sc = scope_of(name)
        if not sc:
            continue
        for dep in deps:
            dl = dep.strip().lower()
            if dl in targets and dl != name and scope_of(dl) == sc:
                fam[targets[dl]].append((rec["name"], name in a_lower))
    rows = []
    for _, r in exc.iterrows():
        outside = sorted({n for n, in_a in fam[r["name"]] if not in_a})
        rows.append({**r.to_dict(), "familia_en_registro": len(fam[r["name"]]),
                     "familia_fuera_de_A": len(outside), "dependientes_familia_fuera_de_A": " ".join(outside)})
    return pd.DataFrame(rows)


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--parquets-companera", help="folder with her two fanin_population parquets (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    p = Path(args.entrada_companera)
    pwf_path = root / "data" / "07_inclusion_packages" / "population_with_families.parquet"

    partner = SR.load_partner(p)
    edges, labels = partner["edges"], partner["labels"]
    k = len(edges)
    strata = pd.read_csv(p / "data" / "strata_definition" / "strata.csv", encoding="utf-8")
    strata = strata[strata["configuracion"] == SR.STRATA_CONFIG].sort_values("tramo")
    run = Run("strata_external_a", __file__, out, {},
              params={"strata_config": SR.STRATA_CONFIG, "edges": edges,
                      "partner_dir": str(p.resolve()), "partner_commit": partner["commit"],
                      "partner_sample_dir": partner["sample_dir"],
                      "her_parquets_dir": str(Path(args.parquets_companera).resolve())
                      if args.parquets_companera else None},
              inputs={"population_with_families": input_info(pwf_path), "x3_familias": input_info(root / X3F)})
    run.check("Los cortes de strata.csv coinciden con su run_metadata.json", edges == partner["meta_edges"],
              ", ".join(map(str, edges)))

    # her population, from population_with_families
    pop = pd.read_parquet(pwf_path, columns=POP_COLS)
    pop = pop[pop["fan_in_external"] > 0].reset_index(drop=True)
    x3f = pd.read_parquet(root / X3F, columns=["name", "f", "misma_familia"])
    pop["externo_A"] = external_in_a(pop["name"], x3f)
    pop["en_x3f"] = pop["name"].isin(set(x3f["name"]))
    pop["tramo"] = SR.assign(pop["fan_in_external"].to_numpy(), edges)
    pop["tramo_externo_A"] = np.where(pop["externo_A"] > 0, SR.assign(pop["externo_A"].to_numpy(), edges), 0)
    pop["cambio"] = change_kind(pop["tramo"], pop["tramo_externo_A"])
    n_pop = len(pop)
    per_t = pop["tramo"].value_counts().reindex(range(1, k + 1), fill_value=0).to_numpy()
    run.check("Su población: fan_in_external > 0 en population_with_families = suma de n de strata.csv",
              n_pop == int(strata["n"].sum()), f"{n_es(n_pop)} y {n_es(int(strata['n'].sum()))}")
    run.check("Paquetes por tramo iguales a los n de strata.csv", list(per_t) == [int(x) for x in strata["n"]],
              ", ".join(n_es(x) for x in per_t))
    if args.parquets_companera:
        ok, detail = her_parquets_match(pwf_path, args.parquets_companera)
        run.check("Sus dos parquets: mismos nombres, en el mismo orden, y mismos valores en las columnas comunes que "
                  "population_with_families separado por fan_in_external (> 0 y = 0)", ok, detail)
    run.check("Externo en A ≥ 0", bool((pop["externo_A"] >= 0).all()))

    # exceptions: external in A above fan_in_external
    exc = pop.loc[pop["externo_A"] > pop["fan_in_external"],
                  ["name", "fan_in", "fan_in_internal", "fan_in_external", "externo_A", "tramo", "tramo_externo_A"]]
    exc = exc.merge(x3f, on="name", how="left")
    if len(exc):
        flags = pd.read_parquet(root / "data" / "07_inclusion_packages" / "inclusion_flags.parquet",
                                columns=["name", "in_A"])
        a_lower = set(flags.loc[flags["in_A"], "name"].str.lower())
        del flags
        exc = explain_exceptions(root, exc, a_lower)
        # explained: 05's family count is reproduced, the family dependents outside A are exactly the
        # difference with x3 with families, and the package has no dependents in A beyond its registry fan_in
        explained = (exc["familia_en_registro"] == exc["fan_in_internal"]) & \
                    (exc["fan_in_internal"] - exc["misma_familia"] == exc["familia_fuera_de_A"]) & \
                    (exc["familia_fuera_de_A"] > 0) & (exc["f"] <= exc["fan_in"])
        run.check("Cada paquete con externo en A > fan_in_external se explica por dependientes de su familia "
                  "fuera de A, que 05 cuenta en fan_in_internal", bool(explained.all()),
                  f"{n_es(len(exc))} paquetes; explicados {n_es(int(explained.sum()))}")
    else:
        exc = pd.DataFrame(columns=["name"])
    exc.to_csv(out / "excepciones.csv", index=False, encoding="utf-8")

    pop_tab = count_table(pop["tramo"], pop["cambio"], k)
    pop_tab.to_csv(out / "poblacion.csv", index=False, encoding="utf-8")

    # her sample
    sample, recovered = SR.recover_names(partner["sample"], partner["attempts"])
    if "in_sample" in sample.columns:
        sample = sample[pd.to_numeric(sample["in_sample"]) == 1]
    sample = sample[["tramo", "order", "name", "fan_in_external"]].copy()
    sample["tramo"] = pd.to_numeric(sample["tramo"]).astype(int)
    sample["fan_in_external"] = pd.to_numeric(sample["fan_in_external"]).astype(np.int64)
    m = sample.merge(pop[["name", "fan_in_external", "externo_A", "tramo", "tramo_externo_A", "cambio"]],
                     on="name", how="left", suffixes=("", "_pob"), indicator=True)
    run.check("Muestra: todos sus paquetes están en su población", bool((m["_merge"] == "both").all()),
              f"{n_es(len(m))} paquetes; {recovered} nombres recuperados")
    run.check("Muestra: su tramo es el que dan sus cortes con fan_in_external",
              bool((m["tramo"] == m["tramo_pob"]).all()), f"{n_es(int((m['tramo'] == m['tramo_pob']).sum()))} iguales")
    run.check("Muestra: su fan_in_external es el de population_with_families",
              bool((m["fan_in_external"] == m["fan_in_external_pob"]).all()))
    samp_tab = count_table(m["tramo"], m["cambio"], k)
    samp_tab.to_csv(out / "muestra.csv", index=False, encoding="utf-8")
    m[["tramo", "order", "name", "fan_in_external", "externo_A", "tramo_externo_A", "cambio"]].to_csv(
        out / "muestra_paquetes.csv", index=False, encoding="utf-8")
    pd.DataFrame(matrix_rows("poblacion", pop["tramo"], pop["tramo_externo_A"]) +
                 matrix_rows("muestra", m["tramo"], m["tramo_externo_A"])).to_csv(
        out / "matriz.csv", index=False, encoding="utf-8")
    for tab, name in ((pop_tab, "población"), (samp_tab, "muestra")):
        body = tab[tab["tramo"] != "total"]
        run.check(f"En la {name}, por tramo: externo A 0 + bajan + suben + iguales = n",
                  bool((body[list(CHANGES)].sum(axis=1) == body["n"]).all()))

    not_x3f = int((~pop["en_x3f"]).sum())
    fam_only = int((pop["en_x3f"] & (pop["externo_A"] == 0)).sum())
    run.counts = {"poblacion": n_pop, "muestra": len(m), "poblacion_fuera_de_x3f": not_x3f,
                  "poblacion_externo_A_0_en_x3f": fam_only,
                  **{f"poblacion_{c}": int((pop["cambio"] == c).sum()) for c in CHANGES},
                  **{f"muestra_{c}": int((m["cambio"] == c).sum()) for c in CHANGES},
                  "excepciones": int(len(exc))}

    # ── report ─────────────────────────────────────────────────────────
    def md_counts(tab):
        rows = []
        for _, r in tab.iterrows():
            lab = "**Total**" if r["tramo"] == "total" else f"{int(r['tramo'])} ({labels[int(r['tramo']) - 1]})"
            rows.append([lab] + [n_es(r[c]) for c in ("n",) + CHANGES] +
                        [p_es(r["externo_A_0"] / r["n"]) if r["n"] else "—",
                         p_es((r["bajan"] + r["suben"]) / r["n"]) if r["n"] else "—"])
        return md_table(["Tramo (el suyo)", "Paquetes", "Externo en A = 0", "Bajan", "Suben", "Iguales",
                         "% a externo A 0", "% cambia de tramo"], rows)
    L = ["# Su estratificación con el Fan-In externo contado solo en A\n",
         f"{LABEL} Lo de tu compañera se leyó de `{p.name}` (commit {(partner['commit'] or '?')[:7]}), sin modificarlo "
         "ni correr sus scripts.\n",
         "## Definición\n",
         f"- **Sus tramos:** \"{SR.STRATA_CONFIG}\", cortes {', '.join(map(str, edges))}, asignados con "
         "`fan_in_external` (dependientes de producción fuera de su scope, en todo el registro).",
         "- **Externo en A:** `f − misma_familia` de x3 con familias, es decir, los dependientes de producción que "
         "están en A y fuera de su familia. Vale 0 si el paquete no está en x3 con familias (Fan-In limpio 0).",
         "- Se asigna con los mismos cortes. \"Externo en A = 0\" significa que pasaría al grupo sin Fan-In.\n",
         f"## Su población ({n_es(n_pop)} paquetes)\n", md_counts(pop_tab),
         f"De los {n_es(int((pop['cambio'] == 'externo_A_0').sum()))} con externo en A = 0, {n_es(not_x3f)} no están "
         f"en G1 limpio (Fan-In limpio 0) y {n_es(fam_only)} tienen todos sus dependientes de A en su familia. "
         "La matriz tramo × tramo está en `matriz.csv`.\n",
         f"## Su muestra de JTMetrics ({n_es(len(m))} paquetes)\n", md_counts(samp_tab),
         "La lista por paquete está en `muestra_paquetes.csv`.\n",
         "## Paquetes con externo en A mayor que `fan_in_external`\n"]
    if len(exc):
        L += [md_table(["Paquete", "fan_in", "fan_in_internal (05)", "fan_in_external", "f (en A)",
                        "misma_familia (en A)", "Externo en A", "Tramo suyo → externo A",
                        "Dependientes de su familia fuera de A"],
                       [[r["name"], n_es(r["fan_in"]), n_es(r["fan_in_internal"]), n_es(r["fan_in_external"]),
                         n_es(r["f"]), n_es(r["misma_familia"]), n_es(r["externo_A"]),
                         f"{int(r['tramo'])} → {int(r['tramo_externo_A'])}",
                         ", ".join(f"`{x}`" for x in str(r["dependientes_familia_fuera_de_A"]).split()) or "—"]
                        for _, r in exc.iterrows()]),
              "Esos dependientes tienen otro registro con el mismo nombre en minúsculas (por eso quedan fuera de A, por "
              "nombre repetido). Su 05 cuenta `fan_in_internal` con el primer registro de cada nombre que tiene "
              "dependencias, y su `fan_in` sale del 03, que usa el último. Aquí el primero depende del paquete y el "
              "último no, así que su `fan_in_external` (= `fan_in` − `fan_in_internal`) queda por debajo. La revisión "
              "completa está en `revision_05/reporte.md`. Se informa y no se corrige.\n"]
    else:
        L += ["Ninguno.\n"]
    L += [run.checks_md()]
    (out / "reporte.md").write_text("\n".join(L), encoding="utf-8")
    finish(run)


if __name__ == "__main__":
    main()
