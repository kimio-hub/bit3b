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
