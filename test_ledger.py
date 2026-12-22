from ledger import Ledger


def test_spread_capture():

    ledger = Ledger(100000, 1)

    ledger.execute_trade(1, 99980)
    ledger.execute_trade(-1, 100020)

    assert ledger.inventory == 0
    assert ledger.cash == 38
    assert ledger.total_fees == 2
    assert ledger.calculate_equity() == 38

def test_market_falls():

    ledger = Ledger(100000, 1)

    ledger.execute_trade(1, 99980)
    ledger.update_mid_price(99930)
    ledger.execute_trade(-1, 99950)

    assert ledger.inventory == 0
    assert ledger.cash == -32
    assert ledger.total_fees == 2
    assert ledger.calculate_equity() == -32

def test_accumulating_inventory():

    ledger = Ledger(100000, 1)

    ledger.execute_trade(1, 99980)
    ledger.update_mid_price(99930)
    ledger.execute_trade(1, 99910)
    ledger.update_mid_price(99860)

    assert ledger.inventory == 2
    assert ledger.cash == -199892
    assert ledger.total_fees == 2
    assert ledger.calculate_equity() == -172
    