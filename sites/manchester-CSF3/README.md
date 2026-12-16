# Manchester CSF3

**Draft migration: the new setup/provisioning path has not been validated on CSF3.**
Scheduler and software configuration come from both existing MatFlow CSF3 files.
This entry does not claim that every inherited constraint, module or path is still
current or accessible to all CSF3 users.

## Source and preserved settings

Migrated from [matflow-configs/manchester-CSF3.yaml](https://github.com/hpcflow/matflow-configs/blob/5615fdb2d5ea74e82395cac9afec8bdeae9f5774/manchester-CSF3.yaml)
and [environments/manchester-CSF3.yaml](https://github.com/hpcflow/matflow-configs/blob/5615fdb2d5ea74e82395cac9afec8bdeae9f5774/environments/manchester-CSF3.yaml)
at commit `5615fdb2d5ea74e82395cac9afec8bdeae9f5774`. Both originals are retained
as offline migration fixtures in `tests/fixtures/matflow-configs/`.

Preserved settings:

- Invocation matching `login*.csf3.man.alces.network`.
- Machine name `manchester-CSF3` and application log path.
- Bash with `--login`, so the cluster login-shell configuration is loaded.
- Slurm as the default scheduler, with the direct scheduler also available.
- The default Slurm time directive `30:00` (30 minutes).
- The `serial`, `multicore_small`, `multicore`, `himem` and `hpcpool` partition
  constraints and supported parallel modes, copied unchanged.

No default partition, project account, email address or personal storage path is
invented. The four empty source lists (`environment_sources`, `task_schema_sources`,
`command_file_sources` and `parameter_sources`) are deliberately omitted: applying
a site profile should not clear sources the user has registered locally.

The time directive is explicitly quoted. The legacy file uses an unquoted
`30:00`, which YAML 1.1 readers can misinterpret as a number; MatFlow's YAML 1.2
reader treats it as a string. Quoting preserves the intended value through export.

## Environment provisioning

The separate upstream environments file supplies most module paths and native
interfaces below. DAMASK uses the newer LightForm wiki instructions instead of
the old matflow-configs Singularity recipe.

| Environment | Preserved native software | Python provisioning |
|---|---|---|
| `damask_env` | Native DAMASK 3.0.2 with the cluster Open MPI; LightForm wiki setup | None required by this definition |
| `matlab_env` | MATLAB R2021a with MTEX 6.1.1, compiler and compiled runner | None required by this definition |
| `vpsc_env` | VPSC 8 | None required by this definition |
| `cipher_env` | CIPHER 2026-07, serial/MPI variants | None required by this definition |
| `openfoam_env` | crystaldynamicsFoam/OpenFOAM 2506_nov2026 utilities and serial/MPI solver | UV, using MatFlow's `matflow-python` base installation |
| `dream_3D_env` | DREAM.3D PipelineRunner 6.5.171 from the existing site module | UV, using MatFlow's `damask-python-3.1.0` scientific/parser base |

`environments.yaml` inherits MatFlow's built-in catalogue and adds these site bindings.
`installed-environments.yaml` contains only the four native-only import recipes.
For DREAM.3D and OpenFOAM, the UV recipes retain the upstream native setup and
executables, but replace `source "<<var:venv_path>>"/bin/activate` and the generic
`python_script` command with managed Python. No manual `venv_path` is needed.
Python versions, requirements locks and application-version policy are expanded
from the installed MatFlow catalogue using `base_installation`; they are not
copied into this repository. DREAM.3D's Python base includes the DAMASK Python
library as part of the existing tested parser lock; its module-provided native
DREAM.3D executable is unchanged.

### DAMASK native module

DAMASK follows [section 5 of the LightForm guide](https://lightform-group.github.io/wiki/software_and_simulation/matflow-csf3-slurm#5-set-up-the-damask-environment),
pinned to wiki commit `7be3bb4286ac6d21b10534143a1579cc84b8649c`:

```bash
module purge
module use --append /mnt/eps01-rds/Fonseca-Lightform/shared/software/modulefiles
module load damask/3.0.2
```

The serial command is `DAMASK_grid`. For 2–168 cores, it uses
`mpirun -n $MATFLOW_RUN_NUM_CORES DAMASK_grid`. This supersedes the old
`singularity run $DAMASK_grid` recipe and its 32-core range. The shared software
is restricted to LightForm group members. Keep `module purge` first, and follow
the guide's instruction to submit without an Anaconda module loaded: inherited
HDF5 libraries can conflict with the native build. DAMASK decomposes along z;
choose a core count no greater than the number of z cells, preferably dividing it.
The migrated recipe remains an import of a site-installed binary, not a download
or new DAMASK installation.

The native-only recipes use the `import` implementation: registration does not
install or runtime-verify the software. UV verifies Python and its imports through
the module setup; it does not establish native solver or MPI availability. The
native commands and modulefile paths remain site-provided, including the shared
`/mnt/eps01-rds/jf01-home01/...` paths from upstream. Check access to that group's
installation before use. No container image is pulled and no native binary is
replaced by this profile.

Export and preview using the current provisioning branch:

```console
python tools/export_profile.py manchester-CSF3
matflow setup manchester-CSF3 --profile build/manchester-CSF3/manchester-CSF3.yaml --root /shared/project/matflow-environments --dry-run
```

Choose your actual persistent shared installation root. During development, use
`--editable /path/to/matflow --editable /path/to/hpcflow` when provisioned Python
must use those checkouts. This profile requires the SDK support for UV
`base_installation` and additional native `executables`; older released SDKs do
not understand those fields. Remove `--dry-run` when ready to import the
configuration, register native interfaces and provision the two Python roles.
Existing conflicting bindings require an explicit `--replace`.

Only run setup where site policy permits provisioning and environment checks.
Verify allocation, partitions, native modules, each executable, MPI launch and
small representative workflows on the actual cluster before marking this profile
validated. The old `matflow-configs` files remain untouched.

## References

- [Official CSF3 documentation](https://ri.itservices.manchester.ac.uk/csf3/)
- [LightForm DAMASK setup](https://lightform-group.github.io/wiki/software_and_simulation/matflow-csf3-slurm#5-set-up-the-damask-environment)
- [Pinned wiki source](https://github.com/lightform-group/wiki/blob/7be3bb4286ac6d21b10534143a1579cc84b8649c/collections/_software_and_simulation/matflow_csf3_slurm.md)
- [Exact upstream profile](https://github.com/hpcflow/matflow-configs/blob/5615fdb2d5ea74e82395cac9afec8bdeae9f5774/manchester-CSF3.yaml)

The old `matflow-configs` repository is unchanged and remains available to older
installations. As elsewhere in this repository, use the exporter until MatFlow
supports direct discovery of the nested site layout.
