import json
import sys
import time
from dataclasses import dataclass
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
from scipy.stats import chi2_contingency
from context_extract import BASE, DATA_DIR, SAMPLES

# Import helpers of the JTMetrics analysis
sys.path.insert(0, str(BASE / "jtmetrics"))
from sample_analysis import bonferroni, fmt, fmt_p, fmt_pct, weighted_quantile  # noqa: E402

plt.switch_backend("Agg")

SAMPLE_DIR = SAMPLES["positive"]["sample"].parent
LABELS_PATH = DATA_DIR / "labels_opus" / "labels.csv"
LABELER = "Claude Opus 5.5"
GROUPS = ["ui_graphics", "network_server", "service_client", "data_content", "core_utilities", "system_terminal",
          "dev_build", "dev_quality", "application", "no_information"]
# Groups that cannot be combined with any other
EXCLUSIVE_GROUPS = ["core_utilities", "no_information"]
# Host a package extends, kept apart from the groups
HOST = "plugin_of"
INTERNAL_PATH = SAMPLE_DIR / "internal_fan_in.csv"
POPULATION_PATH = SAMPLES["positive"]["population"]
OUTPUT_DIR = DATA_DIR / "analysis"
TOP_COMBINATIONS = 10
TOP_HOSTS = 15
ALPHA = 0.05
YEAR = "created_year"
# First creation year of each period and the year after the last one, as in age_comparison/
PERIOD_EDGES = [2010, 2015, 2018, 2021, 2024, 2027]
PERIODS = [f"{first}–{after - 1}" for first, after in zip(PERIOD_EDGES, PERIOD_EDGES[1:])]
FAN_IN = "fan_in_external"
INTERNAL_COLUMNS = ["n_files", "file_fan_in", "class_fan_in", "function_fan_in"]


# A group shown side by side: one stratum, or all of Fan-In > 0
@dataclass
class Column:
    header: str
    short: str
    labeled: pd.DataFrame


# Keep names such as "nan" as text
def read_csv(path, **kwargs):
    return pd.read_csv(str(path), keep_default_na=False, na_values=[""], **kwargs)


# Creation period of each package, from the creation year in the population file
def creation_periods(names):
    table = ds.dataset(str(POPULATION_PATH)).to_table(columns=["name", YEAR], filter=ds.field("name").isin(list(names)))
    years = names.map(table.to_pandas().set_index("name")[YEAR])
    if years.isna().any():
        raise SystemExit(f"{int(years.isna().sum())} labeled packages are not in {POPULATION_PATH}")
    position = np.searchsorted(PERIOD_EDGES, years.to_numpy(int), side="right") - 1
    return np.array(PERIODS)[position.clip(0, len(PERIODS) - 1)]


# Labels checked against the sample, with the stratum and external Fan-In of each package
def read_labels():
    labels = read_csv(LABELS_PATH)
    missing_columns = [column for column in ["name", HOST] + GROUPS if column not in labels.columns]
    if missing_columns:
        raise SystemExit(f"{LABELS_PATH} lacks the columns {', '.join(missing_columns)}")
    sample = read_csv(SAMPLES["positive"]["sample"], usecols=["name", "tramo", FAN_IN])
    marked = labels[GROUPS]
    problems = {
        "repeated packages": int(labels["name"].duplicated().sum()),
        "sample packages without labels": len(set(sample["name"]) - set(labels["name"])),
        "packages outside the sample": len(set(labels["name"]) - set(sample["name"])),
        "rows with values other than 0 or 1": int((~marked.isin([0, 1])).any(axis=1).sum()),
        "rows without a group": int((marked.sum(axis=1) == 0).sum()),
        "rows with an exclusive group combined": int(((marked[EXCLUSIVE_GROUPS].sum(axis=1) > 0)
                                                      & (marked.sum(axis=1) > 1)).sum()),
    }
    found = [f"{count} {problem}" for problem, count in problems.items() if count]
    if found:
        raise SystemExit(f"{LABELS_PATH} does not match the sample: {', '.join(found)}")
    labels[HOST] = labels[HOST].astype("string").str.strip().str.lower()
    return labels.merge(sample, on="name")


# Labels with the population weight N_h / n_h and the creation period of each package
def load_labels():
    labeled = read_labels()
    allocation = read_csv(SAMPLE_DIR / "allocation.csv").set_index("tramo")
    labeled["weight"] = labeled["tramo"].map(allocation["N_h"] / labeled.groupby("tramo").size())
    labeled["period"] = creation_periods(labeled["name"])
    return labeled


def stratum_labels(edges):
    return [f"{lower} or more" if i + 1 == len(edges) else f"{lower} to {edges[i + 1] - 1}"
            for i, lower in enumerate(edges)]


def build_columns(labeled, edges):
    labels = stratum_labels(edges)
    columns = [Column(f"T{stratum} ({labels[stratum - 1]})", f"T{stratum}", labeled[labeled["tramo"] == stratum])
               for stratum in range(1, len(edges) + 1)]
    columns.append(Column("Fan-In > 0 (weighted)", "Fan-In > 0", labeled))
    return columns


# Rounded to drop floating-point noise, so a share such as 14.75% is shown as in the other reports
def weighted_pct(mask, weights):
    return round(float(100 * weights[mask].sum() / weights.sum()), 10) if weights.sum() else np.nan


# Packages of each column and how many of them name a host they extend
def package_table(columns):
    return pd.DataFrame([{"column": column.header, "packages": len(column.labeled),
                          "with_host": int(column.labeled[HOST].notna().sum()),
                          "with_host_pct": weighted_pct(column.labeled[HOST].notna(), column.labeled["weight"])}
                         for column in columns])


def share_table(columns):
    rows = []
    for column in columns:
        for group in GROUPS:
            rows.append({"column": column.header, "label": group,
                         "pct": weighted_pct(column.labeled[group] == 1, column.labeled["weight"])})
    return pd.DataFrame(rows)


# Share of packages with one, two, or three or more groups
def group_count_table(columns):
    rows = []
    for column in columns:
        marked = column.labeled[list(GROUPS)].sum(axis=1)
        for label, mask in (("1", marked == 1), ("2", marked == 2), ("3 or more", marked >= 3)):
            rows.append({"column": column.header, "label": label,
                         "pct": weighted_pct(mask, column.labeled["weight"])})
    return pd.DataFrame(rows)


def combinations_table(column):
    marked = column.labeled[list(GROUPS)].apply(lambda row: " + ".join(g for g in GROUPS if row[g] == 1), axis=1)
    weights = column.labeled["weight"].groupby(marked).sum().sort_values(ascending=False)
    return pd.DataFrame([{"column": column.header, "combination": combination,
                          "pct": 100 * weight / column.labeled["weight"].sum()}
                         for combination, weight in weights.head(TOP_COMBINATIONS).items()])


# Tools and frameworks most often named as the host a package extends
def host_table(labeled):
    with_host = labeled[labeled[HOST].notna()]
    hosts = with_host.groupby(HOST)["weight"].agg(["size", "sum"]).reset_index()
    hosts = hosts.sort_values(["sum", HOST], ascending=[False, True]).head(TOP_HOSTS)
    return pd.DataFrame({"host": hosts[HOST], "packages": hosts["size"],
                         "pct_of_with_host": 100 * hosts["sum"] / with_host["weight"].sum(),
                         "pct_of_packages": 100 * hosts["sum"] / labeled["weight"].sum()})


# Chi-square test of each group against the strata, with Cramér's V as effect size
def strata_tests(labeled):
    rows = []
    for group in GROUPS:
        table = pd.crosstab(labeled["tramo"], labeled[group] == 1)
        if min(table.shape) < 2:
            chi2, p, cramers_v = 0.0, 1.0, 0.0
        else:
            chi2, p, _, _ = chi2_contingency(table)
            cramers_v = float(np.sqrt(chi2 / (table.to_numpy().sum() * (min(table.shape) - 1))))
        rows.append({"group": group, "packages": int((labeled[group] == 1).sum()), "statistic": chi2, "p": p,
                     "cramers_v": cramers_v})
    tests = pd.DataFrame(rows)
    tests["p_bonferroni"] = bonferroni(tests["p"])
    tests["differs"] = tests["p_bonferroni"] < ALPHA
    return tests


# Share of the packages of each group created in each period
def period_table(labeled):
    rows = []
    for group in ["all"] + list(GROUPS):
        members = labeled if group == "all" else labeled[labeled[group] == 1]
        for period in PERIODS:
            created = members["period"] == period
            rows.append({"group": group, "period": period, "packages": int(created.sum()),
                         "pct": weighted_pct(created, members["weight"])})
    return pd.DataFrame(rows)


def weighted_median(values, weights):
    has_value = values.notna()
    if not has_value.any():
        return np.nan
    return weighted_quantile(values[has_value].to_numpy(float), weights[has_value].to_numpy(float), 0.5)


# Probability that a package of the group has a higher Fan-In than a package outside it, ties count half
def weighted_auc(inside, outside):
    if inside.empty or outside.empty:
        return np.nan
    order = np.argsort(outside[FAN_IN].to_numpy(float))
    values, weights = outside[FAN_IN].to_numpy(float)[order], outside["weight"].to_numpy(float)[order]
    cumulative = np.concatenate([[0.0], np.cumsum(weights)])
    x, x_weights = inside[FAN_IN].to_numpy(float), inside["weight"].to_numpy(float)
    below = cumulative[np.searchsorted(values, x, side="left")]
    equal = cumulative[np.searchsorted(values, x, side="right")] - below
    return float(np.sum(x_weights * (below + equal / 2)) / (x_weights.sum() * weights.sum()))


def fan_in_table(packages):
    rows = [{"group": "all", "packages": len(packages), "pct": 100.0,
             "median_fan_in": weighted_median(packages[FAN_IN], packages["weight"]),
             "median_fan_in_rest": np.nan, "auc_fan_in": np.nan}]
    for group in GROUPS:
        inside, outside = packages[packages[group] == 1], packages[packages[group] != 1]
        rows.append({"group": group, "packages": len(inside),
                     "pct": 100 * inside["weight"].sum() / packages["weight"].sum(),
                     "median_fan_in": weighted_median(inside[FAN_IN], inside["weight"]),
                     "median_fan_in_rest": weighted_median(outside[FAN_IN], outside["weight"]),
                     "auc_fan_in": weighted_auc(inside, outside)})
    return pd.DataFrame(rows)


def internal_table(packages):
    rows = []
    for group in ["all"] + list(GROUPS):
        members = packages if group == "all" else packages[packages[group] == 1]
        rows.append({"group": group, "packages": len(members),
                     **{name: weighted_median(members[name], members["weight"]) for name in INTERNAL_COLUMNS}})
    return pd.DataFrame(rows)


def plot_groups(columns, groups, path):
    matrix = np.array([[groups[(groups["column"] == c.header) & (groups["label"] == g)]["pct"].iloc[0]
                        for c in columns] for g in GROUPS])
    fig, ax = plt.subplots(figsize=(1.1 * len(columns) + 3, 0.5 * len(GROUPS) + 1.6))
    ax.imshow(matrix, cmap="Blues", vmin=0, vmax=max(np.nanmax(matrix), 1), aspect="auto")
    ax.set_xticks(range(len(columns)))
    ax.set_xticklabels([c.short for c in columns], fontsize=9)
    ax.set_yticks(range(len(GROUPS)))
    ax.set_yticklabels(list(GROUPS), fontsize=9)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            if not np.isnan(matrix[i, j]):
                color = "white" if matrix[i, j] > 0.6 * np.nanmax(matrix) else "#0b0b0b"
                ax.text(j, i, f"{matrix[i, j]:.1f}", ha="center", va="center", fontsize=8, color=color)
    ax.set_title("Share of packages in each purpose group (%)", loc="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


def fmt_number(value, decimals=0):
    return fmt(value, decimals)


def table_rows(header, rows):
    return [f"| {' | '.join(header)} |", "|" + "---|" * len(header)] + [f"| {' | '.join(row)} |" for row in rows]


def pivot_rows(columns, table, values):
    return [[value] + [fmt_pct(table[(table["column"] == c.header) & (table["label"] == value)]["pct"].iloc[0])
                       for c in columns] for value in values]


def report_lines(started, columns, tables):
    packages, groups, group_counts = tables["packages.csv"], tables["groups.csv"], tables["groups_per_package.csv"]
    combinations, hosts, tests = tables["combinations.csv"], tables["plugin_hosts.csv"], tables["strata_tests.csv"]
    periods, fan_in, internal = (tables["creation_periods.csv"], tables["fan_in_by_group.csv"],
                                 tables["internal_by_group.csv"])
    headers = [c.header for c in columns]
    alone = " and ".join(EXCLUSIVE_GROUPS)
    lines = ["# Package purpose", "", f"Generated: {started}", "",
             f"- Labels: {LABELER}, read from `{LABELS_PATH.relative_to(BASE).as_posix()}`.",
             "- Packages: the JTMetrics sample of packages with external Fan-In > 0.",
             "- The labeler read the description, keywords, selected package.json fields and README (cut at 8,000 "
             "characters) of each package, and quoted the evidence for every group it marked.",
             f"- A package can be in several groups; {alone} go alone.",
             f"- `{HOST}` names the host a package extends; it is kept apart from the groups.",
             "- Strata are simple random samples (unweighted); Fan-In > 0 (weighted) uses N_h / n_h.",
             "", "## 1. Packages labeled", ""]
    package_rows = [[r.column, str(r.packages), str(r.with_host), fmt_pct(r.with_host_pct)]
                    for r in packages.itertuples()]
    lines += table_rows(["Column", "Packages", f"Name a host ({HOST})", "% naming a host"], package_rows)
    lines += ["", "## 2. Purpose groups", "", "Share of labeled packages in each group; a package can be in several.",
              ""] + table_rows(["Group"] + headers, pivot_rows(columns, groups, GROUPS))
    lines += ["", "![Purpose groups](figures/groups.png)", "", "Number of groups marked in each package:", ""]
    lines += table_rows(["Groups per package"] + headers, pivot_rows(columns, group_counts, ["1", "2", "3 or more"]))
    lines += ["", "## 3. Most common combinations", "", f"{columns[-1].header}.", ""]
    lines += table_rows(["Groups", "% of packages"], [[r.combination, fmt_pct(r.pct)]
                                                      for r in combinations.itertuples()])
    lines += ["", "## 4. Hosts", "",
              f"The {TOP_HOSTS} tools or frameworks most often named in `{HOST}`; shares weighted by N_h / n_h.", ""]
    lines += table_rows(["Host", "Packages in the sample", "% of packages naming a host", "% of all packages"],
                        [[r.host, str(r.packages), fmt_pct(r.pct_of_with_host), fmt_pct(r.pct_of_packages)]
                         for r in hosts.itertuples()])
    differing = int(tests["differs"].sum())
    lines += ["", "## 5. Differences between strata", "",
              f"Chi-square test of each group against the strata (unweighted), with the Bonferroni correction for "
              f"{len(tests)} tests and Cramér's V as effect size. {differing} of {len(tests)} groups differ between "
              "strata.", ""]
    lines += table_rows(["Group", "Packages in the sample", "Chi-square", "p (Bonferroni)", "Cramér's V", "Differs"],
                        [[r.group, str(r.packages), fmt_number(r.statistic, 1), fmt_p(r.p_bonferroni),
                          fmt_number(r.cramers_v, 3), "yes" if r.differs else "no"] for r in tests.itertuples()])
    lines += ["", "## 6. Creation period of each group", "",
              "Share of the packages of each group created in each period, weighted by N_h / n_h, with the number of "
              "packages in the sample in parentheses.", ""]
    by_group = periods.set_index(["group", "period"])
    lines += table_rows(["Group"] + PERIODS,
                        [[group] + [f"{fmt_pct(by_group.loc[(group, period), 'pct'])} "
                                    f"({by_group.loc[(group, period), 'packages']})" for period in PERIODS]
                         for group in ["all"] + list(GROUPS)])
    lines += ["", "## 7. External Fan-In by purpose", "",
              "Packages weighted by N_h / n_h. AUC is the probability that a package of the group has a higher "
              "external Fan-In than a package outside it; 0.5 means the group says nothing about Fan-In.", ""]
    rows = [[r.group, str(r.packages), fmt_pct(r.pct), fmt_number(r.median_fan_in),
             fmt_number(r.median_fan_in_rest), fmt_number(r.auc_fan_in, 2)] for r in fan_in.itertuples()]
    lines += table_rows(["Group", "Packages in the sample", "% of packages", "Median Fan-In",
                         "Median Fan-In of the rest", "AUC"], rows)
    lines += ["", "## 8. Internal fan-in by purpose", "",
              "Weighted medians of the internal fan-in sums (`jtmetrics/sample_internal_fan_in.py`). Sums grow with "
              "package size, so the number of files is shown; packages without classes or functions count as 0.", ""]
    rows = [[r.group, str(r.packages)] + [fmt_number(getattr(r, name)) for name in INTERNAL_COLUMNS]
            for r in internal.itertuples()]
    lines += table_rows(["Group", "Packages in the sample", "Files", "File fan-in", "Class fan-in",
                         "Function fan-in"], rows)
    return lines + [""]


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    inputs = {LABELS_PATH: "Place the purpose labels there.",
              INTERNAL_PATH: "Run jtmetrics/sample_internal_fan_in.py first."}
    for path, hint in inputs.items():
        if not path.exists():
            raise SystemExit(f"{path} not found. {hint}")
    with open(SAMPLE_DIR / "run_metadata.json", encoding="utf-8") as file:
        edges = json.load(file)["edges"]
    print("Loading labels", flush=True)
    labeled = load_labels()
    columns = build_columns(labeled, edges)

    print("Computing groups, hosts, strata tests, creation periods and fan-in by group", flush=True)
    with_internal = labeled.merge(read_csv(INTERNAL_PATH)[["name"] + INTERNAL_COLUMNS], on="name", how="left")
    tables = {"packages.csv": package_table(columns), "groups.csv": share_table(columns),
              "groups_per_package.csv": group_count_table(columns),
              "combinations.csv": combinations_table(columns[-1]), "plugin_hosts.csv": host_table(labeled),
              "strata_tests.csv": strata_tests(labeled), "creation_periods.csv": period_table(labeled),
              "fan_in_by_group.csv": fan_in_table(with_internal),
              "internal_by_group.csv": internal_table(with_internal)}

    figures_dir = OUTPUT_DIR / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_groups(columns, tables["groups.csv"], figures_dir / "groups.png")
    for file_name, table in tables.items():
        table.to_csv(str(OUTPUT_DIR / file_name), index=False, encoding="utf-8")
    lines = report_lines(started, columns, tables)
    (OUTPUT_DIR / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Done. Report in {(OUTPUT_DIR / 'results.md').relative_to(BASE).as_posix()}", flush=True)


if __name__ == "__main__":
    main()
