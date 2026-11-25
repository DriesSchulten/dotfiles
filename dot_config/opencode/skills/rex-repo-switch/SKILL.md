---
name: Rex Repo Switch
description: When the user asks to switch repositories or worktrees in OpenCode and bring their Rex panes along, move the companion shell to the target checkout and restart Lazygit there.
---

# Sync Rex panes to a checkout

Run only when asked to sync the companion panes. This does not move the OpenCode session itself. If the destination is unclear, ask. Otherwise run this once with the requested checkout (including when it is a linked worktree):

```sh
python3 "$HOME/.config/opencode/skills/devtab/scripts/rex-panes.py" status "$target"
```

The read-only helper resolves the physical worktree root, verifies the OpenCode tab, and gathers both companion panes' process, screen mode, and capture in parallel. Before sending anything, confirm one pane is at a clean shell prompt with no pending input and the other is showing Lazygit's normal interface, not a dialog, editor, or active operation. Skip changes to panes whose foreground process is already in the target checkout. If a pane's state is unclear or a pane that needs to move has a null `switch_command`, stop before changing either pane.

1. If Lazygit needs to move, use the current capture (refresh if stale) and `rex send-key -s "$SESSION" -b "$LAZYGIT" q`. Capture that pane and confirm it returned to a clean prompt in the expected shell before restarting. Never force-quit or replace the pane.
2. Send each needed `switch_command` as decoded JSON text, not as shell syntax in the tool's shell. Use `rex send -s "$SESSION" -b "$PANE" "$command" && rex send-key -s "$SESSION" -b "$PANE" enter`. Restart and verify Lazygit before moving the idle shell. Refresh the idle shell's capture if stale.
3. After each change, check `rex block call -s "$SESSION" -b "$PANE" process`. Verify `foreground.name` and `foreground.cwd` point to the expected program and physical worktree. Do not use the tab title as proof.

Use the returned full IDs. Never send input to OpenCode, change focus, or alter the layout. Report which panes changed and anything unverified. Do not retry blindly.
