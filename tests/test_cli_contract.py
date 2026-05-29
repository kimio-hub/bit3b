from typer.testing import CliRunner

from bit3b.cli import app


runner = CliRunner()


def test_doctor_json_reports_submission_disabled():
    result = runner.invoke(app, ["doctor", "--json"])

    assert result.exit_code == 0
    assert '"ok": true' in result.stdout
    assert '"submission_enabled": false' in result.stdout


def test_auth_status_json_without_session_is_ok(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(app, ["auth", "status", "--config", str(config), "--json"])

    assert result.exit_code == 0
    assert '"authenticated": false' in result.stdout


def test_config_accepts_utf8_bom(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('\ufeff{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(app, ["auth", "status", "--config", str(config), "--json"])

    assert result.exit_code == 0
    assert '"authenticated": false' in result.stdout


def test_import_header_marks_session_authenticated(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(
        app,
        ["auth", "import-header", "webvpn-cookie", "test-cookie", "--config", str(config), "--json"],
    )

    assert result.exit_code == 0
    assert '"authenticated": true' in result.stdout
    assert '"imported": "webvpn-cookie"' in result.stdout


def test_import_cookie_marks_session_authenticated(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(
        app,
        ["auth", "import-cookie", "SESSION", "test-cookie", "--config", str(config), "--json"],
    )

    assert result.exit_code == 0
    assert '"authenticated": true' in result.stdout
    assert '"imported": "SESSION"' in result.stdout


def test_auth_list_does_not_print_secret_values(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")
    runner.invoke(app, ["auth", "import-header", "fake-cookie", "secret-value", "--config", str(config)])

    result = runner.invoke(app, ["auth", "list", "--config", str(config), "--json"])

    assert result.exit_code == 0
    assert '"fake-cookie"' in result.stdout
    assert "secret-value" not in result.stdout


def test_setup_bit101_stores_fake_cookie_without_printing_secret(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(
        app,
        ["auth", "setup-bit101", "--fake-cookie", "secret-value", "--config", str(config), "--json"],
    )

    assert result.exit_code == 0
    assert '"target": "bit101"' in result.stdout
    assert '"stored_header": "fake-cookie"' in result.stdout
    assert "secret-value" not in result.stdout

    list_result = runner.invoke(app, ["auth", "list", "--config", str(config), "--json"])
    assert '"fake-cookie"' in list_result.stdout
    assert "secret-value" not in list_result.stdout


def test_login_lexue_accepts_username_option():
    result = runner.invoke(app, ["auth", "login-lexue", "--username", "u", "--help"])

    assert result.exit_code == 0


def test_login_bit101_accepts_username_and_remember_options():
    result = runner.invoke(app, ["auth", "login-bit101", "--username", "u", "--help"])

    assert result.exit_code == 0
    assert "--remember-password" in result.stdout


def test_credentials_status_command_exists(tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"data_dir": "' + str(tmp_path).replace("\\", "\\\\") + '"}', encoding="utf-8")

    result = runner.invoke(app, ["credentials", "status", "--config", str(config), "--json"])

    assert result.exit_code == 0
    assert '"lexue": null' in result.stdout


def test_credentials_setup_lexue_command_exists():
    result = runner.invoke(app, ["credentials", "setup-lexue", "--username", "u", "--help"])

    assert result.exit_code == 0
    assert "--password" in result.stdout


def test_credentials_setup_bit101_command_exists():
    result = runner.invoke(app, ["credentials", "setup-bit101", "--username", "u", "--help"])

    assert result.exit_code == 0
    assert "--password" in result.stdout


def test_refresh_bit101_command_exists():
    result = runner.invoke(app, ["auth", "refresh-bit101", "--help"])

    assert result.exit_code == 0


def test_unimplemented_adapter_returns_structured_error():
    result = runner.invoke(app, ["exams", "--json"])

    assert result.exit_code == 1
    assert '"ok": false' in result.stdout
    assert '"code": "ADAPTER_NOT_IMPLEMENTED"' in result.stdout


def test_lexue_has_no_submit_command():
    result = runner.invoke(app, ["lexue", "submit", "--help"])

    assert result.exit_code != 0


def test_lexue_inspect_accepts_course_option():
    result = runner.invoke(app, ["lexue", "inspect", "--course", "18183", "--help"])

    assert result.exit_code == 0


def test_sync_command_exists():
    result = runner.invoke(app, ["sync", "--help"])

    assert result.exit_code == 0
    assert "--out" in result.stdout


def test_lexue_download_course_has_safety_options():
    result = runner.invoke(app, ["lexue", "download-course", "--help"])

    assert result.exit_code == 0
    assert "--dry-run" in result.stdout
    assert "--skip-existing" in result.stdout
    assert "--overwrite" in result.stdout


def test_papers_commands_exist():
    result = runner.invoke(app, ["papers", "search", "--help"])

    assert result.exit_code == 0
    assert "--delay" in result.stdout
    assert "--keyword" in result.stdout
    assert "--dry-run" not in result.stdout


def test_papers_download_has_read_only_safety_options():
    result = runner.invoke(app, ["papers", "download", "--help"])

    assert result.exit_code == 0
    assert "--dry-run" in result.stdout
    assert "--skip-existing" in result.stdout
    assert "--delay" in result.stdout
