#!/bin/bash
# Settings for a Mac that stays on as a server (the Mac mini): never sleeps,
# never locks its screen from idleness, comes back after a power cut, and can
# be reached over SSH and Screen Sharing. Run after macos.sh; bin/new-mac
# --always-on does both. Safe to rerun.
#
# Undo the power settings with: sudo pmset -a restoredefaults
# Undo the screen saver with:   defaults -currentHost delete com.apple.screensaver idleTime

set -u
sudo -v || exit 1

say() { printf '\n== %s\n' "$*"; }

say "Power: never sleep, keep the network up, restart after a power cut or freeze"
sudo pmset -a sleep 0 disksleep 0 displaysleep 0 powernap 1
sudo pmset -a tcpkeepalive 1 womp 1 autorestart 1
sudo systemsetup -setrestartfreeze on >/dev/null 2>&1 || true
pmset -g | grep -E '^ (sleep|disksleep|displaysleep|womp|autorestart|tcpkeepalive|powernap) '

# Agents that drive apps here (cua-driver) cannot work behind the lock screen,
# and nothing should hold the login password to unlock it. macOS locks when the
# screen saver starts or the display turns off, so neither happens: the display
# stays on (displaysleep 0 above) and the screen saver is off. Locking by hand
# (Control-Command-Q) still asks for the password. Whoever can reach this Mac
# while it runs can use it; FileVault still protects it when it is shut down.
say "Screen lock: never from idleness (screen saver off, display stays on)"
defaults -currentHost write com.apple.screensaver idleTime -int 0
echo "screen saver idle time: $(defaults -currentHost read com.apple.screensaver idleTime)"

say "Remote Login (SSH)"
if sudo systemsetup -getremotelogin 2>/dev/null | grep -q ': On'; then
	echo "already on"
elif sudo systemsetup -setremotelogin on >/dev/null 2>&1 ||
	{ sudo launchctl enable system/com.openssh.sshd &&
		sudo launchctl bootstrap system /System/Library/LaunchDaemons/ssh.plist; } 2>/dev/null; then
	echo "turned on"
else
	echo "macOS would not let a script turn it on: switch on Remote Login in the Sharing settings now open"
	open "x-apple.systempreferences:com.apple.Sharing-Settings.extension"
fi

say "FileVault"
if fdesetup status 2>/dev/null | grep -q 'FileVault is On'; then
	echo "On: after a restart this Mac waits for your password before anything starts, Tailscale"
	echo "included. From another Mac on the same network (best over Ethernet; macOS 26 or later):"
	echo "  ssh $(id -un)@$(scutil --get LocalHostName).local    (sign in with your password)"
else
	echo "Off: after a restart this Mac starts up on its own."
fi

say "Screen Sharing"
if sudo launchctl print system/com.apple.screensharing >/dev/null 2>&1; then
	echo "already on"
elif { sudo launchctl enable system/com.apple.screensharing &&
	sudo launchctl bootstrap system /System/Library/LaunchDaemons/com.apple.screensharing.plist; } 2>/dev/null; then
	echo "turned on"
else
	echo "macOS would not let a script turn it on: switch on Screen Sharing in the Sharing settings now open"
	open "x-apple.systempreferences:com.apple.Sharing-Settings.extension"
fi

say "Done. Also sign in to Tailscale (installed from the App Store) to reach this Mac from anywhere."
