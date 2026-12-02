"""Weekly throughput forecasts. All data and protocol settings come from the caller."""

import hashlib
import random
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from math import ceil

WEEK = timedelta(weeks=1)


@dataclass(frozen=True)
class PointForecast:
    weeks: int | None  # None means zero historical mean.


@dataclass(frozen=True)
class MonteCarloForecast:
    # Index 0 holds the number of paths reaching the target in week 1.
    counts_by_week: tuple[int, ...]
    beyond_horizon: int
    zero_history: bool

    def quantile(self, p: float) -> int | None:
        """Nearest rank on all paths. None means the rank lies beyond the horizon."""
        if not 0 < p <= 1:
            raise ValueError("Probability must be in (0, 1]")
        total = sum(self.counts_by_week) + self.beyond_horizon
        rank = ceil(Decimal(str(p)) * total)
        cumulative = 0
        for week, count in enumerate(self.counts_by_week, start=1):
            cumulative += count
            if cumulative >= rank:
                return week
        return None


def past_weeks(weekly: Mapping[date, int], origin: date, minimum: int) -> list[int]:
    """Return the consecutive observed suffix, oldest first, ending before origin."""
    if type(origin) is not date or origin.weekday() != 0:
        raise ValueError("Origin must be a Monday date (00:00 UTC)")
    if minimum < 1:
        raise ValueError("Minimum history must be positive")
    day = origin - WEEK
    history = []
    while day in weekly:
        value = weekly[day]
        if type(value) is not int or value < 0:
            raise ValueError(f"Invalid throughput for {day}: {value!r}")
        history.append(value)
        day -= WEEK
    if len(history) < minimum:
        raise ValueError("Insufficient consecutive history before the origin")
    history.reverse()
    return history


def forecast(weekly_by_project: Mapping[str, Mapping[date, int]], project: str,
             origin: date, target: int, method: str, config: dict) -> PointForecast | MonteCarloForecast:
    """Forecast time for B completions. Fixed-issue priority scenarios reuse this output."""
    if type(target) is not int or target < 1:
        raise ValueError("Target must be a positive integer")
    history = past_weeks(weekly_by_project[project], origin,
                         config["calendar"]["min_consecutive_history_weeks"])
    if method == "baseline":
        volume = sum(history)
        if volume == 0:
            return PointForecast(None)
        return PointForecast((target * len(history) + volume - 1) // volume)
    if method != "all":
        windows = {f"w{n}": n for n in config["methods"]["rolling_windows_weeks"]}
        if method not in windows:
            raise ValueError(f"Unknown forecasting method: {method}")
        window = windows[method]
        if not 1 <= window <= len(history):
            raise ValueError("Insufficient history for rolling window")
        history = history[-window:]

    sim = config["simulation"]
    iterations, horizon = sim["iterations"], sim["horizon_weeks"]
    if iterations < 1 or horizon < 1:
        raise ValueError("Simulation needs positive iterations and horizon")
    counts = [0] * horizon
    if not any(history):
        return MonteCarloForecast(tuple(counts), iterations, zero_history=True)
    seed_key = f"{sim['seed']}|{project}|{origin.isoformat()}T00:00:00Z|{method}|{target}"
    seed = int.from_bytes(hashlib.sha256(seed_key.encode("utf-8")).digest(), "big")
    rng = random.Random(seed)
    for _ in range(iterations):
        completed = 0
        for index in range(horizon):
            completed += history[rng.randrange(len(history))]
            if completed >= target:
                counts[index] += 1
                break
    return MonteCarloForecast(tuple(counts), iterations - sum(counts), zero_history=False)
