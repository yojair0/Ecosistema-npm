# JTMetrics sample analysis

Generated: 2026-12-14 17:39:11

- Fan-In > 0: 2,284 packages in 6 strata of external Fan-In (lower edges 1, 4, 19, 70, 207, 502); population 402,326 packages
- Fan-In = 0: 400 packages; population 3,677,971 packages
- Data: `data/sample_jtmetrics/package_metrics.csv` and `data/sample_jtmetrics_zero/package_metrics.csv`
- Each stratum and Fan-In = 0 are simple random samples, so their values are unweighted. The Fan-In > 0 (weighted) column weights each package by N_h / n_h, the standard estimator in stratified sampling (Cochran, 1977, ch. 5). All quantiles come from the inverse of the (weighted) empirical distribution function (Francisco & Fuller, 1991).
- † Calls between functions are measured with a fixed copy of the JTMetrics function-coupling metric, and calls between classes have limited coverage; see section 5.

## 1. Typical package

Median of each metric and share of packages meeting each condition.

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| Files | 4 | 4 | 4 | 4 | 3 | 3 | 4 | 3 |
| Lines of code | 288 | 369 | 418 | 573 | 473 | 510 | 305 | 270 |
| Lines per file (package mean) | 62 | 67 | 81 | 89.4 | 93.8 | 92.5 | 63.7 | 55.3 |
| Functions | 8 | 7 | 9 | 12 | 12 | 13 | 8 | 6 |
| Function length in lines (package median) | 8 | 8 | 8 | 8 | 8 | 8 | 8 | 8 |
| Parameters per function (package mean) | 1.37 | 1.43 | 1.44 | 1.48 | 1.37 | 1.40 | 1.39 | 1.34 |
| Internal imports per file | 0.39 | 0.50 | 0.33 | 0.46 | 0.17 | 0.27 | 0.40 | 0.25 |
| % of connected files | 50 | 62.5 | 50 | 51.8 | 28.6 | 40.0 | 50.9 | 40 |
| Mean instability | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| Degree centrality (package median) | 0.01 | 0.03 | 0.01 | 0.01 | 0 | 0.00 | 0.01 | 0 |
| Calls received per function (package mean) † | 0.60 | 0.55 | 0.50 | 0.71 | 0.72 | 0.77 | 0.60 | 0.59 |
| Calls received per class (package mean) † | 0 | 0 | 0.05 | 0 | 0 | 0.25 | 0 | 0 |
| Single file | 22.8% | 17.8% | 27.0% | 24.1% | 28.4% | 31.9% | 22.2% | 23.0% |
| Has internal imports | 58.2% | 64.6% | 56.6% | 58.2% | 52.0% | 52.8% | 59.2% | 54.5% |
| Has functions | 84.3% | 83.9% | 84.9% | 90.5% | 91.9% | 88.6% | 84.4% | 80.8% |
| Uses classes | 31.8% | 32.9% | 28.8% | 29.6% | 26.7% | 25.3% | 31.7% | 36.0% |
| Has import cycles | 7.0% | 5.5% | 4.8% | 7.7% | 5.9% | 7.8% | 6.6% | 3.8% |
| 35 lines or fewer | 15.0% | 11.6% | 13.0% | 14.6% | 14.9% | 15.0% | 14.3% | 20.0% |
| 1 function or fewer | 25.3% | 23.6% | 24.2% | 20.1% | 19.1% | 21.1% | 24.7% | 30.0% |

## 2. Metrics

Boxes go from Q1 to Q3, the line is the median and the whiskers reach the farthest value within 1.5 times the interquartile range. Metrics with values above 100 are plotted on a logarithmic scale.

### Size

#### Files

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 4 (2 to 11) | 4 (2 to 13) | 4 (1 to 13) | 4 (2 to 16) | 3 (1 to 10) | 3 (1 to 15) | 4 (2 to 12) | 3 (2 to 11) |
| Mean (SD) | 32.3 (178) | 17.7 (53.5) | 23.1 (74.9) | 67.2 (469) | 27.3 (119) | 62.1 (372) | 30.0 (171) | 27.6 (165) |
| % at 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

![Files](figures/metrics/n_files.png)

#### Lines of code

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 288 (72 to 1,327) | 369 (91 to 1,599) | 418 (101 to 1,762) | 573 (106 to 2,767) | 473 (100 to 2,097) | 510 (74 to 2,803) | 305 (76 to 1,398) | 270 (61 to 1,151) |
| Mean (SD) | 4,632 (21,899) | 5,905 (38,904) | 4,462 (24,742) | 7,606 (30,114) | 4,924 (16,872) | 10,588 (46,815) | 4,962 (26,384) | 4,907 (28,091) |
| % at 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

![Lines of code](figures/metrics/loc.png)

#### Lines per file (package mean)

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 62 (29.5 to 144) | 67 (32 to 146) | 81 (32.2 to 191) | 89.4 (36.7 to 235) | 93.8 (45 to 237) | 92.5 (33 to 239) | 63.7 (30.4 to 153) | 55.3 (21.8 to 147) |
| Mean (SD) | 477 (4,140) | 719 (7,995) | 324 (1,081) | 815 (4,648) | 478 (1,804) | 531 (1,825) | 521 (4,979) | 918 (7,475) |
| % at 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

![Lines per file (package mean)](figures/metrics/loc_file_mean.png)

#### Functions

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 8 (1 to 40) | 7 (2 to 42) | 9 (2 to 44) | 12 (3 to 68) | 12 (2 to 55) | 13 (2 to 75) | 8 (2 to 41) | 6 (1 to 37) |
| Mean (SD) | 104 (422) | 136 (860) | 100 (462) | 220 (1,035) | 156 (796) | 203 (884) | 113 (554) | 103 (403) |
| % at 0 | 15.7% | 16.1% | 15.1% | 9.5% | 8.1% | 11.4% | 15.6% | 19.2% |

![Functions](figures/metrics/n_functions.png)

### Functions

#### Function length in lines (package median)

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 337 | 334 | 333 | 342 | 327 | 319 | 1,992 | 323 |
| Median (Q1 to Q3) | 8 (4 to 12.5) | 8 (4 to 13) | 8 (5 to 12.5) | 8 (4.50 to 13) | 8 (5 to 12) | 8 (5 to 13) | 8 (4 to 12.5) | 8 (3 to 12.5) |
| Mean (SD) | 10.8 (13.3) | 11.1 (14.6) | 10.2 (10.8) | 11.3 (17.1) | 10.5 (9.75) | 10.2 (9.32) | 10.8 (13.4) | 9.49 (9.22) |
| % at 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

![Function length in lines (package median)](figures/metrics/func_length_median.png)

#### Parameters per function (package mean)

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 337 | 334 | 333 | 342 | 327 | 319 | 1,992 | 323 |
| Median (Q1 to Q3) | 1.37 (1 to 1.75) | 1.43 (1.02 to 1.81) | 1.44 (1.06 to 1.82) | 1.48 (1.08 to 1.86) | 1.37 (1 to 1.79) | 1.40 (1 to 1.76) | 1.39 (1 to 1.77) | 1.34 (1 to 1.71) |
| Mean (SD) | 1.42 (0.62) | 1.46 (0.69) | 1.47 (0.61) | 1.48 (0.56) | 1.44 (0.64) | 1.43 (0.63) | 1.43 (0.63) | 1.36 (0.66) |
| % at 0 | 2.7% | 3.0% | 3.0% | 2.0% | 2.1% | 2.5% | 2.7% | 6.2% |

![Parameters per function (package mean)](figures/metrics/params_mean.png)

### Coupling between files

#### Internal imports per file

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 0.39 (0 to 0.80) | 0.50 (0 to 0.75) | 0.33 (0 to 0.86) | 0.46 (0 to 0.95) | 0.17 (0 to 0.80) | 0.27 (0 to 1) | 0.40 (0 to 0.80) | 0.25 (0 to 0.71) |
| Mean (SD) | 0.52 (0.64) | 0.58 (0.78) | 0.55 (0.73) | 0.60 (0.75) | 0.52 (0.77) | 0.61 (0.82) | 0.53 (0.68) | 0.46 (0.61) |
| % at 0 | 41.8% | 35.4% | 43.4% | 41.8% | 48.0% | 47.2% | 40.8% | 45.5% |

![Internal imports per file](figures/metrics/edges_per_file.png)

#### % of connected files

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 50 (0 to 96.2) | 62.5 (0 to 97.3) | 50 (0 to 96) | 51.8 (0 to 97.3) | 28.6 (0 to 92.9) | 40.0 (0 to 95.5) | 50.9 (0 to 96.3) | 40 (0 to 88.9) |
| Mean (SD) | 47.3 (43.9) | 51.7 (42.8) | 46.3 (43.8) | 48.6 (44.5) | 42.5 (44.1) | 44.6 (44.6) | 48.0 (43.7) | 42.8 (42.9) |
| % at 0 | 41.8% | 35.4% | 43.4% | 41.8% | 48.0% | 47.2% | 40.8% | 45.5% |

![% of connected files](figures/metrics/coupled_files_pct.png)

#### Mean instability

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 241 | 266 | 229 | 228 | 192 | 197 | 1,353 | 225 |
| Median (Q1 to Q3) | 0.50 (0.43 to 0.58) | 0.50 (0.42 to 0.62) | 0.50 (0.42 to 0.60) | 0.50 (0.39 to 0.55) | 0.50 (0.41 to 0.57) | 0.50 (0.40 to 0.55) | 0.50 (0.43 to 0.58) | 0.50 (0.41 to 0.53) |
| Mean (SD) | 0.51 (0.17) | 0.52 (0.16) | 0.51 (0.18) | 0.50 (0.16) | 0.52 (0.17) | 0.50 (0.17) | 0.51 (0.17) | 0.49 (0.16) |
| % at 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

![Mean instability](figures/metrics/instability_mean.png)

#### Degree centrality (package median)

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 400 | 398 | 392 | 378 | 356 | 360 | 2,284 | 400 |
| Median (Q1 to Q3) | 0.01 (0 to 0.13) | 0.03 (0 to 0.13) | 0.01 (0 to 0.10) | 0.01 (0 to 0.09) | 0 (0 to 0.08) | 0.00 (0 to 0.09) | 0.01 (0 to 0.13) | 0 (0 to 0.10) |
| Mean (SD) | 0.08 (0.14) | 0.10 (0.16) | 0.08 (0.14) | 0.09 (0.15) | 0.07 (0.14) | 0.08 (0.14) | 0.09 (0.14) | 0.08 (0.15) |
| % at 0 | 47.0% | 41.2% | 46.4% | 46.3% | 52.5% | 49.4% | 46.0% | 50.2% |

![Degree centrality (package median)](figures/metrics/centrality_median.png)

### Calls between functions and classes (limited coverage)

#### Calls received per function (package mean) †

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 337 | 334 | 333 | 342 | 327 | 319 | 1,992 | 323 |
| Median (Q1 to Q3) | 0.60 (0 to 1.20) | 0.55 (0 to 1.18) | 0.50 (0 to 1.02) | 0.71 (0.17 to 1.41) | 0.72 (0.22 to 1.25) | 0.77 (0.24 to 1.38) | 0.60 (0 to 1.19) | 0.59 (0 to 1.14) |
| Mean (SD) | 0.93 (1.30) | 0.96 (1.52) | 0.73 (0.84) | 1.03 (1.31) | 0.97 (1.10) | 1.02 (1.31) | 0.93 (1.33) | 0.83 (1.11) |
| % at 0 | 26.4% | 26.9% | 27.3% | 23.1% | 19.9% | 21.0% | 26.4% | 30.3% |

![Calls received per function (package mean) †](figures/metrics/func_fan_in_mean.png)

#### Calls received per class (package mean) †

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| n | 127 | 131 | 113 | 112 | 95 | 91 | 669 | 144 |
| Median (Q1 to Q3) | 0 (0 to 0.57) | 0 (0 to 0.71) | 0.05 (0 to 0.71) | 0 (0 to 1) | 0 (0 to 1) | 0.25 (0 to 1.07) | 0 (0 to 0.58) | 0 (0 to 0.50) |
| Mean (SD) | 0.47 (1.16) | 0.91 (2.87) | 0.60 (1.30) | 0.60 (1.18) | 0.97 (2.48) | 1.00 (2.46) | 0.57 (1.66) | 0.62 (2.00) |
| % at 0 | 61.4% | 61.1% | 49.6% | 57.1% | 50.5% | 40.7% | 60.6% | 64.6% |

![Calls received per class (package mean) †](figures/metrics/class_fan_in_mean.png)

## 3. Conditions

| Condition | Rule |
|---|---|
| Single file | 1 file |
| Has internal imports | at least one import between files of the package |
| Has functions | at least one function |
| Uses classes | at least one class |
| Has import cycles | at least one file inside an import cycle |
| 35 lines or fewer | ≤ 35 lines of code; trivial package (Abdalkareem et al., 2017) without the cyclomatic complexity criterion, which JTMetrics does not measure |
| 1 function or fewer | ≤ 1 function in the whole package; micro-package (Kula et al., 2017), which counts only the entry file |

| Condition | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| Single file | 22.8% | 17.8% | 27.0% | 24.1% | 28.4% | 31.9% | 22.2% | 23.0% |
| Has internal imports | 58.2% | 64.6% | 56.6% | 58.2% | 52.0% | 52.8% | 59.2% | 54.5% |
| Has functions | 84.3% | 83.9% | 84.9% | 90.5% | 91.9% | 88.6% | 84.4% | 80.8% |
| Uses classes | 31.8% | 32.9% | 28.8% | 29.6% | 26.7% | 25.3% | 31.7% | 36.0% |
| Has import cycles | 7.0% | 5.5% | 4.8% | 7.7% | 5.9% | 7.8% | 6.6% | 3.8% |
| 35 lines or fewer | 15.0% | 11.6% | 13.0% | 14.6% | 14.9% | 15.0% | 14.3% | 20.0% |
| 1 function or fewer | 25.3% | 23.6% | 24.2% | 20.1% | 19.1% | 21.1% | 24.7% | 30.0% |

Reference values: trivial packages are 16.8% of the packages in the npm dependency network (Chowdhury et al., 2022); micro-packages are up to 47% of the packages analyzed by Kula et al. (2017).

## 4. Differences between the Fan-In > 0 strata

Kruskal-Wallis for each metric and chi-square for each condition across the strata, with the Bonferroni correction for the 12 metrics and the 7 conditions (α = 0.05). ε² is the share of the variation explained by the stratum; both effect sizes go from 0 to 1.

3 of 12 metrics and 3 of 7 conditions differ between strata.

| Variable | Test | Statistic | p (Bonferroni) | Effect | Differs |
|---|---|---|---|---|---|
| Files | Kruskal-Wallis | 6.77 | 1.000 | 0.003 (epsilon squared) | no |
| Lines of code | Kruskal-Wallis | 14.8 | 0.133 | 0.006 (epsilon squared) | no |
| Lines per file (package mean) | Kruskal-Wallis | 34.2 | < 0.001 | 0.015 (epsilon squared) | yes |
| Functions | Kruskal-Wallis | 23.2 | 0.004 | 0.010 (epsilon squared) | yes |
| Function length in lines (package median) | Kruskal-Wallis | 4.22 | 1.000 | 0.002 (epsilon squared) | no |
| Parameters per function (package mean) | Kruskal-Wallis | 6.89 | 1.000 | 0.003 (epsilon squared) | no |
| Internal imports per file | Kruskal-Wallis | 5.30 | 1.000 | 0.002 (epsilon squared) | no |
| % of connected files | Kruskal-Wallis | 9.86 | 0.951 | 0.004 (epsilon squared) | no |
| Mean instability | Kruskal-Wallis | 6.28 | 1.000 | 0.005 (epsilon squared) | no |
| Degree centrality (package median) | Kruskal-Wallis | 12.9 | 0.292 | 0.006 (epsilon squared) | no |
| Calls received per function (package mean) † | Kruskal-Wallis | 20.9 | 0.010 | 0.011 (epsilon squared) | yes |
| Calls received per class (package mean) † | Kruskal-Wallis | 13.1 | 0.270 | 0.020 (epsilon squared) | no |
| Single file | chi-square | 24.3 | 0.001 | 0.103 (Cramér's V) | yes |
| Has internal imports | chi-square | 16.1 | 0.046 | 0.084 (Cramér's V) | yes |
| Has functions | chi-square | 19.9 | 0.009 | 0.093 (Cramér's V) | yes |
| Uses classes | chi-square | 7.72 | 1.000 | 0.058 (Cramér's V) | no |
| Has import cycles | chi-square | 4.61 | 1.000 | 0.045 (Cramér's V) | no |
| 35 lines or fewer | chi-square | 3.25 | 1.000 | 0.038 (Cramér's V) | no |
| 1 function or fewer | chi-square | 6.69 | 1.000 | 0.054 (Cramér's V) | no |

## 5. Limitations of the calls between functions and classes

Calls come from the JTMetrics 1.1.0 function-coupling and class-coupling metrics:

- In version 1.1.0, when a function calls something that is not a named function of the package (a built-in such as `parseInt`, a parameter such as `callback` or `resolve`, or a helper generated by a compiler), the metric fails and stops analyzing that file, so the rest of its calls are lost.
- Calls between functions were measured again with a copy of function-coupling fixed to skip those calls (`jtmetrics/function_metrics/`). class-coupling has the same kind of failure and is used as it is.
- Only files without a traverse error in the coupling metric are used; coverage is the share of the package's functions or classes inside those files.
- Calls are matched by name, not by import: when two files define a function with the same name, the call can be assigned to the wrong one.
- Only calls by plain name (`foo()`) are counted; method calls such as `obj.foo()` or `this.foo()` are ignored.
- Calls received from files with errors are missing, so even covered packages can underestimate the calls each function or class receives.

|  | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) | Fan-In = 0 |
|---|---|---|---|---|---|---|---|---|
| Packages with functions | 337 | 334 | 333 | 342 | 327 | 319 | 1,992 | 323 |
| Median coverage of functions | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Fully covered (% of packages) | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Not covered (% of packages) | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| Packages with classes | 127 | 131 | 113 | 112 | 95 | 91 | 669 | 144 |
| Median coverage of classes | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Fully covered (% of packages) | 85.0% | 86.3% | 85.0% | 84.8% | 89.5% | 82.4% | 85.3% | 88.9% |
| Not covered (% of packages) | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

Other measurement limits: JTMetrics reads only .js, .cjs and .ts files (packages need at least 25% of their code lines in those files and at least one file measured); .min.js files are excluded and .d.ts files are deleted before measuring.

## References

- Abdalkareem, R., Nourry, O., Wehaibi, S., Mujahid, S., & Shihab, E. (2017). Why do developers use trivial packages? An empirical case study on npm. ESEC/FSE 2017.
- Chowdhury, M. A. R., Abdalkareem, R., Shihab, E., & Adams, B. (2022). On the untriviality of trivial packages: An empirical study of npm JavaScript packages. IEEE Transactions on Software Engineering.
- Cochran, W. G. (1977). Sampling Techniques (3rd ed.), ch. 5. Wiley.
- Francisco, C. A., & Fuller, W. A. (1991). Quantile estimation with a complex survey design. The Annals of Statistics, 19(1), 454-469.
- Kula, R. G., Ouni, A., German, D. M., & Inoue, K. (2017). On the impact of micro-packages: An empirical study of the npm JavaScript ecosystem. arXiv:1709.04638.
