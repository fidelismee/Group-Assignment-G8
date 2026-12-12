import { useEffect, useState } from "react";
import { ActionButton, Card, KV, KeyRows, diffChars } from "../ui.jsx";

export default function Attacker({ state, busy, act, focusStep, checkOnDevice }) {
  const [bytes, setBytes] = useState(null);
  const [offset, setOffset] = useState(null);
  const [newChar, setNewChar] = useState("3");
  const fileHash = state.update_file?.sha256;

  // Load the publisher's file for the hex view whenever it changes.
  useEffect(() => {
    let live = true;
    if (!fileHash) { setBytes(null); setOffset(null); return; }
    fetch("/api/attacker/preview").then((r) => (r.ok ? r.json() : null)).then((d) => {
      if (!live || !d) return;
      setBytes(Uint8Array.from(atob(d.result.b64), (c) => c.charCodeAt(0)));
      setOffset((o) => (o === null ? d.result.default_offset : o));
    });
    return () => { live = false; };
  }, [fileHash]);

  const off = bytes && offset !== null ? Math.max(0, Math.min(bytes.length - 1, offset)) : 0;
  const charOk = newChar.length === 1 && newChar.charCodeAt(0) < 256;
  const t = state.last_tamper;
  const restored = state.served?.kind === "original";
  const keySwapped = state.trusted_key?.owner === "attacker";
  const checkBtn = (label) => (
    <ActionButton id="check" busy={busy} ghost onClick={checkOnDevice}>{label}</ActionButton>
  );

  return (
    <div className="cols att">
      <Card step="6" title="Change one byte" grow focus={focusStep === "6"}>
        <p className="hint">Click a byte or type an offset. Default: version <code>1.2.0</code> → <code>1.3.0</code>.
          The server keeps the <b>original</b> signature.</p>
        {bytes ? <HexView bytes={bytes} off={off} onPick={setOffset} /> :
          <div className="hexview empty">Publish the update first (Step 4).</div>}
        <div className="row tamper-row">
          <label>Offset <input type="number" min="0" max={bytes ? bytes.length - 1 : 0} value={offset ?? 0}
                               onChange={(e) => setOffset(Number(e.target.value))} /></label>
          <label>New character <input type="text" maxLength={1} value={newChar}
                                      onChange={(e) => setNewChar(e.target.value)} /></label>
          {bytes && <span className="mono muted">{showByte(bytes[off])} → {charOk ? showByte(newChar.charCodeAt(0)) : "?"}</span>}
          <ActionButton id="tamper" busy={busy}
                        onClick={() => charOk
                          ? act("tamper", "/api/attacker/tamper", { offset: off, new_byte: newChar.charCodeAt(0) })
                          : act.toast("Type exactly one character for the new byte.")}>
            Change one byte
          </ActionButton>
        </div>
        {t && <TamperResult t={t} />}
        {t && state.served?.kind === "tampered" && <div className="row">{checkBtn("Step 7 · Check on Device →")}</div>}
      </Card>

      <div className="att-side">
        <Card step="8" title="Attacker key pair" focus={focusStep === "8"}>
          <ActionButton id="attkey" busy={busy} onClick={() => act("attkey", "/api/attacker/keygen")}>
            Generate attacker key pair
          </ActionButton>
          <KV rows={KeyRows(state.attacker_key).slice(3)} />
        </Card>

        <Card step="9" title="Wrong / replaced public key" focus={focusStep === "9"}>
          <p className="hint">For Test 2b: undo the file change, make the device trust the attacker key,
            then check on the Device.</p>
          <div className="row">
            <ActionButton id="restore" busy={busy} onClick={() => act("restore", "/api/attacker/restore")}>
              {restored ? "✓ " : ""}9a · Put original file back
            </ActionButton>
            <ActionButton id="replace" busy={busy} onClick={() => act("replace", "/api/attacker/replace-key")}>
              {keySwapped ? "✓ " : ""}9b · Replace device's trusted key
            </ActionButton>
            {checkBtn("9c · Check on Device →")}
          </div>
          <p className="substeps">
            <span className={restored ? "ok" : ""}>{restored ? "✓" : "○"} server serves the original file</span>
            <span className={keySwapped ? "ok" : ""}>{keySwapped ? "✓" : "○"} device trusts the attacker key</span>
          </p>
        </Card>

        <Card step="12" title="Sign a malicious file" focus={focusStep === "12"}>
          <p className="hint">Signed with the <b>attacker</b> private key. VALID only if the device trusts the wrong key.</p>
          <ActionButton id="malicious" busy={busy} onClick={() => act("malicious", "/api/attacker/sign-malicious")}>
            Attacker signs malicious file
          </ActionButton>
          {state.served?.kind === "malicious" && <div className="row">{checkBtn("Check on Device →")}</div>}
        </Card>

        <Card step="13" title="Replay old version" focus={focusStep === "13"}>
          <p className="hint">Serves the genuine, validly signed <b>v1.1.0</b>. The Device toggle can block it.</p>
          <ActionButton id="replay" busy={busy} onClick={() => act("replay", "/api/attacker/replay-old")}>
            Replay old version (v1.1.0)
          </ActionButton>
          {state.served?.kind === "old" && (
            <div className="row">
              {checkBtn("Check on Device →")}
              <span className="muted">Reject older versions: <b>{state.reject_older ? "ON" : "OFF"}</b></span>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function showByte(b) {
  return `0x${b.toString(16).padStart(2, "0")}` + (b >= 32 && b < 127 ? ` '${String.fromCharCode(b)}'` : "");
}

function HexView({ bytes, off, onPick }) {
  const rowOf = Math.floor(off / 16);
  const lastRow = Math.ceil(bytes.length / 16) - 1;
  const first = Math.max(0, Math.min(rowOf - 2, lastRow - 5));
  const rows = [];
  for (let r = first; r <= Math.min(lastRow, first + 5); r++) {
    const hex = [], chars = [];
    for (let i = r * 16; i < r * 16 + 16; i++) {
      if (i >= bytes.length) { hex.push(<span key={i} className="pad">  </span>); continue; }
      const b = bytes[i];
      const cls = i === off ? "sel" : "";
      hex.push(<span key={i} className={cls} onClick={() => onPick(i)}>{b.toString(16).padStart(2, "0")}</span>);
      const ch = b === 10 ? "↵" : b >= 32 && b < 127 ? String.fromCharCode(b) : "·";
      chars.push(<span key={i} className={cls} onClick={() => onPick(i)}>{ch}</span>);
    }
    rows.push(
      <div className="hexrow" key={r}>
        <span className="off">{(r * 16).toString(16).padStart(4, "0")}</span>
        <span className="bytes">{hex}</span>
        <span className="chars">{chars}</span>
      </div>,
    );
  }
  return <div className="hexview">{rows}</div>;
}

function TamperResult({ t }) {
  const [a, b, n] = diffChars(t.sha_original, t.sha_changed);
  return (
    <>
      <div className="compare">
        <div className="box"><h4>Old byte @ {t.offset}</h4><div className="byte">{t.old_byte}</div></div>
        <div className="box changed"><h4>New byte @ {t.offset}</h4><div className="byte">{t.new_byte}</div></div>
        <div className="box"><h4>SHA-256 original</h4><div className="hash">{a}</div></div>
        <div className="box changed"><h4>SHA-256 changed</h4><div className="hash">{b}</div></div>
      </div>
      <p className="note">1 byte changed → <b>{n} of 64</b> hash characters changed. File version is now
        {" "}<b>v{t.version_changed}</b>.</p>
    </>
  );
}
