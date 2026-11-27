"""Capacity trend analysis: fit a line to usage samples and forecast days to full."""
from dataclasses import dataclass
from typing import List, Optional, Sequence


@dataclass
class Trend:
    host: str
    metric: str
    latest: float
    slope_per_day: float
    days_to_limit: Optional[float]
    status: str


def linear_fit(ys: Sequence[float]):
    """Least squares line over x = 0..n-1. Returns slope, intercept."""
    n = len(ys)
    if n < 2:
        raise ValueError("need at least 2 samples")
    xs = range(n)
    mx = (n - 1) / 2
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    return slope, my - slope * mx


def analyse(host: str, metric: str, daily: List[float], limit: float = 100.0,
            warn_days: int = 30, crit_days: int = 7) -> Trend:
    """daily holds one usage percentage per day, oldest first."""
    slope, intercept = linear_fit(daily)
    latest = daily[-1]
    days = None
    if slope > 1e-9:
        days = max((limit - latest) / slope, 0.0)
    if latest >= 95 or (days is not None and days <= crit_days):
        status = "CRITICAL"
    elif latest >= 80 or (days is not None and days <= warn_days):
        status = "WARNING"
    else:
        status = "OK"
    return Trend(host, metric, round(latest, 1), round(slope, 3),
                 None if days is None else round(days, 1), status)


def report(samples: dict) -> List[Trend]:
    """samples maps (host, metric) -> list of daily percentages."""
    out = [analyse(h, m, v) for (h, m), v in samples.items()]
    order = {"CRITICAL": 0, "WARNING": 1, "OK": 2}
    return sorted(out, key=lambda t: (order[t.status], t.days_to_limit if t.days_to_limit is not None else 1e9))
