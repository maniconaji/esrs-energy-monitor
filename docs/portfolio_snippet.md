# Portfolio & CV Snippets — Austria & EU Decarbonization & ESRS E1 Monitor

Ready-to-use copy for `maniconaji.github.io`, CV (EN & DE), and LinkedIn.

---

## 1. Website Project Card (`maniconaji.github.io/assets/js/site.js`)

Copy `docs/img/page1_grid.png` (or `page3_scope2.png`) into `maniconaji.github.io/assets/img/showcase/esrs_energy_monitor_p1.png` and insert this object at the top of `PROJECTS` in `assets/js/site.js`:

```js
    {
        id: "esrs-energy-monitor",
        year: "Dec 2026",
        categories: ["engineering", "dataviz"],
        badge: { en: "ESG & Energy BI", de: "ESG & Energie BI" },
        image: "assets/img/showcase/esrs_energy_monitor_p1.png",
        imageFit: "object-contain bg-white p-2",
        title: {
            en: "Austria & EU Decarbonization & ESRS E1 Monitor",
            de: "Österreich & EU Dekarbonisierungs- & ESRS-E1-Monitor"
        },
        desc: {
            en: "End-to-end Python ETL, PostgreSQL, dbt, and Power BI analytics platform tracking Austria's statutory EAG 2030 target, EU ETS Fit-for-55 trajectory, and ESRS E1-6 corporate Scope 2 emissions.",
            de: "End-to-End-Datenplattform (Python ETL, PostgreSQL, dbt & Power BI) für das österreichische EAG-2030-Ziel, EU-ETS-Fit-for-55-Emissionen und Scope-2-Szenarien nach ESRS E1-6."
        },
        highlights: {
            en: [
                "Layered PostgreSQL star schema (raw → staging → marts) with dbt lineage DAG, pytest QA & Fraunhofer cross-validation",
                "3-page Power BI report with DAX Scope 2 What-If simulator using official Umweltbundesamt & E-Control factors"
            ],
            de: [
                "Geschichtetes PostgreSQL-Sternschema (raw → staging → marts) mit dbt-Lineage-DAG, pytest-QA & Fraunhofer-Abgleich",
                "3-seitiger Power-BI-Bericht inkl. interaktivem Scope-2-Simulator auf Basis offizieller UBA- & E-Control-Faktoren"
            ]
        },
        tags: ["Python", "PostgreSQL", "dbt", "Power BI", "DAX", "CSRD / ESRS E1"],
        repo: "https://github.com/maniconaji/esrs-energy-monitor"
    },
```

---

## 2. CV Bullets

### English
- **Austria & EU Decarbonization & ESRS E1 Monitor (`Python, PostgreSQL, dbt, Power BI, DAX`):** Built an idempotent end-to-end analytics pipeline ingesting 26,000+ rows of Ember electricity, Fraunhofer Energy-Charts QA, EEA EU ETS (2005–2025), and official Umweltbundesamt / E-Control Scope 2 datasets into a layered PostgreSQL star schema (`raw → staging → marts`) with dbt lineage/tests, automated `pytest` data-quality checks, and a 3-page Power BI report featuring an interactive ESRS E1-6 Scope 2 What-If simulator.

### Deutsch
- **Österreich & EU Dekarbonisierungs- & ESRS-E1-Monitor (`Python, PostgreSQL, dbt, Power BI, DAX`):** Entwicklung einer idempotenten End-to-End-Datenpipeline (Ember, Fraunhofer Energy-Charts QA, EEA EU ETS 2005–2025 sowie offizielle Umweltbundesamt- & E-Control-Faktoren) in einem geschichteten PostgreSQL-Sternschema (`raw → staging → marts`) mit `dbt`-Lineage/Tests, `pytest`-Datenqualitätsprüfungen und einem 3-seitigen Power-BI-Dashboard inkl. interaktivem Scope-2-Simulator (ESRS E1-6).
