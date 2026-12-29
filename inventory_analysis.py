import pandas as pd
import matplotlib.pyplot as plt

from policy import FixedSpreadPolicy, InventorySkewPolicy
from execution import ExponentialExecution

def calculate_inventory_drift(
    policy,
    execution,
    mid_price=100000
):

    results = []

    limit = policy.inventory_limit

    for inventory in range(-limit, limit + 1):

        bid, ask = policy.generate_quotes(mid_price, inventory)

        bid_probability = execution.fill_probability(bid, mid_price)
        ask_probability = execution.fill_probability(ask, mid_price)

        expected_drift = bid_probability - ask_probability
        expected_fills = bid_probability + ask_probability

        results.append({
            "inventory": inventory,
            "bid": bid,
            "ask": ask,
            "bid_probability": bid_probability,
            "ask_probability": ask_probability,
            "expected_drift": expected_drift,
            "expected_fills": expected_fills
        })

    return pd.DataFrame(results)

def plot_inventory_drift(
    ax,
    skew_coefficients,
    half_spread=15,
    inventory_limit=10,
    A=0.40,
    k=70
):

    execution = ExponentialExecution(A, k)

    for coefficient in skew_coefficients:

        policy = InventorySkewPolicy(
            half_spread=half_spread,
            inventory_limit=inventory_limit,
            skew_coefficient=coefficient
        )

        result = calculate_inventory_drift(policy, execution)

        inventory = result["inventory"]
        expected_drift = result["expected_drift"]

        ax.plot(
            inventory,
            expected_drift,
            marker="o",
            markersize=4,
            linewidth=2,
            label=f"α = {coefficient}"
        )

    ax.axhline(
        y=0,
        color="gray",
        linestyle="--",
        linewidth=1,
        alpha=0.7
    )

    ax.axvline(
        x=0,
        color="gray",
        linestyle="--",
        linewidth=1,
        alpha=0.7
    )

    ax.set_title("Expected Inventory Drift by Skew Coefficient")
    ax.set_xlabel("Current Inventory (Shares)")
    ax.set_ylabel("Expected Inventory Change (Shares/Second)")
    ax.legend(title="Inventory Skew")
    ax.grid(alpha=0.2)


if __name__ == "__main__":

    fig, ax = plt.subplots(
        figsize=(12, 6),
        layout="constrained"
    )

    plot_inventory_drift(
        ax,
        skew_coefficients=[0, 0.25, 0.5, 1, 1.4]
    )

    plt.show()