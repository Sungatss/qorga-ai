"""HTML components rendered with st.html. All text is escaped and translated (qorga.i18n);
all numbers come from data."""
import calendar as _cal
from html import escape
from urllib.parse import urlencode

import streamlit as st

from pm.explain import LOAD_ADJUSTED
from pm.texts import fmt_rate, fmt_risk

from . import i18n
from .data import Ctx
from .i18n import tr
from .theme import BANDS, big, mode, t

DECIMALS = {"°C": 1, "%": 0, "мм/с": 2, "А": 1, "бар": 2, "м³/ч": 3}
ICONS = {"high": "▲", "medium": "◆", "low": "○"}


class PageEnd(Exception):
    """UX-14.1: a page with nothing more to show (an explained empty state) ends here instead of st.stop(), so the app
    still renders the footer: Streamlit drops anything rendered after st.stop(), even from a finally block."""


def safe_param(v, n: int = 40) -> str:
    """A value taken from the URL, for display inside HTML: escaped and length-capped. VE-05: notices echoed the
    raw ?asset= / ?day= text, so a crafted link could place its own markup (e.g. a link) inside a QORGA warning."""
    v = str(v).strip()
    return escape(v if len(v) <= n else v[:n] + "…")


def shop(w: str, lang: str = "ru") -> str:
    return i18n.shop(w, lang)


# ------------------------------------------------------------------------------- state-preserving links
def state_params(ctx: Ctx) -> dict:
    """Everything a full page load needs to come back to the same view (source, date, language,
    theme, large display mode). Used for st.page_link and for plain HTML links."""
    p = {"src": ctx.src, "day": ctx.day.isoformat(), "lang": ctx.lang, "theme": mode()}
    if big():
        p["big"] = "1"
    try:
        if st.session_state.get("nav_layout") == "sidebar":   # UX-14: navigation layout survives links and reloads
            p["nav"] = "side"
    except Exception:  # outside a Streamlit run
        pass
    return p


def href(ctx: Ctx, page: str = "", **extra) -> str:
    """Plain link (full page load) that keeps the state; embed_options pins Streamlit's own theme."""
    p = {**state_params(ctx), **{k: v for k, v in extra.items() if v is not None}}
    return f"{page}?{urlencode(p)}&embed_options={mode()}_theme"


# ------------------------------------------------------------------------------------- source and tags
def source_banner(ctx: Ctx) -> None:
    """UX-14: one line at the top (forecast vs retrospective = outcome unknown vs known); the explanation of what
    that means moved to the footer (ui.footer), next to the data source and date."""
    lang = ctx.lang
    st.html(f'<div class="q-source {ctx.src}" role="note"><span class="dot" aria-hidden="true"></span>'
            f'<span class="txt"><b>{escape(tr("src.lead." + ctx.src, lang))}</b></span></div>')


def risk_disclaimer(lang: str) -> str:
    """Short warning placed next to every risk estimate (UX-14)."""
    return f'<div class="cap q-disc">{escape(tr("risk.disc", lang))}</div>'


def tag(band: str, lang: str = "ru", text: str | None = None) -> str:
    return (f'<span class="q-tag {band}" title="{escape(i18n.band_range(band, lang))}">{ICONS[band]} '
            f'{escape(text or i18n.band_label(band, lang))}</span>')


def chip(band: str, lang: str = "ru", short: bool = True) -> str:
    return tag(band, lang, i18n.band_label(band, lang, short=short))


def band_note(ctx: Ctx, band: str) -> str:
    b = ctx.bands.get(band) or {}
    if b.get("observed_rate") is None:
        return ""
    return tr("band.note", ctx.lang, rate=fmt_rate(b["observed_rate"]))


def short_why(ev: list[dict], lang: str = "ru") -> str:
    """The strongest deviation from the asset's own norm (numbers from data)."""
    if not ev:
        return escape(tr("no_ev", lang))
    e = ev[0]
    name = i18n.signal(e["signal"], lang)
    chg = e.get("change_pct")
    age = escape(i18n.reading_freshness(e.get("age_days"), lang))
    if chg is None or chg != chg:
        return f"{escape(name)}: {e['value']:.{DECIMALS.get(e['unit'], 2)}f} {escape(i18n.unit(e['unit'], lang))} ({age})"
    return f"{escape(name)} {chg:+.0f}% {escape(tr('to_norm', lang))} ({age})"


def reading_value(reading: dict, unit: str, lang: str) -> str:
    """Plain text for comparison/flow summaries; preserves the reading, adds age."""
    v = reading.get("value")
    if v is None or v != v:
        return "—"
    return (f"{v:.{DECIMALS.get(unit, 2)}f} {i18n.unit(unit, lang)} "
            f"({i18n.reading_freshness(reading.get('age_days'), lang)})")


def queue_row(rank: int, row, ev: list[dict], lang: str, selected: bool = False, href: str | None = None,
              inapp: bool = False) -> str:
    """inapp=True: a plain click is handed to a hidden st.page_link (islands.row_links), so the card opens inside
    the app instead of reloading the page; the real href stays for new tabs, middle click and no-JS."""
    band = row.status
    hist = f", {tr('hist_short', lang, n=int(row.hist_days))}" if row.hist_days < 30 else ""
    cond = tr("if_failure_lc", lang)
    level = f'{i18n.band_label(band, lang)}. ' if band != "low" else ""
    if level:
        cond = cond[0].upper() + cond[1:]
    head = (f'<span class="mark" aria-hidden="true"></span><span class="id">{escape(row.asset_id)}</span>'
            f'<span class="where">{escape(i18n.atype(row.asset_type, lang))}, {escape(shop(row.workshop, lang))}{hist}</span>')
    why = f'<div class="why">{escape(level)}{escape(cond)}: {escape(i18n.fault_for(row.fault_type, row.asset_type, lang))}; {short_why(ev, lang)}</div>'
    proxy = f' data-inapp="{escape(row.asset_id)}"' if href and inapp else ""
    tagname = f'a href="{escape(href)}" target="_self"{proxy}' if href else "div"
    close = "a" if href else "div"
    cur = ' aria-current="true"' if selected else ""
    return (f'<{tagname} class="q-qrow {band}{" sel" if selected else ""}"{cur}><div class="n">{rank}</div>'
            f'<div>{head}{why}</div><div class="p">{fmt_risk(row.risk_7d)}</div></{close}>')


# ------------------------------------------------------------------------------------------ evidence
DEV_SCALE = 200  # deviation bars span +-200 % of the asset's own norm


def _cap_mark(chg: float) -> str:
    """VE-05: a bar beyond the +-200 % scale ends in a chevron, so +1807 % no longer looks equal to +250 %
    (the exact value is always printed next to the bar)."""
    if abs(chg) <= DEV_SCALE:
        return ""
    return f'<b class="cap {"r" if chg > 0 else "l"}"></b>'

def deviation_rows(ev: list[dict], lang: str = "ru") -> str:
    """Reading vs the asset's own norm as a centred bar (left = below norm, right = above; capped at ±200%)."""
    rows = []
    for e in ev:
        name = i18n.signal(e["signal"], lang)
        u, dec = i18n.unit(e["unit"], lang), DECIMALS.get(e["unit"], 2)
        chg, ref = e.get("change_pct"), e.get("reference")
        if chg is not None and chg == chg:
            w = min(abs(chg), 200) / 200 * 50
            left = 50 if chg >= 0 else 50 - w
            bar = (f'<div class="bar" aria-hidden="true"><i style="left:{left:.1f}%;width:{max(w, .6):.1f}%"></i>'
                   + _cap_mark(chg) + '<span class="mid"></span></div>')
            val = f'{chg:+.0f}%<small>{escape(tr("to_norm", lang))}</small>'
        else:
            bar = '<div class="bar" aria-hidden="true"><span class="mid"></span></div>'
            val = f'—<small>{escape(tr("dev.no_norm", lang))}</small>'
        v = f"{e['value']:.{dec}f}"
        if ref is not None and ref == ref:
            sub = tr("dev.now_norm", lang, v=v, u=u, r=f"{ref:.{dec}f}")
        elif e["signal"] in LOAD_ADJUSTED:
            sub = tr("dev.na_load", lang, v=v, u=u)
        else:
            sub = tr("dev.na_hist", lang, v=v, u=u)
        d7 = e.get("delta_7d")
        if d7 is not None and d7 == d7:
            sub += tr("dev.d7", lang, d=f"{d7:+.{dec}f}")
        cls = "q-note" if e.get("age_days") == 0 else "stale"
        stale = f'<span class="{cls}">{escape(i18n.reading_freshness(e.get("age_days"), lang))}</span>'
        rows.append(f'<div class="q-dev"><div class="nm">{escape(name)}<small>{escape(sub)}</small>{stale}</div>'
                    f'{bar}<div class="v">{val}</div></div>')
    if any(abs(e["change_pct"]) > DEV_SCALE for e in ev if e.get("change_pct") is not None and e["change_pct"] == e["change_pct"]):
        rows.append(f'<div class="q-caption">{escape(tr("dev.cap_note", lang))}</div>')
    return "".join(rows)


def fault_list(ranking: list[tuple[str, float]], fmt, n: int = 4, lang: str = "ru", asset_type: str | None = None) -> str:
    """Model ranking as stored; a type that cannot occur on this equipment type is marked, not removed."""
    k = t()
    rows = []
    for i, (code, s) in enumerate(ranking[:n]):
        w = max(2.0, s * 100)
        na = asset_type is not None and not i18n.applicable(code, asset_type)
        name = escape(i18n.fault(code, lang)) + (f'<small class="q-na">{escape(tr("fault.na_tag", lang))}</small>' if na else "")
        rows.append(f'<div class="q-fault {"top" if i == 0 else ""}{" na" if na else ""}"><span>{name}</span>'
                    f'<div class="q-bar" aria-hidden="true"><i style="width:{w:.0f}%;background:{k["series1"] if i == 0 else k["norm"]}"></i></div>'
                    f'<span class="s">{fmt(s)}</span></div>')
    return "".join(rows)


def flow_html(ev: dict | None, risk: float, band: str, part_name: str | None, lang: str) -> str:
    """Reading -> deviation from norm -> risk score -> what to inspect, with the asset's real numbers.
    Descriptive: the caveat under it says a deviation does not prove the cause."""
    k = t()
    steps = []
    if ev:
        dec = DECIMALS.get(ev["unit"], 2)
        u = i18n.unit(ev["unit"], lang)
        steps.append(("sensors", tr("as.flow.reading", lang), reading_value(ev, ev["unit"], lang),
                      i18n.signal(ev["signal"], lang), ""))
        chg, ref = ev.get("change_pct"), ev.get("reference")
        if chg is not None and chg == chg:
            w = min(abs(chg), 200) / 200 * 100
            meter = (f'<div class="q-bar" aria-hidden="true" style="margin-top:.4rem"><i style="width:{max(w, 2):.0f}%;'
                     f'background:{k["ink"]}"></i></div>')
            steps.append(("difference", tr("as.flow.dev", lang), f"{chg:+.0f}%",
                          tr("as.flow.norm", lang, v=f"{ref:.{dec}f} {u}"), meter))
        else:
            steps.append(("difference", tr("as.flow.dev", lang), "—", tr("as.flow.no_norm", lang), ""))
    color = k[BANDS[band]["color"]]
    meter = (f'<div class="q-bar" aria-hidden="true" style="margin-top:.4rem"><i style="width:{max(risk * 100, 2):.0f}%;'
             f'background:{color}"></i></div>')
    steps.append(("speed", tr("as.flow.risk", lang), fmt_risk(risk), tag(band, lang), meter))
    target = i18n.signal(ev["signal"], lang) if ev else tr("no_ev", lang)
    steps.append(("fact_check", tr("as.flow.check", lang), escape(target),
                  tr("as.flow.part", lang, p=part_name) if part_name else "", ""))
    items = []
    for i, (icon, label, value, sub, extra) in enumerate(steps):
        cls = "v txt" if i == len(steps) - 1 else "v"
        sub_html = sub if sub.startswith("<span") else escape(sub)
        items.append(f'<li><span class="k"><span class="ic" aria-hidden="true">{icon}</span>{escape(label)}</span>'
                     f'<span class="{cls}">{value if i == len(steps) - 1 else escape(value)}</span>'
                     f'<span class="s">{sub_html}</span>{extra}</li>')
    return f'<ol class="q-flow">{"".join(items)}</ol>'


def pair_rows(rows: list[dict], a: str, b: str, lang: str) -> str:
    """Two assets' deviations from their OWN norms, per sensor (centred bars, capped at ±200%)."""
    k = t()
    out = []
    for r in rows:
        lines = []
        for who, color, key in ((a, k["series1"], "a"), (b, k["series2"], "b")):
            chg = r[key]
            if chg is None:
                bar, val = '<div class="bar"><span class="mid"></span></div>', "—"
            else:
                w = min(abs(chg), 200) / 200 * 50
                left = 50 if chg >= 0 else 50 - w
                bar = (f'<div class="bar" aria-hidden="true"><i style="left:{left:.1f}%;width:{max(w, .6):.1f}%;'
                       f'background:{color}"></i>{_cap_mark(chg)}<span class="mid"></span></div>')
                val = f"{chg:+.0f}%"
            lines.append(f'<div class="r"><span><span class="q-swatch" style="background:{color}"></span><b>{escape(who)}</b></span>'
                         f'{bar}<span class="val">{val}</span></div>')
        out.append(f'<div class="q-pair"><div class="nm">{escape(r["name"])}<small>{escape(r["sub"])}</small></div>'
                   f'<div class="rows">{"".join(lines)}</div></div>')
    if any(r[k] is not None and abs(r[k]) > DEV_SCALE for r in rows for k in ("a", "b")):
        out.append(f'<div class="q-caption">{escape(tr("dev.cap_note", lang))}</div>')
    return "".join(out)


def calendar_grid(counts: dict, month: tuple[int, int], selected, lang: str, link=None) -> tuple[str, list]:
    """Month grid; a cell shows ▲ inspect and ◆ monitor counts for that day. Days without data up to the
    selected date and every day after it are empty: the future is never shown.
    counts: {date: (high, medium)} only for days <= selected. Returns (html, list of shown dates)."""
    k = t()
    y, m = month
    vmax = max([h + md for h, md in counts.values()] or [1]) or 1
    seq = k["seq"]
    cells, shown = [], []
    cells += [f'<div class="wd" aria-hidden="true">{w}</div>' for w in i18n.WEEKDAYS[lang]]
    for d in _cal.Calendar(firstweekday=0).itermonthdates(y, m):
        if d.month != m:
            cells.append('<div class="c pad" aria-hidden="true"></div>')
            continue
        if d in counts:
            h, md = counts[d]
            lvl = 0 if h + md == 0 else 1 + min(2, int((h + md) / vmax * 2.999))
            label = tr("cal.cell", lang, d=f"{d:%d.%m.%Y}", h=h, m=md)
            inner = f'<span class="n">{d.day}</span><b>▲{h} ◆{md}</b>'
            sel = " sel" if d == selected else ""
            style = f'background:{seq[lvl]}'
            if link:
                cur = ' aria-current="date"' if sel else ""
                cells.append(f'<a class="c{sel}" href="{escape(link(d))}" target="_self" style="{style}" '
                             f'aria-label="{escape(label)}"{cur}>{inner}</a>')
            else:
                cells.append(f'<div class="c{sel}" style="{style}" aria-label="{escape(label)}">{inner}</div>')
            shown.append(d)
        else:
            why = tr("cal.after", lang) if d > selected else tr("cal.nodata", lang)
            cells.append(f'<div class="c off" title="{escape(why)}"><span class="n">{d.day}</span></div>')
    title = f"{i18n.MONTHS[lang][m - 1]} {y}"
    return (f'<div class="q-cal-month">{escape(title.capitalize())}</div><div class="q-cal" role="group" '
            f'aria-label="{escape(title)}">{"".join(cells)}</div>'), shown


def calendar_ramp(lang: str) -> str:
    seq = t()["seq"]
    return (f'<div class="q-ramp"><span>{escape(tr("cal.legend", lang))}</span>'
            + "".join(f'<i style="background:{c}"></i>' for c in seq)
            + f'<span>{escape(tr("cal.legend2", lang))}</span></div>')


def evidence_card(e: dict, lang: str) -> str:
    return f'<div class="q-plate">{deviation_rows([e], lang)}</div>'


def stats(items: list[tuple[str, str]]) -> None:
    st.html('<div class="q-stats">' + "".join(
        f'<div class="q-stat"><div class="v">{escape(v)}</div><div class="l">{escape(l)}</div></div>' for v, l in items)
        + "</div>")


ICON = {"": "info", "warn": "warning", "reveal": "visibility", "check": "fact_check"}


def callout_html(html: str, kind: str = "", icon: str | None = None) -> str:
    """Notion-style callout: icon (Material Symbols, bundled with Streamlit) + content."""
    ic = icon or ICON.get(kind, "info")
    role = ' role="note"' if kind in ("warn", "") else ""
    return f'<div class="q-callout {kind}"{role}><span class="ic" aria-hidden="true">{ic}</span><div>{html}</div></div>'


def callout(html: str, kind: str = "", icon: str | None = None) -> None:
    st.html(callout_html(html, kind, icon))


# ------------------------------------------------------------------------------------------ legal pages (UX-14)
def legal_page(ctx: Ctx, kind: str) -> None:
    """Privacy Policy / Terms: a visible DRAFT notice, the sections (verified facts only, qorga.legal) and the open
    questions the owner must settle. Plain text sections; identifiers in `code`."""
    import re
    from . import legal
    lang = ctx.lang
    li = {"ru": 0, "kk": 1, "en": 2}[lang]
    title = tr("nav.privacy" if kind == "privacy" else "nav.terms", lang)
    lead = legal.TITLES["privacy_lead" if kind == "privacy" else "terms_lead"][li]
    st.html(f'<div class="q-title">{escape(title)}</div><div class="q-lead">{escape(lead)}</div>')
    callout(escape(legal.TITLES["draft"][li]) + " " + escape(legal.TITLES["updated"][li].format(d=legal.OBSERVED)), "warn",
            icon="draft")
    fmt = lambda t: re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(t))
    body = "".join(f'<h2 class="q-doc-h">{escape(h)}</h2>' + "".join(f"<p>{fmt(p)}</p>" for p in ps)
                   for h, ps in (legal.PRIVACY if kind == "privacy" else legal.TERMS)[lang])
    review = "".join(f"<li>{escape(x)}</li>" for x in legal.OWNER_REVIEW[lang])
    st.html(f'<section class="q-doc q-legal">{body}<h2 class="q-doc-h">{escape(legal.TITLES["review"][li])}</h2>'
            f'<ul>{review}</ul></section>')


def footer(ctx: Ctx, method_page, legal_pages: list, link_params: dict) -> None:
    """UX-14 footer on every page: data source and date (+ what forecast / retrospective means), the prediction
    disclaimer, Methodology / Privacy / Terms links (in-app, view state kept), project information, draft notice."""
    lang = ctx.lang
    with st.container(key="q_footer"):
        st.html(f'<div class="q-foot-h" role="heading" aria-level="2">{escape(tr("foot.label", lang))}</div>'
                f'<p class="q-foot-src"><span class="dot {ctx.src}" aria-hidden="true"></span>'
                f'<b>{escape(tr("src.lead." + ctx.src, lang))}</b> {escape(tr("src.body." + ctx.src, lang))} '
                f'{escape(tr("foot.source", lang, s=tr("src." + ctx.src, lang), d=f"{ctx.day:%d.%m.%Y}"))}</p>'
                f'<p>{escape(tr("foot.disc", lang))}</p>')
        with st.container(horizontal=True, gap="small", key="q_footlinks"):
            for pg in [method_page, *legal_pages]:
                st.page_link(pg, label=pg.title, icon=pg.icon, query_params=link_params)
        st.html(f'<p class="q-foot-small">{escape(tr("foot.project", lang))} {escape(tr("foot.legal_draft", lang))}</p>')
