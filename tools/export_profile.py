"""Export a site into the flat profile understood by the provisioning branch."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

import yaml

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.validate import ROOT, validate_site


def git_provenance(root: Path) -> dict[str, Any]:
    def git(*args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "-C", str(root), *args],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except FileNotFoundError:
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=normal")
    return {
        "commit": commit,
        "dirty": bool(status) if commit is not None and status is not None else None,
    }


def export_profile(site: str, output: Path | None = None, root: Path = ROOT) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", site):
        raise ValueError("Use a site identifier, not a filesystem path.")
    directory = root / "sites" / site
    documents = validate_site(directory, root)
    destination = (output if output is not None else root / "build" / site).resolve()
    if destination.is_relative_to((root / "sites").resolve()):
        raise ValueError("Export outside sites/ to preserve source profiles.")
    git = git_provenance(root)
    commit = git["commit"]
    profile = {
        **documents["config"],
        "provisioning": {"source": "environments.yaml"},
        "requires": documents["site"].get("requires", []),
        "site_revision": {
            "reference": commit or "local export",
            "commit": commit,
            "dirty": git["dirty"],
        },
    }
    sources = {
        filename: hashlib.sha256((directory / filename).read_bytes()).hexdigest()
        for filename in [
            "site.yaml",
            "config.yaml",
            "environments.yaml",
            "README.md",
            *documents["assets"],
        ]
    }
    provenance = {
        "schema_version": 1,
        "site": site,
        "status": documents["site"]["status"],
        "git": git,
        "source_sha256": sources,
    }
    destination.mkdir(parents=True, exist_ok=True)
    profile_path = destination / f"{site}.yaml"
    profile_path.write_text(
        yaml.safe_dump(profile, sort_keys=False), encoding="utf-8", newline="\n"
    )
    (destination / "environments.yaml").write_bytes(
        (directory / "environments.yaml").read_bytes()
    )
    for filename in documents["assets"]:
        (destination / filename).write_bytes((directory / filename).read_bytes())
    (destination / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return profile_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    path = export_profile(args.site, args.output)
    print(path)
    print(
        "Draft profile: cluster validation is outstanding."
        if validate_site(ROOT / "sites" / args.site)["site"]["status"] == "draft"
        else "Recorded cluster validation is available in site.yaml."
    )


if __name__ == "__main__":
    main()
