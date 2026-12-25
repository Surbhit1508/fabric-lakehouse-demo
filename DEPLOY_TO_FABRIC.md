# Deploy to a real Microsoft Fabric trial (step by step)

Honest scope: this repo is a local simulation. These steps turn it into a real
Fabric build on a free trial (60 days, F64 trial capacity at time of writing).

1. **Trial + workspace**: app.fabric.microsoft.com -> start Fabric trial ->
   create workspace `retail-lakehouse`, assign trial capacity.
2. **Lakehouse**: New item -> Lakehouse `lh_retail`. Note workspace/lakehouse
   GUIDs from the URL; paste them into `fabric/dataflow_gen2.json`.
3. **Bronze**: Upload `onelake/bronze/*` Parquet folders to Lakehouse
   Files/, or generate in a Notebook: paste `src/fabric_lakehouse/datagen.py`
   and write Delta: `df.write.format("delta").saveAsTable("bronze_sales")`
   (Spark) / `deltalake` write from a Python notebook.
4. **Silver**: New Dataflow Gen2 `df_silver_sales`, paste the Power Query M
   from `fabric/dataflow_gen2.json`, destination = Lakehouse table
   `silver_sales`. Check data profiling for nulls/duplicates.
5. **Gold**: New Notebook, paste `notebooks/pyspark_equivalent.py`, adapt
   paths to `Tables/fact_sales` etc. Run; verify row counts vs local metrics.
6. **Warehouse (optional)**: New Warehouse, create views over Gold tables;
   run `sql/kpi_queries.sql` (T-SQL) in the SQL query editor.
7. **Real-time (optional)**: New Eventhouse, ingest `fact_sales` as `Sales`,
   run `kql/kpi_queries.kql`.
8. **Pipeline**: New Data pipeline, recreate activities from
   `fabric/pipeline.json` (Copy -> Dataflow -> Notebook -> Fail-on-DQ ->
   semantic model refresh), schedule daily 02:00 CT.
9. **Semantic model + report**: From Lakehouse, New semantic model (Direct
   Lake) over Gold tables, relationships fact->dims, measures
   `Net Revenue = SUM(fact_sales[net_revenue])`, build report matching
   `outputs/dashboard.html`.
10. **Git integration**: Workspace settings -> Git integration -> connect
    this GitHub repo; commit Fabric items alongside this code.
11. **Governance**: Apply sensitivity labels, workspace roles (Admin/Member/
    Viewer), and OneLake data access roles per region if demoing security.

After step 5 you can truthfully say you built it *in Fabric*; before that,
say "Fabric-style lakehouse, local simulation, deployment-ready".
