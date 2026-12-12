import { ActionButton, Card, KV, OWNER, Term } from "../ui.jsx";

export default function Device({ state, busy, act, focusStep, checkSeq }) {
  const tk = state.trusted_key;
  return (
    <div className="cols dev">
      <div className="stack">
        <Card step="5a" title="Trusted publisher key" focus={focusStep === "5a"}>
          {tk ? (
            <KV rows={[
              ["Owner", OWNER[tk.owner] || tk.owner, { strong: true, plain: true }],
              [<Term tip="fingerprint">Fingerprint</Term>, tk.fingerprint, { copy: true }],
            ]} />
          ) : <p className="hint">No trusted key installed yet.</p>}
          <div className="row">
            <ActionButton id="install" busy={busy} onClick={() => act("install", "/api/device/install-key")}>
              Install publisher public key as trusted
            </ActionButton>
          </div>
        </Card>

        <Card step="13" title="Update policy" focus={focusStep === "13"}>
          <label className="switch">
            <input type="checkbox" checked={state.reject_older} disabled={!!busy}
                   onChange={(e) => act("policy", "/api/device/reject-older", { value: e.target.checked })} />
            <span className="track"><span className="knob" /></span>
            <span>Reject older versions (<Term tip="rollback">rollback</Term> protection)</span>
          </label>
          <div className="installed">
            <span>Installed version</span>
            <b>v{state.installed_version}</b>
          </div>
        </Card>
      </div>

      <Card step="5b · 7 · 9 · 11" title="Check for update" grow
            focus={["5b", "7", "9", "11", "12"].includes(focusStep)}>
        <ActionButton id="check" xl busy={busy} onClick={() => act("check", "/api/device/check")}>
          ⬇ Check for update / Download
        </ActionButton>
        <Verdict c={state.last_check} seq={checkSeq} />
        {state.last_check && <Inputs c={state.last_check} />}
      </Card>
    </div>
  );
}

function Verdict({ c, seq }) {
  if (!c) {
    return (
      <div className="verdict idle">
        <div className="stamp">NO CHECK YET</div>
        <div className="verdict-sub">Press the button to download the update over HTTP and verify it.</div>
      </div>
    );
  }
  let cls, stamp, sub, exc = null;
  if (!c.valid) {
    cls = "bad"; stamp = "INVALID – InvalidSignature – update rejected";
    exc = `raised ${c.exception}`;
    sub = "The device refuses to install this file.";
  } else if (!c.accepted) {
    cls = "warn"; stamp = "VALID signature – update REJECTED";
    sub = c.reason;
  } else {
    cls = "ok"; stamp = "VALID – update accepted";
    sub = <>Installed version v{c.installed_before} → <b>v{c.installed_after}</b></>;
  }
  return (
    <div className={`verdict ${cls}`} key={seq}>
      <div className="stamp">{stamp}</div>
      {exc && <div className="exc">{exc}</div>}
      <div className="verdict-sub">{sub}</div>
    </div>
  );
}

function Inputs({ c }) {
  return (
    <>
      <h4 className="sub-h">Inputs used <span>checked at {c.time}</span></h4>
      <KV rows={[
        ["File", `${c.file_name} + ${c.sig_name}  (v${c.version})`],
        [<Term tip="hash">File SHA-256</Term>, c.file_sha256, { copy: true }],
        [<Term tip="signature">Signature start</Term>, `${c.sig_start} (${c.sig_len} bytes)`, { copy: c.sig_start }],
        [<Term tip="fingerprint">Key fingerprint</Term>, c.fingerprint, { copy: true }],
        ["Key owner", OWNER[c.key_owner] || c.key_owner, { strong: true, plain: true }],
      ]} />
    </>
  );
}
