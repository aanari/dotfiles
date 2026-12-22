# Homebrew Bundle file: what this Mac runs, so another can be set up from it.
# bin/new-mac runs it (after trusting the third-party packages it names);
# by hand: brew bundle --file ~/.dotfiles/Brewfile
#
# Not here on purpose:
#   zinit (config/zshrc): bat, fd, delta, dust, just, tldr, zsh-completions
#   NoMachine: Homebrew's cask points at a download that no longer exists
#     (stuck at 9.8.2 since July 2026), and one failed entry fails the whole
#     bundle; bin/new-mac lists it to install by hand.
#   rustup (bin/new-mac installs it): rust and cargo
#   Apple (Xcode command line tools, macOS): git, curl, ssh. Apple's ssh works
#     with the login keychain; Xcode's git ships the osxkeychain helper config.
#   PragmataPro, which needs a licence: the private dotfiles.
#   Apps with no Homebrew or App Store install: bin/new-mac lists them.
# Left out: what a December 2026 review found unused (apps never opened,
# tools never run), games and emulators, TurboTax, jailbreak tools,
# benchmarks, and deprecated casks (Alacritty, Chromium, chromedriver and
# others). Containers run on Apple's container, not Docker Desktop.
# Before dropping a tool, check Claude sessions' commands too, not only shell
# history: they run tools that are never typed ("used by Claude in Alpha").

# Taps. Homebrew loads a third-party tap's packages only once each is trusted;
# bin/new-mac trusts exactly the ones named below.
tap "anomalyco/tap"
tap "davey-hughes/tap"
tap "deepanshumishraa/tap"
tap "gammons/tap"
tap "oven-sh/bun"
tap "rjyo/moshi"
tap "steipete/tap"
tap "stripe/stripe-cli"
tap "thecasualcoder/stable"

# Core utilities
brew "coreutils"
brew "gnutls"
brew "grep"
brew "entr"

# Modern replacements for Unix tools
brew "ripgrep"      # Better grep
brew "btop"         # Better top: every core, memory, Apple GPU, processes
brew "zoxide"       # Better cd
brew "fzf"          # fuzzy finder: Tab completion (fzf-tab) and Ctrl-R need it
brew "eza"          # Better ls

# Shell and terminal
brew "zsh"
brew "tmux"
brew "direnv"
brew "mosh"         # for the Moshi app's Mosh connections (moshi-hook host setup)
brew "asciinema"
brew "anomalyco/tap/opencode"

# Git and GitHub
brew "gh"           # GitHub CLI
brew "lazygit"
brew "gitleaks"     # used by Claude in Alpha

# Editors and docs
brew "neovim"
brew "tree-sitter-cli" # Required by nvim-treesitter main branch
brew "grip"         # GitHub Markdown preview
brew "mddog"        # Markdown in the terminal
brew "deepanshumishraa/tap/leaf" # PDFs, Markdown and articles in the terminal
brew "texlive"

# Languages and version managers
brew "python"       # what /opt/homebrew/bin/python3 is; dotfiles scripts use it
brew "node"
brew "go"
brew "deno"
brew "oven-sh/bun/bun"
brew "pyenv"
brew "rbenv"
brew "pipx"
brew "pnpm"
brew "pytest"
brew "elan-init"    # Lean; used by Claude in Alpha (toolchains in ~/.elan)

# Build tools
brew "cmake"
brew "bazel"
brew "bear"
brew "clang-format"
brew "gradle"       # used by Claude in Alpha
brew "include-what-you-use"

# Apple platforms
brew "cocoapods"
brew "fastlane"
brew "swift-protobuf" # protoc-gen-swift; used by Claude in Alpha

# Data
brew "jq"
brew "csvkit"
brew "visidata"
brew "thecasualcoder/stable/csvdiff"

# Databases
brew "postgresql@17", link: true # psql, and a local server if needed
brew "sqlite"
brew "supabase"

# Cloud and network
brew "awscli"
brew "cloud-sql-proxy" # Alpha's database; used by Claude in Alpha
brew "k6"           # load testing; used by Claude in Alpha
brew "rclone"       # used by Claude in Alpha
brew "stripe/stripe-cli/stripe"
brew "wget"
brew "serve"        # static file server
brew "hugo"

# Containers: Apple's container, with socktainer serving Docker's API on it
brew "container"
brew "socktainer"
brew "docker"         # the CLI and compose plugin; used by Claude in Alpha
brew "docker-compose"

# Google and mail
brew "gmailctl"     # Gmail filters; config in the private dotfiles
brew "gogcli"
brew "googleworkspace-cli"

# Media
brew "imagemagick"
brew "ffmpeg"
brew "yt-dlp"

# Mac utilities
brew "tree"
brew "macmon"       # Apple Silicon: P/E core clusters, GPU, power draw (no sudo)
brew "mole"         # clean up the Mac
brew "tccutil"
brew "mas"          # App Store apps, below
brew "rjyo/moshi/moshi-hook"

# iMessage in the terminal (reads ~/Library/Messages, so the terminal needs
# Full Disk Access; sending asks once to control Messages)
brew "steipete/tap/imsg"        # read, watch and send from the command line
brew "davey-hughes/tap/tapback" # TUI on top of imsg; config/tapback

# Apps: terminals, editors, development
cask "ghostty"
cask "rex-app"
cask "vibetunnel"
cask "gcloud-cli"
cask "android-commandlinetools"

# Apps: AI and browsers
cask "claude"
cask "chatgpt"
cask "google-chrome"
cask "tor-browser"

# Apps: communication
cask "slack"
cask "gammons/tap/slk" # terminal Slack client; signs in through the Slack app above
cask "zoom"

# Apps: security, sync and backup
cask "1password"
cask "1password-cli"
cask "gpg-suite-no-mail"
cask "dropbox"
cask "onedrive"
cask "backblaze"

# Apps: remote access
cask "teamviewer"

# Apps: Mac utilities
cask "bartender"
cask "aldente"
cask "amethyst"
cask "scroll-reverser"
cask "soundsource"
cask "spotmenu"
cask "grandperspective"
cask "imageoptim"

# Apps: documents and media
cask "obsidian"
cask "adobe-acrobat-reader"
cask "vlc"
cask "inkscape"
cask "jellyfin"
cask "snagit"
cask "tailscale-app"      # not the App Store copy: the two installed side by side fight over the connection

# App Store apps (sign in to the App Store first; mas cannot)
mas "ColorSlurp", id: 1287239339
mas "Dato", id: 1470584107
mas "DevCleaner", id: 1388020431
mas "Gifski", id: 1351639930
mas "iStat Menus", id: 6499559693
mas "Keka", id: 470158793
mas "Kindle", id: 302584613
mas "Microsoft Excel", id: 462058435
mas "PCalc", id: 403504866
mas "PDF Expert", id: 1055273043
mas "SimCleaner", id: 6755651521
mas "Telegram", id: 747648890
mas "Things", id: 904280696
mas "Xcode", id: 497799835

# Global packages outside Homebrew
npm "@earendil-works/pi-coding-agent"
npm "@openai/codex"
npm "@unocss/language-server"
npm "ccusage"
npm "chrome-devtools-mcp" # drives bin/agent-browser's Chrome for Claude
cask "cuadriver"          # computer use for agents: apps driven in the background (cua-driver mcp)
npm "firebase-tools"
npm "svgo"
npm "vercel"
npm "yarn"

cargo "cargo-audit"
cargo "cargo-llvm-cov"
cargo "cargo-zigbuild"
cargo "lsd"
cargo "xsv"
cargo "zip-password-finder"
