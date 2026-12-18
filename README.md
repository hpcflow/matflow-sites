# matflow-sites

> [!WARNING]
> **Work in progress.** The site profiles are drafts and have not been validated
> on their clusters. Use the
> [MatFlow provisioning branch](https://github.com/hpcflow/matflow/tree/feat/environment-provisioning)
> with its locked dependencies for site catalogue overlays and Python suite setup.

Authoritative site-specific configuration and environment provisioning selections
for MatFlow.

## Supported sites

Run the commands below after [installing MatFlow](#use-with-the-current-provisioning-branch).
You do not need to clone this repository or export a profile. Check the site
prerequisites before running setup. Use `--root /path/to/shared/storage` if the
default installation directory is not accessible from compute nodes. Add
`--dry-run` to preview without changing your configuration or installing software.
Site-provided software is registered, not installed.

### Cambridge CSD3

![Cambridge CSD3 badge](assets/cambridge-csd3.svg)

[Site prerequisites](sites/cambridge-CSD3/) · Maintainer: [@aplowman](https://github.com/aplowman)

```bash
matflow setup cambridge-CSD3 --var sif_path /path/to/damask.sif
```

Environments available after setup:

| Environment | Version |
| --- | --- |
| Python | CPython 3.13.18 |
| scikit-learn | 1.10.0 |
| Gmsh | 4.15.2 |
| MOOSE processing | PyVista 0.49.3 |
| formable | 0.1.22 |
| DefDAP | 1.3.1 |
| DAMASK parser | DAMASK 3.1.0; damask-parse 0.6.2 |
| DAMASK | 3.1.0 (InfiniBand SIF) |

### Manchester CSF3

![Manchester CSF3 badge](assets/manchester-csf3.svg)

[Site prerequisites](sites/manchester-CSF3/) · Maintainer: [@aplowman](https://github.com/aplowman)

```bash
matflow setup manchester-CSF3
```

Environments available after setup:

| Environment | Version |
| --- | --- |
| Python | CPython 3.13.18 |
| scikit-learn | 1.10.0 |
| Gmsh | 4.15.2 |
| MOOSE processing | PyVista 0.49.3 |
| formable | 0.1.22 |
| DefDAP | 1.3.1 |
| DAMASK parser | DAMASK 3.1.0; damask-parse 0.6.2 |
| OpenFOAM (crystaldynamicsFoam) | 2506_nov2026 |
| DREAM.3D | 6.5.171 |
| DAMASK | 3.0.2 |
| MATLAB/MTEX | R2021a / 6.1.1 |
| VPSC | 8 |
| CIPHER | 2026-07 |

## Optional environments

Site setup provisions or registers only the environments listed for that site.
You can add the following environments separately with `matflow env provision`.
Availability depends on the platform and any required software or container engine.

| Environment | Not included by default | Example command |
| --- | --- | --- |
| Julia 1.13.4 | Both sites | `matflow env provision julia` |
| Molly 1.0.1 (Julia 1.13.4) | Both sites | `matflow env provision molly` |
| DREAM.3D 6.5.171 | CSD3 | `matflow env provision dream_3D --var dream3d_source /path/to/DREAM3D` |
| MATLAB/MTEX | CSD3 | `matflow env provision matlab --var matlab_path /path/to/matlab --var mtex_path /path/to/mtex` |
| DAMASK solver (3.1.0, 3.0.0-alpha7, 3.0.0-alpha3) | Built-in implementations are separate from both sites' DAMASK bindings | `matflow env provision damask --specifier version 3.1.0 --method apptainer` |
| Legacy DAMASK parsers (3.0.0a7, 3.0.0a3) | Both sites | `matflow env provision damask_parse --specifier version 3.0.0a7` |

See the [MatFlow environment catalogue guide](https://github.com/hpcflow/matflow/tree/feat/environment-provisioning/matflow/data/environments)
for platform support and software prerequisites. To preview a command without
installing or registering anything, add `--dry-run`.

## Layout

```text
sites/<site-id>/
  site.yaml          # Metadata, supported platforms and validation status
  config.yaml        # MatFlow configuration import fragment
  environments.yaml  # Built-in catalogue selections and site implementations
  installed-environments.yaml  # Optional native-only import recipes
  README.md          # Access prerequisites, user choices and known limitations
schema/               # JSON schemas for these files
tools/                # Offline validation and current-format export
tests/                # Structural, reference and export checks
```

Keep provisioner classes, software download recipes, container digests and
Python dependency locks in MatFlow. This repository selects those implementations,
adds site module commands and describes scheduler configuration. Both current sites
inherit `builtin://catalogue.yaml` and define site-only implementations in
`environments.yaml`. These can bind native installations using import recipes or
combine native executables with a built-in UV `base_installation`. This supports
site-provided software without duplicating application Python locks or installers.
If `environments.yaml` instead references a site-local catalogue, it replaces the
built-in catalogue: missing names do not fall back to application definitions.
An adjacent `catalogue.yaml` is ignored unless referenced. Keep the built-in
reference when a site should inherit application environments and overlay
site-specific implementations in `environments.yaml`.
Keep account names, credentials, private download URLs and personal paths local.
Use literal YAML blocks (`|`) for multi-line shell scripts and folded blocks
(`>` or `>-`) to wrap a long single-line command without adding shell line breaks.

## Validate

Python 3.10 or newer is required:

```console
python -m pip install -r requirements-dev.txt
python tools/validate.py
python -m pytest -q
```

CI runs these checks on Linux and Windows. Validation is offline: it checks schemas,
site identifiers, contained references, catalogue selection structure and exports.
It does not contact a cluster, execute module setup, or prove that a particular
installed MatFlow version contains the selected software. MatFlow's own dry run
performs catalogue/version resolution. Cluster validation must be recorded in
`site.yaml`, with a date and what was actually tested.

## Use with the current provisioning branch

In a checkout of MatFlow's `feat/environment-provisioning` branch, run
`poetry install --only main` to install MatFlow and its locked HPCFlow revision.
Use `poetry run matflow` from that checkout, or run `matflow` directly with the
Poetry environment active.

`matflow setup SITE` reads the site files from the release of this repository
pinned by MatFlow. MatFlow checks each site's `requires` entries before setup.
For a GitHub-hosted profile it reports the selected release and resolved commit
in the setup result.
To use a different release without upgrading MatFlow, override the profile directory:

```console
matflow config set site_profiles_dir https://raw.githubusercontent.com/hpcflow/matflow-sites/v2026.12.4/sites
```

The override applies to `matflow setup`; it does not change `remote_import_dir`.
To restore MatFlow's pinned release, unset `site_profiles_dir`. To test local edits,
install the exporter dependencies
with `python -m pip install -r requirements-dev.txt` from this repository, export
the site, and pass the resulting profile explicitly:

```console
python tools/export_profile.py cambridge-CSD3
matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --var sif_path /shared/project/damask-3.1.0-ib.sif --root /shared/project/matflow-environments --dry-run
```

The installation path is an example; choose your own persistent shared storage.
The export contains a configuration/provisioning profile, its environment selection
file, any referenced catalogue/native recipes, and `provenance.json` with
source file hashes, Git commit and dirty status.
The exported profile carries compatibility requirements and the source commit into
MatFlow's setup result. Keep `provenance.json` alongside it to retain source hashes
and dirty status. Exporting does not change your MatFlow configuration.

## Releases

Releases are tagged with calendar versions, `vYYYY.MM.N`, and listed with their
environment changes in the [changelog](CHANGELOG.md). Releases are immutable:
a published tag can't be moved or deleted. Each MatFlow version pins one release,
so its `matflow setup SITE` always reads the same site files.

To make a release, add a changelog entry, confirm that CI passes on `main`, then
create the release from that commit:

```console
gh release create vYYYY.MM.N --target main --title vYYYY.MM.N --notes-file NOTES.md
```

`NOTES.md` holds that release's changelog entry. Then update the pinned release
in MatFlow's `site_profiles_dir`.

## Add a site

Copy a site directory, choose a stable identifier, update its three YAML files,
declare compatible MatFlow versions under `requires`, and write its prerequisites.
Leave `status: draft` and `last_validated: null` until it
has been exercised on the actual system. Then record the validation date, engine
and software checks in `validation.details`, and change status to `validated`.
Run the offline checks and a MatFlow setup dry run using a matching application.
The schema version describes this repository's file format; it is independent of
the application catalogue's schema version.

## Licence

This repository is licensed under the [Apache 2.0 licence](LICENSE).
