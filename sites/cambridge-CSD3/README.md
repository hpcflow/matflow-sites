# Cambridge CSD3

**Draft: not validated on the cluster.** This profile combines minimal Slurm/Bash
configuration with the existing CSD3 InfiniBand DAMASK interface and UV-managed
MatFlow Python/parser environments. Scheduler partitions and account settings still
need to be chosen for the actual allocation.

## DAMASK source and launch policy

The DAMASK recipe is copied unchanged from
[matflow-configs/environments/cambridge-CSD3-damask.yaml](https://github.com/hpcflow/matflow-configs/blob/5615fdb2d5ea74e82395cac9afec8bdeae9f5774/environments/cambridge-CSD3-damask.yaml)
at commit `5615fdb2d5ea74e82395cac9afec8bdeae9f5774`. An offline fixture is kept in
`tests/fixtures/matflow-configs/environments/` for migration checks.

It selects `site: cambridge-CSD3`, `version: "3.1.0"`, and `build: ib`.
This is a site-specific InfiniBand SIF interface, not the generic OCI/container
recipe previously used by this draft.

The upstream setup is preserved:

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

The rank-count variable and threading setup are copied from upstream; choose
workflow resources so the Slurm allocation, MPI ranks and thread count agree.
This migration does not establish a general hybrid/MPI policy for other images.
When selecting among multiple DAMASK bindings, request the `site`, `version` and
`build` specifiers explicitly.

## Provisioning and inputs

`catalogue.yaml` binds the native DAMASK environment through `import`, and reuses
the application's `matflow-python` and `damask-python-3.1.0` UV installations for
`python_env` and `damask_parse_env`. Python versions and locks remain owned by
MatFlow. No manual Python environment path is needed.

You must supply the existing, suitable InfiniBand SIF path. Registration does not
build, pull, copy, checksum or runtime-verify that image. A generic downloaded
Docker image is not assumed compatible with this site's MPI/IB setup. The SIF
must be readable under the same path from execution nodes.

Export and preview from this repository:

```console
python tools/export_profile.py cambridge-CSD3
matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --var sif_path /shared/project/damask-3.1.0-ib.sif --root /shared/project/matflow-environments --dry-run
```

Both shared paths are examples; supply actual allocation-specific paths. Remove
`--dry-run` when ready to import configuration, register DAMASK and provision its
Python roles. Development checkouts can be provided with
`--editable /path/to/matflow --editable /path/to/hpcflow`. This requires the
current provisioning SDK's UV `base_installation` support. Existing conflicting
bindings require an explicit `--replace`.

Before validation, confirm module versions, image provenance, allocation/account,
rank placement and a small scheduled DAMASK workflow on CSD3. UV verifies Python;
importing the native recipe does not verify Slurm, PMIx, InfiniBand or the image.
No site commands are run by the repository's offline tests. Record actual cluster
validation in `site.yaml` before changing its status.

The export includes its local catalogue, native recipe and `provenance.json`.
Retain that provenance file with setup results. Current MatFlow does not yet
discover this nested repository layout or automatically embed export provenance.

References: [CSD3 quick start](https://docs.hpc.cam.ac.uk/user-guide/quickstart.html),
[CSD3 modules](https://docs.hpc.cam.ac.uk/hpc/user-guide/modules.html), and the
pinned environment definition above. The old repository remains unchanged.
