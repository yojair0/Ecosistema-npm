import csv
import gzip
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import pandas as pd
from sample_extract import (BASE, HERE, JTMETRICS_TIMEOUT_S, LOG_EVERY, NODE_MAX_MB, RUNNER, WORKERS, check_node,
                            classify, download, safe_extract)
from sample_extract import INPUT as POSITIVE_INPUT, OUTPUT_DIR as POSITIVE_DIR
from sample_extract_zero import INPUT as ZERO_INPUT, OUTPUT_DIR as ZERO_DIR
from sample_metrics import TRAVERSE_ERROR, failed_files, load_raw, measured_files, obj

METRICS_DIR = HERE / "function_metrics"
YEAR_DIR = BASE / "age_comparison" / "data" / "sample_jtmetrics_zero_year"
# Sample folder and population file, to download the same version that was measured
SAMPLES = {"positive": (POSITIVE_DIR, POSITIVE_INPUT), "zero": (ZERO_DIR, ZERO_INPUT),
           "zero_by_year": (YEAR_DIR, ZERO_INPUT)}
COUPLING = "function-coupling"
REPLACED = (COUPLING, "function-dependency-summary")
SUMMARY = REPLACED[1]
LOG_NAME = "function_coupling.csv"
LOG_COLUMNS = ["name", "raw_file", "status", "files", "failed_files_before", "failed_files_after",
               "fan_in_calls_before", "fan_in_calls_after", "fan_out_changed_files", "t_s", "error"]
CHECKS = ("the measured files must be the same; in files where function-coupling did not fail before, the calls made "
          "by each function must not change; the total calls received can only grow")


def tarball_urls(population_path, names):
    if not names:
        return {}
    population = pd.read_parquet(str(population_path), columns=["name", "tarball"],
                                 filters=[("name", "in", sorted(names))])
    return dict(zip(population["name"], population["tarball"]))


# Download the measured version and run only the function metrics, with the extraction rules of sample_extract.py
def run_function_metrics(tarball, work_dir):
    tarball_path, code_dir, raw_path = work_dir / "pkg.tgz", work_dir / "code", work_dir / "raw.json.gz"
    try:
        download(tarball, tarball_path)
    except Exception as e:
        return {"status": "download_error", "error": str(e)[:200]}
    try:
        safe_extract(tarball_path, code_dir)
    except Exception as e:
        return {"status": "extract_error", "error": str(e)[:200]}
    code_dir = code_dir.resolve()
    _, ignored, declarations = classify(code_dir)
    for path in declarations:
        os.remove(path)
    ignore_arg = "-"
    if ignored:
        ignore_file = work_dir / "metricsignore.txt"
        ignore_file.write_text("\n".join(ignored) + "\n", encoding="utf-8")
        ignore_arg = str(ignore_file)
    command = ["node", f"--max-old-space-size={NODE_MAX_MB}", str(RUNNER), str(code_dir), ignore_arg, str(raw_path),
               str(METRICS_DIR)]
    try:
        result = subprocess.run(command, cwd=str(HERE), capture_output=True, text=True, timeout=JTMETRICS_TIMEOUT_S,
                                encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    if result.returncode != 0:
        return {"status": "jtmetrics_error", "error": (result.stderr or result.stdout).strip()[-200:]}
    return {"status": "measured", "raw": load_raw(raw_path)}


def replaced_error(error):
    match = TRAVERSE_ERROR.match(str(error))
    return bool(match) and match.group("metric") in REPLACED


def fan_in_calls(summary):
    return sum(function.get("fanInCalls", 0) or 0 for functions in summary.values()
               for function in obj(functions).values())


# Calls made by each function of a file
def fan_out(summary, file):
    return {name: (function.get("fanOutCalls"), function.get("fanOutFunctions"))
            for name, function in obj(summary.get(file)).items()}


def write_raw(path, raw):
    temporary = path.with_name(path.name + ".tmp")
    with gzip.open(str(temporary), "wt", encoding="utf-8") as f:
        json.dump(raw, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(str(temporary), str(path))


# Checks the new measurement against the raw file and, if it passes, replaces the function calls in it
def update_raw(raw_path, new):
    old = load_raw(raw_path)
    files = measured_files(old)
    old_errors, new_errors = obj(old.get("errors")), obj(new.get("errors"))
    failed_before = failed_files(old_errors, COUPLING)
    old_summary, new_summary = obj(old.get(SUMMARY)), obj(new.get(SUMMARY))
    record = {"files": len(files), "failed_files_before": len(failed_before),
              "failed_files_after": len(failed_files(new_errors, COUPLING)),
              "fan_in_calls_before": fan_in_calls(old_summary), "fan_in_calls_after": fan_in_calls(new_summary),
              "fan_out_changed_files": sum(fan_out(old_summary, f) != fan_out(new_summary, f)
                                           for f in files if f not in failed_before)}
    if sorted(measured_files(new)) != sorted(files):
        return {**record, "status": "files_differ"}
    if record["fan_out_changed_files"] or record["fan_in_calls_after"] < record["fan_in_calls_before"]:
        return {**record, "status": "check_failed"}
    for metric in REPLACED:
        old[metric] = new[metric]
    old_errors["traverse"] = ([e for e in old_errors.get("traverse") or [] if not replaced_error(e)]
                              + [e for e in new_errors.get("traverse") or [] if replaced_error(e)])
    old["errors"] = old_errors
    write_raw(raw_path, old)
    return {**record, "status": "ok"}


def update_package(package, sample_dir, tarballs):
    started = time.perf_counter()
    work_dir = sample_dir / "tmp" / f"f{package.tramo}_{package.order}"
    tarball = tarballs.get(package.name)
    try:
        if not isinstance(tarball, str) or not tarball:
            result = {"status": "no_tarball_url"}
        else:
            shutil.rmtree(str(work_dir), ignore_errors=True)
            work_dir.mkdir(parents=True)
            result = run_function_metrics(tarball, work_dir)
            if result["status"] == "measured":
                result = update_raw(sample_dir / "raw" / package.raw_file, result["raw"])
    except Exception as e:
        result = {"status": "script_error", "error": str(e)[:200]}
    finally:
        shutil.rmtree(str(work_dir), ignore_errors=True)
    return {"name": package.name, "raw_file": package.raw_file, **result,
            "t_s": round(time.perf_counter() - started, 1)}


# Keep names such as "nan" as text
def read_csv(path):
    return pd.read_csv(str(path), keep_default_na=False, na_values=[""])


def write_run_summary(sample_dir, packages, started):
    log = read_csv(sample_dir / LOG_NAME).drop_duplicates("name", keep="last")
    log = log[log["name"].isin(packages)]
    updated = log[log["status"] == "ok"]
    summary = {"executed_at": started, "metrics_dir": METRICS_DIR.relative_to(BASE).as_posix(),
               "replaced_in_raw": list(REPLACED), "checks": CHECKS, "packages": len(packages),
               "statuses": {status: int(n) for status, n in log["status"].value_counts().items()},
               **{column: int(updated[column].sum()) for column in LOG_COLUMNS[3:9]},
               "not_updated": sorted(set(packages) - set(updated["name"]))}
    with open(str(sample_dir / "function_coupling_run.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def update_sample(sample_dir, population_path, started):
    sample = read_csv(sample_dir / "sample.csv")
    log_path = sample_dir / LOG_NAME
    done = set(read_csv(log_path).query("status == 'ok'")["name"]) if log_path.exists() else set()
    pending = sample[~sample["name"].isin(done)]
    print(f"Sample {sample_dir.name}: {len(sample)} packages, {len(pending)} to update", flush=True)
    tarballs = tarball_urls(population_path, set(pending["name"]))
    counts = {}
    new_log = not log_path.exists()
    with open(str(log_path), "a", newline="", encoding="utf-8") as log, \
            ThreadPoolExecutor(max_workers=WORKERS) as pool:
        writer = csv.DictWriter(log, fieldnames=LOG_COLUMNS, extrasaction="ignore")
        if new_log:
            writer.writeheader()
        update = partial(update_package, sample_dir=sample_dir, tarballs=tarballs)
        for i, record in enumerate(pool.map(update, pending.itertuples(index=False)), 1):
            writer.writerow(record)
            log.flush()
            counts[record["status"]] = counts.get(record["status"], 0) + 1
            if i % LOG_EVERY == 0 or i == len(pending):
                print(f"  {i}/{len(pending)} ({', '.join(f'{k}: {v}' for k, v in sorted(counts.items()))})",
                      flush=True)
    shutil.rmtree(str(sample_dir / "tmp"), ignore_errors=True)
    summary = write_run_summary(sample_dir, set(sample["name"]), started)
    print(f"  statuses: {summary['statuses']}; files where function-coupling failed: "
          f"{summary['failed_files_before']:,} before, {summary['failed_files_after']:,} after; calls received: "
          f"{summary['fan_in_calls_before']:,} before, {summary['fan_in_calls_after']:,} after", flush=True)
    if summary["not_updated"]:
        print(f"  not updated: {', '.join(summary['not_updated'])}", flush=True)


def main():
    for sample_dir, _ in SAMPLES.values():
        if not (sample_dir / "sample.csv").exists():
            raise SystemExit(f"{sample_dir / 'sample.csv'} not found. Run the extraction of this sample first.")
    check_node()
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for sample_dir, population_path in SAMPLES.values():
        update_sample(sample_dir, population_path, started)
    print("Done. Run sample_metrics.py, sample_internal_fan_in.py and sample_analysis.py again, and for the sample by "
          "year age_comparison/sample_age_metrics.py and age_comparison/sample_age_analysis.py.", flush=True)


if __name__ == "__main__":
    main()
