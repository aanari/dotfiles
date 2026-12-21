// claude.ai cookies: which account they sign in, and how to keep and put
// them back with chrome.cookies. Kept apart from background.js so that
// tests/test_claude_as_chrome.mjs can run it under node.

// The organization claude.ai is signed in to: the lastActiveOrg cookie, when
// a session cookie is there too. Each claude-as account (a personal plan)
// has its own organization, so this names the account. null when signed out.
export function orgOf(cookies) {
  const now = Date.now() / 1000;
  const live = cookies.filter((c) => c.session || !c.expirationDate || c.expirationDate > now);
  const signedIn = live.some((c) => /^sessionKey/.test(c.name));
  const org = live.find((c) => c.name === "lastActiveOrg");
  if (!signedIn || !org || !org.value) return null;
  return decodeURIComponent(org.value).replace(/^"|"$/g, "").toLowerCase();
}

export function urlOf(cookie) {
  const host = cookie.domain.replace(/^\./, "");
  return `https://${host}${cookie.path || "/"}`;
}

// What to keep of each cookie. Partitioned cookies belong to other sites'
// frames, not to the claude.ai sign-in, so they stay out.
export function snapshot(cookies) {
  return cookies
    .filter((c) => !c.partitionKey)
    .map((c) => {
      const kept = {
        name: c.name,
        value: c.value,
        domain: c.domain,
        hostOnly: !!c.hostOnly,
        path: c.path || "/",
        secure: !!c.secure,
        httpOnly: !!c.httpOnly,
        sameSite: c.sameSite || "unspecified",
        session: !!c.session,
      };
      if (!c.session && c.expirationDate) kept.expirationDate = c.expirationDate;
      return kept;
    });
}

// Saved cookies still worth putting back.
export function stillValid(cookies, now = Date.now() / 1000) {
  return (cookies || []).filter((c) => c.session || !c.expirationDate || c.expirationDate > now);
}

// chrome.cookies.set details that recreate a kept cookie as it was: a
// host-only cookie (and any __Host- one) must be set without a domain.
export function restoreDetails(cookie) {
  const details = {
    url: urlOf(cookie),
    name: cookie.name,
    value: cookie.value,
    path: cookie.path || "/",
    secure: !!cookie.secure,
    httpOnly: !!cookie.httpOnly,
    sameSite: cookie.sameSite || "unspecified",
  };
  if (!cookie.hostOnly && !cookie.name.startsWith("__Host-")) details.domain = cookie.domain;
  if (!cookie.session && cookie.expirationDate) details.expirationDate = cookie.expirationDate;
  if (details.sameSite === "no_restriction") details.secure = true;
  return details;
}
