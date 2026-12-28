import json
import time
# Importing sample_age_extract puts jtmetrics/ on the import path
from sample_age_extract import BASE, OUTPUT_DIR
import sample_internal_fan_in
import sample_metrics

# Output file and the jtmetrics/ function that builds its table
TABLES = {
    "package_metrics": sample_metrics.build_table,
    "internal_fan_in": sample_internal_fan_in.build_table,
}


def main():
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    if not (OUTPUT_DIR / "sample.csv").exists():
        raise SystemExit(f"{OUTPUT_DIR / 'sample.csv'} not found. Run age_comparison/sample_age_extract.py first.")
    print(f"Sample: {OUTPUT_DIR.relative_to(BASE).as_posix()}", flush=True)
    for name, build_table in TABLES.items():
        table, missing = build_table(OUTPUT_DIR)
        table.to_csv(str(OUTPUT_DIR / f"{name}.csv"), index=False, encoding="utf-8")
        with open(str(OUTPUT_DIR / f"{name}_run.json"), "w", encoding="utf-8") as f:
            json.dump({"executed_at": started, "packages": int(len(table)), "missing_raw": missing,
                       "built_with": f"jtmetrics/{build_table.__module__}.py"}, f, indent=2, ensure_ascii=False)
        print(f"  {name}.csv: {len(table)} packages, {missing} without readable raw", flush=True)


if __name__ == "__main__":
    main()
