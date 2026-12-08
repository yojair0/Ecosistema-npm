import json
import time
import numpy as np
import pandas as pd
from sample_metrics import (ENTITY_KEYS, SAMPLES, count_entries, failed_files, import_graph, load_raw,
                            measured_files, obj)

CONTEXT = ["name", "tramo", "fan_in", "fan_in_external"]
COLUMNS = CONTEXT + ["n_files", "file_fan_in", "n_classes", "classes_covered", "class_fan_in",
                     "n_functions", "functions_covered", "function_fan_in", "error"]
# Summary field with the number of distinct classes or functions that depend on each one
DISTINCT_FAN_IN = {"class": "fanInClasses", "function": "fanInFunctions"}
DEFINITIONS = {
    "file_fan_in": "sum over files of the distinct package files that import each file",
    "class_fan_in": "sum over classes of the distinct classes that depend on each class (fanInClasses), "
                    "only classes in files where class-coupling did not fail",
    "function_fan_in": "sum over functions of the distinct functions that call each function (fanInFunctions), "
                       "only functions in files where function-coupling did not fail",
    "classes_covered / functions_covered": "classes or functions inside files where the coupling metric did not fail",
    "missing value": "the package has classes or functions but none of them is covered",
    "limitation": "JTMetrics stores callers by name, so different classes or functions with the same name count "
                  "once and class_fan_in or function_fan_in can be lower than the real value",
}


# Entities in the package, entities covered and sum of their distinct fan-in
def entity_fan_in(raw, files, errors, entity):
    per_file_key, summary_key, coupling_metric = ENTITY_KEYS[entity]
    failed = failed_files(errors, coupling_metric)
    covered_files = [f for f in files if f not in failed]
    per_file = obj(raw.get(per_file_key))
    total, covered = count_entries(per_file, files), count_entries(per_file, covered_files)
    summary = obj(raw.get(summary_key))
    fan_in = sum(x.get(DISTINCT_FAN_IN[entity], 0) or 0 for f in covered_files
                 for x in obj(summary.get(f)).values() if isinstance(x, dict))
    return total, covered, (fan_in if covered or not total else np.nan)


def package_fan_in(raw):
    files = measured_files(raw)
    errors = obj(raw.get("errors"))
    _, importers = import_graph(obj(raw.get("file-coupling")), files)
    row = {"n_files": len(files), "file_fan_in": sum(len(sources) for sources in importers.values())}
    row["n_classes"], row["classes_covered"], row["class_fan_in"] = entity_fan_in(raw, files, errors, "class")
    row["n_functions"], row["functions_covered"], row["function_fan_in"] = \
        entity_fan_in(raw, files, errors, "function")
    return row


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
            row.update(package_fan_in(raw))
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
        table.to_csv(str(folder / "internal_fan_in.csv"), index=False, encoding="utf-8")
        uncovered = int(table["function_fan_in"].isna().sum() - missing)
        with open(str(folder / "internal_fan_in_run.json"), "w", encoding="utf-8") as f:
            json.dump({"executed_at": started, "packages": int(len(table)), "missing_raw": missing,
                       "packages_without_covered_functions": uncovered, "definitions": DEFINITIONS},
                      f, indent=2, ensure_ascii=False)
        print(f"  {len(table)} packages, {missing} without readable raw, {uncovered} with functions but none "
              "covered", flush=True)


if __name__ == "__main__":
    main()
