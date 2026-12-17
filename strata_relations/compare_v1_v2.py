#!/usr/bin/env python3
"""
compare_v1_v2.py -- side-by-side table of our analyses on the partner's earlier version (commit 3e35e2c,
"v1") and on her final version (commit 8d2c652, "v2") (plan AA.7).

Data only: it reads outputs that already exist, recomputes nothing and has no reading of its own.
No account names are read.

Input (written by other scripts):
  v1: data/strata_relations/, data/strata_sample_use/ (and its y1_diagnostico/),
      data/exploration/fanin_explain/x5_autor_confirmacion/c2_muestra_cuentas.csv
  v2: data/strata_relations_v2/, data/strata_sample_use_v2/ (and its y1_diagnostico/),
      data/exploration/fanin_explain/x5_autor_confirmacion_v2/c2_muestra_cuentas{,_con_descargas}.csv,
      data/strata_external_a/{poblacion,muestra}.csv
Output: data/strata_v2_comparison/ (comparacion.csv, reporte.md, run_metadata.json)

comparacion.csv is long: seccion, elemento, v1, v2, estado. estado is "igual" or "cambia" for counts
and readings, "dato" for continuous values (they always differ a little), and "solo en v1" or
"solo en v2" for rows that exist in one version only.

    python strata_relations/compare_v1_v2.py [--root PATH]
"""
import argparse
import json
import numbers
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "farms"))
from common import Run, atomic_write_text, d_es, finish, input_info, md_table, n_es  # noqa: E402

OUT_SUB = Path("data") / "strata_v2_comparison"
FX = Path("data") / "exploration" / "fanin_explain"
PATHS = {
    "v1": {"sr": Path("data") / "strata_relations", "sua": Path("data") / "strata_sample_use",
           "c2": FX / "x5_autor_confirmacion" / "c2_muestra_cuentas.csv"},
    "v2": {"sr": Path("data") / "strata_relations_v2", "sua": Path("data") / "strata_sample_use_v2",
           "c2": FX / "x5_autor_confirmacion_v2" / "c2_muestra_cuentas.csv",
           "c2d": FX / "x5_autor_confirmacion_v2" / "c2_muestra_cuentas_con_descargas.csv",
           "ext": Path("data") / "strata_external_a"},
}
COMMITS = {"v1": "3e35e2c", "v2": "8d2c652"}
POSITIVE, ZERO = "Fan-In > 0", "sin Fan-In y con código"
POP_DEF = {"v1": "Fan-In del registro > 0 (fan_in)", "v2": "Fan-In externo > 0 (fan_in_external)"}
# y1's group codes; the "reference Fan-In 0" group has a different code in each version
GROUPS = (("interno", "Interno"), ("externo", "Externo"), ("no_se_sabe", "No se sabe"),
          ("fuera", "Fuera (v1: Fan-In limpio 0; v2: externo en A = 0)"))
OUT_GROUP = {"fanin_limpio_0": "fuera", "externo_A_0": "fuera"}
READINGS = (("lu", "L-U"), ("lk", "L-K"), ("ls", "L-S"), ("l0", "L-0"))
VARIANTS = ("principal", "sin la cuenta A")
ZERO_PREFIX = "los paquetes sin Fan-In y con código "
STATES = ("igual", "cambia", "dato", "solo en v1", "solo en v2")
METRIC = {"loc": "Líneas de código (loc)", "n_files": "Archivos (n_files)",
          "edges_per_file": "Importaciones internas por archivo", "coupled_files_pct": "% de archivos conectados",
          "instability_mean": "Inestabilidad media", "centrality_median": "Centralidad, mediana (dato)",
          "loc_sin_dts": "loc sin .d.ts", "n_files_sin_dts": "n_files sin .d.ts"}
C2_COLS = ("con_cuenta", "sin_cuenta", "cuentas", "cuentas_con_2_o_mas","paquetes_en_esas_cuentas", "max_paquetes_por_cuenta",
           "cuentas_en_mas_de_un_tramo")
LABEL = ("**Dato, sin lectura.** Pone lado a lado nuestros análisis sobre la versión anterior de tu compañera "
         "(commit 3e35e2c, \"v1\") y sobre su versión final (commit 8d2c652, \"v2\"). Solo lee salidas ya hechas: no "
         "recalcula nada ni cambia ninguna lectura o decisión.")


# ── pure functions (tested on hand-made data) ───────────────────────────
def ranges(edges):
    """Stratum ranges as text: [1, 4, 19] -> ['1 a 3', '4 a 18', '19 o más']."""
    e = [int(x) for x in edges]
    return [f"{a} a {b - 1}" if b - 1 > a else f"{a}" for a, b in zip(e, e[1:])] + [f"{e[-1]} o más"]


def reading_key(text):
    """A global reading, worded so v1 and v2 can be compared: v2's frozen text names the zero group
    ('los paquetes sin Fan-In y con código se parecen ...'); v1's does not ('se parecen ...')."""
    t = str(text).strip()
    return t[len(ZERO_PREFIX):] if t.startswith(ZERO_PREFIX) else t


def isna(v):
    return v is None or (not isinstance(v, (str, list, tuple)) and bool(pd.isna(v)))


def state(v1, v2, continuous=False, only=None):
    """igual / cambia / dato, or solo en v1 / solo en v2 when `only` says so."""
    if only:
        return only
    if continuous:
        return "dato"
    if isna(v1) or isna(v2):
        return "igual" if isna(v1) and isna(v2) else "cambia"
    return "igual" if v1 == v2 else "cambia"


def row(seccion, elemento, v1, v2, continuous=False):
    only = "solo en v2" if v1 is None else "solo en v1" if v2 is None else None
    return {"seccion": seccion, "elemento": elemento, "v1": v1, "v2": v2, "estado": state(v1, v2, continuous, only)}


def keyed_rows(seccion, d1, d2, keys, col, label, continuous=False, norm=None):
    """One row per key present in either version: the column's value in v1 and v2 (after `norm`), and
    its state. Keys whose value is missing or blank in both versions are skipped."""
    a = d1[list(keys) + [col]].rename(columns={col: "_v1"})
    b = d2[list(keys) + [col]].rename(columns={col: "_v2"})
    m = a.merge(b, on=list(keys), how="outer", indicator=True, sort=False)
    blank = lambda x: isna(x) or (isinstance(x, str) and x == "")  # noqa: E731
    out = []
    for _, r in m.iterrows():
        side = str(r["_merge"])
        v1 = None if side == "right_only" else r["_v1"]
        v2 = None if side == "left_only" else r["_v2"]
        if norm is not None:
            v1 = None if v1 is None else norm(v1)
            v2 = None if v2 is None else norm(v2)
        if side == "both" and blank(v1) and blank(v2):
            continue
        only = {"left_only": "solo en v1", "right_only": "solo en v2"}.get(side)
        out.append({"seccion": seccion, "elemento": label(r), "v1": v1, "v2": v2,
                    "estado": state(v1, v2, continuous, only)})
    return out


def group_counts(comp):
    """y1's composicion.csv -> packages per (tramo, group) in the Fan-In > 0 sample, with the
    reference-Fan-In-0 group under one name, plus the zero sample's size."""
    c = comp.copy()
    c["g"] = c["grupo"].map(lambda g: OUT_GROUP.get(g, g))
    pos = c[c["muestra"] == POSITIVE].groupby(["tramo", "g"])["paquetes"].sum()
    zero = int(c.loc[c["muestra"] != POSITIVE, "paquetes"].sum())
    return {(int(t), g): int(n) for (t, g), n in pos.items()}, zero


def summary(rows):
    """States per section, in order of first appearance."""
    df = pd.DataFrame(rows)
    order = list(dict.fromkeys(df["seccion"]))
    ct = pd.crosstab(df["seccion"], df["estado"]).reindex(index=order, columns=list(STATES), fill_value=0)
    return ct


# ── loading ─────────────────────────────────────────────────────────────
def read_csv(path):
    return pd.read_csv(path, keep_default_na=False, encoding="utf-8")


def read_meta(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def num(df, cols):
    """Columns as numbers; blanks become NaN."""
    df = df.copy()
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def as_int(x):
    return x if isna(x) or (isinstance(x, str) and x == "") else int(float(x))


def load(root, v):
    p = {k: root / x for k, x in PATHS[v].items()}
    sr, sua, y1 = p["sr"], p["sua"], p["sua"] / "y1_diagnostico"
    d = {"sr_meta": read_meta(sr / "run_metadata.json"), "comp": read_csv(sr / "composicion.csv"),
         "alin": num(read_csv(sr / "alineacion.csv"), ["salen", "entran", "cambian_de_tramo", "suben"]),
         "muestra": read_csv(sr / "muestra_alineacion.csv"), "entre": read_csv(sr / "entre_tramos.csv"),
         "dentro": read_csv(sr / "lecturas_dentro.csv"), "la": read_csv(sr / "lectura_alineacion.csv"),
         "sua_meta": read_meta(sua / "run_metadata.json"), "robust": read_csv(sua / "robustez.csv"),
         "lu1": read_csv(sua / "dentro_tramos.csv"), "icc": read_csv(sua / "icc.csv"),
         "l0m": read_csv(sua / "sin_fanin_tramo1.csv"),
         "pk": pd.read_parquet(sua / "paquetes.parquet", columns=["name", "muestra", "tramo", "es_cuenta_a"]),
         "y1_meta": read_meta(y1 / "run_metadata.json"), "y1_comp": read_csv(y1 / "composicion.csv"),
         "c2": read_csv(p["c2"])}
    if v == "v2":
        d.update(c2d=read_csv(p["c2d"]), ext_pop=read_csv(p["ext"] / "poblacion.csv"),
                 ext_m=read_csv(p["ext"] / "muestra.csv"), cuenta_a=read_csv(sua / "cuenta_a_por_tramo.csv"))
    d["edges"] = [int(x) for x in d["sr_meta"]["params"]["edges"]]
    return d, p


def strata_n(comp, pop, col):
    c = comp[(comp["poblacion"] == pop) & (comp["columna"] == col)]
    return {int(t): int(n) for t, n in zip(c["tramo"], c["paquetes"])}


def alin_value(alin, pop, col, field):
    s = alin.loc[(alin["poblacion"] == pop) & (alin["columna"] == col), field]
    return None if s.empty or isna(s.iloc[0]) else int(s.iloc[0])


def sample_a(muestra):
    """Per stratum: packages of the Fan-In > 0 sample that leave with (a) and that go down with (a),
    from muestra_alineacion.csv's motivo (a comes first, so these counts are exact)."""
    mot = muestra["motivo"].astype(str)
    out_mask = mot.str.startswith("(a)") & ~mot.str.startswith("(a) baja")
    down_mask = mot.str.startswith("(a) baja")
    t = pd.to_numeric(muestra["tramo"]).astype(int)
    return t[out_mask].value_counts().to_dict(), t[down_mask].value_counts().to_dict()


def account_coverage(d, v):
    """(packages with account, packages) per sample: v1's final coverage is in y1 (run after E4);
    v2's is in y2 (run after AA.6)."""
    src = d["y1_meta"] if v == "v1" else d["sua_meta"]
    cov = src["counts"]["cuentas"]
    pos = cov[POSITIVE]
    zero = next(val for key, val in cov.items() if key != POSITIVE)
    return pos, zero


def cuenta_a_totals(d):
    ca = d["sua_meta"]["counts"]["cuenta_a"]
    return int(ca[POSITIVE]), int(next(val for key, val in ca.items() if key != POSITIVE))


# ── main ────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    args = parser.parse_args()
    root = Path(args.root).resolve() if args.root else HERE.parent
    if not (root / "data" / "07_inclusion_packages").is_dir():
        sys.exit(f"{root}/data/07_inclusion_packages not found")
    out = root / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)

    d1, p1 = load(root, "v1")
    d2, p2 = load(root, "v2")
    run = Run("strata_v2_comparison", __file__, out, {}, params={"commits": COMMITS},
              inputs={f"{v}_{k}": input_info(path) for v, p in (("v1", p1), ("v2", p2)) for k, path in p.items()})
    metas = {"strata_relations v1": d1["sr_meta"], "strata_relations v2": d2["sr_meta"],
             "y1 v1": d1["y1_meta"], "y1 v2": d2["y1_meta"], "y2 v1": d1["sua_meta"], "y2 v2": d2["sua_meta"]}
    run.check("Las salidas que se comparan terminaron con status ok", all(m.get("status") == "ok" for m in metas.values()),
              ", ".join(f"{k}: {m.get('status')}" for k, m in metas.items()))
    e1, e2 = d1["edges"], d2["edges"]
    k = len(e1)
    run.check("Las dos versiones tienen el mismo número de tramos", len(e2) == k, f"{k} y {len(e2)}")
    r1, r2 = ranges(e1), ranges(e2)
    rows = []

    # 1. population and cuts
    S = "1. Población y cortes"
    rows.append(row(S, "población de la compañera", POP_DEF["v1"], POP_DEF["v2"]))
    rows.append(row(S, "cortes (6 tramos, con pico)", ", ".join(map(str, e1)), ", ".join(map(str, e2))))
    pop_n = {v: {pc: strata_n(d["comp"], *pc) for pc in (("G1", "base"), ("G3", "a"))} for v, d in (("v1", d1), ("v2", d2))}
    for t in range(1, k + 1):
        rows.append(row(S, f"tramo {t}: rango de Fan-In", r1[t - 1], r2[t - 1]))
        rows.append(row(S, f"tramo {t}: paquetes de su población (G1, base)",
                        pop_n["v1"][("G1", "base")].get(t), pop_n["v2"][("G1", "base")].get(t)))
        rows.append(row(S, f"tramo {t}: paquetes de G3 (a), los mismos en las dos versiones",
                        pop_n["v1"][("G3", "a")].get(t), pop_n["v2"][("G3", "a")].get(t)))
    for v, d in (("v1", d1), ("v2", d2)):
        for pop in ("G1", "G3"):
            col = "base" if pop == "G1" else "a"
            run.check(f"{v}: {pop} ({col}) por tramo suma lo de alineacion.csv",
                      sum(pop_n[v][(pop, col)].values()) == alin_value(d["alin"], pop, col, "paquetes"),
                      n_es(sum(pop_n[v][(pop, col)].values())))

    # 2. alignment columns
    S = "2. Columnas de alineación"
    for field in ("paquetes", "salen", "cambian_de_tramo", "suben"):
        rows += keyed_rows(S, d1["alin"], d2["alin"], ("poblacion", "columna"), field,
                           lambda r, f=field: f"{r['poblacion']} {r['columna']}: {f}", norm=as_int)
    same_g3 = all(alin_value(d1["alin"], "G3", c, "paquetes") == alin_value(d2["alin"], "G3", c, "paquetes")
                  for c in ("base", "a", "b", "c"))
    run.check("G3 tiene el mismo número de paquetes en las dos versiones en las columnas base, (a), (b) y (c)", same_g3)
    pwf = root / "data" / "07_inclusion_packages" / "population_with_families.parquet"
    if pwf.exists():
        p = pd.read_parquet(pwf, columns=["name", "scope_size", "fan_in", "fan_in_external"])
        g = p[p["scope_size"] < 2]
        same_set = set(g.loc[g["fan_in"] > 0, "name"]) == set(g.loc[g["fan_in_external"] > 0, "name"])
        same_f = bool((g["fan_in"] == g["fan_in_external"]).all())
        run.check("Sin familia (scope_size < 2), fan_in_external = fan_in en todos los paquetes, así que G3 base es el "
                  "mismo conjunto en las dos versiones", same_set and same_f,
                  f"{n_es(int((g['fan_in'] > 0).sum()))} paquetes con Fan-In > 0")
        del p, g

    # 3. samples
    S = "3. Muestras"
    ms = {}
    for v, d in (("v1", d1), ("v2", d2)):
        t = pd.to_numeric(d["muestra"]["tramo"]).astype(int)
        ms[v] = t.value_counts().to_dict()
        pos_y1 = int(d["y1_comp"].loc[d["y1_comp"]["muestra"] == POSITIVE, "paquetes"].sum())
        run.check(f"{v}: la muestra con Fan-In > 0 tiene los mismos paquetes en strata_relations y en y1",
                  len(d["muestra"]) == pos_y1, f"{n_es(len(d['muestra']))} y {n_es(pos_y1)}")
    for t in range(1, k + 1):
        rows.append(row(S, f"Fan-In > 0, tramo {t}", ms["v1"].get(t, 0), ms["v2"].get(t, 0)))
    rows.append(row(S, "Fan-In > 0, total", len(d1["muestra"]), len(d2["muestra"])))
    common_pos = len(set(d1["muestra"]["name"]) & set(d2["muestra"]["name"]))
    z1 = set(d1["pk"].loc[d1["pk"]["muestra"] != POSITIVE, "name"])
    z2 = set(d2["pk"].loc[d2["pk"]["muestra"] != POSITIVE, "name"])
    rows.append(row(S, "Fan-In > 0, paquetes que están en las dos versiones", common_pos, common_pos, continuous=True))
    rows.append(row(S, "sin Fan-In y con código, total", len(z1), len(z2)))
    rows.append(row(S, "sin Fan-In y con código, paquetes que están en las dos versiones", len(z1 & z2), len(z1 & z2),
                    continuous=True))

    # 4. sensitivity of the strata to the clean Fan-In (alignment (a))
    S = "4. Sensibilidad (a)"
    out1, down1 = sample_a(d1["muestra"])
    out2, down2 = sample_a(d2["muestra"])
    ext_tot = d2["ext_pop"][d2["ext_pop"]["tramo"].astype(str) == "total"].iloc[0]
    extm_tot = d2["ext_m"][d2["ext_m"]["tramo"].astype(str) == "total"].iloc[0]
    rows.append(row(S, "población G1: salen (v1: Fan-In limpio 0; v2: externo en A = 0)",
                    alin_value(d1["alin"], "G1", "a", "salen"), alin_value(d2["alin"], "G1", "a", "salen")))
    rows.append(row(S, "población G1: bajan de tramo", alin_value(d1["alin"], "G1", "a", "cambian_de_tramo"),
                    alin_value(d2["alin"], "G1", "a", "cambian_de_tramo")))
    for t in range(1, k + 1):
        rows.append(row(S, f"muestra, tramo {t}: salen", out1.get(t, 0), out2.get(t, 0)))
        rows.append(row(S, f"muestra, tramo {t}: bajan", down1.get(t, 0), down2.get(t, 0)))
    rows.append(row(S, "muestra: salen", sum(out1.values()), sum(out2.values())))
    rows.append(row(S, "muestra: bajan", sum(down1.values()), sum(down2.values())))
    run.check("v2: la columna (a) de G1 reproduce la población de AA.4 (salen = externo en A 0; cambian = bajan)",
              alin_value(d2["alin"], "G1", "a", "salen") == int(ext_tot["externo_A_0"]) and
              alin_value(d2["alin"], "G1", "a", "cambian_de_tramo") == int(ext_tot["bajan"]),
              f"{n_es(int(ext_tot['externo_A_0']))} y {n_es(int(ext_tot['bajan']))}")
    run.check("v2: la muestra de strata_relations_v2 reproduce la muestra de AA.4",
              sum(out2.values()) == int(extm_tot["externo_A_0"]) and sum(down2.values()) == int(extm_tot["bajan"]),
              f"salen {n_es(sum(out2.values()))}, bajan {n_es(sum(down2.values()))}")

    # 5. use groups
    S = "5. Grupos de uso (y1)"
    g1, z1n = group_counts(d1["y1_comp"])
    g2, z2n = group_counts(d2["y1_comp"])
    for t in range(1, k + 1):
        for g, lab in GROUPS:
            rows.append(row(S, f"tramo {t}: {lab}", g1.get((t, g), 0), g2.get((t, g), 0)))
    for g, lab in GROUPS:
        rows.append(row(S, f"total: {lab}", sum(n for (t, gg), n in g1.items() if gg == g),
                        sum(n for (t, gg), n in g2.items() if gg == g)))
    run.check("La suma de los grupos de y1 es la muestra con Fan-In > 0",
              sum(g1.values()) == len(d1["muestra"]) and sum(g2.values()) == len(d2["muestra"]),
              f"v1 {n_es(sum(g1.values()))}, v2 {n_es(sum(g2.values()))}")

    # 6. accounts and C2
    S = "6. Cuentas y C2"
    cov1, cov2 = account_coverage(d1, "v1"), account_coverage(d2, "v2")
    rows.append(row(S, "Fan-In > 0: paquetes con cuenta", int(cov1[0][0]), int(cov2[0][0])))
    rows.append(row(S, "sin Fan-In y con código: paquetes con cuenta", int(cov1[1][0]), int(cov2[1][0])))
    ca1, ca2 = cuenta_a_totals(d1), cuenta_a_totals(d2)
    rows.append(row(S, "cuenta A: paquetes en la muestra con Fan-In > 0", ca1[0], ca2[0]))
    rows.append(row(S, "cuenta A: paquetes en la muestra sin Fan-In", ca1[1], ca2[1]))
    capt = {}
    for v, d in (("v1", d1), ("v2", d2)):
        pk = d["pk"][d["pk"]["muestra"] == POSITIVE]
        capt[v] = pd.to_numeric(pk.loc[pk["es_cuenta_a"].astype(bool), "tramo"]).astype(int).value_counts().to_dict()
    for t in range(1, k + 1):
        rows.append(row(S, f"cuenta A: paquetes en el tramo {t}", capt["v1"].get(t, 0), capt["v2"].get(t, 0)))
    ca_csv = {int(r["tramo"]): int(r["cuenta_a"]) for _, r in d2["cuenta_a"].iterrows()}
    run.check("v2: la cuenta A por tramo de paquetes.parquet es la de cuenta_a_por_tramo.csv, y suma su total",
              all(capt["v2"].get(t, 0) == ca_csv.get(t, 0) for t in range(1, k + 1)) and
              sum(ca_csv.values()) == ca2[0], ", ".join(n_es(ca_csv.get(t, 0)) for t in range(1, k + 1)))
    run.check("v1: la cuenta A por tramo suma su total", sum(capt["v1"].values()) == ca1[0], n_es(ca1[0]))
    c2a, c2b = d1["c2"].copy(), d2["c2"].copy()
    for c2 in (c2a, c2b):
        c2["tramo"] = c2["tramo"].astype(str)
    for col in C2_COLS:
        rows += keyed_rows(S, c2a, c2b, ("tramo",), col, lambda r, c=col: f"C2 (3c y 2c), {r['tramo']}: {c}",
                           norm=as_int)
    whole = d2["c2d"][d2["c2d"]["tramo"].astype(str) == "muestra entera"].iloc[0]
    for col in C2_COLS:
        rows.append(row(S, f"C2 con las descargas, muestra entera: {col}", None, as_int(whole[col])))
    for v, c2 in (("v1", c2a), ("v2", c2b)):
        w = c2[c2["tramo"] == "muestra entera"].iloc[0]
        run.check(f"{v}: en C2, con cuenta + sin cuenta = muestra",
                  int(w["con_cuenta"]) + int(w["sin_cuenta"]) == int(w["muestra"]), n_es(int(w["muestra"])))

    # 7. readings of strata_relations
    S = "7. Lecturas por tramo (strata_relations)"
    vl = {}
    for d in (d1, d2):
        for key in ("entre", "dentro"):
            vl.update(zip(d[key]["variable"], d[key]["etiqueta"]))
    rows += keyed_rows(S, d1["la"], d2["la"], ("poblacion", "de", "a"), "importa",
                       lambda r: f"L-A {r['poblacion']} {r['de']} → {r['a']}: importa")
    for col, name in (("LB_n_versions", "L-B frente a Versiones"), ("LB_fan_in_dev", "L-B frente a Dependientes de desarrollo"),
                      ("lectura_LC", "L-C")):
        rows += keyed_rows(S, d1["entre"], d2["entre"], ("poblacion", "columna", "variable"), col,
                           lambda r, n=name: f"{n}: {r['poblacion']} {r['columna']}, {vl.get(r['variable'], r['variable'])}")
    rows += keyed_rows(S, d1["dentro"], d2["dentro"], ("poblacion", "columna", "eje", "variable"), "LD",
                       lambda r: f"L-D: {r['poblacion']} {r['columna']}, {vl.get(r['variable'], r['variable'])} "
                                 f"con {r['eje']}")
    S = "7b. Cifras por tramo (dato)"
    ent1, ent2 = num(d1["entre"], ["eps2"]), num(d2["entre"], ["eps2"])
    rows += keyed_rows(S, ent1, ent2, ("poblacion", "columna", "variable"), "eps2",
                       lambda r: f"épsilon²: {r['poblacion']} {r['columna']}, {vl.get(r['variable'], r['variable'])}",
                       continuous=True)
    den1, den2 = num(d1["dentro"], ["rho_combinado_n"]), num(d2["dentro"], ["rho_combinado_n"])
    rows += keyed_rows(S, den1, den2, ("poblacion", "columna", "eje", "variable"), "rho_combinado_n",
                       lambda r: f"ρ combinado (n − 3): {r['poblacion']} {r['columna']}, "
                                 f"{vl.get(r['variable'], r['variable'])} con {r['eje']}", continuous=True)

    # 8. readings of the sample characterization (y2)
    S = "8. Lecturas de la caracterización (y2)"
    for code, name in READINGS:
        c1, c2_ = d1["sua_meta"]["counts"][code], d2["sua_meta"]["counts"][code]
        for var in VARIANTS:
            rows.append(row(S, f"{name}, {var}: lectura", reading_key(c1[var][0]), reading_key(c2_[var][0])))
            rows.append(row(S, f"{name}, {var}: métricas", int(c1[var][1]), int(c2_[var][1])))
        rows.append(row(S, f"{name}: lectura final", reading_key(c1["final"]), reading_key(c2_["final"])))
    rows += keyed_rows(S, d1["robust"], d2["robust"], ("lectura", "variante"), "global",
                       lambda r: f"robustez {r['lectura']}, {r['variante']}: lectura", norm=reading_key)
    rows += keyed_rows(S, d1["robust"], d2["robust"], ("lectura", "variante"), "frente_a_la_principal",
                       lambda r: f"robustez {r['lectura']}, {r['variante']}: frente a la principal")
    S = "8b. Por métrica (y2)"
    rows += keyed_rows(S, d1["lu1"], d2["lu1"], ("variante", "metrica"), "lectura",
                       lambda r: f"L-U1 {r['variante']}, {METRIC.get(r['metrica'], r['metrica'])}")
    rows += keyed_rows(S, d1["icc"], d2["icc"], ("agrupacion", "metrica"), "se_agrupa",
                       lambda r: f"ICC {r['agrupacion']}, {METRIC.get(r['metrica'], r['metrica'])}: se agrupa")
    rows += keyed_rows(S, d1["l0m"], d2["l0m"], ("variante", "metrica"), "mas_cerca",
                       lambda r: f"L-0 {r['variante']}, {METRIC.get(r['metrica'], r['metrica'])}: más cerca de")
    S = "8c. Cifras por métrica (dato)"
    for df_key, keys, col, lab in (("lu1", ("variante", "metrica"), "delta_n", "δ ponderado (L-U1)"),
                                   ("icc", ("agrupacion", "metrica"), "icc", "ICC"),
                                   ("l0m", ("variante", "metrica"), "delta_interno", "δ frente al interno (L-0)"),
                                   ("l0m", ("variante", "metrica"), "delta_externo", "δ frente al externo (L-0)")):
        a, b = num(d1[df_key], [col]), num(d2[df_key], [col])
        rows += keyed_rows(S, a, b, keys, col,
                           lambda r, lb=lab, ks=keys: f"{lb}: {r[ks[0]]}, {METRIC.get(r[ks[1]], r[ks[1]])}",
                           continuous=True)

    comp = pd.DataFrame(rows, columns=["seccion", "elemento", "v1", "v2", "estado"])
    run.check("Cada fila tiene un estado válido", bool(comp["estado"].isin(STATES).all()), n_es(len(comp)))
    run.check("Ningún elemento se repite dentro de su sección", not comp.duplicated(["seccion", "elemento"]).any())
    comp.to_csv(out / "comparacion.csv", index=False, encoding="utf-8")
    summ = summary(rows)
    run.counts = {"filas": len(comp), "por_estado": comp["estado"].value_counts().to_dict(),
                  "g3_mismos_tamanos": same_g3, "en_comun_fanin_pos": common_pos, "en_comun_sin_fanin": len(z1 & z2)}

    atomic_write_text(out / "reporte.md", report(comp, summ, d1, d2, r1, r2, pop_n, ms, (out1, down1, out2, down2),
                                                 (g1, g2, z1n, z2n), (cov1, cov2, ca1, ca2, capt), common_pos,
                                                 len(z1 & z2), same_g3, run))
    finish(run)


# ── report ──────────────────────────────────────────────────────────────
def fmt(v):
    if isna(v):
        return "—"
    if isinstance(v, (bool, np.bool_)):
        return "sí" if v else "no"
    if isinstance(v, numbers.Integral):
        return n_es(int(v))
    if isinstance(v, numbers.Real):
        return d_es(float(v), 3)
    return str(v)


def pick(comp, seccion, elemento):
    r = comp[(comp["seccion"] == seccion) & (comp["elemento"] == elemento)]
    return (None, None, None) if r.empty else (r.iloc[0]["v1"], r.iloc[0]["v2"], r.iloc[0]["estado"])


def report(comp, summ, d1, d2, r1, r2, pop_n, ms, sens, groups, accts, common_pos, common_zero, same_g3, run):
    k = len(r1)
    out1, down1, out2, down2 = sens
    g1, g2, z1n, z2n = groups
    cov1, cov2, ca1, ca2, capt = accts
    L = ["# Versión anterior (3e35e2c) frente a versión final (8d2c652) de tu compañera\n", LABEL + "\n",
         "**Qué cambió en lo suyo:** la población pasa del Fan-In del registro a `fan_in_external` (sin el uso por "
         "su familia); los cortes, por eso; las dos muestras se sortearon de nuevo; los `.d.ts` ya no se miden. **Qué "
         "cambió en lo nuestro:** \"interno\" y \"externo\" se miden ahora sin la familia (en v1, \"interno\" incluía "
         "el uso por la familia), y la columna (a) es el externo en A en vez del Fan-In limpio.\n",
         "## Resumen por sección\n",
         md_table(["Sección"] + [s.capitalize() for s in STATES],
                  [[s] + [n_es(summ.loc[s, c]) for c in STATES] for s in summ.index]),
         "\"Dato\" son cifras continuas, que siempre difieren un poco; la tabla completa, fila por fila, está en "
         "`comparacion.csv`.\n",
         "## 1. Población y cortes\n",
         md_table(["Tramo", "v1: Fan-In del registro", "v1: paquetes (G1)", "v2: Fan-In externo", "v2: paquetes (G1)",
                   "G3 (a), v1", "G3 (a), v2"],
                  [[t, r1[t - 1], n_es(pop_n["v1"][("G1", "base")].get(t)), r2[t - 1],
                    n_es(pop_n["v2"][("G1", "base")].get(t)), n_es(pop_n["v1"][("G3", "a")].get(t)),
                    n_es(pop_n["v2"][("G3", "a")].get(t))] for t in range(1, k + 1)] +
                  [["**Total**", "", n_es(sum(pop_n["v1"][("G1", "base")].values())), "",
                    n_es(sum(pop_n["v2"][("G1", "base")].values())), n_es(sum(pop_n["v1"][("G3", "a")].values())),
                    n_es(sum(pop_n["v2"][("G3", "a")].values()))]]),
         ("G3 tiene el mismo número de paquetes en las dos versiones, en las columnas base, (a), (b) y (c)" if same_g3
          else "**G3 no tiene el mismo número de paquetes en las dos versiones**") +
         ": sin familia, `fan_in_internal` es 0, así que el Fan-In externo es el Fan-In del registro y el externo en "
         "A es el Fan-In limpio (ver las verificaciones). **En G3, lo que cambia entre versiones se debe solo a los "
         "cortes.**\n",
         "## 2. Muestras\n",
         md_table(["Tramo", "Fan-In > 0, v1", "Fan-In > 0, v2"],
                  [[t, n_es(ms["v1"].get(t, 0)), n_es(ms["v2"].get(t, 0))] for t in range(1, k + 1)] +
                  [["**Total**", n_es(sum(ms["v1"].values())), n_es(sum(ms["v2"].values()))]]),
         f"Paquetes en las dos muestras con Fan-In > 0: {n_es(common_pos)}. En las dos muestras sin Fan-In y con "
         f"código ({n_es(z1n)} y {n_es(z2n)}): {n_es(common_zero)}.\n",
         "## 3. Sensibilidad de los tramos a la columna (a)\n",
         "v1: Fan-In limpio. v2: externo en A (AA.4). \"Salen\" pasarían al grupo sin Fan-In; \"bajan\" cambian a un "
         "tramo más bajo. Ningún paquete sube en ninguna de las dos.\n",
         md_table(["", "v1", "v2"],
                  [["Población G1: salen", fmt(pick(comp, "4. Sensibilidad (a)",
                                                    "población G1: salen (v1: Fan-In limpio 0; v2: externo en A = 0)")[0]),
                    fmt(pick(comp, "4. Sensibilidad (a)",
                             "población G1: salen (v1: Fan-In limpio 0; v2: externo en A = 0)")[1])],
                   ["Población G1: bajan", fmt(pick(comp, "4. Sensibilidad (a)", "población G1: bajan de tramo")[0]),
                    fmt(pick(comp, "4. Sensibilidad (a)", "población G1: bajan de tramo")[1])]] +
                  [[f"Muestra, tramo {t}: salen / bajan", f"{n_es(out1.get(t, 0))} / {n_es(down1.get(t, 0))}",
                    f"{n_es(out2.get(t, 0))} / {n_es(down2.get(t, 0))}"] for t in range(1, k + 1)] +
                  [["**Muestra: salen / bajan**", f"{n_es(sum(out1.values()))} / {n_es(sum(down1.values()))}",
                    f"{n_es(sum(out2.values()))} / {n_es(sum(down2.values()))}"]]),
         "## 4. Grupos de uso en la muestra con Fan-In > 0\n",
         "El significado cambió: en v1, \"interno\" es \"usado solo por su familia o su autor\"; en v2, \"usado fuera "
         "de su familia solo por su propia cuenta\".\n",
         md_table(["Tramo"] + [f"{lab.split(' (')[0]}, {v}" for _, lab in GROUPS for v in ("v1", "v2")],
                  [[t] + [n_es(gg.get((t, g), 0)) for g, _ in GROUPS for gg in (g1, g2)] for t in range(1, k + 1)] +
                  [["**Total**"] + [n_es(sum(n for (t, x), n in gg.items() if x == g)) for g, _ in GROUPS
                                    for gg in (g1, g2)]]),
         "\"Fuera\": Fan-In limpio 0 en v1; externo en A = 0 en v2.\n",
         "## 5. Cuentas y C2\n",
         md_table(["", "v1", "v2"],
                  [["Fan-In > 0: paquetes con cuenta", f"{n_es(cov1[0][0])} de {n_es(cov1[0][1])}",
                    f"{n_es(cov2[0][0])} de {n_es(cov2[0][1])}"],
                   ["Sin Fan-In y con código: paquetes con cuenta", f"{n_es(cov1[1][0])} de {n_es(cov1[1][1])}",
                    f"{n_es(cov2[1][0])} de {n_es(cov2[1][1])}"],
                   ["Cuenta A en la muestra con Fan-In > 0", n_es(ca1[0]), n_es(ca2[0])],
                   ["Cuenta A en la muestra sin Fan-In", n_es(ca1[1]), n_es(ca2[1])]] +
                  [[f"Cuenta A en el tramo {t}", n_es(capt["v1"].get(t, 0)), n_es(capt["v2"].get(t, 0))]
                   for t in range(1, k + 1)] +
                  [[f"C2 (3c y 2c), muestra entera: {c}",
                    fmt(pick(comp, "6. Cuentas y C2", f"C2 (3c y 2c), muestra entera: {c}")[0]),
                    fmt(pick(comp, "6. Cuentas y C2", f"C2 (3c y 2c), muestra entera: {c}")[1])] for c in C2_COLS]),
         "v1 toma la cobertura de y1 (corrido después de E4); v2, la de y2 (corrido después de AA.6). C2 usa solo 3c y "
         "2c en las dos versiones; la fila con las descargas de v2 está en `comparacion.csv`.\n",
         "## 6. Lecturas por tramo (strata_relations)\n"]
    s7 = comp[comp["seccion"] == "7. Lecturas por tramo (strata_relations)"].copy()
    s7["lectura"] = s7["elemento"].str.extract(r"^(L-[A-D])")[0]
    tab =s7.groupby(["lectura", "estado"]).size().unstack(fill_value=0).reindex(columns=list(STATES), fill_value=0)
    s7["pob"] = s7["elemento"].str.extract(r"\b(G1|G3|P2) (?:base|a|b|c|c_sin_b)\b")[0]
    both = s7[s7["estado"].isin(("igual", "cambia"))]
    per_pop = []
    for pop in ("G3", "P2", "G1"):
        cells = []
        for lec in ("L-B", "L-C", "L-D"):
            x = both[(both["pob"] == pop) & (both["lectura"] == lec)]
            cells.append(f"{n_es(int((x['estado'] == 'cambia').sum()))} de {n_es(len(x))}")
        per_pop.append([pop] + cells)
    p2a = (alin_value(d1["alin"], "P2", "a", "paquetes"), alin_value(d2["alin"], "P2", "a", "paquetes"))
    L += [md_table(["Lectura"] + [s.capitalize() for s in STATES],
                   [[i] + [n_es(tab.loc[i, c]) for c in STATES] for i in tab.index]),
          "Por población (lecturas que cambian, de las que existen en las dos versiones):\n",
          md_table(["Población", "L-B", "L-C", "L-D"], per_pop),
          "En G3, las cuatro columnas tienen los mismos paquetes y el mismo Fan-In en las dos versiones, así que sus "
          "cambios vienen solo de los cortes. En P2 y G1 cambian también los paquetes de cada columna (por ejemplo, P2 "
          f"(a) tiene {n_es(p2a[0])} paquetes en v1 y {n_es(p2a[1])} en v2). La columna `c_sin_b` ((c) sin (b)) solo se "
          "calculó en v1.\n",
          "**Lecturas que cambian en G3** (los mismos paquetes; cambian solo los cortes):\n"]
    g3 = s7[(s7["estado"] == "cambia") & (s7["pob"] == "G3") & ~s7["elemento"].str.startswith("L-A")]
    L += [md_table(["Lectura", "v1", "v2"], [[r["elemento"], fmt(r["v1"]), fmt(r["v2"])] for _, r in g3.iterrows()])
          if len(g3) else "Ninguna.\n"]
    la = s7[s7["lectura"] == "L-A"]
    L += ["**L-A (si una columna de alineación importa):**\n",
          md_table(["Paso", "v1", "v2", "Estado"], [[r["elemento"].replace("L-A ", "").replace(": importa", ""),
                                                    fmt(r["v1"]), fmt(r["v2"]), r["estado"]] for _, r in la.iterrows()]),
          "## 7. Lecturas de la caracterización de las muestras (y2)\n",
          "La lectura de L-0 se compara sin el nombre del grupo que la versión final agregó a su texto "
          "(\"los paquetes sin Fan-In y con código ...\").\n"]
    s8 = comp[comp["seccion"] == "8. Lecturas de la caracterización (y2)"]
    gl = []
    for _, name in READINGS:
        for var in VARIANTS:
            lv1, lv2, st = pick(comp, "8. Lecturas de la caracterización (y2)", f"{name}, {var}: lectura")
            n1, n2, _ = pick(comp, "8. Lecturas de la caracterización (y2)", f"{name}, {var}: métricas")
            gl.append([name, var, f"{lv1} ({fmt(n1)} de 5)", f"{lv2} ({fmt(n2)} de 5)", st])
        f1, f2, st = pick(comp, "8. Lecturas de la caracterización (y2)", f"{name}: lectura final")
        gl.append([f"**{name}**", "**final (ajuste 1)**", f"**{f1}**", f"**{f2}**", f"**{st}**"])
    L += [md_table(["Lectura", "Variante", "v1", "v2", "Estado"], gl),
          "Para L-0, \"métricas\" cuenta las que quedan más cerca del interno.\n",
          "**Robustez:**\n",
          md_table(["Robustez", "v1", "v2", "Estado"],
                   [[r["elemento"].replace("robustez ", ""), fmt(r["v1"]), fmt(r["v2"]), r["estado"]]
                    for _, r in s8[s8["elemento"].str.startswith("robustez")].iterrows()]),
          "**Por métrica (principal):**\n"]
    pm = []
    for m in ("loc", "n_files", "edges_per_file", "coupled_files_pct", "instability_mean"):
        lab = METRIC[m]
        u = pick(comp, "8b. Por métrica (y2)", f"L-U1 principal, {lab}")
        du = pick(comp, "8c. Cifras por métrica (dato)", f"δ ponderado (L-U1): principal, {lab}")
        kc = pick(comp, "8b. Por métrica (y2)", f"ICC cuenta, {lab}: se agrupa")
        ki = pick(comp, "8c. Cifras por métrica (dato)", f"ICC: cuenta, {lab}")
        ka = pick(comp, "8b. Por métrica (y2)", f"ICC cuenta, sin la cuenta A, {lab}: se agrupa")
        kai = pick(comp, "8c. Cifras por métrica (dato)", f"ICC: cuenta, sin la cuenta A, {lab}")
        sc = pick(comp, "8b. Por métrica (y2)", f"ICC scope, {lab}: se agrupa")
        z = pick(comp, "8b. Por métrica (y2)", f"L-0 principal, {lab}: más cerca de")
        zi = pick(comp, "8c. Cifras por métrica (dato)", f"δ frente al interno (L-0): principal, {lab}")
        ze = pick(comp, "8c. Cifras por métrica (dato)", f"δ frente al externo (L-0): principal, {lab}")
        for i, v in ((0, "v1"), (1, "v2")):
            pm.append([lab if i == 0 else "", v, f"{fmt(u[i])} (δ {fmt(du[i])})",
                       f"{fmt(ki[i])} ({fmt(kc[i])})", f"{fmt(kai[i])} ({fmt(ka[i])})", fmt(sc[i]),
                       f"{fmt(z[i])} (δ {fmt(zi[i])} / {fmt(ze[i])})"])
    L += [md_table(["Métrica", "Versión", "L-U1: interno frente a externo", "ICC por cuenta (se agrupa)",
                    "ICC sin la cuenta A (se agrupa)", "Scope: se agrupa",
                    "L-0: más cerca de (δ frente al interno / externo)"], pm),
          run.checks_md()]
    return "\n".join(L)


if __name__ == "__main__":
    main()
