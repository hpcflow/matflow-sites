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
    assert set(record["source_sha256"]) >= {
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


def test_csf3_migration_preserves_upstream_scheduler_settings():
    import hashlib

    source = ROOT / "tests/fixtures/matflow-configs/manchester-CSF3.yaml"
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == "654ac425bafec42216eb191913129184a22a21d9e26d89363c9ad86be2485ac2"
    )
    legacy = yaml.safe_load(source.read_text())
    # Preserve the YAML 1.2 string instead of YAML 1.1 sexagesimal conversion.
    raw = yaml.load(source.read_text(), Loader=yaml.BaseLoader)
    legacy["config"]["schedulers"]["slurm"]["defaults"]["directives"]["--time"] = raw[
        "config"
    ]["schedulers"]["slurm"]["defaults"]["directives"]["--time"]
    for key in (
        "environment_sources",
        "task_schema_sources",
        "command_file_sources",
        "parameter_sources",
    ):
        assert legacy["config"].pop(key) == []
    actual = validate_site(ROOT / "sites/manchester-CSF3")["config"]
    assert actual == legacy


def test_csf3_export_preserves_time_and_invocation(repository):
    path = export_profile("manchester-CSF3", root=repository)
    profile = yaml.safe_load(path.read_text())
    assert (
        profile["config"]["schedulers"]["slurm"]["defaults"]["directives"]["--time"]
        == "30:00"
    )
    assert profile["invocation"]["match"]["hostname"] == [
        "login*.csf3.man.alces.network"
    ]
    assert profile["config"]["shells"]["bash"]["defaults"]["executable_args"] == [
        "--login"
    ]


def test_csf3_selects_managed_python_for_python_roles():
    documents = validate_site(ROOT / "sites/manchester-CSF3")
    assert documents["site"]["status"] == "draft"
    choices = documents["environments"]["environments"]
    assert set(choices) == {
        "damask_env",
        "matlab_env",
        "vpsc_env",
        "cipher_env",
        "openfoam_env",
        "dream_3D_env",
    }
    assert choices["dream_3D_env"]["prefer"] == ["uv"]
    assert choices["openfoam_env"]["prefer"] == ["uv"]
    assert all(
        choices[name]["prefer"] == ["import"]
        for name in set(choices) - {"dream_3D_env", "openfoam_env"}
    )


def test_csf3_keeps_native_commands_and_replaces_manual_python():
    original = yaml.safe_load(
        (
            ROOT / "tests/fixtures/matflow-configs/environments/manchester-CSF3.yaml"
        ).read_text()
    )
    site = ROOT / "sites/manchester-CSF3"
    native = {
        recipe["name"]: recipe
        for recipe in yaml.safe_load((site / "installed-environments.yaml").read_text())
    }
    catalogue = yaml.safe_load((site / "catalogue.yaml").read_text())
    for recipe in original:
        name = recipe["name"]
        if name == "damask_env":
            continue  # DAMASK follows the newer, independently pinned LightForm wiki.
        if name in native:
            assert native[name] == recipe
        else:
            uv = catalogue["environments"][name]["implementations"]["uv"]
            assert uv["executables"] == [
                item
                for item in recipe["executables"]
                if item["label"] != "python_script"
            ]
            assert uv["setup"] == [
                line
                for line in recipe["setup"].splitlines()
                if "<<var:venv_path>>" not in line
            ]
            assert "venv_path" not in yaml.safe_dump(uv)
    assert (
        catalogue["environments"]["dream_3D_env"]["implementations"]["uv"][
            "base_installation"
        ]
        == "damask-python-3.1.0"
    )


def test_csf3_export_carries_site_catalogue_and_native_recipes(repository):
    path = export_profile("manchester-CSF3", root=repository)
    for filename in ("catalogue.yaml", "installed-environments.yaml"):
        assert (path.parent / filename).read_bytes() == (
            repository / "sites/manchester-CSF3" / filename
        ).read_bytes()
    record = json.loads((path.parent / "provenance.json").read_text())
    assert {"catalogue.yaml", "installed-environments.yaml"} <= set(
        record["source_sha256"]
    )


def test_missing_native_recipe_is_rejected(repository):
    (repository / "sites/manchester-CSF3/installed-environments.yaml").unlink()
    with pytest.raises(ValueError, match="Missing site environment asset"):
        validate_site(repository / "sites/manchester-CSF3", repository)


def test_csf3_damask_follows_lightform_native_mpi_recipe():
    recipe = next(
        item
        for item in yaml.safe_load(
            (ROOT / "sites/manchester-CSF3/installed-environments.yaml").read_text()
        )
        if item["name"] == "damask_env"
    )
    expected = yaml.safe_load(
        (ROOT / "tests/fixtures/lightform-wiki/damask-CSF3.yaml").read_text()
    )[0]
    assert recipe.pop("doc")
    assert recipe["specifiers"].pop("site") == "manchester-CSF3"
    assert recipe == expected
    instances = recipe["executables"][0]["instances"]
    assert instances[0]["command"] == "DAMASK_grid"
    assert instances[1]["command"] == "mpirun -n $MATFLOW_RUN_NUM_CORES DAMASK_grid"
    assert instances[1]["num_cores"] == {"start": 2, "stop": 168, "step": 1}
    assert recipe["setup"].splitlines()[0] == "module purge"
    assert "singularity" not in yaml.safe_dump(recipe)


def test_csd3_damask_preserves_upstream_ib_launch_policy():
    site = ROOT / "sites/cambridge-CSD3"
    expected = (
        ROOT / "tests/fixtures/matflow-configs/environments/cambridge-CSD3-damask.yaml"
    ).read_bytes()
    assert (site / "installed-environments.yaml").read_bytes() == expected
    recipe = yaml.safe_load(expected)[0]
    assert recipe["specifiers"] == {
        "site": "cambridge-CSD3",
        "version": "3.1.0",
        "build": "ib",
    }
    assert "export UCX_TLS=^posix" in recipe["setup"]
    assert ". /etc/profile.d/modules.sh" in recipe["setup"]
    command = recipe["executables"][0]["instances"][0]["command"]
    assert (
        command
        == 'srun -v --mpi=pmix --ntasks="$MATFLOW_RUN_NUM_MPI_RANKS" --cpus-per-task=1 singularity exec "$IMG_PATH" DAMASK_grid'
    )
    assert recipe["executables"][0]["instances"][0]["num_cores"] == {
        "start": 1,
        "stop": 64,
        "step": 1,
    }


def test_csd3_python_stacks_stay_managed_by_uv():
    site = ROOT / "sites/cambridge-CSD3"
    definitions = yaml.safe_load((site / "catalogue.yaml").read_text())["environments"]
    assert definitions["python_env"]["implementations"]["uv"] == {
        "base_installation": "matflow-python"
    }
    assert definitions["damask_parse_env"]["implementations"]["uv"] == {
        "base_installation": "damask-python-3.1.0"
    }
    selections = validate_site(site)["environments"]["environments"]
    assert selections["damask_env"]["prefer"] == ["import"]
    assert selections["damask_env"]["specifiers"]["build"] == "ib"
