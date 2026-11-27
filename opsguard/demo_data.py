"""Deterministic synthetic data so every command works without real servers."""
import random
from datetime import date, timedelta


def capacity_samples(seed=7, days=30):
    rnd = random.Random(seed)
    plan = {("web-01", "disk"): (55, 0.9), ("web-01", "cpu"): (40, 0.02),
            ("db-01", "disk"): (62, 1.3), ("db-01", "memory"): (70, 0.45),
            ("app-02", "memory"): (48, 0.05), ("app-02", "disk"): (30, 0.1)}
    return {k: [min(start + slope * d + rnd.uniform(-1, 1), 100) for d in range(days)]
            for k, (start, slope) in plan.items()}


def hosts():
    return {"web-01": {"openssl": "3.0.2", "nginx": "1.24.0", "bash": "5.1.16"},
            "db-01": {"openssl": "3.0.13", "postgresql": "15.4", "bash": "5.1.16"},
            "app-02": {"openssl": "1.1.1", "python3": "3.10.4", "bash": "5.2.21"}}


def advisories():
    return [{"id": "ADV-1001", "package": "openssl", "fixed": "3.0.13", "severity": "critical", "published": "2026-10-01"},
            {"id": "ADV-1002", "package": "nginx", "fixed": "1.26.0", "severity": "high", "published": "2026-09-15"},
            {"id": "ADV-1003", "package": "postgresql", "fixed": "15.6", "severity": "medium", "published": "2026-11-10"},
            {"id": "ADV-1004", "package": "bash", "fixed": "5.2.0", "severity": "low", "published": "2026-06-01"}]


def accounts():
    today = date(2026, 11, 27)
    d = lambda n: (today - timedelta(days=n)).isoformat()
    return [{"user": "asha", "roles": ["admin"], "last_login": d(2), "mfa": True},
            {"user": "ravi", "roles": ["deployer", "approver"], "last_login": d(5), "mfa": True},
            {"user": "meena", "roles": ["db_admin", "auditor"], "last_login": d(20), "mfa": True},
            {"user": "kiran", "roles": ["admin"], "last_login": d(9), "mfa": False},
            {"user": "old.contractor", "roles": ["viewer"], "last_login": d(210), "mfa": False},
            {"user": "svc-test", "roles": ["viewer"], "last_login": None, "mfa": False}]


def employees():
    return {"asha", "ravi", "meena", "kiran", "svc-test"}
