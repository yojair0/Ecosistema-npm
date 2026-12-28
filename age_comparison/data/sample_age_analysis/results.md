# Fan-In > 0 against Fan-In = 0 at the same age

Generated: 2026-12-15 21:16:12

- Fan-In > 0: 2,284 packages (`data/sample_jtmetrics`), weighted by N_h / n_h.
- Fan-In = 0, first sample: 400 packages (`data/sample_jtmetrics_zero`).
- Fan-In = 0, by year: 6,314 packages drawn with one stratum per creation year (`age_comparison/data/sample_jtmetrics_zero_year`), weighted by N_h / n_h. It leaves out the packages tried in the first sample.
- Same age: each Fan-In = 0 package is weighted so that every creation year has the share it has among Fan-In > 0 (direct standardization).
- Effect: for conditions, the difference in percentage points, Fan-In > 0 minus Fan-In = 0; for metrics, the AUC, the probability that a Fan-In > 0 package has a higher value than a Fan-In = 0 package (0.5 means no difference).
- Intervals: percentile bootstrap with 2,000 replicates that resample every sample inside its sampling strata; 95%.
- Primary comparisons, fixed before running: 35 lines or fewer, 1 function or fewer, Lines of code, Lines per file (package mean), Functions. One differs when its interval with the Bonferroni correction (99%) leaves out no difference. The other comparisons are secondary and are not corrected.
- Main comparison: Fan-In > 0 against Fan-In = 0, by year, same age.

## 1. Age of the groups

Share of each group created in each period, with its number of packages in parentheses.

| Created in | Fan-In > 0 | Fan-In = 0, first sample | Fan-In = 0, first sample, same age | Fan-In = 0, by year | Fan-In = 0, by year, same age |
|---|---|---|---|---|---|
| 2010–2014 | 13.1% (517) | 1.5% (6) | 12.4% (6) | 2.0% (1,517) | 13.1% (1,517) |
| 2015–2017 | 26.4% (694) | 11.3% (45) | 26.7% (45) | 10.0% (1,197) | 26.4% (1,197) |
| 2018–2020 | 22.7% (456) | 22.0% (88) | 22.9% (88) | 19.6% (1,200) | 22.7% (1,200) |
| 2021–2023 | 20.5% (315) | 22.5% (90) | 20.6% (90) | 26.5% (1,200) | 20.5% (1,200) |
| 2024–2026 | 17.3% (302) | 42.8% (171) | 17.4% (171) | 41.8% (1,200) | 17.3% (1,200) |

The effective sample size is the number of equally weighted packages that would give the same precision. The last column is the share of the Fan-In > 0 packages created in years where the group has packages.

| Group | Packages | Effective sample size | Fan-In > 0 ages covered |
|---|---|---|---|
| Fan-In > 0 | 2,284 | 691 | 100.0% |
| Fan-In = 0, first sample | 400 | 400 | 99.2% |
| Fan-In = 0, first sample, same age | 400 | 172 | 99.2% |
| Fan-In = 0, by year | 6,314 | 3,925 | 100.0% |
| Fan-In = 0, by year, same age | 6,314 | 5,509 | 100.0% |

![Creation year of the packages](figures/age_distribution.png)

## 2. Primary comparisons

Share of packages for the conditions and median for the metrics.

| Outcome | Fan-In > 0 | Fan-In = 0, by year, same age | Effect (95% interval) | Bonferroni interval | Differs |
|---|---|---|---|---|---|
| 35 lines or fewer | 14.3% | 20.0% | −5.7 (−8.5 to −2.8) | −9.3 to −2.1 | yes |
| 1 function or fewer | 24.7% | 33.4% | −8.7 (−12.2 to −5.0) | −13.0 to −4.1 | yes |
| Lines of code | 305 | 207 | 0.561 (0.538 to 0.584) | 0.532 to 0.590 | yes |
| Lines per file (package mean) | 63.7 | 53.2 | 0.546 (0.524 to 0.567) | 0.516 to 0.573 | yes |
| Functions | 8 | 4 | 0.561 (0.539 to 0.582) | 0.533 to 0.589 | yes |

Effect (95% interval) against each Fan-In = 0 group:

| Outcome | Fan-In = 0, first sample | Fan-In = 0, first sample, same age | Fan-In = 0, by year | Fan-In = 0, by year, same age |
|---|---|---|---|---|
| 35 lines or fewer | −5.7 (−10.6 to −1.1) | −7.0 (−14.5 to −0.8) | −7.5 (−10.5 to −4.5) | −5.7 (−8.5 to −2.8) |
| 1 function or fewer | −5.3 (−10.9 to 0.2) | −10.2 (−18.1 to −2.5) | −5.8 (−9.2 to −2.1) | −8.7 (−12.2 to −5.0) |
| Lines of code | 0.527 (0.492 to 0.566) | 0.563 (0.519 to 0.610) | 0.544 (0.521 to 0.566) | 0.561 (0.538 to 0.584) |
| Lines per file (package mean) | 0.535 (0.500 to 0.574) | 0.554 (0.511 to 0.595) | 0.535 (0.513 to 0.556) | 0.546 (0.524 to 0.567) |
| Functions | 0.521 (0.485 to 0.557) | 0.568 (0.524 to 0.610) | 0.524 (0.501 to 0.546) | 0.561 (0.539 to 0.582) |

## 3. Primary comparisons by creation period

Fan-In > 0 against Fan-In = 0, by year, same age, only with the packages created in each period. Number of packages in parentheses.

| Outcome | Created in | Fan-In > 0 | Fan-In = 0 | Effect (95% interval) |
|---|---|---|---|---|
| 35 lines or fewer | 2010–2014 | 4.6% (517) | 13.4% (1,517) | −8.8 (−12.8 to −3.9) |
| 35 lines or fewer | 2015–2017 | 13.8% (694) | 17.6% (1,197) | −3.8 (−9.1 to 1.7) |
| 35 lines or fewer | 2018–2020 | 11.3% (456) | 19.9% (1,200) | −8.5 (−13.7 to −2.7) |
| 35 lines or fewer | 2021–2023 | 15.9% (315) | 23.0% (1,200) | −7.1 (−13.3 to 0.0) |
| 35 lines or fewer | 2024–2026 | 24.2% (302) | 25.0% (1,200) | −0.8 (−8.8 to 7.4) |
| 1 function or fewer | 2010–2014 | 25.6% (517) | 38.4% (1,517) | −12.8 (−21.8 to −3.6) |
| 1 function or fewer | 2015–2017 | 30.4% (694) | 37.1% (1,197) | −6.7 (−13.7 to 0.5) |
| 1 function or fewer | 2018–2020 | 24.6% (456) | 30.7% (1,200) | −6.1 (−13.5 to 1.4) |
| 1 function or fewer | 2021–2023 | 19.5% (315) | 30.9% (1,200) | −11.4 (−18.3 to −4.1) |
| 1 function or fewer | 2024–2026 | 21.9% (302) | 30.6% (1,200) | −8.7 (−16.2 to −0.9) |
| Lines of code | 2010–2014 | 222 (517) | 185 (1,517) | 0.545 (0.490 to 0.600) |
| Lines of code | 2015–2017 | 234 (694) | 187 (1,197) | 0.544 (0.502 to 0.589) |
| Lines of code | 2018–2020 | 345 (456) | 232 (1,200) | 0.572 (0.526 to 0.620) |
| Lines of code | 2021–2023 | 376 (315) | 190 (1,200) | 0.588 (0.537 to 0.636) |
| Lines of code | 2024–2026 | 529 (302) | 292 (1,200) | 0.553 (0.495 to 0.611) |
| Lines per file (package mean) | 2010–2014 | 57.3 (517) | 61.5 (1,517) | 0.521 (0.466 to 0.578) |
| Lines per file (package mean) | 2015–2017 | 63.6 (694) | 53 (1,197) | 0.550 (0.508 to 0.595) |
| Lines per file (package mean) | 2018–2020 | 66 (456) | 49.1 (1,200) | 0.562 (0.516 to 0.607) |
| Lines per file (package mean) | 2021–2023 | 71.1 (315) | 44.3 (1,200) | 0.578 (0.527 to 0.623) |
| Lines per file (package mean) | 2024–2026 | 61 (302) | 66.5 (1,200) | 0.503 (0.450 to 0.557) |
| Functions | 2010–2014 | 4 (517) | 3 (1,517) | 0.575 (0.522 to 0.629) |
| Functions | 2015–2017 | 5 (694) | 3 (1,197) | 0.562 (0.519 to 0.604) |
| Functions | 2018–2020 | 9 (456) | 6 (1,200) | 0.555 (0.507 to 0.603) |
| Functions | 2021–2023 | 12 (315) | 6 (1,200) | 0.570 (0.519 to 0.620) |
| Functions | 2024–2026 | 12 (302) | 8 (1,200) | 0.559 (0.507 to 0.614) |

![Primary comparisons by period](figures/primary_by_period.png)

## 4. Secondary comparisons

Share of packages for the conditions and median for the metrics. These intervals are not corrected for the number of comparisons.

| Outcome | Fan-In > 0 | Fan-In = 0, by year, same age | Effect (95% interval) |
|---|---|---|---|
| Single file | 22.2% | 27.4% | −5.2 (−8.5 to −1.8) |
| Has internal imports | 59.2% | 52.3% | 6.9 (3.0 to 10.8) |
| Has functions | 84.4% | 77.6% | 6.8 (3.8 to 9.7) |
| Uses classes | 31.7% | 22.8% | 8.9 (5.5 to 12.4) |
| Has import cycles | 6.6% | 2.9% | 3.8 (1.9 to 5.6) |
| Files | 4 | 3 | 0.553 (0.530 to 0.576) |
| Function length in lines (package median) | 8 | 7.50 | 0.512 (0.488 to 0.538) |
| Parameters per function (package mean) | 1.39 | 1.28 | 0.547 (0.523 to 0.569) |
| Internal imports per file | 0.40 | 0.17 | 0.549 (0.526 to 0.571) |
| % of connected files | 50.9 | 30 | 0.536 (0.515 to 0.558) |
| Mean instability | 0.50 | 0.50 | 0.488 (0.459 to 0.518) |
| Degree centrality (package median) | 0.01 | 0 | 0.515 (0.493 to 0.536) |
| Calls received per function (package mean) † | 0.60 | 0.50 | 0.539 (0.515 to 0.562) |
| Calls received per class (package mean) † | 0 | 0 | 0.545 (0.512 to 0.581) |

† Calls between functions are measured with a fixed copy of the JTMetrics function-coupling metric, and calls between classes have limited coverage.

## 5. Internal fan-in

Sum over the files, classes or functions of a package of how many others depend on each one (`internal_fan_in.csv`). Fan-In > 0 against Fan-In = 0, by year, same age; the effect is the AUC. These intervals are not corrected for the number of comparisons.

| Internal fan-in | Median, Fan-In > 0 | Median, Fan-In = 0, by year, same age | Sum 0, Fan-In > 0 | Sum 0, Fan-In = 0, by year, same age | AUC (95% interval) |
|---|---|---|---|---|---|
| File fan-in (sum) | 1 | 1 | 40.8% | 47.7% | 0.551 (0.529 to 0.574) |
| Class fan-in (sum, packages with classes) | 0 | 0 | 60.6% | 69.6% | 0.545 (0.512 to 0.582) |
| Function fan-in (sum, packages with functions) | 4 | 3 | 26.4% | 32.7% | 0.544 (0.520 to 0.567) |

† Calls between functions are measured with a fixed copy of the JTMetrics function-coupling metric, and calls between classes have limited coverage.

## 6. Limitations

- Only the creation year is equalized. The groups can still differ in other characteristics, such as the number of versions or the purpose of the package.
- The first sample of Fan-In = 0 has few old packages, so its same-age column rests on a small effective sample; see section 1.
- Packages created before 2011 count as 2011.
- The intervals ignore the finite population correction, so they are slightly wide for the strata with the highest Fan-In.
- The measurement limits are the ones described in section 5 of `data/sample_analysis/results.md`.
