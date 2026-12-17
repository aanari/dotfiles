# ~/.dotfiles

## Installation

``` sh
FRESH_LOCAL_SOURCE=aanari/dotfiles bash <(curl -sL get.freshshell.com)
```

My dotfiles are managed by [fresh].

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
