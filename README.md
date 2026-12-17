# ~/.dotfiles

## Installation

``` sh
FRESH_LOCAL_SOURCE=aanari/dotfiles bash <(curl -sL get.freshshell.com)
```

My dotfiles are managed by [fresh].

## Claude Code accounts

`claude-as` keeps several Claude accounts signed in at once and switches
between them without the browser. Claude Code keeps one sign-in per config
folder (`CLAUDE_CONFIG_DIR`), so each account gets a folder, `~/.claude-NAME`,
whose settings, `CLAUDE.md`, hooks, plugins and skills are links to `~/.claude`.
Signing in to one account never signs another out; don't `/login` to a
different account inside a folder.

```sh
claude-as add work me@example.com   # once per account: approve it in the browser
claude-as                           # list accounts and their sign-ins
claude-as use work                  # plain `claude` is now work, in every pane
claude-as work                      # or run claude as work just once
eval "$(claude-as env work)"        # or pin just this shell to work
```

`use` takes effect in new panes at once and in open ones at their next
prompt; sessions already running keep their account. A project that always
uses one account can pin it: put the `eval` line in its `.envrc` for direnv.

## Gmail filters

Gmail filters are now managed with [gmailctl]; its config stays private in
`~/.config/gmailctl`. Before `gmailctl apply`, run `gmailctl-check`: Gmail
accepts a filter whose query multiplies out too far (a negated group of
`(from:x subject:y)` pairs doubles per pair), and its query still matches in
search, but Gmail silently never runs it on incoming mail. The script prints
each rule's expansion and fails above 128; 256 was measured to run, 512 not.

```sh
gmailctl-check && gmailctl --config ~/.config/gmailctl apply
```

The older tooling below (`gmail-filter-apply`, `gmail-inbox-analyze`) is
superseded and kept for reference. It managed a private
`~/.config/gmail-filters/filters.toml`; this public repository contains only an
example.

After authenticating with `gws-auth-gmail-settings`, import the current Gmail
state once:

```sh
gmail-filter-apply --import-current ~/.config/gmail-filters/filters.toml
```

Edit that file, then inspect and apply the reconciliation plan:

```sh
gmail-filter-apply
gmail-filter-apply --apply
```

Existing inbox mail is never changed by the normal apply. Backfill a reviewed
rule separately, and only prune filters previously managed by this tool:

```sh
gmail-filter-apply --only github-notifications --backfill
gmail-filter-apply --only github-notifications --backfill --apply
gmail-filter-apply --prune --apply
```

`gmail-inbox-analyze` remains a proposal generator. Review its output rather
than treating inferred categories as policy.

[fresh]: http://freshshell.com
[gmailctl]: https://github.com/mbrt/gmailctl
