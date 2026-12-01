"""Оборудование — filter and search the whole fleet on the selected date; a row opens the asset card."""
import pandas as pd
import streamlit as st

from qorga import i18n, state, ui
from qorga.data import risk_matrix
from qorga.i18n import tr

ctx = st.session_state.ctx
lang = ctx.lang
ui.source_banner(ctx)
st.html(f'<div class="q-title">{tr("ex.title", lang, d=f"{ctx.day:%d.%m.%Y}")}</div>'
        f'<div class="q-lead">{tr("ex.lead", lang)}</div>')

day = ctx.day_frame()
FILTERS = ("ex_q", "ex_types", "ex_shops", "ex_bands")
COLS_DEFAULT = ["type", "trend", "fault"]
# filters and columns survive a visit to a card and back (qorga.state); workshops not in this source are dropped
state.restore(*FILTERS, "ex_cols")
if not state.has("ex_cols"):
    state.keep("ex_cols", COLS_DEFAULT)
shop_opts = sorted(day.workshop.unique())
if any(w not in shop_opts for w in st.session_state.get("ex_shops") or []):
    state.keep("ex_shops", [w for w in st.session_state.ex_shops if w in shop_opts])


def _reset() -> None:
    for k in FILTERS:
        state.drop(k)


f1, f3 = st.columns([1, 2], vertical_alignment="bottom")
f2, f4 = st.columns([1, 1], vertical_alignment="bottom")
q = (f1.text_input(tr("ex.search", lang), placeholder="A0060", help=tr("ex.search_help", lang), **state.track("ex_q")) or "").strip().upper()
types = f2.pills(tr("ex.type", lang), ["motor", "pump", "fan", "gearbox"], selection_mode="multi",
                 format_func=lambda x: i18n.atype(x, lang), **state.track("ex_types"))
shops = f3.multiselect(tr("ex.shop", lang), shop_opts, placeholder=tr("ex.all_shops", lang),
                       format_func=lambda w: ui.shop(w, lang), **state.track("ex_shops"))
bands = f4.pills(tr("ex.priority", lang), ["high", "medium", "low"], selection_mode="multi",
                 format_func=lambda b: f'{ui.ICONS[b]} {i18n.band_label(b, lang, short=True)}', **state.track("ex_bands"))

d = day
if q:
    d = d[d.asset_id.str.contains(q, regex=False)]
if types:
    d = d[d.asset_type.isin(types)]
if shops:
    d = d[d.workshop.isin(shops)]
if bands:
    d = d[d.status.isin(bands)]

optional = ["type", "trend", "fault", "shop", "hist"]
shown = st.pills(tr("ex.cols", lang), optional, selection_mode="multi", format_func=lambda k: tr(f"col.{k}", lang),
                 help=tr("ex.cols_help", lang), **state.track("ex_cols")) or []
m = risk_matrix(ctx.upto()).iloc[:, -14:] * 100
c = {k: tr(f"col.{k}", lang) for k in ("level", "asset", "type", "shop", "risk", "trend", "fault", "hist")}
table = pd.DataFrame({
    c["level"]: [f'{ui.ICONS[s]} {i18n.band_label(s, lang, short=True)}' for s in d.status],
    c["asset"]: d.asset_id.values,
    c["type"]: [i18n.atype(x, lang) for x in d.asset_type],
    c["shop"]: [w.replace("Workshop_", "") for w in d.workshop],
    c["risk"]: (d.risk_7d * 100).values,
    c["trend"]: [m.loc[a].dropna().round(1).tolist() for a in d.asset_id],
    c["fault"]: [i18n.fault_for(f, a, lang) for f, a in zip(d.fault_type, d.asset_type)],
    c["hist"]: d.hist_days.astype(int).values,
})
table = table[[c[k] for k in ("level", "asset", "type", "shop", "risk", "trend", "fault", "hist")
               if k in ("level", "asset", "risk") or k in shown]]
active = bool(q or types or shops or bands)
with st.container(horizontal=True, vertical_alignment="center", gap="small"):
    st.html(f'<div class="q-note" style="margin:0">{tr("ex.shown", lang, k=len(d), n=len(day))}'
            f'{" " + tr("ex.open_hint", lang) if len(d) else ""}</div>', width="content")
    if active:
        st.button(tr("ex.reset", lang), icon=":material/filter_alt_off:", type="tertiary", on_click=_reset, key="ex_reset")
if d.empty:
    ui.callout(tr("ex.empty", lang))
else:
    fs = 1.0  # large mode scales the grid with CSS zoom (theme.py); the canvas grid ignores font tokens
    sel = st.dataframe(
        table, hide_index=True, width="stretch", height=min(int((38 + 35 * len(table)) * fs), int(640 * fs)),
        on_select="rerun", row_height=int(35 * fs), selection_mode="single-row", key=f"ex_table_{ctx.src}_{ctx.day}_{lang}",
        column_config={
            c["risk"]: st.column_config.ProgressColumn(c["risk"], format="%.1f%%", min_value=0, max_value=100),
            c["trend"]: st.column_config.LineChartColumn(c["trend"], y_min=0, y_max=100),
            **({c["hist"]: st.column_config.NumberColumn(help=tr("col.hist_help", lang))} if "hist" in shown else {}),
        })
    rows = sel.selection.rows if sel else []
    if rows:
        st.session_state.sel_asset, st.session_state._sel_auto = table.iloc[rows[0]][c["asset"]], None
        st.switch_page("views/asset.py")
