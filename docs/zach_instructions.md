# Zach's instructions

Updated November 12, 2026. Zach is Teammate 2: storm data, geography, exposure and wind modeling. Adam owns the frontend, vulnerability, financial terms, annual simulation and results.

Start with [the model contract](model_contract.md) and [Adam's guide](adam_instructions.md). Read `notebooks/01_synthetic_lab.ipynb` to understand the downstream inputs. Proposed modules below are work to create; `src/flrisk/` is currently empty.

## 1. Prepare a small shared fixture first

Create explicitly synthetic inputs in `tests/fixtures/`: two invented storms, three asset locations across two counties, and a four-year calendar with one storm in each of two years and two empty years. Supply six event/asset wind rows, including genuine zero winds if appropriate. Do not use missing values as zero.

Agree with Adam on this schema before independent coding. CSV is sufficient for the small fixture; choose production storage later.

| Table | Columns and meaning |
| --- | --- |
| events | `event_id` unique string, `source_year` integer |
| years | `source_year` unique integer; every study year, including empty years |
| exposure | `asset_id` unique string, `county_fips` five-digit string, `latitude`, `longitude`, `construction_class`, `building_count`, `replacement_value_per_building_usd` |
| event_wind | `event_id`, `asset_id`, `peak_wind_mps`; unique pair, one row per event/asset pair for v0 |
| policies (Adam supplies) | `asset_id`, `deductible_usd`, `payout_cap_usd`; per-building terms |

Use geographic latitude/longitude in degrees (WGS84), one-minute sustained wind at 10 m in m/s under the contract's exposure convention, and 2025 USD. Counts are positive integers for this initial cohort representation. All required numeric inputs must be finite; missing hazard values must be resolved or rejected before handoff. Document any future use of fractional allocation weights jointly.

The fixture has T=4, so each event's historical-resampling rate is 1/4 per year. This is different from both the existing notebook's invented rates and the real catalog's 1/46 rates.

## 2. Build the storm catalog

Create `src/flrisk/catalog.py` and `tests/test_catalog.py`.

1. Save original downloads under `data/raw/` without editing them. Record exact source URL, download time, file hash, coverage and units in a manifest. Check the publisher's current format documentation before implementing fields.
2. Parse headers separately from observations. Retain storm ID, UTC time, coordinates, status, maximum wind, pressure, threshold wind radii and radius of maximum wind as distinct fields.
3. Normalize hemisphere signs, missing-value sentinels and units. Missing and zero are different. Keep the raw source for traceability.
4. Validate declared record counts, chronology and duplicate storm/time records. Assign each event to its first observation year.
5. Restrict the study to 1980-2025 and preserve a full 46-year calendar. Retain full tracks for selected storms, even though screening and loss calculations use the contract's TS/HU portions.

Test a short known record, missing size, west-longitude signs, truncated storms, duplicate observations and a calendar with empty years. Store normalized tables under `data/processed/`.

## 3. Implement geography and event screening

Create `geography.py` and `tests/test_geography.py`.

- Load documented Florida land geometry, including the Keys, and county geometry with string FIPS codes.
- Select TS/HU track segments within 500 km of Florida land. Use the starting observation's status until the next observation, as specified in the contract.
- Evaluate between fixes, not just endpoints. Use geodesic distances or a justified method with a documented approximation tolerance; do not treat longitude/latitude degrees as kilometers.
- Test a track inside Florida (distance zero), a bypassing track, a segment whose endpoints are outside but which passes through the buffer, and the Keys.
- Compare 300/500/700 km screens. Save selected event IDs and inclusion reasons. Do not remove an eligible storm because the current portfolio has zero modeled loss.

## 4. Build exposure data

Create `exposure.py` and `tests/test_exposure.py`.

Start with the fixture, then document any real inventory source. Allocate multiple locations per county and assign construction classes, building counts and replacement values. Reconcile counts and replacement totals to the source county inventory.

Housing units are not automatically buildings, and sale prices are not replacement costs. Record conversion/allocation assumptions. Keep inventory fixed at the agreed 2025 reference year. Propose a construction-cost index and document its application with Adam; do not inflate policy terms automatically.

Test unique IDs, valid coordinate ranges, five-digit Florida FIPS, positive counts/values and county reconciliation. Check that chosen class names match Adam's vulnerability classes.

## 5. Calculate local event winds

Create `hazard.py` and `tests/test_hazard.py`.

1. Implement and document the diagnostic radial model used for learning. Label it synthetic; do not present it as calibrated.
2. Convert wind and radius units explicitly. Keep threshold wind radii separate from radius of maximum wind.
3. Missing storm size must trigger a clear error or an explicitly configured diagnostic assumption. Record every imputation and its rationale. Propose a supported treatment before interpreting historical runs.
4. Interpolate eligible track segments and evaluate winds at all asset locations. Respect the TS/HU status rule at transitions.
5. Take the time maximum at each asset for each event and export the complete `event_wind` table. Genuine no-wind results may be zero; unresolved calculations may not.
6. Compare 60-, 30- and 15-minute steps, refining further if necessary. Record local wind and downstream loss sensitivity rather than assuming a step has converged.

Test a known distance, model behavior near the center and radius of maximum wind, nonnegative finite outputs, status transitions, units and complete event/asset coverage. Use small arrays first; batch events/assets if memory becomes a problem.

## 6. Handoff and validation

Give Adam the four input tables, a manifest, model settings, field definitions and one command or notebook that regenerates the outputs. IDs are the interface: do not require Adam to assume matching row order. Agree before changing column names or units.

For synthetic integration, inspect one event end to end together. For later real-data work, compare winds with observations matched in time, location, averaging duration, height and exposure. Hold out whole storms or years. Evaluate the 1995-2025 window as a sensitivity case and report data-quality changes across periods.

Your first deliverable is the tiny fixture; your next is a tested parser. Before merging each task, record checks and assumptions and request Adam's review. Keep raw files unchanged, do not commit `.venv` or credentials, and coordinate handling of large data files.

A successful data pipeline establishes implementation behavior. Real-risk interpretation still requires supported hazard, exposure and vulnerability choices and appropriate validation. Both people own model-contract changes and integration.
