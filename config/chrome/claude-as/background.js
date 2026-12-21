// claude-as for Chrome. Claude in Chrome follows whatever account claude.ai
// is signed in to in this Chrome profile, and Claude Code only drives a
// browser signed in to its own account. So this keeps claude.ai signed in to
// the account `claude-as use` picked, by swapping claude.ai's cookies.
//
// bin/claude-as-chrome is the other half (Chrome's native messaging host):
// it says which account is wanted, sends that account's kept cookies, and
// keeps each account's cookies in the macOS keychain, never in a repo.
//
// Messages from the host:   {type: "want", org, name, email, cookies}
// Messages to the host:     {type: "hello"}
//                           {type: "save", org, cookies}   (before switching away)
//                           {type: "result", state, org, message}
//   state: already | switched | sign_in (a sign-in tab opened) |
//          signed_in | other_account (after that sign-in) | failed

import { orgOf, restoreDetails, snapshot, stillValid, urlOf } from "./cookies.js";

const HOST = "com.dotfiles.claude_as";
// Time for Claude in Chrome's claude.ai script to see a change, and for a
// sign-in's cookies to settle. Tests set shorter ones.
const SETTLE_MS = globalThis.CLAUDE_AS_SETTLE_MS ?? 4000;
const SIGN_IN_SETTLE_MS = globalThis.CLAUDE_AS_SIGN_IN_SETTLE_MS ?? 2000;

let port = null;
let queue = Promise.resolve();
let waitingFor = null; // the org a sign-in tab was opened for

function send(message) {
  try {
    if (port) port.postMessage(message);
  } catch (e) {
    port = null;
  }
}

function report(state, org, message) {
  send({ type: "result", state, org, message: message || "" });
}

function connect() {
  if (port) return;
  try {
    port = chrome.runtime.connectNative(HOST);
  } catch (e) {
    port = null;
    return;
  }
  port.onMessage.addListener((message) => {
    queue = queue
      .then(() => handle(message))
      .catch((e) => report("failed", message && message.org, String((e && e.message) || e)));
  });
  port.onDisconnect.addListener(() => {
    port = null;
  });
  send({ type: "hello", version: chrome.runtime.getManifest().version });
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function claudeCookies() {
  return chrome.cookies.getAll({ domain: "claude.ai" });
}

async function clearClaude() {
  for (const cookie of await claudeCookies()) {
    const details = { url: urlOf(cookie), name: cookie.name, storeId: cookie.storeId };
    if (cookie.partitionKey) details.partitionKey = cookie.partitionKey;
    await chrome.cookies.remove(details);
  }
}

function loaded(tabId, timeout = 20000) {
  return new Promise((resolve) => {
    const done = () => {
      chrome.tabs.onUpdated.removeListener(listener);
      clearTimeout(timer);
      resolve();
    };
    const listener = (id, change) => {
      if (id === tabId && change.status === "complete") done();
    };
    const timer = setTimeout(done, timeout);
    chrome.tabs.onUpdated.addListener(listener);
  });
}

// Load claude.ai so Claude in Chrome's page script sees the new sign-in and
// follows it: reload the claude.ai tabs that are open, or open one in the
// background and close it again.
async function nudge() {
  const tabs = await chrome.tabs.query({ url: ["https://claude.ai/*"] });
  if (tabs.length) {
    const first = loaded(tabs[0].id);
    await Promise.all(tabs.map((tab) => chrome.tabs.reload(tab.id).catch(() => {})));
    await first;
    await sleep(SETTLE_MS);
    return;
  }
  const tab = await chrome.tabs.create({ url: "https://claude.ai/new", active: false });
  await loaded(tab.id);
  await sleep(SETTLE_MS);
  await chrome.tabs.remove(tab.id).catch(() => {});
}

async function askToSignIn(want) {
  waitingFor = want;
  await chrome.tabs.create({ url: "https://claude.ai/login", active: true });
  report("sign_in", want);
}

async function handle(message) {
  if (!message || message.type !== "want") return;
  const want = String(message.org || "").toLowerCase();
  if (!want) return report("failed", "", "that account has no claude.ai sign-in yet");
  const cookies = await claudeCookies();
  const current = orgOf(cookies);
  if (current === want) {
    waitingFor = null;
    return report("already", want);
  }
  if (current) send({ type: "save", org: current, cookies: snapshot(cookies) });
  await clearClaude();
  const kept = stillValid(message.cookies);
  if (!kept.some((c) => /^sessionKey/.test(c.name))) return askToSignIn(want);
  for (const cookie of kept) {
    try {
      await chrome.cookies.set(restoreDetails(cookie));
    } catch (e) {
      // One cookie that will not go back (a changed attribute rule) does not
      // stop the rest; whether the sign-in survived is checked below.
    }
  }
  await nudge();
  // claude.ai drops a session it no longer honours (signed out elsewhere).
  if (orgOf(await claudeCookies()) !== want) {
    await clearClaude();
    return askToSignIn(want);
  }
  waitingFor = null;
  report("switched", want);
}

// After a sign-in tab opened: say which account it ended up signed in to.
let settleTimer = null;
chrome.cookies.onChanged.addListener((change) => {
  if (!waitingFor || !/claude\.ai$/.test(change.cookie.domain)) return;
  if (!/^(sessionKey|lastActiveOrg)/.test(change.cookie.name)) return;
  clearTimeout(settleTimer);
  settleTimer = setTimeout(async () => {
    const org = orgOf(await claudeCookies());
    if (!org || !waitingFor) return;
    if (org === waitingFor) {
      report("signed_in", org);
      waitingFor = null;
    } else {
      report("other_account", org, waitingFor);
    }
  }, SIGN_IN_SETTLE_MS);
});

chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
chrome.alarms.create("connect", { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(connect);
connect();
