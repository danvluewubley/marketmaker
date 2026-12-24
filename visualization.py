import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import tkinter as tk
from matplotlib.ticker import MaxNLocator, FuncFormatter

plt.rcParams.update({
    # Background
    "figure.facecolor": "#0D1117",
    "axes.facecolor": "#161B22",

    # Typography
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "text.color": "#E6EDF3",
    "axes.labelcolor": "#AAB4C0",
    "axes.titlecolor": "#F0F6FC",
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlepad": 12,

    # Axes
    "axes.edgecolor": "#30363D",
    "axes.spines.top": False,
    "axes.spines.right": False,

    # Ticks
    "xtick.color": "#8B949E",
    "ytick.color": "#8B949E",
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,

    # Grid
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#30363D",
    "grid.alpha": 0.7,
    "grid.linewidth": 0.6,

    # Legend
    "legend.facecolor": "#161B22",
    "legend.edgecolor": "#30363D",
    "legend.fontsize": 8,
    "legend.framealpha": 0.9,

    # Figure
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "figure.constrained_layout.use": True
})

strategies = {
    10: {"name": "Aggressive", "color": "#58A6FF"},
    20: {"name": "Balanced", "color": "#3FB950"},
    30: {"name": "Passive", "color": "#F0A64B"}
}

def get_figure_size():

    root = tk.Tk()
    root.withdraw()

    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    root.destroy()

    dpi = plt.rcParams["figure.dpi"]

    return (
        screen_width * 0.88 / dpi,
        screen_height * 0.78 / dpi
    )

def load_results():

    simulation = pd.read_csv("results/simulation_results.csv")
    strategy = pd.read_csv("results/strategy_summary.csv")
    paired_comparison = pd.read_csv("results/paired_comparisons.csv")
    break_even = pd.read_csv("results/break_even_fees.csv")

    return simulation, strategy, paired_comparison, break_even

def plot_pnl_distribution(ax, records, fee):

    filtered = records[records["fee"] == fee]

    bins = np.histogram_bin_edges(filtered["net_pnl"] / 1000, bins = 40)

    for half_spread, info in strategies.items():

        pnl = filtered[filtered["half_spread"] == half_spread]["net_pnl"] / 1000
        mean_pnl = pnl.mean()

        ax.hist(
            pnl,
            bins=bins,
            alpha=0.4,
            color=info["color"],
            label=info["name"],
            density=True
        )

        ax.axvline(
            x=mean_pnl,
            color=info["color"],
            linestyle="--",
            linewidth=2
        )

    ax.axvline(
        color="#C9D1D9",
        linewidth=1.3,
        alpha=0.8
    )
    ax.set_title(f"P&L Distribution | Fee: ${fee / 1000:.3f}")
    ax.set_xlabel("Net P&L ($)")
    ax.set_ylabel("Probability Density")
    ax.legend()
    ax.grid(alpha=0.2)

def plot_fee_sensitivity(ax, summary, break_even):

    for half_spread, info in strategies.items():

        filtered = summary[summary["half_spread"] == half_spread].sort_values("fee")

        x = filtered["fee"] / 1000
        y = filtered["mean_pnl"] / 1000

        ax.plot(
            x,
            y,
            color=info["color"],
            label=info["name"],
            marker="o",
            linewidth=2
        )

    filtered = break_even[
        (break_even["strategy_a"] == 20) &
        (break_even["strategy_b"] == 10)
    ]

    crossover = filtered["break_even_fee_dollars"].iloc[0]

    ax.axvline(
        x=crossover,
        color="#C9D1D9",
        linestyle="--",
        label=f"Break-even: ${crossover:.6f}"
    )

    ax.set_title("Transaction Fee Sensitivity")
    ax.set_xlabel("Transaction Fee per Share ($)")
    ax.set_ylabel("Mean Net P&L ($)")
    ax.legend()
    ax.grid(alpha=0.2)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: f"${x:.4f}")
    )

def plot_risk_return(ax, summary, fee):

    filtered = summary[summary["fee"] == fee]

    for half_spread, info in strategies.items():

        data = filtered[filtered["half_spread"] == half_spread]

        x = data["std_pnl"].iloc[0] / 1000
        y = data["mean_pnl"].iloc[0] / 1000

        ax.scatter(
            x,
            y,
            color=info["color"],
            label = info["name"],
            s=120,
            edgecolors="#E6EDF3",
            zorder=3
        )

        ax.annotate(
            info["name"],
            (x,y),
            xytext=(8,8),
            textcoords="offset points"
        )

    ax.set_title(f"Risk-Return Analysis | Fee: ${fee / 1000:.3f}")
    ax.set_xlabel("Standard Deviation of P&L ($)")
    ax.set_ylabel("Mean Net P&L ($)")
    ax.grid(alpha=0.2)
    ax.margins(x=0.35, y=0.2)


def plot_confidence_intervals(ax, summary, fee):

    filtered = summary[summary["fee"] == fee]

    for half_spread, info in strategies.items():

        data = filtered[filtered["half_spread"] == half_spread]

        mean_pnl = data["mean_pnl"].iloc[0] / 1000
        margin_of_error = data["margin_of_error"].iloc[0] / 1000

        ax.errorbar(
            x=info["name"],
            y=mean_pnl,
            yerr=margin_of_error,
            fmt="o",
            color=info["color"],
            capsize=6,
            markersize=8,
            elinewidth=2,
            capthick=2
        )

        ax.annotate(
            f"${mean_pnl:.3f}",
            (info["name"], mean_pnl + margin_of_error),
            xytext=(0,8),
            textcoords="offset points",
            ha="center"
        )

    ax.set_title(f"95% Confidence Intervals | Fee: ${fee / 1000:.3f}")
    ax.set_ylabel("Mean Net P&L ($)")
    ax.grid(axis="y", alpha=0.2)
    ax.margins(x=0.25, y=0.25)

def plot_drawdown_distribution(ax, records, fee):

    filtered = records[records["fee"] == fee]

    data = []
    labels = []

    for half_spread, info in strategies.items():

        temp = filtered[filtered["half_spread"] == half_spread]

        max_drawdown = temp["max_drawdown"] / 1000

        data.append(max_drawdown)
        labels.append(info["name"])

    box = ax.boxplot(
        data,
        tick_labels=labels,
        patch_artist=True,
        showmeans=True,
        showfliers=True,
        widths=0.5,

        medianprops=dict(
            color="white",
            linewidth=1.5
        ),

        meanprops=dict(
            marker="D",
            markerfacecolor="white",
            markeredgecolor="white",
            markersize=4
        ),

        whiskerprops=dict(
            color="#8B949E"
        ),

        capprops=dict(
            color="#8B949E"
        ),

        flierprops=dict(
            marker="o",
            markeredgecolor="#8B949E",
            markersize=3,
            alpha=0.5
        )
    )

    for patch, info in zip(box["boxes"], strategies.values()):

        patch.set_facecolor(info["color"])
        patch.set_edgecolor(info["color"])
        patch.set_alpha(0.6)

    ax.set_title(f"Drawdown Distribution | Fee: ${fee / 1000:.3f}")
    ax.set_ylabel("Maximum Drawdown ($)")


def plot_paired_differences(
        ax, records, fee,
        strategy_a=20,
        strategy_b=10
):

    name_a = strategies[strategy_a]["name"]
    name_b = strategies[strategy_b]["name"]

    filtered = records[records["fee"] == fee]

    pivoted = filtered.pivot(index="seed", columns="half_spread", values="net_pnl")

    differences = (pivoted[strategy_a] - pivoted[strategy_b]) / 1000
    differences = differences.dropna()

    mean_difference = differences.mean()
    win_rate = (differences > 0).mean()
    sample_size = differences.count()

    positive = differences[differences > 0]
    negative = differences[differences < 0]

    limit = differences.abs().max()
    bins = np.linspace(-limit, limit, 41)

    ax.hist(
        negative,
        bins=bins,
        color="#F85149",
        alpha=0.75,
        label=f"{name_b} Wins"
    )

    ax.hist(
        positive,
        bins=bins,
        color="#3FB950",
        alpha=0.75,
        label=f"{name_a} Wins"
    )

    ax.axvline(
        0,
        color="#C9D1D9",
        linestyle="solid",
        linewidth=1.5
    )

    ax.axvline(
        mean_difference,
        color="#FFD700",
        linestyle="--",
        linewidth=2,
        label=f"Mean: ${mean_difference:.3f}"
    )

    ax.text(
        0.03,
        0.95,
        f"Win Rate: {win_rate:.1%}\nn = {sample_size:,}",
        transform=ax.transAxes,
        verticalalignment="top",
        fontsize=9,
        color="#E6EDF3"
    )

    ax.set_title(f"Paired P&L Differences | Fee: ${fee / 1000:.3f}")
    ax.set_xlabel(f"{name_a} - {name_b} ($)")
    ax.set_ylabel("Number of Simulations")
    ax.legend(loc="upper right")
    ax.grid(visible=True, axis="y", alpha=0.3)


def add_performance_header(fig, summary, comparisons, fee):

    filtered = summary[summary["fee"] == fee]

    best = filtered.loc[filtered["mean_pnl"].idxmax()]

    half_spread = best["half_spread"]
    mean_pnl = best["mean_pnl"]
    risk_adjusted = best["risk_adjusted"]
    avg_drawdown = best["avg_drawdown"]

    comparisons_filtered = comparisons[
        (comparisons["strategy_a"] == 20) &
        (comparisons["strategy_b"] == 10) &
        (comparisons["fee"] == fee)
        ]

    win_rate = comparisons_filtered["win_rate"].iloc[0]

    metrics = [
        ("BEST STRATEGY", strategies[half_spread]["name"]),
        ("EXPECTED P&L", f"${mean_pnl / 1000:.3f}"),
        ("RISK-ADJUSTED P&L", f"{risk_adjusted:.3f}"),
        ("BALANCED WIN RATE VS. AGGRESSIVE", f"{win_rate:.1%}"),
        ("AVG MAX DRAWDOWN", f"${avg_drawdown / 1000:.3f}")
    ]

    for i, (label, value) in enumerate(metrics):
        x = (i + 0.5) / len(metrics)

        fig.text(
            x, 0.935,
            label,
            ha="center",
            va="center",
            fontsize=8,
            color="#8B949E"
        )

        fig.text(
            x, 0.905,
            value,
            ha="center",
            va="center",
            fontsize=14,
            fontweight="bold",
            color="#E6EDF3"
        )


def create_dashboard(fee=1):

    records, summary, comparisons, break_even = load_results()

    fig, axes = plt.subplots(
        2, 3,
        figsize=get_figure_size(),
        layout="constrained"
    )

    fig.get_layout_engine().set(
        rect=(0, 0, 1, 0.86)
    )

    fig.text(
        0.5, 0.975,
        "MARKET MAKING  /  STRATEGY RESEARCH",
        ha="center",
        va="center",
        fontsize=15,
        fontweight="bold",
        color="#F0F6FC"
    )

    add_performance_header(fig, summary, comparisons, fee)

    plot_pnl_distribution(axes[0, 0], records, fee)
    plot_fee_sensitivity(axes[0, 1], summary, break_even)
    plot_risk_return(axes[0, 2], summary, fee)
    plot_confidence_intervals(axes[1, 0], summary, fee)
    plot_drawdown_distribution(axes[1, 1], records, fee)
    plot_paired_differences(axes[1, 2], records, fee)

    plt.show()

    fig.savefig(
        "results/dashboard.png",
        dpi=300,
        bbox_inches="tight",
        facecolor=fig.get_facecolor()
    )

if __name__ == "__main__":
    create_dashboard()