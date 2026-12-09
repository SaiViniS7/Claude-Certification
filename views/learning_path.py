"""Learning Path: lessons in teach-before-test order, the lesson viewer and its knowledge check.

List view by default; `?lesson=<id>` opens a lesson.
"""

from __future__ import annotations

import time
import uuid
from html import escape

import streamlit as st

from core import config, db, learning, progress, scoring, xp
from core.content import load_bank
from core.schemas import Lesson
from core.syllabus import load_syllabus
from ui import charts, question
from ui.components import badge, domain_chip, html, note, page_header, supp_badge

DOMAIN_STUDY_ORDER = ["D4", "D2", "D1", "D5", "D3"]

settings = config.load_settings()
syllabus = load_syllabus()
bank = load_bank()
learn_cfg = settings["learning"]
gating = bool(learn_cfg["gating"])
pass_pct = float(learn_cfg["check_pass_pct"])

official = bank.official_lessons()
official_order = [l.id for l in official]

with db.get_conn() as conn:
    states = progress.lesson_states(conn)
completed = {lid for lid, s in states.items() if s["status"] == "completed"}
unlocked = learning.unlocked_lessons(official_order, completed, gating)


def _open(lesson_id: str | None) -> None:
    if lesson_id:
        st.query_params["lesson"] = lesson_id
    else:
        st.query_params.pop("lesson", None)


def _status(lesson: Lesson) -> tuple[str, str]:
    if lesson.id in completed:
        return "✅", "Completed"
    if lesson.is_supplementary or lesson.id in unlocked:
        return ("▶️", "In progress") if lesson.id in states else ("⭕", "Not started")
    return "🔒", "Locked: pass the previous lesson's knowledge check"


# ============================================================================ list view


def render_list() -> None:
    page_header(
        "Learning Path",
        "One lesson per official exam objective, in a beginner-friendly order. Each lesson teaches first, "
        "then checks your understanding before the next one opens.",
        "Learn",
    )
    done = len([l for l in official if l.id in completed])
    nxt = learning.next_lesson(official_order, completed)
    c1, c2 = st.columns([3, 1])
    with c1:
        st.progress(done / len(official) if official else 0, text=f"{done} of {len(official)} official lessons completed")
    with c2:
        if nxt:
            st.button(
                "Continue" if done else "Start learning",
                type="primary",
                icon=":material/play_arrow:",
                on_click=_open,
                args=(nxt,),
                width="stretch",
            )
    if not gating:
        note("All lessons are unlocked (you turned off teach-before-test in Settings).", muted=True)

    supp = bank.supplementary_lessons()
    if supp:
        with st.container(border=True):
            html(
                '<div class="ca-section-supp"><div class="ca-stat-label">Foundations · optional</div>'
                + supp_badge()
                + "</div>"
            )
            st.caption("Background that helps beginners. It is not tested, and it never counts toward readiness.")
            for lesson in supp:
                _lesson_row(lesson)

    for domain_id in DOMAIN_STUDY_ORDER:
        lessons = [l for l in official if l.domain == domain_id]
        if not lessons:
            continue
        domain = syllabus.domain(domain_id)
        with st.container(border=True):
            n_done = len([l for l in lessons if l.id in completed])
            html(
                domain_chip(domain.id, domain.name)
                + badge(f"{domain.weight}% of the exam", "official")
                + badge(f"{n_done}/{len(lessons)} done", "practice")
            )
            for lesson in lessons:
                _lesson_row(lesson)


def _lesson_row(lesson: Lesson) -> None:
    icon, status = _status(lesson)
    locked = icon == "🔒"
    meta = [f"{lesson.est_minutes} min", lesson.level]
    if lesson.primary_task_statement:
        meta.insert(0, f"Task {lesson.primary_task_statement}")
    if lesson.lab:
        meta.append("🧪 lab")
    best = states.get(lesson.id, {}).get("check_score")
    if best is not None:
        meta.append(f"best check {best * 100:.0f}%")
    left, right = st.columns([6, 1], vertical_alignment="center")
    with left:
        html(
            f'<div class="ca-lesson"><div class="ca-lesson-status" title="{escape(status)}">{icon}</div>'
            f'<div><div class="ca-lesson-title{" locked" if locked else ""}">{escape(lesson.id)} · {escape(lesson.title)}</div>'
            f'<div class="ca-lesson-meta">{escape(" · ".join(meta))}</div></div></div>'
        )
    with right:
        label = "Review" if lesson.id in completed else ("Locked" if locked else "Open")
        st.button(label, key=f"open_{lesson.id}", disabled=locked, on_click=_open, args=(lesson.id,), width="stretch")


# ============================================================================ lesson view


def render_lesson(lesson: Lesson) -> None:
    st.button("Back to Learning Path", icon=":material/arrow_back:", type="tertiary", on_click=_open, args=(None,))
    if not lesson.is_supplementary and lesson.id not in unlocked:
        page_header(lesson.title, eyebrow=lesson.id)
        note("This lesson opens after you pass the previous lesson's knowledge check. You can switch this off in Settings.")
        return

    with db.get_conn() as conn:
        progress.open_lesson(conn, lesson.id)

    if lesson.is_supplementary:
        eyebrow = f"{lesson.id} · Foundations"
    else:
        ts = syllabus.task_statement(lesson.primary_task_statement)
        eyebrow = f"{lesson.id} · Task statement {ts.id}"
    page_header(lesson.title, eyebrow=eyebrow)
    chips = supp_badge() if lesson.is_supplementary else domain_chip(lesson.domain, syllabus.domain(lesson.domain).name)
    chips += badge(lesson.level.capitalize(), "practice") + badge(f"{lesson.est_minutes} min", "practice")
    if not lesson.is_supplementary:
        ts = syllabus.task_statement(lesson.primary_task_statement)
        chips += badge(f"Official objective {ts.id}: {ts.title}", "official verified")
    if lesson.lab:
        chips += badge("Hands-on lab", "official")
    if lesson.id in completed:
        chips += badge("Completed", "official verified")
    html(chips)

    tab_names = ["Learn", "In practice", "Mistakes & exam tips"] + (["Lab"] if lesson.lab else []) + ["Knowledge check"]
    tabs = dict(zip(tab_names, st.tabs(tab_names)))

    with tabs["Learn"]:
        st.markdown("**By the end you'll be able to:**\n" + "\n".join(f"- {o}" for o in lesson.objectives))
        st.markdown("#### In simple words")
        st.markdown(lesson.simple_explanation)
        with st.container(border=True):
            html('<div class="ca-stat-label">Key concepts</div>')
            for term in lesson.key_concepts:
                st.markdown(f"**{term.term}**: {term.definition}")
        st.markdown("#### Why it matters")
        st.markdown(lesson.why_it_matters)
        st.markdown("#### How Claude uses it")
        st.markdown(lesson.how_claude_uses_it)
        st.markdown("#### Picture it")
        charts.diagram(lesson.diagram.source, lesson.diagram.caption)

    with tabs["In practice"]:
        sc = lesson.business_scenario
        with st.container(border=True):
            html(f'<div class="ca-stat-label">Business scenario · {escape(sc.industry.replace("_", " ").title())}</div>')
            st.markdown(f"**{sc.title}**")
            st.markdown(sc.text)
        st.markdown("#### How to implement it")
        st.markdown(lesson.implementation)
        if lesson.code:
            st.markdown(f"#### Example code\n{lesson.code.caption}")
            st.code(lesson.code.source, language=lesson.code.language)
            if not lesson.code.runnable:
                st.caption("Illustrative example: it shows the pattern and hasn't been run against a live API.")
        if lesson.current_docs_note:
            st.info(f"**Current docs note:** {lesson.current_docs_note}", icon=":material/update:")

    with tabs["Mistakes & exam tips"]:
        st.markdown("#### Common mistakes")
        for m in lesson.common_mistakes:
            with st.container(border=True):
                st.markdown(f"❌ **{m.mistake}**\n\n✅ {m.fix}")
        st.markdown("#### Exam tips")
        st.markdown("\n".join(f"- {t}" for t in lesson.exam_tips))
        st.markdown("#### Interview practice")
        for iq in lesson.interview_questions:
            with st.expander(iq.q):
                st.markdown(iq.a)

    if lesson.lab:
        with tabs["Lab"]:
            lab = lesson.lab
            ex = next((e for e in syllabus.exercises if e["id"] == lab.exercise), None) if lab.exercise else None
            st.markdown(f"#### 🧪 {lab.title}")
            if ex:
                html(badge(f"Builds toward official exercise {ex['id']}: {ex['title']}", "official"))
            st.markdown(f"**Goal:** {lab.goal}")
            st.markdown("**Steps**\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(lab.steps, 1)))
            if lab.starter_code:
                st.markdown(f"**Starter code:** {lab.starter_code.caption}")
                st.code(lab.starter_code.source, language=lab.starter_code.language)
            st.markdown("**Check your work**")
            for i, item in enumerate(lab.self_check):
                st.checkbox(item, key=f"lab_{lesson.id}_{i}")
            with st.expander("Expected result"):
                st.markdown(lab.expected_result)

    with tabs["Knowledge check"]:
        render_check(lesson)


# ============================================================================ knowledge check


def render_check(lesson: Lesson) -> None:
    questions = bank.check_questions(lesson)
    result_key = f"kc_result_{lesson.id}"
    round_key = f"kc_round_{lesson.id}"
    rnd = st.session_state.get(round_key, 0)
    result = st.session_state.get(result_key)

    if st.session_state.get(f"reteach_{lesson.id}"):
        render_reteach(lesson)

    if lesson.is_supplementary:
        st.caption("A quick self-check. Supplementary topics are not on the exam and don't count toward readiness.")
    else:
        st.caption(f"Answer all {len(questions)} questions. Score {pass_pct:.0f}% or more to complete the lesson and open the next one.")

    answers: dict[str, list[str]] = {}
    hints: dict[str, bool] = {}
    for i, q in enumerate(questions, 1):
        with st.container(border=True):
            key = f"kc_{lesson.id}_{rnd}_{q.id}"
            question.question_header(q, i)
            answers[q.id] = question.answer_input(q, key, disabled=result is not None)
            if result is None:
                hints[q.id] = question.hint_toggle(q, key)
            else:
                question.feedback(q, result["answers"][q.id], result["scores"][q.id])

    if result is None:
        st.session_state.setdefault(f"kc_started_{lesson.id}", time.time())
        if st.button("Submit answers", type="primary", key=f"kc_submit_{lesson.id}_{rnd}"):
            unanswered = [i for i, q in enumerate(questions, 1) if not answers[q.id]]
            if unanswered:
                st.warning(f"Please answer question {', '.join(map(str, unanswered))} first.")
            else:
                _submit(lesson, questions, answers, hints)
                st.rerun()
        return

    avg = sum(result["scores"].values()) / len(result["scores"])
    if result["passed"]:
        msg = f"You scored {avg * 100:.0f}%."
        if result["newly_completed"]:
            msg += f" Lesson complete: +{result['xp']} XP."
        st.success(msg, icon=":material/emoji_events:")
    else:
        st.error(
            f"You scored {avg * 100:.0f}%. You need {pass_pct:.0f}% to complete this lesson. "
            "Review the explanations above, or ask for a different explanation.",
            icon=":material/school:",
        )
    cols = st.columns(3)
    if cols[0].button("Try again", icon=":material/refresh:", key=f"kc_retry_{lesson.id}_{rnd}"):
        st.session_state.pop(result_key, None)
        st.session_state[round_key] = rnd + 1
        st.rerun()
    if not result["passed"] and not st.session_state.get(f"reteach_{lesson.id}"):
        if cols[1].button("Teach me again", icon=":material/psychology:", key=f"kc_reteach_{lesson.id}_{rnd}"):
            st.session_state[f"reteach_{lesson.id}"] = True
            if lesson.primary_task_statement:
                with db.get_conn() as conn:
                    progress.log_reteach(conn, lesson.primary_task_statement, "manual")
            st.rerun()
    if result["passed"] and not lesson.is_supplementary:
        nxt = learning.next_lesson(official_order, completed | {lesson.id})
        if nxt:
            cols[2].button("Next lesson", type="primary", icon=":material/arrow_forward:", on_click=_open, args=(nxt,), key=f"kc_next_{lesson.id}")


def _submit(lesson: Lesson, questions, answers, hints) -> None:
    session_id = st.session_state.setdefault("session_id", uuid.uuid4().hex)
    elapsed_ms = int((time.time() - st.session_state.pop(f"kc_started_{lesson.id}", time.time())) * 1000)
    per_q_ms = elapsed_ms // max(1, len(questions))
    scores = {q.id: scoring.score_answer(q, answers[q.id]) for q in questions}
    passed = learning.check_passed(list(scores.values()), pass_pct)
    earned = 0
    newly_completed = False
    with db.get_conn() as conn:
        for q in questions:
            first_time = not progress.has_attempted(conn, q.id)
            progress.record_attempt(
                conn, q.id, answers[q.id], scores[q.id], "knowledge_check", session_id, per_q_ms, hints.get(q.id, False)
            )
            if first_time:
                earned += progress.award_xp(
                    conn, "question", xp.question_xp(q.difficulty, scores[q.id], hints.get(q.id, False), settings["xp"]), q.id
                )
        avg = sum(scores.values()) / len(scores)
        if passed:
            newly_completed = progress.complete_lesson(conn, lesson.id, avg, settings)
            if newly_completed:
                earned += settings["xp"]["lesson_complete"] + settings["xp"]["knowledge_check_pass"]
        else:
            progress.record_check_score(conn, lesson.id, avg)
        if progress.record_activity(conn, settings, questions=len(questions)):
            st.toast("Daily goal met! XP awarded.", icon="🎯")
    st.session_state[f"kc_result_{lesson.id}"] = {
        "answers": answers,
        "scores": scores,
        "passed": passed,
        "newly_completed": newly_completed,
        "xp": earned,
    }


def render_reteach(lesson: Lesson) -> None:
    rt = lesson.reteach
    with st.container(border=True):
        html('<div class="ca-stat-label">Teach me again · a different angle</div>')
        st.markdown(f"**Think of it like this.** {rt.analogy}")
        ex = rt.industry_example
        st.markdown(f"**Another example ({ex.industry.replace('_', ' ')}): {ex.title}**\n\n{ex.text}")
        st.markdown(
            f"**The tempting idea:** {rt.contrast.tempting}\n\n"
            f"**What's actually right:** {rt.contrast.correct}\n\n"
            f"**Why:** {rt.contrast.why}"
        )


# ============================================================================ router

selected = st.query_params.get("lesson")
if selected and selected in bank.lessons:
    render_lesson(bank.lessons[selected])
else:
    if selected:
        _open(None)
    render_list()
