"""Validate site metadata and profile structure without contacting clusters."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import jsonschema
from packaging.requirements import InvalidRequirement, Requirement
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
    documents: dict[str, Any] = {}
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
    assets: set[str] = set()
    catalogue_reference = documents["environments"]["catalogue"]

    def asset_path(reference: str) -> Path:
        path = directory / reference
        if path.is_symlink() or path.resolve().parent != directory:
            raise ValueError(
                "Site environment assets must stay inside their directory."
            )
        if not path.is_file():
            raise ValueError(f"Missing site environment asset: {path}")
        assets.add(reference)
        return path

    def check_schema(value: Any, name: str) -> None:
        schema = json.loads(
            (root / "schema" / f"{name}.schema.json").read_text(encoding="utf-8")
        )
        jsonschema.Draft202012Validator(schema).validate(value)

    def validate_implementations(definitions: dict[str, Any]) -> None:
        for name, definition in definitions.items():
            for method, implementation in definition["implementations"].items():
                if method == "uv":
                    labels = [
                        executable["label"]
                        for executable in implementation.get("executables", [])
                    ]
                    if "python_script" in labels or len(labels) != len(set(labels)):
                        raise ValueError(
                            "UV native executable labels must be unique and cannot replace python_script."
                        )
                elif method == "import":
                    reference = implementation["source"]
                    recipes = yaml.safe_load(
                        asset_path(reference).read_text(encoding="utf-8")
                    )
                    check_schema(recipes, "installed-environments")
                    matches = [
                        recipe
                        for recipe in recipes
                        if recipe["name"] == name
                        and recipe["specifiers"] == definition["specifiers"]
                    ]
                    if len(matches) != 1:
                        raise ValueError(
                            f"Expected one installed environment recipe for {name}."
                        )

    selections = documents["environments"]["environments"]
    if catalogue_reference != "builtin://catalogue.yaml":
        catalogue = load_mapping(asset_path(catalogue_reference))
        check_schema(catalogue, "catalogue")
        for name, selection in selections.items():
            if "implementations" in selection:
                continue
            definition = catalogue["environments"].get(name)
            if definition is None or definition["specifiers"] != selection.get(
                "specifiers", {}
            ):
                raise ValueError(f"Site catalogue has no matching environment: {name}")
        validate_implementations(catalogue["environments"])
    overlays = {
        name: {
            "specifiers": selection.get("specifiers", {}),
            "implementations": selection["implementations"],
        }
        for name, selection in selections.items()
        if "implementations" in selection
    }
    if overlays:
        check_schema({"schema_version": 1, "environments": overlays}, "catalogue")
        validate_implementations(overlays)
    documents["assets"] = sorted(assets)
    metadata = documents["site"]
    if metadata["id"] != directory.name:
        raise ValueError(f"Site identifier does not match directory: {directory}")
    try:
        for requirement in metadata.get("requires", []):
            parsed_requirement = Requirement(requirement)
            if parsed_requirement.url is not None or not parsed_requirement.specifier:
                raise ValueError(
                    "Site compatibility requirements must include a version specifier."
                )
    except InvalidRequirement as exc:
        raise ValueError(f"Invalid site compatibility requirement: {exc}") from exc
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
