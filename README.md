# matflow-sites

Site-specific configuration and environment provisioning selections for MatFlow.
This is a standalone repository. The existing
[matflow-configs](https://github.com/hpcflow/matflow-configs) remains available for
older installations and is not changed by this repository.

## Layout

```text
sites/<site-id>/
  site.yaml          # Metadata, supported platforms and validation status
  config.yaml        # MatFlow configuration import fragment
  environments.yaml  # Built-in catalogue selections and site implementations
  catalogue.yaml     # Optional site catalogue of existing native interfaces/UV bindings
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

The new repository layout is not yet discovered by `matflow setup SITE`. Export
one site to the flat format currently understood by that command:

```console
python tools/export_profile.py cambridge-CSD3
matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --var sif_path /shared/project/damask-3.1.0-ib.sif --root /shared/project/matflow-environments --dry-run
```

The installation path is an example; choose your own persistent shared storage.
The export contains a configuration/provisioning profile, its environment selection
file, any referenced site catalogue/native recipes, and `provenance.json` with
source file hashes, Git commit and dirty status.
It does not change your MatFlow configuration. Keep that provenance file with the
setup result. It is not yet automatically embedded by MatFlow.

Draft profiles are available for Cambridge CSD3 and Manchester CSF3. Read each
site's README before use. CSF3 preserves the scheduler settings from a pinned
`matflow-configs` commit, with migration details and a source fixture for audit.
Application remote defaults still point to the old repository. Nothing is published by these
tools; adding nested discovery and source-commit capture to MatFlow is a separate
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

## Publish this repository

Create an empty `matflow-sites` repository on GitHub, then add its remote and push
this repository's `main` branch. No remote is configured by the local scaffold.
The Apache 2.0 licence matches the existing `matflow-configs` repository. Legacy
profiles are migrated selectively with provenance; the old repository and its
history remain unchanged.
