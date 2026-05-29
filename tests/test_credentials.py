from bit3b.config import AppConfig
from bit3b.credentials import CredentialStore


def test_credential_store_saves_username_metadata_without_password(tmp_path):
    store = CredentialStore(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))

    store.save_lexue("student")

    credential = store.get_lexue()
    assert credential is not None
    assert credential.username == "student"
    assert credential.has_password is False
    assert "student" in store.metadata_file.read_text(encoding="utf-8")
    assert "password" not in store.metadata_file.read_text(encoding="utf-8")


def test_credential_store_saves_password_in_keyring_only(tmp_path, monkeypatch):
    saved = {}

    def fake_set_password(service, key, password):
        saved[(service, key)] = password

    monkeypatch.setattr("bit3b.credentials.keyring.set_password", fake_set_password)
    store = CredentialStore(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))

    store.save_lexue("student", "secret")

    assert saved[("bit3b", "lexue:student")] == "secret"
    metadata = store.metadata_file.read_text(encoding="utf-8")
    assert "student" in metadata
    assert "secret" not in metadata
