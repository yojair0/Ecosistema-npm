import json
import logging
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
# Import the purpose groups and the helpers of the JTMetrics analysis
sys.path[:0] = [str(BASE / "jtmetrics"), str(BASE / "purpose")]
from purpose_analysis import GROUPS, LABELS_PATH, read_labels  # noqa: E402
from sample_analysis import describe, fmt, fmt_pct, read_csv, stratum_labels, table_rows  # noqa: E402
from sample_analysis import load_sample as load_package_metrics  # noqa: E402

POPULATION = BASE / "data" / "fanin_population" / "fanin_population.parquet"
SAMPLE_DIR = BASE / "data" / "sample_jtmetrics"
OUTPUT_DIR = BASE / "data" / "strata_characterization"
FAN_IN = "fan_in_external"
FAN_OUT = "fan_out_external"
INTERNAL_FAN_IN = ["file_fan_in", "class_fan_in", "function_fan_in"]

log = logging.getLogger("strata_characterization")


# Median computed as in jtmetrics/sample_analysis.py, so both reports give the same value
def median_of(column):
    return lambda packages: describe(packages[column], packages["weight"])["median"]


def pct_where(condition):
    return lambda packages: 100 * float(condition(packages).mean()) if len(packages) else np.nan


# Block, characteristic, kind of value, packages it is computed on and how
ROWS = [
    ("External dependencies", "Packages in the population", "count", "population", len),
    ("External dependencies", "Packages in the sample", "count", "sample", len),
    ("External dependencies", "External Fan-In (median)", "number", "population", median_of(FAN_IN)),
    ("External dependencies", "External Fan-Out (median)", "number", "population", median_of(FAN_OUT)),
    ("External dependencies", "% with external Fan-Out 0", "pct", "population", pct_where(lambda p: p[FAN_OUT] == 0)),
    ("Internal dependencies between files", "File fan-in, sum (median)", "number", "sample",
     median_of("file_fan_in")),
    ("Internal dependencies between files", "% with file fan-in 0", "pct", "sample",
     pct_where(lambda p: p["file_fan_in"] == 0)),
    ("Internal dependencies between files", "Internal imports per file (median)", "number", "sample",
     median_of("edges_per_file")),
    ("Internal dependencies between files", "% with import cycles", "pct", "sample",
     pct_where(lambda p: p["cyclic_files_pct"] > 0)),
    ("Internal dependencies between classes", "Packages with classes", "count", "with_classes", len),
    ("Internal dependencies between classes", "Class fan-in, sum (median)", "number", "with_classes",
     median_of("class_fan_in")),
    ("Internal dependencies between classes", "% with class fan-in 0", "pct", "with_classes",
     pct_where(lambda p: p["class_fan_in"] == 0)),
    ("Internal dependencies between functions", "Packages with functions", "count", "with_functions", len),
    ("Internal dependencies between functions", "Function fan-in, sum (median)", "number", "with_functions",
     median_of("function_fan_in")),
    ("Internal dependencies between functions", "% with function fan-in 0", "pct", "with_functions",
     pct_where(lambda p: p["function_fan_in"] == 0)),
    ("Internal dependencies between functions", "Calls received per function (median)", "number", "with_functions",
     median_of("func_fan_in_mean")),
    ("Size", "Files (median)", "number", "sample", median_of("n_files")),
    ("Size", "Functions (median)", "number", "sample", median_of("n_functions")),
    ("Size", "Lines per file (median)", "number", "sample", median_of("loc_file_mean")),
    ("Size", "% with a single file", "pct", "sample", pct_where(lambda p: p["n_files"] == 1)),
    ("Size", "% without functions", "pct", "sample", pct_where(lambda p: p["n_functions"] == 0)),
    ("Size", "% using classes", "pct", "sample", pct_where(lambda p: p["n_classes"] > 0)),
]
NOTES = [
    "External dependencies use every package of the stratum in the population; the other blocks use the JTMetrics "
    "sample of the stratum, a simple random sample, so their values are unweighted.",
    "External Fan-In: packages outside the scope of the package that depend on it. External Fan-Out: packages "
    "outside its scope that it depends on.",
    "Fan-in sums: for each file, class or function of the package, how many others of the same package depend on "
    "it, added over the package. Classes and functions only count the packages that have them.",
    "Medians are the inverse of the empirical distribution function, as in `jtmetrics/sample_analysis.py`.",
    "Purpose: share of the labeled packages of the stratum in each group; a package can be in several groups.",
]


def load_population(edges):
    population = pd.read_parquet(POPULATION, columns=[FAN_IN, FAN_OUT])
    population["tramo"] = np.searchsorted(np.array(edges), population[FAN_IN].to_numpy(), side="right")
    return population.assign(weight=1.0)


# Sampled packages with their JTMetrics metrics and internal fan-in sums
def load_sample():
    packages, _ = load_package_metrics(SAMPLE_DIR)
    internal = read_csv(SAMPLE_DIR / "internal_fan_in.csv")[["name"] + INTERNAL_FAN_IN]
    return packages.merge(internal, on="name", how="left")


# One row per characteristic with its value in each stratum
def characterization(population, sample, strata):
    rows = []
    for block, characteristic, kind, source, statistic in ROWS:
        row = {"block": block, "characteristic": characteristic, "kind": kind}
        for stratum in strata:
            packages = sample[sample["tramo"] == stratum]
            sources = {"population": population[population["tramo"] == stratum], "sample": packages,
                       "with_classes": packages[packages["n_classes"] > 0],
                       "with_functions": packages[packages["n_functions"] > 0]}
            row[f"tramo_{stratum}"] = statistic(sources[source])
        rows.append(row)
    return pd.DataFrame(rows)


# Purpose groups of each stratum, from the most to the least frequent
def purpose_ranking(labels, strata):
    rows = []
    for stratum in strata:
        shares = 100 * (labels.loc[labels["tramo"] == stratum, list(GROUPS)] == 1).mean()
        ordered = shares.sort_values(ascending=False, kind="stable")
        rows += [{"tramo": stratum, "rank": rank, "group": group, "pct": pct}
                 for rank, (group, pct) in enumerate(ordered.items(), 1)]
    return pd.DataFrame(rows)


def fmt_value(value, kind):
    if kind == "pct":
        return fmt_pct(value)
    return fmt(value, 0) if kind == "count" else fmt(value)


def report_lines(started_at, table, ranking, headers):
    strata = [column for column in table.columns if column.startswith("tramo_")]
    lines = ["# Characterization of the strata", "", f"Generated: {started_at}", "",
             "Strata of external Fan-In among the packages with external Fan-In > 0.", ""]
    lines += [f"- {note}" for note in NOTES] + [""]
    blocks = list(dict.fromkeys(table["block"]))
    for number, block in enumerate(blocks, 1):
        rows = [[row["characteristic"]] + [fmt_value(row[stratum], row["kind"]) for stratum in strata]
                for _, row in table[table["block"] == block].iterrows()]
        lines += [f"## {number}. {block}", ""] + table_rows([""] + headers, rows) + [""]
    by_rank = ranking.set_index(["rank", "tramo"])
    rows = [[str(rank)] + [f"{by_rank.loc[(rank, stratum), 'group']} ({fmt_pct(by_rank.loc[(rank, stratum), 'pct'])})"
                           for stratum in sorted(ranking["tramo"].unique())]
            for rank in sorted(ranking["rank"].unique())]
    lines += [f"## {len(blocks) + 1}. Purpose", "", "Purpose groups of each stratum, from the most to the least "
              "frequent.", ""] + table_rows(["Rank"] + headers, rows)
    return lines + [""]


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    inputs = {POPULATION: "Run 07_fanin_population.py first.",
              SAMPLE_DIR / "package_metrics.csv": "Run jtmetrics/sample_metrics.py first.",
              SAMPLE_DIR / "internal_fan_in.csv": "Run jtmetrics/sample_internal_fan_in.py first.",
              LABELS_PATH: "Place the purpose labels there."}
    for path, hint in inputs.items():
        if not path.exists():
            raise SystemExit(f"{path} not found. {hint}")
    with open(SAMPLE_DIR / "run_metadata.json", encoding="utf-8") as file:
        edges = json.load(file)["edges"]
    strata = list(range(1, len(edges) + 1))
    headers = [f"T{stratum} ({label})" for stratum, label in zip(strata, stratum_labels(edges))]
    log.info(f"Strata edges {edges}")
    population, sample = load_population(edges), load_sample()
    labels = read_labels()
    log.info(f"Packages: {len(population):,} in the population, {len(sample):,} in the sample, "
             f"{len(labels):,} with purpose labels")
    table, ranking = characterization(population, sample, strata), purpose_ranking(labels, strata)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUTPUT_DIR / "strata_characterization.csv", index=False, encoding="utf-8")
    ranking.to_csv(OUTPUT_DIR / "purpose_ranking.csv", index=False, encoding="utf-8")
    (OUTPUT_DIR / "results.md").write_text("\n".join(report_lines(started_at, table, ranking, headers)),
                                           encoding="utf-8")
    with open(OUTPUT_DIR / "run_metadata.json", "w", encoding="utf-8") as file:
        json.dump({"executed_at": started_at, "edges": edges,
                   "inputs": [path.relative_to(BASE).as_posix() for path in inputs],
                   "packages": {"population": len(population), "sample": len(sample), "purpose_labels": len(labels)},
                   "notes": NOTES}, file, indent=2, ensure_ascii=False)
    log.info(f"Saved to {OUTPUT_DIR.relative_to(BASE).as_posix()}")


if __name__ == "__main__":
    main()
