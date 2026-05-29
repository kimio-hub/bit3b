from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

from ..config import AppConfig
from ..errors import NotImplementedAdapterError
from ..http import BitHttpClient, _is_download_response
from ..parsers.lexue import (
    parse_assignment_detail,
    parse_assignments,
    parse_courses,
    parse_download_links,
    parse_files,
    parse_homework_related_links,
    parse_module_links,
    parse_notices,
    parse_section_links,
)
from ..schemas import ResultEnvelope


class LexueService:
    def __init__(self, config: AppConfig):
        self.config = config
        self.client = BitHttpClient(config, base_url=config.lexue_base_url)

    def courses(self) -> ResultEnvelope:
        html = self.client.get("/my/").text
        data = [course.model_dump() for course in parse_courses(html, base_url=self.config.lexue_base_url)]
        return ResultEnvelope.success({"source": "lexue", "items": data})

    def notices(self, course_id: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        data = [
            notice.model_dump()
            for notice in parse_notices(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        return ResultEnvelope.success({"source": "lexue", "course_id": course_id, "items": data})

    def assignments(self, course_id: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        data = [
            assignment.model_dump()
            for assignment in parse_assignments(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        return ResultEnvelope.success({"source": "lexue", "course_id": course_id, "items": data})

    def files(self, course_id: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        data = [
            course_file.model_dump()
            for course_file in parse_files(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        return ResultEnvelope.success({"source": "lexue", "course_id": course_id, "items": data})

    def inspect(self, course_id: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        notices = [
            notice.model_dump()
            for notice in parse_notices(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        assignments = [
            assignment.model_dump()
            for assignment in parse_assignments(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        files = [
            course_file.model_dump()
            for course_file in parse_files(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        homework_links = [
            course_file.model_dump()
            for course_file in parse_homework_related_links(
                html,
                course_id=course_id,
                base_url=self.config.lexue_base_url,
            )
        ]
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "counts": {
                    "notices": len(notices),
                    "assignments": len(assignments),
                    "files": len(files),
                    "homework_links": len(homework_links),
                },
                "notices": notices,
                "assignments": assignments,
                "files": files,
                "homework_links": homework_links,
            }
        )

    def debug_links(self, course_id: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        modules = [
            course_file.model_dump()
            for course_file in parse_module_links(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "count": len(modules),
                "items": modules,
            }
        )

    def search(self, course_id: str, keyword: str) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        matches = _html_keyword_contexts(html, keyword)
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "keyword": keyword,
                "count": len(matches),
                "items": matches,
            }
        )

    def download(self, url: str, out: Path) -> ResultEnvelope:
        target = self.client.download(url, out)
        return ResultEnvelope.success({"source": "lexue", "path": str(target)})

    def resource(self, course_id: str, url: str) -> ResultEnvelope:
        html = self.client.get(url).text
        files = [
            course_file.model_dump()
            for course_file in parse_download_links(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "url": url,
                "downloads": files,
                "count": len(files),
            }
        )

    def assignment(self, course_id: str, url: str) -> ResultEnvelope:
        response = self.client.get(url)
        html = response.text
        downloads = [
            course_file.model_dump()
            for course_file in parse_download_links(html, course_id=course_id, base_url=self.config.lexue_base_url)
        ]
        detail = parse_assignment_detail(html, course_id=course_id, url=str(response.url)).model_dump()
        text = _html_text(html)
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "url": str(response.url),
                "assignment": detail,
                "downloads": downloads,
                "download_count": len(downloads),
                "signals": {
                    "mentions_due": any(word in text for word in ("截止", "到期", "Due", "due")),
                    "mentions_submitted": any(word in text for word in ("已提交", "Submitted", "submitted")),
                    "mentions_not_submitted": any(word in text for word in ("还未提交", "未提交", "Not submitted")),
                    "submission_action_present": "editsubmission" in html or "addsubmission" in html,
                },
                "text_excerpt": text[:1200],
            }
        )

    def download_assignment(
        self,
        course_id: str,
        url: str,
        out: Path,
        *,
        dry_run: bool = False,
        skip_existing: bool = True,
    ) -> ResultEnvelope:
        response = self.client.get(url)
        links = parse_download_links(response.text, course_id=course_id, base_url=self.config.lexue_base_url)
        target_dir = out / course_id if out.name != course_id else out

        planned = []
        downloaded = []
        skipped = []
        for link in links:
            filename = _safe_filename(link.name)
            target = target_dir / filename
            item = {"name": link.name, "url": link.url, "path": str(target)}
            planned.append(item)
            if dry_run:
                continue
            if skip_existing and target.exists():
                skipped.append({**item, "reason": "exists"})
                continue
            self.client.download_to(link.url or "", target)
            downloaded.append({**item, "path": str(target)})

        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "assignment_url": str(response.url),
                "count": len(downloaded),
                "planned_count": len(planned),
                "downloaded_count": len(downloaded),
                "skipped_count": len(skipped),
                "path": str(target_dir),
                "dry_run": dry_run,
                "skip_existing": skip_existing,
                "items": planned if dry_run else downloaded,
                "skipped": skipped,
                "submission_enabled": False,
            }
        )

    def download_folder(
        self,
        course_id: str,
        url: str,
        out: Path,
        *,
        dry_run: bool = False,
        skip_existing: bool = True,
    ) -> ResultEnvelope:
        html = self.client.get(url).text
        files = parse_download_links(html, course_id=course_id, base_url=self.config.lexue_base_url)
        target_dir = out / course_id if out.name != course_id else out
        planned = []
        downloaded = []
        skipped = []
        for course_file in files:
            filename = _safe_filename(course_file.name)
            target = target_dir / filename
            item = {"name": course_file.name, "url": course_file.url, "path": str(target)}
            planned.append(item)
            if dry_run:
                continue
            if skip_existing and target.exists():
                skipped.append({**item, "reason": "exists"})
                continue
            self.client.download_to(course_file.url or "", target)
            downloaded.append({**item, "path": str(target)})
        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "count": len(downloaded),
                "planned_count": len(planned),
                "downloaded_count": len(downloaded),
                "skipped_count": len(skipped),
                "path": str(target_dir),
                "dry_run": dry_run,
                "skip_existing": skip_existing,
                "items": planned if dry_run else downloaded,
                "skipped": skipped,
            }
        )

    def download_course(
        self,
        course_id: str,
        out: Path,
        *,
        dry_run: bool = False,
        skip_existing: bool = True,
    ) -> ResultEnvelope:
        html = self._course_bundle_html(course_id)
        resources = parse_module_links(html, course_id=course_id, base_url=self.config.lexue_base_url)
        target_dir = out / course_id if out.name != course_id else out

        planned = []
        downloaded = []
        skipped = []
        for resource in resources:
            if not resource.url:
                skipped.append({"name": resource.name, "reason": "missing url"})
                continue

            response = self.client.get(resource.url)
            if _is_download_response(response):
                filename = _safe_filename(_resource_filename(resource.name, str(response.url)))
                target = target_dir / filename
                item = {"resource": resource.name, "name": filename, "url": str(response.url), "path": str(target)}
                planned.append(item)
                if dry_run:
                    continue
                if skip_existing and target.exists():
                    skipped.append({**item, "reason": "exists"})
                    continue
                self.client.download_response(response, target)
                downloaded.append({**item, "path": str(target)})
                continue

            resource_html = response.text
            links = parse_download_links(
                resource_html,
                course_id=course_id,
                base_url=self.config.lexue_base_url,
            )
            if not links:
                skipped.append({"name": resource.name, "url": resource.url, "reason": "no direct download links"})
                continue

            resource_dir = target_dir / _safe_filename(resource.name)
            for link in links:
                filename = _safe_filename(link.name)
                target = resource_dir / filename
                item = {"resource": resource.name, "name": link.name, "url": link.url, "path": str(target)}
                planned.append(item)
                if dry_run:
                    continue
                if skip_existing and target.exists():
                    skipped.append({**item, "reason": "exists"})
                    continue
                self.client.download_to(link.url or "", target)
                downloaded.append({**item, "path": str(target)})

        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "resource_count": len(resources),
                "planned_count": len(planned),
                "downloaded_count": len(downloaded),
                "skipped_count": len(skipped),
                "path": str(target_dir),
                "dry_run": dry_run,
                "skip_existing": skip_existing,
                "items": planned if dry_run else downloaded,
                "skipped": skipped,
            }
        )

    def sync(self, course_id: str, out: Path) -> ResultEnvelope:
        html = self._course_html(course_id)
        target_dir = out if out.name == course_id or out.name.startswith(f"{course_id}-") else out / course_id
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "attachments").mkdir(exist_ok=True)

        payloads = {
            "course.json": {"id": course_id, "source": "lexue"},
            "course.html": html,
            "notices.json": [
                notice.model_dump()
                for notice in parse_notices(html, course_id=course_id, base_url=self.config.lexue_base_url)
            ],
            "assignments.json": [
                assignment.model_dump()
                for assignment in parse_assignments(html, course_id=course_id, base_url=self.config.lexue_base_url)
            ],
            "files.json": [
                course_file.model_dump()
                for course_file in parse_files(html, course_id=course_id, base_url=self.config.lexue_base_url)
            ],
        }
        for filename, payload in payloads.items():
            if filename.endswith(".html"):
                (target_dir / filename).write_text(str(payload), encoding="utf-8")
            else:
                (target_dir / filename).write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

        return ResultEnvelope.success(
            {
                "source": "lexue",
                "course_id": course_id,
                "path": str(target_dir),
                "files": sorted([*payloads.keys(), "attachments/"]),
            }
        )

    def sync_all(self, out: Path) -> ResultEnvelope:
        courses_result = self.courses()
        courses = courses_result.data["items"]
        out.mkdir(parents=True, exist_ok=True)
        _write_json(out / "courses.json", courses)

        synced = []
        failed = []
        for course in courses:
            course_id = str(course.get("id") or "")
            course_name = str(course.get("name") or course_id)
            if not course_id:
                failed.append({"course": course, "reason": "missing id"})
                continue
            course_dir = out / _safe_filename(f"{course_id}-{course_name}")
            try:
                result = self.sync(course_id=course_id, out=course_dir)
                synced.append(
                    {
                        "id": course_id,
                        "name": course_name,
                        "path": result.data["path"],
                        "files": result.data["files"],
                    }
                )
            except Exception as exc:
                failed.append({"id": course_id, "name": course_name, "reason": str(exc)})

        manifest = {
            "source": "lexue",
            "course_count": len(courses),
            "synced_count": len(synced),
            "failed_count": len(failed),
            "courses_file": "courses.json",
            "courses": synced,
            "failed": failed,
            "submission_enabled": False,
        }
        _write_json(out / "manifest.json", manifest)
        return ResultEnvelope.success({**manifest, "path": str(out)})

    def _course_html(self, course_id: str) -> str:
        return self.client.get("/course/view.php", params={"id": course_id}).text

    def _course_bundle_html(self, course_id: str) -> str:
        main_html = self._course_html(course_id)
        sections = []
        for url in parse_section_links(main_html, base_url=self.config.lexue_base_url):
            sections.append(self.client.get(url).text)
        return "\n".join([main_html, *sections])


def _safe_filename(name: str) -> str:
    return "".join("_" if char in '<>:"/\\|?*' else char for char in name).strip() or "download.bin"


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _resource_filename(resource_name: str, final_url: str) -> str:
    suffix = Path(urlparse(final_url).path).suffix
    name = resource_name
    for marker in (" 文件", " 资源"):
        if name.endswith(marker):
            name = name[: -len(marker)]
    if suffix and not Path(name).suffix:
        name = f"{name}{suffix}"
    return name


def _html_keyword_contexts(html: str, keyword: str, *, radius: int = 180, limit: int = 20) -> list[dict[str, object]]:
    if not keyword:
        return []
    lower_html = html.lower()
    lower_keyword = keyword.lower()
    matches = []
    start = 0
    while len(matches) < limit:
        index = lower_html.find(lower_keyword, start)
        if index == -1:
            break
        begin = max(0, index - radius)
        end = min(len(html), index + len(keyword) + radius)
        matches.append(
            {
                "index": index,
                "context": " ".join(html[begin:end].split()),
            }
        )
        start = index + len(keyword)
    return matches


def _html_text(html: str) -> str:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    return " ".join(soup.get_text(" ", strip=True).split())
