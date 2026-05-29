from pathlib import Path

import httpx

from bit3b.config import AppConfig
from bit3b.services.lexue import LexueService


class FakeLexueClient:
    def __init__(self, pages=None):
        self.pages = pages or {}
        self.downloads = []

    def get(self, path_or_url, *, params=None):
        key = path_or_url
        if params:
            key = f"{path_or_url}?id={params.get('id')}"
        return httpx.Response(
            200,
            text=self.pages.get(key, ""),
            headers={"content-type": "text/html"},
            request=httpx.Request("GET", "https://lexue.bit.edu.cn/test"),
        )

    def download_to(self, url, target: Path):
        self.downloads.append((url, target))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"data")
        return target

    def download_response(self, response, target: Path):
        self.downloads.append((str(response.url), target))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
        return target


def _service(tmp_path, pages=None):
    service = LexueService(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    service.client = FakeLexueClient(pages)
    return service


def test_download_folder_dry_run_plans_without_downloading(tmp_path):
    service = _service(
        tmp_path,
        {
            "https://example.com/folder": '<a href="/pluginfile.php/1/a.pdf">a.pdf</a>',
        },
    )

    result = service.download_folder(
        course_id="101",
        url="https://example.com/folder",
        out=tmp_path / "downloads",
        dry_run=True,
    )

    assert result.data["planned_count"] == 1
    assert result.data["downloaded_count"] == 0
    assert result.data["dry_run"] is True
    assert service.client.downloads == []


def test_download_folder_skips_existing_file(tmp_path):
    target_dir = tmp_path / "downloads" / "101"
    target_dir.mkdir(parents=True)
    (target_dir / "a.pdf").write_bytes(b"old")
    service = _service(
        tmp_path,
        {
            "https://example.com/folder": '<a href="/pluginfile.php/1/a.pdf">a.pdf</a>',
        },
    )

    result = service.download_folder(
        course_id="101",
        url="https://example.com/folder",
        out=tmp_path / "downloads",
        skip_existing=True,
    )

    assert result.data["downloaded_count"] == 0
    assert result.data["skipped_count"] == 1
    assert service.client.downloads == []


def test_download_folder_overwrites_existing_file(tmp_path):
    target_dir = tmp_path / "downloads" / "101"
    target_dir.mkdir(parents=True)
    target = target_dir / "a.pdf"
    target.write_bytes(b"old")
    service = _service(
        tmp_path,
        {
            "https://example.com/folder": '<a href="/pluginfile.php/1/a.pdf">a.pdf</a>',
        },
    )

    result = service.download_folder(
        course_id="101",
        url="https://example.com/folder",
        out=tmp_path / "downloads",
        skip_existing=False,
    )

    assert result.data["downloaded_count"] == 1
    assert result.data["skipped_count"] == 0
    assert service.client.downloads == [("https://lexue.bit.edu.cn/pluginfile.php/1/a.pdf", target)]
    assert target.read_bytes() == b"data"


def test_sync_all_writes_manifest_and_course_snapshots(tmp_path):
    pages = {
        "/my/": '<a href="/course/view.php?id=101">矩阵分析</a>',
        "/course/view.php?id=101": """
          <a href="/mod/forum/view.php?id=201">公告</a>
          <li class="activity modtype_assign">
            <a href="/mod/assign/view.php?id=401">作业一</a>
            <span>截止 2026-06-01 23:59</span>
          </li>
          <a href="/mod/resource/view.php?id=501">课件.pdf</a>
        """,
    }
    service = _service(tmp_path, pages)

    result = service.sync_all(out=tmp_path / "sync")

    assert result.data["course_count"] == 1
    assert result.data["synced_count"] == 1
    assert (tmp_path / "sync" / "manifest.json").exists()
    assert (tmp_path / "sync" / "courses.json").exists()
    assert (tmp_path / "sync" / "101-矩阵分析" / "assignments.json").exists()
