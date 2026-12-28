# Characterization of the strata

Generated: 2026-12-18 03:40:55

Strata of external Fan-In among the packages with external Fan-In > 0.

- External dependencies use every package of the stratum in the population; the other blocks use the JTMetrics sample of the stratum, a simple random sample, so their values are unweighted.
- External Fan-In: packages outside the scope of the package that depend on it. External Fan-Out: packages outside its scope that it depends on.
- Fan-in sums: for each file, class or function of the package, how many others of the same package depend on it, added over the package. Classes and functions only count the packages that have them.
- Medians are the inverse of the empirical distribution function, as in `jtmetrics/sample_analysis.py`.
- Purpose: share of the labeled packages of the stratum in each group; a package can be in several groups.

## 1. External dependencies

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| Packages in the population | 296,427 | 73,499 | 18,827 | 6,830 | 3,197 | 3,546 |
| Packages in the sample | 400 | 398 | 392 | 378 | 356 | 360 |
| External Fan-In (median) | 1 | 7 | 31 | 109 | 307 | 1,075 |
| External Fan-Out (median) | 1 | 2 | 1 | 1 | 1 | 2 |
| % with external Fan-Out 0 | 34.2% | 31.8% | 34.8% | 34.5% | 38.0% | 35.3% |

## 2. Internal dependencies between files

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| File fan-in, sum (median) | 1 | 1 | 1 | 1 | 1 | 1 |
| % with file fan-in 0 | 41.8% | 35.4% | 43.4% | 41.8% | 48.0% | 47.2% |
| Internal imports per file (median) | 0.39 | 0.50 | 0.33 | 0.46 | 0.17 | 0.27 |
| % with import cycles | 7.0% | 5.5% | 4.8% | 7.7% | 5.9% | 7.8% |

## 3. Internal dependencies between classes

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| Packages with classes | 127 | 131 | 113 | 112 | 95 | 91 |
| Class fan-in, sum (median) | 0 | 0 | 1 | 0 | 1 | 1 |
| % with class fan-in 0 | 61.4% | 61.1% | 49.6% | 57.1% | 49.5% | 40.7% |

## 4. Internal dependencies between functions

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| Packages with functions | 337 | 334 | 333 | 342 | 327 | 319 |
| Function fan-in, sum (median) | 4 | 4 | 4 | 7 | 7 | 10 |
| % with function fan-in 0 | 26.4% | 26.9% | 27.3% | 23.1% | 19.9% | 21.0% |
| Calls received per function (median) | 0.60 | 0.55 | 0.50 | 0.71 | 0.72 | 0.77 |

## 5. Size

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| Files (median) | 4 | 4 | 4 | 4 | 3 | 3 |
| Functions (median) | 8 | 7 | 9 | 12 | 12 | 13 |
| Lines per file (median) | 62 | 67 | 81 | 89.4 | 93.8 | 92.5 |
| % with a single file | 22.8% | 17.8% | 27.0% | 24.1% | 28.4% | 31.9% |
| % without functions | 15.8% | 16.1% | 15.1% | 9.5% | 8.1% | 11.4% |
| % using classes | 31.8% | 32.9% | 28.8% | 29.6% | 26.7% | 25.3% |

## 6. Purpose

Purpose groups of each stratum, from the most to the least frequent.

| Rank | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) |
|---|---|---|---|---|---|---|
| 1 | ui_graphics (20.0%) | ui_graphics (18.3%) | ui_graphics (18.9%) | ui_graphics (23.0%) | ui_graphics (22.8%) | data_content (18.3%) |
| 2 | data_content (16.5%) | data_content (16.6%) | data_content (18.9%) | data_content (20.1%) | data_content (21.6%) | core_utilities (16.7%) |
| 3 | no_information (14.8%) | core_utilities (13.6%) | core_utilities (13.3%) | dev_build (10.8%) | dev_build (12.6%) | ui_graphics (14.4%) |
| 4 | service_client (12.0%) | service_client (11.1%) | network_server (9.2%) | core_utilities (10.1%) | system_terminal (8.4%) | system_terminal (13.3%) |
| 5 | network_server (11.8%) | dev_build (11.1%) | service_client (9.2%) | network_server (9.8%) | no_information (8.1%) | dev_build (13.3%) |
| 6 | core_utilities (10.0%) | network_server (9.5%) | dev_build (8.7%) | service_client (9.3%) | network_server (7.6%) | network_server (8.3%) |
| 7 | dev_build (9.5%) | no_information (8.8%) | system_terminal (8.4%) | system_terminal (7.9%) | core_utilities (7.3%) | dev_quality (5.8%) |
| 8 | system_terminal (4.8%) | application (6.0%) | no_information (6.9%) | dev_quality (5.8%) | service_client (6.2%) | service_client (4.4%) |
| 9 | dev_quality (3.8%) | dev_quality (4.8%) | dev_quality (6.4%) | no_information (5.3%) | dev_quality (5.6%) | no_information (4.2%) |
| 10 | application (1.0%) | system_terminal (4.3%) | application (1.3%) | application (0.3%) | application (0.0%) | application (1.7%) |
