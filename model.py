"""
Shared model for both experiments: parameters, random draws, policy rules,
closed-form checks and output helpers.  See README.md for where every number
comes from and why.  Only numpy, pandas and matplotlib are used.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))

# ----------------------------------------------------------------- parameters
# DATA = taken from a source (checked, see README); ASSUMPTION = chosen by us.
N_ATTACKS = 681            # DATA: Cong et al. (2025), Table A2: 681 attacks
P_PAY = 0.17               # DATA: Cong et al. Table A2: 116 of 681 paid (17%)
P_PAY_RANGE = [0.11, 0.17, 0.33]  # DATA: 11%-33%, Home Office Options Assessment 2025
MEDIAN_R = 35_000          # DATA: Meurs et al. (2023): median ransom PAID, EUR
MEAN_R = 431_002           # DATA: Meurs et al. (2023): mean ransom PAID, EUR
MU = np.log(MEDIAN_R)                           # lognormal: median = exp(mu)
SIGMA = np.sqrt(2 * np.log(MEAN_R / MEDIAN_R))  # mean = exp(mu + sigma^2 / 2)
R_BASE = 0.05              # ASSUMPTION: recovery under the status quo
R_TRACE = 0.25             # ASSUMPTION: recovery with tracing (team design)
R_BEST = 0.85              # best case: Colonial Pipeline, 63.7 of 75 BTC (US DoJ 2021)
B = 0.50                   # ASSUMPTION: share of intended payments blocked
B_RANGE = [0.25, 0.50, 0.75]
D_GRID = np.round(np.arange(0, 1.0001, 0.05), 2)  # ASSUMPTION: d, no data exists
N_RUNS = 100               # Hastings & Sethumadhavan (2025), per team plan
SEED = 42                  # reproducibility

POLICIES = ["Status quo", "Tracing only", "Blocking only", "Blocking + tracing"]
COLOURS = ["#555555", "#0072B2", "#E69F00", "#009E73"]  # Okabe-Ito, colour-blind safe
STYLES = [":", "--", "-", "-."]


# ------------------------------------------------------------------ the model
def draw_runs(p_pay=P_PAY, n_runs=N_RUNS, seed=SEED):
    """Draw each run's random inputs once.  Re-using the same draws for every
    policy and every d (common random numbers) means differences between
    policies come from the policy, not from luck."""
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


def simulate_run(run, d, b=B, r_trace=R_TRACE, r_base=R_BASE):
    """Gang revenue (EUR) under the four policies for one run of 681 attacks.
    Returns (array of 4 revenues, total intended Bitcoin payments)."""
    R = run["R"]
    blocked = run["u_block"] < b                 # share b of payments is blocked
    switched = blocked & (run["u_switch"] < d)   # share d of blocked victims switch
    passed = R[~blocked].sum()                   # payments that still go through
    intended = R.sum()
    revenue = retained_proceeds(intended, passed, R[switched].sum(), r_trace, r_base)
    return revenue, intended


def retained_proceeds(intended, unblocked, switched, r_trace=R_TRACE, r_base=R_BASE):
    """Proceeds under the four policies, in POLICIES order."""
    return np.array([
        (1 - r_base) * intended,
        (1 - r_trace) * intended,
        (1 - r_base) * unblocked + switched,
        (1 - r_trace) * unblocked + switched,
    ])


def sweep(runs, d_values=D_GRID, b=B, r_trace=R_TRACE):
    """Run every run at every d.  Returns arrays (runs x d x policy) of total
    revenue (EUR) and revenue per 100 intended."""
    rev = np.zeros((len(runs), len(d_values), 4))
    per100 = np.zeros_like(rev)
    for i, run in enumerate(runs):
        for j, d in enumerate(d_values):
            rev[i, j], intended = simulate_run(run, d, b, r_trace)
            per100[i, j] = 100 * rev[i, j] / intended
    return rev, per100


def closed_form(d, b=B, r_trace=R_TRACE, r_base=R_BASE):
    """Expected revenue per 100 intended (team formulas, e.g. 47.5 + 50d)."""
    return 100 * np.array([1 - r_base, 1 - r_trace,
                           (1 - b) * (1 - r_base) + b * d,
                           (1 - b) * (1 - r_trace) + b * d])


def closed_form_break_even(b=B, r_trace=R_TRACE, r_base=R_BASE):
    """d where Blocking = Tracing, and where Blocking + tracing = Tracing."""
    a = ((1 - r_trace) - (1 - b) * (1 - r_base)) / b
    return (a if 0 <= a <= 1 else np.nan), 1 - r_trace


def break_even(per100, a, c, d_values=D_GRID):
    """d where mean revenue of policy a equals policy c (linear interpolation)."""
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
    """Save a table as .csv and as a Markdown table (.md) for the report."""
    df.to_csv(os.path.join(folder, name + ".csv"), index=False)
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in df.values]
    with open(os.path.join(folder, name + ".md"), "w") as f:
        f.write("\n".join(lines) + "\n")


def fmt_d(x):
    return "never" if np.isnan(x) else f"{x:.1%}"


def figure_style():
    plt.rcParams.update({"font.size": 13, "axes.labelsize": 14, "legend.fontsize": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e5e5e5", "grid.linewidth": 0.8,
                         "savefig.dpi": 300, "savefig.bbox": "tight"})
