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


def _code_stamp() -> tuple:
    """(path, mtime, size) of every qorga source file: changes when a deploy pulls new UI code."""
    return tuple(sorted((str(f), f.stat().st_mtime_ns, f.stat().st_size) for f in (ROOT / "app" / "qorga").glob("*.py")))


# Hot redeploy guard: Community Cloud pulls a new release into the RUNNING server, and Streamlit re-executes this
# script but keeps the already-imported qorga modules (old strings, old functions) -> new code against old modules
# (UX-14 release: KeyError 'nav.privacy' until the process restarted). When the UI source files changed since they
# were imported, drop those modules and the caches built from them so this run imports the new release. Only the UI
# package: pm (models, features, texts) is not touched by UI releases and keeps its imported state.
_stamp = _code_stamp()
if getattr(sys, "_qorga_code_stamp", None) != _stamp:   # missing = loaded by an older release (or a fresh process: no-op)
    for _name in [n for n in sys.modules if n == "qorga" or n.startswith("qorga.")]:
        del sys.modules[_name]
    st.cache_data.clear()
    st.cache_resource.clear()
sys._qorga_code_stamp = _stamp

from qorga import brand, islands, state, theme, ui  # noqa: E402
from qorga.data import Ctx, available_sources, load_source  # noqa: E402
from qorga.i18n import LANG_LABEL, LANGS, tr  # noqa: E402

avail = available_sources()

# ---- view state, read from the URL once per session (deep links, reloads, theme switch) ----
if "_qp_done" not in st.session_state:
    qp = st.query_params
    if qp.get("src") in avail:
        state.keep("src", qp["src"])
    if qp.get("lang") in LANGS:
        state.keep("lang", qp["lang"])
    if qp.get("theme") in ("light", "dark"):
        st.session_state.theme = qp["theme"]
    if qp.get("big") == "1":
        state.keep("big", True)
    if qp.get("nav") == "side":  # UX-14: navigation layout (header is the default and needs no parameter)
        state.keep("nav_layout", "sidebar")
    for p, key in (("asset", "sel_asset"), ("hl", "hl_asset"), ("focus", "mim_focus"), ("cal", "cal_pick")):
        if qp.get(p):  # asset ids are upper case (A0060); a hand-typed a0060 opens the same card
            st.session_state[key] = qp[p].strip().upper() if p in ("asset", "hl") else qp[p]
            if p == "asset":
                st.session_state._sel_auto = None   # chosen by the link, not the automatic default
    if qp.get("day"):
        st.session_state._qp_day = qp["day"]
    st.session_state._qp_replay = {k: qp[k] for k in ("replay_case", "replay_step") if k in qp}
    st.session_state._go_done = qp.get("go")  # a loaded/shared URL is read via "asset"; "go" acts only on in-app clicks
    st.session_state._qp_done = True
# an in-app row link (islands.row_links: st.page_link with go=<asset>~<n>) names the asset to open (QA-13). Only "go"
# is adopted, once per token (n changes on every overview render): other page links carry the asset known when they
# were drawn, which a page may have changed since. "go" stays in the URL so the rewrite below adds no history entry.
_go = st.query_params.get("go")
if _go and _go != st.session_state.get("_go_done"):
    st.session_state._go_done = _go
    st.session_state.sel_asset = _go.split("~")[0].strip().upper()
    st.session_state._sel_auto = None
# widget-bound view state: put the kept copies back before any widget exists (qorga.state)
state.restore("src", "lang", "big", "nav_layout", *(f"day_{k}" for k in avail))
if st.session_state.get("nav_layout") not in ("header", "sidebar"):  # first visit, or the segmented control was cleared
    state.keep("nav_layout", state._store().get("_nav_prev", "header"))
state._store()["_nav_prev"] = st.session_state.nav_layout
SIDEBAR = st.session_state.nav_layout == "sidebar"
# sidebar layout: Streamlit's own collapsible sidebar. An int = its width in px with the "auto" state (open on desktop,
# a closed drawer on phones). UX-14.2: 312 px (Large Mode 344) so "Сравнение оборудования" fits on one line.
SIDE_W = 344 if st.session_state.get("big") else 312
st.set_page_config(page_title="QORGA AI", page_icon=":material/shield:", layout="wide",
                   initial_sidebar_state=SIDE_W if SIDEBAR else "collapsed")
if not state.has("lang"):
    state.keep("lang", "ru")
if not state.has("big"):
    state.keep("big", False)
st.session_state.setdefault("theme", "light")
lang = st.session_state.lang if st.session_state.lang in LANGS else "ru"

theme.inject_css()
islands.theme_guard(theme.mode())  # keeps Streamlit's own theme equal to the selected one (default: white)

if not avail:
    ui.callout(tr("nodata", lang), "warn")
    st.stop()
# Information architecture: three primary workflows in the bar, every advanced tool one "More" click away.
primary = [
    st.Page("views/overview.py", title=tr("nav.overview", lang), icon=":material/radar:", default=True),
    st.Page("views/asset.py", title=tr("nav.asset", lang), icon=":material/precision_manufacturing:"),
    st.Page("views/calendar.py", title=tr("nav.calendar", lang), icon=":material/event_available:"),
]
secondary = [  # (page, one-line description shown in the menu)
    (st.Page("views/compare.py", title=tr("nav.compare", lang), icon=":material/compare_arrows:"), "more.compare"),
    (st.Page("views/timemachine.py", title=tr("nav.timemachine", lang), icon=":material/history:"), "more.timemachine"),
    (st.Page("views/explorer.py", title=tr("nav.explorer", lang), icon=":material/view_list:"), "more.explorer"),
    (st.Page("views/method.py", title=tr("nav.method", lang), icon=":material/menu_book:"), "more.method"),
]
legal = [st.Page("views/privacy.py", title=tr("nav.privacy", lang), icon=":material/shield_person:"),
         st.Page("views/terms.py", title=tr("nav.terms", lang), icon=":material/gavel:")]
nav = st.navigation(primary + [pg for pg, _ in secondary] + legal, position="hidden")  # our own navigation replaces it
is_replay = nav.url_path == "timemachine"
if st.session_state.get("_page") != nav.url_path:  # where the user came from (the card's back button returns there)
    st.session_state._came_from, st.session_state._page = st.session_state.get("_page"), nav.url_path
    st.session_state._page_n = st.session_state.get("_page_n", 0) + 1   # one token per page entry (sidebar drawer)
if st.session_state.get("src") not in avail:
    state.keep("src", avail[0])
if is_replay and "backtest" in avail:
    state.keep("src", "backtest")
src = st.session_state.src
data = load_source(src)
dates = sorted(data["scored"].date.dt.date.unique())
dkey = f"day_{src}"
if "_qp_day" in st.session_state:
    qd = st.session_state.pop("_qp_day")
    if qd in {d.isoformat() for d in dates}:
        state.keep(dkey, date.fromisoformat(qd))
    else:  # a shared link with a date outside this source: say so instead of silently showing another day
        st.session_state._notice = ("ctl.bad_day", {"d": ui.safe_param(qd), "a": f"{dates[0]:%d.%m.%Y}", "b": f"{dates[-1]:%d.%m.%Y}"})
if "_goto_day" in st.session_state:
    state.keep(dkey, st.session_state.pop("_goto_day"))
if st.session_state.get(dkey) not in dates:
    state.keep(dkey, dates[-1] if src == "test" else dates[len(dates) // 2])
replay = None
if is_replay and src == "backtest":
    from qorga.replay import resolve_snapshot
    replay = resolve_snapshot(data["scored"], st.session_state)
    if replay is not None:  # the snapshot binds source, date and asset atomically; keep them for the other pages
        state.keep("src", "backtest")
        state.keep(dkey, st.session_state[dkey])
st.session_state._replay_snapshot = replay
replay_params = replay.params if replay is not None else {}
ctx = Ctx(src=src, data=data, day=st.session_state[dkey], lang=lang)
# UX-14 (browser Back): every link to the card / comparison carries the asset that page will open. Until the user picks
# one, that is the day's top-risk asset, recomputed when source or date change (_sel_auto marks the automatic value).
# Without it the card added ?asset= after the navigation and Streamlit pushed a second history entry (Back stayed).
if not st.session_state.get("sel_asset") or st.session_state.get("_sel_auto") == st.session_state.sel_asset:
    st.session_state.sel_asset = st.session_state._sel_auto = str(ctx.day_frame().asset_id.iloc[0])
params = {**ui.state_params(ctx), **replay_params}
if st.session_state.get("sel_asset"):
    params["asset"] = st.session_state.sel_asset
link_params = {k: v for k, v in params.items() if k not in ("replay_case", "replay_step")}
current = next((pg for pg, _ in secondary if pg.url_path == nav.url_path), None)
active = next((i for i, pg in enumerate(primary) if pg.url_path == nav.url_path), None)


def control_panel(c) -> None:
    """UX-14 Control Panel: language, theme, Large Mode, navigation layout. Same widget keys in both layouts (only one
    layout renders per run), so the values persist across navigation (qorga.state) and live in the URL."""
    c.segmented_control(tr("ctl.lang", lang), list(LANGS), format_func=lambda x: LANG_LABEL[x], **state.track("lang"))
    other = "light" if theme.mode() == "dark" else "dark"
    switch = ui.href(ctx, nav.url_path, **{"theme": other, "asset": params.get("asset"), **replay_params}).replace(
        f"embed_options={theme.mode()}_theme", f"embed_options={other}_theme")
    cur, ic = ("dark", "dark_mode") if theme.mode() == "dark" else ("light", "light_mode")
    c.html(f'<div class="q-field">{tr("ctl.theme", lang)}</div><div class="q-themesw" role="group" aria-label="{tr("ctl.theme", lang)}">'
           f'<span class="q-chip on" aria-current="true"><span class="ic" aria-hidden="true">{ic}</span>{tr("ctl." + cur, lang)}</span>'
           f'<a class="q-pref" href="{switch}" target="_self" aria-label="{tr("ctl.to_" + other, lang)}">'
           f'<span class="ic" aria-hidden="true">{"light_mode" if other == "light" else "dark_mode"}</span>{tr("ctl." + other, lang)}</a></div>')
    c.toggle(tr("ctl.big", lang), help=tr("ctl.big_help", lang), **state.track("big"))
    c.segmented_control(tr("ctl.layout", lang), ["header", "sidebar"], format_func=lambda v: tr(f"ctl.layout.{v}", lang),
                        **state.track("nav_layout"))


def data_controls(width: int | str | None = None) -> None:
    st.segmented_control(tr("ctl.source", lang), avail, format_func=lambda k: tr(f"src.{k}", lang),
                         label_visibility="collapsed", disabled=is_replay, **state.track("src"))
    st.date_input(tr("ctl.date", lang), min_value=dates[0], max_value=dates[-1], format="DD.MM.YYYY",
                  label_visibility="collapsed", width=width or (176 if theme.big() else 156), disabled=is_replay, **state.track(dkey))


panel_label = tr("ctl.panel", lang)
if not SIDEBAR:
    if active is not None:  # Streamlit marks the active link only with a generated class: style it by position
        st.html(f'<style>.st-key-q_nav > :nth-child({active + 1}) [data-testid="stPageLink"] a {{ background:var(--q-sel-bg) !important;'
                f' border-color:var(--q-sel-edge) !important; }} .st-key-q_nav > :nth-child({active + 1}) [data-testid="stPageLink"] a :is(p, span)'
                f' {{ color:var(--q-sel-ink) !important; }}</style>')
    with st.container(horizontal=True, gap="small", vertical_alignment="center", key="q_topbar"):
        st.html(f'<div class="q-brand">{brand.logo_html(theme.mode())}</div>', width="content")
        with st.container(horizontal=True, gap="small", vertical_alignment="center", key="q_nav", width="content"):
            for pg in primary:
                st.page_link(pg, label=pg.title, icon=pg.icon, query_params=link_params)
            # the menu button names the open advanced page, so the user always sees where they are
            more = st.popover(current.title if current else tr("nav.more", lang), icon=current.icon if current else ":material/apps:",
                              help=tr("nav.more_help", lang), type="primary" if current else "tertiary", key="q_more")
            for pg, desc in secondary:
                more.page_link(pg, label=pg.title, icon=pg.icon, query_params=link_params)
                more.html(f'<div class="q-menu-desc">{tr(desc, lang)}</div>')
        with st.container(horizontal=True, gap="small", vertical_alignment="center", key="q_ctl", width="content"):
            data_controls()
            control_panel(st.popover(panel_label, icon=":material/tune:", key="q_display"))   # labelled: no help tooltip
else:
    # UX-14.1 sidebar: top = logo + collapse button (Streamlit's own, restyled in theme.py); middle = main pages and
    # advanced tools; bottom utility area = source/date, the Control Panel (inline expander, not a floating popover)
    # and the legal links. One navigation only (no top bar). The column scrolls on short screens.
    here = nav.url_path or "overview"
    menu = tr("side.menu", lang)
    st.html(f'<style>.st-key-qs_{here} [data-testid="stPageLink"] a {{ background:var(--q-sel-bg) !important; border-color:var(--q-sel-edge) !important; }}'
            f' .st-key-q_side .st-key-qs_{here} [data-testid="stPageLink"] a :is(p, span), .st-key-q_side .st-key-qs_{here} [data-testid="stPageLink"] [data-testid="stIconMaterial"]'
            ' { color:var(--q-sel-ink) !important; }'
            # sidebar mode only: Streamlit's header carries the expand button -> shown, transparent, button as a labelled pill
            ' [data-testid="stHeader"] { display:block !important; background:transparent !important; height:auto !important; pointer-events:none; }'
            ' [data-testid="stHeader"] [data-testid="stExpandSidebarButton"] { pointer-events:auto; margin:14px 16px; height:46px; width:auto;'
            ' padding:0 16px 0 12px; gap:10px; border-radius:12px; border:1px solid var(--q-ctl-edge); background:var(--q-surface);'
            ' color:var(--q-ink); display:inline-flex; align-items:center; box-shadow:var(--shadow-card); }'
            f' [data-testid="stExpandSidebarButton"]::after {{ content:"{menu}"; font-size:var(--t-nav); font-weight:500; color:var(--q-ink); }}'
            ' [data-testid="stApp"]:has([data-testid="stExpandSidebarButton"]) :is(.block-container, [data-testid="stMainBlockContainer"])'
            ' { padding-top:5rem !important; }'
            ' :is(.block-container, [data-testid="stMainBlockContainer"]) { padding-top:1.5rem !important; }</style>')
    islands.close_drawer_on_arrival(f"{here}~{st.session_state.get('_page_n', 0)}")
    islands.sidebar_labels(tr("side.menu", lang), tr("side.close", lang))
    with st.sidebar:
        st.html(f'<div class="q-brand q-side-brand">{brand.logo_html(theme.mode())}</div>')
        with st.container(key="q_side"):
            for head, pages in (("side.primary", primary), ("side.more", [pg for pg, _ in secondary])):
                st.html(f'<div class="q-side-h">{tr(head, lang)}</div>')
                for pg in pages:
                    with st.container(key=f"qs_{pg.url_path or 'overview'}"):
                        st.page_link(pg, label=pg.title, icon=pg.icon, query_params=link_params, width="stretch")
        with st.container(key="q_side_bottom"):
            st.html(f'<div class="q-side-h">{tr("side.data", lang)}</div>')
            data_controls(width="stretch")
            with st.expander(panel_label, icon=":material/tune:", key="q_panel_side"):
                control_panel(st)
            with st.container(horizontal=True, gap="small", key="q_side_legal"):
                for pg in legal:
                    st.page_link(pg, label=pg.title, query_params=link_params)

# the address bar always describes the current view (reload / share = same view)
st.query_params.from_dict({**params, **({"cal": st.session_state.cal_pick} if st.session_state.get("cal_pick") else {}),
                           **({"go": _go} if _go else {})})
st.session_state.ctx = ctx
if st.session_state.get("_notice"):
    k, v = st.session_state.pop("_notice")
    ui.callout(tr(k, lang, **v), "warn")
try:
    nav.run()
except ui.PageEnd:  # an explained empty state ended the page early (comparison without peers, replay without cases)
    pass
# UX-14 footer: source and date, the prediction disclaimer, methodology, privacy, terms, project information
ui.footer(ctx, secondary[3][0], legal, link_params)
