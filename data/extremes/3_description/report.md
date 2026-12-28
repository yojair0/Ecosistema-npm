# Point 3: the extreme packages

Exploratory and descriptive: explores the extreme packages (point 3); changes no decision.

Translated to English; rules and results unchanged (re-run verified).


## Definitions fixed before looking at the packages

What an extreme is, the file categories, the rules R1 to R4, the draws and the controls were fixed and frozen before any package was looked at, in [`../frozen_definitions.md`](../frozen_definitions.md) (sha256 `b08e70f08837…`). They are not repeated here; this report uses their terms (for example, "far extreme" and "backfilled (approximate size)"). Part 1 (the cuts and the download list) is in [`../1_definition/report.md`](../1_definition/report.md).

## Part 2. What they are made of

Streaming listing of the tarballs (nothing extracted or stored). Version `latest` of the profile in the draws A and the controls C; `latest_p2` (the one JTMetrics measured) in the samples. Only regular files count; the unit is the byte. Shares of packages carry a Wilson interval; in the samples they are unweighted. The extremes of Fan-In 0 and group D were not downloaded: they have no composition.

### 2.1 Coverage of the listing

| Group | In the list | Listed | Not listed |
|---|---|---|---|
| Extremes by size (draw) | 1,000 | 999 | not_found: 1 |
| Extremes by files (draw) | 1,000 | 998 | not_found: 2 |
| Far extremes by size, in the draw (data) | 0 | 0 | — |
| Far extremes by files, in the draw (data) | 68 | 68 | — |
| Sample with Fan-In > 0: extremes by lines | 25 | 25 | — |
| Sample with Fan-In > 0: extremes by measured files | 70 | 70 | — |
| Sample with Fan-In > 0: rest | 2,203 | 2,203 | — |
| Sample without Fan-In: extremes by lines | 3 | 3 | — |
| Sample without Fan-In: extremes by measured files | 12 | 12 | — |
| Sample without Fan-In: rest | 387 | 387 | — |
| Control: size neighbors | 500 | 498 | not_found: 2 |
| Control: file neighbors | 500 | 500 | — |
| Control: rest | 500 | 499 | not_found: 1 |

Listing against the profile (pairs whose version is the profile's `latest`, 5,455): the sum of the files equals `unpacked` in 100.0% (within 1%: 100.0%); the number of files equals `file_count` in 96.8% (within 1%: 97.0%). In the samples, the number of files equals `files_in_tarball` + `files_skipped` of the JTMetrics sample in 100.0% of 2,684.

### 2.2 Composition: share of the group's bytes

Bytes of each category over the bytes of the group. Abbreviations: 3rd p. = third-party; Tests = tests; Maps = source maps; Types = types; Minif. = minified; Bin. = binaries or wasm; Media = images, fonts and media; Data = data or translations; Docs = documentation and examples; Styles = styles; Code = code; Rep. builds = repeated builds; Other = other.

| Group | Packages | 3rd p. | Tests | Maps | Types | Minif. | Bin. | Media | Data | Docs | Styles | Code | Rep. builds | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Extremes by size (draw) | 999 | 5.3% | 1.6% | 11.5% | 2.1% | 1.3% | 21.2% | 7.4% | 12.3% | 2.6% | 1.0% | 15.1% | 2.3% | 16.4% |
| Extremes by files (draw) | 998 | 9.2% | 26.1% | 11.3% | 2.7% | 1.4% | 8.4% | 5.9% | 5.1% | 1.5% | 1.0% | 16.2% | 3.6% | 7.5% |
| Far extremes by size, in the draw (data) | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Far extremes by files, in the draw (data) | 68 | 12.7% | 62.0% | 2.6% | 2.0% | 0.2% | 1.1% | 2.2% | 1.8% | 0.4% | 0.1% | 7.6% | 3.2% | 4.1% |
| Sample with Fan-In > 0: extremes by lines | 25 | 1.0% | 10.6% | 25.3% | 16.2% | 1.8% | 1.3% | 0.5% | 0.9% | 0.8% | 0.5% | 30.3% | 10.7% | 0.1% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 1.3% | 15.5% | 19.4% | 11.4% | 2.2% | 1.3% | 3.2% | 2.4% | 2.7% | 0.8% | 29.4% | 9.3% | 1.1% |
| Sample with Fan-In > 0: rest | 2,203 | 2.0% | 4.1% | 16.5% | 4.5% | 3.2% | 12.6% | 11.2% | 4.7% | 4.0% | 1.4% | 21.4% | 4.1% | 10.0% |
| Sample without Fan-In: extremes by lines | 3 | 0.0% | 9.0% | 4.0% | 1.0% | 6.9% | 0.0% | 29.4% | 8.3% | 6.0% | 0.5% | 27.7% | 5.5% | 1.6% |
| Sample without Fan-In: extremes by measured files | 12 | 5.0% | 7.3% | 2.2% | 6.0% | 2.9% | 0.0% | 22.4% | 7.2% | 5.7% | 3.1% | 34.7% | 1.7% | 1.8% |
| Sample without Fan-In: rest | 387 | 0.1% | 1.4% | 8.1% | 1.4% | 0.4% | 8.5% | 51.4% | 1.1% | 2.8% | 2.1% | 16.1% | 2.6% | 4.1% |
| Control: size neighbors | 498 | 0.9% | 3.9% | 18.7% | 3.2% | 4.0% | 9.4% | 11.5% | 6.2% | 2.4% | 2.0% | 27.2% | 5.6% | 5.1% |
| Control: file neighbors | 500 | 0.6% | 7.8% | 15.3% | 5.5% | 2.3% | 3.7% | 11.1% | 10.1% | 5.7% | 1.6% | 29.7% | 4.2% | 2.3% |
| Control: rest | 499 | 0.0% | 2.1% | 17.5% | 6.9% | 4.9% | 7.2% | 4.1% | 5.7% | 3.4% | 0.9% | 30.4% | 10.2% | 6.7% |

In the draw of extremes by files, the largest package, `@chainsafe/eth2-spec-tests` (row 1 of table 2.7), holds 24.0% of the group's bytes, 100.0% of them in the category tests, so the share of tests in that row comes mostly from this one package. The same row without it, as data:

| Group | Packages | 3rd p. | Tests | Maps | Types | Minif. | Bin. | Media | Data | Docs | Styles | Code | Rep. builds | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Extremes by files (draw), without `@chainsafe/eth2-spec-tests` (data) | 997 | 12.2% | 2.7% | 14.9% | 3.6% | 1.9% | 11.0% | 7.8% | 6.7% | 2.0% | 1.4% | 21.3% | 4.7% | 9.9% |

![Composition](composition.png)

### 2.3 Composition: median per package

Median, among the packages of the group, of the share of their bytes in each category. The medians of a row do not add up to 100%.

| Group | Packages | 3rd p. | Tests | Maps | Types | Minif. | Bin. | Media | Data | Docs | Styles | Code | Rep. builds | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Extremes by size (draw) | 999 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.1% | 0.0% | 8.7% | 0.0% | 0.0% |
| Extremes by files (draw) | 998 | 0.0% | 0.0% | 5.4% | 4.5% | 0.0% | 0.0% | 0.0% | 0.0% | 0.3% | 0.0% | 26.5% | 0.0% | 0.1% |
| Far extremes by size, in the draw (data) | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Far extremes by files, in the draw (data) | 68 | 0.0% | 0.0% | 0.0% | 4.9% | 0.0% | 0.0% | 0.0% | 0.0% | 0.1% | 0.0% | 27.5% | 1.5% | 0.0% |
| Sample with Fan-In > 0: extremes by lines | 25 | 0.0% | 0.0% | 6.1% | 2.4% | 0.0% | 0.0% | 0.0% | 0.1% | 0.1% | 0.0% | 44.7% | 0.0% | 0.0% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 0.0% | 0.0% | 0.0% | 4.8% | 0.0% | 0.0% | 0.0% | 0.2% | 0.7% | 0.0% | 35.0% | 9.7% | 0.2% |
| Sample with Fan-In > 0: rest | 2,203 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 14.4% | 0.0% | 31.3% | 0.0% | 4.5% |
| Sample without Fan-In: extremes by lines | 3 | 0.0% | 0.0% | 0.0% | 0.7% | 15.7% | 0.0% | 0.0% | 5.9% | 0.2% | 0.0% | 29.0% | 0.0% | 0.0% |
| Sample without Fan-In: extremes by measured files | 12 | 0.0% | 0.0% | 0.0% | 8.0% | 0.0% | 0.0% | 0.0% | 0.1% | 1.6% | 0.0% | 38.6% | 1.1% | 0.3% |
| Sample without Fan-In: rest | 387 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 4.2% | 0.0% | 33.4% | 0.0% | 4.1% |
| Control: size neighbors | 498 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.3% | 0.0% | 17.2% | 0.0% | 0.1% |
| Control: file neighbors | 500 | 0.0% | 0.0% | 0.0% | 5.5% | 0.0% | 0.0% | 0.0% | 0.0% | 2.3% | 0.0% | 34.1% | 0.0% | 0.6% |
| Control: rest | 499 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 8.1% | 0.0% | 31.7% | 0.0% | 3.7% |

### 2.4 Heaviest category (% of packages)

| Group | Packages | 3rd p. | Tests | Maps | Types | Minif. | Bin. | Media | Data | Docs | Styles | Code | Rep. builds | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Extremes by size (draw) | 999 | 4.9% | 1.6% | 25.2% | 1.6% | 0.5% | 17.2% | 7.4% | 10.4% | 1.9% | 1.4% | 16.0% | 1.0% | 10.8% |
| Extremes by files (draw) | 998 | 4.9% | 3.0% | 25.2% | 7.8% | 0.5% | 2.5% | 4.2% | 5.1% | 2.0% | 0.7% | 37.4% | 3.5% | 3.2% |
| Far extremes by size, in the draw (data) | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| Far extremes by files, in the draw (data) | 68 | 14.7% | 2.9% | 8.8% | 7.4% | 0.0% | 0.0% | 7.4% | 5.9% | 2.9% | 0.0% | 36.8% | 8.8% | 4.4% |
| Sample with Fan-In > 0: extremes by lines | 25 | 0.0% | 4.0% | 32.0% | 4.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 60.0% | 0.0% | 0.0% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 0.0% | 1.4% | 21.4% | 4.3% | 0.0% | 0.0% | 2.9% | 4.3% | 4.3% | 0.0% | 54.3% | 2.9% | 4.3% |
| Sample with Fan-In > 0: rest | 2,203 | 0.3% | 6.4% | 11.6% | 2.8% | 0.6% | 1.0% | 2.0% | 2.0% | 22.7% | 0.5% | 41.8% | 1.4% | 6.8% |
| Sample without Fan-In: extremes by lines | 3 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 33.3% | 0.0% | 0.0% | 0.0% | 66.7% | 0.0% | 0.0% |
| Sample without Fan-In: extremes by measured files | 12 | 8.3% | 0.0% | 8.3% | 16.7% | 0.0% | 0.0% | 8.3% | 0.0% | 0.0% | 0.0% | 50.0% | 0.0% | 8.3% |
| Sample without Fan-In: rest | 387 | 0.5% | 3.6% | 11.6% | 1.3% | 0.0% | 1.8% | 2.6% | 4.9% | 8.8% | 1.8% | 47.5% | 1.0% | 14.5% |
| Control: size neighbors | 498 | 1.4% | 4.2% | 24.9% | 3.0% | 2.0% | 7.4% | 11.6% | 6.2% | 3.2% | 1.2% | 27.9% | 2.4% | 4.4% |
| Control: file neighbors | 500 | 0.4% | 5.4% | 17.4% | 5.0% | 0.8% | 0.6% | 5.6% | 3.8% | 6.2% | 1.4% | 47.8% | 2.0% | 3.6% |
| Control: rest | 499 | 0.0% | 3.4% | 12.8% | 3.6% | 1.0% | 1.2% | 4.4% | 3.8% | 14.4% | 0.4% | 42.7% | 1.6% | 10.6% |

### 2.5 Same module in multiple versions (% of packages)

Rules of section 5 of the definitions. "With `node_modules`" is data: it carries some copied dependency, in one or more versions.

| Group | Packages | R1, several builds | R1 with `src` | R1 build only | R2, versions in the name | R3, copies in 2 or more versions | With `node_modules` | R4, identical files (data) | Same module in multiple versions (R1, R2 or R3) |
|---|---|---|---|---|---|---|---|---|---|
| Extremes by size (draw) | 999 | 43.9% (40.9–47.0) | 11.9% (10.0–14.1) | 36.9% (34.0–40.0) | 13.8% (11.8–16.1) | 2.5% (1.7–3.7) | 5.1% (3.9–6.7) | 59.6% (56.5–62.6) | 56.6% (53.5–59.6) |
| Extremes by files (draw) | 998 | 56.0% (52.9–59.1) | 22.8% (20.3–25.6) | 41.8% (38.8–44.9) | 10.2% (8.5–12.3) | 1.6% (1.0–2.6) | 4.3% (3.2–5.8) | 77.0% (74.2–79.5) | 64.9% (61.9–67.8) |
| Far extremes by size, in the draw (data) | 0 | — | — | — | — | — | — | — | — |
| Far extremes by files, in the draw (data) | 68 | 63.2% (51.4–73.7) | 26.5% (17.4–38.0) | 48.5% (37.1–60.2) | 8.8% (4.1–17.9) | 10.3% (5.1–19.8) | 13.2% (7.1–23.3) | 83.8% (73.3–90.7) | 69.1% (57.4–78.8) |
| Sample with Fan-In > 0: extremes by lines | 25 | 68.0% (48.4–82.8) | 20.0% (8.9–39.1) | 64.0% (44.5–79.8) | 4.0% (0.7–19.5) | 0.0% (0.0–13.3) | 0.0% (0.0–13.3) | 72.0% (52.4–85.7) | 68.0% (48.4–82.8) |
| Sample with Fan-In > 0: extremes by measured files | 70 | 77.1% (66.0–85.4) | 32.9% (23.0–44.5) | 65.7% (54.0–75.8) | 5.7% (2.2–13.8) | 0.0% (0.0–5.2) | 2.9% (0.8–9.8) | 80.0% (69.2–87.7) | 80.0% (69.2–87.7) |
| Sample with Fan-In > 0: rest | 2,203 | 31.8% (29.9–33.7) | 10.4% (9.2–11.7) | 22.9% (21.2–24.7) | 0.4% (0.2–0.7) | 0.0% (0.0–0.2) | 0.1% (0.0–0.4) | 18.8% (17.2–20.5) | 32.0% (30.1–34.0) |
| Sample without Fan-In: extremes by lines | 3 | 100.0% (43.9–100.0) | 33.3% (6.1–79.2) | 100.0% (43.9–100.0) | 33.3% (6.1–79.2) | 0.0% (0.0–56.1) | 0.0% (0.0–56.1) | 66.7% (20.8–93.9) | 100.0% (43.9–100.0) |
| Sample without Fan-In: extremes by measured files | 12 | 91.7% (64.6–98.5) | 33.3% (13.8–60.9) | 66.7% (39.1–86.2) | 8.3% (1.5–35.4) | 0.0% (0.0–24.2) | 0.0% (0.0–24.2) | 75.0% (46.8–91.1) | 91.7% (64.6–98.5) |
| Sample without Fan-In: rest | 387 | 31.0% (26.6–35.8) | 8.5% (6.1–11.7) | 23.5% (19.6–28.0) | 0.8% (0.3–2.3) | 0.0% (0.0–1.0) | 0.5% (0.1–1.9) | 17.8% (14.3–22.0) | 31.8% (27.3–36.6) |
| Control: size neighbors | 498 | 51.0% (46.6–55.4) | 12.7% (10.0–15.9) | 43.4% (39.1–47.8) | 1.0% (0.4–2.3) | 0.0% (0.0–0.8) | 0.8% (0.3–2.0) | 40.8% (36.5–45.1) | 51.6% (47.2–56.0) |
| Control: file neighbors | 500 | 47.0% (42.7–51.4) | 21.8% (18.4–25.6) | 29.8% (26.0–34.0) | 0.4% (0.1–1.4) | 0.0% (0.0–0.8) | 2.0% (1.1–3.6) | 50.4% (46.0–54.8) | 47.2% (42.9–51.6) |
| Control: rest | 499 | 28.5% (24.7–32.6) | 10.2% (7.9–13.2) | 19.6% (16.4–23.4) | 0.2% (0.0–1.1) | 0.0% (0.0–0.8) | 0.0% (0.0–0.8) | 17.2% (14.2–20.8) | 28.7% (24.9–32.8) |

Redundant bytes: share of the group's total / median per package. They overlap, so they are not added up.

| Group | Packages | Repeated builds (R1) | Extra versions (R2) | Identical files (R4) |
|---|---|---|---|---|
| Extremes by size (draw) | 999 | 2.3% / 0.0% | 1.2% / 0.0% | 7.1% / 0.0% |
| Extremes by files (draw) | 998 | 3.6% / 0.0% | 0.3% / 0.0% | 13.0% / 0.4% |
| Far extremes by size, in the draw (data) | 0 | — / — | — / — | — / — |
| Far extremes by files, in the draw (data) | 68 | 3.2% / 1.5% | 0.5% / 0.0% | 24.2% / 2.9% |
| Sample with Fan-In > 0: extremes by lines | 25 | 10.7% / 0.0% | 0.0% / 0.0% | 1.8% / 0.1% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 9.3% / 9.7% | 0.0% / 0.0% | 4.4% / 0.3% |
| Sample with Fan-In > 0: rest | 2,203 | 4.1% / 0.0% | 0.6% / 0.0% | 5.4% / 0.0% |
| Sample without Fan-In: extremes by lines | 3 | 5.5% / 0.0% | 0.4% / 0.0% | 4.3% / 2.1% |
| Sample without Fan-In: extremes by measured files | 12 | 1.7% / 1.1% | 0.3% / 0.0% | 5.2% / 1.4% |
| Sample without Fan-In: rest | 387 | 2.6% / 0.0% | 0.1% / 0.0% | 0.7% / 0.0% |
| Control: size neighbors | 498 | 5.6% / 0.0% | 0.3% / 0.0% | 2.0% / 0.0% |
| Control: file neighbors | 500 | 4.2% / 0.0% | 0.0% / 0.0% | 1.9% / 0.0% |
| Control: rest | 499 | 10.2% / 0.0% | 0.0% / 0.0% | 2.0% / 0.0% |

### 2.6 The samples: columns of the JTMetrics sample (data)

Median (Q1–Q3) per package, from its `sample.csv`.

| Group | Packages | Files in the tarball | Measurable lines | `.d.ts` lines | `.min.js` lines | Files in `node_modules` |
|---|---|---|---|---|---|---|
| Sample with Fan-In > 0: extremes by lines | 25 | 1,187 (105–3,017) | 221,857 (177,312–307,491) | 11,184 (1,002–170,996) | 0 (0–3) | 0 (0–0) |
| Sample with Fan-In > 0: extremes by measured files | 70 | 830 (484–1,974) | 39,865 (16,872–84,292) | 4,608 (1,038–11,038) | 0 (0–1) | 0 (0–0) |
| Sample with Fan-In > 0: rest | 2,203 | 11 (6–28) | 389 (84–1,642) | 0 (0–132) | 0 (0–0) | 0 (0–0) |
| Sample without Fan-In: extremes by lines | 3 | 1,865 (941–3,657) | 313,817 (305,236–360,274) | 6,121 (3,060–11,296) | 1 (0–2) | 0 (0–0) |
| Sample without Fan-In: extremes by measured files | 12 | 570 (345–886) | 25,545 (8,325–69,263) | 2,300 (1,147–5,844) | 0 (0–0) | 0 (0–0) |
| Sample without Fan-In: rest | 387 | 10 (5–26) | 245 (58–912) | 0 (0–77) | 0 (0–0) | 0 (0–0) |

### 2.7 The 20 largest by size

One by one; they count in the estimates above only if they came out in the draw. Publishing accounts as labels.

| Package | Size (MB) | In the draw | Composition (3 largest) | Rules | Same module | Account |
|---|---|---|---|---|---|---|
| @chainsafe/eth2-spec-tests | 5,963.6 |  | Tests 100% | R4 | no | X2920 |
| flbot | 1,058.4 |  | Data 100% | R4 | no | X5796 |
| @morpheme/ui | 1,021.4 |  | 3rd p. 99% | R1, R4 | yes | X2424 |
| crate-core | 862.1 |  | 3rd p. 100% | R3, R4 | yes | X2074 |
| dolphin888 | 757.7 |  | Bin. 53%, Other 25%, Tests 10% | R4 | no | X1535 |
| solid-iconify | 693.8 |  | Code 50%, Rep. builds 49%, Types 2% | R1 | yes | X14232 |
| rm-point-cloud-calculation-napi | 690.8 |  | Bin. 100% | — | no | X3206 |
| realm | 678.1 |  | Bin. 96%, Other 4% | R1, R4 | yes | X3180 |
| monocdk | 671.5 |  | Data 54%, Code 21%, Other 14% | R1, R2, R4 | yes | X28 |
| fusionmaps | 649.1 |  | Code 55%, Rep. builds 45% | R1 | yes | X10028 |
| @commonalityco/studio | 609.7 |  | Other 89%, Bin. 10%, Code 1% | R4 | no | X4101 |
| cdict_query | 591.4 | yes | Data 100% | — | no | X7419 |
| quirkbot-avr-gcc | 581.6 |  | Other 64%, Bin. 36% | R4 | no | X648 |
| @cdktn/provider-datadog | 554.9 |  | Code 61%, Other 30%, Types 9% | — | no | A |
| kuzu | 524.7 |  | Data 53%, Bin. 20%, Other 17% | R1, R4 | yes | X2707 |
| hyperswitch-prism | 519.4 |  | Bin. 98%, Code 2% | — | no | A |
| @sencha/eslint-plugin-extjs | 518.4 |  | Data 100% | R2, R4 | yes | X1646 |
| ryugraph | 508.2 |  | Data 55%, Bin. 20%, Other 12% | R1, R4 | yes | X11437 |
| @iconify/json | 502.2 |  | Data 100% | R1, R4 | yes | X10 |
| lbug | 488.8 |  | Data 57%, Bin. 16%, Other 13% | R1, R4 | yes | A |

### 2.8 The 20 with the most files

| Package | Files | In the draw | Composition (3 largest) | Rules | Same module | Account |
|---|---|---|---|---|---|---|
| @ricons/material | 63,344 |  | Rep. builds 47%, Code 27%, Types 26% | R1, R4 | yes | X91 |
| @vicons/material | 63,344 |  | Rep. builds 48%, Code 26%, Types 25% | R1, R4 | yes | X91 |
| minecraft-assets | 62,683 |  | Media 51%, Data 49% | R2, R4 | yes | A |
| @ricons/fluent | 60,434 |  | Rep. builds 49%, Code 28%, Types 22% | R1, R4 | yes | X91 |
| @vicons/fluent | 60,434 |  | Rep. builds 50%, Code 27%, Types 22% | R1, R4 | yes | X91 |
| @ui-vts/icons-angular | 59,633 |  | Maps 42%, Code 41%, Rep. builds 16% | R1, R4 | yes | X13907 |
| iconista | 57,055 |  | Code 85%, Types 14% | R1, R4 | yes | X207 |
| promise-cache-decorator | 55,935 |  | 3rd p. 100% | R2, R3, R4 | yes | X4589 |
| @react-icons/all-files | 53,891 |  | Code 48%, Rep. builds 47%, Types 5% | R1, R4 | yes | X8840 |
| @chainsafe/eth2-spec-tests | 53,581 | yes | Tests 100% | R4 | no | X2920 |
| alchemy | 52,345 |  | Code 34%, Maps 26%, Rep. builds 23% | R1, R4 | yes | A |
| cna-template | 47,424 | yes | 3rd p. 100% | R2, R3, R4 | yes | X1262 |
| @fluentui/react-icons | 47,238 |  | Code 73%, Media 13%, Types 12% | R4 | no | X64 |
| mh-nodejs-sdk | 45,564 |  | 3rd p. 100% | R3, R4 | yes | X9789 |
| @blueprintjs/icons | 44,077 |  | Rep. builds 39%, Code 18%, Maps 17% | R1, R4 | yes | X121 |
| @salutejs/plasma-icons | 43,787 |  | Code 53%, Rep. builds 42%, Types 5% | R1, R4 | yes | A |
| @mui/icons-material | 43,010 |  | Code 56%, Rep. builds 32%, Types 11% | R1, R4 | yes | A |
| iso3166-2-db | 42,268 |  | Data 100% | R4 | no | X162 |
| scu-web-components | 42,100 |  | Data 68%, Styles 14%, Bin. 8% | R1, R4 | yes | X12269 |
| blackteaufuk2024 | 39,189 |  | 3rd p. 100% | R1, R2, R3, R4 | yes | X13626 |

The 20 largest of each sample, by lines and by measured files, with their composition, are in `top_samples.csv`.

## Part 3. Where they are

Each group of extremes is compared with the rest of its population. Strata of the team ("6 tramos, con pico", from 1, 4, 19, 70, 207, 502, with the external Fan-In); use with the v2 definition (outside its family: internal if only its own publishing account uses it). The backfilled packages (group D) are shown apart and in the rows "with backfilled". Intervals are 95% Wilson intervals and assume independent packages; packages of the same publishing account are not independent, so the real intervals are wider.

### 3.1 Family, year, flags and MAL-ID (external Fan-In > 0)

| Group | Packages | With family | Created in 2024 | Median year | Flagged by v1 | With MAL-ID |
|---|---|---|---|---|---|---|
| Extremes by size | 5,425 | 39.0% (37.8–40.3) | 10.5% (9.7–11.4) | 2022 | 0.7% (0.5–1.0) | 0.3% (0.2–0.5) |
| Not extreme by size (with a value) | 311,434 | 31.5% (31.3–31.6) | 14.4% (14.3–14.5) | 2021 | 3.5% (3.4–3.5) | 0.2% (0.2–0.3) |
| Extremes by files | 9,956 | 50.8% (49.8–51.7) | 10.6% (10.0–11.2) | 2022 | 0.2% (0.2–0.3) | 0.5% (0.4–0.7) |
| Not extreme by files (with a value) | 306,903 | 31.0% (30.8–31.1) | 14.4% (14.3–14.6) | 2021 | 3.5% (3.5–3.6) | 0.2% (0.2–0.3) |
| Extremes by Fan-In | 22,500 | 22.8% (22.3–23.4) | 16.6% (16.2–17.1) | 2017 | 5.7% (5.5–6.1) | 0.8% (0.6–0.9) |
| Not extreme by Fan-In | 379,826 | 25.5% (25.4–25.6) | 11.0% (10.9–11.1) | 2020 | 2.6% (2.5–2.6) | 0.2% (0.1–0.2) |
| By size or files, without backfilled | 12,841 | 46.7% (45.9–47.6) | 10.4% (9.9–10.9) | 2022 | 0.4% (0.3–0.6) | 0.5% (0.4–0.6) |
| By size or files, with backfilled | 13,758 | 43.8% (43.0–44.7) | 9.7% (9.2–10.2) | 2021 | 0.4% (0.3–0.6) | 0.4% (0.3–0.6) |
| Backfilled: by size (approximate) | 542 | 2.2% (1.3–3.8) | 0.0% (0.0–0.7) | 2016 | 0.6% (0.2–1.6) | 0.0% (0.0–0.7) |
| Backfilled: by files | 564 | 3.2% (2.0–5.0) | 0.2% (0.0–1.0) | 2015 | 0.2% (0.0–1.0) | 0.2% (0.0–1.0) |
| Far extremes by size (data) | 1 | 100.0% (20.7–100.0) | 0.0% (0.0–79.3) | 2019 | 0.0% (0.0–79.3) | 0.0% (0.0–79.3) |
| Far extremes by files (data) | 655 | 50.4% (46.6–54.2) | 9.6% (7.6–12.1) | 2021 | 0.6% (0.2–1.6) | 0.6% (0.2–1.6) |
| Far extremes by Fan-In (data) | 5,819 | 16.7% (15.8–17.7) | 18.4% (17.4–19.4) | 2016 | 6.4% (5.8–7.1) | 1.3% (1.0–1.6) |

### 3.2 Stratum (% of the group)

| Group | Packages | Stratum 1 | Stratum 2 | Stratum 3 | Stratum 4 | Stratum 5 | Stratum 6 |
|---|---|---|---|---|---|---|---|
| Extremes by size | 5,425 | 74.9% | 15.2% | 5.1% | 2.2% | 0.9% | 1.8% |
| Not extreme by size (with a value) | 311,434 | 72.4% | 18.8% | 5.0% | 1.9% | 0.9% | 1.0% |
| Extremes by files | 9,956 | 67.9% | 19.0% | 6.9% | 3.0% | 1.2% | 2.0% |
| Not extreme by files (with a value) | 306,903 | 72.6% | 18.7% | 5.0% | 1.8% | 0.9% | 1.0% |
| Extremes by Fan-In | 22,500 | 0.0% | 0.0% | 39.7% | 30.4% | 14.2% | 15.8% |
| Not extreme by Fan-In | 379,826 | 78.0% | 19.4% | 2.6% | 0.0% | 0.0% | 0.0% |
| By size or files, without backfilled | 12,841 | 69.8% | 18.1% | 6.3% | 2.7% | 1.1% | 2.0% |
| By size or files, with backfilled | 13,758 | 70.6% | 17.9% | 6.0% | 2.6% | 1.1% | 1.8% |
| Backfilled: by size (approximate) | 542 | 84.7% | 13.8% | 0.9% | 0.4% | 0.2% | 0.0% |
| Backfilled: by files | 564 | 77.5% | 17.9% | 2.8% | 1.1% | 0.5% | 0.2% |
| Far extremes by size (data) | 1 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| Far extremes by files (data) | 655 | 59.5% | 22.0% | 10.8% | 4.7% | 1.1% | 1.8% |
| Far extremes by Fan-In (data) | 5,819 | 0.0% | 0.0% | 0.0% | 0.0% | 39.1% | 60.9% |
| Sample with Fan-In > 0: extremes by lines | 25 | 16.0% | 16.0% | 12.0% | 24.0% | 4.0% | 28.0% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 18.6% | 5.7% | 15.7% | 20.0% | 14.3% | 25.7% |
| Sample with Fan-In > 0: rest | 2,203 | 17.5% | 17.7% | 17.2% | 16.4% | 15.7% | 15.4% |

### 3.3 Use, with the v2 definition (% of the group)

| Group | Packages | External | Internal | Unknown | External Fan-In within A = 0 |
|---|---|---|---|---|---|
| Extremes by size | 5,425 | 53.5% | 44.1% | 0.2% | 2.2% |
| Not extreme by size (with a value) | 311,434 | 49.7% | 48.0% | 0.2% | 2.1% |
| Extremes by files | 9,956 | 59.0% | 38.5% | 0.2% | 2.3% |
| Not extreme by files (with a value) | 306,903 | 49.5% | 48.2% | 0.2% | 2.1% |
| Extremes by Fan-In | 22,500 | 95.4% | 2.7% | 0.2% | 1.8% |
| Not extreme by Fan-In | 379,826 | 47.0% | 50.5% | 0.5% | 2.0% |
| By size or files, without backfilled | 12,841 | 58.2% | 39.4% | 0.2% | 2.2% |
| By size or files, with backfilled | 13,758 | 57.8% | 39.9% | 0.3% | 2.1% |
| Backfilled: by size (approximate) | 542 | 48.5% | 49.6% | 1.8% | 0.0% |
| Backfilled: by files | 564 | 52.3% | 45.0% | 2.7% | 0.0% |
| Far extremes by size (data) | 1 | 100.0% | 0.0% | 0.0% | 0.0% |
| Far extremes by files (data) | 655 | 74.7% | 23.4% | 0.0% | 2.0% |
| Far extremes by Fan-In (data) | 5,819 | 98.0% | 1.2% | 0.0% | 0.7% |
| Sample with Fan-In > 0: extremes by lines | 25 | 96.0% | 4.0% | 0.0% | 0.0% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 87.1% | 11.4% | 0.0% | 1.4% |
| Sample with Fan-In > 0: rest | 2,203 | 84.0% | 14.7% | 0.2% | 1.1% |

### 3.4 Publishing accounts

Accounts from acc_3c, acc_2c, acc_zero, acc_v2, acc_ext. The labels X1, X2… belong to this analysis; account A is x3's. 977 packages with Fan-In > 0 answered without `_npmUser` (not observable).

| Group | Packages | With an observed account | Account A (of those with an account) | Distinct accounts | The largest | The 10 largest | Accounts with 10 or more | Packages in those accounts |
|---|---|---|---|---|---|---|---|---|
| Extremes by size | 5,425 | 100.0% (99.9–100.0) | 13.5% (12.7–14.5) | 3,596 | A: 13.5% | 17.5% | 20 | 19.7% |
| Not extreme by size (with a value) | 311,434 | 99.3% (99.2–99.3) | 8.6% (8.5–8.7) | 99,199 | A: 8.6% | 10.6% | 4,168 | 44.9% |
| Extremes by files | 9,956 | 99.9% (99.9–100.0) | 17.5% (16.8–18.3) | 5,828 | A: 17.5% | 22.4% | 38 | 26.4% |
| Not extreme by files (with a value) | 306,903 | 99.3% (99.2–99.3) | 8.4% (8.3–8.5) | 98,311 | A: 8.4% | 10.4% | 4,119 | 44.6% |
| Extremes by Fan-In | 22,500 | 99.9% (99.8–99.9) | 14.4% (13.9–14.9) | 7,741 | A: 14.4% | 21.8% | 290 | 46.5% |
| Not extreme by Fan-In | 379,826 | 99.0% (98.9–99.0) | 6.4% (6.3–6.5) | 117,156 | A: 6.4% | 8.0% | 5,486 | 45.6% |
| By size or files, without backfilled | 12,841 | 99.9% (99.9–100.0) | 16.7% (16.1–17.4) | 7,436 | A: 16.7% | 20.8% | 62 | 26.6% |
| By size or files, with backfilled | 13,758 | 99.9% (99.8–99.9) | 15.6% (15.0–16.2) | 8,112 | A: 15.6% | 19.5% | 63 | 25.1% |
| Backfilled: by size (approximate) | 542 | 98.9% (97.6–99.5) | 0.0% (0.0–0.7) | 447 | X32: 7.3% | 13.2% | 1 | 7.3% |
| Backfilled: by files | 564 | 98.6% (97.2–99.3) | 0.0% (0.0–0.7) | 458 | X32: 7.2% | 13.3% | 1 | 7.2% |
| Far extremes by size (data) | 1 | 100.0% (20.7–100.0) | 0.0% (0.0–79.3) | 1 | X2920: 100.0% | 100.0% | 0 | 0.0% |
| Far extremes by files (data) | 655 | 100.0% (99.4–100.0) | 21.8% (18.8–25.2) | 387 | A: 21.8% | 35.9% | 4 | 29.6% |
| Far extremes by Fan-In (data) | 5,819 | 100.0% (99.9–100.0) | 17.3% (16.3–18.3) | 2,087 | A: 17.3% | 31.6% | 70 | 48.0% |

### 3.5 Comparison: Fan-In 0, with the same cuts

| Group | Packages | With family | Created in 2024 | Median year | Flagged by v1 | With MAL-ID |
|---|---|---|---|---|---|---|
| Fan-In 0: extremes by size | 53,293 | 34.5% (34.1–34.9) | 14.0% (13.7–14.3) | 2024 | 0.2% (0.1–0.2) | 0.2% (0.2–0.3) |
| Fan-In 0: extremes by files | 70,728 | 46.5% (46.1–46.9) | 12.5% (12.3–12.8) | 2024 | 0.0% (0.0–0.0) | 0.2% (0.2–0.2) |
| Fan-In 0: not extreme (with a value) | 3,178,269 | 37.8% (37.7–37.8) | 17.4% (17.3–17.4) | 2023 | 0.6% (0.6–0.6) | 1.5% (1.5–1.5) |

| Group | Packages | With an observed account | Account A (of those with an account) | Distinct accounts | The largest | The 10 largest | Accounts with 10 or more | Packages in those accounts |
|---|---|---|---|---|---|---|---|---|
| Fan-In 0: extremes by size | 53,293 | 62.0% (61.6–62.4) | 5.9% (5.6–6.1) | 23,333 | A: 5.9% | 9.1% | 84 | 13.0% |
| Fan-In 0: extremes by files | 70,728 | 76.5% (76.2–76.8) | 8.0% (7.7–8.2) | 33,948 | A: 8.0% | 12.8% | 162 | 18.9% |
| Fan-In 0: not extreme (with a value) | 3,178,269 | 64.3% (64.2–64.3) | 4.2% (4.2–4.2) | 633,026 | A: 4.2% | 6.7% | 25,561 | 44.7% |

A package with Fan-In 0 has an observed account if it is a dependent of G3 or of G1 (3c and 2c) or if it is in one of the samples; the others were not downloaded. The coverage is the one in the table.

### 3.6 Extremes of the JTMetrics samples (unweighted)

| Group | Packages | With family | Created in 2024 | Median year | Flagged by v1 | With MAL-ID |
|---|---|---|---|---|---|---|
| Sample with Fan-In > 0: extremes by lines | 25 | 28.0% (14.3–47.6) | 16.0% (6.4–34.7) | 2020 | 0.0% (0.0–13.3) | 0.0% (0.0–13.3) |
| Sample with Fan-In > 0: extremes by measured files | 70 | 35.7% (25.5–47.4) | 7.1% (3.1–15.7) | 2020 | 0.0% (0.0–5.2) | 1.4% (0.3–7.7) |
| Sample with Fan-In > 0: rest | 2,203 | 18.9% (17.3–20.6) | 9.3% (8.2–10.6) | 2017 | 3.5% (2.8–4.4) | 0.4% (0.2–0.7) |
| Sample without Fan-In: extremes by lines | 3 | 33.3% (6.1–79.2) | 0.0% (0.0–56.1) | 2021 | 0.0% (0.0–56.1) | 0.0% (0.0–56.1) |
| Sample without Fan-In: extremes by measured files | 12 | 41.7% (19.3–68.0) | 25.0% (8.9–53.2) | 2024.5 | 0.0% (0.0–24.2) | 0.0% (0.0–24.2) |
| Sample without Fan-In: rest | 387 | 28.9% (24.6–33.6) | 15.0% (11.8–18.9) | 2022 | 0.8% (0.3–2.3) | 1.3% (0.6–3.0) |

| Group | Packages | With an observed account | Account A (of those with an account) | Distinct accounts | The largest | The 10 largest | Accounts with 10 or more | Packages in those accounts |
|---|---|---|---|---|---|---|---|---|
| Sample with Fan-In > 0: extremes by lines | 25 | 100.0% (86.7–100.0) | 44.0% (26.7–62.9) | 14 | A: 44.0% | 84.0% | 1 | 44.0% |
| Sample with Fan-In > 0: extremes by measured files | 70 | 100.0% (94.8–100.0) | 30.0% (20.5–41.5) | 49 | A: 30.0% | 44.3% | 1 | 30.0% |
| Sample with Fan-In > 0: rest | 2,203 | 99.9% (99.6–100.0) | 11.5% (10.2–12.9) | 1,528 | A: 11.5% | 18.6% | 7 | 17.5% |
| Sample without Fan-In: extremes by lines | 3 | 100.0% (43.9–100.0) | 0.0% (0.0–56.1) | 3 | X29140: 33.3% | 100.0% | 0 | 0.0% |
| Sample without Fan-In: extremes by measured files | 12 | 100.0% (75.8–100.0) | 8.3% (1.5–35.4) | 12 | A: 8.3% | 83.3% | 0 | 0.0% |
| Sample without Fan-In: rest | 387 | 100.0% (99.0–100.0) | 4.4% (2.8–6.9) | 370 | A: 4.4% | 7.0% | 1 | 4.4% |

### 3.7 The publishing accounts with the most extremes (Fan-In > 0)

| Account | Size | Files | Fan-In | Backf. size | Backf. files | Total |
|---|---|---|---|---|---|---|
| A | 734 | 1,745 | 3,233 | 0 | 0 | 5,028 |
| X1 | 0 | 2 | 483 | 0 | 1 | 484 |
| X2 | 0 | 2 | 226 | 0 | 0 | 227 |
| X3 | 0 | 1 | 202 | 0 | 0 | 202 |
| X4 | 0 | 3 | 166 | 0 | 1 | 167 |
| X5 | 32 | 88 | 89 | 0 | 0 | 165 |
| X6 | 31 | 0 | 139 | 0 | 0 | 139 |
| X7 | 16 | 20 | 124 | 0 | 0 | 133 |
| X8 | 0 | 0 | 131 | 0 | 0 | 131 |
| X9 | 1 | 46 | 85 | 0 | 0 | 117 |
| X10 | 3 | 75 | 23 | 0 | 0 | 100 |
| X11 | 3 | 6 | 93 | 0 | 0 | 96 |
| X12 | 0 | 0 | 94 | 0 | 0 | 94 |
| X13 | 0 | 0 | 80 | 0 | 2 | 82 |
| X14 | 0 | 0 | 74 | 0 | 0 | 74 |
| X15 | 0 | 0 | 73 | 0 | 0 | 73 |
| X16 | 0 | 72 | 1 | 0 | 0 | 73 |
| X17 | 2 | 3 | 69 | 0 | 0 | 72 |
| X18 | 0 | 69 | 1 | 0 | 0 | 70 |
| X19 | 0 | 0 | 69 | 0 | 0 | 69 |

A package can be extreme by more than one measure; the total counts distinct packages.

## Part 4. The ones with the most Fan-In

Extremes by external Fan-In (above the cut of the frozen definitions), against their neighbors (Fan-In 4 up to the cut) and the rest (1 to 3). The size and files of the packages without a value in the profile (almost all from before 2018) are the backfilled ones from 3a and 2a; the size is approximate.

### 4.1 Profile: median (Q1–Q3)

| Group | Packages | Age (years) | Versions | Maintainers | Size (MB) | Files | Without size / approximate |
|---|---|---|---|---|---|---|---|
| Extremes by Fan-In | 22,500 | 8.8 (4.7–11.4) | 24 (6–76) | 1 (1–3) | 0.04 (0.01–0.25) | 13 (6–34) | 0 / 2,618 |
| Neighbors (Fan-In 4 up to the cut) | 83,399 | 7.4 (3.6–10.2) | 13 (4–39) | 1 (1–2) | 0.04 (0.01–0.20) | 13 (7–31) | 26 / 15,863 |
| Rest (Fan-In 1 to 3) | 296,427 | 6.3 (2.9–9.3) | 6 (2–18) | 1 (1–1) | 0.04 (0.01–0.17) | 11 (6–27) | 1,279 / 65,681 |
| Far extremes by Fan-In (data) | 5,819 | 9.8 (5.4–12.1) | 30 (8–89) | 1 (1–3) | 0.05 (0.02–0.27) | 13 (6–32) | 0 / 448 |

### 4.2 Who uses them

Parts of x3 with families, over the dependents in A: share of the total Fan-In / median per package. Use with the v2 definition.

| Group | Packages | With dependents in A | Same family | Same author outside | Others | Unknown | External | Internal | Unknown | External Fan-In within A = 0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Extremes by Fan-In | 22,500 | 22,105 | 0.6% / 0.0% | 3.8% / 0.2% | 95.4% / 98.9% | 0.3% / 0.0% | 95.4% | 2.7% | 0.2% | 1.8% |
| Neighbors (Fan-In 4 up to the cut) | 83,399 | 83,258 | 9.8% / 0.0% | 21.2% / 0.0% | 68.4% / 87.5% | 0.6% / 0.0% | 82.5% | 16.9% | 0.4% | 0.2% |
| Rest (Fan-In 1 to 3) | 296,427 | 289,661 | 25.1% / 0.0% | 45.5% / 100.0% | 28.9% / 0.0% | 0.4% / 0.0% | 37.0% | 60.0% | 0.5% | 2.5% |
| Far extremes by Fan-In (data) | 5,819 | 5,776 | 0.2% / 0.0% | 3.2% / 0.2% | 96.3% / 99.5% | 0.3% / 0.1% | 98.0% | 1.2% | 0.0% | 0.7% |

### 4.3 Fan-In counted only with dependents in A

Ratio external Fan-In within A / external Fan-In (median and % below half); how many stop being extremes (or become extremes) with the same cut; how many move down a stratum (including those left at 0); how many are left with external Fan-In within A = 0; and what the family adds (`fan_in` − `fan_in_external`: median / % of packages with some / share of the total Fan-In).

| Group | Packages | Median ratio | Below half | Stop (or start) being extremes | Move down a stratum | Within A = 0 | Family adds |
|---|---|---|---|---|---|---|---|
| Extremes by Fan-In | 22,500 | 0.982 | 5.4% | 1,449 | 1,617 | 398 | 0 / 13.3% / 0.6% |
| Neighbors (Fan-In 4 up to the cut) | 83,399 | 1.000 | 0.8% | 0 | 2,490 | 160 | 0 / 13.8% / 9.6% |
| Rest (Fan-In 1 to 3) | 296,427 | 1.000 | 2.6% | 0 | 7,518 | 7,518 | 0 / 11.5% / 24.7% |
| Far extremes by Fan-In (data) | 5,819 | 0.980 | 4.8% | 184 | 334 | 43 | 0 / 9.2% / 0.2% |

### 4.4 Dependents flagged by v1 and identical sets

Share of the clean Fan-In that comes from dependents flagged by v1 (`05_fanin`: total / median per package / % with any); % that shares exactly its set of dependents with another package (S2 ≥ 2); and % flagged by v1 itself. Data, without a reading.

| Group | With clean Fan-In | Of the total | Median | With any | S2 ≥ 2 | Flagged by v1 |
|---|---|---|---|---|---|---|
| Extremes by Fan-In | 22,105 | 3.71% | 0.00% | 15.2% | 3.0% (2.8–3.2) | 5.7% (5.5–6.1) |
| Neighbors (Fan-In 4 up to the cut) | 83,258 | 7.57% | 0.00% | 9.0% | 4.8% (4.6–4.9) | 8.0% (7.8–8.2) |
| Rest (Fan-In 1 to 3) | 289,661 | 0.71% | 0.00% | 1.1% | 29.3% (29.1–29.4) | 1.0% (1.0–1.1) |
| Far extremes by Fan-In (data) | 5,776 | 3.66% | 0.00% | 33.5% | 5.7% (5.2–6.4) | 6.4% (5.8–7.1) |

### 4.5 JTMetrics metrics of those in the sample

1,276 Fan-In extremes are in the sample with Fan-In > 0 (by stratum: 3: 182, 4: 378, 5: 356, 6: 360). Medians weighted with N_h/n_h (packages in parentheses); the structural ones, with the filters of v2.

| Metric | Filter | Extremes | Rest of the sample |
|---|---|---|---|
| Lines (`loc`) | all | 473.22 (1,276) | 300.00 (1,008) |
| Measured files (`n_files`) | all | 3.00 (1,276) | 4.00 (1,008) |
| Edges per file | 2 or more files | 0.56 (910) | 0.50 (799) |
| % coupled files | 2 or more files | 83.24 (910) | 80.00 (799) |
| Mean instability | with internal edges (`edges_per_file` > 0) | 0.50 (690) | 0.50 (617) |
| Median centrality | 2 or more files | 0.04 (910) | 0.05 (799) |

**No clear difference.** The weighted medians mix strata: the Fan-In extremes of the sample are in strata 3 to 6 and the rest in strata 1 to 3, so the difference in the table above cannot be attributed to being an extreme. The only stratum with both groups is 3:

| Stratum | Metric | Filter | Extremes | Rest |
|---|---|---|---|---|
| Stratum 3 | Lines (`loc`) | all | 405.50 (182) | 443.50 (210) |
| Stratum 3 | Measured files (`n_files`) | all | 3.00 (182) | 4.00 (210) |
| Stratum 3 | Edges per file | 2 or more files | 0.50 (123) | 0.50 (163) |
| Stratum 3 | % coupled files | 2 or more files | 81.25 (123) | 80.00 (163) |
| Stratum 3 | Mean instability | with internal edges (`edges_per_file` > 0) | 0.50 (95) | 0.50 (127) |
| Stratum 3 | Median centrality | 2 or more files | 0.04 (123) | 0.05 (163) |

By stratum, unweighted (extremes / rest, with packages in parentheses):

| Metric | Stratum 1 | Stratum 2 | Stratum 3 | Stratum 4 | Stratum 5 | Stratum 6 |
|---|---|---|---|---|---|---|
| Lines (`loc`) | — (0) / 288.50 (400) | — (0) / 367.00 (398) | 405.50 (182) / 443.50 (210) | 570.50 (378) / — (0) | 476.50 (356) / — (0) | 501.00 (360) / — (0) |
| Measured files (`n_files`) | — (0) / 4.00 (400) | — (0) / 4.00 (398) | 3.00 (182) / 4.00 (210) | 3.50 (378) / — (0) | 3.00 (356) / — (0) | 3.00 (360) / — (0) |
| Edges per file | — (0) / 0.50 (309) | — (0) / 0.50 (327) | 0.50 (123) / 0.50 (163) | 0.62 (287) / — (0) | 0.50 (255) / — (0) | 0.75 (245) / — (0) |
| % coupled files | — (0) / 80.00 (309) | — (0) / 78.79 (327) | 81.25 (123) / 80.00 (163) | 84.44 (287) / — (0) | 75.00 (255) / — (0) | 84.61 (245) / — (0) |
| Mean instability | — (0) / 0.50 (233) | — (0) / 0.50 (257) | 0.50 (95) / 0.50 (127) | 0.50 (220) / — (0) | 0.50 (185) / — (0) | 0.50 (190) / — (0) |
| Median centrality | — (0) / 0.04 (309) | — (0) / 0.05 (327) | 0.04 (123) / 0.05 (163) | 0.04 (287) / — (0) | 0.03 (255) / — (0) | 0.03 (245) / — (0) |

### 4.6 The 50 with the most external Fan-In

≈: approximate size. Publishing accounts as labels (A is x3's). Lines: `loc` if it is in the sample.

| Package | External Fan-In | Within A | Stratum | Year | Versions | Maintainers | Size (MB) | Files | Use | Flagged v1 | Account | Lines |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| react | 195,952 | 186,172 | 6 | 2011 | 2,967 | 2 | 0.18 | 27 | External |  | A |  |
| react-dom | 160,333 | 150,129 | 6 | 2014 | 2,922 | 2 | 8.06 | 43 | External |  | A | 214,940 |
| lodash | 155,784 | 152,100 | 6 | 2012 | 117 | 1 | 1.41 | 1,051 | External |  | X4 |  |
| axios | 155,552 | 151,420 | 6 | 2014 | 145 | 1 | 1.98 | 89 | External |  | A |  |
| chalk | 152,943 | 151,181 | 6 | 2013 | 45 | 1 | 0.06 | 12 | External |  | X1 |  |
| commander | 143,651 | 142,190 | 6 | 2011 | 124 | 2 | 0.21 | 12 | External |  | X3809 |  |
| tslib | 123,629 | 122,567 | 6 | 2014 | 46 | 7 | 0.09 | 14 | External |  | X13615 |  |
| zod | 119,005 | 117,235 | 6 | 2020 | 1,012 | 1 | 6.15 | 840 | External |  | A |  |
| inquirer | 101,485 | 100,632 | 6 | 2013 | 241 | 3 | 0.06 | 11 | External |  | A |  |
| vue | 82,122 | 80,733 | 6 | 2013 | 596 | 2 | 2.55 | 37 | External |  | A |  |
| fs-extra | 76,519 | 75,624 | 6 | 2011 | 105 | 3 | 0.06 | 32 | External |  | X244 |  |
| @modelcontextprotocol/sdk | 70,158 | 69,465 | 6 | 2024 | 83 | 5 | 4.49 | 701 | External |  | A |  |
| dotenv | 69,731 | 67,054 | 6 | 2013 | 112 | 3 | 0.05 | 7 | External |  | X1540 | 9 |
| next | 60,351 | 55,127 | 6 | 2011 | 3,986 | 4 | 192.32 | 8,688 | External |  | A |  |
| uuid | 59,786 | 57,825 | 6 | 2011 | 56 | 2 | 0.07 | 70 | External |  | A | 1,087 |
| typescript | 59,199 | 58,169 | 6 | 2012 | 3,851 | 7 | 2.50 | 416 | External |  | X5 |  |
| moment | 52,706 | 51,017 | 6 | 2011 | 77 | 6 | 4.50 | 545 | External |  | A |  |
| core-js | 50,231 | 49,343 | 6 | 2013 | 289 | 1 | 1.36 | 3,728 | External |  | X1772 |  |
| debug | 49,070 | 48,415 | 6 | 2011 | 77 | 2 | 0.04 | 7 | External |  | X458 |  |
| ora | 45,765 | 45,308 | 6 | 2016 | 57 | 1 | 0.04 | 5 | External |  | X1 |  |
| prop-types | 45,450 | 44,731 | 6 | 2015 | 24 | 3 | 0.09 | 12 | External |  | X3 |  |
| request | 44,895 | 44,304 | 6 | 2011 | 126 | 4 | 0.21 | 17 | External |  | X447 |  |
| node-fetch | 39,541 | 39,017 | 6 | 2015 | 96 | 5 | 0.11 | 17 | External |  | X10808 |  |
| glob | 38,867 | 38,355 | 6 | 2011 | 168 | 1 | 1.61 | 65 | External |  | X22 |  |
| yargs | 38,417 | 37,954 | 6 | 2013 | 267 | 3 | 0.24 | 59 | External |  | X3294 |  |
| rxjs | 36,890 | 36,143 | 6 | 2012 | 168 | 3 | 4.50 | 2,277 | External |  | X493 |  |
| classnames | 36,511 | 35,710 | 6 | 2014 | 30 | 2 | 0.02 | 10 | External |  | X219 |  |
| ws | 36,051 | 35,400 | 6 | 2011 | 189 | 1 | 0.15 | 19 | External |  | X440 | 4,315 |
| semver | 35,970 | 35,022 | 6 | 2011 | 119 | 4 | 0.10 | 53 | External |  | A |  |
| jsonwebtoken | 30,495 | 28,868 | 6 | 2013 | 82 | 1 | 0.04 | 15 | External |  | X2623 | 577 |
| @babel/runtime | 29,756 | 29,200 | 6 | 2017 | 206 | 4 | 0.12 | 194 | External |  | A |  |
| async | 27,765 | 27,371 | 6 | 2010 | 93 | 5 | 0.81 | 137 | External |  | X3935 |  |
| teanager | 27,285 | 24,255 | 6 | 2024 | 5 | 1 | 0.23 | 20 | External |  | X11020 |  |
| acertea | 26,861 | 23,831 | 6 | 2024 | 2 | 1 | 0.28 | 21 | External |  | X2871 |  |
| rylie | 26,856 | 23,826 | 6 | 2024 | 1 | 1 | 0.04 | 13 | External |  | X12078 |  |
| anakjalanan | 26,663 | 23,633 | 6 | 2024 | 1 | 1 | 0.04 | 13 | External |  | X10246 |  |
| js-yaml | 26,567 | 26,194 | 6 | 2011 | 92 | 1 | 1.57 | 13 | External |  | X77 |  |
| webpack | 25,742 | 25,161 | 6 | 2012 | 889 | 8 | 10.82 | 887 | External |  | A |  |
| clsx | 25,653 | 25,127 | 6 | 2018 | 15 | 1 | 0.01 | 10 | External |  | X66 |  |
| nitroteh | 25,334 | 22,304 | 6 | 2024 | 1 | 1 | 0.04 | 13 | External |  | X2880 |  |
| yaml | 23,901 | 23,523 | 6 | 2011 | 105 | 1 | 0.69 | 233 | External |  | X424 |  |
| vue-router | 23,636 | 22,915 | 6 | 2014 | 208 | 2 | 1.32 | 70 | External |  | A |  |
| react-scripts | 23,344 | 22,043 | 6 | 2016 | 135 | 5 | 0.12 | 24 | External |  | X603 |  |
| minimist | 23,020 | 22,687 | 6 | 2013 | 31 | 3 | 0.05 | 24 | External |  | X3 |  |
| bluebird | 22,382 | 22,070 | 6 | 2013 | 223 | 1 | 0.63 | 45 | External |  | X1326 |  |
| @babel/core | 22,288 | 21,935 | 6 | 2017 | 232 | 4 | 0.17 | 18 | External |  | A |  |
| dayjs | 22,002 | 21,364 | 6 | 2018 | 136 | 1 | 0.68 | 451 | External |  | A |  |
| body-parser | 21,938 | 20,789 | 6 | 2014 | 85 | 4 | 0.04 | 10 | External |  | X111 |  |
| eslint | 21,840 | 21,495 | 6 | 2013 | 431 | 2 | 2.95 | 421 | External |  | X1327 |  |
| cors | 21,778 | 20,143 | 6 | 2013 | 35 | 3 | 0.02 | 4 | External |  | X111 |  |

## Part 5. Are the largest also the most used?

Population with external Fan-In > 0. Data, without a reading. "Without backfilled": size and files of the profile; "with backfilled": also those of group D (approximate size), with the same cuts.

### 5.1 How many are in both groups

Frame: packages with a value in the measure. Expected if independent = extremes by the measure × Fan-In extremes in the frame / frame.

| Variant | Measure | Frame | Extremes by the measure | Fan-In extremes in the frame | Both | Expected | Observed / expected |
|---|---|---|---|---|---|---|---|
| Without backfilled | Size | 316,859 | 5,425 | 19,882 | 387 | 340.4 | 1.14 |
| Without backfilled | Files | 316,859 | 9,956 | 19,882 | 954 | 624.7 | 1.53 |
| Without backfilled | Size or files | 316,859 | 12,841 | 19,882 | 1,127 | 805.7 | 1.40 |
| With backfilled (group D) | Size | 401,021 | 5,967 | 22,500 | 393 | 334.8 | 1.17 |
| With backfilled (group D) | Files | 401,021 | 10,520 | 22,500 | 971 | 590.2 | 1.65 |
| With backfilled (group D) | Size or files | 401,021 | 13,758 | 22,500 | 1,147 | 771.9 | 1.49 |

### 5.2 Relation in the population

Spearman ρ with the external Fan-In, with a 95% Bonett-Wright interval; pooled within the 6 strata (Fisher z, weighted by n − 3 and with equal weights for the strata). The restricted range of each stratum shrinks ρ. The intervals assume independent packages.

| Variant | Measure | Packages | ρ | Pooled (n − 3) | Pooled (equal) | ρ by stratum (1 to 6) |
|---|---|---|---|---|---|---|
| Without backfilled | Size | 316,859 | 0.069 [0.066; 0.073] | 0.041 [0.038; 0.044] | 0.019 [0.009; 0.029] | 0.06 · -0.02 · -0.05 · -0.00 · 0.01 · 0.11 |
| Without backfilled | Files | 316,859 | 0.087 [0.084; 0.091] | 0.050 [0.046; 0.053] | 0.019 [0.009; 0.029] | 0.07 · 0.01 · -0.03 · -0.01 · 0.03 · 0.05 |
| With backfilled (group D) | Size | 401,021 | 0.068 [0.065; 0.071] | 0.034 [0.031; 0.037] | 0.025 [0.015; 0.034] | 0.05 · 0.01 · -0.03 · -0.00 · 0.01 · 0.12 |
| With backfilled (group D) | Files | 401,021 | 0.078 [0.075; 0.081] | 0.041 [0.038; 0.044] | 0.023 [0.013; 0.032] | 0.05 · 0.02 · -0.02 · -0.01 · 0.03 · 0.06 |

![Size and Fan-In](size_fanin.png)

### 5.3 Fan-In > 0 against Fan-In 0 (with the same cuts)

"With size" and "with files": packages with a value greater than 0 in the profile.

| Population | With size | Extremes by size | With files | Extremes by files |
|---|---|---|---|---|
| External Fan-In > 0 | 316,859 | 1.71% (1.67–1.76) | 316,859 | 3.14% (3.08–3.20) |
| Fan-In 0 | 3,282,000 | 1.62% (1.61–1.64) | 3,282,001 | 2.16% (2.14–2.17) |

![Cuts](cuts.png)

## Pending items of other points (not analysed here)

- **Point 1, purpose of the packages:** what kind of package the extremes are (for example, whether a package with
  many files is an icon collection or a framework) and why someone publishes something like that. Here we only
  describe what they are made of and where they are.
- **Point 2, function Fan-In and JTMetrics:** the JTMetrics metrics of the extremes that are in the sample are only
  described with medians; they are not analysed or related to function Fan-In.
- **Point 4, full characterization by stratum:** the stratum of the extremes is reported only to place them; the
  characterization of each stratum is left for that point.
- **Point 4, `loc` and repeated builds (seen in part 2; not analysed here):** R1 is more frequent among the `loc`
  extremes of the sample with Fan-In > 0 than in the rest of that sample (table 2.5), so `loc` may count the same
  module in several builds.
- **For the farms line (noted at checkpoint X1; seen after, without a test; not analysed here):** in `teanager`, `acertea`, `rylie`, `anakjalanan` and `nitroteh`, the external Fan-In minus the external Fan-In within A is exactly 3,030 in all five, which suggests that the same dependents are excluded (not verified in this point). None is flagged by v1, and all five are in stratum 6.

## Own checks

| Check | Result | Detail |
|---|---|---|
| Part 3: in each group, the strata (and the uses) add up to the group | ok |  |
| Part 3: the groups reproduce the counts of part 1 | ok |  |
| Part 3: account A is identified (from x3) | ok |  |
| Part 2: one row per name-version pair of the download list | ok |  |
| Part 2: in each package, the categories add up to its bytes | ok | 0 different |
| Part 2: the bytes of repeated builds are those of R1 | ok | 0 packages differ |
| Part 2: the draws and the controls have their packages (A 1,000 and 1,000; C 500, 500 and 500) | ok | A_size 1,000, A_files 1,000, C_neighbors_size 500, C_neighbors_files 500, C_rest 500 |
| Part 2: the samples are complete in the list | ok |  |
| Part 4: extremes + neighbors + rest = population with Fan-In > 0 | ok |  |
| Part 4: the Fan-In cut is the one of part 1 | ok | 32.000000 |
| Part 4: every package of the sample is in the population with Fan-In > 0 | ok | 0 outside |
| Part 4: the accounts of the list appear only as labels | ok |  |
| Part 4: the four parts of x3 with families add up to its Fan-In | ok |  |
| Part 5: the extremes without backfilled are those of part 1 | ok |  |
| No written file (except internal_accounts.csv) names account A | ok |  |
