# Rosetta/PyRosetta environment status

The official channel exposes both full Rosetta and PyRosetta release
`2026.34+release.de92a3c0de`:

- `rosetta-2026.34+release.de92a3c0de-0.conda`: 1,800,594,898 bytes;
- `pyrosetta-2026.34+release.de92a3c0de-py312_0.conda`: 1,439,812,141 bytes.

The full Rosetta package is the primary target because several collected paper
protocols require command-line applications such as `rosetta_scripts`,
`rna_denovo`, docking, and ddG applications. Neither package has been
downloaded.

Both official release channels were checked. A single west-channel range
request transferred about 0.67 MB in 15 seconds; a 16-way 1 MiB range test did
not finish within 2.5 minutes and was terminated. The east conda mirror was
slower. Installing this package through the present connection is therefore
deferred rather than silently running for hours.

No Rosetta/PyRosetta result is currently claimed. Before installation, record
the applicable Rosetta license and select an isolated environment with at least
5 GB free space for package, extraction, database, and test artifacts.
