"""G08 web demo: RSA-PSS with SHA-256 for checking software update files.

Run:  python app.py   then open http://127.0.0.1:5000

Story (fictional): the Faculty IT Team publishes "CampusDesk Client v1.2.0".
Student devices download it from an update server and must reject any
changed file. All data and keys are fake test values.
"""
from __future__ import annotations

import base64
import json
import platform
import shutil
import sys
import threading
import urllib.request
from datetime import datetime
from importlib.metadata import version as pkg_version
from pathlib import Path

import cryptography
from cryptography.hazmat.backends.openssl import backend as openssl_backend
from flask import Flask, abort, jsonify, request, send_from_directory

import g08_core as core

HOST = "127.0.0.1"
PORT = 5000

UPDATE_NAME = "update_v1.2.bin"
SIG_NAME = UPDATE_NAME + ".sig"
SIG2_NAME = UPDATE_NAME + ".sig2"
OLD_NAME = "update_v1.1.bin"
PUBLISHER_DOWNLOADS = {UPDATE_NAME, SIG_NAME, SIG2_NAME, "publisher_public.pem"}

# What the update server is serving, as shown in the Results table.
SERVED_LABELS = {
    "original": ("Original", "Original (.sig)"),
    "sig2": ("Original", "Second signature (.sig2)"),
    "tampered": ("1 byte changed", "Original (.sig)"),
    "malicious": ("Malicious (attacker)", "Attacker-signed"),
    "old": ("Old v1.1.0 (genuine)", "Original v1.1.0 (.sig)"),
}
RESULT_ORDER = ["1", "2a", "2b", "extra", "L1", "L2", "L3"]


class DemoError(Exception):
    """A user-facing error, e.g. a step was clicked before the one it needs."""


def now() -> str:
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def short_hex(data: bytes, chars: int = 64) -> str:
    return data.hex()[:chars]


class Demo:
    """All demo state. Files live on disk under data_dir; the rest in state.json."""

    def __init__(self, data_dir: Path):
        self.data = Path(data_dir)
        self.lock = threading.RLock()
        self.state = self._load()

    # ----- paths and persistence -------------------------------------------
    @property
    def publisher(self) -> Path:
        return self.data / "publisher"

    @property
    def server(self) -> Path:
        return self.data / "update_server"

    @property
    def device(self) -> Path:
        return self.data / "device"

    @property
    def attacker(self) -> Path:
        return self.data / "attacker"

    def _fresh_state(self) -> dict:
        return {
            "installed_version": "1.1.0",
            "reject_older": False,
            "results": {},
            "device_sigs": {},
            "last_check": None,
            "last_sign": None,
            "last_sign2": None,
            "last_tamper": None,
            "log": [],
        }

    def _load(self) -> dict:
        path = self.data / "state.json"
        if path.exists():
            try:
                return {**self._fresh_state(), **json.loads(path.read_text("utf-8"))}
            except (OSError, ValueError):
                pass
        return self._fresh_state()

    def save(self) -> None:
        self.data.mkdir(parents=True, exist_ok=True)
        (self.data / "state.json").write_text(json.dumps(self.state, indent=1), "utf-8")

    def reset(self) -> list[str]:
        removed = []
        if self.data.exists():
            removed = sorted(str(p.relative_to(self.data)) for p in self.data.rglob("*") if p.is_file())
            shutil.rmtree(self.data)
        self.state = self._fresh_state()
        self.log("-", "System", "Reset demo", [f"Deleted {len(removed)} generated file(s)"] +
                 [f"  - {name}" for name in removed if name != "state.json"])
        return removed

    def log(self, step: str, role: str, title: str, lines: list[str]) -> None:
        self.state["log"].append({"time": now(), "step": step, "role": role,
                                  "title": title, "lines": lines})
        self.state["log"] = self.state["log"][-400:]
        self.save()

    # ----- helpers ---------------------------------------------------------
    def _read(self, path: Path, missing: str) -> bytes:
        if not path.exists():
            raise DemoError(missing)
        return path.read_bytes()

    def _write(self, path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def publisher_public(self):
        pem = self._read(self.publisher / "publisher_public.pem",
                         "Generate the publisher key pair first (Step 3).")
        return core.load_public(pem)

    def _set_manifest(self, kind: str, file_path: str, sig_path: str) -> None:
        manifest = {"kind": kind, "file": file_path, "sig": sig_path}
        self._write(self.server / "manifest.json", json.dumps(manifest).encode())

    def manifest(self) -> dict | None:
        path = self.server / "manifest.json"
        return json.loads(path.read_text("utf-8")) if path.exists() else None

    def _key_owner(self, fp: str) -> str:
        for role, folder, name in (("publisher", self.publisher, "publisher_public.pem"),
                                   ("attacker", self.attacker, "attacker_public.pem")):
            path = folder / name
            if path.exists() and core.fingerprint(core.load_public(path.read_bytes())) == fp:
                return role
        return "unknown"

    def _key_panel(self, path: Path) -> dict | None:
        if not path.exists():
            return None
        info = core.key_info(core.load_public(path.read_bytes()))
        info["owner"] = self._key_owner(info["fingerprint"])
        return info

    def _record(self, test: str, file: str, signature: str, public_key: str,
                result: str, ok: bool) -> None:
        self.state["results"][test] = {"test": test, "file": file, "signature": signature,
                                       "public_key": public_key, "result": result,
                                       "ok": ok, "time": now()}

    # ----- Step 2-4, 10: publisher -----------------------------------------
    def create_file(self, text: str) -> dict:
        data = text.encode("utf-8")
        if not data:
            raise DemoError("The update file is empty.")
        self._write(self.publisher / UPDATE_NAME, data)
        digest = core.sha256(data).hex()
        version = core.version_str(core.parse_version(data))
        self.log("2", "Publisher", f"Create {UPDATE_NAME}",
                 [f"File     : {UPDATE_NAME} (FAKE TEST FILE)",
                  f"Size     : {len(data)} bytes",
                  f"Version  : {version}",
                  f"SHA-256  : {digest}"])
        return {"name": UPDATE_NAME, "size": len(data), "sha256": digest, "version": version}

    def publisher_keygen(self) -> dict:
        key = core.generate_keypair()
        self._write(self.publisher / "publisher_private.pem", core.private_pem(key))
        self._write(self.publisher / "publisher_public.pem", core.public_pem(key.public_key()))
        info = core.key_info(key.public_key())
        self.log("3", "Publisher", "Generate publisher key pair",
                 ["rsa.generate_private_key(public_exponent=65537, key_size=2048)",
                  f"Key size : {info['key_size']} bits",
                  f"e        : {info['e']}",
                  f"n starts : {info['n_start']}...",
                  f"Fingerpr.: {info['fingerprint']}",
                  "Saved    : publisher_private.pem, publisher_public.pem"])
        return info

    def _publisher_private(self):
        pem = self._read(self.publisher / "publisher_private.pem",
                         "Generate the publisher key pair first (Step 3).")
        return core.load_private(pem)

    def sign_and_publish(self, text: str | None) -> dict:
        key = self._publisher_private()
        if text is not None:
            self.create_file(text)
        data = self._read(self.publisher / UPDATE_NAME, "Create the update file first (Step 2).")
        sig = core.sign(key, data)
        self._write(self.publisher / SIG_NAME, sig)
        (self.publisher / SIG2_NAME).unlink(missing_ok=True)
        self.state["last_sign2"] = None

        # Put the release on the update server.
        self._write(self.server / UPDATE_NAME, data)
        self._write(self.server / SIG_NAME, sig)
        self._set_manifest("original", UPDATE_NAME, SIG_NAME)

        # The server also still hosts the previous genuine release (v1.1.0),
        # signed with the same publisher key. The attacker can replay it later.
        old = core.OLD_UPDATE_TEXT.encode("utf-8")
        self._write(self.server / "archive" / OLD_NAME, old)
        self._write(self.server / "archive" / (OLD_NAME + ".sig"), core.sign(key, old))

        result = {"sha256": core.sha256(data).hex(), "sig_len": len(sig),
                  "sig_start": short_hex(sig), "size": len(data)}
        self.state["last_sign"] = result
        self.log("4", "Publisher", "Sign and publish",
                 ["private_key.sign(data, PSS(MGF1(SHA256), salt_length=32), SHA256())",
                  f"File SHA-256 : {result['sha256']}",
                  f"Signature    : {len(sig)} bytes ({len(sig) * 8} bits)",
                  f"Sig (64 hex) : {result['sig_start']}",
                  f"Published    : /update-server/{UPDATE_NAME} + {SIG_NAME}",
                  f"Archive      : /update-server/archive/{OLD_NAME} (old v1.1.0, signed)"])
        return result

    def sign_again(self) -> dict:
        key = self._publisher_private()
        data = self._read(self.publisher / UPDATE_NAME, "Create the update file first (Step 2).")
        sig1 = self._read(self.publisher / SIG_NAME, "Sign and publish first (Step 4).")
        sig2 = core.sign(key, data)
        self._write(self.publisher / SIG2_NAME, sig2)
        self._write(self.server / UPDATE_NAME, data)
        self._write(self.server / SIG2_NAME, sig2)
        self._set_manifest("sig2", UPDATE_NAME, SIG2_NAME)
        result = {"sha256": core.sha256(data).hex(), "sig1_start": short_hex(sig1),
                  "sig2_start": short_hex(sig2), "different": sig1 != sig2,
                  "sig_len": len(sig2)}
        self.state["last_sign2"] = result
        self.log("10", "Publisher", "Sign the same file again",
                 [f"File SHA-256 : {result['sha256']}",
                  f".sig  starts : {result['sig1_start']}",
                  f".sig2 starts : {result['sig2_start']}",
                  f"sig == sig2  : {sig1 == sig2}  (PSS uses a new random salt)",
                  f"Published    : /update-server/{UPDATE_NAME} + {SIG2_NAME}"])
        return result

    # ----- Device ------------------------------------------------------------
    def install_publisher_key(self) -> dict:
        pem = self._read(self.publisher / "publisher_public.pem",
                         "Generate the publisher key pair first (Step 3).")
        self._write(self.device / "trusted_publisher.pem", pem)
        info = core.key_info(core.load_public(pem))
        self.log("5", "Device", "Install publisher public key as trusted",
                 ["Copied publisher_public.pem -> device/trusted_publisher.pem",
                  f"Fingerprint: {info['fingerprint']}"])
        return info

    def set_reject_older(self, value: bool) -> None:
        self.state["reject_older"] = bool(value)
        self.log("13", "Device", "Setting changed",
                 [f"Reject older versions: {'ON' if value else 'OFF'}",
                  f"Installed version    : {self.state['installed_version']}"])

    def check_for_update(self, base_url: str) -> dict:
        trusted_path = self.device / "trusted_publisher.pem"
        trusted_pem = self._read(trusted_path, "Install a trusted publisher key on the device first.")
        trusted = core.load_public(trusted_pem)
        trusted_fp = core.fingerprint(trusted)
        owner = self._key_owner(trusted_fp)

        # Real HTTP download from the update server.
        lines = []

        def fetch(path: str) -> bytes:
            url = base_url.rstrip("/") + "/update-server/" + path
            try:
                with urllib.request.urlopen(url, timeout=10) as resp:
                    body = resp.read()
                    lines.append(f"HTTP GET {url} -> {resp.status} ({len(body)} bytes)")
                    return body
            except OSError as exc:
                raise DemoError(f"Download failed: {url} ({exc})") from exc

        try:
            manifest = json.loads(fetch("manifest.json"))
        except DemoError:
            raise DemoError("Nothing on the update server yet. Sign and publish first (Step 4).")
        data = fetch(manifest["file"])
        sig = fetch(manifest["sig"])

        result = core.verify(trusted, data, sig)
        version = core.parse_version(data)
        installed = tuple(int(x) for x in self.state["installed_version"].split("."))
        file_name = manifest["file"].split("/")[-1]
        out = {
            "file_name": file_name,
            "sig_name": manifest["sig"].split("/")[-1],
            "file_sha256": core.sha256(data).hex(),
            "sig_start": short_hex(sig),
            "sig_len": len(sig),
            "fingerprint": trusted_fp,
            "key_owner": owner,
            "valid": result.valid,
            "exception": result.exception,
            "version": core.version_str(version),
            "installed_before": self.state["installed_version"],
            "reject_older": self.state["reject_older"],
            "time": now(),
        }

        if not result.valid:
            out.update(accepted=False, verdict="INVALID",
                       reason=f"{result.exception.split('.')[-1]} - update rejected")
        elif self.state["reject_older"] and version is not None and version < installed:
            out.update(accepted=False, verdict="VALID",
                       reason=f"Rollback blocked - v{core.version_str(version)} is older "
                              f"than installed v{self.state['installed_version']}")
        else:
            out.update(accepted=True, verdict="VALID", reason="update accepted")
            if version is not None:
                self.state["installed_version"] = core.version_str(version)
        out["installed_after"] = self.state["installed_version"]

        lines += [
            "public_key.verify(sig, data, PSS(MGF1(SHA256), salt_length=32), SHA256())",
            f"File          : {file_name}",
            f"File SHA-256  : {out['file_sha256']}",
            f"Sig (64 hex)  : {out['sig_start']}",
            f"Trusted key FP: {trusted_fp} ({owner})",
            f"Signature     : {'VALID' if result.valid else 'INVALID - raised ' + result.exception}",
            f"Version       : {out['version']} (installed before: {out['installed_before']},"
            f" reject older: {'ON' if out['reject_older'] else 'OFF'})",
            f"DEVICE RESULT : {'ACCEPTED' if out['accepted'] else 'REJECTED'} - {out['reason']}",
        ]
        self.state["last_check"] = out
        self._record_check(manifest["kind"], owner, out, sig)
        self.log("check", "Device", "Check for update / Download", lines)
        return out

    def _record_check(self, kind: str, owner: str, out: dict, sig: bytes) -> None:
        file_label, sig_label = SERVED_LABELS.get(kind, (kind, "?"))
        key_label = {"publisher": "Publisher", "attacker": "Attacker (unrelated)"}.get(owner, "Unknown")
        result = (f"{out['verdict']} - {'accept' if out['accepted'] else 'reject'}")
        if out["exception"]:
            result += f" ({out['exception'].split('.')[-1]})"
        test = None
        if kind == "original" and owner == "publisher":
            test = "1"
        elif kind == "tampered" and owner == "publisher":
            test = "2a"
        elif kind == "original" and owner == "attacker":
            test = "2b"
        elif kind == "malicious" and owner == "attacker":
            test = "L1"
        elif kind == "old" and owner == "publisher":
            test = "L3" if out["reject_older"] else "L2"
        if test in ("L1", "L2") and out["accepted"]:
            result += " - attack succeeds"
        elif out["valid"] and not out["accepted"]:
            result += " (rollback blocked)"
        if test:
            self._record(test, file_label, sig_label, key_label, result, out["accepted"])

        # Extra test: two different signatures of the same file, both VALID on the device.
        if kind in ("original", "sig2") and owner == "publisher" and out["valid"]:
            self.state["device_sigs"]["sig" if kind == "original" else "sig2"] = sig.hex()
            sigs = self.state["device_sigs"]
            if "sig" in sigs and "sig2" in sigs:
                differ = sigs["sig"] != sigs["sig2"]
                self._record("extra", "Original (same file twice)",
                             f".sig {sigs['sig'][:12]}... vs .sig2 {sigs['sig2'][:12]}..."
                             f" ({'different' if differ else 'SAME'})",
                             "Publisher", "Both VALID - accept", differ)

    # ----- Attacker ------------------------------------------------------------
    def tamper_preview(self) -> dict:
        data = self._read(self.publisher / UPDATE_NAME, "Create and publish the update file first.")
        return {"b64": base64.b64encode(data).decode(), "size": len(data),
                "default_offset": core.default_tamper_offset(data)}

    def change_one_byte(self, offset: int, new_byte: int) -> dict:
        original = self._read(self.publisher / UPDATE_NAME, "Create and publish the update file first.")
        sig = self._read(self.publisher / SIG_NAME, "Sign and publish first (Step 4).")
        if not 0 <= offset < len(original):
            raise DemoError(f"Offset must be between 0 and {len(original) - 1}.")
        if not 0 <= new_byte <= 255:
            raise DemoError("New byte must be 0-255.")
        old_byte = original[offset]
        changed = bytearray(original)
        changed[offset] = new_byte
        changed = bytes(changed)
        self._write(self.attacker / "update_v1.2_tampered.bin", changed)
        # The attacker swaps the file on the update server but keeps the real signature.
        self._write(self.server / UPDATE_NAME, changed)
        self._write(self.server / SIG_NAME, sig)
        self._set_manifest("tampered", UPDATE_NAME, SIG_NAME)

        def show(b: int) -> str:
            return f"0x{b:02x} ('{chr(b)}')" if 32 <= b < 127 else f"0x{b:02x}"

        result = {"offset": offset, "old_byte": show(old_byte), "new_byte": show(new_byte),
                  "sha_original": core.sha256(original).hex(),
                  "sha_changed": core.sha256(changed).hex(),
                  "b64_changed": base64.b64encode(changed).decode(),
                  "version_changed": core.version_str(core.parse_version(changed))}
        self.state["last_tamper"] = {k: v for k, v in result.items() if k != "b64_changed"}
        self.log("6", "Attacker", "Change one byte",
                 [f"Byte offset     : {offset}",
                  f"Old byte        : {result['old_byte']}",
                  f"New byte        : {result['new_byte']}",
                  f"SHA-256 original: {result['sha_original']}",
                  f"SHA-256 changed : {result['sha_changed']}",
                  f"Server now serves the changed file with the ORIGINAL {SIG_NAME}"])
        return result

    def restore_original(self) -> dict:
        data = self._read(self.publisher / UPDATE_NAME, "Nothing published yet.")
        sig = self._read(self.publisher / SIG_NAME, "Sign and publish first (Step 4).")
        self._write(self.server / UPDATE_NAME, data)
        self._write(self.server / SIG_NAME, sig)
        self._set_manifest("original", UPDATE_NAME, SIG_NAME)
        self.log("9", "Attacker", "Put the original file back on the server",
                 [f"Server serves: {UPDATE_NAME} + {SIG_NAME} (publisher's originals)",
                  f"SHA-256      : {core.sha256(data).hex()}"])
        return {"sha256": core.sha256(data).hex()}

    def attacker_keygen(self) -> dict:
        key = core.generate_keypair()
        self._write(self.attacker / "attacker_private.pem", core.private_pem(key))
        self._write(self.attacker / "attacker_public.pem", core.public_pem(key.public_key()))
        info = core.key_info(key.public_key())
        self.log("8", "Attacker", "Generate attacker key pair",
                 [f"Key size : {info['key_size']} bits, e = {info['e']}",
                  f"n starts : {info['n_start']}...",
                  f"Fingerpr.: {info['fingerprint']}",
                  "This key has no relation to the publisher key."])
        return info

    def replace_trusted_key(self) -> dict:
        pem = self._read(self.attacker / "attacker_public.pem",
                         "Generate the attacker key pair first (Step 8).")
        self._write(self.device / "trusted_publisher.pem", pem)
        fp = core.fingerprint(core.load_public(pem))
        self.log("9", "Attacker", "Replace the device's trusted key with the attacker key",
                 ["Copied attacker_public.pem -> device/trusted_publisher.pem",
                  f"Device now trusts fingerprint {fp}"])
        return {"fingerprint": fp}

    def sign_malicious(self) -> dict:
        pem = self._read(self.attacker / "attacker_private.pem",
                         "Generate the attacker key pair first (Step 8).")
        key = core.load_private(pem)
        data = core.MALICIOUS_UPDATE_TEXT.encode("utf-8")
        sig = core.sign(key, data)
        self._write(self.attacker / "malicious_update.bin", data)
        self._write(self.attacker / "malicious_update.bin.sig", sig)
        self._write(self.server / UPDATE_NAME, data)
        self._write(self.server / SIG_NAME, sig)
        self._set_manifest("malicious", UPDATE_NAME, SIG_NAME)
        result = {"sha256": core.sha256(data).hex(), "sig_start": short_hex(sig),
                  "text": core.MALICIOUS_UPDATE_TEXT}
        self.log("12", "Attacker", "Sign a malicious file with the attacker private key",
                 [f"File SHA-256 : {result['sha256']}",
                  f"Sig (64 hex) : {result['sig_start']}",
                  f"Server now serves the malicious file as {UPDATE_NAME}"])
        return result

    def replay_old(self) -> dict:
        old = self._read(self.server / "archive" / OLD_NAME, "Sign and publish first (Step 4).")
        self._set_manifest("old", f"archive/{OLD_NAME}", f"archive/{OLD_NAME}.sig")
        result = {"sha256": core.sha256(old).hex(), "version": "1.1.0"}
        self.log("13", "Attacker", "Replay old version",
                 [f"Server now serves archive/{OLD_NAME} + .sig (genuine, validly signed v1.1.0)",
                  f"SHA-256 : {result['sha256']}"])
        return result

    # ----- Read-only views ------------------------------------------------------
    def snapshot(self) -> dict:
        pub_file = self.publisher / UPDATE_NAME
        manifest = self.manifest()
        served = None
        if manifest:
            file_label, sig_label = SERVED_LABELS.get(manifest["kind"], (manifest["kind"], "?"))
            served = {**manifest, "file_label": file_label, "sig_label": sig_label}
        return {
            "publisher_key": self._key_panel(self.publisher / "publisher_public.pem"),
            "attacker_key": self._key_panel(self.attacker / "attacker_public.pem"),
            "trusted_key": self._key_panel(self.device / "trusted_publisher.pem"),
            "update_file": None if not pub_file.exists() else {
                "size": pub_file.stat().st_size,
                "sha256": core.sha256(pub_file.read_bytes()).hex()},
            "downloads": sorted(n for n in PUBLISHER_DOWNLOADS if (self.publisher / n).exists()),
            "served": served,
            "installed_version": self.state["installed_version"],
            "reject_older": self.state["reject_older"],
            "last_check": self.state["last_check"],
            "last_sign": self.state["last_sign"],
            "last_sign2": self.state["last_sign2"],
            "last_tamper": self.state["last_tamper"],
            "results": [self.state["results"][k] for k in RESULT_ORDER if k in self.state["results"]],
            "log": self.state["log"],
        }


def tool_info() -> dict:
    return {
        "Python": f"{platform.python_version()} ({platform.python_implementation()})",
        "Crypto library": f"cryptography {cryptography.__version__}",
        "OpenSSL (backend)": openssl_backend.openssl_version_text(),
        "Web framework": f"Flask {pkg_version('flask')}",
        "Signature scheme": "RSA-PSS (RSASSA-PSS, PKCS #1 v2.2 / RFC 8017)",
        "Hash": "SHA-256",
        "Mask function (MGF)": "MGF1 with SHA-256",
        "Salt length": f"{core.SALT_LENGTH} bytes (random each time)",
        "Key size": f"{core.KEY_SIZE} bits",
        "Public exponent e": str(core.PUBLIC_EXPONENT),
        "Signature size": f"{core.KEY_SIZE // 8} bytes",
        "OS": platform.platform(),
    }


def create_app(data_dir: Path | None = None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    demo = Demo(data_dir or Path(__file__).resolve().parent / "demo_data")
    app.config["DEMO"] = demo

    @app.errorhandler(DemoError)
    def demo_error(err):
        with demo.lock:
            demo.log("!", "System", "Error", [str(err)])
        return jsonify(error=str(err), state=demo.snapshot()), 400

    def action(fn):
        """Run a demo action under the lock and return its result plus fresh state."""
        with demo.lock:
            result = fn()
            demo.save()
            return jsonify(result=result, state=demo.snapshot())

    def body() -> dict:
        return request.get_json(silent=True) or {}

    dist = Path(app.static_folder) / "dist"

    @app.get("/")
    def index():
        # The React UI, prebuilt into static/dist (see frontend/README section in README.md).
        if not (dist / "index.html").exists():
            return ("The UI is not built. Run:  cd frontend && npm install && npm run build", 500)
        return send_from_directory(dist, "index.html")

    @app.get("/api/state")
    def state():
        with demo.lock:
            return jsonify(state=demo.snapshot())

    @app.get("/api/info")
    def info():
        return jsonify(info=tool_info(), default_text=core.DEFAULT_UPDATE_TEXT)

    @app.post("/api/info/log")
    def info_log():
        data = tool_info()
        return action(lambda: demo.log("1", "Settings", "Tool and version (info)",
                                       [f"{k:<20}: {v}" for k, v in data.items()]) or data)

    @app.post("/api/publisher/create-file")
    def create_file():
        return action(lambda: demo.create_file(body().get("text", "")))

    @app.post("/api/publisher/keygen")
    def publisher_keygen():
        return action(demo.publisher_keygen)

    @app.post("/api/publisher/sign")
    def publisher_sign():
        return action(lambda: demo.sign_and_publish(body().get("text")))

    @app.post("/api/publisher/sign-again")
    def publisher_sign_again():
        return action(demo.sign_again)

    @app.get("/download/<name>")
    def download(name):
        if name not in PUBLISHER_DOWNLOADS:
            abort(404)
        return send_from_directory(demo.publisher, name, as_attachment=True)

    @app.post("/api/device/install-key")
    def device_install_key():
        return action(demo.install_publisher_key)

    @app.post("/api/device/reject-older")
    def device_reject_older():
        return action(lambda: demo.set_reject_older(bool(body().get("value"))))

    @app.post("/api/device/check")
    def device_check():
        base = app.config.get("UPDATE_SERVER_URL") or request.host_url
        return action(lambda: demo.check_for_update(base))

    @app.get("/api/attacker/preview")
    def attacker_preview():
        # Read-only view for the hex panel; a missing file is not worth an error log entry.
        with demo.lock:
            try:
                return jsonify(result=demo.tamper_preview())
            except DemoError as err:
                return jsonify(error=str(err)), 404

    @app.post("/api/attacker/tamper")
    def attacker_tamper():
        data = body()
        try:
            offset = int(data.get("offset"))
            new_byte = data.get("new_byte")
            new_byte = int(new_byte, 16) if isinstance(new_byte, str) else int(new_byte)
        except (TypeError, ValueError):
            raise DemoError("Offset and new byte must be numbers.")
        return action(lambda: demo.change_one_byte(offset, new_byte))

    @app.post("/api/attacker/restore")
    def attacker_restore():
        return action(demo.restore_original)

    @app.post("/api/attacker/keygen")
    def attacker_keygen():
        return action(demo.attacker_keygen)

    @app.post("/api/attacker/replace-key")
    def attacker_replace_key():
        return action(demo.replace_trusted_key)

    @app.post("/api/attacker/sign-malicious")
    def attacker_sign_malicious():
        return action(demo.sign_malicious)

    @app.post("/api/attacker/replay-old")
    def attacker_replay_old():
        return action(demo.replay_old)

    @app.post("/api/reset")
    def reset():
        return action(demo.reset)

    # The "update server": a plain static file host the device downloads from.
    # No lock here, because the device check calls it over HTTP while holding the lock.
    @app.get("/update-server/<path:name>")
    def update_server(name):
        return send_from_directory(demo.server, name)

    return app


if __name__ == "__main__":
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is required.")
    print(f"G08 RSA-PSS demo running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    create_app().run(host=HOST, port=PORT, debug=False, threaded=True)
