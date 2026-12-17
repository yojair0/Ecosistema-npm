"""Synthetic data for the G1 extension: the v1 replica built by synthetic.build, plus planted
family (P2) cases, written again with synthetic._write. synthetic.py is not modified.

Planted cases:
  g1_family_farm   ring of 12 in one scope (@farmfam), created within 12 h of one 2024 day,
                   one account, tea.yaml in all: a farm among the family packages
  g1_old_tea       legitimate family chain of 3 (@oldtea) from 2019, tea.yaml in the first
  g1_leafy_core    a 2024 family package (@leafy/core) whose 5 dependents are its own leaves
  g1_leafy_leaf    the 5 leaves: dependents of G1 outside G1 that are not dependents of G3,
                   so 2c must download them
  P2 faults        two P2 packages over 50 MB (final pass of 2a), a P2 tarball 404, a P2
                   tarball 429 twice, and a manifest 404 among the new dependents
  g1_external_consumers  118 unscoped packages of 2020, each from its own account, that use
                   packages of 30 background families @sc0010 ... @sc0039 (family j = 0..29):
                   1 + j % 4 of them use only p0; one uses p1 and p2 together (joint use); in the
                   even families one more uses only p1. They give P2 a Fan-In from "other"
                   authors that varies within and between accounts, so block A1 of x5 has a
                   population with defined rho and ICC, and B2 keeps p0 and the even p1.
  g1_multi_scope   the 4 families @sc0010 ... @sc0013 are republished under one account
                   (multi-acct): an account in more than one scope, and the largest account of
                   A1's comparison subset (12 packages against 3 of the others).
"""
import numpy as np

import synthetic as S
from synthetic import ts

SEED_G1 = 20261117
FAMILY_FARM = [f"@farmfam/r{i:02d}" for i in range(12)]
OLD_TEA = [f"@oldtea/c{i}" for i in range(3)]
LEAFY_CORE = "@leafy/core"
LEAFY_LEAVES = [f"@leafy/l{i}" for i in range(5)]
P2_LARGE = ["@sc0001/p0", "@sc0002/p0"]
P2_TAR_404 = "@sc0003/p0"
P2_TAR_429 = "@sc0004/p0"
MANIFEST_404 = LEAFY_LEAVES[4]
def external_consumers():
    """(name, account, deps) of the planted consumers of the background families @sc0010 ... @sc0039."""
    out = []
    for j in range(30):
        scope = f"@sc{10 + j:04d}"
        uses = [[f"{scope}/p0"]] * (1 + j % 4) + [[f"{scope}/p1", f"{scope}/p2"]]
        if j % 2 == 0:
            uses.append([f"{scope}/p1"])
        for deps in uses:
            k = len(out)
            out.append((f"ext-consumer-{k:03d}", f"consumer-{k:03d}", deps))
    return out


EXTERNAL_CONSUMERS = external_consumers()
MULTI_SCOPE_ACCOUNT = "multi-acct"
MULTI_SCOPES = [f"@sc{10 + j:04d}" for j in range(4)]


def add_g1_cases(T):
    for i, n in enumerate(FAMILY_FARM):
        T.add(n, ts(2024, 6, 3, i), [FAMILY_FARM[(i + 1) % len(FAMILY_FARM)]], scope="@farmfam",
              account="famfarm-acct", label="g1_family_farm")
        T.tea[n] = "root"
    for i, n in enumerate(OLD_TEA):
        T.add(n, ts(2019, 3 + i, 1), [OLD_TEA[i - 1]] if i else [], scope="@oldtea", account=f"oldtea-{i}",
              label="g1_old_tea")
    T.tea[OLD_TEA[0]] = "root"
    T.add(LEAFY_CORE, ts(2024, 4, 1), [], scope="@leafy", account="leafy-acct", label="g1_leafy_core")
    for i, n in enumerate(LEAFY_LEAVES):
        T.add(n, ts(2024, 4, 2, i), [LEAFY_CORE], scope="@leafy", account="leafy-acct", label="g1_leafy_leaf")
    for scope in MULTI_SCOPES:
        for i in range(10):
            T.pkgs[f"{scope}/p{i}"]["account"] = MULTI_SCOPE_ACCOUNT
    for k, (n, acct, deps) in enumerate(EXTERNAL_CONSUMERS):
        assert all(d in T.pkgs for d in deps), deps
        T.add(n, ts(2020, 1 + k % 12, 1 + k % 28), deps, account=acct, label="g1_external_consumer")
    for n in P2_LARGE + [P2_TAR_404, P2_TAR_429]:
        assert n in T.pkgs, n
    T.large = sorted(set(T.large) | set(P2_LARGE))
    T.tar_fault[P2_TAR_404] = "404"
    T.tar_fault[P2_TAR_429] = "429x2"
    T.manifest_fault[MANIFEST_404] = "404"
    return T


def build(root, base_url):
    """v1 replica + the planted family cases; returns the Truth object."""
    T = S.build(root, base_url)
    add_g1_cases(T)
    S._write(root, T, base_url, np.random.default_rng(SEED_G1))
    return T
