# Changelog

Releases use calendar versions, `vYYYY.MM.N`, where `N` counts releases within a
month from zero. Each entry lists the environment changes per site.

## Unreleased

### Manchester CSF3 and Cambridge CSD3

- Check the DAMASK solver version during setup and `matflow go --check-envs`, using
  MatFlow's `damask-version` validator on `DAMASK_grid --help`. Setup fails if the
  reported version differs from the selected one (CSF3: 3.0.2; CSD3: 3.1.0).
- Use MatFlow's `feat/environment-provisioning` branch at `3e9392f` or later. No
  MatFlow release includes the validator yet, so the `requires` version is unchanged.

## v2026.12.3

### Manchester CSF3 and Cambridge CSD3

- Record the cluster as `site` metadata rather than as an environment specifier.
  Software versions and executable definitions are unchanged.
- Use MatFlow's `feat/environment-provisioning` branch at `967fcc7` or later,
  with HPCFlow support for the new metadata. Existing registrations and selectors
  using the `site` specifier are not migrated automatically.

## v2026.12.2

### Manchester CSF3

- Fix OpenFOAM setup under Bash `errexit`: source the site-provided startup script
  in a conditional, tolerating its internal nonzero statuses while preserving a
  nonzero status from the sourced script itself.
- No environment selections changed. The profile remains a draft and has not
  been validated on CSF3.

## v2026.12.1

No environment selections changed. Both site metadata files now require
`matflow>=0.6.0a11`, so setup rejects older MatFlow versions before changing
configuration or installing environments. The release also carries source
revision metadata for setup output and exported profiles.

## v2026.12.0

First release. Both sites are drafts and have not yet been validated on the
cluster.

Requires MatFlow with site setup support (the `feat/environment-provisioning`
branch).

### Cambridge CSD3

- Python suite from the built-in catalogue: Python 3.13.18, scikit-learn 1.10.0,
  Gmsh 4.15.2, MOOSE processing (PyVista 0.49.3), formable 0.1.22, DefDAP 1.3.1
  and DAMASK parser (DAMASK 3.1.0; damask-parse 0.6.2).
- DAMASK 3.1.0 from an InfiniBand Singularity image, given with `--var sif_path`.

### Manchester CSF3

- The same built-in Python suite as Cambridge CSD3.
- Existing installations: OpenFOAM (crystaldynamicsFoam) 2506_nov2026,
  DREAM.3D 6.5.171, DAMASK 3.0.2, MATLAB/MTEX R2021a / 6.1.1, VPSC 8 and
  CIPHER 2026-07.
