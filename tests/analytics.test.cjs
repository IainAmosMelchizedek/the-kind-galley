const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync("assets/analytics.js", "utf8");

function runAnalytics({ optedOut = false, noticeSeen = false, gpc = false, storageAvailable = true } = {}) {
  const storage = new Map();
  if (optedOut) storage.set("kg-analytics-optout", "1");
  if (noticeSeen) storage.set("kg-notice-seen", "1");
  const notice = { hidden: true };
  const dismiss = { addEventListener(event, handler) { this.handler = handler; } };
  const toggle = {
    checked: false,
    disabled: false,
    addEventListener(event, handler) { this.handler = handler; },
  };
  const status = { textContent: "" };
  const requests = [];
  const console = { warn() {} };
  const document = {
    head: { appendChild(script) { requests.push(script.src); } },
    createElement() { return {}; },
    getElementById(id) {
      return {
        "analytics-notice": notice,
        "analytics-notice-dismiss": dismiss,
        "analytics-toggle": toggle,
        "analytics-status": status,
      }[id] || null;
    },
  };
  const window = {
    console,
    navigator: { globalPrivacyControl: gpc },
    localStorage: {
      getItem(key) {
        if (!storageAvailable) throw new Error("storage unavailable");
        return storage.get(key) || null;
      },
      setItem(key, value) {
        if (!storageAvailable) throw new Error("storage unavailable");
        storage.set(key, value);
      },
      removeItem(key) {
        if (!storageAvailable) throw new Error("storage unavailable");
        storage.delete(key);
      },
    },
  };
  vm.runInNewContext(source, { window, document, Date });
  return { dismiss, notice, requests, status, storage, toggle };
}

test("default visit loads both analytics tags and shows a dismissible notice once", () => {
  const firstVisit = runAnalytics();
  assert.deepEqual(firstVisit.requests, [
    "https://www.googletagmanager.com/gtag/js?id=G-LJ627SY7E5",
    "https://www.clarity.ms/tag/zo2zwu01iw",
  ]);
  assert.equal(firstVisit.notice.hidden, false);
  firstVisit.dismiss.handler();
  assert.equal(firstVisit.notice.hidden, true);
  assert.equal(firstVisit.storage.get("kg-notice-seen"), "1");
  assert.equal(runAnalytics({ noticeSeen: true }).notice.hidden, true);
});

test("saved opt-out loads neither analytics tag and suppresses the notice", () => {
  const page = runAnalytics({ optedOut: true });
  assert.deepEqual(page.requests, []);
  assert.equal(page.notice.hidden, true);
  assert.equal(page.toggle.checked, false);
  assert.equal(page.status.textContent, "Analytics are off for this browser.");
});

test("turning analytics off stores the choice and hides the notice", () => {
  const page = runAnalytics();
  page.toggle.checked = false;
  page.toggle.handler();
  assert.equal(page.storage.get("kg-analytics-optout"), "1");
  assert.equal(page.status.textContent, "Analytics are off for this browser.");
  assert.equal(page.notice.hidden, true);
});

test("Global Privacy Control disables analytics and the preference switch", () => {
  const page = runAnalytics({ gpc: true });
  assert.deepEqual(page.requests, []);
  assert.equal(page.notice.hidden, true);
  assert.equal(page.toggle.checked, false);
  assert.equal(page.toggle.disabled, true);
  assert.equal(page.status.textContent, "Off: your browser's Global Privacy Control signal is on.");
});

test("unavailable storage defaults to analytics enabled and reports an unsaved opt-out", () => {
  const page = runAnalytics({ storageAvailable: false });
  assert.equal(page.requests.length, 2);
  assert.equal(page.notice.hidden, false);
  assert.equal(page.toggle.checked, true);
  page.toggle.checked = false;
  page.toggle.handler();
  assert.equal(page.toggle.checked, true);
  assert.equal(page.status.textContent, "Your choice could not be saved in this browser.");
});
