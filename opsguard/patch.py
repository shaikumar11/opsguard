"""Patch compliance: compare installed package versions with required fixed versions."""
from datetime import date
from typing import Dict, List

SLA_DAYS = {"critical": 7, "high": 30, "medium": 60, "low": 90}


def vtuple(v: str):
    return tuple(int(p) if p.isdigit() else 0 for p in v.replace("-", ".").split("."))


def compliance(hosts: Dict[str, Dict[str, str]], advisories: List[dict], today: date) -> dict:
    """hosts: host -> {package: version}. advisories: id, package, fixed, severity, published (ISO date)."""
    findings = []
    for host, pkgs in sorted(hosts.items()):
        for adv in advisories:
            installed = pkgs.get(adv["package"])
            if installed is None or vtuple(installed) >= vtuple(adv["fixed"]):
                continue
            age = (today - date.fromisoformat(adv["published"])).days
            sla = SLA_DAYS[adv["severity"]]
            findings.append({"host": host, "advisory": adv["id"], "package": adv["package"],
                             "installed": installed, "fixed": adv["fixed"],
                             "severity": adv["severity"], "age_days": age,
                             "overdue": age > sla})
    findings.sort(key=lambda f: (not f["overdue"], list(SLA_DAYS).index(f["severity"]), f["host"]))
    patched = len(hosts) - len({f["host"] for f in findings})
    return {"hosts": len(hosts), "fully_patched": patched,
            "compliance_pct": round(100 * patched / len(hosts), 1) if hosts else 100.0,
            "overdue": sum(f["overdue"] for f in findings), "findings": findings}
