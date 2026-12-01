"""Обзор. Essential (first screen): the answer, the machine to inspect first, its risk, level, main deviation,
the primary action and the top-10 queue (each row opens that asset). Supporting: the 3D object, fleet distribution,
attention trend. Advanced (expander, plus the Methodology page): how to read the scores. Queue order comes from qorga.intelligence.inspection_queue
(capacity 10 = official demo top-10). Retrospective outcomes are shown only after an explicit switch."""
from types import SimpleNamespace

import pandas as pd
import streamlit as st

from pm.schema import DAY0
from pm.texts import SHORT_HISTORY_DAYS, fmt_rate, fmt_risk
from qorga import i18n, islands, ui
from qorga.data import evidence_for
from qorga.i18n import tr
from qorga.intelligence import inspection_queue
from qorga.theme import t

ctx = st.session_state.ctx
lang, K = ctx.lang, t()
day = ctx.day_frame()
n, hi, med = len(day), int((day.status == "high").sum()), int((day.status == "medium").sum())

queue = inspection_queue(ctx, capacity=10)
dnum = int((pd.Timestamp(queue["date"]) - DAY0).days)
items = [SimpleNamespace(**it, fault_type=it["fault_type_if_failure"], day=dnum) for it in queue["items"]]
by_id = {it.asset_id: it for it in items}
hl = st.session_state.get("hl_asset")
focus = by_id.get(hl) or items[0]
ev_focus, _drv, _ = evidence_for(ctx, focus)

ui.source_banner(ctx)

# ================================================================ essential: the answer next to the top-10 queue
left, right = st.columns([5, 6], gap="large")
with left:
    if hi:
        noun = i18n.plural_ru(hi, "устройство", "устройства", "устройств")
        claim = tr("ov.claim_hi", lang, n=hi, total=n, noun=noun)
    else:
        claim = tr("ov.claim_none", lang, total=n)
    rest = tr("ov.rest_med", lang, m=med) if med else tr("ov.rest_none", lang)
    note = ui.band_note(ctx, focus.status)
    who = tr("ov.selected", lang) if focus is not items[0] else tr("ov.first", lang)
    # the recommended first check: the part conceptually linked to the strongest fault-linked deviation
    _p = islands.SIGNAL_PART[focus.asset_type].get(ev_focus[0]["signal"]) if ev_focus else None
    first_part = i18n.part(_p, lang) if _p else None
    head = (f'<div class="q-statement">{claim}<span>{rest}</span></div>'
            f'<div class="q-metric"><div class="big">{fmt_risk(focus.risk_7d)}</div><div class="side">'
            f'{ui.tag(focus.status, lang)}<div class="cap">{who}: <b>{focus.asset_id}</b>, '
            f'{i18n.atype(focus.asset_type, lang)}, {ui.shop(focus.workshop, lang)}</div>'
            f'<div class="cap">{tr("risk7", lang)}</div>{ui.risk_disclaimer(lang)}</div></div>')
    facts = (f'<div class="q-facts"><div class="q-fact"><div class="l">{tr("if_failure", lang)}</div>'
             f'<div class="v">{i18n.fault_for(focus.fault_type, focus.asset_type, lang)}</div></div>'
             f'<div class="q-fact"><div class="l">{tr("main_dev", lang)}</div><div class="v">{ui.short_why(ev_focus, lang)}</div></div>'
             + (f'<div class="q-fact"><div class="l">{tr("ov.check_first", lang)}</div><div class="v">'
                f'{tr("ov.check_val", lang, p=first_part[0].upper() + first_part[1:], s=i18n.signal(ev_focus[0]["signal"], lang))}</div></div>'
                if first_part else "") + '</div>'
             + (f'<div class="q-caption" style="margin-top:1rem">'
                f'{tr("ov.level_note", lang, label=i18n.band_label(focus.status, lang), note=note)}</div>' if note else "")
             + ('' if hi else f'<div class="q-caption">{tr("low.noguarantee", lang)}</div>'))
    # every width: the primary action right under the risk, then the facts and the validation note (QA-13: on
    # 1366x768 / 1440x900 the facts above the buttons pushed "Open ..." below the first screen)
    st.html(head)
    st.write("")
    with st.container(horizontal=True, gap="small"):
        if st.button(tr("open_card", lang, id=focus.asset_id), type="primary", icon=":material/arrow_forward:",
                     key=f"hero_open_{focus.asset_id}"):
            st.session_state.sel_asset, st.session_state._sel_auto = focus.asset_id, None
            st.switch_page("views/asset.py", query_params={**ui.state_params(ctx), "asset": focus.asset_id})
        if st.button(tr("plan", lang), type="secondary", icon=":material/event_available:", key="hero_plan"):
            st.switch_page("views/calendar.py", query_params=ui.state_params(ctx))
    st.html(f'<div class="q-after">{facts}</div>')
with right:
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="checklist">{tr("ov.queue_title", lang, d=f"{ctx.day:%d.%m.%Y}")}</div>'
                f'<div class="q-section-sub">{tr("ov.queue_sub", lang)}</div>')
        html, shown_sep = ['<div class="q-q">'], False
        for it in items:
            if it.status == "low" and not shown_sep:
                html.append(f'<div class="q-qsep">{tr("ov.queue_sep", lang)} {tr("low.noguarantee", lang)}</div>')
                shown_sep = True
            ev, _d, _s = evidence_for(ctx, it)
            html.append(ui.queue_row(it.rank, it, ev, lang, selected=it is focus and hl is not None,
                                     href=ui.href(ctx, "asset", asset=it.asset_id), inapp=True))
        st.html("".join(html) + "</div>")
        n_render = st.session_state["_ov_n"] = st.session_state.get("_ov_n", 0) + 1   # one-time token per render
        islands.row_links({it.asset_id: ("views/asset.py", {**ui.state_params(ctx), "asset": it.asset_id, "go": f"{it.asset_id}~{n_render}"})
                           for it in items})
        short = [it for it in items if it.hist_days < SHORT_HISTORY_DAYS]
        if short:
            ui.callout(tr("ov.short_warn", lang, n=len(short), d=SHORT_HISTORY_DAYS), "warn")
        if ctx.src == "backtest" and st.toggle(tr("ov.reveal_toggle", lang), key=f"rev_{ctx.day}"):
            lab = ctx.scored.set_index("row_id").actual_fault
            hits = [it.asset_id for it in items if lab.get(it.row_id, "healthy") != "healthy"]
            ui.callout(f"<b>{tr('known_outcome', lang)}</b> {tr('ov.reveal_msg', lang, k=len(hits))}"
                       + (": " + ", ".join(hits) if hits else "") + ".", "reveal")

# ================================================================ supporting: the object, the fleet, the trend
st.html('<div class="q-gap"></div>')
m_col, f_col = st.columns([6, 5], gap="large")
with m_col:
    st.html(f'<div class="q-subhead">{tr("ov.selected_title" if focus is not items[0] else "ov.first_title", lang)}: '
            f'<b>{focus.asset_id}</b>, {i18n.atype(focus.asset_type, lang)}</div>')
    islands.machine3d(focus.asset_type, islands.parts_for(focus.asset_type, focus.status, ev_focus, lang),
                      height=440, lang=lang)
with f_col:
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="scatter_plot">{tr("ov.fleet_title", lang)}</div>'
                f'<div class="q-section-sub">{tr("ov.fleet_sub", lang, n=n)}</div>')
        pts = [{"id": r.asset_id, "r": float(r.risk_7d), "s": r.status, "type": i18n.atype(r.asset_type, lang),
                "shop": ui.shop(r.workshop, lang), "fault": i18n.fault_for(r.fault_type, r.asset_type, lang), "label": i < 3}
               for i, r in enumerate(day.itertuples())]
        islands.fleet_strip(pts, height=210, aria=tr("fleet.aria", lang, n=n), lang=lang)
        st.html(f'<div class="q-stats" style="margin-top:1.2rem">'
                f'<div class="q-stat"><div class="v">{hi}</div><div class="l">{tr("ov.stat_hi", lang)}</div></div>'
                f'<div class="q-stat"><div class="v">{med}</div><div class="l">{tr("ov.stat_med", lang)}</div></div>'
                f'<div class="q-stat"><div class="v">{n - hi - med}</div><div class="l">{tr("ov.stat_low", lang)}</div></div></div>')
    with st.container(border=True):
        up = ctx.upto()
        c = (up.groupby(["date", "status"]).size().unstack(fill_value=0)
             .reindex(columns=["high", "medium"], fill_value=0).tail(14))
        st.html(f'<div class="q-section" data-ic="show_chart">{tr("ov.trend_title", lang)}</div>'
                f'<div class="q-section-sub">{tr("ov.trend_sub", lang)}</div>')
        islands.timeline([d.date().isoformat() for d in c.index],
                         [{"name": tr("ov.stat_hi", lang), "values": c.high.astype(int).tolist(), "color": K["critical"], "label": "▲"},
                          {"name": tr("ov.stat_med", lang), "values": c.medium.astype(int).tolist(), "color": K["serious_edge"],
                           "label": "◆", "dash": True}],
                         height=180, dec=0, ymin=0, ymax=max(1, int(c.values.max())) + 1,
                         aria=tr("ov.trend_aria", lang), rpad=28)

# ================================================================ advanced
st.html('<div class="q-gap" style="height:2.5rem"></div>')
with st.expander(tr("ov.how_title", lang), icon=":material/info:"):
    rel = ctx.rel or {}
    rows = "".join(f'<li><b>{ui.ICONS[b]} {i18n.band_label(b, lang)}</b>, {i18n.band_range(b, lang)}'
                   + (f': {ui.band_note(ctx, b)}' if ui.band_note(ctx, b) else "") + "</li>" for b in ("high", "medium", "low"))
    below = (tr("ov.how_below", lang, rate=fmt_rate(rel["share_of_failures_below_medium"]))
             if rel.get("share_of_failures_below_medium") is not None else "")
    st.html(f'<ul style="margin:.2rem 0 1rem 1.1rem;line-height:1.9;font-size:var(--t-body);color:var(--q-ink2)">{rows}</ul>'
            f'<div class="q-lede" style="max-width:52rem">{tr("ov.how_body", lang)}{below}'
            f'{tr("ov.how_model", lang, m=ctx.data["manifest"]["model"])} {tr("low.noguarantee", lang)}</div>')
    st.page_link("views/method.py", label=tr("nav.method", lang), icon=":material/menu_book:",
                 query_params=ui.state_params(ctx))
