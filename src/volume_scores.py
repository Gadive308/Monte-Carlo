"""Volume scoring on paired origins; no probabilistic scores for point forecasts."""
from math import isfinite
from statistics import fmean, pstdev

from .evaluation import score_deadline


def pinball(actual, deadline, probability):
    if not 0 < probability < 1:
        raise ValueError('Probability must be inside (0,1)')
    if actual is None or deadline is None:
        return None
    if not all(isfinite(x) and x >= 1 for x in (actual, deadline)):
        raise ValueError('Expected positive finite weeks or None')
    error = actual - deadline
    return max(probability * error, (probability - 1) * error)


def paired_mae(rows):
    """Pairs (actual, forecast A, forecast B) on identical repo/origin/B."""
    matched = [(abs(y-a),abs(y-b)) for y,a,b in rows if None not in (y,a,b)]
    if not matched:
        return 0,None,None
    return len(matched),fmean(a for a,_ in matched),fmean(b for _,b in matched)


def calibration(rows, probability):
    """Rows are (Observation, quantile week or None) for a single method/stratum."""
    if not 0 < probability < 1:
        raise ValueError('Invalid nominal coverage')
    counts = dict(hit=0,miss=0,unknown=0,no_finite_deadline=0)
    for observation,deadline in rows:
        counts[score_deadline(observation,deadline)] += 1
    h,m,u = (counts[k] for k in ('hit','miss','unknown'))
    counts.update(nominal=probability,known_coverage=h/(h+m) if h+m else None,
                  lower=h/(h+m+u) if h+m+u else None,upper=(h+u)/(h+m+u) if h+m+u else None)
    return counts


def historical_cv(weekly, origin):
    from datetime import timedelta
    values = [weekly.get(origin-timedelta(weeks=k)) for k in range(1,9)]
    if None in values or not sum(values):
        return None
    return pstdev(values)/fmean(values)
