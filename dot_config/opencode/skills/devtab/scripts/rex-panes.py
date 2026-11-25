import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(*args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{args[0]} exited {result.returncode}")
    return result.stdout


def rex(*args):
    return run("rex", "--autostart=false", *args)


def window_for(session, pane):
    state = json.loads(rex("session", "inspect", session, "--json"))
    windows = [
        window for window in state["windows"]
        if any(block["block_id"] == pane for layer in window["layers"] for block in layer["blocks"])
    ]
    if state["session_id"] != session or len(windows) != 1:
        raise RuntimeError("Cannot identify the tab containing this OpenCode pane.")
    return windows[0]


def devtab_layout(layers, pane):
    if len(layers) != 1 or layers[0]["kind"] != "tiled":
        return None
    columns = layers[0]["layout"].get("split", {})
    rows = columns.get("before", {}).get("split", {})
    if (
        columns.get("direction") == "horizontal"
        and columns["after"].get("block_id") == pane
        and rows.get("direction") == "vertical"
    ):
        return rows["before"].get("block_id"), rows["after"].get("block_id")
    return None


def split(session, anchor, direction, root):
    result = json.loads(rex("split", "-s", session, "-b", anchor, f"--split={direction}",
                            "--focus=false", "-c", root, "--json"))
    return result["block_ids"][0]


def switch_command(name, parent, screen, root):
    lazygit = name == "lazygit" and screen == "alternate"
    shell = parent if lazygit else name if screen == "primary" else None
    if shell == "fish":
        quoted = "'" + root.replace("\\", "\\\\").replace("'", "\\'") + "'"
    elif shell in {"bash", "sh", "zsh"}:
        quoted = shlex.quote(root)
    else:
        return None
    return f"cd -- {quoted}" + (" && lazygit" if lazygit else "")


def snapshot(pool, session, panes, root, switching):
    def submit(*args):
        return pool.submit(rex, *args)

    checks = {
        pane: (submit("block", "call", "-s", session, "-b", pane, "process"),
               submit("block", "call", "-s", session, "-b", pane, "modes"),
               submit("capture", "-s", session, "-b", pane, "--trim"))
        for pane in panes
    }
    for pane, (process, modes, capture) in checks.items():
        state = json.loads(process.result())
        foreground = state.get("foreground") or {}
        screen = json.loads(modes.result())["screen"]
        parent = (state.get("ancestors") or [{}])[0].get("name")
        info = {"pane": pane, "screen": screen, "foreground": foreground, "parent": parent}
        if switching:
            info["switch_command"] = switch_command(foreground.get("name"), parent, screen, root)
        print(json.dumps(info))
        output = capture.result()
        print(output if screen == "alternate" else "\n".join(output.splitlines()[-12:]))
    print(json.dumps({"target": root}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("devtab", "status"))
    parser.add_argument("checkout", nargs="?", default=".")
    args = parser.parse_args()
    checkout = run("git", "-C", args.checkout, "rev-parse", "--show-toplevel").removesuffix("\n")
    root = str(Path(checkout).resolve(strict=True))
    if not root.isprintable():
        raise RuntimeError("The checkout path contains non-printable characters.")

    identity = json.loads(rex("whoami", "--json"))
    session, pane = os.getenv("REX_SESSION"), os.getenv("REX_BLOCK")
    if not (
        session and pane and session == identity.get("session_id")
        and pane == identity.get("block_id") and identity["endpoint"].startswith("unix://")
    ):
        raise RuntimeError("Cannot verify the current OpenCode pane on this Rex host.")

    window = window_for(session, pane)
    layers = window["layers"]
    blocks = [block for layer in layers for block in layer["blocks"]]
    if any(block.get("host_id") != identity["host_id"] for block in blocks):
        raise RuntimeError("This workflow requires local panes.")
    print(json.dumps({"session": session, "window": window["window_id"], "opencode": pane}), flush=True)
    companions = tuple(block["block_id"] for block in blocks if block["block_id"] != pane)
    if args.action == "devtab":
        layout = devtab_layout(layers, pane)
        if len(companions) == 2 and layout and set(layout) == set(companions):
            print("Devtab layout already exists; no changes made.")
            companions = layout
        elif (
            not companions and len(layers) == 1 and layers[0]["kind"] == "tiled"
            and layers[0]["layout"].get("block_id") == pane
        ):
            if not shutil.which("lazygit"):
                raise RuntimeError("Lazygit is not installed on this host.")
            try:
                top = split(session, pane, "left", root)
                print(f"Created top-left pane: {top}", flush=True)
                bottom = split(session, top, "below", root)
                print(f"Created bottom-left pane: {bottom}", flush=True)
                companions = (top, bottom)
                if devtab_layout(window_for(session, pane)["layers"], pane) != companions:
                    raise RuntimeError("Could not verify the new devtab layout.")
            except (RuntimeError, ValueError, KeyError, IndexError) as error:
                raise RuntimeError(f"{error} Inspect the tab for partial splits before retrying.") from error
        else:
            raise RuntimeError("Tab is neither single-pane nor an existing devtab; no changes made.")
    elif len(companions) != 2:
        raise RuntimeError("Expected exactly two companion panes; no changes made.")

    with ThreadPoolExecutor(max_workers=6) as pool:
        snapshot(pool, session, companions, root, switching=args.action == "status")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        sys.exit(str(error))
