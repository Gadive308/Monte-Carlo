"""Observed outcomes and scoring, independently of forecasts and storage."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Observation:
    observed_weeks: int
    completion_week: int | None = None
    competing_week: int | None = None

    def __post_init__(self):
        if self.observed_weeks < 0 or (self.completion_week is not None and self.competing_week is not None):
            raise ValueError("Invalid follow-up or conflicting terminal outcomes")
        for week in (self.completion_week, self.competing_week):
            if week is not None and not 1 <= week <= self.observed_weeks:
                raise ValueError("Outcome falls outside the observed follow-up")


def observe_volume(weekly: Mapping[date, int], origin: date, target: int, follow_up: int) -> Observation:
    """Read forward from origin. A missing week ends follow-up, including at week 1."""
    if type(origin) is not date or origin.weekday() != 0 or target < 1 or follow_up < 0:
        raise ValueError("Invalid origin, target or follow-up")
    completed = 0
    for index in range(follow_up):
        day = origin + timedelta(weeks=index)
        if day not in weekly:
            return Observation(index)
        value = weekly[day]
        if type(value) is not int or value < 0:
            raise ValueError(f"Invalid throughput for {day}")
        completed += value
        if completed >= target:
            return Observation(index + 1, completion_week=index + 1)
    return Observation(follow_up)


def score_deadline(outcome: Observation, deadline: int | None) -> str:
    """Score a one-sided deadline separately from the ability to issue one."""
    if deadline is None:
        return "no_finite_deadline"
    if deadline < 1:
        raise ValueError("Deadline must be at least one week")
    if outcome.completion_week is not None:
        return "hit" if outcome.completion_week <= deadline else "miss"
    if outcome.competing_week is not None or outcome.observed_weeks >= deadline:
        return "miss"
    return "unknown"
