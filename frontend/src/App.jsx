import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { TipContext, TipLayer } from "./ui.jsx";
import { ROLE_OF_TAB, STEPS, doneSteps } from "./steps.js";
import Publisher from "./panels/Publisher.jsx";
import Device from "./panels/Device.jsx";
import Attacker from "./panels/Attacker.jsx";
import Settings from "./panels/Settings.jsx";
import Results from "./panels/Results.jsx";

const TABS = [
  ["publisher", "Publisher", "Faculty IT Team", "Creates the update, holds the private key and signs every release."],
  ["device", "Device", "Student laptop", "Downloads the update over HTTP and verifies it with the key it trusts."],
  ["attacker", "Attacker", "network / server", "Can change files and replay old ones, but has no publisher private key."],
  ["settings", "Settings", "tool and version", "Read live from the running Python process."],
  ["results", "Results", "test summary", "Each row comes from a real device check."],
];
// Text-size multipliers on top of the automatic, window-height-based size (see styles.css).
const SCALES = [0.8, 0.9, 1, 1.1, 1.2, 1.3];

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
};

export default function App() {
  const [state, setState] = useState(null);
  const [info, setInfo] = useState(null);
  const [defaultText, setDefaultText] = useState("");
  const [text, setText] = useState("");
  const [tab, setTab] = useState(() => store.get("g08-tab") || "publisher");
  const [busy, setBusy] = useState(null);
  const [toast, setToast] = useState(null);
  const [tip, setTip] = useState(null);
  const [focusStep, setFocusStep] = useState(null);
  const [checkSeq, setCheckSeq] = useState(0);
  const [logOpen, setLogOpen] = useState(() => store.get("g08-log") !== "closed");
  const [scale, setScale] = useState(() => SCALES.find((z) => String(z) === store.get("g08-zoom")) || 1);
  const toastTimer = useRef();

  const showToast = useCallback((msg) => {
    setToast(msg);
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 4500);
  }, []);

  const act = useMemo(() => {
    const fn = async (key, url, body, method = "POST") => {
      setBusy(key);
      try {
        const resp = await fetch(url, {
          method,
          headers: body ? { "Content-Type": "application/json" } : {},
          body: body ? JSON.stringify(body) : undefined,
        });
        const data = await resp.json().catch(() => ({ error: `Server error ${resp.status}` }));
        if (data.state) setState(data.state);
        if (!resp.ok) throw new Error(data.error || resp.statusText);
        if (key === "check") setCheckSeq((n) => n + 1);
        return data.result;
      } catch (err) {
        showToast(err.message);
        return undefined;
      } finally {
        setBusy(null);
      }
    };
    fn.toast = showToast;
    return fn;
  }, [showToast]);

  useEffect(() => {
    act("load", "/api/state", undefined, "GET");
    fetch("/api/info").then((r) => r.json()).then((d) => {
      setInfo(d.info);
      setDefaultText(d.default_text);
      setText((t) => t || d.default_text);
    });
  }, [act]);

  useEffect(() => { store.set("g08-tab", tab); }, [tab]);
  useEffect(() => {
    document.documentElement.style.setProperty("--zoom", String(scale));
    store.set("g08-zoom", String(scale));
  }, [scale]);

  // Scroll a highlighted card into view, then drop the highlight.
  useEffect(() => {
    if (!focusStep) return undefined;
    const id = requestAnimationFrame(() => {
      document.querySelector(".card.focus")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    });
    const t = setTimeout(() => setFocusStep(null), 1800);
    return () => { cancelAnimationFrame(id); clearTimeout(t); };
  }, [focusStep, tab]);

  const toggleTheme = () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark"
      : window.matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    store.set("g08-theme", root.dataset.theme);
  };

  const reset = async () => {
    await act("reset", "/api/reset");
    setText(defaultText);
  };

  const done = useMemo(() => doneSteps(state), [state]);
  // Next = first unfinished step after the latest finished one (so skipping Step 1 doesn't stick).
  const lastDone = STEPS.reduce((last, s, i) => (done.has(s.id) ? i : last), -1);
  const next = STEPS.slice(lastDone + 1).find((s) => !done.has(s.id)) || STEPS.find((s) => !done.has(s.id));
  const nextText = next ? nextHint(next, state) : null;
  // Device checks are run from other tabs too: switch to the Device tab so the verdict is on screen.
  const checkOnDevice = () => { setTab("device"); act("check", "/api/device/check"); };
  const goStep = (s) => { setTab(s.tab); setFocusStep(s.id); };
  const [, title, subtitle, blurb] = TABS.find((t) => t[0] === tab);
  const served = state?.served;

  return (
    <TipContext.Provider value={setTip}>
      <div className={`app role-${ROLE_OF_TAB[tab]}${logOpen ? "" : " log-closed"}`}>
        <div className="utility">
          <span className="utility-note">
            Course project demo · WIC3002 Cryptography · Group G08 · <b>Not an official government website</b>
          </span>
          <div className="utility-tools">
            <Clock />
            <span className="sep" />
            <span className="tool-label">Text size</span>
            <button type="button" onClick={() => setScale(SCALES[Math.max(0, SCALES.indexOf(scale) - 1)])}
                    disabled={scale === SCALES[0]} aria-label="Smaller text">A−</button>
            <button type="button" onClick={() => setScale(1)} aria-label="Default text size">A</button>
            <button type="button" onClick={() => setScale(SCALES[Math.min(SCALES.length - 1, SCALES.indexOf(scale) + 1)])}
                    disabled={scale === SCALES[SCALES.length - 1]} aria-label="Larger text">A+</button>
            <span className="sep" />
            <button type="button" onClick={toggleTheme}>Light / Dark</button>
          </div>
        </div>

        <header className="masthead">
          <div className="brand">
            <Emblem />
            <div className="brand-text">
              <span className="agency">Faculty IT Team <i>(fictional)</i></span>
              <h1>Software Update Verification Portal</h1>
              <span className="tagline">CampusDesk Client v1.2.0 · RSA-PSS with SHA-256 · <b className="fake">FAKE TEST DATA</b></span>
            </div>
          </div>
          <div className="mast-actions">
            <div className={`served k-${served?.kind || "none"}`} title="What the update server is serving now">
              <span className="served-label">Update server now serves</span>
              <b><span className="dot" />{served ? `${served.file_label} · ${served.sig_label}` : "nothing yet"}</b>
            </div>
            <button type="button" className="reset" onClick={reset} disabled={!!busy}>Reset demo</button>
          </div>
        </header>

        <nav className="menubar" role="tablist">
          {TABS.map(([id, label, sub]) => (
            <button key={id} type="button" role="tab" aria-selected={tab === id}
                    className={`tab t-${ROLE_OF_TAB[id]}${tab === id ? " active" : ""}`} onClick={() => setTab(id)}>
              <span className="sw" />{label}
              <small>{sub}</small>
              {id === "results" && state && <span className="count">{state.results.length}/7</span>}
            </button>
          ))}
        </nav>

        <div className="body">
          <main className="workspace">
            <StepRail done={done} next={next} nextText={nextText} onGo={goStep} />
            <div className="panel-head">
              <div className="crumb">Home <span>›</span> {title}</div>
              <h2>{title} <span className="role-sub">{subtitle}</span></h2>
              <p>{blurb}</p>
            </div>
            <div className="page" key={tab}>
              {!state ? <div className="loading">Loading…</div> : (
                <>
                  {tab === "publisher" && <Publisher state={state} busy={busy} act={act} focusStep={focusStep} checkOnDevice={checkOnDevice}
                                                     text={text} setText={setText} defaultText={defaultText} />}
                  {tab === "device" && <Device state={state} busy={busy} act={act} focusStep={focusStep} checkSeq={checkSeq} />}
                  {tab === "attacker" && <Attacker state={state} busy={busy} act={act} focusStep={focusStep} checkOnDevice={checkOnDevice} />}
                  {tab === "settings" && <Settings info={info} busy={busy} act={act} focusStep={focusStep} />}
                  {tab === "results" && <Results state={state} />}
                </>
              )}
            </div>
          </main>

          <LogPanel log={state?.log || []} open={logOpen}
                    onToggle={() => { setLogOpen(!logOpen); store.set("g08-log", logOpen ? "closed" : "open"); }} />
        </div>

        <div className={"toast" + (toast ? " show" : "")} role="status">{toast}</div>
        <TipLayer tip={tip} />
      </div>
    </TipContext.Provider>
  );
}

// The next thing to click, made more precise for steps that have several clicks.
function nextHint(step, state) {
  if (!state) return step.text;
  const served = state.served?.kind;
  const owner = state.trusted_key?.owner;
  if (step.id === "7" && served === "tampered") return "Device → Check for update (expect INVALID)";
  if (step.id === "9") {
    if (served !== "original") return "Attacker → 9a · Put original file back";
    if (owner !== "attacker") return "Attacker → 9b · Replace device's trusted key";
    return "9c · Device → Check for update (expect INVALID)";
  }
  if (step.id === "10" && owner !== "publisher") return "Device → Install publisher public key as trusted, then Publisher → Sign same file again";
  if (step.id === "11" && served === "sig2") return "Device → Check for update (.sig2, expect VALID)";
  return step.text;
}

// A generic shield emblem (not a real government crest).
function Emblem() {
  return (
    <svg className="emblem" viewBox="0 0 64 72" aria-hidden="true">
      <path d="M32 2 L60 12 V36 C60 53 47 64 32 70 C17 64 4 53 4 36 V12 Z" fill="#0b2a5b" stroke="#c9a227" strokeWidth="3" />
      <path d="M32 10 L52 17 V36 C52 48 43 56 32 61 C21 56 12 48 12 36 V17 Z" fill="none" stroke="#c9a227" strokeWidth="1.5" />
      <text x="32" y="42" textAnchor="middle" fontFamily="Arial, sans-serif" fontWeight="700" fontSize="16" fill="#ffffff">G08</text>
    </svg>
  );
}

function Clock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  const date = now.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  return <span className="clock">{date} · {now.toLocaleTimeString("en-GB")}</span>;
}

function StepRail({ done, next, nextText, onGo }) {
  const groups = ["Fidel", "Sehaa", "Alya"];
  return (
    <div className="rail">
      <span className="rail-title">Demo steps</span>
      {groups.map((who) => (
        <div className="rail-group" key={who}>
          <span className="who">{who}</span>
          {STEPS.filter((s) => s.who === who).map((s) => (
            <button key={s.id} type="button" title={`Step ${s.id}: ${s.text}`} onClick={() => onGo(s)}
                    className={`chip c-${ROLE_OF_TAB[s.tab]}${done.has(s.id) ? " done" : ""}${next?.id === s.id ? " next" : ""}`}>
              {s.id}
            </button>
          ))}
        </div>
      ))}
      <div className="rail-next">
        {next ? (
          <button type="button" className="next-link" onClick={() => onGo(next)} title="Go to this step">
            <b>Next · Step {next.id}</b> {nextText}
          </button>
        ) : <b>All steps done ✓</b>}
      </div>
    </div>
  );
}

function LogPanel({ log, open, onToggle }) {
  const body = useRef(null);
  const seen = useRef(0);
  useEffect(() => {
    if (body.current && log.length !== seen.current) body.current.scrollTop = body.current.scrollHeight;
    seen.current = log.length;
  }, [log, open]);

  return (
    <aside className={"log" + (open ? "" : " closed")}>
      <div className="log-head">
        <button type="button" className="log-toggle" onClick={onToggle} title={open ? "Hide log" : "Show log"}>
          {open ? "»" : "«"}
        </button>
        <span className="log-title">Activity log</span>
        {open && <span className="log-note">real library calls and output</span>}
      </div>
      {open && (
        <div className="log-body" ref={body}>
          {!log.length && <div className="entry"><div className="l">Waiting for the first action…</div></div>}
          {log.map((e, i) => (
            <div className={`entry r-${e.role}`} key={i}>
              <div className="h">
                <span className="t">{e.time}</span>
                <span className="s">{e.step === "check" ? "CHECK" : e.step === "-" || e.step === "!" ? e.role.toUpperCase() : "STEP " + e.step}</span>
                <span className="title">{e.title}</span>
              </div>
              {e.lines.map((l, j) => {
                const bad = /INVALID|REJECTED/.test(l);
                const good = !bad && /: VALID|ACCEPTED/.test(l);
                return <div key={j} className={"l" + (bad ? " bad" : good ? " good" : "")}>{l}</div>;
              })}
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}
