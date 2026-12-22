import unittest
from unittest.mock import patch

import numpy as np

import simulation
from execution import Execution
from market import Market
from policy import FixedSpreadPolicy


class MarketTests(unittest.TestCase):
    def test_same_seed_reproduces_prices_and_orders(self):
        a = Market(100000, 1800, 42)
        b = Market(100000, 1800, 42)
        np.testing.assert_array_equal(a.generate_price_movements(), b.generate_price_movements())
        np.testing.assert_array_equal(a.generate_order_flow(), b.generate_order_flow())

    def test_valid_market_inputs(self):
        market = Market(100000, 1800, 42)
        moves = market.generate_price_movements()
        self.assertEqual(len(moves), 1800)
        self.assertTrue(np.isin(moves, [-10, 0, 10]).all())
        bids, asks = market.generate_order_flow()
        for draws in (bids, asks):
            self.assertEqual(len(draws), 1800)
            self.assertTrue(((draws >= 0) & (draws < 1)).all())
        self.assertFalse(np.array_equal(bids, asks))

    def test_quotes_and_limits(self):
        policy = FixedSpreadPolicy(20, 10)
        for q in (-5, 0, 5):
            self.assertEqual(policy.generate_quotes(100000, q), (99980, 100020))
        self.assertEqual(policy.generate_quotes(100000, 10), (None, 100020))
        self.assertEqual(policy.generate_quotes(100000, -10), (99980, None))

    def test_fill_thresholds(self):
        engine = Execution()
        self.assertFalse(engine.check_fill(None, 100000, 0))
        for distance, probability in [(10, .20), (20, .10), (30, .04), (40, .04)]:
            for quote in (100000 - distance, 100000 + distance):
                with self.subTest(quote=quote):
                    self.assertTrue(engine.check_fill(quote, 100000, probability - .0001))
                    self.assertFalse(engine.check_fill(quote, 100000, probability))


class SimulationTests(unittest.TestCase):
    def replay(self, buys=0, sells=0, moves=()):
        # Force fills on the first few seconds. Keep the rest of the session quiet.
        def draws(count):
            values = np.ones(1800) * .99
            values[:count] = 0
            return values

        changes = np.zeros(1800, dtype=int)
        changes[:len(moves)] = moves
        # Capture the real simulation's results before the reporting function prints.
        with patch.object(Market, "generate_price_movements", return_value=changes), \
             patch.object(Market, "generate_order_flow", return_value=(draws(buys), draws(sells))), \
             patch.object(simulation, "display_performance") as report:
            simulation.run_simulation()
        report.assert_called_once()
        return report.call_args.args

    def test_no_fills(self):
        ledger = self.replay(moves=[10, -10, 10])[0]
        self.assertEqual((ledger.cash, ledger.inventory, ledger.total_fees), (0, 0, 0))

    def test_both_sides_fill(self):
        ledger = self.replay(buys=1, sells=1)[0]
        self.assertEqual((ledger.inventory, ledger.total_fees, ledger.cash), (0, 2, 38))

    def test_fill_before_price_change(self):
        result = self.replay(buys=1, moves=[-10])
        self.assertEqual(result[8], 9)  # 20 spread - 1 fee - 10 price move

    def test_long_liquidation(self):
        result = self.replay(buys=3)
        ledger = result[0]
        self.assertEqual(result[7], 3)
        self.assertEqual(ledger.inventory, 0)
        self.assertEqual(ledger.cash, 24)  # 3 shares x (20 - 10 - 2 fees)

    def test_short_liquidation(self):
        result = self.replay(sells=3)
        ledger = result[0]
        self.assertEqual(result[7], -3)
        self.assertEqual(ledger.inventory, 0, "Buy back the short using -q, not q.")
        self.assertEqual(ledger.cash, 24)

    def test_inventory_caps_during_one_sided_flow(self):
        long_run = self.replay(buys=1800)
        short_run = self.replay(sells=1800)
        # Report fields: bid fills, ask fills, maximum, minimum, pre-close shares.
        self.assertEqual(long_run[3:8], (10, 0, 10, 0, 10))
        self.assertEqual(short_run[3:8], (0, 10, 0, -10, -10))

    def test_drawdown_survives_recovery(self):
        result = self.replay(buys=1, moves=[0, -10, -10, 10, 10])
        self.assertEqual(result[9], 20)  # Peak-to-trough exceeds the 11-mill exit cost.

    def test_default_seed_42(self):
        with patch.object(simulation, "display_performance") as report:
            simulation.run_simulation()
        ledger, _, _, bids, asks, high, low, q, equity, drawdown = report.call_args.args
        self.assertEqual((bids, asks, high, low, q), (172, 169, 10, -4, 3))
        self.assertEqual((equity, drawdown), (8409, 667))
        self.assertEqual((ledger.inventory, ledger.cash, ledger.total_fees), (0, 8376, 344))


if __name__ == "__main__":
    unittest.main(verbosity=2)
