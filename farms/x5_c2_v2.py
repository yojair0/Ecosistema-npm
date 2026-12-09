#!/usr/bin/env python3
"""
x5_c2_v2.py -- block C2 of x5 (accounts in the JTMetrics sample) with the partner's final sample
(commit 8d2c652; plan AA.5, step 4b). Exploratory: counts only, no account names and no readings.

x5_author_confirmation.py is imported and not modified, and its folder, frozen readings and bloques.json are
not touched. c2_counts() is used as is. The sample (Fan-In > 0, 2.284 packages) is read from her checkout. As in
x5, the accounts come from 3c and 2c (status ok and a publisher). As data, a second table also counts the
accounts downloaded for the Fan-In = 0 sample (data/strata_sample_use/npm_user_zero/) and for the v2 samples
(data/strata_sample_use_v2/npm_user_v2/), when those files exist.

Input : <partner>/data/sample_jtmetrics/{sample,attempts}.csv,
        data/exploration/farms/03c_npm_user/npm_user.parquet,
        data/exploration/farms/g1_extension/2c_npm_user/npm_user.parquet,
        [data/strata_sample_use/npm_user_zero/npm_user.parquet, data/strata_sample_use_v2/npm_user_v2/npm_user.parquet]
Output: data/exploration/fanin_explain/x5_autor_confirmacion_v2/ (c2_muestra_cuentas.csv,
        c2_muestra_cuentas_con_descargas.csv, reporte.md, run_metadata.json)

    python farms/x5_c2_v2.py --entrada-companera ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
from pathlib import Path

import pandas as pd

import x5_author_confirmation as X5   # not modified
from common import Run, atomic_write_text, finish, input_info, load_config, md_table, n_es, resolve_root, \
    verify_protocol

SR = X5.SR                                       # strata_relations.py (v1), as x5 loads it
OUT_SUB = X5.X3_SUB / "x5_autor_confirmacion_v2"
PARTNER_COMMIT = "8d2c652"
LABEL = ("**Exploratorio: el bloque C2 de x5 con la muestra final de tu compañera. Solo conteos, sin nombres de "
         "cuentas y sin lecturas.** No toca la carpeta de x5, sus lecturas congeladas ni `bloques.json`.")
COUNT_COLS = ["tramo", "muestra", "con_cuenta", "sin_cuenta", "cuentas", "cuentas_con_2_o_mas",
              "paquetes_en_esas_cuentas", "max_paquetes_por_cuenta", "cuentas_en_mas_de_un_tramo"]


def account_sources(root, cfg):
    """(label, path) of every account file, x5's two first."""
    base = Path(root) / cfg["out_dir"]
    return [("3c", base / "03c_npm_user" / "npm_user.parquet"),
            ("2c", base / "g1_extension" / "2c_npm_user" / "npm_user.parquet"),
            ("npm_user_zero", Path(root) / "data" / "strata_sample_use" / "npm_user_zero" / "npm_user.parquet"),
            ("npm_user_v2", Path(root) / "data" / "strata_sample_use_v2" / "npm_user_v2" / "npm_user.parquet")]


def read_accounts(path, label):
    nu = pd.read_parquet(path, columns=["name", "status", "publisher"])
    nu = nu[(nu["status"] == "ok") & nu["publisher"].notna()][["name", "publisher"]].copy()
    nu["fuente"] = label
    return nu


def consistent(acc):
    """A package found in several sources has the same account in all of them. Returns (ok, packages in 2+)."""
    both = acc[acc.duplicated("name", keep=False)]
    ok = bool(both.groupby("name")["publisher"].nunique().le(1).all()) if len(both) else True
    return ok, int(both["name"].nunique())


def table_md(rows):
    return md_table(["Tramo", "Muestra", "Con cuenta observada", "Sin cuenta", "Cuentas distintas",
                     "Cuentas con 2 o más paquetes", "Paquetes en esas cuentas", "Máximo de paquetes de una cuenta"],
                    [[str(r["tramo"]), n_es(r["muestra"]), n_es(r["con_cuenta"]), n_es(r["sin_cuenta"]),
                      n_es(r["cuentas"]), n_es(r["cuentas_con_2_o_mas"]), n_es(r["paquetes_en_esas_cuentas"]),
                      n_es(r["max_paquetes_por_cuenta"])] for r in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada-companera", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--commit-esperado", default=PARTNER_COMMIT,
                        help="commit her checkout must be at ('-' skips the check, for hand-made data)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    out = Path(root) / OUT_SUB
    out.mkdir(parents=True, exist_ok=True)
    partner = Path(args.entrada_companera)
    pdir = SR.partner_sample_dir(partner)
    commit = X5.partner_commit(partner)
    sources = account_sources(root, cfg)
    run = Run("x5_c2_v2", __file__, out, protocol,
              params={"exploratory": True, "partner_dir": str(partner.resolve()), "partner_commit": commit,
                      "expected_commit": args.commit_esperado,
                      "partner_sample_dir": pdir.relative_to(partner).as_posix()},
              inputs={lab: input_info(p) for lab, p in sources if p.exists()})
    if args.commit_esperado != "-":
        run.check("Lo de tu compañera se lee en el commit esperado", (commit or "").startswith(args.commit_esperado),
                  f"{(commit or '?')[:7]} (esperado {args.commit_esperado})")

    read = (lambda f: pd.read_csv(pdir / f, encoding="utf-8", keep_default_na=False, dtype={"name": str}))
    sample, attempts = read("sample.csv"), read("attempts.csv")
    sample, recovered = SR.recover_names(sample, attempts)
    n_rows = len(sample)
    if "in_sample" in sample.columns:
        sample = sample[pd.to_numeric(sample["in_sample"]) == 1]
    run.check("La muestra tiene todos sus nombres (los vacíos se recuperan de attempts.csv)",
              bool((sample["name"] != "").all()), f"{n_es(len(sample))} paquetes; {recovered} recuperados")
    run.check("Todas las filas de sample.csv están en la muestra (in_sample)", len(sample) == n_rows,
              f"{n_es(len(sample))} de {n_es(n_rows)}")
    run.check("Cada paquete aparece una sola vez en la muestra", not sample["name"].duplicated().any())

    frames = {lab: read_accounts(p, lab) for lab, p in sources if p.exists()}
    run.check("Están las cuentas de 3c y de 2c (las de x5)", "3c" in frames and "2c" in frames,
              ", ".join(frames) or "ninguna")
    x5_acc = pd.concat([frames[k] for k in ("3c", "2c") if k in frames], ignore_index=True)
    ok, n_both = consistent(x5_acc)
    run.check("Un paquete que está en 3c y en 2c tiene la misma cuenta en las dos", ok, f"{n_es(n_both)} en las dos")
    all_acc = pd.concat(list(frames.values()), ignore_index=True)
    ok_all, n_multi = consistent(all_acc)
    run.check("Un paquete que está en varias fuentes tiene la misma cuenta en todas", ok_all,
              f"{n_es(n_multi)} en más de una")

    results = {}
    for key, acc in (("x5", x5_acc), ("con_descargas", all_acc)):
        s = sample[["tramo", "name"]].merge(acc.drop_duplicates("name")[["name", "publisher"]], on="name", how="left",
                                            validate="one_to_one")
        rows = X5.c2_counts(s)
        results[key] = rows
        body, tot = rows[:-1], rows[-1]
        run.check(f"{key}: con cuenta + sin cuenta = muestra, y los tramos suman la muestra entera",
                  all(r["con_cuenta"] + r["sin_cuenta"] == r["muestra"] for r in rows) and
                  sum(r["muestra"] for r in body) == tot["muestra"] == len(sample) and
                  sum(r["con_cuenta"] for r in body) == tot["con_cuenta"])
    frame_x5 = pd.DataFrame(results["x5"])
    frame_all = pd.DataFrame(results["con_descargas"])
    run.check("Los CSV solo tienen conteos (ninguna columna con nombres)",
              set(frame_x5.columns) <= set(COUNT_COLS) and set(frame_all.columns) <= set(COUNT_COLS))
    frame_x5.to_csv(out / "c2_muestra_cuentas.csv", index=False, encoding="utf-8")
    frame_all.to_csv(out / "c2_muestra_cuentas_con_descargas.csv", index=False, encoding="utf-8")

    tot, tot_all = results["x5"][-1], results["con_descargas"][-1]
    src_md = md_table(["Fuente", "Paquetes con cuenta", "De ellos, en la muestra"],
                      [[lab, n_es(len(f)), n_es(int(sample["name"].isin(set(f["name"])).sum()))]
                       for lab, f in frames.items()])
    L = ["# x5, bloque C2, con la muestra final (v2)\n", LABEL + "\n",
         f"Muestra: `{pdir.relative_to(partner).as_posix()}/sample.csv` del commit {(commit or '?')[:7]}, "
         f"{n_es(len(sample))} paquetes con Fan-In externo > 0.\n",
         "## C2. Cuentas en la muestra, como en x5 (cuentas de 3c y 2c)\n",
         table_md(results["x5"]),
         f"En la muestra entera, {n_es(tot['cuentas_con_2_o_mas'])} cuentas tienen 2 o más paquetes y reúnen "
         f"{n_es(tot['paquetes_en_esas_cuentas'])}; {n_es(tot['cuentas_en_mas_de_un_tramo'])} de esas cuentas aparecen "
         "en más de un tramo.\n",
         "## Dato: sumando las descargas de las muestras\n",
         "Las mismas cuentas más las bajadas para la muestra sin Fan-In (`npm_user_zero`) y para las muestras v2 "
         "(`npm_user_v2`), si existen. No reemplaza la tabla de arriba.\n",
         table_md(results["con_descargas"]),
         f"Con las descargas: {n_es(tot_all['con_cuenta'])} de {n_es(tot_all['muestra'])} con cuenta observada "
         f"(antes {n_es(tot['con_cuenta'])}).\n",
         "**Fuentes de cuentas:**\n", src_md,
         run.checks_md()]
    run.counts = {"muestra": len(sample), "con_cuenta_x5": tot["con_cuenta"], "con_cuenta_con_descargas": tot_all["con_cuenta"],
                  "cuentas_con_2_o_mas_x5": tot["cuentas_con_2_o_mas"],
                  "paquetes_en_cuentas_con_2_o_mas_x5": tot["paquetes_en_esas_cuentas"],
                  "fuentes": list(frames)}
    atomic_write_text(out / "reporte.md", "\n".join(L))
    finish(run)


if __name__ == "__main__":
    main()
