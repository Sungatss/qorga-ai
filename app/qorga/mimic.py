"""Fleet mimic diagram ("мнемосхема") built from real metadata and predictions only.

Zones are workshops from assets.csv; inside a zone, assets are grouped by type and sorted by id.
Positions are NOT a plant layout and no connections are drawn (stated in the legend).
Each symbol is a plain link: diagram -> asset card; the inspection queue links back here with
?hl=<asset>&focus=<workshop> so the same asset is highlighted. No custom components."""
import base64
from functools import lru_cache
from html import escape
from urllib.parse import urlencode

import pandas as pd

from pm.texts import ASSET_TYPES, FAULT_NAMES, fmt_risk

from .theme import BANDS, TOKENS, mode

TYPE_ORDER = ["motor", "pump", "fan", "gearbox"]

# Simplified schematic symbols (viewBox 0 0 20 20). `.b` = body (filled when attention), `.g` = glyph.
SYMBOL = {
    "motor": '<circle class="b" cx="10" cy="10" r="7.2"/><path class="g" d="M6.6 13.2V6.8l3.4 4.2 3.4-4.2v6.4"/>',
    "pump": '<circle class="b" cx="10" cy="10" r="7.2"/><path class="g gf" d="M8 6.4v7.2l6.2-3.6z"/>',
    "fan": '<circle class="b" cx="10" cy="10" r="7.2"/><path class="g" d="M10 10V4.6M10 10l4.7 2.7M10 10l-4.7 2.7"/>',
    "gearbox": '<rect class="b" x="2.8" y="4.4" width="14.4" height="11.2" rx="1.6"/>'
               '<circle class="g" cx="7.7" cy="10" r="2.3"/><circle class="g" cx="12.3" cy="10" r="2.3"/>',
}
BADGE = {"high": '<path class="k" d="M15.2 0.6l4.6 7.6h-9.2z"/>',      # ▲ priority shape
         "medium": '<path class="k" d="M15.2 0.4l4.2 4.2-4.2 4.2-4.2-4.2z"/>'}  # ◆



@lru_cache(maxsize=64)
def icon(asset_type: str, state: str, theme: str) -> str:
    """data-URI SVG for one type x state with explicit theme colours (images cannot use currentColor)."""
    k = TOKENS[theme]
    if state == "high":
        body, edge, glyph, badge, bedge = k["critical"], k["critical"], k["critical_glyph"], k["critical"], k["surface"]
    elif state == "medium":
        body, edge, glyph, badge, bedge = k["serious"], k["serious_edge"], k["serious_glyph"], k["serious"], k["serious_edge"]
    else:
        body, edge, glyph, badge, bedge = "none", k["low"], k["low"], None, None
    svg = (SYMBOL[asset_type].replace('class="b"', f'fill="{body}" stroke="{edge}" stroke-width="1.5"')
           .replace('class="g gf"', f'fill="{glyph}" stroke="none"')
           .replace('class="g"', f'fill="none" stroke="{glyph}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'))
    if badge:
        svg += BADGE[state].replace('class="k"', f'fill="{badge}" stroke="{bedge}" stroke-width="1"')
    doc = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 22 22">{svg}</svg>'
    return "data:image/svg+xml;base64," + base64.b64encode(doc.encode()).decode()


def img(asset_type: str, state: str) -> str:
    return f'<img src="{icon(asset_type, state, mode())}" alt="">'

CSS = """<style>
.q-sym { display:inline-flex; flex-direction:column; align-items:center; text-decoration:none; color:var(--q-idle);
  line-height:1; border-radius:3px; }
.q-sym img { width:14px; height:14px; display:block; }
.q-sym.high img, .q-sym.medium img { width:24px; height:24px; }
.q-sym { position:relative; }
.q-sym.sel::after { content:""; position:absolute; inset:-5px; border:2px solid var(--q-accent); border-radius:5px;
  pointer-events:none; }
/* one settle of the selection ring after the queue link reloads the page (spatial consistency; never loops) */
@keyframes q-ring { from { opacity:0; transform:scale(1.6); } to { opacity:1; transform:scale(1); } }
@keyframes q-ring-fade { from { opacity:0; } to { opacity:1; } }
@media (prefers-reduced-motion: no-preference) { .q-sym.sel::after { animation:q-ring 300ms cubic-bezier(0.23, 1, 0.32, 1) both; } }
@media (prefers-reduced-motion: reduce) { .q-sym.sel::after { animation:q-ring-fade 200ms ease both; } }
.q-sym small { font-size:.62rem; color:var(--q-ink3); margin-top:2px; font-variant-numeric:tabular-nums; }
.q-tr { display:flex; flex-wrap:wrap; gap:3px 4px; align-items:center; min-height:18px; margin:2px 0; }
.q-zone.focus .q-sym img { width:22px; height:22px; } .q-zone.focus .q-sym.high img, .q-zone.focus .q-sym.medium img { width:32px; height:32px; }
.q-zone.focus .q-tr { gap:8px 10px; margin:6px 0; }
.q-zone .alerts { margin-top:.35rem; display:flex; flex-direction:column; gap:.15rem; font-size:.84rem; }
.q-zone .alerts a { color:var(--q-ink); text-decoration:none; }
@media (hover: hover) { .q-zone .alerts a:hover { text-decoration:underline; } }
.q-zone .alerts .r { color:var(--q-ink2); font-variant-numeric:tabular-nums; }
.q-zone.sel { border-color:var(--q-accent); }
.q-mlegend { display:flex; flex-wrap:wrap; gap:.3rem 1rem; align-items:center; font-size:.82rem; color:var(--q-ink2); margin-top:.5rem; }
.q-mlegend .q-sym { vertical-align:middle; margin-right:.25rem; }
@media (hover: hover) { .q-sym:hover { outline:1px solid var(--q-ink3); outline-offset:2px; } }
</style>"""


def link(page: str, **params) -> str:
    return f"{page}?{urlencode({k: v for k, v in params.items() if v is not None})}"


def symbol(row, ctx_params: dict, selected: bool = False, label: bool = False) -> str:
    band = row.status
    cls = f"q-sym {band if band != 'low' else ''}{' sel' if selected else ''}"
    title = (f"{row.asset_id}, {ASSET_TYPES[row.asset_type]['ru']}: {fmt_risk(row.risk_7d)}, "
             f"{BANDS[band]['label'].lower()}; если отказ — {FAULT_NAMES[row.fault_type]['ru']}")
    cap = f"<small>{escape(row.asset_id[1:])}</small>" if label else ""
    href = link("asset", asset=row.asset_id, **ctx_params)
    return (f'<a class="{cls}" href="{href}" target="_self" title="{escape(title)}" aria-label="{escape(title)}">'
            f'{img(row.asset_type, band)}{cap}</a>')


def zone(name: str, g: pd.DataFrame, ctx_params: dict, hl: str | None, focus: bool) -> str:
    g = g.assign(t=g.asset_type.map({t: i for i, t in enumerate(TYPE_ORDER)})).sort_values(["t", "asset_id"])
    att = g[g.status != "low"].sort_values("risk_7d", ascending=False)
    rows = []
    for t in TYPE_ORDER:
        s = g[g.asset_type == t]
        if len(s):
            rows.append(f'<div class="q-tr" title="{ASSET_TYPES[t]["ru"]}">'
                        + "".join(symbol(r, ctx_params, r.asset_id == hl, label=focus) for r in s.itertuples()) + "</div>")
    alerts = "".join(
        f'<a href="{link("asset", asset=r.asset_id, **ctx_params)}" target="_self">{BANDS[r.status]["icon"]} '
        f'<b>{escape(r.asset_id)}</b> <span class="r">{ASSET_TYPES[r.asset_type]["ru"]}, {fmt_risk(r.risk_7d)}</span></a>'
        for r in att.itertuples())
    n_att = len(att)
    head = (f'<h6><b>{escape(name.replace("Workshop_", "Цех "))}</b><span>{len(g)} устр.'
            + (f", внимание: {n_att}" if n_att else "") + "</span></h6>")
    cls = "q-zone" + (" alert" if n_att else "") + (" focus" if focus else "") + (" sel" if hl in set(g.asset_id) else "")
    return f'<div class="{cls}">{head}{"".join(rows)}' + (f'<div class="alerts">{alerts}</div>' if alerts else "") + "</div>"


def render(day: pd.DataFrame, ctx_params: dict, hl: str | None = None, focus: str | None = None) -> str:
    shops = sorted(day.workshop.unique())
    if focus in shops:
        body = f'<div class="q-mimic" style="grid-template-columns:1fr">{zone(focus, day[day.workshop == focus], ctx_params, hl, True)}</div>'
    else:
        body = '<div class="q-mimic">' + "".join(zone(w, day[day.workshop == w], ctx_params, hl, False) for w in shops) + "</div>"
    return CSS + body + legend()


def legend() -> str:
    types = "".join(
        f'<span><span class="q-sym">{img(t, "low")}</span>{ASSET_TYPES[t]["ru"]}</span>'
        for t in TYPE_ORDER)
    states = "".join(
        f'<span><span class="q-sym {b}">{img("motor", b)}</span>'
        f'{BANDS[b]["icon"]} {BANDS[b]["label"].lower()}</span>' for b in ("high", "medium"))
    return (f'<div class="q-mlegend">{types}{states}<span>серый контур — плановый режим (не гарантия исправности)</span></div>'
            '<div class="q-mimic-note">Расположение условное: устройства сгруппированы по цеху и типу, а не по реальной '
            'планировке, связи между ними не показаны. Символ открывает карточку устройства.</div>')
