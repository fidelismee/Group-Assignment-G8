---
title: G08 Video Plan and Script - RSA-PSS with SHA-256
course: WIC3002 Cryptography
group: G08
members: Alia Am, Fidel, Sehaa, Alya
tags: [wic3002, group-assignment, rsa-pss]
---

# G08 | RSA-PSS with SHA-256: Checking Software Update Files

> [!info] What we must make
> - **One video**, 8 to 10 minutes. Target: **about 9:30**.
> - File name: `WIC3002_G08_ModernCrypto.mp4` (or one unlisted link). One member submits on Spectrum.
> - Due: **Week 10**. Check Spectrum for the exact date.
> - 15 marks. The lecturer gives marks **only from the video**.

---

## 1. The plan at a glance

We record the demo in our **local web app** (http://127.0.0.1:5000). The step numbers below are the "Step N" badges on the buttons (see section 2).

| Time | Who | Part | What is on screen | App steps |
|---|---|---|---|---|
| 0:00 – 0:50 | **Alia Am** | Intro, case, security problem | Slide 1 (title), Slide 2 (case) | – |
| 0:50 – 2:00 | **Alia Am** | How RSA-PSS + SHA-256 works | Slides 3 and 4 (sign / verify diagrams) | – |
| 2:00 – 4:30 | **Fidel** | Tool + settings, **successful test** (Test 1) | **Settings / Info**, **Publisher** (blue), **Device** (green) tabs | 1, 2, 3, 4, 5a, 5b |
| 4:30 – 7:00 | **Sehaa** | **Changed-input tests** (Test 2a + 2b) and comparison | **Attacker** (red), **Device**, **Results** tabs | 6, 7, 8, 9 |
| 7:00 – 8:00 | **Alya** | Extra test (PSS salt) + **key-trust limitation** demo | **Publisher**, **Device**, **Attacker** tabs | 10, 11, 12 |
| 8:00 – 9:00 | **Alya** | Interpretation, limitations, improvements | Slide 5 (limitations), **Results** tab | – |
| 9:00 – 9:40 | **Alya** | Conclusion, references, AI use, member roles | Slide 6 (credits) | – |

> [!tip] Step 13 (rollback) is optional
> It is a good demo, but it adds about 40 seconds. Record it as a spare clip. Put it in only if the video is under 9:15 without it. The script in 4.4 has the words for it.

Every member does one **technical** part. This gets the "participation" mark.
Put a **name label** on screen (bottom-left) each time a person speaks, for example `Fidel – Successful test`.

### How the marks map to our video

| Rubric item | Marks | Where we get it |
|---|---|---|
| Security problem and reasoning | 2 | Alia Am (0:00 – 2:00) |
| Working demonstration | 3 | Fidel (2:00 – 4:30): Steps 1 – 5b, green VALID card |
| Controlled failure test | 3 | Sehaa (4:30 – 7:00): Steps 6 – 9, red INVALID cards + Results tab |
| Interpretation, limitation, improvement | 2 | Alya (7:00 – 9:00): Step 12 + Slide 5 |
| Reproducibility (version, settings, actions, values) | 2 | Fidel's Settings / Info tab + activity log visible in every step |
| Presentation, references + AI, participation | 3 | Name labels, credits slide, clear audio |

---

## 2. What to demo (web app buttons)

We record the demo in our **local web app** (`python app.py`, then open http://127.0.0.1:5000). Every button calls the real `cryptography` library, and the **activity log** at the bottom shows each real call and its output with a timestamp. The step numbers below are printed on the buttons ("Step 1", "Step 2", ...).

All four members can use one laptop. Or each person records their own part on their own laptop, but then copy the whole project folder **including `demo_data/`**, so the keys and files stay the same.

### Setup (do this once, before recording)

1. Install Python 3.10 or newer.
2. Open a terminal in the project folder and install the libraries:
   ```
   pip install -r requirements.txt
   ```
3. Check that everything works:
   ```
   python -m pytest
   ```
   All tests must pass.
4. Start the app with `python app.py` and open **http://127.0.0.1:5000** in Chrome or Edge. Full screen (F11) looks best in the recording. If text is too big or too small for your screen, use **A− / A+** in the top bar. Use **◐** to pick light or dark, and **»** to hide or show the activity log.
5. Do one full practice run. Then press **⟲ Reset demo** (it deletes all keys and files) and record from the start.

> [!tip] Tabs and colours
> Publisher = **blue**, Device = **green**, Attacker = **red**, Settings / Info = **grey**, Results = **amber**. Say the tab name when you click it, so viewers can follow.
> The numbered chips under the top bar (grouped Fidel / Sehaa / Alya) turn solid when a step is done, and **Next · Step N** says what to click next. Click a chip to jump to its card.

### Demo steps in order

| # | Who | Tab → button | Expected result |
|---|---|---|---|
| 1 | Fidel | **Settings / Info** → read the table, then **Print to activity log** | Python version, **cryptography version**, OpenSSL version, RSA-PSS, SHA-256, MGF1-SHA-256, salt 32 bytes, 2048 bits, e = 65537 |
| 2 | Fidel | **Publisher** → **Create update file** | Shows the FAKE TEST FILE text, its size and its SHA-256 |
| 3 | Fidel | **Publisher** → **Generate publisher key pair** | Key size 2048, e = 65537, start of modulus n, public-key fingerprint |
| 4 | Fidel | **Publisher** → **Sign and publish** | File SHA-256, signature **256 bytes**, first 64 hex characters of the signature. Download buttons appear |
| 5a | Fidel | **Device** → **Install publisher public key as trusted** | The device shows the trusted key and its fingerprint (same as Step 3) |
| 5b | Fidel | **Device** → **Check for update / Download** | Green card: **VALID – update accepted**. Installed version 1.1.0 → 1.2.0. Results row 1 appears |
| 6 | Sehaa | **Attacker** → keep offset and `3` → **Change one byte** | Old byte `0x32 ('2')`, new byte `0x33 ('3')`, version 1.2.0 → 1.3.0. Both SHA-256 hashes side by side, with the changed characters highlighted |
| 7 | Sehaa | **Device** → **Check for update / Download** | Red card: **INVALID – InvalidSignature – update rejected**, raised `cryptography.exceptions.InvalidSignature`. Row 2a appears |
| 8 | Sehaa | **Attacker** → **Generate attacker key pair** | An unrelated key pair with a different fingerprint |
| 9 | Sehaa | **Attacker** → **9a · Put original file back**, then **9b · Replace device's trusted key** (both get a ✓), then **9c · Check on Device →** (it opens the Device tab and runs the check) | Red card: **INVALID**. Key owner shows *ATTACKER key*. Row 2b appears. Step 9 is only finished after 9c |
| – | Sehaa | **Results** tab | Shows Tests 1, 2a and 2b (use this instead of, or together with, Slide 5) |
| 10 | Alya | **Device** → **Install publisher public key as trusted** (undo Step 9), then **Publisher** → **Sign same file again (.sig2)** | Two signatures side by side for the **same** file. They are **DIFFERENT** (random salt) |
| 11 | Alya | **Device** → **Check for update / Download** | Green card: **VALID** with `update_v1.2.bin.sig2`. Results row "extra": both VALID |
| 12 *(optional)* | Alya | **Attacker** → **9b · Replace device's trusted key**, then **Attacker signs malicious file**, then **Device** → **Check for update** | Green card: **VALID** for the attacker's file. This shows the key-trust limitation. Row L1. Then press **Install publisher public key as trusted** again |
| 13 *(optional)* | Alya | **Device** → turn **Reject older versions** ON. **Attacker** → **Replay old version (v1.1.0)**. **Device** → **Check for update** | Amber card: **VALID signature – update REJECTED** (rollback blocked). Row L3. Then turn the toggle OFF and check again: v1.1.0 is **accepted**. Row L2 shows why the check is needed |

Steps 12 and 13 show the two limitations that Alya explains on Slide 6. If time is short, skip them and keep only the slide.

> [!important] Your numbers will be different
> Keys, signatures and some hashes are new on each run. In the narration, **read the values that are on your screen**, not values from this document. The SHA-256 of the default update file stays the same if you do not edit the text box, and it is the same file as the CLI makes (303 bytes). Use the **copy** buttons if you need a value for the slides.

> [!note] Order matters for Step 13
> Do Step 13 with the toggle **ON first**. If you replay v1.1.0 with the toggle OFF first, the device installs v1.1.0 and nothing is "older" any more. Fix: press **9a · Put original file back** and **Check for update** to get back to v1.2.0.

### What a correct run looks like (our test run in the web app)

```
[STEP 6] Attacker  Change one byte
Byte offset     : 105
Old byte        : 0x32 ('2')
New byte        : 0x33 ('3')
SHA-256 original: 8c52e03243b8e0ebc5fe4cc573cd3b9d01ddd474b114cdaba3f7fadee46f6a33
SHA-256 changed : 791ea3cc44abb3dde4584b17813cc1fb263e9a79b251fb811214c334aa5d651c
[CHECK]  Device    Check for update / Download
Signature     : INVALID - raised cryptography.exceptions.InvalidSignature
DEVICE RESULT : REJECTED - InvalidSignature - update rejected
```

### Backup: CLI commands (if the web app cannot be used)

If the browser or Flask does not work on the recording laptop, use the command-line script `g08_update_signing.py` instead. It shows the same tests in a terminal.

#### CLI setup

1. Install Python 3.10 or newer.
2. Install the library:
   ```
   pip install cryptography
   ```
3. Make a new empty folder, for example `G08_demo`. Put `g08_update_signing.py` in it.
4. Open a terminal in that folder. Make the font **big** (size 18 or more) and use a dark or light theme with strong contrast.
5. Do one full practice run. Then **delete all the files except the `.py` file**, and record from the start.

> [!warning] Windows users
> Type `python`. On Mac/Linux, you may need `python3`.

#### CLI commands in order

| # | Who | Command | Expected result |
|---|---|---|---|
| 1 | Fidel | `python g08_update_signing.py info` | Shows Python version, **cryptography version**, RSA-PSS, SHA-256, MGF1, salt 32 bytes, 2048 bits, e = 65537 |
| 2 | Fidel | `python g08_update_signing.py make-update` | Shows the fake update file text and its SHA-256 |
| 3 | Fidel | `python g08_update_signing.py keygen publisher` | Makes `publisher_private.pem` + `publisher_public.pem` |
| 4 | Fidel | `python g08_update_signing.py sign update_v1.2.bin` | Makes `update_v1.2.bin.sig` (256 bytes) |
| 5 | Fidel | `python g08_update_signing.py verify update_v1.2.bin update_v1.2.bin.sig publisher_public.pem` | **VALID** – device accepts |
| 6 | Sehaa | `python g08_update_signing.py tamper update_v1.2.bin update_v1.2_tampered.bin` | One byte changes: version `1.2.0` → `1.3.0`. Hash changes completely |
| 7 | Sehaa | `python g08_update_signing.py verify update_v1.2_tampered.bin update_v1.2.bin.sig publisher_public.pem` | **INVALID** – `InvalidSignature` – device rejects |
| 8 | Sehaa | `python g08_update_signing.py keygen attacker` | Makes an unrelated key pair |
| 9 | Sehaa | `python g08_update_signing.py verify update_v1.2.bin update_v1.2.bin.sig attacker_public.pem` | **INVALID** – wrong public key – device rejects |
| 10 | Alya | `python g08_update_signing.py sign update_v1.2.bin update_v1.2.bin.sig2` | A **different** signature for the **same** file (random salt) |
| 11 | Alya | `python g08_update_signing.py verify update_v1.2.bin update_v1.2.bin.sig2 publisher_public.pem` | **VALID** – both signatures are correct |

Optional (for Fidel, step 2 or 5): also show the file with `type update_v1.2.bin` (Windows) or `cat update_v1.2.bin` (Mac/Linux).

> [!important] Your numbers will be different
> Keys, signatures and some hashes are new on each run. In the narration, **read the values that are on your screen**, not values from this document. The SHA-256 of the original file stays the same if you do not edit the script.

#### What a correct CLI run looks like

```
RESULT          : VALID - signature is correct. Device ACCEPTS the update.
...
Byte offset     : 105
Old byte        : 0x32 ('2')
New byte        : 0x33 ('3')
SHA-256 original: 8c52e03243b8e0ebc5fe4cc573cd3b9d01ddd474b114cdaba3f7fadee46f6a33
SHA-256 changed : 791ea3cc44abb3dde4584b17813cc1fb263e9a79b251fb811214c334aa5d651c
...
RESULT          : INVALID - cryptography.exceptions.InvalidSignature raised.
                  Device REJECTS the update.
```

---

## 3. Slides you need (only 6)

Slides are only for explanation. Most of the video must be the **real web app** with the **activity log** visible. The Results tab replaces the old "results table" slide.

1. **Title**: "G08 – RSA-PSS with SHA-256: Checking Software Update Files". Members: Alia Am, Fidel, Sehaa, Alya. WIC3002 Cryptography.
2. **Case**: Faculty IT team releases "CampusDesk Client v1.2.0" (fictional). Devices must reject changed files. Goals: integrity + authentication. Not provided: confidentiality.
3. **Diagram – sign**: `update file → SHA-256 → hash → PSS encode (+ random salt) → RSA with PRIVATE key → signature`.
4. **Diagram – verify**: `file + signature + PUBLIC key → RSA with public key → PSS check → VALID / INVALID`.
5. **Limitations + improvements** (Alya): key trust, rollback, no confidentiality, private key theft.
6. **Credits**: references, AI use, member roles (section 5).

---

## 4. The script

Speak slowly and clearly. Use your own voice (AI voice or text-to-speech is **not permitted**). The words below are a guide. You can change them into your own words.

Words in **[square brackets]** are values that you read from **your** screen. Your values will be different from any example.

### 4.1 Alia Am — Introduction and method (0:00 – 2:00)

**[Slide 1: Title. Label: "Alia Am – Introduction"]**

> Hello. We are Group G08 for WIC3002 Cryptography. Our members are Alia Am, Fidel, Sehaa and Alya. Our topic is RSA-PSS with SHA-256, used to check software update files.

**[Slide 2: Case]**

> Here is our case. It is fictional. The Faculty IT team releases an update for an app called CampusDesk Client, version 1.2.0. Student computers download this update over the network.
>
> An attacker can change the file on the way, or on the download server, for example to add malware. So the device must know two things. First, the file did not change. This is **integrity**. Second, the file really came from the IT team. This is **authentication**.
>
> A digital signature gives these two properties. But it does **not** give **confidentiality**. The update file is not encrypted. Anyone can read it.

**[Slide 3: Sign diagram]**

> How does it work? First, the publisher calculates the SHA-256 hash of the file. The hash is a 32-byte fingerprint. If one bit of the file changes, the hash changes completely.
>
> Then the publisher signs the hash with the RSA **private** key. Only the IT team has this key. We use PSS padding. PSS adds a random salt before the RSA step, so the same file gives a different signature each time. This makes it safer than plain "textbook" RSA.

**[Slide 4: Verify diagram]**

> On the device, the update program uses the IT team's RSA **public** key to check the signature. If the file and the signature match, the result is valid. If not, the device rejects the update.
>
> This is the opposite of RSA encryption from Topic 7. For encryption, the public key encrypts. For a signature, the private key signs and the public key verifies.
>
> We built a small local web app to show this. Fidel will now show the successful test.

*(about 290 words ≈ 2:00)*

---

### 4.2 Fidel — Setup and successful test (2:00 – 4:30)

**[Web app, Settings / Info tab. Label: "Fidel – Setup and successful test"]**

**Step 1 – Settings / Info → Print to activity log**

> This is our demo app. It runs only on this laptop, at localhost. Every button calls the real Python `cryptography` library, and the activity log at the bottom shows each real action and its output.
>
> First, the tool and settings. We use Python [version] and the `cryptography` library version [version]. The scheme is RSA-PSS. The hash is SHA-256, the mask function is MGF1 with SHA-256, and the salt is 32 random bytes. The RSA key is 2048 bits, and the public exponent e is 65537.

**Step 2 – Publisher tab (blue) → Create update file**

> Now I am the IT team, on the blue Publisher tab. I create our fake update file. You can see the text: CampusDesk Client, version 1.2.0, and the list of changes. It is marked "fake test file". The file is [size] bytes, and its SHA-256 hash starts with [first 8 characters].

**Step 3 – Generate publisher key pair**

> Next, I generate the IT team's RSA key pair. The key size is 2048 bits and e is 65537. Here is the start of the modulus n. The public key fingerprint starts with [first 8 characters]. The private key stays with the IT team. The public key goes to every device.

**Step 4 – Sign and publish**

> Now I sign the file with the private key and publish it to the update server. The hash of the file is the same as before. The signature is 256 bytes, which is 2048 bits, the same size as the RSA modulus. It starts with [first 8 characters]. The download buttons let anyone get the file, the signature and the public key.

**Step 5a – Device tab (green) → Install publisher public key as trusted**

> Now I am the student laptop, on the green Device tab. First, the device must trust the IT team's public key. I install it. Look: the fingerprint is the same as in step 3.

**Step 5b – Check for update / Download**

> Now the device downloads the file and the signature from the update server, and verifies them with the trusted key.
>
> The result is **VALID**. The update is accepted, and the installed version changes from 1.1.0 to 1.2.0.
>
> This is correct because the file did not change, and the signature was made with the private key that matches the trusted public key. Now Sehaa will show what happens when something changes.

*(about 360 words with clicks ≈ 2:30)*

---

### 4.3 Sehaa — Changed-input tests (4:30 – 7:00)

**[Web app. Label: "Sehaa – Changed-input tests"]**

**Step 6 – Attacker tab (red) → Change one byte**

> Now I am the attacker, on the red Attacker tab. The attacker has access to the update server, but not to the IT team's private key. I change only **one byte** of the published file. At offset [offset], the character "2" becomes "3". So the version changes from 1.2.0 to 1.3.0. This can make a fake file look like a newer update.
>
> Look at the two hashes side by side. One byte changed, but the whole SHA-256 hash is different. The original starts with [first 8], the changed one starts with [first 8].

**Step 7 – Device tab → Check for update / Download**

> Now the device downloads the changed file. The signature is still the old, real one, and the trusted key is still the IT team's key.
>
> The result is **INVALID**. The library raised `cryptography.exceptions.InvalidSignature`, and the update is rejected. You can see this real error in the activity log.

**Step 8 – Attacker tab → Generate attacker key pair**

> For the second test, I generate a new key pair. It has no relation to the IT team's key. Its fingerprint is [first 8], which is different.

**Step 9 – 9a Put original file back → 9b Replace device's trusted key → Device → Check for update**

> First, I put the original, unchanged file back on the server. So the file and the signature are both correct now. Then I replace the device's trusted key with the attacker's public key. Now I check for the update again.
>
> The result is again **INVALID**. The file is correct, but this public key does not match the private key that made the signature.

**Results tab**

> Let us compare the three tests on the Results tab. In Test 1, the file, the signature and the key all match, so it is valid. In Test 2a, the file changed, so its hash changed and the signature no longer matches. In Test 2b, the key is wrong. So the device accepts the update only when **all three** are correct: the same file, the real signature and the correct public key.
>
> Now Alya will show one more test and explain what we learned.

*(about 370 words with clicks ≈ 2:30)*

---

### 4.4 Alya — Extra tests, limitations, improvements, credits (7:00 – 9:40)

**[Web app. Label: "Alya – PSS salt and limitations"]**

**Step 10 – Device → Install publisher public key as trusted, then Publisher → Sign same file again (.sig2)**

> First, I put the IT team's real key back on the device. Now I sign the **same** file a second time. Look at the two signatures side by side. They are **different**, because PSS uses a new random salt each time.

**Step 11 – Device → Check for update / Download**

> And the device says the second signature is also **VALID**. So both signatures are correct for the same file. This randomness is one reason why RSA-PSS is safer than textbook RSA.

**Step 12 – Attacker → 9b Replace device's trusted key → Attacker signs malicious file → Device → Check for update**

> Now the most important limitation. What if the attacker can change the **trusted key on the device**? I replace the trusted key with the attacker's key again. Then the attacker signs a malicious file with the **attacker's private key**.
>
> The device says **VALID** and accepts it. The amber row in the Results table shows a successful attack. The math is correct, but the device trusts the wrong key. So a signature is only as strong as the trust in the public key.
>
> *(Then click "Install publisher public key as trusted" to put the real key back.)*

**Optional Step 13 – Device → Reject older versions ON → Attacker → Replay old version (v1.1.0) → Device → Check for update**

> *(Only if there is time.)* A second limitation is a **rollback** attack. The attacker sends the **old** version 1.1.0. Its signature is real, so the signature check passes. But because we turned on "Reject older versions", the device sees that 1.1.0 is older than the installed version, and rejects it. Without this check, the device installs the old version, with its known bug.

**[Slide 5: Limitations and improvements]**

> So what did we learn? Our tests show **integrity** and **authentication**. If the file changes, or if the key is wrong, the device rejects the update.
>
> But there are limitations. First, the device must have the **correct, trusted** public key. Step 12 showed this. **Improvement:** put the public key inside the device software at installation, or use a certificate from a trusted certificate authority.
>
> Second, a signature alone does not stop a **rollback** to an old, signed update. **Improvement:** put the version number inside the signed data, and reject older versions.
>
> Third, if the private key is stolen, the attacker can sign anything. **Improvement:** keep the private key offline or in a hardware security module.
>
> And last, a signature gives no confidentiality. The file is not hidden.

**[Slide 6: Credits]**

> To conclude: RSA-PSS with SHA-256 lets a device detect any change to an update file, but only when the device trusts the correct public key.
>
> Our references are on the screen. About AI use: [read your AI statement, see section 5].
>
> Member roles: Alia Am explained the case and the method. Fidel showed the setup and the successful test. Sehaa did the changed-file and wrong-key tests. Alya did the PSS salt test, the key-trust demo, the limitations and the conclusion. Thank you.

*(about 480 words with clicks ≈ 2:40, without Step 13)*

---

## 5. Credits slide content

### References

1. K. Moriarty et al., "PKCS #1: RSA Cryptography Specifications Version 2.2", **RFC 8017**, IETF, 2016. https://www.rfc-editor.org/rfc/rfc8017
2. NIST, "Secure Hash Standard (SHS)", **FIPS 180-4**, 2015. https://csrc.nist.gov/pubs/fips/180-4/upd1/final
3. pyca/cryptography documentation – RSA (signing and verification). https://cryptography.io/en/latest/hazmat/primitives/asymmetric/rsa/
4. Flask documentation (web framework for the demo app). https://flask.palletsprojects.com/
5. WIC3002 lecture notes, Topic 7: Public-Key Cryptography and RSA.

### AI-use statement (edit to match what you really did)

> We used Claude (Anthropic) to help us understand the assignment, plan the video and draft the narration. We used Claude Code to build the local demo web app and its tests. We read and checked all explanations, and we ran every test ourselves. All results in this video come from our own runs.

> [!warning]
> The brief says you must state AI use honestly. Do not remove this statement if you used this plan or the app.

### Member contributions

| Member | Contribution |
|---|---|
| Alia Am | Case, security problem, explanation of RSA-PSS + SHA-256 |
| Fidel | Tool setup, key generation, signing, successful verification |
| Sehaa | One-byte change test, wrong-key test, results comparison |
| Alya | PSS salt test, key-trust demo, limitations, improvements, conclusion |

---

## 6. Final check before you submit

- [ ] Video is between 8:00 and 10:00.
- [ ] Group code **G08** and title are correct on the first slide.
- [ ] Browser is full screen at 1920 × 1080. Text and the activity log are readable.
- [ ] Settings / Info tab shows the **cryptography version**.
- [ ] Test 1 shows the green **VALID** card; Tests 2a and 2b show red **INVALID** cards with `InvalidSignature`.
- [ ] All tests are **real screen recordings** of the app, not screenshots.
- [ ] Every member speaks with their **own voice** and has a **name label**.
- [ ] References and AI statement appear at the end.
- [ ] Audio is clear. The link opens without a permission request.
- [ ] File name: `WIC3002_G08_ModernCrypto.mp4`.

## 7. Recording tips

- Before recording: run `python -m pytest` once, start `python app.py`, then press **⟲ Reset demo**.
- If each member records on a different laptop, copy the whole folder **including `demo_data/`**, and do **not** press Reset between parts. Otherwise the keys change between clips.
- Record each person's part as a separate clip, then join them (CapCut, Clipchamp or DaVinci Resolve).
- After each click, wait 1 second so the viewer sees the result card and the new activity-log line.
- Zoom in (or crop) on the result card when you speak about it.
- Practise once with a timer. If you are over 10:00, cut Step 13 first, then make the slide parts shorter. Do not cut the demos.
