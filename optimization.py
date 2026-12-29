import math
import pandas as pd

def optimal_half_spread(k, fee):

    if k < 0:
        raise ValueError("k must be greater than 0")

    if fee < 0:
        raise ValueError("fee must be greater than 0")

    fee = fee / 1000
    
    return (fee + 1 / k) * 1000


def expected_profit(
        half_spread,
        fee,
        A=0.40,
        k=70,
        duration=1800
):

    fill_probability = A * math.exp(-k * half_spread / 1000)

    net_revenue = half_spread - fee
    num_of_execution = 2 * duration * fill_probability
    total_profitability = net_revenue * num_of_execution

    return total_profitability

def theoretical_spread_search(
    half_spreads,
    fee,
    A=0.40,
    k=70,
    duration=1800
):

    results = []

    for half_spread in half_spreads:

        fill_probability = A * math.exp(-k * half_spread / 1000)
        num_of_execution = 2 * duration * fill_probability

        expected_pnl = expected_profit(half_spread, fee, A, k, duration)

        results.append({
            "half_spread": half_spread,
            "fill_proability": fill_probability,
            "expected_fill": num_of_execution,
            "expected_pnl": expected_pnl
        })

    df = (
        pd.DataFrame(results)
        .sort_values("expected_pnl", ascending=False)
        .reset_index(drop=True)
    )

    return df


def plot_profitability_curve(ax, comparison_df, fee, k):

    comparison_df = comparison_df.sort_values("half_spread")

    x = comparison_df["half_spread"]
    theoretical = comparison_df["expected_pnl"] / 1000
    simulated = comparison_df["mean_pnl"] / 1000
    lower = comparison_df["ci_lower"] / 1000
    upper = comparison_df["ci_upper"] / 1000

    ax.plot(
        x,
        theoretical,
        color="#58A6FF",
        linewidth=2,
        linestyle="--",
        label="Theoretical P&L"
    )

    ax.plot(
        x,
        simulated,
        color="#3FB950",
        linewidth=2,
        linestyle="solid",
        label="Simulated P&L"
    )

    ax.fill_between(
        x,
        lower,
        upper,
        color="#3FB950",
        alpha=0.15,
        label="95% Confidence Interval"
    )

    best = comparison_df.loc[comparison_df["mean_pnl"].idxmax()]
    best_spread = best["half_spread"]
    best_pnl = best["mean_pnl"] / 1000
    analytical_optimum = optimal_half_spread(k, fee)

    ax.axvline(
        x=analytical_optimum,
        linestyle="--",
        color="#FFD700",
        linewidth=1.5,
        label=f"Analytical Optimum: {analytical_optimum:.2f}"
    )

    ax.scatter(
        best_spread,
        best_pnl,
        color="white",
        edgecolors="#3FB950",
        s=100,
        zorder=5,
        label=f"Simulated Optimum: {best_spread:.0f}"
    )

    ax.annotate(
        f"Optimal Half-Spread: {best_spread:.0f} mills\n"
        f"Expected P&L: ${best_pnl:.3f}",
        xy=(best_spread, best_pnl),
        xytext=(60, -60),
        textcoords="offset points",
        arrowprops=dict(
            arrowstyle="->",
            color="white"
        ),
        fontsize=10,
        color="white"
    )

    ax.set_title("Theoretical vs. Simulated Market-Making Profitability")
    ax.set_xlabel("Half-Spread (Mills)")
    ax.set_ylabel("Expected Net P&L ($)")
    ax.legend(loc="upper right")
    ax.margins(y=0.15)
    ax.grid(alpha=0.2)

    
if __name__ == "__main__":

    results = theoretical_spread_search(
        half_spreads=range(1, 51),
        fee=1
    )

    print(results.head(10).to_string(index=False))