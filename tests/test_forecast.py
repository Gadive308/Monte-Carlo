"""Step 6 uses synthetic fixtures with known answers, not empirical project results."""

import json
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.evaluation import Observation, observe_volume, score_deadline
from src.forecast import MonteCarloForecast, PointForecast, forecast, past_weeks

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = date(2020, 7, 6)


def history(values):
    return {ORIGIN - timedelta(weeks=len(values) - i): n for i, n in enumerate(values)}


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))

    def predict(self, weeks, target=10, method="all"):
        return forecast({"DEMO": weeks}, "DEMO", ORIGIN, target, method, self.config)

    def test_constant_matches_hand_calculation_all_methods(self):
        for method in ["all", "w4", "w8", "w12", "w16"]:
            with self.subTest(method=method):
                result = self.predict(history([3] * 26), method=method)
                self.assertEqual(result.counts_by_week[3], 10_000)
                self.assertEqual(result.beyond_horizon, 0)
                self.assertEqual([result.quantile(p) for p in (.1, .5, .8, .9)], [4] * 4)
        self.assertEqual(self.predict(history([3] * 26), method="baseline"), PointForecast(4))

    def test_baseline_uses_all_weeks_and_only_returns_a_point(self):
        self.assertEqual(self.predict(history([0, 4] * 13), target=5, method="baseline"),
                         PointForecast(3))
        self.assertFalse(hasattr(PointForecast(3), "quantile"))
        self.assertEqual(self.predict(history([1] + [0] * 25), target=5, method="baseline"),
                         PointForecast(130))

    def test_all_zero_history(self):
        result = self.predict(history([0] * 26))
        self.assertTrue(result.zero_history)
        self.assertEqual((sum(result.counts_by_week), result.beyond_horizon), (0, 10_000))
        self.assertIsNone(result.quantile(.5))
        self.assertIsNone(self.predict(history([0] * 26), method="baseline").weeks)

    def test_known_seed_draws_include_zero_weeks_and_censored_paths(self):
        self.config["simulation"].update(iterations=10, horizon_weeks=1)
        # Fixed SHA-256 seed key, draws 0,3,2,3,0,1,1,1,0,3 from [0,0,0,2].
        result = self.predict(history([99] * 22 + [0, 0, 0, 2]), target=1, method="w4")
        self.assertEqual(result, MonteCarloForecast((3,), 7, zero_history=False))
        self.assertEqual(result.quantile(.30), 1)
        self.assertIsNone(result.quantile(.31))
        self.assertIsNone(result.quantile(.8))

    def test_reproducible_seed_and_ordered_quantiles(self):
        data = history([1, 0, 4, 0, 2, 2, 0] * 4)
        first = self.predict(data)
        self.assertEqual(first, self.predict(dict(reversed(data.items()))))
        q = [first.quantile(p) for p in self.config["simulation"]["quantiles"]]
        self.assertTrue(all(v is not None for v in q))
        self.assertEqual(q, sorted(q))
        self.assertGreater(len(set(q)), 1)

    def test_rolling_windows_have_exact_boundaries(self):
        self.config["simulation"].update(iterations=30)
        for n in self.config["methods"]["rolling_windows_weeks"]:
            with self.subTest(weeks=n):
                data = history([100] * (26 - n) + [2] * n)
                data[ORIGIN] = 100
                self.assertEqual(self.predict(data, method=f"w{n}").quantile(1), 5)
                last = ORIGIN - timedelta(weeks=n)
                data[last] = 100
                result = self.predict(data, method=f"w{n}")
                self.assertGreater(sum(result.counts_by_week[:4]), 0)

    def test_consecutive_history_and_warmup(self):
        data = history([90] * 3 + [1] * 26)
        del data[ORIGIN - timedelta(weeks=27)]
        self.assertEqual(past_weeks(data, ORIGIN, 26), [1] * 26)
        del data[ORIGIN - timedelta(weeks=26)]
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.predict(data, method="w4")

    def test_future_and_other_projects_cannot_change_forecast(self):
        self.config["simulation"].update(iterations=40)
        past = history([0, 2, 1] * 9)
        for method in ["all", "w4", "w8", "w12", "w16", "baseline"]:
            with self.subTest(method=method):
                before = self.predict(past, method=method)
                altered = dict(past)
                altered.update({ORIGIN: 0, ORIGIN + timedelta(weeks=1): 999_999})
                after = forecast({"DEMO": altered, "OTHER": history([50] * 30)},
                                 "DEMO", ORIGIN, 10, method, self.config)
                self.assertEqual(before, after)

    def test_nonzero_history_but_all_runs_exceed_cap(self):
        result = self.predict(history([1] * 26), target=105)
        self.assertFalse(result.zero_history)
        self.assertEqual(result.beyond_horizon, 10_000)
        self.assertIsNone(result.quantile(.1))
        self.assertEqual(self.predict(history([1] * 26), target=104).quantile(.9), 104)


class ObservationTests(unittest.TestCase):
    def test_gap_stops_followup_even_if_target_eventually_appears(self):
        later = {ORIGIN: 0, ORIGIN + timedelta(weeks=2): 100}
        observed = observe_volume(later, ORIGIN, 5, 26)
        self.assertEqual(observed, Observation(1))
        self.assertEqual(score_deadline(observed, 1), "miss")
        self.assertEqual(score_deadline(observed, 2), "unknown")

    def test_first_week_zero_followup_and_inclusive_deadline(self):
        self.assertEqual(observe_volume({}, ORIGIN, 5, 26), Observation(0))
        self.assertEqual(score_deadline(Observation(0), 1), "unknown")
        data = {ORIGIN: 3, ORIGIN + timedelta(weeks=1): 2}
        self.assertEqual(observe_volume(data, ORIGIN, 5, 1), Observation(1))
        outcome = observe_volume(data, ORIGIN, 5, 26)
        self.assertEqual(outcome, Observation(2, completion_week=2))
        self.assertEqual([score_deadline(outcome, q) for q in (1, 2, 7)], ["miss", "hit", "hit"])

    def test_competing_event_and_unissued_deadline(self):
        outcome = Observation(3, competing_week=3)
        self.assertEqual(score_deadline(outcome, 8), "miss")
        self.assertEqual(score_deadline(outcome, None), "no_finite_deadline")
        with self.assertRaises(ValueError):
            Observation(2, completion_week=3)
