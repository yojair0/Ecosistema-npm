#!/usr/bin/env python3
"""
define_extremes.py -- part 1 of the extremes study: what is an extreme, which packages are extremes, and which
tarballs will be listed. Descriptive.

  extreme      log10(x) > Q3 + 1.5*IQR of log10(x) (strict, tolerance 1e-9; values <= 0 or missing ignored);
               "far extreme" with 3*IQR. Population: fan_in_external > 0 (unpacked, file_count,
               fan_in_external); Fan-In 0 is compared with the same cuts. JTMetrics samples (loc, n_files):
               weighted quantiles (N_h/n_h, midpoint of the cumulative weight).
  backfilled   packages of Fan-In > 0 without size in the profile (before 2018): files = members counted by
  (group D)    3a/2a; approximate size = bytes read by 3a/2a / median ratio compressed/unpacked.
  download     A: 1,000 size extremes (seed 20261215) and 1,000 file extremes (20261216), plus the 20 largest
               of each measure, version `latest`; B: both JTMetrics samples, version `latest_p2`; C: three
               controls of 500 (20261217 rest, 20261218 size neighbors, 20261219 file neighbors), `latest`.

The definitions are frozen in data/extremes/frozen_definitions.md (with the sha256 of rules.py and of
1_definition/download_sample.csv) only if every count matches the figures measured for the plan; otherwise
the script stops before freezing. Rerunning with frozen definitions is allowed only if it reproduces them
byte for byte.

Input : data/07_inclusion_packages/population_with_families.parquet,
        data/exploration/farms/03a_tea/tea.parquet, data/exploration/farms/g1_extension/2a_tea_p2/tea.parquet,
        <partner>/data/sample_jtmetrics{,_zero}/{sample,attempts,package_metrics,allocation}.csv,
        presentation/fanin_cutoff_curve.py (fit_xmin, as data)
Output: data/extremes/frozen_definitions.{md,sha256}, data/extremes/1_definition/

    python extremes/define_extremes.py --partner-dir ..\\Ecosistema-npm-revision [--root PATH]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ext_common as E  # noqa: E402   (adds farms/ and strata_relations/ to sys.path)
import rules as R  # noqa: E402
import sample_use_author as SUA  # noqa: E402
import sample_zero_npm_user as Z  # noqa: E402
from common import Run, atomic_parquet, atomic_write_text, finish, input_info, md_table, normalized_sha256, \
    resolve_root  # noqa: E402
from ext_common import checks_md, d_en, n_en  # noqa: E402
from g1_common import load_script  # noqa: E402

LABEL = "Exploratory and descriptive: explores the extreme packages (point 3); changes no decision."
SEEDS = {"A_size": 20261215, "A_files": 20261216, "C_rest": 20261217, "C_neighbors_size": 20261218,
         "C_neighbors_files": 20261219}
N_A, N_C, N_TOP = 1000, 500, 20
POP_COLS = ["name", "scope_size", "created_year", "latest", "latest_p2", "tarball", "fan_in", "fan_in_external",
            "unpacked", "file_count"]
MEASURES = (("unpacked", "size", "Unpacked size (`unpacked`)"),
            ("file_count", "files", "Files in the tarball (`file_count`)"),
            ("fan_in_external", "fanin", "External Fan-In (`fan_in_external`)"))
SAMPLE_MEASURES = (("loc", "Lines (`loc`)"), ("n_files", "Measured files (`n_files`)"))
GROUP_ORDER = ("A_size", "A_files", "A_top_size", "A_top_files", "B_positive", "B_zero", "C_rest",
               "C_neighbors_size", "C_neighbors_files")
BF_BOOL = ("bf_missing", "bf_covered", "bf_e_size", "bf_e_files", "bf_far_size", "bf_far_files")

# Figures measured in read-only mode for the plan. Part 1 must reproduce them exactly to freeze.
# Correction of 15-12 (before freezing): the plan's weighted cut of `loc` in the Fan-In > 0 sample (110292.9, 26
# extremes, 82 by either) came from an unstable sort of tied values with different weights. With the approved
# formula and any reproducible order of ties (here: by name) there are 25 extremes and 81 by either.
EXPECTED = {
    "population_A": 4080297, "pos": 402326, "zero": 3677971, "with_value_pos": 316859, "with_value_zero": 3282024,
    "cut_size": 19016485.76, "cut_files": 425.66, "cut_fanin": 32.0,
    "cut_far_size": 1524683546.0, "cut_far_files": 5490.37, "cut_far_fanin": 256.0,
    "e_size": 5425, "e_files": 9956, "e_fanin": 22500, "e_union": 12841, "e_both": 2540,
    "far_size": 1, "far_files": 655, "far_fanin": 5819,
    "zero_e_size": 53293, "zero_e_files": 70728, "zero_e_union": 103731,
    "cut_s_positive_loc": 110586.2, "cut_s_positive_n_files": 176.4,
    "cut_s_zero_loc": 100418.5, "cut_s_zero_n_files": 141.9,
    "s_positive_loc": 25, "s_positive_n_files": 70, "s_zero_loc": 3, "s_zero_n_files": 12,
    "s_positive_union": 81, "s_zero_union": 13,
    "bf_missing": 85467, "bf_covered": 84162, "bf_e_files": 564, "bf_far_files": 22, "bf_e_size": 542,
    "bf_union": 917, "frame_rest": 304018, "frame_neighbors_size": 16366, "frame_neighbors_files": 54901,
    "A": 1991, "A_in_both_draws": 40, "A_GB": 95.9, "A_large": 443, "B": 2684, "C": 1494, "pairs": 6156,
}
ROUND = {"cut_size": 2, "cut_files": 2, "cut_fanin": 6, "cut_far_size": 0, "cut_far_files": 2,
         "cut_far_fanin": 6, "cut_s_positive_loc": 1, "cut_s_positive_n_files": 1, "cut_s_zero_loc": 1,
         "cut_s_zero_n_files": 1, "A_GB": 1}


# ── URLs ────────────────────────────────────────────────────────────────
def swap_version(url, old, new):
    """The same tarball URL with the version swapped: '…/pkg-1.0.0.tgz' -> '…/pkg-2.0.0.tgz'."""
    if isinstance(url, str) and isinstance(old, str) and url.endswith(f"-{old}.tgz"):
        return url[:len(url) - len(old) - 4] + f"{new}.tgz"
    return None


def download_url(name, tarball, latest_p2, version):
    """(URL, how): the snapshot tarball when version == latest_p2; otherwise that URL with the version
    swapped; built from the name as the registry spells it if the URL has another form."""
    if version == latest_p2 and isinstance(tarball, str) and tarball:
        return tarball, "original"
    s = swap_version(tarball, latest_p2, version)
    if s:
        return s, "swapped"
    reg = Z.registry_name(name, tarball)
    return f"{Z.REGISTRY}/{reg}/-/{reg.split('/')[-1]}-{version}.tgz", "built"


# ── computation ─────────────────────────────────────────────────────────
def load_samples(partner):
    out = {}
    for label, zero in (("positive", False), ("zero", True)):
        s, att, pm, rec, sd = SUA.load_partner_sample(partner, zero)
        alloc = pd.read_csv(sd / "allocation.csv")
        w = dict(zip(alloc["tramo"].astype(int), alloc["N_h"] / alloc["n_h"]))     # the partner's column names
        m = s[["name", "tramo"]].rename(columns={"tramo": "stratum"}).merge(
            pm[["name", "loc", "n_files"]], on="name", how="left", validate="one_to_one")
        m["weight"] = m["stratum"].map(w)
        m["sample"] = label
        m = m.sort_values("name", kind="stable").reset_index(drop=True)   # tied values are ordered by name
        out[label] = {"m": m, "n_pm": len(pm), "same_names": set(pm["name"]) == set(s["name"]), "recovered": rec,
                      "dir": sd}
    return out


def compute(root, partner):
    r = Path(root)
    f, info = {}, {}
    pop = pd.read_parquet(r / E.PATHS["population"], columns=POP_COLS)
    f["population_A"] = len(pop)
    pos = pop[pop["fan_in_external"] > 0].sort_values("name").reset_index(drop=True)
    zero = pop[pop["fan_in_external"] == 0].sort_values("name").reset_index(drop=True)
    del pop
    f["pos"], f["zero"] = len(pos), len(zero)
    f["with_value_pos"] = int(pos["unpacked"].notna().sum())
    f["with_value_zero"] = int(zero["unpacked"].notna().sum())
    info["non_positive"] = {"pos": f["with_value_pos"] - int(R.positive(pos["unpacked"]).sum()),
                            "zero": f["with_value_zero"] - int(R.positive(zero["unpacked"]).sum())}

    cuts = {}
    for col, key, _ in MEASURES:
        fe, q1, q3 = R.fence_log(pos[col])
        far = R.fence_log(pos[col], k=R.K_FAR)[0]
        pos[f"e_{key}"] = R.extreme_mask(pos[col], fe)
        pos[f"far_{key}"] = R.extreme_mask(pos[col], far)
        v = pos[col].to_numpy(float)
        v = v[R.positive(v)]
        q999 = float(np.quantile(v, 0.999))
        cuts[key] = {"q1": q1, "q3": q3, "fence": fe, "far": far, "n_value": len(v), "p999": q999,
                     "n_p999": int((v > q999).sum())}
        f[f"cut_{key}"], f[f"cut_far_{key}"] = 10 ** fe, 10 ** far
        f[f"e_{key}"], f[f"far_{key}"] = int(pos[f"e_{key}"].sum()), int(pos[f"far_{key}"].sum())
    f["e_union"] = int((pos["e_size"] | pos["e_files"]).sum())
    f["e_both"] = int((pos["e_size"] & pos["e_files"]).sum())
    for col, key, _ in MEASURES[:2]:
        zero[f"e_{key}"] = R.extreme_mask(zero[col], cuts[key]["fence"])
        zero[f"far_{key}"] = R.extreme_mask(zero[col], cuts[key]["far"])
        own = R.fence_log(zero[col])[0]
        cuts[key]["fence_zero_own"] = own
        cuts[key]["n_zero_own"] = int(R.extreme_mask(zero[col], own).sum())
        f[f"zero_e_{key}"] = int(zero[f"e_{key}"].sum())
    zero["e_fanin"] = False
    zero["far_fanin"] = False
    f["zero_e_union"] = int((zero["e_size"] | zero["e_files"]).sum())

    fc = load_script(HERE.parent / "presentation" / "fanin_cutoff_curve.py", "cutoff_curve")
    for col, key, _ in MEASURES[1:]:
        res = fc.fit_xmin(pos[col].dropna().to_numpy(float))
        cuts[key]["fit_xmin"], cuts[key]["n_fit_xmin"] = (res[0], res[3]) if res else (None, None)

    # JTMetrics samples
    samples = load_samples(partner)
    sample_rows = []
    for label, s in samples.items():
        m = s["m"]
        for col, _ in SAMPLE_MEASURES:
            fe, q1, q3 = R.fence_log(m[col], weights=m["weight"])
            m[f"e_{col}"] = R.extreme_mask(m[col], fe)
            f[f"cut_s_{label}_{col}"] = 10 ** fe
            f[f"s_{label}_{col}"] = int(m[f"e_{col}"].sum())
            unw = R.fence_log(m[col])[0]
            cuts[f"s_{label}_{col}"] = {"q1": q1, "q3": q3, "fence": fe, "n_value": int(R.positive(m[col]).sum()),
                                        "fence_unweighted": unw,
                                        "n_unweighted": int(R.extreme_mask(m[col], unw).sum())}
        f[f"s_{label}_union"] = int((m["e_loc"] | m["e_n_files"]).sum())
        sample_rows.append(m)
    sample_flags = pd.concat(sample_rows, ignore_index=True)

    # group D: backfilled from 3a/2a
    tea = []
    for k in ("tea_3a", "tea_2a"):
        t = pd.read_parquet(r / E.PATHS[k], columns=["name", "version", "status", "n_files", "bytes_read"])
        tea.append(t[t["status"] == "ok"])
    T = pd.concat(tea, ignore_index=True).drop_duplicates("name").set_index("name")
    j = pos.set_index("name").join(T, how="inner")
    same = j[(j["latest"] == j["latest_p2"]) & (j["unpacked"] > 0)]
    ratio = same["bytes_read"] / same["unpacked"]
    rat = {"median": float(ratio.median()), "q1": float(ratio.quantile(0.25)), "q3": float(ratio.quantile(0.75)),
           "n": len(same)}
    small, big = same["unpacked"] <= R.LARGE_BYTES, same["unpacked"] > R.LARGE_BYTES
    rat["aggregate_small"] = float(same.loc[small, "bytes_read"].sum() / same.loc[small, "unpacked"].sum())
    rat["aggregate_large"] = float(same.loc[big, "bytes_read"].sum() / same.loc[big, "unpacked"].sum())
    hasv = pos["unpacked"].notna() & (pos["unpacked"] > 0)
    missing = ~hasv | pos["file_count"].isna()
    jm = pos.loc[missing, ["name"]].join(T[["n_files", "bytes_read"]], on="name")
    cov = jm["n_files"].notna()
    pos["bf_missing"] = missing.to_numpy()
    pos["bf_covered"] = False
    pos.loc[jm.index[cov], "bf_covered"] = True
    pos["bf_files_3a2a"] = np.nan
    pos.loc[jm.index[cov], "bf_files_3a2a"] = jm.loc[cov, "n_files"].astype(float)
    pos["bf_bytes_3a2a"] = np.nan
    pos.loc[jm.index[cov], "bf_bytes_3a2a"] = jm.loc[cov, "bytes_read"].astype(float)
    pos["bf_size_approx"] = pos["bf_bytes_3a2a"] / rat["median"]
    pos["bf_e_files"] = R.extreme_mask(pos["bf_files_3a2a"], cuts["files"]["fence"])
    pos["bf_far_files"] = R.extreme_mask(pos["bf_files_3a2a"], cuts["files"]["far"])
    pos["bf_e_size"] = R.extreme_mask(pos["bf_size_approx"], cuts["size"]["fence"])
    pos["bf_far_size"] = R.extreme_mask(pos["bf_size_approx"], cuts["size"]["far"])
    f["bf_missing"], f["bf_covered"] = int(missing.sum()), int(cov.sum())
    f["bf_e_files"], f["bf_far_files"] = int(pos["bf_e_files"].sum()), int(pos["bf_far_files"].sum())
    f["bf_e_size"] = int(pos["bf_e_size"].sum())
    f["bf_union"] = int((pos["bf_e_size"] | pos["bf_e_files"]).sum())
    for q in ("q1", "q3"):
        info[f"bf_e_size_ratio_{q}"] = int(R.extreme_mask(pos["bf_bytes_3a2a"] / rat[q], cuts["size"]["fence"]).sum())
    info["bf_years"] = {int(k): int(v) for k, v in
                        pos.loc[pos["bf_e_size"] | pos["bf_e_files"], "created_year"].value_counts().sort_index().items()}

    # download list
    es, ef = pos["e_size"].to_numpy(), pos["e_files"].to_numpy()
    names = pos["name"].to_numpy(dtype=object)
    groups = {"A_size": R.draw_names(names[es], N_A, SEEDS["A_size"]),
              "A_files": R.draw_names(names[ef], N_A, SEEDS["A_files"]),
              "A_top_size": R.top_names(names[es], pos["unpacked"].to_numpy()[es], N_TOP),
              "A_top_files": R.top_names(names[ef], pos["file_count"].to_numpy()[ef], N_TOP)}
    rest = hasv.to_numpy() & ~(es | ef)
    nb_t = rest & (pos["unpacked"] >= 10 ** cuts["size"]["fence"] / 10).to_numpy()
    nb_a = rest & (pos["file_count"] >= 10 ** cuts["files"]["fence"] / 10).to_numpy()
    f["frame_rest"], f["frame_neighbors_size"], f["frame_neighbors_files"] = \
        int(rest.sum()), int(nb_t.sum()), int(nb_a.sum())
    groups["C_rest"] = R.draw_names(names[rest], N_C, SEEDS["C_rest"])
    groups["C_neighbors_size"] = R.draw_names(names[nb_t], N_C, SEEDS["C_neighbors_size"])
    groups["C_neighbors_files"] = R.draw_names(names[nb_a], N_C, SEEDS["C_neighbors_files"])
    groups["B_positive"] = sorted(samples["positive"]["m"]["name"])
    groups["B_zero"] = sorted(samples["zero"]["m"]["name"])

    allpop = pd.concat([pos[["name", "latest", "latest_p2", "tarball", "unpacked", "file_count"]],
                        zero[["name", "latest", "latest_p2", "tarball", "unpacked", "file_count"]]]).set_index("name")
    pairs, url_clash, how_counts = {}, 0, {}
    b_missing = sorted(set(groups["B_positive"] + groups["B_zero"]) - set(allpop.index))
    for g in GROUP_ORDER:
        for n in groups[g]:
            if n not in allpop.index:
                continue
            row = allpop.loc[n]
            if g.startswith("B_"):
                version, src = row["latest_p2"], "latest_p2"
            else:
                version, src = (row["latest"], "latest") if isinstance(row["latest"], str) and row["latest"] else \
                    (row["latest_p2"], "latest_p2 (no latest)")
            url, how = download_url(n, row["tarball"], row["latest_p2"], version)
            key = (n, version)
            if key in pairs:
                pairs[key]["groups"].add(g)
                url_clash += pairs[key]["url"] != url
            else:
                u = row["unpacked"]
                pairs[key] = {"name": n, "version": version, "url": url, "url_how": how, "version_from": src,
                              "groups": {g}, "unpacked": u,
                              "pass": "final" if pd.notna(u) and u > R.LARGE_BYTES else "main"}
                how_counts[how] = how_counts.get(how, 0) + 1
    dl = pd.DataFrame([{**p, "groups": ";".join(sorted(p["groups"], key=GROUP_ORDER.index))} for p in pairs.values()])
    dl = dl.sort_values(["pass", "name", "version"], key=lambda s: s.map({"main": 0, "final": 1}) if s.name == "pass"
                        else s).reset_index(drop=True)
    dl = dl[["name", "version", "version_from", "url", "url_how", "groups", "pass", "unpacked"]]

    a_names = set().union(*(groups[g] for g in GROUP_ORDER if g.startswith("A_")))
    c_names = set().union(*(groups[g] for g in GROUP_ORDER if g.startswith("C_")))
    b_names = set(groups["B_positive"]) | set(groups["B_zero"])
    ua = allpop.loc[sorted(a_names), "unpacked"]
    f["A"], f["C"], f["B"], f["pairs"] = len(a_names), len(c_names), len(b_names), len(dl)
    f["A_in_both_draws"] = len(set(groups["A_size"]) & set(groups["A_files"]))
    f["A_GB"] = float(ua.sum() / 1e9)
    f["A_large"] = int((ua > R.LARGE_BYTES).sum())
    info.update({"top_size_in_draw": len(set(groups["A_top_size"]) & set(groups["A_size"])),
                 "top_files_in_draw": len(set(groups["A_top_files"]) & set(groups["A_files"])),
                 "top_in_both": len(set(groups["A_top_size"]) & set(groups["A_top_files"])),
                 "C_in_two_controls": sum(len(groups[g]) for g in GROUP_ORDER if g.startswith("C_")) - len(c_names),
                 "C_with_A": len(c_names & a_names), "B_names_in_A_or_C": len(b_names & (a_names | c_names)),
                 "pairs_shared_with_B": int(sum(1 for p in pairs.values()
                                                if any(g.startswith("B_") for g in p["groups"])
                                                and any(not g.startswith("B_") for g in p["groups"]))),
                 "different_url_for_one_pair": int(url_clash), "url_how": how_counts, "b_outside": b_missing,
                 "A_latest_differs": int((allpop.loc[sorted(a_names), "latest"]
                                          != allpop.loc[sorted(a_names), "latest_p2"]).sum())})
    # transfer and size of the listing (data)
    est = {}
    for p in ("main", "final"):
        d = dl[dl["pass"] == p]
        u = d["unpacked"].fillna(0)
        est[p] = {"tarballs": len(d), "GB_unpacked": float(u.sum() / 1e9),
                  "GB_transferred": float(u.sum() * (rat["aggregate_large"] if p == "final"
                                                     else rat["aggregate_small"]) / 1e9),
                  "no_size": int(d["unpacked"].isna().sum())}
    info["estimate"] = est
    info["listing_rows"] = int(allpop.loc[sorted(a_names | c_names), "file_count"].fillna(0).sum())
    return {"f": f, "info": info, "cuts": cuts, "ratio": rat, "pos": pos, "zero": zero, "samples": samples,
            "sample_flags": sample_flags, "groups": groups, "download": dl}


# ── expected figures and the frozen text ────────────────────────────────
def compare_expected(f, expected):
    bad = {}
    for k, v in expected.items():
        got = f.get(k)
        if got is None:
            bad[k] = (v, None)
            continue
        dig = ROUND.get(k)
        ok = round(float(got), dig) == round(float(v), dig) if dig is not None else int(got) == int(v)
        if not ok:
            bad[k] = (v, got)
    return bad


def definitions_text(res, rules_sha, download_sha):
    f, cuts, rat = res["f"], res["cuts"], res["ratio"]
    rows = []
    for col, key, lab in MEASURES:
        c = cuts[key]
        rows.append([lab, "External Fan-In > 0", n_en(c["n_value"]), d_en(10 ** c["fence"], 2), n_en(f[f"e_{key}"]),
                     d_en(10 ** c["far"], 2), n_en(f[f"far_{key}"])])
    for label, mlab in (("positive", "Sample with Fan-In > 0, weighted"), ("zero", "Sample without Fan-In")):
        for col, lab in SAMPLE_MEASURES:
            c = cuts[f"s_{label}_{col}"]
            rows.append([lab, mlab, n_en(c["n_value"]), d_en(10 ** c["fence"], 1), n_en(f[f"s_{label}_{col}"]), "—", "—"])
    seeds = [[g, n_en(N_A if g.startswith("A_") else N_C), str(SEEDS[g])] for g in SEEDS]
    return f"""# Point 3, extremes: definitions fixed before looking at the packages

{LABEL}

They were fixed with the study plan (approved on 15-12-2026, with its adjustments) and are frozen here before
listing any tarball. If this text, `extremes/rules.py` or `1_definition/download_sample.csv` change, the scripts
refuse to run. Everything is descriptive: there are no confirmatory readings.

- Hash of `extremes/rules.py`: `{rules_sha}`
- Hash of `1_definition/download_sample.csv`: `{download_sha}`

## 1. What an extreme is

A package is extreme in measure x if **log10(x) > Q3 + 1.5·IQR**, with Q1, Q3 and IQR of log10(x) in its reference
population (Tukey's upper fence on a log scale). The comparison is strict, with a tolerance of 1e-9 in log10; empty
values and values ≤ 0 are ignored. "Far extreme" (data) uses Q3 + 3·IQR.

- In the population (external Fan-In > 0) the quantiles are those of `np.quantile` (linear).
- In the sample with Fan-In > 0, quantiles weighted with N_h/n_h: values sorted (ties by package name), cumulative
  weight at the midpoint of each value ((cumulative sum − w/2) / sum), linear interpolation. In the sample without
  Fan-In the weights are equal.
- Packages with Fan-In 0 are compared with the cuts of the population with Fan-In > 0.

{md_table(["Measure", "Reference", "With a value", "Cut", "Extremes", "Far-extreme cut", "Far extremes"], rows)}
Fan-In 0, with the same cuts: {n_en(f["zero_e_size"])} extremes by size, {n_en(f["zero_e_files"])} by files and
{n_en(f["zero_e_union"])} by either, of {n_en(f["with_value_zero"])} with a value
({n_en(res["info"]["non_positive"]["zero"])} of them with `unpacked` = 0, which are ignored).

Correction before freezing: in the plan, the `loc` cut in the sample with Fan-In > 0 was 110,292.9 (26 extremes,
82 by either). That figure came from an unstable order of the tied values, which have different weights. With the
approved formula and any reproducible order of the ties there are 25 extremes; here ties are ordered by name.

## 2. Packages without size in the profile (group D, not downloaded)

{n_en(f["bf_missing"])} packages with external Fan-In > 0 lack `unpacked` or `file_count`. They are backfilled with
what 3a and 2a already downloaded (status ok, 3a first): the files are the members they counted, and the approximate
size is what they read (compressed) divided by the median ratio compressed / unpacked in the packages that have both
values and the same version: **{d_en(rat["median"], 6)}** (Q1 {d_en(rat["q1"], 3)}, Q3 {d_en(rat["q3"], 3)},
{n_en(rat["n"])} packages). The cuts above are applied to them, without recomputing them. Covered:
{n_en(f["bf_covered"])}; backfilled extremes: {n_en(f["bf_e_files"])} by files ({n_en(f["bf_far_files"])} far
extremes), {n_en(f["bf_e_size"])} by size (approximate) and {n_en(f["bf_union"])} by either. They enter parts 3 and 5
labelled "backfilled (approximate size)", with results with and without them, and they are not in the frame of A.

## 3. What is listed (version, draw and controls)

Procedure of each draw: the candidates are sorted by name; `np.random.default_rng(seed).choice(n, size,
replace=False)`; the chosen ones are sorted. Each draw is without replacement within its group; a package chosen in
two groups is downloaded once and counts in both.

{md_table(["Group", "Size", "Seed"], seeds)}
- **A:** extremes by size and by files (external Fan-In > 0), plus the 20 largest of each measure (ties by name),
  which are described one by one and count in the estimates only if they came out in the draw. Version `latest`
  (the profile's, which gave the number that made the package extreme).
- **B:** the two JTMetrics samples in full, version `latest_p2` (the one JTMetrics measured).
- **C:** non-extreme controls (neither by size nor by files) with a value: rest ({n_en(f["frame_rest"])}); size
  neighbors, with `unpacked` from one order of magnitude below the cut ({n_en(f["frame_neighbors_size"])}); file
  neighbors, the same with files ({n_en(f["frame_neighbors_files"])}). Version `latest`.
- The URL of `latest` is the URL of the snapshot tarball with the version swapped.
- Final pass: `unpacked` > 50 MB. Packages: A {n_en(f["A"])}, B {n_en(f["B"])}, C {n_en(f["C"])};
  distinct name-version pairs: {n_en(f["pairs"])}.

## 4. File categories (first rule that matches; paths without the root folder, in lower case)

| # | Category | Rule |
|---|---|---|
| 1 | Third-party | Some folder is {", ".join(f"`{d}`" for d in sorted(R.THIRD_DIRS))} |
| 2 | Tests | Some folder is {", ".join(f"`{d}`" for d in sorted(R.TEST_DIRS))}; or the name has `.test.` or `.spec.` |
| 3 | Source maps | Ends in `.map` |
| 4 | Types | Ends in {", ".join(f"`{s}`" for s in R.TYPE_SUFFIXES)} |
| 5 | Minified | The name ends in `.min.` or `-min.` followed by `js`, `mjs`, `cjs` or `css` |
| 6 | Binaries or wasm | Extension {", ".join(sorted(R.BIN_EXT))} |
| 7 | Images, fonts and media | Extension {", ".join(sorted(R.MEDIA_EXT))} |
| 8 | Data or translations | Some folder is {", ".join(f"`{d}`" for d in sorted(R.DATA_DIRS))}; or extension {", ".join(sorted(R.DATA_EXT))} (except `package.json`) |
| 9 | Documentation and examples | Some folder is {", ".join(f"`{d}`" for d in sorted(R.DOC_DIRS))}; or extension {", ".join(sorted(R.DOC_EXT))}; or the name starts with {", ".join(R.DOC_PREFIX)} |
| 10 | Styles | Extension {", ".join(sorted(R.STYLE_EXT))} |
| 11 | Code | Extension {", ".join(sorted(R.CODE_EXT))} |
| 11b | Repeated builds | The part of the code that repeats a module (R1) |
| 12 | Other | Everything else, including `package.json` and files without an extension |

Only regular files count; the unit is the byte.

## 5. "Same module in multiple versions" (not taken for granted)

- **R1, several builds.** Module key of each code or minified file: its path without the build folders
  ({", ".join(sorted(R.BUILD_DIRS))}, and those starting with `fesm`), without the extension and without these
  dot-separated name segments: {", ".join(sorted(R.NAME_DROP))} (and a final `-min`). A copy weighs at least 20% of
  the largest copy of its key; a module with 2 or more copies is repeated. Bytes of "repeated builds": per key, the
  code copies minus the largest; minified copies count as copies but their bytes stay in "minified". Whether the
  repetition includes `src` or `source` is reported separately.
- **R2, versions in the name.** Each version number in the path (`v?d.d(.d)?`, between characters that are neither
  letters nor digits) is replaced by a mark; a normalized path that appears with 2 or more different versions is a
  file brought in several versions.
- **R3, copied dependencies.** Under `node_modules/` (the innermost one), the copied package is the next segment,
  with its scope; its distinct paths are counted and, with the `version` field of its `package.json` (read in memory,
  at most 64 KB), whether it appears in 2 or more versions.
- **R4, identical files (data).** Files of more than 0 bytes with the same 8-byte blake2b hash of their content
  (computed in memory); repeated bytes = the identical files minus one copy per hash.
- **Summary:** a package "has the same module in multiple versions" if it meets R1, R2, or R3 with 2 or more versions.

## 6. What is not stored

Tarballs are read in streaming (`tarfile`, mode `r|gz`); no file of the package is extracted or written. The path,
the size, the member type, the content hash and, in the `package.json` files under `node_modules/`, only their
`version` are stored. Publishing accounts are kept as labels; their names only in `internal_accounts.csv`.
"""


# ── main ────────────────────────────────────────────────────────────────
GITIGNORE = ("# Heavy or internal outputs of the extremes study: kept on this PC\n"
             "*.parquet\n*.log\nparts/\nrun_metadata.json\ninternal_accounts.csv\nsections/\n")


def gitignore(root):
    p = Path(root) / E.OUT / ".gitignore"
    if not p.exists() or p.read_text(encoding="utf-8") != GITIGNORE:
        atomic_write_text(p, GITIGNORE)


def report(res, run, frozen_status, expected_bad):
    """Only what frozen_definitions.md does not already say (each figure in one place)."""
    f, cuts, info, rat = res["f"], res["cuts"], res["info"], res["ratio"]
    rows = []
    for col, key, lab in MEASURES:
        c = cuts[key]
        rows.append([lab, f"{d_en(c['p999'], 1)} ({n_en(c['n_p999'])})",
                     "—" if c.get("fit_xmin") is None else f"{n_en(c['fit_xmin'])} ({n_en(c['n_fit_xmin'])})"])
    srows = []
    for label, mlab in (("positive", "Fan-In > 0"), ("zero", "without Fan-In")):
        for col, lab in SAMPLE_MEASURES:
            c = cuts[f"s_{label}_{col}"]
            srows.append([mlab, lab, f"{d_en(10 ** c['fence_unweighted'], 1)} ({n_en(c['n_unweighted'])})"])
    est = info["estimate"]
    drows = [[p, n_en(e["tarballs"]), d_en(e["GB_unpacked"], 1), d_en(e["GB_transferred"], 1), n_en(e["no_size"])]
             for p, e in est.items()]
    bad = "".join(f"- `{k}`: expected {v[0]}, got {v[1]}\n" for k, v in expected_bad.items())
    L = [f"# Point 3, part 1: definition of the extremes\n\n{LABEL}\n",
         f"**Definitions: {frozen_status}.**\n",
         ("Figures that do not match those of the plan (nothing was frozen):\n\n" + bad) if bad else
         "Every figure matches those measured for the plan.\n",
         "The cuts, the counts of extremes, group D and the download list are in "
         "[`../frozen_definitions.md`](../frozen_definitions.md). This report adds only the data that is not there.\n",
         "## Population (external Fan-In > 0): other cuts, as data\n",
         md_table(["Measure", "P99.9 (packages above it)", "`fit_xmin` (packages from it on)"], rows),
         f"By size or by files: {n_en(f['e_union'])}; by both: {n_en(f['e_both'])}. Fan-In 0 has "
         f"{n_en(f['zero'])} packages; with its own cuts (data): {d_en(10 ** cuts['size']['fence_zero_own'] / 1e6, 1)} MB "
         f"({n_en(cuts['size']['n_zero_own'])} extremes) and {d_en(10 ** cuts['files']['fence_zero_own'], 1)} files "
         f"({n_en(cuts['files']['n_zero_own'])}).\n",
         "## JTMetrics samples: unweighted cuts, as data\n",
         md_table(["Sample", "Measure", "Unweighted cut (extremes)"], srows),
         f"By either measure: {n_en(f['s_positive_union'])} in the sample with Fan-In > 0 and "
         f"{n_en(f['s_zero_union'])} in the sample without Fan-In.\n",
         "## Group D: sensitivity and years\n",
         f"Backfilled extremes by size with the Q1 of the ratio: {n_en(info['bf_e_size_ratio_q1'])}; with its Q3: "
         f"{n_en(info['bf_e_size_ratio_q3'])}. Backfilled extremes by year of creation: "
         f"{', '.join(f'{k}: {n_en(v)}' for k, v in info['bf_years'].items())}.\n",
         "## Download list: details\n",
         f"A: {n_en(f['A_in_both_draws'])} packages in both draws; of the 20 largest, {info['top_size_in_draw']} by size "
         f"and {info['top_files_in_draw']} by files came out in the draw; {d_en(f['A_GB'], 1)} GB unpacked, "
         f"{n_en(f['A_large'])} of more than 50 MB; {n_en(info['A_latest_differs'])} with `latest` different from "
         f"`latest_p2`. C: {info['C_in_two_controls']} in two controls, {info['C_with_A']} in A. B: "
         f"{info['B_names_in_A_or_C']} names also in A or C; {info['pairs_shared_with_B']} shared pairs. URLs: "
         f"{', '.join(f'{k} {n_en(v)}' for k, v in info['url_how'].items())}.\n",
         md_table(["Pass", "Tarballs", "GB unpacked", "GB transferred (estimate)", "Without size"], drows),
         f"Aggregate ratios for the estimate: {d_en(rat['aggregate_small'], 3)} under 50 MB and "
         f"{d_en(rat['aggregate_large'], 3)} over. Rows of the listing (A and C, from the profile): about "
         f"{n_en(info['listing_rows'])}, plus those of B.\n",
         checks_md(run)]
    return "\n".join(L)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--partner-dir", required=True, help="checkout of the partner's version (read only)")
    parser.add_argument("--root", help="folder that holds data/ (default: the repository root)")
    parser.add_argument("--expected", help="JSON with the expected figures (tests); default: the plan's figures")
    args = parser.parse_args()
    root = resolve_root(args.root)
    expected = json.loads(Path(args.expected).read_text(encoding="utf-8")) if args.expected else EXPECTED
    out = root / E.D1
    out.mkdir(parents=True, exist_ok=True)
    gitignore(root)
    res = compute(root, args.partner_dir)
    f, info = res["f"], res["info"]
    run = Run("extremes_1_definition", __file__, out, {},
              params={"partner_dir": str(Path(args.partner_dir).resolve()), "seeds": SEEDS, "tol": R.TOL,
                      "k": [R.K_FENCE, R.K_FAR], "expected": "argument" if args.expected else "plan"},
              inputs={k: input_info(root / E.PATHS[k]) for k in ("population", "tea_3a", "tea_2a")})
    expected_bad = compare_expected(f, expected)
    run.check("The figures match those of the plan", not expected_bad,
              "all" if not expected_bad else "; ".join(f"{k}: {v[0]} vs {v[1]}" for k, v in expected_bad.items()))
    dl = res["download"]
    run.check("One row per name-version pair, with a URL", dl[["name", "version"]].drop_duplicates().shape[0] == len(dl)
              and dl["url"].notna().all(), f"{n_en(len(dl))} pairs")
    run.check("A pair has a single URL", info["different_url_for_one_pair"] == 0,
              str(info["different_url_for_one_pair"]))
    run.check("Every package of the samples is in the population", not info["b_outside"],
              f"{len(info['b_outside'])} outside")
    for label, s in res["samples"].items():
        run.check(f"Sample {label}: package_metrics has one row per package, with a name",
                  s["same_names"] and s["n_pm"] == len(s["m"]) and (s["m"]["name"] != "").all(),
                  f"{n_en(len(s['m']))} packages, {s['recovered']} names recovered")
    run.check("Backfilled: covered + not covered = missing",
              int(res["pos"]["bf_covered"].sum()) + int((res["pos"]["bf_missing"] & ~res["pos"]["bf_covered"]).sum())
              == f["bf_missing"])
    run.check("Frames of the controls: rest = with a value − extremes by size or files",
              f["frame_rest"] == int(R.positive(res["pos"]["unpacked"]).sum()) - f["e_union"])

    csv_text = dl.to_csv(index=False, lineterminator="\n")
    download_sha = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
    text = definitions_text(res, normalized_sha256(R.__file__), download_sha)
    md, sha = root / E.DEF_MD, root / E.DEF_SHA
    already = md.exists()
    same = already and md.read_text(encoding="utf-8").replace("\r\n", "\n") == text
    if already:
        run.check("The frozen definitions are reproduced byte for byte", same)
    run.counts = {**{k: (round(v, 6) if isinstance(v, float) else v) for k, v in f.items()},
                  **{k: v for k, v in info.items() if k != "b_outside"}, "ratio": res["ratio"]}
    if already and not same:
        frozen_status = "already frozen, and this run does NOT reproduce them: no output was written"
        atomic_write_text(out / "report.md", report(res, run, frozen_status, expected_bad))
        print(f"Definitions: {frozen_status}")
        finish(run)
        return

    # outputs (byte-identical on a rerun with frozen definitions)
    cuts_rows = []
    for key, c in res["cuts"].items():
        cuts_rows.append({"measure": key, **{k: (v if not isinstance(v, float) else round(v, 12)) for k, v in c.items()}})
    pd.DataFrame(cuts_rows).to_csv(out / "cuts.csv", index=False, encoding="utf-8")
    pd.DataFrame([{"concept": k, "value": v} for k, v in f.items()]).to_csv(out / "counts.csv", index=False,
                                                                           encoding="utf-8")
    flag_cols = ["name", "created_year", "scope_size", "fan_in", "fan_in_external", "unpacked", "file_count",
                 "e_size", "e_files", "e_fanin", "far_size", "far_files", "far_fanin"]
    bf_cols = ["bf_missing", "bf_covered", "bf_files_3a2a", "bf_bytes_3a2a", "bf_size_approx", "bf_e_size",
               "bf_e_files", "bf_far_size", "bf_far_files"]
    pos = res["pos"][flag_cols + bf_cols].assign(population="fan_in_pos")
    zero = res["zero"][flag_cols].assign(population="fan_in_0")
    for c in bf_cols:
        zero[c] = False if c in BF_BOOL else np.nan
    atomic_parquet(pd.concat([pos, zero], ignore_index=True), out / "extremes.parquet")
    res["sample_flags"][["name", "sample", "stratum", "weight", "loc", "n_files", "e_loc", "e_n_files"]].to_csv(
        out / "sample_extremes.csv", index=False, encoding="utf-8")

    if already:
        atomic_write_text(out / "download_sample.csv", csv_text)
        frozen_status = "already frozen; this run reproduces them byte for byte"
    elif run.all_ok:
        atomic_write_text(out / "download_sample.csv", csv_text)
        atomic_write_text(md, text)
        atomic_write_text(sha, f"{normalized_sha256(md)}  frozen_definitions.md\n")
        frozen_status = f"frozen now (hash `{normalized_sha256(md)[:12]}…`)"
    else:
        frozen_status = "NOT frozen, because a check failed"
    atomic_write_text(out / "report.md", report(res, run, frozen_status, expected_bad))
    print(f"Definitions: {frozen_status}")
    finish(run)


if __name__ == "__main__":
    main()
