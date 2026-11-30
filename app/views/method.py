"""Методика — one reading page for the technical depth that other pages keep in expanders: how to read the
scores and levels (observed validation rates from reliability.json), the two data sources, how the norm is
computed, the model and its explanation limits, and the interface's honesty rules. Text only; every number
comes from the loaded view (manifest, reliability report)."""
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
section(tr("as.norm_title", lang), f'<p>{tr("as.norm_body", lang)}</p>')
section(tr("as.tech_title", lang),
        f'<p>{tr("ov.how_model", lang, m=ctx.data["manifest"]["model"]).strip()}</p>'
        f'<p>{tr("as.tech_ens", lang)}</p><p>{tr("as.fault_note", lang)}</p><p>{tr("as.flow.caveat", lang)}</p>')
section(tr("me.rules_title", lang),
        "<ul>" + "".join(f"<li>{tr(k, lang)}</li>" for k in
                         ("me.rule_past", "me.rule_reveal", "me.rule_fault", "me.rule_text", "me.rule_3d")) + "</ul>")
