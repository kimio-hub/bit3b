from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import urljoin

import httpx

from .config import AppConfig
from .crypto import encrypt_linkid_password
from .errors import Bit3bError, LoginFailedError


@dataclass(frozen=True)
class Bit101LoginResult:
    fake_cookie: str
    mode: str


class Bit101Login:
    def __init__(self, config: AppConfig):
        self.config = config
        self.base_url = config.bit101_base_url.rstrip("/") + "/"

    def login(self, username: str, password: str, *, transport: Optional[httpx.BaseTransport] = None) -> Bit101LoginResult:
        md5_password = _md5_hex(password)
        with httpx.Client(follow_redirects=True, timeout=30, transport=transport) as client:
            try:
                direct = self._post_json(client, "user/login", {"sid": username, "password": md5_password})
            except Bit3bError:
                direct = {}
            fake_cookie = _fake_cookie(direct)
            if fake_cookie:
                return Bit101LoginResult(fake_cookie=fake_cookie, mode="login")

            init = self._post_json(client, "user/webvpn_verify_init", {"sid": username})
            encrypted_password = encrypt_linkid_password(password, _required(init, "salt"))
            verify = self._post_json(
                client,
                "user/webvpn_verify",
                {
                    "sid": username,
                    "salt": _required(init, "salt"),
                    "password": encrypted_password,
                    "execution": _required(init, "execution"),
                    "cookie": _required(init, "cookie"),
                    "captcha": _text(init.get("captcha")),
                },
            )
            register = self._post_json(
                client,
                "user/register",
                {
                    "password": md5_password,
                    "token": _required(verify, "token"),
                    "code": _required(verify, "code"),
                    "login_mode": True,
                },
            )
            fake_cookie = _fake_cookie(register)
            if fake_cookie:
                return Bit101LoginResult(fake_cookie=fake_cookie, mode="webvpn_register")

        raise LoginFailedError("BIT101 login did not return fake_cookie.")

    def _post_json(self, client: httpx.Client, path: str, payload: dict[str, object]) -> dict[str, Any]:
        url = urljoin(self.base_url, path)
        try:
            response = client.post(url, json=payload)
        except httpx.HTTPError as exc:
            raise LoginFailedError(f"BIT101 login request failed: {exc}") from exc

        data = _json_object(response)
        if response.status_code >= 400:
            raise LoginFailedError(_message(data) or f"BIT101 login returned HTTP {response.status_code}.")
        return data


def _md5_hex(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def _json_object(response: httpx.Response) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError as exc:
        raise LoginFailedError("BIT101 login response was not JSON.") from exc
    if not isinstance(data, dict):
        raise LoginFailedError("BIT101 login response was not a JSON object.")
    return data


def _fake_cookie(data: dict[str, Any]) -> Optional[str]:
    for key in ("fake_cookie", "fakeCookie"):
        value = data.get(key)
        if value:
            return str(value)
    nested = data.get("data")
    if isinstance(nested, dict):
        return _fake_cookie(nested)
    return None


def _required(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if value in (None, ""):
        nested = data.get("data")
        if isinstance(nested, dict):
            value = nested.get(key)
    if value in (None, ""):
        raise LoginFailedError(f"BIT101 login response did not include {key}.")
    return str(value)


def _message(data: dict[str, Any]) -> Optional[str]:
    value = data.get("msg") or data.get("message") or data.get("error")
    return str(value) if value else None


def _text(value: Any) -> str:
    return "" if value in (None, "") else str(value)
