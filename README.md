# G08 – RSA-PSS with SHA-256: Checking Software Update Files

WIC3002 Cryptography, Group G08. A local web demo of the experiment in our video.

Fictional story: the Faculty IT Team publishes **CampusDesk Client v1.2.0**. Student
devices download it from an update server and must reject any changed file.
All files and keys are **fake test data**.

## Get the code

Repository: https://github.com/fidelismee/Group-Assignment-G8

```
git clone https://github.com/fidelismee/Group-Assignment-G8.git
cd Group-Assignment-G8
```

Already cloned from the old address (`Group-Assignment-G8-`, with a dash)? Point your copy at the new one:

```
git remote set-url origin https://github.com/fidelismee/Group-Assignment-G8.git
```

(Use `git@github.com:fidelismee/Group-Assignment-G8.git` instead if you use SSH.)

## Run

Needs Python 3.10 or newer. No internet is needed after the install.

```
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in a browser. The app only listens on localhost.
Stop it with `Ctrl+C`.

## Tests

```
python -m pytest
```

The tests cover: a valid file verifies; a one-byte change fails; a wrong public key fails;
two signatures of the same file differ and both verify; rollback is blocked when
"Reject older versions" is on (and allowed when it is off); reset deletes the files.
The web-flow tests start a real local HTTP server, so the device really downloads the
file and signature over HTTP.

## What is where

| File | What it does |
|---|---|
| `app.py` | Flask app: Publisher, Device, Attacker, update server, Results, activity log |
| `g08_core.py` | All crypto, using only the pyca `cryptography` library: RSA 2048, e = 65537, RSA-PSS, MGF1-SHA-256, salt 32 bytes, SHA-256 |
| `frontend/` | React source of the UI (Vite). No CDN, no web fonts, no browser crypto |
| `static/dist/` | The built UI that Flask serves. Already built, so running the demo needs **no Node.js** |
| `tests/test_g08.py` | pytest tests |
| `demo_data/` | Created at run time: keys, signed files, the update server folder, `state.json`. **Reset demo** deletes it |

## Changing the UI (only if you edit `frontend/`)

Needs Node.js 18 or newer:

```
cd frontend
npm install
npm run build      # writes static/dist/, then restart python app.py
```

For live editing, run `python app.py` and, in a second terminal, `npm run dev` in `frontend/`
(it proxies the API to Flask).

## Fitting your screen

The page always fits the browser window: the activity log sits on the right, and only
cards and the log scroll. Use **A− / A+** in the top bar to change the text size (it is
remembered), **»** to hide the log, and **◐** for the dark theme. The step chips under the
top bar (grouped by presenter) jump to the right tab and card, and show which steps are done.

## How it works

- **Publisher** signs `update_v1.2.bin` with its private key and copies the file and the
  `.sig` to the update server folder, served at `/update-server/...`. The previous genuine
  release (v1.1.0) is also kept there, signed with the same key.
- **Device** downloads the manifest, file and signature with a real HTTP request to
  `127.0.0.1`, then verifies with the key in `demo_data/device/trusted_publisher.pem`.
  The version number is inside the signed file, so the optional "Reject older versions"
  check only runs on data whose signature is valid.
- **Attacker** can change bytes on the server (keeping the old signature), replace the
  device's trusted key, sign a malicious file with its own key, or replay v1.1.0.
- Every value on screen and in the activity log comes from a real call to the library.
  The INVALID result shows the real exception, `cryptography.exceptions.InvalidSignature`.

The CLI script `g08_update_signing.py` from the video plan is the backup if the web app
cannot be used.
