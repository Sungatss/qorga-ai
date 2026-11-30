"""Методика — one reading page for the technical depth that other pages keep in expanders: how to read the
scores and levels (observed validation rates from reliability.json), the two data sources, how the norm is
computed, the model and its explanation limits, and the interface's honesty rules. Text only; every number
comes from the loaded view (manifest, reliability report) or, for model performance, from
qorga/validation_summary.json (copied from experiments/ by src/export_validation_summary.py; validation, not hidden test)."""
import json
from pathlib import Path

import streamlit as st

from pm.texts import fmt_rate
from qorga import i18n, ui
from qorga.i18n import tr

ctx = st.session_state.ctx
lang = ctx.lang
rel = ctx.rel or {}
ui.source_banner(ctx)
st.html(f'<div class="q-title">{tr("me.title", lang)}</div><div class="q-lead">{tr("me.lead", lang)}</div>')


def section(title: str, body: str) -> None:
    st.html(f'<section class="q-doc"><h2 class="q-doc-h">{title}</h2>{body}</section>')


bands = "".join(f'<li><b>{ui.ICONS[b]} {i18n.band_label(b, lang)}</b>, {i18n.band_range(b, lang)}'
                + (f': {ui.band_note(ctx, b)}' if ui.band_note(ctx, b) else "") + "</li>" for b in ("high", "medium", "low"))
below = (tr("ov.how_below", lang, rate=fmt_rate(rel["share_of_failures_below_medium"]))
         if rel.get("share_of_failures_below_medium") is not None else "")
section(tr("ov.how_title", lang),
        f'<ul>{bands}</ul><p>{tr("ov.how_body", lang)}{below} {tr("low.noguarantee", lang)}</p>')
section(tr("me.sources_title", lang),
        "".join(f'<p><b>{tr("src.lead." + s, lang)}</b> {tr("src.body." + s, lang)}</p>' for s in ("test", "backtest")))


@st.cache_data(show_spinner=False)
def _validation() -> dict:
    return json.loads((Path(__file__).resolve().parents[1] / "qorga" / "validation_summary.json").read_text())


def performance() -> None:
    """Compact, clearly labelled validation results (model vs organizer baseline on the same rows)."""
    v = _validation()
    pr, po, ins = v["primary"], v["pooled"], v["inspections"]
    w = " / ".join(pr["windows"])
    two = lambda xs, f: " / ".join(f(x) for x in xs)  # noqa: E731
    dec = lambda x: f"{x:.3f}"  # noqa: E731
    pct = lambda x: f"{x * 100:.1f}%"  # noqa: E731
    em, eb = po["episodes"]["model"], po["episodes"]["baseline"]
    um, ub = po["unseen_episodes"]["model"], po["unseen_episodes"]["baseline"]
    rows = [
        (tr("me.perf_ap", lang, w=w), two(pr["ap"]["model"], dec), two(pr["ap"]["baseline"], dec)),
        (tr("me.perf_ap_pool", lang, n=f'{po["n"]:,}'.replace(",", " ")), dec(po["ap"]["model"]), dec(po["ap"]["baseline"])),
        (tr("me.perf_f1", lang, w=w), two(pr["macro_f1"]["model"], dec), two(pr["macro_f1"]["baseline"], dec)),
        (tr("me.perf_hi", lang), pct(po["high_band"]["observed_rate"]), "—"),
        (tr("me.perf_false", lang, w=ins["window"]), f'{ins["model"]["false_inspections_per_day"]:.2f}',
         f'{ins["baseline"]["false_inspections_per_day"]:.2f}'),
        (tr("me.perf_det", lang, n=em["n_episodes"]), pct(em["detection_rate"]), pct(eb["detection_rate"])),
        (tr("me.perf_lead3", lang), pct(em["share_complete_detected_3plus_days_early"]), pct(eb["share_complete_detected_3plus_days_early"])),
        (tr("me.perf_leadmed", lang), f'{em["median_lead_days_complete"]:g}', f'{eb["median_lead_days_complete"]:g}'),
        (tr("me.perf_new_ap", lang, w=w), two(pr["unseen_ap"]["model"], dec), two(pr["unseen_ap"]["baseline"], dec)),
        (tr("me.perf_new_det", lang, n=um["n_episodes"]), pct(um["detection_rate"]), pct(ub["detection_rate"])),
    ]
    body = (f'<p>{tr("me.perf_lead", lang)}</p><table class="q-perf"><thead><tr><th scope="col">{tr("me.perf_metric", lang)}</th>'
            f'<th scope="col">{tr("me.perf_model", lang)}</th><th scope="col">{tr("me.perf_base", lang)}</th></tr></thead><tbody>'
            + "".join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{c}</td></tr>' for a, b, c in rows) + "</tbody></table>")
    section(tr("me.perf_title", lang), body)
    with st.expander(tr("me.more", lang), icon=":material/unfold_more:"):
        st.html(f'<section class="q-doc"><p>{tr("me.perf_defs", lang)}</p>'
                f'<p class="q-note">{pr["source"]}; {po["source"]}: {", ".join(po["windows"])}; {ins["source"]}.</p></section>')


def summarized(title: str, summary: str, details: str) -> None:
    """Long technical text: heading + one-sentence summary always visible, the full text behind an expander."""
    section(title, f"<p>{summary}</p>")
    with st.expander(tr("me.more", lang), icon=":material/unfold_more:"):
        st.html(f'<section class="q-doc">{details}</section>')


performance()
norm = tr("as.norm_body", lang)
summarized(tr("as.norm_title", lang), norm.split(". ")[0].rstrip(".") + ".", f"<p>{norm}</p>")
summarized(tr("as.tech_title", lang), tr("ov.how_model", lang, m=ctx.data["manifest"]["model"]).strip(),
           f'<p>{tr("as.tech_ens", lang)}</p><p>{tr("as.fault_note", lang)}</p><p>{tr("as.flow.caveat", lang)}</p>')
section(tr("me.rules_title", lang),
        "<ul>" + "".join(f"<li>{tr(k, lang)}</li>" for k in
                         ("me.rule_past", "me.rule_reveal", "me.rule_fault", "me.rule_text", "me.rule_3d")) + "</ul>")
