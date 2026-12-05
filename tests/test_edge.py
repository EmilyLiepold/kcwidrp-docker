import hashlib
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import kcwi_edge


class EdgeTests(unittest.TestCase):
    upstream = "1" * 40
    wrapper = "2" * 40

    def fake_registry(self, missing_arch=False, stale_arch=False):
        manifest_digest = "sha256:" + "a" * 64
        config_digest = "sha256:" + "b" * 64
        stale_digest = "sha256:" + "c" * 64
        archs = ["amd64"] if missing_arch else ["amd64", "arm64"]
        index = {"manifests": [
            {"digest": stale_digest if stale_arch and arch == "arm64" else manifest_digest,
             "platform": {"os": "linux", "architecture": arch}}
            for arch in archs
        ] + [{"platform": {"os": "unknown", "architecture": "unknown"}}]}
        labels = {"io.github.emilyliepold.kcwidrp.upstream-revision": self.upstream,
                  "org.opencontainers.image.revision": self.wrapper}
        manifest_label = {"config": {"Labels": labels}}
        paths = {
            "manifests/edge": index,
            f"manifests/{manifest_digest}": {"config": {"digest": config_digest}},
            f"manifests/{stale_digest}": {"config": {"digest": stale_digest}},
            f"blobs/{config_digest}": manifest_label,
            f"blobs/{stale_digest}": {"config": {"Labels": {}}},
        }

        def read(url, headers=None):
            if url.startswith("https://ghcr.io/token?"):
                return b'{"token": "test"}'
            return json.dumps(paths[url.removeprefix(kcwi_edge.REGISTRY + "/")]).encode()

        return read, "sha256:" + hashlib.sha256(json.dumps(index).encode()).hexdigest()

    def test_matching_source_and_digest(self):
        read, digest = self.fake_registry()
        with patch.object(kcwi_edge, "read", read):
            self.assertTrue(kcwi_edge.matches(self.upstream, self.wrapper, digest))
            self.assertFalse(kcwi_edge.matches(self.upstream, self.wrapper, "sha256:" + "0" * 64))
            self.assertFalse(kcwi_edge.matches(self.upstream, "0" * 40))

    def test_missing_or_stale_arm(self):
        for options in ({"missing_arch": True}, {"stale_arch": True}):
            with self.subTest(**options):
                read, _ = self.fake_registry(**options)
                with patch.object(kcwi_edge, "read", read):
                    self.assertFalse(kcwi_edge.matches(self.upstream, self.wrapper))

    def test_only_missing_tag_is_treated_as_stale(self):
        for status in (404, 403):
            with self.subTest(status=status), patch.object(kcwi_edge, "read", side_effect=[
                b'{"token":"test"}', HTTPError("https://ghcr.io", status, "unavailable", {}, None)
            ]):
                if status == 404:
                    self.assertFalse(kcwi_edge.matches(self.upstream, self.wrapper))
                else:
                    with self.assertRaises(HTTPError):
                        kcwi_edge.matches(self.upstream, self.wrapper)
