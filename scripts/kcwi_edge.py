"""Check whether the public KCWI edge tag has the expected source on both CPUs."""

import hashlib
import json
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

PACKAGE = "emilyliepold/kcwidrp-docker"
REGISTRY = f"https://ghcr.io/v2/{PACKAGE}"
ACCEPT = ", ".join((
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
))


def read(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=30) as response:
        return response.read()


def digest(value):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", value):
        raise ValueError(f"Invalid registry digest: {value!r}")
    return value


def matches(upstream, wrapper, expected_digest=None):
    token = json.loads(read(
        f"https://ghcr.io/token?service=ghcr.io&scope=repository:{PACKAGE}:pull"
    ))["token"]
    headers = {"Authorization": f"Bearer {token}", "Accept": ACCEPT}

    def registry(path):
        return read(f"{REGISTRY}/{path}", headers)

    try:
        raw = registry("manifests/edge")
    except HTTPError as exc:
        if exc.code == 404:
            return False
        raise
    if expected_digest and "sha256:" + hashlib.sha256(raw).hexdigest() != digest(expected_digest):
        return False

    descriptors = json.loads(raw).get("manifests", [])
    for arch in ("amd64", "arm64"):
        images = [entry for entry in descriptors
                   if entry.get("platform", {}).get("os") == "linux"
                   and entry.get("platform", {}).get("architecture") == arch]
        if len(images) != 1:
            return False
        manifest = json.loads(registry("manifests/" + digest(images[0]["digest"])))
        config = json.loads(registry("blobs/" + digest(manifest["config"]["digest"])))
        labels = config.get("config", {}).get("Labels") or {}
        if (labels.get("io.github.emilyliepold.kcwidrp.upstream-revision") != upstream
                or labels.get("org.opencontainers.image.revision") != wrapper):
            return False
    return True


if __name__ == "__main__":
    print("current" if matches(*sys.argv[1:]) else "stale")
