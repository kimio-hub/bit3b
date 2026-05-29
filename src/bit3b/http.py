from __future__ import annotations

from typing import Optional
import re
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import httpx

from .config import AppConfig
from .errors import HttpRequestError, NetworkRequestError
from .session import SessionStore


class BitHttpClient:
    def __init__(self, config: AppConfig, *, base_url: Optional[str] = None):
        self.config = config
        self.session = SessionStore.load(config)
        self.base_url = base_url.rstrip("/") + "/" if base_url else None

    def get_json(self, path_or_url: str, *, params: Optional[dict[str, object]] = None) -> object:
        response = self.get(path_or_url, params=params)
        return response.json()

    def get(self, path_or_url: str, *, params: Optional[dict[str, object]] = None) -> httpx.Response:
        url = self._url(path_or_url)
        clean_params = _clean_params(params)
        try:
            with httpx.Client(follow_redirects=True, timeout=30, headers=self.session.as_headers()) as client:
                response = client.get(url, **_params_kwargs(clean_params))
        except httpx.HTTPError as exc:
            raise NetworkRequestError(url, str(exc)) from exc
        if response.status_code >= 400:
            raise HttpRequestError(response.status_code, str(response.url), response.text)
        return response

    def head_probe(self, path_or_url: str) -> dict[str, object]:
        url = self._url(path_or_url)
        try:
            with httpx.Client(follow_redirects=True, timeout=30, headers=self.session.as_headers()) as client:
                response = client.get(url)
        except httpx.HTTPError as exc:
            raise NetworkRequestError(url, str(exc)) from exc
        if response.status_code >= 400:
            raise HttpRequestError(response.status_code, str(response.url), response.text)
        return {
            "url": str(response.url),
            "content_type": response.headers.get("content-type", ""),
            "content_disposition": response.headers.get("content-disposition", ""),
            "is_download": _is_download_response(response),
        }

    def probe(self, path_or_url: str, *, params: Optional[dict[str, object]] = None) -> dict[str, object]:
        url = self._url(path_or_url)
        clean_params = _clean_params(params)
        try:
            with httpx.Client(follow_redirects=True, timeout=30, headers=self.session.as_headers()) as client:
                response = client.get(url, **_params_kwargs(clean_params))
        except httpx.HTTPError as exc:
            return {
                "ok": False,
                "url": url,
                "error": type(exc).__name__,
                "message": str(exc),
            }

        text_sample = response.text[:1000] if _is_text_response(response) else ""
        return {
            "ok": response.status_code < 400,
            "url": url,
            "final_url": str(response.url),
            "status_code": response.status_code,
            "content_type": response.headers.get("content-type"),
            "bytes": len(response.content),
            "redirected": str(response.url) != url,
            "looks_like_login": _looks_like_login(str(response.url), text_sample),
            "body_excerpt": text_sample[:300] if response.status_code >= 400 else None,
        }

    def download(self, url: str, out: Path) -> Path:
        target = self._download_target(url, out)
        return self.download_to(url, target)

    def download_to(self, url: str, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with httpx.Client(follow_redirects=True, timeout=60, headers=self.session.as_headers()) as client:
                with client.stream("GET", url) as response:
                    if response.status_code >= 400:
                        raise HttpRequestError(response.status_code, str(response.url), response.text)
                    with target.open("wb") as handle:
                        for chunk in response.iter_bytes():
                            handle.write(chunk)
        except httpx.HTTPError as exc:
            raise NetworkRequestError(url, str(exc)) from exc
        return target

    def download_response(self, response: httpx.Response, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
        return target

    def snapshot(self, url: str, out: Path, *, force: bool = False) -> Path:
        if out.exists() and not force:
            raise FileExistsError(f"{out} already exists")
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            response = self.get(url)
        except NetworkRequestError:
            raise
        out.write_bytes(response.content)
        return out

    def _url(self, path_or_url: str) -> str:
        if path_or_url.startswith(("http://", "https://")):
            return path_or_url
        if not self.base_url:
            raise ValueError("A base_url is required for relative requests.")
        return urljoin(self.base_url, path_or_url.lstrip("/"))

    @staticmethod
    def _download_target(url: str, out: Path) -> Path:
        parsed = urlparse(url)
        name = unquote(Path(parsed.path).name or "download.bin")
        name = re.sub(r"[^A-Za-z0-9._ -]+", "_", name).strip() or "download.bin"
        if out.suffix:
            return out
        return out / name


def _is_text_response(response: httpx.Response) -> bool:
    content_type = response.headers.get("content-type", "")
    return any(marker in content_type for marker in ("text/", "json", "xml", "html", "javascript"))


def _is_download_response(response: httpx.Response) -> bool:
    content_type = response.headers.get("content-type", "").lower()
    content_disposition = response.headers.get("content-disposition", "").lower()
    final_path = urlparse(str(response.url)).path
    return (
        "attachment" in content_disposition
        or "application/pdf" in content_type
        or "/pluginfile.php" in final_path
        or bool(Path(final_path).suffix and "text/html" not in content_type)
    )


def _looks_like_login(url: str, text_sample: str) -> bool:
    lower = (url + "\n" + text_sample).lower()
    return any(
        marker in lower
        for marker in (
            "authserver/login",
            "cas/login",
            "login?cas_login",
            "统一身份",
            "请输入密码",
            "password",
        )
    )


def _clean_params(params: Optional[dict[str, object]]) -> Optional[dict[str, object]]:
    if params is None:
        return None
    clean = {key: value for key, value in params.items() if value is not None}
    return clean or None


def _params_kwargs(params: Optional[dict[str, object]]) -> dict[str, object]:
    return {"params": params} if params is not None else {}
