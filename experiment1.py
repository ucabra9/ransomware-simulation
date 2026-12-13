"""
EXPERIMENT 1 (+4 merged): which policy leaves ransomware gangs the least money?
Compares status quo, tracing only, blocking only and blocking + tracing while
the share of blocked victims who switch channel (d) goes from 0% to 100%.

Run:  python3 experiment1.py      -> results/experiment1/
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from model import *

OUT = os.path.join(HERE, "results", "experiment1")
log = Log(OUT)


def main():
    log("EXPERIMENT 1 + 4: Which policy leaves ransomware gangs the least money?")

    log.step("STEP 1  Inputs")
    log(f"{N_ATTACKS} attacks per run, {P_PAY:.0%} pay (Cong et al. Table A2); ransoms lognormal, median EUR 35,000,")
    log(f"mean EUR 431,002 (Meurs et al. 2023; mu = {MU:.3f}, sigma = {SIGMA:.3f}).")
    log(f"Recovery: status quo {R_BASE:.0%}, tracing {R_TRACE:.0%}. Blocked share b = {B:.0%}. "
        f"d = 0-100% in 5% steps. {N_RUNS} runs, seed {SEED}.")

    log.step("STEP 2  Result: gang revenue per £100 intended (mean of 100 runs)")
    runs = draw_runs()
    per100 = sweep(runs)[1]
    rows = []
    for d in [0, 0.25, 0.5, 0.75, 1.0]:
        j = int(np.argmin(np.abs(D_GRID - d)))
        means = per100[:, j].mean(0)
        rows.append({"d": f"{d:.0%}", **{name: f"{m:.1f}" for name, m in zip(POLICIES, means)},
                     "Least for gang": POLICIES[means.argmin()]})
    table1 = pd.DataFrame(rows)
    log(grid(table1))
    save_table(table1, OUT, "table1_policy_results")

    log.step("STEP 3  Result: break-even points")
    be_a, be_b = break_even(per100, 2, 1), break_even(per100, 3, 1)
    cf_a, cf_b = closed_form_break_even()
    log(f"Blocking only = Tracing only:      d = {be_a:.1%} (formula {cf_a:.0%})")
    log(f"Blocking + tracing = Tracing only: d = {be_b:.1%} (formula {cf_b:.0%})")
    gap = np.abs(per100.mean(0) - np.array([closed_form(d) for d in D_GRID])).max()
    log(f"Check: simulation is within {gap:.1f} per £100 of the formulas (random noise from a few huge ransoms).")

    log.step("STEP 4  Sensitivity: break-even d when one input changes")
    sens = []
    for label, p_pay, b, r in [("Base case", P_PAY, B, R_TRACE),
                               ("p_pay = 11%", 0.11, B, R_TRACE), ("p_pay = 33%", 0.33, B, R_TRACE),
                               ("b = 25%", P_PAY, 0.25, R_TRACE), ("b = 75%", P_PAY, 0.75, R_TRACE),
                               ("r_trace = 85% (best case)", P_PAY, B, R_BEST)]:
        pc = sweep(draw_runs(p_pay), b=b, r_trace=r)[1]
        ca, cb = closed_form_break_even(b, r)
        sens.append({"Scenario": label,
                     "Blocking = Tracing": f"{fmt_d(break_even(pc, 2, 1))} (formula {fmt_d(ca)})",
                     "Blocking + tracing = Tracing": f"{fmt_d(break_even(pc, 3, 1))} (formula {fmt_d(cb)})"})
    table2 = pd.DataFrame(sens)
    log(grid(table2))
    save_table(table2, OUT, "table2_sensitivity")

    make_figure(per100, be_a, be_b)
    log.step("Saved to results/experiment1/")
    log.save()
    for f in sorted(os.listdir(OUT)):
        log("  " + f)
    log.save()


def make_figure(per100, be_a, be_b):
    """Revenue per £100 intended against d, with 5-95th percentile bands."""
    figure_style()
    fig, ax = plt.subplots(figsize=(8, 5.2))
    x = D_GRID * 100
    for p, name in enumerate(POLICIES):
        y = per100[:, :, p]
        ax.fill_between(x, np.percentile(y, 5, 0), np.percentile(y, 95, 0), color=COLOURS[p], alpha=0.15, lw=0)
        ax.plot(x, y.mean(0), STYLES[p], color=COLOURS[p], lw=2.2, label=name)
    for d_star, label, off, ha in [(be_a, "Blocking = Tracing\nd = ", (-12, 18), "right"),
                                   (be_b, "Blocking + tracing\n= Tracing, d = ", (8, -40), "left")]:
        ax.plot(d_star * 100, 100 * (1 - R_TRACE), "o", color="black", ms=8, zorder=5)
        ax.annotate(f"{label}{d_star:.0%}", (d_star * 100, 100 * (1 - R_TRACE)), xytext=off,
                    textcoords="offset points", ha=ha, va="center", fontsize=11)
    ax.set(xlabel="Blocked victims who switch channel, d (%)",
           ylabel="Gang revenue per £100 intended (£)", xlim=(0, 100), ylim=(0, 105))
    ax.legend(loc="lower right", frameon=False)
    fig.savefig(os.path.join(OUT, "fig1_policies_vs_d.png")); plt.close(fig)


if __name__ == "__main__":
    main()
