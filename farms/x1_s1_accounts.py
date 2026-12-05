#!/usr/bin/env python3
"""
x1_s1_accounts.py -- EXPLORATORY, OUTSIDE PROTOCOL v1: changes no decision.

Who published the G3 packages of 2024 marked by S1 (cycles)? Compares their publishing
accounts (_npmUser, already downloaded by stage 3c) with a positive control (G3 of 2024
marked by S5, which stage 4 confirmed with the evidence) and with a negative control
(G3 packages with Fan-In 8 or 10 outside cycles).

Account size and same-day bursts are measured over every package downloaded in 3c
(G3 and dependents), not inside each group, so groups of different size compare.
The reading rule is fixed below (READING) before running. Accounts appear in the
report as labels (cuenta A, B...); real names go only to cuentas_internas.csv.

Input : <out_dir>/02_signals/signals.parquet, 03c_npm_user/npm_user.parquet,
        01_inventory/profile_created.parquet
Output: <out_dir>/x1_s1_accounts/reporte.md, resumen.csv, cuentas_top.csv,
        cuentas_internas.csv (internal: do not publish), run_metadata.json

    python farms/x1_s1_accounts.py [--root PATH]
"""
import re
import string
from pathlib import Path

import numpy as np
import pandas as pd

from common import (Run, atomic_write_text, base_parser, d_es, finish, load_config, md_table, n_es, p_es,
                    require_stage, resolve_root, stage_dir, verify_protocol)

YEAR = 2024
BIG_ACCOUNT = 100        # M2: account with 100 or more packages in 3c
SAME_DAY = 10            # M3: the package plus at least 9 more of its account on the same UTC day
TOP = 20                 # accounts listed per group

READING = """\
## Lectura fijada antes de correr

**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.**

Se comparan cuatro medidas por paquete. El tamaño de cada cuenta y las ráfagas se cuentan sobre todo lo
descargado en 3c (G3 y dependientes), no dentro de cada grupo.

- **M1:** tamaño mediano de la cuenta publicadora (paquetes de esa cuenta en 3c).
- **M2:** qué parte de los paquetes pertenece a cuentas con 100 o más paquetes en 3c.
- **M3:** qué parte de los paquetes comparte día de creación (UTC) con al menos otros 9 de su misma cuenta.
- **M4:** qué parte de los paquetes del grupo cubren sus 10 cuentas más grandes.

**Regla de lectura.** Para cada medida se ve si el grupo S1 queda más cerca del control positivo S5 o del
control negativo (Fan-In 8 y 10 sin ciclo, 2024). M1 se compara en escala logarítmica; M2 a M4, en puntos
porcentuales. Un empate no cuenta para ninguno.
- Si S1 queda más cerca de S5 en 3 o 4 medidas: **apoya que la red de S1 es artificial**.
- Si queda más cerca del control en 3 o 4: **no lo apoya**.
- En cualquier otro caso: **inconcluso**.
"""


def labels(n):
    out = []
    for i in range(n):
        s, k = "", i
        while True:
            s = string.ascii_uppercase[k % 26] + s
            k = k // 26 - 1
            if k < 0:
                break
        out.append(s)
    return out


def metrics(g):
    """g: rows of one group with publisher, account_size, same_day, created_s."""
    pub = g.dropna(subset=["publisher"])
    per = pub["publisher"].value_counts()
    n = len(pub)
    return {"paquetes": len(g), "con_publicador": n, "cuentas": int(per.size),
            "paquetes_por_cuenta_mediana": float(per.median()) if n else np.nan,
            "paquetes_por_cuenta_max": int(per.max()) if n else 0,
            "M1_tamano_mediano_cuenta_3c": float(pub["account_size"].median()) if n else np.nan,
            "M2_cuentas_100_o_mas": float((pub["account_size"] >= BIG_ACCOUNT).mean()) if n else np.nan,
            "M3_rafaga_mismo_dia": float((pub["same_day"] >= SAME_DAY).mean()) if n else np.nan,
            "M4_top10_cuentas": float(per.head(10).sum() / n) if n else np.nan,
            "top50_cuentas": float(per.head(50).sum() / n) if n else np.nan,
            "primera_creacion": _day(pub["created_s"].min()), "ultima_creacion": _day(pub["created_s"].max()),
            "lapso_mediano_cuenta_dias": float(pub.groupby("publisher")["created_s"].agg(lambda s: (s.max() - s.min()) / 86400).median()) if n else np.nan}


def _day(s):
    return "" if pd.isna(s) else pd.Timestamp(s, unit="s", tz="UTC").strftime("%Y-%m-%d")


def reading(m_s1, m_s5, m_ctrl):
    rows, near_s5, near_ctrl = [], 0, 0
    for key, label, log in (("M1_tamano_mediano_cuenta_3c", "M1", True), ("M2_cuentas_100_o_mas", "M2", False),
                            ("M3_rafaga_mismo_dia", "M3", False), ("M4_top10_cuentas", "M4", False)):
        a, b, c = m_s1[key], m_s5[key], m_ctrl[key]
        if log:
            a, b, c = (np.log10(max(x, 1e-9)) for x in (a, b, c))
        else:
            a, b, c = a * 100, b * 100, c * 100
        d5, dc = abs(a - b), abs(a - c)
        side = "S5" if d5 < dc else ("control" if dc < d5 else "empate")
        near_s5 += side == "S5"
        near_ctrl += side == "control"
        rows.append((label, d5, dc, side))
    verdict = ("apoya que la red de S1 es artificial" if near_s5 >= 3 else
               "no apoya que la red de S1 sea artificial" if near_ctrl >= 3 else "inconcluso")
    return rows, verdict


def observation_after_the_fact(top10):
    """Descriptive note, added after seeing the results of x1 (no test, no criterion): how many of
    the 10 largest S1 accounts have exactly the same number of packages in the group, and their dates."""
    if not top10:
        return []
    counts = pd.Series([r["paquetes_en_grupo"] for r in top10]).value_counts()
    k, n_same = int(counts.index[0]), int(counts.iloc[0])
    if n_same < 2:
        return []
    same = [r for r in top10 if r["paquetes_en_grupo"] == k]
    lapses = sorted({d_es(r["lapso_dias"], 1) for r in same})
    return ["## Observación descriptiva, sin prueba\n",
            f"De las 10 cuentas más grandes de S1, {n_es(n_same)} tienen exactamente {n_es(k)} paquetes en el grupo. "
            f"Crearon esos paquetes entre el {min(r['primera'] for r in same)} y el "
            f"{max(r['ultima'] for r in same)}, con lapsos de {', '.join(lapses)} días.\n",
            "Se notó después de ver los resultados de x1. Un criterio diseñado para capturar este patrón no puede "
            "confirmarlo con los mismos datos, así que queda como observación, sin prueba ni análisis posterior.\n"]


def main():
    parser = base_parser(__doc__)
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    require_stage(root, cfg, "02_signals")
    require_stage(root, cfg, "03c_npm_user")
    base = Path(root) / cfg["out_dir"]
    out = stage_dir(root, cfg, "x1_s1_accounts")
    run = Run("x1_s1_accounts", __file__, out, protocol,
              params={"exploratory": True, "year": YEAR, "big_account": BIG_ACCOUNT, "same_day": SAME_DAY})

    sig = pd.read_parquet(base / "02_signals" / "signals.parquet",
                          columns=["name", "type", "created_year", "f", "s1", "mark_direct", "over_single_s1",
                                   "over_single_s5", "over_pair_s1"])
    nu = pd.read_parquet(base / "03c_npm_user" / "npm_user.parquet", columns=["name", "status", "publisher"])
    created = pd.read_parquet(base / "01_inventory" / "profile_created.parquet")
    acc = nu[(nu["status"] == "ok") & nu["publisher"].notna()].merge(created, on="name", how="left")
    acc["day"] = np.floor(acc["created_s"] / 86400)
    size = acc["publisher"].value_counts()
    acc["account_size"] = acc["publisher"].map(size)
    acc["same_day"] = acc.groupby(["publisher", "day"])["name"].transform("size")
    run.counts.update({"packages_with_publisher_3c": len(acc), "accounts_3c": int(size.size)})

    p1 = sig["type"] == "P1"
    y = sig["created_year"] == YEAR
    defs = {
        "S1": ("S1: G3 de 2024 con marca directa por S1 (una señal)", p1 & y & sig["mark_direct"] & sig["over_single_s1"]),
        "S1_amplio": ("S1 amplio: G3 de 2024 con S1 sobre P99", p1 & y & sig["over_pair_s1"]),
        "S5": ("S5 (control positivo): G3 de 2024 con marca directa por S5 (una señal)",
               p1 & y & sig["mark_direct"] & sig["over_single_s5"]),
        "control": ("Control: G3 de 2024 con Fan-In 8 o 10 y sin ciclo", p1 & y & sig["f"].isin([8, 10]) & (sig["s1"] == 1)),
        "control_todos": ("Control, todos los años: G3 con Fan-In 8 o 10 y sin ciclo",
                          p1 & sig["f"].isin([8, 10]) & (sig["s1"] == 1)),
    }
    info = acc.set_index("name")[["publisher", "account_size", "same_day", "created_s"]]
    res, groups = {}, {}
    for key, (title, mask) in defs.items():
        names = sig.loc[mask, "name"]
        g = pd.DataFrame({"name": names}).join(info, on="name")
        groups[key] = g
        res[key] = {"grupo": title, **metrics(g)}
        run.check(f"Grupo {key}: cuadra con signals.parquet y sin repetidos",
                  len(g) == int(mask.sum()) and g["name"].is_unique, f"{n_es(len(g))} paquetes")
    rows, verdict = reading(res["S1"], res["S5"], res["control"])

    # account labels: one global mapping over the union of each group's top accounts
    tops = {k: g.dropna(subset=["publisher"])["publisher"].value_counts().head(TOP) for k, g in groups.items()}
    union = pd.concat(tops.values()).groupby(level=0).max().sort_values(ascending=False)
    lab = dict(zip(union.index, [f"cuenta {x}" for x in labels(len(union))]))
    top_rows = []
    for k, vc in tops.items():
        g = groups[k].dropna(subset=["publisher"])
        for pub, cnt in vc.items():
            sub = g[g["publisher"] == pub]
            top_rows.append({"grupo": k, "cuenta": lab[pub], "paquetes_en_grupo": int(cnt),
                             "paquetes_de_la_cuenta_en_3c": int(size[pub]),
                             "primera": _day(sub["created_s"].min()), "ultima": _day(sub["created_s"].max()),
                             "lapso_dias": round((sub["created_s"].max() - sub["created_s"].min()) / 86400, 1)})
    pd.DataFrame(top_rows).to_csv(out / "cuentas_top.csv", index=False, encoding="utf-8")
    pd.DataFrame({"cuenta": list(lab.values()), "publisher": list(lab.keys())}).to_csv(
        out / "cuentas_internas.csv", index=False, encoding="utf-8")
    pd.DataFrame(res.values()).to_csv(out / "resumen.csv", index=False, encoding="utf-8")

    s1_acc = set(groups["S1"]["publisher"].dropna())
    overlap = {k: len(s1_acc & set(groups[k]["publisher"].dropna())) for k in ("S5", "control")}
    both = int(groups["S1"]["name"].isin(set(groups["S5"]["name"])).sum())
    run.counts.update({"verdict": verdict, "s1_accounts_also_in_s5": overlap["S5"],
                       "s1_accounts_also_in_control": overlap["control"], "packages_in_s1_and_s5": both})

    L = ["# x1: cuentas que publicaron la red de S1 (exploratorio)\n",
         "**Exploratorio, fuera del protocolo v1: no cambia ninguna decisión.** Las cuentas aparecen como "
         "etiquetas; los nombres reales están solo en `cuentas_internas.csv` (interno, no publicar).\n",
         READING, "## Resultado\n",
         md_table(["Medida"] + [k for k in res],
                  [["Paquetes"] + [n_es(r["paquetes"]) for r in res.values()],
                   ["Con publicador"] + [n_es(r["con_publicador"]) for r in res.values()],
                   ["Cuentas distintas"] + [n_es(r["cuentas"]) for r in res.values()],
                   ["Paquetes por cuenta (mediana / máximo)"] +
                   [f"{d_es(r['paquetes_por_cuenta_mediana'], 0)} / {n_es(r['paquetes_por_cuenta_max'])}"
                    for r in res.values()],
                   ["**M1** tamaño mediano de la cuenta en 3c"] + [d_es(r["M1_tamano_mediano_cuenta_3c"], 0) for r in res.values()],
                   ["**M2** en cuentas con 100 o más paquetes"] + [p_es(r["M2_cuentas_100_o_mas"]) for r in res.values()],
                   ["**M3** ráfaga del mismo día (10 o más)"] + [p_es(r["M3_rafaga_mismo_dia"]) for r in res.values()],
                   ["**M4** cubierto por las 10 cuentas más grandes"] + [p_es(r["M4_top10_cuentas"]) for r in res.values()],
                   ["Cubierto por las 50 más grandes"] + [p_es(r["top50_cuentas"]) for r in res.values()],
                   ["Rango de creación"] + [f"{r['primera_creacion']} a {r['ultima_creacion']}" for r in res.values()],
                   ["Lapso mediano de cada cuenta (días)"] + [d_es(r["lapso_mediano_cuenta_dias"], 1) for r in res.values()]]),
         "Grupos: " + "; ".join(f"**{k}** = {r['grupo']}" for k, r in res.items()) + ".\n",
         f"Paquetes en S1 y S5 a la vez: {n_es(both)}. Cuentas de S1 que también publican en S5: "
         f"{n_es(overlap['S5'])}; en el control: {n_es(overlap['control'])}.\n",
         "## Aplicación de la regla de lectura (S1 frente a S5 y al control de 2024)\n",
         md_table(["Medida", "Distancia a S5", "Distancia al control", "Más cerca de"],
                  [[m, d_es(a, 2), d_es(b, 2), side] for m, a, b, side in rows]),
         f"**Lectura: {verdict}.** (M1 en unidades de log10; M2 a M4 en puntos porcentuales.)\n",
         "## Las cuentas más grandes de cada grupo (etiquetas)\n"]
    for k in ("S1", "S5", "control"):
        tr = [r for r in top_rows if r["grupo"] == k][:10]
        L.append(f"**{k}**\n")
        L.append(md_table(["Cuenta", "Paquetes en el grupo", "Paquetes de la cuenta en 3c", "Primera", "Última",
                           "Lapso (días)"],
                          [[r["cuenta"], n_es(r["paquetes_en_grupo"]), n_es(r["paquetes_de_la_cuenta_en_3c"]),
                            r["primera"], r["ultima"], d_es(r["lapso_dias"], 1)] for r in tr]))
    L.append("La lista completa (20 por grupo) está en `cuentas_top.csv`.\n")
    L += observation_after_the_fact([r for r in top_rows if r["grupo"] == "S1"][:10])
    L.append(run.checks_md())
    text = "\n".join(L)
    leaked = [p for p in lab if re.search(r"(?<![\w-])" + re.escape(str(p)) + r"(?![\w-])", text)]
    run.check("reporte.md no contiene nombres reales de cuentas", not leaked, f"{len(leaked)} nombres encontrados")
    text = "\n".join(L[:-1] + [run.checks_md()])
    atomic_write_text(out / "reporte.md", text)
    finish(run)


if __name__ == "__main__":
    main()
