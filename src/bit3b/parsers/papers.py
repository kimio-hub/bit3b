from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class PaperResource:
    id: str
    name: str
    kind: str
    course: str
    extension: Optional[str] = None
    size: Optional[int] = None
    download_count: Optional[int] = None
    uploaded_at: Optional[str] = None
    url: Optional[str] = None
    download_url: Optional[str] = None
    year: Optional[str] = None
    source: str = "bitshare"
    requires_campus_network: bool = True

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "course": self.course,
            "extension": self.extension,
            "size": self.size,
            "download_count": self.download_count,
            "uploaded_at": self.uploaded_at,
            "url": self.url,
            "download_url": self.download_url,
            "year": self.year,
            "source": self.source,
            "requires_campus_network": self.requires_campus_network,
        }


def parse_public_search(payload: object, *, course: str, base_url: str) -> tuple[list[PaperResource], int]:
    if not isinstance(payload, dict):
        return [], 0
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        return [], _int(payload.get("total")) or 0

    items = [
        _resource(item, course=course, base_url=base_url)
        for item in raw_items
        if isinstance(item, dict)
    ]
    return [item for item in items if item is not None], _int(payload.get("total")) or len(items)


def _resource(item: dict[str, Any], *, course: str, base_url: str) -> Optional[PaperResource]:
    resource_id = _text(item.get("id"))
    name = _text(item.get("name"))
    kind = _text(item.get("entity_type") or item.get("kind"))
    if not resource_id or not name or kind not in {"file", "folder"}:
        return None

    path = f"/api/public/files/{resource_id}/download" if kind == "file" else f"/api/public/folders/{resource_id}/download"
    detail_path = f"/files/{resource_id}" if kind == "file" else f"/?folder={resource_id}"
    return PaperResource(
        id=resource_id,
        name=name,
        kind=kind,
        course=course,
        extension=_optional_text(item.get("extension")) or _extension_from_name(name),
        size=_int(item.get("size") or item.get("total_size")),
        download_count=_int(item.get("download_count")),
        uploaded_at=_optional_text(item.get("uploaded_at") or item.get("updated_at")),
        url=_join(base_url, detail_path),
        download_url=_join(base_url, path),
        year=_extract_year(name),
    )


def _text(value: Any) -> str:
    if value in (None, ""):
        return ""
    return str(value).strip()


def _optional_text(value: Any) -> Optional[str]:
    text = _text(value)
    return text or None


def _int(value: Any) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _extension_from_name(name: str) -> Optional[str]:
    if "." not in name:
        return None
    suffix = "." + name.rsplit(".", 1)[-1].strip()
    return suffix if len(suffix) > 1 else None


def _extract_year(name: str) -> Optional[str]:
    import re

    match = re.search(r"(20\d{2}|19\d{2})", name)
    return match.group(1) if match else None


def _join(base_url: str, path: str) -> str:
    return base_url.rstrip("/") + "/" + path.lstrip("/")
