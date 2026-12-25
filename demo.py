#!/usr/bin/env python3
"""End-to-end demo: generate -> bronze -> silver -> gold -> gates -> KPIs -> dashboard."""
import argparse, json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fabric_lakehouse.pipeline import run
from fabric_lakehouse.dashboard import write_dashboard

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--incremental", action="store_true")
    args = ap.parse_args()
    result = run(ROOT, incremental=args.incremental)
    m = result["metrics"]
    print("=" * 64); print("FABRIC-STYLE LAKEHOUSE DEMO (local simulation, synthetic data)")
    print("=" * 64)
    for k, v in m.items(): print(f"  {k:26} {v}")
    print("\nQuality gates:")
    for c in result["checks"]:
        print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['check']}: {c['detail']}")
    # KPI SQL against Gold via SQLite (Fabric Warehouse T-SQL equivalents in sql/).
    con = sqlite3.connect(":memory:")
    for name in ["fact_sales", "dim_product", "dim_store"]:
        result["gold"][name].assign(
            sale_date=lambda d: d["sale_date"].astype(str) if "sale_date" in d else None
        ).to_sql(name, con, index=False) if name == "fact_sales" else \
            result["gold"][name].astype(str).to_sql(name, con, index=False)
    print("\nTop 5 categories by net revenue (SQL on Gold):")
    for cat, rev in con.execute(
        "SELECT p.category, ROUND(SUM(f.net_revenue),2) FROM fact_sales f "
        "JOIN dim_product p ON CAST(f.product_key AS TEXT)=p.product_key "
        "GROUP BY p.category ORDER BY 2 DESC LIMIT 5"):
        print(f"  {cat:14} ${rev:,.2f}")
    dash = write_dashboard(result["gold"], m, ROOT / "outputs")
    print(f"\nDashboard: {dash}\nMetrics:   {ROOT/'outputs'/'metrics.json'}\nOneLake:   {ROOT/'onelake'}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
