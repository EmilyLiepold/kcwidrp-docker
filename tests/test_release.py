import os
import tempfile
import unittest
from pathlib import Path

from scripts.kcwi_release import resolve, write_pin

SHA = "9be28f5695009b6021788ae3557ca73888624761"


class ReleaseTests(unittest.TestCase):
    def fake(self, tag="v1.3.2", existing=None, sha=SHA, prerelease=False):
        self.requests = []

        def fetch(url, missing_ok=False):
            self.requests.append(url)
            if url.endswith("releases/latest"):
                return {"draft": False, "prerelease": prerelease, "tag_name": tag}
            if "/releases/tags/" in url:
                self.assertTrue(missing_ok)
                return existing
            if "/commits/" in url:
                return {"sha": sha}
            raise AssertionError(url)
        return fetch

    def test_resolves_release_source_without_pypi(self):
        tag, commit, _ = resolve("v1.3.1", self.fake())
        self.assertEqual((tag, commit), ("v1.3.2", SHA))
        self.assertTrue(all(url.startswith("https://api.github.com/") for url in self.requests))

    def test_rerun_same_source_if_release_not_published(self):
        self.assertEqual(resolve("v1.3.2", self.fake())[:2], ("v1.3.2", SHA))

    def test_existing_release_not_rewritten(self):
        self.assertEqual(resolve("v1.3.2", self.fake(existing={"draft": False}))[:2], ("", ""))

    def test_no_downgrade(self):
        self.assertEqual(resolve("v1.10.0", self.fake())[:2], ("", ""))
        self.assertEqual(len(self.requests), 1)

    def test_invalid_or_prerelease_tag_rejected(self):
        for fetch in (self.fake(tag="v1.3.2-rc1"), self.fake(prerelease=True), self.fake(sha="bad")):
            with self.assertRaises(ValueError):
                resolve("v1.3.1", fetch)

    def test_pin_changes_both_files_and_fails_on_missing_line(self):
        original = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                docker = Path("Dockerfile")
                readme = Path("README.md")
                docker.write_text("ARG KCWI_TAG=v1.3.1\nARG KCWI_COMMIT=" + "a" * 40 + "\n")
                readme.write_text("No version line.\n")
                with self.assertRaises(ValueError):
                    write_pin("v1.3.2", SHA)
                self.assertIn("v1.3.1", docker.read_text())
                readme.write_text("This checkout builds upstream KCWI DRP tag v1.3.1.\n")
                write_pin("v1.3.2", SHA)
                self.assertEqual(docker.read_text(), f"ARG KCWI_TAG=v1.3.2\nARG KCWI_COMMIT={SHA}\n")
                self.assertIn("1.3.2.", readme.read_text())
            finally:
                os.chdir(original)
