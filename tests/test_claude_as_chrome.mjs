// The claude-as Chrome extension (config/chrome/claude-as) against a fake
// Chrome: node --test tests/test_claude_as_chrome.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

import { orgOf, restoreDetails, snapshot, stillValid } from "../config/chrome/claude-as/cookies.js";

const BACKGROUND = new URL("../config/chrome/claude-as/background.js", import.meta.url);
const DAY = 86400;
const now = () => Date.now() / 1000;

function account(org, { expires = now() + DAY } = {}) {
  return [
    { name: "sessionKey", value: `sk-${org}`, domain: ".claude.ai", hostOnly: false, path: "/",
      secure: true, httpOnly: true, sameSite: "lax", session: false, expirationDate: expires },
    { name: "lastActiveOrg", value: org, domain: ".claude.ai", hostOnly: false, path: "/",
      secure: true, httpOnly: false, sameSite: "lax", session: true },
    { name: "__Host-device", value: `dev-${org}`, domain: "claude.ai", hostOnly: true, path: "/",
      secure: true, httpOnly: true, sameSite: "strict", session: true },
  ];
}

// Just enough of chrome.* for background.js.
function fakeChrome({ cookies = [], tabs = [], onLoad = () => {} } = {}) {
  const jar = cookies.map((c) => ({ ...c, storeId: "0" }));
  const listeners = { cookie: [], updated: [], message: [] };
  const sent = [];
  const created = [];
  const reloaded = [];
  const removedTabs = [];
  let nextTab = 100;
  const fireLoaded = (id) =>
    setTimeout(() => {
      onLoad(jar);
      for (const f of listeners.updated) f(id, { status: "complete" });
    }, 5);
  const chrome = {
    runtime: {
      getManifest: () => ({ version: "1.0" }),
      connectNative: () => ({
        postMessage: (m) => sent.push(m),
        onMessage: { addListener: (f) => listeners.message.push(f) },
        onDisconnect: { addListener: () => {} },
      }),
      onStartup: { addListener: () => {} },
      onInstalled: { addListener: () => {} },
    },
    alarms: { create: () => {}, onAlarm: { addListener: () => {} } },
    cookies: {
      getAll: async ({ domain }) => jar.filter((c) => c.domain.replace(/^\./, "").endsWith(domain)),
      remove: async ({ name, url }) => {
        const host = new URL(url).hostname;
        const at = jar.findIndex((c) => c.name === name && c.domain.replace(/^\./, "") === host);
        if (at >= 0) jar.splice(at, 1);
      },
      set: async (d) => {
        if (d.name.startsWith("__Host-") && d.domain) throw new Error("__Host- cookies take no domain");
        const host = new URL(d.url).hostname;
        const cookie = { ...d, domain: d.domain || host, hostOnly: !d.domain, session: !d.expirationDate, storeId: "0" };
        delete cookie.url;
        jar.push(cookie);
        for (const f of listeners.cookie) f({ removed: false, cookie });
      },
      onChanged: { addListener: (f) => listeners.cookie.push(f) },
    },
    tabs: {
      query: async () => tabs.filter((t) => t.url.startsWith("https://claude.ai/")),
      create: async ({ url, active }) => {
        const tab = { id: nextTab++, url, active };
        created.push(tab);
        fireLoaded(tab.id);
        return tab;
      },
      reload: async (id) => {
        reloaded.push(id);
        fireLoaded(id);
      },
      remove: async (id) => removedTabs.push(id),
      onUpdated: {
        addListener: (f) => listeners.updated.push(f),
        removeListener: (f) => listeners.updated.splice(listeners.updated.indexOf(f), 1),
      },
    },
  };
  return { chrome, jar, sent, created, reloaded, removedTabs, listeners };
}

let loads = 0;
async function start(options) {
  const fake = fakeChrome(options);
  globalThis.chrome = fake.chrome;
  globalThis.CLAUDE_AS_SETTLE_MS = 10;
  globalThis.CLAUDE_AS_SIGN_IN_SETTLE_MS = 20;
  await import(`${BACKGROUND.href}?run=${loads++}`);
  assert.deepEqual(fake.sent.shift(), { type: "hello", version: "1.0" });
  fake.want = async (message) => {
    for (const f of fake.listeners.message) f({ type: "want", ...message });
    for (let i = 0; i < 200 && !fake.sent.some((m) => m.type === "result"); i++) {
      await new Promise((r) => setTimeout(r, 5));
    }
  };
  return fake;
}

const result = (fake) => fake.sent.find((m) => m.type === "result");

test("orgOf names the signed-in organization, or null", () => {
  assert.equal(orgOf(account("ORG-A")), "org-a");
  assert.equal(orgOf(account("org-a").slice(1)), null, "no session cookie");
  assert.equal(orgOf(account("org-a", { expires: now() - 5 })), null, "session cookie expired");
  const quoted = account("org-a");
  quoted[1].value = encodeURIComponent('"org-a"');
  assert.equal(orgOf(quoted), "org-a");
});

test("restoreDetails puts host-only and __Host- cookies back without a domain", () => {
  const [session, org, device] = account("org-a");
  assert.equal(restoreDetails(session).domain, ".claude.ai");
  assert.equal(restoreDetails(session).url, "https://claude.ai/");
  assert.equal(restoreDetails(org).expirationDate, undefined);
  assert.equal("domain" in restoreDetails(device), false);
  assert.equal(restoreDetails({ ...org, sameSite: "no_restriction", secure: false }).secure, true);
  assert.deepEqual(stillValid(account("org-a", { expires: now() - 5 })).map((c) => c.name), ["lastActiveOrg", "__Host-device"]);
  assert.equal(snapshot([{ ...session, partitionKey: { topLevelSite: "x" } }]).length, 0);
});

test("switching keeps the account it leaves and puts the wanted one back", async () => {
  const fake = await start({ cookies: account("org-a") });
  await fake.want({ org: "org-b", cookies: snapshot(account("org-b")) });
  const save = fake.sent.find((m) => m.type === "save");
  assert.equal(save.org, "org-a");
  assert.deepEqual(save.cookies.map((c) => c.value), ["sk-org-a", "org-a", "dev-org-a"]);
  assert.deepEqual(result(fake), { type: "result", state: "switched", org: "org-b", message: "" });
  assert.equal(orgOf(fake.jar), "org-b");
  assert.deepEqual(fake.jar.map((c) => c.value).sort(), ["dev-org-b", "org-b", "sk-org-b"]);
  // No claude.ai tab was open: one opened in the background and closed again.
  assert.equal(fake.created.length, 1);
  assert.equal(fake.created[0].active, false);
  assert.deepEqual(fake.removedTabs, [fake.created[0].id]);
});

test("open claude.ai tabs are reloaded, not replaced", async () => {
  const fake = await start({ cookies: account("org-a"), tabs: [{ id: 7, url: "https://claude.ai/chat/1" }] });
  await fake.want({ org: "org-b", cookies: snapshot(account("org-b")) });
  assert.equal(result(fake).state, "switched");
  assert.deepEqual(fake.reloaded, [7]);
  assert.equal(fake.created.length, 0);
});

test("the account already signed in is left alone", async () => {
  const fake = await start({ cookies: account("org-a") });
  await fake.want({ org: "ORG-A", cookies: [] });
  assert.equal(result(fake).state, "already");
  assert.equal(fake.sent.some((m) => m.type === "save"), false);
  assert.equal(fake.jar.length, 3);
});

test("an account with nothing kept opens claude.ai's sign-in and reports it", async () => {
  const fake = await start({ cookies: account("org-a") });
  await fake.want({ org: "org-b", cookies: [] });
  assert.equal(result(fake).state, "sign_in");
  assert.equal(fake.jar.length, 0, "the old account's cookies are gone");
  assert.equal(fake.created[0].url, "https://claude.ai/login");
  assert.equal(fake.created[0].active, true);
  fake.sent.length = 0;
  for (const cookie of account("org-b")) await fake.chrome.cookies.set(restoreDetails(cookie));
  await new Promise((r) => setTimeout(r, 80));
  assert.deepEqual(result(fake), { type: "result", state: "signed_in", org: "org-b", message: "" });
});

test("a sign-in that claude.ai no longer honours asks for a new one", async () => {
  const revoke = (jar) => {
    const at = jar.findIndex((c) => c.name === "sessionKey");
    if (at >= 0) jar.splice(at, 1);
  };
  const fake = await start({ cookies: account("org-a"), onLoad: revoke });
  await fake.want({ org: "org-b", cookies: snapshot(account("org-b")) });
  assert.equal(result(fake).state, "sign_in");
  assert.equal(fake.created.at(-1).url, "https://claude.ai/login");
});
