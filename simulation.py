from ledger import Ledger
from market import Market
from policy import FixedSpreadPolicy
from execution import Execution
from helper import display_performance

def run_simulation(
    starting_price=100000,
    duration=1800,
    seed=42,
    half_spread=20,
    inventory_limit=10,
    fee=1
):

    price = starting_price
    history = []
    
    ledger = Ledger(price, fee)
    market = Market(price, duration, seed)
    policy = FixedSpreadPolicy(half_spread, inventory_limit)
    execution = Execution()

    bid_fills = 0
    ask_fills = 0
    max_inventory = 0
    min_inventory = 0
    peak_equity = 0
    max_drawdown = 0

    # Generate market conditions

    mov_arr = market.generate_price_movements()
    bid_ran, ask_ran = market.generate_order_flow()

    for t in range(1800):
        
        old_price = price

        # Generate quotes
        bid, ask = policy.generate_quotes(price, ledger.inventory)
        
        bid_filled = execution.check_fill(bid, price, bid_ran[t])
        ask_filled = execution.check_fill(ask, price, ask_ran[t])

        # Check bid execution
        if bid_filled:
            ledger.execute_trade(1, bid)
            bid_fills += 1

        # Check ask execution
        if ask_filled:
            ledger.execute_trade(-1, ask)
            ask_fills += 1

        # Update midpoint
        price += mov_arr[t]
        ledger.update_mid_price(price)

        # Calculate equity
        equity = ledger.calculate_equity()

        # Record results
        max_inventory = max(max_inventory, ledger.inventory)
        min_inventory = min(min_inventory, ledger.inventory)

        peak_equity = max(peak_equity, equity)
        drawdown = peak_equity - equity
        max_drawdown = max(max_drawdown, drawdown)

        history.append({
            "time": t + 1,
            "mid_price": old_price,
            "bid": bid,
            "ask": ask,
            "bid_filled": bid_filled,
            "ask_filled": ask_filled,
            "new_mid_price": price,
            "inventory": ledger.inventory,
            "cash": ledger.cash,
            "equity": equity,
            "total_fees": ledger.total_fees,
            "drawdown": drawdown,
            "max_drawdown": max_drawdown,
        })

    pre_liquidation_inventory = ledger.inventory
    pre_liquidation_equity = ledger.calculate_equity()

    # Liquidate remaining inventory
    q = ledger.inventory

    if q > 0:
        ledger.execute_trade(-q, price - 10)
    elif q < 0:
        ledger.execute_trade(-q, price + 10)

    max_drawdown = max(max_drawdown, peak_equity - ledger.calculate_equity())

    history.append({
                "time": 1801,
                "mid_price": old_price,
                "bid": bid,
                "ask": ask,
                "bid_filled": bid_filled,
                "ask_filled": ask_filled,
                "new_mid_price": price,
                "inventory": ledger.inventory,
                "cash": ledger.cash,
                "equity": equity,
                "total_fees": ledger.total_fees,
                "drawdown": drawdown,
                "max_drawdown": max_drawdown,
            })

    # Display performance
    # display_performance(
    #     ledger,
    #     market,
    #     policy,
    #     bid_fills,
    #     ask_fills,
    #     max_inventory,
    #     min_inventory,
    #     pre_liquidation_inventory,
    #     pre_liquidation_equity,
    #     max_drawdown
    # )

    return history



if __name__ == "__main__":
    run_simulation()