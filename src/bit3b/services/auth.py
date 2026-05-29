from __future__ import annotations

from ..bit101_auth import Bit101Login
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

    def login_bit101(self, username: str, password: str, *, remember_password: bool = False) -> ResultEnvelope:
        result = Bit101Login(self.config).login(username=username, password=password)
        session = SessionStore.load(self.config)
        session.set_header("fake-cookie", result.fake_cookie)
        session.save()
        CredentialStore(self.config).save_bit101(
            username=username,
            password=password if remember_password else None,
        )
        return ResultEnvelope.success(
            {
                "authenticated": True,
                "target": "bit101",
                "session_file": str(self.config.session_file),
                "stored_header": "fake-cookie",
                "mode": result.mode,
                "remembered_username": True,
                "remembered_password": remember_password,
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

    def refresh_bit101(self) -> ResultEnvelope:
        credentials = CredentialStore(self.config).get_bit101()
        if credentials is None:
            raise Bit3bError(
                "CREDENTIALS_REQUIRED",
                "No remembered BIT101 username is available.",
                "Run auth login-bit101 --username YOUR_ID --remember-password once.",
            )
        password = CredentialStore(self.config).get_bit101_password(credentials.username)
        if password is None:
            raise Bit3bError(
                "PASSWORD_REQUIRED",
                "No remembered BIT101 password is available.",
                "Run auth login-bit101 --username YOUR_ID --remember-password once, or login interactively.",
            )
        return self.login_bit101(credentials.username, password, remember_password=True)

    def credentials_status(self) -> ResultEnvelope:
        store = CredentialStore(self.config)
        lexue = store.get_lexue()
        bit101 = store.get_bit101()
        return ResultEnvelope.success(
            {
                "lexue": _credential_status(lexue),
                "bit101": _credential_status(bit101),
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

    def credentials_setup_bit101(self, username: str, password: str) -> ResultEnvelope:
        CredentialStore(self.config).save_bit101(username=username, password=password)
        return ResultEnvelope.success(
            {
                "bit101": {
                    "username": username,
                    "has_password": True,
                    "password_store": "keyring",
                },
                "plaintext_password_stored": False,
            }
        )

    def credentials_clear(self) -> ResultEnvelope:
        cleared = CredentialStore(self.config).delete_all()
        return ResultEnvelope.success({"cleared": cleared})


def _credential_status(credentials):
    if credentials is None:
        return None
    return {
        "username": credentials.username,
        "has_password": credentials.has_password,
    }
