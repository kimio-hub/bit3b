from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

import keyring

from .config import AppConfig
from .errors import Bit3bError


SERVICE_NAME = "bit3b"
LEXUE_KEY = "lexue"


@dataclass(frozen=True)
class StoredCredential:
    username: str
    has_password: bool


class CredentialStore:
    def __init__(self, config: AppConfig):
        self.config = config

    @property
    def metadata_file(self):
        return self.config.data_dir / "credentials.json"

    def save_lexue(self, username: str, password: Optional[str] = None) -> None:
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_file.write_text(
            json.dumps({"lexue": {"username": username}}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if password is not None:
            try:
                keyring.set_password(SERVICE_NAME, self._key(LEXUE_KEY, username), password)
            except Exception as exc:
                raise Bit3bError(
                    "CREDENTIAL_STORE_FAILED",
                    "Could not store the password in the system keyring.",
                    str(exc),
                ) from exc

    def get_lexue(self) -> Optional[StoredCredential]:
        username = self._username()
        if not username:
            return None
        return StoredCredential(
            username=username,
            has_password=self.get_lexue_password(username) is not None,
        )

    def get_lexue_password(self, username: Optional[str] = None) -> Optional[str]:
        username = username or self._username()
        if not username:
            return None
        try:
            return keyring.get_password(SERVICE_NAME, self._key(LEXUE_KEY, username))
        except Exception:
            return None

    def delete_lexue(self) -> None:
        username = self._username()
        if username:
            try:
                keyring.delete_password(SERVICE_NAME, self._key(LEXUE_KEY, username))
            except Exception:
                pass
        if self.metadata_file.exists():
            self.metadata_file.unlink()

    def _username(self) -> Optional[str]:
        if not self.metadata_file.exists():
            return None
        raw = json.loads(self.metadata_file.read_text(encoding="utf-8"))
        value = raw.get("lexue", {}).get("username")
        return str(value) if value else None

    @staticmethod
    def _key(target: str, username: str) -> str:
        return f"{target}:{username}"
