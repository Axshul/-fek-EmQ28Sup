# Opaque log file inventory

This repository contains binary `.logs` files whose format and purpose are not documented here. The verifier does not decode or interpret them. It checks the current files against `logs-manifest.json` so that accidental changes, deletions, or additions are visible.

Run the check with Python 3:

```sh
python3 verify_logs.py
```

The command exits with status 0 when every listed file matches its recorded size and SHA-256 hash. It exits with status 1 for a mismatch and status 2 if the directory or manifest cannot be read. To check a copied set of files, run `python3 verify_logs.py --directory /path/to/copy`.

The manifest records the 35 `.logs` files present on 2026-12-31. It is an inventory for detecting accidental changes, not proof of a file's origin or meaning. The separate `CONTRIBUTION_CALENDAR_2026.md` documents the synthetic calendar commits.
