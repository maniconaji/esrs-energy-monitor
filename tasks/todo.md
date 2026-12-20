# Tasks — Austria & EU Decarbonization & ESRS E1 Monitor

Detailed task list derived from [plan.md](file:///d:/main/projects/2026/006_esrs-energy-monitor/tasks/plan.md).

---

## Task 1: Repo scaffold, Python tooling & PostgreSQL connection
**Description:** Create the project layout in `d:\main\projects\2026\006_esrs-energy-monitor`, configure Python packaging (`pyproject.toml`, `ruff`, `pytest`, `Makefile`, `.gitignore`, `.env.example`), and implement a clean `.env`-driven PostgreSQL connection helper (`src/esrs_monitor/db.py`).

**Acceptance criteria:**
- [x] `pyproject.toml`, `Makefile`, `.gitignore`, and `.env.example` exist and follow the workspace's 2026 repo conventions.
- [x] `src/esrs_monitor/db.py` loads `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` from `.env` and verifies connectivity with a healthcheck function.
- [x] Unit test validates config loading without requiring live credentials.

**Verification:**
- [x] Tests pass: `pytest tests/test_db.py`
- [x] Lint passes: `ruff check .`
- [x] Manual check: `python -m esrs_monitor check-db` connects to local PostgreSQL (`esrs_energy_monitor`).

**Dependencies:** None  
**Files likely touched:** `pyproject.toml`, `Makefile`, `.env.example`, `src/esrs_monitor/db.py`, `tests/test_db.py`  
**Estimated scope:** Medium (4–5 files)

---

## Task 2: PostgreSQL layered schemas & core dimensions
**Description:** Write idempotent SQL DDL (`sql/00_init_schemas.sql`) creating `raw`, `staging`, and `marts` schemas plus seeded core dimensions (`marts.dim_country` for `AT`, `DE`, `CH`, `EU`; `marts.dim_date` for 2005–2030; `marts.dim_energy_source`) and a SQL runner utility.

**Acceptance criteria:**
- [x] Running `sql/00_init_schemas.sql` twice succeeds without errors or duplicate dimension rows.
- [x] `marts.dim_country`, `marts.dim_date`, and `marts.dim_energy_source` contain complete, typed keys.

**Verification:**
- [x] Tests pass: `pytest tests/test_init_schemas.py`
- [x] Manual check: Query row counts in `marts.dim_country` (4), `marts.dim_date`, and `marts.dim_energy_source`.

**Dependencies:** Task 1  
**Files likely touched:** `sql/00_init_schemas.sql`, `src/esrs_monitor/sql_runner.py`, `tests/test_init_schemas.py`  
**Estimated scope:** Small (3 files)

---

## Checkpoint 1: After Tasks 1–2
- [x] Local PostgreSQL database `esrs_energy_monitor` connects cleanly via `.env`
- [x] Schemas and core dimensions initialize idempotently
- [x] `ruff check .` and `pytest` pass

---

## Task 3: Ember European Electricity extractor & `raw` loader
**Description:** Implement the Ember open bulk CSV downloader/cacher and idempotent loader into `raw.ember_electricity` filtered to `AT`, `DE`, `CH`, and `EU` (monthly & annual generation by fuel, total demand, renewable share, and `gCO2/kWh`, 2015–present).

**Acceptance criteria:**
- [x] Extractor downloads and caches Ember CSV into `data/raw/` and loads `raw.ember_electricity` with `ingested_at`.
- [x] Re-running the loader does not duplicate rows.
- [x] Unit test validates parsing/filtering on a small fixture CSV.

**Verification:**
- [x] Tests pass: `pytest tests/test_ember.py`
- [x] Manual check: Verify `raw.ember_electricity` has non-zero rows for `AT`, `DE`, `CH`, `EU` across 2015–2025+.

**Dependencies:** Task 2  
**Files likely touched:** `src/esrs_monitor/extract/ember.py`, `sql/01_raw_ember.sql`, `tests/test_ember.py`  
**Estimated scope:** Medium (3 files)

---

## Task 4: Fraunhofer Energy-Charts Austrian QA extractor & `staging` reconciliation
**Description:** Fetch Austrian monthly generation mix from the public Fraunhofer ISE Energy-Charts REST API into `raw.energy_charts_at`, build `staging.stg_electricity_monthly`, and populate `staging.qa_at_generation_reconciliation` comparing Ember vs. Energy-Charts for Austria.

**Acceptance criteria:**
- [x] Energy-Charts API extractor runs without API keys and caches responses in `data/raw/`.
- [x] `staging.qa_at_generation_reconciliation` reports percentage variance between Ember and Energy-Charts for Austria by year/fuel group.

**Verification:**
- [x] Tests pass: `pytest tests/test_energy_charts.py`
- [x] Manual check: Inspect `staging.qa_at_generation_reconciliation` variance rows in PostgreSQL.

**Dependencies:** Task 3  
**Files likely touched:** `src/esrs_monitor/extract/energy_charts.py`, `sql/02_staging_electricity.sql`, `tests/test_energy_charts.py`  
**Estimated scope:** Medium (3 files)

---

## Task 5: Electricity `marts` & Austrian EAG 2030 target views
**Description:** Build `marts.fact_electricity_monthly`, `marts.vw_esrs_e1_country_summary`, and `marts.vw_austria_decarbonization_targets` computing both Austria's statutory **EAG 100% renewable consumption balance** (`renewable_generation / total_electricity_demand`) and domestic generation share, plus automated data quality checks.

**Acceptance criteria:**
- [x] `marts.fact_electricity_monthly` joins cleanly to `dim_country`, `dim_date`, and `dim_energy_source` with zero orphan keys.
- [x] `marts.vw_austria_decarbonization_targets` outputs both EAG consumption-balance % and domestic generation renewable %.
- [x] Data quality tests assert valid ranges (`0 <= renewable_share <= 150`, positive demand, no unexpected NULLs).

**Verification:**
- [x] Tests pass: `pytest tests/test_marts_electricity.py`
- [x] Manual check: Query `marts.vw_austria_decarbonization_targets` for 2020–2025 and verify plausible Austrian figures (~75–90%+).

**Dependencies:** Task 4  
**Files likely touched:** `sql/03_marts_electricity.sql`, `tests/test_marts_electricity.py`  
**Estimated scope:** Small (2 files)

---

## Checkpoint 2: After Tasks 3–5 (Electricity Slice)
- [x] Ember + Energy-Charts QA → `marts` runs end-to-end and idempotently
- [x] Austrian EAG target and cross-country `gCO2/kWh` verified
- [x] Review output numbers with human before proceeding

---

## Task 6: EU ETS (EEA/EUTL) extractor & `raw` loader
**Description:** Implement the EU ETS open dataset downloader/loader into `raw.eu_ets_emissions` covering 2005–2025 verified stationary emissions and freely allocated allowances by country and activity sector (`AT`, `DE`, `EU`).

**Acceptance criteria:**
- [ ] Extractor downloads/caches the EEA EU ETS dataset into `data/raw/` and loads `raw.eu_ets_emissions` idempotently.
- [ ] Covers 2005–2025 for Austria, Germany, and EU total.

**Verification:**
- [ ] Tests pass: `pytest tests/test_eu_ets.py`
- [ ] Manual check: Verify `raw.eu_ets_emissions` row counts and Austria 2005 vs. latest year totals.

**Dependencies:** Task 2  
**Files likely touched:** `src/esrs_monitor/extract/eu_ets.py`, `sql/04_raw_ets.sql`, `tests/test_eu_ets.py`  
**Estimated scope:** Medium (3 files)

---

## Task 7: EU ETS `marts` & Fit-for-55 `-62%` trajectory view
**Description:** Build `marts.dim_ets_sector`, `marts.fact_ets_emissions_annual`, and `marts.vw_ets_fit_for_55_trajectory` computing absolute verified emissions, indexed change vs. 2005, free-allowance compliance gap, and linear target path to `-62%` by 2030.

**Acceptance criteria:**
- [ ] `marts.fact_ets_emissions_annual` has zero NULL keys and reconciles with `raw.eu_ets_emissions` country totals.
- [ ] `marts.vw_ets_fit_for_55_trajectory` exposes 2005 baseline, YoY change, indexed % vs. 2005, and 2030 target benchmark.

**Verification:**
- [ ] Tests pass: `pytest tests/test_marts_ets.py`
- [ ] Manual check: Query Austria and EU 2005–2025 indexed emissions reduction.

**Dependencies:** Task 6  
**Files likely touched:** `sql/05_marts_ets.sql`, `tests/test_marts_ets.py`  
**Estimated scope:** Small (2 files)

---

## Checkpoint 3: After Tasks 6–7 (EU ETS Slice)
- [ ] EU ETS 2005–2025 verified emissions and Fit-for-55 trajectory verified in PostgreSQL
- [ ] All tests and `ruff check .` pass

---

## Task 8: Austrian Scope 2 official factors CSV & `marts`
**Description:** Curate cited `data/reference/austria_scope2_factors.csv` containing multi-year **Umweltbundesamt Austria** location-based factors, **AIB European Residual Mix** market-based factors, and 100% GO renewable factor (with source URLs & notes), and build `marts.fact_scope2_factors` and `marts.vw_scope2_scenarios`.

**Acceptance criteria:**
- [ ] `data/reference/austria_scope2_factors.csv` includes source citations and covers at least 2018–2024/2025.
- [ ] Loader is idempotent and populates `marts.fact_scope2_factors` and `marts.vw_scope2_scenarios`.
- [ ] Validation test verifies all factors are non-negative and market-based residual mix >= location-based factor for Austria.

**Verification:**
- [ ] Tests pass: `pytest tests/test_scope2.py`
- [ ] Manual check: Verify sample 1,000 MWh Austrian facility Scope 2 calculation (location vs. market-based).

**Dependencies:** Task 2  
**Files likely touched:** `data/reference/austria_scope2_factors.csv`, `src/esrs_monitor/extract/scope2.py`, `sql/06_marts_scope2.sql`, `tests/test_scope2.py`  
**Estimated scope:** Medium (4 files)

---

## Task 9: Unified CLI pipeline & full data quality suite
**Description:** Wire a single CLI entrypoint (`python -m esrs_monitor run-all` plus individual stage commands) that executes extract → load → transform → validate idempotently, and add an end-to-end data quality suite.

**Acceptance criteria:**
- [ ] `python -m esrs_monitor run-all` executes all 3 slices cleanly in sequence and exits 0.
- [ ] Re-running `run-all` produces identical row counts in all `marts` tables.

**Verification:**
- [ ] Tests pass: `pytest`
- [ ] Lint passes: `ruff check .`
- [ ] Manual check: Run `python -m esrs_monitor run-all` twice and compare `marts` row counts.

**Dependencies:** Tasks 5, 7, 8  
**Files likely touched:** `src/esrs_monitor/cli.py`, `src/esrs_monitor/__main__.py`, `tests/test_pipeline_e2e.py`  
**Estimated scope:** Medium (3 files)

---

## Checkpoint 4: After Tasks 8–9 (Full Data Platform Ready)
- [ ] One command populates and validates all 3 slices in local PostgreSQL
- [ ] Full `pytest` and `ruff` suite green

---

## Task 9b: Migrate `staging → marts` to `dbt-postgres` & interactive lineage DAG
**Description:** Initialize a `dbt-postgres` project targeting local PostgreSQL (`esrs_energy_monitor`), port the `staging` and `marts` SQL transformations across all 3 data slices into dbt models with `ref()`/`source()` macros, add schema tests (`not_null`, `unique`, `relationships`), and generate the interactive lineage DAG (`dbt docs generate` / `dbt docs serve`).

**Acceptance criteria:**
- [ ] `dbt run` and `dbt test` pass cleanly against local PostgreSQL across all 3 slices (Electricity, EU ETS, Scope 2).
- [ ] `dbt docs generate` builds the full `raw → staging → marts` interactive lineage graph.

**Verification:**
- [ ] `dbt run && dbt test` exits 0
- [ ] Manual check: Open `dbt docs serve` in browser and verify the lineage DAG.

**Dependencies:** Task 9  
**Files likely touched:** `dbt_project.yml`, `models/staging/*.sql`, `models/marts/*.sql`, `models/schema.yml`  
**Estimated scope:** Medium (4–5 files)

---

## Task 10: Power BI Project (`.pbip`), DAX measures & theme
**Description:** Author the Git-versioned Power BI Project (`powerbi/esrs_energy_monitor.pbip`) with TMDL semantic model referencing PostgreSQL `marts`, DAX measures for ESRS E1 KPIs and Scope 2 What-If simulator parameters, a custom editorial theme JSON harmonized with `maniconaji.github.io`, and a `powerbi/README.md` refresh/layout guide.

**Acceptance criteria:**
- [ ] `.pbip` / TMDL model defines relationships across `marts` tables/views and all DAX measures for Pages 1–3.
- [ ] Theme JSON matches `maniconaji.github.io` editorial palette (`#154360`, `#2471A3`, accent green, neutral slate).

**Verification:**
- [ ] Manual check: Validate JSON/TMDL syntax and verify all table/column names match PostgreSQL `marts` schema exactly.

**Dependencies:** Task 9  
**Files likely touched:** `powerbi/esrs_energy_monitor.pbip`, `powerbi/esrs_energy_monitor.SemanticModel/...`, `powerbi/theme.json`, `powerbi/README.md`  
**Estimated scope:** Medium (4–5 files)

---

## Task 11: Power BI Desktop refresh, visual check & PNG/PDF export *(Human Checkpoint)*
**Description:** Manuel installs Power BI Desktop (free on Windows via Microsoft Store or `winget install Microsoft.PowerBI`), opens `powerbi/esrs_energy_monitor.pbip`, connects/refreshes against local PostgreSQL, inspects and polishes all 3 pages, saves `.pbix`, and exports high-res PNGs (`docs/img/`) and `docs/esrs_e1_monitor_report.pdf`.

**Acceptance criteria:**
- [ ] All 3 Power BI pages render with real PostgreSQL data and zero DAX/visual errors.
- [ ] Exported PNGs (3 pages) and PDF report are saved in `docs/`.

**Verification:**
- [ ] Manual check: Inspect exported PNGs and PDF visually for readability and clean typography.

**Dependencies:** Task 10  
**Files likely touched:** `powerbi/esrs_energy_monitor.pbix`, `docs/esrs_e1_monitor_report.pdf`, `docs/img/page1_*.png`, `docs/img/page2_*.png`, `docs/img/page3_*.png`  
**Estimated scope:** Small (human-in-the-loop export)

---

## Task 12: Portfolio README, optional `docker-compose.yml` & website snippet
**Description:** Write a recruiter-ready `README.md` (architecture diagram, data dictionary, ESRS E1 methodology & Ember vs. Umweltbundesamt reconciliation note, setup steps, embedded Power BI PNGs), add an optional `docker-compose.yml` for external reviewers, and prepare the featured project card data for `maniconaji.github.io`.

**Acceptance criteria:**
- [ ] `README.md` documents architecture, data sources, ESRS E1 methodology, and embeds all 3 Power BI screenshots.
- [ ] Optional `docker-compose.yml` spins up PostgreSQL cleanly for external cloners.
- [ ] Featured project summary (EN + DE) ready to add to `maniconaji.github.io/assets/js/site.js`.

**Verification:**
- [ ] Lint/tests still pass: `ruff check .` and `pytest`
- [ ] Manual check: Preview `README.md` and verify all image links and SQL/CLI commands are accurate.

**Dependencies:** Task 11  
**Files likely touched:** `README.md`, `docker-compose.yml`, `docs/portfolio_snippet.md`  
**Estimated scope:** Small (3 files)

---

## Checkpoint 5: Complete
- [ ] All acceptance criteria met across Phases 1–5
- [ ] Ready to push to GitHub and update CV, LinkedIn, and `maniconaji.github.io`
