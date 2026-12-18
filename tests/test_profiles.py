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
    assert data["requires"] == ["matflow>=0.6.0a11"]
    assert data["site_revision"] == {
        "reference": "local export",
        "commit": None,
        "dirty": None,
    }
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


@pytest.mark.parametrize(
    ("requirement", "message"),
    [
        ("matflow>=", "Invalid site compatibility requirement"),
        ("matflow", "must include a version specifier"),
    ],
)
def test_site_compatibility_requirements_are_validated(
    repository, requirement, message
):
    path = repository / "sites/cambridge-CSD3/site.yaml"
    data = yaml.safe_load(path.read_text())
    data["requires"] = [requirement]
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match=message):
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


def test_unsupported_site_implementation_is_rejected(repository):
    path = repository / "sites/cambridge-CSD3/environments.yaml"
    data = yaml.safe_load(path.read_text())
    data["environments"]["damask_env"]["implementations"] = {
        "docker": {"image": "floating"}
    }
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(jsonschema.ValidationError):
        validate_site(path.parent, repository)


def test_csf3_scheduler_settings_are_self_contained():
    actual = validate_site(ROOT / "sites/manchester-CSF3")["config"]
    config = actual["config"]
    assert config["machine"] == "manchester-CSF3"
    assert config["default_scheduler"] == "slurm"
    assert config["default_shell"] == "bash"
    assert config["shells"]["bash"]["defaults"]["executable_args"] == ["--login"]
    assert config["schedulers"]["slurm"]["defaults"]["directives"]["--time"] == "30:00"
    assert set(config["schedulers"]["slurm"]["partitions"]) == {
        "serial",
        "multicore_small",
        "multicore",
        "himem",
        "hpcpool",
    }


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


def test_csf3_native_and_managed_python_interfaces_are_self_contained():
    site = ROOT / "sites/manchester-CSF3"
    native = {
        recipe["name"]: recipe
        for recipe in yaml.safe_load((site / "installed-environments.yaml").read_text())
    }
    selections = yaml.safe_load((site / "environments.yaml").read_text())[
        "environments"
    ]
    assert set(native) == {"damask_env", "matlab_env", "vpsc_env", "cipher_env"}
    assert native["damask_env"]["specifiers"]["version"] == "3.0.2"
    assert native["damask_env"]["executables"][0]["instances"][1]["command"] == (
        "mpirun -n $MATFLOW_RUN_NUM_CORES DAMASK_grid"
    )
    assert {item["label"] for item in native["matlab_env"]["executables"]} == {
        "run_mtex",
        "compile_mtex",
        "run_compiled_mtex",
    }
    assert native["vpsc_env"]["executables"][0]["label"] == "vpsc8"
    assert native["cipher_env"]["executables"][0]["label"] == "cipher"
    for name in ("openfoam_env", "dream_3D_env"):
        uv = selections[name]["implementations"]["uv"]
        assert uv["base_installation"]
        assert "venv_path" not in yaml.safe_dump(uv)
    assert (
        selections["dream_3D_env"]["implementations"]["uv"]["base_installation"]
        == "damask-python-3.1.0"
    )


@pytest.mark.parametrize("site", ["cambridge-CSD3", "manchester-CSF3"])
def test_export_carries_native_recipes_without_copying_catalogue(repository, site):
    path = export_profile(site, root=repository)
    filename = "installed-environments.yaml"
    assert (path.parent / filename).read_bytes() == (
        repository / "sites" / site / filename
    ).read_bytes()
    assert not (path.parent / "catalogue.yaml").exists()
    record = json.loads((path.parent / "provenance.json").read_text())
    assert filename in record["source_sha256"]


def test_missing_native_recipe_is_rejected(repository):
    (repository / "sites/manchester-CSF3/installed-environments.yaml").unlink()
    with pytest.raises(ValueError, match="Missing site environment asset"):
        validate_site(repository / "sites/manchester-CSF3", repository)


def test_csf3_damask_uses_site_native_mpi_interface():
    site = ROOT / "sites/manchester-CSF3"
    recipe = next(
        item
        for item in yaml.safe_load(
            (site / "installed-environments.yaml").read_text()
        )
        if item["name"] == "damask_env"
    )
    assert recipe["specifiers"] == {"version": "3.0.2"}
    selection = yaml.safe_load((site / "environments.yaml").read_bytes())
    assert selection["environments"]["damask_env"]["site"] == "manchester-CSF3"
    assert "module purge" in recipe["setup"]
    assert (
        "module use --append /mnt/eps01-rds/Fonseca-Lightform/shared/software/modulefiles"
        in recipe["setup"]
    )
    assert "module load damask/3.0.2" in recipe["setup"]
    instances = recipe["executables"][0]["instances"]
    assert instances[0]["command"] == "DAMASK_grid"
    assert instances[1]["command"] == "mpirun -n $MATFLOW_RUN_NUM_CORES DAMASK_grid"
    assert instances[1]["num_cores"] == {"start": 2, "stop": 168, "step": 1}
    assert recipe["setup"].splitlines()[0] == "module purge"
    assert "singularity" not in yaml.safe_dump(recipe)
    assert selection["environments"]["damask_env"]["implementations"]["import"][
        "check_commands"
    ] == [{"argv": ["DAMASK_grid", "--help"], "validator": "damask-version"}]


def test_csd3_damask_uses_site_ib_launch_policy():
    site = ROOT / "sites/cambridge-CSD3"
    recipe = yaml.safe_load((site / "installed-environments.yaml").read_bytes())[0]
    assert recipe["specifiers"] == {
        "version": "3.1.0",
        "build": "ib",
    }
    selection = yaml.safe_load((site / "environments.yaml").read_bytes())
    assert selection["environments"]["damask_env"]["site"] == "cambridge-CSD3"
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
    assert selection["environments"]["damask_env"]["implementations"]["import"][
        "check_commands"
    ] == [
        {
            "argv": [
                "singularity",
                "exec",
                "<<var:sif_path>>",
                "DAMASK_grid",
                "--help",
            ],
            "validator": "damask-version",
        }
    ]


def test_csd3_python_stacks_stay_managed_by_uv():
    site = ROOT / "sites/cambridge-CSD3"
    manifest = validate_site(site)["environments"]
    assert manifest["catalogue"] == "builtin://catalogue.yaml"
    selections = manifest["environments"]
    assert selections["python_env"] == {"prefer": ["uv"]}
    assert selections["damask_parse_env"] == {
        "prefer": ["uv"],
        "specifiers": {"version": "3.1.0"},
    }
    assert selections["damask_env"]["prefer"] == ["import"]
    assert selections["damask_env"]["specifiers"]["build"] == "ib"
