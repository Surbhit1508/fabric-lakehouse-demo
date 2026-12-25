# Data contracts

Executable definitions live in `src/fabric_lakehouse/contracts.py`.
Summary: sales (`sale_id` unique, FKs to store/product, units>0, discount in
[0,0.9], channel enum), inventory (weekly snapshots, on_hand>=0), products
(SCD2 versions keyed by product_id+effective_date), stores (12 stores,
format enum). Breaking change policy: additive columns are minor; renaming/
removing/retyping is major and requires a new Bronze table version + backfill
plan. Producers must land data by 01:30 CT for the 02:00 pipeline; late data
is picked up by the next incremental run via the watermark, never by manual
edits to Gold.
