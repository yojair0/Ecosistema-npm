import csv
import io
import json
import sys
import tarfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import pyarrow.dataset as ds

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
# Import config.py from the root
sys.path.insert(0, str(BASE))
from config import USER_AGENT  # noqa: E402

DATA_DIR = HERE / "data"
# Sample list (from the JTMetrics extraction), population with the tarball URL (from 07) and folder for the contexts
# of each sample; purpose is labeled only for the packages with Fan-In > 0
SAMPLES = {
    "positive": {"sample": BASE / "data" / "sample_jtmetrics" / "sample.csv",
                 "population": BASE / "data" / "fanin_population" / "fanin_population.parquet",
                 "contexts": DATA_DIR / "contexts"},
}
# Columns carried from the sample list into every output
CONTEXT = ["name", "tramo", "fan_in", "fan_in_external"]
README_MAX_CHARS = 8000
PACKAGE_FIELDS = ["main", "exports", "bin", "browser", "types", "typings", "engines", "os", "cpu"]
INSTALL_SCRIPTS = ["preinstall", "install", "postinstall"]
WORKERS = 4
DOWNLOAD_TIMEOUT_S = 120
DOWNLOAD_TRIES = 2
LOG_EVERY = 100
RETRY_STATUSES = ("download_error",)
# Statuses with a package.json, so the LLM can read them
CONTEXT_STATUSES = ("ok", "no_readme")
STATUS_FIELDS = CONTEXT + ["status", "version", "readme_file", "readme_chars", "readme_truncated", "error"]


def obj(x):
    return x if isinstance(x, dict) else {}


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(DOWNLOAD_TRIES):
        try:
            with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_S) as response:
                return response.read()
        except Exception:
            if attempt == DOWNLOAD_TRIES - 1:
                raise
            time.sleep(3)


def path_parts(member):
    return [part for part in member.name.replace("\\", "/").split("/") if part not in ("", ".")]


def read_text(tar, member):
    return tar.extractfile(member).read().decode("utf-8", errors="replace")


# Markdown READMEs first, then the shortest name
def readme_rank(member):
    name = path_parts(member)[-1].lower()
    return (0 if name.endswith((".md", ".markdown")) else 1, len(name))


# package.json and README of the package root, read from the tarball in memory
def read_tarball(data):
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tar:
        files = [member for member in tar.getmembers() if member.isfile() and path_parts(member)]
        manifests = [member for member in files if path_parts(member)[-1] == "package.json"]
        if not manifests:
            return None, None, ""
        manifest = min(manifests, key=lambda member: len(path_parts(member)))
        root = path_parts(manifest)[:-1]
        readmes = sorted((member for member in files if path_parts(member)[:-1] == root
                          and path_parts(member)[-1].lower().startswith("readme")), key=readme_rank)
        try:
            package = json.loads(read_text(tar, manifest))
        except ValueError:
            package = {}
        if not readmes:
            return obj(package), None, ""
        return obj(package), path_parts(readmes[0])[-1], read_text(tar, readmes[0])


def context_fields(row):
    return {"name": row.name, **{column: int(getattr(row, column)) for column in CONTEXT[1:]}}


def build_context(row, package, readme_file, readme):
    keywords = package.get("keywords")
    description = package.get("description")
    return {
        **context_fields(row),
        "status": "ok" if readme.strip() else "no_readme",
        "version": package.get("version"),
        "description": description if isinstance(description, str) else "",
        "keywords": [str(keyword) for keyword in keywords] if isinstance(keywords, list) else [],
        "fields": {field: package[field] for field in PACKAGE_FIELDS if field in package},
        "dependencies": sorted(obj(package.get("dependencies"))),
        "peer_dependencies": sorted(obj(package.get("peerDependencies"))),
        "install_scripts": {name: script for name, script in obj(package.get("scripts")).items()
                            if name in INSTALL_SCRIPTS},
        "readme_file": readme_file,
        "readme_chars": len(readme),
        "readme_truncated": len(readme) > README_MAX_CHARS,
        "readme": readme[:README_MAX_CHARS],
    }


# Download one package and keep its text context
def fetch_context(row):
    record = context_fields(row)
    if not isinstance(row.tarball, str) or not row.tarball:
        return {**record, "status": "no_tarball_url"}
    try:
        data = download(row.tarball)
    except Exception as e:
        return {**record, "status": "download_error", "error": str(e)[:200]}
    try:
        package, readme_file, readme = read_tarball(data)
    except (tarfile.TarError, OSError, EOFError) as e:
        return {**record, "status": "extract_error", "error": str(e)[:200]}
    if package is None:
        return {**record, "status": "no_package_json"}
    return build_context(row, package, readme_file, readme)


def load_packages(paths):
    # Keep names such as "nan" as text
    sample = pd.read_csv(str(paths["sample"]), keep_default_na=False, na_values=[""], usecols=CONTEXT)
    names = sample["name"].astype(str).tolist()
    population = ds.dataset(str(paths["population"]), format="parquet")
    urls = population.to_table(columns=["name", "tarball"], filter=ds.field("name").isin(names)).to_pandas()
    return sample.merge(urls, on="name", how="left")


# Previous records without the ones to retry, saved back so they are fetched again
def resume(contexts_path):
    records = read_jsonl(contexts_path)
    kept = [record for record in records if record["status"] not in RETRY_STATUSES]
    if len(kept) < len(records):
        with open(contexts_path, "w", encoding="utf-8") as file:
            file.writelines(json.dumps(record, ensure_ascii=False) + "\n" for record in kept)
    return kept


def write_status(path, records):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=STATUS_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def extract_sample(sample_name, paths):
    output_dir = paths["contexts"]
    output_dir.mkdir(parents=True, exist_ok=True)
    contexts_path = output_dir / "contexts.jsonl"
    done = resume(contexts_path)
    done_names = {record["name"] for record in done}
    packages = load_packages(paths)
    pending = packages[~packages["name"].isin(done_names)]
    print(f"Sample {sample_name}: {len(packages)} packages, {len(pending)} to fetch", flush=True)
    counts = {}
    with open(contexts_path, "a", encoding="utf-8") as file, ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for i, record in enumerate(pool.map(fetch_context, pending.itertuples(index=False)), 1):
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            file.flush()
            counts[record["status"]] = counts.get(record["status"], 0) + 1
            if i % LOG_EVERY == 0 or i == len(pending):
                print(f"  {i}/{len(pending)} fetched ({', '.join(f'{k}: {v}' for k, v in sorted(counts.items()))})",
                      flush=True)
    records = read_jsonl(contexts_path)
    write_status(output_dir / "extract_status.csv", records)
    return records


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    for paths in SAMPLES.values():
        for key in ("sample", "population"):
            if not paths[key].exists():
                raise SystemExit(f"{paths[key]} not found. Run the population and JTMetrics extraction first.")
    for sample_name, paths in SAMPLES.items():
        records = extract_sample(sample_name, paths)
        statuses = pd.Series([record["status"] for record in records]).value_counts().to_dict()
        with open(paths["contexts"] / "extract_run.json", "w", encoding="utf-8") as file:
            json.dump({"executed_at": started, "sample": paths["sample"].relative_to(BASE).as_posix(),
                       "packages": len(records), "statuses": statuses, "readme_max_chars": README_MAX_CHARS,
                       "package_fields": PACKAGE_FIELDS, "install_scripts": INSTALL_SCRIPTS}, file, indent=2)
        print(f"  saved {len(records)} contexts: {statuses}", flush=True)


if __name__ == "__main__":
    main()
