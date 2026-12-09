"""Reusable presentation pieces. All user-supplied text is HTML-escaped before it is placed in markup."""

from __future__ import annotations

from html import escape

import streamlit as st

from core import paths

DOMAIN_COLOURS = {
    "D1": "var(--ca-d1)",
    "D2": "var(--ca-d2)",
    "D3": "var(--ca-d3)",
    "D4": "var(--ca-d4)",
    "D5": "var(--ca-d5)",
}

ORIGINAL_QUESTION_NOTICE = "Original practice question – not an official Anthropic exam question."


@st.cache_data
def _css() -> str:
    return (paths.UI_DIR / "theme.css").read_text(encoding="utf-8")


def inject_css() -> None:
    st.markdown(f"<style>{_css()}</style>", unsafe_allow_html=True)


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "", eyebrow: str = "") -> None:
    html(
        '<div class="ca-header">'
        + (f'<div class="ca-eyebrow">{escape(eyebrow)}</div>' if eyebrow else "")
        + f'<div class="ca-title">{escape(title)}</div>'
        + (f'<div class="ca-subtitle">{escape(subtitle)}</div>' if subtitle else "")
        + "</div>"
    )


def stat_tile(label: str, value: str, sub: str = "", bar: float | None = None) -> None:
    bar_html = ""
    if bar is not None:
        pct = max(0.0, min(1.0, bar)) * 100
        bar_html = f'<div class="ca-bar" role="progressbar" aria-valuenow="{pct:.0f}"><span style="width:{pct:.1f}%"></span></div>'
    html(
        f'<div class="ca-stat-label">{escape(label)}</div>'
        f'<div class="ca-stat-value">{escape(value)}</div>'
        f"{bar_html}"
        + (f'<div class="ca-stat-sub">{escape(sub)}</div>' if sub else "")
    )


def badge(text: str, kind: str = "") -> str:
    return f'<span class="ca-badge {escape(kind)}">{escape(text)}</span>'


def domain_chip(domain_id: str, name: str | None = None) -> str:
    colour = DOMAIN_COLOURS.get(domain_id)
    dot = f'<i class="ca-dot" style="background:{colour}"></i>' if colour else ""
    label = f"{domain_id} · {name}" if name else domain_id
    return f'<span class="ca-badge">{dot}{escape(label)}</span>'


def supp_badge() -> str:
    return badge("Supplementary – not on the exam", "supp")


def data_table(rows: list[dict], numeric: tuple[str, ...] = ()) -> None:
    """Themed HTML table.

    Used instead of st.dataframe, which loads pyarrow's native DLLs. Those fail to load on Windows when
    the project sits in a folder path near the 260-character limit.
    """
    if not rows:
        st.caption("No data yet.")
        return
    columns = list(rows[0].keys())
    head = "".join(f'<th class="{"num" if c in numeric else ""}">{escape(str(c))}</th>' for c in columns)
    body = "".join(
        "<tr>" + "".join(f'<td class="{"num" if c in numeric else ""}">{escape(str(r.get(c, "")))}</td>' for c in columns) + "</tr>"
        for r in rows
    )
    html(f'<div class="ca-table-wrap"><table class="ca-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def note(text: str, muted: bool = False) -> None:
    html(f'<div class="ca-note{" muted" if muted else ""}">{escape(text)}</div>')
