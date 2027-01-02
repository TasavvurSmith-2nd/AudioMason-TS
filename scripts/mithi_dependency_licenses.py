"""Emit an installed-package license inventory without extra dependencies."""
from __future__ import annotations

import argparse
import json
from importlib import metadata
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packages = []
    for dist in metadata.distributions():
        meta = dist.metadata
        name = meta.get("Name") or "unknown"
        packages.append({
            "name": name,
            "version": dist.version,
            "license": meta.get("License") or "UNDECLARED_IN_METADATA",
            "license_classifiers": [
                item for item in (meta.get_all("Classifier") or [])
                if item.startswith("License ::")
            ],
            "license_files": list(meta.get_all("License-File") or []),
        })
    packages.sort(key=lambda item: (item["name"].lower(), item["version"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({"package_count": len(packages), "packages": packages}, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
