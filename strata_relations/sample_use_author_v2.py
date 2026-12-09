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
and the sampling attempts. Stages congelar and y2 are added after the stop P2.

Input : <partner>/data/sample_jtmetrics{,_zero}/{sample,attempts,package_metrics}.csv,
        <partner>/jtmetrics/sample_metrics.py,
        data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/exploration/farms/02_signals/signals.parquet, data/exploration/farms/03b_osv/mal.parquet,
        account files of 3c, 2c, data/strata_sample_use/npm_user_zero/ and data/strata_sample_use_v2/npm_user_v2/,
        data/strata_relations_v2/muestra_alineacion.csv,
        data/strata_sample_use/y1_diagnostico/{inestabilidad,centralidad}.csv (v1, read only, for the comparison)
Output: data/strata_sample_use_v2/y1_diagnostico/ (diagnostico.md, CSVs, run_metadata.json)

    python strata_relations/sample_use_author_v2.py --etapa y1 --entrada-companera ..\\Ecosistema-npm-revision
"""
import argparse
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


def read_v1_defaults(root):
    frames = []
    for f, metric in (("inestabilidad.csv", "instability_mean"), ("centralidad.csv", "centrality_median")):
        p = Path(root) / V1_Y1 / f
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


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--etapa", required=True, choices=["y1"])
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--commit-esperado", default=PARTNER_COMMIT,
                        help="commit her checkout must be at ('-' skips the check, for hand-made data)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    try:
        commit = subprocess.run(["git", "-C", str(args.entrada_companera), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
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
