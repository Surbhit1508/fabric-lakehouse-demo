"""Data contracts: the schema + rules every source must satisfy before Silver.

In Fabric these map to Lakehouse table schemas + Dataflows Gen2 column
profiling / Power Query applied steps. Here they are executable Python so a
contract breach fails the pipeline locally, exactly as a quality gate should.
"""
from __future__ import annotations

SALES_CONTRACT = {
    "sale_id": "string, unique, not null",
    "sale_ts": "timestamp, not null",
    "store_id": "string, FK dim_store",
    "product_id": "string, FK dim_product",
    "units": "int > 0",
    "unit_price": "float > 0",
    "discount_pct": "float in [0, 0.9]",
    "channel": "enum {store, online, pickup}",
}
INVENTORY_CONTRACT = {
    "snapshot_date": "date, not null",
    "store_id": "string, FK dim_store",
    "product_id": "string, FK dim_product",
    "on_hand": "int >= 0",
    "reorder_point": "int >= 0",
}
PRODUCT_CONTRACT = {
    "product_id": "string, unique per version",
    "product_name": "string, not null",
    "category": "string, not null",
    "brand": "string",
    "list_price": "float > 0",
    "effective_date": "date (SCD2 version start)",
}
STORE_CONTRACT = {
    "store_id": "string, unique",
    "store_name": "string, not null",
    "city": "string", "state": "string", "region": "string",
    "format": "enum {supercenter, neighborhood, online_dc}",
}
CONTRACTS = {"sales": SALES_CONTRACT, "inventory": INVENTORY_CONTRACT,
             "products": PRODUCT_CONTRACT, "stores": STORE_CONTRACT}
