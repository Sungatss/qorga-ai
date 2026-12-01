"""Осмотры — the day's capacity-limited inspection plan first (inspection_queue(as_of=day); a row opens that asset
on that day), then the workload calendar up to the selected date (inspection_calendar; planning view, not failure
dates). Days after the selected date are empty: the future is never shown."""
from datetime import date

import pandas as pd
import streamlit as st

from pm.texts import fmt_risk
from qorga import i18n, state, ui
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
state.restore("cal_cap")
if not state.has("cal_cap"):
    state.keep("cal_cap", 5)
cap = st.session_state.get("cal_cap") or 5
cal = _calendar(ctx.src, ctx.day, cap, man["model"], man["built_at"])
counts = {date.fromisoformat(d["date"]): (d["high_count"], d["medium_count"]) for d in cal["days"]}
plan = {date.fromisoformat(d["date"]): d["planned_inspection_count"] for d in cal["days"]}
pick = st.session_state.get("cal_pick")
try:
    sel = date.fromisoformat(pick) if pick else ctx.day
except (TypeError, ValueError):
    sel = None
if sel not in counts:  # a shared ?cal= outside the calendar: say what is shown instead of substituting silently
    if pick:
        ui.callout(tr("ctl.bad_day", lang, d=ui.safe_param(pick), a=f"{min(counts):%d.%m.%Y}", b=f"{max(counts):%d.%m.%Y}"), "warn")
        st.session_state.pop("cal_pick", None)
    sel = ctx.day

# ================================================================ essential: the plan for the day
head = st.columns([3, 1], vertical_alignment="bottom")
head[0].html(f'<div class="q-title">{tr("ins.title", lang, d=f"{sel:%d.%m.%Y}")}</div>'
             f'<div class="q-lead">{tr("ins.lead", lang)}</div>')
head[1].segmented_control(tr("cal.capacity", lang), [5, 10], **state.track("cal_cap"))

q = inspection_queue(ctx, capacity=cap, as_of=sel)
h, m = counts[sel]
rows = []
for it in q["items"]:
    cond = tr("if_failure_lc", lang)
    level = f'{i18n.band_label(it["status"], lang)}. ' if it["status"] != "low" else ""
    why = f'{level}{cond[0].upper() + cond[1:] if level else cond}: {i18n.fault_for(it["fault_type_if_failure"], it["asset_type"], lang)}'
    rows.append(f'<a class="q-qrow {it["status"]}" target="_self" href="{ui.href(ctx, "asset", asset=it["asset_id"], day=sel.isoformat())}">'
                f'<div class="n">{it["rank"]}</div><div><span class="mark" aria-hidden="true"></span>'
                f'<span class="id">{it["asset_id"]}</span><span class="where">{i18n.atype(it["asset_type"], lang)}, '
                f'{ui.shop(it["workshop"], lang)}</span><div class="why">{why}</div></div>'
                f'<div class="p">{fmt_risk(it["risk_7d"])}</div></a>')
with st.container(border=True):
    st.html(f'<div class="q-section" data-ic="checklist">{tr("cal.queue_title", lang, d=f"{sel:%d.%m.%Y}")}</div>'
            f'<div class="q-section-sub">{tr("cal.queue_sub", lang, k=plan[sel], c=cap, h=h, m=m)}</div>'
            f'<div class="q-q">{"".join(rows)}</div>'
            f'<div class="q-caption">{tr("cal.plan_note", lang)} {tr("low.noguarantee", lang)}</div>')
# lightweight hand-off to the maintenance team: the same plan as a file (no tickets, no accounts, nothing stored)
plan_csv = pd.DataFrame([{"date": sel.isoformat(), "rank": it["rank"], "asset_id": it["asset_id"], "asset_type": it["asset_type"],
                          "workshop": it["workshop"], "risk_7d": round(float(it["risk_7d"]), 4), "level": it["status"],
                          "fault_type_if_failure": it["fault_type_if_failure"],
                          "fault_applicable_to_type": i18n.applicable(it["fault_type_if_failure"], it["asset_type"]),
                          "source": ctx.src} for it in q["items"]])
with st.container(horizontal=True, gap="small"):
    st.download_button(tr("ins.download", lang), plan_csv.to_csv(index=False).encode("utf-8"), file_name=f"qorga_plan_{ctx.src}_{sel}.csv",
                       mime="text/csv", icon=":material/download:", type="tertiary", key="ins_dl", on_click="ignore")
if sel != ctx.day and st.button(tr("cal.goto", lang), icon=":material/radar:", type="secondary"):
    st.session_state["_goto_day"] = sel  # applied by app.py before the date widget is created
    st.session_state.pop("cal_pick", None)
    st.switch_page("views/overview.py")

# ================================================================ supporting: workload by day (pick a day)
st.html(f'<div class="q-gap" style="height:var(--s-8)"></div><div class="q-subhead" data-ic="calendar_month">{tr("ins.load_title", lang)}</div>'
        f'<div class="q-section-sub">{tr("cal.lead", lang)} {tr("ins.load_sub", lang)}</div>')
months = sorted({(d.year, d.month) for d in ctx.dates})
cols = st.columns(len(months), gap="large")
for col, mth in zip(cols, months):
    html, _shown = ui.calendar_grid(counts, mth, sel, lang, link=lambda d: ui.href(ctx, "calendar", cal=d.isoformat()))
    col.html(f'<div class="q-card">{html}</div>')
st.html(ui.calendar_ramp(lang))
