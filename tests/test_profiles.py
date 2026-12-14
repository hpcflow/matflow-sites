"""Offline integrity of the site layout and compatibility export."""

import json
from pathlib import Path
import shutil

import jsonschema
import pytest
import yaml

from tools.export_profile import export_profile
from tools.validate import ROOT, validate_repository, validate_site


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "repository"
    shutil.copytree(ROOT / "schema", root / "schema")
    shutil.copytree(ROOT / "sites", root / "sites")
    return root


def test_checked_in_profiles_validate():
    assert "cambridge-CSD3" in validate_repository()


def test_export_preserves_configuration_and_relative_selection(repository):
    path = export_profile("cambridge-CSD3", root=repository)
    data = yaml.safe_load(path.read_text())
    assert data["config"]["default_scheduler"] == "slurm"
    assert data["provisioning"] == {"source": "environments.yaml"}
    assert (path.parent / "environments.yaml").read_bytes() == (
        repository / "sites/cambridge-CSD3/environments.yaml"
    ).read_bytes()
    record = json.loads((path.parent / "provenance.json").read_text())
    assert record["status"] == "draft"
    assert set(record["source_sha256"]) == {
        "site.yaml",
        "config.yaml",
        "environments.yaml",
        "README.md",
    }
    assert record["git"]["commit"] is None
    first = path.read_bytes()
    assert export_profile("cambridge-CSD3", root=repository).read_bytes() == first


def test_mismatched_identifier_is_rejected(repository):
    path = repository / "sites/cambridge-CSD3/site.yaml"
    data = yaml.safe_load(path.read_text())
    data["id"] = "wrong"
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match="does not match"):
        validate_site(path.parent, repository)


def test_validated_status_needs_a_date(repository):
    path = repository / "sites/cambridge-CSD3/site.yaml"
    data = yaml.safe_load(path.read_text())
    data["status"] = "validated"
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(jsonschema.ValidationError):
        validate_site(path.parent, repository)


@pytest.mark.parametrize("reference", ["../outside.yaml", "/outside.yaml"])
def test_metadata_cannot_reference_files_outside_site(repository, reference):
    path = repository / "sites/cambridge-CSD3/site.yaml"
    data = yaml.safe_load(path.read_text())
    data["configuration"] = reference
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(jsonschema.ValidationError):
        validate_site(path.parent, repository)


def test_cannot_export_into_source_tree(repository):
    with pytest.raises(ValueError, match="preserve source"):
        export_profile(
            "cambridge-CSD3", repository / "sites/cambridge-CSD3", repository
        )


def test_export_identifiers_cannot_traverse(repository):
    with pytest.raises(ValueError, match="identifier"):
        export_profile("../outside", root=repository)


def test_installation_definitions_do_not_leak_into_site_selections(repository):
    path = repository / "sites/cambridge-CSD3/environments.yaml"
    data = yaml.safe_load(path.read_text())
    data["environments"]["damask_env"]["implementations"] = {
        "docker": {"image": "floating"}
    }
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(jsonschema.ValidationError):
        validate_site(path.parent, repository)
