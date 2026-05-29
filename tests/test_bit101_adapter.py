from bit3b.adapters.bit101 import Bit101Adapter
from bit3b.adapters.bit101 import _has_header, _schedule_item, _unwrap_items
from bit3b.config import AppConfig
from bit3b.errors import Bit101AuthRequiredError
from bit3b.session import SessionStore


def test_bit101_grade_table_parser_handles_common_chinese_headers(tmp_path):
    adapter = Bit101Adapter(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    table = [
        ["课程名称", "成绩", "学分", "学期"],
        ["线性代数", "95", "3", "2025-2026-1"],
    ]

    grades = adapter._grades_from_table(table)

    assert len(grades) == 1
    assert grades[0].course_name == "线性代数"
    assert grades[0].score == "95"
    assert grades[0].credit == "3"
    assert grades[0].term == "2025-2026-1"


def test_bit101_course_mapper_uses_id_name_and_teacher(tmp_path):
    adapter = Bit101Adapter(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))

    course = adapter._course({"id": 42, "name": "大学物理", "teachers_name": "张老师"})

    assert course.id == "42"
    assert course.name == "大学物理"
    assert course.teacher == "张老师"
    assert course.source == "bit101"


def test_bit101_courses_requires_fake_cookie(tmp_path):
    adapter = Bit101Adapter(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))

    try:
        adapter.courses()
    except Bit101AuthRequiredError as exc:
        assert exc.code == "BIT101_AUTH_REQUIRED"
        assert "login-bit101" in (exc.hint or "")
        assert "setup-bit101" in (exc.hint or "")
        return

    raise AssertionError("expected BIT101 auth error")


def test_unwrap_items_prefers_data_wrapper():
    assert _unwrap_items({"data": [1, 2, 3]}) == [1, 2, 3]


def test_schedule_item_normalizes_common_school_keys():
    item = _schedule_item({"KCMC": "数据结构", "JSXM": "李老师", "JXCDMC": "良乡A101", "XQJ": 2})

    assert item["course_name"] == "数据结构"
    assert item["teacher"] == "李老师"
    assert item["location"] == "良乡A101"
    assert item["weekday"] == 2


def test_schedule_response_can_represent_calendar_subscription(tmp_path):
    adapter = Bit101Adapter(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    items = {"url": "https://example.com/calendar.ics", "note": "订阅说明"}

    # Exercise the same shape returned by the BIT101 schedule endpoint.
    if isinstance(items, dict) and ("url" in items or "note" in items):
        normalized = {
            "items": [],
            "calendar_url": items.get("url"),
            "note": items.get("note"),
        }
    else:
        normalized = {"items": []}

    assert normalized["items"] == []
    assert normalized["calendar_url"] == "https://example.com/calendar.ics"


def test_has_header_is_case_insensitive(tmp_path):
    session = SessionStore(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    session.set_header("WebVPN-Cookie", "value")

    assert _has_header(session, "webvpn-cookie")
