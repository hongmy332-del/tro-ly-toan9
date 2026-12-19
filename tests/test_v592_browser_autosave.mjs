import assert from "node:assert/strict";
import fs from "node:fs/promises";

const src = await fs.readFile(new URL("../browser_autosave_v592.js", import.meta.url), "utf8");
assert.match(src, /localStorage\.setItem/);
assert.match(src, /localStorage\.getItem/);
assert.doesNotMatch(src, /\bfetch\s*\(|XMLHttpRequest|sendBeacon/);
const { default: render } = await import("data:text/javascript," + encodeURIComponent(src));
const saved = new Map();
global.window = {
  localStorage: {
    getItem: key => saved.has(key) ? saved.get(key) : null,
    setItem: (key, val) => saved.set(key, val),
    removeItem: key => saved.delete(key),
  },
};
function mount(data) {
  const updates = {};
  const label = {textContent: ""};
  render({
    data, parentElement: {querySelector: () => label},
    setStateValue: (k, v) => {updates[k] = v;},
  });
  return {updates, label: label.textContent};
}
const sample = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x1", turns: 2, problem: "Bài toán giả định"},
});
mount({enabled: false, snapshot: sample});
assert.equal(saved.size, 0, "No automatic storage without opt-in");
mount({enabled: true, snapshot: sample});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sample);
const reading = mount({enabled: false, snapshot: null});
assert.ok(reading.label.includes("chưa bật"));
mount({clear_id: "reset-1", enabled: false, snapshot: null});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), undefined);
mount({clear_id: "reset-1", enabled: true, snapshot: sample});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sample,
  "Repeated clear token must not erase a newer lesson");
const stale = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x1", turns: 1, problem: "Bài toán giả định"},
});
mount({enabled: true, snapshot: stale});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sample,
  "Lower-turn snapshot must not overwrite more recent one");
const competing = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x2", turns: 3, problem: "Bài hoàn toàn khác"},
});
const conflict = mount({enabled: true, snapshot: competing});
assert.match(conflict.label, /CHƯA được tự lưu/);
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sample,
  "A different task must not silently erase the old recovery");
mount({clear_id: "reset-2", enabled: false, snapshot: null});
mount({clear_id: "reset-2", enabled: true, snapshot: competing});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), competing,
  "An explicitly replaced prior task permits fresh autosave");
// Regression: the student's "Replace old backup" button must persist a new
// task in ONE atomic write, not clear old data and lose the replacement.
const sessionA = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x3", turns: 1, problem: "Bài 13 giả định"},
});
const sessionB = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x4", turns: 1, problem: "Bài 17 giả định"},
});
mount({clear_id: "reset-3", enabled: false});
mount({enabled: true, snapshot: sessionA});
const expectedConflict = mount({enabled: true, snapshot: sessionB});
assert.match(expectedConflict.label, /CHƯA được tự lưu/);
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sessionA);
const atomic = mount({enabled: true, snapshot: sessionB, replace_id: "confirm-1"});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sessionB);
assert.equal(atomic.updates.replaced_id, "confirm-1");
assert.equal(atomic.updates.recovery, sessionB);
const retry = mount({enabled: true, snapshot: sessionB, replace_id: "confirm-1"});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sessionB);
assert.equal(retry.updates.replaced_id, "confirm-1");
// If Chrome site data is cleared while a tab stays open, the same text
// must be saved again. Earlier module-level lastSave incorrectly blocked it.
saved.delete("toan9.v592.autosave.chapterV");
mount({enabled: true, snapshot: sessionB});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), sessionB,
  "Autosave must recover from browser storage being cleared");

// Unicode text may occupy >250 KB despite being <250K JS characters.
const multibyte = JSON.stringify({
  format: "tro-ly-toan9-session", version: 1,
  session: {id: "x5", turns: 1, problem: "Đ".repeat(130000)},
});
const priorSafe = saved.get("toan9.v592.autosave.chapterV");
const tooLarge = mount({enabled: true, snapshot: multibyte, replace_id: "confirm-oversize"});
assert.equal(saved.get("toan9.v592.autosave.chapterV"), priorSafe,
  "Oversized UTF-8 snapshot must not replace existing backup");
assert.match(tooLarge.label, /Không lưu|250 KB|250000|CHƯA tự lưu/);
console.log("V5.9.2 browser autosave: PASS");
