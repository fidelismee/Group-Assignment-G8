import { ActionButton } from "../ui.jsx";

const KEY_ROWS = ["Python", "Crypto library", "Signature scheme", "Hash", "Mask function (MGF)",
  "Salt length", "Key size", "Public exponent e"];

export default function Settings({ info, busy, act, focusStep }) {
  return (
    <div className="cols one">
      <article className={"card grow info-card" + (focusStep === "1" ? " focus" : "")} data-step="1">
        <header>
          <span className="step">Step 1</span>
          <h3>Tool, version and parameters</h3>
          <span className="spacer" />
          <ActionButton id="info" busy={busy} onClick={() => act("info", "/api/info/log")}>
            Print to activity log
          </ActionButton>
        </header>
        <div className="card-body">
          <table className="info">
            <tbody>
              {Object.entries(info || {}).map(([k, v]) => (
                <tr key={k} className={KEY_ROWS.includes(k) ? "key" : ""}><th>{k}</th><td>{v}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </div>
  );
}
