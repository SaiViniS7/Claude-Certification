from core import config
from core.syllabus import load_syllabus


def test_deep_merge_overrides_nested_and_replaces_lists():
    base = {"a": {"b": 1, "c": 2}, "l": [1, 2]}
    merged = config.deep_merge(base, {"a": {"c": 9}, "l": [3]})
    assert merged == {"a": {"b": 1, "c": 9}, "l": [3]}
    assert base["a"]["c"] == 2  # original untouched


def test_overrides_saved_to_data_dir_not_defaults(data_dir):
    config.save_overrides({"domain_weights": {"D1": 30}})
    assert (data_dir / "user_settings.yaml").exists()
    assert config.load_settings()["domain_weights"]["D1"] == 30
    assert config.load_defaults()["domain_weights"]["D1"] == 27
    config.remove_override("domain_weights")
    assert config.load_settings()["domain_weights"]["D1"] == 27


def test_default_weights_match_official_blueprint():
    syllabus = load_syllabus()
    assert config.load_defaults()["domain_weights"] == syllabus.official_weights
    assert sum(syllabus.official_weights.values()) == 100


def test_syllabus_structure():
    s = load_syllabus()
    assert [d.id for d in s.domains] == ["D1", "D2", "D3", "D4", "D5"]
    counts = {d.id: len(s.statements_for(d.id)) for d in s.domains}
    assert counts == {"D1": 7, "D2": 5, "D3": 6, "D4": 6, "D5": 6}
    assert len({t.id for t in s.task_statements}) == 30
    assert len(s.scenarios) == 6
    assert s.exam_format["items"] == 60 and s.exam_format["passing_scaled_score"] == 720
    ts_ids = {t.id for t in s.task_statements}
    for ex in s.exercises:
        assert set(ex["task_statements"]) <= ts_ids
    for sc in s.scenarios:
        assert set(sc.primary_domains) <= {"D1", "D2", "D3", "D4", "D5"}


def test_levels_are_ascending(settings):
    xps = [lvl["xp"] for lvl in settings["levels"]]
    assert xps == sorted(xps) and xps[0] == 0 and len(set(xps)) == len(xps)
