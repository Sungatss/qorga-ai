"""QORGA AI — engineer dashboard (Streamlit). Run from the repo root: streamlit run app/app.py

Reads only pipeline outputs (outputs/dashboard/*), the raw sensor history and the view's own
saved model. Never trains, never writes artifacts, never calls external services. Everything
shown is real model output or real sensor data; nothing after the selected date is shown,
except known outcomes in the retrospective, which stay hidden until the user reveals them.

View state (source, date, language RU/KZ/EN, theme, large display mode, selected asset) lives in the
session and in the URL, so page links, full reloads and deep links come back to the same view:
?src=backtest&day=2026-10-27&lang=en&theme=dark&big=1&asset=A0060
Theme: Streamlit's own light/dark theme (.streamlit/config.toml) is pinned with embed_options=<theme>_theme,
so every native widget follows the designed palette; the server-side tokens follow the same state.
Design system: docs/FRONTEND.md."""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "src", ROOT / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import streamlit as st  # noqa: E402

from qorga import islands, theme, ui  # noqa: E402
from qorga.data import Ctx, available_sources, load_source  # noqa: E402
from qorga.i18n import LANG_LABEL, LANGS, tr  # noqa: E402

st.set_page_config(page_title="QORGA AI", page_icon=":material/shield:", layout="wide",
                   initial_sidebar_state="collapsed")
avail = available_sources()

# ---- view state, read from the URL once per session (deep links, reloads, theme switch) ----
if "_qp_done" not in st.session_state:
    qp = st.query_params
    if qp.get("src") in avail:
        st.session_state.src = qp["src"]
    if qp.get("lang") in LANGS:
        st.session_state.lang = qp["lang"]
    if qp.get("theme") in ("light", "dark"):
        st.session_state.theme = qp["theme"]
    if qp.get("big") == "1":
        st.session_state.big = True
    for p, key in (("asset", "sel_asset"), ("hl", "hl_asset"), ("focus", "mim_focus"), ("cal", "cal_pick")):
        if qp.get(p):
            st.session_state[key] = qp[p]
    if qp.get("day"):
        st.session_state._qp_day = qp["day"]
    st.session_state._qp_done = True
st.session_state.setdefault("lang", "ru")
st.session_state.setdefault("theme", "light")
st.session_state.setdefault("big", False)
lang = st.session_state.lang if st.session_state.lang in LANGS else "ru"

theme.inject_css()
islands.theme_guard(theme.mode())  # keeps Streamlit's own theme equal to the selected one (default: white)

if not avail:
    ui.callout(tr("nodata", lang), "warn")
    st.stop()
if st.session_state.get("src") not in avail:
    st.session_state.src = avail[0]
src = st.session_state.src
data = load_source(src)
dates = sorted(data["scored"].date.dt.date.unique())
dkey = f"day_{src}"
if "_qp_day" in st.session_state:  # only a date that exists in this view is accepted
    qd = st.session_state.pop("_qp_day")
    if qd in {d.isoformat() for d in dates}:
        st.session_state[dkey] = date.fromisoformat(qd)
if "_goto_day" in st.session_state:
    st.session_state[dkey] = st.session_state.pop("_goto_day")
if dkey not in st.session_state:
    st.session_state[dkey] = dates[-1] if src == "test" else dates[len(dates) // 2]

pages = [
    st.Page("views/overview.py", title=tr("nav.overview", lang), icon=":material/radar:", default=True),
    st.Page("views/explorer.py", title=tr("nav.explorer", lang), icon=":material/view_list:"),
    st.Page("views/asset.py", title=tr("nav.asset", lang), icon=":material/precision_manufacturing:"),
    st.Page("views/compare.py", title=tr("nav.compare", lang), icon=":material/compare_arrows:"),
    st.Page("views/calendar.py", title=tr("nav.calendar", lang), icon=":material/event_available:"),
    st.Page("views/timemachine.py", title=tr("nav.timemachine", lang), icon=":material/history:"),
]
nav = st.navigation(pages, position="hidden")  # our own top bar below replaces the built-in one
ctx = Ctx(src=src, data=data, day=st.session_state[dkey], lang=lang)
params = ui.state_params(ctx)
if st.session_state.get("sel_asset"):
    params["asset"] = st.session_state.sel_asset

with st.container(horizontal=True, gap="small", vertical_alignment="center"):
    st.html('<div class="q-brand" style="margin-right:1.6rem">QORGA</div>', width="content")
    for pg in pages:
        st.page_link(pg, label=pg.title, icon=pg.icon, query_params={k: v for k, v in params.items() if k != "asset"})

ctl = st.container(horizontal=True, gap="small", vertical_alignment="center", horizontal_alignment="right")
ctl.segmented_control(tr("ctl.source", lang), avail, key="src", format_func=lambda k: tr(f"src.{k}", lang),
                      label_visibility="collapsed")
ctl.date_input(tr("ctl.date", lang), key=dkey, min_value=dates[0], max_value=dates[-1], format="DD.MM.YYYY",
               label_visibility="collapsed", width=136)
ctl.segmented_control(tr("ctl.lang", lang), list(LANGS), key="lang", format_func=lambda x: LANG_LABEL[x],
                      label_visibility="collapsed")
ctl.toggle(tr("ctl.big", lang), key="big", help=tr("ctl.big_help", lang))
other = "light" if theme.mode() == "dark" else "dark"
switch = ui.href(ctx, nav.url_path, **{"theme": other, "asset": params.get("asset")}).replace(
    f"embed_options={theme.mode()}_theme", f"embed_options={other}_theme")
icon = "light_mode" if other == "light" else "dark_mode"
ctl.html(f'<a class="q-pref" href="{switch}" target="_self" aria-label="{tr("ctl.to_" + other, lang)}" '
         f'title="{tr("ctl.to_" + other, lang)}"><span class="ic" aria-hidden="true">{icon}</span>'
         f'{tr("ctl." + other + "_short", lang)}</a>', width="content")

# the address bar always describes the current view (reload / share = same view)
st.query_params.from_dict({**params, **({"cal": st.session_state.cal_pick} if st.session_state.get("cal_pick") else {})})
st.session_state.ctx = ctx
nav.run()
