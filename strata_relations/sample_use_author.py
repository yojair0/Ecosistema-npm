#!/usr/bin/env python3
"""
sample_use_author.py -- the partner's two JTMetrics samples by who uses the package (only its family or
its own account, or others) and who publishes it (plan Y2). Exploratory: it changes neither her samples
nor their weights nor any decision.

Stage y1 (Y2-1, diagnostic): it compares the use groups on NO metric. It writes
  - composition per stratum: use group x family, created in 2024, marked by farms v1; and the
    Fan-In = 0 sample ("sin Fan-In y con código"): MAL-ID by name, 2024, family, v1 marks (point e);
  - packages with a single file per use group and stratum (adjustment 2);
  - distribution of instability_mean and centrality_median by package type (single file; 2+ files
    without internal imports, edges_per_file = 0; 2+ files with internal imports), per sample, with the
    default-value criteria fixed in the plan (Y2.4), and the lines of her sample_metrics.py that compute
    both metrics (adjustment 6);
  - weight of .d.ts files, per whole sample and per stratum only (adjustment 5);
  - sampling attempts: failure reasons, replacement rate, and MAL-ID and 2024 among the discarded and the
    accepted packages (point 6, adjustment 9).
Stage y2 (Y2-2, comparisons with frozen readings) is written after the user's decision at stop S2.

Input : <partner>/data/sample_jtmetrics{,_zero}/{sample,attempts,package_metrics}.csv,
        <partner>/jtmetrics/sample_metrics.py,
        data/07_inclusion_packages/population_with_families.parquet, data/exploration/fanin_clean/fanin_clean.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/exploration/farms/02_signals/signals.parquet, data/exploration/farms/03b_osv/mal.parquet,
        account files of 3c, 2c and data/strata_sample_use/npm_user_zero/, data/strata_relations/muestra_alineacion.csv
Output: data/strata_sample_use/y1_diagnostico/ (diagnostico.md, CSVs, run_metadata.json)

    python strata_relations/sample_use_author.py --etapa y1 --entrada-companera ..\\Ecosistema-npm-revision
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
import strata_relations as SR  # noqa: E402
from common import Run, atomic_write_text, d_es, finish, input_info, md_table, n_es, p_es  # noqa: E402

LABEL = ("Exploratorio: caracteriza las dos muestras de JTMetrics según quién las usa y quién las publica; "
         "no cambia las muestras, sus pesos ni ninguna decisión.")
OUT_SUB = Path("data") / "strata_sample_use"
FOCUS_YEAR = 2024
POSITIVE, ZERO = "Fan-In > 0", "sin Fan-In y con código"
GROUPS = ("interno", "externo", "fanin_limpio_0", "no_se_sabe")
GROUP_LABEL = {"interno": "solo su familia o su autor", "externo": "usado por otros",
               "fanin_limpio_0": "Fan-In limpio 0 (dato)", "no_se_sabe": "no se sabe"}
TYPES = ("un solo archivo", "2 o más, sin importaciones internas", "2 o más, con importaciones internas")
NO_IMPORT_TYPES = TYPES[:2]
DEFAULT_SHARE = 0.90
PATHS = {"population": Path("data") / "07_inclusion_packages" / "population_with_families.parquet",
         "fanin_clean": Path("data") / "exploration" / "fanin_clean" / "fanin_clean.parquet",
         "x3_familias": Path("data") / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet",
         "signals": Path("data") / "exploration" / "farms" / "02_signals" / "signals.parquet",
         "mal": Path("data") / "exploration" / "farms" / "03b_osv" / "mal.parquet",
         "acc_3c": Path("data") / "exploration" / "farms" / "03c_npm_user" / "npm_user.parquet",
         "acc_2c": Path("data") / "exploration" / "farms" / "g1_extension" / "2c_npm_user" / "npm_user.parquet",
         "acc_zero": OUT_SUB / "npm_user_zero" / "npm_user.parquet",
         "alignment": Path("data") / "strata_relations" / "muestra_alineacion.csv"}


# ── pure helpers (tested by hand) ───────────────────────────────────────
def use_group(fan_in_clean, solo):
    if fan_in_clean is None or pd.isna(fan_in_clean) or fan_in_clean == 0:
        return "fanin_limpio_0"
    if solo is True:
        return "interno"
    if solo is False:
        return "externo"
    return "no_se_sabe"


def package_type(n_files, edges_per_file):
    if pd.isna(n_files):
        return "sin dato"
    if n_files == 1:
        return TYPES[0]
    if n_files >= 2 and edges_per_file == 0:
        return TYPES[1]
    if n_files >= 2 and edges_per_file > 0:
        return TYPES[2]
    return "sin dato"


def distribution(values, exact):
    """Summary of one metric: empty values are counted, not dropped silently."""
    x = pd.to_numeric(pd.Series(values), errors="coerce")
    v = x.dropna().to_numpy(float)
    q = np.quantile(v, [0.1, 0.25, 0.5, 0.75, 0.9]) if v.size else [np.nan] * 5
    share = (lambda m: float(m.mean()) if v.size else np.nan)
    return {"n": int(x.size), "vacios": int(x.isna().sum()), "con_valor": int(v.size),
            "p10": q[0], "q1": q[1], "mediana": q[2], "q3": q[3], "p90": q[4],
            "pct_exacto": share(np.abs(v - exact) < 1e-12), "pct_0": share(v == 0), "pct_1": share(v == 1)}


def default_flag(ptype, summary, exact, by_construction):
    """Default-value criteria fixed in plan Y2.4. by_construction: what a type without internal imports
    gets by construction (instability: any value at all; centrality: exactly 0)."""
    reasons = []
    if summary["con_valor"] and summary["pct_exacto"] > DEFAULT_SHARE:
        reasons.append(f"más del 90% vale exactamente {d_es(exact, 2)}")
    if ptype in NO_IMPORT_TYPES and summary["con_valor"]:
        if by_construction == "any":
            reasons.append("sin importaciones internas y aun así tiene valor")
        elif summary["pct_exacto"] == 1.0:
            reasons.append(f"sin importaciones internas: {d_es(exact, 0)} por construcción")
    return bool(reasons), "; ".join(reasons)


def replacement(attempts, in_sample_keys):
    """Per stratum: attempts, invalid ones, sample size n_h, and the invalid attempts consumed before the
    stratum was complete (order below the last order that entered the sample)."""
    rows = []
    for t, a in attempts.groupby("tramo", sort=True):
        keys = {(t, o) for (tt, o) in in_sample_keys if tt == t}
        last = max(o for _, o in keys) if keys else -1
        inval = a["valid"].astype(str) != "1"
        consumed = int((inval & (a["order"] < last)).sum())
        rows.append({"tramo": t, "intentos": len(a), "validos": int((~inval).sum()), "invalidos": int(inval.sum()),
                     "n_h": len(keys), "invalidos_consumidos": consumed,
                     "tasa_reemplazo": consumed / len(keys) if keys else np.nan,
                     **{f"motivo_{s}": int((a["status"] == s).sum()) for s in sorted(a["status"].unique()) if s != "ok"}})
    return rows


def code_lines(path, start_marker, end_marker, before=1):
    """Lines of the partner's script from the one with start_marker (and the comment just before) to the
    one with end_marker plus its continuation lines."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    s = next(i for i, ln in enumerate(lines) if start_marker in ln)
    e = next(i for i in range(s, len(lines)) if end_marker in lines[i])
    while e + 1 < len(lines) and lines[e].count("(") + lines[e].count("[") > lines[e].count(")") + lines[e].count("]"):
        e += 1
    s0 = s - before if s >= before and lines[s - before].strip().startswith("#") else s
    return s0 + 1, e + 1, "\n".join(lines[s0:e + 1])


# ── data ────────────────────────────────────────────────────────────────
def load_partner_sample(partner, zero):
    sd = SR.partner_sample_dir(partner, zero=zero)
    read = (lambda f: pd.read_csv(sd / f, encoding="utf-8", keep_default_na=False, dtype=str))
    sample, attempts, pm = read("sample.csv"), read("attempts.csv"), read("package_metrics.csv")
    sample, recovered = SR.recover_names(sample, attempts)
    for d in (sample, attempts):
        d["tramo"] = d["tramo"].astype(int)
        d["order"] = d["order"].astype(int)
    if "in_sample" in sample.columns:
        sample = sample[sample["in_sample"].str.lower().isin(["true", "1"])]
    sample = sample.reset_index(drop=True)
    for c in pm.columns:
        if c not in ("name", "raw_file", "error"):
            pm[c] = pd.to_numeric(pm[c], errors="coerce")
    for c in ("lines_dts", "lines_supported", "lines_min_js"):    # dts_files comes from package_metrics.csv
        sample[c] = pd.to_numeric(sample[c], errors="coerce")
    return sample, attempts, pm, recovered, sd


def load_ours(root):
    r = Path(root)
    pop = pd.read_parquet(r / PATHS["population"], columns=["name", "created_year", "fan_in", "scope_size"])
    clean = pd.read_parquet(r / PATHS["fanin_clean"], columns=["name", "fan_in_clean"])
    x3f = pd.read_parquet(r / PATHS["x3_familias"], columns=["name", "solo_familia_o_autor"])
    sig = pd.read_parquet(r / PATHS["signals"], columns=["name", "mark_direct", "mark_propagated"])
    mal = pd.read_parquet(r / PATHS["mal"], columns=["name", "n_mal"])
    acc = []
    for k in ("acc_3c", "acc_2c", "acc_zero"):
        if (r / PATHS[k]).exists():
            a = pd.read_parquet(r / PATHS[k], columns=["name", "status", "publisher"])
            acc.append(a[(a["status"] == "ok") & a["publisher"].notna()][["name", "publisher"]])
    acc = pd.concat(acc).drop_duplicates("name") if acc else pd.DataFrame(columns=["name", "publisher"])
    return {"pop": pop.set_index("name"), "clean": clean.set_index("name")["fan_in_clean"],
            "solo": x3f.set_index("name")["solo_familia_o_autor"],
            "marked": set(sig.loc[sig["mark_direct"] | sig["mark_propagated"], "name"]),
            "direct": set(sig.loc[sig["mark_direct"], "name"]), "propagated": set(sig.loc[sig["mark_propagated"], "name"]),
            "mal": set(mal.loc[mal["n_mal"] > 0, "name"]),
            "accounts": set(acc["name"]), "publisher": acc.set_index("name")["publisher"]}


def solo_value(series, name):
    """True / False from x3 with families; None when the value is empty or the package is absent."""
    v = series.get(name)
    return None if v is None or pd.isna(v) else bool(v)


def tag(df, ours, zero):
    d = df.copy()
    year = d["name"].map(ours["pop"]["created_year"])
    d["anio_2024"] = year == FOCUS_YEAR
    d["marcado_v1"] = d["name"].isin(ours["marked"])
    d["mal_id"] = d["name"].isin(ours["mal"])
    d["con_cuenta"] = d["name"].isin(ours["accounts"])
    if zero:
        d["grupo"] = "sin_fanin"
    else:
        d["grupo"] = [use_group(ours["clean"].get(n), solo_value(ours["solo"], n)) for n in d["name"]]
    d["familia"] = pd.to_numeric(d["familia"], errors="coerce").fillna(0).astype(int)
    return d


# ── stage y1 ────────────────────────────────────────────────────────────
def load_samples(partner, ours):
    samples = {}
    for label, zero in ((POSITIVE, False), (ZERO, True)):
        s, att, pm, rec, sd = load_partner_sample(partner, zero)
        s = tag(s, ours, zero)
        # sample.csv also carries n_files and other run summaries: the metrics come only from package_metrics.csv
        keep = ["name", "tramo", "order", "familia", "grupo", "anio_2024", "marcado_v1", "mal_id", "con_cuenta",
                "lines_dts", "lines_supported", "lines_min_js"]
        m = s[keep].merge(pm.drop(columns=["tramo", "fan_in", "familia"], errors="ignore"), on="name", how="left",
                          validate="one_to_one")
        m["tipo"] = [package_type(n, e) for n, e in zip(m["n_files"], m["edges_per_file"])]
        samples[label] = {"s": m, "att": att, "rec": rec, "dir": sd.relative_to(Path(partner)).as_posix()}
    return samples


def stage_y1(root, partner, run):
    ours = load_ours(root)
    samples = load_samples(partner, ours)
    for label in (POSITIVE, ZERO):
        m, rec = samples[label]["s"], samples[label]["rec"]
        run.check(f"{label}: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv)",
                  bool((m["name"] != "").all()), f"{n_es(len(m))} paquetes; {rec} recuperados")
        run.check(f"{label}: todos los paquetes de la muestra tienen métricas", bool(m["n_files"].notna().all()),
                  f"{n_es(int(m['n_files'].isna().sum()))} sin métricas")
    pos, zer = samples[POSITIVE]["s"], samples[ZERO]["s"]

    # checks against our earlier outputs and the population
    al_path = Path(root) / PATHS["alignment"]
    if al_path.exists():
        al = pd.read_csv(al_path, keep_default_na=False, dtype=str)
        al_key = set(zip(al["tramo"].astype(int), al["order"].astype(int), al["name"]))
        run.check("Fan-In > 0: los mismos paquetes, tramo y orden que muestra_alineacion.csv",
                  al_key == set(zip(pos["tramo"], pos["order"], pos["name"])), f"{n_es(len(al_key))} filas")
        al_group = {n: use_group(0 if fc in ("0", "0.0") else 1, {"True": True, "False": False}.get(sf))
                    for n, fc, sf in zip(al["name"], al["fan_in_clean"], al["solo_fam"])}
        same = sum(al_group.get(n) == g for n, g in zip(pos["name"], pos["grupo"]))
        run.check("Fan-In > 0: el grupo de uso coincide con muestra_alineacion.csv", same == len(pos),
                  f"{n_es(same)} de {n_es(len(pos))}")
    in_a = zer["name"].isin(ours["pop"].index)
    reg0 = zer["name"].map(ours["pop"]["fan_in"]) == 0
    run.check("Sin Fan-In: todos están en A y tienen Fan-In 0 en el registro", bool(in_a.all() and reg0.all()),
              f"{n_es(int(in_a.sum()))} en A; {n_es(int(reg0.sum()))} con Fan-In 0")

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
                  "propagada": int(zer["name"].isin(ours["propagated"]).sum())}

    # 2. single-file packages per group and stratum (a count, not a comparison of metrics)
    one = pd.concat([pos, zer]).assign(muestra=lambda d: np.where(d["grupo"] == "sin_fanin", ZERO, POSITIVE))
    one["un_archivo"] = one["n_files"] == 1
    one["inestabilidad_vacia"] = one["instability_mean"].isna()
    single = (one.groupby(["muestra", "tramo", "grupo"]).agg(paquetes=("name", "size"), un_archivo=("un_archivo", "sum"),
                                                            inestabilidad_vacia=("inestabilidad_vacia", "sum"))
              .reset_index())

    # 3-4. instability and centrality by package type (no use group)
    dist_rows, flags = [], {"instability_mean": [], "centrality_median": []}
    for metric, exact, construction in (("instability_mean", 0.5, "any"), ("centrality_median", 0.0, "zero")):
        for label, d in ((POSITIVE, pos), (ZERO, zer)):
            for ptype in ("todos",) + TYPES:
                sub = d if ptype == "todos" else d[d["tipo"] == ptype]
                summ = distribution(sub[metric], exact)
                flag, why = default_flag(ptype, summ, exact, construction) if ptype != "todos" else (False, "")
                dist_rows.append({"metrica": metric, "muestra": label, "tipo": ptype, **summ,
                                  "valor_por_defecto": flag, "motivo": why})
                if flag:
                    flags[metric].append(f"{label}, {ptype}: {why}")
    dist = pd.DataFrame(dist_rows)
    code = {}
    script = Path(partner) / "jtmetrics" / "sample_metrics.py"
    if script.exists():
        code["instability_mean"] = code_lines(script, 'raw.get("import-instability")', 'row["instability_mean"]')
        code["centrality_median"] = code_lines(script, 'raw.get("dependency-centrality")', 'row["centrality_median"]',
                                               before=0)

    # 5. .d.ts weight: whole samples and per stratum only (adjustment 5)
    def dts_row(label, tramo, d):
        files = d["n_files"].where(d["n_files"] > 0)
        sf = (d["dts_files"] / files).clip(upper=1)
        den = (d["lines_supported"] + d["lines_dts"]).where(lambda x: x > 0)
        sl = d["lines_dts"] / den
        has = d["dts_files"] > 0
        return {"muestra": label, "tramo": tramo, "paquetes": len(d), "con_dts": int(has.sum()),
                "pct_con_dts": float(has.mean()),
                "parte_archivos_mediana": float(sf.median()), "parte_archivos_mediana_con_dts": float(sf[has].median()),
                "parte_archivos_agregada": float(d["dts_files"].sum() / d["n_files"].sum()),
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
        for r in replacement(att, keys):
            att_rows.append({"muestra": label, **r})
        att["en_muestra"] = [(t, o) in keys for t, o in zip(att["tramo"], att["order"])]
        att["descartado"] = att["valid"].astype(str) != "1"
        att = tag(att.assign(familia=att.get("familia", 0)), ours, label == ZERO)
        for kind, sel in (("descartados", att["descartado"]), ("aceptados (en la muestra)", att["en_muestra"])):
            x = att[sel]
            disc_rows.append({"muestra": label, "intentos": kind, "paquetes": len(x), "mal_id": int(x["mal_id"].sum()),
                              "creados_2024": int(x["anio_2024"].sum()),
                              "motivos": "; ".join(f"{k} {v}" for k, v in x["status"].value_counts().items()) if kind == "descartados" else ""})
    attempts = pd.DataFrame(att_rows).fillna(0)
    discarded = pd.DataFrame(disc_rows)

    # the stage writes nothing per use group on any metric
    run.check("Y2-1 no compara grupos de uso en ninguna métrica",
              "grupo" not in dist.columns and "grupo" not in dts.columns, "inestabilidad, centralidad y .d.ts sin grupo")
    cover = {label: (int(samples[label]["s"]["con_cuenta"].sum()), len(samples[label]["s"])) for label in samples}
    run.counts = {"muestras": {k: len(v["s"]) for k, v in samples.items()}, "cuentas": cover,
                  "valor_por_defecto": {k: bool(v) for k, v in flags.items()},
                  "carpetas": {k: v["dir"] for k, v in samples.items()}}
    return {"pos": pos, "zer": zer, "comp": comp, "zero_extra": zero_extra, "single": single, "dist": dist,
            "flags": flags, "code": code, "dts": dts, "attempts": attempts, "discarded": discarded, "cover": cover}


# ── report ──────────────────────────────────────────────────────────────
def pct(a, b):
    return p_es(a / b) if b else "—"


def report_y1(res, run, partner_commit):
    pos, zer, comp = res["pos"], res["zer"], res["comp"]
    L = [f"# Y2-1: diagnóstico de las dos muestras de JTMetrics\n",
         f"**{LABEL}** Etapa Y2-1: **no compara los grupos de uso en ninguna métrica**; eso es Y2-2, con las lecturas "
         f"congeladas. Muestras de la compañera del commit {(partner_commit or '?')[:7]}. \"Sin Fan-In y con código\": "
         "las dos muestras exigen código, así que el grupo sin Fan-In son paquetes con Fan-In 0 en el registro **y con "
         "código**.\n",
         "## Cuentas\n",
         md_table(["Muestra", "Paquetes", "Con cuenta observada", "Cobertura"],
                  [[k, n_es(b), n_es(a), pct(a, b)] for k, (a, b) in res["cover"].items()]),
         "## 1. Composición por tramo (ajuste 3) y muestra sin Fan-In (punto e)\n"]
    rows = []
    for t in sorted(pos["tramo"].unique()):
        g = pos[pos["tramo"] == t]
        c = lambda grp, fam: n_es(int(((g["grupo"] == grp) & (g["familia"] == fam)).sum()))
        rows.append([str(t), n_es(len(g)), c("interno", 0), c("interno", 1), c("externo", 0), c("externo", 1),
                     n_es(int((g["grupo"] == "fanin_limpio_0").sum())), n_es(int((g["grupo"] == "no_se_sabe").sum())),
                     pct(int(g["anio_2024"].sum()), len(g)), pct(int(g["marcado_v1"].sum()), len(g)),
                     pct(int(g["mal_id"].sum()), len(g))])
    rows.append(["sin Fan-In", n_es(len(zer)), "", "", "", "", "", "", pct(int(zer["anio_2024"].sum()), len(zer)),
                 pct(int(zer["marcado_v1"].sum()), len(zer)), pct(int(zer["mal_id"].sum()), len(zer))])
    L.append(md_table(["Tramo", "Paquetes", "Interno, sin familia", "Interno, familia", "Externo, sin familia",
                       "Externo, familia", "Fan-In limpio 0 (dato)", "No se sabe", "Creados en 2024", "Marcados por v1",
                       "Con MAL-ID"], rows))
    ze = res["zero_extra"]
    L.append(f"Muestra sin Fan-In y con código: {n_es(len(zer))} paquetes; sin familia "
             f"{n_es(int((zer['familia'] == 0).sum()))} y con familia {n_es(int((zer['familia'] == 1).sum()))}; con "
             f"MAL-ID por nombre {n_es(int(zer['mal_id'].sum()))}; creados en 2024 {n_es(int(zer['anio_2024'].sum()))}; "
             f"marcados por v1 {n_es(int(zer['marcado_v1'].sum()))} (marca directa {n_es(ze['directa'])}, propagada "
             f"{n_es(ze['propagada'])}). Todos están en A y tienen Fan-In 0 en el registro (verificado).\n")
    L += ["## 2. Paquetes de un solo archivo, por grupo y tramo (ajuste 2)\n",
          "Las 4 métricas de estructura se compararán solo en paquetes con 2 o más archivos. Es un conteo, no una "
          "comparación de métricas. `instability_mean` queda vacía cuando ningún archivo tiene importaciones (ver 3).\n"]
    sg = res["single"]
    L.append(md_table(["Muestra", "Tramo", "Grupo", "Paquetes", "Un solo archivo", "%", "Inestabilidad vacía"],
                      [[r.muestra, str(r.tramo), GROUP_LABEL.get(r.grupo, r.grupo), n_es(r.paquetes), n_es(r.un_archivo),
                        pct(r.un_archivo, r.paquetes), n_es(r.inestabilidad_vacia)] for r in sg.itertuples()]))
    for metric, title, adj in (("instability_mean", "3. `instability_mean` (ajuste 4)", "0,50"),
                               ("centrality_median", "4. `centrality_median`", "0")):
        L.append(f"## {title}\n")
        if metric in res["code"]:
            a, b, txt = res["code"][metric]
            L.append(f"Código de la compañera, `jtmetrics/sample_metrics.py`, líneas {a} a {b} (commit "
                     f"{(partner_commit or '?')[:7]}, leído sin modificarlo):\n\n```python\n{txt}\n```\n")
        d = res["dist"][res["dist"]["metrica"] == metric]
        L.append(md_table(["Muestra", "Tipo de paquete", "Paquetes", "Vacíos", "P10", "Q1", "Mediana", "Q3", "P90",
                           f"% exactamente {adj}", "% en 0", "% en 1", "Valor por defecto"],
                          [[r.muestra, r.tipo, n_es(r.n), n_es(r.vacios), d_es(r.p10, 3), d_es(r.q1, 3), d_es(r.mediana, 3),
                            d_es(r.q3, 3), d_es(r.p90, 3), p_es(r.pct_exacto), p_es(r.pct_0), p_es(r.pct_1),
                            ("sí: " + r.motivo) if r.valor_por_defecto else ("—" if r.tipo == "todos" else "no")]
                           for r in d.itertuples()]))
        fl = res["flags"][metric]
        L.append(f"**Criterio fijado en el plan (Y2.4): {'sí' if fl else 'no'} es un valor por defecto.** "
                 + ("; ".join(fl) + "." if fl else "Ningún tipo cumple el criterio.") + "\n")
        if metric == "centrality_median" and fl:
            L.append("Por el **ajuste 7**, fijado antes de este diagnóstico, `centrality_median` sale de las métricas "
                     "principales y las lecturas globales pasan a 5 métricas (4 o más de 5, 2 o menos, 3).\n")
    L += ["## 5. Peso de los `.d.ts` (ajuste 5: solo muestras enteras y por tramo)\n",
          "Parte de los archivos: `dts_files` / `n_files` (los archivos que leyó JTMetrics, que incluyen los `.d.ts`). "
          "Parte de las líneas: `lines_dts` / (`lines_supported` + `lines_dts`), las líneas que lee JTMetrics; desde "
          "el commit e46728a los `.min.js` se ignoran, así que no entran en el denominador.\n"]
    L.append(md_table(["Muestra", "Tramo", "Paquetes", "Con .d.ts", "% con .d.ts", "Parte de archivos (mediana; con .d.ts)",
                       "Parte de archivos (agregada)", "Parte de líneas (mediana; con .d.ts)", "Parte de líneas (agregada)"],
                      [[r.muestra, str(r.tramo), n_es(r.paquetes), n_es(r.con_dts), p_es(r.pct_con_dts),
                        f"{p_es(r.parte_archivos_mediana)}; {p_es(r.parte_archivos_mediana_con_dts)}",
                        p_es(r.parte_archivos_agregada), f"{p_es(r.parte_lineas_mediana)}; {p_es(r.parte_lineas_mediana_con_dts)}",
                        p_es(r.parte_lineas_agregada)] for r in res["dts"].itertuples()]))
    L += ["## 6. Intentos del sorteo (dato)\n",
          "Tasa de reemplazo: intentos inválidos que se consumieron antes de completar cada tramo, sobre n del tramo.\n"]
    at = res["attempts"]
    mcols = [c for c in at.columns if c.startswith("motivo_")]
    L.append(md_table(["Muestra", "Tramo", "Intentos", "Inválidos", "% inválidos", "n", "Inválidos consumidos",
                       "Tasa de reemplazo"] + [c.replace("motivo_", "") for c in mcols],
                      [[r["muestra"], str(r["tramo"]), n_es(r["intentos"]), n_es(r["invalidos"]),
                        pct(r["invalidos"], r["intentos"]), n_es(r["n_h"]), n_es(r["invalidos_consumidos"]),
                        p_es(r["tasa_reemplazo"])] + [n_es(r[c]) for c in mcols] for _, r in at.iterrows()]))
    L.append("**Ajuste 9: MAL-ID y 2024 en los descartados y en los aceptados.**\n")
    L.append(md_table(["Muestra", "Intentos", "Paquetes", "Con MAL-ID", "Creados en 2024", "Motivos"],
                      [[r.muestra, r.intentos, n_es(r.paquetes), f"{n_es(r.mal_id)} ({pct(r.mal_id, r.paquetes)})",
                        f"{n_es(r.creados_2024)} ({pct(r.creados_2024, r.paquetes)})", r.motivos]
                       for r in res["discarded"].itertuples()]))
    L.append(run.checks_md())
    return "\n".join(L)


# ── stage y2: readings frozen before running ────────────────────────────
SEED = 20261201
N_BOOT = 1000
N_PERM = 1000
N_PAIRS = 200
MIN_GROUP = 20
MIN_CELL = 10
MAIN_METRICS = ("loc", "n_files", "edges_per_file", "coupled_files_pct", "instability_mean")
STRUCTURE = ("edges_per_file", "coupled_files_pct", "instability_mean")
LOG_METRICS = {"loc", "n_files", "edges_per_file", "loc_sin_dts", "n_files_sin_dts"}
METRIC_LABEL = {"loc": "Líneas de código (loc)", "n_files": "Archivos (n_files)",
                "edges_per_file": "Importaciones internas por archivo", "coupled_files_pct": "% de archivos conectados",
                "instability_mean": "Inestabilidad media", "centrality_median": "Centralidad, mediana (dato)",
                "loc_sin_dts": "loc sin .d.ts", "n_files_sin_dts": "n_files sin .d.ts"}
FAMILY_SCOPE_NOTE = "En las familias, la cuenta A cuenta por sus paquetes con scope."

READING = """# Y2-2: lecturas fijadas antes de correr

**Exploratorio: caracteriza las dos muestras de JTMetrics según quién las usa y quién las publica; no cambia las
muestras, sus pesos ni ninguna decisión.** Es una asociación descriptiva: no dice por qué. Que no aparezca ninguna
diferencia también es un hallazgo.

**Las dos muestras exigen código** (cobertura mínima del 25%), y eso dejó fuera sobre todo paquetes de 2024: en la
muestra con Fan-In > 0, el 47,6% de los intentos descartados es de 2024, frente al 8,4% de los aceptados (Y2-1). Los
resultados describen **paquetes con código**. El grupo sin Fan-In se llama "sin Fan-In y con código".

## Grupos
- **Interno:** `solo_familia_o_autor` = sí (x3 con familias), es decir, solo lo usan su familia o su propia cuenta.
  **Externo:** = no, lo usa alguien más. "No se sabe" y "Fan-In limpio 0" van aparte, como dato.
- **Sin Fan-In y con código:** la muestra de la compañera con Fan-In 0 en el registro (commit 3e35e2c).
- **Tramo:** el de la compañera (su diseño).

## Métricas principales (5)
- `loc` y `n_files` (volumen), en todos los paquetes.
- `edges_per_file` y `coupled_files_pct` (acoplamiento entre archivos), solo en paquetes con 2 o más archivos.
- `instability_mean`, solo en paquetes con `edges_per_file` > 0. **JTMetrics cuenta también las importaciones de
  paquetes externos, así que `instability_mean` mide la dependencia de los archivos en general, no solo el
  acoplamiento interno.**
- `centrality_median` salió de las principales por el ajuste 7 (Y2-1 la mostró como valor por defecto). Va como dato,
  sin lectura.
- Un tramo es evaluable para una métrica si, después del filtro de esa métrica, tiene al menos 20 paquetes en cada
  grupo que se compara. Una métrica sin ningún tramo evaluable se informa como "no evaluable" y no cuenta como
  "difiere".

## L-U1, por métrica: interno contra externo dentro de los tramos
δ de Cliff = P(interno > externo) − P(interno < externo) en cada tramo evaluable, combinado de dos formas (ponderado
por los paquetes del tramo y con los tramos pesando igual), con intervalo del 95% por bootstrap por cuenta (1.000
réplicas, semilla 20261201; cada paquete sin cuenta observada es su propio grupo).
- "**difiere dentro de los tramos**" si el intervalo del δ combinado excluye el 0 con el mismo signo en las dos
  ponderaciones; se dice el sentido (el uso interno tiene más o menos).
- "**depende del peso de los tramos**" si lo excluye solo en una.
- "**no difiere**" en otro caso.

## L-U, global
De las 5 métricas: 4 o más que difieren → "**el uso solo interno se asocia con otra estructura interna**"; 2 o menos
→ "**no se asocia**"; 3 → "**mixto**".

## L-K y L-S: agrupación
Cada métrica "**se agrupa por cuenta**" (L-K: muestra con Fan-In > 0, cuentas con 2 o más paquetes después del
filtro) o "**por scope**" (L-S: paquetes de familia, scopes con 2 o más paquetes) si su ICC supera el máximo de 1.000
permutaciones de las cuentas (o scopes) dentro de cada tramo. `loc`, `n_files` y `edges_per_file` en log10(1 + x).
Global: 4 o más de 5 → "**la estructura interna se agrupa por cuenta**" (o "por scope"); 2 o menos → "**no se
agrupa**"; 3 → "**mixto**".

## Ajuste 1: la cuenta A
L-U, L-K, L-S y L-0 valen solo si dan lo mismo con y sin la cuenta A (la cuenta con más paquetes en la muestra, que
es la "cuenta A" de x3). Si difieren, la lectura es "**depende de la cuenta A**". En las familias, la cuenta A cuenta
por sus paquetes con scope.

## L-0: sin Fan-In y con código, dentro del tramo 1
Para cada métrica, con sus filtros: |δ(sin Fan-In contra el interno del tramo 1)| frente a |δ(sin Fan-In contra el
externo del tramo 1)|; está más cerca del interno si el primero es menor (un empate exacto no cuenta para ninguno).
4 o más de 5 más cerca del interno → "**los paquetes sin Fan-In y con código se parecen más a los de uso solo
interno**"; 2 o menos → "**se parecen más a los usados por otros**"; 3 → "**mixto**". Una métrica no evaluable no
cuenta para ninguno. **Dato:** la comparación con todos los grupos juntos (Fan-In > 0 ponderado con N_h/n_h).
**Robustez rotulada:** L-0 solo con paquetes sin familia.

## Robustez rotulada (no cambia la lectura principal; cada fila dice "se sostiene" o "cambia")
- Cuentas con igual peso (cada paquete pesa 1/n de su cuenta).
- Solo paquetes sin familia (L-U y L-0).
- `loc` y `n_files` sin los `.d.ts` (`loc` − `lines_dts` y `n_files` − `dts_files`, sin bajar de 0), en (a), (b) y
  L-0. JTMetrics los incluye; las métricas de acoplamiento no se pueden corregir sin los JSON crudos.
- (c) con 2 paquetes por cuenta y 200 repeticiones (dato).

## Descriptivo, sin lectura
(a) mediana, Q1 a Q3 y % de condiciones por grupo, con intervalo por bootstrap por cuenta; (f) peso de los `.d.ts`
por grupo de uso; control de tamaño (terciles de `loc` dentro de cada tramo) para las 3 métricas de estructura;
`centrality_median`.
"""


def readings_path(root):
    return Path(root) / OUT_SUB / "lecturas_fijadas.md"


def freeze_readings(root):
    p = readings_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        if p.read_text(encoding="utf-8") != READING:
            sys.exit("lecturas_fijadas.md ya existe y es distinto de READING: las lecturas no se cambian.")
        return "ya estaban congeladas"
    atomic_write_text(p, READING)
    import hashlib
    atomic_write_text(p.with_suffix(".sha256"), hashlib.sha256(READING.encode("utf-8")).hexdigest() + "\n")
    return "congeladas ahora"


def verify_readings(root):
    import hashlib
    p = readings_path(root)
    if not p.exists():
        sys.exit("Faltan las lecturas fijadas: corre antes --etapa congelar.")
    text = p.read_text(encoding="utf-8")
    sha = p.with_suffix(".sha256").read_text(encoding="utf-8").strip()
    if text != READING or hashlib.sha256(text.encode("utf-8")).hexdigest() != sha:
        sys.exit("Las lecturas fijadas cambiaron: el script no corre.")
    return sha


def wdelta(x, wx, y, wy):
    """Weighted Cliff's delta: sum_ij wx_i wy_j sign(x_i - y_j) / (sum wx * sum wy)."""
    x, wx, y, wy = (np.asarray(a, dtype=float) for a in (x, wx, y, wy))
    sx, sy = wx.sum(), wy.sum()
    if sx <= 0 or sy <= 0:
        return np.nan
    o = np.argsort(y, kind="stable")
    ys, cw = y[o], np.r_[0.0, np.cumsum(wy[o])]
    below = cw[np.searchsorted(ys, x, "left")]
    above = cw[-1] - cw[np.searchsorted(ys, x, "right")]
    return float((wx * (below - above)).sum() / (sx * sy))


def combine(deltas, ns):
    d, n = np.asarray(deltas, dtype=float), np.asarray(ns, dtype=float)
    ok = ~np.isnan(d)
    if not ok.any():
        return np.nan, np.nan
    return float((d[ok] * n[ok]).sum() / n[ok].sum()), float(d[ok].mean())


def ci(a):
    a = np.asarray(a, dtype=float)
    a = a[~np.isnan(a)]
    return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if a.size else (np.nan, np.nan)


def excludes_zero(c):
    return (c[0] > 0 or c[1] < 0) if not np.isnan(c[0]) else False


def lu1_reading(ci_n, ci_e):
    a, b = excludes_zero(ci_n), excludes_zero(ci_e)
    if a and b and np.sign(ci_n[0]) == np.sign(ci_e[0]):
        return "difiere dentro de los tramos", ("más" if ci_n[0] > 0 else "menos")
    if a or b:
        return "depende del peso de los tramos", ""
    return "no difiere", ""


def global_reading(k, positive, negative):
    if k >= 4:
        return positive
    if k <= 2:
        return negative
    return "mixto"


def with_account_a(main, without_a):
    return main if main == without_a else "depende de la cuenta A"


def metric_mask(d, metric):
    if metric in ("edges_per_file", "coupled_files_pct", "centrality_median"):
        return (d["n_files"] >= 2) & d[metric].notna()
    if metric == "instability_mean":
        return (d["edges_per_file"] > 0) & d[metric].notna()
    return d[metric].notna()


def cluster_codes(publisher):
    codes = pd.factorize(pd.Series(publisher).fillna("\0missing"))[0].astype(np.int64)
    miss = pd.Series(publisher).isna().to_numpy()
    codes[miss] = codes.max() + 1 + np.arange(miss.sum())          # each unobserved account is its own cluster
    return pd.factorize(codes)[0].astype(np.int64)


def boot_multiplicity(codes, rng):
    k = int(codes.max()) + 1
    return np.bincount(rng.integers(0, k, k), minlength=k)[codes].astype(float)


def wquantile(x, w, q):
    x, w = np.asarray(x, dtype=float), np.asarray(w, dtype=float)
    keep = w > 0
    x, w = x[keep], w[keep]
    if not x.size:
        return np.nan
    o = np.argsort(x, kind="stable")
    cum = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(np.searchsorted(cum, q, "left"), x.size - 1)])


def add_derived(d):
    d = d.copy()
    d["loc_sin_dts"] = (d["loc"] - d["lines_dts"].fillna(0)).clip(lower=0)
    d["n_files_sin_dts"] = (d["n_files"] - d["dts_files"].fillna(0)).clip(lower=0)
    d["scope"] = d["name"].str.extract(r"^(@[^/]+)/")[0]
    return d


def tramo_cells(d, metric, a_mask, b_mask, min_n=MIN_GROUP, cell_col="tramo"):
    """Index arrays of the two compared groups per evaluable cell (tramo, or tramo x tercile)."""
    cells = []
    m = metric_mask(d, metric)
    for key, g in d[m].groupby(cell_col, sort=True):
        ia, ib = g.index[a_mask[g.index].to_numpy()], g.index[b_mask[g.index].to_numpy()]
        if len(ia) >= min_n and len(ib) >= min_n:
            cells.append((key, ia.to_numpy(), ib.to_numpy()))
    return cells


def within_block(d, metric, base_w, codes, rng, cell_col="tramo", min_n=MIN_GROUP, n_boot=N_BOOT):
    """L-U1 for one metric: per-cell delta, combined two ways, cluster-bootstrap intervals."""
    d = d.reset_index(drop=True)                     # row labels are positions from here on
    a_mask = (d["grupo"] == "interno").to_numpy()
    b_mask = (d["grupo"] == "externo").to_numpy()
    a_mask, b_mask = pd.Series(a_mask, index=d.index), pd.Series(b_mask, index=d.index)
    cells = tramo_cells(d, metric, a_mask, b_mask, min_n, cell_col)
    if not cells:
        return {"evaluable": False, "celdas": [], "delta_n": np.nan, "delta_igual": np.nan,
                "ic_n": (np.nan, np.nan), "ic_igual": (np.nan, np.nan), "lectura": "no evaluable", "sentido": ""}
    x = d[metric].to_numpy(float)
    w0 = np.asarray(base_w, dtype=float)

    def deltas(w):
        return [wdelta(x[ia], w[ia], x[ib], w[ib]) for _, ia, ib in cells]
    ns = [len(ia) + len(ib) for _, ia, ib in cells]
    point = deltas(w0)
    dn, de = combine(point, ns)
    bn, be = np.empty(n_boot), np.empty(n_boot)
    for b in range(n_boot):
        bn[b], be[b] = combine(deltas(w0 * boot_multiplicity(codes, rng)), ns)
    ci_n, ci_e = ci(bn), ci(be)
    reading, sense = lu1_reading(ci_n, ci_e)
    return {"evaluable": True, "celdas": [(k, len(ia), len(ib), dl) for (k, ia, ib), dl in zip(cells, point)],
            "delta_n": dn, "delta_igual": de, "ic_n": ci_n, "ic_igual": ci_e, "lectura": reading, "sentido": sense}


def icc_block(d, metric, group_col, strata_col, rng, x4, n_perm=N_PERM):
    m = metric_mask(d, metric) & d[group_col].notna()
    g = d[m]
    sizes = g.groupby(group_col)[group_col].transform("size")
    g = g[sizes >= 2]
    if g[group_col].nunique() < 2:
        return {"N": len(g), "k": int(g[group_col].nunique()), "icc": np.nan, "perm_max": np.nan, "se_agrupa": False}
    y = g[metric].to_numpy(float)
    if metric in LOG_METRICS:
        y = np.log10(1 + y)
    codes = x4.compact(g[group_col].to_numpy())
    obs = x4.icc_anova(codes, y)
    iccs, _ = x4.null_dist(codes, y, g[strata_col].to_numpy(), rng, n_perm=n_perm, with_rho=False)
    return {"N": len(g), "k": int(codes.max()) + 1, "icc": obs["icc"], "sst_ok": abs(obs["sst"] - obs["ssb"] - obs["ssw"]) < 1e-6 * max(1, obs["sst"]),
            "perm_media": float(np.nanmean(iccs)), "perm_p999": float(np.nanpercentile(iccs, 99.9)),
            "perm_max": float(np.nanmax(iccs)), "se_agrupa": bool(obs["icc"] > np.nanmax(iccs))}


def icc_pairs(d, metric, group_col, strata_col, rng, x4, reps=N_PAIRS):
    """ICC with each account weighing the same: 2 random packages per account, averaged over reps;
    the same procedure on accounts permuted within strata gives the reference."""
    m = metric_mask(d, metric) & d[group_col].notna()
    g = d[m]
    g = g[g.groupby(group_col)[group_col].transform("size") >= 2]
    if g[group_col].nunique() < 2:
        return {"icc_media": np.nan, "perm_media": np.nan, "perm_max": np.nan}
    y = np.log10(1 + g[metric].to_numpy(float)) if metric in LOG_METRICS else g[metric].to_numpy(float)
    grp = g[group_col].to_numpy()
    strata = g[strata_col].to_numpy()
    by = pd.Series(np.arange(len(g))).groupby(grp)
    groups = [v.to_numpy() for _, v in by]
    obs, null = [], []
    for _ in range(reps):
        pick = np.concatenate([rng.choice(ix, 2, replace=False) for ix in groups])
        codes = np.repeat(np.arange(len(groups)), 2)
        obs.append(x4.icc_anova(codes, y[pick])["icc"])
        p = x4.permute_within(strata, rng)
        null.append(x4.icc_anova(codes, y[p][pick])["icc"])
    return {"icc_media": float(np.mean(obs)), "perm_media": float(np.mean(null)), "perm_max": float(np.max(null))}


def l0_block(zer, pos, metric, wz, wp, cz, cp, rng, n_boot=N_BOOT, tramo=1, weights_all=None):
    """delta(sin Fan-In vs interno) and delta(sin Fan-In vs externo), inside stratum 1 (or pooled when tramo is
    None, with the Fan-In > 0 packages weighted by N_h/n_h)."""
    z = zer[metric_mask(zer, metric)]
    p = pos[metric_mask(pos, metric)]
    if tramo is not None:
        p = p[p["tramo"] == tramo]
    i, e = p[p["grupo"] == "interno"], p[p["grupo"] == "externo"]
    evaluable = min(len(z), len(i), len(e)) >= MIN_GROUP
    zi = [zer.index.get_loc(k) for k in z.index]
    ii = [pos.index.get_loc(k) for k in i.index]
    ei = [pos.index.get_loc(k) for k in e.index]
    xz, xp = zer[metric].to_numpy(float), pos[metric].to_numpy(float)
    wpp = np.asarray(wp, dtype=float) * (np.ones(len(pos)) if weights_all is None else np.asarray(weights_all, dtype=float))
    wzz = np.asarray(wz, dtype=float)

    def pair(mz, mp):
        return (wdelta(xz[zi], (wzz * mz)[zi], xp[ii], (wpp * mp)[ii]),
                wdelta(xz[zi], (wzz * mz)[zi], xp[ei], (wpp * mp)[ei]))
    di, de = pair(np.ones(len(zer)), np.ones(len(pos)))
    bi, be = np.empty(n_boot), np.empty(n_boot)
    for b in range(n_boot):
        bi[b], be[b] = pair(boot_multiplicity(cz, rng), boot_multiplicity(cp, rng))
    closer = ("interno" if abs(di) < abs(de) else "externo" if abs(de) < abs(di) else "empate") if evaluable else "no evaluable"
    return {"n_sin_fanin": len(z), "n_interno": len(i), "n_externo": len(e), "evaluable": evaluable,
            "delta_interno": di, "ic_interno": ci(bi), "delta_externo": de, "ic_externo": ci(be), "mas_cerca": closer}


def l0_reading(blocks):
    k = sum(1 for b in blocks.values() if b["mas_cerca"] == "interno")
    return global_reading(k, "los paquetes sin Fan-In y con código se parecen más a los de uso solo interno",
                          "se parecen más a los usados por otros"), k


def stage_y2(root, partner, run, rng_for):
    x4 = load_script_x4()
    ours = load_ours(root)
    samples = load_samples(partner, ours)
    pos = add_derived(samples[POSITIVE]["s"]).reset_index(drop=True)
    zer = add_derived(samples[ZERO]["s"]).reset_index(drop=True)
    for d in (pos, zer):
        d["publisher"] = d["name"].map(ours["publisher"])
    internal = pd.read_csv(Path(root) / "data" / "exploration" / "fanin_explain" / "cuentas_internas.csv",
                           keep_default_na=False)
    acc_a = internal.loc[internal["cuenta"] == "cuenta A", "publisher"].iloc[0]
    largest = pos["publisher"].value_counts()
    run.check("La cuenta más grande de la muestra con Fan-In > 0 es la cuenta A de x3 (comparado en memoria)",
              largest.index[0] == acc_a, f"{n_es(int(largest.iloc[0]))} paquetes")
    for d in (pos, zer):
        d["es_cuenta_a"] = d["publisher"] == acc_a
    alloc = pd.read_csv(SR.partner_sample_dir(partner) / "allocation.csv")
    nh = dict(zip(alloc["tramo"].astype(int), alloc["N_h"].astype(float)))
    pos["peso_diseno"] = pos["tramo"].map(lambda t: nh[t] / int((pos["tramo"] == t).sum()))
    n_acc_pos = np.array(pos.groupby("publisher")["name"].transform("size").fillna(1), dtype=float)  # writable copy
    n_acc_pos[pos["publisher"].isna().to_numpy()] = 1
    res = {"pos": pos, "zer": zer}

    # (b) L-U1 per metric, main and variants; each variant draws from its own generator
    variants = {"principal": (pos, np.ones(len(pos)), MAIN_METRICS),
                "sin la cuenta A": (pos[~pos["es_cuenta_a"]], None, MAIN_METRICS),
                "cuentas con igual peso": (pos, 1 / n_acc_pos, MAIN_METRICS),
                "solo sin familia": (pos[pos["familia"] == 0], None, MAIN_METRICS),
                "loc y n_files sin .d.ts": (pos, np.ones(len(pos)), ("loc_sin_dts", "n_files_sin_dts"))}
    within, rows = {}, []
    for vi, (vname, (d, w, metrics)) in enumerate(variants.items()):
        d = d.reset_index(drop=True)
        w = np.ones(len(d)) if w is None else w
        codes = cluster_codes(d["publisher"])
        within[vname] = {}
        for mi, metric in enumerate(metrics):
            r = within_block(d, metric, w, codes, rng_for(1, vi, mi))
            within[vname][metric] = r
            rows.append({"variante": vname, "metrica": metric, **{k: v for k, v in r.items() if k != "celdas"},
                         "celdas": "; ".join(f"tramo {k}: {n_es(a)}/{n_es(b)}, δ {d_es(dl)}" for k, a, b, dl in r["celdas"])})
    # centrality as data, main only
    cz = within_block(pos, "centrality_median", np.ones(len(pos)), cluster_codes(pos["publisher"]), rng_for(1, 9, 0))
    rows.append({"variante": "dato: centrality_median", "metrica": "centrality_median",
                 **{k: v for k, v in cz.items() if k != "celdas"},
                 "celdas": "; ".join(f"tramo {k}: {n_es(a)}/{n_es(b)}, δ {d_es(dl)}" for k, a, b, dl in cz["celdas"])})
    res["within_rows"] = pd.DataFrame(rows)

    def lu_global(v):
        k = sum(1 for m in MAIN_METRICS if within[v].get(m, {}).get("lectura") == "difiere dentro de los tramos")
        return global_reading(k, "el uso solo interno se asocia con otra estructura interna", "no se asocia"), k
    g_main, k_main = lu_global("principal")
    g_noa, k_noa = lu_global("sin la cuenta A")
    res["lu"] = {"principal": (g_main, k_main), "sin la cuenta A": (g_noa, k_noa),
                 "final": with_account_a(g_main, g_noa)}
    robust = []
    for v in ("cuentas con igual peso", "solo sin familia"):
        g, k = lu_global(v)
        robust.append({"lectura": "L-U", "variante": v, "global": g, "difieren": k,
                       "frente_a_la_principal": "se sostiene" if g == g_main else "cambia"})
    dts_within = dict(within["principal"])
    dts_within.update({"loc": within["loc y n_files sin .d.ts"]["loc_sin_dts"],
                       "n_files": within["loc y n_files sin .d.ts"]["n_files_sin_dts"]})
    k_dts = sum(1 for m in MAIN_METRICS if dts_within[m]["lectura"] == "difiere dentro de los tramos")
    g_dts = global_reading(k_dts, "el uso solo interno se asocia con otra estructura interna", "no se asocia")
    robust.append({"lectura": "L-U", "variante": "loc y n_files sin .d.ts", "global": g_dts, "difieren": k_dts,
                   "frente_a_la_principal": "se sostiene" if g_dts == g_main else "cambia"})

    # (c) ICC by account (Fan-In > 0), by scope (families), with and without account A
    icc_rows = {}
    fam = pos[pos["familia"] == 1]
    for vi, (vname, d, gcol) in enumerate((("cuenta", pos, "publisher"), ("cuenta, sin la cuenta A", pos[~pos["es_cuenta_a"]], "publisher"),
                                           ("scope", fam, "scope"), ("scope, sin la cuenta A", fam[~fam["es_cuenta_a"]], "scope"),
                                           ("cuenta, muestra sin Fan-In (dato)", zer, "publisher"))):
        for mi, metric in enumerate(MAIN_METRICS):
            icc_rows[(vname, metric)] = icc_block(d.reset_index(drop=True), metric, gcol, "tramo", rng_for(2, vi, mi), x4)
    pairs = {m: icc_pairs(pos, m, "publisher", "tramo", rng_for(3, 0, mi), x4) for mi, m in enumerate(MAIN_METRICS)}
    res["icc"] = pd.DataFrame([{"agrupacion": v, "metrica": m, **r} for (v, m), r in icc_rows.items()])
    res["icc_pairs"] = pairs

    def lk(v, positive):
        k = sum(1 for m in MAIN_METRICS if icc_rows[(v, m)]["se_agrupa"])
        return global_reading(k, positive, "no se agrupa"), k
    lk_main, lk_noa = lk("cuenta", "la estructura interna se agrupa por cuenta"), lk("cuenta, sin la cuenta A", "la estructura interna se agrupa por cuenta")
    ls_main, ls_noa = lk("scope", "la estructura interna se agrupa por scope"), lk("scope, sin la cuenta A", "la estructura interna se agrupa por scope")
    res["lk"] = {"principal": lk_main, "sin la cuenta A": lk_noa, "final": with_account_a(lk_main[0], lk_noa[0])}
    res["ls"] = {"principal": ls_main, "sin la cuenta A": ls_noa, "final": with_account_a(ls_main[0], ls_noa[0])}

    # L-0 inside stratum 1, its variants, and the pooled comparison as data
    cz_codes, cp_codes = cluster_codes(zer["publisher"]), cluster_codes(pos["publisher"])
    l0, l0_rows = {}, []
    l0_variants = {"principal": (zer, pos, MAIN_METRICS, 1, None),
                   "sin la cuenta A": (zer[~zer["es_cuenta_a"]], pos[~pos["es_cuenta_a"]], MAIN_METRICS, 1, None),
                   "solo sin familia": (zer[zer["familia"] == 0], pos[pos["familia"] == 0], MAIN_METRICS, 1, None),
                   "loc y n_files sin .d.ts": (zer, pos, ("loc_sin_dts", "n_files_sin_dts"), 1, None),
                   "dato: todos los grupos juntos": (zer, pos, MAIN_METRICS, None, "peso_diseno")}
    for vi, (vname, (z, p, metrics, tramo, wcol)) in enumerate(l0_variants.items()):
        z, p = z.reset_index(drop=True), p.reset_index(drop=True)
        l0[vname] = {}
        for mi, metric in enumerate(metrics):
            b = l0_block(z, p, metric, np.ones(len(z)), np.ones(len(p)), cluster_codes(z["publisher"]),
                         cluster_codes(p["publisher"]), rng_for(4, vi, mi), tramo=tramo,
                         weights_all=None if wcol is None else p[wcol].to_numpy(float))
            l0[vname][metric] = b
            l0_rows.append({"variante": vname, "metrica": metric, **b})
    res["l0_rows"] = pd.DataFrame(l0_rows)
    l0_main, k0 = l0_reading(l0["principal"])
    l0_noa, k0a = l0_reading(l0["sin la cuenta A"])
    res["l0"] = {"principal": (l0_main, k0), "sin la cuenta A": (l0_noa, k0a), "final": with_account_a(l0_main, l0_noa)}
    for v in ("solo sin familia",):
        g, k = l0_reading(l0[v])
        robust.append({"lectura": "L-0", "variante": v, "global": g, "difieren": k,
                       "frente_a_la_principal": "se sostiene" if g == l0_main else "cambia"})
    l0_dts = dict(l0["principal"])
    l0_dts.update({"loc": l0["loc y n_files sin .d.ts"]["loc_sin_dts"], "n_files": l0["loc y n_files sin .d.ts"]["n_files_sin_dts"]})
    g, k = l0_reading(l0_dts)
    robust.append({"lectura": "L-0", "variante": "loc y n_files sin .d.ts", "global": g, "difieren": k,
                   "frente_a_la_principal": "se sostiene" if g == l0_main else "cambia"})
    res["robust"] = pd.DataFrame(robust)

    # (a) descriptives per group, with cluster-bootstrap intervals of the median
    desc = []
    groups = [("interno", pos, pos["grupo"] == "interno", "peso_diseno"), ("externo", pos, pos["grupo"] == "externo", "peso_diseno"),
              ("sin Fan-In y con código", zer, pd.Series(True, index=zer.index), None),
              ("Fan-In limpio 0 (dato)", pos, pos["grupo"] == "fanin_limpio_0", "peso_diseno"),
              ("no se sabe (dato)", pos, pos["grupo"] == "no_se_sabe", "peso_diseno")]
    metrics = MAIN_METRICS + ("loc_sin_dts", "n_files_sin_dts", "centrality_median")
    for gi, (gname, d, sel, wcol) in enumerate(groups):
        codes = cluster_codes(d["publisher"])
        w_design = np.ones(len(d)) if wcol is None else d[wcol].to_numpy(float)
        rng = rng_for(5, gi, 0)
        mults = [boot_multiplicity(codes, rng) for _ in range(N_BOOT)] if sel.sum() >= MIN_GROUP else []
        for metric in metrics:
            m = (sel & metric_mask(d, metric)).to_numpy()
            x = d[metric].to_numpy(float)[m]
            w = w_design[m]
            row = {"grupo": gname, "metrica": metric, "paquetes": int(m.sum()),
                   "mediana": wquantile(x, w, 0.5), "q1": wquantile(x, w, 0.25), "q3": wquantile(x, w, 0.75),
                   "mediana_sin_ponderar": float(np.median(x)) if x.size else np.nan}
            row["ic_mediana"] = ci([wquantile(x, w * mu[m], 0.5) for mu in mults]) if mults else (np.nan, np.nan)
            desc.append(row)
        for cname, cond in (("un solo archivo", d["n_files"] == 1), ("35 líneas o menos", d["loc"] <= 35),
                            ("1 función o menos", d["n_functions"] <= 1), ("con ciclos", d["cyclic_files_pct"] > 0)):
            s = sel.to_numpy()
            c, w = cond.to_numpy()[s].astype(float), w_design[s]
            val = float((c * w).sum() / w.sum()) if w.sum() > 0 else np.nan
            ic = ci([float((c * w * mu[s]).sum() / (w * mu[s]).sum()) if (w * mu[s]).sum() > 0 else np.nan for mu in mults]) if mults else (np.nan, np.nan)
            desc.append({"grupo": gname, "metrica": f"% {cname}", "paquetes": int(s.sum()), "mediana": val,
                         "q1": np.nan, "q3": np.nan, "mediana_sin_ponderar": float(c.mean()) if c.size else np.nan, "ic_mediana": ic})
    res["desc"] = pd.DataFrame(desc)

    # (f) .d.ts per use group; size control as data
    dts = []
    for gname, d, sel in (("interno", pos, pos["grupo"] == "interno"), ("externo", pos, pos["grupo"] == "externo"),
                          ("sin Fan-In y con código", zer, pd.Series(True, index=zer.index))):
        x = d[sel]
        dts.append({"grupo": gname, "paquetes": len(x), "pct_con_dts": float((x["dts_files"] > 0).mean()),
                    "parte_archivos_agregada": float(x["dts_files"].sum() / x["n_files"].sum()),
                    "parte_lineas_agregada": float(x["lines_dts"].sum() / (x["lines_supported"] + x["lines_dts"]).sum())})
    res["dts"] = pd.DataFrame(dts)
    size = []
    for metric in STRUCTURE:
        d = pos[metric_mask(pos, metric)].copy()
        d["tercil"] = d.groupby("tramo")["loc"].transform(
            lambda s: pd.qcut(s.rank(method="first"), 3, labels=False) if len(s) >= 3 else pd.Series(0, index=s.index))
        d["celda"] = d["tramo"].astype(str) + "-" + d["tercil"].astype(str)
        d = d.reset_index(drop=True)
        r = within_block(d, metric, np.ones(len(d)), cluster_codes(d["publisher"]), rng_for(6, 0, 0), cell_col="celda",
                         min_n=MIN_CELL, n_boot=0) if len(d) else None
        size.append({"metrica": metric, "celdas": len(r["celdas"]) if r else 0,
                     "delta_n": r["delta_n"] if r else np.nan, "delta_igual": r["delta_igual"] if r else np.nan})
    res["size"] = pd.DataFrame(size)

    # checks
    allp = res["within_rows"]
    dvals = pd.concat([allp["delta_n"], allp["delta_igual"], res["l0_rows"]["delta_interno"], res["l0_rows"]["delta_externo"]])
    dv = pd.to_numeric(dvals, errors="coerce").dropna()
    run.check("Todos los δ están entre −1 y 1", bool(dv.between(-1 - 1e-9, 1 + 1e-9).all()),
              f"{n_es(len(dv))} valores; mínimo {d_es(dv.min())}, máximo {d_es(dv.max())}")
    ok_sst = res["icc"]["sst_ok"].dropna().astype(bool).all() if "sst_ok" in res["icc"] else True
    run.check("ICC: SST = SSB + SSW en todas las agrupaciones", bool(ok_sst), "")
    neg = {"n_files": int((pos["n_files"] - pos["dts_files"] < 0).sum() + (zer["n_files"] - zer["dts_files"] < 0).sum()),
           "loc": int((pos["loc"] - pos["lines_dts"] < 0).sum() + (zer["loc"] - zer["lines_dts"] < 0).sum())}
    res["dts_negative"] = neg
    run.counts = {"lu": res["lu"], "lk": res["lk"], "ls": res["ls"], "l0": res["l0"],
                  "cuenta_a": {"Fan-In > 0": int(pos["es_cuenta_a"].sum()), "sin Fan-In": int(zer["es_cuenta_a"].sum())},
                  "dts_resta_negativa": neg}
    return res


def load_script_x4():
    from g1_common import load_script
    return load_script(HERE.parent / "farms" / "x4_author_fanin.py", "x4_for_sample_use")


def fmt_ci(c, d=3):
    return f"[{d_es(c[0], d)}; {d_es(c[1], d)}]" if c and not np.isnan(c[0]) else "—"


def draw_charts_y2(res, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    SURFACE, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
    BLUE, ORANGE = "#2a78d6", "#eb6834"
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "figure.facecolor": SURFACE,
                         "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE})

    def style(ax):
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color("#c3c2b7")
        ax.tick_params(length=0, labelsize=9, colors=INK2)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.axvline(0, color=INK2, linewidth=1)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: d_es(v, 1)))

    def finish_chart(fig, ax, title, path):
        fig.suptitle(title, x=0.02, y=0.98, ha="left", fontsize=13, color=INK, fontweight="semibold")
        fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.02, 0.92), ncol=2,
                   frameon=False, fontsize=9)
        fig.tight_layout(rect=(0, 0, 1, 0.86))
        fig.savefig(path, dpi=200)
        plt.close(fig)
    from matplotlib.ticker import FuncFormatter
    w = res["within_rows"]
    metrics = list(MAIN_METRICS)
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=100)
    style(ax)
    for j, (v, col, off) in enumerate((("principal", BLUE, -0.14), ("sin la cuenta A", ORANGE, 0.14))):
        for i, m in enumerate(metrics):
            r = w[(w["variante"] == v) & (w["metrica"] == m)].iloc[0]
            if not r["evaluable"]:
                continue
            lo, hi = r["ic_n"]
            ax.plot([lo, hi], [i + off] * 2, color=col, linewidth=2, solid_capstyle="round")
            ax.plot([r["delta_n"]], [i + off], "o", color=col, markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.5,
                    label=("Con todas las cuentas" if v == "principal" else "Sin la cuenta A") if i == 0 else None)
    ax.set_yticks(range(len(metrics)), [METRIC_LABEL[m] for m in metrics])
    ax.invert_yaxis()
    ax.set_xlabel("δ de Cliff combinado (ponderado por n): uso solo interno frente a usado por otros", color=INK2)
    finish_chart(fig, ax, "Interno frente a externo, dentro de los tramos", out / "y2_dentro_tramos.png")
    l0 = res["l0_rows"]
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=100)
    style(ax)
    for i, m in enumerate(metrics):
        r = l0[(l0["variante"] == "principal") & (l0["metrica"] == m)].iloc[0]
        for key, col, off, lab in (("interno", BLUE, -0.14, "Frente a uso solo interno (tramo 1)"),
                                   ("externo", ORANGE, 0.14, "Frente a usados por otros (tramo 1)")):
            lo, hi = r[f"ic_{key}"]
            ax.plot([lo, hi], [i + off] * 2, color=col, linewidth=2, solid_capstyle="round")
            ax.plot([r[f"delta_{key}"]], [i + off], "o", color=col, markersize=7, markeredgecolor=SURFACE,
                    markeredgewidth=1.5, label=lab if i == 0 else None)
    ax.set_yticks(range(len(metrics)), [METRIC_LABEL[m] for m in metrics])
    ax.invert_yaxis()
    ax.set_xlabel("δ de Cliff: sin Fan-In y con código frente a cada grupo", color=INK2)
    finish_chart(fig, ax, "Paquetes sin Fan-In y con código frente al tramo 1", out / "y2_sin_fanin.png")


def report_y2(res, run, sha, commit):
    w, l0, icc = res["within_rows"], res["l0_rows"], res["icc"]
    L = ["# Y2-2: las dos muestras de JTMetrics según quién las usa y quién las publica\n",
         f"**{LABEL}** Lecturas fijadas antes de correr en `lecturas_fijadas.md` (huella `{sha[:16]}…`, verificada). "
         f"Muestras de la compañera del commit {(commit or '?')[:7]}.\n",
         "**Las dos muestras exigen código**, y eso dejó fuera sobre todo paquetes de 2024 (en la muestra con Fan-In > 0, "
         "el 47,6% de los descartados es de 2024, frente al 8,4% de los aceptados). **Los resultados describen paquetes "
         "con código.** Es una asociación descriptiva: no dice por qué. Que no aparezca ninguna diferencia también es un "
         "hallazgo.\n",
         "## Lecturas\n",
         md_table(["Lectura", "Con todas las cuentas", "Sin la cuenta A", "Lectura final (ajuste 1)"],
                  [["L-U: interno frente a externo, dentro de los tramos", f"{res['lu']['principal'][0]} ({res['lu']['principal'][1]} de 5)",
                    f"{res['lu']['sin la cuenta A'][0]} ({res['lu']['sin la cuenta A'][1]} de 5)", f"**{res['lu']['final']}**"],
                   ["L-K: agrupación por cuenta", f"{res['lk']['principal'][0]} ({res['lk']['principal'][1]} de 5)",
                    f"{res['lk']['sin la cuenta A'][0]} ({res['lk']['sin la cuenta A'][1]} de 5)", f"**{res['lk']['final']}**"],
                   ["L-S: agrupación por scope (familias)", f"{res['ls']['principal'][0]} ({res['ls']['principal'][1]} de 5)",
                    f"{res['ls']['sin la cuenta A'][0]} ({res['ls']['sin la cuenta A'][1]} de 5)", f"**{res['ls']['final']}**"],
                   ["L-0: sin Fan-In y con código, dentro del tramo 1", f"{res['l0']['principal'][0]} ({res['l0']['principal'][1]} de 5 más cerca del interno)",
                    f"{res['l0']['sin la cuenta A'][0]} ({res['l0']['sin la cuenta A'][1]} de 5)", f"**{res['l0']['final']}**"]]),
         "`centrality_median` salió de las principales por el ajuste 7. `instability_mean` se compara solo en paquetes con "
         "`edges_per_file` > 0; JTMetrics cuenta también las importaciones externas, así que mide la dependencia de los "
         "archivos en general, no solo el acoplamiento interno.\n",
         "## (b) Interno frente a externo, dentro de los tramos (L-U1)\n",
         "δ de Cliff = P(interno > externo) − P(interno < externo). Por tramo evaluable: paquetes del grupo interno / "
         "externo después del filtro de cada métrica, y su δ.\n"]
    rows = []
    for _, r in w.iterrows():
        rows.append([r["variante"], METRIC_LABEL.get(r["metrica"], r["metrica"]), r.get("celdas", "") or "—",
                     d_es(r["delta_n"]), fmt_ci(r["ic_n"]), d_es(r["delta_igual"]), fmt_ci(r["ic_igual"]),
                     r["lectura"] + (f" (el interno tiene {r['sentido']})" if r["sentido"] else "")])
    L.append(md_table(["Variante", "Métrica", "Tramos evaluables (interno/externo, δ)", "δ ponderado por n", "IC",
                       "δ con tramos iguales", "IC", "Lectura"], rows))
    L.append("![Interno frente a externo](y2_dentro_tramos.png)\n")
    L += ["## Robustez rotulada (no cambia la lectura principal)\n",
          md_table(["Lectura", "Variante", "Lectura global", "Métricas", "Frente a la principal"],
                   [[r.lectura, r.variante, r["global"], n_es(r.difieren), r.frente_a_la_principal] for _, r in res["robust"].iterrows()]),
          "Para `loc` y `n_files` sin los `.d.ts` se resta `lines_dts` y `dts_files`, sin bajar de 0. La resta da "
          f"negativa en {n_es(res['dts_negative']['n_files'])} paquetes para `n_files` y en {n_es(res['dts_negative']['loc'])} "
          "para `loc` (JTMetrics no leyó todos los archivos que se contaron); ahí queda en 0. **Las métricas de "
          "acoplamiento no se pueden corregir** sin los JSON crudos.\n",
          "## (c) Agrupación por cuenta y por scope (L-K, L-S)\n"]
    L.append(md_table(["Agrupación", "Métrica", "Paquetes", "Grupos", "ICC", "Permutación: media / P99,9 / máx.", "Se agrupa"],
                      [[r["agrupacion"], METRIC_LABEL[r["metrica"]], n_es(r["N"]), n_es(r["k"]), d_es(r["icc"]),
                        f"{d_es(r.get('perm_media', np.nan))} / {d_es(r.get('perm_p999', np.nan))} / {d_es(r['perm_max'])}",
                        "sí" if r["se_agrupa"] else "no"] for _, r in icc.iterrows()]))
    L.append("Dato: cada cuenta pesando igual (2 paquetes por cuenta, 200 repeticiones): "
             + "; ".join(f"{METRIC_LABEL[m]} ICC {d_es(p['icc_media'])} (permutación: media {d_es(p['perm_media'])}, máx. {d_es(p['perm_max'])})"
                         for m, p in res["icc_pairs"].items()) + ".\n")
    L += ["## L-0: sin Fan-In y con código, dentro del tramo 1\n",
          "δ = P(sin Fan-In > grupo) − P(sin Fan-In < grupo). Las dos muestras exigen código: el grupo es \"sin Fan-In y "
          "con código\".\n"]
    L.append(md_table(["Variante", "Métrica", "Sin Fan-In / interno / externo", "δ frente al interno", "IC", "δ frente al externo", "IC", "Más cerca de"],
                      [[r["variante"], METRIC_LABEL.get(r["metrica"], r["metrica"]),
                        f"{n_es(r['n_sin_fanin'])} / {n_es(r['n_interno'])} / {n_es(r['n_externo'])}",
                        d_es(r["delta_interno"]), fmt_ci(r["ic_interno"]), d_es(r["delta_externo"]), fmt_ci(r["ic_externo"]),
                        r["mas_cerca"]] for _, r in l0.iterrows()]))
    L.append("![Sin Fan-In frente al tramo 1](y2_sin_fanin.png)\n")
    L += ["## (a) Descriptivos por grupo\n",
          "Los grupos con Fan-In > 0 se ponderan con N_h/n_h (los pesos de la compañera, con su salvedad: el sorteo deja "
          "uno por scope y por `dep_hash`); la muestra sin Fan-In va sin ponderar. Intervalo de la mediana por bootstrap "
          "por cuenta. Las métricas de estructura van con sus filtros.\n"]
    d = res["desc"]
    dec = {"loc": 0, "n_files": 0, "loc_sin_dts": 0, "n_files_sin_dts": 0, "coupled_files_pct": 1}
    L.append(md_table(["Grupo", "Métrica", "Paquetes", "Mediana (o %)", "IC", "Q1 a Q3", "Sin ponderar"],
                      [[r["grupo"], METRIC_LABEL.get(r["metrica"], r["metrica"]), n_es(r["paquetes"]),
                        p_es(r["mediana"]) if str(r["metrica"]).startswith("%") else d_es(r["mediana"], dec.get(r["metrica"], 3)),
                        (f"[{p_es(r['ic_mediana'][0])}; {p_es(r['ic_mediana'][1])}]" if str(r["metrica"]).startswith("%") and not np.isnan(r["ic_mediana"][0])
                         else fmt_ci(r["ic_mediana"], dec.get(r["metrica"], 3))),
                        "" if str(r["metrica"]).startswith("%") else
                        f"{d_es(r['q1'], dec.get(r['metrica'], 3))} a {d_es(r['q3'], dec.get(r['metrica'], 3))}",
                        p_es(r["mediana_sin_ponderar"]) if str(r["metrica"]).startswith("%") else d_es(r["mediana_sin_ponderar"], dec.get(r["metrica"], 3))]
                       for _, r in d.iterrows()]))
    L += ["## (f) Peso de los `.d.ts` por grupo de uso\n",
          md_table(["Grupo", "Paquetes", "% con .d.ts", "Parte de archivos (agregada)", "Parte de líneas (agregada)"],
                   [[r.grupo, n_es(r.paquetes), p_es(r.pct_con_dts), p_es(r.parte_archivos_agregada), p_es(r.parte_lineas_agregada)]
                    for r in res["dts"].itertuples()]),
          "## Dato: control de tamaño\n",
          "δ interno frente a externo dentro de cada tramo y tercil de `loc` (celdas con al menos 10 por grupo), combinado:\n",
          md_table(["Métrica", "Celdas evaluables", "δ ponderado por n", "δ con celdas iguales"],
                   [[METRIC_LABEL[r.metrica], n_es(r.celdas), d_es(r.delta_n), d_es(r.delta_igual)] for r in res["size"].itertuples()]),
          run.checks_md()]
    return "\n".join(L)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--etapa", required=True, choices=["y1", "congelar", "y2"])
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    if args.etapa == "congelar":
        print(f"Lecturas: {freeze_readings(root)} en {readings_path(root)}")
        return
    try:
        commit = subprocess.run(["git", "-C", str(args.entrada_companera), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
    if args.etapa == "y2":
        sha = verify_readings(root)
        out = root / OUT_SUB
        run = Run("sample_use_author_y2", __file__, out, {},
                  params={"etapa": "y2", "partner_dir": str(Path(args.entrada_companera).resolve()),
                          "partner_commit": commit, "seed": SEED, "n_boot": N_BOOT, "n_perm": N_PERM,
                          "min_group": MIN_GROUP, "readings_sha256": sha},
                  inputs={k: input_info(root / v) for k, v in PATHS.items()})
        run.check("Las lecturas fijadas no cambiaron (huella)", True, sha[:16])
        res = stage_y2(root, args.entrada_companera, run, lambda *k: np.random.default_rng([SEED, *k]))
        res["within_rows"].to_csv(out / "dentro_tramos.csv", index=False, encoding="utf-8")
        res["icc"].to_csv(out / "icc.csv", index=False, encoding="utf-8")
        res["l0_rows"].to_csv(out / "sin_fanin_tramo1.csv", index=False, encoding="utf-8")
        res["robust"].to_csv(out / "robustez.csv", index=False, encoding="utf-8")
        res["desc"].to_csv(out / "grupos.csv", index=False, encoding="utf-8")
        res["dts"].to_csv(out / "dts_grupos.csv", index=False, encoding="utf-8")
        res["size"].to_csv(out / "tamano.csv", index=False, encoding="utf-8")
        pk = pd.concat([res["pos"].assign(muestra=POSITIVE), res["zer"].assign(muestra=ZERO)], ignore_index=True)
        pk["cuenta_id"] = cluster_codes(pk["publisher"])
        pk[["name", "muestra", "tramo", "grupo", "familia", "tipo", "scope", "cuenta_id", "es_cuenta_a"]].to_parquet(
            out / "paquetes.parquet", index=False)
        draw_charts_y2(res, out)
        report = report_y2(res, run, sha, commit)
        import re
        names = set(pk["publisher"].dropna())
        leaked = [n for n in names if len(n) > 3 and re.search(r"(?<![\w@./-])" + re.escape(n) + r"(?![\w./-])", report)]
        run.check("El reporte no contiene nombres de cuentas", not leaked, f"{len(leaked)} encontrados")
        atomic_write_text(out / "reporte.md", report_y2(res, run, sha, commit))
        finish(run)
        return
    out = root / OUT_SUB / "y1_diagnostico"
    out.mkdir(parents=True, exist_ok=True)
    run = Run("sample_use_author_y1", __file__, out, {},
              params={"etapa": "y1", "partner_dir": str(Path(args.entrada_companera).resolve()), "partner_commit": commit,
                      "default_share": DEFAULT_SHARE},
              inputs={k: input_info(root / v) for k, v in PATHS.items()})
    res = stage_y1(root, args.entrada_companera, run)
    res["comp"].to_csv(out / "composicion.csv", index=False, encoding="utf-8")
    res["single"].to_csv(out / "un_archivo.csv", index=False, encoding="utf-8")
    res["dist"][res["dist"]["metrica"] == "instability_mean"].to_csv(out / "inestabilidad.csv", index=False, encoding="utf-8")
    res["dist"][res["dist"]["metrica"] == "centrality_median"].to_csv(out / "centralidad.csv", index=False, encoding="utf-8")
    res["dts"].to_csv(out / "dts.csv", index=False, encoding="utf-8")
    res["attempts"].to_csv(out / "intentos.csv", index=False, encoding="utf-8")
    res["discarded"].to_csv(out / "descartados.csv", index=False, encoding="utf-8")
    atomic_write_text(out / "diagnostico.md", report_y1(res, run, commit))
    finish(run)


if __name__ == "__main__":
    main()
