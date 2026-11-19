# Onboarding and task list

Read [the plan](plan.md) first. It defines the question, the method and
the output files.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements-lock.txt
pytest
```

Run the pipeline, then the app:

```bash
python -m flrisk.pipeline        # writes data/processed/
streamlit run app/app.py
```

(These commands work once the tasks below that create them are done.)

## Layout

```
config.json            settings (years, radius)
src/flrisk/            data pipeline
  hurdat.py            download + parse HURDAT2
  counties.py          load Florida county polygons
  hits.py              interpolate tracks, match storms to counties
  summary.py           per-county summary
  pipeline.py          runs everything, writes data/processed/
app/                   Streamlit frontend
tests/                 pytest tests
data/raw/              downloads (not committed)
data/processed/        pipeline outputs
notebooks/             exploration
```

## Workstreams

The project splits into two halves that meet at the files in
`data/processed/`. One person can do both. With two people, each takes
a workstream.

- **Pipeline:** data in, `data/processed/` out.
- **App:** `data/processed/` in, screens out. It can start right away
  from a small hand-made sample of the output files.

Ask before changing an output file's columns, and update the table in
`plan.md` when you do.

## Tasks

Mark a task with your name when you start and `[x]` when it's merged.

### Pipeline

- [ ] **P1 · Package setup:** `pyproject.toml` (so `src/flrisk` imports),
      add `streamlit` and `plotly` to requirements, `config.json`.
- [ ] **P2 · HURDAT2 parser** (`hurdat.py`): download to `data/raw/`,
      parse headers and track rows, signed lon, missing wind as NaN
      (not 0). Test on a short pasted record.
- [ ] **P3 · Counties** (`counties.py`): load the Census file, keep the
      67 Florida counties, FIPS as strings, write simplified GeoJSON.
- [ ] **P4 · Storm–county hits** (`hits.py`): TS/HU filter, hourly
      interpolation, distance in a projected CRS, max wind within R.
      Test with a fake track through a fake square county.
- [ ] **P5 · Summary** (`summary.py`): counts, rates, return periods,
      all 67 counties present. Test zero-hit counties.
- [ ] **P6 · Pipeline** (`pipeline.py`): runs P2–P5 and writes every
      output file plus `run_info.json`.
- [ ] **P7 · Sanity checks:** the known-storm checks in `plan.md`, plus
      a 25 / 50 / 100 km comparison written up in a notebook.

### App

- [ ] **A1 · Sample data:** a tiny hand-made `county_summary.csv`,
      `county_hits.csv` and `tracks.parquet` in `tests/fixtures/` so the
      app can be built before the pipeline is done.
- [ ] **A2 · App shell:** Streamlit multipage layout, loads processed
      files once (cached), shows a clear message if they're missing.
- [ ] **A3 · County map** page.
- [ ] **A4 · County detail** page.
- [ ] **A5 · Storm explorer** page.
- [ ] **A6 · About** page with sources, settings and limits.
- [ ] **A7 · Deploy** (e.g. Streamlit Community Cloud).

### Phase 2 (later)

- [ ] **L1 · Synthetic portfolio and damage table**
- [ ] **L2 · Event and annual losses** (reuse the notebook's simulation)
- [ ] **L3 · Loss page in the app**

## Working rules

- Small branches, one task each, with a short PR description of what
  changed and how you checked it.
- Run `pytest` before opening a PR.
- Don't commit `.venv/` or files in `data/raw/`.
- Modeling choices (radius, years, categories) live in `plan.md` and
  `config.json`. Change them there, not quietly in code.
