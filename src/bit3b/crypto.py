from __future__ import annotations

from base64 import b64decode, b64encode

from .errors import LoginUnsupportedError


def encrypt_linkid_password(password: str, croypto: str) -> str:
    try:
        from Crypto.Cipher import AES
        from Crypto.Cipher import DES
    except ImportError as exc:
        raise LoginUnsupportedError(
            "Direct SSO login requires password encryption. Install it with: python -m pip install pycryptodome"
        ) from exc

    try:
        key = b64decode(croypto)
    except Exception as exc:
        raise LoginUnsupportedError("The SSO password encryption key is not valid base64.") from exc

    if len(key) == 8:
        cipher = DES.new(key, DES.MODE_ECB)
        block_size = DES.block_size
    elif len(key) in {16, 24, 32}:
        cipher = AES.new(key, AES.MODE_ECB)
        block_size = AES.block_size
    else:
        raise LoginUnsupportedError(
            f"Unsupported SSO password encryption key length: {len(key)} bytes."
        )

    padded = _pkcs7_pad(password.encode("utf-8"), block_size)
    return b64encode(cipher.encrypt(padded)).decode("ascii")


def _pkcs7_pad(data: bytes, block_size: int) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len]) * pad_len
