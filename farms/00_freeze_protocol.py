#!/usr/bin/env python3
"""
00_freeze_protocol.py -- Freeze protocol v1: write the SHA-256 of
farms/PROTOCOLO.md and farms/config.toml to farms/protocol_hash.txt.

The hash is computed on the content with CRLF normalised to LF (git on this
machine has core.autocrlf = true). Every stage verifies these hashes at start
and refuses to run if they do not match (common.verify_protocol).

The script refuses to overwrite an existing protocol_hash.txt: a changed
protocol is a new version (PROTOCOLO.md, section 10, D2), not a re-freeze.

Before writing, it checks that config.toml parses and that the numbers the
protocol text states (limits of H3/H4, lift) are the ones in config.toml.

Run from anywhere:
    python farms/00_freeze_protocol.py
"""
import sys
import time
import tomllib
from pathlib import Path

from common import FARMS_DIR, HASH_FILE, protocol_hashes


def es(v, d):
    """Spanish decimal: 1.156 -> '1,156'."""
    return f"{v:.{d}f}".replace(".", ",")


def consistency_problems(farms_dir):
    """Numbers stated in PROTOCOLO.md that must equal config.toml."""
    cfg = tomllib.loads((farms_dir / "config.toml").read_text(encoding="utf-8"))
    text = (farms_dir / "PROTOCOLO.md").read_text(encoding="utf-8")
    d = cfg["decision"]
    expected = {
        "H3 limit": f"L3 = {es(d['h3']['expected_limit'], 3)}",
        "H3 backward limit": f"límite {es(d['h3_backward']['expected_limit'], 3)}",
        "H4 limit": f"L4 = {es(d['h4']['expected_limit'], 3)}",
        "H4 low-min limit": f"mínimo 500 es {es(d['h4_low_min']['expected_limit'], 3)}",
        "H3 min range": "entre {} y {}".format(*(f"{v:,}".replace(",", ".")
                                                 for v in d["h3"]["expected_min_count_range"])),
        "H4 min range": "con mínimos de {} a {}".format(*(f"{v:,}".replace(",", ".")
                                                          for v in d["h4"]["expected_min_count_range"])),
        "lift": "es 5 o más",
        "lift sensitivity": "lift mínimo de 3 y de 10",
        "max reference rate": "debe ser 1% o menos",
    }
    return [f"{label}: '{snippet}' not found in PROTOCOLO.md"
            for label, snippet in expected.items() if snippet not in text]


def main():
    target = FARMS_DIR / HASH_FILE
    if target.exists():
        sys.exit(f"{target} already exists: the protocol is frozen. A change needs a protocol v2.")
    problems = consistency_problems(FARMS_DIR)
    if problems:
        sys.exit("Protocol and config.toml disagree:\n  " + "\n  ".join(problems))
    hashes = protocol_hashes(FARMS_DIR)
    lines = ["# SHA-256 of the frozen protocol files (protocol v1.0), computed on the",
             "# content with line endings normalised to LF (CRLF -> LF).",
             f"# Written {time.strftime('%Y-%m-%d %H:%M')} by farms/00_freeze_protocol.py, before stage 2.",
             "# Every stage verifies these hashes at start and refuses to run if they differ."]
    lines += [f"{digest}  {name}" for name, digest in hashes.items()]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Protocol frozen: {target}")
    for name, digest in hashes.items():
        print(f"  {digest}  {name}")


if __name__ == "__main__":
    main()
