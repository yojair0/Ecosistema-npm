"""Tests of sample_zero_npm_user.py (plan Y2, step E4) with a local registry stub.

The stub serves one manifest that carries an e-mail (it must never be stored), one 404, one 429 that
succeeds on the second try, and a scoped package. Run with:
    python -m unittest discover -s strata_relations/tests -v
"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

import pandas as pd

TESTS = Path(__file__).resolve().parent
PKG = TESTS.parent
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(PKG.parent / "farms"))
import sample_zero_npm_user as Z  # noqa: E402

MANIFESTS = {"/z2/2.0.0": "acc2", "/z5/5.0.0": "acc5", "/@sc/z6/6.0.0": "acc6", "/CamelPkg/7.0.0": "acc7"}
EMAIL = "secret.person@example.org"


class Stub(BaseHTTPRequestHandler):
    hits = {}

    def do_GET(self):  # noqa: N802
        path = unquote(self.path)
        Stub.hits[path] = Stub.hits.get(path, 0) + 1
        if path == "/z5/5.0.0" and Stub.hits[path] == 1:
            self.send_response(429)
            self.send_header("Retry-After", "0")
            self.end_headers()
            return
        if path in MANIFESTS:
            body = json.dumps({"_npmUser": {"name": MANIFESTS[path], "email": EMAIL},
                               "maintainers": [{"name": "m1", "email": EMAIL}, {"name": "m2"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, *a):
        pass


def tarball(name, version):
    return f"https://registry.npmjs.org/{name}/-/{name.split('/')[-1]}-{version}.tgz"


class TestUnit(unittest.TestCase):
    def test_version_from_tarball(self):
        self.assertEqual(Z.version_from_tarball("pkg", tarball("pkg", "1.2.3")), "1.2.3")
        self.assertEqual(Z.version_from_tarball("@s/pkg", tarball("@s/pkg", "0.0.1-beta.2")), "0.0.1-beta.2")
        self.assertEqual(Z.version_from_tarball("my-pkg", tarball("my-pkg", "2.0.0")), "2.0.0")
        self.assertIsNone(Z.version_from_tarball("pkg", "https://example.org/other-1.0.0.tgz"))
        self.assertIsNone(Z.version_from_tarball("pkg", ""))
        self.assertIsNone(Z.version_from_tarball("pkg", None))
        camel = "https://registry.npmjs.org/jquery-asImagePicker/-/jquery-asImagePicker-0.2.3.tgz"
        self.assertEqual(Z.version_from_tarball("jquery-asimagepicker", camel), "0.2.3")
        self.assertEqual(Z.registry_name("jquery-asimagepicker", camel), "jquery-asImagePicker")
        self.assertEqual(Z.registry_name("@s/pkg", tarball("@s/pkg", "1.0.0")), "@s/pkg")
        self.assertEqual(Z.registry_name("pkg", "https://example.org/x.tgz"), "pkg")


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="zero_npm_user_"))
        root, partner = cls.tmp / "root", cls.tmp / "partner"
        names = ["z1", "z2", "z3", "z4", "z5", "@sc/z6", "camelpkg"]
        vers = {"z1": "1.0.0", "z2": "2.0.0", "z3": "3.0.0", "z4": "4.0.0", "z5": "5.0.0", "@sc/z6": "6.0.0",
                "camelpkg": "7.0.0"}
        tb = {n: tarball(n, vers[n]) for n in names}
        tb["camelpkg"] = tarball("CamelPkg", "7.0.0")             # capitals in the registry, lower-cased here
        d = root / "data"
        (d / "07_inclusion_packages").mkdir(parents=True)
        pd.DataFrame({"name": names + ["other"], "tarball": [tb[n] for n in names] +
                      [tarball("other", "9.9.9")]}).to_parquet(d / "07_inclusion_packages" /
                                                                "population_with_families.parquet", index=False)
        c3 = d / "exploration" / "farms" / "03c_npm_user"
        c2 = d / "exploration" / "farms" / "g1_extension" / "2c_npm_user"
        c3.mkdir(parents=True)
        c2.mkdir(parents=True)
        pd.DataFrame({"name": ["z1", "z2", "camelpkg"], "status": ["ok", "not_found", "not_found"],
                      "publisher": ["acc1", None, None], "version": ["1.0.0", "2.0.0", "7.0.0"]}).to_parquet(
            c3 / "npm_user.parquet", index=False)
        pd.DataFrame({"name": ["z3"], "status": ["ok"], "publisher": ["acc3"], "version": ["3.0.0"]}).to_parquet(
            c2 / "npm_user.parquet", index=False)
        zdir = partner / "data" / "sample_jtmetrics_zero"
        zdir.mkdir(parents=True)
        att = pd.DataFrame({"tramo": 0, "order": range(1, len(names) + 1), "name": names, "in_sample": True})
        att.to_csv(zdir / "attempts.csv", index=False)
        s = att.copy()
        s.loc[s["name"] == "z5", "name"] = ""          # an empty name, recovered from attempts.csv
        s.to_csv(zdir / "sample.csv", index=False)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.proc = subprocess.run([sys.executable, str(PKG / "sample_zero_npm_user.py"), "--root", str(root),
                                   "--entrada-companera", str(partner), "--registry", url, "--workers", "2"],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        cls.out = root / "data" / "strata_sample_use" / "npm_user_zero"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_status_and_rows(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stdout[-2000:] + self.proc.stderr[-2000:])
        meta = json.loads((self.out / "run_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["status"], "ok")
        self.assertTrue(all(c["ok"] for c in meta["checks"]))
        r = pd.read_parquet(self.out / "npm_user.parquet").set_index("name")
        self.assertEqual(sorted(r.index), ["@sc/z6", "camelpkg", "z2", "z4", "z5"])
        self.assertEqual(set(r.loc[["z2", "camelpkg"], "group"]), {"reintento"})
        self.assertEqual(set(r.loc[["z4", "z5", "@sc/z6"], "group"]), {"faltaba"})
        self.assertEqual(r["status"].to_dict(),
                         {"@sc/z6": "ok", "camelpkg": "ok", "z2": "ok", "z4": "not_found", "z5": "ok"})
        self.assertEqual(r.loc["camelpkg", "registry_name"], "CamelPkg")   # asked with its capitals: no 404
        self.assertEqual(r.loc["camelpkg", "publisher"], "acc7")
        self.assertEqual(r.loc["z5", "attempts"], 2)                     # the 429, then ok
        self.assertEqual(r.loc["z2", "publisher"], "acc2")
        self.assertEqual(r.loc["@sc/z6", "n_maintainers_manifest"], 2)
        self.assertEqual(meta["counts"]["con_cuenta_antes"], 2)
        self.assertEqual(meta["counts"]["con_cuenta_despues"], 6)
        self.assertEqual(meta["counts"]["nombre_con_mayusculas_en_el_registro"], 1)
        self.assertIn("1 recuperados", meta["checks"][0]["detail"])
        self.assertIn("4 de 4 iguales", meta["checks"][1]["detail"])

    def test_no_email_stored(self):
        for f in self.out.iterdir():
            self.assertNotIn(EMAIL.encode(), f.read_bytes(), f.name)
        self.assertFalse(any("mail" in c.lower() for c in pd.read_parquet(self.out / "npm_user.parquet").columns))


if __name__ == "__main__":
    unittest.main()
