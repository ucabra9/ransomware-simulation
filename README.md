# Ransomware simulation: tracing vs blocking (COMP0255)

**Research question:** Which policy leaves ransomware gangs the least money: tracing, blocking, or both? Does it depend on how many blocked victims pay another way, and who they are?

## Run
```bash
python3 experiment1.py
```
```bash
python3 experiment2.py
```
Each prints its steps and results and saves them in `results/` (figure, tables, `terminal_output.txt`). Needs numpy, pandas and matplotlib.

**20,000-run extension**

```bash
python3 simulation_extension.py
```

This reproduces the seed-42 sweep and runs both experiments on 20,000 batches with seed 2026. It saves the results in `results/extension/`.

| File | Content |
|---|---|
| `model.py` | Shared numbers and rules |
| `experiment1.py` | Experiments 1 + 4 merged |
| `experiment2.py` | Experiment 2 |
| `simulation_extension.py` | Seeded 100-run reproduction and 20,000-run extension |

## Methodology
We use a **Monte Carlo simulation**: we build a simple model of ransomware payments, run it many times with random draws, and average the results. This lets us test policies that have no real-world data yet, such as the UK payment ban.

**Step 1: create the attacks (one run).**
- 681 ransomware attacks, as in Cong et al. (Table A2).
- Each victim pays with a 17% chance. Victims who don't pay add £0 but still count as attacks.
- Each paying victim's ransom is drawn from a **lognormal distribution** (median €35,000, mean €431,002, Meurs et al. 2023). This gives many small ransoms and a few very large ones, as in real data.

**Step 2: apply each policy to the same attacks.**

| Policy | Rule | Gang keeps per £100 |
|---|---|---|
| Status quo | Police recover 5% | £95 |
| Tracing only | Police recover 25% | £75 |
| Blocking only | 50% of payments blocked. A share **d** of the blocked pay another way (gang keeps all, police get nothing); the rest give up. Police recover 5% of the payments that go through. | 47.5 + 50d |
| Blocking + tracing | As blocking, but police recover 25% of the payments that go through | 37.5 + 50d |

Each policy uses exactly the same random attacks, so any difference between policies comes from the policy, not from luck.

**Step 3: measure.** For each policy we calculate the gang's revenue per £100 that victims intended to pay.

**Step 4: repeat and check.**
- **Repeat:** each scenario is run 100 times and averaged.
- **Reproducible:** the random seed is fixed at 42, so anyone who runs the code gets the same numbers.
- **Check:** the averages are compared with the formulas in the table above to confirm the code works.

**Experiments 1 + 4 (merged):** run all four policies with d from 0% to 100% in 5% steps. Find the **break-even points**: the d at which blocking stops beating tracing. Repeat with one input changed at a time: payment rate 11% or 33%, blocked share 25% or 75%, tracing 85%.

**Experiment 2:**
1. **Check:** two blocked victims owe £100 and £900. Compare the case where only the £100 victim switches with the case where only the £900 victim switches.
2. **Population:** using the lognormal population, compare three cases with about 50% of blocked victims switching in each: larger payments **less likely**, **equally likely** or **more likely** to switch. Each victim's chance of switching depends on their ransom size and ranges from 10% to 90%; the average is always 50%. We then compare blocking with tracing.

## Numbers and sources
| Number | Value | Source |
|---|---|---|
| Attacks, share who pay | 681; 17% (116 paid) | Cong et al. (2025), Table A2 |
| Payment rate range | 11%–33% | Home Office (2025), Options Assessment |
| Ransom median and mean | €35,000; €431,002 | Meurs et al. (2023), Table III |
| Best-case tracing | 85% (63.7 of 75 BTC) | US DoJ (2021), Colonial Pipeline |
| Recovery 5% and 25%; blocked share 50%; d; 10–90% switch chance | Assumptions | Team plan (no data exists) |
| Runs per scenario | 100 | Hastings & Sethumadhavan (2025) |

## Results
**Experiments 1 + 4: gang revenue per £100 intended (b = 50%, tracing 25%)**

| d | Status quo | Tracing | Blocking | Blocking + tracing |
|---|---|---|---|---|
| 0% | 95.0 | 75.0 | 50.3 | **39.7** |
| 50% | 95.0 | 75.0 | 74.5 | **63.9** |
| 100% | 95.0 | **75.0** | 97.4 | 86.8 |

- Blocking beats tracing only if fewer than **55%** of blocked victims switch. The simulation gives 51%; the difference from 55% is random noise.
- Blocking + tracing beats tracing only if fewer than **75%** switch.
- With 85% tracing, blocking alone never beats tracing.
- The payment rate does not change which policy wins.

![Figure 1: gang revenue per £100 intended against the share of blocked victims who switch](results/experiment1/fig1_policies_vs_d.png)

**Figure 1.** Gang revenue for every £100 victims intended to pay, as the share of blocked victims who switch (d) rises from 0% to 100%.
- **Flat lines:** the status quo (£95) and tracing (£75) do not depend on d.
- **Rising lines:** both blocking policies earn the gang more as more blocked victims pay another way.
- **Black dots:** where the blocking lines cross tracing. Blocking alone crosses at about 51% (55% by formula); blocking + tracing at about 74% (75% by formula). Below these points blocking leaves the gang less money; above them tracing does.
- **Shaded bands:** the 5th–95th percentile across the 100 runs. They are wide because a few very large ransoms dominate each run.

**Experiment 2 (about 50% of blocked victims switch in every case)**

| Case | Blocked money switching | Blocking | Tracing | Better |
|---|---|---|---|---|
| Larger payments less likely | 17% | 58.2 | 75.0 | Blocking |
| All equally likely | 52% | 74.5 | 75.0 | About equal |
| Larger payments more likely | 82% | 89.3 | 75.0 | Tracing |

The £100 / £900 check gives the same lesson: what matters is the share of **money** that switches, not the share of victims.

![Figure 2: Blocking vs Tracing when different victims switch](results/experiment2/fig1_who_switches.png)

**Figure 2.** Gang revenue per £100 under blocking (orange) and tracing (blue). In all three cases about 50% of blocked victims pay another way; only which victims switch changes. The label above each pair gives the share of blocked money that switches.
- **Larger payments less likely to switch:** only 17% of the money gets through, so blocking leaves the gang less (£58 vs £75).
- **All equally likely:** about half the money gets through, so the two policies are about equal (£74.5 vs £75).
- **Larger payments more likely to switch:** 82% of the money gets through, so tracing leaves the gang less (£89 vs £75).

Large, insured firms pay bigger ransoms, so if they are the ones who find another way to pay, tracing works better.

## 20,000-run extension

The extension uses the original 681 incidents per batch, 17% probability of intending to pay, lognormal ransom distribution, and 5% baseline recovery. Within each seed, all policies, blocking rates, and switching profiles use the same underlying draws. The saved results were run with NumPy 2.5.3, pandas 3.0.6, and Matplotlib 3.11.2.

**Experiment 1** compares all four policies at each switching probability from 0% to 100% in five-percentage-point steps. The estimated crossovers come from linear interpolation between adjacent grid points. For blocking probability `b`, baseline recovery `r_base`, and enhanced recovery `r_trace`, the exact switching thresholds versus tracing alone are `1 - r_base - (r_trace - r_base) / b` for blocking alone and `1 - r_trace` for blocking plus tracing. A crossover is feasible when the resulting probability is between 0% and 100%. At 50% blocking and 25% enhanced recovery, the 20,000-run estimates are 55.1% and 75.0%, respectively. At 85% enhanced recovery, the exact combined-policy threshold is 15%.

**Experiment 2** uses 50% blocking and 25% enhanced recovery. Within each batch, the three profiles give blocked ransoms a switching probability that falls from 90% to 10%, stays at 50%, or rises from 10% to 90% by ransom rank. A sole blocked victim receives a 50% switching probability in all three profiles. The reported switching shares and the retained proceeds per 100 units intended are averages of the respective batch-level ratios. About 50% of blocked victims switch in every profile. Blocking plus tracing leaves the least proceeds when smaller ransoms are more likely to switch or switching is equally likely. Tracing alone leaves the least when larger ransoms are more likely to switch.

- [Experiment 1 full policy sweep (CSV)](results/extension/experiment1_policy_sweep.csv)
- [Experiment 1 estimated and exact crossovers](results/extension/experiment1_crossovers.md)
- [Experiment 2 switching shares and proceeds under all four policies](results/extension/experiment2_switching_profiles.md)

## Limitations
Each limitation below says what we assumed and how it affects the results.

| Limitation | What we assumed | How it affects the results |
|---|---|---|
| **No data on switching** | Nobody knows how many blocked victims would pay another way (d), or which ones. We test every d from 0% to 100%, and three illustrative switching patterns (10–90% chance by ransom size). | We can say *how many* switchers would make a ban fail (55% or 75%), but not whether that will happen. |
| **Recovery rates are guesses** | Police recover 5% today and 25% with tracing. The 85% best case comes from a single case, Colonial Pipeline, where the FBI had the wallet password. | If real tracing recovers more than 25%, tracing looks better than our base case; if less, worse. |
| **Switched money is untraceable** | Payments made another way (e.g. Monero, cash) give the gang 100% and police 0%. | This is the worst case for blocking. If police could recover some switched money, blocking would look better. |
| **Nobody changes behaviour** | Gangs keep the same targets and ransom demands. Victims don't change whether they pay because of the policy. | In reality gangs could demand more, target other victims or move away from Bitcoin altogether. The model can't show this. |
| **Data from different places** | The payment rate (17%) comes from one gang in 2018–2019. The ransom sizes come from Dutch victims in 2019–2022. | They may not describe the same victims, and UK victims could differ. |
| **Random noise** | 100 runs per scenario. A few very large ransoms dominate each run. | Simulated break-even points can be a few points off the formula, e.g. 51% vs 55%. We report both. |

All results hold under our assumptions only; they show what follows from the model, not what will happen in practice.

## AI disclosure
We used generative AI tools to help draft the code, produce the figures, and improve the wording of this report. All code was run and reviewed by team members, and all results, figures and references were checked against the original data and sources.
