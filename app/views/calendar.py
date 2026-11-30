"""План осмотров — daily inspection workload up to the selected date (planning view, not failure dates).
Counts come from qorga.intelligence.inspection_calendar; a day's plan from inspection_queue(as_of=day),
capacity-limited. Days after the selected date are empty: the future is never shown."""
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
head = st.columns([3, 1], vertical_alignment="bottom")
cap = head[1].segmented_control(tr("cal.capacity", lang), [5, 10], key="cal_cap", default=5) or 5
head[0].html(f'<div class="q-title">{tr("cal.title", lang, d=f"{ctx.day:%d.%m.%Y}")}</div>'
             f'<div class="q-lead">{tr("cal.lead", lang)}</div>')

man = ctx.data["manifest"]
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

months = sorted({(d.year, d.month) for d in ctx.dates})
cols = st.columns(len(months), gap="large")
for col, mth in zip(cols, months):
    html, _shown = ui.calendar_grid(counts, mth, sel, lang, link=lambda d: ui.href(ctx, "calendar", cal=d.isoformat()))
    col.html(f'<div class="q-card">{html}</div>')
st.html(ui.calendar_ramp(lang))

st.html('<div style="height:1.5rem"></div>')
q = inspection_queue(ctx, capacity=cap, as_of=sel)
h, m = counts[sel]
with st.container(border=True):
    st.html(f'<div class="q-section">{tr("cal.queue_title", lang, d=f"{sel:%d.%m.%Y}")}</div>'
            f'<div class="q-section-sub">{tr("cal.queue_sub", lang, k=plan[sel], c=cap, h=h, m=m)}</div>'
            + "".join(f'<div class="q-check"><span class="q-num" style="width:1.6rem;color:var(--q-ink3)">{it["rank"]}</span>'
                      f'{ui.chip(it["status"], lang)} <b>{it["asset_id"]}</b> {i18n.atype(it["asset_type"], lang)}, '
                      f'{ui.shop(it["workshop"], lang)}, {fmt_risk(it["risk_7d"])}</div>' for it in q["items"])
            + f'<div class="q-caption">{tr("cal.plan_note", lang)} {tr("low.noguarantee", lang)}</div>')
if sel != ctx.day and st.button(tr("cal.goto", lang), icon=":material/radar:", type="secondary"):
    st.session_state["_goto_day"] = sel  # applied by app.py before the date widget is created
    st.session_state.pop("cal_pick", None)
    st.switch_page("views/overview.py")
