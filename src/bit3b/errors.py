from __future__ import annotations

from typing import Optional


class Bit3bError(Exception):
    def __init__(self, code: str, message: str, hint: Optional[str] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.hint = hint


class AuthRequiredError(Bit3bError):
    def __init__(self):
        super().__init__(
            "AUTH_REQUIRED",
            "No local authenticated session is available.",
            "Import a WebVPN cookie with bit3b auth import-header webvpn-cookie VALUE.",
        )


class NotImplementedAdapterError(Bit3bError):
    def __init__(self, area: str):
        super().__init__(
            "ADAPTER_NOT_IMPLEMENTED",
            f"{area} adapter is not implemented yet.",
            "This MVP has the CLI and output contract in place; wire the live school endpoint next.",
        )


class HttpRequestError(Bit3bError):
    def __init__(self, status_code: int, url: str, body_excerpt: str | None = None):
        self.status_code = status_code
        self.url = url
        self.body_excerpt = body_excerpt
        hint = body_excerpt[:300] if body_excerpt else None
        super().__init__(
            "HTTP_REQUEST_FAILED",
            f"GET {url} failed with HTTP {status_code}.",
            hint,
        )


class NetworkRequestError(Bit3bError):
    def __init__(self, url: str, detail: str):
        self.url = url
        super().__init__(
            "NETWORK_REQUEST_FAILED",
            f"Could not reach {url}.",
            f"{detail} Check campus network access, proxy settings, and login/session state.",
        )


class Bit101AuthRequiredError(Bit3bError):
    def __init__(self):
        super().__init__(
            "BIT101_AUTH_REQUIRED",
            "BIT101 rejected the request because fake-cookie is missing or expired.",
            "Run: python bit3b.py auth login-bit101 --username YOUR_ID. Manual fallback: python bit3b.py auth setup-bit101 --fake-cookie \"VALUE\"",
        )


class WebvpnCookieRequiredError(Bit3bError):
    def __init__(self):
        super().__init__(
            "WEBVPN_COOKIE_REQUIRED",
            "This school-affairs endpoint needs a valid webvpn-cookie header.",
            "Log in to BIT WebVPN, copy the request Cookie value, then run: python bit3b.py auth import-header webvpn-cookie \"VALUE\"",
        )


class CampusNetworkRequiredError(Bit3bError):
    def __init__(self, detail: Optional[str] = None):
        super().__init__(
            "CAMPUS_NETWORK_REQUIRED",
            "请在校园网环境下访问网站",
            detail,
        )


class ResponseParseError(Bit3bError):
    def __init__(self, area: str, detail: str):
        super().__init__(
            "RESPONSE_PARSE_FAILED",
            f"Could not parse {area} response.",
            detail,
        )


class LoginUnsupportedError(Bit3bError):
    def __init__(self, detail: str):
        super().__init__(
            "LOGIN_UNSUPPORTED",
            "The current login page requires an unsupported interactive step.",
            detail,
        )


class LoginFailedError(Bit3bError):
    def __init__(self, detail: str):
        super().__init__(
            "LOGIN_FAILED",
            "Login did not produce an authenticated session.",
            detail,
        )
