# Migration source fixture

`manchester-CSF3.yaml` is an unchanged copy from the Apache-2.0-licensed
[hpcflow/matflow-configs](https://github.com/hpcflow/matflow-configs) repository:

- Commit: `5615fdb2d5ea74e82395cac9afec8bdeae9f5774`
- Path: `manchester-CSF3.yaml`
- SHA-256: `654ac425bafec42216eb191913129184a22a21d9e26d89363c9ad86be2485ac2`
- Retrieved: 2026-12-14

Tests compare the new profile with this pinned source, allowing only the deliberate
omission of empty source-reset lists. The Slurm time scalar is preserved as text.
CI reads this fixture locally and never fetches a moving upstream branch.

`environments/manchester-CSF3.yaml` is also retained unchanged from the same
commit. It contains the site-installed software module and executable definitions.
Its SHA-256 is `1cad11489d623a2dd2040cc1ac795812933045306d1557f9626c646d888c7119`.

`environments/cambridge-CSD3-damask.yaml` is retained unchanged from commit
`5615fdb2d5ea74e82395cac9afec8bdeae9f5774`. Its SHA-256 is
`2541393d24ba82e701fee035145cbc6ad163f55f1c7c82355095de42a75ca524`.
It defines the InfiniBand SIF, Slurm/PMIx and UCX launch interface used by CSD3.
