# Retail Lakehouse — Microsoft Fabric-Style Medallion Platform

A production-shaped retail data platform: synthetic Walmart-style sales +
inventory feeds land in **Bronze**, get contract-checked and conformed in
**Silver**, and are modeled as an **SCD2 star schema in Gold** with quality
gates, incremental idempotent loads, KPI SQL/KQL, and a sample dashboard.

> **Honest framing:** this runs locally as a faithful simulation of Microsoft
> Fabric concepts (OneLake, Lakehouse, Dataflows Gen2, Data Factory
> pipelines, Eventhouse KQL, Direct Lake). It is **not** production Fabric
> experience. `DEPLOY_TO_FABRIC.md` is the step-by-step path to deploy
> the same design onto a real Fabric trial.

## Verified results (local run)

| Metric | Value |
|---|---|
| Raw sales rows (90 days, 12 stores, 200 products) | 49,733 |
| Dirty rows rejected by Silver gates | 120 |
| Gold fact rows | 49,613 (50,106 after incremental day) |
| Net revenue modeled | $2,424,144.77 |
| Units / avg transaction | 148,751 / $48.86 |
| SCD2 product versions | 230 (200 products) |
| Quality gates | **9/9 passed** |
| Runtime | ~1.2 s |

## Architecture

```mermaid
flowchart LR
  SRC[Retail feeds<br/>sales · inventory · products · stores] --> BRONZE
  subgraph OneLake
    BRONZE[Bronze<br/>raw partitioned Parquet<br/>Delta-style + manifest]
    SILVER[Silver<br/>dedupe · null/FK checks<br/>contracts · SCD2 dim]
    GOLD[Gold<br/>fact_sales + dims<br/>aggregates]
    BRONZE --> SILVER --> GOLD
  end
  GOLD --> SQL[Warehouse SQL KPIs]
  GOLD --> KQL[Eventhouse KQL]
  GOLD --> BI[Direct Lake semantic model<br/>sample dashboard.html]
  DQ{{Quality gates<br/>fail = no Gold promotion}} -.-> SILVER
  DQ -.-> GOLD
```

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 demo.py    # generate -> bronze -> silver -> gold -> gates -> KPIs -> dashboard
python3 demo.py --incremental  # append next day, idempotent on sale_id
python3 -m pytest tests -q  # 6 tests
open outputs/dashboard.html
```

## What's inside

- `fabric_lakehouse/datagen.py` — seeded synthetic generator with
  deliberately dirty rows (dupes, null FKs, negative units) for the gates.
- `fabric_lakehouse/contracts.py` — executable data contracts.
- `fabric_lakehouse/pipeline.py` — medallion pipeline, SCD2 builder,
  point-in-time fact join, partitioned Parquet + `_delta_log` manifests,
  watermark state, metrics/observability output.
- `fabric_lakehouse/quality.py` — 9 DQ gates; critical failure stops Gold.
- `kpi_queries.sql` · `kpi_queries.kql` — KPI queries for Fabric
  Warehouse and Eventhouse.
- `pyspark_equivalent.py` — Spark version for a Fabric Notebook.
- `dataflow_gen2.json` · `pipeline.json` · `ONELAKE_LAYOUT.md` ·
  `DEPLOY_TO_FABRIC.md` — Dataflow Gen2, Data Factory pipeline, OneLake
  layout, and the full Fabric-trial deployment guide.
- `architecture.md` · `data_contracts.md` · `cost_performance.md` —
  architecture decisions, data contracts, cost/performance notes.

## Design highlights

Medallion replayability, SCD2 point-in-time correctness, idempotent
incremental loads, contract-first producers, fail-loud quality gates,
partition pruning by `sale_date`, and metrics on every run. See
`architecture.md`.

## Resume bullet (use only after you run and review it)

> Built a Fabric-style medallion lakehouse (Bronze/Silver/Gold) modeling
> 49.6K retail transactions into an SCD2 star schema with data contracts,
> 9 automated quality gates, incremental idempotent loads, and SQL/KQL KPI
> layer; deployment-ready for Microsoft Fabric (OneLake, Dataflows Gen2,
> Data Factory) with CI and tests.

Synthetic data only. No real Walmart data, systems, or credentials.
