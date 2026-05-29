from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from ..schemas import Assignment, Course, CourseFile, Notice


@dataclass(frozen=True)
class Link:
    url: str
    text: str


def parse_courses(html: str, *, base_url: str) -> list[Course]:
    links = _links(html, base_url=base_url)
    courses: dict[str, Course] = {}
    for link in links:
        course_id = _query_value(link.url, "id")
        if not course_id or "/course/view.php" not in link.url:
            continue
        name = _clean(link.text)
        if not name or name.lower() in {"course", "view"}:
            continue
        courses[course_id] = Course(id=course_id, name=name, source="lexue")
    return list(courses.values())


def parse_section_links(html: str, *, base_url: str) -> list[str]:
    links = []
    seen = set()
    for link in _links(html, base_url=base_url):
        parsed = urlparse(link.url)
        if "/course/view.php" not in parsed.path:
            continue
        query = parse_qs(parsed.query)
        if "id" not in query or "section" not in query:
            continue
        if link.url in seen:
            continue
        seen.add(link.url)
        links.append(link.url)
    return links


def parse_assignments(html: str, *, course_id: str, base_url: str) -> list[Assignment]:
    soup = BeautifulSoup(html, "html.parser")
    assignments: dict[str, Assignment] = {}
    for anchor in soup.find_all("a"):
        href = anchor.get("href")
        if not href:
            continue
        link = Link(url=urljoin(base_url, href), text=_clean(anchor.get_text(" ", strip=True)))
        assignment_id = _query_value(link.url, "id")
        if not assignment_id or "/mod/assign/view.php" not in link.url:
            continue
        title = _clean(link.text)
        if not title:
            title = f"assignment-{assignment_id}"
        context = _module_context_text(anchor)
        assignments[assignment_id] = Assignment(
            id=assignment_id,
            course_id=course_id,
            title=title,
            due_at=_extract_due_at(context),
            status=_extract_assignment_status(context),
            url=link.url,
        )
    return list(assignments.values())


def parse_assignment_detail(html: str, *, course_id: str, url: str) -> Assignment:
    text = _html_text(html)
    return Assignment(
        id=_query_value(url, "id") or "assignment",
        course_id=course_id,
        title=_assignment_title(html) or "assignment",
        due_at=_extract_due_at(text),
        status=_extract_assignment_status(text),
        url=url,
        attachments=[],
    )


def parse_files(html: str, *, course_id: str, base_url: str) -> list[CourseFile]:
    files: dict[str, CourseFile] = {}
    for link in _links(html, base_url=base_url):
        parsed = urlparse(link.url)
        is_file_like = any(
            marker in parsed.path
            for marker in (
                "/mod/resource/view.php",
                "/mod/folder/view.php",
                "/pluginfile.php",
            )
        )
        if not is_file_like:
            continue
        file_id = _query_value(link.url, "id") or parsed.path.rsplit("/", 1)[-1]
        title = _clean(link.text) or file_id
        files[file_id] = CourseFile(
            id=file_id,
            course_id=course_id,
            name=title,
            url=link.url,
        )
    return list(files.values())


def parse_module_links(html: str, *, course_id: str, base_url: str) -> list[CourseFile]:
    modules: dict[str, CourseFile] = {}
    module_markers = (
        "/mod/assign/view.php",
        "/mod/folder/view.php",
        "/mod/page/view.php",
        "/mod/resource/view.php",
        "/mod/url/view.php",
    )
    for link in _links(html, base_url=base_url):
        parsed = urlparse(link.url)
        if not any(marker in parsed.path for marker in module_markers):
            continue
        module_id = _query_value(link.url, "id") or parsed.path.rsplit("/", 1)[-1]
        title = _clean(link.text) or module_id
        modules[module_id] = CourseFile(
            id=module_id,
            course_id=course_id,
            name=title,
            url=link.url,
        )
    return list(modules.values())


def parse_homework_related_links(html: str, *, course_id: str, base_url: str) -> list[CourseFile]:
    keywords = ("作业", "习题", "练习", "homework", "assignment", "exercise")
    return [
        module
        for module in parse_module_links(html, course_id=course_id, base_url=base_url)
        if any(keyword in module.name.lower() for keyword in keywords)
    ]


def parse_download_links(html: str, *, course_id: str, base_url: str) -> list[CourseFile]:
    files: dict[str, CourseFile] = {}
    for link in _links(html, base_url=base_url):
        parsed = urlparse(link.url)
        if "/pluginfile.php" not in parsed.path:
            continue
        file_id = parsed.path.rsplit("/", 1)[-1] or link.url
        title = _clean(link.text) or file_id
        files[file_id] = CourseFile(
            id=file_id,
            course_id=course_id,
            name=title,
            url=link.url,
        )
    return list(files.values())


def parse_notices(html: str, *, course_id: str, base_url: str) -> list[Notice]:
    notices: dict[str, Notice] = {}
    notice_words = ("公告", "通知", "notice", "announcement")
    for link in _links(html, base_url=base_url):
        text = _clean(link.text)
        lower_text = text.lower()
        looks_like_notice = (
            "/mod/forum/discuss.php" in link.url
            or "/mod/forum/view.php" in link.url
            or any(word in lower_text for word in notice_words)
        )
        if not looks_like_notice:
            continue
        notice_id = _query_value(link.url, "d") or _query_value(link.url, "id")
        if not notice_id:
            continue
        notices[notice_id] = Notice(
            id=notice_id,
            course_id=course_id,
            title=text or f"notice-{notice_id}",
            url=link.url,
        )
    return list(notices.values())


def _links(html: str, *, base_url: str) -> Iterable[Link]:
    soup = BeautifulSoup(html, "html.parser")
    for anchor in soup.find_all("a"):
        href = anchor.get("href")
        if not href:
            continue
        text = _clean(anchor.get_text(" ", strip=True))
        yield Link(url=urljoin(base_url, href), text=text)


def _query_value(url: str, name: str) -> Optional[str]:
    values = parse_qs(urlparse(url).query).get(name)
    if not values:
        return None
    return values[0]


def _clean(text: str) -> str:
    return " ".join(text.split())


def _module_context_text(anchor) -> str:
    node = anchor
    for _ in range(4):
        if node is None:
            break
        classes = set(node.get("class", [])) if hasattr(node, "get") else set()
        if classes & {"activity", "modtype_assign", "mod-indent-outer"}:
            return _clean(node.get_text(" ", strip=True))
        node = node.parent
    parent = anchor.parent
    return _clean(parent.get_text(" ", strip=True) if parent else anchor.get_text(" ", strip=True))


def _extract_due_at(text: str) -> Optional[str]:
    import re

    normalized = _clean(text)
    patterns = (
        r"(?:截止|到期|截止时间|Due|due)\s*(?:[:：]|日期|date)?\s*([0-9]{4}[-/年][0-9]{1,2}[-/月][0-9]{1,2}(?:日)?(?:\s+[0-9]{1,2}:[0-9]{2})?)",
        r"([0-9]{4}[-/年][0-9]{1,2}[-/月][0-9]{1,2}(?:日)?(?:\s+[0-9]{1,2}:[0-9]{2})?)\s*(?:截止|到期|Due|due)",
    )
    for pattern in patterns:
        match = re.search(pattern, normalized)
        if match:
            return _clean(match.group(1))
    return None


def _extract_assignment_status(text: str) -> Optional[str]:
    lower = text.lower()
    status_markers = (
        ("not_submitted", ("未提交", "尚未提交", "还未提交", "not submitted", "no attempt")),
        ("submitted", ("已提交", "submitted", "提交状态 已提交")),
        ("graded", ("已评分", "graded")),
        ("overdue", ("逾期", "overdue", "late")),
        ("due", ("截止", "到期", "due")),
    )
    for status, markers in status_markers:
        if any(marker.lower() in lower for marker in markers):
            return status
    return None


def _assignment_title(html: str) -> Optional[str]:
    soup = BeautifulSoup(html, "html.parser")
    for selector in ("h1", "h2", ".page-header-headings h1"):
        node = soup.select_one(selector)
        if node:
            title = _clean(node.get_text(" ", strip=True))
            if title:
                return title
    return None


def _html_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return _clean(soup.get_text(" ", strip=True))
