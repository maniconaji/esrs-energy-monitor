# Austria & EU Decarbonization & ESRS E1 Monitor

An end-to-end environmental & energy analytics platform (**Python ETL → PostgreSQL → dbt → Power BI**) tracking Austria's statutory **EAG 2030** renewable electricity target, **EU ETS** industrial emissions vs. **Fit-for-55 (`-62%` by 2030)**, and corporate **Scope 2 (ESRS E1-6)** accounting under Austria's full-disclosure electricity regime.

---

## Executive Dashboard Preview (Power BI Desktop)

Full PDF export: [powerbi/esrs_energy_monitor.pdf](powerbi/esrs_energy_monitor.pdf) · Interactive workbook: [powerbi/esrs_energy_monitor.pbix](powerbi/esrs_energy_monitor.pbix)

### Page 1 — Grid Decarbonization: Austria vs. DACH & EU (ESRS E1)
Tracks monthly/annual generation mix, weighted grid carbon intensity (`gCO₂e/kWh`), domestic renewable share, and Austria's statutory **EAG (*Erneuerbaren-Ausbau-Gesetz*) 2030** consumption-balance target (*bilanziell 100 % erneuerbar*).

![Page 1 — Grid Decarbonization](docs/img/page1_grid.png)

### Page 2 — Industrial Emissions (EU ETS) & Fit-for-55 Trajectory
Analyzes 2005–2025 verified stationary emissions (`20-99`), free-allowance compliance gap (paid EUA financial exposure), Fit-for-55 linear reduction path (`-62%` by 2030 vs. 2005), and top emitting industrial sectors across Austria, Germany, and EU-27.

![Page 2 — Industrial EU ETS & Fit-for-55](docs/img/page2_ets.png)

### Page 3 — Corporate Scope 2 Simulator (Austria, ESRS E1-6)
Interactive What-If simulator (annual electricity demand in MWh × renewable GO/PPA share %) comparing **Location-based** (direct Scope 2 & WTT total) against **Market-based** emissions using official Austrian regulatory factors.

![Page 3 — Corporate Scope 2 Simulator](docs/img/page3_scope2.png)

---

## Architecture & Data Lineage

```mermaid
flowchart LR
    subgraph Sources["Open Data Sources"]
        E["Ember Global Monthly CSV<br/>(AT, DE, CH, EU · 2015–2026)"]
        EC["Fraunhofer Energy-Charts API<br/>(Austria QA · 2023–2025)"]
        ETS["EEA / EU Union Registry<br/>(EU ETS · 2005–2025)"]
        S2["Umweltbundesamt & E-Control<br/>(Curated Reference CSV)"]
    end

    subgraph Raw["PostgreSQL: raw"]
        RE["raw.ember_electricity"]
        REC["raw.energy_charts_at_monthly"]
        RETS["raw.eu_ets_emissions"]
    end

    subgraph Staging["PostgreSQL: staging (+ dbt)"]
        STG["stg_electricity_* / stg_ets_*"]
        QA["qa_at_generation_reconciliation"]
        LOG["pipeline_run_log"]
    end

    subgraph Marts["PostgreSQL: marts (Star Schema + dbt)"]
        DIMS["dim_country · dim_date<br/>dim_energy_source · dim_ets_sector"]
        FACTS["fact_electricity_* · fact_ets_emissions_annual<br/>fact_scope2_factors"]
        VIEWS["vw_austria_decarbonization_targets<br/>vw_ets_fit_for_55_trajectory · vw_scope2_scenarios"]
    end

    subgraph BI["Power BI Desktop"]
        PBI["esrs_energy_monitor.pbix<br/>(DAX + What-If Simulator)"]
    end

    E --> RE --> STG --> FACTS
    EC --> REC --> QA
    STG --> QA
    ETS --> RETS --> STG
    S2 --> FACTS
    DIMS --> FACTS --> VIEWS --> PBI
```

---

## Key Analytical Findings & ESRS E1 Methodology

- **Austria EAG 2030 Consumption Balance vs. Domestic Generation:** Austria's statutory target requires `100%` renewable electricity on a **national consumption balance basis** (`renewable_generation / total_electricity_demand`). In 2024 Austria reached `96.25%` (`3.75 pp` gap), before slipping to `80.80%` in 2025 (`19.20 pp` gap; `93.69 gCO₂e/kWh`) due to lower hydro output and higher demand.
- **Multi-Source QA Reconciliation:** Austrian Ember (gross total generation) is cross-validated against Fraunhofer ISE Energy-Charts (public net generation, integrated in `Europe/Vienna` local time) in `staging.qa_at_generation_reconciliation` (2023–2025 all `PASS` within the expected 5–13 % gross-vs-net band).
- **EU ETS Compliance Exposure (Austria):** Stationary verified emissions fell from `33.37 Mt` (2005) to `25.58 Mt` (2025, `-23.3%`), while free allocations dropped to `18.07 Mt` — creating a **`7.51 Mt` paid EUA compliance gap** dominated by steel (`24`), fuel combustion (`20`), and refining (`21`).
- **Austria Full-Disclosure Scope 2 Methodology (ESRS E1-6 / GHG Protocol):**
  - *Location-based:* Official **Umweltbundesamt Austria** (*Stromaufbringung Österreich*, `REP-0888`, `REP-0948`, `REP-0989`) direct (`123–182 gCO₂e/kWh`) and WTT total (`152–226 gCO₂e/kWh`) factors. Note: Page 1 uses Ember's harmonized generation-based `gCO₂e/kWh` for cross-country comparability, whereas Page 3 uses official UBA national consumption-mix factors per GHG Protocol.
  - *Market-based:* Because Austria operates a statutory **Full-Disclosure regime** (100% backed by *Herkunftsnachweise* / GOs), **AIB publishes no Residual Mix for Austria**. Market-based calculations therefore apply **E-Control Austria's** official *Lieferantenmix* (`Strom- und Gaskennzeichnungsbericht`, Berichtsjahr 2021–2024: `57.00` → `50.24 gCO₂/kWh`) for non-GO electricity and `0 gCO₂/kWh` for GO/PPA-backed volumes.

---

## Repository Structure

```text
.
├── data/
│   ├── raw/                        # Cached downloaded CSV/JSON files (gitignored)
│   └── reference/
│       └── austria_scope2_factors.csv  # Cited UBA + E-Control official factors
├── dbt/                            # dbt-postgres project (staging/marts models, tests, DAG)
├── docs/
│   ├── img/                        # Rendered Power BI page previews (PNG)
│   └── portfolio_snippet.md        # EN/DE portfolio & CV copy
├── powerbi/
│   ├── esrs_energy_monitor.pbix    # 3-page interactive Power BI Desktop workbook
│   ├── esrs_energy_monitor.pdf     # Executive PDF export
│   └── theme.json                  # Editorial color palette harmonized with portfolio
├── sql/                            # Layered idempotent DDL & mart SQL scripts (00–07)
├── src/esrs_monitor/
│   ├── db.py                       # .env-driven PostgreSQL connection helper
│   ├── sql_runner.py               # Transactional SQL runner
│   ├── __main__.py                 # Unified CLI (check-db, init-db, run-all)
│   └── extract/                    # Ember, Fraunhofer Energy-Charts, EU ETS & Scope 2 loaders
├── tests/                          # 12 pytest unit, integration & e2e idempotency tests
├── docker-compose.yml              # Optional PostgreSQL 16 container for external reviewers
├── environment.yml                 # Reproducible Miniforge/Conda environment
└── pyproject.toml                  # Package metadata, Ruff & Pytest configuration
```

---

## Quickstart (Reproducible Setup)

### 1. Create the Python environment (Miniforge / Conda)
```powershell
mamba env create -f environment.yml
mamba activate esrs-energy-monitor
pip install -e . --no-deps
pip install dbt-postgres
```

### 2. Configure PostgreSQL
Use either an existing local PostgreSQL database named `esrs_energy_monitor` or start one via Docker:
```powershell
docker compose up -d
```
Copy `.env.example` to `.env` and fill in your PostgreSQL password:
```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=esrs_energy_monitor
PGUSER=postgres
PGPASSWORD=your_password_here
```

### 3. Run the end-to-end ETL pipeline & data quality tests
```powershell
python -m esrs_monitor check-db
python -m esrs_monitor run-all
ruff check .
pytest
```

### 4. Run dbt transformations, tests & interactive Lineage DAG *(Analytics Engineering Layer)*

> **How `sql/` and `dbt/` relate:** `python -m esrs_monitor run-all` builds the core star schema (`raw`, `staging`, `marts`) directly via transactional PostgreSQL SQL scripts (`sql/00–07`) so the pipeline runs with zero extra tooling. The `dbt/` project mirrors and extends the `staging → marts` transformation layer (`stg_dbt_*`, `mart_*`) to add declarative YAML schema tests (`not_null`, `unique`, `accepted_values`) and an interactive Lineage DAG (`dbt docs serve`). In a production team deployment, `dbt/` alone would own all `staging → marts` transformations.

```powershell
# Load .env into current PowerShell session
Get-Content .env | Where-Object { $_ -match '=' -and $_ -notmatch '^#' } | ForEach-Object { $k, $v = $_ -split '=', 2; [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), 'Process') }

dbt run --project-dir dbt --profiles-dir dbt
dbt test --project-dir dbt --profiles-dir dbt
dbt docs generate --project-dir dbt --profiles-dir dbt
dbt docs serve --project-dir dbt --profiles-dir dbt
```

---

## Data Sources & Attribution

- **Ember** — Monthly Electricity Data (`files.ember-energy.org`, CC BY 4.0)
- **Fraunhofer ISE** — Energy-Charts API (`api.energy-charts.info`, CC BY 4.0)
- **European Environment Agency (EEA) / EU Union Registry (EUTL)** — EU ETS Emissions via Datahub
- **Umweltbundesamt Austria (UBA)** — *Harmonisierte österreichische direkte und vorgelagerte THG-Emissionsfaktoren* (`REP-0888`, `REP-0948`, `REP-0989`)
- **E-Control Austria** — *Strom- und Gaskennzeichnungsbericht* (2024 & 2025)
- **AIB** — *European Residual Mixes* (Austria Full-Disclosure Regime reference)

---

## Author

**Manuel Huerta Quian** — Environmental Data Analyst · Vienna, Austria  
[Portfolio](https://maniconaji.github.io/) · [GitHub](https://github.com/maniconaji)
