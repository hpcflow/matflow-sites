# Manchester CSF3

**Draft: the setup/provisioning path has not been validated on CSF3.**
This profile describes the site's scheduler configuration and software interfaces;
module availability and paths still need to be verified by users on the cluster.

## Scheduler settings

- Invocation matching `login*.csf3.man.alces.network`.
- Machine name `manchester-CSF3` and application log path.
- Bash with `--login`, so the cluster login-shell configuration is loaded.
- Slurm as the default scheduler, with the direct scheduler also available.
- The default Slurm time directive `30:00` (30 minutes).
- The `serial`, `multicore_small`, `multicore`, `himem` and `hpcpool` partition
  constraints and supported parallel modes.

No default partition, project account, email address or personal storage path is
invented. The four empty source lists (`environment_sources`, `task_schema_sources`,
`command_file_sources` and `parameter_sources`) are deliberately omitted: applying
a site profile should not clear sources the user has registered locally.

The time directive is represented as a string so it remains `30:00`.

## Environment provisioning

| Environment | Preserved native software | Python provisioning |
|---|---|---|
| `damask_env` | Native DAMASK 3.0.2 with the cluster Open MPI | None required by this definition |
| `matlab_env` | MATLAB R2021a with MTEX 6.1.1, compiler and compiled runner | None required by this definition |
| `vpsc_env` | VPSC 8 | None required by this definition |
| `cipher_env` | CIPHER 2026-07, serial/MPI variants | None required by this definition |
| `openfoam_env` | crystaldynamicsFoam/OpenFOAM 2506_nov2026 utilities and serial/MPI solver | UV, using MatFlow's `matflow-python` base installation |
| `dream_3D_env` | DREAM.3D PipelineRunner 6.5.171 from the existing site module | UV, using MatFlow's `damask-python-3.1.0` scientific/parser base |

`environments.yaml` inherits MatFlow's built-in catalogue and adds these site bindings.
Setup provisions MatFlow's built-in Python suite alongside them.
`installed-environments.yaml` contains only the four native-only import recipes.
For DREAM.3D and OpenFOAM, the UV recipes use the existing site modules and native
executables alongside managed Python. No manual `venv_path` is needed.
Python versions, requirements locks and application-version policy are expanded
from the installed MatFlow catalogue using `base_installation`; they are not
copied into this repository. DREAM.3D's Python base includes the DAMASK Python
library as part of the existing tested parser lock; its module-provided native
DREAM.3D executable is unchanged.

The OpenFOAM setup sources the site-provided `foamDotFile` in a Bash conditional
so intermediate nonzero statuses do not abort setup. A nonzero status from the
sourced script itself still stops setup.

### DAMASK native module

The native DAMASK module is loaded with:

```bash
module purge
module use --append /mnt/eps01-rds/Fonseca-Lightform/shared/software/modulefiles
module load damask/3.0.2
```

The serial command is `DAMASK_grid`. For 2–168 cores, it uses
`mpirun -n $MATFLOW_RUN_NUM_CORES DAMASK_grid`. The shared module path may require site group access. Keep `module purge` first and avoid loading
Anaconda modules, since inherited HDF5 libraries can conflict with the native build.
DAMASK decomposes along z;
choose a core count no greater than the number of z cells, preferably dividing it.
The recipe imports a site-installed binary; it does not download or install DAMASK.
Setup loads the module, runs `DAMASK_grid --help` and fails unless it reports
DAMASK 3.0.2. The same check runs on `matflow go` (environment checks are on by
default). It does not check
MPI launch.

The current CSF3 DAMASK build does not report its version correctly, so the check
fails. If the installation otherwise works, pass
`--warn-on-validation-failure damask` to `matflow setup`, `matflow env provision`
or `matflow go`. A version mismatch is then reported as a warning;
a failing command still fails. The option is not saved, so repeat it each time:

```console
matflow setup manchester-CSF3 --warn-on-validation-failure damask
matflow go workflow.yaml --warn-on-validation-failure damask
```

This option requires an HPCFlow release containing commit `69706d02`.

The other native-only recipes use the `import` implementation without checks:
registration does not
install or runtime-verify the software. UV verifies Python and its imports through
the module setup; it does not establish native solver or MPI availability. The
native commands and modulefile paths are site-provided, including shared
`/mnt/eps01-rds/...` paths. Check access to those installations before use.
No container image is pulled and no native binary is
replaced by this profile.

Preview with MatFlow's provisioning branch:

```console
matflow setup manchester-CSF3 --dry-run
```

Use `--root` to select a shared installation directory if the default is not
accessible from compute nodes. During development, use
`--editable /path/to/matflow --editable /path/to/hpcflow` when provisioned Python
must use those checkouts. This profile requires the SDK support for UV
`base_installation` and additional native `executables`; older released SDKs do
not understand those fields. Remove `--dry-run` when ready to import the
configuration, register native interfaces, and provision the managed environments.
Existing conflicting bindings require an explicit `--replace`.

Only run setup where site policy permits provisioning and environment checks.
Verify allocation, partitions, native modules, each executable, MPI launch and
small representative workflows on the actual cluster before marking this profile
validated.

## References

- [Official CSF3 documentation](https://ri.itservices.manchester.ac.uk/csf3/)
