from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

import keyring

from .config import AppConfig
from .errors import Bit3bError


SERVICE_NAME = "bit3b"
LEXUE_KEY = "lexue"
BIT101_KEY = "bit101"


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
        self._save_target(LEXUE_KEY, username, password)

    def save_bit101(self, username: str, password: Optional[str] = None) -> None:
        self._save_target(BIT101_KEY, username, password)

    def _save_target(self, target: str, username: str, password: Optional[str] = None) -> None:
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        raw = self._read_metadata()
        raw[target] = {"username": username}
        self.metadata_file.write_text(
            json.dumps(raw, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if password is not None:
            try:
                keyring.set_password(SERVICE_NAME, self._key(target, username), password)
            except Exception as exc:
                raise Bit3bError(
                    "CREDENTIAL_STORE_FAILED",
                    "Could not store the password in the system keyring.",
                    str(exc),
                ) from exc

    def get_lexue(self) -> Optional[StoredCredential]:
        return self._get_target(LEXUE_KEY)

    def get_bit101(self) -> Optional[StoredCredential]:
        return self._get_target(BIT101_KEY)

    def _get_target(self, target: str) -> Optional[StoredCredential]:
        username = self._username(target)
        if not username:
            return None
        return StoredCredential(
            username=username,
            has_password=self._get_password(target, username) is not None,
        )

    def get_lexue_password(self, username: Optional[str] = None) -> Optional[str]:
        username = username or self._username(LEXUE_KEY)
        return self._get_password(LEXUE_KEY, username)

    def get_bit101_password(self, username: Optional[str] = None) -> Optional[str]:
        username = username or self._username(BIT101_KEY)
        return self._get_password(BIT101_KEY, username)

    def _get_password(self, target: str, username: Optional[str]) -> Optional[str]:
        if not username:
            return None
        try:
            return keyring.get_password(SERVICE_NAME, self._key(target, username))
        except Exception:
            return None

    def delete_lexue(self) -> None:
        self._delete_target(LEXUE_KEY)

    def delete_bit101(self) -> None:
        self._delete_target(BIT101_KEY)

    def delete_all(self) -> list[str]:
        cleared = []
        for target in (LEXUE_KEY, BIT101_KEY):
            if self._delete_target(target):
                cleared.append(target)
        return cleared

    def _delete_target(self, target: str) -> bool:
        username = self._username(target)
        if username:
            try:
                keyring.delete_password(SERVICE_NAME, self._key(target, username))
            except Exception:
                pass
        raw = self._read_metadata()
        existed = target in raw
        raw.pop(target, None)
        if self.metadata_file.exists():
            if raw:
                self.metadata_file.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
            else:
                self.metadata_file.unlink()
        return existed or bool(username)

    def _username(self, target: str) -> Optional[str]:
        value = self._target_metadata(target).get("username")
        return str(value) if value else None

    def _target_metadata(self, target: str) -> dict[str, object]:
        value = self._read_metadata().get(target)
        return value if isinstance(value, dict) else {}

    def _read_metadata(self) -> dict[str, object]:
        if not self.metadata_file.exists():
            return {}
        raw = json.loads(self.metadata_file.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}

    @staticmethod
    def _key(target: str, username: str) -> str:
        return f"{target}:{username}"
