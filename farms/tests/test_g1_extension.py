"""Tests of the G1 extension (farms/g1_*.py) on synthetic data.

    python -m unittest discover -s farms/tests -p "test_g1*" -v

Builds the v1 synthetic replica plus planted family cases (tests/synthetic_g1.py), runs
the v1 stages on it, then the steps of the extension, and checks them against values
computed in plain Python from the generator's truth. The case table is saved to
data/exploration/farms/g1_extension/00_pruebas/casos.md (not versioned: 00_pruebas/ is listed
in data/exploration/farms/.gitignore).

Environment: FARMS_TEST_DIR = where to create the synthetic roots (default: system temp);
FARMS_TEST_KEEP = 1 to keep them.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

TESTS = Path(__file__).resolve().parent
FARMS = TESTS.parent
REPO = FARMS.parent
sys.path.insert(0, str(FARMS))
sys.path.insert(0, str(TESTS))
import synthetic as S  # noqa: E402
import synthetic_g1 as SG  # noqa: E402
import test_farms as TF  # noqa: E402  (module attribute only: its TestCase is not collected here)
from common import md_table, n_es  # noqa: E402

with open(FARMS / "config.toml", "rb") as _f:
    CFG = tomllib.load(_f)
STATE = {"cases": []}
EXT = Path(CFG["out_dir"]) / "g1_extension"


def run(script, root, *args, check=True):
    return TF.run_stage(script, root, *args, check=check)


def ext(root, step):
    return Path(root) / EXT / step


def ext_meta(root, step):
    return json.loads((ext(root, step) / "run_metadata.json").read_text(encoding="utf-8"))


def case(order, name, expected, obtained, ok):
    STATE["cases"].append({"orden": order, "caso": name, "esperado": expected, "obtenido": obtained,
                           "coincide": "sí" if ok else "NO"})
    return ok


def copy_root(name):
    dst = STATE["tmp"] / name
    shutil.copytree(STATE["root"], dst)
    return dst


def truth_sets(T):
    """Types of the extension computed from the generator's truth, in plain Python."""
    pk = T.pkgs
    A = sorted(n for n, p in pk.items() if p["in_A"])
    a_set = set(A)
    scopes = Counter(pk[n]["scope"] for n in A if pk[n]["scope"])
    ss = {n: scopes[pk[n]["scope"]] if pk[n]["scope"] else 0 for n in A}
    deps = {n: {d for d in pk[n]["deps"] if d in a_set and d != n} for n in A}
    f = Counter(d for n in A for d in pk[n]["deps"] if d in a_set and d != n)
    p1 = {n for n in A if f[n] >= 1 and ss[n] < 2}
    p2 = {n for n in A if f[n] >= 1 and ss[n] >= 2}
    g1 = p1 | p2
    d_g1 = {n for n in A if deps[n] & g1}
    d_g3_out = {n for n in A if deps[n] & p1} - p1
    return {"A": A, "p1": p1, "p2": p2, "g1": g1, "d_g1": d_g1, "d_out": d_g1 - g1, "in3c": p1 | d_g3_out,
            "year": {n: pk[n]["created"].year for n in A}}


def setUpModule():
    base = os.environ.get("FARMS_TEST_DIR") or None
    STATE["tmp"] = Path(tempfile.mkdtemp(prefix="farms_g1_test_", dir=base))
    root = STATE["tmp"] / "a"
    root.mkdir()
    srv = S.Server(None)
    srv.__enter__()
    STATE["srv"] = srv
    T = SG.build(root, srv.base_url)
    srv.truth = T
    o = TF.Oracle(T, CFG)
    STATE.update(root=root, T=T, truth=truth_sets(T))
    (root / "expected_counts.json").write_text(json.dumps(o.expected_counts()))
    lim = o.expected_limits()
    (root / "limits.json").write_text(json.dumps({k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                                                  for k, v in lim.items()}))
    subprocess.run([sys.executable, str(TF.cuts_script())], cwd=root, check=True, capture_output=True)
    run("01_inventory.py", root, "--expected-counts", str(root / "expected_counts.json"))
    run("02_signals.py", root, "--thresholds-out", str(root / "thresholds.toml"))
    run("03a_tea_census.py", root)
    run("03b_mal_osv.py", root, "--osv-zip", str(root / "osv_npm_all.zip"))
    run("03c_npm_user.py", root, "--registry", srv.base_url + "/reg", "--workers", "16")
    run("04_validation.py", root)
    run("05_fanin_recount.py", root)
    run("06_impact.py", root, "--expected-limits", str(root / "limits.json"))
    run("g1_1_inventory.py", root)
    STATE["v1_files_before"] = v1_fingerprint(root)
    run("g1_2a_tea_p2.py", root, "--workers", "8")
    run("g1_2c_npm_user.py", root, "--registry", srv.base_url + "/reg", "--workers", "16")
    STATE["v1_files_after"] = v1_fingerprint(root)


def v1_fingerprint(root):
    """SHA-256 of every file of the v1 stages (everything under out_dir except g1_extension)."""
    from common import sha256_file
    base = Path(root) / CFG["out_dir"]
    return {str(p.relative_to(base)): sha256_file(p) for p in sorted(base.rglob("*"))
            if p.is_file() and "g1_extension" not in p.parts}


def without_volatile(df):
    """Download results without the columns that depend on the moment or on the server's hit count."""
    return df.drop(columns=[c for c in ("checked_at", "attempts") if c in df.columns]).sort_values(
        "name").reset_index(drop=True)


def tearDownModule():
    rows = sorted(STATE["cases"], key=lambda r: r["orden"])
    table = md_table(["Caso", "Esperado", "Obtenido", "Coincide"],
                     [[r["caso"], r["esperado"], r["obtenido"], r["coincide"]] for r in rows])
    if (REPO / "data" / "07_inclusion_packages").is_dir():
        dest = REPO / EXT / "00_pruebas"
        dest.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(dest / "casos.csv", index=False, encoding="utf-8")
        (dest / "casos.md").write_text(
            "# Extensión a G1: pruebas con datos armados\n\n"
            f"Datos armados de v1 más los casos de familia plantados (semilla {SG.SEED_G1}). "
            "Esperado frente a obtenido para cada caso.\n\n" + table, encoding="utf-8")
        print(f"\nCase table: {dest / 'casos.md'}")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print("\n" + table)
    STATE["srv"].__exit__(None, None, None)
    if os.environ.get("FARMS_TEST_KEEP") != "1":
        shutil.rmtree(STATE["tmp"], ignore_errors=True)
    else:
        print(f"Synthetic roots kept in {STATE['tmp']}")


class TestG1Extension(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = STATE["root"]
        cls.t = STATE["truth"]

    def test_01_inventory_counts(self):
        m = ext_meta(self.root, "1_inventario")
        c, t = m["counts"], self.t
        large = set(STATE["T"].large)
        expected = {"g1": len(t["g1"]), "p1": len(t["p1"]), "p2": len(t["p2"]),
                    "dependents_of_g1": len(t["d_g1"]), "dependents_of_g1_outside_g1": len(t["d_out"]),
                    "dependents_of_g1_outside_g1_in_3c": len(t["d_out"] & t["in3c"]),
                    "to_download_2a": len(t["p2"]), "to_download_2a_final_pass": len(t["p2"] & large),
                    "to_download_2c_p2": len(t["p2"] - t["in3c"]),
                    "to_download_2c_dependents": len(t["d_out"] - t["in3c"])}
        got = {k: c[k] for k in expected}
        ok = m["status"] == "ok" and got == expected and all(ch["ok"] for ch in m["checks"])
        case(1, "Paso 1: conteos de G1, P2 y lo que falta descargar",
             ", ".join(f"{k} {n_es(v)}" for k, v in expected.items()),
             "iguales" if got == expected else json.dumps(got), ok)
        self.assertTrue(ok, json.dumps({"got": got, "expected": expected, "status": m["status"]}))

    def test_02_inventory_planted(self):
        t = self.t
        ok = (set(SG.FAMILY_FARM) <= t["p2"] - t["in3c"] and SG.LEAFY_CORE in t["p2"] - t["in3c"]
              and set(SG.LEAFY_LEAVES) <= t["d_out"] - t["in3c"] and SG.OLD_TEA[2] in t["d_out"]
              and set(SG.P2_LARGE) <= t["p2"])
        cov = pd.read_csv(ext(self.root, "1_inventario") / "cobertura.csv")
        tea_p2 = cov[(cov["evidencia"] == "tea.yaml") & (cov["tipo"] == "P2") & (cov["creados"] == "todos")].iloc[0]
        ok &= int(tea_p2["en_lista"]) == 0 and int(tea_p2["faltan"]) == len(t["p2"])
        case(2, "Paso 1: casos de familia plantados donde corresponde",
             "granja de familia y núcleo en P2 por bajar; hojas como dependientes por bajar; tea.yaml de P2 en 0",
             "sí" if ok else "no", ok)
        self.assertTrue(ok)

    def test_03_inventory_refuses_changed_thresholds(self):
        c = copy_root("thr")
        thr = c / "thresholds.toml"
        text = thr.read_text(encoding="utf-8")
        i = text.index("threshold = ", text.index("[[threshold]]"))
        j = text.index("\n", i)
        thr.write_text(text[:i] + "threshold = 12345.0" + text[j:], encoding="utf-8")
        mpath = c / CFG["out_dir"] / "02_signals" / "run_metadata.json"
        m02 = json.loads(mpath.read_text(encoding="utf-8"))
        m02["params"]["thresholds_out"] = str(thr)
        mpath.write_text(json.dumps(m02, ensure_ascii=False), encoding="utf-8")
        r = run("g1_1_inventory.py", c, check=False)
        m = ext_meta(c, "1_inventario")
        failed = [ch["check"] for ch in m["checks"] if not ch["ok"]]
        ok = r.returncode == 1 and m["status"] == "failed" and len(failed) == 1 and "thresholds.toml" in failed[0]
        case(3, "Paso 1 con un umbral alterado en thresholds.toml", "falla solo la verificación de thresholds.toml",
             f"código {r.returncode}; fallan: {failed}", ok)
        self.assertTrue(ok)

    def test_04_tea_p2(self):
        t, large = self.t, set(STATE["T"].large)
        d = ext(self.root, "2a_tea_p2")
        tea = pd.read_parquet(d / "tea.parquet").set_index("name")
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        x = json.loads((d / "extension.json").read_text(encoding="utf-8"))
        ok = (m["status"] == "ok" and set(tea.index) == t["p2"]
              and set(tea.index[tea["pass"] == "final"]) == t["p2"] & large
              and tea.loc[SG.P2_TAR_404, "status"] == "not_found" and tea.loc[SG.P2_TAR_429, "status"] == "ok"
              and bool(tea.loc[SG.FAMILY_FARM, "tea_root"].all()) and bool(tea.loc[SG.OLD_TEA[0], "tea_root"])
              and not bool(tea.loc[SG.OLD_TEA[1], "tea_any_depth"])
              and x["packages"] == len(t["p2"]) and x["label"].startswith("Extensión a G1")
              and (d / "reporte_g1.md").exists())
        case(4, "Paso 2a: tea.yaml de P2 con el código de 3a",
             f"exactamente P2 ({n_es(len(t['p2']))}); {len(t['p2'] & large)} en el pase final; 404 → not_found; "
             "429 doble → ok; tea.yaml en la granja de familia y en @oldtea/c0",
             f"{n_es(len(tea))} filas, estado {m['status']}; " + ("todo igual" if ok else "distinto"), ok)
        self.assertTrue(ok)

    def test_05_tea_p2_resume(self):
        c = copy_root("tea_resume")
        shutil.rmtree(ext(c, "2a_tea_p2"))
        run("g1_2a_tea_p2.py", c, "--stop-after-batches", "2")
        st1 = ext_meta(c, "2a_tea_p2")["status"]
        run("g1_2a_tea_p2.py", c)
        a = without_volatile(pd.read_parquet(ext(c, "2a_tea_p2") / "tea.parquet"))
        b = without_volatile(pd.read_parquet(ext(self.root, "2a_tea_p2") / "tea.parquet"))
        ok = st1 == "partial" and ext_meta(c, "2a_tea_p2")["status"] == "ok" and a.equals(b)
        case(5, "Paso 2a cortado tras 2 lotes y retomado", "parcial, luego ok, e idéntico a la corrida sin cortar",
             f"{st1}, luego {ext_meta(c, '2a_tea_p2')['status']}; {'idéntico' if a.equals(b) else 'distinto'}", ok)
        self.assertTrue(ok)

    def test_06_npm_user_g1(self):
        t = self.t
        d = ext(self.root, "2c_npm_user")
        nu = pd.read_parquet(d / "npm_user.parquet").set_index("name")
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        want_p2, want_dep = t["p2"] - t["in3c"], t["d_out"] - t["in3c"]
        ok = (m["status"] == "ok" and set(nu.index) == want_p2 | want_dep
              and set(nu.index[nu["group"] == "p2"]) == want_p2
              and set(nu.index[nu["group"] == "dependientes_g1"]) == want_dep
              and nu.loc[SG.MANIFEST_404, "status"] == "not_found"
              and set(nu.loc[SG.FAMILY_FARM, "publisher"]) == {"famfarm-acct"}
              and not any("mail" in col for col in nu.reset_index().columns))
        c = copy_root("npm_partial")
        shutil.rmtree(ext(c, "2c_npm_user"))
        run("g1_2c_npm_user.py", c, "--registry", STATE["srv"].base_url + "/reg", "--stop-after-batches", "1",
            check=False)
        part = pd.read_parquet(ext(c, "2c_npm_user") / "npm_user.parquet")
        ok_partial = ext_meta(c, "2c_npm_user")["status"] == "partial" and set(part["group"]) == {"p2"}
        ok &= ok_partial
        case(6, "Paso 2c: _npmUser de P2 y de los dependientes de G1 que faltan",
             f"P2 que faltan ({n_es(len(want_p2))}) y dependientes que faltan ({n_es(len(want_dep))}); manifiesto "
             "404 → not_found; sin email; cortado tras 1 lote: parcial y solo P2 (P2 va primero)",
             f"{n_es(len(nu))} filas, estado {m['status']}; cortado: {ext_meta(c, '2c_npm_user')['status']}, "
             f"grupos {sorted(set(part['group']))}", ok)
        self.assertTrue(ok)

    def test_07_concurrent_downloads(self):
        c = copy_root("both")
        shutil.rmtree(ext(c, "2a_tea_p2"))
        shutil.rmtree(ext(c, "2c_npm_user"))
        cmd = [sys.executable]
        quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        procs = [subprocess.Popen(cmd + [str(FARMS / "g1_2a_tea_p2.py"), "--root", str(c), "--workers", "16"],
                                  **quiet),
                 subprocess.Popen(cmd + [str(FARMS / "g1_2c_npm_user.py"), "--root", str(c), "--registry",
                                         STATE["srv"].base_url + "/reg", "--workers", "16"], **quiet)]
        codes = [p.wait(timeout=900) for p in procs]
        same = []
        for step, f in (("2a_tea_p2", "tea.parquet"), ("2c_npm_user", "npm_user.parquet")):
            a = without_volatile(pd.read_parquet(ext(c, step) / f))
            b = without_volatile(pd.read_parquet(ext(self.root, step) / f))
            same.append(a.equals(b))
        logs_apart = (ext(c, "2a_tea_p2") / "tea_census.log").exists() and \
            (ext(c, "2c_npm_user") / "npm_user.log").exists()
        ok = codes == [0, 0] and all(same) and logs_apart
        case(7, "Pasos 2a y 2c corriendo al mismo tiempo", "los dos terminan ok, con carpetas y logs propios, y dan "
             "lo mismo que por separado", f"códigos {codes}; iguales: {same}", ok)
        self.assertTrue(ok)

    def test_08_v1_untouched(self):
        before, after = STATE["v1_files_before"], STATE["v1_files_after"]
        ok = before == after and len(before) > 0
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        case(8, "Los pasos 2a y 2c no tocan ningún archivo de v1", f"{n_es(len(before))} archivos con la misma huella",
             "iguales" if ok else f"cambiaron: {changed[:5]}", ok)
        self.assertTrue(ok)

    def test_09_x3_with_families(self):
        c = copy_root("x3f")
        run("x3_same_author_fanin.py", c)
        run("x3f_family_author_fanin.py", c)
        d = c / "data" / "exploration" / "fanin_explain" / "x3_familias"
        got = pd.read_parquet(d / "fanin_familia_autor.parquet").set_index("name")
        T, t = STATE["T"], self.t
        pk = T.pkgs
        a_set = set(t["A"])
        observed = set()
        for p in (Path(c) / CFG["out_dir"] / "03c_npm_user" / "npm_user.parquet", ext(c, "2c_npm_user") / "npm_user.parquet"):
            nu = pd.read_parquet(p, columns=["name", "status", "publisher"])
            observed |= set(nu.loc[(nu["status"] == "ok") & nu["publisher"].notna(), "name"])
        acct = {n: pk[n]["account"] for n in observed}
        want = {g: [0, 0, 0, 0] for g in t["g1"]}
        for n in t["A"]:
            for d_ in pk[n]["deps"]:
                if d_ not in a_set or d_ == n or d_ not in want:
                    continue
                w = want[d_]
                if pk[n]["scope"] and pk[n]["scope"] == pk[d_]["scope"]:
                    w[0] += 1
                elif n in acct and d_ in acct:
                    w[1 if acct[n] == acct[d_] else 2] += 1
                else:
                    w[3] += 1
        cols = ["misma_familia", "mismo_autor_fuera", "otros", "no_se_sabe"]
        obtained = {n: [int(r[c_]) for c_ in cols] for n, r in got.iterrows()}
        same_parts = obtained == want
        farm = [n for n in SG.FAMILY_FARM if n in obtained]
        farm_family = bool(farm) and all(obtained[n][0] == sum(obtained[n]) for n in farm)
        old = [n for n in SG.OLD_TEA if n in obtained]
        old_family = all(obtained[n][0] == sum(obtained[n]) for n in old)
        p1_zero = all(obtained[n][0] == 0 for n in t["p1"] if n in obtained)
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        report = (d / "reporte.md").read_text(encoding="utf-8")
        ok = (same_parts and farm_family and old_family and p1_zero and m["status"] == "ok"
              and "Lectura fijada antes de correr" in report and all(ch["ok"] for ch in m["checks"]))
        STATE["x3f_root"] = c
        case(9, "x3 con familias: las cuatro partes del Fan-In de G1", "iguales al oráculo; la granja @farmfam y la "
             "cadena @oldtea (cuentas distintas) quedan enteras como misma familia; P1 sin familia; P1 reproduce x3",
             f"partes {'iguales' if same_parts else 'distintas'}; @farmfam {'ok' if farm_family else 'NO'}; @oldtea "
             f"{'ok' if old_family else 'NO'}; estado {m['status']}", ok)
        self.assertTrue(ok)

    def test_10_x5_block_a1(self):
        c = STATE.get("x3f_root")
        if c is None:                                   # test_09 did not run first: prepare the same root
            c = copy_root("x5a1")
            run("x3_same_author_fanin.py", c)
            run("x3f_family_author_fanin.py", c)
        run("x5_author_confirmation.py", c, "--bloque", "A1", "--n-boot", "30", "--n-perm", "30")
        d = c / "data" / "exploration" / "fanin_explain" / "x5_autor_confirmacion"
        fam = pd.read_parquet(c / "data" / "exploration" / "fanin_explain" / "x3_familias" / "fanin_familia_autor.parquet")
        pop = fam[(fam["tipo"] == "P2") & (fam["otros"] >= 1)]
        T = STATE["T"]
        observed = set()
        for p in (Path(c) / CFG["out_dir"] / "03c_npm_user" / "npm_user.parquet", ext(c, "2c_npm_user") / "npm_user.parquet"):
            nu = pd.read_parquet(p, columns=["name", "status", "publisher"])
            observed |= set(nu.loc[(nu["status"] == "ok") & nu["publisher"].notna(), "name"])
        p2 = [n for n in fam.loc[fam["tipo"] == "P2", "name"] if n in observed]
        acc_scopes, scope_accs = {}, {}
        for n in p2:
            a, s = T.pkgs[n]["account"], T.pkgs[n]["scope"]
            acc_scopes.setdefault(a, set()).add(s)
            scope_accs.setdefault(s, set()).add(a)
        want = {"cuentas": len(acc_scopes), "cuentas_en_mas_de_un_scope": sum(len(v) > 1 for v in acc_scopes.values()),
                "scopes": len(scope_accs), "scopes_con_mas_de_una_cuenta": sum(len(v) > 1 for v in scope_accs.values())}
        ov = pd.read_csv(d / "a1_superposicion.csv").iloc[0]
        got = {k: int(ov[k]) for k in want}
        # oracle for the B2 data row: distinct dependent accounts that use exactly one target of the account,
        # counting only edges outside the target's family
        acct = {n: T.pkgs[n]["account"] for n in observed}
        targets, a_set = set(pop["name"]), set(self.t["A"])
        uses = {}
        for n in self.t["A"]:
            for p in T.pkgs[n]["deps"]:
                if p not in targets or p == n or p not in a_set or n not in acct:
                    continue
                if T.pkgs[n]["scope"] and T.pkgs[n]["scope"] == T.pkgs[p]["scope"]:
                    continue
                if acct[n] != acct[p]:
                    uses.setdefault((acct[n], acct[p]), set()).add(p)
        fb2 = {}
        for v in uses.values():
            if len(v) == 1:
                p = next(iter(v))
                fb2[p] = fb2.get(p, 0) + 1
        want_zero = sum(1 for p in targets if fb2.get(p, 0) == 0)
        # oracle for the seen-after note: the largest account of the comparison subset (ties by name) and where
        # it publishes in all of P2
        size = {}
        for n in targets:
            size[acct[n]] = size.get(acct[n], 0) + 1
        top = sorted((-v, a) for a, v in size.items() if v >= 2)[0][1]
        mine_p2 = [n for n in p2 if acct[n] == top]
        per_scope = {}
        for n in mine_p2:
            per_scope[T.pkgs[n]["scope"]] = per_scope.get(T.pkgs[n]["scope"], 0) + 1
        want_ph = {"paquetes": size[top], "subconjunto": sum(v for v in size.values() if v >= 2),
                   "p2_paquetes": len(mine_p2), "p2_scopes": len(per_scope),
                   "p2_anios": len({T.pkgs[n]["created"].year for n in mine_p2}),
                   "por_scope_mediana": float(np.median(list(per_scope.values()))),
                   "por_scope_max": max(per_scope.values())}
        state = json.loads((d / "bloques.json").read_text(encoding="utf-8"))["bloques"]["A1"]
        ph = state.get("post_hoc") or {}
        got_ph = {k: ph.get(k) for k in want_ph}
        rest = ph.get("sin_la_cuenta", {})
        main, by_scope, b2 = state["medidas"]
        m = json.loads((d / "run_metadata.json").read_text(encoding="utf-8"))
        report = (d / "reporte.md").read_text(encoding="utf-8")
        planted = set(pop["name"]) >= {p for _, _, deps in SG.EXTERNAL_CONSUMERS for p in deps}
        defined = all(r.get(k) is not None for r in (main, by_scope, b2) for k in ("rho_m1", "icc", "rho_versiones"))
        ok = (state["poblacion"] == len(pop) and len(pop) > 0 and planted and got == want and m["status"] == "ok"
              and defined and b2["quedan_en_0"] == want_zero
              and top == SG.MULTI_SCOPE_ACCOUNT and got_ph == want_ph
              and rest.get("paquetes") == want_ph["subconjunto"] - want_ph["paquetes"]
              and "A1, la cuenta más grande (visto después, sin prueba)" in report
              and report.count("No cambia ninguna lectura ni la síntesis.") == 2 and SG.MULTI_SCOPE_ACCOUNT not in report
              and state["lectura"] in ("se replica", "se replica en parte", "no se replica")
              and "Lectura A1:" in report and "síntesis pendiente de A2" in report
              and (d / "a1_familias.png").exists() and all(ch["ok"] for ch in m["checks"]))
        case(10, "x5 bloque A1: réplica en P2, con los datos por scope, B2 y de superposición",
             f"población {n_es(len(pop))} (P2 con \"otros\" ≥ 1, incluye los usados por los consumidores plantados); "
             f"ρ e ICC definidos en las filas por cuenta, por scope y B2; B2 con {n_es(want_zero)} en 0; "
             f"superposición {want}; nota de la cuenta más grande {want_ph}, sin el nombre; síntesis pendiente de A2",
             f"población {n_es(state['poblacion'])}; ρ e ICC definidos: {'sí' if defined else 'no'}; B2 en 0 "
             f"{n_es(b2.get('quedan_en_0', -1))}; superposición {got}; nota {got_ph}; estado {m['status']}; lectura "
             f"{state['lectura']}", ok)
        self.assertTrue(ok, json.dumps({"pop": len(pop), "planted": planted, "got": got, "want": want,
                                        "zero": [b2.get("quedan_en_0"), want_zero], "defined": defined,
                                        "top": top, "ph": [got_ph, want_ph], "rest": rest.get("paquetes"),
                                        "main": main.get("nota"), "scope": by_scope.get("nota"),
                                        "b2": b2.get("nota"), "status": m["status"]}, ensure_ascii=False))

    def test_11_thresholds_fallback(self):
        import g1_common as G
        c = copy_root("thrmiss")
        # Unit: the recorded path when it exists, else farms/thresholds.toml (only read, never written)
        existing = c / "thresholds.toml"
        missing = c / "no_existe" / "thresholds.toml"
        unit_ok = (G.thresholds_file({"params": {"thresholds_out": str(existing)}}) == existing
                   and G.thresholds_file({"params": {"thresholds_out": str(missing)}}) == FARMS / "thresholds.toml"
                   and G.THRESHOLDS_DEFAULT == FARMS / "thresholds.toml")
        # End to end: the recorded path is gone, so step 1 reads farms/thresholds.toml, which is not the
        # file of the synthetic stage 2: only the thresholds check fails, and it says which file it used
        mpath = c / CFG["out_dir"] / "02_signals" / "run_metadata.json"
        m02 = json.loads(mpath.read_text(encoding="utf-8"))
        m02["params"]["thresholds_out"] = str(missing)
        mpath.write_text(json.dumps(m02, ensure_ascii=False), encoding="utf-8")
        r = run("g1_1_inventory.py", c, check=False)
        m = ext_meta(c, "1_inventario")
        failed = [ch for ch in m["checks"] if not ch["ok"]]
        ok = (unit_ok and r.returncode == 1 and m["status"] == "failed" and len(failed) == 1
              and "thresholds.toml" in failed[0]["check"]
              and "se usó farms/thresholds.toml" in str(failed[0].get("detail", ""))
              and m["params"]["thresholds_path"] == str(FARMS / "thresholds.toml"))
        case(11, "Paso 1 con la ruta guardada de thresholds.toml inexistente",
             "usa farms/thresholds.toml, lo dice, y lo compara con la etapa 2 (en la raíz armada no coincide: "
             "falla solo esa verificación)",
             f"unitaria {'ok' if unit_ok else 'no'}; código {r.returncode}; fallan: "
             f"{[(ch['check'][:40], str(ch.get('detail', ''))[-45:]) for ch in failed]}", ok)
        self.assertTrue(ok, json.dumps({"unit": unit_ok, "code": r.returncode, "status": m["status"],
                                        "failed": failed, "path": m["params"].get("thresholds_path")},
                                       ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
