# Homebrew Bundle file: what this Mac runs, so another can be set up from it.
# bin/new-mac runs it (after trusting the third-party packages it names);
# by hand: brew bundle --file ~/.dotfiles/Brewfile
#
# Not here on purpose:
#   zinit (config/zshrc): bat, fd, fzf, delta, dust, just, tldr, zsh-completions
#   rustup (bin/new-mac installs it): rust and cargo
#   Apple (Xcode command line tools, macOS): git, curl, ssh. Apple's ssh works
#     with the login keychain; Xcode's git ships the osxkeychain helper config.
#   Fonts that need a licence (PragmataPro and others): the private dotfiles.
#   Apps with no Homebrew or App Store install: bin/new-mac lists them.
# Left out: games and emulators, TurboTax, jailbreak tools, benchmarks, and
# deprecated casks (Alacritty, Chromium, chromedriver, Disk Inventory X,
# Goneovim, LangGraph Studio).

# Taps. Homebrew loads a third-party tap's packages only once each is trusted;
# bin/new-mac trusts exactly the ones named below.
tap "anomalyco/tap"
tap "davey-hughes/tap"
tap "deepanshumishraa/tap"
tap "gammons/tap"
tap "janreges/tap"
tap "manaflow-ai/cmux"
tap "oven-sh/bun"
tap "rjyo/moshi"
tap "steipete/tap"
tap "stripe/stripe-cli"
tap "thecasualcoder/stable"

# Core utilities
brew "coreutils"
brew "gnutls"
brew "grep"
brew "make"
brew "pigz"
brew "entr"

# Modern replacements for Unix tools
brew "ripgrep"      # Better grep
brew "btop"         # Better top: every core, memory, Apple GPU, processes
brew "zoxide"       # Better cd
brew "eza"          # Better ls

# Shell and terminal
brew "zsh"
brew "tmux"
brew "starship"
brew "direnv"
brew "mosh"
brew "asciinema"
brew "anomalyco/tap/opencode"

# Git and GitHub
brew "gh"           # GitHub CLI
brew "lazygit"
brew "git-filter-repo"
brew "gitleaks"

# Editors and docs
brew "neovim"
brew "tree-sitter-cli" # Required by nvim-treesitter main branch
brew "grip"         # GitHub Markdown preview
brew "mddog"        # Markdown in the terminal
brew "deepanshumishraa/tap/leaf" # PDFs, Markdown and articles in the terminal
brew "texlive"

# Languages and version managers
brew "python"       # what /opt/homebrew/bin/python3 is; dotfiles scripts use it
brew "python@3.12"
brew "node"
brew "go"
brew "deno"
brew "oven-sh/bun/bun"
brew "zig"
brew "gcc"
brew "pyenv"
brew "rbenv"
brew "elan-init"    # Lean
brew "pipx"
brew "pnpm"
brew "pytest"

# Build tools
brew "cmake"
brew "ninja"
brew "automake"
brew "bazel"
brew "bear"
brew "gradle"
brew "clang-format"
brew "include-what-you-use"
brew "dylibbundler"

# Apple platforms
brew "cocoapods"
brew "fastlane"
brew "xcbeautify"
brew "swift-protobuf"
brew "libimobiledevice"

# Data
brew "jq"
brew "csvkit"
brew "visidata"
brew "thecasualcoder/stable/csvdiff"
brew "dolt"

# Databases
brew "postgresql@15", link: true # the linked psql
brew "postgresql@17"
brew "mysql-client"
brew "sqlite"
brew "supabase"

# Cloud and network
brew "awscli"
brew "cloud-sql-proxy"
brew "stripe/stripe-cli/stripe"
brew "wget"
brew "rclone"
brew "tinyproxy"
brew "k6"           # load testing
brew "serve"        # static file server
brew "janreges/tap/siteone-crawler"
brew "hugo"

# Containers
brew "docker"
brew "docker-compose"
brew "lazydocker"
brew "socktainer"   # Docker API on Apple's container

# Google and mail
brew "gmailctl"     # Gmail filters; config in the private dotfiles
brew "gogcli"
brew "googleworkspace-cli"

# Security
brew "gnupg"

# Media
brew "imagemagick"
brew "ffmpeg"
brew "exiftool"
brew "yt-dlp"
brew "vorbis-tools"
brew "fontforge"

# Mac utilities
brew "tree"
brew "macmon"       # Apple Silicon: P/E core clusters, GPU, power draw (no sudo)
brew "smartmontools"
brew "mole"         # clean up the Mac
brew "tccutil"
brew "mas"          # App Store apps, below
brew "steipete/tap/peekaboo" # screenshots for agents
brew "rjyo/moshi/moshi-hook"

# iMessage in the terminal (reads ~/Library/Messages, so the terminal needs
# Full Disk Access; sending asks once to control Messages)
brew "steipete/tap/imsg"        # read, watch and send from the command line
brew "davey-hughes/tap/tapback" # TUI on top of imsg; config/tapback

# Apps: terminals, editors, development
cask "ghostty"
cask "iterm2"
cask "wezterm"
cask "neovide-app"
cask "vimr"
cask "visual-studio-code"  # extensions come back through its Settings Sync
cask "manaflow-ai/cmux/cmux"
cask "rex-app"
cask "vibetunnel"
cask "orbstack"
cask "github"
cask "httpie-desktop"
cask "charles"
cask "postico"
cask "mongodb-compass"
cask "cyberduck"
cask "transmit"
cask "gcloud-cli"
cask "android-commandlinetools"
cask "parallels"

# Apps: AI and browsers
cask "claude"
cask "chatgpt"
cask "browseros"
cask "firefox"
cask "google-chrome"
cask "tor-browser"

# Apps: communication
cask "slack"
cask "gammons/tap/slk" # terminal Slack client; signs in through the Slack app above
cask "discord"
cask "zoom"
cask "linear"

# Apps: security, sync and backup
cask "1password"
cask "1password-cli"
cask "gpg-suite-no-mail"
cask "dropbox"
cask "onedrive"
cask "backblaze"
cask "superduper"

# Apps: remote access
cask "nomachine"
cask "teamviewer"

# Apps: Mac utilities
cask "hammerspoon"
cask "bartender"
cask "aldente"
cask "amethyst"
cask "scroll-reverser"
cask "soundsource"
cask "audiorelay"
cask "spotmenu"
cask "onyx"
cask "grandperspective"
cask "imageoptim"
cask "vivid-app"

# Apps: documents and media
cask "obsidian"
cask "figma"
cask "adobe-acrobat-reader"
cask "vlc"
cask "obs"
cask "handbrake-app"
cask "inkscape"
cask "jellyfin"
cask "screen-studio"
cask "snagit"
cask "clipgrab"
cask "transmission"
cask "tradingview"

# Fonts (the ones that need a licence are in the private dotfiles)
cask "font-victor-mono"

# App Store apps (sign in to the App Store first; mas cannot)
mas "Apple Configurator", id: 1037126344
mas "BetterSnapTool", id: 417375580
mas "ColorSlurp", id: 1287239339
mas "Compressor", id: 424390742
mas "Dato", id: 1470584107
mas "DevCleaner", id: 1388020431
mas "Developer", id: 640199958
mas "Final Cut Pro", id: 424389933
mas "Gifski", id: 1351639930
mas "iStat Menus", id: 6499559693
mas "Keka", id: 470158793
mas "Keynote", id: 409183694
mas "Kindle", id: 302584613
mas "LottieFilesApp", id: 1531085233
mas "Microsoft Excel", id: 462058435
mas "Microsoft OneNote", id: 784801555
mas "Microsoft Outlook", id: 985367838
mas "Microsoft PowerPoint", id: 462062816
mas "Microsoft Word", id: 462054704
mas "Numbers", id: 409203825
mas "Pages", id: 409201541
mas "PCalc", id: 403504866
mas "PDF Expert", id: 1055273043
mas "Pixelmator Pro", id: 1289583905
mas "Remote Desktop", id: 409907375
mas "ShotBuilder-macOS", id: 1202601197
mas "SimCleaner", id: 6755651521
mas "Speedtest", id: 1153157709
mas "Store View", id: 6464161347
mas "Tailscale", id: 1475387142
mas "Telegram", id: 747648890
mas "TestFlight", id: 899247664
mas "Things", id: 904280696
mas "Transporter", id: 1450874784
mas "Unzip - RAR ZIP 7Z Unarchiver", id: 1537056818
mas "Windows App", id: 1295203466
mas "Xcode", id: 497799835

# Global packages outside Homebrew
npm "@earendil-works/pi-coding-agent"
npm "@openai/codex"
npm "@unocss/language-server"
npm "ccusage"
npm "firebase-tools"
npm "svgo"
npm "vercel"
npm "yarn"

cargo "cargo-audit"
cargo "cargo-llvm-cov"
cargo "cargo-zigbuild"
cargo "lsd"
cargo "xsv"
cargo "zellij"
cargo "zip-password-finder"
