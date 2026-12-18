# Homebrew Bundle file
# Install with: brew bundle
#
# Lists what this Mac runs from Homebrew (the Apple Silicon one in
# /opt/homebrew). Some tools come from elsewhere on purpose and are not here:
#   zinit (config/zshrc): bat, fd, fzf, delta, dust, just, tldr, zsh-completions
#   cargo / rustup: lsd, rust
#   npm: yarn
#   Apple (Xcode command line tools, macOS): git, curl, ssh. Apple's ssh works
#     with the login keychain; Xcode's git ships the osxkeychain helper config.

# Taps (brew bundle is built into brew now; its old homebrew/bundle tap is
# gone, and naming it made `brew bundle` fail before checking anything)
tap "homebrew/services"
tap "gammons/tap"
# Homebrew loads a third-party tap's formulae only once trusted; trust just
# these two: brew trust --formula steipete/tap/imsg davey-hughes/tap/tapback
tap "steipete/tap"
tap "davey-hughes/tap"

# Core utilities
brew "coreutils"
brew "gnutls"
brew "grep"

# Modern replacements for Unix tools
brew "ripgrep"      # Better grep
brew "btop"         # Better top: every core, memory, Apple GPU, processes
brew "zoxide"       # Better cd

# Development tools
brew "gh"           # GitHub CLI
brew "lazygit"
brew "neovim"
brew "tree-sitter-cli" # Required by nvim-treesitter main branch
brew "tmux"
brew "direnv"

# Programming languages
brew "python@3.12"
brew "node"
brew "go"

# Package managers
brew "pipx"
brew "pnpm"

# Terminal tools
brew "jq"

# Network tools
brew "wget"

# Security
brew "gnupg"

# Database tools
brew "postgresql@15" # the linked psql
brew "postgresql@17"
brew "sqlite"

# Cloud tools
brew "awscli"

# Containers
brew "docker"
brew "docker-compose"
brew "lazydocker"

# Utilities
brew "tree"
brew "macmon"       # Apple Silicon: P/E core clusters, GPU, power draw (no sudo)
brew "imagemagick"
brew "ffmpeg"

# Shell
brew "zsh"

# iMessage in the terminal (reads ~/Library/Messages, so the terminal needs
# Full Disk Access; sending asks once to control Messages)
brew "steipete/tap/imsg"        # read, watch and send from the command line
brew "davey-hughes/tap/tapback" # TUI on top of imsg; config/tapback

# Applications (Casks)
cask "alacritty"
cask "firefox"
cask "google-chrome"
cask "obsidian"
cask "slack"
cask "gammons/tap/slk" # terminal Slack client; signs in through the Slack app above
cask "telegram"
cask "visual-studio-code"
cask "vlc"
cask "wezterm"

# Fonts: Ghostty uses PragmataPro (installed by hand) and ships its own Nerd
# Font symbols, so no font casks.

# Mac App Store apps: `brew install mas` first, then uncomment.
# mas "1Password", id: 1333542190
# mas "Amphetamine", id: 937984704
