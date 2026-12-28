import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
# Reuse the extraction of jtmetrics/
sys.path.insert(0, str(HERE.parent / "jtmetrics"))
from sample_extract import BASE, COLS, FAN_IN, check_node, extract  # noqa: E402
from sample_extract_zero import INPUT, OUTPUT_DIR as FIRST_DIR  # noqa: E402

OUTPUT_DIR = HERE / "data" / "sample_jtmetrics_zero_year"
SEED = 2028
YEAR = "created_year"
# 2010 has too few packages for a stratum of its own, so it counts as 2011
FIRST_YEAR = 2011


# Packages with Fan-In = 0 outside the first sample, one stratum per creation year
def load_population():
    tried_path = FIRST_DIR / "attempts.csv"
    if not tried_path.exists():
        raise SystemExit(f"{tried_path} not found. Run jtmetrics/sample_extract_zero.py first.")
    # Keep names such as "nan" as text
    tried = pd.read_csv(str(tried_path), usecols=["name"], keep_default_na=False, na_values=[""])["name"]
    population = pd.read_parquet(str(INPUT), columns=COLS + [YEAR])
    population = population[~population["name"].isin(tried)].copy()
    population["tramo"] = population[YEAR].clip(lower=FIRST_YEAR).astype(int)
    return population.drop(columns=YEAR), len(tried)


def main():
    check_node()
    population, tried = load_population()
    years = sorted(population["tramo"].unique())
    print(f"Fan-In = 0: {len(population):,} packages in {len(years)} creation years ({years[0]} to {years[-1]}), "
          f"without the {tried:,} tried in the first sample", flush=True)
    run_info = {"input": INPUT.relative_to(BASE).as_posix(),
                "population": f"{FAN_IN} == 0, without the packages tried in "
                              f"{FIRST_DIR.relative_to(BASE).as_posix()}",
                "strata_config": f"one stratum per creation year; years before {FIRST_YEAR} count as {FIRST_YEAR}",
                "sampling_limits": "max 1 per scope per stratum"}
    extract(population, OUTPUT_DIR, SEED, run_info)


if __name__ == "__main__":
    main()
