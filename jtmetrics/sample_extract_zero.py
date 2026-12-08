import pandas as pd
from sample_extract import BASE, COLS, DATA_DIR, FAN_IN, check_node, extract

INPUT = DATA_DIR / "fanin_population" / "fanin_population_zero.parquet"
OUTPUT_DIR = DATA_DIR / "sample_jtmetrics_zero"
SEED = 2028
STRATUM = 0


# Packages with Fan-In = 0, all in one stratum
def load_population():
    population = pd.read_parquet(str(INPUT), columns=COLS)
    population["tramo"] = STRATUM
    return population


def main():
    check_node()
    population = load_population()
    print(f"Fan-In = 0: {len(population):,} packages", flush=True)
    run_info = {"input": INPUT.relative_to(BASE).as_posix(), "population": f"{FAN_IN} == 0",
                "strata_config": "one stratum, Fan-In = 0", "sampling_limits": "max 1 per scope"}
    extract(population, OUTPUT_DIR, SEED, run_info)


if __name__ == "__main__":
    main()
