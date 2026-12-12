"""The analysis's arithmetic, pinned. No network, no fixtures beyond hand-built bars."""

import unittest

from autopsy import lifespan


def bar(ts, volume, close=1.0):
    return lifespan.Bar(ts=ts, close=close, volume_usd=volume)


H = 3600


def life(born, bars, observed, reserve=0.0):
    return lifespan.life_of("addr", "name", "dex", born, bars, reserve, observed)


class TrailingDeath(unittest.TestCase):
    def test_a_pool_that_traded_a_thousand_in_a_day_is_alive(self):
        born = 0
        bars = [bar(born, 400), bar(born + 5 * H, 400), bar(born + 23 * H, 400)]
        l = life(born, bars, observed=30 * H)
        self.assertTrue(l.alive_now)
        self.assertFalse(l.dead)

    def test_a_pool_below_the_line_is_dead_and_dates_its_death(self):
        born = 0
        bars = [bar(born, 5_000), bar(born + H, 2_000), bar(born + 40 * H, 10)]
        l = life(born, bars, observed=200 * H)
        self.assertTrue(l.dead)
        self.assertAlmostEqual(l.event_hours, 1.0)  # trailing 24h still ≥1000 at hour 1, not at 40

    def test_dust_never_keeps_a_pool_alive(self):
        born = 0
        bars = [bar(born + i * H, 5) for i in range(0, 200)]
        l = life(born, bars, observed=200 * H)
        self.assertTrue(l.dead)
        self.assertEqual(l.event_hours, 0.0)

    def test_no_bars_is_dead_with_zero_lifetime(self):
        l = life(0, [], observed=100 * H)
        self.assertTrue(l.dead)
        self.assertEqual(l.event_hours, 0.0)


class VolumeWindows(unittest.TestCase):
    def test_windows_are_anchored_at_birth(self):
        born = 1_000_000
        bars = [bar(born + 30, 100), bar(born + 3 * H, 200), bar(born + 2 * 24 * H, 400)]
        l = life(born, bars, observed=born + 10 * 24 * H)
        self.assertAlmostEqual(l.volume_first_hour_usd, 100)
        self.assertAlmostEqual(l.volume_first_day_usd, 300)
        self.assertAlmostEqual(l.volume_first_week_usd, 700)
        self.assertAlmostEqual(l.volume_share(24), 300 / 700)

    def test_silent_open_earns_a_zero_share(self):
        born = 0
        bars = [bar(8 * 24 * H, 500)]
        l = life(born, bars, observed=20 * 24 * H)
        self.assertEqual(l.volume_share(1), 0.0)
        self.assertEqual(l.volume_share(24), 0.0)
        self.assertEqual(l.volume_share(168), 0.0)

    def test_no_volume_gives_no_share(self):
        l = life(0, [bar(H, 0)], observed=10 * H)
        self.assertIsNone(l.volume_share(24))


class KaplanMeier(unittest.TestCase):
    def test_hand_worked_curve_with_censoring(self):
        # Three pools: die at 10h, die at 20h, censored at 15h.
        born = 1_000_000
        dying_10 = life(born, [bar(born, 5_000), bar(born + 10 * H, 0)], observed=born + 40 * H)
        dying_20 = life(born, [bar(born, 5_000), bar(born + 20 * H, 0)], observed=born + 60 * H)
        censored = life(born, [bar(born, 5_000), bar(born + 15 * H, 0)], observed=born + 16 * H)
        curve = lifespan.kaplan_meier([dying_10, dying_20, censored], [10, 20, 30])
        # At t=10: 1 death of 3 at risk → S = 2/3. At t=20: 1 death of 1 at risk → S = 0.
        self.assertAlmostEqual(curve[0]["survival"], 2 / 3, places=4)
        self.assertAlmostEqual(curve[1]["survival"], 0.0, places=4)
        self.assertAlmostEqual(curve[2]["survival"], 0.0, places=4)

    def test_all_censored_never_drops(self):
        born = 0
        pools = [life(born, [bar(born, 5_000)], observed=born + 10 * H) for _ in range(4)]
        curve = lifespan.kaplan_meier(pools, [1, 5, 10])
        self.assertTrue(all(point["survival"] == 1.0 for point in curve))

    def test_empty(self):
        self.assertEqual(lifespan.kaplan_meier([], [1]), [{"hours": 1, "survival": 1.0}])


class Summarize(unittest.TestCase):
    def test_shares_and_medians(self):
        born = 1_000_000
        a = life(born, [bar(born, 5_000)], observed=born + 20 * H)      # alive, day-1 share 1.0
        b = life(born, [bar(born, 900), bar(born + 48 * H, 100)], observed=born + 400 * H)  # dead
        s = lifespan.summarize([a, b])
        self.assertEqual(s["pools"], 2)
        self.assertEqual(s["dead"], 1)
        self.assertEqual(s["alive"], 1)
        self.assertAlmostEqual(s["dead_share"], 0.5)
        self.assertAlmostEqual(s["volume_share_first_day_weighted"], 5900 / 6000, places=3)


class Parsing(unittest.TestCase):
    def test_zero_close_dropped_and_sorted(self):
        rows = [[300, 1, 1, 1, 2.0, 5], [100, 1, 1, 1, 1.0, 5], [200, 1, 1, 1, 0, 5]]
        self.assertEqual([b.ts for b in lifespan.parse_bars(rows)], [100, 300])


if __name__ == "__main__":
    unittest.main()
