"""Charts. Colour roles follow ui/theme.css; single-series charts carry no legend (the title names them)."""

from __future__ import annotations

from html import escape

import plotly.graph_objects as go
import streamlit as st

from core.mastery import LEVELS, MasteryInfo
from core.syllabus import Syllabus
from ui.components import DOMAIN_COLOURS, html

ACCENT = "#9887ef"
TRACK = "#2A3157"
TEXT = "#E6E8F2"
TEXT_2 = "#A3A9C7"
SURFACE = "#141B3D"


def progress_ring(value: float | None, center: str, caption: str, hover: str, key: str) -> None:
    """Donut ring for one fraction (0..1). `value=None` draws an empty track."""
    v = 0.0 if value is None else max(0.0, min(1.0, value))
    fig = go.Figure(
        go.Pie(
            values=[v, 1 - v] if v > 0 else [0.0001, 0.9999],
            hole=0.78,
            sort=False,
            direction="clockwise",
            rotation=0,
            marker={"colors": [ACCENT, TRACK], "line": {"color": SURFACE, "width": 2}},
            textinfo="none",
            hovertext=[hover, hover],
            hoverinfo="text",
            showlegend=False,
        )
    )
    fig.add_annotation(text=f"<b>{escape(center)}</b>", x=0.5, y=0.55, showarrow=False, font={"size": 26, "color": TEXT})
    fig.add_annotation(text=escape(caption), x=0.5, y=0.38, showarrow=False, font={"size": 12, "color": TEXT_2})
    fig.update_layout(
        height=190,
        margin={"l": 6, "r": 6, "t": 6, "b": 6},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel={"bgcolor": SURFACE, "font": {"color": TEXT}},
    )
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False}, key=key)


_DOT_THEME = (
    'bgcolor="transparent"; pad="0.2"; nodesep="0.35"; ranksep="0.45"; '
    'node [shape=box, style="rounded,filled", fillcolor="#1B2350", color="#8B6CF6", '
    'fontcolor="#E6E8F2", fontname="Helvetica", fontsize=11, margin="0.18,0.08"]; '
    'edge [color="#A3A9C7", fontcolor="#A3A9C7", fontname="Helvetica", fontsize=10, arrowsize=0.7]; '
)


def themed_dot(source: str) -> str:
    """Add the app's theme to a DOT graph. Content sets structure only; attributes it sets still win."""
    brace = source.find("{")
    if brace == -1:
        return source
    return source[: brace + 1] + " " + _DOT_THEME + source[brace + 1:]


def diagram(source: str, caption: str) -> None:
    st.graphviz_chart(themed_dot(source), width="stretch")
    st.caption(caption)


def mastery_heatmap(syllabus: Syllabus, mastery: dict[str, MasteryInfo]) -> None:
    """30-cell grid (one per official task statement), rows by domain, ordinal blue ramp + text labels."""
    rows = []
    for domain in syllabus.domains:
        cells = []
        for ts in syllabus.statements_for(domain.id):
            info = mastery[ts.id]
            detail = info.level
            if info.attempts:
                detail += f" · {info.attempts} attempt{'s' if info.attempts != 1 else ''} · {round((info.accuracy or 0) * 100)}%"
            tooltip = f"{ts.id} {ts.title} — {detail}"
            cells.append(
                f'<div class="ca-cell m{info.level_index}" title="{escape(tooltip)}" '
                f'aria-label="{escape(tooltip)}">{escape(ts.id)}</div>'
            )
        colour = DOMAIN_COLOURS[domain.id]
        rows.append(
            f'<div class="ca-heat-domain"><i class="ca-dot" style="background:{colour}"></i>'
            f"{escape(domain.id)} {escape(domain.name)} <small>{domain.weight}%</small></div>"
            f'<div class="ca-heat-row">{"".join(cells)}</div>'
        )
    legend = "".join(
        f'<span><i class="ca-cell m{i}" style="width:14px;height:14px;display:inline-block"></i>{escape(level)}</span>'
        for i, level in enumerate(LEVELS)
    )
    html(f'<div class="ca-heat">{"".join(rows)}</div><div class="ca-legend">{legend}</div>')
