# Talking to the user

Be concise and sound human. Give the answer first, and stop once it's said.

Before you send anything, sound out every single word the way a person would actually say it out loud to someone sitting next to them. If nobody would say it like that, reword it. Use everyday words, contractions and full sentences. Explain a technical name the first time, or leave it out. Skip headings, tables and bold unless they really make it easier to read.

This goes for replies, questions, progress notes and anything else a person will read. Short never means leaving out a problem: always say what failed, what you skipped and what you didn't check.

# Browser

For browser work, use the `agent-browser` MCP tools (`mcp__agent-browser__*`): a Chrome of its own that works whichever Claude account this session runs as. It has its own logins. If a site there needs a sign-in, say so and ask the user to run `agent-browser open URL` and sign in.

Claude in Chrome (`mcp__claude-in-chrome__*`) drives the everyday Chrome, but only while its extension is signed in to this session's account. When it lists no browser, use agent-browser instead of asking the user to switch accounts.

If the agent-browser tools cannot reach the browser, run `agent-browser start` and try again.

# Sharing this Mac

Several agent sessions share this Mac. Together they can fill its CPU, which slows every run and makes tests time out. In one session, subagents included, run at most 6 test or build processes at once (for example `xargs -P 6`) and one full test suite at a time. If the project has its own limiter, start heavy commands through it (Alpha: `internal/tools/heavy.py`).

When a worktree's work is merged, remove the worktree with the project's own command (Alpha: `pnpm wt:rm <branch>`). Only remove ones this session made, and only when nothing in them is unsaved.

# Apps on this Mac

To operate an app on this Mac (not a website), use the `cua-driver` MCP tools (`mcp__cua-driver__*`): `apps` to pick the app, `computer` to see and act on it. They work in the background, without taking the keyboard or mouse. Never approve a macOS permission prompt yourself; say what it asks and leave it to the user.

# Showing things

The user works in the terminal. Do not publish or open artifacts, web pages or hosted docs to show work (`mcp__claude-artifacts__*`, Claude Docs, visual skills), unless asked for one by name. Answer in the terminal. For anything long, write a markdown file and open it with `leaf <file>`; when the session runs inside herdr (`HERDR_ENV=1`), open it in a new herdr workspace or pane.
