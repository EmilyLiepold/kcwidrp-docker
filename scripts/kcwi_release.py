#!/usr/bin/env python3
"""Resolve the next KCWI release without changing the repository."""
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

UPSTREAM = "Keck-DataReductionPipelines/KCWI_DRP"
WRAPPER = "EmilyLiepold/kcwidrp-docker"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
DOCKER_TAG = re.compile(rf"^ARG KCWI_TAG=(v{VERSION})$", re.M)
SHA = r"[0-9a-f]{40}"
DOCKER_COMMIT = re.compile(rf"^ARG KCWI_COMMIT=({SHA})$", re.M)
README_PIN = re.compile(rf"^This checkout builds upstream KCWI DRP tag v{VERSION}\.$", re.M)


def get_json(url, missing_ok=False):
    headers = {"User-Agent": "kcwidrp-docker-release", "Accept": "application/json"}
    if url.startswith("https://api.github.com/") and os.environ.get("GH_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 404 and missing_ok:
            return None
        raise


def resolve(current, fetch=get_json):
    release = fetch(f"https://api.github.com/repos/{UPSTREAM}/releases/latest")
    tag = release.get("tag_name", "")
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise ValueError("Latest upstream release must be published and stable")
    if not re.fullmatch(rf"v{VERSION}", tag):
        raise ValueError("Unexpected upstream tag format")
    def key(v):
        return tuple(map(int, v[1:].split(".")))

    if key(tag) < key(current):
        return "", "", "Upstream is older than the wrapper pin; skipping downgrade."
    existing = fetch(f"https://api.github.com/repos/{WRAPPER}/releases/tags/{tag}", missing_ok=True)
    if existing is not None:
        if existing.get("draft") or existing.get("prerelease") or current != tag:
            return "", "", f"Wrapper release {tag} already exists; leaving it and the pin untouched."
        return "", "", f"Wrapper release {tag} is already published."
    # The commits endpoint peels annotated tags to the exact commit.
    commit = fetch(f"https://api.github.com/repos/{UPSTREAM}/commits/{tag}").get("sha", "")
    if not re.fullmatch(SHA, commit):
        raise ValueError("Upstream release did not resolve to a full commit SHA")
    return tag, commit, f"Ready to build and test {tag} ({commit})."


def write_pin(tag, commit):
    if not re.fullmatch(rf"v{VERSION}", tag) or not re.fullmatch(SHA, commit):
        raise ValueError("Invalid source pin")
    replacements = (
        (Path("Dockerfile"), ((DOCKER_TAG, f"ARG KCWI_TAG={tag}"),
                              (DOCKER_COMMIT, f"ARG KCWI_COMMIT={commit}"))),
        (Path("README.md"), ((README_PIN, f"This checkout builds upstream KCWI DRP tag {tag}."),)),
    )
    updated = {}
    for path, rules in replacements:
        content = path.read_text()
        for pattern, line in rules:
            content, count = pattern.subn(line, content)
            if count != 1:
                raise ValueError(f"Expected exactly one version line in {path}, found {count}")
        updated[path] = content
    for path, content in updated.items():
        path.write_text(content)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--write-pin", metavar=("TAG", "COMMIT"), nargs=2)
    args = parser.parse_args()
    if args.write_pin:
        write_pin(*args.write_pin)
    else:
        pins = DOCKER_TAG.findall(Path("Dockerfile").read_text())
        if len(pins) != 1:
            raise ValueError("Expected exactly one Dockerfile pin")
        tag, commit, reason = resolve(pins[0])
        print(reason)
        if output := os.environ.get("GITHUB_OUTPUT"):
            with open(output, "a") as stream:
                print(f"tag={tag}\ncommit={commit}", file=stream)
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a") as stream:
                print(reason, file=stream)
