# OpsGuard

![CI](https://github.com/shaikumar11/opsguard/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Tests](https://img.shields.io/badge/tests-18%20passing-brightgreen)

**A systems administration toolkit that automates five routine operations jobs: capacity planning, backup verification, patch compliance, access review and batch scheduling.**

Pure Python standard library. No installs, no real servers needed: every command runs on deterministic demo data.

---

## Why this exists

Day to day, a systems engineer answers five questions:

| Question | Command |
|---|---|
| Which server runs out of disk first, and when? | `capacity` |
| Can we actually restore last night's backup? | `backup` |
| Which hosts are missing security patches, and are we past the deadline? | `patch` |
| Who has access they should not have? | `access` |
| If one job in the nightly chain fails, what else is affected? | `batch` |

OpsGuard answers each one with a command, a clear report and tests.

## Quick start

```bash
git clone https://github.com/shaikumar11/opsguard.git
cd opsguard
python -m unittest discover -s tests      # 18 tests
python -m opsguard capacity               # also: backup, patch, access, batch
python -m opsguard backup --source /path/to/any/folder   # real backup and restore drill
```

## What each command does

### `capacity`: trend forecast and risk ranking
Fits a least squares line to daily usage samples, then forecasts the days until the limit.

`days_to_limit = (100 - latest_usage) / slope_per_day`

`CRITICAL` if usage is at least 95% or the limit is 7 days away or less. `WARNING` if usage is at least 80% or the limit is 30 days away or less. Hosts are sorted worst first.

```
HOST     METRIC    NOW%  SLOPE/DAY  DAYS LEFT  STATUS
db-01    disk      99.6      1.273        0.3  CRITICAL
web-01   disk      81.3      0.913       20.5  WARNING
db-01    memory    83.6      0.457       35.8  WARNING
app-02   disk      32.0      0.105      647.9  OK
```

### `backup`: restore drill, not just a backup
A backup nobody has restored is only a hope. This command:
1. Creates a `tar.gz` archive and a SHA-256 manifest of every file.
2. Restores the archive into a temporary directory.
3. Compares the restored files with the manifest and reports missing, extra and corrupt files plus restore time.
4. Rejects archives containing paths that escape the target directory.

`apply_retention()` keeps the newest N backups and removes older archives and manifests.

```json
{ "archive": "backup-drill.tar.gz", "files": 2, "missing": [], "extra": [],
  "corrupt": [], "restore_seconds": 0.002, "ok": true }
```

### `patch`: compliance against severity deadlines
Compares installed package versions with advisories. Each finding is checked against a deadline by severity (critical 7 days, high 30, medium 60, low 90) and marked `OVERDUE` or `in SLA`. Overdue and critical findings come first.

```
Hosts 3, fully patched 0, compliance 0.0%, overdue 5
  app-02  ADV-1001 openssl 1.1.1 -> 3.0.13 critical 57d OVERDUE
  db-01   ADV-1003 postgresql 15.4 -> 15.6 medium   17d in SLA
```

### `access`: access review
Flags five kinds of problem: `ORPHANED` (user has left), `DORMANT` (no login for over 90 days), `NEVER_USED`, `ADMIN_NO_MFA`, and `CONFLICT` (separation of duties: deployer with approver, db_admin with auditor).

```
  ravi            CONFLICT      separation of duties: deployer and approver
  kiran           ADMIN_NO_MFA  admin role without MFA
  old.contractor  ORPHANED      account belongs to a user who has left
```

### `batch`: job streams with dependencies
Orders jobs with a depth first topological sort, reports the exact path of any dependency cycle, and when a job fails it marks only its dependents as `SKIPPED`. Independent jobs still run.

```
  extract   SUCCESS
  archive   SUCCESS      <- independent of the failure, still runs
  validate  FAILED: schema mismatch
  load      SKIPPED
  report    SKIPPED
```

## Project layout

```
opsguard/
  capacity.py    linear_fit, analyse, report
  backup.py      create_backup, verify_restore, apply_retention
  patch.py       vtuple, compliance
  access.py      review
  batch.py       order, run, CycleError
  demo_data.py   deterministic synthetic fleet, advisories and accounts
  cli.py         argparse entry point
tests/           18 unittest tests
.github/workflows/ci.yml
```

## Design decisions

- **Standard library only.** Runs on any machine with Python, which is the situation on a locked down server.
- **Logic separated from I/O.** Each module takes plain data in and returns plain data out, so every rule is unit tested without touching a real system.
- **Deterministic demo data.** A fixed seed and a fixed "today" make every output reproducible, which keeps the tests stable.
- **Failures are reported, not raised.** A failing batch job becomes a status line, the way a scheduler reports it.

## Tests

18 tests cover the trend math (exact fit, flat usage, too few samples), restore drills that detect missing and corrupt files, retention, version comparison, each access rule, cycle detection, unknown dependencies and failure propagation. GitHub Actions runs the tests and every command on each push.

## Limitations

- Demo data is synthetic. The modules are written so real data (monitoring exports, package lists, an access export) can replace it.
- Capacity forecasting is linear. It does not model weekly seasonality or sudden growth.
- Version comparison handles numeric dotted versions, not every distro package format.
- Backups are local file level, not block level or remote.

## Roadmap

- Read real inputs from CSV and JSON files
- Export weekly reports as Markdown
- Seasonal forecasting for capacity
