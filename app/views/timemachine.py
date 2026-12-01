"""История прогнозов (Prediction Replay) — replay out-of-sample retrospective predictions day by day, then reveal
the outcome.

Causality: only backtest rows are used (the model was trained on earlier days and never saw these). The risk shown
for day t is the stored prediction for day t; the evidence comes from stored records or pm.explain over rows up to
day t (asset_window(last_day=t)). Before the reveal nothing after the current replay day is sent to the browser:
the chart receives values only up to the current day, and the "first >=50%" mark, day count and day-over-day change
are computed from those days only. The outcome is a separate section that opens only by an explicit click on the
last day of the case. Wording is probabilistic: estimated risk, possible fault category, suggested inspection area.
Controls use callbacks, so buttons and the day slider always agree; playback animates in the browser (instant under
reduced motion, see islands.timeline)."""
import pandas as pd
import streamlit as st

from pm.texts import fmt_risk
from qorga import i18n, islands, ui
from qorga.data import evidence_for
from qorga.i18n import tr
from qorga.theme import t

ctx = st.session_state.ctx
lang, K = ctx.lang, t()
snapshot = st.session_state._replay_snapshot
if snapshot is not None:
    ui.source_banner(ctx)
st.html(f'<div class="q-title">{tr("nav.timemachine", lang)}</div><div class="q-lead">{tr("tm.lead_short", lang)}</div>')
with st.expander(tr("tm.lead_more", lang), icon=":material/help:"):
    st.markdown(tr("tm.lead2", lang))
if snapshot is None:
    ui.callout(tr("tm.nodata", lang), "warn")
    raise ui.PageEnd  # explained empty state; the footer still follows (app.py)

bt = ctx.scored
cases = snapshot.cases
types = bt.groupby("asset_id").asset_type.first()
fleet = int(bt.groupby("date").size().max())

c = st.selectbox(tr("tm.case", lang), range(len(cases)), key="tm_case",
                 format_func=lambda i: tr("tm.case_fmt", lang, n=cases[i]["case"], t=i18n.atype(types[cases[i]["asset_id"]], lang),
                                          id=cases[i]["asset_id"], a=f"{cases[i]['start']:%d.%m}", b=f"{cases[i]['end']:%d.%m}"))
case = cases[c]
rows = snapshot.rows
n = len(rows)
key, seen = f"tm_i_{c}", f"tm_seen_{c}"


def _step(d: int) -> None:
    st.session_state[key] = min(max(st.session_state[key] + d, 0), n - 1)


def _to_end() -> None:
    st.session_state[key] = n - 1


i = st.session_state[key]
# playback: animate from the day shown last time to the current day (once; instant under reduced motion)
prev = st.session_state.get(seen)
anim_from = prev if prev is not None and prev < i else None
st.session_state[seen] = i

upto = rows.iloc[: i + 1]                     # everything below uses days <= the replay day only
r = upto.iloc[-1]
first_alert = upto[upto.risk_7d >= 0.5].date.min()
alert_days = int((upto.risk_7d >= 0.5).sum())
dates = [d.date().isoformat() for d in rows.date]
vals = [round(float(v) * 100, 2) for v in upto.risk_7d] + [None] * (n - i - 1)
marks = []
if pd.notna(first_alert):
    marks.append({"i": int((upto.date == first_alert).values.argmax()), "label": "≥50%"})
if i > 0:
    dpp = (float(r.risk_7d) - float(upto.risk_7d.iloc[-2])) * 100
    delta = tr("tm.delta", lang, d=f"{dpp:+.0f}" if abs(dpp) >= 0.5 else "±0")
else:
    delta = tr("tm.delta0", lang)

# ================================================================ essential: the estimate on the replay day
with st.container(border=True):
    st.html(f'<div class="q-section" data-ic="speed">{tr("tm.when", lang, d=f"{r.date:%d.%m.%Y}", i=i + 1, n=n)}</div>'
            f'<div class="q-replay"><div class="q-metric" style="margin-top:0"><div class="big">{fmt_risk(r.risk_7d)}</div>'
            f'<div class="side">{ui.tag(r.status, lang)}<div class="cap">{tr("tm.risk_label", lang)}</div>{ui.risk_disclaimer(lang)}'
            f'<div class="cap">{delta}</div></div></div>'
            f'<div class="q-facts" style="margin-top:var(--s-4)"><div class="q-fact"><div class="l">{tr("tm.fault_cat", lang)}</div>'
            f'<div class="v">{i18n.fault_for(r.fault_type, r.asset_type, lang)}</div></div>'
            f'<div class="q-fact"><div class="l">{tr("tm.rank", lang, r=int(r.rank_in_date), n=fleet)}</div>'
            f'<div class="v">{tr("tm.alert_days", lang, k=alert_days)}'
            + (f'<br><span class="q-note">{tr("tm.first_alert", lang, d=f"{first_alert:%d.%m}")}</span>' if pd.notna(first_alert) else "")
            + '</div></div></div></div>')
    islands.timeline(dates, [{"name": tr("risk", lang), "values": vals, "color": K["series1"], "width": 2.5}],
                     height=280, pct=True, ymin=0, ymax=100, aria=tr("tm.chart_aria", lang), upto=i, anim_from=anim_from,
                     marks=marks, readout=True,
                     thresholds=[{"y": 50, "label": "50%", "color": K["critical"], "text": K["critical_text"]},
                                 {"y": 20, "label": "20%", "color": K["serious_edge"], "text": K["serious_text"]}])
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small", key="tm_controls"):
        st.button(tr("tm.prev", lang), icon=":material/chevron_left:", key=f"tm_prev_{c}", type="secondary",
                  on_click=_step, args=(-1,), disabled=i == 0)
        st.select_slider(tr("tm.day_pick", lang), options=list(range(n)), key=key, label_visibility="collapsed",
                         format_func=lambda j: f"{rows.date.iloc[j]:%d.%m}")
        st.button(tr("tm.next", lang), icon=":material/chevron_right:", key=f"tm_next_{c}", type="secondary",
                  on_click=_step, args=(1,), disabled=i == n - 1)
        st.button(tr("tm.play_end", lang), icon=":material/play_arrow:", key=f"tm_play_{c}", type="primary",
                  on_click=_to_end, disabled=i == n - 1)

# ================================================================ supporting: what the model saw that day
ev, _drv, _ = evidence_for(ctx, r)
st.html('<div style="height:1.5rem"></div>')
c1, c2 = st.columns([7, 5], gap="large")
with c1:
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="sensors">{tr("tm.seen", lang, d=f"{r.date:%d.%m.%Y}")}</div>'
                f'<div class="q-section-sub">{tr("as.flow.caveat", lang)}</div>'
                + (ui.deviation_rows(ev, lang) if ev else ui.callout_html(tr("tm.region_none", lang))))
with c2:
    with st.container(border=True):
        top = ev[0] if ev else None
        part = islands.SIGNAL_PART[r.asset_type].get(top["signal"]) if top else None
        body = (tr("tm.region", lang, p=f"<b>{i18n.part(part, lang)}</b>") + f'<div class="q-caption">{ui.short_why(ev, lang)}</div>'
                if part else tr("tm.region_none", lang))
        st.html(f'<div class="q-section" data-ic="fact_check">{tr("tm.region_title", lang)}</div><div class="q-lede">{body}</div>')

# ================================================================ separate: the historical outcome, explicit reveal only
st.html(f'<div class="q-gap" style="height:var(--s-8)"></div><div class="q-subhead" data-ic="visibility">{tr("tm.out_title", lang)}</div>'
        f'<div class="q-section-sub">{tr("tm.out_hint", lang)}</div>')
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
