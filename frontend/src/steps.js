// The demo steps, numbered as in G08-Video-Plan-and-Script.md section 2.
export const STEPS = [
  { id: "1", who: "Fidel", tab: "settings", text: "Settings → Print tool info to the log" },
  { id: "2", who: "Fidel", tab: "publisher", text: "Publisher → Create update file" },
  { id: "3", who: "Fidel", tab: "publisher", text: "Publisher → Generate publisher key pair" },
  { id: "4", who: "Fidel", tab: "publisher", text: "Publisher → Sign and publish" },
  { id: "5a", who: "Fidel", tab: "device", text: "Device → Install publisher key as trusted" },
  { id: "5b", who: "Fidel", tab: "device", text: "Device → Check for update (expect VALID)" },
  { id: "6", who: "Sehaa", tab: "attacker", text: "Attacker → Change one byte" },
  { id: "7", who: "Sehaa", tab: "device", text: "Device → Check for update (expect INVALID)" },
  { id: "8", who: "Sehaa", tab: "attacker", text: "Attacker → Generate attacker key pair" },
  { id: "9", who: "Sehaa", tab: "attacker", text: "Attacker → 9a put original back, 9b replace key, then Device → Check" },
  { id: "10", who: "Alya", tab: "publisher", text: "Device → re-install publisher key, then Publisher → Sign same file again" },
  { id: "11", who: "Alya", tab: "device", text: "Device → Check for update (.sig2, expect VALID)" },
  { id: "12", who: "Alya", tab: "attacker", text: "Optional: Attacker → replace key + sign malicious file, then Device → Check" },
  { id: "13", who: "Alya", tab: "attacker", text: "Optional: Device → Reject older ON, Attacker → Replay old version, Device → Check" },
];

export const ROLE_OF_TAB = { publisher: "pub", device: "dev", attacker: "att", settings: "set", results: "res" };

// Which steps are done since the last reset, read from the real log and results.
export function doneSteps(state) {
  const done = new Set();
  if (!state) return done;
  const log = state.log;
  let start = 0;
  log.forEach((e, i) => { if (e.title === "Reset demo") start = i + 1; });
  for (const e of log.slice(start)) {
    if (e.title === "Error") continue;
    if (e.step === "5") done.add("5a");
    else if (["1", "2", "3", "4", "6", "8", "10"].includes(e.step)) done.add(e.step);
  }
  const fromResult = { "1": "5b", "2a": "7", "2b": "9", extra: "11", L1: "12", L2: "13", L3: "13" };
  for (const r of state.results) if (fromResult[r.test]) done.add(fromResult[r.test]);
  return done;
}
