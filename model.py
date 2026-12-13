"""
Shared model: parameters, random draws, policy rules, exact formulas and output
helpers.  See README.md for where every number comes from and why.
Only numpy, pandas and matplotlib are used.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------- parameters
# DATA = taken from a source (see README); ASSUMPTION = chosen by the team.
N_ATTACKS = 681            # DATA: Cong et al. (2025), Table A2: 681 attacks
P_PAY = 0.17               # DATA: Cong et al. (2025), Table A2: 116 of 681 paid
MEDIAN_R = 35_000          # DATA: Meurs et al. (2023): median ransom paid, EUR
MEAN_R = 431_002           # DATA: Meurs et al. (2023): mean ransom paid, EUR
MU = np.log(MEDIAN_R)                           # lognormal: median = exp(mu)
SIGMA = np.sqrt(2 * np.log(MEAN_R / MEDIAN_R))  # mean = exp(mu + sigma^2 / 2)

R_BASE = 0.05              # ASSUMPTION: Bitcoin recovery under the status quo
R_TRACE = 0.25             # ASSUMPTION: Bitcoin recovery with enhanced tracing
R_BEST = 0.85              # DATA: best case, Colonial Pipeline 63.7 of 75 BTC (US DoJ 2021)
B = 0.50                   # ASSUMPTION: blocking probability
B_RANGE = [0.25, 0.50, 0.75]
D_GRID = np.round(np.arange(0, 1.0001, 0.05), 2)  # switching probability 0-100%

# Experiment 2: switching chance by ransom rank, averaging 50% in every case
SHARE = 0.50               # ASSUMPTION: average switching probability
TILT = 0.80                # ASSUMPTION (illustrative): chance runs from 10% to 90%
CASES = {"Larger payments less likely to switch": -TILT,
         "All equally likely to switch": 0.0,
         "Larger payments more likely to switch": +TILT}

N_RUNS, SEED = 100, 42                # original runs (Hastings & Sethumadhavan 2025)
N_RUNS_LARGE, SEED_LARGE = 20_000, 2026  # larger check of the exact thresholds

POLICIES = ["Status quo", "Tracing only", "Blocking only", "Blocking + tracing"]
COLOURS = ["#555555", "#0072B2", "#E69F00", "#009E73"]  # Okabe-Ito, colour-blind safe
STYLES = [":", "--", "-", "-."]


# ------------------------------------------------------------------ the model
def draw_runs(p_pay=P_PAY, n_runs=N_RUNS, seed=SEED):
    """Draw each run's random inputs once.  The same draws are reused for every
    policy, blocking rate and switching level, so differences between policies
    come from the policy, not from luck."""
    rng = np.random.default_rng(seed)
    runs = []
    for _ in range(n_runs):
        u_pay = rng.random(N_ATTACKS)                  # does this victim pay?
        ransom = rng.lognormal(MU, SIGMA, N_ATTACKS)   # how much (EUR)
        u_block = rng.random(N_ATTACKS)                # is the payment blocked?
        u_switch = rng.random(N_ATTACKS)               # does a blocked victim switch?
        pays = u_pay < p_pay          # non-payers add 0 but still count as incidents
        runs.append({"R": ransom[pays], "u_block": u_block[pays], "u_switch": u_switch[pays]})
    return runs


def retained_proceeds(intended, unblocked, switched, r_trace=R_TRACE, r_base=R_BASE):
    """Money the gang keeps under the four policies, in POLICIES order.
    Switched payments: gang keeps 100%, police 0%.  Abandoned: nobody gets anything."""
    return np.array([
        (1 - r_base) * intended,
        (1 - r_trace) * intended,
        (1 - r_base) * unblocked + switched,
        (1 - r_trace) * unblocked + switched,
    ])


def sweep(runs, d_values=D_GRID, b=B, r_trace=R_TRACE):
    """Experiment 1: every run at every switching probability d.
    Returns retained proceeds per 100 intended, shape (runs, d, policy)."""
    per100 = np.zeros((len(runs), len(d_values), len(POLICIES)))
    for i, run in enumerate(runs):
        R = run["R"]
        blocked = run["u_block"] < b
        unblocked, intended = R[~blocked].sum(), R.sum()
        for j, d in enumerate(d_values):
            switched = R[blocked & (run["u_switch"] < d)].sum()
            per100[i, j] = 100 * retained_proceeds(intended, unblocked, switched, r_trace) / intended
    return per100


def switch_probability(Rb, tilt, share=SHARE):
    """Experiment 2: switching probability for each blocked ransom, by its rank
    (0 = smallest, 1 = largest).  Averages `share`, so only WHO switches changes."""
    if len(Rb) <= 1:
        return np.full(len(Rb), share)
    rank = np.argsort(np.argsort(Rb)) / (len(Rb) - 1)
    return share + tilt * (rank - 0.5)


def summarize_profiles(runs, b=B, r_trace=R_TRACE):
    """Experiment 2: for each switching profile, the mean share of blocked victims
    who switch, the mean share of blocked value paid elsewhere, and the mean
    retained proceeds per 100 intended under the four policies."""
    switching = np.full((len(runs), len(CASES), 2), np.nan)
    proceeds = np.full((len(runs), len(CASES), len(POLICIES)), np.nan)
    for i, run in enumerate(runs):
        R = run["R"]
        if not R.size:
            continue
        blocked = run["u_block"] < b
        Rb, draws = R[blocked], run["u_switch"][blocked]
        intended, unblocked = R.sum(), R[~blocked].sum()
        for j, tilt in enumerate(CASES.values()):
            switched = draws < switch_probability(Rb, tilt)
            switched_value = Rb[switched].sum()
            if Rb.size:
                switching[i, j] = switched.mean(), switched_value / Rb.sum()
            proceeds[i, j] = 100 * retained_proceeds(intended, unblocked, switched_value, r_trace) / intended
    # Runs with nothing blocked have no switching share, so they are skipped there.
    return {case: (*shares, means) for case, shares, means in
            zip(CASES, np.nanmean(switching, axis=0), np.nanmean(proceeds, axis=0))}


# ------------------------------------------------------------- exact formulas
def closed_form(d, b=B, r_trace=R_TRACE, r_base=R_BASE):
    """Expected retained proceeds per 100 intended (e.g. 47.5 + 50d)."""
    return 100 * np.array([1 - r_base, 1 - r_trace,
                           (1 - b) * (1 - r_base) + b * d,
                           (1 - b) * (1 - r_trace) + b * d])


def closed_form_break_even(b=B, r_trace=R_TRACE, r_base=R_BASE):
    """Exact switching thresholds against tracing only:
    blocking only = 1 - r_base - (r_trace - r_base) / b;  blocking + tracing = 1 - r_trace.
    NaN when the threshold falls outside 0-100%."""
    a = 1 - r_base - (r_trace - r_base) / b
    return (a if 0 <= a <= 1 else np.nan), 1 - r_trace


def break_even(per100, a, c, d_values=D_GRID):
    """Simulated threshold: d where the mean proceeds of policy a equal those of
    policy c, by linear interpolation between grid points.  NaN if they never cross."""
    diff = per100[:, :, a].mean(0) - per100[:, :, c].mean(0)
    for k in range(len(d_values) - 1):
        if diff[k] == 0:
            return d_values[k]
        if diff[k] * diff[k + 1] < 0:
            return d_values[k] - diff[k] * (d_values[k+1] - d_values[k]) / (diff[k+1] - diff[k])
    return d_values[-1] if diff[-1] == 0 else np.nan


# ------------------------------------------------------------------- outputs
class Log:
    """Print to the terminal and keep a copy in terminal_output.txt."""
    def __init__(self, folder):
        os.makedirs(folder, exist_ok=True)
        self.folder, self.lines = folder, []

    def __call__(self, text=""):
        print(text)
        self.lines.append(str(text))

    def step(self, title):
        self("\n" + "=" * 78 + f"\n{title}\n" + "=" * 78)

    def save(self):
        with open(os.path.join(self.folder, "terminal_output.txt"), "w") as f:
            f.write("\n".join(self.lines) + "\n")


def grid(df):
    """Format a table for the terminal with lines around every row and column."""
    cols = [str(c) for c in df.columns]
    rows = [[str(v) for v in r] for r in df.values]
    w = [max(len(c), *(len(r[i]) for r in rows)) for i, c in enumerate(cols)]
    line = "+" + "+".join("-" * (x + 2) for x in w) + "+"
    fmt = lambda cells: "| " + " | ".join(c.ljust(x) for c, x in zip(cells, w)) + " |"
    out = [line, fmt(cols), line.replace("-", "=")]
    for r in rows:
        out += [fmt(r), line]
    return "\n".join(out)


def save_table(df, folder, name):
    """Save a table as .csv and as a Markdown table (.md)."""
    df.to_csv(os.path.join(folder, name + ".csv"), index=False, lineterminator="\n")
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.values]
    with open(os.path.join(folder, name + ".md"), "w") as f:
        f.write("\n".join(lines) + "\n")


def fmt_d(x):
    return "no crossover" if np.isnan(x) else f"{x:.1%}"


def figure_style():
    plt.rcParams.update({"font.size": 13, "axes.labelsize": 14, "legend.fontsize": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e5e5e5", "grid.linewidth": 0.8,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
