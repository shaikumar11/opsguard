"""Command line: python -m opsguard <command>."""
import argparse
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

from . import access, backup, batch, capacity, demo_data, patch

TODAY = date(2026, 11, 27)


def cmd_capacity(_):
    print(f"{'HOST':8} {'METRIC':7} {'NOW%':>6} {'SLOPE/DAY':>10} {'DAYS LEFT':>10}  STATUS")
    for t in capacity.report(demo_data.capacity_samples()):
        d = "-" if t.days_to_limit is None else t.days_to_limit
        print(f"{t.host:8} {t.metric:7} {t.latest:>6} {t.slope_per_day:>10} {d:>10}  {t.status}")


def cmd_backup(args):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(args.source) if args.source else Path(tmp) / "src"
        if not args.source:
            (src / "conf").mkdir(parents=True)
            (src / "conf" / "app.ini").write_text("port=8080\n")
            (src / "data.db").write_text("rows\n" * 200)
        dest = Path(tmp) / "backups"
        archive = backup.create_backup(src, dest, "drill")
        print(json.dumps(backup.verify_restore(archive), indent=2))


def cmd_patch(_):
    r = patch.compliance(demo_data.hosts(), demo_data.advisories(), TODAY)
    print(f"Hosts {r['hosts']}, fully patched {r['fully_patched']}, compliance {r['compliance_pct']}%, overdue {r['overdue']}")
    for f in r["findings"]:
        flag = "OVERDUE" if f["overdue"] else "in SLA"
        print(f"  {f['host']:7} {f['advisory']} {f['package']} {f['installed']} -> {f['fixed']} {f['severity']:8} {f['age_days']}d {flag}")


def cmd_access(_):
    for i in access.review(demo_data.accounts(), demo_data.employees(), TODAY):
        print(f"  {i['user']:15} {i['issue']:13} {i['detail']}")


def cmd_batch(_):
    jobs = {"extract": [], "validate": ["extract"], "load": ["validate"], "report": ["load"], "archive": ["extract"]}
    def boom():
        raise RuntimeError("schema mismatch")
    actions = {j: (lambda: None) for j in jobs}
    actions["validate"] = boom
    r = batch.run(jobs, actions)
    for j in batch.order(jobs):
        print(f"  {j:9} {r['status'][j]}")


COMMANDS = {"capacity": cmd_capacity, "backup": cmd_backup, "patch": cmd_patch,
            "access": cmd_access, "batch": cmd_batch}


def main(argv=None):
    p = argparse.ArgumentParser(prog="opsguard")
    p.add_argument("command", choices=COMMANDS)
    p.add_argument("--source", help="directory to back up (backup command)")
    args = p.parse_args(argv)
    COMMANDS[args.command](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
