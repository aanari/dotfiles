-- Rex configuration, migrated from tmux, zellij, Herdr, Ghostty, WezTerm,
-- Alacritty and iTerm2. Where two sources bound the same key differently, the
-- winner was chosen by hand and is noted next to the binding.

---------------------------------------------------------------------------
-- Custom actions
---------------------------------------------------------------------------

-- zellij: a binding that runs an action and then says SwitchToMode "normal".
rex.action{
  name  = "then_normal",
  title = "Run an action and return to normal mode",
  args  = { action = "string", args = "object?" },
  run   = function(ctx, args)
    rex.client.queue(args.action, args.args or {})
    rex.client.queue("client.mode.exit_all")
  end,
}

-- zellij: SwitchToMode from inside another mode replaces that mode.
rex.action{
  name  = "switch_mode",
  title = "Leave the current mode and enter another",
  args  = { name = "string" },
  run   = function(ctx, args)
    rex.client.queue("client.mode.exit_all")
    rex.client.queue("client.mode.enter", { name = args.name })
  end,
}

---------------------------------------------------------------------------
-- tmux (~/.tmux.conf) and Herdr (~/.config/herdr/config.toml)
-- Both use the prefix ctrl+a. Where they differ (ctrl+a>c, ctrl+a>shift+x,
-- ctrl+a>shift+h/j/k/l) Herdr's binding is kept.
---------------------------------------------------------------------------

-- tmux only
rex.bind("ctrl+a>b", "pane.send_key", { key = "ctrl+a" })  -- send-prefix
rex.bind("shift+left", "client.tab.previous")
rex.bind("shift+right", "client.tab.next")
rex.bind("ctrl+a>r", "client.config.reload")

-- Herdr (tmux binds v, s, h, j, k, l and x to the same actions)
rex.bind("ctrl+a>v", "pane.split", { direction = "right" })
rex.bind("ctrl+a>s", "pane.split", { direction = "down" })
rex.bind("ctrl+a>,", "client.settings")
rex.bind("ctrl+a>shift+n", "session.new")
rex.bind("ctrl+a>shift+c", "session.new")
rex.bind("ctrl+a>c", "session.new")
rex.bind("ctrl+a>h", "pane.focus", { direction = "left" })
rex.bind("ctrl+h", "pane.focus", { direction = "left" })   -- wins over zellij's move mode
rex.bind("ctrl+a>j", "pane.focus", { direction = "down" })
rex.bind("ctrl+j", "pane.focus", { direction = "down" })
rex.bind("ctrl+a>k", "pane.focus", { direction = "up" })
rex.bind("ctrl+k", "pane.focus", { direction = "up" })
rex.bind("ctrl+a>l", "pane.focus", { direction = "right" })
rex.bind("ctrl+l", "pane.focus", { direction = "right" })  -- wins over Ghostty's clear and Alacritty's ctrl+l
rex.bind("ctrl+a>shift+h", "pane.resize", { direction = "left" })
rex.bind("ctrl+a>shift+j", "pane.resize", { direction = "down" })
rex.bind("ctrl+a>shift+k", "pane.resize", { direction = "up" })
rex.bind("ctrl+a>shift+l", "pane.resize", { direction = "right" })
rex.bind("ctrl+a>alt+h", "pane.move", { direction = "left" })
rex.bind("ctrl+a>alt+j", "pane.move", { direction = "down" })
rex.bind("ctrl+a>alt+k", "pane.move", { direction = "up" })
rex.bind("ctrl+a>alt+l", "pane.move", { direction = "right" })
rex.bind("ctrl+a>p", "session.previous")
rex.bind("shift+up", "session.previous")
rex.bind("ctrl+a>n", "session.next")
rex.bind("shift+down", "session.next")
rex.bind("ctrl+a>ctrl+h", "client.tab.previous")
rex.bind("ctrl+a>ctrl+l", "client.tab.next")
rex.bind("ctrl+a>ctrl+1", "client.tab.goto", { index = 1 })
rex.bind("ctrl+a>ctrl+2", "client.tab.goto", { index = 2 })
rex.bind("ctrl+a>ctrl+3", "client.tab.goto", { index = 3 })
rex.bind("ctrl+a>ctrl+4", "client.tab.goto", { index = 4 })
rex.bind("ctrl+a>ctrl+5", "client.tab.goto", { index = 5 })
rex.bind("ctrl+a>ctrl+6", "client.tab.goto", { index = 6 })
rex.bind("ctrl+a>ctrl+7", "client.tab.goto", { index = 7 })
rex.bind("ctrl+a>ctrl+8", "client.tab.goto", { index = 8 })
rex.bind("ctrl+a>ctrl+9", "client.tab.goto", { index = 9 })
rex.bind("ctrl+a>shift+,", "client.tab.move", { direction = "backward" })
rex.bind("ctrl+a>shift+.", "client.tab.move", { direction = "forward" })
rex.bind("ctrl+a>x", "pane.close")
rex.bind("ctrl+a>shift+d", "session.close")
rex.bind("ctrl+a>shift+q", "session.close")
rex.bind("ctrl+a>shift+x", "session.close")
rex.bind("ctrl+a>w", "session.switch")
rex.bind("ctrl+a>ctrl+f", "session.switch")

---------------------------------------------------------------------------
-- Ghostty (~/.config/ghostty/config)
-- WezTerm and Alacritty bind the font, full screen and scroll keys below to
-- the same actions.
---------------------------------------------------------------------------

rex.bind("ctrl+[", "pane.send_key", { key = "esc" })
rex.bind("f11", "client.window.fullscreen.toggle")
rex.bind("alt+cmd+left", "client.tab.previous")
rex.bind("alt+cmd+right", "client.tab.next")
rex.bind("ctrl+shift+=", "client.font.increase")
rex.bind("ctrl+=", "client.font.increase")
rex.bind("ctrl+-", "client.font.decrease")                 -- wins over iTerm2's ctrl+- (send 0x1f)
rex.bind("ctrl+0", "client.font.reset")
rex.bind("pageup", "client.scroll.page_up")
rex.bind("pagedown", "client.scroll.page_down")
rex.bind("shift+home", "client.scroll.top")
rex.bind("shift+end", "client.scroll.bottom")

---------------------------------------------------------------------------
-- WezTerm (~/.wezterm.lua)
-- A capital key in WezTerm implies shift: key = "T", mods = "CMD" is
-- shift+cmd+t.
---------------------------------------------------------------------------

rex.bind("cmd+enter", "client.window.fullscreen.toggle")
rex.bind("ctrl+shift+l", "com.superlogical.terminal.clear")
rex.bind("shift+cmd+t", "client.tab.new")
rex.bind("shift+cmd+w", "client.tab.close")

---------------------------------------------------------------------------
-- Alacritty (~/.alacritty.toml)
---------------------------------------------------------------------------

rex.bind("cmd+n", "client.window.new")

---------------------------------------------------------------------------
-- iTerm2 (Default profile's key map): control codes sent by ctrl+digit
---------------------------------------------------------------------------

rex.bind("ctrl+2", "pane.send_key", { key = "ctrl+space" })    -- 0x00
rex.bind("ctrl+3", "pane.send_key", { key = "esc" })           -- 0x1b
rex.bind("ctrl+4", "pane.send_key", { key = "ctrl+\\" })       -- 0x1c
rex.bind("ctrl+5", "pane.send_key", { key = "ctrl+]" })        -- 0x1d
rex.bind("ctrl+6", "pane.send_key", { key = "ctrl+shift+6" })  -- 0x1e
rex.bind("ctrl+7", "pane.send_key", { key = "ctrl+shift+-" })  -- 0x1f
rex.bind("ctrl+8", "pane.send_key", { key = "backspace" })     -- 0x7f

---------------------------------------------------------------------------
-- zellij (~/.config/zellij/config.kdl, clear-defaults=true)
-- zellij's normal mode is Rex with no mode active. The modes below are Rex
-- key modes; all but locked swallow every key they do not bind, as in zellij.
---------------------------------------------------------------------------

local ZELLIJ_MODES = { "pane", "tab", "resize", "move", "scroll", "session", "tmux" }
for _, mode in ipairs(ZELLIJ_MODES) do
  rex.mode(mode, { exclusive = true })
end

-- Binds a key in every zellij mode above except the ones listed, which is
-- what a shared_except block does. Normal mode is bound separately, plainly.
local function shared_except(except, key, action, args)
  local skip = {}
  for _, mode in ipairs(except) do skip[mode] = true end
  for _, mode in ipairs(ZELLIJ_MODES) do
    if not skip[mode] then rex.bind(mode .. "/" .. key, action, args) end
  end
end

-- shared_except "locked": in normal mode...
rex.bind("ctrl+g", "client.mode.enter", { name = "locked" })
rex.bind("alt+i", "client.tab.move", { direction = "backward" })
rex.bind("alt+n", "pane.split", { direction = "auto" })
rex.bind("alt+o", "client.tab.move", { direction = "forward" })
-- ...and in every other mode
shared_except({}, "ctrl+g", "switch_mode", { name = "locked" })
shared_except({}, "alt+i", "client.tab.move", { direction = "backward" })
shared_except({}, "alt+n", "pane.split", { direction = "auto" })
shared_except({}, "alt+o", "client.tab.move", { direction = "forward" })

-- Keys that enter a mode. ctrl+h (move) is not bound in normal mode: Herdr's
-- ctrl+h, focus left, was kept there. It still enters move from other modes.
rex.bind("ctrl+o", "client.mode.enter", { name = "session" })
rex.bind("ctrl+b", "client.mode.enter", { name = "tmux" })
rex.bind("ctrl+s", "client.mode.enter", { name = "scroll" })
rex.bind("ctrl+t", "client.mode.enter", { name = "tab" })
rex.bind("ctrl+p", "client.mode.enter", { name = "pane" })
rex.bind("ctrl+n", "client.mode.enter", { name = "resize" })
shared_except({ "move" }, "ctrl+h", "switch_mode", { name = "move" })
shared_except({ "session" }, "ctrl+o", "switch_mode", { name = "session" })
shared_except({ "scroll", "tmux" }, "ctrl+b", "switch_mode", { name = "tmux" })
shared_except({ "scroll" }, "ctrl+s", "switch_mode", { name = "scroll" })
shared_except({ "tab" }, "ctrl+t", "switch_mode", { name = "tab" })
shared_except({ "pane" }, "ctrl+p", "switch_mode", { name = "pane" })
shared_except({ "resize" }, "ctrl+n", "switch_mode", { name = "resize" })

-- shared_except "locked" "scroll": focus with alt. Rex does not switch tabs
-- at the edge, as zellij's MoveFocusOrTab does.
local ALT_FOCUS = {
  ["alt+left"] = "left", ["alt+down"] = "down", ["alt+up"] = "up", ["alt+right"] = "right",
  ["alt+h"] = "left", ["alt+j"] = "down", ["alt+k"] = "up", ["alt+l"] = "right",
}
for key, direction in pairs(ALT_FOCUS) do
  rex.bind(key, "pane.focus", { direction = direction })
  shared_except({ "scroll" }, key, "pane.focus", { direction = direction })
  -- scroll mode: the same keys focus and return to normal mode
  rex.bind("scroll/" .. key, "then_normal", { action = "pane.focus", args = { direction = direction } })
end

-- enter and esc return to normal mode from every mode but locked
shared_except({}, "enter", "client.mode.exit_all")
shared_except({}, "esc", "client.mode.exit_all")

-- locked: zellij's keys are off and reach the program instead; ctrl+g unlocks.
rex.bind("locked/ctrl+g", "client.mode.exit_all")
for _, key in ipairs({
  "ctrl+o", "ctrl+b", "ctrl+s", "ctrl+t", "ctrl+p", "ctrl+n",
  "alt+i", "alt+n", "alt+o",
  "alt+left", "alt+down", "alt+up", "alt+right", "alt+h", "alt+j", "alt+k", "alt+l",
  "esc",
}) do
  rex.bind("locked/" .. key, "pane.send_key", { key = key })
end

-- pane
rex.bind("pane/left", "pane.focus", { direction = "left" })
rex.bind("pane/down", "pane.focus", { direction = "down" })
rex.bind("pane/up", "pane.focus", { direction = "up" })
rex.bind("pane/right", "pane.focus", { direction = "right" })
rex.bind("pane/c", "then_normal", { action = "pane.rename" })
rex.bind("pane/d", "then_normal", { action = "pane.split", args = { direction = "down" } })
rex.bind("pane/f", "then_normal", { action = "pane.zoom" })
rex.bind("pane/h", "pane.focus", { direction = "left" })
rex.bind("pane/j", "pane.focus", { direction = "down" })
rex.bind("pane/k", "pane.focus", { direction = "up" })
rex.bind("pane/l", "pane.focus", { direction = "right" })
rex.bind("pane/n", "then_normal", { action = "pane.split", args = { direction = "auto" } })
rex.bind("pane/p", "pane.focus_next")
rex.bind("pane/ctrl+p", "client.mode.exit_all")
rex.bind("pane/r", "then_normal", { action = "pane.split", args = { direction = "right" } })
rex.bind("pane/x", "then_normal", { action = "pane.close" })

-- tab
rex.bind("tab/left", "client.tab.previous")
rex.bind("tab/down", "client.tab.next")
rex.bind("tab/up", "client.tab.previous")
rex.bind("tab/right", "client.tab.next")
for index = 1, 9 do
  rex.bind("tab/" .. index, "then_normal", { action = "client.tab.goto", args = { index = index } })
end
rex.bind("tab/b", "then_normal", { action = "pane.move_to_new_tab" })
rex.bind("tab/h", "client.tab.previous")
rex.bind("tab/j", "client.tab.next")
rex.bind("tab/k", "client.tab.previous")
rex.bind("tab/l", "client.tab.next")
rex.bind("tab/n", "then_normal", { action = "client.tab.new" })
rex.bind("tab/r", "then_normal", { action = "client.tab.rename" })
rex.bind("tab/ctrl+t", "client.mode.exit_all")
rex.bind("tab/x", "then_normal", { action = "client.tab.close" })

-- resize
rex.bind("resize/left", "pane.resize", { direction = "left" })
rex.bind("resize/down", "pane.resize", { direction = "down" })
rex.bind("resize/up", "pane.resize", { direction = "up" })
rex.bind("resize/right", "pane.resize", { direction = "right" })
rex.bind("resize/h", "pane.resize", { direction = "left" })
rex.bind("resize/j", "pane.resize", { direction = "down" })
rex.bind("resize/k", "pane.resize", { direction = "up" })
rex.bind("resize/l", "pane.resize", { direction = "right" })
rex.bind("resize/ctrl+n", "client.mode.exit_all")

-- move
rex.bind("move/left", "pane.move", { direction = "left" })
rex.bind("move/down", "pane.move", { direction = "down" })
rex.bind("move/up", "pane.move", { direction = "up" })
rex.bind("move/right", "pane.move", { direction = "right" })
rex.bind("move/h", "pane.move", { direction = "left" })
rex.bind("move/ctrl+h", "client.mode.exit_all")
rex.bind("move/j", "pane.move", { direction = "down" })
rex.bind("move/k", "pane.move", { direction = "up" })
rex.bind("move/l", "pane.move", { direction = "right" })

-- scroll (shared_among "scroll" "search"; search itself has no counterpart)
rex.bind("scroll/pagedown", "client.scroll.page_down")
rex.bind("scroll/pageup", "client.scroll.page_up")
rex.bind("scroll/left", "client.scroll.page_up")
rex.bind("scroll/down", "client.scroll.lines", { count = 1 })
rex.bind("scroll/up", "client.scroll.lines", { count = -1 })
rex.bind("scroll/right", "client.scroll.page_down")
rex.bind("scroll/ctrl+b", "client.scroll.page_up")
rex.bind("scroll/ctrl+c", "then_normal", { action = "client.scroll.bottom" })
rex.bind("scroll/d", "client.scroll.pages", { count = 0.5 })
rex.bind("scroll/ctrl+f", "client.scroll.page_down")
rex.bind("scroll/h", "client.scroll.page_up")
rex.bind("scroll/j", "client.scroll.lines", { count = 1 })
rex.bind("scroll/k", "client.scroll.lines", { count = -1 })
rex.bind("scroll/l", "client.scroll.page_down")
rex.bind("scroll/ctrl+s", "client.mode.exit_all")
rex.bind("scroll/u", "client.scroll.pages", { count = -0.5 })

-- session
rex.bind("session/ctrl+o", "client.mode.exit_all")

-- tmux
rex.bind("tmux/left", "then_normal", { action = "pane.focus", args = { direction = "left" } })
rex.bind("tmux/down", "then_normal", { action = "pane.focus", args = { direction = "down" } })
rex.bind("tmux/up", "then_normal", { action = "pane.focus", args = { direction = "up" } })
rex.bind("tmux/right", "then_normal", { action = "pane.focus", args = { direction = "right" } })
rex.bind("tmux/shift+'", "then_normal", { action = "pane.split", args = { direction = "down" } })
rex.bind("tmux/shift+5", "then_normal", { action = "pane.split", args = { direction = "right" } })
rex.bind("tmux/,", "then_normal", { action = "client.tab.rename" })
rex.bind("tmux/[", "switch_mode", { name = "scroll" })
rex.bind("tmux/ctrl+b", "then_normal", { action = "pane.send_key", args = { key = "ctrl+b" } })
rex.bind("tmux/c", "then_normal", { action = "client.tab.new" })
rex.bind("tmux/h", "then_normal", { action = "pane.focus", args = { direction = "left" } })
rex.bind("tmux/j", "then_normal", { action = "pane.focus", args = { direction = "down" } })
rex.bind("tmux/k", "then_normal", { action = "pane.focus", args = { direction = "up" } })
rex.bind("tmux/l", "then_normal", { action = "pane.focus", args = { direction = "right" } })
rex.bind("tmux/n", "then_normal", { action = "client.tab.next" })
rex.bind("tmux/o", "pane.focus_next")
rex.bind("tmux/p", "then_normal", { action = "client.tab.previous" })
rex.bind("tmux/x", "then_normal", { action = "pane.close" })
rex.bind("tmux/z", "then_normal", { action = "pane.zoom" })
