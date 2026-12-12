"""G08 crypto core: RSA-PSS with SHA-256 for checking software update files.

Every cryptographic operation here is a call into the pyca "cryptography"
library. Nothing is implemented by hand.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

KEY_SIZE = 2048
PUBLIC_EXPONENT = 65537
SALT_LENGTH = 32  # bytes, same as the SHA-256 output size

# Same text as `make-update` in g08_update_signing.py, so the web app and the CLI
# produce the same file and the same SHA-256.
DEFAULT_UPDATE_TEXT = (
    "=== CampusDesk Client - Software Update (FAKE TEST FILE) ===\n"
    "Product   : CampusDesk Client\n"
    "Version   : 1.2.0\n"
    "Released  : 2026-12-15\n"
    "Publisher : Faculty IT Team (fictional)\n"
    "Changes   :\n"
    "  - Fix login screen crash\n"
    "  - Add dark mode\n"
    "install_command = copy campusdesk_v1.2.exe to C:\\Program Files\\CampusDesk\n"
)
OLD_UPDATE_TEXT = (
    "=== CampusDesk Client - Software Update (FAKE TEST FILE) ===\n"
    "Product   : CampusDesk Client\n"
    "Version   : 1.1.0\n"
    "Released  : 2026-09-01\n"
    "Publisher : Faculty IT Team (fictional)\n"
    "Changes   :\n"
    "  - First release of room booking\n"
    "  - Known bug: login session never expires\n"
    "install_command = copy campusdesk_v1.1.exe to C:\\Program Files\\CampusDesk\n"
)
MALICIOUS_UPDATE_TEXT = (
    "=== CampusDesk Client - Software Update (FAKE TEST FILE) ===\n"
    "Product   : CampusDesk Client\n"
    "Version   : 1.2.1\n"
    "Released  : 2026-12-16\n"
    "Publisher : Faculty IT Team (fictional)\n"
    "Changes   :\n"
    "  - [ATTACKER] harmless placeholder for a malware payload\n"
    "install_command = copy not_really_malware.exe to C:\\Program Files\\CampusDesk\n"
)


def pss_padding() -> padding.PSS:
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=SALT_LENGTH)


def sha256(data: bytes) -> bytes:
    digest = hashes.Hash(hashes.SHA256())
    digest.update(data)
    return digest.finalize()


def generate_keypair() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=PUBLIC_EXPONENT, key_size=KEY_SIZE)


def private_pem(key: rsa.RSAPrivateKey) -> bytes:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def public_pem(key: rsa.RSAPublicKey) -> bytes:
    return key.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )


def load_private(pem: bytes) -> rsa.RSAPrivateKey:
    return serialization.load_pem_private_key(pem, password=None)


def load_public(pem: bytes) -> rsa.RSAPublicKey:
    return serialization.load_pem_public_key(pem)


def fingerprint(public_key: rsa.RSAPublicKey) -> str:
    """SHA-256 of the DER-encoded SubjectPublicKeyInfo, as hex."""
    der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return sha256(der).hex()


def key_info(public_key: rsa.RSAPublicKey) -> dict:
    numbers = public_key.public_numbers()
    return {
        "key_size": public_key.key_size,
        "e": numbers.e,
        "n_start": format(numbers.n, "x")[:48],
        "fingerprint": fingerprint(public_key),
    }


def sign(private_key: rsa.RSAPrivateKey, data: bytes) -> bytes:
    return private_key.sign(data, pss_padding(), hashes.SHA256())


@dataclass
class VerifyResult:
    valid: bool
    exception: Optional[str] = None  # fully qualified name of the raised exception


def verify(public_key: rsa.RSAPublicKey, data: bytes, signature: bytes) -> VerifyResult:
    try:
        public_key.verify(signature, data, pss_padding(), hashes.SHA256())
    except InvalidSignature as exc:
        return VerifyResult(False, f"{type(exc).__module__}.{type(exc).__name__}")
    return VerifyResult(True)


_VERSION_RE = re.compile(rb"^Version\s*:\s*(\d+)\.(\d+)\.(\d+)", re.MULTILINE)


def parse_version(data: bytes) -> Optional[Tuple[int, int, int]]:
    match = _VERSION_RE.search(data)
    return tuple(int(part) for part in match.groups()) if match else None


def version_str(version: Optional[Tuple[int, int, int]]) -> str:
    return ".".join(map(str, version)) if version else "unknown"


def default_tamper_offset(data: bytes) -> int:
    """Offset of the middle digit of the version, so 1.2.0 can become 1.3.0."""
    match = _VERSION_RE.search(data)
    return match.start(2) if match else 0
