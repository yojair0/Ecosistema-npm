import pandas as pd
from sample_extract import BASE, COLS, check_node, extract

INPUT = BASE / "data" / "07_inclusion_packages" / "population_with_families.parquet"
OUTPUT_DIR = BASE / "data" / "sample_jtmetrics_zero"
SEED = 2028
STRATUM = 0


# Packages with Fan-In = 0, all in one stratum
def load_population():
    population = pd.read_parquet(str(INPUT), columns=COLS)
    population = population[population["fan_in"] == 0].reset_index(drop=True)
    population["tramo"] = STRATUM
    return population


def main():
    check_node()
    population = load_population()
    print(f"Fan-In = 0: {len(population):,} packages", flush=True)
    run_info = {"input": INPUT.relative_to(BASE).as_posix(), "population": "fan_in == 0",
                "strata_config": "un tramo, Fan-In = 0"}
    extract(population, OUTPUT_DIR, SEED, run_info)


if __name__ == "__main__":
    main()
