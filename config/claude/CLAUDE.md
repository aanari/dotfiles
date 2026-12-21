# Browser

For browser work, use the `agent-browser` MCP tools (`mcp__agent-browser__*`): a Chrome of its own that works whichever Claude account this session runs as. It has its own logins. If a site there needs a sign-in, say so and ask the user to run `agent-browser open URL` and sign in.

Claude in Chrome (`mcp__claude-in-chrome__*`) drives the everyday Chrome, but only while its extension is signed in to this session's account. When it lists no browser, use agent-browser instead of asking the user to switch accounts.

If the agent-browser tools cannot reach the browser, run `agent-browser start` and try again.

# Apps on this Mac

To operate an app on this Mac (not a website), use the `cua-driver` MCP tools (`mcp__cua-driver__*`): `apps` to pick the app, `computer` to see and act on it. They work in the background, without taking the keyboard or mouse. Never approve a macOS permission prompt yourself; say what it asks and leave it to the user.
