# extremes: the extreme packages (point 3)

Descriptive study of the packages with many lines, many files, a large unpacked size or a high external Fan-In:
where they are, what their tarballs are made of, and whether the largest are also the most used. It changes no
decision of the other analyses.

An extreme is a package with log10(x) > Q3 + 1.5·IQR in its reference population (a far extreme: Q3 + 3·IQR).
The population is the partner's (`fan_in_external` > 0, 402,326 packages; Fan-In 0 as comparison), with her
strata ("6 tramos, con pico"). The two JTMetrics samples use weighted quantiles. The cuts, the file categories,
the "same module in multiple versions" rules and the download sample were frozen before looking at the packages,
in `data/extremes/frozen_definitions.md`; the scripts refuse to run if that file, `rules.py` or the download list
change.

## Inputs

- The partner's version, checked out read-only (for example `git worktree add ..\Ecosistema-npm-revision 8d2c652`):
  `strata.csv` and the two JTMetrics samples.
- `data/07_inclusion_packages/population_with_families.parquet`.
- Outputs of `farms/` (03a, 2a, 02_signals, 03b, 03c, 2c, 05, x3 and x3 with families) and of
  `strata_relations/` (the account downloads of the samples).

## How to run

From the repository root, in this order:

```
python extremes/define_extremes.py --partner-dir ..\Ecosistema-npm-revision    # part 1: cuts, counts, download list; freezes the definitions
python -u extremes/list_tarballs.py --workers 16                                # lists 6,156 tarballs in streaming (15-30 min; nothing is extracted)
python -u extremes/npm_user_extremes.py --workers 16                            # the 231 missing publishing accounts (under 1 min)
python extremes/describe_extremes.py --part all --partner-dir ..\Ecosistema-npm-revision   # parts 2 to 5 (5-15 min)
```

`list_tarballs.py` resumes from its last saved batch if it is run again; `--retry-errors` retries network and HTTP
errors. Parts 3 and 4 can run before the downloads (`--part 3,4`); part 2 needs the finished listing.

Tests, on hand-made data with a local server: `python -m unittest discover -s extremes/tests -v`.

## Outputs (`data/extremes/`)

| Folder | Contents |
|---|---|
| `frozen_definitions.md` (+ `.sha256`) | The definitions fixed before looking at the packages |
| `1_definition/` | `report.md`, `cuts.csv`, `counts.csv`, `sample_extremes.csv`, `download_sample.csv` |
| `2_listing/` | `report.md`, `coverage.csv` (the file list itself stays local) |
| `2_accounts/` | Local only |
| `3_description/` | `report.md` (parts 2 to 5), its CSV tables and three charts |

Parquets, logs, `parts/`, `sections/`, `run_metadata.json` and `internal_accounts.csv` are not versioned
(`data/extremes/.gitignore`). Publishing accounts appear only as labels; their names stay in
`internal_accounts.csv`.
