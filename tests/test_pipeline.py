"""Offline regression suite. Run with python -m unittest discover -s tests -v."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build
import sources


def error(code, **headers):
    return HTTPError("https://example.org", code, "test response", headers, None)


class HarnessTests(unittest.TestCase):
    def test_first_publication(self):
        import os
        import shutil
        with tempfile.TemporaryDirectory() as folder:
            root = Path.cwd()
            shutil.copytree(root / "rules", Path(folder) / "rules")
            try:
                os.chdir(folder)
                Path("dist/mihomo").mkdir(parents=True)
                Path("dist/singbox").mkdir()
                raw = {key: {key + ".example.org"} for key in
                       ("google-deepmind", "google", "openai", "github", "twitter", "telegram")}
                with patch.object(build, "geosites", return_value=("test", raw)), \
                     patch.object(build, "review", return_value=({}, None)):
                    build.main()
                    self.assertIn("+.opencode.ai", build.read_previous("harness"))
                    self.assertIn("process:opencode", build.read_previous("harness-apps", True))
                    for name in ("xiaomi-push", "google-download", "global-payments"):
                        path = "rules/" + name.replace("-", "_") + "_domains.txt"
                        self.assertEqual(build.read_previous(name), build.load_lines(path))
                        index = json.loads(build.TRACKING.read_text(encoding="utf-8"))["sources"]
                        self.assertEqual(set(index[name]), build.read_previous(name))
                        self.assertTrue(all(src == [path] for src in index[name].values()))
                    Path("dist/mihomo/harness.txt").unlink()
                    with self.assertRaises(FileNotFoundError):
                        build.main()
            finally:
                os.chdir(root)

    def test_harness_boundaries(self):
        apps = build.app_list("harness-apps")
        self.assertTrue({"package:xyz.chatboxapp.chatbox", "process:opencode.exe"} <= apps)
        for group in ("openai-apps", "google-ai-apps"):
            self.assertFalse(apps & build.app_list(group))
        self.assertFalse(apps & {"process:node", "process:node.exe", "process:python.exe",
                                 "process:Code.exe", "package:com.android.chrome"})
        hosts = {sources.domain(x) for x in build.load_lines("rules/harness_domains.txt")}
        self.assertTrue(sources.covered("api2.cursor.sh", hosts))
        for host in ("api.openai.com", "gemini.google.com", "github.com", "opencode.ai.invalid"):
            self.assertFalse(sources.covered(host, hosts))


class Response(io.BytesIO):
    headers = {}


class FetchTests(unittest.TestCase):
    def setUp(self):
        sources.RETRIES.clear()

    def fetch(self, sequence):
        with patch("urllib.request.urlopen", side_effect=sequence), patch("time.sleep") as sleep:
            body = sources.download("google", "https://example.org")
            return body, sleep

    def test_retry_503_and_timeout(self):
        result, sleep = self.fetch([error(503), TimeoutError(), Response(b"ok")])
        self.assertEqual(result, b"ok")
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(sources.RETRIES, {"google": 2})

    def test_retry_after(self):
        _, sleep = self.fetch([error(429, **{"Retry-After": "15"}), Response(b"ok")])
        sleep.assert_called_once_with(15)

    def test_permanent_error(self):
        with self.assertRaisesRegex(RuntimeError, "after 1 attempt"):
            self.fetch([error(404)])

    def test_retry_limit(self):
        with self.assertRaisesRegex(RuntimeError, "after 4 attempt"):
            self.fetch([error(503) for _ in range(4)])

    def test_compiler_checksum(self):
        with patch.object(sources, "download", return_value=b"wrong archive"):
            with self.assertRaisesRegex(ValueError, "checksum"):
                sources.tools()

    def test_bad_payload(self):
        for data in (b"<html>error</html>", b"payload:\n - bad/url", b"payload:\n - +.example.com\nother: []"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                sources.parse_payload("example", data)

    def test_shrinking_input(self):
        ref = json.dumps({"commit": {"sha": "a" * 40}}).encode()
        with patch.object(sources, "REQUIRED", {"google": (1, ("mail.google.com",))}), \
             patch.object(sources, "download", side_effect=[ref, b"payload:\n - +.google.com"]):
            with self.assertRaisesRegex(ValueError, "shrinkage"):
                sources.geosites({"google": 10})

    def test_required_host(self):
        ref = json.dumps({"commit": {"sha": "a" * 40}}).encode()
        with patch.object(sources, "REQUIRED", {"google": (1, ("mail.google.com",))}), \
             patch.object(sources, "download", side_effect=[ref, b"payload:\n - +.example.org"]):
            with self.assertRaisesRegex(ValueError, "missing mail.google.com"):
                sources.geosites({})


class RulesTests(unittest.TestCase):
    def test_suffix_preserves_subdomains(self):
        self.assertEqual(build.compact({"a.example.org", "+.a.example.org", "+.example.org"}),
                         {"+.example.org"})
        self.assertFalse(sources.covered("+.example.org", {"example.org"}))
        self.assertFalse(sources.covered("notexample.org", {"+.example.org"}))

    def test_report_coverage(self):
        delta = build.changes({"gemini.google.com", "other.org"}, {"+.gemini.google.com"})
        self.assertEqual(delta["精简（仍被覆盖）"], ["gemini.google.com"])
        self.assertEqual(delta["失去完整覆盖"], ["other.org"])

    def test_review_only(self):
        trusted = {"+.gemini.google.com"}
        with patch.object(build, "discovery_hosts", return_value={"ml.googleapis.com"}):
            pending, warning = build.review({"new.gemini.google.com", "bard-new.google.com",
                                            "new-aistudio.google.com", "keyboard.google.com",
                                            "foobarboard.google.com", "bombard.google.com"},
                                           trusted, {"bard-new.google.com"}, {})
        self.assertFalse(warning)
        self.assertEqual(set(pending), {"ml.googleapis.com", "new-aistudio.google.com"})
        self.assertEqual(trusted, {"+.gemini.google.com"})

    def test_catalog_outage(self):
        old = {"ml.googleapis.com": {"sources": ["discovery"], "keywords": ["ml"]}}
        with patch.object(build, "discovery_hosts", side_effect=RuntimeError("offline")):
            pending, warning = build.review(set(), set(), set(), old)
        self.assertTrue(warning)
        self.assertEqual(pending, old)

    def test_subscription_newlines(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, "OUT_MIHOMO", tmp), \
             patch.object(build, "OUT_SINGBOX", tmp):
            build.write_domain_outputs("domain", {"mail.google.com", "+.example.org"})
            build.write_app_outputs("apps", {"example.exe"}, {"com.example.app"})
            for path in Path(tmp).iterdir():
                self.assertNotIn(b"\r", path.read_bytes())


if __name__ == "__main__":
    unittest.main()
