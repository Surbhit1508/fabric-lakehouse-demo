"""Synthetic retail data generator (deterministic, seeded).

Mimics a Walmart-style assortment/sales/inventory feed. Deliberately injects
~0.5% dirty rows (duplicates, null keys, negative units) so the Silver
quality gates have something real to catch. No real Walmart data is used.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

CATEGORIES = ["Grocery", "Electronics", "Home", "Apparel", "Health", "Toys", "Auto", "Garden"]
BRANDS = ["GreatValue", "Equate", "Mainstays", "onn", "WonderNation", "OzarkTrail", "TimeAndTru", "George"]
CITIES = [("Bentonville", "AR"), ("Fayetteville", "AR"), ("Dallas", "TX"), ("Austin", "TX"),
          ("Kansas City", "MO"), ("Tulsa", "OK"), ("Memphis", "TN"), ("Nashville", "TN"),
          ("Denver", "CO"), ("Phoenix", "AZ"), ("Atlanta", "GA"), ("Charlotte", "NC")]


def generate(days: int = 90, n_products: int = 200, seed: int = 42,
             start: str = "2026-09-01") -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    stores = pd.DataFrame([{
        "store_id": f"S{i+1:03d}", "store_name": f"Store {1000+i*7}",
        "city": c, "state": s, "region": ["South", "Central", "West", "East"][i % 4],
        "format": ["supercenter", "neighborhood", "supercenter", "online_dc"][i % 4],
    } for i, (c, s) in enumerate(CITIES)])

    base_price = np.round(rng.lognormal(2.6, 0.9, n_products), 2)
    products = pd.DataFrame({
        "product_id": [f"P{i+1:04d}" for i in range(n_products)],
        "product_name": [f"{CATEGORIES[i % 8]} Item {i+1}" for i in range(n_products)],
        "category": [CATEGORIES[i % 8] for i in range(n_products)],
        "brand": [BRANDS[i % 8] for i in range(n_products)],
        "list_price": base_price,
        "effective_date": pd.Timestamp(start).date(),
    })
    # SCD2 source: ~15% of products get a price/category change mid-period.
    changed = products.sample(frac=0.15, random_state=seed).copy()
    changed["list_price"] = np.round(changed["list_price"] * rng.uniform(0.85, 1.2, len(changed)), 2)
    changed["effective_date"] = (pd.Timestamp(start) + pd.Timedelta(days=days // 2)).date()
    product_versions = pd.concat([products, changed], ignore_index=True)

    dates = pd.date_range(start, periods=days, freq="D")
    rows_per_day = rng.integers(550, 800, days)
    n = int(rows_per_day.sum())
    sale_date = np.repeat(dates, rows_per_day)
    dow_factor = np.where(pd.Series(sale_date).dt.dayofweek >= 5, 1.35, 1.0)
    keep = rng.random(n) < (dow_factor / 1.35)
    sale_date = sale_date[keep]; n = len(sale_date)
    prod_idx = rng.integers(0, n_products, n)
    price = base_price[prod_idx] * rng.uniform(0.92, 1.05, n)
    sales = pd.DataFrame({
        "sale_id": [f"TX{i:07d}" for i in range(n)],
        "sale_ts": sale_date + pd.to_timedelta(rng.integers(6 * 3600, 23 * 3600, n), unit="s"),
        "store_id": rng.choice(stores["store_id"], n),
        "product_id": products["product_id"].values[prod_idx],
        "units": rng.integers(1, 6, n),
        "unit_price": np.round(price, 2),
        "discount_pct": np.round(rng.choice([0, 0, 0, 0.05, 0.1, 0.2, 0.3], n), 2),
        "channel": rng.choice(["store", "online", "pickup"], n, p=[0.68, 0.2, 0.12]),
    })
    # Inject dirty rows: duplicates, null keys, negative units.
    dirty = sales.sample(120, random_state=seed).copy()
    dirty.iloc[:60] = sales.iloc[:60].values                      # exact dupes
    dirty.iloc[60:90, dirty.columns.get_loc("product_id")] = None  # null FK
    dirty.iloc[90:, dirty.columns.get_loc("units")] = -2           # invalid units
    dirty["sale_id"] = [f"TXD{i:05d}" if i >= 60 else s for i, s in enumerate(dirty["sale_id"])]
    sales_raw = pd.concat([sales, dirty], ignore_index=True).sample(frac=1, random_state=seed)

    inv_dates = dates[::7]
    inv = pd.DataFrame([
        {"snapshot_date": d.date(), "store_id": s, "product_id": p,
         "on_hand": int(rng.integers(0, 220)), "reorder_point": int(rng.integers(15, 60))}
        for d in inv_dates for s in stores["store_id"]
        for p in rng.choice(products["product_id"], min(60, n_products), replace=False)])
    return {"sales": sales_raw, "inventory": inv,
            "products": product_versions, "stores": stores}


def generate_incremental_day(day_offset: int = 90, seed: int = 99) -> pd.DataFrame:
    """One extra day of sales for the incremental-load demo (new sale_ids)."""
    frames = generate(days=1, seed=seed, start=str(pd.Timestamp("2026-09-01") + pd.Timedelta(days=day_offset)))
    df = frames["sales"].dropna(subset=["product_id"])
    df = df[df["units"] > 0].copy()
    df["sale_id"] = [f"TXI{day_offset}{i:05d}" for i in range(len(df))]
    return df
