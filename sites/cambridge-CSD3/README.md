# Cambridge CSD3

**Draft: not validated on the cluster.** This profile supplies minimal Slurm/Bash
configuration and selects the MatFlow Python environment, DAMASK 3.1.0 through
Singularity, and its matching UV parser environment. It does not configure MPI.

CSD3's [quick start](https://docs.hpc.cam.ac.uk/user-guide/quickstart.html)
shows the `singularity/current` module and Slurm. The
[modules guide](https://docs.hpc.cam.ac.uk/hpc/user-guide/modules.html)
describes loading modules. These pages are references, not evidence that this
profile has been tested. Check which module and engine version your node provides;
the provisioner needs support for `--no-eval`.

Before use:

1. Obtain cluster access and choose the correct project account and partition.
2. Choose a persistent installation root visible at the same path on compute nodes.
3. Ensure the site permits image downloads/conversion and execution where you run
   setup; use an interactive allocation if required.
4. Configure scratch space and engine caches for image conversion if necessary.
5. Verify the engine, a small DAMASK workflow, and subsequent reuse on compute nodes.

From this repository, export and preview the profile:

```console
python tools/export_profile.py cambridge-CSD3
matflow setup cambridge-CSD3 --profile build/cambridge-CSD3/cambridge-CSD3.yaml --root /shared/project/matflow-environments --dry-run
```

The shared path is illustrative: supply your allocation's actual path. Remove
`--dry-run` only when ready to import configuration and provision software. Supply
`--var container_module NAME` if the module is not `singularity/current`. During
development, pass `--editable /path/to/matflow --editable /path/to/hpcflow` if
provisioned jobs must use those checkouts. No account, partition, email or personal
storage path is committed here. Set job resources for your allocation separately.

The exporter writes `provenance.json` alongside the profile. Retain it with the
setup result. Current MatFlow does not yet discover this repository's nested layout
or automatically attach this export provenance to workflow records.
