"""Frozen rules of the extremes study. Pure functions only: no I/O, no data paths.

The sha256 of this file is written in data/extremes/frozen_definitions.md when part 1 freezes the
definitions; every later script refuses to run if this file changes. Do not edit after freezing.

  fence_log / extreme_mask   a value is extreme if log10(x) > Q3 + k*IQR of log10(x) (k = 1.5; "far
                             extreme" with k = 3), strictly, with tolerance TOL; values <= 0 or missing
                             are ignored
  wquantile_mid              weighted quantile, interpolating at the midpoint of each cumulative weight
  draw_names / top_names     the seeded draw (names sorted, rng.choice without replacement, sorted) and
                             the k largest (ties by name)
  category                   the category of a tarball file (first rule that matches)
  module_key / r1..r4        "same module in multiple versions"
  wilson                     95% Wilson interval of a proportion
"""
import json
import re

import numpy as np

TOL = 1e-9
K_FENCE = 1.5
K_FAR = 3.0
LARGE_BYTES = 50_000_000          # unpacked > this goes to the final pass of the listing
COPY_SHARE = 0.20                 # R1: a copy weighs at least 20% of the largest copy of its key
NM_JSON_MAX = 65536               # R3: at most 64 KB of a node_modules package.json is read

# ── fences ───────────────────────────────────────────────────────────────
def wquantile_mid(values, weights, qs):
    """Weighted quantile: sorted values, cumulative weight at the midpoint of each value
    ((cumsum(w) - w/2) / sum(w)), linear interpolation. With equal weights it is the Hazen quantile."""
    v, w = np.asarray(values, dtype=float), np.asarray(weights, dtype=float)
    o = np.argsort(v, kind="stable")
    v, w = v[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(qs, c, v)


def positive(values):
    v = np.asarray(values, dtype=float)
    return np.isfinite(v) & (v > 0)


def fence_log(values, k=K_FENCE, weights=None):
    """Q3 + k*IQR of log10 of the positive values (np.quantile, linear), or weighted (wquantile_mid)."""
    v = np.asarray(values, dtype=float)
    m = positive(v)
    lv = np.log10(v[m])
    if weights is None:
        q1, q3 = np.quantile(lv, [0.25, 0.75])
    else:
        q1, q3 = wquantile_mid(lv, np.asarray(weights, dtype=float)[m], [0.25, 0.75])
    return float(q3 + k * (q3 - q1)), float(q1), float(q3)


def extreme_mask(values, fence, tol=TOL):
    """log10(x) > fence + tol for positive values; False for values <= 0 or missing."""
    v = np.asarray(values, dtype=float)
    out = np.zeros(len(v), dtype=bool)
    m = positive(v)
    out[m] = np.log10(v[m]) > fence + tol
    return out


# ── draws ────────────────────────────────────────────────────────────────
def draw_names(names, n, seed):
    """Candidates sorted by name; np.random.default_rng(seed).choice(len, n, replace=False); the chosen
    indices sorted. Returns the chosen names, sorted."""
    pool = np.array(sorted(names), dtype=object)
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(pool), size=min(n, len(pool)), replace=False))
    return list(pool[idx])


def top_names(names, values, k):
    """The k largest values, ties broken by name (ascending)."""
    order = sorted(zip(names, values), key=lambda t: (-float(t[1]), t[0]))
    return [n for n, _ in order[:k]]


def wilson(k, n, z=1.959963984540054):
    if not n:
        return (np.nan, np.nan)
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(mid - half), float(mid + half))


# ── categories of the files of a tarball ────────────────────────────────
THIRD_DIRS = {"node_modules", "bower_components", "jspm_packages", "vendor", "vendors", "third_party",
              "third-party", "thirdparty"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "__mocks__", "__snapshots__", "e2e", "fixtures",
             "__fixtures__"}
TYPE_SUFFIXES = (".d.ts", ".d.mts", ".d.cts", ".js.flow")
MINIFIED = re.compile(r"[.-]min\.(js|mjs|cjs|css)$")
BIN_EXT = {"wasm", "node", "so", "dll", "dylib", "exe", "bin", "a", "lib", "o", "obj", "jar", "class", "pyc",
           "zip", "gz", "tgz", "tar", "7z", "rar", "xz", "bz2", "br", "zst"}
MEDIA_EXT = {"png", "jpg", "jpeg", "gif", "webp", "bmp", "ico", "tif", "tiff", "psd", "avif", "svg", "ttf", "otf",
             "woff", "woff2", "eot", "mp3", "wav", "ogg", "flac", "mp4", "webm", "mov", "avi", "pdf"}
DATA_DIRS = {"locale", "locales", "i18n", "l10n", "lang", "langs", "translations"}
DATA_EXT = {"json", "json5", "jsonl", "ndjson", "csv", "tsv", "xml", "yaml", "yml", "toml", "dat", "db", "sqlite",
            "geojson", "topojson", "po", "mo", "xlf", "xliff", "properties"}
DOC_DIRS = {"docs", "doc", "documentation", "example", "examples", "demo", "demos"}
DOC_EXT = {"md", "markdown", "txt", "rst", "html", "htm", "adoc"}
DOC_PREFIX = ("readme", "license", "licence", "changelog", "history", "authors", "contributing", "notice",
              "copying")
STYLE_EXT = {"css", "scss", "sass", "less", "styl"}
CODE_EXT = {"js", "cjs", "mjs", "jsx", "ts", "tsx", "mts", "cts", "coffee", "vue", "svelte", "es6"}

CATEGORIES = ("third_party", "tests", "source_maps", "types", "minified", "binaries", "media", "data", "docs",
              "styles", "code", "other")
REPEATED = "repeated_builds"      # the part of "code" that repeats a module (R1)


def inner_parts(path):
    """Segments of a member path without the tarball's root folder (usually 'package/'), lower-cased."""
    parts = [p for p in path.replace("\\", "/").split("/") if p not in ("", ".")]
    if len(parts) > 1:
        parts = parts[1:]
    return [p.lower() for p in parts]


def extension(fname):
    return fname.rsplit(".", 1)[1] if "." in fname.lstrip(".") else ""


def category(path):
    """Category of a regular file (CATEGORIES), the first rule that matches."""
    parts = inner_parts(path)
    if not parts:
        return "other"
    dirs, fname = parts[:-1], parts[-1]
    ext = extension(fname)
    if any(d in THIRD_DIRS for d in dirs):
        return "third_party"
    if any(d in TEST_DIRS for d in dirs) or ".test." in fname or ".spec." in fname:
        return "tests"
    if fname.endswith(".map"):
        return "source_maps"
    if fname.endswith(TYPE_SUFFIXES):
        return "types"
    if MINIFIED.search(fname):
        return "minified"
    if ext in BIN_EXT:
        return "binaries"
    if ext in MEDIA_EXT:
        return "media"
    if any(d in DATA_DIRS for d in dirs) or (ext in DATA_EXT and fname != "package.json"):
        return "data"
    if any(d in DOC_DIRS for d in dirs) or ext in DOC_EXT or fname.startswith(DOC_PREFIX):
        return "docs"
    if ext in STYLE_EXT:
        return "styles"
    if ext in CODE_EXT:
        return "code"
    return "other"


# ── R1: the same module built several times ─────────────────────────────
BUILD_DIRS = {"dist", "build", "lib", "cjs", "esm", "es", "es5", "es6", "esnext", "umd", "amd", "system",
              "commonjs", "module", "modules", "browser", "node", "bundle", "bundles", "out", "output", "compiled",
              "release", "esm5", "src", "source"} | {f"es{y}" for y in range(2015, 2023)} | \
             {f"esm{y}" for y in range(2015, 2023)}
NAME_DROP = {"min", "prod", "production", "dev", "development", "esm", "cjs", "umd", "amd", "iife", "es", "module",
             "browser", "node", "bundle", "global", "common", "commonjs", "esm-bundler", "esm-browser"}
SRC_DIRS = {"src", "source"}


def is_build_dir(d):
    return d in BUILD_DIRS or d.startswith("fesm")


def module_key(path):
    """Path without build folders, without its extension and without build markers in the name:
    dist/cjs/foo.js, dist/esm/foo.mjs, dist/umd/foo.min.js and src/foo.ts all give 'foo'."""
    parts = inner_parts(path)
    dirs, fname = parts[:-1], parts[-1]
    stem = fname.rsplit(".", 1)[0] if extension(fname) else fname
    segs = stem.split(".")
    if segs and segs[-1].endswith("-min"):
        segs[-1] = segs[-1][:-4]
    kept = [s for s in segs if s and s not in NAME_DROP]
    name = ".".join(kept) if kept else stem
    return "/".join([d for d in dirs if not is_build_dir(d)] + [name])


def r1(files):
    """files: iterable of (path, size, category) of regular files. Code and minified files are grouped by
    module_key; a copy weighs at least COPY_SHARE of the largest file of its key; a module is repeated
    with 2 or more copies. Returns per-package values and the repeated bytes (code copies minus the largest
    code copy; minified copies count as copies but their bytes stay in 'minified')."""
    groups = {}
    for path, size, cat in files:
        if cat in ("code", "minified"):
            groups.setdefault(module_key(path), []).append((path, float(size or 0), cat))
    n_rep = n_src = n_build = 0
    rep_bytes = 0.0
    for key, items in groups.items():
        top = max(s for _, s, _ in items)
        copies = [(p, s, c) for p, s, c in items if top > 0 and s >= COPY_SHARE * top]
        if len(copies) < 2:
            continue
        n_rep += 1
        code = [s for _, s, c in copies if c == "code"]
        if code:
            rep_bytes += sum(code) - max(code)
        if any(any(d in SRC_DIRS for d in inner_parts(p)[:-1]) for p, _, _ in copies):
            n_src += 1
        else:
            n_build += 1
    return {"r1_repeated_modules": n_rep, "r1_repeated_bytes": rep_bytes, "r1_with_src": n_src,
            "r1_build_only": n_build, "r1": n_rep > 0}


def r1_repeated_paths(files):
    """The paths whose bytes are counted as 'repeated_builds' (every code copy of a repeated module but
    the largest code copy; ties by path)."""
    groups = {}
    for path, size, cat in files:
        if cat in ("code", "minified"):
            groups.setdefault(module_key(path), []).append((path, float(size or 0), cat))
    out = set()
    for items in groups.values():
        top = max(s for _, s, _ in items)
        copies = [(p, s, c) for p, s, c in items if top > 0 and s >= COPY_SHARE * top]
        if len(copies) < 2:
            continue
        code = sorted([(s, p) for p, s, c in copies if c == "code"], key=lambda t: (-t[0], t[1]))
        out.update(p for _, p in code[1:])
    return out


# ── R2: version numbers in the path ─────────────────────────────────────
VERSION = re.compile(r"(?<![a-z0-9])v?\d+\.\d+(?:\.\d+)?(?![a-z0-9])")


def r2(files):
    """files: iterable of (path, size). Every version number in the path (v?d.d(.d)?, between characters
    that are not letters or digits) is replaced by a mark; a normalized path that appears with 2 or more
    different versions is a file brought in several versions."""
    groups = {}
    for path, size in files:
        p = "/".join(inner_parts(path))
        found = tuple(VERSION.findall(p))
        if not found:
            continue
        groups.setdefault(VERSION.sub("<v>", p), {}).setdefault(found, []).append(float(size or 0))
    multi = {k: v for k, v in groups.items() if len(v) >= 2}
    extra = 0.0
    for v in multi.values():
        sizes = [max(s) for s in v.values()]
        extra += sum(sizes) - max(sizes)
    return {"r2_paths": len(multi), "r2_extra_bytes": extra, "r2": len(multi) > 0}


# ── R3: copied dependencies under node_modules ──────────────────────────
def nm_package(path):
    """(install path, package name) of a file under node_modules (the innermost one), or (None, None)."""
    parts = inner_parts(path)
    idx = [i for i, p in enumerate(parts[:-1]) if p == "node_modules"]
    if not idx:
        return None, None
    i = idx[-1]
    name_parts = parts[i + 1:i + 3] if parts[i + 1].startswith("@") else parts[i + 1:i + 2]
    if i + len(name_parts) >= len(parts) - 1:      # the file must be inside the package folder
        return None, None
    return "/".join(parts[:i + 1 + len(name_parts)]), "/".join(name_parts)


def is_nm_manifest(path):
    """True for the package.json at the root of a package copied under node_modules."""
    inst, _ = nm_package(path)
    return inst is not None and "/".join(inner_parts(path)) == inst + "/package.json"


def nm_version(data):
    """The 'version' field of a package.json read in memory (None if absent or unreadable)."""
    try:
        v = json.loads(data.decode("utf-8", errors="replace")).get("version")
        return str(v)[:64] if v is not None else None
    except Exception:  # noqa: BLE001
        return None


def r3(files):
    """files: iterable of (path, nm_version). Per copied package: distinct install paths and distinct
    versions (read from their package.json). R3 holds if one package appears in 2 or more versions."""
    paths, versions = {}, {}
    for path, ver in files:
        inst, name = nm_package(path)
        if inst is None:
            continue
        paths.setdefault(name, set()).add(inst)
        if ver is not None and isinstance(ver, str) and is_nm_manifest(path):
            versions.setdefault(name, set()).add(ver)
    multi_v = sum(1 for v in versions.values() if len(v) >= 2)
    return {"r3_packages": len(paths), "r3_multi_paths": sum(1 for v in paths.values() if len(v) >= 2),
            "r3_multi_versions": multi_v, "r3": multi_v > 0}


# ── R4: identical files ─────────────────────────────────────────────────
def r4(files):
    """files: iterable of (size, content hash) of regular files with size > 0. Bytes repeated = the bytes
    of identical files minus one copy per hash."""
    groups = {}
    for size, h in files:
        if h is None or not size:
            continue
        groups.setdefault(h, []).append(float(size))
    dup = [v for v in groups.values() if len(v) >= 2]
    return {"r4_groups": len(dup), "r4_files": sum(len(v) for v in dup),
            "r4_repeated_bytes": sum(sum(v) - v[0] for v in dup)}


def same_module_several_versions(r1v, r2v, r3v):
    """The summary: R1, R2, or R3 with 2 or more versions."""
    return bool(r1v["r1"] or r2v["r2"] or r3v["r3"])
