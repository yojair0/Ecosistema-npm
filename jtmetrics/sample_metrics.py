import gzip
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
# Extraction folder of each sample
SAMPLES = {
    "positive": BASE / "data" / "sample_jtmetrics",
    "zero": BASE / "data" / "sample_jtmetrics_zero",
}
CONTEXT = ["name", "tramo", "fan_in", "familia", "coverage", "dts_files", "min_js_files", "raw_file"]

GROUPS = {
    "Volumen": ["n_files", "loc", "loc_file_mean", "loc_file_max", "n_functions", "n_classes",
                "func_length_mean", "func_length_median", "func_length_max", "params_mean"],
    "Acoplamiento entre archivos": ["edges_per_file", "coupled_files_pct", "components",
                                    "cyclic_files_pct", "density"],
    "Inestabilidad": ["instability_mean"],
    "Centralidad": ["centrality_median"],
    "Funciones y clases (secundarias)": ["func_fan_in_mean", "func_fan_out_mean",
                                         "func_dep_score_mean", "func_coupled_pct",
                                         "class_fan_in_mean", "class_fan_out_mean",
                                         "class_dep_score_mean"],
    "Calidad de la medición": ["parse_errors", "traverse_errors"],
}
METRICS = [metric for metrics in GROUPS.values() for metric in metrics]


def obj(x):
    return x if isinstance(x, dict) else {}


def nan_mean(values):
    return float(np.mean(values)) if len(values) else np.nan


def nan_median(values):
    return float(np.median(values)) if len(values) else np.nan


def nan_max(values):
    return float(np.max(values)) if len(values) else np.nan


# Number of entries per file
def count_entries(per_file, files):
    total = 0
    for f in files:
        entries = per_file.get(f)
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


# Sizes of the weakly connected components
def components(out, inn):
    seen, sizes = set(), []
    for start in out:
        if start in seen:
            continue
        stack, size = [start], 0
        seen.add(start)
        while stack:
            node = stack.pop()
            size += 1
            for neighbour in out[node] | inn[node]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    stack.append(neighbour)
        sizes.append(size)
    return sizes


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


# All package metrics from one raw file
def package_row(raw):
    files = [f for f in raw.get("files") or [] if isinstance(f, str)]
    n_files = len(files)
    row = {"n_files": n_files}

    lines = obj(raw.get("lines-per-file"))
    loc = [obj(lines.get(f)).get("nonEmpty", 0) or 0 for f in files]
    row["loc"] = float(sum(loc))
    row["loc_file_mean"] = nan_mean(loc)
    row["loc_file_max"] = nan_max(loc)

    row["n_functions"] = count_entries(obj(raw.get("functions-per-file")), files)
    row["n_classes"] = count_entries(obj(raw.get("classes-per-file")), files)

    function_length = obj(raw.get("function-length"))
    lengths = [x.get("lines", 0) or 0 for f in files for x in obj(function_length.get(f)).values()
               if isinstance(x, dict)]
    row["func_length_mean"] = nan_mean(lengths)
    row["func_length_median"] = nan_median(lengths)
    row["func_length_max"] = nan_max(lengths)
    parameter_count = obj(raw.get("parameter-count"))
    params = [x.get("params", 0) or 0 for f in files for x in obj(parameter_count.get(f)).values()
              if isinstance(x, dict)]
    row["params_mean"] = nan_mean(params)

    out, inn = import_graph(obj(raw.get("file-coupling")), files)
    edges = sum(len(targets) for targets in out.values())
    coupled = sum(1 for f in files if out[f] or inn[f])
    row["edges_per_file"] = edges / n_files if n_files else np.nan
    row["coupled_files_pct"] = 100 * coupled / n_files if n_files else np.nan
    row["components"] = len(components(out, inn)) if n_files else np.nan
    row["cyclic_files_pct"] = 100 * cyclic_files(out) / n_files if n_files else np.nan
    row["density"] = edges / (n_files * (n_files - 1)) if n_files >= 2 else np.nan

    # Instability of the files with at least one import
    instability = obj(raw.get("import-instability"))
    per_file = [obj(instability.get(f)) for f in files]
    row["instability_mean"] = nan_mean([x.get("instability", 0) or 0 for x in per_file
                                        if (x.get("afferent", 0) or 0) + (x.get("efferent", 0) or 0) > 0])

    centrality = obj(raw.get("dependency-centrality"))
    degrees = [obj(centrality.get(f)).get("totalDegreeCentrality", 0) or 0 for f in files]
    row["centrality_median"] = nan_median(degrees)

    function_summary = obj(raw.get("function-dependency-summary"))
    functions = [x for f in files for x in obj(function_summary.get(f)).values() if isinstance(x, dict)]
    scores = [x.get("dependencyScore", 0) or 0 for x in functions]
    row["func_fan_in_mean"] = nan_mean([x.get("fanInCalls", 0) or 0 for x in functions])
    row["func_fan_out_mean"] = nan_mean([x.get("fanOutCalls", 0) or 0 for x in functions])
    row["func_dep_score_mean"] = nan_mean(scores)
    row["func_coupled_pct"] = 100 * sum(1 for s in scores if s > 0) / len(scores) if scores else np.nan
    class_summary = obj(raw.get("class-dependency-summary"))
    classes = [c for f in files for c in obj(class_summary.get(f)).values() if isinstance(c, dict)]
    row["class_fan_in_mean"] = nan_mean([c.get("fanInCalls", 0) or 0 for c in classes])
    row["class_fan_out_mean"] = nan_mean([c.get("fanOutCalls", 0) or 0 for c in classes])
    row["class_dep_score_mean"] = nan_mean([c.get("dependencyScore", 0) or 0 for c in classes])

    errors = obj(raw.get("errors"))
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
    return pd.DataFrame(rows).reindex(columns=CONTEXT + METRICS + ["error"]), missing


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
                       "metrics": METRICS}, f, indent=2, ensure_ascii=False)
        print(f"  {len(table)} packages, {missing} without readable raw", flush=True)


if __name__ == "__main__":
    main()
