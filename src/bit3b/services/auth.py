from __future__ import annotations

from ..config import AppConfig
from ..authserver import AuthServerLogin
from ..credentials import CredentialStore
from ..errors import Bit3bError
from ..session import SessionStore
from ..schemas import ResultEnvelope, SessionStatus


class AuthService:
    def __init__(self, config: AppConfig):
        self.config = config

    def status(self) -> ResultEnvelope:
        session = SessionStore.load(self.config)
        return ResultEnvelope.success(
            SessionStatus(
                authenticated=session.authenticated,
                session_file=str(self.config.session_file),
                account=session.account,
                expires_at=session.expires_at,
            ).model_dump()
        )

    def logout(self) -> ResultEnvelope:
        session_file = self.config.session_file
        if session_file.exists():
            session_file.unlink()
        return ResultEnvelope.success({"authenticated": False, "session_file": str(session_file)})

    def list_keys(self) -> ResultEnvelope:
        session = SessionStore.load(self.config)
        return ResultEnvelope.success(
            {
                "authenticated": session.authenticated,
                "headers": sorted(session.headers.keys()),
                "cookies": sorted(session.cookies.keys()),
                "session_file": str(self.config.session_file),
            }
        )

    def import_header(self, name: str, value: str) -> ResultEnvelope:
        session = SessionStore.load(self.config)
        session.set_header(name, value)
        session.save()
        return ResultEnvelope.success(
            {
                "authenticated": True,
                "session_file": str(self.config.session_file),
                "imported": name,
            }
        )

    def import_cookie(self, name: str, value: str) -> ResultEnvelope:
        session = SessionStore.load(self.config)
        session.set_cookie(name, value)
        session.save()
        return ResultEnvelope.success(
            {
                "authenticated": True,
                "session_file": str(self.config.session_file),
                "imported": name,
            }
        )

    def setup_bit101(self, fake_cookie: str) -> ResultEnvelope:
        session = SessionStore.load(self.config)
        session.set_header("fake-cookie", fake_cookie)
        session.save()
        return ResultEnvelope.success(
            {
                "authenticated": True,
                "target": "bit101",
                "session_file": str(self.config.session_file),
                "stored_header": "fake-cookie",
                "secret_printed": False,
            }
        )

    def login_lexue(self, username: str, password: str, *, remember_password: bool = False) -> ResultEnvelope:
        result = AuthServerLogin(self.config).login_lexue(username=username, password=password)
        session = SessionStore.load(self.config)
        session.set_header("Cookie", result.cookie_header)
        session.save()
        CredentialStore(self.config).save_lexue(
            username=username,
            password=password if remember_password else None,
        )
        return ResultEnvelope.success(
            {
                "authenticated": True,
                "target": "lexue",
                "final_url": result.final_url,
                "session_file": str(self.config.session_file),
                "stored_header": "Cookie",
                "remembered_username": True,
                "remembered_password": remember_password,
            }
        )

    def snapshot_lexue_login(self, out) -> ResultEnvelope:
        data = AuthServerLogin(self.config).snapshot_lexue_login(out)
        return ResultEnvelope.success(data)

    def refresh_lexue(self) -> ResultEnvelope:
        credentials = CredentialStore(self.config).get_lexue()
        if credentials is None:
            raise Bit3bError(
                "CREDENTIALS_REQUIRED",
                "No remembered Lexue username is available.",
                "Run auth login-lexue --username YOUR_ID first.",
            )
        password = CredentialStore(self.config).get_lexue_password(credentials.username)
        if password is None:
            raise Bit3bError(
                "PASSWORD_REQUIRED",
                "No remembered Lexue password is available.",
                "Run auth login-lexue --username YOUR_ID --remember-password once, or login interactively.",
            )
        return self.login_lexue(credentials.username, password, remember_password=True)

    def credentials_status(self) -> ResultEnvelope:
        credentials = CredentialStore(self.config).get_lexue()
        return ResultEnvelope.success(
            {
                "lexue": None
                if credentials is None
                else {
                    "username": credentials.username,
                    "has_password": credentials.has_password,
                }
            }
        )

    def credentials_setup_lexue(self, username: str, password: str) -> ResultEnvelope:
        CredentialStore(self.config).save_lexue(username=username, password=password)
        return ResultEnvelope.success(
            {
                "lexue": {
                    "username": username,
                    "has_password": True,
                    "password_store": "keyring",
                },
                "plaintext_password_stored": False,
            }
        )

    def credentials_clear(self) -> ResultEnvelope:
        CredentialStore(self.config).delete_lexue()
        return ResultEnvelope.success({"cleared": "lexue"})
