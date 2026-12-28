#!/usr/bin/env python3
"""
sample_use_author_v2.py -- the partner's two final JTMetrics samples (commit 8d2c652) by who uses the package and
who publishes it (plan AA.5, step 4c). Exploratory: it changes neither her samples nor their weights nor any
decision.

sample_use_author.py (v1, run against her 3e35e2c) is imported and not modified; its outputs in
data/strata_sample_use/ are not touched. Only what the new samples force changes (plan AA.5, table of 4c):
  1  sizes: 2.284 packages (400, 398, 392, 378, 356, 360) and 400; N_h from her new allocation.csv (stage y2);
  2  "sin Fan-In" means fan_in_external = 0, which is how her zero sample was drawn;
  3  the zero sample is checked against fan_in_external = 0 (in sample.csv and in population_with_families);
     the packages with fan_in > 0 (used only by their family) are reported as data;
  4  validity: her samples require code (25% of the lines in .js, .cjs or .ts) and at least one file measured
     by JTMetrics; the attempts table gets no_files_measured;
  5  the .d.ts files are deleted before measuring, so they are described from the tarball only, labelled "no
     medidos", and n_files <= files_in_tarball - dts_files - min_js_files is checked;
  6  the columns she dropped are not used; instability_mean and centrality_median keep their code;
  7  the use groups are read from data/strata_relations_v2/muestra_alineacion.csv;
  8  interno / externo are measured without the use by the family: external in A = f - misma_familia (x3 with
     families); interno = all those dependents are of its own account, externo = at least one of another account
     (otros >= 1), no_se_sabe = none of another account seen but some account not observable, externo_A_0 = no
     package of A outside its family uses it (data).

Stage y1 (diagnostic) compares the use groups on NO metric. It writes the composition per stratum, the
single-file packages per group and stratum, the distribution of instability_mean and centrality_median by
package type with the default-value criteria of plan Y2.4 (compared with v1's result), the .d.ts of the tarball,
and the sampling attempts.

Stage congelar writes lecturas_fijadas.md: v1's frozen text (sha256 2ce52a0c...) with only the changes of the
table, each replacement checked to occur exactly once. Before freezing it checks that v1's text is the frozen
one, that y1 v2 gives the same default-value criteria as v1, and that every figure the text quotes (2024 share
of the discarded and accepted attempts, interno / externo of stratum 1, zero-sample packages used only by their
family, the cuts) is what the data give. Stage y2 refuses to run if the frozen text changed; it runs v1's
comparisons (v1's helpers, imported) without the .d.ts robustness and with the new groups.

Input : <partner>/data/sample_jtmetrics{,_zero}/{sample,attempts,package_metrics}.csv,
        <partner>/jtmetrics/sample_metrics.py,
        data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/exploration/farms/02_signals/signals.parquet, data/exploration/farms/03b_osv/mal.parquet,
        account files of 3c, 2c, data/strata_sample_use/npm_user_zero/ and data/strata_sample_use_v2/npm_user_v2/,
        data/strata_relations_v2/muestra_alineacion.csv,
        data/strata_sample_use/y1_diagnostico/{inestabilidad,centralidad}.csv (v1, read only, for the comparison)
        data/exploration/fanin_explain/cuentas_internas.csv (x3's cuenta A, compared in memory only)
Output: data/strata_sample_use_v2/y1_diagnostico/ (diagnostico.md, CSVs, run_metadata.json);
        data/strata_sample_use_v2/lecturas_fijadas.{md,sha256};
        data/strata_sample_use_v2/ (y2: reporte.md, CSVs, 2 PNG, paquetes.parquet, run_metadata.json)

    python strata_relations/sample_use_author_v2.py --etapa y1 --entrada-companera ..\\Ecosistema-npm-revision
    python strata_relations/sample_use_author_v2.py --etapa congelar --entrada-companera ..\\Ecosistema-npm-revision
    python strata_relations/sample_use_author_v2.py --etapa y2 --entrada-companera ..\\Ecosistema-npm-revision
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "farms"))
sys.path.insert(0, str(HERE))
import sample_use_author as SUA  # noqa: E402   v1, imported and not modified
import strata_relations as SR  # noqa: E402
import strata_relations_v2 as SR2  # noqa: E402
from common import Run, atomic_write_text, d_es, finish, input_info, md_table, n_es, p_es  # noqa: E402

LABEL = ("Exploratorio: caracteriza las dos muestras finales de JTMetrics según quién las usa y quién las publica; "
         "no cambia las muestras, sus pesos ni ninguna decisión.")
OUT_SUB = Path("data") / "strata_sample_use_v2"
V1_Y1 = SUA.OUT_SUB / "y1_diagnostico"
PARTNER_COMMIT = "8d2c652"
POSITIVE, ZERO = SUA.POSITIVE, SUA.ZERO
GROUPS = ("interno", "externo", "externo_A_0", "no_se_sabe")
GROUP_LABEL = {"interno": "interno (fuera de su familia, solo su cuenta)", "externo": "externo (lo usa otra cuenta)",
               "externo_A_0": "externo en A = 0 (dato)", "no_se_sabe": "no se sabe", "sin_fanin": "sin Fan-In"}
PATHS = {"population": SUA.PATHS["population"], "x3_familias": SUA.PATHS["x3_familias"],
         "signals": SUA.PATHS["signals"], "mal": SUA.PATHS["mal"], "acc_3c": SUA.PATHS["acc_3c"],
         "acc_2c": SUA.PATHS["acc_2c"], "acc_zero": SUA.PATHS["acc_zero"],
         "acc_v2": OUT_SUB / "npm_user_v2" / "npm_user.parquet",
         "alignment": SR2.OUT_SUB / "muestra_alineacion.csv"}
SAMPLE_NUM = ("fan_in", "fan_in_external", "files_in_tarball", "lines_dts", "lines_supported", "lines_min_js")
VALIDITY = ("las dos muestras exigen código (el 25% de las líneas en `.js`, `.cjs` o `.ts`) **y que JTMetrics haya "
            "medido al menos un archivo**")


# ── data ────────────────────────────────────────────────────────────────
def load_ours(root):
    r = Path(root)
    pop = pd.read_parquet(r / PATHS["population"], columns=["name", "created_year", "fan_in", "fan_in_external",
                                                            "scope_size"])
    x3f = pd.read_parquet(r / PATHS["x3_familias"], columns=["name", "f", "misma_familia", "solo_familia_o_autor"])
    sig = pd.read_parquet(r / PATHS["signals"], columns=["name", "mark_direct", "mark_propagated"])
    mal = pd.read_parquet(r / PATHS["mal"], columns=["name", "n_mal"])
    acc = []
    for k in ("acc_3c", "acc_2c", "acc_zero", "acc_v2"):
        if (r / PATHS[k]).exists():
            a = pd.read_parquet(r / PATHS[k], columns=["name", "status", "publisher"])
            acc.append(a[(a["status"] == "ok") & a["publisher"].notna()][["name", "publisher"]])
    acc = pd.concat(acc).drop_duplicates("name") if acc else pd.DataFrame(columns=["name", "publisher"])
    x3i = x3f.set_index("name")
    return {"pop": pop.set_index("name"), "ext": x3i["f"] - x3i["misma_familia"],
            "solo": x3i["solo_familia_o_autor"],
            "marked": set(sig.loc[sig["mark_direct"] | sig["mark_propagated"], "name"]),
            "direct": set(sig.loc[sig["mark_direct"], "name"]), "propagated": set(sig.loc[sig["mark_propagated"], "name"]),
            "mal": set(mal.loc[mal["n_mal"] > 0, "name"]),
            "accounts": set(acc["name"]), "publisher": acc.set_index("name")["publisher"],
            "sources": [k for k in ("acc_3c", "acc_2c", "acc_zero", "acc_v2") if (r / PATHS[k]).exists()]}


def tag(df, ours, zero):
    d = df.copy()
    year = d["name"].map(ours["pop"]["created_year"])
    d["anio_2024"] = year == SUA.FOCUS_YEAR
    d["marcado_v1"] = d["name"].isin(ours["marked"])
    d["mal_id"] = d["name"].isin(ours["mal"])
    d["con_cuenta"] = d["name"].isin(ours["accounts"])
    if zero:
        d["grupo"] = "sin_fanin"
    else:
        d["grupo"] = [SR2.use_group(ours["ext"].get(n, 0), SUA.solo_value(ours["solo"], n)) for n in d["name"]]
    d["familia"] = pd.to_numeric(d["familia"], errors="coerce").fillna(0).astype(int)
    return d


def load_samples(partner, ours):
    samples = {}
    for label, zero in ((POSITIVE, False), (ZERO, True)):
        s, att, pm, rec, sd = SUA.load_partner_sample(partner, zero)
        for c in SAMPLE_NUM:
            s[c] = pd.to_numeric(s[c], errors="coerce")
        s = tag(s, ours, zero)
        keep = ["name", "tramo", "order", "familia", "grupo", "anio_2024", "marcado_v1", "mal_id", "con_cuenta"] + \
            list(SAMPLE_NUM)
        m = s[keep].merge(pm.drop(columns=["tramo", "fan_in", "fan_in_external", "familia"], errors="ignore"),
                          on="name", how="left", validate="one_to_one")
        m["tipo"] = [SUA.package_type(n, e) for n, e in zip(m["n_files"], m["edges_per_file"])]
        samples[label] = {"s": m, "att": att, "rec": rec, "dir": sd.relative_to(Path(partner)).as_posix()}
    return samples


def default_summary(dist):
    """{(metric, sample, type): reason} of the types flagged as default value."""
    d = dist[dist["valor_por_defecto"].astype(str).str.lower() == "true"]
    return {(r.metrica, r.muestra, r.tipo): str(r.motivo) for r in d.itertuples()}


def same_defaults(v2, v1):
    """Same flagged (metric, sample, type) with the same reason. v1 may be None (not available)."""
    return None if v1 is None else v2 == v1


def read_v1_defaults(root, folder=V1_Y1):
    frames = []
    for f, metric in (("inestabilidad.csv", "instability_mean"), ("centralidad.csv", "centrality_median")):
        p = Path(root) / folder / f
        if not p.exists():
            return None
        frames.append(pd.read_csv(p, keep_default_na=False).assign(metrica=metric))
    return default_summary(pd.concat(frames, ignore_index=True))


# ── stage y1 ────────────────────────────────────────────────────────────
def stage_y1(root, partner, run):
    ours = load_ours(root)
    samples = load_samples(partner, ours)
    for label in (POSITIVE, ZERO):
        m, rec = samples[label]["s"], samples[label]["rec"]
        run.check(f"{label}: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv)",
                  bool((m["name"] != "").all()), f"{n_es(len(m))} paquetes; {rec} recuperados")
        run.check(f"{label}: todos los paquetes de la muestra tienen métricas", bool(m["n_files"].notna().all()),
                  f"{n_es(int(m['n_files'].isna().sum()))} sin métricas")
        bound = m["files_in_tarball"] - m["dts_files"] - m["min_js_files"]
        run.check(f"{label}: n_files ≤ archivos del tarball − .d.ts − .min.js (los .d.ts no se miden)",
                  bool((m["n_files"] <= bound).all()), f"{n_es(int((m['n_files'] <= bound).sum()))} de {n_es(len(m))}")
        run.check(f"{label}: todos tienen al menos un archivo medido", bool((m["n_files"] >= 1).all()))
    pos, zer = samples[POSITIVE]["s"], samples[ZERO]["s"]
    pop = ours["pop"]

    # checks against the population and strata_relations_v2
    in_pop = pos["name"].isin(pop.index)
    same_fe = pos["fan_in_external"].to_numpy() == pos["name"].map(pop["fan_in_external"]).to_numpy()
    run.check("Fan-In > 0: todos en A, con su fan_in_external > 0 igual al de population_with_families",
              bool(in_pop.all() and same_fe.all() and (pos["fan_in_external"] > 0).all()), f"{n_es(len(pos))} paquetes")
    al_path = Path(root) / PATHS["alignment"]
    if al_path.exists():
        al = pd.read_csv(al_path, keep_default_na=False, dtype=str)
        al_key = set(zip(al["tramo"].astype(int), al["order"].astype(int), al["name"]))
        run.check("Fan-In > 0: los mismos paquetes, tramo y orden que muestra_alineacion.csv (v2)",
                  al_key == set(zip(pos["tramo"], pos["order"], pos["name"])), f"{n_es(len(al_key))} filas")
        al_group = dict(zip(al["name"], al["grupo"]))
        same = sum(al_group.get(n) == g for n, g in zip(pos["name"], pos["grupo"]))
        run.check("Fan-In > 0: el grupo de uso coincide con muestra_alineacion.csv (v2)", same == len(pos),
                  f"{n_es(same)} de {n_es(len(pos))}")
    else:
        run.check("Fan-In > 0: los mismos paquetes, tramo y orden que muestra_alineacion.csv (v2)", False,
                  f"falta {PATHS['alignment'].as_posix()}: correr antes strata_relations_v2.py")
    zin = zer["name"].isin(pop.index)
    z_pop0 = zer["name"].map(pop["fan_in_external"]) == 0
    z_smp0 = zer["fan_in_external"] == 0
    z_fam_only = int((zer["name"].map(pop["fan_in"]) > 0).sum())
    run.check("Sin Fan-In: todos en A y con fan_in_external = 0, en sample.csv y en population_with_families",
              bool(zin.all() and z_pop0.all() and z_smp0.all()),
              f"{n_es(int(zin.sum()))} en A; {n_es(int(z_pop0.sum()))} y {n_es(int(z_smp0.sum()))} con 0; "
              f"{n_es(z_fam_only)} con fan_in > 0 (dato)")

    # 1. composition
    comp = (pos.groupby(["tramo", "grupo", "familia"]).agg(paquetes=("name", "size"), creados_2024=("anio_2024", "sum"),
                                                          marcados_v1=("marcado_v1", "sum"), mal_id=("mal_id", "sum"))
            .reset_index())
    comp.insert(0, "muestra", POSITIVE)
    zc = (zer.groupby(["familia"]).agg(paquetes=("name", "size"), creados_2024=("anio_2024", "sum"),
                                       marcados_v1=("marcado_v1", "sum"), mal_id=("mal_id", "sum")).reset_index())
    zc.insert(0, "grupo", "sin_fanin")
    zc.insert(0, "tramo", 0)
    zc.insert(0, "muestra", ZERO)
    comp = pd.concat([comp, zc], ignore_index=True)
    run.check("La composición suma el total de cada muestra",
              int(comp.loc[comp["muestra"] == POSITIVE, "paquetes"].sum()) == len(pos)
              and int(comp.loc[comp["muestra"] == ZERO, "paquetes"].sum()) == len(zer),
              f"{n_es(len(pos))} y {n_es(len(zer))}")
    zero_extra = {"directa": int(zer["name"].isin(ours["direct"]).sum()),
                  "propagada": int(zer["name"].isin(ours["propagated"]).sum()), "solo_familia": z_fam_only}

    # 2. single-file packages per group and stratum (a count, not a comparison of metrics)
    one = pd.concat([pos, zer]).assign(muestra=lambda d: np.where(d["grupo"] == "sin_fanin", ZERO, POSITIVE))
    one["un_archivo"] = one["n_files"] == 1
    one["inestabilidad_vacia"] = one["instability_mean"].isna()
    single = (one.groupby(["muestra", "tramo", "grupo"]).agg(paquetes=("name", "size"), un_archivo=("un_archivo", "sum"),
                                                            inestabilidad_vacia=("inestabilidad_vacia", "sum"))
              .reset_index())

    # 3-4. instability and centrality by package type (no use group), criteria of plan Y2.4
    dist_rows, flags = [], {"instability_mean": [], "centrality_median": []}
    for metric, exact, construction in (("instability_mean", 0.5, "any"), ("centrality_median", 0.0, "zero")):
        for label, d in ((POSITIVE, pos), (ZERO, zer)):
            for ptype in ("todos",) + SUA.TYPES:
                sub = d if ptype == "todos" else d[d["tipo"] == ptype]
                summ = SUA.distribution(sub[metric], exact)
                flag, why = SUA.default_flag(ptype, summ, exact, construction) if ptype != "todos" else (False, "")
                dist_rows.append({"metrica": metric, "muestra": label, "tipo": ptype, **summ,
                                  "valor_por_defecto": flag, "motivo": why})
                if flag:
                    flags[metric].append(f"{label}, {ptype}: {why}")
    dist = pd.DataFrame(dist_rows)
    v1_def = read_v1_defaults(root)
    v2_def = default_summary(dist)
    same_as_v1 = same_defaults(v2_def, v1_def)
    code = {}
    script = Path(partner) / "jtmetrics" / "sample_metrics.py"
    if script.exists():
        code["instability_mean"] = SUA.code_lines(script, 'raw.get("import-instability")', 'row["instability_mean"]')
        code["centrality_median"] = SUA.code_lines(script, 'raw.get("dependency-centrality")',
                                                   'row["centrality_median"]', before=0)

    # 5. .d.ts of the tarball (not measured): whole samples and per stratum only
    def dts_row(label, tramo, d):
        files = d["files_in_tarball"].where(d["files_in_tarball"] > 0)
        sf = (d["dts_files"] / files).clip(upper=1)
        den = (d["lines_supported"] + d["lines_dts"]).where(lambda x: x > 0)
        sl = d["lines_dts"] / den
        has = d["dts_files"] > 0
        return {"muestra": label, "tramo": tramo, "paquetes": len(d), "con_dts": int(has.sum()),
                "pct_con_dts": float(has.mean()),
                "parte_archivos_tarball_mediana": float(sf.median()),
                "parte_archivos_tarball_mediana_con_dts": float(sf[has].median()),
                "parte_archivos_tarball_agregada": float(d["dts_files"].sum() / d["files_in_tarball"].sum()),
                "parte_lineas_mediana": float(sl.median()), "parte_lineas_mediana_con_dts": float(sl[has].median()),
                "parte_lineas_agregada": float(d["lines_dts"].sum() / (d["lines_supported"] + d["lines_dts"]).sum())}
    dts = [dts_row(POSITIVE, "todos", pos)] + [dts_row(POSITIVE, t, g) for t, g in pos.groupby("tramo")] + \
          [dts_row(ZERO, "todos", zer)]
    dts = pd.DataFrame(dts)
    run.check("Las partes de .d.ts están entre 0 y 1",
              bool(dts.filter(like="parte_").stack().between(0, 1).all()), "")

    # 6. attempts
    att_rows, disc_rows = [], []
    for label in (POSITIVE, ZERO):
        smp, att = samples[label]["s"], samples[label]["att"].copy()
        keys = set(zip(smp["tramo"], smp["order"]))
        for r in SUA.replacement(att, keys):
            att_rows.append({"muestra": label, **r})
        att["en_muestra"] = [(t, o) in keys for t, o in zip(att["tramo"], att["order"])]
        att["descartado"] = att["valid"].astype(str) != "1"
        att = tag(att.assign(familia=att.get("familia", 0)), ours, label == ZERO)
        for kind, sel in (("descartados", att["descartado"]), ("aceptados (en la muestra)", att["en_muestra"])):
            x = att[sel]
            disc_rows.append({"muestra": label, "intentos": kind, "paquetes": len(x), "mal_id": int(x["mal_id"].sum()),
                              "creados_2024": int(x["anio_2024"].sum()),
                              "motivos": "; ".join(f"{k} {v}" for k, v in x["status"].value_counts().items())
                              if kind == "descartados" else ""})
    attempts = pd.DataFrame(att_rows).fillna(0)
    discarded = pd.DataFrame(disc_rows)
    run.check("Los intentos aceptados son exactamente los paquetes de cada muestra",
              all(int(discarded[(discarded["muestra"] == lab) & (discarded["intentos"] == "aceptados (en la muestra)")]
                      ["paquetes"].iloc[0]) == len(samples[lab]["s"]) for lab in (POSITIVE, ZERO)))

    # the stage writes nothing per use group on any metric
    run.check("Y1 no compara grupos de uso en ninguna métrica",
              "grupo" not in dist.columns and "grupo" not in dts.columns, "inestabilidad, centralidad y .d.ts sin grupo")
    cover = {label: (int(samples[label]["s"]["con_cuenta"].sum()), len(samples[label]["s"])) for label in samples}
    run.counts = {"muestras": {k: len(v["s"]) for k, v in samples.items()}, "cuentas": cover,
                  "fuentes_de_cuentas": ours["sources"],
                  "grupos": pos["grupo"].value_counts().to_dict(),
                  "valor_por_defecto": {k: bool(v) for k, v in flags.items()},
                  "criterio_igual_que_v1": same_as_v1,
                  "carpetas": {k: v["dir"] for k, v in samples.items()}}
    return {"pos": pos, "zer": zer, "comp": comp, "zero_extra": zero_extra, "single": single, "dist": dist,
            "flags": flags, "code": code, "dts": dts, "attempts": attempts, "discarded": discarded, "cover": cover,
            "v1_def": v1_def, "v2_def": v2_def, "same_as_v1": same_as_v1, "sources": ours["sources"]}


# ── report ──────────────────────────────────────────────────────────────
pct = SUA.pct


def report_y1(res, run, partner_commit):
    pos, zer = res["pos"], res["zer"]
    commit = (partner_commit or "?")[:7]
    L = ["# Y1 v2: diagnóstico de las dos muestras finales de JTMetrics\n",
         f"**{LABEL}** Etapa y1: **no compara los grupos de uso en ninguna métrica**; eso es y2, con las lecturas "
         f"congeladas. Muestras de la compañera del commit {commit}. La versión anterior (con su 3e35e2c) queda en "
         "`data/strata_sample_use/` y no se toca.\n",
         f"**Validez:** {VALIDITY}. \"Sin Fan-In y con código\" son paquetes con `fan_in_external` = 0 (así se sorteó su "
         "muestra) y con código.\n",
         "**Grupos (nuevo significado).** Se miden con los dependientes de A que están **fuera de la familia** del "
         "paquete (externo en A = `f − misma_familia`, de x3 con familias): **interno** si todos son de su propia "
         "cuenta; **externo** si al menos uno es de otra cuenta; **no se sabe** si ninguno es de otra cuenta observada "
         "pero alguno no tiene cuenta observable; **externo en A = 0** si ningún paquete de A fuera de su familia lo "
         "usa (dato). En la versión anterior, \"interno\" incluía el uso por la familia.\n",
         "## Cuentas\n",
         md_table(["Muestra", "Paquetes", "Con cuenta observada", "Cobertura"],
                  [[k, n_es(b), n_es(a), pct(a, b)] for k, (a, b) in res["cover"].items()]),
         "Fuentes: " + ", ".join(res["sources"]) + ("." if "acc_v2" in res["sources"] else
                                                     ". **Falta la descarga v2 (`npm_user_v2`)**: la cobertura es parcial.")
         + "\n",
         "## 1. Composición por tramo y muestra sin Fan-In\n"]
    rows = []
    for t in sorted(pos["tramo"].unique()):
        g = pos[pos["tramo"] == t]
        c = (lambda grp, fam: n_es(int(((g["grupo"] == grp) & (g["familia"] == fam)).sum())))
        rows.append([str(t), n_es(len(g)), c("interno", 0), c("interno", 1), c("externo", 0), c("externo", 1),
                     n_es(int((g["grupo"] == "externo_A_0").sum())), n_es(int((g["grupo"] == "no_se_sabe").sum())),
                     pct(int(g["anio_2024"].sum()), len(g)), pct(int(g["marcado_v1"].sum()), len(g)),
                     pct(int(g["mal_id"].sum()), len(g))])
    tot = [n_es(int(((pos["grupo"] == grp) & (pos["familia"] == fam)).sum()))
           for grp, fam in (("interno", 0), ("interno", 1), ("externo", 0), ("externo", 1))]
    rows.append(["**Total**", n_es(len(pos))] + tot +
                [n_es(int((pos["grupo"] == "externo_A_0").sum())), n_es(int((pos["grupo"] == "no_se_sabe").sum())),
                 pct(int(pos["anio_2024"].sum()), len(pos)), pct(int(pos["marcado_v1"].sum()), len(pos)),
                 pct(int(pos["mal_id"].sum()), len(pos))])
    rows.append(["sin Fan-In", n_es(len(zer)), "", "", "", "", "", "", pct(int(zer["anio_2024"].sum()), len(zer)),
                 pct(int(zer["marcado_v1"].sum()), len(zer)), pct(int(zer["mal_id"].sum()), len(zer))])
    L.append(md_table(["Tramo", "Paquetes", "Interno, sin familia", "Interno, familia", "Externo, sin familia",
                       "Externo, familia", "Externo en A = 0 (dato)", "No se sabe", "Creados en 2024", "Marcados por v1",
                       "Con MAL-ID"], rows))
    ze = res["zero_extra"]
    L.append(f"Muestra sin Fan-In y con código: {n_es(len(zer))} paquetes; sin familia "
             f"{n_es(int((zer['familia'] == 0).sum()))} y con familia {n_es(int((zer['familia'] == 1).sum()))}; con "
             f"MAL-ID por nombre {n_es(int(zer['mal_id'].sum()))}; creados en 2024 {n_es(int(zer['anio_2024'].sum()))}; "
             f"marcados por v1 {n_es(int(zer['marcado_v1'].sum()))} (marca directa {n_es(ze['directa'])}, propagada "
             f"{n_es(ze['propagada'])}). Todos están en A y tienen `fan_in_external` = 0 (verificado); "
             f"{n_es(ze['solo_familia'])} tienen `fan_in` > 0: solo los usa su familia (dato).\n")
    L += ["## 2. Paquetes de un solo archivo, por grupo y tramo\n",
          "Las métricas de estructura se comparan solo en paquetes con 2 o más archivos. Es un conteo, no una "
          "comparación de métricas. `instability_mean` queda vacía cuando ningún archivo tiene importaciones (ver 3).\n"]
    sg = res["single"]
    L.append(md_table(["Muestra", "Tramo", "Grupo", "Paquetes", "Un solo archivo", "%", "Inestabilidad vacía"],
                      [[r.muestra, str(r.tramo), GROUP_LABEL.get(r.grupo, r.grupo), n_es(r.paquetes), n_es(r.un_archivo),
                        pct(r.un_archivo, r.paquetes), n_es(r.inestabilidad_vacia)] for r in sg.itertuples()]))
    for metric, title, adj in (("instability_mean", "3. `instability_mean`", "0,50"),
                               ("centrality_median", "4. `centrality_median`", "0")):
        L.append(f"## {title}\n")
        if metric in res["code"]:
            a, b, txt = res["code"][metric]
            L.append(f"Código de la compañera, `jtmetrics/sample_metrics.py`, líneas {a} a {b} (commit {commit}, leído "
                     f"sin modificarlo):\n\n```python\n{txt}\n```\n")
        d = res["dist"][res["dist"]["metrica"] == metric]
        L.append(md_table(["Muestra", "Tipo de paquete", "Paquetes", "Vacíos", "P10", "Q1", "Mediana", "Q3", "P90",
                           f"% exactamente {adj}", "% en 0", "% en 1", "Valor por defecto"],
                          [[r.muestra, r.tipo, n_es(r.n), n_es(r.vacios), d_es(r.p10, 3), d_es(r.q1, 3),
                            d_es(r.mediana, 3), d_es(r.q3, 3), d_es(r.p90, 3), p_es(r.pct_exacto), p_es(r.pct_0),
                            p_es(r.pct_1), ("sí: " + r.motivo) if r.valor_por_defecto else ("—" if r.tipo == "todos" else "no")]
                           for r in d.itertuples()]))
        fl = res["flags"][metric]
        L.append(f"**Criterio fijado en el plan (Y2.4): {'sí' if fl else 'no'} es un valor por defecto.** "
                 + ("; ".join(fl) + "." if fl else "Ningún tipo cumple el criterio.") + "\n")
    v1d, v2d = res["v1_def"], res["v2_def"]
    keys = sorted(set(v2d) | set(v1d or {}))
    L += ["## Comparación con la versión anterior (criterio de valor por defecto)\n",
          md_table(["Métrica", "Muestra", "Tipo", "Versión anterior", "v2"],
                   [[k[0], k[1], k[2], (v1d or {}).get(k, "no") if v1d is not None else "sin dato", v2d.get(k, "no")]
                    for k in keys]),
          ("**Da lo mismo que en la versión anterior**: quedan las decisiones de S2 (`instability_mean` solo con "
           "`edges_per_file` > 0, y 5 métricas, sin `centrality_median`)." if res["same_as_v1"] else
           "**Da distinto que en la versión anterior**: antes de congelar las lecturas hay que decidir qué hacer."
           if res["same_as_v1"] is False else "No se encontró el diagnóstico de la versión anterior.") + "\n"]
    L += ["## 5. `.d.ts` del tarball (no medidos)\n",
          "Desde su 8d2c652 los `.d.ts` se borran antes de medir, así que JTMetrics no los cuenta: esto describe el "
          "tarball, no lo medido. Parte de los archivos: `dts_files` / `files_in_tarball`. Parte de las líneas: "
          "`lines_dts` / (`lines_supported` + `lines_dts`). Se verificó que `n_files` ≤ `files_in_tarball` − "
          "`dts_files` − `min_js_files` en todos los paquetes.\n"]
    L.append(md_table(["Muestra", "Tramo", "Paquetes", "Con .d.ts", "% con .d.ts",
                       "Parte de archivos del tarball (mediana; con .d.ts)", "Parte de archivos (agregada)",
                       "Parte de líneas (mediana; con .d.ts)", "Parte de líneas (agregada)"],
                      [[r.muestra, str(r.tramo), n_es(r.paquetes), n_es(r.con_dts), p_es(r.pct_con_dts),
                        f"{p_es(r.parte_archivos_tarball_mediana)}; {p_es(r.parte_archivos_tarball_mediana_con_dts)}",
                        p_es(r.parte_archivos_tarball_agregada),
                        f"{p_es(r.parte_lineas_mediana)}; {p_es(r.parte_lineas_mediana_con_dts)}",
                        p_es(r.parte_lineas_agregada)] for r in res["dts"].itertuples()]))
    L += ["## 6. Intentos del sorteo (dato)\n",
          "Tasa de reemplazo: intentos inválidos que se consumieron antes de completar cada tramo, sobre n del tramo. "
          "`no_files_measured` es el criterio nuevo: JTMetrics no midió ningún archivo.\n"]
    at = res["attempts"]
    mcols = [c for c in at.columns if c.startswith("motivo_")]
    L.append(md_table(["Muestra", "Tramo", "Intentos", "Inválidos", "% inválidos", "n", "Inválidos consumidos",
                       "Tasa de reemplazo"] + [c.replace("motivo_", "") for c in mcols],
                      [[r["muestra"], str(r["tramo"]), n_es(r["intentos"]), n_es(r["invalidos"]),
                        pct(r["invalidos"], r["intentos"]), n_es(r["n_h"]), n_es(r["invalidos_consumidos"]),
                        p_es(r["tasa_reemplazo"])] + [n_es(r[c]) for c in mcols] for _, r in at.iterrows()]))
    L.append("**MAL-ID y 2024 en los descartados y en los aceptados.**\n")
    L.append(md_table(["Muestra", "Intentos", "Paquetes", "Con MAL-ID", "Creados en 2024", "Motivos"],
                      [[r.muestra, r.intentos, n_es(r.paquetes), f"{n_es(r.mal_id)} ({pct(r.mal_id, r.paquetes)})",
                        f"{n_es(r.creados_2024)} ({pct(r.creados_2024, r.paquetes)})", r.motivos]
                       for r in res["discarded"].itertuples()]))
    L.append(run.checks_md())
    return "\n".join(L)


# ── readings frozen before y2 (v1's text with only the changes of the table) ──
V1_READINGS_SHA = SUA.OUT_SUB / "lecturas_fijadas.sha256"
X3_INTERNAL = Path("data") / "exploration" / "fanin_explain" / "cuentas_internas.csv"
FACTS = {"descartados_2024": "65,0%", "aceptados_2024": "9,2%", "tramo1_interno": 232, "tramo1_externo": 154,
         "sin_fanin_solo_familia": 32, "cortes": [1, 4, 19, 70, 207, 502]}


def reading_edits(f):
    cuts = ", ".join(str(c) for c in f["cortes"][:-1]) + f" y {f['cortes'][-1]}"
    return (
        ("# Y2-2: lecturas fijadas antes de correr\n",
         "# Y2 v2: lecturas fijadas antes de correr (muestras finales de la compañera, commit 8d2c652)\n\n"
         "Son las lecturas de la versión anterior (huella `2ce52a0c…`) con solo los cambios de la tabla del plan (AA.5, "
         "4c, filas 1 a 8), listados al final.\n"),
        ("**Las dos muestras exigen código** (cobertura mínima del 25%), y eso dejó fuera sobre todo paquetes de 2024: en la\n"
         "muestra con Fan-In > 0, el 47,6% de los intentos descartados es de 2024, frente al 8,4% de los aceptados (Y2-1). Los\n"
         "resultados describen **paquetes con código**.",
         "**Las dos muestras exigen código** (el 25% de las líneas en `.js`, `.cjs` o `.ts`) **y que JTMetrics haya medido\n"
         f"al menos un archivo**, y eso dejó fuera sobre todo paquetes de 2024: en la muestra con Fan-In > 0, el "
         f"{f['descartados_2024']} de\nlos intentos descartados es de 2024, frente al {f['aceptados_2024']} de los "
         "aceptados (y1 v2). Los resultados describen **paquetes\ncon código**."),
        ("- **Interno:** `solo_familia_o_autor` = sí (x3 con familias), es decir, solo lo usan su familia o su propia cuenta.\n"
         "  **Externo:** = no, lo usa alguien más. \"No se sabe\" y \"Fan-In limpio 0\" van aparte, como dato.\n"
         "- **Sin Fan-In y con código:** la muestra de la compañera con Fan-In 0 en el registro (commit 3e35e2c).\n"
         "- **Tramo:** el de la compañera (su diseño).",
         "- Los grupos se miden **sin el uso por la familia**, porque su Fan-In (`fan_in_external`) ya no la cuenta: con los\n"
         "  dependientes de A que están fuera de la familia del paquete (externo en A = `f − misma_familia`, x3 con familias).\n"
         "  **Interno:** externo en A ≥ 1 y todos esos dependientes son de su propia cuenta (`solo_familia_o_autor` = sí).\n"
         "  **Externo:** al menos uno es de otra cuenta (`otros` ≥ 1). \"No se sabe\" y \"externo en A = 0\" van aparte, como\n"
         "  dato. En la versión anterior, \"interno\" incluía el uso por la familia.\n"
         "- **Sin Fan-In y con código:** la muestra de la compañera con `fan_in_external` = 0 (commit 8d2c652), que es como se\n"
         f"  sorteó; {f['sin_fanin_solo_familia']} de sus paquetes tienen `fan_in` > 0 (solo los usa su familia).\n"
         f"- **Tramo:** el de la compañera (su diseño), con sus cortes finales ({cuts})."),
        ("(Y2-1 la mostró como valor por defecto)",
         "(Y2-1 la mostró como valor por defecto, y la y1 de v2 da lo mismo)"),
        ("## L-0: sin Fan-In y con código, dentro del tramo 1\n",
         "## L-0: sin Fan-In y con código, dentro del tramo 1\n"
         f"En la muestra nueva, el tramo 1 tiene {f['tramo1_interno']} internos y {f['tramo1_externo']} externos antes de "
         "los filtros de cada métrica (en la\nanterior, 309 y 83).\n"),
        ("**Dato:** la comparación con todos los grupos juntos (Fan-In > 0 ponderado con N_h/n_h).",
         "**Dato:** la comparación con todos los grupos juntos (Fan-In > 0 ponderado con N_h/n_h, con el N_h de su\n"
         "`allocation.csv` final)."),
        ("- `loc` y `n_files` sin los `.d.ts` (`loc` − `lines_dts` y `n_files` − `dts_files`, sin bajar de 0), en (a), (b) y\n"
         "  L-0. JTMetrics los incluye; las métricas de acoplamiento no se pueden corregir sin los JSON crudos.\n",
         "- Sale la robustez de `loc` y `n_files` sin los `.d.ts`: desde el commit 8d2c652 los `.d.ts` se borran antes de\n"
         "  medir, así que JTMetrics ya no los cuenta.\n"),
        ("(f) peso de los `.d.ts`\npor grupo de uso;",
         "(f) los `.d.ts` del\ntarball (no medidos) por grupo de uso;"),
    )


CHANGES_TEXT = """
## Cambios respecto de la versión anterior (plan AA.5, tabla de 4c)
1. Muestras finales: 2.284 paquetes con Fan-In > 0 (400, 398, 392, 378, 356 y 360) y 400 sin Fan-In; N_h de su
   `allocation.csv` final, con los pesos N_h/n_h de siempre.
2. "Sin Fan-In" significa `fan_in_external` = 0, que es como se sorteó su muestra.
3. La muestra sin Fan-In se verifica con `fan_in_external` = 0 en `sample.csv` y en `population_with_families`.
4. Validez: código (25% de las líneas) y al menos un archivo medido por JTMetrics.
5. Sale la robustez sin `.d.ts`; los `.d.ts` se describen solo desde el tarball, rotulados "no medidos".
6. Las columnas que ella sacó no se usan; `instability_mean` y `centrality_median` no cambiaron de código.
7. Los grupos se leen de `data/strata_relations_v2/muestra_alineacion.csv`.
8. Nuevo significado de interno y externo (sin el uso por la familia, solo la propia cuenta) y las cifras nuevas del
   tramo 1 en L-0.
"""


def reading_text(facts=None):
    f = FACTS if facts is None else facts
    text = SUA.READING
    for old, new in reading_edits(f):
        if text.count(old) != 1:
            raise ValueError(f"v1's frozen text must contain this exactly once: {old[:70]!r}")
        text = text.replace(old, new)
    return text + CHANGES_TEXT


def readings_path(root):
    return Path(root) / OUT_SUB / "lecturas_fijadas.md"


def reading_facts(root, partner):
    """The figures the frozen text quotes, recomputed from the data (y1 v2, the v2 alignment, her files)."""
    r = Path(root)
    disc = pd.read_csv(r / OUT_SUB / "y1_diagnostico" / "descartados.csv")
    d = disc[disc["muestra"] == POSITIVE].set_index("intentos")
    share = (lambda k: p_es(d.loc[k, "creados_2024"] / d.loc[k, "paquetes"]))
    al = pd.read_csv(r / PATHS["alignment"], keep_default_na=False, dtype=str)
    t1 = al.loc[al["tramo"] == "1", "grupo"].value_counts()
    pop = pd.read_parquet(r / PATHS["population"], columns=["name", "fan_in"]).set_index("name")["fan_in"]
    zs = SUA.load_partner_sample(partner, True)[0]
    st = pd.read_csv(Path(partner) / "data" / "strata_definition" / "strata.csv")
    st = st[st["configuracion"] == SR.STRATA_CONFIG].sort_values("tramo")
    return {"descartados_2024": share("descartados"), "aceptados_2024": share("aceptados (en la muestra)"),
            "tramo1_interno": int(t1.get("interno", 0)), "tramo1_externo": int(t1.get("externo", 0)),
            "sin_fanin_solo_familia": int((zs["name"].map(pop) > 0).sum()),
            "cortes": [int(x) for x in st["desde"]]}


def freeze_readings(root, partner, facts=None):
    """Writes lecturas_fijadas.md and its sha256 after checking the base text, y1 v2 and every quoted figure."""
    f = FACTS if facts is None else facts
    problems = []
    v1_sha = (Path(root) / V1_READINGS_SHA).read_text(encoding="utf-8").strip() if (Path(root) / V1_READINGS_SHA).exists() else None
    if v1_sha != hashlib.sha256(SUA.READING.encode("utf-8")).hexdigest():
        problems.append("el texto de la versión anterior no es el congelado (huella distinta o ausente)")
    v1d, v2d = read_v1_defaults(root), read_v1_defaults(root, OUT_SUB / "y1_diagnostico")
    if v1d is None or v2d is None:
        problems.append("falta el diagnóstico y1 de la versión anterior o de v2")
    elif v1d != v2d:
        problems.append("los criterios de valor por defecto de y1 v2 no dan lo mismo que en la versión anterior")
    if v2d is not None:
        got = reading_facts(root, partner)
        problems += [f"la cifra {k} del texto es {f[k]!r} y los datos dan {got[k]!r}" for k in FACTS if got[k] != f[k]]
    if problems:
        sys.exit("No se congela: " + "; ".join(problems))
    text = reading_text(f)
    p = readings_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        if p.read_text(encoding="utf-8") != text:
            sys.exit("lecturas_fijadas.md ya existe y es distinto: las lecturas no se cambian.")
        return "ya estaban congeladas"
    atomic_write_text(p, text)
    atomic_write_text(p.with_suffix(".sha256"), hashlib.sha256(text.encode("utf-8")).hexdigest() + "\n")
    return "congeladas ahora"


def verify_readings(root, facts=None):
    p = readings_path(root)
    if not p.exists():
        sys.exit("Faltan las lecturas fijadas: corre antes --etapa congelar.")
    text = p.read_text(encoding="utf-8")
    sha = p.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    if text != reading_text(facts) or hashlib.sha256(text.encode("utf-8")).hexdigest() != sha:
        sys.exit("Las lecturas fijadas cambiaron: el script no corre.")
    return sha


# ── stage y2 ────────────────────────────────────────────────────────────
MAIN = SUA.MAIN_METRICS
DESC_GROUPS = (("interno", "interno"), ("externo", "externo"), ("externo en A = 0 (dato)", "externo_A_0"),
               ("no se sabe (dato)", "no_se_sabe"))


def stage_y2(root, partner, run, rng_for):
    x4 = SUA.load_script_x4()
    ours = load_ours(root)
    samples = load_samples(partner, ours)
    pos = SUA.add_derived(samples[POSITIVE]["s"]).reset_index(drop=True)
    zer = SUA.add_derived(samples[ZERO]["s"]).reset_index(drop=True)
    for d in (pos, zer):
        d["publisher"] = d["name"].map(ours["publisher"])
    run.check("Fan-In > 0: solo los grupos de v2 (interno, externo, externo en A = 0, no se sabe)",
              set(pos["grupo"]) <= set(GROUPS), ", ".join(f"{k} {n_es(v)}" for k, v in pos["grupo"].value_counts().items()))
    internal = pd.read_csv(Path(root) / X3_INTERNAL, keep_default_na=False)
    acc_a = internal.loc[internal["cuenta"] == "cuenta A", "publisher"].iloc[0]
    largest = pos["publisher"].value_counts()
    run.check("La cuenta más grande de la muestra con Fan-In > 0 es la cuenta A de x3 (comparado en memoria)",
              largest.index[0] == acc_a,
              f"{n_es(int(largest.iloc[0]))} paquetes; la segunda cuenta, {n_es(int(largest.iloc[1]))}")
    for d in (pos, zer):
        d["es_cuenta_a"] = (d["publisher"] == acc_a).to_numpy()
    alloc = pd.read_csv(SR.partner_sample_dir(partner) / "allocation.csv")
    nh = dict(zip(alloc["tramo"].astype(int), alloc["N_h"].astype(float)))
    n_in = pos["tramo"].value_counts().to_dict()
    run.check("allocation.csv: n_h de cada tramo = paquetes de la muestra",
              {int(t): int(n) for t, n in zip(alloc["tramo"], alloc["n_h"])} == {int(k): int(v) for k, v in n_in.items()},
              "; ".join(f"tramo {int(t)}: N_h {n_es(int(nh[t]))}, n_h {n_es(n_in.get(t, 0))}" for t in sorted(nh)))
    pos["peso_diseno"] = pos["tramo"].map(lambda t: nh[t] / n_in[t])
    n_acc = np.array(pos.groupby("publisher")["name"].transform("size").fillna(1), dtype=float)
    n_acc[pos["publisher"].isna().to_numpy()] = 1
    res = {"pos": pos, "zer": zer}

    # (b) L-U1 per metric, main and variants; each variant draws from its own generator
    variants = {"principal": (pos, np.ones(len(pos))), "sin la cuenta A": (pos[~pos["es_cuenta_a"]], None),
                "cuentas con igual peso": (pos, 1 / n_acc), "solo sin familia": (pos[pos["familia"] == 0], None)}
    within, rows = {}, []

    def cells_text(r):
        return "; ".join(f"tramo {k}: {n_es(a)}/{n_es(b)}, δ {d_es(dl)}" for k, a, b, dl in r["celdas"])
    for vi, (vname, (d, w)) in enumerate(variants.items()):
        d = d.reset_index(drop=True)
        w = np.ones(len(d)) if w is None else w
        codes = SUA.cluster_codes(d["publisher"])
        within[vname] = {}
        for mi, metric in enumerate(MAIN):
            r = SUA.within_block(d, metric, w, codes, rng_for(1, vi, mi))
            within[vname][metric] = r
            rows.append({"variante": vname, "metrica": metric, **{k: v for k, v in r.items() if k != "celdas"},
                         "celdas": cells_text(r)})
    cz = SUA.within_block(pos, "centrality_median", np.ones(len(pos)), SUA.cluster_codes(pos["publisher"]),
                          rng_for(1, 9, 0))
    rows.append({"variante": "dato: centrality_median", "metrica": "centrality_median",
                 **{k: v for k, v in cz.items() if k != "celdas"}, "celdas": cells_text(cz)})
    res["within_rows"] = pd.DataFrame(rows)

    def lu_global(v):
        k = sum(1 for m in MAIN if within[v][m]["lectura"] == "difiere dentro de los tramos")
        return SUA.global_reading(k, "el uso solo interno se asocia con otra estructura interna", "no se asocia"), k
    g_main, k_main = lu_global("principal")
    g_noa, k_noa = lu_global("sin la cuenta A")
    res["lu"] = {"principal": (g_main, k_main), "sin la cuenta A": (g_noa, k_noa),
                 "final": SUA.with_account_a(g_main, g_noa)}
    robust = []
    for v in ("cuentas con igual peso", "solo sin familia"):
        g, k = lu_global(v)
        robust.append({"lectura": "L-U", "variante": v, "global": g, "difieren": k,
                       "frente_a_la_principal": "se sostiene" if g == g_main else "cambia"})

    # (c) ICC by account (Fan-In > 0), by scope (families), with and without account A
    icc_rows = {}
    fam = pos[pos["familia"] == 1]
    for vi, (vname, d, gcol) in enumerate((("cuenta", pos, "publisher"),
                                           ("cuenta, sin la cuenta A", pos[~pos["es_cuenta_a"]], "publisher"),
                                           ("scope", fam, "scope"), ("scope, sin la cuenta A", fam[~fam["es_cuenta_a"]], "scope"),
                                           ("cuenta, muestra sin Fan-In (dato)", zer, "publisher"))):
        for mi, metric in enumerate(MAIN):
            icc_rows[(vname, metric)] = SUA.icc_block(d.reset_index(drop=True), metric, gcol, "tramo", rng_for(2, vi, mi), x4)
    res["icc"] = pd.DataFrame([{"agrupacion": v, "metrica": m, **r} for (v, m), r in icc_rows.items()])
    res["icc_pairs"] = {m: SUA.icc_pairs(pos, m, "publisher", "tramo", rng_for(3, 0, mi), x4) for mi, m in enumerate(MAIN)}

    def lk(v, positive):
        k = sum(1 for m in MAIN if icc_rows[(v, m)]["se_agrupa"])
        return SUA.global_reading(k, positive, "no se agrupa"), k
    pk_, ps_ = "la estructura interna se agrupa por cuenta", "la estructura interna se agrupa por scope"
    lk_main, lk_noa = lk("cuenta", pk_), lk("cuenta, sin la cuenta A", pk_)
    ls_main, ls_noa = lk("scope", ps_), lk("scope, sin la cuenta A", ps_)
    res["lk"] = {"principal": lk_main, "sin la cuenta A": lk_noa, "final": SUA.with_account_a(lk_main[0], lk_noa[0])}
    res["ls"] = {"principal": ls_main, "sin la cuenta A": ls_noa, "final": SUA.with_account_a(ls_main[0], ls_noa[0])}

    # L-0 inside stratum 1, its variants, and the pooled comparison as data
    l0, l0_rows = {}, []
    l0_variants = {"principal": (zer, pos, 1, None),
                   "sin la cuenta A": (zer[~zer["es_cuenta_a"]], pos[~pos["es_cuenta_a"]], 1, None),
                   "solo sin familia": (zer[zer["familia"] == 0], pos[pos["familia"] == 0], 1, None),
                   "dato: todos los grupos juntos": (zer, pos, None, "peso_diseno")}
    for vi, (vname, (z, p, tramo, wcol)) in enumerate(l0_variants.items()):
        z, p = z.reset_index(drop=True), p.reset_index(drop=True)
        l0[vname] = {}
        for mi, metric in enumerate(MAIN):
            b = SUA.l0_block(z, p, metric, np.ones(len(z)), np.ones(len(p)), SUA.cluster_codes(z["publisher"]),
                             SUA.cluster_codes(p["publisher"]), rng_for(4, vi, mi), tramo=tramo,
                             weights_all=None if wcol is None else p[wcol].to_numpy(float))
            l0[vname][metric] = b
            l0_rows.append({"variante": vname, "metrica": metric, **b})
    res["l0_rows"] = pd.DataFrame(l0_rows)
    l0_main, k0 = SUA.l0_reading(l0["principal"])
    l0_noa, k0a = SUA.l0_reading(l0["sin la cuenta A"])
    res["l0"] = {"principal": (l0_main, k0), "sin la cuenta A": (l0_noa, k0a),
                 "final": SUA.with_account_a(l0_main, l0_noa)}
    g, k = SUA.l0_reading(l0["solo sin familia"])
    robust.append({"lectura": "L-0", "variante": "solo sin familia", "global": g, "difieren": k,
                   "frente_a_la_principal": "se sostiene" if g == l0_main else "cambia"})
    res["robust"] = pd.DataFrame(robust)

    # (a) descriptives per group, with cluster-bootstrap intervals of the median
    desc = []
    groups = [(lab, pos, pos["grupo"] == key, "peso_diseno") for lab, key in DESC_GROUPS[:2]] + \
             [("sin Fan-In y con código", zer, pd.Series(True, index=zer.index), None)] + \
             [(lab, pos, pos["grupo"] == key, "peso_diseno") for lab, key in DESC_GROUPS[2:]]
    for gi, (gname, d, sel, wcol) in enumerate(groups):
        codes = SUA.cluster_codes(d["publisher"])
        w_design = np.ones(len(d)) if wcol is None else d[wcol].to_numpy(float)
        rng = rng_for(5, gi, 0)
        mults = [SUA.boot_multiplicity(codes, rng) for _ in range(SUA.N_BOOT)] if sel.sum() >= SUA.MIN_GROUP else []
        for metric in MAIN + ("centrality_median",):
            m = (sel & SUA.metric_mask(d, metric)).to_numpy()
            x, w = d[metric].to_numpy(float)[m], w_design[m]
            desc.append({"grupo": gname, "metrica": metric, "paquetes": int(m.sum()),
                         "mediana": SUA.wquantile(x, w, 0.5), "q1": SUA.wquantile(x, w, 0.25),
                         "q3": SUA.wquantile(x, w, 0.75), "mediana_sin_ponderar": float(np.median(x)) if x.size else np.nan,
                         "ic_mediana": SUA.ci([SUA.wquantile(x, w * mu[m], 0.5) for mu in mults]) if mults else (np.nan, np.nan)})
        for cname, cond in (("un solo archivo", d["n_files"] == 1), ("35 líneas o menos", d["loc"] <= 35),
                            ("1 función o menos", d["n_functions"] <= 1), ("con ciclos", d["cyclic_files_pct"] > 0)):
            s = sel.to_numpy()
            c, w = cond.to_numpy()[s].astype(float), w_design[s]
            val = float((c * w).sum() / w.sum()) if w.sum() > 0 else np.nan
            ic = SUA.ci([float((c * w * mu[s]).sum() / (w * mu[s]).sum()) if (w * mu[s]).sum() > 0 else np.nan
                         for mu in mults]) if mults else (np.nan, np.nan)
            desc.append({"grupo": gname, "metrica": f"% {cname}", "paquetes": int(s.sum()), "mediana": val,
                         "q1": np.nan, "q3": np.nan, "mediana_sin_ponderar": float(c.mean()) if c.size else np.nan,
                         "ic_mediana": ic})
    res["desc"] = pd.DataFrame(desc)

    # (f) .d.ts of the tarball (not measured) per use group; size control as data
    dts = []
    for gname, d, sel in (("interno", pos, pos["grupo"] == "interno"), ("externo", pos, pos["grupo"] == "externo"),
                          ("sin Fan-In y con código", zer, pd.Series(True, index=zer.index))):
        x = d[sel]
        dts.append({"grupo": gname, "paquetes": len(x), "pct_con_dts": float((x["dts_files"] > 0).mean()),
                    "parte_archivos_tarball_agregada": float(x["dts_files"].sum() / x["files_in_tarball"].sum()),
                    "parte_lineas_agregada": float(x["lines_dts"].sum() / (x["lines_supported"] + x["lines_dts"]).sum())})
    res["dts"] = pd.DataFrame(dts)
    size = []
    for metric in SUA.STRUCTURE:
        d = pos[SUA.metric_mask(pos, metric)].copy()
        d["tercil"] = d.groupby("tramo")["loc"].transform(
            lambda s: pd.qcut(s.rank(method="first"), 3, labels=False) if len(s) >= 3 else pd.Series(0, index=s.index))
        d["celda"] = d["tramo"].astype(str) + "-" + d["tercil"].astype(str)
        d = d.reset_index(drop=True)
        r = SUA.within_block(d, metric, np.ones(len(d)), SUA.cluster_codes(d["publisher"]), rng_for(6, 0, 0),
                             cell_col="celda", min_n=SUA.MIN_CELL, n_boot=0) if len(d) else None
        size.append({"metrica": metric, "celdas": len(r["celdas"]) if r else 0,
                     "delta_n": r["delta_n"] if r else np.nan, "delta_igual": r["delta_igual"] if r else np.nan})
    res["size"] = pd.DataFrame(size)

    # checks and counts
    w_ = res["within_rows"]
    dv = pd.to_numeric(pd.concat([w_["delta_n"], w_["delta_igual"], res["l0_rows"]["delta_interno"],
                                  res["l0_rows"]["delta_externo"]]), errors="coerce").dropna()
    run.check("Todos los δ están entre −1 y 1", bool(dv.between(-1 - 1e-9, 1 + 1e-9).all()),
              f"{n_es(len(dv))} valores; mínimo {d_es(dv.min())}, máximo {d_es(dv.max())}")
    run.check("ICC: SST = SSB + SSW en todas las agrupaciones",
              bool(res["icc"]["sst_ok"].dropna().astype(bool).all()) if "sst_ok" in res["icc"] else True, "")
    a_by_t = pos[pos["es_cuenta_a"]].groupby("tramo").size()
    res["cuenta_a"] = pd.DataFrame({"tramo": sorted(pos["tramo"].unique())})
    res["cuenta_a"]["muestra"] = res["cuenta_a"]["tramo"].map(pos["tramo"].value_counts())
    res["cuenta_a"]["cuenta_a"] = res["cuenta_a"]["tramo"].map(a_by_t).fillna(0).astype(int)
    for g in ("interno", "externo"):
        res["cuenta_a"][f"cuenta_a_{g}"] = res["cuenta_a"]["tramo"].map(
            pos[pos["es_cuenta_a"] & (pos["grupo"] == g)].groupby("tramo").size()).fillna(0).astype(int)
    cover = {label: (int(d["publisher"].notna().sum()), len(d)) for label, d in ((POSITIVE, pos), (ZERO, zer))}
    res["cover"], res["sources"] = cover, ours["sources"]
    run.counts = {"lu": res["lu"], "lk": res["lk"], "ls": res["ls"], "l0": res["l0"],
                  "cuenta_a": {POSITIVE: int(pos["es_cuenta_a"].sum()), ZERO: int(zer["es_cuenta_a"].sum())},
                  "cuenta_a_por_tramo": {int(t): int(n) for t, n in a_by_t.items()},
                  "cuentas": cover, "fuentes_de_cuentas": ours["sources"]}
    return res


def report_y2(res, run, sha, commit, facts=None):
    F = FACTS if facts is None else facts
    w, l0, icc = res["within_rows"], res["l0_rows"], res["icc"]
    fmt_ci, ML = SUA.fmt_ci, SUA.METRIC_LABEL
    commit = (commit or "?")[:7]
    reading_row = (lambda lab, key, suffix="de 5": [lab, f"{res[key]['principal'][0]} ({res[key]['principal'][1]} {suffix})",
                                                     f"{res[key]['sin la cuenta A'][0]} ({res[key]['sin la cuenta A'][1]} de 5)",
                                                     f"**{res[key]['final']}**"])
    L = ["# Y2 v2: las dos muestras finales de JTMetrics según quién las usa y quién las publica\n",
         f"**{LABEL}** Lecturas fijadas antes de correr en `lecturas_fijadas.md` (huella `{sha[:16]}…`, verificada): son "
         "las de la versión anterior con solo los cambios de la tabla del plan. Muestras de la compañera del commit "
         f"{commit}. La versión anterior (con su 3e35e2c) queda en `data/strata_sample_use/` y no se toca.\n",
         f"**Validez:** {VALIDITY}, y eso dejó fuera sobre todo paquetes de 2024 (en la muestra con Fan-In > 0, el "
         f"{F['descartados_2024']} de los descartados es de 2024, frente al {F['aceptados_2024']} de los aceptados). "
         "**Los resultados describen paquetes con código.** Es una asociación descriptiva: no dice por qué. Que no "
         "aparezca ninguna diferencia también es un hallazgo.\n",
         "**Grupos (nuevo significado):** se miden con los dependientes de A que están **fuera de la familia** del paquete. "
         "Interno: todos de su propia cuenta; externo: al menos uno de otra cuenta. En la versión anterior, \"interno\" "
         "incluía el uso por la familia.\n",
         "## Lecturas\n",
         md_table(["Lectura", "Con todas las cuentas", "Sin la cuenta A", "Lectura final (ajuste 1)"],
                  [reading_row("L-U: interno frente a externo, dentro de los tramos", "lu"),
                   reading_row("L-K: agrupación por cuenta", "lk"),
                   reading_row("L-S: agrupación por scope (familias)", "ls"),
                   reading_row("L-0: sin Fan-In y con código, dentro del tramo 1", "l0", "de 5 más cerca del interno")]),
         "`centrality_median` va como dato (ajuste 7). `instability_mean` se compara solo en paquetes con "
         "`edges_per_file` > 0; JTMetrics cuenta también las importaciones externas, así que mide la dependencia de los "
         "archivos en general, no solo el acoplamiento interno.\n",
         "## Cuentas y cuenta A\n",
         md_table(["Muestra", "Paquetes", "Con cuenta observada", "Cobertura"],
                  [[k, n_es(b), n_es(a), SUA.pct(a, b)] for k, (a, b) in res["cover"].items()]),
         "Fuentes: " + ", ".join(res["sources"]) + ". La cuenta A es la de más paquetes en la muestra con Fan-In > 0 y "
         "coincide con la cuenta A de x3 (comparado en memoria; su nombre no se escribe). Paquetes por tramo:\n",
         md_table(["Tramo", "Muestra", "Cuenta A", "%", "De ellos, internos", "Externos"],
                  [[str(r.tramo), n_es(r.muestra), n_es(r.cuenta_a), SUA.pct(r.cuenta_a, r.muestra),
                    n_es(r.cuenta_a_interno), n_es(r.cuenta_a_externo)] for r in res["cuenta_a"].itertuples()]),
         "## (b) Interno frente a externo, dentro de los tramos (L-U1)\n",
         "δ de Cliff = P(interno > externo) − P(interno < externo). Por tramo evaluable: paquetes del grupo interno / "
         "externo después del filtro de cada métrica, y su δ.\n"]
    L.append(md_table(["Variante", "Métrica", "Tramos evaluables (interno/externo, δ)", "δ ponderado por n", "IC",
                       "δ con tramos iguales", "IC", "Lectura"],
                      [[r["variante"], ML.get(r["metrica"], r["metrica"]), r.get("celdas", "") or "—", d_es(r["delta_n"]),
                        fmt_ci(r["ic_n"]), d_es(r["delta_igual"]), fmt_ci(r["ic_igual"]),
                        r["lectura"] + (f" (el interno tiene {r['sentido']})" if r["sentido"] else "")]
                       for _, r in w.iterrows()]))
    L.append("![Interno frente a externo](y2_dentro_tramos.png)\n")
    L += ["## Robustez rotulada (no cambia la lectura principal)\n",
          md_table(["Lectura", "Variante", "Lectura global", "Métricas", "Frente a la principal"],
                   [[r.lectura, r.variante, r["global"], n_es(r.difieren), r.frente_a_la_principal]
                    for _, r in res["robust"].iterrows()]),
          "La robustez de `loc` y `n_files` sin los `.d.ts` sale: desde su 8d2c652 los `.d.ts` se borran antes de medir.\n",
          "## (c) Agrupación por cuenta y por scope (L-K, L-S)\n",
          md_table(["Agrupación", "Métrica", "Paquetes", "Grupos", "ICC", "Permutación: media / P99,9 / máx.", "Se agrupa"],
                   [[r["agrupacion"], ML[r["metrica"]], n_es(r["N"]), n_es(r["k"]), d_es(r["icc"]),
                     f"{d_es(r.get('perm_media', np.nan))} / {d_es(r.get('perm_p999', np.nan))} / {d_es(r['perm_max'])}",
                     "sí" if r["se_agrupa"] else "no"] for _, r in icc.iterrows()]),
          "Dato: cada cuenta pesando igual (2 paquetes por cuenta, 200 repeticiones): "
          + "; ".join(f"{ML[m]} ICC {d_es(p['icc_media'])} (permutación: media {d_es(p['perm_media'])}, máx. "
                      f"{d_es(p['perm_max'])})" for m, p in res["icc_pairs"].items()) + ".\n",
          "## L-0: sin Fan-In y con código, dentro del tramo 1\n",
          "δ = P(sin Fan-In > grupo) − P(sin Fan-In < grupo). El tramo 1 tiene "
          f"{n_es(F['tramo1_interno'])} internos y {n_es(F['tramo1_externo'])} externos antes de los filtros.\n",
          md_table(["Variante", "Métrica", "Sin Fan-In / interno / externo", "δ frente al interno", "IC",
                    "δ frente al externo", "IC", "Más cerca de"],
                   [[r["variante"], ML.get(r["metrica"], r["metrica"]),
                     f"{n_es(r['n_sin_fanin'])} / {n_es(r['n_interno'])} / {n_es(r['n_externo'])}",
                     d_es(r["delta_interno"]), fmt_ci(r["ic_interno"]), d_es(r["delta_externo"]), fmt_ci(r["ic_externo"]),
                     r["mas_cerca"]] for _, r in l0.iterrows()]),
          "![Sin Fan-In frente al tramo 1](y2_sin_fanin.png)\n",
          "## (a) Descriptivos por grupo\n",
          "Los grupos con Fan-In > 0 se ponderan con N_h/n_h, con el N_h de su `allocation.csv` final (salvedad: su "
          "sorteo deja uno por scope dentro de cada tramo); la muestra sin Fan-In va sin ponderar. Intervalo de la "
          "mediana por bootstrap por cuenta. Las métricas de estructura van con sus filtros.\n"]
    dec = {"loc": 0, "n_files": 0, "coupled_files_pct": 1}
    isp = (lambda r: str(r["metrica"]).startswith("%"))
    L.append(md_table(["Grupo", "Métrica", "Paquetes", "Mediana (o %)", "IC", "Q1 a Q3", "Sin ponderar"],
                      [[r["grupo"], ML.get(r["metrica"], r["metrica"]), n_es(r["paquetes"]),
                        p_es(r["mediana"]) if isp(r) else d_es(r["mediana"], dec.get(r["metrica"], 3)),
                        (f"[{p_es(r['ic_mediana'][0])}; {p_es(r['ic_mediana'][1])}]" if isp(r) and not np.isnan(r["ic_mediana"][0])
                         else fmt_ci(r["ic_mediana"], dec.get(r["metrica"], 3))),
                        "" if isp(r) else f"{d_es(r['q1'], dec.get(r['metrica'], 3))} a {d_es(r['q3'], dec.get(r['metrica'], 3))}",
                        p_es(r["mediana_sin_ponderar"]) if isp(r) else d_es(r["mediana_sin_ponderar"], dec.get(r["metrica"], 3))]
                       for _, r in res["desc"].iterrows()]))
    L += ["## (f) `.d.ts` del tarball (no medidos) por grupo de uso\n",
          md_table(["Grupo", "Paquetes", "% con .d.ts", "Parte de los archivos del tarball (agregada)",
                    "Parte de las líneas (agregada)"],
                   [[r.grupo, n_es(r.paquetes), p_es(r.pct_con_dts), p_es(r.parte_archivos_tarball_agregada),
                     p_es(r.parte_lineas_agregada)] for r in res["dts"].itertuples()]),
          "## Dato: control de tamaño\n",
          "δ interno frente a externo dentro de cada tramo y tercil de `loc` (celdas con al menos 10 por grupo), combinado:\n",
          md_table(["Métrica", "Celdas evaluables", "δ ponderado por n", "δ con celdas iguales"],
                   [[ML[r.metrica], n_es(r.celdas), d_es(r.delta_n), d_es(r.delta_igual)] for r in res["size"].itertuples()]),
          run.checks_md()]
    return "\n".join(L)


def run_y2(root, partner, commit, facts):
    sha = verify_readings(root, facts)
    out = root / OUT_SUB
    run = Run("sample_use_author_v2_y2", __file__, out, {},
              params={"etapa": "y2", "partner_dir": str(Path(partner).resolve()), "partner_commit": commit,
                      "seed": SUA.SEED, "n_boot": SUA.N_BOOT, "n_perm": SUA.N_PERM, "min_group": SUA.MIN_GROUP,
                      "readings_sha256": sha},
              inputs={k: input_info(root / v) for k, v in PATHS.items() if (root / v).exists()})
    run.check("Las lecturas fijadas no cambiaron (huella)", True, sha[:16])
    res = stage_y2(root, partner, run, lambda *k: np.random.default_rng([SUA.SEED, *k]))
    res["within_rows"].to_csv(out / "dentro_tramos.csv", index=False, encoding="utf-8")
    res["icc"].to_csv(out / "icc.csv", index=False, encoding="utf-8")
    res["l0_rows"].to_csv(out / "sin_fanin_tramo1.csv", index=False, encoding="utf-8")
    res["robust"].to_csv(out / "robustez.csv", index=False, encoding="utf-8")
    res["desc"].to_csv(out / "grupos.csv", index=False, encoding="utf-8")
    res["dts"].to_csv(out / "dts_grupos.csv", index=False, encoding="utf-8")
    res["size"].to_csv(out / "tamano.csv", index=False, encoding="utf-8")
    res["cuenta_a"].to_csv(out / "cuenta_a_por_tramo.csv", index=False, encoding="utf-8")
    pk = pd.concat([res["pos"].assign(muestra=POSITIVE), res["zer"].assign(muestra=ZERO)], ignore_index=True)
    pk["cuenta_id"] = SUA.cluster_codes(pk["publisher"])
    pk[["name", "muestra", "tramo", "grupo", "familia", "tipo", "scope", "cuenta_id", "es_cuenta_a"]].to_parquet(
        out / "paquetes.parquet", index=False)
    SUA.draw_charts_y2(res, out)
    names = set(pk["publisher"].dropna())
    report = report_y2(res, run, sha, commit, facts)
    leaked = [n for n in names if len(n) > 3 and re.search(r"(?<![\w@./-])" + re.escape(n) + r"(?![\w./-])", report)]
    run.check("El reporte no contiene nombres de cuentas", not leaked, f"{len(leaked)} encontrados")
    csv_text = "".join((out / f).read_text(encoding="utf-8") for f in
                       ("dentro_tramos.csv", "icc.csv", "sin_fanin_tramo1.csv", "robustez.csv", "grupos.csv",
                        "dts_grupos.csv", "tamano.csv", "cuenta_a_por_tramo.csv"))
    leaked_csv = [n for n in names if len(n) > 3 and re.search(r"(?<![\w@./-])" + re.escape(n) + r"(?![\w./-])", csv_text)]
    run.check("Los CSV no contienen nombres de cuentas", not leaked_csv, f"{len(leaked_csv)} encontrados")
    atomic_write_text(out / "reporte.md", report_y2(res, run, sha, commit, facts))
    finish(run)


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--etapa", required=True, choices=["y1", "congelar", "y2"])
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--commit-esperado", default=PARTNER_COMMIT,
                        help="commit her checkout must be at ('-' skips the check, for hand-made data)")
    parser.add_argument("--cifras-prueba", help="only for hand-made data: JSON with the figures the frozen text quotes "
                                                "(congelar still checks them against the data)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    try:
        commit = subprocess.run(["git", "-C", str(args.entrada_companera), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
    if args.etapa in ("congelar", "y2") and args.commit_esperado != "-" and \
            not (commit or "").startswith(args.commit_esperado):
        sys.exit(f"Lo de tu compañera no está en el commit esperado: {(commit or '?')[:7]} (esperado {args.commit_esperado})")
    facts = json.loads(args.cifras_prueba) if args.cifras_prueba else None
    if args.etapa == "congelar":
        print(f"Lecturas: {freeze_readings(root, args.entrada_companera, facts)} en {readings_path(root)}")
        return
    if args.etapa == "y2":
        run_y2(root, args.entrada_companera, commit, facts)
        return
    out = root / OUT_SUB / "y1_diagnostico"
    out.mkdir(parents=True, exist_ok=True)
    run = Run("sample_use_author_v2_y1", __file__, out, {},
              params={"etapa": "y1", "partner_dir": str(Path(args.entrada_companera).resolve()), "partner_commit": commit,
                      "expected_commit": args.commit_esperado, "default_share": SUA.DEFAULT_SHARE},
              inputs={k: input_info(root / v) for k, v in PATHS.items() if (root / v).exists()})
    if args.commit_esperado != "-":
        run.check("Lo de tu compañera se lee en el commit esperado", (commit or "").startswith(args.commit_esperado),
                  f"{(commit or '?')[:7]} (esperado {args.commit_esperado})")
    res = stage_y1(root, args.entrada_companera, run)
    res["comp"].to_csv(out / "composicion.csv", index=False, encoding="utf-8")
    res["single"].to_csv(out / "un_archivo.csv", index=False, encoding="utf-8")
    res["dist"][res["dist"]["metrica"] == "instability_mean"].to_csv(out / "inestabilidad.csv", index=False,
                                                                      encoding="utf-8")
    res["dist"][res["dist"]["metrica"] == "centrality_median"].to_csv(out / "centralidad.csv", index=False,
                                                                       encoding="utf-8")
    res["dts"].to_csv(out / "dts_tarball.csv", index=False, encoding="utf-8")
    res["attempts"].to_csv(out / "intentos.csv", index=False, encoding="utf-8")
    res["discarded"].to_csv(out / "descartados.csv", index=False, encoding="utf-8")
    atomic_write_text(out / "diagnostico.md", report_y1(res, run, commit))
    finish(run)


if __name__ == "__main__":
    main()
