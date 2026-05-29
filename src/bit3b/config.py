from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional


APP_NAME = "bit3b"


def default_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / APP_NAME
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME


def default_config_path() -> Path:
    return default_data_dir() / "config.json"


@dataclass(frozen=True)
class AppConfig:
    path: Path
    data_dir: Path
    auth_base_url: str = "https://login.bit.edu.cn/authserver"
    bit101_base_url: str = "https://bit101.flwfdd.xyz"
    jwms_base_url: str = "https://jwms.bit.edu.cn"
    lexue_base_url: str = "https://lexue.bit.edu.cn"
    papers_base_url: str = "https://app.bitshare.com.cn"
    webvpn_base_url: str = "https://webvpn.bit.edu.cn"
    use_webvpn: bool = False

    @property
    def session_file(self) -> Path:
        return self.data_dir / "session.json"

    @property
    def download_dir(self) -> Path:
        return self.data_dir / "downloads"

    def public_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "data_dir": str(self.data_dir),
            "session_file": str(self.session_file),
            "download_dir": str(self.download_dir),
            "auth_base_url": self.auth_base_url,
            "bit101_base_url": self.bit101_base_url,
            "jwms_base_url": self.jwms_base_url,
            "lexue_base_url": self.lexue_base_url,
            "papers_base_url": self.papers_base_url,
            "webvpn_base_url": self.webvpn_base_url,
            "use_webvpn": self.use_webvpn,
            "submission_enabled": False,
        }


def load_config(path: Optional[Path] = None) -> AppConfig:
    resolved = path or default_config_path()
    data_dir = resolved.parent
    raw: dict[str, Any] = {}
    if resolved.exists():
        raw = json.loads(resolved.read_text(encoding="utf-8-sig"))
    defaults = AppConfig(path=resolved, data_dir=data_dir)

    return AppConfig(
        path=resolved,
        data_dir=Path(raw.get("data_dir", data_dir)),
        auth_base_url=raw.get("auth_base_url", defaults.auth_base_url),
        bit101_base_url=raw.get("bit101_base_url", defaults.bit101_base_url),
        jwms_base_url=raw.get("jwms_base_url", defaults.jwms_base_url),
        lexue_base_url=raw.get("lexue_base_url", defaults.lexue_base_url),
        papers_base_url=raw.get("papers_base_url", defaults.papers_base_url),
        webvpn_base_url=raw.get("webvpn_base_url", defaults.webvpn_base_url),
        use_webvpn=bool(raw.get("use_webvpn", False)),
    )
