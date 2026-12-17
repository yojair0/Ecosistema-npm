# Point 3, part 1: definition of the extremes

Exploratory and descriptive: explores the extreme packages (point 3); changes no decision.

**Definitions: frozen now (hash `b08e70f08837…`).**

Every figure matches those measured for the plan.

The cuts, the counts of extremes, group D and the download list are in [`../frozen_definitions.md`](../frozen_definitions.md). This report adds only the data that is not there.

## Population (external Fan-In > 0): other cuts, as data

| Measure | P99.9 (packages above it) | `fit_xmin` (packages from it on) |
|---|---|---|
| Unpacked size (`unpacked`) | 152,461,098.9 (317) | — |
| Files in the tarball (`file_count`) | 9,336.4 (317) | 73 (44,433) |
| External Fan-In (`fan_in_external`) | 4,906.4 (403) | 10 (50,142) |

By size or by files: 12,841; by both: 2,540. Fan-In 0 has 3,677,971 packages; with its own cuts (data): 35.0 MB (31,321 extremes) and 308.3 files (95,708).

## JTMetrics samples: unweighted cuts, as data

| Sample | Measure | Unweighted cut (extremes) |
|---|---|---|
| Fan-In > 0 | Lines (`loc`) | 208,992.3 (17) |
| Fan-In > 0 | Measured files (`n_files`) | 609.3 (24) |
| without Fan-In | Lines (`loc`) | 97,331.5 (3) |
| without Fan-In | Measured files (`n_files`) | 141.9 (12) |

By either measure: 81 in the sample with Fan-In > 0 and 13 in the sample without Fan-In.

## Group D: sensitivity and years

Backfilled extremes by size with the Q1 of the ratio: 684; with its Q3: 399. Backfilled extremes by year of creation: 2010: 1, 2011: 31, 2012: 36, 2013: 80, 2014: 125, 2015: 197, 2016: 231, 2017: 203, 2018: 12, 2024: 1.

## Download list: details

A: 40 packages in both draws; of the 20 largest, 1 by size and 2 by files came out in the draw; 95.9 GB unpacked, 443 of more than 50 MB; 415 with `latest` different from `latest_p2`. C: 6 in two controls, 0 in A. B: 16 names also in A or C; 13 shared pairs. URLs: original 5,553, swapped 603.

| Pass | Tarballs | GB unpacked | GB transferred (estimate) | Without size |
|---|---|---|---|---|
| main | 5,703 | 33.6 | 10.2 | 446 |
| final | 453 | 68.4 | 22.4 | 0 |

Aggregate ratios for the estimate: 0.302 under 50 MB and 0.327 over. Rows of the listing (A and C, from the profile): about 4,663,959, plus those of B.

## Own checks

| Check | Result | Detail |
|---|---|---|
| The figures match those of the plan | ok | all |
| One row per name-version pair, with a URL | ok | 6,156 pairs |
| A pair has a single URL | ok | 0 |
| Every package of the samples is in the population | ok | 0 outside |
| Sample positive: package_metrics has one row per package, with a name | ok | 2,284 packages, 0 names recovered |
| Sample zero: package_metrics has one row per package, with a name | ok | 400 packages, 0 names recovered |
| Backfilled: covered + not covered = missing | ok |  |
| Frames of the controls: rest = with a value − extremes by size or files | ok |  |
