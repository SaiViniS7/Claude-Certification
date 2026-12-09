"""Question rendering and feedback. Reused by the lesson knowledge check now and the quiz engine later."""

from __future__ import annotations

from html import escape

import streamlit as st

from core.schemas import SINGLE_ANSWER_TYPES, Question
from ui.components import ORIGINAL_QUESTION_NOTICE, badge, html

DIFFICULTY_LABEL = {
    "beginner": "Beginner",
    "intermediate": "Intermediate",
    "advanced": "Advanced",
    "certification": "Certification level",
}


def question_header(q: Question, number: int | None = None) -> None:
    chips = badge(DIFFICULTY_LABEL[q.difficulty], "practice")
    if q.scenario:
        chips += badge(f"Scenario {q.scenario}", "official")
    for ts in q.task_statements:
        chips += badge(f"Task {ts}", "official")
    if q.domain == "SUPP":
        chips += badge("Not on the exam", "supp")
    prefix = f"Question {number}" if number is not None else "Question"
    html(f'<div class="ca-stat-label">{escape(prefix)}</div>{chips}')
    st.caption(ORIGINAL_QUESTION_NOTICE)


def answer_input(q: Question, key: str, disabled: bool = False) -> list[str]:
    """Draw the answer widgets and return the current selection (option keys)."""
    st.markdown(q.stem)
    if q.code:
        st.code(q.code, language=q.code_language)
    labels = {o.key: f"**{o.key}.** {o.text}" for o in q.options}
    if q.type in SINGLE_ANSWER_TYPES:
        choice = st.radio(
            "Your answer",
            options=[o.key for o in q.options],
            format_func=lambda k: labels[k].replace("**", ""),
            index=None,
            key=f"{key}_radio",
            disabled=disabled,
            label_visibility="collapsed",
        )
        return [choice] if choice else []
    if q.type == "multi_select":
        st.caption(f"Select {q.select_count}.")
        picked = []
        for o in q.options:
            if st.checkbox(f"{o.key}. {o.text}", key=f"{key}_cb_{o.key}", disabled=disabled):
                picked.append(o.key)
        return picked
    st.info("This question type arrives with the quiz engine.")
    return []


def hint_toggle(q: Question, key: str) -> bool:
    """A 'Show hint' button. Returns True once the hint has been shown (it counts as hint used)."""
    shown_key = f"{key}_hint"
    if st.session_state.get(shown_key):
        st.info(f"💡 {q.hint}")
        return True
    if st.button("Show hint", key=f"{key}_hint_btn", icon=":material/lightbulb:", type="tertiary"):
        st.session_state[shown_key] = True
        st.rerun()
    return False


def feedback(q: Question, answer: list[str], score: float) -> None:
    """Explain every option: why the right ones are right and exactly why each wrong one is wrong."""
    if score >= 1.0:
        st.success("Correct.", icon=":material/check_circle:")
    elif score > 0:
        st.warning(f"Partly correct: {score * 100:.0f}% credit (correct picks minus wrong picks).", icon=":material/rule:")
    else:
        st.error("Not quite. Read why below.", icon=":material/cancel:")
    st.markdown(q.explanation)
    rows = []
    for o in q.options:
        is_correct = o.key in q.correct
        chosen = o.key in answer
        if is_correct and chosen:
            mark, label = "✅", "Your choice · correct"
        elif is_correct:
            mark, label = "✅", "Correct answer"
        elif chosen:
            mark, label = "❌", "Your choice · wrong"
        else:
            mark, label = "▫️", "Not chosen"
        rows.append(
            f'<div class="ca-opt {"ok" if is_correct else ("bad" if chosen else "")}">'
            f"<div><b>{mark} {escape(o.key)}. {escape(o.text)}</b> "
            f'<span class="ca-muted">· {escape(label)}</span></div>'
            f'<div class="ca-muted">{escape(q.option_explanations.get(o.key, ""))}</div></div>'
        )
    html("".join(rows))
    if q.current_docs_note:
        st.info(f"**Current docs note:** {q.current_docs_note}", icon=":material/update:")
