"""
EXPERIMENT 2: does it matter WHO switches?  (team plan method)
1. Verify with two blocked victims (£100 and £900).
2. In the lognormal population, compare three cases: larger payments are LESS,
   EQUALLY or MORE likely to switch, keeping about 50% of blocked victims
   switching in every case.

Run:  python3 experiment2.py      -> results/experiment2/
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from model import *

OUT = os.path.join(HERE, "results", "experiment2")
log = Log(OUT)
SHARE = 0.5   # about 50% of blocked victims switch in every case
TILT = 0.8    # ASSUMPTION: switch chance runs from 10% (smallest) to 90% (largest ransom)
CASES = {"Larger payments less likely to switch": -TILT,
         "All equally likely to switch": 0.0,
         "Larger payments more likely to switch": +TILT}


def switch_probability(Rb, tilt, share=SHARE):
    """Switch chance for each blocked victim: share + tilt * (rank - 0.5), where
    rank goes from 0 (smallest ransom) to 1 (largest).  It averages `share` in
    every case, so only WHO switches changes, not how many."""
    rank = np.argsort(np.argsort(Rb)) / max(len(Rb) - 1, 1)
    return share + tilt * (rank - 0.5)


def main():
    log("EXPERIMENT 2: Does it matter WHO switches to another payment channel?")

    log.step("STEP 1  Verify with two blocked victims: £100 and £900")
    tracing = (1 - R_TRACE) * 1000
    log(f"Tracing: both pay, police recover {R_TRACE:.0%} -> gang keeps £{tracing:,.0f}")
    for amount in [100, 900]:
        win = "Blocking" if amount < tracing else "Tracing"
        log(f"Blocking, only the £{amount} victim switches -> gang gets £{amount} -> {win} is better")
    log("-> In both cases 50% of victims switch, but the answer flips.")

    log.step("STEP 2  Population: three cases, about 50% of blocked victims switch in each")
    log(f"b = {B:.0%}, p_pay = {P_PAY:.0%}, lognormal ransoms, r_base = {R_BASE:.0%}, "
        f"r_trace = {R_TRACE:.0%}, {N_RUNS} runs, seed {SEED}.")
    trace100 = 100 * (1 - R_TRACE)
    rows, results = [], {}
    for case, tilt in CASES.items():
        s = []
        for run in draw_runs():
            R = run["R"]
            blocked = run["u_block"] < B
            Rb = R[blocked]
            switched = run["u_switch"][blocked] < switch_probability(Rb, tilt)
            block_rev = (1 - R_BASE) * R[~blocked].sum() + Rb[switched].sum()
            s.append([switched.mean(), Rb[switched].sum() / Rb.sum(), 100 * block_rev / R.sum()])
        victims, money, blocking = np.array(s).mean(0)
        results[case] = (money, blocking)
        better = "about equal" if abs(blocking - trace100) < 2 else ("Blocking" if blocking < trace100 else "Tracing")
        rows.append({"Case": case, "Blocked victims switching": f"{victims:.0%}",
                     "Blocked money switching": f"{money:.0%}",
                     "Blocking (per £100)": f"{blocking:.1f}", "Tracing (per £100)": f"{trace100:.1f}",
                     "Less money for gang": better})
    table3 = pd.DataFrame(rows)
    log(grid(table3))
    save_table(table3, OUT, "table3_who_switches")
    log("-> The share of victims switching is the same; the share of MONEY switching decides the answer.")

    make_figure(results, trace100)
    log.step("Saved to results/experiment2/")
    log.save()
    for f in sorted(os.listdir(OUT)):
        log("  " + f)
    log.save()


def make_figure(results, trace100):
    """Blocking vs Tracing per case, with the share of blocked money switching above each pair."""
    figure_style()
    fig, ax = plt.subplots(figsize=(8, 5.2))
    pos, w = np.arange(3), 0.36
    blk = [results[c][1] for c in CASES]
    ax.bar(pos - w/2 - 0.01, blk, w, color=COLOURS[2], label="Blocking only")
    ax.bar(pos + w/2 + 0.01, [trace100] * 3, w, color=COLOURS[1], label="Tracing only")
    for i, c in enumerate(CASES):
        ax.text(pos[i], max(blk[i], trace100) + 3, f"{results[c][0]:.0%} of blocked\nmoney switches",
                ha="center", fontsize=11)
    ax.set_xticks(pos, ["Larger payments\nless likely", "All equally\nlikely", "Larger payments\nmore likely"])
    ax.set(xlabel="Which blocked victims switch (about 50% switch in every case)",
           ylabel="Gang revenue per £100 intended (£)", ylim=(0, 115))
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", frameon=False, ncol=2)
    fig.savefig(os.path.join(OUT, "fig1_who_switches.png")); plt.close(fig)


if __name__ == "__main__":
    main()
