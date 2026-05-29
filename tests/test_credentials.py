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


def test_credential_store_keeps_lexue_and_bit101_metadata(tmp_path, monkeypatch):
    saved = {}

    def fake_set_password(service, key, password):
        saved[(service, key)] = password

    def fake_get_password(service, key):
        return saved.get((service, key))

    monkeypatch.setattr("bit3b.credentials.keyring.set_password", fake_set_password)
    monkeypatch.setattr("bit3b.credentials.keyring.get_password", fake_get_password)
    store = CredentialStore(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))

    store.save_lexue("lexue-user", "lexue-secret")
    store.save_bit101("bit101-user", "bit101-secret")

    assert store.get_lexue().username == "lexue-user"
    assert store.get_lexue().has_password is True
    assert store.get_bit101().username == "bit101-user"
    assert store.get_bit101().has_password is True
    metadata = store.metadata_file.read_text(encoding="utf-8")
    assert "lexue-secret" not in metadata
    assert "bit101-secret" not in metadata


def test_credential_store_delete_all_clears_lexue_and_bit101(tmp_path, monkeypatch):
    saved = {}
    deleted = []

    def fake_set_password(service, key, password):
        saved[(service, key)] = password

    def fake_get_password(service, key):
        return saved.get((service, key))

    def fake_delete_password(service, key):
        deleted.append((service, key))
        saved.pop((service, key), None)

    monkeypatch.setattr("bit3b.credentials.keyring.set_password", fake_set_password)
    monkeypatch.setattr("bit3b.credentials.keyring.get_password", fake_get_password)
    monkeypatch.setattr("bit3b.credentials.keyring.delete_password", fake_delete_password)
    store = CredentialStore(AppConfig(path=tmp_path / "config.json", data_dir=tmp_path))
    store.save_lexue("lexue-user", "lexue-secret")
    store.save_bit101("bit101-user", "bit101-secret")

    cleared = store.delete_all()

    assert cleared == ["lexue", "bit101"]
    assert store.get_lexue() is None
    assert store.get_bit101() is None
    assert not store.metadata_file.exists()
    assert ("bit3b", "lexue:lexue-user") in deleted
    assert ("bit3b", "bit101:bit101-user") in deleted
