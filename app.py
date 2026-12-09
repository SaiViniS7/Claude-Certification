"""Claude Academy – entry point.  Run with:  streamlit run app.py

Responsibilities: page config, first-run DB init/migrations, theme, study-time tracking, navigation.
Pages are registered explicitly below; a page is added only when its milestone is complete.
"""

from __future__ import annotations

import time
from datetime import date

import streamlit as st
from dotenv import load_dotenv

from core import config, db, paths, progress
from ui.components import html, inject_css

load_dotenv(paths.ROOT / ".env")  # optional; values are read from the environment, never printed

st.set_page_config(page_title="Claude Academy", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")


@st.cache_resource
def _boot() -> list[str]:
    """Create/upgrade the database once per server process."""
    return db.init_db()


_boot()
inject_css()
settings = config.load_settings()

# ---- study-time tracking: count time between interactions, ignoring idle gaps
now = time.time()
last = st.session_state.get("_last_interaction")
st.session_state["_last_interaction"] = now
with db.get_conn() as conn:
    if st.session_state.get("_freeze_checked") != date.today().isoformat():
        covered = progress.apply_pending_freeze(conn)
        st.session_state["_freeze_checked"] = date.today().isoformat()
        if covered:
            st.toast(f"A streak freeze covered {covered:%A %d %b}. Your streak is safe.", icon="🧊")
    if last is not None:
        gap = now - last
        if 0 < gap <= settings["activity"]["idle_cutoff_seconds"]:
            if progress.record_activity(conn, settings, seconds=int(gap)):
                st.toast("Daily goal met! XP awarded.", icon="🎯")
    level = progress.level_info(conn, settings)
    streak = progress.streak_summary(conn)

pages = [
    st.Page("views/dashboard.py", title="Dashboard", icon=":material/space_dashboard:", default=True),
    st.Page("views/learning_path.py", title="Learning Path", icon=":material/school:"),
    st.Page("views/settings.py", title="Settings", icon=":material/settings:"),
]
nav = st.navigation(pages)

with st.sidebar:
    html(
        '<div style="padding:.2rem 0 .8rem">'
        '<div class="ca-eyebrow">CCAR-F prep</div>'
        '<div style="font-size:1.35rem;font-weight:740">Claude Academy</div>'
        "</div>"
    )
    st.caption(f"Level {level.index} · {level.name}")
    st.progress(level.progress, text=f"{level.xp} XP" + (f" · {level.xp_to_next} to next level" if level.next_floor else ""))
    st.caption(f"🔥 {streak['current']}-day streak · 🧊 {streak['freezes']} freeze{'s' if streak['freezes'] != 1 else ''}")

    from core.content import load_bank

    _issues = load_bank().issues
    if _issues:
        st.warning(f"{len(_issues)} content item(s) failed validation and are hidden. Run scripts/validate_content.py.")

nav.run()
