"""Plotly figures built from the shared tokens. Risk bands use status colours AND marker shapes;
two-series charts carry direct labels (slot-2 orange is below 3:1 on the light surface)."""
import calendar as _cal

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from pm.texts import ASSET_TYPES, FAULT_NAMES, SIGNALS, fmt_risk

from .theme import BANDS, PLOTLY_SYMBOL, plotly_layout, t

MONTHS = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь",
          "ноябрь", "декабрь"]
WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def fleet_map(day: pd.DataFrame, cols: int = 8) -> go.Figure:
    """Every monitored asset as one mark, grouped by workshop; band = colour + shape."""
    k = t()
    d = day.sort_values(["workshop", "asset_type", "asset_id"]).reset_index(drop=True)
    shops = sorted(d.workshop.unique())
    xs, ys = [], []
    for _, g in d.groupby("workshop", sort=True):
        bx = shops.index(g.workshop.iloc[0]) * (cols + 1.6)
        for i in range(len(g)):
            xs.append(bx + i % cols)
            ys.append(-(i // cols))
    d["x"], d["y"] = xs, ys
    fig = go.Figure()
    for band in ("low", "medium", "high"):
        s = d[d.status == band]
        if s.empty:
            continue
        color = k[BANDS[band]["color"]]
        fig.add_scatter(
            x=s.x, y=s.y, mode="markers", name=BANDS[band]["label"],
            marker=dict(symbol=PLOTLY_SYMBOL[band], size=15 if band != "low" else 11, color=color,
                        line=dict(width=1.5 if band == "low" else 1, color=color if band == "low" else k["surface"])),
            customdata=np.stack([s.asset_id, [ASSET_TYPES[a]["ru"] for a in s.asset_type],
                                 [fmt_risk(r) for r in s.risk_7d], [FAULT_NAMES[f]["ru"] for f in s.fault_type],
                                 [BANDS[band]["label"] for _ in range(len(s))]], axis=-1),
            hovertemplate="<b>%{customdata[0]}</b>, %{customdata[1]}<br>%{customdata[4]}, риск %{customdata[2]}"
                          "<br>если отказ: %{customdata[3]}<extra></extra>")
    for i, w in enumerate(shops):
        fig.add_annotation(x=i * (cols + 1.6) + (cols - 1) / 2, y=0.55, text=w.replace("Workshop_", "Цех "),
                           showarrow=False, font=dict(size=12, color=k["ink2"]), yanchor="bottom")
    rows = int(d.groupby("workshop").size().max() // cols + 1)
    fig.update_layout(**plotly_layout(
        height=40 + rows * 30, margin=dict(l=4, r=4, t=4, b=4), dragmode=False, clickmode="event+select",
        xaxis=dict(visible=False, fixedrange=True), yaxis=dict(visible=False, fixedrange=True, range=[-rows + 0.4, 1.2])))
    return fig


def attention_trend(upto: pd.DataFrame, days: int = 14) -> go.Figure:
    """Daily count of assets in the two attention bands, last `days` days up to the selected date."""
    k = t()
    c = upto.groupby(["date", "status"]).size().unstack(fill_value=0)
    c = c.reindex(columns=["high", "medium"], fill_value=0).tail(days)
    fig = go.Figure()
    for band in ("high", "medium"):
        fig.add_bar(x=c.index, y=c[band], name=f'{BANDS[band]["icon"]} {BANDS[band]["short"]}',
                    marker=dict(color=k[BANDS[band]["color"]], line=dict(width=0)),
                    hovertemplate="%{x|%d.%m}: %{y}<extra>" + BANDS[band]["label"] + "</extra>")
    fig.update_layout(**plotly_layout(
        height=230, barmode="stack", bargap=0.35, showlegend=True,
        margin=dict(l=8, r=8, t=34, b=8), legend=dict(orientation="h", y=1.14, x=0, traceorder="normal",
                                                       font=dict(color=k["ink2"])),
        xaxis=dict(tickformat="%d.%m", showgrid=False), yaxis=dict(rangemode="tozero")))
    return fig


def risk_trend(rows: pd.DataFrame, height: int = 250, label: str | None = None, extra: pd.DataFrame | None = None,
               extra_label: str | None = None) -> go.Figure:
    """Risk over time with the two band thresholds as labelled reference lines."""
    k = t()
    fig = go.Figure()
    for thr, band in ((50, "high"), (20, "medium")):
        fig.add_hline(y=thr, line=dict(color=k[BANDS[band]["color"]], width=1, dash="dot"),
                      annotation_text=f"{thr}%", annotation_position="right",
                      annotation_font=dict(size=10, color=k[BANDS[band]["text"]]))
    series = [(rows, label, k["series1"])] + ([(extra, extra_label, k["series2"])] if extra is not None else [])
    for r, name, color in series:
        fig.add_scatter(x=r.date, y=r.risk_7d * 100, mode="lines", line=dict(color=color, width=2),
                        name=name or "риск", hovertemplate="%{x|%d.%m.%Y}: %{y:.1f}%<extra>" + (name or "") + "</extra>")
        last = r.iloc[-1]
        fig.add_scatter(x=[last.date], y=[last.risk_7d * 100], mode="markers",
                        marker=dict(size=9, color=color, line=dict(width=2, color=k["surface"])), hoverinfo="skip")
        if name:
            fig.add_annotation(x=last.date, y=last.risk_7d * 100, text=f"<b>{name}</b>", showarrow=False,
                               xanchor="left", xshift=8, font=dict(size=11, color=k["ink"]))
    fig.update_layout(**plotly_layout(height=height, margin=dict(l=8, r=56 if extra is not None else 36, t=10, b=8),
                                      yaxis=dict(range=[0, 100], ticksuffix="%", dtick=25),
                                      xaxis=dict(tickformat="%d.%m", showgrid=False)))
    return fig


def sensor_chart(h: pd.DataFrame, sig: pd.DataFrame, signal: str, height: int = 210) -> go.Figure:
    """Reading vs the asset's causal norm (dashed). Deviation band shaded between them."""
    k = t()
    raw, unit, ru, _kk = SIGNALS[signal]
    ref = sig[f"{signal}__reference"].to_numpy()
    fig = go.Figure()
    fig.add_scatter(x=h.date, y=ref, mode="lines", line=dict(color=k["norm"], width=1.5, dash="dash"),
                    name="норма", hovertemplate="норма %{y:.2f}<extra></extra>")
    fig.add_scatter(x=h.date, y=h[raw], mode="lines", line=dict(color=k["series1"], width=2), name="показание",
                    fill="tonexty", fillcolor=f"rgba({_rgb(k['series1'])},0.10)",
                    hovertemplate="%{x|%d.%m}: %{y:.2f} " + unit + "<extra></extra>", connectgaps=False)
    last = h.dropna(subset=[raw]).tail(1)
    if len(last):
        fig.add_annotation(x=last.date.iloc[0], y=float(last[raw].iloc[0]), text="показание", showarrow=False,
                           xanchor="right", yanchor="bottom", yshift=6, font=dict(size=10, color=k["series1"]))
    okref = ~np.isnan(ref)
    if okref.any():
        fig.add_annotation(x=h.date.iloc[int(np.argmax(okref))], y=float(ref[okref][0]), text="норма",
                           showarrow=False, xanchor="left", yanchor="top", yshift=-4, font=dict(size=10, color=k["ink3"]))
    fig.update_layout(**plotly_layout(height=height, margin=dict(l=8, r=8, t=30, b=8),
                                      title=dict(text=f"{ru}, {unit}", x=0, font=dict(size=13, color=k["ink"])),
                                      xaxis=dict(tickformat="%d.%m", showgrid=False)))
    return fig


def calendar_heatmap(upto: pd.DataFrame, all_dates: list, month: tuple[int, int]) -> tuple[go.Figure, list]:
    """Month grid; cell = number of assets in attention bands that day. Days after the selected date are empty."""
    k = t()
    y, m = month
    counts = upto.assign(att=upto.status.isin(["high", "medium"]), hi=upto.status == "high",
                         d=upto.date.dt.date).groupby("d").agg(att=("att", "sum"), hi=("hi", "sum"))
    weeks = _cal.Calendar(firstweekday=0).monthdatescalendar(y, m)
    z, text, hover, cells = [], [], [], []
    vmax = max(1, int(counts.att.max()) if len(counts) else 1)
    for w in weeks:
        zr, tr, hr, cr = [], [], [], []
        for d in w:
            if d.month != m:
                zr.append(None); tr.append(""); hr.append(""); cr.append(None)
                continue
            if d in counts.index:
                a, hi = int(counts.att[d]), int(counts.hi[d])
                zr.append(a)
                tr.append(f"<b>{d.day}</b><br>▲{hi} ◆{a - hi}")
                hr.append(f"{d:%d.%m.%Y}: ▲ осмотреть {hi}, ◆ наблюдать {a - hi}")
                cr.append(d.isoformat())
            else:
                zr.append(None)
                tr.append(f"<span style='color:{k['ink3']}'>{d.day}</span>")
                hr.append(f"{d:%d.%m.%Y}: " + ("после выбранной даты" if d in all_dates or d > max(all_dates) else "нет данных"))
                cr.append(None)
        z.append(zr); text.append(tr); hover.append(hr); cells.append(cr)
    seq = k["seq"][:4]  # only steps where the cell label (ink) stays readable
    scale = [[i / (len(seq) - 1), c] for i, c in enumerate(seq)]
    fig = go.Figure(go.Heatmap(
        z=z, x=WEEKDAYS, y=[f"н{i + 1}" for i in range(len(weeks))], text=text, texttemplate="%{text}",
        textfont=dict(size=12, color=k["ink"]), customdata=cells, hovertext=hover,
        hovertemplate="%{hovertext}<extra></extra>", colorscale=scale, zmin=0, zmax=vmax, xgap=4, ygap=4,
        showscale=False))
    fig.update_layout(**plotly_layout(
        height=96 + 62 * len(weeks), margin=dict(l=4, r=4, t=64, b=4),
        title=dict(text=f"{MONTHS[m].capitalize()} {y}", x=0, y=0.99, yanchor="top", font=dict(size=14, color=k["ink"])),
        xaxis=dict(side="top", showgrid=False, fixedrange=True, showline=False, ticks=""),
        yaxis=dict(autorange="reversed", showgrid=False, fixedrange=True, showticklabels=False, showline=False,
                   ticks="")))
    return fig, cells


def _rgb(hexcolor: str) -> str:
    h = hexcolor.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))
