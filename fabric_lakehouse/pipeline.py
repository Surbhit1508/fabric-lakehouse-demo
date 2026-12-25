"""Bronze -> Silver -> Gold medallion pipeline (local Fabric simulation).

Fabric mapping
--------------
Bronze  = OneLake Lakehouse Files/ landing zone, raw Delta tables
Silver  = Lakehouse Tables/, cleaned + conformed (Notebook / Dataflow Gen2)
Gold    = Warehouse star schema + semantic model aggregates
Storage = partitioned Parquet + a _delta_log-style JSON manifest per table
          (honest local stand-in for Delta Lake; swap in delta-rs / Fabric
          Delta tables with the same folder layout, see fabric/DEPLOY_TO_FABRIC.md)
"""
from __future__ import annotations
import json, time
from pathlib import Path
import pandas as pd

from .datagen import generate, generate_incremental_day
from .quality import run_gates, assert_gates


def _write_table(df: pd.DataFrame, path: Path, partition: str | None = None) -> dict:
    path.mkdir(parents=True, exist_ok=True)
    if partition and partition in df.columns:
        df.to_parquet(path, partition_cols=[partition], index=False)
    else:
        df.to_parquet(path / "data.parquet", index=False)
    manifest = {"table": path.name, "rows": int(len(df)), "columns": list(df.columns),
                "partition": partition, "written_at": pd.Timestamp.now(tz="UTC").isoformat(),
                "format": "parquet (Delta-style layout; _delta_log manifest simulated)"}
    log = path / "_delta_log"; log.mkdir(exist_ok=True)
    (log / "00000000000000000000.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def build_scd2(products: pd.DataFrame) -> pd.DataFrame:
    """Type-2 slowly changing dimension for products."""
    p = products.sort_values(["product_id", "effective_date"]).copy()
    p["effective_date"] = pd.to_datetime(p["effective_date"])
    p["end_date"] = p.groupby("product_id")["effective_date"].shift(-1) - pd.Timedelta(days=1)
    p["is_current"] = p["end_date"].isna()
    p["end_date"] = p["end_date"].fillna(pd.Timestamp("9999-12-31"))
    p.insert(0, "product_key", range(1, len(p) + 1))
    return p


def clean_sales(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    before = len(raw)
    df = raw.drop_duplicates(subset=["sale_id"], keep="first")
    df = df.dropna(subset=["sale_id", "store_id", "product_id"])
    df = df[(df["units"] > 0) & (df["unit_price"] > 0) & df["discount_pct"].between(0, 0.9)]
    df = df.copy()
    df["sale_date"] = pd.to_datetime(df["sale_ts"]).dt.date
    stats = {"raw_rows": before, "silver_rows": len(df), "rejected": before - len(df)}
    return df, stats


def build_gold(sales: pd.DataFrame, dim_product: pd.DataFrame,
               stores: pd.DataFrame, inventory: pd.DataFrame) -> dict[str, pd.DataFrame]:
    # Point-in-time join: sale -> product version effective on sale date (SCD2).
    s = sales.copy(); s["sale_date"] = pd.to_datetime(s["sale_date"])
    merged = s.merge(dim_product, on="product_id", how="left", suffixes=("", "_dim"))
    merged = merged[(merged["sale_date"] >= merged["effective_date"]) &
                    (merged["sale_date"] <= merged["end_date"])]
    fact = merged.assign(
        gross_revenue=lambda d: (d["units"] * d["unit_price"]).round(2),
        net_revenue=lambda d: (d["units"] * d["unit_price"] * (1 - d["discount_pct"])).round(2),
        date_key=lambda d: d["sale_date"].dt.strftime("%Y%m%d").astype(int),
    )[["sale_id", "date_key", "sale_date", "store_id", "product_key", "product_id",
       "channel", "units", "unit_price", "discount_pct", "gross_revenue", "net_revenue"]]
    dates = pd.date_range(fact["sale_date"].min(), fact["sale_date"].max(), freq="D")
    dim_date = pd.DataFrame({"date_key": dates.strftime("%Y%m%d").astype(int), "date": dates.date,
        "year": dates.year, "month": dates.month, "day": dates.day,
        "day_of_week": dates.day_name(), "is_weekend": dates.dayofweek >= 5})
    daily = fact.groupby("sale_date").agg(revenue=("net_revenue", "sum"), units=("units", "sum"),
                                          transactions=("sale_id", "count")).reset_index()
    by_store = fact.merge(stores, on="store_id").groupby(
        ["store_id", "city", "state", "region"], as_index=False).agg(
        revenue=("net_revenue", "sum"), transactions=("sale_id", "count"))
    by_cat = fact.merge(dim_product[["product_key", "category"]], on="product_key").groupby(
        "category", as_index=False).agg(revenue=("net_revenue", "sum"), units=("units", "sum"))
    latest_inv = inventory[inventory["snapshot_date"] == inventory["snapshot_date"].max()].copy()
    stock_risk = latest_inv.assign(
        status=lambda d: ["out_of_stock" if v == 0 else "below_reorder" if v < r else "ok"
                          for v, r in zip(d["on_hand"], d["reorder_point"])])
    return {"fact_sales": fact, "dim_product": dim_product, "dim_store": stores,
            "dim_date": dim_date, "agg_daily_sales": daily, "agg_store_sales": by_store,
            "agg_category_sales": by_cat, "agg_stock_risk": stock_risk}


def run(root: Path, incremental: bool = False) -> dict:
    t0 = time.time()
    lake = root / "onelake"  # local OneLake simulation
    state_file = lake / "_state.json"
    frames = generate()
    bronze, silver, gold = lake / "bronze", lake / "silver", lake / "gold"

    manifests = {}
    for name, df in frames.items():
        part = None
        if name == "sales":
            df = df.copy(); df["sale_date"] = pd.to_datetime(df["sale_ts"]).dt.date; part = "sale_date"
        manifests[f"bronze.{name}"] = _write_table(df, bronze / name, part)

    sales, stats = clean_sales(frames["sales"])
    if incremental:
        extra_raw = generate_incremental_day()
        extra, _ = clean_sales(extra_raw)
        sales = pd.concat([sales, extra]).drop_duplicates(subset=["sale_id"], keep="first")
        stats["incremental_rows_added"] = int(len(extra))
    dim_product = build_scd2(frames["products"])
    _write_table(sales.assign(sale_date=pd.to_datetime(sales["sale_date"]).dt.date),
                 silver / "sales", "sale_date")
    _write_table(dim_product, silver / "dim_product_scd2")

    gold_tables = build_gold(sales, dim_product, frames["stores"], frames["inventory"])
    for name, df in gold_tables.items():
        part = "sale_date" if name == "fact_sales" else None
        d = df.copy()
        if part: d["sale_date"] = pd.to_datetime(d["sale_date"]).dt.date
        manifests[f"gold.{name}"] = _write_table(d, gold / name, part)

    checks = run_gates(sales, gold_tables["fact_sales"], dim_product, stats["raw_rows"])
    assert_gates(checks)
    fact = gold_tables["fact_sales"]
    metrics = {
        **stats, "fact_rows": int(len(fact)),
        "total_net_revenue": round(float(fact["net_revenue"].sum()), 2),
        "total_units": int(fact["units"].sum()),
        "avg_transaction_value": round(float(fact["net_revenue"].mean()), 2),
        "stores": int(fact["store_id"].nunique()), "products_sold": int(fact["product_id"].nunique()),
        "date_range": [str(fact["sale_date"].min().date()), str(fact["sale_date"].max().date())],
        "scd2_product_versions": int(len(dim_product)),
        "quality_checks_passed": f"{sum(c['passed'] for c in checks)}/{len(checks)}",
        "runtime_seconds": round(time.time() - t0, 2),
        "incremental": incremental,
    }
    (root / "outputs").mkdir(exist_ok=True)
    (root / "outputs" / "metrics.json").write_text(json.dumps(
        {"metrics": metrics, "quality_checks": checks, "manifests": manifests}, indent=2, default=str))
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps({"watermark_sale_date": metrics["date_range"][1],
                                      "last_run": pd.Timestamp.now(tz="UTC").isoformat()}, indent=2))
    return {"metrics": metrics, "checks": checks, "gold": gold_tables}
