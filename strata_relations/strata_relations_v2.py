#!/usr/bin/env python3
"""
strata_relations_v2.py -- relations per Fan-In stratum with the partner's final version (commit 8d2c652;
plan AA.5, step 4a). Exploratory.

strata_relations.py (v1, run against her commit 3e35e2c) is imported and not modified. What changes:
  population    population_with_families.parquet with fan_in_external > 0 (her 07: 402.326 packages), with
                the profile columns of the same file. data/fanin_population/ is not read;
  cuts          "6 tramos, con pico" of her new strata.csv, never recomputed;
  reproduction  her three CSVs of the 10 (within_strata_spearman, between_strata and descriptives), now
                computed with fan_in_external;
  columns       base  fan_in_external (hers);
                (a)   external in A = f - misma_familia of x3 with families (0 if absent): the dependents in
                      A outside the package's family. Those with 0 leave;
                (b)   (a) without the "interno" packages: all their dependents in A outside their family are
                      of their own account (solo_familia_o_autor = True, which with external in A >= 1 means
                      otros = 0 and no_se_sabe = 0);
                (c)   (b) without the packages marked by farms v1 (direct or propagated).
                The same in G3, P2 and G1; each population x column has its own generator
                (seed 20261123, [seed, population, column]);
  sample        muestra_alineacion.csv: her stratum, the stratum with external in A and the use group
                (externo: otros >= 1; interno; no_se_sabe: otros = 0 and no_se_sabe >= 1; externo_A_0),
                read by sample_use_author_v2.py.
The readings are v1's (fixed before its first run), with the new cuts.

Input : <partner>/data/strata_definition/{strata.csv,run_metadata.json},
        <partner>/data/strata_population_profile/{within_strata_spearman,between_strata,descriptives}.csv,
        <partner>/data/sample_jtmetrics/{sample,attempts}.csv,
        data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/fanin_explain/fanin_mismo_autor.parquet,
        data/exploration/fanin_explain/x3_familias/fanin_familia_autor.parquet,
        data/exploration/farms/02_signals/signals.parquet,
        data/strata_external_a/{poblacion.csv,muestra_paquetes.csv} (AA.4, cross-check)
Output: data/strata_relations_v2/ (reporte.md, CSVs, PNGs, run_metadata.json)

    python strata_relations/strata_relations_v2.py --entrada-companera ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "farms"))
import external_a_sensitivity as EA  # noqa: E402
import strata_relations as SR  # noqa: E402   v1, imported and not modified
from common import Run, atomic_write_text, d_es, finish, input_info, md_table, n_es, p_es  # noqa: E402

OUT_SUB = Path("data") / "strata_relations_v2"
PARTNER_COMMIT = "8d2c652"
FAN_IN = "fan_in_external"
EXT_A = "externo_A"
PATHS = {"population": Path("data") / "07_inclusion_packages" / "population_with_families.parquet",
         "x3": Path("data") / "exploration" / "fanin_explain" / "fanin_mismo_autor.parquet",
         "x3_familias": SR.X3F,
         "signals": Path("data") / "exploration" / "farms" / "02_signals" / "signals.parquet",
         "aa4_population": EA.OUT_SUB / "poblacion.csv",
         "aa4_sample": EA.OUT_SUB / "muestra_paquetes.csv"}
POP_COLS = ["name", "scope_size", "created_date", "created_year", "fan_in", FAN_IN, "fan_out", "fan_in_dev",
            "fan_out_dev", "n_versions", "n_maintainers", "n_keywords", "has_github", "deprecated", "n_peer", "n_opt"]
V1_CUTS = "1, 4, 13, 50, 164 y 454"
KEYS = ("base", "a", "b", "c")
COL_LABEL = {"base": "base (la suya: Fan-In externo)", "a": "(a) Fan-In externo contado solo en A",
             "b": "(b) sin los internos", "c": "(c) sin los marcados por v1"}
GROUPS = ("externo", "interno", "no_se_sabe", "externo_A_0")
GROUP_LABEL = {"externo": "Externo", "interno": "Interno", "no_se_sabe": "No se sabe",
               "externo_A_0": "Externo en A = 0 (dato)"}
DESC_TOL = 1e-12

CHANGES_MD = """\
## Qué cambia respecto de la versión anterior

| | Versión anterior (`data/strata_relations/`, con su 3e35e2c) | Esta versión (con su 8d2c652) |
|---|---|---|
| Población | G1 con Fan-In del registro > 0 (680.373), de `fanin_population.parquet` | `fan_in_external` > 0 (402.326), de `population_with_families.parquet` |
| Cortes | 1, 4, 13, 50, 164 y 454 | {cuts} |
| Reproducción | `within_strata_spearman.csv` y `between_strata.csv` | Los mismos, más `descriptives.csv` |
| (a) | Fan-In limpio (dependientes en A, con la familia) | Fan-In externo contado solo en A: `f − misma_familia` de x3 con familias |
| (b) | Sin los usados solo por su autor (G3) o por su familia o su autor (P2, G1) | Sin los **internos**: fuera de su familia, solo los usa su propia cuenta |
| (c) | Sin los marcados por v1, sobre (b) | Igual |
| Generador | Uno compartido en G3 (y la fila de dato de P2 y G1) | Uno por población y columna, de la misma semilla |

**"Interno" y "externo".** Como su Fan-In ya no cuenta el uso por la familia, la agrupación se mide con los
dependientes de A que están fuera de la familia del paquete: **interno** si todos son de su propia cuenta
(`solo_familia_o_autor` = sí con externo en A ≥ 1, o sea `otros` = 0 y `no_se_sabe` = 0); **externo** si al menos uno
es de otra cuenta (`otros` ≥ 1); **no se sabe** si ninguno es de otra cuenta observada pero alguno no tiene cuenta
observable; y **externo en A = 0** si ningún paquete de A fuera de su familia lo usa (dato). En la versión anterior,
"interno" incluía el uso por la familia.
"""


# ── pure functions (tested on hand-made data) ───────────────────────────
def cuts_text(edges):
    return ", ".join(str(e) for e in edges[:-1]) + f" y {edges[-1]}"


def reading_v2(edges):
    """v1's readings, word for word, with the new cuts."""
    if SR.READING.count(V1_CUTS) != 1:
        raise RuntimeError("v1's READING no longer holds the old cuts exactly once")
    return SR.READING.replace(V1_CUTS, cuts_text(edges))


def use_group(ext_a, solo):
    """externo_A_0 when no package of A outside its family uses it; otherwise interno (only its own account),
    externo (another account) or no_se_sabe (no other account seen, some account not observable)."""
    if ext_a is None or pd.isna(ext_a) or ext_a < 1:
        return "externo_A_0"
    if solo is None or pd.isna(solo):
        return "no_se_sabe"
    return "interno" if bool(solo) else "externo"


def describe_like_hers(df, edges):
    """describe() of her 10_strata_population_profile.py (8d2c652), written again from her code."""
    g = df.assign(tramo=SR.assign(df[FAN_IN].to_numpy(), edges))
    groups = [(str(j), g[g["tramo"] == j]) for j in range(1, len(edges) + 1)] + [("Total", g)]
    rows = []
    for v in [FAN_IN] + SR.HER_NUMERIC:
        for st, m in groups:
            x = m[v].dropna()
            rows.append({"variable": v, "tramo": st, "n": len(x), "media": x.mean(), "q1": x.quantile(0.25),
                         "mediana": x.median(), "q3": x.quantile(0.75), "max": x.max()})
    for v in SR.HER_BINARY:
        for st, m in groups:
            rows.append({"variable": v, "tramo": st, "n": len(m), "pct_si": 100 * m[v].mean()})
    return pd.DataFrame(rows)


def compare_descriptives(mine, hers):
    """Same rows (variable x stratum), same n, same empty cells, and per variable the largest difference
    |mine - hers| / max(|hers|, 1) over media, q1, mediana, q3, max and pct_si."""
    a = mine.assign(tramo=mine["tramo"].astype(str)).set_index(["variable", "tramo"])
    b = hers.assign(tramo=hers["tramo"].astype(str)).set_index(["variable", "tramo"])
    out = {"same_rows": set(a.index) == set(b.index) and len(a) == len(b), "same_n": False, "same_empty": False,
           "by_variable": {}}
    if not out["same_rows"]:
        return out
    b = b.loc[a.index]
    out["same_n"] = bool((a["n"].to_numpy() == b["n"].to_numpy()).all())
    empty_ok = True
    for v in a.index.get_level_values(0).unique():
        av, bv = a.xs(v, level="variable"), b.xs(v, level="variable")
        worst = 0.0
        for c in ("media", "q1", "mediana", "q3", "max", "pct_si"):
            x, y = av[c].to_numpy(float), bv[c].to_numpy(float)
            empty_ok &= bool((np.isnan(x) == np.isnan(y)).all())
            m = ~np.isnan(x) & ~np.isnan(y)
            if m.any():
                worst = max(worst, float(np.max(np.abs(x[m] - y[m]) / np.maximum(np.abs(y[m]), 1))))
        out["by_variable"][v] = worst
    out["same_empty"] = empty_ok
    return out


def columns_for(df, pop):
    """(key, mask, Fan-In column, previous column) of one population, in the order they are computed."""
    fam = (df["scope_size"] >= 2).to_numpy()
    popm = {"G3": ~fam, "P2": fam, "G1": np.ones(len(df), dtype=bool)}[pop]
    base = popm & (df[FAN_IN] > 0).to_numpy()
    a = popm & (df[EXT_A] >= 1).to_numpy()
    b = a & ~df["interno"].to_numpy(dtype=bool)
    c = b & ~df["marcado"].to_numpy(dtype=bool)
    return [("base", base, FAN_IN, None), ("a", a, EXT_A, "base"), ("b", b, EXT_A, "a"), ("c", c, EXT_A, "b")]


def changes_by_stratum(t0, t1, k):
    """Per stratum of t0: how many leave (t1 = 0) and how many move down (0 < t1 < t0)."""
    t0, t1 = np.asarray(t0), np.asarray(t1)
    return ([int(((t0 == j) & (t1 == 0)).sum()) for j in range(1, k + 1)],
            [int(((t0 == j) & (t1 > 0) & (t1 < t0)).sum()) for j in range(1, k + 1)])


# ── data ────────────────────────────────────────────────────────────────
def load_ours(root):
    r = Path(root)
    pw = pd.read_parquet(r / PATHS["population"], columns=POP_COLS)
    pw = pw[pw[FAN_IN] > 0].reset_index(drop=True)
    x3f = pd.read_parquet(r / PATHS["x3_familias"],
                          columns=["name", "f", "misma_familia", "otros", "no_se_sabe", "solo_familia_o_autor"])
    x3 = pd.read_parquet(r / PATHS["x3"], columns=["name", "solo_mismo_autor"])
    sig = pd.read_parquet(r / PATHS["signals"],
                          columns=["name", "mark_direct", "mark_propagated"] + [f"over_pair_{s}" for s in SR.SIGNALS])
    df = (pw.merge(x3, on="name", how="left", validate="one_to_one")
            .merge(sig, on="name", how="left", validate="one_to_one")
            .merge(x3f[["name", "otros", "no_se_sabe", "solo_familia_o_autor"]], on="name", how="left",
                   validate="one_to_one"))
    df["en_x3"] = df["name"].isin(set(x3["name"]))
    df[EXT_A] = EA.external_in_a(df["name"], x3f)
    df["age_years"] = (SR.SNAPSHOT_DATE - pd.to_datetime(df["created_date"])).dt.days / 365.25
    for col in ("has_github", "deprecated"):
        df[col] = df[col].fillna(False).astype(bool).astype(np.int8)
    df["familia"] = (df["scope_size"] >= 2).astype(np.int8)
    df["solo"] = df["solo_mismo_autor"].astype("boolean")
    df["solo_fam"] = df["solo_familia_o_autor"].astype("boolean")
    df["grupo"] = [use_group(e, s) for e, s in zip(df[EXT_A], df["solo_fam"])]
    df["interno"] = (df["grupo"] == "interno").to_numpy()
    for c in ["mark_direct", "mark_propagated"] + [f"over_pair_{s}" for s in SR.SIGNALS]:
        df[c] = df[c].fillna(False).astype(bool)
    df["marcado"] = df["mark_direct"] | df["mark_propagated"]
    return df, x3f, len(pw)


def sample_alignment(sample, df, edges):
    s = sample[["tramo", "order", "name", "fan_in", FAN_IN, "familia"]].copy()
    info = df[["name", FAN_IN, EXT_A, "otros", "no_se_sabe", "solo_fam", "grupo", "marcado", "created_year",
               "scope_size"]].rename(columns={FAN_IN: FAN_IN + "_pob"})
    s = s.merge(info, on="name", how="left", validate="one_to_one")
    ext = s[EXT_A].fillna(0).to_numpy()
    s["tramo_externo_A"] = np.where(ext >= 1, SR.assign(ext, edges), 0)
    motivo = []
    for r in s.itertuples():
        if r.tramo_externo_A == 0:
            motivo.append("(a) externo en A 0")
        elif r.tramo_externo_A < r.tramo:
            motivo.append(f"(a) baja al tramo {r.tramo_externo_A}")
        elif r.tramo_externo_A > r.tramo:
            motivo.append(f"(a) sube al tramo {r.tramo_externo_A}")
        elif r.grupo == "interno":
            motivo.append("(b) interno")
        elif SR.is_true(r.marcado):
            motivo.append("(c) marcado por v1")
        else:
            motivo.append("")
    s["motivo"] = motivo
    return s


# ── main ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--n-boot", type=int, default=SR.N_BOOT)
    parser.add_argument("--commit-esperado", default=PARTNER_COMMIT,
                        help="commit her checkout must be at ('-' skips the check, for hand-made data)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    p = Path(args.entrada_companera)
    partner = SR.load_partner(p)
    edges, labels = partner["edges"], partner["labels"]
    k = len(edges)
    strata = pd.read_csv(p / "data" / "strata_definition" / "strata.csv", encoding="utf-8")
    strata = strata[strata["configuracion"] == SR.STRATA_CONFIG].sort_values("tramo")
    her_desc = pd.read_csv(p / "data" / "strata_population_profile" / "descriptives.csv", encoding="utf-8")
    run = Run("strata_relations_v2", __file__, out, {},
              params={"strata_config": SR.STRATA_CONFIG, "edges": edges, "seed": SR.SEED, "n_boot": args.n_boot,
                      "generators": "numpy default_rng([seed, population index, column index])",
                      "partner_dir": str(p.resolve()), "partner_commit": partner["commit"],
                      "expected_commit": args.commit_esperado, "partner_sample_dir": partner["sample_dir"]},
              inputs={k_: input_info(root / v) for k_, v in PATHS.items() if (root / v).exists()})
    if args.commit_esperado != "-":
        run.check("Lo de tu compañera se lee en el commit esperado",
                  (partner["commit"] or "").startswith(args.commit_esperado),
                  f"{(partner['commit'] or '?')[:7]} (esperado {args.commit_esperado})")
    run.check("Los cortes de strata.csv coinciden con su run_metadata.json", edges == partner["meta_edges"],
              ", ".join(map(str, edges)))
    reading = reading_v2(edges)

    df, x3f, n_pw = load_ours(root)
    run.check("Las uniones con x3, x3 con familias y las señales no duplican filas", len(df) == n_pw,
              f"{n_es(len(df))} filas")
    per_t = np.bincount(SR.assign(df[FAN_IN].to_numpy(), edges), minlength=k + 1)[1:]
    run.check("Su población (fan_in_external > 0 en population_with_families): por tramo, los n de strata.csv",
              [int(x) for x in per_t] == [int(x) for x in strata["n"]],
              f"{n_es(len(df))} paquetes: " + ", ".join(n_es(x) for x in per_t))

    # reproduction of her three CSVs of the 10
    rep, worst_w, worst_b, worst_h, n_rep = SR.reproduce(df.assign(fan_in=df[FAN_IN]), edges,
                                                         partner["within"], partner["between"])
    dres = compare_descriptives(describe_like_hers(df, edges), her_desc)
    worst_d = max(dres["by_variable"].values()) if dres["by_variable"] else np.inf
    rep = pd.concat([rep, pd.DataFrame([{"archivo": "descriptives.csv", "variable": v, "max_dif": d}
                                        for v, d in dres["by_variable"].items()])], ignore_index=True)
    rep.to_csv(out / "reproduccion.csv", index=False, encoding="utf-8")
    run.check("Reproduce within_strata_spearman.csv (fan_in_external)", worst_w <= 1e-12,
              f"diferencia máxima {worst_w:.1e}; {n_es(n_rep)} paquetes")
    run.check("Reproduce between_strata.csv (H, épsilon², V y ρ con tramo)", worst_b <= 1e-9,
              f"diferencia máxima {worst_b:.1e}")
    run.check("El H por tabla de este análisis es igual al de scipy en sus datos", worst_h <= 1e-9,
              f"diferencia relativa máxima {worst_h:.1e}")
    run.check("Reproduce descriptives.csv (mismas filas, mismos n y celdas vacías, valores)",
              dres["same_rows"] and dres["same_n"] and dres["same_empty"] and worst_d <= DESC_TOL,
              f"filas {'iguales' if dres['same_rows'] else 'distintas'}; n {'iguales' if dres['same_n'] else 'distintos'}; "
              f"diferencia relativa máxima {worst_d:.1e}")

    # x3 with families: every package with external in A >= 1 is in her population; in P1 it agrees with x3
    x3f_ext = (x3f["f"] - x3f["misma_familia"]).to_numpy()
    outside = int(((x3f_ext >= 1) & ~x3f["name"].isin(set(df["name"])).to_numpy()).sum())
    run.check("x3 con familias: todo paquete con externo en A ≥ 1 está en su población (fan_in_external > 0)",
              outside == 0, f"{n_es(outside)} fuera")
    p1a = ((df["scope_size"] < 2) & (df[EXT_A] >= 1)).to_numpy()
    s_x3 = df.loc[p1a, "solo"].astype(object).where(df.loc[p1a, "solo"].notna(), "NA")
    s_x3f = df.loc[p1a, "solo_fam"].astype(object).where(df.loc[p1a, "solo_fam"].notna(), "NA")
    run.check("En P1 con externo en A ≥ 1: está en x3, y solo_familia_o_autor = solo_mismo_autor (vacíos incluidos)",
              bool(df.loc[p1a, "en_x3"].all()) and bool((s_x3 == s_x3f).all()), f"{n_es(int(p1a.sum()))} paquetes")
    n_above = int((df[EXT_A] > df[FAN_IN]).sum())

    # analysis per population x column, each with its own generator
    results, specs = {}, {}
    for ip, (pop, _) in enumerate(SR.POPS):
        for ic, (key, mask, fcol, prev_key) in enumerate(columns_for(df, pop)):
            gen = np.random.default_rng([SR.SEED, ip, ic])
            results[(pop, key)] = SR.analyze(df, mask, fcol, edges, gen, args.n_boot, solo_col="interno")
            specs[(pop, key)] = (mask, fcol, prev_key)
    for (pop, key), (mask, _, prev_key) in specs.items():
        if prev_key is not None:
            run.check(f"{pop}: la columna {key} está contenida en la {prev_key}",
                      not bool((mask & ~specs[(pop, prev_key)][0]).any()))
    align_rows, matrix_rows = [], []
    for (pop, key), res in results.items():
        mask, fcol, prev_key = specs[(pop, key)]
        row = {"poblacion": pop, "columna": key, "paquetes": res["n"]}
        if prev_key is not None:
            pmask, pfcol, _ = specs[(pop, prev_key)]
            prev_t = pd.Series(SR.assign(df.loc[pmask, pfcol].to_numpy(), edges), index=df.index[pmask])
            new_t = pd.Series(SR.assign(df.loc[mask, fcol].to_numpy(), edges), index=df.index[mask])
            row["salen"] = int((pmask & ~mask).sum())
            row["entran"] = int((mask & ~pmask).sum())
            common = df.index[pmask & mask]
            row["cambian_de_tramo"] = int((prev_t.loc[common] != new_t.loc[common]).sum())
            row["suben"] = int((new_t.loc[common] > prev_t.loc[common]).sum())
            ct = pd.crosstab(prev_t.reindex(df.index[pmask]), new_t.reindex(df.index[pmask]).fillna(0).astype(int))
            for i in ct.index:
                for j in ct.columns:
                    if ct.loc[i, j]:
                        matrix_rows.append({"poblacion": pop, "de": prev_key, "a": key, "tramo_antes": int(i),
                                            "tramo_despues": int(j), "paquetes": int(ct.loc[i, j])})
        align_rows.append(row)
    align = pd.DataFrame(align_rows)
    align.to_csv(out / "alineacion.csv", index=False, encoding="utf-8")
    pd.DataFrame(matrix_rows).to_csv(out / "alineacion_matriz.csv", index=False, encoding="utf-8")
    size = {(r["poblacion"], r["columna"]): int(r["paquetes"]) for _, r in align.iterrows()}
    ok_align = all(size[(r["poblacion"], specs[(r["poblacion"], r["columna"])][2])] - int(r["salen"]) +
                   int(r["entran"]) == int(r["paquetes"])
                   for _, r in align.iterrows() if specs[(r["poblacion"], r["columna"])][2] is not None)
    run.check("Alineación: cada columna = la anterior − las que salen + las que entran", ok_align)
    n_up = int(align["suben"].fillna(0).sum())
    run.check("Ningún paquete sube de tramo en ninguna columna", n_up == 0, f"{n_up} suben")

    # cross-check with AA.4 (external_a_sensitivity.py): G1 base -> (a), per stratum
    t0 = SR.assign(df[FAN_IN].to_numpy(), edges)
    ext = df[EXT_A].to_numpy()
    t1 = np.where(ext >= 1, SR.assign(ext, edges), 0)
    leave, down = changes_by_stratum(t0, t1, k)
    aa4p = root / PATHS["aa4_population"]
    if aa4p.exists():
        t4 = pd.read_csv(aa4p, dtype={"tramo": str}).set_index("tramo").loc[[str(j) for j in range(1, k + 1)]]
        run.check("G1, base → (a): por tramo, los que salen y los que bajan son los de la sensibilidad AA.4",
                  leave == [int(x) for x in t4["externo_A_0"]] and down == [int(x) for x in t4["bajan"]],
                  f"salen {n_es(sum(leave))}, bajan {n_es(sum(down))}")
    else:
        run.check("G1, base → (a): por tramo, los que salen y los que bajan son los de la sensibilidad AA.4", False,
                  f"falta {PATHS['aa4_population'].as_posix()}: correr antes external_a_sensitivity.py")

    # tables
    def stack(part):
        frames = []
        for (pop, key), res in results.items():
            f = res[part].copy()
            f.insert(0, "columna", key)
            f.insert(0, "poblacion", pop)
            frames.append(f)
        return pd.concat(frames, ignore_index=True)
    comp, desc, betw, with_, ld = (stack(x) for x in ("composition", "descriptives", "between", "within", "ld"))
    comp = comp.rename(columns={"pct_solo_autor": "pct_interno"})
    comp.to_csv(out / "composicion.csv", index=False, encoding="utf-8")
    desc.to_csv(out / "descriptivos.csv", index=False, encoding="utf-8")
    betw.to_csv(out / "entre_tramos.csv", index=False, encoding="utf-8")
    with_.to_csv(out / "dentro_de_tramos.csv", index=False, encoding="utf-8")
    ld.to_csv(out / "lecturas_dentro.csv", index=False, encoding="utf-8")

    # L-A: does a column change any reading?
    la_rows = []
    for pop, key in results:
        prev_key = specs[(pop, key)][2]
        if prev_key is None:
            continue
        r0, r1 = SR.readings_of(results[(pop, prev_key)]), SR.readings_of(results[(pop, key)])
        changed = [(kk, r0[kk], r1[kk]) for kk in r0 if r0[kk] != r1.get(kk)]
        b0 = results[(pop, prev_key)]["between"].set_index("variable")
        b1 = results[(pop, key)]["between"].set_index("variable")
        outside_ci = int(sum(not (b0.loc[v, "eps2_ic_bajo"] <= b1.loc[v, "eps2"] <= b0.loc[v, "eps2_ic_alto"])
                             for v in b0.index))
        la_rows.append({"poblacion": pop, "de": prev_key, "a": key, "importa": bool(changed),
                        "lecturas_que_cambian": len(changed),
                        "detalle": "; ".join(f"{kk[0]} {SR.LABEL.get(kk[1], kk[1])}{' ' + kk[2] if kk[2] else ''}: "
                                             f"{a} → {b}" for kk, a, b in changed),
                        "eps2_fuera_del_intervalo_anterior": outside_ci})
    la = pd.DataFrame(la_rows)
    la.to_csv(out / "lectura_alineacion.csv", index=False, encoding="utf-8")

    # her sample
    sample, recovered = SR.recover_names(partner["sample"], partner["attempts"])
    if "in_sample" in sample.columns:
        sample = sample[pd.to_numeric(sample["in_sample"]) == 1]
    sample = sample.reset_index(drop=True)
    for c in ("tramo", "order", "fan_in", FAN_IN, "familia"):
        sample[c] = pd.to_numeric(sample[c]).astype(np.int64)
    run.check("Muestra: todos los paquetes tienen nombre (los vacíos se recuperan de attempts.csv)",
              bool((sample["name"] != "").all()), f"{n_es(len(sample))} paquetes; {recovered} recuperados")
    sa = sample_alignment(sample, df, edges)
    in_pop = sa[FAN_IN + "_pob"].notna()
    run.check("Muestra: todos sus paquetes están en su población", bool(in_pop.all()), f"{n_es(int(in_pop.sum()))}")
    run.check("Muestra: su fan_in_external es el de population_with_families, y su tramo el que dan sus cortes",
              bool((sa[FAN_IN] == sa[FAN_IN + "_pob"]).all() and
                   (sa["tramo"] == SR.assign(sa[FAN_IN].to_numpy(), edges)).all()))
    run.check("Muestra: su columna familia es scope_size ≥ 2",
              bool((sa["familia"] == (sa["scope_size"] >= 2).astype(int)).all()))
    aa4s = root / PATHS["aa4_sample"]
    if aa4s.exists():
        m4 = pd.read_csv(aa4s, keep_default_na=False, dtype={"name": str}).set_index("name")
        same = sa["name"].isin(m4.index).all() and len(m4) == len(sa) and \
            bool((sa.set_index("name")[[EXT_A, "tramo_externo_A"]] ==
                  m4.loc[sa["name"], ["externo_A", "tramo_externo_A"]]).all().all())
        run.check("Muestra: externo en A y su tramo, paquete por paquete, iguales a la sensibilidad AA.4", same,
                  f"{n_es(len(sa))} paquetes")
    else:
        run.check("Muestra: externo en A y su tramo, paquete por paquete, iguales a la sensibilidad AA.4", False,
                  f"falta {PATHS['aa4_sample'].as_posix()}: correr antes external_a_sensitivity.py")
    sa.to_csv(out / "muestra_alineacion.csv", index=False, encoding="utf-8")
    groups = (pd.crosstab(sa["tramo"], sa["grupo"]).reindex(index=range(1, k + 1), columns=list(GROUPS),
                                                             fill_value=0))
    run.check("Muestra: los grupos suman la muestra en cada tramo",
              bool((groups.sum(axis=1).to_numpy() == sa.groupby("tramo").size().reindex(range(1, k + 1)).to_numpy())
                   .all()))
    groups.reset_index().to_csv(out / "muestra_grupos.csv", index=False, encoding="utf-8")

    SR.COL_LABEL = COL_LABEL           # the v1 charts read their labels from this module variable
    figs = SR.draw_charts(out, results, labels)
    run.check("Los gráficos existen", all((out / f).exists() for f in figs), ", ".join(figs))

    # ── report ─────────────────────────────────────────────────────────
    def ci(a, b, d=3):
        return f"[{d_es(a, d)}; {d_es(b, d)}]"
    commit = (partner["commit"] or "?")[:7]
    L = ["# Relaciones por tramo de Fan-In, v2 (exploratorio)\n",
         f"**Exploratorio: relaciones por tramo con la versión final de tu compañera (commit {commit}): su población "
         f"(`fan_in_external` > 0, sacada de `population_with_families.parquet`) y sus cortes de `strata.csv` "
         f"({SR.STRATA_CONFIG}), fijos.** Lo de ella se leyó de `{p.name}` sin modificarlo ni correr sus scripts. No se "
         "lee `data/fanin_population/`, y la versión anterior (`data/strata_relations/`) no se toca.\n",
         "Las lecturas de abajo son las de la versión anterior, fijadas antes de su primera corrida; solo cambian los "
         "cortes.\n",
         reading,
         CHANGES_MD.format(cuts=cuts_text(edges)),
         "## 1. Reproducción de sus tablas\n",
         f"Con su población ({n_es(n_rep)} paquetes), sus cortes y sus variables: `within_strata_spearman.csv` con "
         f"diferencia máxima {worst_w:.1e}; `between_strata.csv` con {worst_b:.1e}; `descriptives.csv` con "
         f"{worst_d:.1e} relativa (mismas filas, mismos n y mismas celdas vacías). El H calculado por tabla (el que usa "
         f"el bootstrap) difiere del de scipy en {worst_h:.1e} relativo.\n"]
    al_md = [[r["poblacion"], COL_LABEL[r["columna"]], n_es(r["paquetes"]),
              n_es(r["salen"]) if pd.notna(r.get("salen")) else "—",
              n_es(r["cambian_de_tramo"]) if pd.notna(r.get("cambian_de_tramo")) else "—"] for _, r in align.iterrows()]
    L += ["## 2. Alineación\n",
          md_table(["Población", "Columna", "Paquetes", "Salen respecto de la anterior", "Cambian de tramo"], al_md),
          f"Ningún paquete sube de tramo. En {n_es(n_above)} paquete(s) el externo en A supera a `fan_in_external` "
          "sin cambiar de tramo (ver `data/strata_external_a/revision_05/reporte.md`). La matriz tramo × tramo está "
          "en `alineacion_matriz.csv`.\n"]
    la_md = [[r["poblacion"], f"{r['de']} → {r['a']}", "**sí**" if r["importa"] else "no",
              n_es(r["lecturas_que_cambian"]), n_es(r["eps2_fuera_del_intervalo_anterior"])] for _, r in la.iterrows()]
    L += ["**L-A: ¿la columna cambia alguna lectura?**\n",
          md_table(["Población", "Paso", "Importa", "Lecturas que cambian", "Variables con épsilon² fuera del "
                    "intervalo anterior (dato)"], la_md),
          "El detalle de qué lectura cambia está en `lectura_alineacion.csv` y al final de este reporte.\n"]
    by_t = sa.groupby("tramo").agg(
        muestra=("name", "size"), familia=("familia", "sum"),
        cero=("motivo", lambda m: int((m == "(a) externo en A 0").sum())),
        bajan=("motivo", lambda m: int(m.str.startswith("(a) baja").sum())),
        internos=("motivo", lambda m: int((m == "(b) interno").sum())),
        marcados=("motivo", lambda m: int((m == "(c) marcado por v1").sum())))
    cnt = sa["motivo"].replace("", "sigue en su tramo").value_counts()
    L += ["## 3. Su muestra de JTMetrics con cada columna\n",
          md_table(["Tramo", "Muestra", "Familia", "Externo en A = 0, con (a)", "Bajan de tramo, con (a)",
                    "Salen con (b), internos", "Salen con (c), marcados"],
                   [[labels[int(t) - 1], n_es(r["muestra"]), n_es(r["familia"]), n_es(r["cero"]), n_es(r["bajan"]),
                     n_es(r["internos"]), n_es(r["marcados"])] for t, r in by_t.iterrows()]),
          "Cada paquete cuenta en la primera columna que lo saca. Totales: " +
          "; ".join(f"{kk}: {n_es(v)}" for kk, v in cnt.items()) + ".\n",
          "**Grupos de uso por tramo** (todos los paquetes de su muestra, en su tramo; los lee "
          "`sample_use_author_v2.py`):\n",
          md_table(["Tramo"] + [GROUP_LABEL[g] for g in GROUPS],
                   [[labels[int(t) - 1]] + [n_es(groups.loc[t, g]) for g in GROUPS] for t in groups.index] +
                   [["**Total**"] + [f"**{n_es(int(groups[g].sum()))}**" for g in GROUPS]]),
          "La lista completa, con el grupo y el motivo, está en `muestra_alineacion.csv`.\n"]
    comp_md = []
    for key in KEYS:
        for _, r in results[("G3", key)]["composition"].iterrows():
            comp_md.append([COL_LABEL[key], labels[int(r["tramo"]) - 1], n_es(r["paquetes"]), p_es(r["pct_solo_autor"]),
                            p_es(r["pct_marca_directa"]), p_es(r["pct_marca_propagada"]),
                            " / ".join(p_es(r[f"pct_{s}_sobre_p99"]) for s in SR.SIGNALS), p_es(r["pct_2024"])])
    fam_md = []
    for pop in ("P2", "G1"):
        ca = results[(pop, "a")]["composition"].set_index("tramo")
        cb = results[(pop, "b")]["composition"].set_index("tramo")
        for j in ca.index:
            fam_md.append([pop, labels[int(j) - 1], n_es(ca.loc[j, "paquetes"]), p_es(ca.loc[j, "pct_solo_autor"]),
                           n_es(cb.loc[j, "paquetes"]),
                           p_es(cb.loc[j, "pct_marca_directa"] + cb.loc[j, "pct_marca_propagada"]),
                           p_es(cb.loc[j, "pct_2024"])])
    L += ["## 4. Composición de los tramos (G3)\n",
          md_table(["Columna", "Tramo", "Paquetes", "Internos", "Marca directa", "Marca propagada",
                    "S1 / S2 / S3 / S4 / S5 sobre P99", "Creados en 2024"], comp_md),
          "**P2 y G1: cuántos internos tiene cada tramo.** Con el tramo de la columna (a); los paquetes que quedan con "
          "(b), con su tramo de (b):\n",
          md_table(["Población", "Tramo", "Paquetes en (a)", "Internos", "Quedan en (b)", "Marcados por v1, en (b)",
                    "Creados en 2024, en (b)"], fam_md),
          "El resto de la composición de P2 y G1 está en `composicion.csv` (la columna `pct_interno`).\n"]
    bt_md = []
    for key in KEYS:
        for _, r in results[("G3", key)]["between"].iterrows():
            bt_md.append([COL_LABEL[key], r["etiqueta"],
                          f"{d_es(r['eps2'] * 100, 2)} {ci(r['eps2_ic_bajo'] * 100, r['eps2_ic_alto'] * 100, 2)}",
                          f"{d_es(r['rho_tramo'])} {ci(r['rho_tramo_ic_bajo'], r['rho_tramo_ic_alto'])}",
                          r["LB_n_versions"], r["LB_fan_in_dev"], r["lectura_LC"],
                          "sí" if r["medianas_monotonas"] else "no"])
    L += ["## 5. Entre tramos (G3)\n",
          "![épsilon² entre tramos](epsilon2_entre_tramos.png)\n",
          "![Cajas por tramo](cajas_por_tramo.png)\n",
          md_table(["Columna", "Variable", "épsilon² × 100 [IC 95%]", "ρ con el tramo [IC 95%]", "L-B frente a Versiones",
                    "L-B frente a Dep. de desarrollo", "L-C", "Medianas monótonas"], bt_md)]
    w_md, ref_ratio = [], {}
    for key in KEYS:
        x = results[("G3", key)]["ld"]
        for _, r in x.iterrows():
            w_md.append([COL_LABEL[key], r["eje"], r["etiqueta"],
                         f"{d_es(r['rho_poblacion'])} {ci(r['rho_poblacion_ic_bajo'], r['rho_poblacion_ic_alto'])}",
                         f"{d_es(r['rho_combinado_n'])} {ci(r['rho_combinado_n_ic_bajo'], r['rho_combinado_n_ic_alto'])}",
                         f"{d_es(r['rho_combinado_igual'])} "
                         f"{ci(r['rho_combinado_igual_ic_bajo'], r['rho_combinado_igual_ic_alto'])}", r["LD"]])
        y = x[(x["variable"] == "fan_in_dev") & (x["eje"] == "Fan-In")]
        ref_ratio[key] = float(y["cociente_combinado_poblacion"].iloc[0]) if len(y) else np.nan
    L += ["## 6. Dentro de los tramos (G3)\n",
          "![ρ dentro de los tramos](rho_dentro_de_tramos.png)\n",
          "El tamaño de cada ρ, con su intervalo del 95% (Bonett-Wright), va al lado de la lectura L-D: \"se mantiene "
          "dentro de los tramos\" dice que el intervalo excluye el 0, no que la relación sea grande.\n",
          md_table(["Columna", "Eje", "Variable", "ρ población [IC]", "ρ combinado (n − 3) [IC]",
                    "ρ combinado (igual) [IC]", "L-D"], w_md),
          "Cuánto achica la restricción de rango por sí sola (cociente combinado / población de Dependientes de "
          "desarrollo con el Fan-In): " + "; ".join(f"{kk} {d_es(v, 2)}" for kk, v in ref_ratio.items()) +
          ". Los ρ de cada tramo, con su intervalo, están en `dentro_de_tramos.csv`.\n"]
    o_md = []
    for pop in ("P2", "G1"):
        for key in KEYS:
            r = results[(pop, key)]
            for _, b in r["between"].iterrows():
                ldf = r["ld"][r["ld"]["variable"] == b["variable"]].set_index("eje")["LD"]
                o_md.append([pop, COL_LABEL[key], b["etiqueta"], d_es(b["eps2"] * 100, 2), b["LB_n_versions"],
                             b["LB_fan_in_dev"], b["lectura_LC"], ldf.get("Fan-In", "—"), ldf.get("Fan-Out", "—")])
    L += ["## 7. P2 y G1 (lecturas)\n",
          md_table(["Población", "Columna", "Variable", "épsilon² × 100", "L-B Versiones", "L-B Dep. desarrollo", "L-C",
                    "L-D Fan-In", "L-D Fan-Out"], o_md)]
    L += ["## 8. Qué lectura cambia en cada paso de la alineación\n"] + \
         [f"- **{r['poblacion']}, {r['de']} → {r['a']}:** {r['detalle'] or 'ninguna'}\n" for _, r in la.iterrows()]
    L += ["## Lo que no se pudo calcular\n",
          "- Intervalos que consideren que los paquetes de una misma cuenta se parecen: los de dentro de los tramos "
          "suponen paquetes independientes.\n"
          "- El grupo de uso de los dependientes sin cuenta observable (0,3% de las aristas): quedan como \"no se "
          "sabe\".\n"
          "- Las métricas de JTMetrics fuera de su muestra.\n",
          "## Límites\n",
          "- El Fan-Out es el de `population_with_families` (`fan_out`), como en su 10.\n"
          "- `fan_in_external` cuenta dependientes de todo el registro; el externo en A, solo los de A. La diferencia, "
          "por tramo, es la sensibilidad AA.4 (`data/strata_external_a/`).\n"
          "- épsilon² se calcula con rangos; en una variable binaria (GitHub) no es comparable con la V de Cramér de "
          "ella.\n"
          "- Dentro de un tramo el rango de Fan-In es angosto, y ρ se achica (restricción de rango).\n"]
    L.append(run.checks_md())
    run.counts.update({**{f"{pop}_{key}": results[(pop, key)]["n"] for pop, _ in SR.POPS for key in KEYS},
                       "externo_A_mayor_que_fan_in_external": n_above,
                       "muestra": len(sa), "muestra_fuera_con_a": int(sa["motivo"].str.startswith("(a)").sum()),
                       "muestra_grupos": {g: int(groups[g].sum()) for g in GROUPS},
                       "alignment_matters": {f"{r['poblacion']} {r['de']}→{r['a']}": bool(r["importa"])
                                             for _, r in la.iterrows()}})
    atomic_write_text(out / "reporte.md", "\n".join(L))
    finish(run)


if __name__ == "__main__":
    main()
