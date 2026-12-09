"""Dashboard: progress, readiness, XP, streak, task-statement mastery and the official blueprint."""

from __future__ import annotations

from datetime import date, datetime
from html import escape

import streamlit as st

from core import config, content, db, learning, progress
from core.mastery import mastery_map
from core.readiness import compute_readiness
from core.syllabus import load_syllabus
from ui import charts
from ui.components import badge, data_table, domain_chip, html, page_header, stat_tile, supp_badge

settings = config.load_settings()
syllabus = load_syllabus()
meta = content.question_meta()
now = datetime.now()

with db.get_conn() as conn:
    profile = progress.get_profile(conn)
    level = progress.level_info(conn, settings)
    streak = progress.streak_summary(conn)
    today = progress.today_activity(conn)
    completed = progress.lessons_completed(conn)
    due = progress.due_reviews(conn)
    attempts = progress.attempt_records(conn, meta)

goal_type, goal_value = progress.effective_goal(profile, settings)
weights = {d: float(w) for d, w in settings["domain_weights"].items()}
rd_cfg = settings["readiness"]
readiness = compute_readiness(
    attempts, weights, now, rd_cfg["half_life_days"], rd_cfg["min_attempts_per_domain"], rd_cfg["difficulties"]
)
ts_ids = [t.id for t in syllabus.task_statements]
mastery = mastery_map(ts_ids, attempts, now, rd_cfg["half_life_days"], settings["mastery"])


def _s(n: int) -> str:
    return "" if n == 1 else "s"


# ------------------------------------------------------------------ header
name = profile.get("display_name") or "Learner"
subtitle = "Your path to Claude Certified Architect – Foundations (CCAR-F)."
if profile.get("exam_date"):
    days_left = (date.fromisoformat(profile["exam_date"]) - date.today()).days
    if days_left >= 0:
        subtitle += f" Exam in {days_left} day{_s(days_left)}."
    else:
        subtitle += " Your exam date has passed. Update it in Settings."
page_header(f"Welcome back, {name}", subtitle, eyebrow="Dashboard")

# ------------------------------------------------------------------ top tiles
official_lessons = len(syllabus.task_statements)
done_official = len([lid for lid in completed if not lid.startswith("SUPP")])
c1, c2, c3, c4 = st.columns(4)

with c1, st.container(border=True):
    html('<div class="ca-stat-label">Learning path</div>')
    charts.progress_ring(
        done_official / official_lessons,
        f"{done_official}/{official_lessons}",
        "official lessons",
        f"{done_official} of {official_lessons} core lessons completed",
        key="ring_path",
    )

with c2, st.container(border=True):
    html('<div class="ca-stat-label">Certification readiness</div>')
    if readiness.score is None:
        charts.progress_ring(
            readiness.unlock_progress,
            "—",
            "not enough data yet",
            f"Unlocks at {readiness.min_attempts} advanced/certification answers in every domain",
            key="ring_ready",
        )
    else:
        charts.progress_ring(
            readiness.score,
            f"{readiness.score * 100:.0f}%",
            "study indicator",
            "Weighted by your domain weights",
            key="ring_ready",
        )

with c3, st.container(border=True):
    stat_tile(
        f"Level {level.index}",
        level.name,
        sub=(f"{level.xp} XP · {level.xp_to_next} to {level.next_name}" if level.next_name else f"{level.xp} XP · top level"),
        bar=level.progress,
    )
    st.write("")
    goal_now = today["questions"] if goal_type == "questions" else today["seconds"] // 60
    unit = "questions" if goal_type == "questions" else "min"
    stat_tile(
        "Today's goal",
        f"{goal_now}/{goal_value} {unit}",
        sub="Goal met ✓" if today.get("goal_met") else "Keep going",
        bar=goal_now / goal_value if goal_value else 0,
    )

with c4, st.container(border=True):
    stat_tile(
        "Daily streak",
        f"🔥 {streak['current']} day{_s(streak['current'])}",
        sub=f"Longest {streak['longest']} · 🧊 {streak['freezes']} freeze{_s(streak['freezes'])} held",
    )
    st.write("")
    stat_tile("Reviews due today", str(due), sub="Spaced-repetition items" if due else "Nothing due")

with st.expander("How readiness is calculated"):
    st.markdown(
        f"""
- Counts only **official** questions at **{", ".join(rd_cfg["difficulties"])}** difficulty (supplementary content never counts).
- Each answer is weighted by recency: weight = 0.5^(age in days ÷ {rd_cfg["half_life_days"]}).
- Domain score = weighted average of your scores (partial credit included).
- A domain counts after **{rd_cfg["min_attempts_per_domain"]}** qualifying answers. The overall score appears only when all five count.
- Readiness = Σ(domain weight × domain score) ÷ Σ(domain weights), using your current weights (default: the official blueprint).

This is a **study indicator, not a prediction of passing**. The real exam uses scaled scoring with a cut score of 720/1000.
"""
    )
    data_table(
        [
            {
                "Domain": d.domain,
                "Weight %": f"{d.weight:g}",
                "Qualifying answers": f"{d.attempts}/{readiness.min_attempts}",
                "Domain score": "—" if d.score is None else f"{d.score * 100:.0f}%",
                "Counts yet": "Yes" if d.counted else "No",
            }
            for d in readiness.domains
        ],
        numeric=("Weight %", "Qualifying answers", "Domain score"),
    )

# ------------------------------------------------------------------ mastery heatmap
with st.container(border=True):
    html('<div class="ca-stat-label">Mastery by official task statement</div>')
    st.caption("All 30 exam objectives. Hover a cell for its title and your accuracy.")
    charts.mastery_heatmap(syllabus, mastery)
    with st.expander("Table view"):
        data_table(
            [
                {
                    "Task statement": ts.id,
                    "Title": ts.title,
                    "Domain": ts.domain,
                    "Level": mastery[ts.id].level,
                    "Attempts": mastery[ts.id].attempts,
                    "Accuracy": "—" if mastery[ts.id].accuracy is None else f"{mastery[ts.id].accuracy * 100:.0f}%",
                }
                for ts in syllabus.task_statements
            ],
            numeric=("Attempts", "Accuracy"),
        )

# ------------------------------------------------------------------ strengths, accuracy, next step
left, mid, right = st.columns([1.1, 1.1, 1])
attempted = sorted((m for m in mastery.values() if m.attempts), key=lambda m: m.accuracy or 0)


def _ts_list(items) -> str:
    return (
        '<ul class="ca-list">'
        + "".join(
            f"<li>{escape(m.task_statement)} {escape(syllabus.task_statement(m.task_statement).title)} "
            f'<span class="ca-muted">· {(m.accuracy or 0) * 100:.0f}%</span></li>'
            for m in items
        )
        + "</ul>"
    )


with left, st.container(border=True):
    html('<div class="ca-stat-label">Weakest task statements</div>')
    if attempted:
        html(_ts_list(attempted[:3]))
    else:
        st.caption("Appears after your first practice answers.")
    html('<div class="ca-stat-label" style="margin-top:.8rem">Strongest task statements</div>')
    if attempted:
        html(_ts_list(list(reversed(attempted[-3:]))))
    else:
        st.caption("Appears after your first practice answers.")

with mid, st.container(border=True):
    html('<div class="ca-stat-label">Accuracy by domain</div>')
    rows = []
    for d in syllabus.domains:
        scored = [a.score for a in attempts if a.domain == d.id]
        rows.append(
            {
                "Domain": f"{d.id} {d.name}",
                "Answers": len(scored),
                "Accuracy": "—" if not scored else f"{sum(scored) / len(scored) * 100:.0f}%",
            }
        )
    data_table(rows, numeric=("Answers", "Accuracy"))

with right, st.container(border=True):
    html('<div class="ca-stat-label">Suggested next step</div>')
    bank = content.load_bank()
    nxt_id = learning.next_lesson([l.id for l in bank.official_lessons()], completed)
    if nxt_id:
        nxt = bank.lessons[nxt_id]
        st.markdown(f"**{'Start' if not completed else 'Continue'} with {nxt.id}:** {nxt.title}")
        st.caption(f"{nxt.est_minutes} min · task statement {nxt.primary_task_statement}")
        st.page_link("views/learning_path.py", label="Open the Learning Path", icon=":material/school:", query_params={"lesson": nxt_id})
    else:
        st.markdown("All official lessons are complete. Keep your mastery fresh with practice.")
    if not profile.get("exam_date"):
        st.caption("Tip: set your exam date in Settings to see a countdown.")

# ------------------------------------------------------------------ official blueprint
st.write("")
with st.container(border=True):
    src = syllabus.source
    html(
        '<div class="ca-stat-label">Official exam blueprint</div>'
        + badge(f"Exam guide v{src['version']} · {src['effective']}", "official verified")
        + badge(f"Exam code {src['exam_code']}", "official")
    )
    t_domains, t_scen, t_format, t_scope = st.tabs(["Domains & task statements", "Scenarios", "Exam format", "Out of scope"])
    with t_domains:
        for d in syllabus.domains:
            with st.expander(f"{d.id} · {d.name} — {d.weight}%  ({len(syllabus.statements_for(d.id))} task statements)"):
                for ts in syllabus.statements_for(d.id):
                    st.markdown(f"**{ts.id} {ts.title}**" + ("  🧪 _hands-on lab_" if ts.needs_lab else ""))
                    st.markdown("\n".join(f"- {p}" for p in ts.key_points))
    with t_scen:
        st.caption("Each exam shows 4 of these 6 scenarios, picked at random.")
        for s in syllabus.scenarios:
            html(
                f"<p><b>{escape(s.id)} · {escape(s.name)}</b><br><span class='ca-muted'>{escape(s.summary)}</span><br>"
                + "".join(domain_chip(dom) for dom in s.primary_domains)
                + "</p>"
            )
    with t_format:
        fmt = syllabus.exam_format
        st.markdown(
            f"""
| | |
|---|---|
| Items | {fmt['items']} ({' and '.join(fmt['item_formats'])}) |
| Structure | {fmt['structure']} |
| Time | {fmt['time_limit_minutes']} minutes |
| Scoring | {fmt['scoring']}; pass at **{fmt['passing_scaled_score']}** |
| Score report | {fmt['score_report']} |
| Fee · validity | ${fmt['fee_usd']} · {fmt['validity_months']} months |
| Retakes | wait {', '.join(str(d) for d in fmt['retake_wait_days'])} days; max {fmt['max_attempts_per_12_months']} attempts / 12 months |
"""
        )
    with t_scope:
        html(supp_badge())
        st.caption("These topics will not appear on the exam. The app may teach them as supplementary background, always labelled.")
        st.markdown("\n".join(f"- {item}" for item in syllabus.out_of_scope))
