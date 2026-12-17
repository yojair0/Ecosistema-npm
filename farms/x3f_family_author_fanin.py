#!/usr/bin/env python3
"""
x3f_family_author_fanin.py -- EXPLORATORY, OUTSIDE PROTOCOL v1: changes no decision.
Extension of x3 to G1 (with families).

Splits the clean Fan-In of every G1 package (P1 = G3 and P2 = family packages) by who its
dependents are. For each production edge dependent n -> package t, in this order:

  misma_familia       n has the same scope as t (the family is seen in the name, no account needed)
  mismo_autor_fuera   not the same scope; both accounts observed and equal
  otros               not the same scope; both accounts observed and different
  no_se_sabe          not the same scope; at least one account not observed

Accounts (_npmUser of the snapshot version) come from stage 3c (G3 and its dependents) and from
the G1 extension's step 2c (P2 and the other dependents of G1). The four parts add up to
fan_in_clean. In P1 the family part must be 0 and the other three must reproduce x3 exactly.

The reading is fixed below (READING) before running; it is descriptive. The reading that decides
is A1 of x5 (frozen in x5's lecturas_fijadas.md).

Input : <out_dir>/02_signals/signals.parquet, 03c_npm_user/npm_user.parquet,
        g1_extension/2c_npm_user/npm_user.parquet, data/exploration/fanin_explain (x3), data/pasada2
Output: data/exploration/fanin_explain/x3_familias/reporte.md, por_tipo.csv, por_tramo.csv,
        por_anio.csv, fanin_familia_autor.parquet, run_metadata.json

    python farms/x3f_family_author_fanin.py [--root PATH]
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

import g1_common as G
from common import (Run, atomic_parquet, atomic_write_text, band_index, band_labels, base_parser, d_es, finish,
                    input_info, load_config, md_table, n_es, p_es, paths, read_run_metadata, require_stage,
                    resolve_root, verify_protocol)

X3_SUB = Path("data") / "exploration" / "fanin_explain"
OUT_SUB = X3_SUB / "x3_familias"
PARTS = (("misma_familia", "Misma familia"), ("mismo_autor_fuera", "Mismo autor fuera de la familia"),
         ("otros", "Otros"), ("no_se_sabe", "No se sabe"))
LABEL = ("Exploratorio, fuera del protocolo v1: no cambia ninguna decisión. Extensión de x3 a G1 (con familias).")

READING = """\
## Lectura fijada antes de correr (descriptiva)

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** La lectura que decide es A1 de x5, ya congelada
en `x5_autor_confirmacion/lecturas_fijadas.md`; esta es solo descriptiva. La referencia es G3 (P1), calculada en esta
misma corrida; no hay umbrales convencionales.

- **"P2 depende más de su familia y de su autor que G3"** si se cumplen las dos: (1) la parte "otros" del Fan-In total
  de P2 es menor que la de G3, y (2) el % de paquetes de P2 con Fan-In "otros" ≥ 1 es menor que el de G3.
- Si se cumple solo una: **"mixto"** (se dice cuál).
- Si no se cumple ninguna: **"P2 no depende más de su familia y de su autor que G3"**.

Se informan las dos medidas: la parte del Fan-In total y lo que pasa por paquete (en x3, la medida sobre el total
escondía lo que pasaba en cada paquete).
"""


def scope_of(names):
    s = pd.Series(names, dtype=object)
    return np.where(s.str.startswith("@"), s.str.split("/").str[0], "").astype(object)


def split_parts(src, dst, scope_code, acc_code, n):
    """The four parts of the Fan-In of every package (in the order of the docstring)."""
    ss, sd = scope_code[src], scope_code[dst]
    fam = (ss >= 0) & (ss == sd)
    cs, cd = acc_code[src], acc_code[dst]
    known = (cs >= 0) & (cd >= 0)
    same = ~fam & known & (cs == cd)
    other = ~fam & known & (cs != cd)
    unk = ~fam & ~known
    return {k: np.bincount(dst, weights=m, minlength=n).astype(np.int64)
            for k, m in (("misma_familia", fam), ("mismo_autor_fuera", same), ("otros", other), ("no_se_sabe", unk))}


def only_family_or_author(g):
    col = pd.Series(pd.NA, index=g.index, dtype="boolean")
    col[((g["otros"] == 0) & (g["no_se_sabe"] == 0)).to_numpy()] = True
    col[(g["otros"] >= 1).to_numpy()] = False
    return col


def summarize(g, key):
    rows = []
    for k, sub in g.groupby(key, sort=True):
        tot = int(sub["f"].sum())
        row = {key: k, "paquetes": len(sub), "fan_in_total": tot}
        for c, _ in PARTS:
            row[f"parte_{c}"] = sub[c].sum() / tot if tot else np.nan
        own = (sub["misma_familia"] + sub["mismo_autor_fuera"]) / sub["f"]
        row["mediana_parte_familia_o_autor"] = float(own.median())
        # share of ALL packages (the "not known" ones count in the denominator, never as yes)
        row["pct_solo_familia_o_autor"] = float(sub["solo_familia_o_autor"].fillna(False).astype(bool).mean())
        row["pct_con_otros"] = float((sub["otros"] >= 1).mean())
        rows.append(row)
    return pd.DataFrame(rows)


def reading(p2, p1):
    c1 = p2["parte_otros"] < p1["parte_otros"]
    c2 = p2["pct_con_otros"] < p1["pct_con_otros"]
    if c1 and c2:
        return "P2 depende más de su familia y de su autor que G3"
    if c1 or c2:
        return "mixto (se cumple " + ("la parte del Fan-In total" if c1 else "el % de paquetes") + ")"
    return "P2 no depende más de su familia y de su autor que G3"


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    for st in ("02_signals", "03c_npm_user"):
        require_stage(root, cfg, st)
    base = Path(root) / cfg["out_dir"]
    m2c = read_run_metadata(base / G.EXT / "2c_npm_user")
    if m2c is None or m2c.get("status") != "ok":
        raise SystemExit("G1 step 2c (g1_2c_npm_user.py) must have status ok first.")
    m3 = read_run_metadata(Path(root) / X3_SUB)
    if m3 is None or m3.get("status") != "ok":
        raise SystemExit("x3 (x3_same_author_fanin.py) must have status ok first.")
    out = Path(root) / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    P = paths(root)
    run = Run("x3f_family_author_fanin", __file__, out, protocol, params={"exploratory": True, "label": LABEL},
              inputs={"pass2": input_info(P["pass2"])})

    sig, src, dst = G.universe(root, cfg, run)
    names = sig["name"].to_numpy()
    nA = len(names)
    frames = []
    for label, path in (("3c", base / "03c_npm_user" / "npm_user.parquet"),
                        ("2c", base / G.EXT / "2c_npm_user" / "npm_user.parquet")):
        nu = pd.read_parquet(path, columns=["name", "status", "publisher"])
        frames.append(nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]].assign(fuente=label))
    acc = pd.concat(frames, ignore_index=True)
    both = acc[acc.duplicated("name", keep=False)]
    same = both.groupby("name")["publisher"].nunique().le(1).all() if len(both) else True
    run.check("Un paquete que está en 3c y en 2c tiene la misma cuenta en las dos", bool(same),
              f"{n_es(both['name'].nunique())} paquetes en las dos")
    acc = acc.drop_duplicates("name")
    pub = sig[["name"]].merge(acc[["name", "publisher"]], on="name", how="left")["publisher"]
    acc_code = pd.Series(pd.factorize(pub, use_na_sentinel=True)[0]).to_numpy()
    sc = scope_of(names)
    scope_code = pd.Series(pd.factorize(pd.Series(sc).replace("", np.nan), use_na_sentinel=True)[0]).to_numpy()

    parts = split_parts(src, dst, scope_code, acc_code, nA)
    typ = sig["type"].to_numpy()
    g1 = (typ == "P1") | (typ == "P2")
    g = pd.DataFrame({"name": names[g1], "tipo": typ[g1], "f": sig["f"].to_numpy()[g1],
                      **{k: v[g1] for k, v in parts.items()},
                      "scope_size": sig["scope_size"].to_numpy()[g1], "created_year": sig["created_year"].to_numpy()[g1]})
    edges = cfg["bands"]["edges"]
    labs = band_labels(edges)
    g["tramo"] = [labs[b] for b in band_index(g["f"], edges)]
    g["solo_familia_o_autor"] = only_family_or_author(g)
    total_parts = sum(g[c] for c, _ in PARTS)
    run.check("Las cuatro partes suman el Fan-In limpio en todo G1", bool((total_parts == g["f"]).all()),
              f"{n_es(len(g))} paquetes")
    p1 = g[g["tipo"] == "P1"]
    run.check("En P1 (G3), la parte de la misma familia es 0", bool((p1["misma_familia"] == 0).all()))
    x3 = pd.read_parquet(Path(root) / X3_SUB / "fanin_mismo_autor.parquet", columns=["name", "same", "other", "unknown"])
    cmp_ = p1.merge(x3, on="name", how="outer", indicator=True)
    run.check("En P1, mismo autor / otros / no se sabe reproducen exactamente x3", bool(
        (cmp_["_merge"] == "both").all() and (cmp_["mismo_autor_fuera"] == cmp_["same"]).all()
        and (cmp_["otros"] == cmp_["other"]).all() and (cmp_["no_se_sabe"] == cmp_["unknown"]).all()),
        f"{n_es(len(p1))} paquetes de P1 y {n_es(len(x3))} de x3")
    atomic_parquet(g, out / "fanin_familia_autor.parquet")

    by_type = summarize(g, "tipo")
    by_band = pd.concat([summarize(g[g["tipo"] == t], "tramo").assign(tipo=t) for t in ("P1", "P2")], ignore_index=True)
    by_band["orden"] = by_band["tramo"].map({lab: i for i, lab in enumerate(labs)})
    by_band = by_band.sort_values(["tipo", "orden"]).drop(columns="orden").reset_index(drop=True)
    by_year = pd.concat([summarize(g[g["tipo"] == t], "created_year").assign(tipo=t) for t in ("P1", "P2")],
                        ignore_index=True).rename(columns={"created_year": "anio"})
    by_type.to_csv(out / "por_tipo.csv", index=False, encoding="utf-8")
    by_band.to_csv(out / "por_tramo.csv", index=False, encoding="utf-8")
    by_year.to_csv(out / "por_anio.csv", index=False, encoding="utf-8")
    run.check("Los tipos, tramos y años suman todo G1", int(by_type["paquetes"].sum()) == len(g) ==
              int(by_band["paquetes"].sum()) == int(by_year["paquetes"].sum()))
    rp1 = by_type[by_type["tipo"] == "P1"].iloc[0]
    rp2 = by_type[by_type["tipo"] == "P2"].iloc[0]
    verdict = reading(rp2, rp1)

    # report
    def type_rows(t):
        return [[r["tipo"], n_es(r["paquetes"]), n_es(r["fan_in_total"])] + [p_es(r[f"parte_{c}"]) for c, _ in PARTS]
                + [p_es(r["mediana_parte_familia_o_autor"]), p_es(r["pct_solo_familia_o_autor"]), p_es(r["pct_con_otros"])]
                for _, r in t.iterrows()]
    head = ["Tipo", "Paquetes", "Fan-In total"] + [lab for _, lab in PARTS] + [
        "Mediana por paquete (familia o autor)", "Todo de la familia o del autor", "Con algún dependiente \"otros\""]
    band_md = [[r["tipo"], r["tramo"], n_es(r["paquetes"])] + [p_es(r[f"parte_{c}"]) for c, _ in PARTS]
               + [p_es(r["pct_solo_familia_o_autor"])] for _, r in by_band.iterrows()]
    year_md = [[r["tipo"], str(int(r["anio"])), n_es(r["paquetes"])] + [p_es(r[f"parte_{c}"]) for c, _ in PARTS]
               + [p_es(r["pct_solo_familia_o_autor"])] for _, r in by_year.iterrows()]
    n_true = int((g["solo_familia_o_autor"] == True).sum())  # noqa: E712
    n_false = int((g["solo_familia_o_autor"] == False).sum())  # noqa: E712
    n_na = int(g["solo_familia_o_autor"].isna().sum())
    col_md = []
    for t in ("P1", "P2"):
        s = g[g["tipo"] == t]["solo_familia_o_autor"]
        col_md.append([t, n_es(int((s == True).sum())), n_es(int((s == False).sum())), n_es(int(s.isna().sum()))])  # noqa: E712
    run.counts.update({"g1": len(g), "p1": len(p1), "p2": int((g["tipo"] == "P2").sum()), "verdict": verdict,
                       "solo_familia_o_autor": {"si": n_true, "no": n_false, "no_se_sabe": n_na},
                       **{f"total_{c}": int(g[c].sum()) for c, _ in PARTS}})
    L = ["# x3 con familias: de quién viene el Fan-In de G1 (exploratorio)\n",
         f"**{LABEL}** Las cuentas son las de 3c y de 2c; la familia es el scope del nombre.\n",
         READING,
         "## Resultado por tipo\n",
         md_table(head, type_rows(by_type)),
         f"**Lectura: {verdict}.** G3 (P1): parte \"otros\" {p_es(rp1['parte_otros'])}, paquetes con algún dependiente "
         f"\"otros\" {p_es(rp1['pct_con_otros'])}. P2: {p_es(rp2['parte_otros'])} y {p_es(rp2['pct_con_otros'])}.\n",
         "## Columna para A1 y para la muestra\n",
         "`fanin_familia_autor.parquet` tiene una fila por paquete de G1 con las cuatro partes y la columna "
         "`solo_familia_o_autor`: sí si todo su Fan-In viene de su familia o de su propia cuenta; no si tiene algún "
         "dependiente \"otros\"; vacío si no se puede saber (ningún \"otros\" observado y alguna cuenta no observable). "
         "El vacío nunca cuenta como \"no\".\n",
         md_table(["Tipo", "Sí", "No", "No se sabe"], col_md),
         "## Por tramo de Fan-In limpio\n",
         md_table(["Tipo", "Tramo", "Paquetes"] + [lab for _, lab in PARTS] + ["Todo de la familia o del autor"], band_md),
         "## Por año de creación\n",
         md_table(["Tipo", "Año", "Paquetes"] + [lab for _, lab in PARTS] + ["Todo de la familia o del autor"], year_md),
         "## Visto después, sin prueba\n",
         f"- **G1 completo:** {n_es(int((g['otros'] >= 1).sum()))} de {n_es(len(g))} paquetes de G1 "
         f"({p_es((g['otros'] >= 1).mean())}) tienen algún dependiente \"otros\" (ni de su familia ni de su cuenta): "
         f"{n_es(int((p1['otros'] >= 1).sum()))} de P1 y {n_es(int(((g['tipo'] == 'P2') & (g['otros'] >= 1)).sum()))} "
         "de P2. No cambia la lectura.\n",
         "## Límites\n",
         "- La familia es el scope. Una familia publicada sin scope (paquetes con un prefijo común, sin `@`) cuenta "
         "como \"mismo autor fuera de la familia\" si la cuenta coincide, y como \"otros\" si no.\n"
         "- `_npmUser` es la cuenta que publicó la versión del snapshot, no la persona: una persona con dos cuentas "
         "aparece como \"otros\".\n"
         "- Cada arista cuenta con su multiplicidad, igual que el Fan-In limpio.\n"]
    L.append(run.checks_md())
    text = "\n".join(L)
    top_pubs = acc["publisher"].value_counts().head(50).index
    leaked = [p for p in top_pubs if re.search(r"(?<![\w-])" + re.escape(str(p)) + r"(?![\w-])", text)]
    run.check("reporte.md no contiene nombres de cuentas (las 50 más grandes revisadas)", not leaked,
              f"{len(leaked)} encontrados")
    atomic_write_text(out / "reporte.md", "\n".join(L[:-1] + [run.checks_md()]))
    finish(run)


if __name__ == "__main__":
    main()
