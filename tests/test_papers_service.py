import httpx

from bit3b.config import AppConfig
from bit3b.errors import CampusNetworkRequiredError
from bit3b.services.papers import PapersService, _download_filename, _safe_filename


class FakePapersService(PapersService):
    def __init__(self, config, payload):
        super().__init__(config, delay=0)
        self.payload = payload
        self.downloads = []

    def _get_json(self, path, *, params=None):
        assert path == "/api/public/search"
        return self.payload

    def _get(self, path_or_url, *, params=None):
        self.downloads.append(path_or_url)
        return httpx.Response(200, content=b"pdf")


def test_papers_search_returns_read_only_metadata(tmp_path):
    service = FakePapersService(
        AppConfig(path=tmp_path / "config.json", data_dir=tmp_path),
        {
            "items": [
                {
                    "entity_type": "file",
                    "id": "file-1",
                    "name": "矩阵分析 2023 往年题.pdf",
                    "extension": ".pdf",
                }
            ],
            "total": 1,
        },
    )

    result = service.search("矩阵分析")

    assert result.ok is True
    assert result.data["submission_enabled"] is False
    assert result.data["requires_campus_network"] is True
    assert result.data["query"] == "矩阵分析 往年题"
    assert result.data["items"][0]["download_url"].endswith("/api/public/files/file-1/download")


def test_papers_download_dry_run_does_not_fetch_files(tmp_path):
    service = FakePapersService(
        AppConfig(path=tmp_path / "config.json", data_dir=tmp_path),
        {"items": [{"entity_type": "file", "id": "file-1", "name": "a.pdf"}], "total": 1},
    )

    result = service.download("矩阵分析", out=tmp_path, dry_run=True)

    assert result.data["dry_run"] is True
    assert result.data["planned_count"] == 1
    assert service.downloads == []


def test_papers_search_keyword_can_be_overridden(tmp_path):
    service = FakePapersService(
        AppConfig(path=tmp_path / "config.json", data_dir=tmp_path),
        {"items": [], "total": 0},
    )

    result = service.search("矩阵分析", keyword="期末")

    assert result.data["query"] == "矩阵分析 期末"


def test_papers_download_skips_existing_files(tmp_path):
    target_dir = tmp_path / "矩阵分析"
    target_dir.mkdir()
    (target_dir / "a.pdf").write_bytes(b"old")
    service = FakePapersService(
        AppConfig(path=tmp_path / "config.json", data_dir=tmp_path),
        {"items": [{"entity_type": "file", "id": "file-1", "name": "a.pdf"}], "total": 1},
    )

    result = service.download("矩阵分析", out=tmp_path, skip_existing=True)

    assert result.data["downloaded_count"] == 0
    assert result.data["skipped_count"] == 1
    assert service.downloads == []


def test_papers_connect_errors_become_campus_network_required(tmp_path, monkeypatch):
    def raise_connect_error(*args, **kwargs):
        raise httpx.ConnectError("blocked")

    monkeypatch.setattr(httpx.Client, "get", raise_connect_error)
    service = PapersService(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path), delay=0)

    try:
        service.probe()
    except CampusNetworkRequiredError as exc:
        assert exc.code == "CAMPUS_NETWORK_REQUIRED"
        assert exc.message == "请在校园网环境下访问网站"
        return

    raise AssertionError("expected campus network error")


def test_papers_filename_helpers_are_windows_safe():
    assert _safe_filename('a:b/c*?.pdf') == "a_b_c__.pdf"


def test_papers_folder_download_name_gets_zip_extension():
    from bit3b.parsers.papers import PaperResource

    assert _download_filename(PaperResource(id="1", name="矩阵分析", kind="folder", course="矩阵分析")) == "矩阵分析.zip"
