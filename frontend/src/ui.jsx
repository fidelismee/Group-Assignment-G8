// Small shared UI pieces. No crypto happens in the browser: every value shown
// comes from the Flask server, which calls the pyca "cryptography" library.
import { createContext, useContext, useState } from "react";

export const TipContext = createContext(() => {});

export const TIPS = {
  hash: "SHA-256 turns any file into a 32-byte fingerprint. One changed bit gives a completely different hash.",
  salt: "32 random bytes mixed in by PSS. A new salt each time, so the same file gives a different signature.",
  private: "Secret key. Only the IT Team has it. It is used to SIGN.",
  public: "Shared with every device. It is used to VERIFY signatures. It cannot sign.",
  fingerprint: "SHA-256 of the public key. A short, unique ID to check you have the right key.",
  signature: "256 bytes made with the private key. Anyone with the public key can check it.",
  rollback: "Rollback attack: re-sending an OLD release that has a real, valid signature. The version is inside the signed file, so the device can refuse to go back.",
};

// A term with a short explanation. The tooltip is drawn by <TipLayer> with
// position: fixed, so scrolling cards never clip it.
export function Term({ tip, children }) {
  const show = useContext(TipContext);
  const open = (e) => show({ text: TIPS[tip] || tip, rect: e.currentTarget.getBoundingClientRect() });
  return (
    <abbr className="term" tabIndex={0} onMouseEnter={open} onFocus={open}
          onMouseLeave={() => show(null)} onBlur={() => show(null)}>{children}</abbr>
  );
}

export function TipLayer({ tip }) {
  if (!tip) return null;
  const width = 340;
  const left = Math.max(8, Math.min(tip.rect.left, window.innerWidth - width - 8));
  const above = tip.rect.top > 120;
  const style = above
    ? { left, bottom: window.innerHeight - tip.rect.top + 8, maxWidth: width }
    : { left, top: tip.rect.bottom + 8, maxWidth: width };
  return <div className="tip" style={style}>{tip.text}</div>;
}

export function CopyButton({ value }) {
  const [done, setDone] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(value); }
    catch {
      const ta = document.createElement("textarea");
      ta.value = value; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch { /* ignore */ }
      ta.remove();
    }
    setDone(true);
    setTimeout(() => setDone(false), 1200);
  };
  return <button type="button" className={"copy" + (done ? " ok" : "")} onClick={copy}>{done ? "copied" : "copy"}</button>;
}

// rows: [label, value, { copy, strong, plain }]
export function KV({ rows }) {
  const list = rows.filter(Boolean);
  if (!list.length) return null;
  return (
    <dl className="kv">
      {list.map(([label, value, opt = {}], i) => (
        <div className="kv-row" key={i}>
          <dt>{label}</dt>
          <dd>
            <span className={"v" + (opt.strong ? " strong" : "") + (opt.plain ? " plain" : "")}>{value}</span>
            {opt.copy && <CopyButton value={opt.copy === true ? String(value) : opt.copy} />}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function Card({ step, title, extra, grow, focus, className = "", children }) {
  return (
    <article className={`card${grow ? " grow" : ""}${focus ? " focus" : ""} ${className}`} data-step={step}>
      <header>
        {step && <span className="step">Step {step}</span>}
        <h3>{title}</h3>
        {extra}
      </header>
      <div className="card-body">{children}</div>
    </article>
  );
}

export function ActionButton({ id, busy, onClick, children, xl, ghost }) {
  const isBusy = busy === id;
  return (
    <button type="button" className={`btn${xl ? " xl" : ""}${ghost ? " btn-ghost" : ""}${isBusy ? " busy" : ""}`}
            disabled={!!busy} onClick={onClick}>
      {children}
    </button>
  );
}

// Highlight the characters that differ between two strings of equal length.
export function diffChars(a, b) {
  let count = 0;
  const mark = (s, other) => Array.from(s).map((c, i) => {
    if (c === other[i]) return c;
    return <mark key={i}>{c}</mark>;
  });
  for (let i = 0; i < Math.max(a.length, b.length); i++) if (a[i] !== b[i]) count++;
  return [mark(a, b), mark(b, a), count];
}

export function KeyRows(k) {
  if (!k) return [];
  return [
    ["Key size", `${k.key_size} bits`],
    ["e", String(k.e)],
    ["n starts", k.n_start.slice(0, 32) + "…", { copy: k.n_start }],
    [<Term tip="fingerprint">Fingerprint</Term>, k.fingerprint, { copy: true }],
  ];
}

export const OWNER = { publisher: "Publisher (IT Team)", attacker: "ATTACKER key", unknown: "unknown" };
