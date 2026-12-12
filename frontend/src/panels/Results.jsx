const TESTS = [
  ["1", "Valid file", "Step 5"],
  ["2a", "One byte changed", "Steps 6–7"],
  ["2b", "Unrelated public key", "Steps 8–9"],
  ["extra", "Same file signed twice (PSS salt)", "Steps 10–11"],
  ["L1", "Device trusts attacker key", "Step 12"],
  ["L2", "Rollback, protection OFF", "Step 13"],
  ["L3", "Rollback, protection ON", "Step 13"],
];

export default function Results({ state }) {
  const byTest = Object.fromEntries(state.results.map((r) => [r.test, r]));
  return (
    <div className="cols one">
      <article className="card grow">
        <div className="card-body">
          <table className="results">
            <thead>
              <tr><th>Test</th><th>File</th><th>Signature</th><th>Public key</th><th>Result</th></tr>
            </thead>
            <tbody>
              {TESTS.map(([id, desc, step]) => {
                const r = byTest[id];
                if (!r) {
                  return (
                    <tr key={id} className="pending">
                      <td>{id}<span className="desc">{step}</span></td>
                      <td colSpan={3}>{desc}</td>
                      <td>not run yet</td>
                    </tr>
                  );
                }
                const cls = r.result.includes("attack succeeds") ? "warn"
                  : r.result.startsWith("INVALID") || !r.ok ? "bad" : "ok";
                return (
                  <tr key={id + r.time} className="fresh">
                    <td>{id}<span className="desc">{step}</span></td>
                    <td>{r.file}<span className="desc">{desc}</span></td>
                    <td className={id === "extra" ? "mono small" : ""}>{r.signature}</td>
                    <td>{r.public_key}</td>
                    <td className={`res ${cls}`}>{r.result}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </article>
    </div>
  );
}
