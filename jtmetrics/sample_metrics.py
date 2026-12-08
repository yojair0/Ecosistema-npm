import gzip
import json
import re
import time
import numpy as np
import pandas as pd
from sample_extract import OUTPUT_DIR as POSITIVE_DIR
from sample_extract_zero import OUTPUT_DIR as ZERO_DIR

# Extraction folder of each sample
SAMPLES = {
    "positive": POSITIVE_DIR,
    "zero": ZERO_DIR,
}
CONTEXT = ["name", "tramo", "fan_in", "fan_in_external", "familia", "coverage", "dts_files", "min_js_files",
           "raw_file"]
GROUPS = {
    "Size": ["n_files", "loc", "loc_file_mean", "n_functions"],
    "Functions": ["func_length_median", "params_mean"],
    "Coupling between files": ["edges_per_file", "coupled_files_pct", "instability_mean", "centrality_median"],
    "Calls between functions and classes (limited coverage)": ["func_fan_in_mean", "class_fan_in_mean"],
}
METRICS = [metric for metrics in GROUPS.values() for metric in metrics]
# Used only to flag conditions
CONDITION_INPUTS = ["n_classes", "cyclic_files_pct"]
QUALITY = ["func_coverage_pct", "class_coverage_pct", "parse_errors", "traverse_errors"]
COLUMNS = CONTEXT + METRICS + CONDITION_INPUTS + QUALITY + ["error"]
TRAVERSE_ERROR = re.compile(r"Error traversing AST on metric (?P<metric>[\w-]+) -> (?P<file>.+?): \w*Error")
# Raw keys per entity: entries per file, calls summary and the coupling metric that can fail
ENTITY_KEYS = {
    "function": ("functions-per-file", "function-dependency-summary", "function-coupling"),
    "class": ("classes-per-file", "class-dependency-summary", "class-coupling"),
}


def obj(x):
    return x if isinstance(x, dict) else {}


def nan_mean(values):
    return float(np.mean(values)) if len(values) else np.nan


def nan_median(values):
    return float(np.median(values)) if len(values) else np.nan


def measured_files(raw):
    return [f for f in raw.get("files") or [] if isinstance(f, str)]


# Number of entries per file
def count_entries(per_file, files):
    total = 0
    for file in files:
        entries = per_file.get(file)
        if isinstance(entries, (list, dict)):
            total += len(entries)
    return total


# Internal import graph among analysed files
def import_graph(coupling, files):
    file_set = set(files)
    out = {f: set() for f in files}
    for f in files:
        for target in obj(coupling.get(f)).get("fanOut", []) or []:
            if target in file_set and target != f:
                out[f].add(target)
    inn = {f: set() for f in files}
    for f, targets in out.items():
        for target in targets:
            inn[target].add(f)
    return out, inn


# Files inside import cycles (strongly connected components of size > 1), iterative Tarjan
def cyclic_files(out):
    index, low, on_stack, stack = {}, {}, set(), []
    counter = result = 0
    for root in out:
        if root in index:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(out[root]))]
        while work:
            node, neighbours = work[-1]
            neighbour = next(neighbours, None)
            if neighbour is not None:
                if neighbour not in index:
                    index[neighbour] = low[neighbour] = counter
                    counter += 1
                    stack.append(neighbour)
                    on_stack.add(neighbour)
                    work.append((neighbour, iter(out[neighbour])))
                elif neighbour in on_stack:
                    low[node] = min(low[node], index[neighbour])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                size = 0
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    size += 1
                    if member == node:
                        break
                if size > 1:
                    result += size
    return result


# Files where JTMetrics stopped traversing for a metric, with paths written as in the files list
def failed_files(errors, metric):
    failed = set()
    for error in errors.get("traverse") or []:
        match = TRAVERSE_ERROR.match(str(error))
        if match and match.group("metric") == metric:
            failed.add(match.group("file").replace("\\", "/"))
    return failed


# Mean calls received per function or class, only in files where the coupling metric did not fail,
# and share of the functions or classes in those files
def covered_fan_in(raw, files, errors, entity):
    per_file_key, summary_key, coupling_metric = ENTITY_KEYS[entity]
    failed = failed_files(errors, coupling_metric)
    covered_files = [f for f in files if f not in failed]
    per_file = obj(raw.get(per_file_key))
    total = count_entries(per_file, files)
    coverage = 100 * count_entries(per_file, covered_files) / total if total else np.nan
    summary = obj(raw.get(summary_key))
    calls = [x.get("fanInCalls", 0) or 0 for f in covered_files for x in obj(summary.get(f)).values()
             if isinstance(x, dict)]
    return nan_mean(calls), coverage


# Package metrics from one raw file
def package_row(raw):
    files = measured_files(raw)
    n_files = len(files)
    errors = obj(raw.get("errors"))
    row = {"n_files": n_files}

    lines = obj(raw.get("lines-per-file"))
    loc = [obj(lines.get(f)).get("nonEmpty", 0) or 0 for f in files]
    row["loc"] = float(sum(loc))
    row["loc_file_mean"] = nan_mean(loc)
    row["n_functions"] = count_entries(obj(raw.get("functions-per-file")), files)
    row["n_classes"] = count_entries(obj(raw.get("classes-per-file")), files)

    function_length = obj(raw.get("function-length"))
    lengths = [x.get("lines", 0) or 0 for f in files for x in obj(function_length.get(f)).values()
               if isinstance(x, dict)]
    row["func_length_median"] = nan_median(lengths)
    parameter_count = obj(raw.get("parameter-count"))
    params = [x.get("params", 0) or 0 for f in files for x in obj(parameter_count.get(f)).values()
              if isinstance(x, dict)]
    row["params_mean"] = nan_mean(params)

    out, inn = import_graph(obj(raw.get("file-coupling")), files)
    edges = sum(len(targets) for targets in out.values())
    coupled = sum(1 for f in files if out[f] or inn[f])
    row["edges_per_file"] = edges / n_files if n_files else np.nan
    row["coupled_files_pct"] = 100 * coupled / n_files if n_files else np.nan
    row["cyclic_files_pct"] = 100 * cyclic_files(out) / n_files if n_files else np.nan

    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])
    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)

    row["func_fan_in_mean"], row["func_coverage_pct"] = covered_fan_in(raw, files, errors, "function")
    row["class_fan_in_mean"], row["class_coverage_pct"] = covered_fan_in(raw, files, errors, "class")
    row["parse_errors"] = len(errors.get("parse") or [])
    row["traverse_errors"] = len(errors.get("traverse") or [])
    return row


def load_raw(path):
    with gzip.open(str(path), "rt", encoding="utf-8") as f:
        return json.load(f)


# One row per package of a sample folder
def build_table(folder):
    # Keep names such as "nan" as text
    sample = pd.read_csv(str(folder / "sample.csv"), keep_default_na=False, na_values=[""])
    rows, missing = [], 0
    for i, package in enumerate(sample.itertuples(index=False), 1):
        row = {column: getattr(package, column, np.nan) for column in CONTEXT}
        try:
            raw = load_raw(folder / "raw" / package.raw_file)
        except (OSError, EOFError, ValueError) as e:
            missing += 1
            row["error"] = str(e)[:200]
        else:
            row.update(package_row(raw))
        rows.append(row)
        if i % 500 == 0:
            print(f"  {i}/{len(sample)} packages", flush=True)
    return pd.DataFrame(rows).reindex(columns=COLUMNS), missing


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for folder in SAMPLES.values():
        if not (folder / "sample.csv").exists():
            raise SystemExit(f"{folder / 'sample.csv'} not found. Run the extraction of this sample first.")
    for sample_name, folder in SAMPLES.items():
        print(f"Sample {sample_name}: {folder}", flush=True)
        table, missing = build_table(folder)
        table.to_csv(str(folder / "package_metrics.csv"), index=False, encoding="utf-8")
        with open(str(folder / "package_metrics_run.json"), "w", encoding="utf-8") as f:
            json.dump({"executed_at": started, "packages": int(len(table)), "missing_raw": missing,
                       "metrics": METRICS, "condition_inputs": CONDITION_INPUTS, "quality": QUALITY,
                       "function_and_class_calls": "only files without a traverse error in function-coupling "
                                                   "or class-coupling; coverage = share of functions or classes "
                                                   "in those files"},
                      f, indent=2, ensure_ascii=False)
        print(f"  {len(table)} packages, {missing} without readable raw", flush=True)


if __name__ == "__main__":
    main()
