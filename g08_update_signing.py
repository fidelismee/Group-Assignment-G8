"""
WIC3002 Group Assignment - G08
RSA-PSS with SHA-256: Checking Software Update Files

All data and keys made by this script are FAKE classroom test data.

Commands (run one per video step):
  python g08_update_signing.py info
  python g08_update_signing.py make-update
  python g08_update_signing.py keygen publisher
  python g08_update_signing.py keygen attacker
  python g08_update_signing.py sign update_v1.2.bin
  python g08_update_signing.py verify update_v1.2.bin update_v1.2.bin.sig publisher_public.pem
  python g08_update_signing.py tamper update_v1.2.bin update_v1.2_tampered.bin
  python g08_update_signing.py verify update_v1.2_tampered.bin update_v1.2.bin.sig publisher_public.pem
  python g08_update_signing.py verify update_v1.2.bin update_v1.2.bin.sig attacker_public.pem
  python g08_update_signing.py sign update_v1.2.bin update_v1.2.bin.sig2   (extra: PSS is randomised)
"""

import hashlib
import platform
import sys

import cryptography
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

KEY_SIZE = 2048
PUBLIC_EXPONENT = 65537


def pss_padding():
    # PSS with MGF1-SHA-256 and a 32-byte random salt (same size as the SHA-256 hash).
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def line(title=""):
    print("=" * 64)
    if title:
        print(title)
        print("=" * 64)


def cmd_info():
    line("TOOL AND SETTINGS")
    print(f"Python version        : {platform.python_version()}")
    print(f"cryptography version  : {cryptography.__version__}")
    print(f"Signature scheme      : RSA-PSS (RFC 8017)")
    print(f"Hash function         : SHA-256")
    print(f"MGF                   : MGF1 with SHA-256")
    print(f"Salt length           : 32 bytes (random for each signature)")
    print(f"RSA key size          : {KEY_SIZE} bits")
    print(f"RSA public exponent e : {PUBLIC_EXPONENT}")


def cmd_make_update():
    content = (
        "=== CampusDesk Client - Software Update (FAKE TEST FILE) ===\n"
        "Product   : CampusDesk Client\n"
        "Version   : 1.2.0\n"
        "Released  : 2026-12-15\n"
        "Publisher : Faculty IT Team (fictional)\n"
        "Changes   :\n"
        "  - Fix login screen crash\n"
        "  - Add dark mode\n"
        "install_command = copy campusdesk_v1.2.exe to C:\\Program Files\\CampusDesk\n"
    ).encode()
    with open("update_v1.2.bin", "wb") as f:
        f.write(content)
    line("FAKE UPDATE FILE CREATED: update_v1.2.bin")
    print(content.decode())
    print(f"Size    : {len(content)} bytes")
    print(f"SHA-256 : {sha256_hex(content)}")


def cmd_keygen(owner: str):
    private_key = rsa.generate_private_key(public_exponent=PUBLIC_EXPONENT, key_size=KEY_SIZE)
    public_key = private_key.public_key()
    with open(f"{owner}_private.pem", "wb") as f:
        f.write(private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),  # classroom test key only
        ))
    pub_pem = public_key.public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    with open(f"{owner}_public.pem", "wb") as f:
        f.write(pub_pem)
    numbers = public_key.public_numbers()
    line(f"RSA KEY PAIR CREATED FOR: {owner}")
    print(f"Private key file : {owner}_private.pem  (keep secret)")
    print(f"Public key file  : {owner}_public.pem   (give to devices)")
    print(f"Key size         : {public_key.key_size} bits")
    print(f"Public exponent e: {numbers.e}")
    print(f"Modulus n (start): {hex(numbers.n)[:42]}...")
    print(f"Public key fingerprint (SHA-256 of PEM): {sha256_hex(pub_pem)[:32]}...")


def load_private(owner="publisher"):
    with open(f"{owner}_private.pem", "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def load_public(path):
    with open(path, "rb") as f:
        data = f.read()
    return serialization.load_pem_public_key(data), data


def cmd_sign(file_path: str, sig_path: str = None):
    sig_path = sig_path or file_path + ".sig"
    with open(file_path, "rb") as f:
        data = f.read()
    private_key = load_private("publisher")
    signature = private_key.sign(data, pss_padding(), hashes.SHA256())
    with open(sig_path, "wb") as f:
        f.write(signature)
    line("SIGN (publisher uses PRIVATE key)")
    print(f"File            : {file_path}")
    print(f"SHA-256 of file : {sha256_hex(data)}")
    print(f"Signature file  : {sig_path}")
    print(f"Signature length: {len(signature)} bytes ({len(signature) * 8} bits)")
    print(f"Signature (start): {signature.hex()[:64]}...")


def cmd_verify(file_path: str, sig_path: str, pub_path: str):
    with open(file_path, "rb") as f:
        data = f.read()
    with open(sig_path, "rb") as f:
        signature = f.read()
    public_key, pub_pem = load_public(pub_path)
    line("VERIFY (device uses PUBLIC key)")
    print(f"File            : {file_path}")
    print(f"SHA-256 of file : {sha256_hex(data)}")
    print(f"Signature file  : {sig_path}")
    print(f"Public key      : {pub_path}  (fingerprint {sha256_hex(pub_pem)[:32]}...)")
    try:
        public_key.verify(signature, data, pss_padding(), hashes.SHA256())
        print("RESULT          : VALID - signature is correct. Device ACCEPTS the update.")
    except InvalidSignature as e:
        print(f"RESULT          : INVALID - {type(e).__module__}.{type(e).__name__} raised.")
        print("                  Device REJECTS the update.")


def cmd_tamper(src: str, dst: str, offset: int = None):
    with open(src, "rb") as f:
        data = bytearray(f.read())
    if offset is None:
        # Change the minor version "1.2.0" -> "1.3.0" (one byte).
        offset = data.find(b"1.2.0") + 2
    old = data[offset]
    data[offset] = ord("3") if old == ord("2") else old ^ 0x01
    with open(dst, "wb") as f:
        f.write(data)
    line("TAMPER (attacker changes ONE byte)")
    print(f"Source file     : {src}")
    print(f"New file        : {dst}")
    print(f"Byte offset     : {offset}")
    print(f"Old byte        : 0x{old:02x} ('{chr(old)}')")
    print(f"New byte        : 0x{data[offset]:02x} ('{chr(data[offset])}')")
    with open(src, "rb") as f:
        print(f"SHA-256 original: {sha256_hex(f.read())}")
    print(f"SHA-256 changed : {sha256_hex(bytes(data))}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    cmd, args = argv[1], argv[2:]
    if cmd == "info":
        cmd_info()
    elif cmd == "make-update":
        cmd_make_update()
    elif cmd == "keygen":
        cmd_keygen(args[0])
    elif cmd == "sign":
        cmd_sign(*args)
    elif cmd == "verify":
        cmd_verify(*args)
    elif cmd == "tamper":
        cmd_tamper(args[0], args[1], int(args[2]) if len(args) > 2 else None)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
