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

This reproduces the seed-42 sweep and runs both experiments on 20,000 batches with seed 2026. It saves the results, including the report figure and tables, in `results/extension/`.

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

**Table 1. Baseline payment and recovery rules.** [CSV](results/extension/table1_policy_rules.csv) / [Markdown](results/extension/table1_policy_rules.md)

| Policy | Blocking probability | Recovery on Bitcoin payments |
|---|---:|---:|
| Status quo | 0% | 5% |
| Tracing alone | 0% | 25% |
| Blocking alone | 50% | 5% |
| Blocking plus tracing | 50% | 25% |

If a share `d` of blocked victims pays through another channel, the gang keeps those ransoms in full. The remaining blocked victims abandon payment. Under the baseline assumptions, expected retained proceeds per 100 units intended are `95` for the status quo, `75` for tracing alone, `47.5 + 50d` for blocking alone, and `37.5 + 50d` for blocking plus tracing.

Each policy uses exactly the same random attacks, so any difference between policies comes from the policy, not from luck.

**Step 3: measure.** For each policy we calculate the gang's revenue per £100 that victims intended to pay.

**Step 4: repeat and check.**
- **Repeat:** average retained proceeds across simulation runs.
- **Reproducible:** the original experiments use 100 runs with seed 42. The extension reproduces the seed-42 sweep and runs both experiments on 20,000 batches with seed 2026.
- **Check:** compare simulated averages and crossovers with the exact formulas.

**Experiments 1 + 4 (merged):** run all four policies with d from 0% to 100% in 5% steps. Find the **break-even points**: the d at which blocking stops beating tracing. Repeat with one input changed at a time: payment rate 11% or 33%, blocked share 25% or 75%, tracing 85%.

**Experiment 2:**
1. **Check:** two blocked victims owe £100 and £900. Compare the case where only the £100 victim switches with the case where only the £900 victim switches.
2. **Population:** using the lognormal population, compare three cases with about 50% of blocked victims switching in each: larger payments **less likely**, **equally likely** or **more likely** to switch. Each victim's chance of switching depends on their ransom size and ranges from 10% to 90%; the average is always 50%. The extension compares all four policies across these profiles.

## Numbers and sources
| Number | Value | Source |
|---|---|---|
| Attacks, share who pay | 681; 17% (116 paid) | Cong et al. (2025), Table A2 |
| Payment rate range | 11%–33% | Home Office (2025), Options Assessment |
| Ransom median and mean | €35,000; €431,002 | Meurs et al. (2023), Table III |
| Best-case tracing | 85% (63.7 of 75 BTC) | US DoJ (2021), Colonial Pipeline |
| Recovery 5% and 25%; blocked share 50%; d; 10–90% switch chance | Assumptions | Team plan (no data exists) |
| Original runs per scenario | 100 | Hastings & Sethumadhavan (2025) |

## Results

### Experiment 1 crossover thresholds

![Exact retained proceeds under four policies by the share of blocked victims who switch](results/extension/fig1_exact_retained_proceeds.png)

**Figure 1.** Exact retained proceeds per 100 units of intended ransom under the baseline assumptions.

Blocking alone and tracing alone tie at **55%** switching. Across all four policies, blocking plus tracing leaves the least proceeds below **75%** switching and tracing alone leaves the least above it. The two tie at 75%.

At 50% blocking and 25% enhanced recovery, the 100-run estimates were **50.9%** and **74.3%** for blocking alone and blocking plus tracing against tracing alone. The 20,000-run estimates were **55.1%** and **75.0%**. At 25% blocking, the 100-run simulation missed the blocking-only crossover and the 20,000-run simulation estimated it at **15.2%**, close to the exact **15%**. With 85% enhanced recovery, the exact combined-policy threshold is **15%**, and tracing alone always leaves less than blocking alone. [Saved crossovers](results/extension/experiment1_crossovers.md)

### Experiment 2 switching profiles

**Table 2. Retained proceeds per 100 units of intended ransom, averaged over 20,000 runs.** [CSV](results/extension/table2_retained_proceeds.csv) / [Markdown](results/extension/table2_retained_proceeds.md)

| Likely switchers | Blocked value paid | Status quo | Tracing alone | Blocking alone | Blocking + tracing |
|---|---:|---:|---:|---:|---:|
| Smaller ransoms | 16.3% | 95.0 | 75.0 | 55.3 | **45.3** |
| Equally likely | 50.0% | 95.0 | 75.0 | 72.4 | **62.5** |
| Larger ransoms | 83.7% | 95.0 | **75.0** | 89.7 | 79.7 |

About half of blocked victims switch in every profile. Bold values mark the lowest proceeds in each row. [Complete switching profile results](results/extension/experiment2_switching_profiles.md)

### Original 100-run results

- Experiment 1 compares all four policies across the switching grid. [Policy table](results/experiment1/table1_policy_results.md) / [Sensitivity table](results/experiment1/table2_sensitivity.md) / [Simulation figure](results/experiment1/fig1_policies_vs_d.png)
- Experiment 2 compares blocking with tracing across the three switching profiles. [Switching table](results/experiment2/table3_who_switches.md) / [Simulation figure](results/experiment2/fig1_who_switches.png)

## 20,000-run extension

The extension uses the original 681 incidents per batch, 17% probability of intending to pay, lognormal ransom distribution, and 5% baseline recovery. Within each seed, all policies, blocking rates, and switching profiles use the same underlying draws. The saved results were run with NumPy 2.5.3, pandas 3.0.6, and Matplotlib 3.11.2.

**Experiment 1** compares all four policies at each switching probability from 0% to 100% in five-percentage-point steps. The estimated crossovers come from linear interpolation between adjacent grid points. For blocking probability `b`, baseline recovery `r_base`, and enhanced recovery `r_trace`, the exact switching thresholds versus tracing alone are `1 - r_base - (r_trace - r_base) / b` for blocking alone and `1 - r_trace` for blocking plus tracing. A crossover is feasible when the resulting probability is between 0% and 100%.

**Experiment 2** uses 50% blocking and 25% enhanced recovery. Within each batch, the three profiles give blocked ransoms a switching probability that falls from 90% to 10%, stays at 50%, or rises from 10% to 90% by ransom rank. A sole blocked victim receives a 50% switching probability in all three profiles. The reported switching shares and the retained proceeds per 100 units intended are averages of the respective batch-level ratios.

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
| **Random noise** | The original simulations use 100 runs per scenario. A few very large ransoms dominate each run. | Simulated break-even points can be a few points off the formula, e.g. 51% vs 55%. We report both. |

All results hold under our assumptions only; they show what follows from the model, not what will happen in practice.

## AI disclosure
We used generative AI tools to help draft the code, produce the figures, and improve the wording of this report. All code was run and reviewed by team members, and all results, figures and references were checked against the original data and sources.
