"""Data-quality gates. Each check returns (name, passed, detail).

Fabric mapping: Dataflows Gen2 data profiling + pipeline 'Fail' activity /
Notebook assert cells. A failed *critical* gate stops promotion to Gold.
"""
from __future__ import annotations
import pandas as pd


def run_gates(silver_sales: pd.DataFrame, fact: pd.DataFrame,
              dim_product: pd.DataFrame, raw_count: int) -> list[dict]:
    checks = []
    def add(name, ok, detail, critical=True):
        checks.append({"check": name, "passed": bool(ok), "detail": detail, "critical": critical})
    add("sale_id_unique", silver_sales["sale_id"].is_unique,
        f"{silver_sales['sale_id'].duplicated().sum()} duplicate sale_ids")
    add("no_null_keys", silver_sales[["sale_id", "store_id", "product_id"]].notna().all().all(),
        "nulls in key columns")
    add("units_positive", (silver_sales["units"] > 0).all(), "units <= 0 present")
    add("discount_range", silver_sales["discount_pct"].between(0, 0.9).all(), "discount out of [0,0.9]")
    add("revenue_non_negative", (fact["net_revenue"] >= 0).all(), "negative net revenue")
    add("fact_fk_product", fact["product_key"].notna().all(), "orphan product keys in fact")
    add("fact_fk_store", fact["store_id"].notna().all(), "orphan store keys in fact")
    add("scd2_one_current", dim_product.groupby("product_id")["is_current"].sum().eq(1).all(),
        "product without exactly one current SCD2 row")
    add("row_retention", len(silver_sales) / max(raw_count, 1) > 0.95,
        f"kept {len(silver_sales)}/{raw_count} raw rows", critical=False)
    return checks


def assert_gates(checks: list[dict]) -> None:
    failed = [c for c in checks if c["critical"] and not c["passed"]]
    if failed:
        raise RuntimeError(f"Quality gates FAILED: {failed}")
