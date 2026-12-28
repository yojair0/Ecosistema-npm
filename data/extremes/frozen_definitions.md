# Point 3, extremes: definitions fixed before looking at the packages

Exploratory and descriptive: explores the extreme packages (point 3); changes no decision.

They were fixed with the study plan (approved on 15-12-2026, with its adjustments) and are frozen here before
listing any tarball. If this text, `extremes/rules.py` or `1_definition/download_sample.csv` change, the scripts
refuse to run. Everything is descriptive: there are no confirmatory readings.

- Hash of `extremes/rules.py`: `71b4f9929cf790adddf756a87265d3ca7584f0a59875da9da3f9766f2f36821b`
- Hash of `1_definition/download_sample.csv`: `05db4b55a915f3db10c43fc0fd686000a27ebafe9350405c0fbb06b75b679bde`

## 1. What an extreme is

A package is extreme in measure x if **log10(x) > Q3 + 1.5·IQR**, with Q1, Q3 and IQR of log10(x) in its reference
population (Tukey's upper fence on a log scale). The comparison is strict, with a tolerance of 1e-9 in log10; empty
values and values ≤ 0 are ignored. "Far extreme" (data) uses Q3 + 3·IQR.

- In the population (external Fan-In > 0) the quantiles are those of `np.quantile` (linear).
- In the sample with Fan-In > 0, quantiles weighted with N_h/n_h: values sorted (ties by package name), cumulative
  weight at the midpoint of each value ((cumulative sum − w/2) / sum), linear interpolation. In the sample without
  Fan-In the weights are equal.
- Packages with Fan-In 0 are compared with the cuts of the population with Fan-In > 0.

| Measure | Reference | With a value | Cut | Extremes | Far-extreme cut | Far extremes |
|---|---|---|---|---|---|---|
| Unpacked size (`unpacked`) | External Fan-In > 0 | 316,859 | 19,016,485.76 | 5,425 | 1,524,683,546.18 | 1 |
| Files in the tarball (`file_count`) | External Fan-In > 0 | 316,859 | 425.66 | 9,956 | 5,490.37 | 655 |
| External Fan-In (`fan_in_external`) | External Fan-In > 0 | 402,326 | 32.00 | 22,500 | 256.00 | 5,819 |
| Lines (`loc`) | Sample with Fan-In > 0, weighted | 2,284 | 110,586.2 | 25 | — | — |
| Measured files (`n_files`) | Sample with Fan-In > 0, weighted | 2,284 | 176.4 | 70 | — | — |
| Lines (`loc`) | Sample without Fan-In | 400 | 100,418.5 | 3 | — | — |
| Measured files (`n_files`) | Sample without Fan-In | 400 | 141.9 | 12 | — | — |

Fan-In 0, with the same cuts: 53,293 extremes by size, 70,728 by files and
103,731 by either, of 3,282,024 with a value
(24 of them with `unpacked` = 0, which are ignored).

Correction before freezing: in the plan, the `loc` cut in the sample with Fan-In > 0 was 110,292.9 (26 extremes,
82 by either). That figure came from an unstable order of the tied values, which have different weights. With the
approved formula and any reproducible order of the ties there are 25 extremes; here ties are ordered by name.

## 2. Packages without size in the profile (group D, not downloaded)

85,467 packages with external Fan-In > 0 lack `unpacked` or `file_count`. They are backfilled with
what 3a and 2a already downloaded (status ok, 3a first): the files are the members they counted, and the approximate
size is what they read (compressed) divided by the median ratio compressed / unpacked in the packages that have both
values and the same version: **0.285541** (Q1 0.221, Q3 0.382,
285,223 packages). The cuts above are applied to them, without recomputing them. Covered:
84,162; backfilled extremes: 564 by files (22 far
extremes), 542 by size (approximate) and 917 by either. They enter parts 3 and 5
labelled "backfilled (approximate size)", with results with and without them, and they are not in the frame of A.

## 3. What is listed (version, draw and controls)

Procedure of each draw: the candidates are sorted by name; `np.random.default_rng(seed).choice(n, size,
replace=False)`; the chosen ones are sorted. Each draw is without replacement within its group; a package chosen in
two groups is downloaded once and counts in both.

| Group | Size | Seed |
|---|---|---|
| A_size | 1,000 | 20261215 |
| A_files | 1,000 | 20261216 |
| C_rest | 500 | 20261217 |
| C_neighbors_size | 500 | 20261218 |
| C_neighbors_files | 500 | 20261219 |

- **A:** extremes by size and by files (external Fan-In > 0), plus the 20 largest of each measure (ties by name),
  which are described one by one and count in the estimates only if they came out in the draw. Version `latest`
  (the profile's, which gave the number that made the package extreme).
- **B:** the two JTMetrics samples in full, version `latest_p2` (the one JTMetrics measured).
- **C:** non-extreme controls (neither by size nor by files) with a value: rest (304,018); size
  neighbors, with `unpacked` from one order of magnitude below the cut (16,366); file
  neighbors, the same with files (54,901). Version `latest`.
- The URL of `latest` is the URL of the snapshot tarball with the version swapped.
- Final pass: `unpacked` > 50 MB. Packages: A 1,991, B 2,684, C 1,494;
  distinct name-version pairs: 6,156.

## 4. File categories (first rule that matches; paths without the root folder, in lower case)

| # | Category | Rule |
|---|---|---|
| 1 | Third-party | Some folder is `bower_components`, `jspm_packages`, `node_modules`, `third-party`, `third_party`, `thirdparty`, `vendor`, `vendors` |
| 2 | Tests | Some folder is `__fixtures__`, `__mocks__`, `__snapshots__`, `__tests__`, `e2e`, `fixtures`, `spec`, `specs`, `test`, `tests`; or the name has `.test.` or `.spec.` |
| 3 | Source maps | Ends in `.map` |
| 4 | Types | Ends in `.d.ts`, `.d.mts`, `.d.cts`, `.js.flow` |
| 5 | Minified | The name ends in `.min.` or `-min.` followed by `js`, `mjs`, `cjs` or `css` |
| 6 | Binaries or wasm | Extension 7z, a, bin, br, bz2, class, dll, dylib, exe, gz, jar, lib, node, o, obj, pyc, rar, so, tar, tgz, wasm, xz, zip, zst |
| 7 | Images, fonts and media | Extension avi, avif, bmp, eot, flac, gif, ico, jpeg, jpg, mov, mp3, mp4, ogg, otf, pdf, png, psd, svg, tif, tiff, ttf, wav, webm, webp, woff, woff2 |
| 8 | Data or translations | Some folder is `i18n`, `l10n`, `lang`, `langs`, `locale`, `locales`, `translations`; or extension csv, dat, db, geojson, json, json5, jsonl, mo, ndjson, po, properties, sqlite, toml, topojson, tsv, xlf, xliff, xml, yaml, yml (except `package.json`) |
| 9 | Documentation and examples | Some folder is `demo`, `demos`, `doc`, `docs`, `documentation`, `example`, `examples`; or extension adoc, htm, html, markdown, md, rst, txt; or the name starts with readme, license, licence, changelog, history, authors, contributing, notice, copying |
| 10 | Styles | Extension css, less, sass, scss, styl |
| 11 | Code | Extension cjs, coffee, cts, es6, js, jsx, mjs, mts, svelte, ts, tsx, vue |
| 11b | Repeated builds | The part of the code that repeats a module (R1) |
| 12 | Other | Everything else, including `package.json` and files without an extension |

Only regular files count; the unit is the byte.

## 5. "Same module in multiple versions" (not taken for granted)

- **R1, several builds.** Module key of each code or minified file: its path without the build folders
  (amd, browser, build, bundle, bundles, cjs, commonjs, compiled, dist, es, es2015, es2016, es2017, es2018, es2019, es2020, es2021, es2022, es5, es6, esm, esm2015, esm2016, esm2017, esm2018, esm2019, esm2020, esm2021, esm2022, esm5, esnext, lib, module, modules, node, out, output, release, source, src, system, umd, and those starting with `fesm`), without the extension and without these
  dot-separated name segments: amd, browser, bundle, cjs, common, commonjs, dev, development, es, esm, esm-browser, esm-bundler, global, iife, min, module, node, prod, production, umd (and a final `-min`). A copy weighs at least 20% of
  the largest copy of its key; a module with 2 or more copies is repeated. Bytes of "repeated builds": per key, the
  code copies minus the largest; minified copies count as copies but their bytes stay in "minified". Whether the
  repetition includes `src` or `source` is reported separately.
- **R2, versions in the name.** Each version number in the path (`v?d.d(.d)?`, between characters that are neither
  letters nor digits) is replaced by a mark; a normalized path that appears with 2 or more different versions is a
  file brought in several versions.
- **R3, copied dependencies.** Under `node_modules/` (the innermost one), the copied package is the next segment,
  with its scope; its distinct paths are counted and, with the `version` field of its `package.json` (read in memory,
  at most 64 KB), whether it appears in 2 or more versions.
- **R4, identical files (data).** Files of more than 0 bytes with the same 8-byte blake2b hash of their content
  (computed in memory); repeated bytes = the identical files minus one copy per hash.
- **Summary:** a package "has the same module in multiple versions" if it meets R1, R2, or R3 with 2 or more versions.

## 6. What is not stored

Tarballs are read in streaming (`tarfile`, mode `r|gz`); no file of the package is extracted or written. The path,
the size, the member type, the content hash and, in the `package.json` files under `node_modules/`, only their
`version` are stored. Publishing accounts are kept as labels; their names only in `internal_accounts.csv`.
