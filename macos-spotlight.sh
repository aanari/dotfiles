#!/bin/bash
# Keep Spotlight out of folders that agents and builds rewrite all day: code,
# Xcode's build output, and Claude's and Gemini's session files. Adds them to
# the list in System Settings > Spotlight > Search Privacy. bin/new-mac runs
# this. Safe to rerun: a folder already on the list is left alone.
#
#   macos-spotlight.sh          add the folders (asks for your password)
#   macos-spotlight.sh --list   print the folders, and change nothing
#
# macOS has no command for that list, so this edits the file behind it, which
# needs Full Disk Access for the terminal. If macOS refuses, it opens the
# settings and says which folders to add by hand. A .metadata_never_index file
# in a folder is not enough: macOS 27.3 indexes the folder anyway.
#
# iCloud needs no list: it syncs only iCloud Drive, Desktop and Documents. This
# warns if one of the folders is inside those, or inside Dropbox and the like.
#
# Undo: remove the folders in Search Privacy.

set -u

LIST="${SPOTLIGHT_LIST:-/System/Volumes/Data/.Spotlight-V100/VolumeConfiguration.plist}"
STATE="$HOME/.local/state/new-mac"
BUDDY=/usr/libexec/PlistBuddy

folders() {
	local d
	printf '%s\n' "$HOME/Projects" "$HOME/Library/Developer/Xcode/DerivedData" \
		"$HOME/.claude" "$HOME/.gemini"
	# claude-as keeps one folder per account; a link to ~/.claude is covered by it.
	for d in "$HOME"/.claude-*; do
		[ -d "$d" ] && [ ! -L "$d" ] && printf '%s\n' "$d"
	done
	return 0
}

if [ "${1:-}" = --list ]; then
	folders
	exit 0
fi

# SPOTLIGHT_LIST (a copy of the file) is for trying this out: no sudo, no restart.
as_root() { if [ -n "${SPOTLIGHT_LIST:-}" ]; then "$@"; else sudo "$@"; fi; }
listed() { as_root "$BUDDY" -c "Print :Exclusions" "$LIST" 2>/dev/null | sed 's/^ *//; s#/$##' | grep -qxF "$1"; }
missing() { folders | while IFS= read -r d; do listed "$d" || printf '%s\n' "$d"; done; }

by_hand() {
	echo "$1"
	echo "Add these by hand: System Settings > Spotlight > Search Privacy (at the bottom), then +."
	echo "In the file picker, Command-Shift-G takes a path, hidden folders included:"
	missing | sed 's/^/  /'
	[ -n "${SPOTLIGHT_LIST:-}" ] || open "x-apple.systempreferences:com.apple.Spotlight-Settings.extension"
	exit 1
}

[ -n "${SPOTLIGHT_LIST:-}" ] || sudo -v || exit 1

# A new Mac has none of these yet, and the list is of folders that exist.
folders | while IFS= read -r d; do
	[ -d "$d" ] || { mkdir -p "$d" && echo "created $d"; }
	case "$(cd "$d" && pwd -P)/" in
	"$HOME/Desktop/"* | "$HOME/Documents/"* | "$HOME/Library/Mobile Documents/"* | "$HOME/Library/CloudStorage/"*)
		echo "!! $d is inside a folder that iCloud or another service may sync: move it out" ;;
	esac
done

# cat, not PlistBuddy: that one makes a new, empty file when it finds none.
as_root cat "$LIST" >/dev/null 2>&1 ||
	by_hand "macOS would not let this terminal read Spotlight's list (it needs Full Disk Access)."

TODO="$(missing)"
if [ -z "$TODO" ]; then
	echo "Spotlight already skips all of them."
else
	mkdir -p "$STATE"
	as_root cat "$LIST" >|"$STATE/spotlight-list.before.plist"
	as_root "$BUDDY" -c "Print :Exclusions" "$LIST" >/dev/null 2>&1 ||
		as_root "$BUDDY" -c "Add :Exclusions array" "$LIST"
	printf '%s\n' "$TODO" | while IFS= read -r d; do
		as_root "$BUDDY" -c "Add :Exclusions: string $d" "$LIST" && echo "added $d"
	done
	# Spotlight reads the list when it starts; macOS starts it again by itself.
	if [ -z "${SPOTLIGHT_LIST:-}" ]; then
		sudo killall mds
		sleep 5
	fi
	[ -z "$(missing)" ] || by_hand "Spotlight did not keep every folder."
fi

mkdir -p "$STATE"
folders >|"$STATE/spotlight.done"
echo "On the list:"
folders | sed 's/^/  /'
