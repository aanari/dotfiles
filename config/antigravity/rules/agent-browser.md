---
trigger: always_on
description: "Use the agent-browser MCP server for browser work."
---

# Browser

- For browser work, use the `agent-browser` MCP server's tools: a Chrome of its own, already running on this Mac, with its own logins.
- If a site there needs a sign-in, say so and ask the user to run `agent-browser open URL` and sign in. Do not sign in yourself.
- If its tools cannot reach the browser, run `agent-browser start` and try again.
