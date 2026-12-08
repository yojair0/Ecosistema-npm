import json
import logging
import time
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
INPUT = BASE / "data" / "fanin_population" / "fanin_population.parquet"
OUTPUT_DIR = BASE / "data" / "strata_definition"
FAN_IN = "fan_in_external"
COLUMNS = ["scope_size", FAN_IN]
STRATA_COUNTS = range(4, 9)
PEAK_VALUE = 9
FINE_MAX = 1000
FAMILY_MIN_SIZE = 2

log = logging.getLogger("strata_definition")


# Fine classes: every value from 1 to FINE_MAX, then classes that double in width
def fine_classes(max_value):
    lower_bounds = list(range(1, min(max_value, FINE_MAX) + 1))
    if max_value > FINE_MAX:
        lower_bounds.append(FINE_MAX + 1)
        bound = 2 * FINE_MAX
        while bound <= max_value:
            lower_bounds.append(bound)
            bound *= 2
    return np.array(lower_bounds, dtype=np.int64)


def class_frequencies(values, class_lower):
    index = np.searchsorted(class_lower, values, side="right") - 1
    return np.bincount(index, minlength=len(class_lower)).astype(np.float64)


# Dalenius-Hodges: cuts at equal parts of the cumulative sum of sqrt(f)
def dalenius_hodges_edges(frequencies, class_lower, n_strata):
    cumulative = np.cumsum(np.sqrt(frequencies))
    edges = [int(class_lower[0])]
    for k in range(1, n_strata):
        index = int(np.argmin(np.abs(cumulative - cumulative[-1] * k / n_strata)))
        if index + 1 < len(class_lower):
            edge = int(class_lower[index + 1])
            if edge not in edges:
                edges.append(edge)
    return sorted(edges)


def assign_strata(values, edges):
    return np.searchsorted(np.array(edges), values, side="right")


def stratum_label(lower, upper):
    if upper is None:
        return f"{lower:,} o más".replace(",", ".")
    if upper == lower:
        return f"{lower:,}".replace(",", ".")
    return f"{lower:,} a {upper:,}".replace(",", ".")


def strata_table(population, edges):
    fan_in = population[FAN_IN].to_numpy()
    strata = assign_strata(fan_in, edges)
    rows = []
    for stratum, lower in enumerate(edges, start=1):
        upper = edges[stratum] - 1 if stratum < len(edges) else None
        members = population[strata == stratum]
        rows.append({
            "tramo": stratum,
            "fan_in": stratum_label(lower, upper),
            "desde": lower,
            "hasta": upper if upper is not None else int(fan_in.max()),
            "n": len(members),
            "pct_poblacion": 100 * len(members) / len(population),
            "mediana_fan_in": members[FAN_IN].median(),
            "pct_familia": 100 * (members["scope_size"] >= FAMILY_MIN_SIZE).mean(),
            "n_fan_in_9": int((members[FAN_IN] == PEAK_VALUE).sum()),
        })
    return pd.DataFrame(rows)


# Config names keep the "con pico" suffix: cuts use the observed frequency at the peak, without correction
def build_configs(population, frequencies, class_lower):
    configs = []
    for n_strata in STRATA_COUNTS:
        edges = dalenius_hodges_edges(frequencies, class_lower, n_strata)
        name = f"{n_strata} tramos, con pico"
        table = strata_table(population, edges)
        table.insert(0, "configuracion", name)
        configs.append({"name": name, "edges": edges, "table": table})
        sizes = ", ".join(f"{size:,}" for size in table["n"])
        log.info(f"{name}: edges {edges} | packages per stratum: {sizes}")
        if len(edges) < n_strata:
            log.warning(f"{name}: only {len(edges)} distinct strata")
    return configs


def write_metadata(started_at, elapsed, population, configs):
    metadata = {
        "executed_at": started_at,
        "elapsed_seconds": round(elapsed, 1),
        "input": INPUT.relative_to(BASE).as_posix(),
        "fan_in_variable": FAN_IN,
        "packages": len(population),
        "max_fan_in": int(population[FAN_IN].max()),
        "strata_counts": list(STRATA_COUNTS),
        "fine_classes": f"1..{FINE_MAX}, then doubling",
        "peak_value": PEAK_VALUE,
        "family": f"scope_size >= {FAMILY_MIN_SIZE}",
        "edges": {c["name"]: c["edges"] for c in configs},
    }
    with open(OUTPUT_DIR / "run_metadata.json", "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    start = time.perf_counter()
    log.info(f"Reading {INPUT.relative_to(BASE).as_posix()}")
    population = pd.read_parquet(INPUT, columns=COLUMNS)
    fan_in = population[FAN_IN].to_numpy(dtype=np.int64)
    log.info(f"Packages: {len(population):,} | max Fan-In: {fan_in.max():,}")
    class_lower = fine_classes(int(fan_in.max()))
    configs = build_configs(population, class_frequencies(fan_in, class_lower), class_lower)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.concat([c["table"] for c in configs]).to_csv(OUTPUT_DIR / "strata.csv", index=False, encoding="utf-8")
    elapsed = time.perf_counter() - start
    write_metadata(started_at, elapsed, population, configs)
    log.info(f"Saved to {OUTPUT_DIR.relative_to(BASE).as_posix()} in {elapsed:.1f} s")


if __name__ == "__main__":
    main()
