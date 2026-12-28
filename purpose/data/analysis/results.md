# Package purpose

Generated: 2026-12-18 03:40:48

- Labels: Claude Opus 5.5, read from `purpose/data/labels_opus/labels.csv`.
- Packages: the JTMetrics sample of packages with external Fan-In > 0.
- The labeler read the description, keywords, selected package.json fields and README (cut at 8,000 characters) of each package, and quoted the evidence for every group it marked.
- A package can be in several groups; core_utilities and no_information go alone.
- `plugin_of` names the host a package extends; it is kept apart from the groups.
- Strata are simple random samples (unweighted); Fan-In > 0 (weighted) uses N_h / n_h.

## 1. Packages labeled

| Column | Packages | Name a host (plugin_of) | % naming a host |
|---|---|---|---|
| T1 (1 to 3) | 400 | 87 | 21.8% |
| T2 (4 to 18) | 398 | 122 | 30.7% |
| T3 (19 to 69) | 392 | 164 | 41.8% |
| T4 (70 to 206) | 378 | 159 | 42.1% |
| T5 (207 to 501) | 356 | 154 | 43.3% |
| T6 (502 or more) | 360 | 130 | 36.1% |
| Fan-In > 0 (weighted) | 2284 | 816 | 25.0% |

## 2. Purpose groups

Share of labeled packages in each group; a package can be in several.

| Group | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) |
|---|---|---|---|---|---|---|---|
| ui_graphics | 20.0% | 18.3% | 18.9% | 23.0% | 22.8% | 14.4% | 19.7% |
| network_server | 11.8% | 9.5% | 9.2% | 9.8% | 7.6% | 8.3% | 11.1% |
| service_client | 12.0% | 11.1% | 9.2% | 9.3% | 6.2% | 4.4% | 11.5% |
| data_content | 16.5% | 16.6% | 18.9% | 20.1% | 21.6% | 18.3% | 16.7% |
| core_utilities | 10.0% | 13.6% | 13.3% | 10.1% | 7.3% | 16.7% | 10.8% |
| system_terminal | 4.8% | 4.3% | 8.4% | 7.9% | 8.4% | 13.3% | 5.0% |
| dev_build | 9.5% | 11.1% | 8.7% | 10.8% | 12.6% | 13.3% | 9.8% |
| dev_quality | 3.8% | 4.8% | 6.4% | 5.8% | 5.6% | 5.8% | 4.1% |
| application | 1.0% | 6.0% | 1.3% | 0.3% | 0.0% | 1.7% | 1.9% |
| no_information | 14.8% | 8.8% | 6.9% | 5.3% | 8.1% | 4.2% | 13.0% |

![Purpose groups](figures/groups.png)

Number of groups marked in each package:

| Groups per package | T1 (1 to 3) | T2 (4 to 18) | T3 (19 to 69) | T4 (70 to 206) | T5 (207 to 501) | T6 (502 or more) | Fan-In > 0 (weighted) |
|---|---|---|---|---|---|---|---|
| 1 | 96.0% | 96.0% | 99.0% | 97.6% | 99.7% | 99.4% | 96.2% |
| 2 | 4.0% | 4.0% | 1.0% | 2.4% | 0.3% | 0.6% | 3.8% |
| 3 or more | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

## 3. Most common combinations

Fan-In > 0 (weighted).

| Groups | % of packages |
|---|---|
| ui_graphics | 18.4% |
| data_content | 16.7% |
| no_information | 13.0% |
| core_utilities | 10.8% |
| network_server | 9.9% |
| service_client | 9.4% |
| dev_build | 8.3% |
| system_terminal | 5.0% |
| dev_quality | 3.5% |
| application | 1.3% |

## 4. Hosts

The 15 tools or frameworks most often named in `plugin_of`; shares weighted by N_h / n_h.

| Host | Packages in the sample | % of packages naming a host | % of all packages |
|---|---|---|---|
| gulp | 22 | 3.1% | 0.8% |
| vue | 35 | 2.6% | 0.6% |
| postcss | 13 | 2.4% | 0.6% |
| eslint | 23 | 2.2% | 0.5% |
| express | 5 | 1.7% | 0.4% |
| react | 74 | 1.6% | 0.4% |
| koa | 8 | 1.6% | 0.4% |
| babel | 20 | 1.6% | 0.4% |
| jquery | 4 | 1.5% | 0.4% |
| webpack | 23 | 1.5% | 0.4% |
| winston | 6 | 1.0% | 0.3% |
| rollup | 11 | 1.0% | 0.3% |
| ember | 4 | 1.0% | 0.2% |
| cypress | 3 | 1.0% | 0.2% |
| connect | 4 | 0.9% | 0.2% |

## 5. Differences between strata

Chi-square test of each group against the strata (unweighted), with the Bonferroni correction for 10 tests and Cramér's V as effect size. 5 of 10 groups differ between strata.

| Group | Packages in the sample | Chi-square | p (Bonferroni) | Cramér's V | Differs |
|---|---|---|---|---|---|
| ui_graphics | 447 | 11.7 | 0.392 | 0.072 | no |
| network_server | 215 | 4.5 | 1.000 | 0.045 | no |
| service_client | 201 | 19.4 | 0.017 | 0.092 | yes |
| data_content | 425 | 5.0 | 1.000 | 0.047 | no |
| core_utilities | 270 | 19.4 | 0.016 | 0.092 | yes |
| system_terminal | 177 | 28.0 | < 0.001 | 0.111 | yes |
| dev_build | 250 | 6.1 | 1.000 | 0.052 | no |
| dev_quality | 122 | 3.5 | 1.000 | 0.039 | no |
| application | 40 | 55.4 | < 0.001 | 0.156 | yes |
| no_information | 185 | 36.3 | < 0.001 | 0.126 | yes |

## 6. Creation period of each group

Share of the packages of each group created in each period, weighted by N_h / n_h, with the number of packages in the sample in parentheses.

| Group | 2010–2014 | 2015–2017 | 2018–2020 | 2021–2023 | 2024–2026 |
|---|---|---|---|---|---|
| all | 13.1% (517) | 26.4% (694) | 22.7% (456) | 20.5% (315) | 17.3% (302) |
| ui_graphics | 2.8% (43) | 25.9% (162) | 32.7% (135) | 25.8% (82) | 12.8% (25) |
| network_server | 18.3% (64) | 22.3% (61) | 26.7% (39) | 17.3% (32) | 15.4% (19) |
| service_client | 7.3% (14) | 24.7% (41) | 18.9% (52) | 26.1% (47) | 23.1% (47) |
| data_content | 17.4% (136) | 27.6% (124) | 20.9% (68) | 20.2% (50) | 14.0% (47) |
| core_utilities | 29.5% (105) | 39.2% (95) | 14.4% (38) | 7.5% (13) | 9.4% (19) |
| system_terminal | 23.4% (65) | 29.7% (57) | 27.6% (31) | 13.8% (17) | 5.5% (7) |
| dev_build | 15.7% (66) | 31.1% (102) | 21.3% (45) | 21.0% (25) | 10.9% (12) |
| dev_quality | 15.5% (21) | 24.9% (45) | 35.1% (30) | 11.4% (16) | 13.1% (10) |
| application | 0.0% (0) | 19.2% (2) | 12.0% (2) | 2.4% (1) | 66.4% (35) |
| no_information | 1.9% (5) | 18.3% (19) | 15.0% (32) | 30.5% (42) | 34.4% (87) |

## 7. External Fan-In by purpose

Packages weighted by N_h / n_h. AUC is the probability that a package of the group has a higher external Fan-In than a package outside it; 0.5 means the group says nothing about Fan-In.

| Group | Packages in the sample | % of packages | Median Fan-In | Median Fan-In of the rest | AUC |
|---|---|---|---|---|---|
| all | 2284 | 100.0% | 1 | — | — |
| ui_graphics | 447 | 19.7% | 1 | 1 | 0.49 |
| network_server | 215 | 11.1% | 2 | 1 | 0.49 |
| service_client | 201 | 11.5% | 1 | 1 | 0.47 |
| data_content | 425 | 16.7% | 1 | 1 | 0.50 |
| core_utilities | 270 | 10.8% | 2 | 1 | 0.53 |
| system_terminal | 177 | 5.0% | 1 | 1 | 0.51 |
| dev_build | 250 | 9.8% | 2 | 1 | 0.56 |
| dev_quality | 122 | 4.1% | 2 | 1 | 0.53 |
| application | 40 | 1.9% | 8 | 1 | 0.70 |
| no_information | 185 | 13.0% | 1 | 2 | 0.41 |

## 8. Internal fan-in by purpose

Weighted medians of the internal fan-in sums (`jtmetrics/sample_internal_fan_in.py`). Sums grow with package size, so the number of files is shown; packages without classes or functions count as 0.

| Group | Packages in the sample | Files | File fan-in | Class fan-in | Function fan-in |
|---|---|---|---|---|---|
| all | 2284 | 4 | 1 | 0 | 2 |
| ui_graphics | 447 | 6 | 1 | 0 | 11 |
| network_server | 215 | 5 | 2 | 0 | 3 |
| service_client | 201 | 7 | 3 | 0 | 4 |
| data_content | 425 | 3 | 1 | 0 | 2 |
| core_utilities | 270 | 3 | 1 | 0 | 1 |
| system_terminal | 177 | 3 | 1 | 0 | 2 |
| dev_build | 250 | 6 | 3 | 0 | 2 |
| dev_quality | 122 | 5 | 2 | 0 | 1 |
| application | 40 | 6 | 3 | 0 | 0 |
| no_information | 185 | 2 | 0 | 0 | 0 |
