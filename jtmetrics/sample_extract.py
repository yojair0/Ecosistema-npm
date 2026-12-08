import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
# Import config.py from the root
sys.path.insert(0, str(BASE))
from config import USER_AGENT  # noqa: E402

DATA_DIR = BASE / "data"
INPUT = DATA_DIR / "fanin_population" / "fanin_population.parquet"
STRATA_META = DATA_DIR / "strata_definition" / "run_metadata.json"
STRATA_CONFIG = "6 tramos, con pico"
RUNNER = HERE / "jtmetrics_runner.mjs"
OUTPUT_DIR = DATA_DIR / "sample_jtmetrics"
# Strata and sampling use the external Fan-In; fan_in (every dependent) is kept for reference
FAN_IN = "fan_in_external"

K = 2
P = 0.5
E = 0.05
COVERAGE_MIN = 0.25
MIN_FILES_MEASURED = 1
SEED = 2028
WORKERS = 4
BATCH_MARGIN = 1.15
DOWNLOAD_TIMEOUT_S = 120
DOWNLOAD_TRIES = 2
JTMETRICS_TIMEOUT_S = 600
LOG_EVERY = 100
NODE_MAX_MB = 8192
RETRY_STATUSES = ("jtmetrics_error", "timeout", "download_error")

SUPPORTED_CODE = (".js", ".cjs", ".ts")
UNSUPPORTED_CODE = (".mjs", ".mts", ".cts", ".jsx", ".tsx")
# Type declarations: counted, then deleted so JTMetrics does not read them
DTS_SUFFIXES = (".d.ts", ".d.cts", ".d.mts")
MIN_SUFFIXES = (".min.js",)
# Files JTMetrics does not read
IGNORED_SUFFIXES = (".min.js",)
VENDOR_DIR = "node_modules"

COLS = ["name", "scope", "scope_size", "fan_in", FAN_IN, "tarball"]
FIELDS = [
    "tramo", "order", "name", "fan_in", FAN_IN, "familia", "status", "valid",
    "coverage", "lines_supported", "lines_unsupported",
    "lines_dts", "lines_min_js",
    "files_in_tarball", "files_skipped", "code_files_supported", "code_files_unsupported",
    "dts_files", "min_js_files", "node_modules_files",
    "t_download_s", "t_extract_s", "t_jtmetrics_s", "t_total_s",
    "tarball_bytes", "raw_file",
    "n_files", "lines_non_empty", "n_functions", "n_classes",
    "internal_edges", "coupled_files", "mean_instability",
    "parse_errors", "file_errors", "traverse_errors", "metric_errors",
    "error",
]


# Strata cuts from 09
def load_edges():
    with open(str(STRATA_META), encoding="utf-8") as f:
        return json.load(f)["edges"][STRATA_CONFIG]


# Finite population sample size per stratum
def stratum_size(population_size):
    if population_size <= 1:
        return int(population_size)
    q = 1 - P
    return math.ceil(K ** 2 * P * q * population_size / ((population_size - 1) * E ** 2 + K ** 2 * P * q))


# Resulting error for sample_size packages in a stratum of population_size
def stratum_error(sample_size, population_size):
    if sample_size == 0 or population_size <= 1:
        return float("nan")
    return K * math.sqrt(P * (1 - P) / sample_size * (population_size - sample_size) / (population_size - 1))


# Population, target and error per stratum
def allocation_table(population):
    sizes = population["tramo"].value_counts().sort_index()
    allocation = pd.DataFrame({"tramo": sizes.index.astype(int), "N_h": sizes.values.astype(int)})
    allocation["n_h"] = allocation["N_h"].apply(stratum_size)
    allocation["e_h"] = [stratum_error(n, size) for n, size in zip(allocation["n_h"], allocation["N_h"])]
    return allocation


# Random order per stratum, one per scope
def candidate_lists(population, seed):
    rng = np.random.default_rng(seed)
    lists = {}
    for stratum in sorted(population["tramo"].unique()):
        candidates = population[population["tramo"] == stratum]
        candidates = candidates.iloc[rng.permutation(len(candidates))]
        scope = candidates["scope"].fillna("").astype(str)
        candidates = candidates[~((scope != "") & scope.duplicated()).values]
        candidates = candidates.reset_index(drop=True)
        candidates["familia"] = (candidates["scope_size"] >= 2).astype(int)
        candidates["order"] = np.arange(1, len(candidates) + 1)
        lists[int(stratum)] = candidates
    return lists


# Download tarball
def download(url, destination):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(DOWNLOAD_TRIES):
        try:
            with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_S) as response, \
                    open(str(destination), "wb") as f:
                shutil.copyfileobj(response, f)
            return
        except Exception:
            if attempt == DOWNLOAD_TRIES - 1:
                raise
            time.sleep(3)


# Extract regular files only, skip unsafe paths
def safe_extract(tarball_path, destination):
    written = skipped = 0
    destination = destination.resolve()
    with tarfile.open(str(tarball_path), "r:*") as tar:
        for member in tar:
            if not member.isfile():
                continue
            parts = [p for p in member.name.replace("\\", "/").split("/") if p not in ("", ".")]
            if not parts or ".." in parts:
                skipped += 1
                continue
            target = destination.joinpath(*parts)
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                with open(str(target), "wb") as f:
                    shutil.copyfileobj(tar.extractfile(member), f)
                written += 1
            except (OSError, tarfile.TarError):
                skipped += 1
    return written, skipped


def count_lines(path):
    try:
        with open(path, "rb") as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


# Files and non-empty lines by type (.d.ts and .min.js out of coverage), paths for JTMetrics to skip and
# .d.ts paths to delete
def classify(root):
    counts = dict.fromkeys(["supported", "unsupported", "dts", "min_js", "node_modules",
                            "l_supported", "l_unsupported", "l_dts", "l_min_js"], 0)
    ignored, declarations = [], []
    for dirpath, _, filenames in os.walk(str(root)):
        in_vendor = VENDOR_DIR in Path(dirpath).parts
        for filename in filenames:
            lower_name = filename.lower()
            path = os.path.join(dirpath, filename)
            if lower_name.endswith(IGNORED_SUFFIXES):
                ignored.append(path)
            if lower_name.endswith(DTS_SUFFIXES):
                counts["dts"] += 1
                counts["l_dts"] += count_lines(path)
                declarations.append(path)
            elif lower_name.endswith(MIN_SUFFIXES):
                counts["min_js"] += 1
                counts["supported"] += 1
                counts["l_min_js"] += count_lines(path)
            elif lower_name.endswith(SUPPORTED_CODE):
                counts["supported"] += 1
                counts["l_supported"] += count_lines(path)
                if in_vendor:
                    counts["node_modules"] += 1
            elif lower_name.endswith(UNSUPPORTED_CODE):
                counts["unsupported"] += 1
                counts["l_unsupported"] += count_lines(path)
    return counts, ignored, declarations


def raw_name(name):
    safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)
    return f"{safe[:80]}_{hashlib.md5(name.encode()).hexdigest()[:8]}.json.gz"


# Download, extract, check coverage and measure one package; files are saved in output_dir
def process(row, output_dir):
    record = {field: "" for field in FIELDS}
    record.update(tramo=int(row.tramo), order=int(row.order), name=row.name, fan_in=int(row.fan_in),
                  fan_in_external=int(row.fan_in_external), familia=int(row.familia), valid=0)
    work_dir = output_dir / "tmp" / f"t{row.tramo}_{row.order}"
    started = time.perf_counter()
    try:
        shutil.rmtree(str(work_dir), ignore_errors=True)
        work_dir.mkdir(parents=True)
        tarball_path, code_dir = work_dir / "pkg.tgz", work_dir / "code"
        if not isinstance(row.tarball, str) or not row.tarball:
            record["status"] = "no_tarball_url"
            return record
        try:
            download(row.tarball, tarball_path)
        except Exception as e:
            record.update(status="download_error", error=str(e)[:200])
            return record
        downloaded = time.perf_counter()
        record["t_download_s"] = round(downloaded - started, 3)
        record["tarball_bytes"] = tarball_path.stat().st_size
        try:
            record["files_in_tarball"], record["files_skipped"] = safe_extract(tarball_path, code_dir)
        except Exception as e:
            record.update(status="extract_error", error=str(e)[:200])
            return record
        extracted = time.perf_counter()
        record["t_extract_s"] = round(extracted - downloaded, 3)
        code_dir = code_dir.resolve()
        counts, ignored, declarations = classify(code_dir)
        for path in declarations:
            os.remove(path)
        record.update(code_files_supported=counts["supported"], code_files_unsupported=counts["unsupported"],
                      dts_files=counts["dts"], min_js_files=counts["min_js"],
                      node_modules_files=counts["node_modules"],
                      lines_supported=counts["l_supported"], lines_unsupported=counts["l_unsupported"],
                      lines_dts=counts["l_dts"], lines_min_js=counts["l_min_js"])
        total_lines = counts["l_supported"] + counts["l_unsupported"]
        if total_lines == 0:
            record["status"] = "no_code"
            return record
        coverage = counts["l_supported"] / total_lines
        record["coverage"] = round(coverage, 4)
        if coverage < COVERAGE_MIN:
            record["status"] = "low_coverage"
            return record
        # JTMetrics skips the exact paths listed in this file
        ignore_arg = "-"
        if ignored:
            ignore_file = work_dir / "metricsignore.txt"
            ignore_file.write_text("\n".join(ignored) + "\n", encoding="utf-8")
            ignore_arg = str(ignore_file)
        raw_file = raw_name(row.name)
        # Run JTMetrics through Node
        command = ["node", f"--max-old-space-size={NODE_MAX_MB}", str(RUNNER),
                   str(code_dir), ignore_arg, str(output_dir / "raw" / raw_file)]
        try:
            result = subprocess.run(command, cwd=str(HERE), capture_output=True, text=True,
                                    timeout=JTMETRICS_TIMEOUT_S, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            record.update(status="timeout", t_jtmetrics_s=JTMETRICS_TIMEOUT_S)
            return record
        record["t_jtmetrics_s"] = round(time.perf_counter() - extracted, 3)
        if result.returncode != 0:
            record.update(status="jtmetrics_error", error=(result.stderr or result.stdout).strip()[-200:])
            return record
        summary = json.loads(result.stdout.strip().splitlines()[-1])
        record.update(summary)
        record["raw_file"] = raw_file
        # JTMetrics finishes without measuring any file when it cannot parse them
        if summary["n_files"] < MIN_FILES_MEASURED:
            record["status"] = "no_files_measured"
            return record
        record["status"] = "ok"
        record["valid"] = 1
        return record
    except Exception as e:
        record.update(status="script_error", error=str(e)[:200])
        return record
    finally:
        record["t_total_s"] = round(time.perf_counter() - started, 3)
        shutil.rmtree(str(work_dir), ignore_errors=True)


# Keep names such as "nan" or "null" as text, not as missing values
def load_attempts(path):
    if not path.exists():
        return pd.DataFrame(columns=FIELDS)
    return pd.read_csv(str(path), keep_default_na=False, na_values=[""])


# Measure candidates in order until a stratum reaches its target
def run_stratum(stratum, candidates, target, done, measure):
    tried = done[done["tramo"] == stratum]
    tried_names = set(tried["name"])
    valid = int(tried["valid"].sum())
    position = 0
    measured = 0
    started = time.perf_counter()
    # Fill gaps first: untried candidates before the last order tried
    max_order = int(tried["order"].max()) if len(tried) else 0
    gaps = candidates[(candidates["order"] <= max_order) & (~candidates["name"].isin(tried_names))]
    if len(gaps):
        print(f"  stratum {stratum}: retrying {len(gaps)} packages", flush=True)
        for record in measure(gaps.itertuples(index=False)):
            tried_names.add(record["name"])
            valid += record["valid"]
            measured += 1
            print(f"    {record['name']}: {record['status']}", flush=True)
    while valid < target:
        rate = valid / len(tried_names) if len(tried_names) >= 30 else 0.9
        batch_size = max(WORKERS, math.ceil((target - valid) / max(rate, 0.05) * BATCH_MARGIN))
        batch = []
        while position < len(candidates) and len(batch) < batch_size:
            row = candidates.iloc[position]
            position += 1
            if row["name"] not in tried_names:
                batch.append(row)
        if not batch:
            print(f"  stratum {stratum}: candidate list exhausted with {valid} valid", flush=True)
            break
        print(f"  stratum {stratum}: measuring {len(batch)} packages ({valid} of {target} valid so far)", flush=True)
        for record in measure(pd.DataFrame(batch).itertuples(index=False)):
            tried_names.add(record["name"])
            valid += record["valid"]
            measured += 1
            # Progress every LOG_EVERY packages
            if measured % LOG_EVERY == 0:
                elapsed = time.perf_counter() - started
                print(f"  stratum {stratum}: {len(tried_names)} tried, {valid} valid, "
                      f"{measured / elapsed * 3600:,.0f} packages/h", flush=True)
    print(f"  stratum {stratum}: {valid} valid of {len(tried_names)} tried", flush=True)


# Final sample: first n_h valid packages by candidate order
def mark_sample(attempts, targets):
    attempts = attempts.sort_values(["tramo", "order"]).copy()
    attempts["valid_rank"] = attempts.groupby("tramo")["valid"].cumsum().where(attempts["valid"] == 1)
    attempts["in_sample"] = ((attempts["valid"] == 1)
                             & (attempts["valid_rank"] <= attempts["tramo"].map(targets))).astype(int)
    return attempts


# Check Node and jtmetrics
def check_node():
    try:
        result = subprocess.run(["node", "-e", "import('jtmetrics').then(()=>console.log('ok'))"],
                                cwd=str(HERE), capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise SystemExit("Node.js not found. Install Node >= 18.")
    if "ok" not in result.stdout:
        raise SystemExit("jtmetrics not installed. Run `npm ci --ignore-scripts` "
                         "inside jtmetrics/.\n" + result.stderr)


# Draw, measure each stratum until its target and save the sample files in output_dir
def extract(population, output_dir, seed, run_info):
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    lists = candidate_lists(population, seed)
    tmp_dir = output_dir / "tmp"
    for folder in (output_dir, tmp_dir, output_dir / "raw"):
        folder.mkdir(parents=True, exist_ok=True)

    allocation = allocation_table(population)
    allocation.to_csv(str(output_dir / "allocation.csv"), index=False, encoding="utf-8")
    targets = {int(t): int(n) for t, n in zip(allocation["tramo"], allocation["n_h"])}
    print("Targets per stratum: " + ", ".join(f"{t}: {n}" for t, n in targets.items()), flush=True)

    attempts_path = output_dir / "attempts.csv"
    done = load_attempts(attempts_path)
    # Drop failed attempts so they are measured again
    retry = done["status"].isin(RETRY_STATUSES)
    if retry.any():
        done = done[~retry]
        done.to_csv(str(attempts_path), index=False, encoding="utf-8")
        print(f"Retrying {int(retry.sum())} packages with status {', '.join(RETRY_STATUSES)}", flush=True)
    new_file = not attempts_path.exists()
    wall_start = time.perf_counter()
    with open(str(attempts_path), "a", newline="", encoding="utf-8") as handle, \
            ThreadPoolExecutor(max_workers=WORKERS) as pool:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        if new_file:
            writer.writeheader()

        # Measure rows in parallel and append each result to attempts.csv
        def measure(rows):
            for record in pool.map(partial(process, output_dir=output_dir), rows):
                writer.writerow(record)
                handle.flush()
                yield record

        for stratum, candidates in lists.items():
            print(f"Stratum {stratum}: {len(candidates):,} candidates", flush=True)
            run_stratum(stratum, candidates, targets[stratum], done, measure)
    wall_seconds = time.perf_counter() - wall_start
    shutil.rmtree(str(tmp_dir), ignore_errors=True)

    attempts = mark_sample(load_attempts(attempts_path), targets)
    attempts.to_csv(str(output_dir / "attempts_marked.csv"), index=False, encoding="utf-8")
    attempts[attempts["in_sample"] == 1].drop(columns=["valid_rank"]).to_csv(
        str(output_dir / "sample.csv"), index=False, encoding="utf-8")
    metadata = {"executed_at": started, **run_info,
                "allocation": "finite population formula per stratum",
                "K": K, "p": P, "e": E, "targets": {str(t): n for t, n in targets.items()},
                "coverage_min": COVERAGE_MIN, "min_files_measured": MIN_FILES_MEASURED,
                "ignored_suffixes": list(IGNORED_SUFFIXES),
                "deleted_before_jtmetrics": list(DTS_SUFFIXES),
                "seed": seed, "workers": WORKERS, "jtmetrics_version": "1.1.0",
                "node_max_old_space_mb": NODE_MAX_MB, "wall_seconds": wall_seconds,
                "attempts": int(len(attempts)), "in_sample": int(attempts["in_sample"].sum())}
    with open(str(output_dir / "run_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"Done in {wall_seconds / 60:.1f} min. Results in {output_dir}", flush=True)


# Packages with Fan-In > 0 and their stratum
def load_population(edges):
    population = pd.read_parquet(str(INPUT), columns=COLS)
    population["tramo"] = np.searchsorted(np.array(edges), population[FAN_IN].values, side="right")
    return population


def main():
    check_node()
    edges = load_edges()
    print(f"Strata ({STRATA_CONFIG}): {edges}", flush=True)
    population = load_population(edges)
    run_info = {"input": INPUT.relative_to(BASE).as_posix(), "population": f"{FAN_IN} > 0",
                "strata_config": STRATA_CONFIG, "edges": edges, "sampling_limits": "max 1 per scope per stratum"}
    extract(population, OUTPUT_DIR, SEED, run_info)


if __name__ == "__main__":
    main()
