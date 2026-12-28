#!/usr/bin/env python3
"""
review_05_internal.py -- read-only review of the partner's 05: family dependents counted in
fan_in_internal that are not in fan_in (as data for her; changes nothing of hers).

fan_in comes from 03 (03_build_dependency_graph.py): for each lower-case name it keeps the deps of
the LAST non-error record without sin_version (deps_de[nombre] = ..., line 65) and counts every
dependency whose target is a node (lines 82-88). 05 subtracts the self-dependencies it counts
itself (lines 786-789). fan_in_internal comes from 05 (load_dependency_check, lines 298-325): for
each lower-case name it keeps the FIRST non-error record with deps (the `seen` set) and counts
dependencies of the same scope whose target is in its universe (05's universe also holds the names
whose only records failed with an error other than 404). fan_in_external = fan_in - fan_in_internal,
clipped at 0 (lines 793-794). When two records share a lower-case name and their deps differ, the
two counts can disagree.

This script reproduces both rules from pass 2, checks that they give exactly her fan_in and
fan_in_internal for every package of population_with_families, and per package measures
  over  = family dependents counted in fan_in_internal but not in fan_in,
  under = family dependents counted in fan_in but not in fan_in_internal,
the external Fan-In consistent with fan_in (fan_in - family dependents in fan_in), and its stratum
with her final cuts.

Input : data/pasada2/*.jsonl, data/07_inclusion_packages/population_with_families.parquet,
        <partner>/data/strata_definition/strata.csv, her two samples
Output: data/strata_external_a/revision_05/ (reporte.md, resumen.csv, paquetes.csv, run_metadata.json)

    python strata_relations/review_05_internal.py --entrada-companera ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "farms"))
import strata_relations as SR  # noqa: E402
from common import Run, finish, input_info, iter_pass2, md_table, n_es, p_es  # noqa: E402

OUT_SUB = Path("data") / "strata_external_a" / "revision_05"
LABEL = ("**Revisión del 05 de la compañera (solo lectura, como dato para ella).** No modifica nada suyo, no corre "
         "sus scripts y no cambia sus tramos, su población ni su muestra.")


def scope_of(name):
    return name.split("/")[0] if name.startswith("@") else ""


# ── the two rules (pure functions, tested on hand-made records) ─────────
def family_counter(name, deps, members):
    """Same-scope dependencies of one record, without self, whose target is in `members`."""
    sc = scope_of(name)
    c = Counter()
    if not sc:
        return c
    for d in deps:
        if d != name and d in members and scope_of(d) == sc:
            c[d] += 1
    return c


def select_records(records):
    """records: list of (sin_version, deps) of one lower-case name, in file order (no error records).
    Returns (deps used by 05, deps used by 03): 05 = first record with deps; 03 = last record
    without sin_version (its deps may be empty). None when there is no such record."""
    sel05 = next((deps for _, deps in records if deps), None)
    sel03 = next((deps for sv, deps in reversed(records) if not sv), None)
    return sel05, sel03


class Tally:
    """Accumulates, per target: fan_in as 03 counts it (all deps to nodes, self included), the
    self-dependencies as 05 counts them, fan_in_internal as 05 counts it, the family deps that are
    in fan_in, and over / under per target."""

    def __init__(self, nodes, universe):
        self.nodes, self.universe = nodes, universe
        self.fanin03, self.self05, self.self03 = Counter(), Counter(), Counter()
        self.int05, self.fam03, self.over, self.under = Counter(), Counter(), Counter(), Counter()

    def add(self, name, sel05, sel03):
        c05 = c03 = Counter()
        if sel05:
            self.self05[name] += sum(1 for d in sel05 if d == name)
            c05 = family_counter(name, sel05, self.universe)
            self.int05.update(c05)
        if sel03:
            for d in sel03:
                if d in self.nodes:
                    self.fanin03[d] += 1
                    if d == name:
                        self.self03[name] += 1
            c03 = family_counter(name, sel03, self.nodes)
            self.fam03.update(c03)
        if c05 != c03:
            for t in set(c05) | set(c03):
                diff = c05[t] - c03[t]
                if diff > 0:
                    self.over[t] += diff
                elif diff < 0:
                    self.under[t] -= diff


def tally_pass2(root):
    """Two passes over pass 2: names (nodes, 05's universe, names with several records), then the counts."""
    counts, err_names = Counter(), set()
    for name, rec in iter_pass2(root):
        if rec.get("error"):
            if "404" not in str(rec["error"]):
                err_names.add(name)
            continue
        counts[name] += 1
    nodes = set(counts)
    multi = {n for n, c in counts.items() if c > 1}
    del counts
    universe = nodes | err_names
    tally = Tally(nodes, universe)
    buffer = {}
    for name, rec in iter_pass2(root):
        if rec.get("error"):
            continue
        sv = bool(rec.get("sin_version"))
        deps = [d.strip().lower() for d in (rec.get("deps") or [])]
        if name in multi:
            buffer.setdefault(name, []).append((sv, deps))
            continue
        tally.add(name, deps or None, None if sv else deps)
    for name, records in buffer.items():
        tally.add(name, *select_records(records))
    return tally, {"nodes": len(nodes), "names_with_several_records": len(multi),
                   "error_names_not_404_only": len(err_names - nodes)}


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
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
    run = Run("review_05_internal", __file__, out, {},
              params={"strata_config": SR.STRATA_CONFIG, "edges": edges, "partner_dir": str(p.resolve()),
                      "partner_commit": partner["commit"]},
              inputs={"population_with_families": input_info(pwf_path),
                      "pasada2": input_info(root / "data" / "pasada2")})

    tally, pass_counts = tally_pass2(root)
    pop = pd.read_parquet(pwf_path, columns=["name", "scope_size", "fan_in", "fan_in_internal", "fan_in_external"])

    def col(counter):
        return pop["name"].map(counter).fillna(0).astype(np.int64)
    pop["fan_in_rep"] = (col(tally.fanin03) - col(tally.self05)).clip(lower=0)
    pop["internal_rep"] = col(tally.int05)
    pop["familia_en_fan_in"] = col(tally.fam03)
    pop["sobra"] = col(tally.over)
    pop["falta"] = col(tally.under)
    pop["self_distinto"] = col(tally.self05) != col(tally.self03)
    run.check("La regla del 03 reproduce su fan_in en todo population_with_families",
              bool((pop["fan_in_rep"] == pop["fan_in"]).all()),
              f"{n_es(int((pop['fan_in_rep'] != pop['fan_in']).sum()))} distintos de {n_es(len(pop))}")
    run.check("La regla del 05 reproduce su fan_in_internal en todo population_with_families",
              bool((pop["internal_rep"] == pop["fan_in_internal"]).all()),
              f"{n_es(int((pop['internal_rep'] != pop['fan_in_internal']).sum()))} distintos")
    run.check("fan_in_internal − sobra + falta = dependientes de su familia que están en fan_in",
              bool((pop["fan_in_internal"] - pop["sobra"] + pop["falta"] == pop["familia_en_fan_in"]).all()))

    pop["externo_bruto"] = pop["fan_in"] - pop["fan_in_internal"]          # before 05's clip at 0
    pop["externo_corregido"] = pop["fan_in"] - pop["familia_en_fan_in"]
    pop["cambio_externo"] = pop["externo_corregido"] - pop["fan_in_external"]
    pop["tramo"] = np.where(pop["fan_in_external"] > 0, SR.assign(pop["fan_in_external"].to_numpy(), edges), 0)
    pop["tramo_corregido"] = np.where(pop["externo_corregido"] > 0,
                                      SR.assign(pop["externo_corregido"].clip(lower=0).to_numpy(), edges), 0)
    sample, _ = SR.recover_names(partner["sample"], partner["attempts"])
    zdir = SR.partner_sample_dir(p, zero=True)
    zs = pd.read_csv(zdir / "sample.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    za = pd.read_csv(zdir / "attempts.csv", encoding="utf-8", keep_default_na=False, dtype={"name": str})
    zs, _ = SR.recover_names(zs, za)
    pop["muestra"] = np.where(pop["name"].isin(set(sample["name"])), "positiva",
                              np.where(pop["name"].isin(set(zs["name"])), "sin_fan_in", ""))

    over = pop["sobra"] > 0
    under = pop["falta"] > 0
    pos = pop["fan_in_external"] > 0
    groups = {"sobra": over, "falta": under}
    rows = []
    for key, m in groups.items():
        g = pop[m]
        rows.append({"grupo": key, "paquetes_A": int(m.sum()), "en_su_poblacion_positiva": int((m & pos).sum()),
                     "en_su_poblacion_cero": int((m & ~pos).sum()),
                     "en_su_muestra_positiva": int((m & (pop["muestra"] == "positiva")).sum()),
                     "en_su_muestra_sin_fan_in": int((m & (pop["muestra"] == "sin_fan_in")).sum()),
                     "dependientes": int(g["sobra" if key == "sobra" else "falta"].sum()),
                     "cambio_externo_suma": int(g["cambio_externo"].sum()),
                     "cambio_externo_mediana": float(g["cambio_externo"].median()) if len(g) else np.nan,
                     "cambio_externo_min": int(g["cambio_externo"].min()) if len(g) else 0,
                     "cambio_externo_max": int(g["cambio_externo"].max()) if len(g) else 0,
                     "cambian_de_tramo": int((g["tramo"] != g["tramo_corregido"]).sum()),
                     "de_0_a_mayor": int(((g["tramo"] == 0) & (g["tramo_corregido"] > 0)).sum()),
                     "de_mayor_a_0": int(((g["tramo"] > 0) & (g["tramo_corregido"] == 0)).sum()),
                     "suben_de_tramo": int(((g["tramo"] > 0) & (g["tramo_corregido"] > g["tramo"])).sum()),
                     "bajan_de_tramo": int(((g["tramo_corregido"] > 0) & (g["tramo_corregido"] < g["tramo"])).sum())})
    res = pd.DataFrame(rows)
    res.to_csv(out / "resumen.csv", index=False, encoding="utf-8")
    keep = ["name", "scope_size", "fan_in", "fan_in_internal", "fan_in_external", "familia_en_fan_in", "sobra",
            "falta", "externo_corregido", "cambio_externo", "tramo", "tramo_corregido", "muestra"]
    pop.loc[over | under, keep].sort_values(["sobra", "falta", "name"], ascending=[False, False, True]).to_csv(
        out / "paquetes.csv", index=False, encoding="utf-8")
    neg_raw = int((pop["externo_bruto"] < 0).sum())
    neg_corr = int((pop["externo_corregido"] < 0).sum())
    self_diff = int(pop["self_distinto"].sum())
    run.check("Paquetes con sobra o falta = filas de paquetes.csv", int((over | under).sum()) ==
              len(pd.read_csv(out / "paquetes.csv")))
    run.counts = {**pass_counts, "poblacion_A": len(pop), "con_sobra": int(over.sum()), "con_falta": int(under.sum()),
                  "con_las_dos": int((over & under).sum()), "externo_negativo_antes_del_recorte": neg_raw,
                  "externo_corregido_negativo": neg_corr, "autodependencias_distintas_03_05": self_diff}
    o, u = res.iloc[0], res.iloc[1]

    # ── report ─────────────────────────────────────────────────────────
    def line(r):
        return [r["grupo"], n_es(r["paquetes_A"]), n_es(r["en_su_poblacion_positiva"]), n_es(r["en_su_poblacion_cero"]),
                n_es(r["en_su_muestra_positiva"]), n_es(r["en_su_muestra_sin_fan_in"]), n_es(r["dependientes"])]

    def line2(r):
        return [r["grupo"], n_es(r["cambio_externo_suma"]), SR.d_es(r["cambio_externo_mediana"], 1) if
                pd.notna(r["cambio_externo_mediana"]) else "—",
                f"{n_es(r['cambio_externo_min'])} a {n_es(r['cambio_externo_max'])}", n_es(r["cambian_de_tramo"]),
                n_es(r["de_0_a_mayor"]), n_es(r["de_mayor_a_0"]), n_es(r["suben_de_tramo"]), n_es(r["bajan_de_tramo"])]
    top = pop[over].sort_values("sobra", ascending=False).head(10)
    L = ["# Revisión del 05: dependientes de su familia en `fan_in_internal` que no están en `fan_in`\n",
         f"{LABEL} Cortes finales leídos de `{p.name}` (commit {(partner['commit'] or '?')[:7]}).\n",
         "## Causa, en el código\n",
         "- **`fan_in` sale del 03** (`03_build_dependency_graph.py`). Para cada nombre en minúsculas guarda las "
         "dependencias del **último** registro sin error y sin `sin_version` (`deps_de[nombre] = ...`, línea 65; los "
         "errores se saltan en 55-57 y `sin_version` en 61-63), y cuenta cada dependencia cuyo destino es un nodo "
         "(líneas 82-88). El 05 le resta las autodependencias que cuenta él (líneas 786-789).",
         "- **`fan_in_internal` sale del 05** (`load_dependency_check`, líneas 298-325). Salta los registros con error "
         "(302-303) y sin dependencias (304-306), y para cada nombre en minúsculas usa el **primero** con dependencias "
         "(`seen`, 307-310). Cuenta las de su mismo scope cuyo destino está en su universo (320-325).",
         "- `fan_in_external = (fan_in − fan_in_internal).clip(lower=0)` (líneas 793-794).",
         "- Cuando dos registros tienen el mismo nombre en minúsculas (por ejemplo `@beisen/Transfer` y "
         "`@beisen/transfer`) y sus dependencias difieren, el 03 usa uno y el 05 el otro. Esos nombres quedan fuera de A "
         "por el criterio de nombre único (líneas 173-175), pero sus dependencias siguen contando en el Fan-In de otros.\n",
         f"Reproducción: con las dos reglas, este script da exactamente su `fan_in` y su `fan_in_internal` en los "
         f"{n_es(len(pop))} paquetes de `population_with_families` (ver verificaciones). En pasada2 hay "
         f"{n_es(pass_counts['names_with_several_records'])} nombres en minúsculas con más de un registro sin error.\n",
         "## Cuántos paquetes\n",
         "- **sobra:** `fan_in_internal` cuenta dependientes de su familia que no están en su `fan_in` (lo que se "
         "preguntó). Su `fan_in_external` queda por debajo.",
         "- **falta (dato):** al revés, `fan_in` cuenta dependientes de su familia que `fan_in_internal` no cuenta. Su "
         "`fan_in_external` queda por encima.\n",
         md_table(["Grupo", "Paquetes en A", "En su población (> 0)", "En su población (= 0)", "En su muestra",
                   "En su muestra sin Fan-In", "Dependientes de diferencia"], [line(o), line(u)]),
         "## Si se corrigiera\n",
         "Externo corregido = `fan_in` − dependientes de su familia que están en `fan_in`. Tramos con sus cortes "
         f"finales ({', '.join(map(str, edges))}); tramo 0 = `fan_in_external` = 0.\n",
         md_table(["Grupo", "Cambio del externo (suma)", "Mediana", "Mínimo a máximo", "Cambian de tramo",
                   "De 0 a > 0", "De > 0 a 0", "Suben", "Bajan"], [line2(o), line2(u)]),
         f"- **`fan_in_external` negativo:** su 05 lo recorta en 0. Antes del recorte, `fan_in − fan_in_internal` es "
         f"negativo en **{n_es(neg_raw)}** paquetes; con la corrección, en {n_es(neg_corr)}.",
         f"- Paquetes con autodependencias contadas distinto por el 03 y el 05: {n_es(self_diff)}.\n",
         "## Los 10 con más dependientes de sobra\n",
         md_table(["Paquete", "fan_in", "fan_in_internal", "fan_in_external", "Sobra", "Externo corregido",
                   "Tramo → corregido"],
                  [[r["name"], n_es(r["fan_in"]), n_es(r["fan_in_internal"]), n_es(r["fan_in_external"]),
                    n_es(r["sobra"]), n_es(r["externo_corregido"]), f"{int(r['tramo'])} → {int(r['tramo_corregido'])}"]
                   for _, r in top.iterrows()]),
         "La lista completa está en `paquetes.csv`.\n",
         run.checks_md()]
    (out / "reporte.md").write_text("\n".join(L), encoding="utf-8")
    finish(run)


if __name__ == "__main__":
    main()
