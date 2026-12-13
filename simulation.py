"""
Tracing vs blocking ransomware payments: the simulation behind the report.

Experiment 1  When does tracing outperform a payment restriction?
              Exact thresholds (Figure 1), checked with 100 runs (seed 42) and
              20,000 runs (seed 2026) while varying blocking and recovery.
Experiment 2  Does it matter which victims switch?
              Three switching profiles across 20,000 matched runs (Table 2).

Run:  python3 simulation.py      -> results/
"""
import os
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter
from model import *

OUT = os.path.join(HERE, "results")


def main():
    log = Log(OUT)
    log("TRACING VS BLOCKING RANSOMWARE PAYMENTS")

    # ------------------------------------------------------------- inputs
    log.step("STEP 1  Inputs and policy rules (Table 1)")
    log(f"{N_ATTACKS} incidents per run; {P_PAY:.0%} intend to pay (Cong et al. 2025, Table A2).")
    log(f"Ransoms lognormal: median EUR {MEDIAN_R:,}, mean EUR {MEAN_R:,} (Meurs et al. 2023); "
        f"mu = {MU:.3f}, sigma = {SIGMA:.3f}.")
    table1 = pd.DataFrame(
        [("Status quo", "0%", f"{R_BASE:.0%}"),
         ("Tracing alone", "0%", f"{R_TRACE:.0%}"),
         ("Blocking alone", f"{B:.0%}", f"{R_BASE:.0%}"),
         ("Blocking plus tracing", f"{B:.0%}", f"{R_TRACE:.0%}")],
        columns=["Policy", "Blocking probability", "Recovery on Bitcoin payments"])
    log(grid(table1))
    save_table(table1, OUT, "table1_policy_rules")

    # ------------------------------------------------------- experiment 1
    log.step("STEP 2  Experiment 1: exact thresholds (Figure 1)")
    base_a, base_b = closed_form_break_even()
    log(f"Per 100 intended: status quo 95, tracing 75, blocking 47.5 + 50d, blocking + tracing 37.5 + 50d.")
    log(f"Blocking alone = tracing alone at d = {base_a:.0%}; blocking + tracing = tracing alone at d = {base_b:.0%}.")
    save_figure1()

    log.step(f"STEP 3  Experiment 1: simulation test, {N_RUNS} runs (seed {SEED}) "
             f"and {N_RUNS_LARGE:,} runs (seed {SEED_LARGE})")
    log("Interpolated threshold = switching probability at which the policy ties with tracing only.")
    small, large = draw_runs(), draw_runs(n_runs=N_RUNS_LARGE, seed=SEED_LARGE)
    sweep_rows, crossover_rows = [], []
    for runs, seed in [(small, SEED), (large, SEED_LARGE)]:
        s_rows, c_rows = experiment1_rows(runs, seed)
        log(grid(pd.DataFrame(c_rows)))
        sweep_rows += s_rows
        crossover_rows += c_rows
    pd.DataFrame(sweep_rows).to_csv(os.path.join(OUT, "experiment1_policy_sweep.csv"),
                                    index=False, lineterminator="\n")
    save_table(pd.DataFrame(crossover_rows), OUT, "experiment1_crossovers")
    log(f"-> With {N_RUNS_LARGE:,} runs the simulation matches the exact thresholds. With 100 runs a few")
    log("   very large ransoms move the estimates, and at 25% blocking the crossover is missed.")

    # ------------------------------------------------------- experiment 2
    log.step("STEP 4  Experiment 2: does it matter which victims switch?")
    tracing = (1 - R_TRACE) * 1000
    log(f"Example: blocked victims owe £100 and £900. Tracing alone leaves the gang £{tracing:,.0f}.")
    for amount in (100, 900):
        better = "blocking" if amount < tracing else "tracing"
        log(f"  Only the £{amount} victim switches -> gang gets £{amount} -> {better} leaves less.")
    log("-> 50% of victims switch in both cases, but the answer flips.\n")

    log(f"Population: blocking {B:.0%}, recovery {R_TRACE:.0%}, {N_RUNS_LARGE:,} matched runs "
        f"(seed {SEED_LARGE}). Switching probability {SHARE - TILT/2:.0%}-{SHARE + TILT/2:.0%} "
        f"by ransom rank, averaging {SHARE:.0%}.")
    profiles = pd.DataFrame([
        {"Scenario": case,
         "Blocked victims who switch": f"{victims:.1%}",
         "Blocked ransom value paid elsewhere": f"{value:.1%}",
         **{p: f"{m:.1f}" for p, m in zip(POLICIES, means)},
         "Least for gang": POLICIES[means.argmin()]}
        for case, (victims, value, means) in summarize_profiles(large).items()])
    log(grid(profiles))
    save_table(profiles, OUT, "experiment2_switching_profiles")
    log("-> The share of victims switching is the same; the share of VALUE switching decides the answer.")

    table2 = profiles[["Scenario", "Blocked ransom value paid elsewhere", *POLICIES]].rename(columns={
        "Scenario": "Likely switchers", "Blocked ransom value paid elsewhere": "Blocked value paid",
        "Tracing only": "Tracing alone", "Blocking only": "Blocking alone"})
    table2["Likely switchers"] = table2["Likely switchers"].replace({
        "Larger payments less likely to switch": "Smaller ransoms",
        "All equally likely to switch": "Equally likely",
        "Larger payments more likely to switch": "Larger ransoms"})
    save_table(table2, OUT, "table2_retained_proceeds")

    log.step("Saved to results/")
    log.save()
    for f in sorted(os.listdir(OUT)):
        log("  " + f)
    log.save()


def experiment1_rows(runs, seed):
    """Mean proceeds at every switching level, and simulated vs exact thresholds,
    for blocking 25/50/75% at 25% recovery and for 85% recovery at 50% blocking."""
    sweep_rows, crossover_rows = [], []
    for b, r in [(b, R_TRACE) for b in B_RANGE] + [(B, R_BEST)]:
        per100 = sweep(runs, b=b, r_trace=r)
        inputs = {"Runs": len(runs), "Seed": seed,
                  "Blocking probability (%)": round(100 * b),
                  "Enhanced recovery (%)": round(100 * r)}
        for d, means in zip(D_GRID, per100.mean(axis=0)):
            sweep_rows.append({**inputs, "Switching probability (%)": round(100 * d),
                               **{p: round(float(m), 8) for p, m in zip(POLICIES, means)}})
        for k, exact in zip((2, 3), closed_form_break_even(b, r)):
            estimate = break_even(per100, k, 1)
            exact_label = "Outside 0-100%" if np.isnan(exact) else \
                f"{100 * exact:.4f}".rstrip("0").rstrip(".") + "%"
            crossover_rows.append({**inputs, "Policy compared with tracing only": POLICIES[k],
                                   "Interpolated switching threshold":
                                       "No crossover on grid" if np.isnan(estimate) else f"{estimate:.1%}",
                                   "Exact switching threshold": exact_label})
    return sweep_rows, crossover_rows


def save_figure1():
    """Figure 1: exact retained proceeds per 100 intended against switching."""
    figure_style()
    fig, ax = plt.subplots(figsize=(10, 3.8))
    retained = np.array([closed_form(d) for d in D_GRID])
    for policy, values, colour, style in zip(POLICIES, retained.T, COLOURS, STYLES):
        ax.plot(D_GRID * 100, values, style, color=colour, linewidth=2.2, label=policy)
    tracing = retained[0, 1]
    for threshold, offset in zip(closed_form_break_even(), (8, -16)):
        ax.plot(100 * threshold, tracing, "o", color="#173747", markersize=5, zorder=5)
        ax.annotate(f"{threshold:.0%}", (100 * threshold, tracing), xytext=(0, offset),
                    textcoords="offset points", ha="center")
    ax.set(xlabel="Blocked victims who switch", ylabel="Retained per 100 intended",
           xlim=(0, 100), ylim=(32, 103), xticks=np.arange(0, 101, 20))
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
    ax.legend(loc="lower right", ncol=2)
    fig.savefig(os.path.join(OUT, "fig1_exact_retained_proceeds.png"))
    plt.close(fig)


if __name__ == "__main__":
    main()
