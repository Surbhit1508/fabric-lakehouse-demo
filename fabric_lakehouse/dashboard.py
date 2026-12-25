"""Sample dashboard: dependency-free SVG charts + HTML (Power BI stand-in)."""
from __future__ import annotations
from pathlib import Path
import pandas as pd


def _bar_svg(df: pd.DataFrame, label: str, value: str, title: str, color="#2563eb") -> str:
    df = df.sort_values(value, ascending=False).head(10)
    mx, w, bh = df[value].max(), 640, 26
    h = bh * len(df) + 50
    bars = [f'<text x="10" y="24" font-size="16" font-weight="bold">{title}</text>']
    for i, (_, r) in enumerate(df.iterrows()):
        y = 40 + i * bh; bw = int((w - 240) * r[value] / mx)
        bars.append(f'<text x="10" y="{y+16}" font-size="12">{r[label]}</text>'
                    f'<rect x="170" y="{y}" width="{bw}" height="18" fill="{color}"/>'
                    f'<text x="{178+bw}" y="{y+14}" font-size="12">${r[value]:,.0f}</text>')
    return f'<svg width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">' + "".join(bars) + "</svg>"


def _line_svg(df: pd.DataFrame, title: str) -> str:
    vals = df["revenue"].tolist(); mx, mn = max(vals), min(vals)
    w, h = 900, 260
    pts = " ".join(f"{20 + i*(w-40)/max(len(vals)-1,1):.0f},{h-30-(v-mn)/(mx-mn+1e-9)*(h-70):.0f}"
                   for i, v in enumerate(vals))
    return (f'<svg width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" font-family="sans-serif">'
            f'<text x="10" y="24" font-size="16" font-weight="bold">{title}</text>'
            f'<polyline points="{pts}" fill="none" stroke="#059669" stroke-width="2"/></svg>')


def write_dashboard(gold: dict, metrics: dict, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Retail Lakehouse Dashboard</title>
<style>body{{font-family:sans-serif;margin:32px;color:#111}} .kpis{{display:flex;gap:16px;flex-wrap:wrap}}
.kpi{{border:1px solid #ddd;border-radius:12px;padding:16px 20px}} .kpi b{{font-size:24px;display:block}}</style></head><body>
<h1>Retail Lakehouse - Sample Dashboard</h1>
<p>Local simulation of a Fabric Lakehouse + Power BI semantic model. Synthetic data only.</p>
<div class="kpis">
<div class="kpi">Net revenue<b>${metrics['total_net_revenue']:,.0f}</b></div>
<div class="kpi">Transactions<b>{metrics['fact_rows']:,}</b></div>
<div class="kpi">Units<b>{metrics['total_units']:,}</b></div>
<div class="kpi">Avg transaction<b>${metrics['avg_transaction_value']:,.2f}</b></div>
<div class="kpi">Quality gates<b>{metrics['quality_checks_passed']}</b></div></div>
{_line_svg(gold['agg_daily_sales'], 'Daily net revenue')}
{_bar_svg(gold['agg_category_sales'], 'category', 'revenue', 'Revenue by category')}
{_bar_svg(gold['agg_store_sales'].assign(store=lambda d: d.city + ', ' + d.state), 'store', 'revenue', 'Revenue by store', '#7c3aed')}
</body></html>"""
    p = out / "dashboard.html"; p.write_text(html); return p
