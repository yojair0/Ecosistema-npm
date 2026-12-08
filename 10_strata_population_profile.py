import json
import logging
import time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal

BASE = Path(__file__).resolve().parent
INPUT = BASE / "data" / "fanin_population" / "fanin_population.parquet"
STRATA_METADATA = BASE / "data" / "strata_definition" / "run_metadata.json"
STRATA_CONFIG = "6 tramos, con pico"
OUTPUT_DIR = BASE / "data" / "strata_population_profile"
SNAPSHOT_DATE = "2026-09-18"
FAMILY_MIN_SIZE = 2
FAN_IN = "fan_in_external"
COLUMNS = [
    "scope_size", "created_date", FAN_IN, "fan_out", "n_versions", "n_maintainers",
    "n_keywords", "n_peer", "n_opt", "deprecated", "has_github",
]
NUMERIC = [FAN_IN, "n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt", "fan_out"]
BINARY = ["has_github", "deprecated", "familia"]
CORRELATED = ["n_versions", "n_maintainers", "age_years", "n_keywords", "n_peer", "n_opt",
              "has_github", "deprecated", "familia"]

log = logging.getLogger("strata_population_profile")


def load_edges():
    with open(STRATA_METADATA, encoding="utf-8") as file:
        edges = json.load(file)["edges"]
    if STRATA_CONFIG not in edges:
        raise SystemExit(f"Strata config '{STRATA_CONFIG}' not found. Available: {', '.join(edges)}")
    return edges[STRATA_CONFIG]


def load_population(edges):
    population = pd.read_parquet(INPUT, columns=COLUMNS)
    age_days = (pd.Timestamp(SNAPSHOT_DATE) - pd.to_datetime(population["created_date"])).dt.days
    population["age_years"] = age_days / 365.25
    for column in ("has_github", "deprecated"):
        population[column] = population[column].fillna(False).astype(bool).astype(np.int8)
    population["familia"] = (population["scope_size"] >= FAMILY_MIN_SIZE).astype(np.int8)
    population["tramo"] = np.searchsorted(np.array(edges), population[FAN_IN].to_numpy(), side="right")
    return population


def strata_groups(population, n_strata):
    groups = [(stratum, population[population["tramo"] == stratum]) for stratum in range(1, n_strata + 1)]
    return groups + [("Total", population)]


def describe(population, n_strata):
    groups = strata_groups(population, n_strata)
    rows = []
    for variable in NUMERIC:
        for stratum, members in groups:
            values = members[variable].dropna()
            rows.append({"variable": variable, "tramo": stratum, "n": len(values),
                         "media": values.mean(), "q1": values.quantile(0.25), "mediana": values.median(),
                         "q3": values.quantile(0.75), "max": values.max()})
    for variable in BINARY:
        for stratum, members in groups:
            rows.append({"variable": variable, "tramo": stratum, "n": len(members),
                         "pct_si": 100 * members[variable].mean()})
    return pd.DataFrame(rows)


# Kruskal-Wallis (epsilon squared) for numeric variables, chi-square (Cramer's V) for binary ones
def between_strata(population):
    n = len(population)
    rows = []
    for variable in NUMERIC[1:]:
        samples = [members[variable].dropna().to_numpy() for _, members in population.groupby("tramo")]
        statistic, p = kruskal(*samples)
        rows.append({"variable": variable, "prueba": "Kruskal-Wallis", "estadistico": statistic, "p": p,
                     "efecto": statistic / (n - 1), "medida_efecto": "épsilon²",
                     "rho_con_tramo": population[variable].corr(population["tramo"], method="spearman")})
    for variable in BINARY:
        table = pd.crosstab(population["tramo"], population[variable])
        statistic, p, _, _ = chi2_contingency(table)
        k = min(table.shape) - 1
        rows.append({"variable": variable, "prueba": "Chi-cuadrado", "estadistico": statistic, "p": p,
                     "efecto": np.sqrt(statistic / (n * k)) if k > 0 else np.nan, "medida_efecto": "V de Cramér",
                     "rho_con_tramo": population[variable].corr(population["tramo"], method="spearman")})
    return pd.DataFrame(rows)


def within_strata(population, n_strata):
    rows = []
    for variable in CORRELATED:
        row = {"variable": variable}
        for stratum, members in strata_groups(population, n_strata):
            column = "poblacion" if stratum == "Total" else f"tramo_{stratum}"
            row[column] = members[variable].corr(members[FAN_IN], method="spearman")
        rows.append(row)
    columns = ["variable", "poblacion"] + [f"tramo_{stratum}" for stratum in range(1, n_strata + 1)]
    return pd.DataFrame(rows)[columns]


def write_metadata(started_at, elapsed, edges, population):
    metadata = {
        "executed_at": started_at,
        "elapsed_seconds": round(elapsed, 1),
        "input": INPUT.relative_to(BASE).as_posix(),
        "strata_config": STRATA_CONFIG,
        "edges": edges,
        "fan_in_variable": FAN_IN,
        "packages": len(population),
        "packages_per_stratum": {str(k): int(v) for k, v in population["tramo"].value_counts().sort_index().items()},
        "snapshot_date": SNAPSHOT_DATE,
        "family": f"scope_size >= {FAMILY_MIN_SIZE}",
        "numeric": NUMERIC,
        "binary": BINARY,
        "correlated_with_fan_in": CORRELATED,
    }
    with open(OUTPUT_DIR / "run_metadata.json", "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=2, ensure_ascii=False)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    started_at = time.strftime("%Y-%m-%d %H:%M:%S")
    start = time.perf_counter()
    edges = load_edges()
    log.info(f"Strata config: {STRATA_CONFIG} | edges {edges}")
    log.info(f"Reading {INPUT.relative_to(BASE).as_posix()}")
    population = load_population(edges)
    sizes = ", ".join(f"{size:,}" for size in population["tramo"].value_counts().sort_index())
    log.info(f"Packages: {len(population):,} | per stratum: {sizes}")
    log.info("Computing descriptives per stratum")
    descriptives = describe(population, len(edges))
    log.info("Computing differences between strata")
    differences = between_strata(population)
    log.info("Computing Spearman correlations with Fan-In")
    correlations = within_strata(population, len(edges))
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    descriptives.to_csv(OUTPUT_DIR / "descriptives.csv", index=False, encoding="utf-8")
    differences.to_csv(OUTPUT_DIR / "between_strata.csv", index=False, encoding="utf-8")
    correlations.to_csv(OUTPUT_DIR / "within_strata_spearman.csv", index=False, encoding="utf-8")
    elapsed = time.perf_counter() - start
    write_metadata(started_at, elapsed, edges, population)
    log.info(f"Saved to {OUTPUT_DIR.relative_to(BASE).as_posix()} in {elapsed:.1f} s")


if __name__ == "__main__":
    main()
