"""Validate site metadata and profile structure without contacting clusters."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_mapping(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or any(not isinstance(key, str) for key in data):
        raise ValueError(f"Expected a mapping with string keys: {path}")
    return data


def validate_site(directory: Path, root: Path = ROOT) -> dict[str, Any]:
    directory = directory.resolve()
    if directory.parent != (root / "sites").resolve():
        raise ValueError("Site directories must be direct children of sites/.")
    documents = {}
    for kind, filename in (
        ("site", "site.yaml"),
        ("config", "config.yaml"),
        ("environments", "environments.yaml"),
    ):
        path = directory / filename
        if path.is_symlink() or not path.resolve().is_relative_to(directory):
            raise ValueError(
                f"Site references must stay inside their directory: {path}"
            )
        data = load_mapping(path)
        schema = json.loads(
            (root / "schema" / f"{kind}.schema.json").read_text(encoding="utf-8")
        )
        jsonschema.Draft202012Validator(
            schema, format_checker=jsonschema.FormatChecker()
        ).validate(data)
        documents[kind] = data
    metadata = documents["site"]
    if metadata["id"] != directory.name:
        raise ValueError(f"Site identifier does not match directory: {directory}")
    if not (directory / "README.md").is_file():
        raise ValueError(f"Site README is missing: {directory}")
    return documents


def validate_repository(root: Path = ROOT) -> list[str]:
    directories = sorted(path for path in (root / "sites").iterdir() if path.is_dir())
    if not directories:
        raise ValueError("No site profiles were found.")
    return [validate_site(path, root)["site"]["id"] for path in directories]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    sites = validate_repository(args.root)
    print(f"Validated {len(sites)} site profile(s): {', '.join(sites)}")


if __name__ == "__main__":
    main()
