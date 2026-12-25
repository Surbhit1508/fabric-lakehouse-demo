import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pandas as pd
from fabric_lakehouse.datagen import generate, generate_incremental_day
from fabric_lakehouse.pipeline import build_scd2, clean_sales, build_gold, run


def test_datagen_shapes():
    f = generate(days=10, n_products=50)
    assert len(f["stores"]) == 12 and len(f["products"]) >= 50
    assert {"sale_id", "store_id", "product_id", "units"} <= set(f["sales"].columns)


def test_clean_removes_dirty_rows():
    raw = generate(days=10)["sales"]
    clean, stats = clean_sales(raw)
    assert stats["rejected"] > 0
    assert clean["sale_id"].is_unique and (clean["units"] > 0).all()
    assert clean["product_id"].notna().all()


def test_scd2_one_current_per_product():
    dim = build_scd2(generate()["products"])
    assert dim.groupby("product_id")["is_current"].sum().eq(1).all()
    assert (dim.groupby("product_id").size() > 1).any()  # versions exist


def test_gold_fact_revenue_and_fk():
    f = generate(days=15)
    sales, _ = clean_sales(f["sales"])
    gold = build_gold(sales, build_scd2(f["products"]), f["stores"], f["inventory"])
    fact = gold["fact_sales"]
    assert len(fact) == len(sales)
    assert fact["product_key"].notna().all() and (fact["net_revenue"] >= 0).all()
    assert abs(fact["net_revenue"].sum() - gold["agg_daily_sales"]["revenue"].sum()) < 1.0


def test_incremental_ids_unique():
    extra = generate_incremental_day()
    assert extra["sale_id"].is_unique and extra["sale_id"].str.startswith("TXI").all()


def test_end_to_end(tmp_path):
    result = run(tmp_path)
    m = result["metrics"]
    assert m["fact_rows"] > 10_000 and m["total_net_revenue"] > 0
    assert all(c["passed"] for c in result["checks"] if c["critical"])
    assert (tmp_path / "onelake" / "gold" / "fact_sales" / "_delta_log").exists()
