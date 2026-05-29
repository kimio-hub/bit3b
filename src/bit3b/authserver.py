from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from .config import AppConfig
from .crypto import encrypt_linkid_password
from .errors import LoginFailedError, LoginUnsupportedError


@dataclass(frozen=True)
class LoginResult:
    final_url: str
    cookie_header: str


class AuthServerLogin:
    def __init__(self, config: AppConfig):
        self.config = config

    def login_lexue(self, username: str, password: str) -> LoginResult:
        with httpx.Client(follow_redirects=True, timeout=30) as client:
            login_page = client.get(f"{self.config.lexue_base_url.rstrip('/')}/my/")
            form = _parse_login_form(login_page.text, str(login_page.url))
            if form is None:
                if _looks_authenticated(str(login_page.url), login_page.text):
                    cookie_header = _cookie_header(client)
                    return LoginResult(final_url=str(login_page.url), cookie_header=cookie_header)
                raise LoginFailedError("Could not find a login form after opening Lexue.")

            _guard_supported_login(form)
            password_value = password
            if form.password_crypto:
                password_value = encrypt_linkid_password(password, form.password_crypto)

            payload = dict(form.hidden_fields)
            payload.update(
                {
                    form.username_name: username,
                    form.password_name: password_value,
                }
            )
            payload.setdefault("_eventId", "submit")
            payload.setdefault("submit", "登录")

            response = client.post(form.action, data=payload, headers={"Referer": str(login_page.url)})
            if _login_page_still_visible(str(response.url), response.text):
                raise LoginFailedError(_login_error_text(response.text))

            cookie_header = _cookie_header(client)
            if not cookie_header:
                raise LoginFailedError("No cookies were set by the login flow.")

            check = client.get(f"{self.config.lexue_base_url.rstrip('/')}/my/")
            if _login_page_still_visible(str(check.url), check.text) or not _is_lexue_url(str(check.url)):
                raise LoginFailedError(
                    f"Credentials were posted, but Lexue was not reached. Final URL: {check.url}"
                )

            return LoginResult(final_url=str(check.url), cookie_header=cookie_header)

    def snapshot_lexue_login(self, out: Path) -> dict[str, str]:
        out.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(follow_redirects=True, timeout=30) as client:
            response = client.get(f"{self.config.lexue_base_url.rstrip('/')}/my/")
            out.write_text(response.text, encoding="utf-8")
            return {
                "url": str(response.url),
                "path": str(out),
                "content_type": response.headers.get("content-type", ""),
            }


@dataclass(frozen=True)
class LoginForm:
    action: str
    hidden_fields: dict[str, str]
    username_name: str
    password_name: str
    input_names: list[str]
    password_crypto: Optional[str] = None


def _parse_login_form(html: str, page_url: str) -> Optional[LoginForm]:
    soup = BeautifulSoup(html, "html.parser")
    password_input = soup.find("input", attrs={"type": "password"})
    forms = soup.find_all("form")
    if password_input is None and not forms:
        return None

    form = password_input.find_parent("form") if password_input is not None else _best_login_form(forms)
    if form is None:
        return None

    action = urljoin(page_url, form.get("action") or page_url)
    inputs = form.find_all("input")
    hidden_fields: dict[str, str] = {}
    input_names: list[str] = []
    username_name: Optional[str] = None
    password_name: Optional[str] = None

    for input_el in inputs:
        name = input_el.get("name")
        if not name:
            continue
        input_names.append(name)
        input_type = (input_el.get("type") or "text").lower()
        value = input_el.get("value") or ""
        if input_type == "hidden":
            hidden_fields[name] = value
        elif input_type == "password" and password_name is None:
            password_name = name
        elif input_type in {"text", "email"} and username_name is None:
            username_name = name

    username_name = username_name or "username"
    password_name = password_name or "password"
    linkid_fields = _linkid_hidden_fields(soup)
    hidden_fields.update(linkid_fields)
    return LoginForm(
        action=action,
        hidden_fields=hidden_fields,
        username_name=username_name,
        password_name=password_name,
        input_names=input_names,
        password_crypto=linkid_fields.get("croypto"),
    )


def _guard_supported_login(form: LoginForm) -> None:
    names = {name.lower() for name in form.input_names}
    if any("captcha" in name or "verify" in name or "code" == name for name in names):
        raise LoginUnsupportedError("The login form appears to require a captcha or verification code.")
    if "pwdencryptsalt" in names or "encryptsalt" in names:
        raise LoginUnsupportedError("The login form appears to require front-end password encryption.")


def _best_login_form(forms):
    for form in forms:
        text = " ".join(form.get_text(" ", strip=True).split()).lower()
        names = {input_el.get("name", "").lower() for input_el in form.find_all("input")}
        if {"username", "password"} & names or "登录" in text or "login" in text:
            return form
    return forms[0] if forms else None


def _linkid_hidden_fields(soup: BeautifulSoup) -> dict[str, str]:
    fields: dict[str, str] = {}
    flowkey = _id_text(soup, "login-page-flowkey")
    croypto = _id_text(soup, "login-croypto")
    login_type = _id_text(soup, "current-login-type") or "UsernamePassword"
    if flowkey:
        fields["execution"] = flowkey
    if croypto:
        fields["croypto"] = croypto
    if flowkey or croypto:
        fields["type"] = login_type
        fields["geolocation"] = ""
        fields["captcha_code"] = ""
    return fields


def _id_text(soup: BeautifulSoup, element_id: str) -> Optional[str]:
    node = soup.find(id=element_id)
    if node is None:
        return None
    text = node.get_text("", strip=True)
    return text or None


def _cookie_header(client: httpx.Client) -> str:
    return "; ".join(f"{cookie.name}={cookie.value}" for cookie in client.cookies.jar)


def _looks_authenticated(url: str, html: str) -> bool:
    lower = (url + "\n" + html[:2000]).lower()
    return _is_lexue_url(url) and "authserver/login" not in lower and "type=\"password\"" not in lower


def _login_page_still_visible(url: str, html: str) -> bool:
    lower = (url + "\n" + html[:3000]).lower()
    return "authserver/login" in lower or "sso.bit.edu.cn/cas/login" in lower or "type=\"password\"" in lower


def _is_lexue_url(url: str) -> bool:
    return urlparse(url).hostname == "lexue.bit.edu.cn"


def _login_error_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for selector in (".auth_error", ".error", "#msg", ".alert", ".login-error"):
        node = soup.select_one(selector)
        if node:
            text = " ".join(node.get_text(" ", strip=True).split())
            if text:
                return text[:300]
    return "The login page was returned again. Check username/password or whether captcha/2FA is required."
