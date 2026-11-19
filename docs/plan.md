# Project plan

Updated 2026-11-19. This replaces the earlier model contract.

## Question

**How often does each Florida county get hit by a tropical storm or
hurricane, and how strong are those storms?**

Everything in phase 1 comes from real historical data. No invented
buildings, dollars or damage curves.

## Phase 1 — County storm exposure (the core project)

### Data

| Source | Use |
| --- | --- |
| NHC HURDAT2 (Atlantic best track) | Storm tracks: position, time, status, max wind every 6 hours |
| US Census cartographic boundary file (counties, 1:500k) | Florida county polygons (state FIPS `12`), including the Keys |

Raw downloads go in `data/raw/` unchanged. Record the URL and download
date in `data/raw/SOURCES.md`.

### Method

1. **Parse HURDAT2** into one row per track point: `storm_id`, `name`,
   `time_utc`, `lat`, `lon` (west is negative), `status`, `wind_kt`.
2. **Keep tropical points only:** status `TS` or `HU`.
3. **Interpolate** each track to hourly points so storms can't "skip"
   a county between 6-hour fixes.
4. **Match storms to counties:** a storm *hits* a county if any hourly
   point is within **R km** of the county polygon (inside counts as 0 km).
   Default R = 50 km. Measure distance in a projected CRS in meters
   (e.g. EPSG:3086, Florida GDL Albers), never in raw degrees.
5. **Record intensity:** for each storm–county hit, keep the highest wind
   while within R km, and convert it to a category:

   | Category | Wind (kt) |
   | --- | --- |
   | TS | 34–63 |
   | Cat 1 | 64–82 |
   | Cat 2 | 83–95 |
   | Cat 3 | 96–112 |
   | Cat 4 | 113–136 |
   | Cat 5 | ≥137 |

6. **Summarize per county** over the study window of **N years**:
   - count of hits at or above each category
   - annual rate = count / N
   - return period = N / count ("about once every X years")
   - chance of at least one hit in a year = 1 − exp(−rate)
   - strongest storm and most recent storm

### Settings (in `config.json`)

| Setting | Default | Note |
| --- | --- | --- |
| `start_year`, `end_year` | 1950, 2025 | Full seasons only. 76 years. |
| `radius_km` | 50 | Try 25 and 100 as a sensitivity check. |
| `interp_hours` | 1 | |

The radius and years are choices, not facts. The app should show which
values were used.

### Outputs (`data/processed/`)

These files are the **interface between the pipeline and the app.**
Change their columns only by agreement and update this table.

**`tracks.parquet`**: one row per hourly track point
`storm_id, name, year, time_utc, lat, lon, status, wind_kt, category`

**`county_hits.csv`**: one row per storm × county hit
`storm_id, name, year, county_fips, county_name, max_wind_kt, category, min_distance_km`

**`county_summary.csv`**: one row per Florida county (all 67, including
counties with zero hits)
`county_fips, county_name, n_ts_plus, n_cat1_plus, n_cat3_plus,
rate_cat1_plus, return_period_cat1_plus, rate_cat3_plus,
return_period_cat3_plus, strongest_storm, strongest_category, last_hit_year`

**`counties.geojson`**: Florida county polygons, simplified for the web

**`run_info.json`**: settings used, source file dates and run time

`county_fips` is always a 5-character string (`"12086"`, not `12086`).

### Checks

- All 67 Florida counties are in the summary, including any with 0 hits.
- A storm known to cross a county shows up for it (e.g. Andrew 1992 in
  Miami-Dade, Michael 2018 in Bay, Ian 2022 in Lee).
- A storm that passed far offshore does not appear.
- Counts at higher categories never exceed counts at lower ones.
- A larger radius never gives fewer hits.

## Frontend

A **Streamlit** app in `app/` that reads only the files in
`data/processed/`. It does no modeling of its own.

1. **County map:** choropleth with a metric picker (hits, return period)
   and category threshold (TS+, Cat 1+, Cat 3+).
2. **County detail:** pick a county to see its summary numbers and a
   table and timeline of every storm that hit it.
3. **Storm explorer:** pick a storm to see its track on the map, colored
   by category, with the counties it hit highlighted.
4. **About:** data sources, settings from `run_info.json`, and limits.

## Limits (show these in the app)

- Counts storms passing nearby. It does not measure actual wind at the
  ground, surge, rain or damage.
- HURDAT2 max wind is the storm's peak wind, not the wind felt across
  the whole county.
- Older records (before satellites, about 1966) are less complete.
- Past frequency is not a forecast.

## Phase 2 — Simple losses (optional, later)

Only after phase 1 is finished.

- Small **synthetic** portfolio: number of homes and value per county.
- One damage table: share of value damaged by category.
- Event loss = homes × value × damage ratio, using `county_hits.csv`.
- Annual losses from the Poisson simulation in
  `notebooks/01_synthetic_lab.ipynb` (rate = 1 / N per storm).
- Outputs: average annual loss and an exceedance curve, added to the
  app as a new page. Label everything synthetic.
