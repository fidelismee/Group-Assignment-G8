import { ActionButton, Card, KV, KeyRows, Term, diffChars } from "../ui.jsx";

export default function Publisher({ state, busy, act, focusStep, text, setText, defaultText, checkOnDevice }) {
  const s1 = state.last_sign;
  const s2 = state.last_sign2;

  return (
    <div className="cols pub">
      <Card step="2" title="Update file" grow focus={focusStep === "2"}
            extra={<span className="tag-fake">FAKE TEST FILE</span>}>
        <label className="lbl" htmlFor="updateText">update_v1.2.bin (editable)</label>
        <textarea id="updateText" spellCheck={false} value={text} onChange={(e) => setText(e.target.value)} />
        <div className="row">
          <ActionButton id="create" busy={busy}
                        onClick={() => act("create", "/api/publisher/create-file", { text })}>
            Create update file
          </ActionButton>
          {text !== defaultText && (
            <button type="button" className="link" onClick={() => setText(defaultText)}>Restore default text</button>
          )}
        </div>
        {state.update_file && (
          <KV rows={[
            ["Size", `${state.update_file.size} bytes`],
            [<Term tip="hash">SHA-256</Term>, state.update_file.sha256, { copy: true }],
          ]} />
        )}
      </Card>

      <div className="stack">
        <Card step="3" title="Publisher key pair" focus={focusStep === "3"}>
          <p className="hint">RSA 2048-bit, e = 65537. The <Term tip="private">private key</Term> stays here;
            the <Term tip="public">public key</Term> goes to every device.</p>
          <ActionButton id="pubkey" busy={busy} onClick={() => act("pubkey", "/api/publisher/keygen")}>
            Generate publisher key pair
          </ActionButton>
          <KV rows={KeyRows(state.publisher_key)} />
        </Card>

        <Card step="4" title="Sign and publish" focus={focusStep === "4"}>
          <p className="hint"><Term tip="hash">Hash</Term> with SHA-256, sign with the private key
            (PSS + random <Term tip="salt">salt</Term>), upload to the update server.</p>
          <ActionButton id="sign" busy={busy} onClick={() => act("sign", "/api/publisher/sign", { text })}>
            Sign and publish
          </ActionButton>
          {s1 && (
            <KV rows={[
              ["File SHA-256", s1.sha256, { copy: true }],
              [<Term tip="signature">Signature</Term>, `${s1.sig_len} bytes (${s1.sig_len * 8} bits)`, { strong: true }],
              ["First 64 hex", s1.sig_start, { copy: true }],
            ]} />
          )}
        </Card>
      </div>

      <div className="stack">
        <Card step="10" title="Sign the same file again" focus={focusStep === "10"}>
          <p className="hint">Makes <code>update_v1.2.bin.sig2</code> and publishes it. PSS uses a new random
            salt, so the signature should be different.</p>
          <ActionButton id="sign2" busy={busy} onClick={() => act("sign2", "/api/publisher/sign-again")}>
            Sign same file again (.sig2)
          </ActionButton>
          {state.trusted_key && state.trusted_key.owner !== "publisher" && (
            <p className="warn-note">The device still trusts the <b>attacker</b> key (from Step 9). Re-install the
              publisher key on the Device first, or Step 11 will show INVALID.</p>
          )}
          {s2 && <SigCompare s2={s2} />}
          {s2 && state.served?.kind === "sig2" && (
            <div className="row">
              <ActionButton id="check" busy={busy} ghost onClick={checkOnDevice}>Step 11 · Check on Device →</ActionButton>
            </div>
          )}
        </Card>

        <Card title="Downloads" className="downloads-card">
          {state.downloads.length ? (
            <div className="downloads">
              {state.downloads.map((n) => (
                <a key={n} href={`/download/${encodeURIComponent(n)}`} download>⬇ {n}</a>
              ))}
            </div>
          ) : <p className="hint">Appear after Step 4.</p>}
        </Card>
      </div>
    </div>
  );
}

function SigCompare({ s2 }) {
  const [a, b, n] = diffChars(s2.sig1_start, s2.sig2_start);
  return (
    <>
      <div className="compare one">
        <div className="box"><h4>.sig (first)</h4><div className="hash">{a}</div></div>
        <div className="box changed"><h4>.sig2 (second)</h4><div className="hash">{b}</div></div>
      </div>
      <p className="note">Same file, same key. Signatures are <b>{s2.different ? "DIFFERENT" : "the same"}</b>
        {" "}({n} of 64 hex characters differ).</p>
    </>
  );
}
