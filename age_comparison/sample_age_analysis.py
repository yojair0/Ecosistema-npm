import json
import time
from dataclasses import dataclass, replace
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
# Importing sample_age_extract puts jtmetrics/ on the import path
from sample_age_extract import FIRST_YEAR, HERE, OUTPUT_DIR as YEAR_DIR, YEAR
from sample_analysis import (CONDITIONS, METRIC_LABELS, STRATUM_COLORS, TEXT_COLOR, ZERO_COLOR, Column,
                             condition_flags, condition_table, describe, fmt, fmt_pct, load_sample, metric_table,
                             read_csv, table_rows, weighted_pct)
from sample_extract import BASE, INPUT as POSITIVE_POPULATION, OUTPUT_DIR as POSITIVE_DIR
from sample_extract_zero import INPUT as ZERO_POPULATION, OUTPUT_DIR as FIRST_DIR
from sample_metrics import METRICS

OUTPUT_DIR = HERE / "data" / "sample_age_analysis"
SEED = 2028
REPLICATES = 2000
ALPHA = 0.05
# First creation year of each period, and the year after the last period
PERIOD_EDGES = [2010, 2015, 2018, 2021, 2024, 2027]
PERIODS = {f"{first}–{after - 1}": (first, after) for first, after in zip(PERIOD_EDGES, PERIOD_EDGES[1:])}
YEARS = np.arange(FIRST_YEAR, PERIOD_EDGES[-1])
# Comparisons fixed before running; the other outcomes are secondary
PRIMARY = ["max_lines", "max_functions", "loc", "loc_file_mean", "n_functions"]
# Internal fan-in sums (internal_fan_in.csv); classes and functions only count packages that have them
INTERNAL = {"file_fan_in": "File fan-in (sum)", "class_fan_in": "Class fan-in (sum, packages with classes)",
            "function_fan_in": "Function fan-in (sum, packages with functions)"}
INTERNAL_ENTITIES = {"class_fan_in": "n_classes", "function_fan_in": "n_functions"}
OUTCOMES = list(CONDITIONS) + METRICS + list(INTERNAL)
LABELS = {**{condition: label for condition, (label, _) in CONDITIONS.items()}, **METRIC_LABELS, **INTERNAL}
CALLS_NOTE = ("† Calls between functions are measured with a fixed copy of the JTMetrics function-coupling metric, "
              "and calls between classes have limited coverage.")
# Value of each effect when the groups do not differ
NO_DIFFERENCE = {"condition": 0.0, "metric": 0.5}
POSITIVE = "Fan-In > 0"
# Fan-In = 0 groups: their sample and whether it is weighted to the age of Fan-In > 0
ZERO_GROUPS = {
    "Fan-In = 0, first sample": ("first", False),
    "Fan-In = 0, first sample, same age": ("first", True),
    "Fan-In = 0, by year": ("by_year", False),
    "Fan-In = 0, by year, same age": ("by_year", True),
}
MAIN = "Fan-In = 0, by year, same age"
# Folder of each sample and population file with its creation years; in the sample by year the stratum is the year
SAMPLES = {
    "positive": (POSITIVE_DIR, POSITIVE_POPULATION),
    "first": (FIRST_DIR, ZERO_POPULATION),
    "by_year": (YEAR_DIR, None),
}
POPULATIONS = {f"{POSITIVE} (population)": POSITIVE_POPULATION, "Fan-In = 0 (population)": ZERO_POPULATION}
LIMITATIONS = [
    "Only the creation year is equalized. The groups can still differ in other characteristics, such as the number "
    "of versions or the purpose of the package.",
    "The first sample of Fan-In = 0 has few old packages, so its same-age column rests on a small effective "
    "sample; see section 1.",
    f"Packages created before {FIRST_YEAR} count as {FIRST_YEAR}.",
    "The intervals ignore the finite population correction, so they are slightly wide for the strata with the "
    "highest Fan-In.",
    "The measurement limits are the ones described in section 5 of `data/sample_analysis/results.md`.",
]


# Arrays of one sample: design weight, creation year, sampling stratum and one column per outcome
@dataclass
class Sample:
    weight: np.ndarray
    year: np.ndarray
    stratum: np.ndarray
    outcomes: np.ndarray

    def take(self, rows):
        return Sample(self.weight[rows], self.year[rows], self.stratum[rows], self.outcomes[rows])

    # Bootstrap replicate: the same number of packages per sampling stratum, drawn with replacement
    def resample(self, rng):
        strata = [np.flatnonzero(self.stratum == stratum) for stratum in np.unique(self.stratum)]
        return self.take(np.concatenate([rng.choice(rows, size=len(rows)) for rows in strata]))


# Creation year of the packages of a sample, read from its population
def creation_years(population, names):
    table = ds.dataset(str(population)).to_table(columns=["name", YEAR], filter=ds.field("name").isin(list(names)))
    return table.to_pandas().set_index("name")[YEAR]


# Packages with metrics and internal fan-in, their design weight, creation year and condition flags
def load_packages(folder, population):
    packages, info = load_sample(folder)
    internal = read_csv(folder / "internal_fan_in.csv")[["name"] + list(INTERNAL)]
    packages = packages.merge(internal, on="name", how="left")
    for column, count in INTERNAL_ENTITIES.items():
        packages.loc[packages[count] == 0, column] = np.nan
    if population is None:
        years = packages["tramo"]
    else:
        years = packages["name"].map(creation_years(population, packages["name"]))
        if years.isna().any():
            raise SystemExit(f"{int(years.isna().sum())} packages of {folder} are not in {population}")
    packages["year"] = years.clip(lower=FIRST_YEAR).astype(int)
    return packages.join(condition_flags(packages)).reset_index(drop=True), info


def to_sample(packages):
    return Sample(packages["weight"].to_numpy(float), packages["year"].to_numpy(int),
                  packages["tramo"].to_numpy(int), packages[OUTCOMES].to_numpy(float))


# Total weight of each creation year
def year_totals(sample):
    return np.bincount(sample.year - FIRST_YEAR, weights=sample.weight, minlength=len(YEARS))


# Direct standardization: each creation year of a Fan-In = 0 sample gets the share it has among Fan-In > 0
def same_age(zero, positive):
    position = zero.year - FIRST_YEAR
    share = year_totals(positive) / positive.weight.sum()
    return replace(zero, weight=zero.weight * share[position] / year_totals(zero)[position])


def zero_groups(samples):
    return {name: same_age(samples[key], samples["positive"]) if matched else samples[key]
            for name, (key, matched) in ZERO_GROUPS.items()}


# Probability that a package of the first group has a higher value than one of the second; ties count half
def weighted_auc(x, w, y, v):
    order = np.argsort(y, kind="stable")
    y, below = y[order], np.concatenate([[0.0], np.cumsum(v[order])])
    lower, lower_or_equal = below[np.searchsorted(y, x, side="left")], below[np.searchsorted(y, x, side="right")]
    return float(np.sum(w * (lower + lower_or_equal)) / (2 * w.sum() * v.sum()))


# Fan-In > 0 against a Fan-In = 0 group: difference in percentage points for conditions and AUC for metrics
def effects(positive, zero, outcomes):
    result = np.full(len(outcomes), np.nan)
    for k, outcome in enumerate(outcomes):
        column = OUTCOMES.index(outcome)
        x, y = positive.outcomes[:, column], zero.outcomes[:, column]
        has_x, has_y = ~np.isnan(x), ~np.isnan(y)
        x, w, y, v = x[has_x], positive.weight[has_x], y[has_y], zero.weight[has_y]
        if not w.sum() or not v.sum():
            continue
        if outcome in CONDITIONS:
            result[k] = 100 * (np.average(x, weights=w) - np.average(y, weights=v))
        else:
            result[k] = weighted_auc(x, w, y, v)
    return result


# Every outcome against each Fan-In = 0 group, and the primary ones against the main group inside each period
def all_effects(samples):
    positive, groups = samples["positive"], zero_groups(samples)
    result = {name: effects(positive, zero, OUTCOMES) for name, zero in groups.items()}
    for period, (first, after) in PERIODS.items():
        result[period] = effects(*(sample.take((sample.year >= first) & (sample.year < after))
                                   for sample in (positive, groups[MAIN])), PRIMARY)
    return result


# Effects of each replicate, resampling every sample inside its sampling strata
def bootstrap(samples):
    rng = np.random.default_rng(SEED)
    draws = []
    for i in range(1, REPLICATES + 1):
        draws.append(all_effects({key: sample.resample(rng) for key, sample in samples.items()}))
        if i % 500 == 0:
            print(f"  {i}/{REPLICATES} replicates", flush=True)
    return {name: np.array([draw[name] for draw in draws]) for name in draws[0]}


# Percentile interval of every outcome
def interval(draws, level):
    tail = 100 * (1 - level) / 2
    return np.nanpercentile(draws, [tail, 100 - tail], axis=0)


# Effect and 95% interval; for the primary outcomes, the Bonferroni interval and whether it leaves out no difference
def effect_table(estimates, draws, key, outcomes):
    rows = []
    for name, estimate in estimates.items():
        low, high = interval(draws[name], 1 - ALPHA)
        bonferroni_low, bonferroni_high = interval(draws[name], 1 - ALPHA / len(PRIMARY))
        for k, outcome in enumerate(outcomes):
            kind = "condition" if outcome in CONDITIONS else "metric"
            row = {key: name, "kind": kind, "outcome": outcome, "primary": outcome in PRIMARY,
                   "effect": estimate[k], "ci_low": low[k], "ci_high": high[k]}
            if outcome in PRIMARY:
                row.update({"ci_bonferroni_low": bonferroni_low[k], "ci_bonferroni_high": bonferroni_high[k],
                            "differs": not bonferroni_low[k] <= NO_DIFFERENCE[kind] <= bonferroni_high[k]})
            rows.append(row)
    return pd.DataFrame(rows)


# Fan-In > 0 and the Fan-In = 0 groups, each with the weight used in its estimates
def build_columns(frames, samples):
    columns = [Column(POSITIVE, "", frames["positive"], "")]
    for name, zero in zero_groups(samples).items():
        columns.append(Column(name, "", frames[ZERO_GROUPS[name][0]].assign(weight=zero.weight), ""))
    return columns


def period_of(years):
    return np.array(list(PERIODS))[np.searchsorted(PERIOD_EDGES, years, side="right") - 1]


# Packages and share of each creation year in every group and in the two populations
def age_table(columns):
    counts = {column.header: (column.packages.groupby("year").size(), column.packages.groupby("year")["weight"].sum())
              for column in columns}
    for header, population in POPULATIONS.items():
        years = ds.dataset(str(population)).to_table(columns=[YEAR]).column(YEAR).to_pandas()
        counts[header] = (years.clip(lower=FIRST_YEAR).value_counts(),) * 2
    rows = []
    for header, (packages, weight) in counts.items():
        packages, weight = packages.reindex(YEARS, fill_value=0), weight.reindex(YEARS, fill_value=0)
        rows.append(pd.DataFrame({"column": header, "year": YEARS, "period": period_of(YEARS),
                                  "packages": packages.to_numpy(int), "pct": 100 * weight.to_numpy() / weight.sum()}))
    return pd.concat(rows, ignore_index=True)


# Packages, effective sample size (Kish) and share of the Fan-In > 0 packages created in years the group has
def group_table(columns):
    positive = columns[0].packages
    rows = []
    for column in columns:
        weight = column.packages["weight"]
        rows.append({"column": column.header, "packages": len(weight),
                     "effective_packages": float(weight.sum() ** 2 / (weight ** 2).sum()),
                     "positive_ages_covered_pct": weighted_pct(positive["year"].isin(column.packages["year"]),
                                                               positive["weight"])})
    return pd.DataFrame(rows)


def internal_table(columns):
    return pd.DataFrame([{"metric": metric, "column": column.header,
                          **describe(column.packages[metric], column.packages["weight"])}
                         for metric in INTERNAL for column in columns])


# Share of packages meeting a condition, or median of a metric
def typical(packages, outcome):
    if outcome in CONDITIONS:
        return weighted_pct(packages[outcome], packages["weight"])
    return describe(packages[outcome], packages["weight"])["median"]


# Primary outcomes inside each period: Fan-In > 0 against the main Fan-In = 0 group
def period_table(columns, period_effects):
    frames = {column.header: column.packages for column in columns}
    rows = []
    for period, (first, after) in PERIODS.items():
        positive, zero = (frame[frame["year"].between(first, after - 1)] for frame in (frames[POSITIVE], frames[MAIN]))
        for outcome in PRIMARY:
            rows.append({"period": period, "outcome": outcome,
                         "positive_packages": len(positive), "zero_packages": len(zero),
                         "positive_value": typical(positive, outcome), "zero_value": typical(zero, outcome)})
    return pd.DataFrame(rows).merge(period_effects[["period", "outcome", "kind", "effect", "ci_low", "ci_high"]],
                                    on=["period", "outcome"])


def style_axes(ax, grid_axis):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color="#e6e5e1", linewidth=0.8)
    ax.set_axisbelow(True)


# Creation years of Fan-In > 0 and of the Fan-In = 0 population
def plot_ages(ages, path):
    shares = ages.pivot(index="year", columns="column", values="pct")
    fig, ax = plt.subplots(figsize=(9, 4.4))
    width = 0.4
    ax.bar(YEARS - width / 2, shares[POSITIVE], width, color=STRATUM_COLORS[4], label=POSITIVE)
    ax.bar(YEARS + width / 2, shares["Fan-In = 0 (population)"], width, color=ZERO_COLOR, label="Fan-In = 0")
    ax.set_xticks(YEARS)
    ax.set_xticklabels([f"≤ {FIRST_YEAR}"] + [str(year) for year in YEARS[1:]], fontsize=9, rotation=45)
    ax.set_ylabel("% of the packages of the group", color=TEXT_COLOR)
    ax.set_title("Creation year of the packages", loc="left", fontsize=13)
    ax.legend(frameon=False)
    style_axes(ax, "y")
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


# Effect and 95% interval of each primary outcome, by period and for all years
def plot_periods(periods, main_effects, path):
    labels = list(PERIODS) + ["All years"]
    positions = np.arange(len(labels))[::-1]
    fig, axes = plt.subplots(1, len(PRIMARY), figsize=(3.1 * len(PRIMARY), 3.8), sharey=True)
    for ax, outcome in zip(axes, PRIMARY):
        rows = pd.concat([periods[periods["outcome"] == outcome], main_effects[main_effects["outcome"] == outcome]])
        kind = rows["kind"].iloc[0]
        ax.axvline(NO_DIFFERENCE[kind], color=TEXT_COLOR, linewidth=0.8, linestyle="--")
        ax.hlines(positions, rows["ci_low"], rows["ci_high"], color=TEXT_COLOR, linewidth=1.2)
        ax.plot(rows["effect"], positions, "o", color=STRATUM_COLORS[4], markersize=6)
        ax.set_yticks(positions)
        ax.set_yticklabels(labels, fontsize=9)
        ax.set_title(LABELS[outcome], loc="left", fontsize=10)
        ax.set_xlabel("Difference in points" if kind == "condition" else "AUC", fontsize=9, color=TEXT_COLOR)
        style_axes(ax, "x")
    fig.suptitle(f"{POSITIVE} against Fan-In = 0 at the same age, with 95% intervals", x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(str(path), dpi=150)
    plt.close(fig)


def fmt_value(value, kind):
    return fmt_pct(value) if kind == "condition" else fmt(value)


def fmt_interval(row, low="ci_low", high="ci_high"):
    decimals = 1 if row["kind"] == "condition" else 3
    return f"{fmt(row[low], decimals)} to {fmt(row[high], decimals)}"


def fmt_effect(row):
    return f"{fmt(row['effect'], 1 if row['kind'] == 'condition' else 3)} ({fmt_interval(row)})"


def header_lines(started, info):
    folders = {key: folder.relative_to(BASE).as_posix() for key, (folder, _) in SAMPLES.items()}
    return ["# Fan-In > 0 against Fan-In = 0 at the same age", "", f"Generated: {started}", "",
            f"- {POSITIVE}: {fmt(info['positive']['packages'], 0)} packages (`{folders['positive']}`), weighted by "
            "N_h / n_h.",
            f"- Fan-In = 0, first sample: {fmt(info['first']['packages'], 0)} packages (`{folders['first']}`).",
            f"- Fan-In = 0, by year: {fmt(info['by_year']['packages'], 0)} packages drawn with one stratum per "
            f"creation year (`{folders['by_year']}`), weighted by N_h / n_h. It leaves out the packages tried in the "
            "first sample.",
            f"- Same age: each Fan-In = 0 package is weighted so that every creation year has the share it has "
            f"among {POSITIVE} (direct standardization).",
            f"- Effect: for conditions, the difference in percentage points, {POSITIVE} minus Fan-In = 0; for "
            f"metrics, the AUC, the probability that a {POSITIVE} package has a higher value than a Fan-In = 0 "
            "package (0.5 means no difference).",
            f"- Intervals: percentile bootstrap with {fmt(REPLICATES, 0)} replicates that resample every sample "
            "inside its sampling strata; 95%.",
            f"- Primary comparisons, fixed before running: {', '.join(LABELS[outcome] for outcome in PRIMARY)}. One "
            f"differs when its interval with the Bonferroni correction ({fmt(100 * (1 - ALPHA / len(PRIMARY)))}%) "
            "leaves out no difference. The other comparisons are secondary and are not corrected.",
            f"- Main comparison: {POSITIVE} against {MAIN}.", ""]


def age_section(columns, ages, groups):
    headers = [column.header for column in columns]
    by_period = ages.groupby(["column", "period"])[["packages", "pct"]].sum()
    rows = [[period] + [f"{fmt_pct(by_period.loc[(header, period), 'pct'])} "
                        f"({fmt(by_period.loc[(header, period), 'packages'], 0)})" for header in headers]
            for period in PERIODS]
    sizes = [[g.column, fmt(g.packages, 0), fmt(g.effective_packages, 0), fmt_pct(g.positive_ages_covered_pct)]
             for g in groups.itertuples()]
    return ["## 1. Age of the groups", "",
            "Share of each group created in each period, with its number of packages in parentheses.", ""] \
        + table_rows(["Created in"] + headers, rows) \
        + ["", "The effective sample size is the number of equally weighted packages that would give the same "
           f"precision. The last column is the share of the {POSITIVE} packages created in years where the group "
           "has packages.", ""] \
        + table_rows(["Group", "Packages", "Effective sample size", f"{POSITIVE} ages covered"], sizes) \
        + ["", "![Creation year of the packages](figures/age_distribution.png)", ""]


def primary_section(values, effects):
    main = effects[(effects["column"] == MAIN) & effects["primary"]]
    rows = [[LABELS[row["outcome"]], fmt_value(values[(row["outcome"], POSITIVE)], row["kind"]),
             fmt_value(values[(row["outcome"], MAIN)], row["kind"]), fmt_effect(row),
             fmt_interval(row, "ci_bonferroni_low", "ci_bonferroni_high"), "yes" if row["differs"] else "no"]
            for _, row in main.iterrows()]
    others = []
    for outcome in PRIMARY:
        by_group = effects[effects["outcome"] == outcome].set_index("column")
        others.append([LABELS[outcome]] + [fmt_effect(by_group.loc[name]) for name in ZERO_GROUPS])
    return ["## 2. Primary comparisons", "",
            "Share of packages for the conditions and median for the metrics.", ""] \
        + table_rows(["Outcome", POSITIVE, MAIN, "Effect (95% interval)", "Bonferroni interval", "Differs"], rows) \
        + ["", "Effect (95% interval) against each Fan-In = 0 group:", ""] \
        + table_rows(["Outcome"] + list(ZERO_GROUPS), others) + [""]


def period_section(periods):
    rows = [[LABELS[row["outcome"]], row["period"],
             f"{fmt_value(row['positive_value'], row['kind'])} ({fmt(row['positive_packages'], 0)})",
             f"{fmt_value(row['zero_value'], row['kind'])} ({fmt(row['zero_packages'], 0)})", fmt_effect(row)]
            for _, row in periods.sort_values("outcome", key=lambda s: s.map(PRIMARY.index), kind="stable").iterrows()]
    return ["## 3. Primary comparisons by creation period", "",
            f"{POSITIVE} against {MAIN}, only with the packages created in each period. Number of packages in "
            "parentheses.", ""] \
        + table_rows(["Outcome", "Created in", POSITIVE, "Fan-In = 0", "Effect (95% interval)"], rows) \
        + ["", "![Primary comparisons by period](figures/primary_by_period.png)", ""]


def secondary_section(values, effects):
    main = effects[(effects["column"] == MAIN) & ~effects["primary"] & ~effects["outcome"].isin(list(INTERNAL))]
    rows = [[LABELS[row["outcome"]], fmt_value(values[(row["outcome"], POSITIVE)], row["kind"]),
             fmt_value(values[(row["outcome"], MAIN)], row["kind"]), fmt_effect(row)] for _, row in main.iterrows()]
    return ["## 4. Secondary comparisons", "",
            "Share of packages for the conditions and median for the metrics. These intervals are not corrected "
            "for the number of comparisons.", ""] \
        + table_rows(["Outcome", POSITIVE, MAIN, "Effect (95% interval)"], rows) \
        + ["", CALLS_NOTE, ""]


def internal_section(internal, effects):
    stats = internal.set_index(["metric", "column"])
    main = effects[effects["column"] == MAIN].set_index("outcome")
    rows = [[INTERNAL[metric], fmt(stats.loc[(metric, POSITIVE), "median"]), fmt(stats.loc[(metric, MAIN), "median"]),
             fmt_pct(stats.loc[(metric, POSITIVE), "pct_zero"]), fmt_pct(stats.loc[(metric, MAIN), "pct_zero"]),
             fmt_effect(main.loc[metric])] for metric in INTERNAL]
    return ["## 5. Internal fan-in", "",
            f"Sum over the files, classes or functions of a package of how many others depend on each one "
            f"(`internal_fan_in.csv`). {POSITIVE} against {MAIN}; the effect is the AUC. These intervals are not "
            "corrected for the number of comparisons.", ""] \
        + table_rows(["Internal fan-in", f"Median, {POSITIVE}", f"Median, {MAIN}", f"Sum 0, {POSITIVE}",
                      f"Sum 0, {MAIN}", "AUC (95% interval)"], rows) + ["", CALLS_NOTE, ""]


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for folder, _ in SAMPLES.values():
        for name in ("package_metrics.csv", "allocation.csv"):
            if not (folder / name).exists():
                raise SystemExit(f"{folder / name} not found. Run the extraction and the metrics of this sample "
                                 "first.")
    print("Loading samples", flush=True)
    frames, info = {}, {}
    for key, (folder, population) in SAMPLES.items():
        frames[key], info[key] = load_packages(folder, population)
        print(f"  {key}: {info[key]['packages']} packages ({info[key]['without_metrics']} without metrics)",
              flush=True)
    samples = {key: to_sample(packages) for key, packages in frames.items()}
    columns = build_columns(frames, samples)

    print("Computing metrics, conditions and ages", flush=True)
    metrics, conditions, internal = metric_table(columns), condition_table(columns), internal_table(columns)
    ages, groups = age_table(columns), group_table(columns)
    print(f"Bootstrap with {REPLICATES} replicates", flush=True)
    estimates, draws = all_effects(samples), bootstrap(samples)
    effects = effect_table({name: estimates[name] for name in ZERO_GROUPS}, draws, "column", OUTCOMES)
    period_effects = effect_table({period: estimates[period] for period in PERIODS}, draws, "period", PRIMARY)
    periods = period_table(columns, period_effects)

    figures_dir = OUTPUT_DIR / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_ages(ages, figures_dir / "age_distribution.png")
    plot_periods(periods, effects[effects["column"] == MAIN], figures_dir / "primary_by_period.png")
    by_kind = {kind: table.drop(columns="kind") for kind, table in effects.groupby("kind")}
    differences = by_kind["condition"].drop(columns="primary").rename(columns={"outcome": "condition",
                                                                               "effect": "difference"})
    tables = {
        "age_distribution.csv": ages,
        "metrics.csv": metrics,
        "conditions.csv": conditions.assign(primary=conditions["condition"].isin(PRIMARY)).merge(
            differences, on=["condition", "column"], how="left"),
        "auc.csv": by_kind["metric"].rename(columns={"outcome": "metric", "effect": "auc"}),
        "periods.csv": periods,
        "internal_fan_in.csv": internal,
    }
    for file_name, table in tables.items():
        table.to_csv(str(OUTPUT_DIR / file_name), index=False, encoding="utf-8")
    values = pd.concat([conditions.set_index(["condition", "column"])["pct"],
                        metrics.set_index(["metric", "column"])["median"]])
    lines = header_lines(started, info) + age_section(columns, ages, groups) + primary_section(values, effects) \
        + period_section(periods) + secondary_section(values, effects) + internal_section(internal, effects) \
        + ["## 6. Limitations", ""] + [f"- {limitation}" for limitation in LIMITATIONS]
    (OUTPUT_DIR / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(str(OUTPUT_DIR / "run_metadata.json"), "w", encoding="utf-8") as f:
        json.dump({"executed_at": started, "samples": info, "groups": groups.to_dict("records"),
                   "main_comparison": f"{POSITIVE} against {MAIN}", "primary": PRIMARY,
                   "periods": {period: [first, after - 1] for period, (first, after) in PERIODS.items()},
                   "first_year": FIRST_YEAR, "replicates": REPLICATES, "seed": SEED, "alpha": ALPHA,
                   "bonferroni_level": 1 - ALPHA / len(PRIMARY),
                   "outputs": sorted(tables) + ["results.md", "figures"]}, f, indent=2, ensure_ascii=False)
    print(f"Done. Report in {(OUTPUT_DIR / 'results.md').relative_to(BASE).as_posix()}", flush=True)


if __name__ == "__main__":
    main()
