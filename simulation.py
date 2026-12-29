from ledger import Ledger
from market import Market
from policy import FixedSpreadPolicy, InventorySkewPolicy
from execution import Execution, ExponentialExecution
from helper import display_performance

def run_simulation(
    starting_price=100000,
    duration=1800,
    seed=42,
    half_spread=20,
    inventory_limit=10,
    fee=1,
    execution_model="fixed",
    A=0.40,
    k=70,
    verbose=False,
    policy_model="fixed",
    skew_coefficient=0
):

    price = starting_price
    history = []
    
    ledger = Ledger(price, fee)
    market = Market(price, duration, seed)

    if policy_model == "fixed":
        policy = FixedSpreadPolicy(half_spread, inventory_limit)

    elif policy_model == "inventory_skew":
        policy = InventorySkewPolicy(half_spread, inventory_limit, skew_coefficient)

    else:
        raise ValueError("Unsupported Policy")
    
    if execution_model == "fixed":
        execution = Execution()
    elif execution_model == "exponential":
        execution = ExponentialExecution(A, k)
    else:
        raise ValueError("Unsupported Model")

    bid_fills = 0
    ask_fills = 0
    max_inventory = 0
    min_inventory = 0
    peak_equity = 0
    max_drawdown = 0
    total_spread_capture = 0
    total_inventory_pnl = 0

    # Generate market conditions

    mov_arr = market.generate_price_movements()
    bid_ran, ask_ran = market.generate_order_flow()

    for t in range(duration):

        old_price = price
        inventory_before = ledger.inventory
        step_spread_capture = 0

        if policy_model == "inventory_skew":
            reservation_price = policy.reservation_price(
                price, inventory_before
            )
        else:
            reservation_price = price

        # Generate quotes
        bid, ask = policy.generate_quotes(price, inventory_before)
        
        bid_filled = execution.check_fill(bid, price, bid_ran[t])
        ask_filled = execution.check_fill(ask, price, ask_ran[t])

        # Check bid execution
        if bid_filled:
            ledger.execute_trade(1, bid)
            bid_fills += 1
            step_spread_capture = step_spread_capture + price - bid

        # Check ask execution
        if ask_filled:
            ledger.execute_trade(-1, ask)
            ask_fills += 1
            step_spread_capture = step_spread_capture + ask - price

        # Update midpoint
        price += mov_arr[t]
        ledger.update_mid_price(price)

        step_inventory_pnl = ledger.inventory * (price - old_price)

        total_spread_capture += step_spread_capture
        total_inventory_pnl += step_inventory_pnl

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
            "inventory_before": inventory_before,
            "reservation_price": reservation_price,
        })

    pre_liquidation_inventory = ledger.inventory
    pre_liquidation_equity = ledger.calculate_equity()

    # Liquidate remaining inventory
    q = ledger.inventory

    if q > 0:
        ledger.execute_trade(-q, price - 10)
    elif q < 0:
        ledger.execute_trade(-q, price + 10)

    equity = ledger.calculate_equity()
    drawdown = peak_equity - equity
    max_drawdown = max(max_drawdown, drawdown)

    history.append({
        "time": duration + 1,
        "mid_price": price,
        "bid": None,
        "ask": None,
        "bid_filled": False,
        "ask_filled": False,
        "new_mid_price": price,
        "inventory": ledger.inventory,
        "cash": ledger.cash,
        "equity": equity,
        "total_fees": ledger.total_fees,
        "drawdown": drawdown,
        "max_drawdown": max_drawdown,
        "inventory_before": pre_liquidation_inventory,
        "reservation_price": None,
        "step_spread_capture": 0,
        "step_inventory_pnl": 0,
        "total_spread_capture": total_spread_capture,
        "total_inventory_pnl": total_inventory_pnl,
    })

    # Display performance
    if verbose:
        display_performance(
            ledger,
            market,
            policy,
            bid_fills,
            ask_fills,
            max_inventory,
            min_inventory,
            pre_liquidation_inventory,
            pre_liquidation_equity,
            max_drawdown,
            total_spread_capture,
            total_inventory_pnl
        )

    return history

if __name__ == "__main__":

    configurations = [
        ("fixed", 0),
        ("inventory_skew", 0),
        ("inventory_skew", 1)
    ]

    for policy_model, skew in configurations:

        print(f"\nPOLICY: {policy_model.upper()} | SKEW: {skew}")

        history = run_simulation(
            seed=42,
            half_spread=15,
            inventory_limit=10,
            fee=1,
            execution_model="exponential",
            policy_model=policy_model,
            skew_coefficient=skew,
            verbose=True
        )