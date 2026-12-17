"""The population check (common.check_fanin_population): farms/, the v1 analysis of strata_relations/ and
cuts/checks/check_fanin_cluster.py must stop, without computing or writing anything, when data/fanin_population/fanin_population.parquet is
the file written by the 07 of main (external Fan-In > 0) instead of the 07 of commit 3e35e2c (registry
Fan-In > 0).

The data is built so that the counts are those of the real data: 680,373 packages of A with fan_in > 0,
of which 402,326 have fan_in_external > 0. Only inclusion_flags and fanin_population exist, which is all
the check reads; every script must stop before touching anything else.

Run: python -m unittest discover -s farms/tests -v
"""
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import numpy as np
import pandas as pd

FARMS = Path(__file__).resolve().parents[1]
REPO = FARMS.parent
sys.path.insert(0, str(FARMS))
import common as C  # noqa: E402

N_OLD = 680_373          # in A, fan_in > 0: the 07 of commit 3e35e2c
N_NEW = 402_326          # in A, fan_in_external > 0: the 07 of main (8d2c652)

# Every script that reads fanin_population.parquet, with the arguments it needs to reach the check.
SCRIPTS = [
    ("farms/01_inventory.py", []),
    ("farms/03a_tea_census.py", []),
    ("farms/03c_npm_user.py", []),
    ("farms/05_fanin_recount.py", []),
    ("farms/06_impact.py", []),
    ("farms/g1_1_inventory.py", []),
    ("farms/g1_2a_tea_p2.py", []),
    ("farms/g1_2c_npm_user.py", []),
    ("farms/x2_excess_2024.py", []),
    ("farms/x3_same_author_fanin.py", []),
    ("farms/x4_author_fanin.py", []),
    ("farms/x5_author_confirmation.py", ["--bloque", "B"]),
    ("farms/x5_author_confirmation.py", ["--bloque", "A2"]),
    ("farms/x5_author_confirmation.py", ["--bloque", "A1"]),
    ("strata_relations/strata_relations.py", ["--entrada-companera", "partner-not-read"]),
]
# No --root: it takes the root from the current folder, so it runs from the synthetic root.
FROM_CWD = [
    ("cuts/checks/check_fanin_cluster.py", []),
    ("cuts/checks/check_fanin_cluster.py", ["--population", "g1"]),
]


def build(root):
    """inclusion_flags with 680,373 packages of A with fan_in > 0 (402,326 of them with external Fan-In),
    1,000 of A with fan_in 0 and 500 outside A; returns (old file, new file) as data frames."""
    n_pos, n_zero, n_out = N_OLD, 1_000, 500
    n = n_pos + n_zero + n_out
    rng = np.random.default_rng(20261217)
    fan_in = np.concatenate([rng.integers(1, 50, n_pos), np.zeros(n_zero, int), rng.integers(1, 50, n_out)])
    ext = np.zeros(n, int)
    ext[:N_NEW] = np.minimum(fan_in[:N_NEW], rng.integers(1, 50, N_NEW))     # used outside their scope
    flags = pd.DataFrame({"name": [f"p{i:07d}" for i in range(n)],
                          "in_A": np.r_[np.ones(n_pos + n_zero, bool), np.zeros(n_out, bool)],
                          "fan_in": fan_in, "fan_in_external": ext})
    d = root / "data"
    (d / "07_inclusion_packages").mkdir(parents=True)
    (d / "fanin_population").mkdir(parents=True)
    flags.to_parquet(d / "07_inclusion_packages" / "inclusion_flags.parquet", index=False)
    old = flags[flags["in_A"] & (flags["fan_in"] > 0)].reset_index(drop=True)
    new = flags[flags["in_A"] & (flags["fan_in_external"] > 0)].reset_index(drop=True)
    return old, new


def write_pop(root, df):
    df.to_parquet(root / "data" / "fanin_population" / "fanin_population.parquet", index=False)
    C._fanin_pop_checked.clear()


def tree(root):
    return sorted((p.relative_to(root).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in root.rglob("*"))


class TestFaninGuard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="fanin_guard_"))
        cls.root = cls.tmp / "root"
        cls.old, cls.new = build(cls.root)

    @classmethod
    def tearDownClass(cls):
        C._fanin_pop_checked.clear()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def stop(self):
        """Run the check; return its stderr. Fails the test unless it exits with code 2."""
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            C.check_fanin_population(self.root)
        self.assertEqual(cm.exception.code, C.EXIT_WRONG_POPULATION)
        return err.getvalue()

    def test_counts_are_those_of_the_real_data(self):
        self.assertEqual((len(self.old), len(self.new)), (N_OLD, N_NEW))
        self.assertEqual(C.FANIN_POP_REAL["rows"], N_OLD)

    def test_expected_file_passes(self):
        write_pop(self.root, self.old)
        C.check_fanin_population(self.root)           # no exit
        C.check_fanin_population(self.root)           # remembered: still no exit

    def test_new_file_stops_with_message(self):
        write_pop(self.root, self.new)
        msg = self.stop()
        for part in ("found: 402,326 rows", "680,373 rows in this data", "commit 3e35e2c",
                     "registry Fan-In is > 0", "external Fan-In > 0", "farms/README.md",
                     'section "data/fanin_population/fanin_population.parquet"', "Nothing was computed or written",
                     C.FANIN_POP_REAL["sha256"][:12]):
            self.assertIn(part, msg)

    def test_other_wrong_files_stop(self):
        missing = self.root / "data" / "fanin_population" / "fanin_population.parquet"
        write_pop(self.root, self.old)
        missing.unlink()
        C._fanin_pop_checked.clear()
        self.assertIn("the file does not exist", self.stop())
        bad = self.old.copy()                       # right count, but one package with fan_in 0
        bad.loc[0, "fan_in"] = 0
        write_pop(self.root, bad)
        self.assertIn("minimum fan_in 0", self.stop())
        write_pop(self.root, self.old.drop(columns="fan_in"))
        self.assertIn("without a fan_in column", self.stop())
        write_pop(self.root, self.old.iloc[:-1])    # one row short
        self.assertIn("found: 680,372 rows", self.stop())

    def test_scripts_stop_before_computing_or_writing(self):
        write_pop(self.root, self.new)
        before = tree(self.root)
        runs = [(s, ["--root", str(self.root), *e], self.tmp) for s, e in SCRIPTS] + \
               [(s, e, self.root) for s, e in FROM_CWD]
        for script, extra, cwd in runs:
            with self.subTest(script=script, args=extra):
                p = subprocess.run([sys.executable, str(REPO / script), *extra],
                                   cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=300)
                self.assertEqual(p.returncode, C.EXIT_WRONG_POPULATION, p.stdout + p.stderr)
                self.assertIn("is not the population file these scripts use (found: 402,326 rows", p.stderr)
                self.assertIn("farms/README.md", p.stderr)
                self.assertEqual(tree(self.root), before, "the script wrote something")


if __name__ == "__main__":
    unittest.main()
