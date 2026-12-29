from simulation import run_simulation
import statistics
import pandas as pd
import numpy as np
from scipy.stats import t, norm
import math
from itertools import combinations
from pathlib import Path
import time
import sys
import shutil
from optimization import theoretical_spread_search, plot_profitability_curve
import matplotlib.pyplot as plt


def run_one(
    seed,
    half_spread,
    fee,
    execution_model="fixed",
    A=0.40,
    k=70,
    policy_model="fixed",
    skew_coefficient=0,
    inventory_limit=10
):
    history = run_simulation(seed=seed, half_spread=half_spread, inventory_limit=inventory_limit,fee=fee, execution_model=execution_model, A=A, k=k, policy_model=policy_model, skew_coefficient=skew_coefficient)

    inv_history = []
    pre_liquidation_total_fills=0

    for i in range(len(history)-1):
        inv_history.append(abs(history[i]["inventory"]))
        
        if history[i]["bid_filled"]:
            pre_liquidation_total_fills+=1
        if history[i]["ask_filled"]:
            pre_liquidation_total_fills+=1
        
    net_pnl = history[-1]["cash"]
    transaction_cost = history[-1]["total_fees"]
    spread_capture = history[-1]["total_spread_capture"]
    inventory_pnl = history[-1]["total_inventory_pnl"]
    pre_liquidation_inventory = history[-2]["inventory"]
    liquidation_cost = abs(pre_liquidation_inventory) * 10
    rms_inventory = np.sqrt(np.mean(np.square(inv_history)))
    time_at_limit = np.mean(np.array(inv_history) == inventory_limit)
    avg_capture_per_fill = (
        spread_capture / pre_liquidation_total_fills
        if pre_liquidation_total_fills > 0
        else 0
    )

    reconstructed_pnl = (
        spread_capture
        + inventory_pnl
        - transaction_cost
        - liquidation_cost
    )

    if not np.isclose(net_pnl, reconstructed_pnl, rtol=0, atol=1e-8):
        raise ValueError(f"P&L reconciliation failed for seed {seed}")
    
    return {"seed": seed,
            "half_spread": half_spread,
            "fee": fee,
            "net_pnl": net_pnl,
            "total_fills": pre_liquidation_total_fills,
            "max_drawdown": history[-1]["max_drawdown"],
            "avg_inventory": statistics.mean(inv_history),
            "max_inventory": max(inv_history),
            "spread_capture": spread_capture,
            "liquidation_cost": liquidation_cost,
            "inventory_pnl": inventory_pnl,
            "total_fees": history[-1]["total_fees"],
            "execution_model": execution_model,
            "A": A,
            "k": k,
            "policy_model": policy_model,
            "skew_coefficient": skew_coefficient,
            "inventory_limit": inventory_limit,
            "rms_inventory": rms_inventory,
            "time_at_limit": time_at_limit,
            "avg_capture_per_fill": avg_capture_per_fill,
            "pre_liquidation_inventory": pre_liquidation_inventory,
            }

def _clock(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:d}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def run_grid(
    seeds,
    half_spreads,
    fees,
    execution_model="fixed",
    A=0.40,
    k=70,
    show_progress=True,
    policy_model="fixed",
    skew_coefficients=(0,),
    inventory_limit=10
):
    seeds, half_spreads, fees, skew_coefficients = list(seeds), list(half_spreads), list(fees), list(skew_coefficients)
    total = len(seeds) * len(half_spreads) * len(fees) * len(skew_coefficients)
    results = []
    if not total:
        return results

    interactive = sys.stdout.isatty()
    interval = 0.25 if interactive else 5.0
    if show_progress:
        print(
            f"Starting {execution_model} grid | "
            f"{len(seeds):,} seeds x "
            f"{len(half_spreads)} spreads x "
            f"{len(fees)} fees x "
            f"{len(skew_coefficients)} skews = "
            f"{total:,} runs",
            flush=True
        )
    start = time.perf_counter()
    next_update = start + interval
    try:
        for seed in seeds:
            for half_spread in half_spreads:
                for fee in fees:
                    for skew in skew_coefficients:
                        results.append(
                            run_one(
                                seed=seed,
                                half_spread=half_spread,
                                fee=fee,
                                execution_model=execution_model,
                                A=A,
                                k=k,
                                policy_model=policy_model,
                                skew_coefficient=skew,
                                inventory_limit=inventory_limit
                            )
                        )
                        if not show_progress:
                            continue
                        done = len(results)
                        now = time.perf_counter()
                        if done != total and now < next_update:
                            continue
                        next_update = now + interval
                        elapsed = max(now - start, 1e-9)
                        rate = done / elapsed
                        eta = (total - done) / rate
                        filled = 16 * done // total
                        bar = "#" * filled + "-" * (16 - filled)
                        line = (f"{done / total:6.1%} {done:,}/{total:,} | "
                                f"elapsed {_clock(elapsed)} | ETA {_clock(eta)} | "
                                f"{rate:.1f}/s")
                        width = shutil.get_terminal_size().columns - 1 if interactive else 120
                        if width >= len(line) + 19:
                            line = f"[{bar}] {line}"
                        if interactive:
                            print("\r" + line[:width].ljust(width), end="", flush=True)
                        else:
                            print(line, flush=True)
    finally:
        if show_progress and interactive:
            print(flush=True)
    return results


def summarize(records, confidence_level=0.95):

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError("No simulation records provided.")

    if not 0 < confidence_level < 1:
        raise ValueError("Confidence level must be between 0 and 1.")

    df["loss"] = df["net_pnl"] < 0
    df["abs_final_inventory"] = df["pre_liquidation_inventory"].abs()

    summary = df.groupby([
            "half_spread",
            "fee",
            "execution_model",
            "A",
            "k",
            "policy_model",
            "skew_coefficient",
            "inventory_limit"
        ]).agg(

        # Sample size
        sample_size=("net_pnl", "size"),

        # Profitability
        mean_pnl=("net_pnl", "mean"),
        median_pnl=("net_pnl", "median"),

        # Risk
        std_pnl=("net_pnl", "std"),
        prob_loss=("loss", "mean"),
        avg_drawdown=("max_drawdown", "mean"),
        worst_drawdown=("max_drawdown", "max"),
        p5_pnl=("net_pnl", lambda x: x.quantile(0.05)),

        # Execution and exposure
        avg_fills=("total_fills", "mean"),
        avg_inventory=("avg_inventory", "mean"),
        avg_max_inventory=("max_inventory", "mean"),
        avg_rms_inventory=("rms_inventory", "mean"),
        avg_time_at_limit=("time_at_limit", "mean"),
        avg_capture_per_fill=("avg_capture_per_fill", "mean"),
        avg_abs_final_inventory=("abs_final_inventory", "mean"),

        # P&L attribution
        avg_spread_capture=("spread_capture", "mean"),
        avg_inventory_pnl=("inventory_pnl", "mean"),
        avg_fees=("total_fees", "mean"),
        avg_liquidation_cost=("liquidation_cost", "mean"),

        # Statistical inference
        standard_error=("net_pnl", "sem")

    ).reset_index()

    # Risk-adjusted performance
    summary["risk_adjusted"] = (
        summary["mean_pnl"] / summary["std_pnl"].replace(0, np.nan)
    )

    # Step 1: Calculate significance level
    alpha = 1 - confidence_level

    # Step 2: Calculate degrees of freedom
    summary["degrees_of_freedom"] = summary["sample_size"] - 1

    # Step 3: Calculate two-sided t-critical value
    summary["t_critical"] = t.ppf(
        1 - alpha / 2,
        df=summary["degrees_of_freedom"]
    )

    # Step 4: Calculate margin of error
    summary["margin_of_error"] = (
        summary["t_critical"] * summary["standard_error"]
    )

    # Step 5: Calculate lower confidence bound
    summary["ci_lower"] = (
        summary["mean_pnl"] - summary["margin_of_error"]
    )

    # Step 6: Calculate upper confidence bound
    summary["ci_upper"] = (
        summary["mean_pnl"] + summary["margin_of_error"]
    )

    return summary


def paired_comparison(records, strategy_a, strategy_b, fee, confidence_level=0.95):

    df = pd.DataFrame(records)

    # Filter by transaction fee
    filtered = df[df["fee"] == fee]

    # Match strategies by seed
    pivoted = filtered.pivot(
        index="seed",
        columns="half_spread",
        values="net_pnl"
    )

    # Calculate paired differences
    difference = (pivoted[strategy_a] - pivoted[strategy_b]).dropna()

    # Descriptive statistics
    sample_size = difference.count()
    mean_difference = difference.mean()
    std_difference = difference.std()
    standard_error = difference.sem()
    degrees_of_freedom = sample_size - 1

    if sample_size < 2:
        raise ValueError("At least two matched pairs are required.")

    if standard_error == 0:
        raise ValueError("Standard error is zero. T-test is undefined.")

    # Hypothesis testing
    t_statistic = mean_difference / standard_error
    p_value = 2 * t.sf(abs(t_statistic), df=degrees_of_freedom)

    # Confidence interval
    alpha = 1 - confidence_level
    t_critical = t.ppf(1 - alpha / 2, df=degrees_of_freedom)
    margin_of_error = standard_error * t_critical

    ci_lower = mean_difference - margin_of_error
    ci_upper = mean_difference + margin_of_error

    # Win rate and statistical significance
    win_rate = (difference > 0).mean()
    significant = p_value < alpha

    return {
        "strategy_a": strategy_a,
        "strategy_b": strategy_b,
        "fee": fee,
        "sample_size": sample_size,
        "mean_difference": mean_difference,
        "std_difference": std_difference,
        "standard_error": standard_error,
        "degrees_of_freedom": degrees_of_freedom,
        "t_statistic": t_statistic,
        "p_value": p_value,
        "t_critical": t_critical,
        "margin_of_error": margin_of_error,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "win_rate": win_rate,
        "significant": significant
    }

def required_sample_size(std, margin_of_error, confidence_level=0.95):

    alpha = 1 - confidence_level
    z_critical = norm.ppf(1 - alpha / 2)
    return math.ceil((z_critical * std / margin_of_error) ** 2)

def required_paired_sample_size(std_difference, minimum_effect, power=0.80, confidence_level=0.95):

    alpha = 1 - confidence_level
    beta = 1 - power

    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(1 - beta)

    return math.ceil((((z_alpha + z_beta) * std_difference) / minimum_effect) ** 2)

def sample_size_sensitivity(
    records,
    strategy_a=20,
    strategy_b=10,
    fee=1,
    confidence_level=0.95,
    target_power=0.80,
    target_effect=250
):

    # Extract current simulation statistics
    summary = summarize(records, confidence_level)

    comparison = paired_comparison(
        records,
        strategy_a,
        strategy_b,
        fee,
        confidence_level
    )

    # Extract individual strategy standard deviation
    std = summary.loc[
        (summary["half_spread"] == strategy_a) &
        (summary["fee"] == fee),
        "std_pnl"
    ].item()

    # Extract paired standard deviation and observed effect
    std_difference = comparison["std_difference"]
    observed_effect = abs(comparison["mean_difference"])

    # Sensitivity parameters
    margins = [500, 250, 100, 50, 10]
    powers = [0.60, 0.70, 0.80, 0.90, 0.95, 0.99]
    effects = [1000, 500, 250, 100, 50, 10]

    if observed_effect > 0:
        effects = sorted(set(effects + [observed_effect]), reverse=True)

    margin_table = []
    power_table = []
    effect_table = []

    # Experiment A: Precision sensitivity
    for margin in margins:
        margin_table.append({
            "margin_of_error": margin,
            "required_samples": required_sample_size(
                std, margin, confidence_level
            )
        })

    # Experiment B: Power sensitivity
    for power in powers:
        power_table.append({
            "power": power,
            "required_samples": required_paired_sample_size(
                std_difference, target_effect, power, confidence_level
            )
        })

    # Experiment C: Minimum effect sensitivity
    for effect in effects:
        effect_table.append({
            "minimum_effect": effect,
            "required_samples": required_paired_sample_size(
                std_difference, effect, target_power, confidence_level
            )
        })

    margin_df = pd.DataFrame(margin_table)
    power_df = pd.DataFrame(power_table)
    effect_df = pd.DataFrame(effect_table)

    return margin_df, power_df, effect_df

def break_even_fee(records, strategy_a, strategy_b):

    df = pd.DataFrame(records)

    # Isolate zero-fee simulations
    df = df[df["fee"] == 0].copy()

    # Include shares traded during liquidation
    df["total_volume"] = (
        df["total_fills"] + df["liquidation_cost"] / 10
    )

    # Separate strategies
    a = df[df["half_spread"] == strategy_a]
    b = df[df["half_spread"] == strategy_b]

    if a.empty or b.empty:
        raise ValueError("Missing zero-fee strategy data.")

    # Calculate average profitability and volume
    mean_pnl_a = a["net_pnl"].mean()
    mean_pnl_b = b["net_pnl"].mean()

    mean_volume_a = a["total_volume"].mean()
    mean_volume_b = b["total_volume"].mean()

    # Calculate differences
    pnl_difference = mean_pnl_a - mean_pnl_b
    volume_difference = mean_volume_a - mean_volume_b

    # Calculate break-even fee
    if np.isclose(volume_difference, 0):
        crossover_fee = np.nan
    else:
        crossover_fee = pnl_difference / volume_difference

    return {
        "strategy_a": strategy_a,
        "strategy_b": strategy_b,
        "mean_pnl_a": mean_pnl_a,
        "mean_pnl_b": mean_pnl_b,
        "mean_volume_a": mean_volume_a,
        "mean_volume_b": mean_volume_b,
        "pnl_difference": pnl_difference,
        "volume_difference": volume_difference,
        "break_even_fee": crossover_fee,
        "break_even_fee_dollars": crossover_fee / 1000
    }

def validate_experiment(records, seeds, half_spreads, fees):

    df = pd.DataFrame(records)

    expected_rows = len(seeds) * len(half_spreads) * len(fees)

    keys = ["seed", "half_spread", "fee"]

    expected_index = pd.MultiIndex.from_product(
        [seeds, half_spreads, fees],
        names=keys
    )

    actual_index = pd.MultiIndex.from_frame(df[keys])

    # Check P&L reconciliation
    reconstructed_pnl = (
        df["spread_capture"]
        + df["inventory_pnl"]
        - df["total_fees"]
        - df["liquidation_cost"]
    )

    # Group identical market scenarios
    grouped = df.groupby(["seed", "half_spread"])

    # Check fee sensitivity
    sorted_df = df.sort_values(
        ["seed", "half_spread", "fee"]
    )

    pnl_changes = sorted_df.groupby(
        ["seed", "half_spread"]
    )["net_pnl"].diff()

    # Check expected transaction costs
    total_volume = (
        df["total_fills"] + df["liquidation_cost"] / 10
    )

    checks = {
        "Correct number of simulations":
            len(df) == expected_rows,

        "All parameter combinations present":
            expected_index.difference(actual_index).empty,

        "No duplicate simulations":
            not df.duplicated(keys).any(),

        "No missing values":
            not df.isna().any().any(),

        "P&L reconciliation":
            np.allclose(
                df["net_pnl"], reconstructed_pnl,
                rtol=0, atol=1e-8
            ),

        "Higher fees never increase P&L":
            (pnl_changes.dropna() <= 0).all(),

        "Fees do not affect fills":
            (grouped["total_fills"].nunique() == 1).all(),

        "Fees do not affect average inventory":
            (grouped["avg_inventory"].nunique() == 1).all(),

        "Fees do not affect maximum inventory":
            (grouped["max_inventory"].nunique() == 1).all(),

        "Transaction costs calculated correctly":
            np.allclose(
                df["total_fees"],
                total_volume * df["fee"],
                rtol=0, atol=1e-8
            )
    }

    print("\nEXPERIMENT VALIDATION")
    print("=" * 60)

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{name:<48} {status}")

    if not all(checks.values()):
        raise ValueError("Experiment validation failed.")

    return checks

def run_experiment(
    seeds=range(2000, 3000),
    half_spreads=(10, 20, 30),
    fees=(0, 1, 2),
    confidence_level=0.95,
    export=True,
    output_folder="results"
):

    start_time = time.perf_counter()

    seeds = list(seeds)
    half_spreads = list(half_spreads)
    fees = list(fees)

    if 0 not in fees:
        raise ValueError("Include fee 0 for break-even analysis.")

    if len(seeds) < 2:
        raise ValueError("At least two seeds are required.")

    total_simulations = (
        len(seeds) * len(half_spreads) * len(fees)
    )

    print("=" * 70)
    print("                  MONTE CARLO EXPERIMENT")
    print("=" * 70)

    print(f"Market scenarios:    {len(seeds):,}")
    print(f"Half-spreads:        {half_spreads}")
    print(f"Transaction fees:    {fees}")
    print(f"Confidence level:    {confidence_level:.0%}")
    print(f"Total simulations:   {total_simulations:,}")

    # --------------------------------------------------
    # PART 1: RUN SIMULATIONS
    # --------------------------------------------------

    print("\nRunning simulations...")

    records = run_grid(seeds, half_spreads, fees)

    raw_df = pd.DataFrame(records)

    # --------------------------------------------------
    # PART 2: VALIDATE RESULTS
    # --------------------------------------------------

    validation = validate_experiment(
        records, seeds, half_spreads, fees
    )

    # --------------------------------------------------
    # PART 3: SUMMARY STATISTICS
    # --------------------------------------------------

    summary = summarize(records, confidence_level)

    results_90 = summarize(records, 0.90)
    results_95 = summarize(records, 0.95)
    results_99 = summarize(records, 0.99)

    # --------------------------------------------------
    # PART 4: GENERATE STRATEGY PAIRS
    # --------------------------------------------------

    strategy_pairs = list(combinations(half_spreads, 2))

    # Put balanced first in the primary comparison
    strategy_pairs = [
        (20, 10) if (a, b) == (10, 20) else (a, b)
        for a, b in strategy_pairs
    ]

    # --------------------------------------------------
    # PART 5: PAIRED HYPOTHESIS TESTS
    # --------------------------------------------------

    comparisons = []

    for fee in fees:
        for strategy_a, strategy_b in strategy_pairs:

            result = paired_comparison(
                records,
                strategy_a,
                strategy_b,
                fee,
                confidence_level
            )

            comparisons.append(result)

    comparison_df = pd.DataFrame(comparisons)

    if not (comparison_df["sample_size"] == len(seeds)).all():
        raise ValueError("Incomplete paired comparisons.")

    # --------------------------------------------------
    # PART 6: BREAK-EVEN FEE ANALYSIS
    # --------------------------------------------------

    break_even_results = []

    for strategy_a, strategy_b in strategy_pairs:

        result = break_even_fee(
            records, strategy_a, strategy_b
        )

        break_even_results.append(result)

    break_even_df = pd.DataFrame(break_even_results)

    # --------------------------------------------------
    # PART 7: STRATEGY RANKINGS
    # --------------------------------------------------

    rankings = summary.copy()

    rankings["pnl_rank"] = rankings.groupby(
        "fee"
    )["mean_pnl"].rank(ascending=False)

    rankings["risk_adjusted_rank"] = rankings.groupby(
        "fee"
    )["risk_adjusted"].rank(ascending=False)

    rankings["drawdown_rank"] = rankings.groupby(
        "fee"
    )["avg_drawdown"].rank(ascending=True)

    rankings["volatility_rank"] = rankings.groupby(
        "fee"
    )["std_pnl"].rank(ascending=True)

    # --------------------------------------------------
    # PART 8: DISPLAY PERFORMANCE
    # --------------------------------------------------

    performance_columns = [
        "half_spread",
        "fee",
        "mean_pnl",
        "std_pnl",
        "risk_adjusted",
        "prob_loss",
        "avg_drawdown",
        "avg_inventory",
        "avg_fills"
    ]

    print("\nSTRATEGY PERFORMANCE")
    print("=" * 110)

    print(
        summary[performance_columns]
        .round(4)
        .to_string(index=False)
    )

    # --------------------------------------------------
    # PART 9: DISPLAY CONFIDENCE INTERVALS
    # --------------------------------------------------

    confidence_columns = [
        "half_spread",
        "fee",
        "sample_size",
        "mean_pnl",
        "standard_error",
        "t_critical",
        "margin_of_error",
        "ci_lower",
        "ci_upper"
    ]

    print(f"\n{confidence_level:.0%} CONFIDENCE INTERVALS")
    print("=" * 110)

    print(
        summary[confidence_columns]
        .round(4)
        .to_string(index=False)
    )

    # --------------------------------------------------
    # PART 10: DISPLAY PAIRED COMPARISONS
    # --------------------------------------------------

    comparison_columns = [
        "strategy_a",
        "strategy_b",
        "fee",
        "mean_difference",
        "t_statistic",
        "p_value",
        "ci_lower",
        "ci_upper",
        "win_rate",
        "significant"
    ]

    print("\nPAIRED STRATEGY COMPARISONS")
    print("=" * 120)

    print(
        comparison_df[comparison_columns]
        .to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
            formatters={
                "p_value": lambda x: f"{x:.4e}"
            }
        )
    )

    # --------------------------------------------------
    # PART 11: DISPLAY BREAK-EVEN FEES
    # --------------------------------------------------

    print("\nTRANSACTION COST BREAK-EVEN ANALYSIS")
    print("=" * 100)

    print(
        break_even_df[
            [
                "strategy_a",
                "strategy_b",
                "mean_volume_a",
                "mean_volume_b",
                "break_even_fee",
                "break_even_fee_dollars"
            ]
        ].round(7).to_string(index=False)
    )

    # --------------------------------------------------
    # PART 12: DISPLAY RANKINGS
    # --------------------------------------------------

    print("\nSTRATEGY RANKINGS")
    print("=" * 100)

    print(
        rankings[
            [
                "half_spread",
                "fee",
                "pnl_rank",
                "risk_adjusted_rank",
                "drawdown_rank",
                "volatility_rank"
            ]
        ].sort_values(
            ["fee", "pnl_rank"]
        ).to_string(index=False)
    )

    # --------------------------------------------------
    # PART 13: EXPORT RESULTS
    # --------------------------------------------------

    if export:

        folder = Path(output_folder)
        folder.mkdir(parents=True, exist_ok=True)

        exports = {
            "simulation_results.csv": raw_df,
            "strategy_summary.csv": summary,
            "confidence_90.csv": results_90,
            "confidence_95.csv": results_95,
            "confidence_99.csv": results_99,
            "paired_comparisons.csv": comparison_df,
            "break_even_fees.csv": break_even_df,
            "strategy_rankings.csv": rankings
        }

        for filename, dataframe in exports.items():
            dataframe.to_csv(folder / filename, index=False)

        print(f"\nResults saved to: {folder.resolve()}")

    # --------------------------------------------------
    # PART 14: EXPERIMENT COMPLETION
    # --------------------------------------------------

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 70)
    print("EXPERIMENT COMPLETE")
    print("=" * 70)

    print(f"Total simulations:     {total_simulations:,}")
    print(f"Execution time:        {elapsed:.2f} seconds")
    print(f"Simulations/second:    {total_simulations / elapsed:.2f}")

    return {
        "records": raw_df,
        "summary": summary,
        "confidence_90": results_90,
        "confidence_95": results_95,
        "confidence_99": results_99,
        "comparisons": comparison_df,
        "break_even": break_even_df,
        "rankings": rankings,
        "validation": validation
    }

def monte_carlo_spread_search(
        seeds,
        half_spreads,
        fee=1,
        A=0.40,
        k=70,
        show_progress=True
):

    records = run_grid(
        seeds,
        half_spreads,
        [fee],
        execution_model="exponential",
        A=A,
        k=k,
        show_progress=show_progress
    )
    if show_progress:
        print("Calculating strategy statistics...", flush=True)
    records = pd.DataFrame(records)

    summary = summarize(records)
    summary = summary.sort_values(
        "mean_pnl", ascending=False
    ).reset_index(drop=True)

    return records, summary

def compare_theoretical_simulated(theoretical_df, simulated_df):
    
    combined = pd.merge(
        theoretical_df,
        simulated_df,
        on="half_spread",
        how="inner",
        validate="one_to_one"
    )

    combined["profitability_gap"] = combined["expected_pnl"] - combined["mean_pnl"]
    combined["fill_gap"] = combined["expected_fill"] - combined["avg_fills"]
    combined["execution_efficiency"] = combined["avg_fills"] / combined["expected_fill"]

    combined = combined.sort_values("half_spread").reset_index(drop=True)

    return combined


# if __name__ == "__main__":

#     theoretical_df = theoretical_spread_search(
#         half_spreads=range(1, 51),
#         fee=1
#     )

#     simulated_df = pd.read_csv(
#         "results/spread_search_summary.csv"
#     )

#     comparison_df = compare_theoretical_simulated(
#         theoretical_df,
#         simulated_df
#     )

#     fig, ax = plt.subplots(
#         figsize=(12, 6),
#         layout="constrained"
#     )

#     plot_profitability_curve(
#         ax, comparison_df, fee=1, k=70
#     )

#     fig.savefig(
#         "results/profitability_curve.png",
#         dpi=300,
#         bbox_inches="tight"
#     )

#     plt.show()

if __name__ == "__main__":

    summary = pd.read_csv(
        "results/skew_search_summary.csv"
    )

    columns = [
        "skew_coefficient",
        "mean_pnl",
        "std_pnl",
        "risk_adjusted",
        "avg_drawdown",
        "avg_inventory",
        "avg_rms_inventory",
        "avg_time_at_limit",
        "avg_capture_per_fill",
        "avg_fills",
        "avg_spread_capture",
        "avg_inventory_pnl",
        "avg_liquidation_cost"
    ]

    print(summary[columns].round(4).T.to_string())