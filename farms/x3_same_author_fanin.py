#!/usr/bin/env python3
"""
x3_same_author_fanin.py -- EXPLORATORY, OUTSIDE PROTOCOL v1: changes no decision.

How much of the clean Fan-In of each G3 package comes from dependents published by the
same npm account? For every production edge dependent -> G3 package (with multiplicity,
so the three parts add up to fan_in_clean), the publishing accounts (_npmUser of the
snapshot version, downloaded by stage 3c for G3 and all its dependents) are compared:

  same author     both accounts observed and equal
  other author    both observed and different
  unknown         at least one not observed

Tables by Fan-In band and by creation year. Spearman correlations of the profile (the 7
variables of cuts/fanin_cutoff_curve.py plus Fan-Out) with the Fan-In, in three columns:
(1) all G3 with fan_in_clean; (2) the packages with fan_in_other >= 1, with fan_in_clean;
(3) the same packages with fan_in_other. (3) - (2) is the effect of the measure, (2) - (1)
the effect of the population. Sensitivity: unknown counted as other author.

The reading is fixed below (READING) before running. Accounts appear in the report as
labels of this analysis (they are not x1's labels); real names go only to
cuentas_internas.csv (internal: do not publish).

Added after seeing the results (requested on 2026-11-18, descriptive, no reading):
- column solo_mismo_autor in fanin_mismo_autor.parquet: True if all the clean Fan-In
  comes from the package's own account, False if at least one dependent is of another
  account, NA if no other account was observed but some account is not observable;
- a description of account A (the top same-author account): creation year, Fan-In band,
  and overlap with x1's groups and with v1's marks, to check that x1 and x3 agree.

Input : <out_dir>/02_signals/signals.parquet, 03c_npm_user/npm_user.parquet,
        06_impact/curvas_con_sin.csv, data/pasada2, data/fanin_population,
        x1_s1_accounts/resumen.csv and cuentas_internas.csv (optional)
Output: data/exploration/fanin_explain/reporte.md, por_tramo.csv, por_anio.csv,
        correlaciones.csv, fanin_mismo_autor.parquet, cuenta_a.csv,
        cuentas_internas.csv (internal), run_metadata.json

    python farms/x3_same_author_fanin.py [--root PATH]
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

import g1_common as G
import signals_core as sc
from common import (FARMS_DIR, Run, atomic_parquet, atomic_write_text, band_index, band_labels, base_parser,
                    check_fanin_population, d_es, edges_in_a, finish, input_info, load_config, md_table, n_es, p_es,
                    paths, require_stage, resolve_root, verify_protocol)
from x1_s1_accounts import YEAR as X1_YEAR, labels

SHARE_CUT = 0.10       # share of the total Fan-In from the same author (convention fixed before running)
MIN_AGREE = 5          # of the 8 correlations
TOP = 10
OUT_SUB = Path("data") / "exploration" / "fanin_explain"
PATHS = (("una_señal", "camino de una señal"), ("dos_señales", "camino de dos señales"), ("ambos", "los dos caminos"))

ACCOUNT_A_NOTE = ("Se agregó después de ver los resultados de x3, para verificar que x1 y x3 sean coherentes. "
                  "Es descriptivo: no tiene lectura fijada ni prueba, y no cambia ninguna decisión.")

READING = """\
## Lecturas fijadas antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

**Medidas.**
- **Parte del mismo autor:** Fan-In que viene de dependientes publicados por la misma cuenta, dividido por el
  Fan-In limpio total de G3.
- **Δρ de la medida:** para cada una de las 8 correlaciones (las 7 variables del perfil de la curva de cortes y
  el Fan-Out), ρ con el Fan-In de otros autores menos ρ con el Fan-In limpio, las dos en los mismos paquetes
  (los que tienen Fan-In de otros autores ≥ 1).
- **Umbral de cambio:** 0,05, el mismo `CHANGE` de la curva de cortes (`cuts/fanin_cutoff_curve.py`). El corte
  del 10% es una convención redonda, fijada sin mirar los datos.

**Interpretaciones.**
- **I1, el Fan-In mide uso por otros autores:** la parte del mismo autor es menor al 10%, **y** en 5 o más de
  las 8 correlaciones |Δρ de la medida| < 0,05.
- **I2, el autoconsumo es una parte importante y cambia la relación con el perfil:** la parte del mismo autor
  es del 10% o más, **y** en 5 o más de las 8 correlaciones |Δρ de la medida| ≥ 0,05.
- **Mixto:** cualquier otra combinación; se dice qué condición se cumplió.

**Dónde se concentra (lectura aparte, descriptiva).**
- **Concentrado en 2024** si la parte de 2024 supera la mayor de los años de referencia (los de H3; con los
  datos reales, 2012 a 2022).
- **Concentrado en Fan-In bajo** si la parte del tramo 1 supera la de todos los demás tramos.

Que el perfil siga correlacionando débil también es un hallazgo posible.
"""


def same_author_parts(names, types, src, dst, publisher):
    """fan_in_same, fan_in_other and fan_in_unknown of every package (zeros outside P1), the
    target and source of every same-author edge, and the account code of every package.
    publisher: one account name per package of A, NaN if not observed."""
    code = pd.Series(pd.factorize(pd.Series(publisher), use_na_sentinel=True)[0]).to_numpy()
    p1 = types == "P1"
    e = p1[dst]
    s, d = src[e], dst[e]
    cs, cd = code[s], code[d]
    known = (cs >= 0) & (cd >= 0)
    same = known & (cs == cd)
    other = known & (cs != cd)
    n = len(names)
    return (np.bincount(d, weights=same, minlength=n).astype(np.int64),
            np.bincount(d, weights=other, minlength=n).astype(np.int64),
            np.bincount(d, weights=~known, minlength=n).astype(np.int64),
            d[same], s[same], code)


def only_own_author(g):
    """True: all the clean Fan-In comes from the package's own account; False: at least one
    dependent of another account; NA: no other account observed but some account not observable."""
    col = pd.Series(pd.NA, index=g.index, dtype="boolean")
    col[(g["same"] == g["f"]).to_numpy()] = True
    col[(g["other"] >= 1).to_numpy()] = False
    return col


def x1_groups(sig):
    """The S1, broad S1 and S5 groups of x1, with the same definitions as x1_s1_accounts.main."""
    p1 = sig["type"] == "P1"
    y = sig["created_year"] == X1_YEAR
    return {"S1": ("grupo S1 de x1 (G3 de 2024 con marca directa por S1, una señal)",
                   p1 & y & sig["mark_direct"] & sig["over_single_s1"]),
            "S1_amplio": ("S1 amplio de x1 (G3 de 2024 con S1 sobre P99)", p1 & y & sig["over_pair_s1"]),
            "S5": ("grupo S5 de x1 (G3 de 2024 con marca directa por S5, una señal)",
                   p1 & y & sig["mark_direct"] & sig["over_single_s5"])}


def account_a(a, code, sig, g, s_same, d_same, size_3c, x1_dir, uniq, run, labs):
    """Descriptive tables of account a (label A), seen after the results. Returns markdown lines,
    long-format rows for cuenta_a.csv and the real names of x1's list (for the leak check)."""
    p1 = (sig["type"] == "P1").to_numpy()
    edge = code[d_same] == a
    recv = np.unique(d_same[edge])
    emit = np.unique(s_same[edge])
    in_recv = np.zeros(len(sig), dtype=bool)
    in_recv[recv] = True
    ga = g[in_recv[p1]]
    n = len(ga)
    rows = []

    def add(table, cat, measure, value):
        rows.append({"tabla": table, "categoria": cat, "medida": measure, "valor": value})

    summary = [("Paquetes de G3 que reciben aristas del mismo autor de A", n, None),
               ("Paquetes de G3 publicados por A (en total)", int(((code == a) & p1).sum()), None),
               ("Paquetes de A descargados en 3c (con publicador)", int(size_3c), None),
               ("Aristas del mismo autor de A", int(edge.sum()), None),
               ("Dependientes distintos que las emiten", len(emit), None),
               ("De ellos, en G3", int(p1[emit].sum()), len(emit)),
               ("Fan-In limpio total de los paquetes que las reciben", int(ga["f"].sum()), None),
               ("De ese Fan-In, del mismo autor", int(ga["same"].sum()), int(ga["f"].sum())),
               ("Paquetes usados solo por su autor (solo_mismo_autor = sí)",
                int((ga["solo_mismo_autor"] == True).sum()), n)]  # noqa: E712
    for label, v, of in summary:
        add("resumen", label, "valor", v)
        if of:
            add("resumen", label, "parte", v / of)
    L = ["## Cuenta A: descriptivo, visto después de los resultados\n", ACCOUNT_A_NOTE + "\n",
         "La cuenta A es la primera de la tabla anterior (la que tiene más aristas del mismo autor). Los paquetes "
         "descritos son los de G3 que reciben esas aristas.\n",
         md_table(["Medida", "Valor"], [[lab, n_es(v) + (f" ({p_es(v / of)})" if of else "")]
                                        for lab, v, of in summary])]

    by_year = ga.groupby("created_year").size()
    for y, k in by_year.items():
        add("por_anio", str(int(y)), "paquetes", int(k))
        add("por_anio", str(int(y)), "parte", k / n)
    L += ["**Por año de creación**\n",
          md_table(["Año", "Paquetes", "Parte"], [[str(int(y)), n_es(k), p_es(k / n)] for y, k in by_year.items()])]

    band_rows = []
    for lab in labs:
        sub = ga[ga["tramo"] == lab]
        if not len(sub):
            continue
        med_f = float(sub["f"].median())
        med_share = float((sub["same"] / sub["f"]).median())
        only = int((sub["solo_mismo_autor"] == True).sum())  # noqa: E712
        for m, v in (("paquetes", len(sub)), ("parte", len(sub) / n), ("fan_in_mediano", med_f),
                     ("mediana_parte_mismo_autor", med_share), ("solo_mismo_autor", only)):
            add("por_tramo", lab, m, v)
        band_rows.append([lab, n_es(len(sub)), p_es(len(sub) / n), d_es(med_f, 1), p_es(med_share), n_es(only)])
    L += ["**Por tramo de Fan-In limpio**\n",
          md_table(["Tramo", "Paquetes", "Parte", "Fan-In mediano", "Mediana de la parte del mismo autor",
                    "Usados solo por su autor"], band_rows)]

    groups = x1_groups(sig)
    marks = {"directa": ("marca directa de v1", p1 & sig["mark_direct"].to_numpy())}
    for code_path, label in PATHS:
        marks[code_path] = (f"marca directa de v1, {label}", p1 & (sig["path"] == code_path).to_numpy()
                            & sig["mark_direct"].to_numpy())
    marks["propagada"] = ("marca propagada de v1", p1 & sig["mark_propagated"].to_numpy())
    marks["cualquiera"] = ("cualquier marca de v1", p1 & (sig["mark_direct"] | sig["mark_propagated"]).to_numpy())
    overlap_rows = []
    for key, (label, mask) in list(groups.items()) + list(marks.items()):
        mask = np.asarray(mask, dtype=bool)
        size, both = int(mask.sum()), int((mask & in_recv).sum())
        add("solapamiento", label, "paquetes_del_grupo", size)
        add("solapamiento", label, "paquetes_de_A_en_el_grupo", both)
        overlap_rows.append([label, n_es(size), n_es(both), p_es(both / n) if n else "—",
                             p_es(both / size) if size else "—"])
    md, mp = sig["mark_direct"].to_numpy(), sig["mark_propagated"].to_numpy()
    emit_rows = [["Dependientes que emiten las aristas de A", n_es(len(emit))],
                 ["Con marca directa de v1", n_es(int(md[emit].sum()))],
                 ["Con marca propagada de v1", n_es(int(mp[emit].sum()))]]
    add("emisores", "", "dependientes", len(emit))
    add("emisores", "", "marca_directa", int(md[emit].sum()))
    add("emisores", "", "marca_propagada", int(mp[emit].sum()))
    L += ["**Solapamiento con los grupos de x1 y con las marcas de v1**\n",
          md_table(["Grupo", "Paquetes del grupo", "Paquetes de A en el grupo", "Parte de los de A",
                    "Parte del grupo"], overlap_rows),
          md_table(["Dependientes que emiten las aristas de A", "Paquetes"], emit_rows)]

    # x1: group sizes and label correspondence (real names compared in memory only)
    x1_names = []
    res_path, int_path = x1_dir / "resumen.csv", x1_dir / "cuentas_internas.csv"
    if res_path.exists() and int_path.exists():
        res = pd.read_csv(res_path, encoding="utf-8")
        want = [int(x) for x in res["paquetes"].iloc[:3]]
        got = [int(np.asarray(m, dtype=bool).sum()) for _, m in groups.values()]
        run.check("Los grupos S1, S1 amplio y S5 recalculados coinciden con x1 (resumen.csv)", want == got,
                  f"x1 {', '.join(n_es(x) for x in want)}; aquí {', '.join(n_es(x) for x in got)}")
        internal = pd.read_csv(int_path, encoding="utf-8")
        x1_names = [str(p) for p in internal["publisher"]]
        hit = internal.loc[internal["publisher"] == uniq[a], "cuenta"]
        corr = (f"La cuenta A de x3 es la **{hit.iloc[0]}** de x1." if len(hit) else
                f"La cuenta A de x3 **no aparece** entre las {n_es(len(internal))} cuentas que lista x1 (las 20 más "
                "grandes de cada grupo).")
        add("correspondencia_x1", "", "etiqueta_x1", hit.iloc[0] if len(hit) else "")
    else:
        corr = "x1 no está en esta raíz: no se puede ver la correspondencia de etiquetas."
        add("correspondencia_x1", "", "etiqueta_x1", "")
    L += ["**Correspondencia con x1**\n", corr + "\n"]
    run.counts.update({"account_a_packages": n, "account_a_edges": int(edge.sum())})
    return L, rows, x1_names


def summarize(g, key):
    rows = []
    for k, sub in g.groupby(key, sort=True):
        tot = int(sub["f"].sum())
        rows.append({key: k, "paquetes": len(sub), "fan_in_total": tot,
                     "parte_mismo_autor": sub["same"].sum() / tot if tot else np.nan,
                     "parte_desconocido": sub["unknown"].sum() / tot if tot else np.nan,
                     "mediana_parte_por_paquete": float((sub["same"] / sub["f"]).median()),
                     "todo_del_mismo_autor": float((sub["same"] == sub["f"]).mean()),
                     "mas_de_la_mitad": float((sub["same"] > sub["f"] / 2).mean()),
                     "con_fan_in_otro": int((sub["other"] >= 1).sum())})
    return pd.DataFrame(rows)


def correlations(cuts, df, sel_cols):
    """rho of each profile variable and Fan-Out with the Fan-In column, over the selected rows."""
    out = {}
    for key, (mask, col) in sel_cols.items():
        sub = df[mask]
        out[key] = {v: cuts.spearman(sub[col], sub[v]) for v, _ in cuts.PROFILE + [("fan_out", "Fan-Out")]}
    return out


def reading(share, d_measure, change):
    small = sum(abs(x) < change for x in d_measure.values())
    big = sum(abs(x) >= change for x in d_measure.values())
    low = share < SHARE_CUT
    if low and small >= MIN_AGREE:
        verdict = "I1: el Fan-In mide uso por otros autores"
    elif not low and big >= MIN_AGREE:
        verdict = "I2: el autoconsumo es una parte importante y cambia la relación con el perfil"
    else:
        verdict = "mixto"
    detail = (f"parte del mismo autor {p_es(share)} ({'menor' if low else 'mayor o igual'} que el 10%); "
              f"{small} de 8 correlaciones con |Δρ| < 0,05 y {big} con |Δρ| ≥ 0,05")
    return verdict, detail


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    check_fanin_population(root)
    for st in ("02_signals", "03c_npm_user", "06_impact"):
        require_stage(root, cfg, st)
    base = Path(root) / cfg["out_dir"]
    out = Path(root) / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    P = paths(root)
    v6 = G.load_script(FARMS_DIR / "06_impact.py", "v1_impact")
    cuts = v6.load_cuts()
    run = Run("x3_same_author_fanin", __file__, out, protocol,
              params={"exploratory": True, "share_cut": SHARE_CUT, "change": cuts.CHANGE, "min_agree": MIN_AGREE},
              inputs={k: input_info(P[k]) for k in ("pass2", "fanin_pop")})

    sig = pd.read_parquet(base / "02_signals" / "signals.parquet",
                          columns=["name", "type", "f", "created_year", "mark_direct", "mark_propagated", "path",
                                   "over_single_s1", "over_pair_s1", "over_single_s5"])
    names = sig["name"].to_numpy()
    index = {n: i for i, n in enumerate(names)}
    src, dst, _ = edges_in_a(root, index)
    src = np.frombuffer(src, dtype=np.int32).astype(np.int64)
    dst = np.frombuffer(dst, dtype=np.int32).astype(np.int64)
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "status", "publisher"])
    obs = nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]]
    publisher = sig[["name"]].merge(obs, on="name", how="left")["publisher"].to_numpy()
    types = sig["type"].to_numpy()
    same, other, unknown, same_dst, same_src, code = same_author_parts(names, types, src, dst, publisher)

    p1 = types == "P1"
    g = pd.DataFrame({"name": names[p1], "f": sig["f"].to_numpy()[p1], "same": same[p1], "other": other[p1],
                      "unknown": unknown[p1], "created_year": sig["created_year"].to_numpy()[p1]})
    run.check("mismo + otro + desconocido = Fan-In limpio, en todo G3",
              bool((g["same"] + g["other"] + g["unknown"] == g["f"]).all()), f"{n_es(len(g))} paquetes")
    run.check("Todo G3 tiene Fan-In limpio ≥ 1", bool((g["f"] >= 1).all()))
    edges = cfg["bands"]["edges"]
    labs = band_labels(edges)
    g["tramo"] = [labs[b] for b in band_index(g["f"], edges)]
    g["solo_mismo_autor"] = only_own_author(g)
    n_true = int((g["solo_mismo_autor"] == True).sum())  # noqa: E712
    n_false = int((g["solo_mismo_autor"] == False).sum())  # noqa: E712
    n_na = int(g["solo_mismo_autor"].isna().sum())
    t = g["solo_mismo_autor"].fillna(False).to_numpy(dtype=bool)
    na = g["solo_mismo_autor"].isna().to_numpy()
    run.check("solo_mismo_autor: sí + no + no se sabe = todo G3, y cada estado cumple su definición",
              n_true + n_false + n_na == len(g) and bool((g["other"][t] == 0).all() and (g["unknown"][t] == 0).all())
              and bool(((g["other"][na] == 0) & (g["unknown"][na] >= 1)).all()),
              f"{n_es(n_true)} / {n_es(n_false)} / {n_es(n_na)}")
    atomic_parquet(g, out / "fanin_mismo_autor.parquet")

    # by band and by year
    by_band = summarize(g, "tramo")
    by_band["orden"] = by_band["tramo"].map({l: i for i, l in enumerate(labs)})
    by_band = by_band.sort_values("orden").drop(columns="orden").reset_index(drop=True)
    by_year = summarize(g, "created_year").rename(columns={"created_year": "anio"})
    n_year = dict(zip(by_year["anio"], by_year["paquetes"]))
    h3 = cfg["decision"]["h3"]          # the reference years of H3 (same rule: three counts >= min_count)
    rows_h3 = sc.ratio_limit(n_year, sc.h3_candidates(n_year, h3, "centered"), h3["min_count"], "centered")[3]
    ref_years = [r["value"] for r in rows_h3 if r["reference"]]
    by_year["referencia_h3"] = by_year["anio"].isin(ref_years)
    by_band.to_csv(out / "por_tramo.csv", index=False, encoding="utf-8")
    by_year.to_csv(out / "por_anio.csv", index=False, encoding="utf-8")
    run.check("Los tramos y los años suman todo G3", int(by_band["paquetes"].sum()) == len(g) ==
              int(by_year["paquetes"].sum()))
    total = int(g["f"].sum())
    share = g["same"].sum() / total
    share_2024 = float(by_year.loc[by_year["anio"] == 2024, "parte_mismo_autor"].iloc[0]) \
        if (by_year["anio"] == 2024).any() else np.nan
    max_ref = float(by_year.loc[by_year["referencia_h3"], "parte_mismo_autor"].max()) if ref_years else np.nan
    in_2024 = bool(share_2024 > max_ref) if not np.isnan(max_ref) else None
    b1 = by_band.loc[by_band["tramo"] == labs[0], "parte_mismo_autor"]
    others = by_band.loc[by_band["tramo"] != labs[0], "parte_mismo_autor"].dropna()
    in_low = bool(len(b1) and len(others) and b1.iloc[0] > others.max())

    # correlations
    fp = pd.read_parquet(P["fanin_pop"], columns=["name", "created_date", "fan_out", "fan_in_dev", "fan_out_dev",
                                                  "n_versions", "n_maintainers", "n_keywords", "has_github"])
    df = g.merge(fp, on="name", how="left")
    df["age_years"] = (pd.Timestamp(cuts.SNAPSHOT_DATE) - pd.to_datetime(df["created_date"])).dt.days / 365.25
    df["has_github"] = df["has_github"].fillna(0).astype(bool).astype(np.int8)
    df["other_or_unknown"] = df["other"] + df["unknown"]
    everyone = np.ones(len(df), dtype=bool)
    s_other = (df["other"] >= 1).to_numpy()
    s_sens = (df["other_or_unknown"] >= 1).to_numpy()
    rho = correlations(cuts, df, {"actual": (everyone, "f"), "misma_poblacion": (s_other, "f"),
                                  "solo_otros": (s_other, "other"), "sens_misma_poblacion": (s_sens, "f"),
                                  "sens_otros_o_desconocido": (s_sens, "other_or_unknown")})
    var_labels = dict(cuts.PROFILE + [("fan_out", "Fan-Out")])
    corr = pd.DataFrame([{"variable": var_labels[v], **{k: rho[k][v] for k in rho}} for v in var_labels])
    corr["delta_medida"] = corr["solo_otros"] - corr["misma_poblacion"]
    corr["delta_poblacion"] = corr["misma_poblacion"] - corr["actual"]
    corr["sens_delta_medida"] = corr["sens_otros_o_desconocido"] - corr["sens_misma_poblacion"]
    corr.to_csv(out / "correlaciones.csv", index=False, encoding="utf-8")
    ref = pd.read_csv(base / "06_impact" / "curvas_con_sin.csv", encoding="utf-8")
    ref = ref[(ref["population"] == "g3_sin_regla") & (ref["cut"] == ref.loc[ref["population"] == "g3_sin_regla",
                                                                           "cut"].min())]
    ref_rho = dict(zip(ref["variable"].replace({"fo": "fan_out"}), ref["rho"]))
    mine = rho["actual"]
    same_as_06 = len(ref_rho) == len(mine) and all(np.isclose(mine[v], ref_rho[v], atol=1e-9) for v in mine)
    run.check("La columna 'actual' reproduce G3 sin regla de la etapa 6 (primer corte)", same_as_06,
              f"{len(ref_rho)} correlaciones comparadas")
    d_measure = dict(zip(corr["variable"], corr["delta_medida"]))
    verdict, detail = reading(share, d_measure, cuts.CHANGE)
    sens_verdict, sens_detail = reading((g["same"].sum()) / total, dict(zip(corr["variable"], corr["sens_delta_medida"])),
                                        cuts.CHANGE)

    # accounts with the most same-author Fan-In (labels; real names only in the internal CSV)
    acc = pd.Series(code[same_dst]).value_counts().head(TOP)
    uniq = pd.factorize(pd.Series(publisher), use_na_sentinel=True)[1]
    lab = dict(zip(acc.index, [f"cuenta {x}" for x in labels(len(acc))]))
    pkg_count = pd.Series(code[same_dst]).groupby(same_dst).first().value_counts()
    top = pd.DataFrame({"cuenta": [lab[c] for c in acc.index], "aristas_mismo_autor": acc.to_numpy(),
                        "parte_de_todas": acc.to_numpy() / max(int(g["same"].sum()), 1),
                        "paquetes_g3_que_las_reciben": [int(pkg_count.get(c, 0)) for c in acc.index]})
    pd.DataFrame({"cuenta": [lab[c] for c in acc.index], "publisher": [uniq[c] for c in acc.index]}).to_csv(
        out / "cuentas_internas.csv", index=False, encoding="utf-8")

    # added after the results (descriptive): account A
    if len(acc):
        size_3c = int((obs["publisher"] == uniq[acc.index[0]]).sum())
        a_md, a_rows, x1_names = account_a(int(acc.index[0]), code, sig, g, s_same=same_src, d_same=same_dst,
                                           size_3c=size_3c, x1_dir=base / "x1_s1_accounts", uniq=uniq, run=run,
                                           labs=labs)
    else:
        a_md, a_rows, x1_names = ["## Cuenta A: descriptivo, visto después de los resultados\n",
                                  "No hay aristas del mismo autor.\n"], [], []
    pd.DataFrame(a_rows, columns=["tabla", "categoria", "medida", "valor"]).to_csv(
        out / "cuenta_a.csv", index=False, encoding="utf-8")

    run.counts.update({"solo_mismo_autor_si": n_true, "solo_mismo_autor_no": n_false,
                       "solo_mismo_autor_no_se_sabe": n_na})
    run.counts.update({"g3": len(g), "fan_in_total": total, "same": int(g["same"].sum()),
                       "other": int(g["other"].sum()), "unknown": int(g["unknown"].sum()),
                       "share_same": float(share), "verdict": verdict, "sensitivity_verdict": sens_verdict,
                       "concentrated_2024": in_2024, "concentrated_low_fan_in": in_low})
    L = ["# x3: Fan-In del mismo autor en G3 limpio (exploratorio)\n",
         "**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como "
         "etiquetas propias de este análisis (no son las de x1); los nombres reales están solo en "
         "`cuentas_internas.csv` (interno, no publicar).\n",
         READING, "## Cuánto del Fan-In viene del mismo autor\n",
         md_table(["Medida", "Valor"], [
             ["Paquetes de G3", n_es(len(g))], ["Fan-In limpio total", n_es(total)],
             ["Del mismo autor", f"{n_es(g['same'].sum())} ({p_es(share)})"],
             ["De otros autores", f"{n_es(g['other'].sum())} ({p_es(g['other'].sum() / total)})"],
             ["Desconocido (alguna cuenta no observada)", f"{n_es(g['unknown'].sum())} ({p_es(g['unknown'].sum() / total)})"],
             ["Paquetes con todo su Fan-In del mismo autor", f"{n_es((g['same'] == g['f']).sum())} "
                                                            f"({p_es((g['same'] == g['f']).mean())})"],
             ["Paquetes con más de la mitad del mismo autor", f"{n_es((g['same'] > g['f'] / 2).sum())} "
                                                             f"({p_es((g['same'] > g['f'] / 2).mean())})"],
             ["Paquetes con Fan-In de otros autores ≥ 1", n_es(s_other.sum())]]),
         "## Por tramo de Fan-In limpio\n", table_parts(by_band, "tramo", "Tramo"),
         "## Por año de creación\n",
         "Los años marcados con ✓ son los de referencia de H3 (" +
         (f"{min(ref_years)} a {max(ref_years)}" if ref_years else "ninguno") + ").\n",
         table_parts(by_year.assign(anio=[f"{int(a)}{' ✓' if r else ''}" for a, r in
                                          zip(by_year["anio"], by_year["referencia_h3"])]), "anio", "Año"),
         "## Correlaciones de Spearman con el Fan-In\n",
         "(1) todo G3 con el Fan-In limpio; (2) los paquetes con Fan-In de otros autores ≥ 1, con el Fan-In limpio; "
         "(3) esos mismos paquetes con el Fan-In de otros autores. Δ de la medida = (3) − (2); Δ de la población = "
         "(2) − (1).\n",
         md_table(["Variable", "(1) Actual", "(2) Misma población", "(3) Solo otros autores", "Δ de la medida",
                   "Δ de la población"],
                  [[r["variable"], d_es(r["actual"]), d_es(r["misma_poblacion"]), d_es(r["solo_otros"]),
                    d_es(r["delta_medida"]), d_es(r["delta_poblacion"])] for _, r in corr.iterrows()]),
         f"Sensibilidad, con el desconocido contado como otro autor ({n_es(s_sens.sum())} paquetes): Δ de la medida "
         + ", ".join(f"{r['variable']} {d_es(r['sens_delta_medida'])}" for _, r in corr.iterrows()) + ".\n",
         "## Aplicación de la lectura\n",
         f"**Lectura: {verdict}.** {detail}.\n",
         f"Sensibilidad (desconocido como otro autor): {sens_verdict}.\n",
         f"- 2024: parte del mismo autor {p_es(share_2024)}; la mayor de los años de referencia es {p_es(max_ref)}: "
         f"**{'concentrado en 2024' if in_2024 else 'no concentrado en 2024'}**.\n"
         f"- Tramo 1: **{'concentrado en Fan-In bajo' if in_low else 'no concentrado en Fan-In bajo'}** (tabla por "
         "tramo).\n",
         "## Cuentas con más Fan-In del mismo autor (etiquetas)\n",
         "Para ver si una sola cuenta (por ejemplo, de publicación automática) domina el resultado.\n",
         md_table(["Cuenta", "Aristas del mismo autor", "Parte de todas", "Paquetes de G3 que las reciben"],
                  [[r["cuenta"], n_es(r["aristas_mismo_autor"]), p_es(r["parte_de_todas"]),
                    n_es(r["paquetes_g3_que_las_reciben"])] for _, r in top.iterrows()]),
         "## Límites\n",
         "- `_npmUser` es la cuenta que publicó la versión, no el autor del código. Una persona con varias cuentas "
         "aparece como autores distintos, así que la parte del mismo autor es un **mínimo**.\n"
         "- El mismo autor no implica artificialidad: un autor con muchos paquetes sin scope que se usan entre sí es "
         "normal.\n"
         "- Cada arista cuenta con su multiplicidad, igual que el Fan-In limpio.\n",
         "## Columna para la muestra\n",
         "Agregada después de ver los resultados, a pedido, para que la muestra se pueda analizar con y sin los "
         "paquetes que solo usa su autor. `fanin_mismo_autor.parquet` tiene una fila por paquete de G3 (se une por "
         "`name`) y la columna `solo_mismo_autor`:\n",
         md_table(["Valor", "Cuándo", "Paquetes"], [
             ["sí (`True`)", "Todo su Fan-In limpio viene de su propia cuenta", f"{n_es(n_true)} ({p_es(n_true / len(g))})"],
             ["no (`False`)", "Al menos un dependiente de otra cuenta", f"{n_es(n_false)} ({p_es(n_false / len(g))})"],
             ["vacío (no se sabe)", "Ningún dependiente de otra cuenta observado, pero alguno con la cuenta no "
              "observable", f"{n_es(n_na)} ({p_es(n_na / len(g))})"]]),
         "- \"Sin ellos\" quiere decir sin los `True`. Los vacíos no cuentan como \"no\": se informan aparte, o como "
         "sensibilidad sumados a cada lado.\n"
         "- `_npmUser` es la cuenta, no la persona: `True` es un **mínimo** del autoconsumo, y una persona con dos "
         "cuentas cae en `False`.\n"
         "- Por tramo, la parte con `True` es la columna \"Todo del mismo autor\" de la tabla por tramo.\n"]
    L += a_md
    L.append(run.checks_md())
    text = "\n".join(L)
    leaked = [p for p in list(uniq[c] for c in acc.index) + x1_names
              if re.search(r"(?<![\w-])" + re.escape(str(p)) + r"(?![\w-])", text)]
    run.check("reporte.md no contiene nombres reales de cuentas", not leaked, f"{len(leaked)} nombres encontrados")
    atomic_write_text(out / "reporte.md", "\n".join(L[:-1] + [run.checks_md()]))
    finish(run)


def table_parts(t, key, title):
    return md_table([title, "Paquetes", "Fan-In total", "Del mismo autor", "Desconocido", "Mediana por paquete",
                     "Todo del mismo autor", "Más de la mitad"],
                    [[r[key], n_es(r["paquetes"]), n_es(r["fan_in_total"]), p_es(r["parte_mismo_autor"]),
                      p_es(r["parte_desconocido"]), p_es(r["mediana_parte_por_paquete"]),
                      p_es(r["todo_del_mismo_autor"]), p_es(r["mas_de_la_mitad"])] for _, r in t.iterrows()])


if __name__ == "__main__":
    main()
