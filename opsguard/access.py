"""Access review: flag dormant, orphaned, over-privileged and conflicting accounts."""
from datetime import date
from typing import List

CONFLICTS = [({"deployer", "approver"}, "separation of duties: deployer and approver"),
             ({"db_admin", "auditor"}, "separation of duties: db_admin and auditor")]


def review(accounts: List[dict], active_employees: set, today: date, dormant_days: int = 90) -> List[dict]:
    """accounts: user, roles (list), last_login (ISO date or None), mfa (bool)."""
    issues = []

    def add(user, kind, detail):
        issues.append({"user": user, "issue": kind, "detail": detail})

    for a in accounts:
        user, roles = a["user"], set(a["roles"])
        if user not in active_employees:
            add(user, "ORPHANED", "account belongs to a user who has left")
        if a["last_login"] is None:
            add(user, "NEVER_USED", "no login recorded")
        else:
            idle = (today - date.fromisoformat(a["last_login"])).days
            if idle > dormant_days:
                add(user, "DORMANT", f"no login for {idle} days")
        if "admin" in roles and not a.get("mfa"):
            add(user, "ADMIN_NO_MFA", "admin role without MFA")
        for pair, why in CONFLICTS:
            if pair <= roles:
                add(user, "CONFLICT", why)
    return issues
