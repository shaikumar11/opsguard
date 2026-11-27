# OpsGuard

A small systems administration toolkit in Python (standard library only) covering the daily work of a junior systems engineer.

| Command | What it does |
|---|---|
| `capacity` | Fits a trend line to daily usage, forecasts days until a disk, memory or CPU limit is hit, ranks hosts by risk |
| `backup` | Creates a tar.gz backup with a SHA-256 manifest, runs a restore drill, reports missing, extra and corrupt files and restore time |
| `patch` | Compares installed package versions with advisories, reports compliance percent and overdue fixes against severity SLAs |
| `access` | Access review: orphaned, dormant, never used, admin without MFA and separation of duties conflicts |
| `batch` | Runs job streams in dependency order, detects cycles, skips dependents of a failed job |

## Run
```
python -m opsguard capacity
python -m opsguard backup --source /path/to/dir
python -m unittest discover -s tests -v
```
Demo data is synthetic and deterministic, so every command works without real servers. 18 unit tests, CI in GitHub Actions.
