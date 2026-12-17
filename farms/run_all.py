#!/usr/bin/env python3
"""
run_all.py -- Run the stages of the farm study in order, skipping the finished ones.

A stage is skipped when its run_metadata.json has status 'ok' (or 'partial' for 3c when
config allows it), was produced by the same script (SHA-256), under the same frozen
protocol, and finished after every stage it depends on. The long downloads (3a and 3c)
are never launched here: if they are missing, the orchestrator stops and prints the
exact command. Every stage verifies the protocol hash itself; so does this script.

    python farms/run_all.py [--root PATH] [--until STAGE] [--force STAGE ...]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from common import FARMS_DIR, load_config, read_run_metadata, resolve_root, sha256_file, verify_protocol

STAGES = [  # (name, script, upstream stages, manual)
    ("01_inventory", "01_inventory.py", [], False),
    ("02_signals", "02_signals.py", ["01_inventory"], False),
    ("03a_tea", "03a_tea_census.py", [], True),
    ("03b_osv", "03b_mal_osv.py", [], False),
    ("03c_npm_user", "03c_npm_user.py", [], True),
    ("04_validation", "04_validation.py", ["02_signals", "03a_tea", "03b_osv", "03c_npm_user"], False),
    ("05_fanin", "05_fanin_recount.py", ["02_signals", "04_validation"], False),
    ("06_impact", "06_impact.py", ["05_fanin"], False),
]


def is_current(root, cfg, name, script, upstream, protocol, allowed, check_script=True):
    """check_script is False for the long downloads: a code change alone does not
    justify repeating hours of downloads; rerun them by hand if needed."""
    meta = read_run_metadata(Path(root) / cfg["out_dir"] / name)
    if not meta or meta.get("status") not in allowed:
        return False, meta
    if check_script and meta.get("script_sha256") != sha256_file(FARMS_DIR / script):
        return False, meta
    if meta.get("protocol_sha256") != protocol["protocol_sha256"] or meta.get("config_sha256") != protocol["config_sha256"]:
        return False, meta
    for up in upstream:
        um = read_run_metadata(Path(root) / cfg["out_dir"] / up)
        if not um or um.get("finished_at", "") > meta.get("started_at", ""):
            return False, meta
    return True, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root")
    parser.add_argument("--until", help="stop after this stage (e.g. 01_inventory)")
    parser.add_argument("--force", nargs="*", default=[], help="rerun these stages")
    parser.add_argument("--extra", nargs="*", default=[], help="NAME=ARG pairs passed to one stage (tests)")
    parser.add_argument("--allow-partial-3c", action="store_true",
                        help="accept a partial 3c and pass the same permission to stage 4 (decided by hand)")
    args = parser.parse_args()
    protocol = verify_protocol()
    cfg = load_config()
    root = resolve_root(args.root)
    extra = {}
    for item in args.extra:
        name, _, arg = item.partition("=")
        extra.setdefault(name, []).append(arg)
    if args.allow_partial_3c:
        extra.setdefault("04_validation", []).append("--allow-partial-3c")
    for name, script, upstream, manual in STAGES:
        allowed = ("ok", "partial") if (name == "03c_npm_user" and args.allow_partial_3c and
                                        cfg["evidence"]["npm_user"]["allow_partial_for_stage4"]) else ("ok",)
        current, meta = is_current(root, cfg, name, script, upstream, protocol, allowed, check_script=not manual)
        if current and name not in args.force:
            print(f"{name}: up to date ({meta['status']}), skipped")
        elif manual:
            status = meta.get("status") if meta else "not run"
            print(f"{name}: {status}. This long run is launched by hand, in another PowerShell terminal:\n"
                  f"    cd {FARMS_DIR.parent}\n    python -u farms\\{script}"
                  + (f" --root {root}" if args.root else "") + "\nThen run this orchestrator again.")
            return 1
        else:
            cmd = [sys.executable, str(FARMS_DIR / script)] + (["--root", str(root)] if args.root else []) \
                + extra.get(name, [])
            print(f"{name}: running")
            r = subprocess.run(cmd)
            if r.returncode != 0:
                print(f"{name}: failed (exit {r.returncode}); stopping.")
                return r.returncode
        if args.until and name == args.until:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
