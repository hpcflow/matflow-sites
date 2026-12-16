# matflow-sites

> [!WARNING]
> **Work in progress.** The site profiles are drafts and have not been validated
> on their clusters. Use the
> [MatFlow provisioning branch](https://github.com/hpcflow/matflow/tree/feat/environment-provisioning)
> with its locked dependencies for site catalogue overlays and Python suite setup.

Authoritative site-specific configuration and environment provisioning selections
for MatFlow.

| Site | Environments | Setup command | Maintainer |
| --- | --- | --- | --- |
| ![Cambridge CSD3 badge](assets/cambridge-csd3.svg)<br>[Cambridge CSD3](sites/cambridge-CSD3/) | <table><tr><th>Environment</th><th>Version</th></tr><tr><td>Python</td><td>CPython 3.13.18</td></tr><tr><td>scikit-learn</td><td>1.10.0</td></tr><tr><td>Gmsh</td><td>4.15.2</td></tr><tr><td>MOOSE processing</td><td>PyVista 0.49.3</td></tr><tr><td>formable</td><td>0.1.22</td></tr><tr><td>DefDAP</td><td>1.3.1</td></tr><tr><td>DAMASK parser</td><td>DAMASK 3.1.0; damask-parse 0.6.2</td></tr><tr><td>DAMASK</td><td>3.1.0 (InfiniBand SIF)</td></tr></table> | `matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --var sif_path /path/to/damask.sif --root /shared/project/matflow-environments` | [@aplowman](https://github.com/aplowman) |
| ![Manchester CSF3 badge](assets/manchester-csf3.svg)<br>[Manchester CSF3](sites/manchester-CSF3/) | <table><tr><th>Environment</th><th>Version</th></tr><tr><td>Python</td><td>CPython 3.13.18</td></tr><tr><td>scikit-learn</td><td>1.10.0</td></tr><tr><td>Gmsh</td><td>4.15.2</td></tr><tr><td>MOOSE processing</td><td>PyVista 0.49.3</td></tr><tr><td>formable</td><td>0.1.22</td></tr><tr><td>DefDAP</td><td>1.3.1</td></tr><tr><td>DAMASK parser</td><td>DAMASK 3.1.0; damask-parse 0.6.2</td></tr><tr><td>OpenFOAM (crystaldynamicsFoam)</td><td>2506_nov2026</td></tr><tr><td>DREAM.3D</td><td>6.5.171</td></tr><tr><td>DAMASK</td><td>3.0.2</td></tr><tr><td>MATLAB/MTEX</td><td>R2021a / 6.1.1</td></tr><tr><td>VPSC</td><td>8</td></tr><tr><td>CIPHER</td><td>2026-07</td></tr></table> | `matflow setup manchester-CSF3 --profile build/manchester-CSF3/manchester-CSF3.yaml --root /shared/project/matflow-environments` | [@aplowman](https://github.com/aplowman) |

From this repository, first export the chosen site with
`python tools/export_profile.py SITE`, using the site ID from its setup command.
Replace the example paths and check the site prerequisites before running setup.
Add `--dry-run` to preview without changing your MatFlow configuration or
installing software. Setup includes the built-in Python suite and the site
selections; site-provided software is registered, not installed.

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

The new repository layout is not yet discovered by `matflow setup SITE`. Export
one site to the flat format currently understood by that command. From this
repository, first install the exporter dependencies with
`python -m pip install -r requirements-dev.txt`, then run:

```console
python tools/export_profile.py cambridge-CSD3
matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --var sif_path /shared/project/damask-3.1.0-ib.sif --root /shared/project/matflow-environments --dry-run
```

The installation path is an example; choose your own persistent shared storage.
The export contains a configuration/provisioning profile, its environment selection
file, any referenced catalogue/native recipes, and `provenance.json` with
source file hashes, Git commit and dirty status.
It does not change your MatFlow configuration. Keep that provenance file with the
setup result. It is not yet automatically embedded by MatFlow.

Draft profiles are available for Cambridge CSD3 and Manchester CSF3. Read each
site's README before use. The files in this repository are the source of truth for
these profiles. Nothing is published by the local validation and export tools;
adding nested discovery and source-commit capture to MatFlow is a separate
follow-up. Resolve remote profiles to an immutable commit when that integration
is added, rather than relying on a changing branch for reproducibility.

## Add a site

Copy a site directory, choose a stable identifier, update its three YAML files and
write its prerequisites. Leave `status: draft` and `last_validated: null` until it
has been exercised on the actual system. Then record the validation date, engine
and software checks in `validation.details`, and change status to `validated`.
Run the offline checks and a MatFlow setup dry run using a matching application.
The schema version describes this repository's file format; it is independent of
the application catalogue's schema version.

## Licence

This repository is licensed under the [Apache 2.0 licence](LICENSE).
