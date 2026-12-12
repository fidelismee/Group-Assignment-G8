import threading

import pytest
from werkzeug.serving import make_server

import g08_core as core
from app import create_app

DATA = core.DEFAULT_UPDATE_TEXT.encode("utf-8")


@pytest.fixture(scope="module")
def publisher_key():
    return core.generate_keypair()


# ----- Core crypto -----------------------------------------------------------

def test_valid_file_verifies(publisher_key):
    sig = core.sign(publisher_key, DATA)
    assert len(sig) == 256
    assert core.verify(publisher_key.public_key(), DATA, sig).valid


def test_one_byte_change_fails(publisher_key):
    sig = core.sign(publisher_key, DATA)
    offset = core.default_tamper_offset(DATA)
    assert DATA[offset:offset + 1] == b"2"
    changed = DATA[:offset] + b"3" + DATA[offset + 1:]
    assert core.parse_version(changed) == (1, 3, 0)
    assert core.sha256(changed) != core.sha256(DATA)
    result = core.verify(publisher_key.public_key(), changed, sig)
    assert not result.valid
    assert result.exception == "cryptography.exceptions.InvalidSignature"


def test_wrong_public_key_fails(publisher_key):
    sig = core.sign(publisher_key, DATA)
    attacker = core.generate_keypair()
    result = core.verify(attacker.public_key(), DATA, sig)
    assert not result.valid
    assert result.exception == "cryptography.exceptions.InvalidSignature"


def test_two_signatures_differ_and_both_verify(publisher_key):
    sig1 = core.sign(publisher_key, DATA)
    sig2 = core.sign(publisher_key, DATA)
    assert sig1 != sig2
    assert core.verify(publisher_key.public_key(), DATA, sig1).valid
    assert core.verify(publisher_key.public_key(), DATA, sig2).valid


# ----- Full web flow (device downloads over real HTTP) --------------------------

@pytest.fixture()
def client(tmp_path):
    app = create_app(tmp_path / "demo_data")
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    app.config["UPDATE_SERVER_URL"] = f"http://127.0.0.1:{server.server_port}/"
    yield app.test_client()
    server.shutdown()


def post(client, url, **body):
    resp = client.post(url, json=body)
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


def publish(client):
    post(client, "/api/publisher/keygen")
    post(client, "/api/publisher/sign", text=core.DEFAULT_UPDATE_TEXT)
    post(client, "/api/device/install-key")


def check(client):
    return post(client, "/api/device/check")["result"]


def test_web_flow_valid_tamper_wrong_key_and_extra(client):
    publish(client)
    first = check(client)
    assert first["verdict"] == "VALID" and first["accepted"]
    assert first["installed_after"] == "1.2.0"

    offset = core.default_tamper_offset(DATA)
    tamper = post(client, "/api/attacker/tamper", offset=offset, new_byte="33")["result"]
    assert tamper["old_byte"].startswith("0x32") and tamper["new_byte"].startswith("0x33")
    bad = check(client)
    assert bad["verdict"] == "INVALID" and not bad["accepted"]
    assert bad["exception"] == "cryptography.exceptions.InvalidSignature"

    post(client, "/api/attacker/restore")
    post(client, "/api/attacker/keygen")
    post(client, "/api/attacker/replace-key")
    wrong_key = check(client)
    assert wrong_key["verdict"] == "INVALID" and wrong_key["key_owner"] == "attacker"

    # Key-trust limitation: attacker-signed file is VALID when the device trusts the attacker key.
    post(client, "/api/attacker/sign-malicious")
    assert check(client)["verdict"] == "VALID"

    post(client, "/api/device/install-key")
    again = post(client, "/api/publisher/sign-again")["result"]
    assert again["different"]
    assert check(client)["accepted"]

    results = {row["test"]: row for row in client.get("/api/state").get_json()["state"]["results"]}
    assert results["1"]["ok"] and not results["2a"]["ok"] and not results["2b"]["ok"]
    assert results["extra"]["ok"] and results["L1"]["ok"]


def test_rollback_blocked_when_toggle_on(client):
    publish(client)
    assert check(client)["installed_after"] == "1.2.0"

    post(client, "/api/device/reject-older", value=True)
    post(client, "/api/attacker/replay-old")
    replay = check(client)
    assert replay["valid"]  # the old release really is validly signed
    assert not replay["accepted"]
    assert replay["installed_after"] == "1.2.0"


def test_rollback_accepted_when_toggle_off(client):
    publish(client)
    check(client)
    post(client, "/api/attacker/replay-old")
    replay = check(client)
    assert replay["valid"] and replay["accepted"]
    assert replay["installed_after"] == "1.1.0"


def test_reset_deletes_generated_files(client, tmp_path):
    publish(client)
    assert any((tmp_path / "demo_data").rglob("*.pem"))
    post(client, "/api/reset")
    assert not any((tmp_path / "demo_data").rglob("*.pem"))


def test_ui_page_is_served(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b'<div id="root">' in resp.data
