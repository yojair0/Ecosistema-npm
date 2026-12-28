import json
import time
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
from sample_extract import BASE, DATA_DIR, load_edges
from sample_metrics import GROUPS, METRICS, SAMPLES

plt.switch_backend("Agg")

OUTPUT_DIR = DATA_DIR / "sample_analysis"
ALPHA = 0.05
LOG_SCALE_ABOVE = 100
STRATUM_COLORS = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95"]
ZERO_COLOR = "#eb6834"
TEXT_COLOR = "#52514e"
STATS = ["n", "mean", "sd", "q1", "median", "q3", "pct_zero"]

METRIC_LABELS = {
    "n_files": "Files",
    "loc": "Lines of code",
    "loc_file_mean": "Lines per file (package mean)",
    "n_functions": "Functions",
    "func_length_median": "Function length in lines (package median)",
    "params_mean": "Parameters per function (package mean)",
    "edges_per_file": "Internal imports per file",
    "coupled_files_pct": "% of connected files",
    "instability_mean": "Mean instability",
    "centrality_median": "Degree centrality (package median)",
    "func_fan_in_mean": "Calls received per function (package mean) †",
    "class_fan_in_mean": "Calls received per class (package mean) †",
}
METRIC_GROUP = {metric: group for group, metrics in GROUPS.items() for metric in metrics}

MAX_LINES = 35
MAX_FUNCTIONS = 1
# Label and rule of each condition
CONDITIONS = {
    "single_file": ("Single file", "1 file"),
    "has_internal_imports": ("Has internal imports", "at least one import between files of the package"),
    "has_functions": ("Has functions", "at least one function"),
    "uses_classes": ("Uses classes", "at least one class"),
    "has_cycles": ("Has import cycles", "at least one file inside an import cycle"),
    "max_lines": (f"{MAX_LINES} lines or fewer",
                  f"≤ {MAX_LINES} lines of code; trivial package (Abdalkareem et al., 2017) without the "
                  "cyclomatic complexity criterion, which JTMetrics does not measure"),
    "max_functions": (f"{MAX_FUNCTIONS} function or fewer",
                      f"≤ {MAX_FUNCTIONS} function in the whole package; micro-package (Kula et al., 2017), "
                      "which counts only the entry file"),
}
# Coverage of the calls between functions and between classes
COVERAGE = {"functions": ("func_coverage_pct", "n_functions"), "classes": ("class_coverage_pct", "n_classes")}

REFERENCES = [
    "Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial "
    "packages? An empirical case study on npm. ESEC/FSE 2017.",
    "Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: "
    "An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.",
    "Cochran, W. G. (1977). Sampling Techniques (3rd ed.), ch. 5. Wiley.",
    "Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. "
    "The Annals of Statistics, 19(1), 454-469.",
    "Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study "
    "of the npm JavaScript ecosystem. arXiv:1709.04638.",
]


# A group shown side by side in tables: one stratum, all of Fan-In > 0, or Fan-In = 0
@dataclass
class Column:
    header: str
    tick: str
    packages: pd.DataFrame
    color: str


# Keep names such as "nan" as text
def read_csv(path):
    return pd.read_csv(str(path), keep_default_na=False, na_values=[""])


# Packages with metrics and their population weight N_h / n_h
def load_sample(folder):
    packages = read_csv(folder / "package_metrics.csv")
    allocation = read_csv(folder / "allocation.csv").set_index("tramo")
    without_metrics = int(packages["n_files"].isna().sum())
    packages = packages[packages["n_files"].notna()].copy()
    unknown = sorted(set(packages["tramo"]) - set(allocation.index))
    if unknown:
        raise SystemExit(f"Strata {unknown} are not in {folder / 'allocation.csv'}")
    sizes = packages.groupby("tramo").size()
    packages["weight"] = packages["tramo"].map(allocation["N_h"] / sizes)
    return packages, {"packages": len(packages), "without_metrics": without_metrics,
                      "population": int(allocation["N_h"].sum())}


def stratum_labels(edges):
    return [f"{lower} or more" if i + 1 == len(edges) else f"{lower} to {edges[i + 1] - 1}"
            for i, lower in enumerate(edges)]


def build_columns(positive, zero, labels):
    columns = [Column(f"T{stratum} ({labels[stratum - 1]})", f"T{stratum}\n{labels[stratum - 1]}", packages, color)
               for (stratum, packages), color in zip(positive.groupby("tramo"), STRATUM_COLORS)]
    columns.append(Column("Fan-In > 0 (weighted)", "", positive, ""))
    columns.append(Column("Fan-In = 0", "Fan-In = 0", zero, ZERO_COLOR))
    return columns


# Inverse of the weighted empirical distribution function
def weighted_quantile(values, weights, q):
    order = np.argsort(values, kind="stable")
    cumulative = np.cumsum(weights[order]) / weights.sum()
    index = min(int(np.searchsorted(cumulative, q)), len(values) - 1)
    return float(values[order][index])


def describe(values, weights):
    has_value = values.notna()
    x, w = values[has_value].to_numpy(float), weights[has_value].to_numpy(float)
    if x.size == 0:
        return {stat: (0 if stat == "n" else np.nan) for stat in STATS}
    mean = float(np.average(x, weights=w))
    return {"n": int(x.size), "mean": mean, "sd": float(np.sqrt(np.average((x - mean) ** 2, weights=w))),
            "q1": weighted_quantile(x, w, 0.25), "median": weighted_quantile(x, w, 0.50),
            "q3": weighted_quantile(x, w, 0.75), "pct_zero": float(100 * w[x == 0].sum() / w.sum())}


def weighted_pct(mask, weights):
    return float(100 * weights[mask].sum() / weights.sum()) if weights.sum() else np.nan


def condition_flags(packages):
    return pd.DataFrame({
        "single_file": packages["n_files"] == 1,
        "has_internal_imports": packages["edges_per_file"] > 0,
        "has_functions": packages["n_functions"] > 0,
        "uses_classes": packages["n_classes"] > 0,
        "has_cycles": packages["cyclic_files_pct"] > 0,
        "max_lines": packages["loc"] <= MAX_LINES,
        "max_functions": packages["n_functions"] <= MAX_FUNCTIONS,
    }, index=packages.index)


def metric_table(columns):
    return pd.DataFrame([{"group": METRIC_GROUP[metric], "metric": metric, "column": column.header,
                          **describe(column.packages[metric], column.packages["weight"])}
                         for metric in METRICS for column in columns])


def condition_table(columns):
    rows = []
    for column in columns:
        flags = condition_flags(column.packages)
        for condition, (label, _) in CONDITIONS.items():
            rows.append({"condition": condition, "label": label, "column": column.header,
                         "packages": int(flags[condition].sum()), "n": len(flags),
                         "pct": weighted_pct(flags[condition], column.packages["weight"])})
    return pd.DataFrame(rows)


# Median coverage and share of fully covered packages, among packages with functions or classes
def coverage_table(columns):
    rows = []
    for column in columns:
        for entity, (coverage, count) in COVERAGE.items():
            packages = column.packages[column.packages[count] > 0]
            stats = describe(packages[coverage], packages["weight"])
            rows.append({"entity": entity, "column": column.header, "packages": len(packages),
                         "median_coverage_pct": stats["median"],
                         "fully_covered_pct": weighted_pct(packages[coverage] == 100, packages["weight"]),
                         "not_covered_pct": weighted_pct(packages[coverage] == 0, packages["weight"])})
    return pd.DataFrame(rows)


def bonferroni(p_values):
    return (p_values * len(p_values)).clip(upper=1)


# Kruskal-Wallis per metric and chi-square per condition across the Fan-In > 0 strata
def strata_tests(positive):
    rows = []
    for metric in METRICS:
        groups = [values for values in (g[metric].dropna().to_numpy(float) for _, g in positive.groupby("tramo"))
                  if values.size]
        n = sum(values.size for values in groups)
        try:
            h, p = kruskal(*groups)
        except ValueError:
            h, p = 0.0, 1.0
        rows.append({"kind": "metric", "variable": metric, "test": "Kruskal-Wallis", "statistic": h, "p": p,
                     "effect": h / (n - 1) if n > 1 else np.nan, "effect_measure": "epsilon squared"})
    flags = condition_flags(positive)
    for condition in CONDITIONS:
        table = pd.crosstab(positive["tramo"], flags[condition])
        if min(table.shape) < 2:
            chi2, p, cramers_v = 0.0, 1.0, 0.0
        else:
            chi2, p, _, _ = chi2_contingency(table)
            cramers_v = float(np.sqrt(chi2 / (table.to_numpy().sum() * (min(table.shape) - 1))))
        rows.append({"kind": "condition", "variable": condition, "test": "chi-square", "statistic": chi2, "p": p,
                     "effect": cramers_v, "effect_measure": "Cramér's V"})
    tests = pd.DataFrame(rows)
    tests["p_bonferroni"] = tests.groupby("kind")["p"].transform(bonferroni)
    tests["differs"] = tests["p_bonferroni"] < ALPHA
    return tests


# One boxplot per metric: the strata and Fan-In = 0 side by side
def plot_metric(columns, metric, path):
    shown = [column for column in columns if column.color]
    groups = [column.packages[metric].dropna().to_numpy(float) for column in shown]
    fig, ax = plt.subplots(figsize=(max(5, 1.1 * len(shown) + 1.4), 4.8))
    boxes = ax.boxplot(groups, showfliers=False, patch_artist=True, widths=0.55,
                       medianprops={"color": "#0b0b0b", "linewidth": 1.6})
    for box, column in zip(boxes["boxes"], shown):
        box.set_facecolor(column.color)
        box.set_edgecolor(TEXT_COLOR)
    log_scale = max((values.max() for values in groups if values.size), default=0) > LOG_SCALE_ABOVE
    if log_scale:
        ax.set_yscale("symlog", linthresh=1)
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels([f"{column.tick}\nn = {values.size}" for column, values in zip(shown, groups)], fontsize=9)
    ax.set_title(METRIC_LABELS[metric], loc="left", fontsize=13, pad=20)
    ax.text(0, 1.02, "Without outliers" + ("; logarithmic scale" if log_scale else ""), transform=ax.transAxes,
            fontsize=9, color=TEXT_COLOR, va="bottom")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e6e5e1", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


def fmt(value, decimals=None):
    if value is None or pd.isna(value):
        return "—"
    if decimals is None:
        size = abs(value)
        decimals = 0 if size >= 100 or float(value).is_integer() else 1 if size >= 10 else 2
    # Half up, so 53.25 is shown as 53.3
    rounded = Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return f"{rounded:,.{decimals}f}".replace("-", "−")


def fmt_pct(value):
    return "—" if pd.isna(value) else f"{fmt(value, 1)}%"


def fmt_p(value):
    return "< 0.001" if value < 0.001 else fmt(value, 3)


def table_rows(header, rows):
    return [f"| {' | '.join(header)} |", "|" + "---|" * len(header)] + [f"| {' | '.join(row)} |" for row in rows]


def header_lines(started, info, edges):
    positive, zero = info["positive"], info["zero"]
    return ["# JTMetrics sample analysis", "", f"Generated: {started}", "",
            f"- Fan-In > 0: {fmt(positive['packages'], 0)} packages in {len(edges)} strata of external Fan-In "
            f"(lower edges {', '.join(map(str, edges))}); population {fmt(positive['population'], 0)} packages",
            f"- Fan-In = 0: {fmt(zero['packages'], 0)} packages; population {fmt(zero['population'], 0)} packages",
            "- Data: " + " and ".join(f"`{(folder / 'package_metrics.csv').relative_to(BASE).as_posix()}`"
                                      for folder in SAMPLES.values()),
            "- Each stratum and Fan-In = 0 are simple random samples, so their values are unweighted. The "
            "Fan-In > 0 (weighted) column weights each package by N_h / n_h, the standard estimator in stratified "
            "sampling (Cochran, 1977, ch. 5). All quantiles come from the inverse of the (weighted) empirical "
            "distribution function (Francisco & Fuller, 1991).",
            "- † Calls between functions are measured with a fixed copy of the JTMetrics function-coupling metric, "
            "and calls between classes have limited coverage; see section 5.", ""]


def typical_package_section(columns, metrics, conditions):
    headers = [column.header for column in columns]
    rows = []
    for metric in METRICS:
        values = metrics[metrics["metric"] == metric].set_index("column")["median"]
        rows.append([METRIC_LABELS[metric]] + [fmt(values[h]) for h in headers])
    for condition, (label, _) in CONDITIONS.items():
        values = conditions[conditions["condition"] == condition].set_index("column")["pct"]
        rows.append([label] + [fmt_pct(values[h]) for h in headers])
    return ["## 1. Typical package", "", "Median of each metric and share of packages meeting each condition.", ""] \
        + table_rows([""] + headers, rows) + [""]


def metrics_section(columns, metrics):
    headers = [column.header for column in columns]
    lines = ["## 2. Metrics", "",
             "Boxes go from Q1 to Q3, the line is the median and the whiskers reach the farthest value within 1.5 "
             f"times the interquartile range. Metrics with values above {LOG_SCALE_ABOVE} are plotted on a "
             "logarithmic scale.", ""]
    for group, group_metrics in GROUPS.items():
        lines += [f"### {group}", ""]
        for metric in group_metrics:
            stats = metrics[metrics["metric"] == metric].set_index("column").loc[headers]
            rows = [["n"] + [fmt(s, 0) for s in stats["n"]],
                    ["Median (Q1 to Q3)"] + [f"{fmt(s['median'])} ({fmt(s['q1'])} to {fmt(s['q3'])})"
                                             for _, s in stats.iterrows()],
                    ["Mean (SD)"] + [f"{fmt(s['mean'])} ({fmt(s['sd'])})" for _, s in stats.iterrows()],
                    ["% at 0"] + [fmt_pct(s) for s in stats["pct_zero"]]]
            lines += [f"#### {METRIC_LABELS[metric]}", ""] + table_rows([""] + headers, rows) \
                + ["", f"![{METRIC_LABELS[metric]}](figures/metrics/{metric}.png)", ""]
    return lines


def conditions_section(columns, conditions):
    headers = [column.header for column in columns]
    rules = [[label, rule] for label, rule in CONDITIONS.values()]
    values = []
    for condition, (label, _) in CONDITIONS.items():
        pct = conditions[conditions["condition"] == condition].set_index("column")["pct"]
        values.append([label] + [fmt_pct(pct[h]) for h in headers])
    return ["## 3. Conditions", ""] + table_rows(["Condition", "Rule"], rules) + [""] \
        + table_rows(["Condition"] + headers, values) \
        + ["", "Reference values: trivial packages are 16.8% of the packages in the npm dependency network "
           "(Chowdhury et al., 2022); micro-packages are up to 47% of the packages analyzed by Kula et al. (2017).",
           ""]


def strata_section(tests):
    differing = tests[tests["differs"]]
    rows = []
    for test in tests.itertuples():
        label = METRIC_LABELS.get(test.variable) or CONDITIONS[test.variable][0]
        rows.append([label, test.test, fmt(test.statistic), fmt_p(test.p_bonferroni),
                     f"{fmt(test.effect, 3)} ({test.effect_measure})", "yes" if test.differs else "no"])
    n_metrics, n_conditions = (tests["kind"] == "metric").sum(), (tests["kind"] == "condition").sum()
    return ["## 4. Differences between the Fan-In > 0 strata", "",
            "Kruskal-Wallis for each metric and chi-square for each condition across the strata, with the "
            f"Bonferroni correction for the {n_metrics} metrics and the {n_conditions} conditions (α = 0.05). "
            "ε² is the share of the variation explained by the stratum; both effect sizes go from 0 to 1.", "",
            f"{(differing['kind'] == 'metric').sum()} of {n_metrics} metrics and "
            f"{(differing['kind'] == 'condition').sum()} of {n_conditions} conditions differ between strata.", ""] \
        + table_rows(["Variable", "Test", "Statistic", "p (Bonferroni)", "Effect", "Differs"], rows) + [""]


def limitations_section(columns, coverage):
    headers = [column.header for column in columns]
    rows = []
    for entity in COVERAGE:
        table = coverage[coverage["entity"] == entity].set_index("column").loc[headers]
        rows += [[f"Packages with {entity}"] + [fmt(v, 0) for v in table["packages"]],
                 [f"Median coverage of {entity}"] + [fmt_pct(v) for v in table["median_coverage_pct"]],
                 ["Fully covered (% of packages)"] + [fmt_pct(v) for v in table["fully_covered_pct"]],
                 ["Not covered (% of packages)"] + [fmt_pct(v) for v in table["not_covered_pct"]]]
    return ["## 5. Limitations of the calls between functions and classes", "",
            "Calls come from the JTMetrics 1.1.0 function-coupling and class-coupling metrics:", "",
            "- In version 1.1.0, when a function calls something that is not a named function of the package (a "
            "built-in such as `parseInt`, a parameter such as `callback` or `resolve`, or a helper generated by a "
            "compiler), the metric fails and stops analyzing that file, so the rest of its calls are lost.",
            "- Calls between functions were measured again with a copy of function-coupling fixed to skip those "
            "calls (`jtmetrics/function_metrics/`). class-coupling has the same kind of failure and is used as it "
            "is.",
            "- Only files without a traverse error in the coupling metric are used; coverage is the share of the "
            "package's functions or classes inside those files.",
            "- Calls are matched by name, not by import: when two files define a function with the same name, the "
            "call can be assigned to the wrong one.",
            "- Only calls by plain name (`foo()`) are counted; method calls such as `obj.foo()` or `this.foo()` "
            "are ignored.",
            "- Calls received from files with errors are missing, so even covered packages can underestimate "
            "the calls each function or class receives.", ""] \
        + table_rows([""] + headers, rows) \
        + ["", "Other measurement limits: JTMetrics reads only .js, .cjs and .ts files (packages need at least 25% of "
           "their code lines in those files and at least one file measured); .min.js files are excluded and .d.ts "
           "files are deleted before measuring.", ""]


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for folder in SAMPLES.values():
        for name in ("package_metrics.csv", "allocation.csv"):
            if not (folder / name).exists():
                raise SystemExit(f"{folder / name} not found. Run the extraction and jtmetrics/sample_metrics.py "
                                 "first.")
    edges = load_edges()
    print("Loading samples", flush=True)
    (positive, positive_info), (zero, zero_info) = (load_sample(folder) for folder in SAMPLES.values())
    info = {"positive": positive_info, "zero": zero_info}
    for name, sample_info in info.items():
        print(f"  {name}: {sample_info['packages']} packages ({sample_info['without_metrics']} without metrics)",
              flush=True)
    columns = build_columns(positive, zero, stratum_labels(edges))

    print("Computing metrics, conditions and coverage", flush=True)
    metrics, conditions, coverage = metric_table(columns), condition_table(columns), coverage_table(columns)
    print("Testing differences between strata", flush=True)
    tests = strata_tests(positive)

    figures_dir = OUTPUT_DIR / "figures" / "metrics"
    figures_dir.mkdir(parents=True, exist_ok=True)
    print(f"Plotting {len(METRICS)} metrics", flush=True)
    for metric in METRICS:
        plot_metric(columns, metric, figures_dir / f"{metric}.png")
    tables = {"metrics.csv": metrics, "conditions.csv": conditions, "coverage.csv": coverage,
              "strata_tests.csv": tests}
    for file_name, table in tables.items():
        table.to_csv(str(OUTPUT_DIR / file_name), index=False, encoding="utf-8")
    lines = header_lines(started, info, edges) + typical_package_section(columns, metrics, conditions) \
        + metrics_section(columns, metrics) + conditions_section(columns, conditions) + strata_section(tests) \
        + limitations_section(columns, coverage) + ["## References", ""] + [f"- {r}" for r in REFERENCES]
    (OUTPUT_DIR / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(str(OUTPUT_DIR / "run_metadata.json"), "w", encoding="utf-8") as f:
        json.dump({"executed_at": started, "samples": info, "edges": edges, "metrics": METRICS,
                   "conditions": {key: rule for key, (_, rule) in CONDITIONS.items()}, "alpha": ALPHA,
                   "outputs": sorted(tables) + ["results.md", "figures/metrics"]}, f, indent=2, ensure_ascii=False)
    print(f"Done. Report in {(OUTPUT_DIR / 'results.md').relative_to(BASE).as_posix()}", flush=True)


if __name__ == "__main__":
    main()
