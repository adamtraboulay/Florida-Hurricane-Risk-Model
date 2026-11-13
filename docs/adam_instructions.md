# Adam's instructions

Updated November 12, 2026. Adam is Teammate 1: all frontend work and the loss/simulation half of the backend. Zach owns data, geography, exposure and hazard. This is a task guide, not a claim that the listed modules exist.

Read [the model contract](model_contract.md) first and coordinate with [Zach's guide](zach_instructions.md). The contract controls modeling choices. Agree on changes together rather than silently changing assumptions.

## Start with the existing work

The repository already has `notebooks/01_synthetic_lab.ipynb` and `requirements-lock.txt`. The `src/flrisk/` and `tests/` folders are empty as of this review. Keep the notebook as a learning example while extracting reusable functions.

From the repository root, activate your own environment with `source .venv/bin/activate`. If setting up a new checkout, create it with `python3 -m venv .venv`, activate it, then run `python -m pip install -r requirements-lock.txt`. Do not commit the environment. Run the notebook from a fresh kernel, top to bottom, before moving its calculations.

## 1. Extract and verify the loss engine

Create `src/flrisk/__init__.py`, `financial.py`, `vulnerability.py`, and `losses.py`.

- `vulnerability.py`: map wind in m/s and construction class to deterministic damage ratios. Begin with clearly labeled invented curves; reject unknown classes and nonfinite input. Ratios must be bounded in [0, 1] and nondecreasing with wind.
- `financial.py`: implement `min(max(damage - deductible, 0), payout_cap)` for each building. Validate nonnegative, finite amounts.
- `losses.py`: join policies and exposure by `asset_id`; align winds by explicit IDs. Multiply per-building damage and payout by building count only after applying terms. Aggregate by event and county, then by portfolio.
- Return both ground-up and insured losses. Never infer insurance terms from the county total.

Create `tests/test_financial.py` and `tests/test_losses.py`. With deductible 8 and cap 25, damages [0, 8, 9, 40] must produce [0, 0, 1, 25]. Reproduce the notebook's event payouts: $24M, $70.5M and $269M. Check county sums against portfolio totals.

**Notebook note:** its explanation says the cap bites in the third event, but the displayed inputs do not reach any cap. Use the separate boundary example above to test cap behavior; correct that explanation when working on the notebook.

## 2. Build annual simulation and metrics

Create `simulation.py`, `metrics.py`, `tests/test_simulation.py`, and `tests/test_metrics.py`.

1. Accept event losses, annual rates, number of simulated years and a seed as inputs. Do not hard-code the historical denominator.
2. Draw independent Poisson counts with shape `(year, event)` using a local NumPy generator.
3. Annual totals multiply losses by counts. Annual maximum uses losses of types with count > 0; do not multiply a single-event maximum by its occurrence count. An empty year has total and maximum zero. Handle an empty catalog explicitly.
4. Reuse the same event draws for all counties and both loss types. Compute statewide event losses before finding statewide annual maxima; county maxima may come from different storms and cannot simply be summed.
5. Add whole-year bootstrap sampling using Zach's complete year table, including empty years.
6. Calculate AAL, strict `>` AEP/OEP and annual quantiles using `inverted_cdf`. Retain zero-loss years.

The notebook's rates [.30, .10, .03] give exact AAL $22.32M. Keep those fixture rates separate from historical rates of 1/T per catalog event. For 1980-2025, T=46. Check Monte Carlo error against the compound-Poisson variance, not an arbitrary exact equality. Verify AEP >= OEP and deterministic replay with a fixed seed/configuration.

## 3. Save runs and connect the backend

Create `run.py` and `io.py`; agree on package execution setup before documenting an executable command. Store outputs in a new `outputs/<run_id>/` folder without overwriting earlier runs.

Save event/county losses, annual portfolio and county outcomes, summary metrics, exceedance curves and metadata. Metadata includes seed, configuration, source hashes, code version, software versions, reference year, quantile method and synthetic labels.

Use the input schema in Zach's guide. Reject duplicate keys, missing joins and incomplete event/asset coverage. Reordering input rows must not change results.

Put settings in `configs/baseline.json`: study years, simulation size, seed, sampling mode, curve version and policy assumptions. For a first integration run, use 1,000 simulated years; increase only after checking outputs. Keep construction-cost adjustments separate from policy amounts.

## 4. Build all frontend screens

Choose the framework together, then own its implementation. Start from a sample results file while Zach develops the inputs. Keep calculations in the Python model, not duplicated in frontend code.

- County map: county name, ground-up/insured choice, metric, units and reference year.
- County detail: AAL, annual loss distribution and AEP/OEP curves from the same run.
- Scenario controls: deductible, cap and supported construction assumptions; show which run/settings the results represent.
- Run states: loading, success, validation error and failure. Do not show old results as if they came from newly changed settings.
- Downloads: result tables and metadata. Show synthetic-data and wind-only scope labels.

Begin with saved-result loading; add a web API only if the chosen architecture needs it. For scenario comparisons, reuse event draws to reduce sampling noise. Recompute payouts when policy terms change and damage when vulnerability changes.

## First handoff and completion checks

Your first handoff to Zach is a tested per-building payout function, the notebook payout benchmark and a sample result structure for the UI. Ask Zach for the two-event fixture described in his guide; you can use the existing notebook independently while waiting.

Before merging: run relevant tests, record expected versus actual results, document assumptions, and ask Zach to review. Your tasks are ready for integration when the same fixture reaches event losses, annual outputs and a dashboard without manual number edits. Passing synthetic checks does not validate real Florida risk.

Both people own integration and model-contract decisions. Use small branches and explain changes in pull requests. Backend scope is roughly split in half; your additional frontend work makes your overall workload larger.
