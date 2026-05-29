from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Optional

from .config import AppConfig


@dataclass
class SessionStore:
    config: AppConfig
    headers: dict[str, str] = field(default_factory=dict)
    cookies: dict[str, str] = field(default_factory=dict)
    account: Optional[str] = None
    expires_at: Optional[str] = None

    @property
    def authenticated(self) -> bool:
        return bool(self.headers or self.cookies)

    @classmethod
    def load(cls, config: AppConfig) -> "SessionStore":
        if not config.session_file.exists():
            return cls(config)
        raw = json.loads(config.session_file.read_text(encoding="utf-8"))
        return cls(
            config=config,
            headers=_string_map(raw.get("headers")),
            cookies=_string_map(raw.get("cookies")),
            account=_optional_string(raw.get("account")),
            expires_at=_optional_string(raw.get("expires_at")),
        )

    def save(self) -> None:
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        self.config.session_file.write_text(
            json.dumps(
                {
                    "headers": self.headers,
                    "cookies": self.cookies,
                    "account": self.account,
                    "expires_at": self.expires_at,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    def set_header(self, name: str, value: str) -> None:
        self.headers[str(name)] = str(value)

    def set_cookie(self, name: str, value: str) -> None:
        self.cookies[str(name)] = str(value)

    def as_headers(self) -> dict[str, str]:
        headers = dict(self.headers)
        if self.cookies and not _has_header(headers, "cookie"):
            headers["Cookie"] = _cookie_header(self.cookies)
        return headers


def _string_map(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): str(item) for key, item in value.items() if item is not None}


def _optional_string(value: Any) -> Optional[str]:
    if value in (None, ""):
        return None
    return str(value)


def _has_header(headers: dict[str, str], name: str) -> bool:
    wanted = name.lower()
    return any(key.lower() == wanted for key in headers)


def _cookie_header(cookies: dict[str, str]) -> str:
    return "; ".join(f"{name}={value}" for name, value in cookies.items())
