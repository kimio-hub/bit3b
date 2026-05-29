from __future__ import annotations

from typing import Any, Optional

from ..config import AppConfig
from ..errors import Bit101AuthRequiredError, HttpRequestError, WebvpnCookieRequiredError
from ..http import BitHttpClient
from ..session import SessionStore
from ..schemas import Course, Grade


class Bit101Adapter:
    def __init__(self, config: AppConfig):
        self.config = config
        self.client = BitHttpClient(config, base_url=config.bit101_base_url)

    def courses(self, *, search: str = "", order: str = "", page: int = 0) -> list[dict[str, Any]]:
        self._require_fake_cookie()
        payload = self._get_json("/courses", params={"search": search, "order": order, "page": page})
        items = _unwrap_items(payload)
        if not isinstance(items, list):
            return []
        return [self._course(item).model_dump() for item in items if isinstance(item, dict)]

    def schedule(self) -> dict[str, Any]:
        self._require_webvpn_cookie()
        payload = self._get_json("/courses/schedule")
        items = _unwrap_items(payload)
        if isinstance(items, dict) and ("url" in items or "note" in items):
            return {
                "items": [],
                "calendar_url": _optional(items.get("url")),
                "note": _optional(items.get("note")),
            }
        if isinstance(items, list):
            return {"items": [_schedule_item(item) for item in items if isinstance(item, dict)]}
        if isinstance(items, dict):
            item = _schedule_item(items)
            if any(value is not None for value in item.values()):
                return {"items": [item]}
        return {"items": []}

    def grades(self, *, detail: str = "") -> list[dict[str, Any]]:
        self._require_webvpn_cookie()
        payload = self._get_json("/score", params={"detail": detail})
        table = _unwrap_items(payload)
        if not isinstance(table, list):
            return []
        return [grade.model_dump() for grade in self._grades_from_table(table)]

    def _require_webvpn_cookie(self) -> None:
        session = SessionStore.load(self.config)
        if not _has_header(session, "webvpn-cookie"):
            raise WebvpnCookieRequiredError()

    def _require_fake_cookie(self) -> None:
        session = SessionStore.load(self.config)
        if not _has_header(session, "fake-cookie"):
            raise Bit101AuthRequiredError()

    def _get_json(self, path: str, *, params: Optional[dict[str, object]] = None) -> object:
        try:
            return self.client.get_json(path, params=params)
        except HttpRequestError as exc:
            if exc.status_code == 401 or "请先登录" in (exc.body_excerpt or ""):
                raise Bit101AuthRequiredError() from exc
            if exc.status_code == 400 and path in {"/courses/schedule", "/score"}:
                raise WebvpnCookieRequiredError() from exc
            raise

    @staticmethod
    def _course(item: dict[str, Any]) -> Course:
        return Course(
            id=_text(item.get("id") or item.get("number") or ""),
            name=_text(item.get("name") or ""),
            teacher=_optional(item.get("teachers_name") or item.get("teacher")),
            source="bit101",
        )

    @staticmethod
    def _grades_from_table(table: list[Any]) -> list[Grade]:
        if not table:
            return []
        headers = [str(value).strip() for value in table[0]] if isinstance(table[0], list) else []
        rows = table[1:] if headers else table
        grades: list[Grade] = []
        for row in rows:
            if not isinstance(row, list):
                continue
            values = {headers[index]: row[index] for index in range(min(len(headers), len(row)))}
            course_name = _first(values, row, ["课程名称", "课程名", "课程", "name"], 0)
            if not course_name:
                continue
            grades.append(
                Grade(
                    course_name=str(course_name),
                    score=_optional(_first(values, row, ["成绩", "总评成绩", "score"], 1)),
                    credit=_optional(_first(values, row, ["学分", "credit"], 2)),
                    term=_optional(_first(values, row, ["学期", "term"], -1)),
                )
            )
        return grades


def _first(values: dict[str, Any], row: list[Any], keys: list[str], fallback_index: int) -> Any:
    for key in keys:
        if key in values and values[key] not in (None, ""):
            return values[key]
    if fallback_index >= 0 and fallback_index < len(row):
        return row[fallback_index]
    return None


def _optional(value: Any) -> Optional[str]:
    if value in (None, ""):
        return None
    return _text(value)


def _text(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(_text(item) for item in value if item not in (None, ""))
    if isinstance(value, dict):
        for key in ("name", "teacher_name", "teachers_name", "value"):
            if key in value:
                return _text(value[key])
    return str(value)


def _has_header(session: SessionStore, name: str) -> bool:
    wanted = name.lower()
    return any(key.lower() == wanted for key in session.headers)


def _unwrap_items(payload: object) -> object:
    if isinstance(payload, dict):
        for key in ("data", "items", "list", "rows", "result"):
            value = payload.get(key)
            if value is not None:
                return value
    return payload


def _schedule_item(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "course_name": _optional(
            item.get("course_name")
            or item.get("name")
            or item.get("kcmc")
            or item.get("KCMC")
            or item.get("课程名称")
        ),
        "teacher": _optional(
            item.get("teacher")
            or item.get("teacher_name")
            or item.get("jsxm")
            or item.get("JSXM")
            or item.get("教师")
        ),
        "location": _optional(
            item.get("location")
            or item.get("classroom")
            or item.get("jxcdmc")
            or item.get("JXCDMC")
            or item.get("地点")
        ),
        "weekday": item.get("weekday") or item.get("xqj") or item.get("XQJ") or item.get("星期"),
        "weeks": _optional(item.get("weeks") or item.get("zcd") or item.get("ZCD") or item.get("周次")),
        "periods": _optional(item.get("periods") or item.get("jcs") or item.get("JCS") or item.get("节次")),
    }
