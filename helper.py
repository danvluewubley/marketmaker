def format_money(amount):
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount) / 1000:,.3f}"

def display_performance(
    ledger,
    market,
    policy,
    bid_fills,
    ask_fills,
    max_inventory,
    min_inventory,
    pre_liquidation_inventory,
    pre_liquidation_equity,
    max_drawdown
):

    total_fills = bid_fills + ask_fills
    final_pnl = ledger.calculate_equity()

    spread_capture = total_fills * policy.half_spread

    liquidation_cost = abs(pre_liquidation_inventory) * 10

    inventory_pnl = (
        final_pnl
        - spread_capture
        + ledger.total_fees
        + liquidation_cost
    )

    fills_per_minute = total_fills / (market.duration / 60)

    print("=" * 50)
    print("          MARKET MAKING PERFORMANCE")
    print("=" * 50)

    print("\nMARKET INFORMATION")
    print(f"Duration:                  {market.duration} seconds")
    print(f"Seed:                      {market.seed}")
    print(f"Starting Midpoint:         {format_money(market.start_price)}")
    print(f"Ending Midpoint:           {format_money(ledger.mid_price)}")
    print(f"Quoted Spread:             {format_money(policy.half_spread * 2)}")

    print("\nEXECUTION STATISTICS")
    print(f"Bid Fills:                 {bid_fills}")
    print(f"Ask Fills:                 {ask_fills}")
    print(f"Total Passive Fills:       {total_fills}")
    print(f"Fills Per Minute:          {fills_per_minute:.2f}")

    print("\nINVENTORY & RISK")
    print(f"Maximum Inventory:         {max_inventory}")
    print(f"Minimum Inventory:         {min_inventory}")
    print(f"Pre-Liquidation Inventory: {pre_liquidation_inventory}")
    print(f"Final Inventory:           {ledger.inventory}")
    print(f"Maximum Drawdown:          {format_money(max_drawdown)}")

    print("\nP&L ATTRIBUTION")
    print(f"Spread Capture:            {format_money(spread_capture)}")
    print(f"Inventory P&L:             {format_money(inventory_pnl)}")
    print(f"Transaction Costs:         {format_money(-ledger.total_fees)}")
    print(f"Liquidation Cost:          {format_money(-liquidation_cost)}")

    print("\nFINAL PERFORMANCE")
    print(f"Pre-Liquidation Equity:    {format_money(pre_liquidation_equity)}")
    print(f"Final Net P&L:             {format_money(final_pnl)}")

    print("=" * 50)