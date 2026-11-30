"""Оборудование — filter and search the whole fleet on the selected date; a row opens the asset card."""
import pandas as pd
import streamlit as st

from qorga import i18n, ui
from qorga.data import risk_matrix
from qorga.i18n import tr

ctx = st.session_state.ctx
lang = ctx.lang
ui.source_banner(ctx)
st.html(f'<div class="q-title">{tr("ex.title", lang, d=f"{ctx.day:%d.%m.%Y}")}</div>'
        f'<div class="q-lead">{tr("ex.lead", lang)}</div>')

day = ctx.day_frame()
f1, f3 = st.columns([1, 2], vertical_alignment="bottom")
f2, f4 = st.columns([1, 1], vertical_alignment="bottom")
q = f1.text_input(tr("ex.search", lang), placeholder="A0060", key="ex_q").strip().upper()
types = f2.pills(tr("ex.type", lang), ["motor", "pump", "fan", "gearbox"], selection_mode="multi", key="ex_types",
                 format_func=lambda x: i18n.atype(x, lang))
shops = f3.multiselect(tr("ex.shop", lang), sorted(day.workshop.unique()), key="ex_shops",
                       placeholder=tr("ex.all_shops", lang), format_func=lambda w: ui.shop(w, lang))
bands = f4.pills(tr("ex.priority", lang), ["high", "medium", "low"], selection_mode="multi", key="ex_bands",
                 format_func=lambda b: f'{ui.ICONS[b]} {i18n.band_label(b, lang, short=True)}')

d = day
if q:
    d = d[d.asset_id.str.contains(q, regex=False)]
if types:
    d = d[d.asset_type.isin(types)]
if shops:
    d = d[d.workshop.isin(shops)]
if bands:
    d = d[d.status.isin(bands)]

m = risk_matrix(ctx.upto()).iloc[:, -14:] * 100
c = {k: tr(f"col.{k}", lang) for k in ("level", "asset", "type", "shop", "risk", "trend", "fault", "hist")}
table = pd.DataFrame({
    c["level"]: [f'{ui.ICONS[s]} {i18n.band_label(s, lang, short=True)}' for s in d.status],
    c["asset"]: d.asset_id.values,
    c["type"]: [i18n.atype(x, lang) for x in d.asset_type],
    c["shop"]: [w.replace("Workshop_", "") for w in d.workshop],
    c["risk"]: (d.risk_7d * 100).values,
    c["trend"]: [m.loc[a].dropna().round(1).tolist() for a in d.asset_id],
    c["fault"]: [i18n.fault(f, lang) for f in d.fault_type],
    c["hist"]: d.hist_days.astype(int).values,
})
st.html(f'<div class="q-note">{tr("ex.shown", lang, k=len(d), n=len(day))}</div>')
if d.empty:
    ui.callout(tr("ex.empty", lang))
else:
    fs = 1.25 if st.session_state.get("big") else 1.0
    sel = st.dataframe(
        table, hide_index=True, width="stretch", height=min(int((38 + 35 * len(table)) * fs), int(640 * fs)),
        on_select="rerun", row_height=int(35 * fs), selection_mode="single-row", key=f"ex_table_{ctx.src}_{ctx.day}_{lang}",
        column_config={
            c["risk"]: st.column_config.ProgressColumn(c["risk"], format="%.1f%%", min_value=0, max_value=100),
            c["trend"]: st.column_config.LineChartColumn(c["trend"], y_min=0, y_max=100),
            c["hist"]: st.column_config.NumberColumn(help=tr("col.hist_help", lang)),
        })
    rows = sel.selection.rows if sel else []
    if rows:
        st.session_state.sel_asset = table.iloc[rows[0]][c["asset"]]
        st.switch_page("views/asset.py")
