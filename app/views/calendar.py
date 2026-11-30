"""Осмотры — the day's capacity-limited inspection plan first (inspection_queue(as_of=day); a row opens that asset
on that day), then the workload calendar up to the selected date (inspection_calendar; planning view, not failure
dates). Days after the selected date are empty: the future is never shown."""
from datetime import date

import streamlit as st

from pm.texts import fmt_risk
from qorga import i18n, ui
from qorga.data import Ctx, load_source
from qorga.i18n import tr
from qorga.intelligence import inspection_calendar, inspection_queue


@st.cache_data(show_spinner=False, max_entries=64)
def _calendar(src: str, day: date, capacity: int, model: str, built_at: str) -> dict:
    """Explicit cache keys (source, date, capacity, loaded model + build time); ctx is rebuilt inside."""
    return inspection_calendar(Ctx(src=src, data=load_source(src), day=day, lang="ru"), capacity=capacity)


ctx = st.session_state.ctx
lang = ctx.lang
ui.source_banner(ctx)
man = ctx.data["manifest"]
cap = st.session_state.get("cal_cap") or 5
cal = _calendar(ctx.src, ctx.day, cap, man["model"], man["built_at"])
counts = {date.fromisoformat(d["date"]): (d["high_count"], d["medium_count"]) for d in cal["days"]}
plan = {date.fromisoformat(d["date"]): d["planned_inspection_count"] for d in cal["days"]}
pick = st.session_state.get("cal_pick")
try:
    sel = date.fromisoformat(pick) if pick else ctx.day
except ValueError:
    sel = ctx.day
if sel not in counts:
    sel = ctx.day

# ================================================================ essential: the plan for the day
head = st.columns([3, 1], vertical_alignment="bottom")
head[0].html(f'<div class="q-title">{tr("ins.title", lang, d=f"{sel:%d.%m.%Y}")}</div>'
             f'<div class="q-lead">{tr("ins.lead", lang)}</div>')
head[1].segmented_control(tr("cal.capacity", lang), [5, 10], key="cal_cap", default=5)

q = inspection_queue(ctx, capacity=cap, as_of=sel)
h, m = counts[sel]
rows = []
for it in q["items"]:
    cond = tr("if_failure_lc", lang)
    level = f'{i18n.band_label(it["status"], lang)}. ' if it["status"] != "low" else ""
    why = f'{level}{cond[0].upper() + cond[1:] if level else cond}: {i18n.fault(it["fault_type_if_failure"], lang)}'
    rows.append(f'<a class="q-qrow {it["status"]}" target="_self" href="{ui.href(ctx, "asset", asset=it["asset_id"], day=sel.isoformat())}">'
                f'<div class="n">{it["rank"]}</div><div><span class="mark" aria-hidden="true"></span>'
                f'<span class="id">{it["asset_id"]}</span><span class="where">{i18n.atype(it["asset_type"], lang)}, '
                f'{ui.shop(it["workshop"], lang)}</span><div class="why">{why}</div></div>'
                f'<div class="p">{fmt_risk(it["risk_7d"])}</div></a>')
with st.container(border=True):
    st.html(f'<div class="q-section">{tr("cal.queue_title", lang, d=f"{sel:%d.%m.%Y}")}</div>'
            f'<div class="q-section-sub">{tr("cal.queue_sub", lang, k=plan[sel], c=cap, h=h, m=m)}</div>'
            f'<div class="q-q">{"".join(rows)}</div>'
            f'<div class="q-caption">{tr("cal.plan_note", lang)} {tr("low.noguarantee", lang)}</div>')
if sel != ctx.day and st.button(tr("cal.goto", lang), icon=":material/radar:", type="secondary"):
    st.session_state["_goto_day"] = sel  # applied by app.py before the date widget is created
    st.session_state.pop("cal_pick", None)
    st.switch_page("views/overview.py")

# ================================================================ supporting: workload by day (pick a day)
st.html(f'<div class="q-gap" style="height:var(--s-8)"></div><div class="q-subhead">{tr("ins.load_title", lang)}</div>'
        f'<div class="q-section-sub">{tr("cal.lead", lang)} {tr("ins.load_sub", lang)}</div>')
months = sorted({(d.year, d.month) for d in ctx.dates})
cols = st.columns(len(months), gap="large")
for col, mth in zip(cols, months):
    html, _shown = ui.calendar_grid(counts, mth, sel, lang, link=lambda d: ui.href(ctx, "calendar", cal=d.isoformat()))
    col.html(f'<div class="q-card">{html}</div>')
st.html(ui.calendar_ramp(lang))
