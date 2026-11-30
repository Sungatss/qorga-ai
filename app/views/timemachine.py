"""Машина времени — replay out-of-sample retrospective predictions day by day, then reveal the outcome.

Only backtest rows are used: the model was trained on earlier days and never saw these days.
Before the reveal the page shows nothing after the current replay day and no outcome: the chart receives
values only up to the current day (the playback animates from the previous day to the current one in the
browser, without blocking the server). The outcome appears only after an explicit reveal at the last day."""
import pandas as pd
import streamlit as st

from pm.texts import fmt_risk
from qorga import i18n, islands, ui
from qorga.data import Ctx, evidence_for, failure_cases, load_source
from qorga.i18n import tr
from qorga.theme import t

ctx0 = st.session_state.ctx
lang, K = ctx0.lang, t()
data = load_source("backtest")
if data is not None:
    ui.source_banner(Ctx(src="backtest", data=data, day=ctx0.day, lang=lang))
st.html(f'<div class="q-title">{tr("tm.title", lang)}</div><div class="q-lead">{tr("tm.lead", lang)}</div>')
if data is None:
    ui.callout(tr("tm.nodata", lang), "warn")
    st.stop()

bt = data["scored"]
cases = failure_cases(bt)
ctx = Ctx(src="backtest", data=data, day=bt.date.max().date(), lang=lang)
types = bt.groupby("asset_id").asset_type.first()
fleet = int(bt.groupby("date").size().max())

c = st.selectbox(tr("tm.case", lang), range(len(cases)), key="tm_case",
                 format_func=lambda i: tr("tm.case_fmt", lang, n=cases[i]["case"], t=i18n.atype(types[cases[i]["asset_id"]], lang),
                                          id=cases[i]["asset_id"], a=f"{cases[i]['start']:%d.%m}", b=f"{cases[i]['end']:%d.%m}"))
case = cases[c]
rows = bt[(bt.asset_id == case["asset_id"]) & (bt.date >= case["start"]) & (bt.date <= case["end"])].sort_values("date")
n = len(rows)
key, seen = f"tm_i_{c}", f"tm_seen_{c}"
st.session_state.setdefault(key, 0)
st.session_state.setdefault(f"tm_reveal_{c}", False)

bar = st.container(horizontal=True, vertical_alignment="center", gap="small")
if bar.button(tr("tm.first", lang), icon=":material/first_page:", key=f"tm_first_{c}", type="tertiary"):
    st.session_state[key] = 0
if bar.button(tr("tm.prev", lang), icon=":material/chevron_left:", key=f"tm_prev_{c}", type="secondary"):
    st.session_state[key] = max(0, st.session_state[key] - 1)
if bar.button(tr("tm.next", lang), icon=":material/chevron_right:", key=f"tm_next_{c}", type="secondary"):
    st.session_state[key] = min(n - 1, st.session_state[key] + 1)
if bar.button(tr("tm.play", lang), icon=":material/play_arrow:", key=f"tm_play_{c}", type="primary",
              disabled=st.session_state[key] == n - 1):
    st.session_state[key] = n - 1
if bar.button(tr("tm.last", lang), icon=":material/last_page:", key=f"tm_last_{c}", type="tertiary"):
    st.session_state[key] = n - 1
i = st.session_state[key]
bar.html(f'<div class="q-note" aria-live="polite" style="font-size:var(--t-small)">{tr("tm.day_of", lang, i=i + 1, n=n)}</div>')

# playback: animate from the day shown last time to the current day (once; instant under reduced motion)
prev = st.session_state.get(seen)
anim_from = prev if prev is not None and prev < i else None
st.session_state[seen] = i

upto = rows.iloc[: i + 1]
r = upto.iloc[-1]
first_alert = upto[upto.risk_7d >= 0.5].date.min()
dates = [d.date().isoformat() for d in rows.date]
vals = [round(float(v) * 100, 2) for v in upto.risk_7d] + [None] * (n - i - 1)
marks = []
if pd.notna(first_alert):
    marks.append({"i": int((upto.date == first_alert).values.argmax()), "label": "≥50%"})

l, rgt = st.columns([1, 2.3], gap="large")
with l:
    st.html(f'<div class="q-plate"><div class="q-plate-title">{r.date:%d.%m.%Y}</div>'
            f'<div class="q-metric" style="margin-top:.2rem"><div class="big" style="font-size:calc(var(--t-metric) * .7)">{fmt_risk(r.risk_7d)}</div></div>'
            f'<div style="margin:.8rem 0 .4rem">{ui.tag(r.status, lang)}</div>'
            f'<div class="q-note">{tr("tm.rank", lang, r=int(r.rank_in_date), n=fleet)}</div>'
            f'<div class="q-note" style="margin-top:.4rem">{tr("if_failure_lc", lang)}: {i18n.fault(r.fault_type, lang)}</div>'
            + (f'<div class="q-note" style="margin-top:.4rem">{tr("tm.first_alert", lang, d=f"{first_alert:%d.%m}")}</div>'
               if pd.notna(first_alert) else "") + "</div>")
with rgt:
    islands.timeline(dates, [{"name": tr("risk", lang), "values": vals, "color": K["series1"], "width": 2.5}],
                     height=270, pct=True, ymin=0, ymax=100, aria=tr("tm.chart_aria", lang), upto=i, anim_from=anim_from,
                     marks=marks, readout=True,
                     thresholds=[{"y": 50, "label": "50%", "color": K["critical"], "text": K["critical_text"]},
                                 {"y": 20, "label": "20%", "color": K["serious_edge"], "text": K["serious_text"]}])

ev, _drv, _ = evidence_for(ctx, r)
if ev:
    st.html('<div style="height:1.2rem"></div>')
    with st.container(border=True):
        st.html(f'<div class="q-section">{tr("tm.seen", lang, d=f"{r.date:%d.%m.%Y}")}</div><div class="q-section-sub"></div>'
                + ui.deviation_rows(ev, lang))

st.write("")
at_end = i == n - 1
if st.button(tr("tm.reveal", lang), icon=":material/visibility:", key=f"tm_rev_btn_{c}", disabled=not at_end,
             help=None if at_end else tr("tm.reveal_help", lang)):
    st.session_state[f"tm_reveal_{c}"] = True
if st.session_state[f"tm_reveal_{c}"] and at_end:
    alert = rows[rows.risk_7d >= 0.5]
    peak = rows.risk_7d.max()
    if case["outcome"] == "failure":
        msg = f"<b>{tr('tm.out_fail', lang, f=i18n.fault(case['fault'], lang), d=f'{case['fdate']:%d.%m.%Y}')}</b>"
        if len(alert):
            msg += tr("tm.out_lead", lang, a=f"{alert.date.min():%d.%m}", k=(case["fdate"] - alert.date.min()).days)
        else:
            msg += tr("tm.out_miss", lang, p=fmt_risk(peak))
        top10 = rows[rows.rank_in_date <= 10]
        if len(top10):
            msg += tr("tm.out_top10", lang, d=f"{top10.date.min():%d.%m}")
    else:
        msg = (f"<b>{tr('tm.out_none', lang)}</b>" + tr("tm.out_max", lang, p=fmt_risk(peak))
               + (tr("tm.false_alarm", lang) if len(alert) else "."))
    ui.callout(msg + f"<br><span class='q-note'>{tr('tm.label_src', lang)}</span>", "reveal")
