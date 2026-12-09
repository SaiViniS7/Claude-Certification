"""Settings: profile & goal, domain weights, AI connection, export and reset."""

from __future__ import annotations

from datetime import date

import streamlit as st

from core import config, db, progress
from core.syllabus import load_syllabus
from tutor import client as tutor_client
from ui.components import badge, html, note, page_header

settings = config.load_settings()
syllabus = load_syllabus()

page_header("Settings", "Personalise your goals, check the exam weights, connect the optional AI tutor and manage your data.", "Settings")

tab_profile, tab_weights, tab_ai, tab_data = st.tabs(["Profile & goal", "Domain weights", "AI connection", "Your data"])

# ------------------------------------------------------------------ profile
with tab_profile:
    with db.get_conn() as conn:
        profile = progress.get_profile(conn)
    goal_type, goal_value = progress.effective_goal(profile, settings)
    with st.form("profile_form", border=True):
        display_name = st.text_input("Your name", value=profile.get("display_name") or "Learner", max_chars=40)
        col_a, col_b = st.columns(2)
        new_goal_type = col_a.radio(
            "Daily goal type",
            options=["minutes", "questions"],
            index=0 if goal_type == "minutes" else 1,
            format_func=lambda v: "Study minutes" if v == "minutes" else "Questions answered",
            horizontal=True,
        )
        new_goal_value = col_b.number_input("Daily goal amount", min_value=5, max_value=240, value=int(goal_value), step=5)
        has_date = st.checkbox("I have booked (or planned) my exam date", value=bool(profile.get("exam_date")))
        exam_date = st.date_input(
            "Exam date",
            value=date.fromisoformat(profile["exam_date"]) if profile.get("exam_date") else date.today(),
            min_value=date(2026, 1, 1),
            disabled=not has_date,
        )
        if st.form_submit_button("Save profile", type="primary"):
            with db.get_conn() as conn:
                progress.update_profile(
                    conn,
                    display_name=display_name.strip() or "Learner",
                    daily_goal_type=new_goal_type,
                    daily_goal_value=int(new_goal_value),
                    exam_date=exam_date.isoformat() if has_date else None,
                )
            st.success("Profile saved.")
    with st.container(border=True):
        st.markdown("**Learning order**")
        gating_now = bool(settings["learning"]["gating"])
        unlock_all = st.toggle(
            "Unlock all lessons",
            value=not gating_now,
            help="By default each lesson opens after you pass the previous lesson's knowledge check (teach before test).",
        )
        if unlock_all == gating_now:
            config.save_overrides({"learning": {"gating": not unlock_all}})
            st.rerun()
        st.caption(
            f"Off (recommended): lessons open in order, and a knowledge check of {settings['learning']['check_pass_pct']}% "
            "or more completes a lesson."
        )
    st.caption(
        f"Study time counts while you interact with the app; gaps over "
        f"{settings['activity']['idle_cutoff_seconds'] // 60} minutes are treated as breaks. "
        f"Meeting your goal earns {settings['xp']['daily_goal_met']} XP plus a streak bonus, and every "
        f"{settings['streak']['freeze_earn_every']} goal days earn a streak freeze (max {settings['streak']['freeze_max']})."
    )

# ------------------------------------------------------------------ weights
with tab_weights:
    official = syllabus.official_weights
    current = {d: int(w) for d, w in settings["domain_weights"].items()}
    is_official = current == official
    html(
        badge(f"Official: exam guide v{syllabus.source['version']} ({syllabus.source['effective']}), §4", "official verified")
        + (badge("Using official weights", "official") if is_official else badge("Custom weights in use", "practice"))
    )
    note(
        "These weights drive the readiness score and the mix of domains in mock exams. They match the official "
        "blueprint by default. Change them only if Anthropic publishes a new guide, or to focus your practice."
    )
    with st.form("weights_form", border=True):
        cols = st.columns(5)
        new_weights = {}
        for col, domain in zip(cols, syllabus.domains):
            new_weights[domain.id] = col.number_input(
                f"{domain.id}",
                min_value=0,
                max_value=100,
                value=current.get(domain.id, domain.weight),
                step=1,
                help=f"{domain.name} — official {domain.weight}%",
            )
        total = sum(new_weights.values())
        st.caption(" · ".join(f"{d.id} {d.name}" for d in syllabus.domains))
        save, restore = st.columns([1, 1])
        save_clicked = save.form_submit_button("Save weights", type="primary")
        restore_clicked = restore.form_submit_button("Restore official weights")
    if save_clicked:
        if total != 100:
            st.error(f"Weights must add up to 100% (currently {total}%). Nothing was saved.")
        else:
            config.save_overrides({"domain_weights": new_weights})
            st.success("Weights saved.")
            st.rerun()
    if restore_clicked:
        config.remove_override("domain_weights")
        st.success("Official weights restored.")
        st.rerun()

# ------------------------------------------------------------------ AI connection
with tab_ai:
    status = tutor_client.key_status()
    model_id = tutor_client.resolve_model_id(settings)
    with st.container(border=True):
        if status.detected:
            st.markdown(f"✅ **API key detected** in `{status.source}`. The key itself is never shown or stored by the app.")
        else:
            st.markdown("⚪ **No API key detected.** The app works fully offline. An API key only adds AI features.")
            st.caption(status.source)
        st.markdown(f"Model: `{model_id}`" + ("  _(from MODEL_ID)_" if model_id != settings["model"]["model_id"] else ""))
        if st.button("Test connection", icon=":material/wifi_tethering:"):
            with st.spinner("Contacting the Anthropic API…"):
                result = tutor_client.check_connection(model_id)
            (st.success if result.ok else st.error)(result.message)
    with st.expander("How to add a key"):
        st.markdown(
            """
1. Easiest: run `ant auth login` once in a terminal (it opens a browser sign-in; the SDK picks the profile up automatically).
2. Or copy `.env.example` to `.env` in the project folder and set `ANTHROPIC_API_KEY=...`.
3. Optionally set `MODEL_ID=...` to use a different model.
4. Restart the app (`Ctrl+C`, then `streamlit run app.py`).

`.env` is git-ignored, so your key is never committed.
"""
        )

# ------------------------------------------------------------------ data
with tab_data:
    with st.container(border=True):
        st.markdown("**Export your progress**")
        st.caption("Everything you've done: attempts, XP, streaks, notes, mock exams. Content files aren't included.")
        c1, c2 = st.columns(2)
        stamp = date.today().isoformat()
        c1.download_button(
            "Download JSON", data=db.export_json(), file_name=f"claude-academy-progress-{stamp}.json",
            mime="application/json", icon=":material/download:",
        )
        c2.download_button(
            "Download CSV (zip)", data=db.export_csv_zip(), file_name=f"claude-academy-progress-{stamp}.zip",
            mime="application/zip", icon=":material/download:",
        )
    with st.container(border=True):
        st.markdown("**Reset progress**")
        st.caption("Permanently deletes all your progress from this computer. Your settings file and the content bank are kept. Export first if you might want it back.")
        confirm_text = st.text_input("Type RESET to confirm", key="reset_confirm")
        sure = st.checkbox("I understand this cannot be undone", key="reset_sure")
        if st.button("Delete all progress", type="primary", disabled=not (sure and confirm_text == "RESET")):
            db.reset_progress()
            for key in ("reset_confirm", "reset_sure", "_last_interaction"):
                st.session_state.pop(key, None)
            st.success("All progress deleted. You're starting fresh.")
