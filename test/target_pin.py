#!/usr/bin/env python3
"""The build must pin the target Hermes release (v1.0.3) in both Dockerfiles and
in the build sheet. Static file check: no docker, no app."""
import json
import pathlib
import re
import sys

TARGET = "v1.0.3"
root = pathlib.Path(__file__).resolve().parent.parent
bad = []
for f in ("Dockerfile", "Dockerfile.legacy-data"):
    m = re.search(r"ARG HERMES_IMAGE_VERSION=(\S+)", (root / f).read_text())
    if not m or m.group(1) != TARGET:
        bad.append(f"{f} pins {m.group(1) if m else None}, want {TARGET}")
up = json.loads((root / "template.json").read_text())["upstream"]
if up["version"] != TARGET:
    bad.append(f"template.json upstream.version {up['version']}, want {TARGET}")
if up["image"] != f"nousresearch/hermes-agent:{TARGET}":
    bad.append(f"template.json upstream.image {up['image']}")
for b in bad:
    print("FAIL", b)
print("PASS" if not bad else f"{len(bad)} problems")
sys.exit(1 if bad else 0)
