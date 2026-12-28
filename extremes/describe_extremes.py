#!/usr/bin/env python3
"""
describe_extremes.py -- parts 2 to 5 of the extremes study. Descriptive: no confirmatory readings. Refuses to
run unless the definitions are frozen.

  --part 3   where the extremes are: stratum (the team's "6 tramos, con pico"), family, year of creation, use
             group (v2), flagged by v1, MAL-ID, and publishing accounts (share of account A, distinct accounts,
             share of the largest and of the 10 largest, accounts with 10 or more). Each group of extremes is
             compared with the rest of its population; Fan-In 0 and the JTMetrics samples as comparison.
  --part 4   the Fan-In extremes against their neighbors (Fan-In 4 to the cut) and the rest (1 to 3): age,
             versions, maintainers, size and files, who uses them (x3 with families, use group), how much their
             Fan-In changes counted only with dependents in A, dependents flagged by v1, S2 >= 2, JTMetrics
             metrics of those in the sample, and the 50 with the most Fan-In (names shown; accounts as labels).
  --part 2   what the tarballs are made of (needs the listing, 2_listing, in status ok): bytes by category
             (frozen rules), dominant category, "same module in multiple versions" (R1 to R4) and redundant
             bytes, for the draws of extremes by size and by files, the extremes of the two JTMetrics samples and
             their rest, and the three controls; the 20 largest of each measure one by one; checks of the
             listing against the profile and against the file counts of the JTMetrics samples.
  --part 5   are the largest also the most used: overlap of the extremes by size or files with the Fan-In
             extremes (observed, expected if independent, ratio), Spearman rho of size and files with the Fan-In
             (Bonett-Wright interval, pooled within strata with both weightings), with and without the
             backfilled group D, and the share of extremes with Fan-In > 0 and with Fan-In 0.

Each part writes its section (sections/part_N.md, not versioned) and its CSVs; report.md links to the frozen
definitions, joins the sections that exist and closes with the pending items of points 1, 2 and 4. Account names
are written only to internal_accounts.csv (not versioned); account A is x3's, identified in memory. Three PNG:
cuts.png (part 5), composition.png (part 2) and size_fanin.png (part 5).

Output: data/extremes/3_description/

    python extremes/describe_extremes.py --part all --partner-dir ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ext_common as E  # noqa: E402   (adds farms/ and strata_relations/ to sys.path)
import rules as R  # noqa: E402
import sample_use_author as SUA  # noqa: E402
import strata_relations as SR  # noqa: E402
import strata_relations_v2 as SR2  # noqa: E402
from common import Run, atomic_write_text, finish, input_info, md_table, resolve_root  # noqa: E402
from ext_common import checks_md, d_en, n_en, p_en  # noqa: E402

LABEL = "Exploratory and descriptive: explores the extreme packages (point 3); changes no decision."
TRANSLATED = "Translated to English; rules and results unchanged (re-run verified)."
FOCUS_YEAR = 2024
NEIGHBOR_MIN = 4                  # part 4: neighbors are Fan-In 4 up to the cut
TOP_N = 50
TOP_ACCOUNTS = 20
EXTREME_COLS = ("e_size", "e_files", "e_fanin", "bf_e_size", "bf_e_files")
METRICS = (("loc", "Lines (`loc`)", "all"), ("n_files", "Measured files (`n_files`)", "all"),
           ("edges_per_file", "Edges per file", "2+"), ("coupled_files_pct", "% coupled files", "2+"),
           ("instability_mean", "Mean instability", "edges"), ("centrality_median", "Median centrality", "2+"))
FILTER_TEXT = {"all": "all", "2+": "2 or more files", "edges": "with internal edges (`edges_per_file` > 0)"}
# use groups of strata_relations_v2 (its values are in Spanish), in its order
USE_EN = {"externo": "external", "interno": "internal", "no_se_sabe": "unknown", "externo_A_0": "external_A_0"}
USE_GROUPS = tuple(USE_EN[g] for g in SR2.GROUPS)
USE_LABEL = {"external": "External", "internal": "Internal", "unknown": "Unknown",
             "external_A_0": "External Fan-In within A = 0"}
WILSON_NOTE = ("Intervals are 95% Wilson intervals and assume independent packages; packages of the same publishing "
               "account are not independent, so the real intervals are wider.")
PENDING = """## Pending items of other points (not analysed here)

- **Point 1, purpose of the packages:** what kind of package the extremes are (for example, whether a package with
  many files is an icon collection or a framework) and why someone publishes something like that. Here we only
  describe what they are made of and where they are.
- **Point 2, function Fan-In and JTMetrics:** the JTMetrics metrics of the extremes that are in the sample are only
  described with medians; they are not analysed or related to function Fan-In.
- **Point 4, full characterization by stratum:** the stratum of the extremes is reported only to place them; the
  characterization of each stratum is left for that point.
- **Point 4, `loc` and repeated builds (seen in part 2; not analysed here):** R1 is more frequent among the `loc`
  extremes of the sample with Fan-In > 0 than in the rest of that sample (table 2.5), so `loc` may count the same
  module in several builds.
"""
FARM_NAMES = ("teanager", "acertea", "rylie", "anakjalanan", "nitroteh")   # noted at checkpoint X1 (seen after)
CATS13 = R.CATEGORIES[:-2] + ("code", R.REPEATED, "other")
CAT_LABEL = {"third_party": "Third-party", "tests": "Tests", "source_maps": "Source maps", "types": "Types",
             "minified": "Minified", "binaries": "Binaries or wasm", "media": "Images, fonts and media",
             "data": "Data or translations", "docs": "Documentation and examples", "styles": "Styles",
             "code": "Code", R.REPEATED: "Repeated builds", "other": "Other"}
CAT_SHORT = {"third_party": "3rd p.", "tests": "Tests", "source_maps": "Maps", "types": "Types", "minified": "Minif.",
             "binaries": "Bin.", "media": "Media", "data": "Data", "docs": "Docs", "styles": "Styles",
             "code": "Code", R.REPEATED: "Rep. builds", "other": "Other"}
GROUPS2 = (("A_size", "Extremes by size (draw)"), ("A_files", "Extremes by files (draw)"),
           ("A_far_size", "Far extremes by size, in the draw (data)"),
           ("A_far_files", "Far extremes by files, in the draw (data)"),
           ("s_positive_e_loc", "Sample with Fan-In > 0: extremes by lines"),
           ("s_positive_e_n_files", "Sample with Fan-In > 0: extremes by measured files"),
           ("s_positive_rest", "Sample with Fan-In > 0: rest"),
           ("s_zero_e_loc", "Sample without Fan-In: extremes by lines"),
           ("s_zero_e_n_files", "Sample without Fan-In: extremes by measured files"),
           ("s_zero_rest", "Sample without Fan-In: rest"),
           ("C_neighbors_size", "Control: size neighbors"), ("C_neighbors_files", "Control: file neighbors"),
           ("C_rest", "Control: rest"))
RULE_COLS = (("r1", "R1, several builds"), ("r1_src", "R1 with `src`"), ("r1_build", "R1 build only"),
             ("r2", "R2, versions in the name"), ("r3", "R3, copies in 2 or more versions"),
             ("with_nm", "With `node_modules`"), ("r4", "R4, identical files (data)"),
             ("same_module", "Same module in multiple versions (R1, R2 or R3)"))
PARTNER_COLS = (("files_in_tarball", "Files in the tarball"), ("lines_supported", "Measurable lines"),
                ("lines_dts", "`.d.ts` lines"), ("lines_min_js", "`.min.js` lines"),
                ("node_modules_files", "Files in `node_modules`"))
NOTE_GROUP = "A_files"          # 2.2: the share of the largest package of this draw is reported, with the row without it
DIGIT_DOT = re.compile(r"\d\.\d")     # cheap prefilter for R2 (a version needs digit.digit)
SURFACE, INK, INK2, GRIDC, AXISC = "#ffffff", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE = "#257de0", "#f47230"
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


# ── small helpers ──────────────────────────────────────────────────────
def read_edges(partner):
    s = pd.read_csv(Path(partner) / "data" / "strata_definition" / "strata.csv", encoding="utf-8")
    s = s[s["configuracion"] == SR.STRATA_CONFIG].sort_values("tramo")       # the partner's column names
    return [int(x) for x in s["desde"]]


def pct_cell(k, n, d=1):
    if not n:
        return "—"
    lo, hi = R.wilson(k, n)
    lo, hi = max(lo, 0.0), min(hi, 1.0)          # rounding can give -0.0
    return f"{p_en(k / n, d)} ({d_en(lo * 100 + 0.0, d)}–{d_en(hi * 100, d)})".replace("-0.", "0.")


def qstats(x):
    v = pd.to_numeric(pd.Series(x), errors="coerce").dropna().to_numpy(float)
    if not len(v):
        return {"n": 0, "q1": np.nan, "median": np.nan, "q3": np.nan}
    q1, md, q3 = np.quantile(v, [0.25, 0.5, 0.75])
    return {"n": int(len(v)), "q1": float(q1), "median": float(md), "q3": float(q3)}


def q_cell(s, d=1, scale=1.0):
    if not s["n"]:
        return "—"
    return f"{d_en(s['median'] / scale, d)} ({d_en(s['q1'] / scale, d)}–{d_en(s['q3'] / scale, d)})"


def year_cell(v):
    if v is None or np.isnan(v):
        return "—"
    return str(int(v)) if float(v).is_integer() else f"{v:.1f}"


def wmedian(values, weights):
    v = pd.to_numeric(pd.Series(values), errors="coerce").to_numpy(float)
    w = np.asarray(weights, dtype=float)
    m = ~np.isnan(v)
    if not m.any():
        return np.nan
    return float(R.wquantile_mid(v[m], w[m], 0.5))


def account_labels(pos, zero, acc_a):
    """Labels of the publishing accounts: 'A' for x3's account A; X1, X2… for the others, ordered by how many
    extremes with Fan-In > 0 they publish (then name), then those that only publish extremes of Fan-In 0."""
    labels = {acc_a: "A"} if acc_a else {}
    i = 1
    for d in (pos, zero):
        ext = d[[c for c in EXTREME_COLS if c in d.columns]].any(axis=1)
        vc = d.loc[ext, "account"].dropna().value_counts()
        for p, _ in sorted(vc.items(), key=lambda t: (-t[1], t[0])):
            if p not in labels:
                labels[p] = f"X{i}"
                i += 1
    return labels


def write_csv(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


# ── data ───────────────────────────────────────────────────────────────
def load_data(root, partner):
    r = Path(root)
    fl = pd.read_parquet(r / E.FLAGS)
    pos = fl[fl["population"] == "fan_in_pos"].reset_index(drop=True)
    zero = fl[fl["population"] == "fan_in_0"].reset_index(drop=True)
    ours, _, _ = SR2.load_ours(root)
    ours = ours.rename(columns={"grupo": "use_group", "externo_A": "external_A"})
    ours["use_group"] = ours["use_group"].map(USE_EN)
    keep = ["name", "n_versions", "n_maintainers", "age_years", "use_group", "external_A"]
    pos = pos.merge(ours[keep], on="name", how="left", validate="one_to_one")
    x3f = pd.read_parquet(r / E.PATHS["x3_families"],
                          columns=["name", "f", "misma_familia", "mismo_autor_fuera", "otros", "no_se_sabe"])
    x3f = x3f.rename(columns={"f": "x3f_f", "misma_familia": "x3f_same_family",
                              "mismo_autor_fuera": "x3f_same_author_outside", "otros": "x3f_others",
                              "no_se_sabe": "x3f_unknown"})
    pos = pos.merge(x3f, on="name", how="left", validate="one_to_one")
    ff = pd.read_parquet(r / E.PATHS["farmfree"],
                         columns=["name", "fan_in_clean", "fan_in_farmfree", "discount_direct", "discount_propagated"])
    pos = pos.merge(ff, on="name", how="left", validate="one_to_one")
    sig = pd.read_parquet(r / E.PATHS["signals"], columns=["name", "mark_direct", "mark_propagated", "s2"])
    marked = set(sig.loc[sig["mark_direct"] | sig["mark_propagated"], "name"])
    pos["s2"] = pos["name"].map(sig.set_index("name")["s2"])
    mal = pd.read_parquet(r / E.PATHS["mal"], columns=["name", "n_mal"])
    mal = set(mal.loc[mal["n_mal"] > 0, "name"])
    edges = read_edges(partner)
    pub, nopub, listed = E.load_accounts(root, E.ACC_ALL)
    for d in (pos, zero):
        d["family"] = d["scope_size"] >= 2
        d["flagged_v1"] = d["name"].isin(marked)
        d["mal_id"] = d["name"].isin(mal)
        d["account"] = d["name"].map(pub)
    pos["stratum"] = SR.assign(pos["fan_in_external"].to_numpy(), edges)
    ext = pos["external_A"].fillna(0).to_numpy()
    pos["stratum_external_A"] = np.where(ext >= 1, SR.assign(ext, edges), 0)
    zero["stratum"] = 0
    ms = pd.read_csv(r / E.SAMPLE_FLAGS, keep_default_na=False, na_values=[""], dtype={"name": str})
    sources = [k for k in E.ACC_ALL if (r / E.PATHS[k]).exists()]
    return {"pos": pos, "zero": zero, "ms": ms, "edges": edges, "acc_a": E.account_a(root), "sources": sources,
            "nopub": nopub}


# ── part 3: where they are ─────────────────────────────────────────────
def part3_groups(pos, zero, ms):
    ht, hf = R.positive(pos["unpacked"]), R.positive(pos["file_count"])
    e_t, e_f, e_i = pos["e_size"].to_numpy(), pos["e_files"].to_numpy(), pos["e_fanin"].to_numpy()
    d_t, d_f = pos["bf_e_size"].to_numpy(bool), pos["bf_e_files"].to_numpy(bool)
    g = [("e_size", "Extremes by size", "pos", e_t),
         ("rest_size", "Not extreme by size (with a value)", "pos", ht & ~e_t),
         ("e_files", "Extremes by files", "pos", e_f),
         ("rest_files", "Not extreme by files (with a value)", "pos", hf & ~e_f),
         ("e_fanin", "Extremes by Fan-In", "pos", e_i),
         ("rest_fanin", "Not extreme by Fan-In", "pos", ~e_i),
         ("e_size_or_files", "By size or files, without backfilled", "pos", e_t | e_f),
         ("e_size_or_files_bf", "By size or files, with backfilled", "pos", e_t | e_f | d_t | d_f),
         ("bf_e_size", "Backfilled: by size (approximate)", "pos", d_t),
         ("bf_e_files", "Backfilled: by files", "pos", d_f),
         ("far_size", "Far extremes by size (data)", "pos", pos["far_size"].to_numpy()),
         ("far_files", "Far extremes by files (data)", "pos", pos["far_files"].to_numpy()),
         ("far_fanin", "Far extremes by Fan-In (data)", "pos", pos["far_fanin"].to_numpy())]
    zt, zf = zero["e_size"].to_numpy(), zero["e_files"].to_numpy()
    g += [("zero_e_size", "Fan-In 0: extremes by size", "zero", zt),
          ("zero_e_files", "Fan-In 0: extremes by files", "zero", zf),
          ("zero_rest", "Fan-In 0: not extreme (with a value)", "zero", R.positive(zero["unpacked"]) & ~(zt | zf))]
    for label, lab in (("positive", "Sample with Fan-In > 0"), ("zero", "Sample without Fan-In")):
        m = ms[ms["sample"] == label]
        el, en = m["e_loc"].astype(bool), m["e_n_files"].astype(bool)
        g += [(f"s_{label}_e_loc", f"{lab}: extremes by lines", f"s_{label}", set(m.loc[el, "name"])),
              (f"s_{label}_e_n_files", f"{lab}: extremes by measured files", f"s_{label}", set(m.loc[en, "name"])),
              (f"s_{label}_rest", f"{lab}: rest", f"s_{label}", set(m.loc[~(el | en), "name"]))]
    return g


def frame_of(data, pop, mask):
    if pop == "pos":
        return data["pos"][mask]
    if pop == "zero":
        return data["zero"][mask]
    label = pop.split("_", 1)[1]
    base = data["pos"] if label == "positive" else data["zero"]
    d = base[base["name"].isin(mask)].copy()
    tr = data["ms"][data["ms"]["sample"] == label].set_index("name")["stratum"]
    d["stratum"] = d["name"].map(tr).astype(int)
    return d


def profile(key, label, pop, d, edges, acc_a, labels):
    n = len(d)
    rows, s = [], {"key": key, "label": label, "pop": pop, "n": n}

    def prop(var, cat, k, nn):
        lo, hi = R.wilson(k, nn)
        rows.append({"group": key, "label": label, "population": pop, "variable": var, "category": cat, "k": int(k),
                     "n": int(nn), "value": k / nn if nn else np.nan, "ci_low": lo, "ci_high": hi})

    def val(var, cat, v):
        rows.append({"group": key, "label": label, "population": pop, "variable": var, "category": cat, "k": None,
                     "n": int(n), "value": v, "ci_low": np.nan, "ci_high": np.nan})

    for var, col in (("family", "family"), ("flagged_v1", "flagged_v1"), ("mal_id", "mal_id")):
        k = int(d[col].sum())
        prop(var, "yes", k, n)
        s[var] = (k, n)
    y = d["created_year"]
    k24 = int((y == FOCUS_YEAR).sum())
    prop("year", str(FOCUS_YEAR), k24, n)
    s["year_2024"] = (k24, n)
    s["median_year"] = float(y.median()) if n else np.nan
    val("year", "median", s["median_year"])
    for yr, k in y.value_counts().sort_index().items():
        rows.append({"group": key, "label": label, "population": pop, "variable": "year_distribution",
                     "category": str(int(yr)), "k": int(k), "n": n, "value": k / n, "ci_low": np.nan,
                     "ci_high": np.nan})
    strata = range(1, len(edges) + 1) if pop != "zero" and pop != "s_zero" else [0]
    s["stratum"] = {}
    for t in strata:
        k = int((d["stratum"] == t).sum())
        prop("stratum", "no Fan-In" if t == 0 else str(t), k, n)
        s["stratum"][t] = (k, n)
    if pop in ("pos", "s_positive"):
        s["use"] = {}
        for gname in USE_GROUPS:
            k = int((d["use_group"] == gname).sum())
            prop("use", gname, k, n)
            s["use"][gname] = (k, n)
    c = d["account"]
    has = c.notna()
    kh = int(has.sum())
    prop("account", "with_account", kh, n)
    s["with_account"] = (kh, n)
    ka = int((c == acc_a).sum()) if acc_a else 0
    prop("account", "account_A", ka, kh)
    s["account_A"] = (ka, kh)
    vc = c[has].value_counts()
    vc = pd.Series(dict(sorted(vc.items(), key=lambda t: (-t[1], t[0]))), dtype=float)
    s["accounts"] = len(vc)
    val("account", "distinct_accounts", len(vc))
    s["largest"] = (labels.get(vc.index[0], "—") if len(vc) else "—", float(vc.iloc[0] / kh) if kh else np.nan)
    rows.append({"group": key, "label": label, "population": pop, "variable": "account", "category": "largest",
                 "k": int(vc.iloc[0]) if len(vc) else 0, "n": kh, "value": s["largest"][1], "ci_low": np.nan,
                 "ci_high": np.nan, "account_label": s["largest"][0]})
    s["top10"] = float(vc.iloc[:10].sum() / kh) if kh else np.nan
    val("account", "share_10_largest", s["top10"])
    s["with10"] = int((vc >= 10).sum())
    s["in_with10"] = float(vc[vc >= 10].sum() / kh) if kh else np.nan
    val("account", "accounts_with_10_or_more", s["with10"])
    val("account", "share_in_accounts_with_10_or_more", s["in_with10"])
    return rows, s


def part3(data, run, out):
    pos, zero, ms, edges, acc_a = data["pos"], data["zero"], data["ms"], data["edges"], data["acc_a"]
    labels = account_labels(pos, zero, acc_a)
    rows, summ = [], []
    for key, label, pop, mask in part3_groups(pos, zero, ms):
        d = frame_of(data, pop, mask)
        r, s = profile(key, label, pop, d, edges, acc_a, labels)
        rows += r
        summ.append(s)
    where = pd.DataFrame(rows)
    if "account_label" not in where.columns:
        where["account_label"] = None
    write_csv(where, out / "where.csv")
    S = {s["key"]: s for s in summ}

    # publishing accounts of the extremes, with labels
    ext_cols = {"e_size": "Size", "e_files": "Files", "e_fanin": "Fan-In", "bf_e_size": "Backf. size",
                "bf_e_files": "Backf. files"}
    acc = pos[pos[list(ext_cols)].any(axis=1) & pos["account"].notna()]
    tab = pd.DataFrame({c: acc.loc[acc[c].astype(bool), "account"].value_counts() for c in ext_cols}).fillna(0).astype(int)
    tab["total"] = acc["account"].value_counts()
    tab["label"] = [labels[p] for p in tab.index]
    tab = tab.sort_values(["total", "label"], ascending=[False, True])
    top = tab.head(TOP_ACCOUNTS)
    if acc_a in tab.index and acc_a not in top.index:
        top = pd.concat([top, tab.loc[[acc_a]]])
    write_csv(top[["label", *ext_cols, "total"]].rename(columns=ext_cols), out / "extreme_accounts.csv")
    internal = pd.DataFrame({"label": list(labels.values()), "publisher": list(labels.keys())})
    write_csv(internal, out / "internal_accounts.csv")

    # checks
    for s in summ:
        tr = sum(k for k, _ in s["stratum"].values())
        ok = tr == s["n"] and (("use" not in s) or sum(k for k, _ in s["use"].values()) == s["n"])
        if not ok:
            run.check(f"Part 3, {s['label']}: strata and uses add up to the group", False, f"{tr} of {s['n']}")
    run.check("Part 3: in each group, the strata (and the uses) add up to the group",
              all(sum(k for k, _ in s["stratum"].values()) == s["n"] and
                  (("use" not in s) or sum(k for k, _ in s["use"].values()) == s["n"]) for s in summ))
    cnt = pd.read_csv(Path(run.out).parent / E.D1.name / "counts.csv").set_index("concept")["value"]
    same = all(int(float(cnt[k])) == S[k]["n"] for k in ("e_size", "e_files", "e_fanin"))
    same &= int(float(cnt["e_union"])) == S["e_size_or_files"]["n"]
    same &= int(float(cnt["zero_e_size"])) == S["zero_e_size"]["n"]
    run.check("Part 3: the groups reproduce the counts of part 1", same)
    run.check("Part 3: account A is identified (from x3)", acc_a is not None)

    # report section
    def prow(s, cols):
        return [s["label"], n_en(s["n"])] + cols

    groups_pos = [S[k] for k in ("e_size", "rest_size", "e_files", "rest_files", "e_fanin", "rest_fanin",
                                 "e_size_or_files", "e_size_or_files_bf", "bf_e_size", "bf_e_files", "far_size",
                                 "far_files", "far_fanin")]
    groups_zero = [S[k] for k in ("zero_e_size", "zero_e_files", "zero_rest")]
    groups_s = [S[k] for k in ("s_positive_e_loc", "s_positive_e_n_files", "s_positive_rest", "s_zero_e_loc",
                               "s_zero_e_n_files", "s_zero_rest")]
    basic = lambda s: prow(s, [pct_cell(*s["family"]), pct_cell(*s["year_2024"]), year_cell(s["median_year"]),
                              pct_cell(*s["flagged_v1"]), pct_cell(*s["mal_id"])])
    head_basic = ["Group", "Packages", "With family", f"Created in {FOCUS_YEAR}", "Median year", "Flagged by v1",
                  "With MAL-ID"]
    k = len(edges)
    stratum_rows = [prow(s, [p_en(s["stratum"][t][0] / s["n"]) if s["n"] else "—" for t in range(1, k + 1)])
                    for s in groups_pos + [S[x] for x in ("s_positive_e_loc", "s_positive_e_n_files", "s_positive_rest")]]
    use_rows = [prow(s, [p_en(s["use"][g][0] / s["n"]) if s["n"] else "—" for g in USE_GROUPS])
                for s in groups_pos + [S[x] for x in ("s_positive_e_loc", "s_positive_e_n_files", "s_positive_rest")]]
    acc_row = lambda s: prow(s, [pct_cell(*s["with_account"]), pct_cell(*s["account_A"]), n_en(s["accounts"]),
                                 f"{s['largest'][0]}: {p_en(s['largest'][1])}", p_en(s["top10"]), n_en(s["with10"]),
                                 p_en(s["in_with10"])])
    head_acc = ["Group", "Packages", "With an observed account", "Account A (of those with an account)",
                "Distinct accounts", "The largest", "The 10 largest", "Accounts with 10 or more",
                "Packages in those accounts"]
    cov_src = ", ".join(data["sources"])
    edges_txt = ", ".join(str(e) for e in edges)
    top_rows = [[r["label"], *[n_en(r[v]) for v in ext_cols.values()], n_en(r["total"])]
                for _, r in top[["label", *ext_cols, "total"]].rename(columns=ext_cols).iterrows()]
    L = ["## Part 3. Where they are\n",
         f"Each group of extremes is compared with the rest of its population. Strata of the team (\"{SR.STRATA_CONFIG}\", "
         f"from {edges_txt}, with the external Fan-In); use with the v2 definition (outside its family: internal if only "
         "its own publishing account uses it). The backfilled packages (group D) are shown apart and in the rows \"with "
         f"backfilled\". {WILSON_NOTE}\n",
         "### 3.1 Family, year, flags and MAL-ID (external Fan-In > 0)\n",
         md_table(head_basic, [basic(s) for s in groups_pos]),
         "### 3.2 Stratum (% of the group)\n",
         md_table(["Group", "Packages"] + [f"Stratum {t}" for t in range(1, k + 1)], stratum_rows),
         "### 3.3 Use, with the v2 definition (% of the group)\n",
         md_table(["Group", "Packages"] + [USE_LABEL[g] for g in USE_GROUPS], use_rows),
         "### 3.4 Publishing accounts\n",
         f"Accounts from {cov_src}. The labels X1, X2… belong to this analysis; account A is x3's. "
         f"{n_en(len(data['nopub'] & set(pos['name'])))} packages with Fan-In > 0 answered without `_npmUser` (not "
         "observable).\n",
         md_table(head_acc, [acc_row(s) for s in groups_pos]),
         "### 3.5 Comparison: Fan-In 0, with the same cuts\n",
         md_table(head_basic, [basic(s) for s in groups_zero]),
         md_table(head_acc, [acc_row(s) for s in groups_zero]),
         "A package with Fan-In 0 has an observed account if it is a dependent of G3 or of G1 (3c and 2c) or if it is "
         "in one of the samples; the others were not downloaded. The coverage is the one in the table.\n",
         "### 3.6 Extremes of the JTMetrics samples (unweighted)\n",
         md_table(head_basic, [basic(s) for s in groups_s]),
         md_table(head_acc, [acc_row(s) for s in groups_s]),
         "### 3.7 The publishing accounts with the most extremes (Fan-In > 0)\n",
         md_table(["Account", *ext_cols.values(), "Total"], top_rows),
         "A package can be extreme by more than one measure; the total counts distinct packages.\n"]
    return "\n".join(L), {"labels": labels}


# ── part 4: the Fan-In extremes ────────────────────────────────────────
def part4(data, run, out, partner, labels):
    pos, edges = data["pos"], data["edges"]
    fence, _, _ = R.fence_log(pos["fan_in_external"])
    f = pos["fan_in_external"].to_numpy()
    e = pos["e_fanin"].to_numpy()
    groups = [("extremes", "Extremes by Fan-In", e),
              ("neighbors", f"Neighbors (Fan-In {NEIGHBOR_MIN} up to the cut)", (f >= NEIGHBOR_MIN) & ~e),
              ("rest", f"Rest (Fan-In 1 to {NEIGHBOR_MIN - 1})", f < NEIGHBOR_MIN),
              ("far_extremes", "Far extremes by Fan-In (data)", pos["far_fanin"].to_numpy())]
    run.check("Part 4: extremes + neighbors + rest = population with Fan-In > 0",
              int(e.sum() + ((f >= NEIGHBOR_MIN) & ~e).sum() + (f < NEIGHBOR_MIN).sum()) == len(pos))
    cuts = pd.read_csv(Path(run.out).parent / E.D1.name / "cuts.csv").set_index("measure")
    run.check("Part 4: the Fan-In cut is the one of part 1", abs(float(cuts.loc["fanin", "fence"]) - fence) < 1e-9,
              d_en(10 ** fence, 6))
    pos = pos.copy()
    pos["size"] = np.where(R.positive(pos["unpacked"]), pos["unpacked"], pos["bf_size_approx"])
    pos["size_approx_used"] = ~R.positive(pos["unpacked"]) & pos["bf_size_approx"].notna()
    pos["files"] = np.where(pos["file_count"].notna(), pos["file_count"], pos["bf_files_3a2a"])
    rows, prof, use, ext_a, marks = [], [], [], [], []

    def add(g, var, stat, v, n=None):
        rows.append({"group": g, "variable": var, "statistic": stat, "value": v, "n": n})

    for key, lab, m in groups:
        d = pos[m]
        n = len(d)
        st = {v: qstats(d[c]) for v, c in (("age", "age_years"), ("versions", "n_versions"),
                                            ("maintainers", "n_maintainers"), ("size", "size"), ("files", "files"))}
        for v, s in st.items():
            for k2 in ("n", "q1", "median", "q3"):
                add(key, v, k2, s[k2])
        add(key, "size", "approximated", int(d["size_approx_used"].sum()))
        prof.append([lab, n_en(n), q_cell(st["age"]), q_cell(st["versions"], 0), q_cell(st["maintainers"], 0),
                     q_cell(st["size"], 2, 1e6), q_cell(st["files"], 0),
                     f"{n_en(n - st['size']['n'])} / {n_en(int(d['size_approx_used'].sum()))}"])
        # who uses them (x3 with families: dependents in A)
        fx = d["x3f_f"]
        inx = fx.notna() & (fx > 0)
        tot = float(fx[inx].sum())
        parts = {}
        for p in ("same_family", "same_author_outside", "others", "unknown"):
            col = d.loc[inx, f"x3f_{p}"]
            parts[p] = (float(col.sum()) / tot if tot else np.nan, float((col / fx[inx]).median()) if inx.any() else np.nan)
            add(key, f"x3f_{p}", "share_of_total", parts[p][0], int(inx.sum()))
            add(key, f"x3f_{p}", "median_per_package", parts[p][1], int(inx.sum()))
        ug = {g: int((d["use_group"] == g).sum()) for g in USE_GROUPS}
        for g, k in ug.items():
            add(key, "use", g, k / n if n else np.nan, n)
        use.append([lab, n_en(n), n_en(int(inx.sum()))] +
                   [f"{p_en(parts[p][0])} / {p_en(parts[p][1])}" for p in ("same_family", "same_author_outside",
                                                                         "others", "unknown")] +
                   [p_en(ug[g] / n) if n else "—" for g in USE_GROUPS])
        # Fan-In counted only with dependents in A
        ea = d["external_A"].fillna(0).to_numpy(float)
        fe = d["fan_in_external"].to_numpy(float)
        ratio = ea / fe
        still = R.extreme_mask(ea, fence)
        moved_down = int((d["stratum_external_A"] < d["stratum"]).sum())
        moved_up = int((d["stratum_external_A"] > d["stratum"]).sum())
        fam_add = (d["fan_in"] - d["fan_in_external"]).to_numpy(float)
        vals = {"ratio_median": float(np.median(ratio)) if n else np.nan,
                "ratio_below_half": float((ratio < 0.5).mean()) if n else np.nan,
                "ratio_above_1": int((ratio > 1).sum()),
                "stop_being_extreme": int((d["e_fanin"].to_numpy() & ~still).sum()),
                "become_extreme": int((~d["e_fanin"].to_numpy() & still).sum()),
                "move_down_stratum": moved_down, "move_up_stratum": moved_up,
                "external_A_0": int((ea < 1).sum()),
                "family_adds_median": float(np.median(fam_add)) if n else np.nan,
                "family_adds_pct_packages": float((fam_add > 0).mean()) if n else np.nan,
                "family_adds_share_total": float(fam_add.sum() / d["fan_in"].sum()) if n else np.nan}
        for k2, v in vals.items():
            add(key, "external_A", k2, v, n)
        ext_a.append([lab, n_en(n), d_en(vals["ratio_median"], 3), p_en(vals["ratio_below_half"]),
                      n_en(vals["stop_being_extreme"]) if key in ("extremes", "far_extremes") else
                      n_en(vals["become_extreme"]),
                      n_en(vals["move_down_stratum"]), n_en(vals["external_A_0"]),
                      f"{d_en(vals['family_adds_median'], 0)} / {p_en(vals['family_adds_pct_packages'])} / "
                      f"{p_en(vals['family_adds_share_total'])}"])
        # dependents flagged by v1, and S2
        fc = d["fan_in_clean"]
        okc = fc.notna() & (fc > 0)
        disc = (d["discount_direct"] + d["discount_propagated"])[okc]
        share_tot = float(disc.sum() / fc[okc].sum()) if okc.any() else np.nan
        share_med = float((disc / fc[okc]).median()) if okc.any() else np.nan
        share_any = float((disc > 0).mean()) if okc.any() else np.nan
        s2n = d["s2"].notna()
        s2k = int((d["s2"] >= 2).sum())
        for k2, v in (("share_of_total", share_tot), ("median_per_package", share_med), ("pct_with_any", share_any)):
            add(key, "dependents_flagged_v1", k2, v, int(okc.sum()))
        add(key, "s2_2_or_more", "pct", s2k / int(s2n.sum()) if s2n.any() else np.nan, int(s2n.sum()))
        marks.append([lab, n_en(int(okc.sum())), p_en(share_tot, 2), p_en(share_med, 2), p_en(share_any),
                      pct_cell(s2k, int(s2n.sum())), pct_cell(int(d["flagged_v1"].sum()), n)])

    # JTMetrics of the extremes that are in the positive sample
    s, _, pm, _, _ = SUA.load_partner_sample(partner, False)
    ms = data["ms"][data["ms"]["sample"] == "positive"][["name", "stratum", "weight"]]
    m = ms.merge(pm[["name"] + [c for c, _, _ in METRICS]], on="name", how="left", validate="one_to_one")
    m = m.merge(pos[["name", "e_fanin"]], on="name", how="left", validate="one_to_one")
    run.check("Part 4: every package of the sample is in the population with Fan-In > 0",
              bool(m["e_fanin"].notna().all()), f"{n_en(int(m['e_fanin'].isna().sum()))} outside")
    m["e_fanin"] = m["e_fanin"].fillna(False).astype(bool)

    def metric_mask(d, filt):
        if filt == "2+":
            return d["n_files"] >= 2
        if filt == "edges":
            return d["edges_per_file"] > 0
        return pd.Series(True, index=d.index)

    jrows, jtab = [], []
    for c, lab, filt in METRICS:
        cells = [lab, FILTER_TEXT[filt]]
        for gk, gm in (("extremes", m["e_fanin"]), ("rest", ~m["e_fanin"])):
            d = m[gm & metric_mask(m, filt)]
            v = wmedian(d[c], d["weight"])
            jrows.append({"metric": c, "filter": filt, "group": gk, "stratum": "all (weighted)", "n": len(d),
                          "median": v})
            cells.append(f"{d_en(v, 2)} ({n_en(len(d))})")
        for t in range(1, len(edges) + 1):
            for gk, gm in (("extremes", m["e_fanin"]), ("rest", ~m["e_fanin"])):
                d = m[gm & (m["stratum"] == t) & metric_mask(m, filt)]
                jrows.append({"metric": c, "filter": filt, "group": gk, "stratum": str(t), "n": len(d),
                              "median": float(d[c].median()) if len(d) else np.nan})
        jtab.append(cells)
    jt = pd.DataFrame(jrows)
    write_csv(jt, out / "fanin_jtmetrics.csv")
    by_t = []
    for c, lab, filt in METRICS:
        r = [lab]
        for t in range(1, len(edges) + 1):
            x = jt[(jt["metric"] == c) & (jt["stratum"] == str(t))].set_index("group")
            r.append(f"{d_en(x.loc['extremes', 'median'], 2)} ({n_en(x.loc['extremes', 'n'])}) / "
                     f"{d_en(x.loc['rest', 'median'], 2)} ({n_en(x.loc['rest', 'n'])})")
        by_t.append(r)
    n_in = int(m["e_fanin"].sum())
    tr_in = m[m["e_fanin"]]["stratum"].value_counts().sort_index()
    tr_rest = m[~m["e_fanin"]]["stratum"].value_counts().sort_index()
    both = [int(t) for t in tr_in.index if t in tr_rest.index]
    span = (lambda s: f"{int(min(s.index))} to {int(max(s.index))}" if len(s) else "—")
    in_both = []
    for c, lab, filt in METRICS:
        x = jt[(jt["metric"] == c) & jt["stratum"].isin([str(t) for t in both])]
        for t in both:
            y = x[x["stratum"] == str(t)].set_index("group")
            in_both.append([f"Stratum {t}", lab, FILTER_TEXT[filt],
                            f"{d_en(y.loc['extremes', 'median'], 2)} ({n_en(y.loc['extremes', 'n'])})",
                            f"{d_en(y.loc['rest', 'median'], 2)} ({n_en(y.loc['rest', 'n'])})"])

    # the 50 with the most Fan-In
    top = pos.sort_values(["fan_in_external", "name"], ascending=[False, True]).head(TOP_N).copy()
    top = top.merge(m[["name", "loc", "n_files"]].rename(columns={"loc": "loc_sample", "n_files": "n_files_sample"}),
                    on="name", how="left")
    top["account"] = [labels.get(c, "—") if isinstance(c, str) else "no account" for c in top["account"]]
    tcols = ["name", "fan_in_external", "fan_in", "external_A", "stratum", "stratum_external_A", "created_year",
             "n_versions", "n_maintainers", "size", "size_approx_used", "files", "use_group", "x3f_same_family",
             "x3f_same_author_outside", "x3f_others", "x3f_unknown", "flagged_v1", "mal_id", "account",
             "loc_sample", "n_files_sample"]
    write_csv(top[tcols], out / "top_fanin.csv")
    write_csv(pd.DataFrame(rows), out / "fanin_extremes.csv")
    run.check("Part 4: the accounts of the list appear only as labels",
              all(re.fullmatch(r"A|X\d+|—|no account", c) for c in top["account"]))
    x3ok = pos["x3f_f"].notna()
    sums = pos.loc[x3ok, ["x3f_same_family", "x3f_same_author_outside", "x3f_others", "x3f_unknown"]].sum(axis=1)
    run.check("Part 4: the four parts of x3 with families add up to its Fan-In",
              bool((sums == pos.loc[x3ok, "x3f_f"]).all()))
    note = farm_note(pos)
    if note:
        atomic_write_text(out / "sections" / "pending_farms.md", note)

    trow = [[r["name"], n_en(r["fan_in_external"]), n_en(r["external_A"]), str(int(r["stratum"])),
             str(int(r["created_year"])), n_en(r["n_versions"]), n_en(r["n_maintainers"]),
             d_en(r["size"] / 1e6, 2) + (" ≈" if r["size_approx_used"] else ""), n_en(r["files"]),
             USE_LABEL.get(r["use_group"], "—"), "yes" if r["flagged_v1"] else "", r["account"],
             n_en(r["loc_sample"]) if pd.notna(r["loc_sample"]) else ""] for _, r in top.iterrows()]
    L = ["## Part 4. The ones with the most Fan-In\n",
         f"Extremes by external Fan-In (above the cut of the frozen definitions), against their neighbors (Fan-In "
         f"{NEIGHBOR_MIN} up to the cut) and the rest (1 to {NEIGHBOR_MIN - 1}). The size and files of the packages "
         "without a value in the profile (almost all from before 2018) are the backfilled ones from 3a and 2a; the size "
         "is approximate.\n",
         "### 4.1 Profile: median (Q1–Q3)\n",
         md_table(["Group", "Packages", "Age (years)", "Versions", "Maintainers", "Size (MB)", "Files",
                   "Without size / approximate"], prof),
         "### 4.2 Who uses them\n",
         "Parts of x3 with families, over the dependents in A: share of the total Fan-In / median per package. Use "
         "with the v2 definition.\n",
         md_table(["Group", "Packages", "With dependents in A", "Same family", "Same author outside", "Others",
                   "Unknown"] + [USE_LABEL[g] for g in USE_GROUPS], use),
         "### 4.3 Fan-In counted only with dependents in A\n",
         "Ratio external Fan-In within A / external Fan-In (median and % below half); how many stop being extremes "
         "(or become extremes) with the same cut; how many move down a stratum (including those left at 0); how many "
         "are left with external Fan-In within A = 0; and what the family adds (`fan_in` − `fan_in_external`: "
         "median / % of packages with some / share of the total Fan-In).\n",
         md_table(["Group", "Packages", "Median ratio", "Below half", "Stop (or start) being extremes",
                   "Move down a stratum", "Within A = 0", "Family adds"], ext_a),
         "### 4.4 Dependents flagged by v1 and identical sets\n",
         "Share of the clean Fan-In that comes from dependents flagged by v1 (`05_fanin`: total / median per package / "
         "% with any); % that shares exactly its set of dependents with another package (S2 ≥ 2); and % flagged by v1 "
         "itself. Data, without a reading.\n",
         md_table(["Group", "With clean Fan-In", "Of the total", "Median", "With any", "S2 ≥ 2", "Flagged by v1"],
                  marks),
         "### 4.5 JTMetrics metrics of those in the sample\n",
         f"{n_en(n_in)} Fan-In extremes are in the sample with Fan-In > 0 (by stratum: "
         f"{', '.join(f'{int(t)}: {n_en(v)}' for t, v in tr_in.items())}). Medians weighted with N_h/n_h (packages in "
         "parentheses); the structural ones, with the filters of v2.\n",
         md_table(["Metric", "Filter", "Extremes", "Rest of the sample"], jtab),
         f"**No clear difference.** The weighted medians mix strata: the Fan-In extremes of the sample are in strata "
         f"{span(tr_in)} and the rest in strata {span(tr_rest)}, so the difference in the table above cannot be "
         "attributed to being an extreme. "
         + (f"The only stratum with both groups is {both[0]}:\n" if len(both) == 1 else
            f"The strata with both groups are {', '.join(map(str, both))}:\n" if both else
            "No stratum has both groups.\n"),
         md_table(["Stratum", "Metric", "Filter", "Extremes", "Rest"], in_both) if in_both else "",
         "By stratum, unweighted (extremes / rest, with packages in parentheses):\n",
         md_table(["Metric"] + [f"Stratum {t}" for t in range(1, len(edges) + 1)], by_t),
         f"### 4.6 The {TOP_N} with the most external Fan-In\n",
         "≈: approximate size. Publishing accounts as labels (A is x3's). Lines: `loc` if it is in the sample.\n",
         md_table(["Package", "External Fan-In", "Within A", "Stratum", "Year", "Versions", "Maintainers",
                   "Size (MB)", "Files", "Use", "Flagged v1", "Account", "Lines"], trow)]
    return "\n".join(L)


def farm_note(pos):
    """Pending item for the farms line, noted at checkpoint X1 (seen after, no test; not analysed here)."""
    d = pos[pos["name"].isin(FARM_NAMES)].set_index("name").reindex(list(FARM_NAMES))
    if d["fan_in_external"].isna().any():
        return ""
    diff = (d["fan_in_external"] - d["external_A"].fillna(0)).astype(int)
    k_flagged = int(d["flagged_v1"].sum())
    strata = sorted(set(int(t) for t in d["stratum"]))
    names = ", ".join(f"`{x}`" for x in FARM_NAMES[:-1]) + f" and `{FARM_NAMES[-1]}`"
    dif_txt = (f"is exactly {n_en(diff.iloc[0])} in all five, which suggests that the same dependents are excluded "
               "(not verified in this point)" if diff.nunique() == 1 else
               "is " + ", ".join(n_en(v) for v in diff))
    return (f"- **For the farms line (noted at checkpoint X1; seen after, without a test; not analysed here):** in "
            f"{names}, the external Fan-In minus the external Fan-In within A {dif_txt}. "
            f"{'None is flagged' if k_flagged == 0 else f'{k_flagged} are flagged'} by v1, and "
            f"{'all five are in stratum ' + str(strata[0]) if len(strata) == 1 else 'they are in strata ' + ', '.join(map(str, strata))}.\n")


# ── part 2: what the tarballs are made of ──────────────────────────────
def listing_status(root):
    p = Path(root) / E.D2_LIST / "run_metadata.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8")).get("status")


def compose_packages(root):
    """One row per listed pair (name, version): bytes by category (CATS13), dominant category and R1 to R4, with
    the frozen rules. Only regular files count; the unit is the byte."""
    r = Path(root)
    pk = pd.read_parquet(r / E.D2_LIST / "packages.parquet")
    fa = pd.read_parquet(r / E.D2_LIST / "files.parquet")
    fa = fa[fa["kind"] == "file"].sort_values(["name", "version", "path"], kind="stable").reset_index(drop=True)
    names, vers = fa["name"].to_numpy(object), fa["version"].to_numpy(object)
    paths = fa["path"].tolist()
    sizes = [int(x) for x in fa["size"].to_numpy(np.int64)]
    hashes = [h if isinstance(h, str) else None for h in fa["hash"].tolist()]
    nmv = [v if isinstance(v, str) else None for v in fa["nm_version"].tolist()]
    cats = [R.category(p) for p in paths]
    rows = []
    if len(fa):
        brk = np.flatnonzero((names[1:] != names[:-1]) | (vers[1:] != vers[:-1])) + 1
        bounds = zip(np.r_[0, brk], np.r_[brk, len(fa)])
    else:
        bounds = []
    for s, e in bounds:
        P, S, C = paths[s:e], sizes[s:e], cats[s:e]
        code = [(p, z, c) for p, z, c in zip(P, S, C) if c in ("code", "minified")]
        r1v, rep = R.r1(code), R.r1_repeated_paths(code)
        cb = dict.fromkeys(CATS13, 0)
        for p, z, c in zip(P, S, C):
            cb[R.REPEATED if (c == "code" and p in rep) else c] += z
        r2v = R.r2([(p, z) for p, z in zip(P, S) if DIGIT_DOT.search(p)])
        r3v = R.r3([(p, v) for p, v in zip(P, nmv[s:e]) if "node_modules" in p.lower()])
        r4v = R.r4([(z, h) for z, h in zip(S, hashes[s:e]) if z > 0 and h])
        total = sum(S)
        dom = max(CATS13, key=lambda c: (cb[c], -CATS13.index(c))) if total else "no bytes"
        rows.append({"name": names[s], "version": vers[s], "files": e - s, "bytes": total,
                     **{f"b_{c}": cb[c] for c in CATS13}, "dominant": dom, **r1v, **r2v, **r3v, **r4v,
                     "same_module": R.same_module_several_versions(r1v, r2v, r3v)})
    comp = pd.DataFrame(rows)
    keep = ["name", "version", "groups", "pass", "status", "unpacked"]
    comp = pk[keep].merge(comp, on=["name", "version"], how="left", validate="one_to_one")
    ok = comp["status"] == "ok"
    num = ["files", "bytes", *[f"b_{c}" for c in CATS13], "r1_repeated_modules", "r1_repeated_bytes",
           "r1_with_src", "r1_build_only", "r2_paths", "r2_extra_bytes", "r3_packages", "r3_multi_paths",
           "r3_multi_versions", "r4_groups", "r4_files", "r4_repeated_bytes"]
    for c in num:                                    # an ok tarball with no regular file has zeros
        comp.loc[ok, c] = comp.loc[ok, c].fillna(0)
    for c in ("r1", "r2", "r3", "same_module"):
        comp[c] = comp[c].astype("boolean")
        comp.loc[ok, c] = comp.loc[ok, c].fillna(False)
    comp.loc[ok, "dominant"] = comp.loc[ok, "dominant"].fillna("no bytes")
    return comp


def groups2(comp, ms, pos):
    lists = comp["groups"].str.split(";")
    has = (lambda k: lists.apply(lambda L: k in L).to_numpy(bool))
    name = comp["name"]
    g = {"A_size": has("A_size"), "A_files": has("A_files")}
    g["A_far_size"] = g["A_size"] & name.isin(set(pos.loc[pos["far_size"], "name"])).to_numpy()
    g["A_far_files"] = g["A_files"] & name.isin(set(pos.loc[pos["far_files"], "name"])).to_numpy()
    for label, bkey in (("positive", "B_positive"), ("zero", "B_zero")):
        m = ms[ms["sample"] == label]
        el, en = set(m.loc[m["e_loc"].astype(bool), "name"]), set(m.loc[m["e_n_files"].astype(bool), "name"])
        inb = has(bkey)
        g[f"s_{label}_e_loc"] = inb & name.isin(el).to_numpy()
        g[f"s_{label}_e_n_files"] = inb & name.isin(en).to_numpy()
        g[f"s_{label}_rest"] = inb & ~name.isin(el | en).to_numpy()
    for k in ("C_neighbors_size", "C_neighbors_files", "C_rest"):
        g[k] = has(k)
    g["A_top_size"], g["A_top_files"] = has("A_top_size"), has("A_top_files")
    return g


def summarize2(key, label, d):
    ok = d[d["status"] == "ok"]
    n, tot = len(ok), float(ok["bytes"].sum()) if len(ok) else 0.0
    per = ok[ok["bytes"] > 0]
    s = {"key": key, "label": label, "n_group": len(d), "n": n, "not_ok": len(d) - n,
         "statuses": d.loc[d["status"] != "ok", "status"].value_counts().to_dict(), "bytes": tot,
         "files": int(ok["files"].sum()) if n else 0,
         "share": {c: float(ok[f"b_{c}"].sum()) / tot if tot else np.nan for c in CATS13},
         "median": {c: float((per[f"b_{c}"] / per["bytes"]).median()) if len(per) else np.nan for c in CATS13},
         "dom": {c: int((ok["dominant"] == c).sum()) for c in (*CATS13, "no bytes")}}
    flags = {"r1": ok["r1"].astype(bool), "r1_src": ok["r1_with_src"] > 0, "r1_build": ok["r1_build_only"] > 0,
             "r2": ok["r2"].astype(bool), "r3": ok["r3"].astype(bool), "with_nm": ok["r3_packages"] > 0,
             "r4": ok["r4_groups"] > 0, "same_module": ok["same_module"].astype(bool)}
    s["flags"] = {k: (int(v.sum()), n) for k, v in flags.items()}
    s["red"] = {k: (float(ok[c].sum()) / tot if tot else np.nan,
                    float((per[c] / per["bytes"]).median()) if len(per) else np.nan)
                for k, c in (("r1", "r1_repeated_bytes"), ("r2", "r2_extra_bytes"), ("r4", "r4_repeated_bytes"))}
    return s


def top_cats(row, k=3):
    if not row["bytes"]:
        return "—"
    v = sorted(((row[f"b_{c}"] / row["bytes"], c) for c in CATS13), key=lambda t: (-t[0], CATS13.index(t[1])))
    return ", ".join(f"{CAT_SHORT[c]} {p_en(x, 0)}" for x, c in v[:k] if x >= 0.005) or "—"


def rules_cell(row):
    on = [lab for lab, ok in (("R1", row["r1"]), ("R2", row["r2"]), ("R3", row["r3"]), ("R4", row["r4_groups"] > 0))
          if ok is True or (ok is not pd.NA and bool(ok))]
    return ", ".join(on) if on else "—"


def largest_note(comp, mask, S, tops_size):
    """2.2 note: the share of the group's bytes held by its largest package, and the share row without it."""
    d = comp[mask]
    ok = d[d["status"] == "ok"]
    if len(ok) < 2:
        return "", None
    big = ok.sort_values(["bytes", "name"], ascending=[False, True]).iloc[0]
    tot = float(ok["bytes"].sum())
    dom = big["dominant"]
    rest = summarize2(NOTE_GROUP, f"{S['label']}, without `{big['name']}` (data)", d[d["name"] != big["name"]])
    ranked = list(tops_size["name"])
    where = (f"row {ranked.index(big['name']) + 1} of table 2.7" if big["name"] in ranked else
             f"{d_en(big['bytes'] / 1e9, 2)} GB in the listing")
    mostly = rest["share"][dom] < 0.5 * S["share"][dom]
    text = (f"In the draw of extremes by files, the largest package, `{big['name']}` ({where}), holds "
            f"{p_en(big['bytes'] / tot)} of the group's bytes, {p_en(big[f'b_{dom}'] / big['bytes'])} of them in the "
            f"category {CAT_LABEL[dom].lower()}"
            + (f", so the share of {CAT_LABEL[dom].lower()} in that row comes mostly from this one package" if mostly
               else "") + ". The same row without it, as data:\n")
    return text, rest


def part2(data, run, out, root, partner, labels):
    r = Path(root)
    pos, ms, acc_a = data["pos"], data["ms"], data["acc_a"]
    comp = compose_packages(root)
    g = groups2(comp, ms, pos)
    # checks of the listing
    dl = pd.read_csv(r / E.DOWNLOAD, keep_default_na=False, na_values=[""], dtype={"name": str, "version": str})
    run.check("Part 2: one row per name-version pair of the download list",
              len(comp) == len(dl) and set(zip(comp["name"], comp["version"])) == set(zip(dl["name"], dl["version"])))
    ok = comp["status"] == "ok"
    cat_sum = comp.loc[ok, [f"b_{c}" for c in CATS13]].sum(axis=1)
    run.check("Part 2: in each package, the categories add up to its bytes",
              bool((cat_sum == comp.loc[ok, "bytes"]).all()),
              f"{n_en(int((cat_sum != comp.loc[ok, 'bytes']).sum()))} different")
    diff_rep = comp.loc[ok, f"b_{R.REPEATED}"] != comp.loc[ok, "r1_repeated_bytes"]
    run.check("Part 2: the bytes of repeated builds are those of R1", not bool(diff_rep.any()),
              f"{n_en(int(diff_rep.sum()))} packages differ")
    fl = pd.read_parquet(r / E.FLAGS, columns=["name", "unpacked", "file_count"])
    prof = pd.read_parquet(r / E.PATHS["population"], columns=["name", "latest"]).merge(fl, on="name", how="left")
    lv = comp[ok].merge(prof, on="name", how="left", suffixes=("", "_profile"))
    lv = lv[(lv["version"] == lv["latest"]) & lv["unpacked_profile"].notna()]
    vs = {"bytes_exact": float((lv["bytes"] == lv["unpacked_profile"]).mean()),
          "bytes_1pct": float(((lv["bytes"] - lv["unpacked_profile"]).abs() <= 0.01 * lv["unpacked_profile"]).mean()),
          "files_exact": float((lv["files"] == lv["file_count"]).mean()),
          "files_1pct": float(((lv["files"] - lv["file_count"]).abs() <= 0.01 * lv["file_count"]).mean()),
          "n": len(lv)}
    psamp = []
    for zero in (False, True):
        s, _, _, _, _ = SUA.load_partner_sample(partner, zero)
        for c, _ in PARTNER_COLS + (("files_skipped", ""),):
            s[c] = pd.to_numeric(s[c], errors="coerce") if c in s.columns else np.nan
        s["sample"] = "zero" if zero else "positive"
        psamp.append(s[["name", "sample", *[c for c, _ in PARTNER_COLS], "files_skipped"]])
    psamp = pd.concat(psamp, ignore_index=True)
    bpairs = comp[ok & (g["s_positive_e_loc"] | g["s_positive_e_n_files"] | g["s_positive_rest"] |
                        g["s_zero_e_loc"] | g["s_zero_e_n_files"] | g["s_zero_rest"])]
    bp = bpairs.merge(psamp, on="name", how="inner", validate="one_to_one")
    ftb = bp["files_in_tarball"] + bp["files_skipped"].fillna(0)
    vs["sample_n"] = int(ftb.notna().sum())
    vs["sample_exact"] = float((bp["files"] == ftb)[ftb.notna()].mean()) if ftb.notna().any() else np.nan
    write_csv(pd.DataFrame([vs]), out / "listing_vs_profile.csv")
    # groups
    S = {}
    comp_rows, rule_rows = [], []
    for key, label in GROUPS2:
        s = summarize2(key, label, comp[g[key]])
        S[key] = s
        for c in CATS13:
            comp_rows.append({"group": key, "label": label, "packages": s["n"], "category": c,
                              "share_of_total": s["share"][c], "median_per_package": s["median"][c],
                              "pct_dominant": s["dom"][c] / s["n"] if s["n"] else np.nan})
        for k, (kk, nn) in s["flags"].items():
            lo, hi = R.wilson(kk, nn)
            rule_rows.append({"group": key, "label": label, "measure": k, "k": kk, "n": nn,
                              "value": kk / nn if nn else np.nan, "ci_low": lo, "ci_high": hi})
        for k, (tot_share, med) in s["red"].items():
            rule_rows.append({"group": key, "label": label, "measure": f"bytes_{k}_share_of_total", "k": None,
                              "n": s["n"], "value": tot_share, "ci_low": np.nan, "ci_high": np.nan})
            rule_rows.append({"group": key, "label": label, "measure": f"bytes_{k}_median_per_package", "k": None,
                              "n": s["n"], "value": med, "ci_low": np.nan, "ci_high": np.nan})
    write_csv(pd.DataFrame(comp_rows), out / "composition.csv")
    write_csv(pd.DataFrame(rule_rows), out / "same_module.csv")
    run.check("Part 2: the draws and the controls have their packages (A 1,000 and 1,000; C 500, 500 and 500)",
              all(S[k]["n_group"] == min(1000, int(pos[c].sum())) for k, c in (("A_size", "e_size"),
                                                                              ("A_files", "e_files")))
              and all(S[k]["n_group"] <= 500 for k in ("C_neighbors_size", "C_neighbors_files", "C_rest")),
              ", ".join(f"{k} {n_en(S[k]['n_group'])}" for k in ("A_size", "A_files", "C_neighbors_size",
                                                                  "C_neighbors_files", "C_rest")))
    mm = ms.groupby("sample").size()
    run.check("Part 2: the samples are complete in the list", all(
        sum(S[f"s_{lab}_{x}"]["n_group"] for x in ("e_loc", "e_n_files", "rest")) -
        int((ms[ms["sample"] == lab]["e_loc"].astype(bool) & ms[ms["sample"] == lab]["e_n_files"].astype(bool)).sum())
        == int(mm.get(lab, 0)) for lab in ("positive", "zero")))
    comp.to_parquet(out / "package_composition.parquet", index=False)

    # columns of the JTMetrics samples, as data
    prow = []
    for key in ("s_positive_e_loc", "s_positive_e_n_files", "s_positive_rest", "s_zero_e_loc", "s_zero_e_n_files",
                "s_zero_rest"):
        d = comp[g[key] & ok][["name"]].merge(psamp, on="name", how="inner")
        prow.append([S[key]["label"], n_en(len(d))] + [q_cell(qstats(d[c]), 0) for c, _ in PARTNER_COLS])

    # the 20 largest of each measure, and the largest of each sample
    pidx = pos.set_index("name")

    def account_of(nm):
        c = pidx["account"].get(nm)
        return labels.get(c, "—") if isinstance(c, str) else "no account"
    tops = {}
    for key, measure, col in (("A_top_size", "size", "unpacked"), ("A_top_files", "files", "file_count")):
        drawn = g["A_size"] if measure == "size" else g["A_files"]
        d = comp[g[key]].copy()
        d["value"] = d["name"].map(pidx[col])
        d["in_draw"] = drawn[g[key]]
        d = d.sort_values(["value", "name"], ascending=[False, True])
        d["account"] = d["name"].map(lambda x: account_of(x))
        d["composition"] = [top_cats(row) if row["status"] == "ok" else row["status"] for _, row in d.iterrows()]
        d["rules"] = [rules_cell(row) if row["status"] == "ok" else "—" for _, row in d.iterrows()]
        tops[measure] = d
        cols = ["name", "version", "value", "in_draw", "status", "bytes", "files", *[f"b_{c}" for c in CATS13],
                "dominant", "r1", "r1_repeated_bytes", "r2", "r2_extra_bytes", "r3", "r3_multi_versions",
                "r4_groups", "r4_repeated_bytes", "same_module", "account"]
        write_csv(d[cols], out / f"top_{measure}.csv")
    tm = []
    for lab in ("positive", "zero"):
        m = ms[ms["sample"] == lab]
        bkey = "B_positive" if lab == "positive" else "B_zero"
        cb = comp[comp["groups"].str.split(";").apply(lambda L: bkey in L)]
        for col in ("loc", "n_files"):
            t = m.sort_values([col, "name"], ascending=[False, True]).head(20)[["name", "stratum", "loc", "n_files"]]
            t = t.merge(cb, on="name", how="left")
            t.insert(0, "sample", lab)
            t.insert(1, "measure", col)
            tm.append(t)
    write_csv(pd.concat(tm, ignore_index=True)[["sample", "measure", "name", "stratum", "loc", "n_files", "status",
                                                "bytes", "files", *[f"b_{c}" for c in CATS13], "dominant", "r1",
                                                "r2", "r3", "r4_groups", "same_module"]], out / "top_samples.csv")

    draw_composition(S, out / "composition.png")
    run.counts.update({"part2_pairs": len(comp), "part2_ok": int(ok.sum()),
                       "part2_files": int(comp.loc[ok, "files"].sum())})
    note_text, note_row = largest_note(comp, g[NOTE_GROUP], S[NOTE_GROUP], tops["size"])

    # report section
    main_groups = [k for k, _ in GROUPS2]
    cov = [[S[k]["label"], n_en(S[k]["n_group"]), n_en(S[k]["n"]),
            ", ".join(f"{st}: {n_en(v)}" for st, v in S[k]["statuses"].items()) or "—"] for k in main_groups]
    share_row = lambda s: [s["label"], n_en(s["n"])] + [p_en(s["share"][c]) for c in CATS13]
    share_rows = [share_row(S[k]) for k in main_groups]
    med_rows = [[S[k]["label"], n_en(S[k]["n"])] + [p_en(S[k]["median"][c]) for c in CATS13] for k in main_groups]
    dom_rows = [[S[k]["label"], n_en(S[k]["n"])] +
                [p_en(S[k]["dom"][c] / S[k]["n"]) if S[k]["n"] else "—" for c in CATS13] for k in main_groups]
    rule_tab = [[S[k]["label"], n_en(S[k]["n"])] + [pct_cell(*S[k]["flags"][f]) for f, _ in RULE_COLS]
                for k in main_groups]
    red_tab = [[S[k]["label"], n_en(S[k]["n"])] +
               [f"{p_en(S[k]['red'][x][0])} / {p_en(S[k]['red'][x][1])}" for x in ("r1", "r2", "r4")]
               for k in main_groups]

    def top_rows(d, unit):
        return [[row["name"], (d_en(row["value"] / 1e6, 1) if unit == "MB" else n_en(row["value"])),
                 "yes" if row["in_draw"] else "", row["composition"], row["rules"],
                 ("yes" if bool(row["same_module"]) else "no") if row["status"] == "ok" else "—", row["account"]]
                for _, row in d.iterrows()]
    head_top = ["Package", "{}", "In the draw", "Composition (3 largest)", "Rules", "Same module", "Account"]
    cat_head = [CAT_SHORT[c] for c in CATS13]
    L = ["## Part 2. What they are made of\n",
         "Streaming listing of the tarballs (nothing extracted or stored). Version `latest` of the profile in the draws "
         "A and the controls C; `latest_p2` (the one JTMetrics measured) in the samples. Only regular files count; the "
         "unit is the byte. Shares of packages carry a Wilson interval; in the samples they are unweighted. The "
         "extremes of Fan-In 0 and group D were not downloaded: they have no composition.\n",
         "### 2.1 Coverage of the listing\n",
         md_table(["Group", "In the list", "Listed", "Not listed"], cov),
         f"Listing against the profile (pairs whose version is the profile's `latest`, {n_en(vs['n'])}): the sum of the "
         f"files equals `unpacked` in {p_en(vs['bytes_exact'])} (within 1%: {p_en(vs['bytes_1pct'])}); the number of "
         f"files equals `file_count` in {p_en(vs['files_exact'])} (within 1%: {p_en(vs['files_1pct'])}). In the "
         f"samples, the number of files equals `files_in_tarball` + `files_skipped` of the JTMetrics sample in "
         f"{p_en(vs['sample_exact'])} of {n_en(vs['sample_n'])}.\n",
         "### 2.2 Composition: share of the group's bytes\n",
         "Bytes of each category over the bytes of the group. Abbreviations: "
         + "; ".join(f"{CAT_SHORT[c]} = {CAT_LABEL[c].lower()}" for c in CATS13) + ".\n",
         md_table(["Group", "Packages"] + cat_head, share_rows),
         note_text,
         md_table(["Group", "Packages"] + cat_head, [share_row(note_row)]) if note_row else "",
         "![Composition](composition.png)\n",
         "### 2.3 Composition: median per package\n",
         "Median, among the packages of the group, of the share of their bytes in each category. The medians of a row "
         "do not add up to 100%.\n",
         md_table(["Group", "Packages"] + cat_head, med_rows),
         "### 2.4 Heaviest category (% of packages)\n",
         md_table(["Group", "Packages"] + cat_head, dom_rows),
         "### 2.5 Same module in multiple versions (% of packages)\n",
         "Rules of section 5 of the definitions. \"With `node_modules`\" is data: it carries some copied dependency, in "
         "one or more versions.\n",
         md_table(["Group", "Packages"] + [lab for _, lab in RULE_COLS], rule_tab),
         "Redundant bytes: share of the group's total / median per package. They overlap, so they are not added up.\n",
         md_table(["Group", "Packages", "Repeated builds (R1)", "Extra versions (R2)", "Identical files (R4)"],
                  red_tab),
         "### 2.6 The samples: columns of the JTMetrics sample (data)\n",
         "Median (Q1–Q3) per package, from its `sample.csv`.\n",
         md_table(["Group", "Packages"] + [lab for _, lab in PARTNER_COLS], prow),
         "### 2.7 The 20 largest by size\n",
         "One by one; they count in the estimates above only if they came out in the draw. Publishing accounts as "
         "labels.\n",
         md_table([h.format("Size (MB)") for h in head_top], top_rows(tops["size"], "MB")),
         "### 2.8 The 20 with the most files\n",
         md_table([h.format("Files") for h in head_top], top_rows(tops["files"], "n")),
         "The 20 largest of each sample, by lines and by measured files, with their composition, are in "
         "`top_samples.csv`.\n"]
    return "\n".join(L)


# ── part 5: are the largest also the most used ─────────────────────────
def part5(data, run, out):
    pos, zero, edges = data["pos"], data["zero"], data["edges"]
    cuts = pd.read_csv(Path(run.out).parent / E.D1.name / "cuts.csv").set_index("measure")
    ft, ff, fi = (float(cuts.loc[k, "fence"]) for k in ("size", "files", "fanin"))
    u, fc = pos["unpacked"].to_numpy(float), pos["file_count"].to_numpy(float)
    f = pos["fan_in_external"].to_numpy(float)
    size_bf = np.where(R.positive(u), u, pos["bf_size_approx"].to_numpy(float))
    files_bf = np.where(np.isfinite(fc), fc, pos["bf_files_3a2a"].to_numpy(float))
    eF = pos["e_fanin"].to_numpy(bool)
    stratum = pos["stratum"].to_numpy()
    variants = (("without", "Without backfilled", u, fc), ("with", "With backfilled (group D)", size_bf, files_bf))
    rows, ov, rh = [], [], []
    run.check("Part 5: the extremes without backfilled are those of part 1",
              bool((R.extreme_mask(u, ft) == pos["e_size"].to_numpy()).all() and
                   (R.extreme_mask(fc, ff) == pos["e_files"].to_numpy()).all() and
                   (R.extreme_mask(f, fi) == eF).all()))
    for vk, vlab, vt, vf in variants:
        ht, hf = R.positive(vt), R.positive(vf)
        et, ef = R.extreme_mask(vt, ft), R.extreme_mask(vf, ff)
        for mk, mlab, frame, X in (("size", "Size", ht, et), ("files", "Files", hf, ef),
                                   ("size_or_files", "Size or files", ht | hf, et | ef)):
            N, nX, nF, both = int(frame.sum()), int(X.sum()), int((eF & frame).sum()), int((X & eF).sum())
            exp = nX * nF / N if N else np.nan
            rows.append({"table": "overlap", "variant": vk, "measure": mk, "frame": N, "extremes_measure": nX,
                         "fanin_extremes_in_frame": nF, "both": both, "expected": exp,
                         "observed_over_expected": both / exp if exp else np.nan})
            ov.append([vlab, mlab, n_en(N), n_en(nX), n_en(nF), n_en(both), d_en(exp, 1),
                       d_en(both / exp, 2) if exp else "—"])
        for mk, mlab, v in (("size", "Size", vt), ("files", "Files", vf)):
            m = R.positive(v)
            rho, n = SR.spearman(v[m], f[m]), int(m.sum())
            ci = SR.bw_interval(rho, n)
            rs, ns = [], []
            for t in range(1, len(edges) + 1):
                mt = m & (stratum == t)
                rs.append(SR.spearman(v[mt], f[mt]))
                ns.append(int(mt.sum()))
                rows.append({"table": "rho_stratum", "variant": vk, "measure": mk, "stratum": t, "n": ns[-1],
                             "rho": rs[-1]})
            pn, cin = SR.pooled(rs, ns, "n")
            pe, cie = SR.pooled(rs, ns, "igual")          # strata_relations' name for equal weights
            rows.append({"table": "rho", "variant": vk, "measure": mk, "n": n, "rho": rho, "ci_low": ci[0],
                         "ci_high": ci[1], "pooled_n": pn, "pooled_n_low": cin[0], "pooled_n_high": cin[1],
                         "pooled_equal": pe, "pooled_equal_low": cie[0], "pooled_equal_high": cie[1]})
            rh.append([vlab, mlab, n_en(n), f"{d_en(rho, 3)} {fmt_ci(ci)}", f"{d_en(pn, 3)} {fmt_ci(cin)}",
                       f"{d_en(pe, 3)} {fmt_ci(cie)}", " · ".join(d_en(x, 2) for x in rs)])
    # Fan-In > 0 against Fan-In 0
    sh = []
    for plab, d in (("External Fan-In > 0", pos), ("Fan-In 0", zero)):
        cells = [plab]
        for mk, col, ecol in (("size", "unpacked", "e_size"), ("files", "file_count", "e_files")):
            n, k = int(R.positive(d[col]).sum()), int(d[ecol].sum())
            lo, hi = R.wilson(k, n)
            rows.append({"table": "fanin_pos_vs_zero", "variant": plab, "measure": mk, "n": n, "k": k,
                         "value": k / n if n else np.nan, "ci_low": lo, "ci_high": hi})
            cells += [n_en(n), pct_cell(k, n, 2)]
        sh.append(cells)
    write_csv(pd.DataFrame(rows), out / "relation.csv")
    co = pd.DataFrame(rows)
    co = co[(co["table"] == "overlap") & (co["variant"] == "without")].set_index("measure")
    quad = {"both": int(co.loc["size", "both"])}
    ht, et = R.positive(u), pos["e_size"].to_numpy()
    quad.update({"size_only": int((et & ~eF).sum()), "fanin_only": int((ht & ~et & eF).sum()),
                 "neither": int((ht & ~et & ~eF).sum())})
    rho_s = pd.DataFrame(rows)
    rho_s = rho_s[(rho_s["table"] == "rho") & (rho_s["variant"] == "without") & (rho_s["measure"] == "size")].iloc[0]
    draw_size_fanin(u[ht], f[ht], ft, fi, quad, rho_s, out / "size_fanin.png")
    draw_cuts(pos, zero, cuts, out / "cuts.png")
    L = ["## Part 5. Are the largest also the most used?\n",
         "Population with external Fan-In > 0. Data, without a reading. \"Without backfilled\": size and files of the "
         "profile; \"with backfilled\": also those of group D (approximate size), with the same cuts.\n",
         "### 5.1 How many are in both groups\n",
         "Frame: packages with a value in the measure. Expected if independent = extremes by the measure × Fan-In "
         "extremes in the frame / frame.\n",
         md_table(["Variant", "Measure", "Frame", "Extremes by the measure", "Fan-In extremes in the frame", "Both",
                   "Expected", "Observed / expected"], ov),
         "### 5.2 Relation in the population\n",
         "Spearman ρ with the external Fan-In, with a 95% Bonett-Wright interval; pooled within the 6 strata (Fisher "
         "z, weighted by n − 3 and with equal weights for the strata). The restricted range of each stratum shrinks ρ. "
         "The intervals assume independent packages.\n",
         md_table(["Variant", "Measure", "Packages", "ρ", "Pooled (n − 3)", "Pooled (equal)",
                   "ρ by stratum (1 to 6)"], rh),
         "![Size and Fan-In](size_fanin.png)\n",
         "### 5.3 Fan-In > 0 against Fan-In 0 (with the same cuts)\n",
         "\"With size\" and \"with files\": packages with a value greater than 0 in the profile.\n",
         md_table(["Population", "With size", "Extremes by size", "With files", "Extremes by files"], sh),
         "![Cuts](cuts.png)\n"]
    return "\n".join(L)


def fmt_ci(c, d=3):
    return f"[{d_en(c[0], d)}; {d_en(c[1], d)}]" if c and not np.isnan(c[0]) else "—"


# ── charts (plain matplotlib, static PNG; the tables are their table view) ──
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "figure.facecolor": SURFACE,
                         "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "axes.edgecolor": AXISC,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    return plt


def _style(ax, grid="both"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXISC)
    ax.tick_params(length=0, labelsize=9)
    if grid:
        ax.grid(axis=grid, color=GRIDC, linewidth=0.8)
    ax.set_axisbelow(True)


def _size_label(b):
    for unit, k in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if b >= k:
            return f"{d_en(b / k, 0 if b / k >= 10 or float(b / k).is_integer() else 1)} {unit}"
    return f"{d_en(b, 0)} B"


def draw_composition(S, path):
    from matplotlib.colors import LinearSegmentedColormap
    plt = _plt()
    keys = [k for k, _ in GROUPS2 if not k.startswith("A_far_")]
    mat = np.array([[S[k]["share"][c] if S[k]["n"] else np.nan for c in CATS13] for k in keys], dtype=float)
    vmax = max(0.1, float(np.ceil(np.nanmax(mat) * 10) / 10)) if np.isfinite(mat).any() else 1.0
    cmap = LinearSegmentedColormap.from_list("seq", ["#f5f9fe"] + SEQ)
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=100)
    ax.imshow(np.nan_to_num(mat), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            if np.isnan(v):
                continue
            txt = "0" if v < 0.0005 else d_en(v * 100, 1)
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5,
                    color="#ffffff" if v > 0.55 * vmax else INK)
    ax.set_xticks(range(len(CATS13)), [CAT_SHORT[c] for c in CATS13], rotation=0, fontsize=8.5)
    ax.set_yticks(range(len(keys)), [f"{S[k]['label']} ({n_en(S[k]['n'])})" for k in keys], fontsize=9)
    ax.tick_params(length=0, colors=INK2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(CATS13)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(keys)), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="minor", length=0)
    fig.suptitle("What they are made of: % of the bytes of each group, by category", x=0.01, y=0.98, ha="left",
                 fontsize=13, color=INK, fontweight="semibold")
    fig.text(0.01, 0.925, "Bytes of the category / bytes of the group. Packages in parentheses.",
             fontsize=9, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def draw_size_fanin(u, f, ft, fi, quad, rho, path):
    from matplotlib.colors import LinearSegmentedColormap
    plt = _plt()
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    fig, ax = plt.subplots(figsize=(9, 6.2), dpi=100)
    _style(ax, grid=None)
    x, y = np.log10(u), np.log10(f)
    hb = ax.hexbin(x, y, gridsize=(70, 32), bins="log", mincnt=1, cmap=cmap, linewidths=0.2, edgecolors=SURFACE)
    ax.axvline(ft, color=INK, linewidth=1.2)
    ax.axhline(fi, color=INK, linewidth=1.2)
    xt = [t for t in range(int(np.floor(x.min())), int(np.ceil(x.max())) + 1)]
    ax.set_xticks(xt, [_size_label(10 ** t) for t in xt])
    yt = [t for t in range(0, int(np.ceil(y.max())) + 1)]
    ax.set_yticks(yt, [n_en(10 ** t) for t in yt])
    ax.set_xlabel("Unpacked size (log scale)")
    ax.set_ylabel("External Fan-In (log scale)")
    box = dict(boxstyle="round,pad=0.35", facecolor=SURFACE, edgecolor=GRIDC)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    for (xx, yy, ha, va), (lab, k) in zip(((x1 - 0.05, y1 - 0.08, "right", "top"), (x0 + 0.05, y1 - 0.08, "left", "top"),
                                           (x1 - 0.05, y0 + 0.08, "right", "bottom"),
                                           (x0 + 0.05, y0 + 0.08, "left", "bottom")),
                                          (("Extreme by both", quad["both"]),
                                           ("Fan-In only", quad["fanin_only"]),
                                           ("Size only", quad["size_only"]),
                                           ("Neither", quad["neither"]))):
        ax.text(xx, yy, f"{lab}: {n_en(k)}", ha=ha, va=va, fontsize=9, color=INK, bbox=box)
    ax.text(ft - 0.05, y1 - 0.02, f"size cut: {_size_label(10 ** ft)}", ha="right", va="top", fontsize=8.5,
            color=INK2)
    ax.text(x0 + 0.05, fi + 0.03, f"Fan-In cut: {n_en(round(10 ** fi))}", ha="left", va="bottom", fontsize=8.5,
            color=INK2)
    cb = fig.colorbar(hb, ax=ax, shrink=0.8, pad=0.02)
    cb.set_label("Packages per cell (log scale)", color=INK2)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=8, colors=INK2)
    fig.suptitle("Size and external Fan-In (Fan-In > 0)", x=0.01, y=0.98, ha="left", fontsize=13, color=INK,
                 fontweight="semibold")
    fig.text(0.01, 0.925, f"{n_en(len(u))} packages with a size. Spearman ρ {d_en(rho['rho'], 3)} "
             f"[{d_en(rho['ci_low'], 3)}; {d_en(rho['ci_high'], 3)}].", fontsize=9, color=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _pct_tick(v):
    pct = v * 100
    if pct <= 0:
        return "0%"
    dec = 0 if pct >= 1 else int(np.ceil(-np.log10(pct) - 1e-9))
    return f"{d_en(pct, dec)}%"


def _ccdf(v, npts=1500):
    v = np.sort(v[np.isfinite(v) & (v > 0)])
    if not len(v):
        return np.array([]), np.array([])
    xs = np.unique(np.geomspace(v[0], v[-1], npts))
    return xs, 1 - np.searchsorted(v, xs, side="left") / len(v)


def draw_cuts(pos, zero, cuts, path):
    from matplotlib.ticker import FuncFormatter, NullFormatter
    plt = _plt()
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), dpi=100)
    panels = (("size", "unpacked", "Unpacked size"), ("files", "file_count", "Files in the tarball"),
              ("fanin", "fan_in_external", "External Fan-In"))
    for ax, (key, col, title) in zip(axes, panels):
        _style(ax)
        xs, ys = _ccdf(pos[col].to_numpy(float))
        ax.plot(xs, ys, color=BLUE, linewidth=2, label="External Fan-In > 0")
        if key != "fanin":
            xz, yz = _ccdf(zero[col].to_numpy(float))
            ax.plot(xz, yz, color=ORANGE, linewidth=2, label="Fan-In 0")
        ax.set_xscale("log")
        ax.set_yscale("log")
        fe, far = 10 ** float(cuts.loc[key, "fence"]), 10 ** float(cuts.loc[key, "far"])
        lab = _size_label if key == "size" else (lambda b: n_en(round(b)))
        ax.axvline(fe, color=INK, linewidth=1.2)
        ax.axvline(far, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
        box = {"facecolor": "white", "edgecolor": "none", "pad": 1.5}     # keeps the cut lines off the text
        ax.text(fe, 1.0, f" extreme: > {lab(fe)}", ha="left", va="top", fontsize=8.5, color=INK, bbox=box, zorder=5)
        ax.text(far, 0.3, f" far extreme: > {lab(far)}", ha="left", va="top", fontsize=8.5, color=INK2, bbox=box,
                zorder=5)
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda b, _, fmt=lab: fmt(b)))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _pct_tick(v)))
        ax.yaxis.set_minor_formatter(NullFormatter())
        if key == "size":
            ax.set_ylabel("Packages with a value at least x")
    h, lb = axes[0].get_legend_handles_labels()
    fig.legend(h, lb, loc="upper left", bbox_to_anchor=(0.01, 0.9), ncol=2, frameon=False, fontsize=9)
    fig.suptitle("The extreme cuts of each measure (complementary cumulative distribution)", x=0.01, y=0.98,
                 ha="left", fontsize=13, color=INK, fontweight="semibold")
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ── report ─────────────────────────────────────────────────────────────
def assemble(root, out):
    sha = (Path(root) / E.DEF_SHA).read_text(encoding="utf-8").split()[0]
    sec = out / "sections"
    secs = [(sec / f"part_{p}.md") for p in (2, 3, 4, 5)]
    have = [s.read_text(encoding="utf-8") for s in secs if s.exists()]
    missing = [str(p) for p, s in zip((2, 3, 4, 5), secs) if not s.exists()]
    farm = sec / "pending_farms.md"
    pending = PENDING + (farm.read_text(encoding="utf-8") if farm.exists() else "")
    L = ["# Point 3: the extreme packages\n", f"{LABEL}\n", f"{TRANSLATED}\n",
         ("Missing parts: " + ", ".join(missing) + ".\n") if missing else "",
         "## Definitions fixed before looking at the packages\n",
         "What an extreme is, the file categories, the rules R1 to R4, the draws and the controls were fixed and frozen "
         f"before any package was looked at, in [`../frozen_definitions.md`](../frozen_definitions.md) (sha256 "
         f"`{sha[:12]}…`). They are not repeated here; this report uses their terms (for example, \"far extreme\" and "
         "\"backfilled (approximate size)\"). Part 1 (the cuts and the download list) is in "
         "[`../1_definition/report.md`](../1_definition/report.md).\n", *have, pending]
    atomic_write_text(out / "report.md", "\n".join(L))


def leak_check(run, out, acc_a, written):
    """The real name of account A appears in no written file but internal_accounts.csv."""
    if not acc_a:
        return
    bad = [p.name for p in written if p.exists() and p.name != "internal_accounts.csv"
           and acc_a.lower() in p.read_text(encoding="utf-8").lower()]
    run.check("No written file (except internal_accounts.csv) names account A", not bad, ", ".join(bad))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--part", required=True, help="2, 3, 4, 5, a list such as 3,4, or all")
    parser.add_argument("--partner-dir", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    args = parser.parse_args()
    parts = ["2", "3", "4", "5"] if args.part == "all" else sorted(set(args.part.split(",")))
    if not set(parts) <= {"2", "3", "4", "5"}:
        parser.error(f"--part: {args.part}")
    root = resolve_root(args.root)
    frozen = E.verify_definitions(root)
    if "2" in parts and listing_status(root) != "ok":
        sys.exit(f"Part 2 needs the finished listing (2_listing in status ok); it is: {listing_status(root)}.")
    out = root / E.D3
    sec = out / "sections"
    sec.mkdir(parents=True, exist_ok=True)
    extra = ({"listing_packages": input_info(root / E.D2_LIST / "packages.parquet"),
              "listing_files": input_info(root / E.D2_LIST / "files.parquet")} if "2" in parts else {})
    run = Run("extremes_3_description", __file__, out, {},
              params={"parts": parts, "partner_dir": str(Path(args.partner_dir).resolve()), **frozen},
              inputs={"extremes": input_info(root / E.FLAGS), "sample_extremes": input_info(root / E.SAMPLE_FLAGS),
                      "download_sample": input_info(root / E.DOWNLOAD), **extra,
                      **{k: input_info(root / E.PATHS[k]) for k in ("population", "x3_families", "signals", "mal",
                                                                     "farmfree", *E.ACC_ALL)}})
    data = load_data(root, args.partner_dir)
    run.counts = {"fan_in_pos": len(data["pos"]), "fan_in_0": len(data["zero"]), "account_sources": data["sources"],
                  "with_account_pos": int(data["pos"]["account"].notna().sum())}
    # part 3 also gives the account labels that parts 2 and 4 use, so it always runs
    text3, info3 = part3(data, run, out)
    labels = info3["labels"]
    atomic_write_text(sec / "part_3.md", text3)
    written = [sec / "part_3.md", out / "where.csv", out / "extreme_accounts.csv"]
    if "2" in parts:
        text2 = part2(data, run, out, root, args.partner_dir, labels)
        atomic_write_text(sec / "part_2.md", text2)
        written += [sec / "part_2.md"] + [out / f for f in ("composition.csv", "same_module.csv", "top_size.csv",
                                                            "top_files.csv", "top_samples.csv",
                                                            "listing_vs_profile.csv")]
    if "4" in parts:
        text4 = part4(data, run, out, args.partner_dir, labels)
        atomic_write_text(sec / "part_4.md", text4)
        written += [sec / "part_4.md", sec / "pending_farms.md"] + [out / f for f in ("fanin_extremes.csv",
                                                                                     "fanin_jtmetrics.csv",
                                                                                     "top_fanin.csv")]
    if "5" in parts:
        text5 = part5(data, run, out)
        atomic_write_text(sec / "part_5.md", text5)
        written += [sec / "part_5.md", out / "relation.csv"]
    assemble(root, out)
    written.append(out / "report.md")
    leak_check(run, out, data["acc_a"], written)
    atomic_write_text(out / "report.md", (out / "report.md").read_text(encoding="utf-8") + "\n" + checks_md(run))
    finish(run)


if __name__ == "__main__":
    main()
