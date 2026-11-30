"""Сравнение — an asset next to genuinely comparable peers (same type and ratings, similar observed operation).
Peers and sensor snapshots come from qorga.intelligence.equipment_comparison (frozen view norms, per-asset
history start, closest operating conditions first). Descriptive only: a difference does not prove a cause."""
import streamlit as st

from pm.texts import FAULT_SIGNALS, fmt_risk
from qorga import i18n, islands, ui
from qorga.data import Ctx, load_assets, load_source
from qorga.i18n import tr
from qorga.intelligence import equipment_comparison
from qorga.theme import t


@st.cache_data(show_spinner=False, max_entries=128)
def _comparison(src: str, day, asset_id: str, model: str, built_at: str) -> dict:
    """Explicit cache keys (source, date, asset, loaded model + build time); ctx is rebuilt inside."""
    return equipment_comparison(Ctx(src=src, data=load_source(src), day=day, lang="ru"), asset_id)

ctx = st.session_state.ctx
lang, K = ctx.lang, t()
day = ctx.day_frame().set_index("asset_id")
assets = load_assets()
ui.source_banner(ctx)

ids = day.index.tolist()
if st.session_state.get("sel_asset") not in ids:
    st.session_state.sel_asset = ids[0]
head = st.columns([3, 2], vertical_alignment="bottom")
with head[1]:
    a = st.selectbox(tr("cmp.asset", lang), ids, index=ids.index(st.session_state.sel_asset),
                     format_func=lambda x: f"{x}, {i18n.atype(day.asset_type[x], lang)}, {fmt_risk(day.risk_7d[x])}")
st.session_state.sel_asset = a
res = _comparison(ctx.src, ctx.day, a, ctx.data["manifest"]["model"], ctx.data["manifest"]["built_at"])
pol = res["policy"]
with head[0]:
    st.html(f'<div class="q-title">{tr("cmp.title", lang)}</div>'
            f'<div class="q-lead">{tr("cmp.lead", lang, l=f"{pol["load_tolerance_pp"]:g}", a=f"{pol["ambient_tolerance_c"]:g}", w=pol["window_days"])}</div>')

peers = res["peers"]
if not peers:
    ui.callout(tr("cmp.none", lang, id=a))
    st.stop()
by_peer = {p["asset_id"]: p for p in peers}
b = st.selectbox(tr("cmp.peer", lang), list(by_peer), key=f"cmp_peer_{a}_{ctx.day}",
                 format_func=lambda x: tr("cmp.peer_fmt", lang, id=x, risk=fmt_risk(by_peer[x]["risk_7d"]),
                                          dl=f"{by_peer[x]['load_difference_pp']:+.0f}"),
                 help=tr("cmp.peer_help", lang))
st.html(f'<div class="q-note">{tr("cmp.peers_n", lang, n=res["eligible_peer_count"])}</div>')
peer, target = by_peer[b], res["target"]

# ---------------------------------------------------------------- essential: the two risks side by side
st.write("")
l, r = st.columns(2, gap="large")
for col, x, color in ((l, a, K["series1"]), (r, b, K["series2"])):
    s = day.loc[x]
    col.html(f'<div class="q-plate"><div class="q-plate-title"><span class="q-swatch" style="background:{color}"></span>'
             f'{x}, {i18n.atype(s.asset_type, lang)}, {ui.shop(s.workshop, lang)}</div>'
             f'<div class="q-metric" style="margin-top:.4rem"><div class="big" style="font-size:calc(var(--t-metric) * .62)">{fmt_risk(s.risk_7d)}</div>'
             f'<div class="side">{ui.tag(s.status, lang)}<div class="cap">{tr("if_failure_lc", lang)}: {i18n.fault(s.fault_type, lang)}</div></div></div></div>')

# ---------------------------------------------------------------- supporting
st.html('<div style="height:1.5rem"></div>')
c1, c2 = st.columns([1, 1.5], gap="large")
with c1:
    with st.container(border=True):
        me = assets.loc[a]
        cond_t, cond_p = target["conditions"], peer["conditions"]
        same_shop = day.workshop[a] == day.workshop[b]
        long_hist = min(target["hist_days"], peer["hist_days"]) >= 30
        checks = [
            (True, tr("cmp.chk_type", lang, t=i18n.atype(me.asset_type, lang))),
            (True, tr("cmp.chk_rating", lang, kw=f"{me.nominal_power_kw:g}", rpm=f"{me.nominal_rpm:g}")),
            (True, tr("cmp.chk_load", lang, w=pol["window_days"], a=f"{cond_t['load_pct']['mean']:.0f}",
                      b=f"{cond_p['load_pct']['mean']:.0f}")),
            (True, tr("cmp.chk_amb", lang, a=f"{cond_t['ambient_temp_c']['mean']:.1f}", b=f"{cond_p['ambient_temp_c']['mean']:.1f}")),
            (same_shop, tr("cmp.chk_shop", lang, a=day.workshop[a].replace("Workshop_", ""), b=day.workshop[b].replace("Workshop_", ""))),
            (long_hist, tr("cmp.chk_hist", lang, a=target["hist_days"], b=peer["hist_days"])),
        ]
        st.html(f'<div class="q-section">{tr("cmp.same_title", lang)}</div>'
                + "".join(f'<div class="q-check"><span class="{"ok" if ok else "no"}" aria-hidden="true">{"✓" if ok else "≠"}</span>'
                          f'<span>{txt}</span></div>' for ok, txt in checks))
with c2:
    with st.container(border=True):
        st.html(f'<div class="q-section">{tr("cmp.risk_title", lang)}</div><div class="q-section-sub"></div>')
        upto = ctx.upto()
        ra = upto[upto.asset_id == a].sort_values("date").tail(30).set_index("date").risk_7d
        rb = upto[upto.asset_id == b].sort_values("date").tail(30).set_index("date").risk_7d
        x = sorted(set(ra.index) | set(rb.index))
        islands.timeline([d.date().isoformat() for d in x],
                         [{"name": a, "values": [None if d not in ra.index else round(float(ra[d]) * 100, 2) for d in x],
                           "color": K["series1"], "label": a},
                          {"name": b, "values": [None if d not in rb.index else round(float(rb[d]) * 100, 2) for d in x],
                           "color": K["series2"], "label": b, "dash": True}],
                         height=230, pct=True, ymin=0, ymax=100, rpad=64, aria=tr("cmp.risk_title", lang),
                         thresholds=[{"y": 50, "label": "50%", "color": K["critical"], "text": K["critical_text"]},
                                     {"y": 20, "label": "20%", "color": K["serious_edge"], "text": K["serious_text"]}])

st.html('<div style="height:1.5rem"></div>')
with st.container(border=True):
    wanted = list(dict.fromkeys(FAULT_SIGNALS[day.fault_type[a]] + FAULT_SIGNALS[day.fault_type[b]]))
    rows = []
    for s in peer["sensors"]:
        if s["signal"] not in wanted:
            continue
        ta, tb = s["target"], s["peer"]
        if ta["value"] is None and tb["value"] is None:
            continue
        dec = ui.DECIMALS.get(s["unit"], 2)
        u = i18n.unit(s["unit"], lang)
        fmtv = lambda r: "—" if r["value"] is None else f"{r['value']:.{dec}f} {u}"  # noqa: E731
        rows.append({"name": i18n.signal(s["signal"], lang), "sub": f"{a}: {fmtv(ta)}   {b}: {fmtv(tb)}",
                     "a": ta["change_pct"], "b": tb["change_pct"],
                     "_k": max(abs(ta["change_pct"] or 0), abs(tb["change_pct"] or 0))})
    rows.sort(key=lambda r: -r["_k"])
    st.html(f'<div class="q-section">{tr("cmp.sens_title", lang)}</div>'
            f'<div class="q-section-sub">{tr("cmp.sens_sub", lang)}</div>'
            + ui.pair_rows(rows, a, b, lang)
            + f'<div class="q-caption">{tr("cmp.note", lang)}</div>')
