from bit3b.authserver import _guard_supported_login, _is_lexue_url, _looks_authenticated, _parse_login_form
from bit3b.crypto import _pkcs7_pad
from bit3b.errors import LoginUnsupportedError


def test_parse_login_form_detects_common_authserver_fields():
    html = """
    <form action="/authserver/login">
      <input type="hidden" name="execution" value="e1s1" />
      <input type="text" name="username" />
      <input type="password" name="password" />
    </form>
    """

    form = _parse_login_form(html, "https://login.bit.edu.cn/authserver/login")

    assert form is not None
    assert form.action == "https://login.bit.edu.cn/authserver/login"
    assert form.hidden_fields["execution"] == "e1s1"
    assert form.username_name == "username"
    assert form.password_name == "password"


def test_parse_login_form_can_use_form_without_password_type():
    html = """
    <form action="/cas/login">
      <input type="text" name="username" />
      <input type="text" name="password" />
      <button>登录</button>
    </form>
    """

    form = _parse_login_form(html, "https://sso.bit.edu.cn/cas/login")

    assert form is not None
    assert form.username_name == "username"


def test_parse_linkid_fields_from_sso_page():
    html = """
    <p id="current-login-type">UsernamePassword</p>
    <p id="login-croypto">MTIzNDU2Nzg=</p>
    <p id="login-page-flowkey">flow</p>
    <form method="post"><div id="login-username"></div></form>
    """

    form = _parse_login_form(html, "https://sso.bit.edu.cn/cas/login")

    assert form is not None
    assert form.hidden_fields["execution"] == "flow"
    assert form.hidden_fields["croypto"] == "MTIzNDU2Nzg="
    assert form.hidden_fields["type"] == "UsernamePassword"
    assert form.password_crypto == "MTIzNDU2Nzg="


def test_guard_rejects_captcha_login_form():
    html = """
    <form>
      <input type="text" name="username" />
      <input type="password" name="password" />
      <input type="text" name="captcha" />
    </form>
    """
    form = _parse_login_form(html, "https://login.bit.edu.cn/authserver/login")

    try:
        _guard_supported_login(form)
    except LoginUnsupportedError:
        return

    raise AssertionError("captcha form should be unsupported")


def test_lexue_url_check_rejects_sso_login_page():
    assert _is_lexue_url("https://lexue.bit.edu.cn/my/")
    assert not _is_lexue_url("https://sso.bit.edu.cn/cas/login?service=https%3A%2F%2Flexue.bit.edu.cn")


def test_looks_authenticated_rejects_sso_service_parameter():
    assert not _looks_authenticated(
        "https://sso.bit.edu.cn/cas/login?service=https%3A%2F%2Flexue.bit.edu.cn%2Flogin%2Findex.php",
        "",
    )


def test_pkcs7_pad_uses_requested_block_size():
    assert _pkcs7_pad(b"abc", 8) == b"abc\x05\x05\x05\x05\x05"


def test_encrypt_linkid_password_accepts_16_byte_aes_key():
    from bit3b.crypto import encrypt_linkid_password

    encrypted = encrypt_linkid_password("secret", "MTIzNDU2Nzg5MGFiY2RlZg==")

    assert encrypted
    assert encrypted != "secret"
