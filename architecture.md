# Architecture & design decisions

- **Medallion**: Bronze (raw, append-only, replayable) -> Silver (cleaned,
  conformed, contract-enforced) -> Gold (star schema + aggregates). Any Gold
  bug is fixable by replaying Silver/Bronze; nothing is destructively edited.
- **SCD2 products**: price/category history preserved; fact joins the version
  effective on the sale date, so historical revenue by category is correct
  after a reclassification. One `is_current` row per product is a DQ gate.
- **Incremental + idempotent**: watermark in `_state.json`; re-running a day
  dedupes on `sale_id`, so retries never double-count. `--incremental`
  appends a new day the same way a Fabric pipeline parameter would.
- **Quality gates before Gold promotion**: uniqueness, null keys, ranges,
  FK integrity, SCD2 integrity. Critical failure = pipeline fails loudly.
- **Observability**: every run writes `outputs/metrics.json` (row counts,
  rejected rows, revenue, runtime, gate results, table manifests) - the
  local equivalent of Fabric Monitoring hub + pipeline run history.
- **Partitioning**: `sale_date` partitions prune daily/monthly queries;
  store/product are low-cardinality and better as Z-ORDER/V-ORDER keys.
- **Contracts first**: `src/fabric_lakehouse/contracts.py` is the source of
  truth producers code against; see `docs/data_contracts.md`.
