# Cost & performance notes (Fabric)

- **Capacity**: F2/F4 suffices for this demo volume; trial is F64. Pause
  capacity when idle - Fabric bills CU while running, storage is cheap.
- **Direct Lake** semantic models avoid import refresh cost and read Delta
  directly; keep Gold tables V-ORDERed and avoid huge string columns in fact.
- **Partition pruning**: date partitions + predicate pushdown keep SQL
  endpoint scans small; avoid over-partitioning (store x date = tiny files).
- **File size**: target 128MB-1GB Parquet files; `OPTIMIZE` compacts small
  files from incremental appends. `VACUUM` old versions after retention.
- **Dataflow Gen2 vs Notebook**: Dataflows are great for Silver shaping by
  analysts; heavy joins/SCD2 belong in Spark Notebooks (cheaper CU at scale).
- **Shortcuts** to ADLS/S3 avoid duplicate storage/egress for Bronze.
- Local demo: ~50k fact rows build in seconds; the same code shape scales by
  swapping pandas for Spark (see `notebooks/pyspark_equivalent.py`).
