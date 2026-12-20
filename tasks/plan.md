# Implementation Plan: Austria & EU Decarbonization & ESRS E1 Monitor

Source spec: [2026-12-15-esrs-energy-monitor-design.md](file:///d:/main/projects/docs/superpowers/specs/2026-12-15-esrs-energy-monitor-design.md)  
Target repository: `d:\main\projects\2026\006_esrs-energy-monitor`

## Overview

Build a reproducible, end-to-end analytics pipeline (**Python ETL → PostgreSQL → Power BI**) analyzing Austrian and DACH/EU grid decarbonization, industrial EU ETS emissions, and corporate Scope 2 electricity emissions aligned with **CSRD / ESRS E1**. The work is organized into thin vertical slices so each phase produces verified tables in local PostgreSQL before assembling the 3-page Power BI report and portfolio documentation.

## Architecture Decisions

- **Local PostgreSQL + DBeaver + Miniforge:** Connect via `.env` to the existing local PostgreSQL instance (`esrs_energy_monitor` database, explored via DBeaver) inside a Miniforge (`conda`/`mamba`) Python 3.12 environment with three layered schemas (`raw`, `staging`, `marts`). Include an optional `docker-compose.yml` only in Phase 5 for external reviewers.
- **Ember as cross-country source of truth + Fraunhofer Energy-Charts as Austrian QA:** Keeps `marts.fact_electricity_monthly` apples-to-apples across `AT`, `DE`, `CH`, and `EU`, while demonstrating multi-source reconciliation in `staging.qa_at_generation_reconciliation`.
- **Statutory 2030 targets:** Page 1 models Austria's **EAG** 100% renewable target on a national consumption balance basis (`renewable_generation / total_electricity_demand`) alongside domestic generation share; Page 2 benchmarks EU ETS against **Fit-for-55 (`-62%` by 2030 vs. 2005)**.
- **Official Scope 2 factors on Page 3:** Curated, cited multi-year **Umweltbundesamt Austria** (location-based) + **AIB Residual Mix** (market-based) CSV in `data/reference/`, with methodology reconciliation against Ember's Page 1 intensity clearly documented.
- **Power BI Project (`.pbip` / TMDL) + human desktop checkpoint:** Author semantic model, DAX measures, and theme in Git-friendly text format, then refresh, inspect, save `.pbix`, and export PNG/PDF in Power BI Desktop on Windows.

## Dependency Graph

```text
Task 1 (Repo & DB conn)
  └── Task 2 (Schemas & core dims)
        ├── Task 3 (Ember raw) ──► Task 4 (Energy-Charts QA & staging) ──► Task 5 (Electricity marts & EAG)
        ├── Task 6 (EU ETS raw) ──► Task 7 (EU ETS marts & Fit-for-55)
        └── Task 8 (Scope 2 ref CSV & marts)
              └── Task 9 (Unified CLI & end-to-end QA)
                    └── Task 10 (Power BI .pbip / DAX / theme)
                          └── Task 11 (Power BI Desktop refresh & export)
                                └── Task 12 (README, docker-compose, portfolio card)
```

## Task List

### Phase 1: Foundation
- [x] Task 1: Scaffold repo, Python config (`pyproject.toml`, `ruff`, `pytest`, `.env.example`), and PostgreSQL connection module
- [x] Task 2: Create layered schemas (`raw`, `staging`, `marts`) and core dimensions (`dim_date`, `dim_country`, `dim_energy_source`)

### Checkpoint 1: Foundation
- [x] Local PostgreSQL connects cleanly via `.env`, schemas initialize idempotently, `ruff` and `pytest` pass

### Phase 2: Vertical Slice 1 — Electricity & Grid Decarbonization (Page 1)
- [x] Task 3: Build Ember European Electricity extractor and `raw` loader (`AT`, `DE`, `CH`, `EU`)
- [x] Task 4: Build Fraunhofer Energy-Charts Austrian QA extractor and `staging` electricity models + reconciliation table
- [x] Task 5: Build `marts.fact_electricity_monthly`, `vw_esrs_e1_country_summary`, and `vw_austria_decarbonization_targets` (EAG balance) + QA tests

### Checkpoint 2: Electricity Slice
- [x] Ember → PostgreSQL `marts` runs idempotently; Austrian EAG target and cross-country `gCO2/kWh` verified

### Phase 3: Vertical Slice 2 — EU ETS Industrial Emissions (Page 2)
- [x] Task 6: Build EU ETS (EEA/EUTL) extractor and `raw` loader (2005–2025, `AT`, `DE`, `EU`)
- [x] Task 7: Build `marts.dim_ets_sector`, `fact_ets_emissions_annual`, and Fit-for-55 `-62%` trajectory view + QA tests

### Checkpoint 3: EU ETS Slice
- [x] EU ETS 2005–2025 verified emissions, free allocation gap, and Fit-for-55 trajectory verified in PostgreSQL

### Phase 4: Vertical Slice 3 — Corporate Scope 2 & Unified Pipeline (Page 3)
- [x] Task 8: Curate cited `data/reference/austria_scope2_factors.csv` (Umweltbundesamt + E-Control) and build `marts.fact_scope2_factors` & `vw_scope2_scenarios`
- [x] Task 9: Wire unified CLI (`python -m esrs_monitor run-all`) and full data-quality test suite

### Checkpoint 4: Full Data Platform Ready
- [x] Single CLI command populates and validates all 3 slices idempotently in PostgreSQL; all `pytest` and `ruff` checks green

### Phase 4.5: Analytics Engineering Upgrade (`dbt-postgres`)
- [x] Task 9b: Migrate `staging → marts` SQL models into a `dbt-postgres` project with built-in tests (`not_null`, `unique`, `relationships`) and interactive lineage DAG (`dbt docs serve`)

### Phase 5: Power BI Report & Portfolio Polish
- [x] Task 10: Author Power BI semantic model, DAX measures, Scope 2 What-If parameters, and editorial theme JSON (`powerbi/theme.json`)
- [x] Task 11: Install Power BI Desktop, refresh against local PostgreSQL, verify all 3 pages, save `.pbix` (`powerbi/esrs_energy_monitor.pbix`), and export PDF (`powerbi/esrs_energy_monitor.pdf`) *(human checkpoint)*
- [x] Task 12: Write portfolio-grade `README.md`, optional `docker-compose.yml`, and `maniconaji.github.io` featured project snippet

### Checkpoint 5: Complete
- [x] All acceptance criteria met; repo ready to publish on GitHub, LinkedIn, CV, and `maniconaji.github.io`

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Ember or EEA EU ETS bulk download URL changes | High | Pin documented URLs in config, cache downloaded raw files locally in `data/raw/` (gitignored), and add clear error messages + schema checks |
| Local PostgreSQL credentials/port differ from defaults | Med | Drive all connections through `.env` (`.env.example` template) and verify connectivity in Task 1 before writing loaders |
| Power BI `.pbip` preview format quirks on Desktop | Med | Keep TMDL model clean and minimal; provide a clear DAX + visual spec fallback in `powerbi/README.md` if Desktop needs manual binding |
| Scope creep during M.Sc. semester | High | Strict adherence to V1 non-goals (no Streamlit, no Eurostat NACE crosswalk, no Scope 3) and checkpoint review after each slice |

## Open Questions

None — all design decisions were resolved and approved in the design doc.
