"""Оборудование (asset card). Essential: identity + nameplate line, risk, level, rank, main deviation, the
inspection checklist (from measured deviations only), the 3D explorer with real readings. Supporting: why
(deviation bars), conditional fault ranking, RU/KZ/EN explanation, trends. Advanced (expanders): the
reading -> deviation -> score -> inspection flow, norm method, technical details.
Fault type is conditional on failure; scores never shown as 1/0. Retrospective outcome only after an explicit switch."""
import pandas as pd
import streamlit as st

from pm.texts import FAULT_SIGNALS, SHORT_HISTORY_DAYS, SIGNALS, fmt_risk
from qorga import i18n, islands, ui
from qorga.data import asset_window, evidence_for, fault_ranking, fmt_score, load_assets
from qorga.i18n import LANG_NAME, LANGS, tr
from qorga.theme import t

ctx = st.session_state.ctx
lang, K = ctx.lang, t()
day = ctx.day_frame()
ids = day.asset_id.tolist()
asked = st.session_state.get("sel_asset")
ui.source_banner(ctx)
if asked not in ids:  # a link or a source switch named an asset that this source/date does not contain: say so
    st.session_state.sel_asset = ids[0]
    if asked:
        ui.callout(tr("as.missing", lang, id=ui.safe_param(asked), s=tr(f"src.{ctx.src}", lang), d=f"{ctx.day:%d.%m.%Y}", top=ids[0]), "warn")
byid = day.set_index("asset_id")
back = {"explorer": "views/explorer.py", "calendar": "views/calendar.py", "compare": "views/compare.py"}.get(
    st.session_state.get("_came_from"), "views/overview.py")
top = st.columns([1, 2], vertical_alignment="bottom")
with top[0]:
    label = tr("as.back", lang) if back == "views/overview.py" else tr("as.back_to", lang, p=tr("nav." + back[6:-3], lang))
    if st.button(label, type="tertiary",
                 icon=":material/arrow_back:", key="asset_back"):
        st.switch_page(back)
with top[1]:
    with st.container(horizontal=True, horizontal_alignment="right"):
        pick = st.selectbox(tr("as.pick", lang), ids, index=ids.index(st.session_state.sel_asset), width=360,
                            format_func=lambda a: f"{a}, {i18n.atype(byid.asset_type[a], lang)}, {fmt_risk(float(byid.risk_7d[a]))}",
                            help=tr("as.pick_help", lang))
if pick != st.session_state.sel_asset:
    st.session_state._sel_auto = None   # the user picked another asset: it stays selected across date changes
st.session_state.sel_asset = pick
st.query_params["asset"] = pick
row = day[day.asset_id == pick].iloc[0]
meta = load_assets().loc[pick]
band = row.status
ev, drivers, stored = evidence_for(ctx, row)
h, sig = asset_window(ctx, pick, int(row.day))
now = sig.iloc[-1]
readings = [{"signal": s, "unit": SIGNALS[s][1], "value": now.get(f"{s}__value"), "reference": now.get(f"{s}__reference"),
             "change_pct": now.get(f"{s}__change_pct"), "age_days": now.get(f"{s}__age_days")} for s in SIGNALS]

# what to check: the primary inspection action, built only from this asset's measured deviations
checks = []
for e in ev:
    chg = e.get("change_pct")
    dev = tr("as.dev_pct", lang, p=f"{chg:+.0f}") if chg is not None and chg == chg else tr("as.norm_na", lang)
    val = f"{e['value']:.{ui.DECIMALS.get(e['unit'], 2)}f}"
    line = (tr("as.check_item", lang, v=val, u=i18n.unit(e["unit"], lang), dev=dev)
            + f" ({i18n.reading_freshness(e.get('age_days'), lang)})")
    checks.append(f"<li><span><b>{i18n.signal(e['signal'], lang)}</b>: {line}</span></li>")

# ================================================================ essential: identity, risk, evidence, inspection action
left, right = st.columns([5, 6], gap="large")
with left:
    note = ui.band_note(ctx, band)
    plate = (f'{tr("as.kw_rpm", lang, kw=f"{meta.nominal_power_kw:g}", rpm=f"{meta.nominal_rpm:g}")}. '
             f'{tr("as.since", lang)} {pd.Timestamp(meta.commissioning_date):%d.%m.%Y}. '
             f'{tr("as.observed", lang)}: {tr("days", lang, n=int(row.hist_days))}.')
    ranking = fault_ranking(row)
    app_ok = i18n.applicable(row.fault_type, row.asset_type)
    best_app = next((c for c, _s in ranking if i18n.applicable(c, row.asset_type)), None)
    st.html(f'<div class="q-page">{pick}<span> {i18n.atype(row.asset_type, lang)}, {ui.shop(row.workshop, lang)}</span></div>'
            f'<div class="q-plateline">{plate}</div>'
            f'<div class="q-subhead q-sec" data-ic="speed">{tr("as.sec_risk", lang)}</div>'
            f'<div class="q-metric"><div class="big">{fmt_risk(row.risk_7d)}</div><div class="side">{ui.tag(band, lang)}'
            f'<div class="cap">{tr("risk7", lang)}</div>'
            f'<div class="cap">{tr("rank", lang, r=f"<b>{int(row.rank_in_date)}</b>", n=len(day), d=f"{ctx.day:%d.%m.%Y}")}</div></div></div>'
            # UX-14: the short disclaimer shares the validation-note line (full column width: no extra line, checklist stays
            # on the first screen); without a band rate it stands alone
            + f'<div class="q-caption q-disc" style="margin-top:.6rem">{(note[0].upper() + note[1:] + ". ") if note else ""}{tr("risk.disc", lang)}</div>'
            + (f'<div class="q-caption">{tr("low.noguarantee", lang)}</div>' if band == "low" else "")
            + f'<div class="q-facts"><div class="q-fact"><div class="l">{tr("if_failure", lang)}</div>'
            f'<div class="v">{i18n.fault_for(row.fault_type, row.asset_type, lang)}</div></div>'
            + ("" if app_ok or best_app is None else
               f'<div class="q-fact"><div class="l">{tr("fault.app", lang)}</div><div class="v">{i18n.fault(best_app, lang)}</div></div>')
            + f'<div class="q-fact"><div class="l">{tr("main_dev", lang)}</div><div class="v">{ui.short_why(ev, lang)}</div></div></div>'
            + ("" if app_ok else f'<div class="q-caption">{tr("fault.na_note", lang, f=i18n.fault(row.fault_type, lang), t=i18n.atype(row.asset_type, lang))}</div>'))
    if row.hist_days < SHORT_HISTORY_DAYS:
        ui.callout(tr("as.short_hist", lang, n=int(row.hist_days)), "warn")
    if checks:
        st.html(f'<div class="q-subhead q-sec q-act-sec" data-ic="fact_check">{tr("as.check_title", lang)}</div>'
                f'<ol class="q-steps">{"".join(checks)}</ol><div class="q-caption">{tr("as.check_note", lang)}</div>')
    st.write("")
    with st.container(horizontal=True, gap="small"):
        if st.button(tr("compare_similar", lang), type="secondary", icon=":material/compare_arrows:", key="asset_cmp"):
            st.switch_page("views/compare.py")
        if st.button(tr("plan", lang), type="tertiary", icon=":material/event_available:", key="asset_plan"):
            st.switch_page("views/calendar.py")
with right:
    hd = False
    if row.asset_type == "motor":  # prototype: the detailed motor is opt-in; the standard model stays the default
        mdl = st.segmented_control(tr("m3d.model", lang), ["std", "hd"], key="m3d_variant", default="std",
                                   format_func=lambda v: tr(f"m3d.{v}", lang), label_visibility="collapsed")
        hd = mdl == "hd"
    islands.machine3d(row.asset_type, islands.parts_for(row.asset_type, band, ev, lang, readings), height=460, lang=lang, hd=hd)
    if hd:
        st.html(f'<div class="q-caption">{tr("m3d.hd_note", lang)}</div>')

# ================================================================ supporting: evidence in full
st.html('<div class="q-gap"></div>')
c1, c2 = st.columns([7, 5], gap="large")
with c1:
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="sensors">{tr("as.why_title", lang)}</div>'
                f'<div class="q-section-sub">{tr("as.why_sub", lang, f=i18n.fault_for(row.fault_type, row.asset_type, lang))}</div>'
                + (ui.deviation_rows(ev, lang) if ev else ui.callout_html(tr("as.no_ev", lang))))
with c2:
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="troubleshoot">{tr("if_failure", lang)}</div>'
                f'<div class="q-section-sub">{tr("as.fault_sub", lang)}</div>'
                + ui.fault_list(ranking, fmt_score, lang=lang, asset_type=row.asset_type)
                + f'<div class="q-caption">{tr("as.fault_note", lang)}</div>')

# ================================================================ supporting: explanation RU / KZ / EN (official requirement)
st.html('<div style="height:1.5rem"></div>')
with st.container(border=True):
    st.html(f'<div class="q-section" data-ic="notes">{tr("as.expl_title", lang)}</div>')
    order = [lang] + [lg for lg in LANGS if lg != lang]
    tabs = st.tabs([LANG_NAME[lg] for lg in order])
    for tab, lg in zip(tabs, order):
        lines = i18n.explanation(row.to_dict(), ev, drivers, lg, ctx.bands.get(band), (ctx.rel or {}).get("cold14"))
        tab.markdown("\n".join(f"- {ln[2:]}" if ln.startswith("- ") else f"\n{ln}\n" for ln in lines))
    if "actual_fault" in row.index and st.toggle(tr("reveal_toggle", lang), key=f"rev_{pick}_{ctx.day}"):
        k = row.days_to_failure
        if row.actual_fault != "healthy":
            f = i18n.fault(row.actual_fault, lang)
            outcome = tr("as.out_fail", lang, f=f, k=int(k)) if k == k else tr("as.out_fail_nok", lang, f=f)
        else:
            outcome = tr("as.out_none", lang)
        ui.callout(f"<b>{tr('known_outcome', lang)}</b> {outcome}.", "reveal")

# ================================================================ supporting: trends
st.html('<div class="q-gap"></div>')
with st.container(border=True):
    st.html(f'<div class="q-section" data-ic="show_chart">{tr("as.risk_title", lang)}</div>'
            f'<div class="q-section-sub">{tr("as.risk_sub", lang)}</div>')
    hr = ctx.upto()[ctx.upto().asset_id == pick].sort_values("date").tail(30)
    islands.timeline([d.date().isoformat() for d in hr.date],
                     [{"name": tr("risk", lang), "values": (hr.risk_7d * 100).round(2).tolist(), "color": K["series1"],
                       "label": fmt_risk(row.risk_7d), "width": 2.5}],
                     height=260, pct=True, ymin=0, ymax=100, aria=tr("as.risk_aria", lang, id=pick),
                     thresholds=[{"y": 50, "label": "50%", "color": K["critical"], "text": K["critical_text"]},
                                 {"y": 20, "label": "20%", "color": K["serious_edge"], "text": K["serious_text"]}])

h45, sig45 = h.tail(45), sig.loc[h.tail(45).row_id]
sigs = [s for s in FAULT_SIGNALS[row.fault_type] if not h45[SIGNALS[s][0]].isna().all()][:3]
if sigs:
    st.html('<div style="height:1.5rem"></div>')
    with st.container(border=True):
        st.html(f'<div class="q-section" data-ic="show_chart">{tr("as.sens_title", lang)}</div>'
                f'<div class="q-section-sub">{tr("as.sens_sub", lang)}</div>')
        cols = st.columns(len(sigs), gap="large")
        x = [d.date().isoformat() for d in h45.date]
        for col, s in zip(cols, sigs):
            raw, unit = SIGNALS[s][0], SIGNALS[s][1]
            dec = ui.DECIMALS.get(unit, 2)
            vals = [None if pd.isna(v) else round(float(v), dec + 1) for v in h45[raw]]
            ref = [None if pd.isna(v) else round(float(v), dec + 1) for v in sig45[f"{s}__reference"]]
            name, u = i18n.signal(s, lang), i18n.unit(unit, lang)
            with col:
                st.html(f'<div style="font-weight:500;font-size:var(--t-body);margin-bottom:.3rem">{name}, {u}</div>')
                islands.timeline(x, [{"name": tr("reading", lang), "values": vals, "color": K["series1"], "label": tr("reading", lang)},
                                     {"name": tr("norm", lang), "values": ref, "color": K["norm"], "dash": True}],
                                 height=200, unit=u, dec=dec, aria=tr("as.sens_aria", lang, s=name), rpad=52)

# ================================================================ advanced
st.html(f'<div class="q-gap" style="height:2rem"></div><div class="q-subhead q-sec" data-ic="info">{tr("as.sec_tech", lang)}</div>')
top_ev = ev[0] if ev else None
part = islands.SIGNAL_PART[row.asset_type].get(top_ev["signal"]) if top_ev else None
with st.expander(tr("as.flow_more", lang), icon=":material/linear_scale:"):
    st.html(f'<div class="q-section-sub">{tr("as.flow.caveat", lang)}</div>'
            + ui.flow_html(top_ev, float(row.risk_7d), band, i18n.part(part, lang) if part else None, lang))
with st.expander(tr("as.norm_title", lang), icon=":material/straighten:"):
    st.markdown(tr("as.norm_body", lang))
with st.expander(tr("as.tech_title", lang), icon=":material/info:"):
    how = tr("as.tech_stored", lang) if stored else tr("as.tech_live", lang)
    st.markdown(f"- {tr('as.tech_row', lang, m=ctx.data['manifest']['model'], r=row.row_id, how=how)}\n"
                f"- {tr('as.tech_raw', lang, f=f'`{row.fault_type}`')}\n"
                f"- {tr('as.tech_ens', lang)}\n"
                + "".join(f"- {i18n.fault(c, lang)}: {fmt_score(s)}\n" for c, s in fault_ranking(row)))
