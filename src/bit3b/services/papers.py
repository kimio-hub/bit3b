from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Optional

import httpx

from ..config import AppConfig
from ..errors import CampusNetworkRequiredError, HttpRequestError
from ..parsers.papers import PaperResource, parse_public_search
from ..schemas import ResultEnvelope


class PapersService:
    def __init__(self, config: AppConfig, *, delay: float = 1.0):
        self.config = config
        self.base_url = config.papers_base_url.rstrip("/")
        self.delay = max(0.0, delay)
        self._last_request_at = 0.0

    def probe(self) -> ResultEnvelope:
        response = self._get("/")
        return ResultEnvelope.success(
            {
                "source": "bitshare",
                "url": str(response.url),
                "status_code": response.status_code,
                "content_type": response.headers.get("content-type"),
                "requires_campus_network": True,
                "submission_enabled": False,
            }
        )

    def search(self, course: str, *, keyword: str = "往年题", page: int = 1, page_size: int = 50) -> ResultEnvelope:
        query = _search_query(course, keyword)
        payload = self._get_json(
            "/api/public/search",
            params={
                "q": query,
                "page": max(1, page),
                "page_size": max(1, min(page_size, 100)),
            },
        )
        items, total = parse_public_search(payload, course=course, base_url=self.base_url)
        return ResultEnvelope.success(
            {
                "source": "bitshare",
                "course": course,
                "query": query,
                "page": page,
                "page_size": page_size,
                "total": total,
                "count": len(items),
                "items": [item.as_dict() for item in items],
                "requires_campus_network": True,
                "submission_enabled": False,
            }
        )

    def download(
        self,
        course: str,
        *,
        keyword: str = "往年题",
        out: Path,
        page_size: int = 50,
        dry_run: bool = False,
        skip_existing: bool = True,
    ) -> ResultEnvelope:
        query = _search_query(course, keyword)
        payload = self._get_json(
            "/api/public/search",
            params={"q": query, "page": 1, "page_size": max(1, min(page_size, 100))},
        )
        items, total = parse_public_search(payload, course=course, base_url=self.base_url)
        target_dir = out / _safe_filename(course) if out.name != _safe_filename(course) else out

        planned = []
        downloaded = []
        skipped = []
        for item in items:
            filename = _download_filename(item)
            target = target_dir / filename
            planned_item = {**item.as_dict(), "path": str(target)}
            planned.append(planned_item)

            if dry_run:
                continue
            if skip_existing and target.exists():
                skipped.append({**planned_item, "reason": "exists"})
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            response = self._get(_download_path(item))
            target.write_bytes(response.content)
            downloaded.append(planned_item)

        return ResultEnvelope.success(
            {
                "source": "bitshare",
                "course": course,
                "query": query,
                "total": total,
                "matched_count": len(items),
                "planned_count": len(planned),
                "downloaded_count": len(downloaded),
                "skipped_count": len(skipped),
                "path": str(target_dir),
                "dry_run": dry_run,
                "skip_existing": skip_existing,
                "items": planned if dry_run else downloaded,
                "skipped": skipped,
                "requires_campus_network": True,
                "submission_enabled": False,
            }
        )

    def _get_json(self, path: str, *, params: Optional[dict[str, object]] = None) -> object:
        response = self._get(path, params=params)
        try:
            return response.json()
        except ValueError as exc:
            raise CampusNetworkRequiredError("The BITshare endpoint did not return JSON.") from exc

    def _get(self, path_or_url: str, *, params: Optional[dict[str, object]] = None) -> httpx.Response:
        self._throttle()
        url = path_or_url if path_or_url.startswith(("http://", "https://")) else self.base_url + "/" + path_or_url.lstrip("/")
        try:
            with httpx.Client(follow_redirects=True, timeout=30, trust_env=False) as client:
                response = client.get(url, params=_clean_params(params))
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.NetworkError) as exc:
            raise CampusNetworkRequiredError(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise CampusNetworkRequiredError(str(exc)) from exc

        if response.status_code in {401, 403, 404, 502, 503, 504}:
            raise CampusNetworkRequiredError(f"GET {url} returned HTTP {response.status_code}.")
        if response.status_code >= 400:
            raise HttpRequestError(response.status_code, str(response.url), response.text)
        return response

    def _throttle(self) -> None:
        if self.delay <= 0:
            return
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request_at = time.monotonic()


def _clean_params(params: Optional[dict[str, object]]) -> Optional[dict[str, object]]:
    if params is None:
        return None
    clean = {key: value for key, value in params.items() if value is not None}
    return clean or None


def _search_query(course: str, keyword: str) -> str:
    course = course.strip()
    keyword = keyword.strip()
    if not keyword:
        return course
    if keyword in course:
        return course
    return f"{course} {keyword}".strip()


def _download_path(item: PaperResource) -> str:
    return f"/api/public/files/{item.id}/download" if item.kind == "file" else f"/api/public/folders/{item.id}/download"


def _download_filename(item: PaperResource) -> str:
    filename = _safe_filename(item.name)
    if item.kind == "folder" and not filename.lower().endswith(".zip"):
        return f"{filename}.zip"
    return filename


def _safe_filename(name: str) -> str:
    return "".join("_" if char in '<>:"/\\|?*' else char for char in name).strip() or "download.bin"
