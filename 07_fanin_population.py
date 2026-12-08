import json
import logging
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.parquet as pq

BASE = Path(__file__).resolve().parent
INPUT = BASE / "data" / "07_inclusion_packages" / "population_with_families.parquet"
OUTPUT_DIR = BASE / "data" / "fanin_population"
OUTPUTS = {
    "positive": OUTPUT_DIR / "fanin_population.parquet",
    "zero": OUTPUT_DIR / "fanin_population_zero.parquet",
}
COLUMNS = [
    "name", "scope", "scope_size", "created_date", "created_year",
    "latest", "latest_p2", "tarball", "dep_hash",
    "fan_in", "fan_in_internal", "fan_in_external",
    "fan_out", "fan_out_internal", "fan_out_external",
    "fan_in_dev", "fan_out_dev",
    "n_versions", "n_maintainers", "deprecated", "has_github",
    "n_keywords", "keywords", "n_peer", "n_opt",
]
# fan_in counts every dependent; fan_in_external only those outside the package's own scope
FAN_IN = "fan_in_external"
BATCH_SIZE = 250_000

log = logging.getLogger("fanin_population")


def count_true(mask):
    return pc.sum(mask).as_py() or 0


def split_by_fan_in(table):
    return {
        "positive": table.filter(pc.greater(table[FAN_IN], 0)),
        "zero": table.filter(pc.equal(table[FAN_IN], 0)),
    }


def update_tally(tally, table, groups):
    tally["read"] += table.num_rows
    fan_in_parts = pc.add(table["fan_in_internal"], table["fan_in_external"])
    tally["parts_mismatch"] += count_true(pc.not_equal(fan_in_parts, table["fan_in"]))
    without_family = pc.less(table["scope_size"], 2)
    has_internal = pc.greater(table["fan_in_internal"], 0)
    tally["internal_without_family"] += count_true(pc.and_(without_family, has_internal))
    tally["only_family_dependents"] += count_true(pc.greater(groups["zero"]["fan_in"], 0))
    for group, part in groups.items():
        tally[group] += part.num_rows


# Reads the input once and writes each group to its own file
def split_population(dataset, total):
    schema = pa.schema([dataset.schema.field(column) for column in COLUMNS])
    tally = Counter()
    scanner = dataset.scanner(columns=COLUMNS, batch_size=BATCH_SIZE)
    with ExitStack() as stack:
        writers = {group: stack.enter_context(pq.ParquetWriter(str(path), schema)) for group, path in OUTPUTS.items()}
        for batch in scanner.to_batches():
            table = pa.Table.from_batches([batch])
            groups = split_by_fan_in(table)
            for group, part in groups.items():
                writers[group].write_table(part)
            update_tally(tally, table, groups)
            log.info(f"Processed {tally['read']:,} of {total:,} packages "
                     f"(Fan-In > 0: {tally['positive']:,}, Fan-In = 0: {tally['zero']:,})")
    return tally


def count_duplicate_names():
    names = pq.read_table(str(INPUT), columns=["name"])["name"]
    return len(names) - pc.count_distinct(names).as_py()


def run_checks(tally, total, duplicate_names):
    return {
        "all_packages_read": tally["read"] == total,
        "groups_cover_population": tally["positive"] + tally["zero"] == total,
        "fan_in_parts_add_up": tally["parts_mismatch"] == 0,
        "internal_fan_in_only_in_families": tally["internal_without_family"] == 0,
        "unique_names": duplicate_names == 0,
    }


def write_metadata(started_at, elapsed, dataset, tally, checks):
    metadata = {
        "executed_at": started_at,
        "elapsed_seconds": round(elapsed, 1),
        "input": INPUT.relative_to(BASE).as_posix(),
        "outputs": {group: path.relative_to(BASE).as_posix() for group, path in OUTPUTS.items()},
        "fan_in_variable": FAN_IN,
        "filters": {"positive": f"{FAN_IN} > 0", "zero": f"{FAN_IN} = 0"},
        "excluded_columns": [column for column in dataset.schema.names if column not in COLUMNS],
        "counts": {
            "population": tally["read"],
            "fan_in_positive": tally["positive"],
            "fan_in_zero": tally["zero"],
            "fan_in_zero_with_only_family_dependents": tally["only_family_dependents"],
        },
        "checks": checks,
    }
    with open(OUTPUT_DIR / "run_metadata.json", "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    start = time.perf_counter()
    dataset = ds.dataset(str(INPUT), format="parquet")
    total = dataset.count_rows()
    log.info(f"Reading {INPUT.relative_to(BASE).as_posix()} ({total:,} packages)")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tally = split_population(dataset, total)
    log.info("Checking duplicate names")
    checks = run_checks(tally, total, count_duplicate_names())
    for check, passed in checks.items():
        log.info(f"Check {check}: {'ok' if passed else 'FAILED'}")
    log.info(f"Fan-In > 0: {tally['positive']:,} | Fan-In = 0: {tally['zero']:,} "
             f"({tally['only_family_dependents']:,} of them only had dependents from their own scope)")
    elapsed = time.perf_counter() - start
    write_metadata(started_at, elapsed, dataset, tally, checks)
    log.info(f"Saved to {OUTPUT_DIR.relative_to(BASE).as_posix()} in {elapsed:.1f} s")
    if not all(checks.values()):
        log.warning("Some checks failed, see run_metadata.json")


if __name__ == "__main__":
    main()
