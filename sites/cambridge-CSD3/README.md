# Cambridge CSD3

**Draft: not validated on the cluster.** This profile combines minimal Slurm/Bash
configuration with the existing CSD3 InfiniBand DAMASK interface and UV-managed
MatFlow Python/parser environments. Scheduler partitions and account settings still
need to be chosen for the actual allocation.

## DAMASK launch policy

It records `site: cambridge-CSD3` as metadata and selects by `version: "3.1.0"` and
`build: ib`.
This is a site-specific InfiniBand SIF interface, not the generic OCI/container
recipe previously used by this draft.

The setup:

- Initialise `/etc/profile.d/modules.sh` and purge modules.
- Load `singularity`, `dot`, `rhel8/slurm`, `rhel8/global`, and
  `rhel8/default-icl`.
- Set `OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK`.
- Set `UCX_TLS=^posix` for the documented CSD3 `/proc` restriction.
- Assign `IMG_PATH` from the required `sif_path` variable.

The executable runs through Slurm for 1–64 cores:

```bash
srun -v --mpi=pmix --ntasks="$MATFLOW_RUN_NUM_MPI_RANKS" --cpus-per-task=1 singularity exec "$IMG_PATH" DAMASK_grid
```

Choose workflow resources so the Slurm allocation, MPI ranks and thread count agree.
This profile does not establish a general hybrid/MPI policy for other images.
When selecting among multiple DAMASK bindings, request the `site`, `version` and
`build` specifiers explicitly.

## Provisioning and inputs

`environments.yaml` binds the site DAMASK SIF through `import`, and selects
the application's `matflow-python` and `damask-python-3.1.0` UV installations for
`python_env` and `damask_parse_env`. Setup also provisions the rest of MatFlow's
built-in Python suite. Python versions and locks remain owned by MatFlow. No
manual Python environment path is needed.

You must supply the existing, suitable InfiniBand SIF path. Registration does not
build, pull, copy or checksum that image. Setup runs
`singularity exec <sif_path> DAMASK_grid --help` on the setup host and fails unless
the image reports DAMASK 3.1.0. The same check runs on `matflow go` (environment
checks are on by default).
A generic downloaded
Docker image is not assumed compatible with this site's MPI/IB setup. The SIF
must be readable under the same path from execution nodes.

Preview with MatFlow's provisioning branch:

```console
matflow setup cambridge-CSD3 --var sif_path /shared/project/damask-3.1.0-ib.sif --dry-run
```

Supply your actual SIF path. Use `--root` to select a shared installation
directory if the default is not accessible from compute nodes. Remove
`--dry-run` when ready to import configuration, register DAMASK and provision its
Python roles. Development checkouts can be provided with
`--editable /path/to/matflow --editable /path/to/hpcflow`. This requires the
current provisioning SDK's UV `base_installation` support. Existing conflicting
bindings require an explicit `--replace`.

Before validation, confirm module versions, image provenance, allocation/account,
rank placement and a small scheduled DAMASK workflow on CSD3. UV verifies Python;
the DAMASK version check runs the image serially without `srun`, so it does not
verify Slurm, PMIx or InfiniBand.
No site commands are run by the repository's offline tests. Record actual cluster
validation in `site.yaml` before changing its status.

References: [CSD3 quick start](https://docs.hpc.cam.ac.uk/user-guide/quickstart.html)
and [CSD3 modules](https://docs.hpc.cam.ac.uk/hpc/user-guide/modules.html).
