# ~/.dotfiles

## Installation

``` sh
FRESH_LOCAL_SOURCE=aanari/dotfiles bash <(curl -sL get.freshshell.com)
```

My dotfiles are managed by [fresh].

## New Mac

`bin/new-mac` sets up a Mac from nothing, in Terminal:

```sh
bash <(curl -fsSL https://raw.githubusercontent.com/aanari/dotfiles/main/bin/new-mac) --always-on
```

It installs the Xcode command line tools and Homebrew, makes an SSH key and
signs in to GitHub, clones these dotfiles, installs Rust, runs the
`Brewfile` (formulae, apps, App Store apps, npm and cargo tools), runs
`fresh` (which also brings in the private files below), installs Claude
Code, and applies `macos.sh` and `macos-spotlight.sh` (keeps Spotlight out of
code, Xcode's build output, and Claude's and Gemini's session files).
`--always-on` adds `macos-always-on.sh` for a
Mac that stays on: no sleep, restart after a power cut, SSH and Screen
Sharing. Every step checks first, so run it again after fixing anything it
stops on; `--dry-run` shows what would run. It ends with the sign-ins only
you can do.

Keep the `Brewfile` current as you install things; `brew bundle check
--no-upgrade` lists what it lacks.

## Claude Code accounts

`claude-as` keeps several Claude accounts signed in at once and switches
between them without the browser. Claude Code keeps one sign-in per config
folder (`CLAUDE_CONFIG_DIR`), so each account gets a folder, `~/.claude-NAME`,
whose settings, `CLAUDE.md`, hooks, plugins and skills are links to `~/.claude`.
Signing in to one account never signs another out; don't `/login` to a
different account inside a folder.

```sh
claude-as add work me@example.com   # once per account: approve it in the browser
claude-as add                       # or every account the private dotfiles list
claude-as                           # list accounts and their sign-ins
claude-as use work                  # plain `claude` is now work, in every pane
claude-as work                      # or run claude as work just once
eval "$(claude-as env work)"        # or pin just this shell to work
```

`use` takes effect in new panes at once and in open ones at their next
prompt; sessions already running keep their account. A project that always
uses one account can pin it: put the `eval` line in its `.envrc` for direnv.

## Private files

What names people and accounts (the Gmail rules, mail logins, Slack
workspaces, the Claude account list) is kept out of this repository, in a
private one checked out at `~/.dotfiles-private`. `fresh` runs
`private-dotfiles`, which clones or pulls it and puts each file in place as
its `links` file says. Edit those files where they are, then save:

```sh
private-dotfiles status                 # what changed
private-dotfiles save "what changed"    # commit and push it
```

On a new Mac, add its SSH key to GitHub before running `fresh`; without it,
this step is skipped and `private-dotfiles` can be run later. Sign-in tokens
are not kept anywhere: gmailctl (`gmailctl init`) and each Claude account
(`claude-as add`) ask once in the browser.

## Gmail filters

Gmail filters are now managed with [gmailctl]; its config is kept in the
private dotfiles (below). Before `gmailctl apply`, run `gmailctl-check`: Gmail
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
