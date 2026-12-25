# OneLake folder layout (local mirror in `onelake/`)

```
onelake/
  bronze/            <- Lakehouse Files/ landing + raw Delta tables
    sales/  sale_date=2026-09-01/*.parquet ... _delta_log/
    inventory/ products/ stores/
  silver/            <- Lakehouse Tables/ conformed
    sales/  dim_product_scd2/
  gold/              <- Warehouse star schema (Direct Lake semantic model source)
    fact_sales/ dim_product/ dim_store/ dim_date/
    agg_daily_sales/ agg_store_sales/ agg_category_sales/ agg_stock_risk/
  _state.json        <- incremental watermark (Fabric: pipeline parameter / control table)
```

In real Fabric each table folder is a Delta table in OneLake; shortcuts can
point Bronze at ADLS Gen2/S3 without copying data. Partition `fact_sales` by
`sale_date`; Z-ORDER/V-ORDER by `store_id, product_id` for Direct Lake scans.
