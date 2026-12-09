from datetime import date, timedelta

from core import progress, streaks, xp
from core.streaks import DayRecord

LEVELS = [{"name": "A", "xp": 0}, {"name": "B", "xp": 100}, {"name": "C", "xp": 300}]
XP_CFG = {
    "question_base": {"beginner": 5, "intermediate": 10, "advanced": 15, "certification": 20},
    "hint_penalty_pct": 50,
    "streak_bonus_per_day": 5,
    "streak_bonus_cap": 50,
}
TODAY = date(2026, 12, 9)


def d(n):
    return TODAY - timedelta(days=n)


# ---------------------------------------------------------------- XP


def test_level_boundaries():
    assert xp.level_for(0, LEVELS).name == "A"
    assert xp.level_for(99, LEVELS).name == "A"
    info = xp.level_for(100, LEVELS)
    assert info.name == "B" and info.index == 2 and info.xp_to_next == 200 and info.progress == 0
    top = xp.level_for(999, LEVELS)
    assert top.name == "C" and top.next_floor is None and top.progress == 1.0 and top.xp_to_next == 0


def test_question_xp_scales_with_difficulty_score_and_hint():
    assert xp.question_xp("certification", 1.0, False, XP_CFG) == 20
    assert xp.question_xp("certification", 0.5, False, XP_CFG) == 10
    assert xp.question_xp("certification", 1.0, True, XP_CFG) == 10
    assert xp.question_xp("beginner", 0.0, False, XP_CFG) == 0
    assert xp.question_xp("unknown", 1.0, False, XP_CFG) == 0


def test_streak_bonus_capped():
    assert xp.streak_bonus(3, XP_CFG) == 15
    assert xp.streak_bonus(100, XP_CFG) == 50


# ---------------------------------------------------------------- streak rules


def test_goal_met_by_type():
    assert streaks.goal_met(1200, 0, "minutes", 20)
    assert not streaks.goal_met(1199, 99, "minutes", 20)
    assert streaks.goal_met(0, 15, "questions", 15)


def test_current_streak_counts_today_or_yesterday():
    days = {d(1): DayRecord(True), d(2): DayRecord(True), d(4): DayRecord(True)}
    assert streaks.current_streak(days, TODAY) == 2          # today not met yet → still alive
    days[TODAY] = DayRecord(True)
    assert streaks.current_streak(days, TODAY) == 3
    assert streaks.current_streak({d(2): DayRecord(True)}, TODAY) == 0  # yesterday missed → broken


def test_freeze_days_keep_the_streak():
    days = {d(1): DayRecord(True), d(2): DayRecord(False, True), d(3): DayRecord(True)}
    assert streaks.current_streak(days, TODAY) == 3


def test_longest_streak():
    days = {d(10): DayRecord(True), d(9): DayRecord(True), d(8): DayRecord(True), d(2): DayRecord(True)}
    assert streaks.longest_streak(days) == 3


def test_freeze_to_apply_only_for_single_missed_day_with_live_streak():
    alive = {d(2): DayRecord(True)}
    assert streaks.freeze_to_apply(alive, TODAY, 1) == d(1)
    assert streaks.freeze_to_apply(alive, TODAY, 0) is None
    assert streaks.freeze_to_apply({d(3): DayRecord(True)}, TODAY, 1) is None   # two days missed
    assert streaks.freeze_to_apply({d(1): DayRecord(True)}, TODAY, 1) is None   # nothing missed


def test_earns_freeze():
    assert streaks.earns_freeze(7, 7, 0, 2)
    assert not streaks.earns_freeze(6, 7, 0, 2)
    assert not streaks.earns_freeze(14, 7, 2, 2)


# ---------------------------------------------------------------- DB-backed progress


def test_record_activity_meets_goal_once_and_awards_xp(conn, settings):
    assert progress.record_activity(conn, settings, seconds=600, today=TODAY) is False
    assert progress.record_activity(conn, settings, seconds=600, today=TODAY) is True   # 20 min default goal
    assert progress.record_activity(conn, settings, seconds=600, today=TODAY) is False  # already met
    expected = settings["xp"]["daily_goal_met"] + xp.streak_bonus(1, settings["xp"])
    assert progress.total_xp(conn) == expected


def test_question_goal_type(conn, settings):
    progress.update_profile(conn, daily_goal_type="questions", daily_goal_value=2)
    assert progress.record_activity(conn, settings, questions=1, today=TODAY) is False
    assert progress.record_activity(conn, settings, questions=1, today=TODAY) is True


def test_freeze_earned_and_spent(conn, settings):
    every = settings["streak"]["freeze_earn_every"]
    for n in range(every, 0, -1):
        progress.record_activity(conn, settings, seconds=1200, today=TODAY - timedelta(days=n + 1))
    assert progress.get_profile(conn)["streak_freezes"] == 1
    # Yesterday was missed; the freeze covers it.
    assert progress.apply_pending_freeze(conn, TODAY) == TODAY - timedelta(days=1)
    assert progress.get_profile(conn)["streak_freezes"] == 0
    assert progress.streak_summary(conn, TODAY)["current"] == every + 1


def test_update_profile_rejects_unknown_fields(conn):
    try:
        progress.update_profile(conn, hacker="x")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
