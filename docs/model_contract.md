# Model Contract

Version 0 - 2026-10-22

# Project goal

I want to estimate the distribution of annual residential building losses
from tropical-cyclone wind for a specified Florida property portfolio.

The model will calculate:
- Ground-up loss: building damage before insurance terms.
- Insured loss: the amount paid after applying the modeled deductible
  and payout cap.

The first version is a learning model. Some inputs and relationships are
synthetic, so its results should not be interpreted as actual Florida
insurance risk.

# 1. Geography

The model covers Florida, including the Keys. Results will be reported
by county using five-digit FIPS codes stored as strings.

Wind will be calculated at multiple locations within each county.
Each location will represent a specified number of buildings, separated
by construction class and replacement value.

The building counts and replacement values assigned to these locations
must add up to the county totals.

**Why:** A single county-center location could miss large differences
in wind exposure across the county.

**Status:** Location allocation is assumed until supported by better data.

# 2. Which storms are included

One event is one HURDAT2 storm, identified by its `storm_id`.

I will include storms with tropical storm (TS) or hurricane (HU) status
while passing within 500 km of Florida's land area. A storm inside
Florida has a distance of zero.

For screening, I will check the track segments between observations,
not just the recorded positions. Each segment will use the status at
its starting observation until the next observation.

This rule excludes storms that only pass near Florida as tropical
depressions, subtropical systems, or post-tropical systems.

For each selected storm, I will retain its full track. In v0, loss
calculations will use only the portions classified as TS or HU.

**Why:** Tropical storms can cause wind damage, and storms can affect
Florida without making landfall.

**Status:** The 500 km buffer and status rule are modeling assumptions.

**Check:** Compare results using 300, 500, and 700 km buffers. The buffer
is a screening choice, not a physical limit on damaging wind. I will
not remove a selected storm just because it produces zero modeled loss.

# 3. Historical window

The baseline uses complete calendar years from 1980 through 2025,
giving 46 years.

Each storm is assigned to the year of its first observation. Years
with no qualifying storms stay in the dataset as zero-count years.

The incomplete 2026 season is excluded.

**Why:** Annual frequency needs a denominator that includes quiet years,
not just years with storms.

**Status:** The historical window is an assumption.

**Check:** Repeat the analysis using 1995–2025 to see how much the
chosen window changes the results. Document differences in data
availability and observation quality.

# 4. Property inventory

The target inventory represents residential buildings in 2025.
Every historical storm is applied to this same inventory.

For development, I will use the synthetic teaching portfolio and label
it clearly. I will not describe it as an observed Florida inventory.

Replacement value means the cost to rebuild the building. It does not
include land value and is not the property's market sale price.

If I use Census housing data, I will document how housing units are
converted into buildings rather than assuming they are interchangeable.

**Why:** I want to estimate losses for a fixed portfolio, rather than
reconstruct the properties that existed when each historical storm hit.

**Status:** Synthetic until a documented inventory is added.

# 5. Dollar basis

Building replacement values and modeled damage will be expressed
in 2025 USD.

Costs from other years will be adjusted using a documented residential
construction-cost index, preferably one relevant to Florida:

    cost_2025 = original_cost * index_2025 / index_original_year

Deductibles and payout caps will be specified separately in nominal
2025 USD. They will not automatically increase with construction costs.

**Why:** Building repair costs depend on construction labor and materials.
Insurance coverage does not necessarily increase at the same rate.

**Status:** The dollar basis is fixed; the specific index is still TBD.

# 6. Wind units and definition

The initial hazard model uses one-minute sustained wind at 10 meters
with unobstructed exposure, expressed in meters per second.

HURDAT2 wind speeds will be converted from knots:

    wind_mps = wind_knots * 0.514444

This is a unit conversion, not a model assumption.

The vulnerability curves must use a compatible wind definition.
If I later use curves based on three-second gusts or different terrain,
I will document the required conversion or change the hazard model.

**Why:** Using incompatible wind measurements could create large
damage errors even if the code runs correctly.

**Status:** Source-defined wind convention with a deterministic
unit conversion. Local wind estimates are modeled, not observed.

# 7. Wind-field model and missing storm size

Version 0 uses the guide's diagnostic radial wind profile. It is a
simplified teaching model, not a calibrated hurricane wind model.

Missing radius-of-maximum-wind values will never be treated as zero.

For synthetic testing, I can use a clearly labeled assumed radius.
Before interpreting historical loss runs, I must choose and document
a method for handling missing storm size and test its effect on losses.

**Why:** Storm size affects which buildings experience strong winds.
Missing size data cannot be fixed just by running more simulations.

**Status:** Synthetic wind model; historical size treatment unresolved.

# 8. Building vulnerability

Version 0 uses invented damage curves for different construction classes.
Damage ratios must stay between 0 and 1 and must not decrease as wind
speed increases.

Building damage is calculated as:

    ground_up_loss = replacement_value * damage_ratio

For v0, damage is deterministic given wind speed and construction class.
The mean damage ratio from the curve is treated as a fixed damage ratio.

This leaves out variation in damage between otherwise similar buildings.
Applying insurance terms to mean damage is not generally the same as
averaging payouts over uncertain damage.

**Why:** This keeps the first implementation understandable while making
the simplification clear.

**Status:** Synthetic. Replace with a documented, compatible
vulnerability source before interpreting results as actual risk.

# 9. Insurance terms

Version 0 uses a generic per-occurrence deductible and payout cap:

    insured_loss = min(
        max(ground_up_loss - deductible, 0),
        payout_cap
    )

The payout cap applies after the deductible.

Insurance terms are applied per building before multiplying by the
number of buildings represented at a location.

Buildings are assumed to be fully restored between events. The model
does not track unfinished repairs or damage carried into later storms.

Florida calendar-year hurricane deductible rules are a later extension.
The v0 contract is not intended to reproduce an actual Florida policy.

**Why:** Simple occurrence terms let me test the loss calculations before
adding policy-year state and more detailed coverage rules.

**Status:** Synthetic contract assumptions.

## 10. Excluded hazards and coverages

Version 0 excludes:
- Storm surge.
- Rainfall and inland flooding.
- Tornado damage.
- Contents.
- Additional living expenses.
- Commercial property.

Only residential building damage from the modeled tropical-cyclone
wind field is included.

**Why:** Each additional hazard or coverage needs its own data,
assumptions, and validation.

**Status:** Deliberate scope choice.

# 11. Monte Carlo simulation

For the baseline, each qualifying historical storm has an annual
occurrence rate of:

    annual_event_rate = 1 / 46

For each simulated year, I will draw an independent Poisson occurrence
count for each storm. A storm can occur zero times, once, or more than
once in a simulated year.

I will then calculate:
- Annual aggregate loss: the sum of all event losses in that year.
- Annual maximum event loss: the largest single event loss in that year.

Years with no losses will be retained.

This method assumes independent event counts and allows combinations
that did not occur together in the historical record. It reuses
historical storm characteristics rather than creating new storm shapes
or intensities.

As a separate comparison, I will resample complete historical years,
including zero-event years. This preserves the groups of storms that
occurred together in those years.

**Why:** Comparing these methods helps show how sampling assumptions
affect annual losses and extreme outcomes.

**Status:** Assumed sampling model.

# 12. Meaning of a simulated year

One simulated year represents a possible annual outcome under the chosen
historical baseline, applied to the fixed 2025 inventory and contract.

It is not:
- A forecast for a particular calendar year.
- A reconstruction of historical insurance payouts.
- Evidence that the same conditions will continue in the future.

The historical baseline treats 1980–2025 as one stationary period for
sampling purposes. This is a simplifying assumption, not a claim that
the climate was unchanged.

Future-climate scenarios are outside the scope of v0.

# 13. Outputs

I will report ground-up and insured results separately.

The main outputs are:
- Average annual loss (AAL).
- Aggregate exceedance probability (AEP).
- Occurrence exceedance probability (OEP).
- Annual aggregate-loss quantiles.

AEP measures the probability that the annual total exceeds a threshold.
OEP measures the probability that the largest event in the year exceeds
a threshold.

Exceedance uses a strict greater-than comparison:

    loss > threshold

Annual-loss quantiles will use NumPy's `inverted_cdf` method.

Every simulated year, including zero-loss years, will be stored.
County losses will be calculated within the same simulated years so
that the effect of a storm across counties is preserved.

County quantiles will not be added together to estimate a statewide
quantile. Statewide totals must be calculated before taking quantiles.

# 14. Validation and checks

I will check that:
- Allocated exposure matches county totals.
- County losses add up to portfolio losses.
- Ground-up and insured losses are nonnegative.
- Insured loss does not exceed ground-up loss or the payout cap.
- Zero-count years are preserved.
- AEP is at least as large as OEP at the same threshold.
- Simple examples match calculations done by hand.
- Results become more stable as the simulation size increases.

Passing these checks shows that the code follows the intended rules.
It does not prove that the model represents real hurricane risk.

Before making that claim, I will need to:
- Compare modeled wind with compatible observations.
- Justify the exposure data and vulnerability relationships.
- Compare losses with observations covering similar properties,
  hazards, and insurance terms.
- Keep complete storms or years separate for validation rather than
  randomly splitting individual observations from the same storm.

# 15. Reproducibility

Each run will save:
- Input sources, versions, and file hashes.
- Model settings and code version.
- Random seed and number of simulated years.
- Software versions.
- Event and annual loss tables.
- Summary metrics.
- Assumptions and known limitations.

Raw downloads will remain unchanged. Cleaned data and outputs will be
saved separately.

**Why:** I want to be able to explain and reproduce a result later.

# Open questions

- Which residential construction-cost index should I use?
- How will I allocate buildings within counties?
- Which published wind-field model should replace the diagnostic model?
- How should missing storm-size measurements be handled?
- Which vulnerability source fits the chosen wind convention?
- What real exposure and loss data can I use for validation?
