---
name: Rex Devtab
description: Set up a devtab around an existing OpenCode pane in Rex, with Lazygit at top left, an idle shell at bottom left, and OpenCode full height on the right.
---

# Set up a Rex devtab

Run only when asked. From the current OpenCode checkout, run this once (pass the checkout explicitly if the user named another one):

```sh
python3 "$HOME/.config/opencode/skills/devtab/scripts/rex-panes.py" devtab .
```

The helper verifies the current Rex tab without relying on focus. It splits a single-pane tab, checks the resulting layout, and captures both new panes in parallel. If the layout already exists, report what is there without changing it. If targeting or setup fails, stop and report any partial setup. Inspect before retrying a split.

For new panes, confirm both captures show clean shell prompts with no pending input. Then launch Lazygit from the top-left shell so quitting it returns to a reusable prompt:

```sh
rex send -s "$SESSION" -b "$TOP_LEFT" 'lazygit' &&
  rex send-key -s "$SESSION" -b "$TOP_LEFT" enter
```

Verify Lazygit opened the target checkout using `foreground.name` and `foreground.cwd` from `rex block call -s "$SESSION" -b "$TOP_LEFT" process`. Use the helper's snapshot to verify the idle shell's directory. Capture again only if needed. Never send input to OpenCode or the bottom-left pane. Preserve focus and report anything unverified.
