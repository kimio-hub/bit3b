import hashlib

import httpx

from bit3b.bit101_auth import Bit101Login, _md5_hex
from bit3b.config import AppConfig


def test_md5_hex_matches_bit101_password_contract():
    assert _md5_hex("secret") == hashlib.md5(b"secret").hexdigest()


def test_bit101_login_uses_direct_login_when_account_exists(tmp_path):
    requests = []

    def handler(request):
        requests.append(request)
        assert request.url.path == "/user/login"
        payload = request.read().decode("utf-8")
        assert "student" in payload
        assert _md5_hex("secret") in payload
        return httpx.Response(200, json={"fake_cookie": "fake-token"})

    login = Bit101Login(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    result = login.login("student", "secret", transport=httpx.MockTransport(handler))

    assert result.fake_cookie == "fake-token"
    assert result.mode == "login"
    assert len(requests) == 1


def test_bit101_login_falls_back_to_webvpn_register(tmp_path, monkeypatch):
    def fake_encrypt(password, salt):
        assert password == "secret"
        assert salt == "salt"
        return "encrypted"

    monkeypatch.setattr("bit3b.bit101_auth.encrypt_linkid_password", fake_encrypt)
    paths = []

    def handler(request):
        paths.append(request.url.path)
        if request.url.path == "/user/login":
            return httpx.Response(500, json={"msg": "not registered"})
        if request.url.path == "/user/webvpn_verify_init":
            return httpx.Response(200, json={"salt": "salt", "execution": "exec", "cookie": "cookie", "captcha": ""})
        if request.url.path == "/user/webvpn_verify":
            body = request.read().decode("utf-8")
            assert "encrypted" in body
            return httpx.Response(200, json={"token": "verify-token", "code": "123456"})
        if request.url.path == "/user/register":
            body = request.read().decode("utf-8")
            assert _md5_hex("secret") in body
            assert "true" in body.lower()
            return httpx.Response(200, json={"fake_cookie": "registered-token"})
        raise AssertionError(f"unexpected path: {request.url.path}")

    login = Bit101Login(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    result = login.login("student", "secret", transport=httpx.MockTransport(handler))

    assert result.fake_cookie == "registered-token"
    assert result.mode == "webvpn_register"
    assert paths == ["/user/login", "/user/webvpn_verify_init", "/user/webvpn_verify", "/user/register"]
