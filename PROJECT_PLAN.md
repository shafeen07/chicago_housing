# Chicago Housing Market Intelligence — Project Plan

## Why This Project Exists

This is a portfolio project built by Shafeen, a senior data scientist (10+ years experience, MS Statistics from UIUC, BS Math/Economics from University of Chicago) currently between roles and seeking full-time data scientist / data engineer / analytics engineer positions. Background spans economic consulting (causal inference, securities litigation analytics at GEG/Peregrine Economics) and financial services (productionized ML, ARIMA forecasting at State Farm).

The goal of this project is to demonstrate, with a live, publicly hosted, fully automated artifact, the combination of skills that distinguishes a senior data scientist who can also own the full pipeline: data engineering (ingestion, orchestration, CI/CD), analytics engineering (dbt modeling discipline), and data science (forecasting, clustering, statistical analysis) — all visible end-to-end in a public GitHub repo a hiring manager or client can actually inspect.

There is a secondary, longer-term motivation: this architecture may later be adapted into a white-labeled "Market Intelligence" product offering for Zelij Labs LLC, a consulting firm Shafeen is co-founding with friends (cloud infrastructure, AI, data engineering, and web development services). For now, the priority is a polished, working, personal portfolio piece — the Zelij tie-in is a possible future direction, not a current requirement.

**What this project is intentionally proving:**
- Can design and implement a real dbt project (raw → staging → intermediate → marts) from scratch
- Can integrate Python statistical/ML work (Prophet forecasting, k-means clustering, anomaly detection) into a data pipeline rather than just a notebook
- Can build and operate a zero-touch, scheduled, CI/CD-driven data pipeline
- Can produce a genuinely good-looking, narratively coherent public dashboard, not just a technical exercise

---

## Project Summary

A publicly hosted, automatically updating analytics dashboard covering the Chicago metro housing market, built entirely on free data sources and free hosting, requiring zero manual intervention after launch.

**Core stack:**
- **Ingestion:** Python, pulling from free public APIs
- **Storage:** DuckDB (file-based, no server to operate)
- **Transformation:** dbt (raw → staging → intermediate → marts)
- **Statistical analysis:** Python (Prophet, scikit-learn k-means, z-score anomaly detection, correlation analysis) — runs as part of the pipeline, writes results back into DuckDB as mart tables
- **Dashboard:** Evidence.dev (SQL + Markdown → static site)
- **Orchestration/automation:** GitHub Actions (scheduled cron triggers run the full pipeline: ingest → transform → analyze → test → build → deploy)
- **Hosting:** Netlify or Cloudflare Pages (static site hosting, free tier)

**Geographic scope:** Chicago metro, ZIP-code level granularity, with Cook County/city-of-Chicago depth where available. Architecture designed to be expandable to other metros later.

---

## Data Sources

| Source | What it provides | Update frequency | Access method |
|---|---|---|---|
| FRED (Federal Reserve Economic Data) | Mortgage rates, housing starts, CPI shelter component, national/local unemployment | Weekly/monthly | Free API, key required |
| Census Bureau / ACS | Median household income, median gross rent, tenure (own vs rent), housing cost burden | Annual | Free API, key required |
| Redfin Data Center | Median sale price, days on market, inventory, sale-to-list ratio, by metro/ZIP | Weekly | Static CSV downloads (automatable) |
| Zillow Research Data | ZHVI (home value index), ZORI (rent index), days to pending | Monthly | Static CSV downloads (automatable) |
| Cook County Assessor (Open Data / Socrata) | Property sales, assessed values | Near real-time | Free Socrata API, no key required |
| Chicago Data Portal | Building permits, zoning changes, neighborhood-level activity | Daily/weekly | Free Socrata API, no key required |
| HUD USPS Vacancy Data | Residential vacancy rates by ZIP | Quarterly | CSV download (automatable) |

All sources are free with no usage costs. FRED and Census require a free API key (no cost, simple signup).

---

## Analytical Narrative — Four Dashboard Sections

### 1. Market Pulse ("what's happening now")
- Median sale price and price per sqft trend
- Days on market trend
- Sale-to-list price ratio
- Active inventory, new listings vs closed sales
- Sources: Redfin, Cook County sales

### 2. Affordability & Burden ("can people actually buy here")
- Affordability Index (median home price vs. qualifying income at current mortgage rate)
- Monthly mortgage payment at current rate vs. median income
- Rent burden (% of income) by ZIP
- Price-to-income ratio over time
- Sources: FRED (rates), Census ACS (income/rent), Zillow ZORI

### 3. Inventory & Market Heat by Geography ("where")
- ZIP-level heat map: price appreciation YoY, days on market, inventory per capita
- Market tier segmentation (k-means clustering on composite score)
- Building permit activity by community area
- Vacancy rates by ZIP
- Sources: Cook County, Chicago Data Portal, HUD, Redfin ZIP-level

### 4. Macro Context ("why")
- Mortgage rate trend with recession context
- Chicago vs. national unemployment
- CPI shelter component vs. actual price growth (the divergence story)
- Housing starts (national supply pipeline)
- Macro variable lead/lag correlation analysis
- Source: FRED exclusively

---

## Statistical Analysis Layer

| Analysis | Method | Output |
|---|---|---|
| Price forecasting | Prophet, 6-month horizon | Forecast + confidence interval, written to mart table |
| Affordability index | Formula-based (dbt SQL) | Time series scalar metric |
| Market heat score | Weighted composite (dbt SQL) | ZIP-level score, 0–100 |
| ZIP clustering | k-means (Python/scikit-learn) | Tier label per ZIP, written back to DuckDB |
| Anomaly detection | Z-score on weekly/monthly changes | Flagged anomalous periods |
| Macro correlation | Pearson + lag cross-correlation (Python) | Lead/lag relationships between macro variables and price |

Prophet, scikit-learn, and the correlation/anomaly scripts are open source and completely free (no API costs, no usage limits).

Decision made: ARIMA comparison was considered and deliberately excluded — Prophet alone is methodologically defensible and visually cleaner; effort was redirected toward k-means segmentation instead, which has higher visual/storytelling payoff for a dashboard.

---

## Architecture & Data Flow

```
GitHub Actions (scheduled cron)
  → 1. INGEST (Python): pull from all 7 sources, write raw tables to DuckDB
  → 2. TRANSFORM (dbt): raw → staging → intermediate → marts
  → 3. ANALYZE (Python): Prophet forecast, k-means clusters, anomaly detection,
       correlation analysis — results written back to DuckDB as mart tables
  → 4. TEST (dbt): schema tests, freshness checks, custom data quality tests
  → 5. BUILD (Evidence.dev): static site generated by querying DuckDB marts at build time
  → 6. DEPLOY: push built site to Netlify/Cloudflare Pages
```

Each stage should fail gracefully and independently where possible (e.g., one source failing to ingest shouldn't take down the whole pipeline) — this failure-handling behavior is itself a deliberate design choice worth highlighting in interviews/client conversations.

**Key design decision on DuckDB:** Evidence.dev queries DuckDB at *build time*, not at runtime in the browser — meaning dashboard freshness is tied to the last successful pipeline run, not the moment of viewing. This is appropriate given the weekly/monthly nature of the underlying sources, and should be made transparent on the dashboard via a visible "last updated" timestamp.

**Open decision, not yet finalized:** whether the `warehouse.duckdb` file is committed to the repo or treated as a regenerated/cached build artifact across GitHub Actions runs. Leaning toward not committing it directly (avoids repo bloat/binary diff issues) — to be finalized once historical data re-fetch requirements per source are better understood.

---

## Repo Structure

```
chicago-housing-analytics/
├── .github/workflows/
│   ├── pipeline.yml          # main scheduled ETL + analysis + build + deploy
│   └── pr-checks.yml         # dbt tests on PRs
├── ingestion/
│   ├── sources/               # one script per data source
│   ├── utils/                  # shared DuckDB writer, logging
│   └── run_ingestion.py       # orchestrates all source pulls
├── analysis/
│   ├── forecasting.py         # Prophet
│   ├── clustering.py          # k-means
│   ├── anomaly_detection.py   # z-score
│   └── correlation.py         # macro lead/lag
├── dbt_project/
│   ├── models/
│   │   ├── staging/            # per-source, 1:1 with raw, light cleaning only
│   │   ├── intermediate/       # joins, reshaping
│   │   └── marts/
│   │       ├── market_pulse/
│   │       ├── affordability/
│   │       ├── geography/
│   │       └── macro/
│   ├── seeds/                  # zip-to-community-area crosswalk, etc.
│   ├── tests/
│   ├── dbt_project.yml
│   └── packages.yml            # dbt_utils, dbt_expectations
├── evidence_project/
│   ├── pages/                  # index.md, market-pulse.md, affordability.md, geography.md, macro-context.md
│   ├── sources/duckdb.yaml
│   └── evidence.config.yaml
├── data/warehouse.duckdb       # (committed vs. artifact — TBD, see above)
├── tests/
├── requirements.txt
└── README.md
```

### dbt Model Tree (Detail)

**Staging** (renaming, type casting, dedup — no business logic):
`stg_fred__mortgage_rates`, `stg_fred__housing_starts`, `stg_fred__unemployment`, `stg_fred__cpi_shelter`, `stg_census__median_income`, `stg_census__median_rent`, `stg_census__tenure`, `stg_redfin__market_metrics`, `stg_zillow__zhvi`, `stg_zillow__zori`, `stg_cook_county__sales`, `stg_chicago_portal__permits`, `stg_hud__vacancy`

**Intermediate** (joins, reshaping):
`int_zip_geography_crosswalk`, `int_market_metrics_by_zip_month`, `int_income_rent_by_zip_year`, `int_macro_timeseries`, `int_sales_enriched`

**Marts** (final, business-logic-bearing, queried directly by Evidence):
- `market_pulse/`: `mart_price_trends`, `mart_market_velocity`, `mart_inventory_levels`
- `affordability/`: `mart_affordability_index`, `mart_rent_burden`, `mart_price_to_income_ratio`
- `geography/`: `mart_zip_heat_scores`, `mart_zip_clusters` (populated by Python), `mart_permit_activity`, `mart_vacancy_by_zip`
- `macro/`: `mart_macro_dashboard`, `mart_macro_correlation` (populated by Python), `mart_price_forecast` (populated by Python), `mart_anomalies` (populated by Python)

Note: tables populated by Python analysis (clustering, forecast, correlation, anomalies) still live in the dbt project as documented/tested sources, so dbt can apply schema tests and documentation to them even though the computation happens outside SQL. Evidence queries them identically to any other mart.

---

## Build Order & Rationale

**Decision: vertical slice first, not build-by-layer.**

Build one source end-to-end (FRED → staging → 1-2 marts → live Evidence page → deployed) before scaling out to all seven sources and all four dashboard sections.

**Why:** This surfaces integration mismatches (schema design, dbt model patterns that don't generalize, Evidence consumption issues) early, while the cost of fixing them is low — rather than discovering structural problems after building all dbt models or all ingestion scripts in isolation. The final architecture and feature set is identical either way; vertical-slice-first reduces rework risk and gets a deployable, demoable artifact live within days rather than weeks.

**Planned sequence:**
1. Project scaffolding + FRED ingestion script + DuckDB setup
2. dbt staging + 1-2 marts (price trend, macro dashboard) for FRED data only
3. First Evidence page, live and deployed — establishes the visual/theming template for all subsequent pages
4. Scale ingestion out to remaining 6 sources (now a known, repeatable pattern)
5. Build out full dbt mart layer across all four analytical sections
6. Build out Python statistical layer (Prophet, k-means, anomaly detection, correlation) once enough real data is flowing through marts
7. Build remaining Evidence pages using the established template
8. Wire up full GitHub Actions automation (scheduled cron, end-to-end pipeline)

---

## Visual/Polish Priorities (since this will be public-facing)

- Custom Evidence theming (override default colors/fonts — should not look templated)
- Consistent color language across charts (e.g., Chicago always one color, national benchmark always another)
- Narrative copy between charts explaining what's being shown and why it matters — this is what separates a "dashboard" from a portfolio piece
- KPI scorecards for headline numbers (current median price, current affordability index) before detailed charts
- Clean landing page framing the whole project, sources, and linking to GitHub
- Visible "last updated" timestamp given the build-time data refresh model

---

## Tooling Note

Build work (writing ingestion scripts, dbt models, Evidence pages, debugging actual pipeline runs) is being done in Claude Code rather than the Claude.ai chat interface, since this is a real multi-file, multi-tool codebase that benefits from direct repo access, the ability to execute and read real error output, and iteration without manual copy-paste between a chat window and a local project.
