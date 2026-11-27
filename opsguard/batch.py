"""Batch job streams: dependency ordering, cycle detection and failure propagation."""
import time
from typing import Callable, Dict, List


class CycleError(Exception):
    pass


def order(jobs: Dict[str, List[str]]) -> List[str]:
    """Topological order of jobs. jobs maps job -> list of jobs it depends on."""
    for j, deps in jobs.items():
        for d in deps:
            if d not in jobs:
                raise KeyError(f"{j} depends on unknown job {d}")
    state, result = {}, []

    def visit(j, path):
        if state.get(j) == 2:
            return
        if state.get(j) == 1:
            raise CycleError(" -> ".join(path + [j]))
        state[j] = 1
        for d in sorted(jobs[j]):
            visit(d, path + [j])
        state[j] = 2
        result.append(j)

    for j in sorted(jobs):
        visit(j, [])
    return result


def run(jobs: Dict[str, List[str]], actions: Dict[str, Callable[[], None]]) -> dict:
    """Run in dependency order. A failed job makes its dependents SKIPPED."""
    status, duration = {}, {}
    for j in order(jobs):
        if any(status[d] != "SUCCESS" for d in jobs[j]):
            status[j], duration[j] = "SKIPPED", 0.0
            continue
        start = time.perf_counter()
        try:
            actions[j]()
            status[j] = "SUCCESS"
        except Exception as exc:  # job failures are reported, not raised
            status[j] = f"FAILED: {exc}"
        duration[j] = round(time.perf_counter() - start, 4)
    failed = [j for j, s in status.items() if s.startswith("FAILED")]
    skipped = [j for j, s in status.items() if s == "SKIPPED"]
    return {"status": status, "duration": duration, "failed": failed, "skipped": skipped}
