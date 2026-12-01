import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
from sample_metrics import GROUPS, SAMPLES

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
# Output folder of each sample
OUTPUT_DIRS = {
    "positive": BASE / "data" / "sample_characterization",
    "zero": BASE / "data" / "sample_characterization_zero",
}

QUALITY_METRICS = {"parse_errors", "traverse_errors"}
METRIC_GROUPS = {metric: group for group, metrics in GROUPS.items()
                 for metric in metrics if metric not in QUALITY_METRICS}
METRICS = list(METRIC_GROUPS)

MAX_LINES = 35
MAX_FUNCTIONS = 1
CONDITION_LABELS = {
    "single_file": "Un solo archivo",
    "has_internal_imports": "Con importaciones internas",
    "has_functions": "Con funciones",
    "uses_classes": "Usa clases",
    "has_cycles": "Con ciclos de importación",
    "max_lines": f"{MAX_LINES} líneas o menos",
    "max_functions": f"{MAX_FUNCTIONS} función o menos",
}
STAT_COLUMNS = ["n", "mean", "sd", "min", "q1", "median", "q3", "p90", "max", "pct_zero"]


# Sample with one population weight per package (N_h / n_h)
def load_sample(input_dir):
    metrics_file, allocation_file = input_dir / "package_metrics.csv", input_dir / "allocation.csv"
    # Keep names such as "nan" as text
    sample = pd.read_csv(str(metrics_file), keep_default_na=False, na_values=[""])
    allocation = pd.read_csv(str(allocation_file)).set_index("tramo")
    missing_columns = [m for m in METRICS + ["name", "tramo"] if m not in sample.columns]
    if missing_columns:
        raise SystemExit(f"Missing columns in {metrics_file}: {missing_columns}")
    without_metrics = sample["n_files"].isna()
    sample = sample[~without_metrics].copy()
    unknown_strata = sorted(set(sample["tramo"]) - set(allocation.index))
    if unknown_strata:
        raise SystemExit(f"Strata {unknown_strata} are not in {allocation_file}")
    sample_sizes = sample.groupby("tramo").size()
    sample["weight"] = sample["tramo"].map(allocation["N_h"] / sample_sizes)
    return sample, allocation, sample_sizes, int(without_metrics.sum())


def empty_stats():
    return {column: (0 if column == "n" else np.nan) for column in STAT_COLUMNS}


def describe(values):
    values = values.dropna()
    if values.empty:
        return empty_stats()
    return {"n": len(values), "mean": values.mean(), "sd": values.std(), "min": values.min(),
            "q1": values.quantile(0.25), "median": values.median(), "q3": values.quantile(0.75),
            "p90": values.quantile(0.90), "max": values.max(), "pct_zero": 100 * (values == 0).mean()}


# Inverse of the weighted empirical distribution function
def weighted_quantile(values, weights, q):
    order = np.argsort(values, kind="stable")
    sorted_values, sorted_weights = values[order], weights[order]
    cumulative = np.cumsum(sorted_weights) / sorted_weights.sum()
    index = min(int(np.searchsorted(cumulative, q)), len(sorted_values) - 1)
    return float(sorted_values[index])


def weighted_describe(values, weights):
    has_value = values.notna()
    x = values[has_value].to_numpy(float)
    w = weights[has_value].to_numpy(float)
    if x.size == 0:
        return empty_stats()
    mean = float(np.average(x, weights=w))
    return {"n": int(x.size), "mean": mean, "sd": float(np.sqrt(np.average((x - mean) ** 2, weights=w))),
            "min": float(x.min()), "q1": weighted_quantile(x, w, 0.25), "median": weighted_quantile(x, w, 0.50),
            "q3": weighted_quantile(x, w, 0.75), "p90": weighted_quantile(x, w, 0.90), "max": float(x.max()),
            "pct_zero": float(100 * w[x == 0].sum() / w.sum())}


def metrics_by_stratum(sample):
    rows = [{"group": METRIC_GROUPS[metric], "metric": metric, "tramo": stratum, **describe(packages[metric])}
            for metric in METRICS for stratum, packages in sample.groupby("tramo")]
    return pd.DataFrame(rows)


def metrics_total(sample):
    rows = [{"group": METRIC_GROUPS[metric], "metric": metric,
             **weighted_describe(sample[metric], sample["weight"])} for metric in METRICS]
    return pd.DataFrame(rows)


# One boolean column per condition
def condition_flags(sample):
    rules = {
        "single_file": sample["n_files"] == 1,
        "has_internal_imports": sample["edges_per_file"] > 0,
        "has_functions": sample["n_functions"] > 0,
        "uses_classes": sample["n_classes"] > 0,
        "has_cycles": sample["cyclic_files_pct"] > 0,
        "max_lines": sample["loc"] <= MAX_LINES,
        "max_functions": sample["n_functions"] <= MAX_FUNCTIONS,
    }
    flags = sample[["name", "tramo", "weight"]].copy()
    for condition in CONDITION_LABELS:
        flags[condition] = rules[condition]
    return flags


def conditions_by_stratum(flags):
    rows = []
    for condition, label in CONDITION_LABELS.items():
        for stratum, packages in flags.groupby("tramo"):
            count = int(packages[condition].sum())
            rows.append({"condition": condition, "label": label, "tramo": stratum, "count": count,
                         "n": len(packages), "pct": 100 * count / len(packages)})
    return pd.DataFrame(rows)


def conditions_total(flags):
    total_weight = flags["weight"].sum()
    rows = []
    for condition, label in CONDITION_LABELS.items():
        weight = flags.loc[flags[condition], "weight"].sum()
        rows.append({"condition": condition, "label": label, "count": int(flags[condition].sum()),
                     "n": len(flags), "estimated_packages": int(round(weight)), "pct": 100 * weight / total_weight})
    return pd.DataFrame(rows)


# Statistics and conditions of one sample, saved in output_dir
def characterize(sample_name, input_dir, output_dir, started):
    sample, allocation, sample_sizes, excluded = load_sample(input_dir)
    flags = condition_flags(sample)
    outputs = {
        "metrics_total.csv": metrics_total(sample),
        "conditions_total.csv": conditions_total(flags),
        "package_flags.csv": flags,
    }
    # By stratum only when the sample has strata
    if len(sample_sizes) > 1:
        outputs["metrics_by_stratum.csv"] = metrics_by_stratum(sample)
        outputs["conditions_by_stratum.csv"] = conditions_by_stratum(flags)
    output_dir.mkdir(parents=True, exist_ok=True)
    for file_name, table in outputs.items():
        table.to_csv(str(output_dir / file_name), index=False, encoding="utf-8")

    strata = [{"tramo": int(stratum), "population": int(allocation.loc[stratum, "N_h"]),
               "sample": int(size), "weight": float(allocation.loc[stratum, "N_h"] / size)}
              for stratum, size in sample_sizes.items()]
    metadata = {
        "executed_at": started,
        "sample": sample_name,
        "inputs": [(input_dir / name).relative_to(BASE).as_posix()
                   for name in ("package_metrics.csv", "allocation.csv")],
        "packages": int(len(sample)),
        "excluded_without_metrics": excluded,
        "population": int(allocation["N_h"].sum()),
        "strata": strata,
        "outputs": sorted(outputs),
        "metrics": METRICS,
        "conditions": CONDITION_LABELS,
        "thresholds": {"max_lines": MAX_LINES, "max_functions": MAX_FUNCTIONS},
        "stratum_statistics": "unweighted; quartiles and p90 with linear interpolation; sd with n - 1",
        "total_statistics": "weighted by N_h / n_h; quantiles from the weighted empirical distribution; "
                            "sd = weighted population sd",
    }
    with open(str(output_dir / "run_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    return len(sample), excluded


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for input_dir in SAMPLES.values():
        for path in (input_dir / "package_metrics.csv", input_dir / "allocation.csv"):
            if not path.exists():
                raise SystemExit(f"{path} not found. Run the extraction and jtmetrics/sample_metrics.py first.")
    for sample_name, input_dir in SAMPLES.items():
        packages, excluded = characterize(sample_name, input_dir, OUTPUT_DIRS[sample_name], started)
        print(f"Sample {sample_name}: {packages} packages ({excluded} without metrics). "
              f"Results in {OUTPUT_DIRS[sample_name]}", flush=True)


if __name__ == "__main__":
    main()
