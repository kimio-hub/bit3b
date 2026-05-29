from pathlib import Path

import httpx

from bit3b.config import AppConfig
from bit3b.errors import NetworkRequestError
from bit3b.http import BitHttpClient, _clean_params, _params_kwargs


def test_download_target_uses_url_filename_for_directory(tmp_path):
    target = BitHttpClient._download_target("https://example.com/files/slides.pdf", tmp_path)

    assert target == tmp_path / "slides.pdf"


def test_download_target_sanitizes_unsafe_filename(tmp_path):
    target = BitHttpClient._download_target("https://example.com/files/%E8%AF%BE%E4%BB%B6?.pdf", tmp_path)

    assert target.parent == tmp_path
    assert target.name


def test_client_joins_relative_url(tmp_path):
    client = BitHttpClient(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path), base_url="https://example.com/api")

    assert client._url("/courses") == "https://example.com/api/courses"


def test_network_errors_are_structured(tmp_path, monkeypatch):
    def raise_connect_error(*args, **kwargs):
        raise httpx.ConnectError("blocked")

    monkeypatch.setattr(httpx.Client, "get", raise_connect_error)
    client = BitHttpClient(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path), base_url="https://example.com")

    try:
        client.get("/courses")
    except NetworkRequestError as exc:
        assert exc.code == "NETWORK_REQUEST_FAILED"
        assert "https://example.com/courses" in exc.message
        return

    raise AssertionError("expected network error")


def test_empty_params_are_omitted_so_existing_query_survives():
    assert _clean_params(None) is None
    assert _clean_params({"id": None}) is None
    assert _params_kwargs(None) == {}
