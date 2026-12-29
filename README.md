# Market Maker

A Python simulator for studying how bid–ask spreads, execution costs, and inventory affect a market maker’s profit and risk.

**How much profit would a market maker give up to hold less inventory?** In a sweep of seven quoting policies, increasing inventory skew from 0.50 to 1.40 reduced average maximum drawdown by **51.7%** while giving up **1.1%** of mean net P&L. Both policies earned more than the zero-skew baseline in this synthetic market.

[Run a session](#quick-start) · [Compare policies](#inventory-skew-experiment) · [Reproduce the study](#reproduce-the-skew-sweep) · [Results folder](results/)

## Quick start

From a terminal with Python and Git installed, clone the repository and install the dependencies in a virtual environment.

```bash
git clone https://github.com/danvluewubley/marketmaker.git
cd marketmaker
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS and Linux. Then run the following from the repository root.

```bash
python -m pip install numpy pandas scipy matplotlib seaborn
python -c "from simulation import run_simulation; run_simulation(half_spread=15, execution_model='exponential', policy_model='inventory_skew', skew_coefficient=1, seed=42, verbose=True)"
```

The seed 42 reference run produced **526 passive fills**, **$7.459 net P&L**, and **$0.518 maximum drawdown**. This example runs without saved CSVs, market data, or API keys. Prices and fees are stored in mills, where 1,000 mills = $1.

## How the simulator works

Each session starts at a $100 midpoint and runs for 1,800 one-second steps. At each step the market maker posts quotes, checks each side for a one-share fill, and marks the resulting inventory to the new midpoint. Both sides can fill in the same second. A hard limit disables orders that would increase an existing position beyond ten shares in either direction.

The fixed policy centers both quotes on the midpoint. The inventory-aware policy shifts both quotes by the same amount, preserving the spread whenever both sides are active.

$$
r_t = M_t - d_t, \qquad
b_t = r_t - h, \qquad a_t = r_t + h
$$

Here $M_t$ is the midpoint, $q_t$ is signed inventory, $h$ is the half-spread, and $d_t$ is the inventory adjustment in mills. The policy computes it with Python’s `round(skew_coefficient * inventory)`. With a 15-mill half-spread and a skew of 1, the policy quotes as follows.

| Inventory | Bid | Ask | Effect |
|---:|---:|---:|---|
| −5 | $99.990 | $100.020 | A more competitive bid helps cover the short |
| 0 | $99.985 | $100.015 | Both quotes sit equally far from the midpoint |
| +5 | $99.980 | $100.010 | A more competitive ask helps sell inventory |

The exponential execution model assigns each active quote a per-second fill probability $p(d)=Ae^{-kd}$, where $d$ is its distance from the midpoint **in dollars**. With $A=0.40$ and $k=70$, the long position above has a 9.86% bid fill probability and a 19.86% ask fill probability. Its expected inventory change over the next second is approximately −0.10 shares.

### P&L accounting

- **Spread capture** uses the actual distance from each fill to the midpoint at execution. In the long example, a bid fill earns 20 mills and an ask fill earns 10 mills before fees.
- **Inventory P&L** equals the position held after fills multiplied by the subsequent midpoint change, summed over the session.
- **Liquidation** closes any remaining position at a cost of 10 mills per share relative to the final midpoint. Transaction fees apply to all shares traded, including liquidation.

After liquidation, inventory is zero. Final cash reconciles to spread capture plus inventory P&L, less transaction fees and liquidation costs.

## Spread optimization

A wider quote earns more per fill but executes less often. With both quotes always available, fee $f$ per share, zero expected inventory P&L, and no liquidation costs, expected net spread revenue per second is

$$
\pi(h)=2Ae^{-kh}(h-f), \qquad h^*=f+\frac{1}{k}.
$$

In this equation $h$ and $f$ are in dollars. At a $0.001 fee and $k=70$, the analytical optimum is **15.286 mills**. A search across 1–50 whole mills selected **15 mills** in both the theoretical grid and the Monte Carlo experiment.

| At 15 mills | Unconstrained model | Simulation |
|---|---:|---:|
| Mean passive fills | 503.91 | 484.72 |
| Mean net P&L per session | $7.055 | $6.763 |

The simulation used 1,000 shared seeds (4000–4999) across 50 half-spreads. Inventory limits reduce available quoting time, and closing positions incurs costs. The mean P&L gap between 15 and 16 mills was only $0.012 per session.

## Inventory skew experiment

Holding the half-spread at 15 mills, I compared seven skew coefficients across **1,000 matched market scenarios**. Reusing each seed gives every policy the same midpoint path and random fill draws. That produces 7,000 sessions and 1,000 independent scenarios for each comparison.

| Skew | Mean net P&L | P&L std. dev. | Mean / std. dev. | Avg. max drawdown | Avg. RMS inventory |
|---:|---:|---:|---:|---:|---:|
| 0.00 | $6.750 | $1.845 | 3.66 | $1.103 | 5.76 |
| 0.25 | $6.957 | $1.407 | 4.94 | $0.761 | 4.29 |
| 0.50 | **$6.974** | $1.101 | 6.33 | $0.548 | 3.37 |
| 0.75 | $6.958 | $0.910 | 7.64 | $0.421 | 2.77 |
| 1.00 | $6.938 | $0.814 | 8.52 | $0.344 | 2.44 |
| 1.25 | $6.918 | $0.751 | 9.21 | $0.293 | 2.23 |
| 1.40 | $6.899 | **$0.705** | **9.79** | **$0.265** | **2.08** |

**Why the rankings differ.** At higher skew, the strategy trades more often but earns less per fill. Between 0.50 and 1.40, average fills rose from 507 to 515 while average capture fell from 14.78 to 14.40 mills per fill. The extra trades did little for profit, but smaller positions reduced exposure to midpoint moves.

RMS inventory measures position size in shares and gives extra weight to large positions. The P&L ratio is an unannualized, session-level measure. The rankings are sample estimates. Small gaps between neighboring policies require paired comparisons on fresh seeds before treating one as superior.

## Reproduce the skew sweep

Save this snippet as `reproduce.py` in the repository root and run `python reproduce.py`. For a quick check, change the seed range to `range(6000, 6010)`.

```python
from pathlib import Path
import pandas as pd
from study import run_one

rows = [
    run_one(
        seed=seed, half_spread=15, fee=1, inventory_limit=10,
        execution_model="exponential", A=0.40, k=70,
        policy_model="inventory_skew", skew_coefficient=skew,
    )
    for seed in range(6000, 7000)
    for skew in (0, 0.25, 0.50, 0.75, 1.00, 1.25, 1.40)
]
raw = pd.DataFrame(rows)
report = raw.groupby("skew_coefficient").agg(
    mean_pnl=("net_pnl", "mean"),
    std_pnl=("net_pnl", "std"),
    avg_drawdown=("max_drawdown", "mean"),
    avg_rms_inventory=("rms_inventory", "mean"),
)
report["risk_adjusted"] = report.mean_pnl / report.std_pnl
report[["mean_pnl", "std_pnl", "avg_drawdown"]] /= 1000
print(report.round(4).to_string())
Path("results").mkdir(exist_ok=True)
raw.to_csv("results/skew_replication_raw.csv", index=False)
```

## Project guide

| Files | Responsibility |
|---|---|
| [market.py](market.py) · [execution.py](execution.py) | Seeded price moves, order flow, and fill models |
| [policy.py](policy.py) | Fixed and inventory-adjusted quotes |
| [ledger.py](ledger.py) · [simulation.py](simulation.py) | Cash, positions, event history, drawdown, and liquidation |
| [study.py](study.py) · [optimization.py](optimization.py) | Monte Carlo studies, paired comparisons, and spread optimization |
| [inventory_analysis.py](inventory_analysis.py) | Expected inventory drift under different skew coefficients |
| [helper.py](helper.py) · [visualization.py](visualization.py) | Session reports and research dashboard |

Run the tests from the repository root with `python -m unittest discover -p "test_*.py"`. The original dashboard reads generated CSVs. To produce those inputs, run `python -c "from study import run_experiment; run_experiment()"` before `python visualization.py`.

## Scope and limitations

The model assumes independent future price moves and fill draws. It omits informed order flow, queue priority, latency, competing quotes, and market impact. The fill parameters are illustrative. These results describe the synthetic market and do not establish profitability in live trading.

The reservation-price approach draws on [Avellaneda and Stoikov, *High-frequency trading in a limit order book* (2008)](https://doi.org/10.1080/14697680701381228). This implementation uses a fixed inventory coefficient and discrete one-second fill probabilities.
