from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from experiment2 import summarize_profiles
from model import (
    B,
    B_RANGE,
    COLOURS,
    D_GRID,
    HERE,
    N_ATTACKS,
    N_RUNS,
    P_PAY,
    POLICIES,
    R_BASE,
    R_BEST,
    R_TRACE,
    SEED,
    STYLES,
    Log,
    break_even,
    closed_form,
    closed_form_break_even,
    draw_runs,
    figure_style,
    grid,
    plt,
    save_table,
    sweep,
)

EXTENSION_RUNS = 20_000
EXTENSION_SEED = 2026
OUT = Path(HERE) / "results" / "extension"


def experiment1_rows(runs, seed):
    sweep_rows, crossover_rows = [], []
    settings = [(blocking, R_TRACE) for blocking in B_RANGE] + [(B, R_BEST)]
    for blocking, recovery in settings:
        _, per100 = sweep(runs, b=blocking, r_trace=recovery)
        inputs = {
            "Runs": len(runs),
            "Seed": seed,
            "Blocking probability (%)": round(100 * blocking),
            "Enhanced recovery (%)": round(100 * recovery),
        }

        for switching, means in zip(D_GRID, per100.mean(axis=0)):
            sweep_rows.append({
                **inputs,
                "Switching probability (%)": round(100 * switching),
                **{policy: round(float(mean), 8) for policy, mean in zip(POLICIES, means)},
            })

        exact_thresholds = closed_form_break_even(blocking, recovery)
        for policy_index, exact in zip((2, 3), exact_thresholds):
            estimate = break_even(per100, policy_index, 1)
            exact_label = "Outside 0-100%"
            if not np.isnan(exact):
                exact_label = f"{100 * exact:.4f}".rstrip("0").rstrip(".") + "%"
            crossover_rows.append({
                **inputs,
                "Policy compared with tracing only": POLICIES[policy_index],
                "Interpolated switching threshold": (
                    "No crossover on grid" if np.isnan(estimate) else f"{estimate:.1%}"
                ),
                "Exact switching threshold": exact_label,
            })

    return sweep_rows, crossover_rows


def experiment2_table(runs):
    return pd.DataFrame([
        {
            "Scenario": case,
            "Blocked victims who switch": f"{victims:.1%}",
            "Blocked ransom value paid elsewhere": f"{value:.1%}",
            **{policy: f"{mean:.1f}" for policy, mean in zip(POLICIES, proceeds)},
            "Least for gang": POLICIES[proceeds.argmin()],
        }
        for case, (victims, value, proceeds) in summarize_profiles(runs).items()
    ])


def save_exact_policy_figure():
    figure_style()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    retained = np.array([closed_form(switching) for switching in D_GRID])
    for policy, values, colour, style in zip(POLICIES, retained.T, COLOURS, STYLES):
        ax.plot(D_GRID * 100, values, style, color=colour, linewidth=2.2, label=policy)

    tracing = retained[0, 1]
    for threshold, offset in zip(closed_form_break_even(), (8, -16)):
        x = 100 * threshold
        ax.plot(x, tracing, "o", color="#173747", markersize=5, zorder=5)
        ax.annotate(f"{threshold:.0%}", (x, tracing), xytext=(0, offset),
                    textcoords="offset points", ha="center")

    ax.set(
        xlabel="Blocked victims who switch",
        ylabel="Retained per 100 intended",
        xlim=(0, 100),
        ylim=(32, 103),
        xticks=np.arange(0, 101, 20),
    )
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.legend(loc="lower right", ncol=2)
    fig.savefig(OUT / "fig1_exact_retained_proceeds.png")
    plt.close(fig)


def save_report_tables(profiles):
    rules = pd.DataFrame(
        [
            ("Status quo", "0%", f"{R_BASE:.0%}"),
            ("Tracing alone", "0%", f"{R_TRACE:.0%}"),
            ("Blocking alone", f"{B:.0%}", f"{R_BASE:.0%}"),
            ("Blocking plus tracing", f"{B:.0%}", f"{R_TRACE:.0%}"),
        ],
        columns=["Policy", "Blocking probability", "Recovery on Bitcoin payments"],
    )
    save_table(rules, OUT, "table1_policy_rules")

    report_profiles = profiles[["Scenario", "Blocked ransom value paid elsewhere", *POLICIES]].rename(
        columns={
            "Scenario": "Likely switchers",
            "Blocked ransom value paid elsewhere": "Blocked value paid",
            "Tracing only": "Tracing alone",
            "Blocking only": "Blocking alone",
        }
    )
    report_profiles["Likely switchers"] = report_profiles["Likely switchers"].replace({
        "Larger payments less likely to switch": "Smaller ransoms",
        "All equally likely to switch": "Equally likely",
        "Larger payments more likely to switch": "Larger ransoms",
    })
    save_table(report_profiles, OUT, "table2_retained_proceeds")


def main():
    log = Log(OUT)
    log(f"{N_ATTACKS} incidents per batch, {P_PAY:.0%} intend to pay, "
        f"{R_BASE:.0%} baseline recovery, and the original lognormal ransom distribution.")

    log.step(f"EXPERIMENT 1  Reproduce {N_RUNS:,} runs with seed {SEED}")
    baseline_sweep, baseline_crossovers = experiment1_rows(draw_runs(), SEED)
    log(grid(pd.DataFrame(baseline_crossovers)))

    log.step(f"EXPERIMENT 1  Extend to {EXTENSION_RUNS:,} runs with seed {EXTENSION_SEED}")
    runs = draw_runs(n_runs=EXTENSION_RUNS, seed=EXTENSION_SEED)
    extended_sweep, extended_crossovers = experiment1_rows(runs, EXTENSION_SEED)
    log(grid(pd.DataFrame(extended_crossovers)))

    pd.DataFrame(baseline_sweep + extended_sweep).to_csv(
        OUT / "experiment1_policy_sweep.csv", index=False, lineterminator="\n"
    )
    save_table(pd.DataFrame(baseline_crossovers + extended_crossovers), OUT, "experiment1_crossovers")

    log.step(f"EXPERIMENT 2  Rank-based switching in the same {EXTENSION_RUNS:,} batches")
    log(f"Blocking probability {B:.0%}, enhanced recovery {R_TRACE:.0%}. "
        "Policy proceeds are per 100 units of intended ransom.")
    profiles = experiment2_table(runs)
    log(grid(profiles))
    save_table(profiles, OUT, "experiment2_switching_profiles")

    save_exact_policy_figure()
    save_report_tables(profiles)

    log("\nSaved figure and tables to results/extension/")
    log.save()


if __name__ == "__main__":
    main()
