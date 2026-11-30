#!/usr/bin/env python3
# Saves every iTerm window's tabs, splits, sizes, and the Claude Code session running in each pane,
# so the sessions can be resumed after iTerm quits, like during a reboot or a force quit. Runs from
# iTerm's AutoLaunch folder.

import asyncio
import glob
import json
import os
import re
import subprocess
import time

import iterm2

SNAPSHOT_DIR = os.path.expanduser("~/.local/state/iterm-claude-snapshots")
INTERVAL_SECONDS = 60

# A snapshot taken while a shutdown is killing processes can be missing sessions, so earlier ones
# are kept whenever the set of sessions changes.
HISTORY_LIMIT = 20

# `claude-session-restore.py` reads the snapshots from this long before iTerm launched, so those
# are never pruned, however many changes come after the launch.
SHUTDOWN_WINDOW_SECONDS = 180


def iterm_launch_time():
    """Returns when the iTerm process running this script started, as a Unix time."""
    pid = os.getppid()
    while pid > 1:
        output = subprocess.run(
            ["ps", "-o", "ppid=,lstart=,comm=", "-p", str(pid)],
            capture_output=True,
            text=True,
            env={**os.environ, "LC_ALL": "C"},
        ).stdout
        parts = output.split(None, 6)
        if len(parts) != 7:
            break
        if os.path.basename(parts[6].strip()) == "iTerm2":
            return time.mktime(time.strptime(" ".join(parts[1:6]), "%a %b %d %H:%M:%S %Y"))
        pid = int(parts[0])
    raise RuntimeError("couldn't find the iTerm process that launched this script")


def claude_sessions_by_tty():
    output = subprocess.run(
        ["ps", "-axo", "pid=,tty=,comm="], capture_output=True, text=True
    ).stdout
    tty_by_pid = {}
    for line in output.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and os.path.basename(parts[2]) == "claude":
            tty_by_pid[int(parts[0])] = "/dev/" + parts[1]

    sessions = {}
    for path in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try:
            with open(path) as file:
                data = json.load(file)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or not isinstance(data.get("sessionId"), str):
            continue
        tty = tty_by_pid.get(data.get("pid"))
        if tty and data.get("kind") == "interactive":
            sessions[tty] = {
                "session_id": data.get("sessionId"),
                "cwd": data.get("cwd"),
                "name": data.get("name", ""),
                "started_at": data.get("startedAt"),
            }
    return sessions


def describe_layout(node):
    if isinstance(node, iterm2.Session):
        return {"pane": node.session_id}
    return {
        "vertical": node.vertical,
        "children": [describe_layout(child) for child in node.children],
    }


async def collect(app):
    claude_sessions = claude_sessions_by_tty()
    windows = []
    for window in app.terminal_windows:
        frame = await window.async_get_frame()
        tabs = []
        for tab in window.tabs:
            panes = []
            for session in tab.sessions:
                tty = await session.async_get_variable("tty")
                panes.append({
                    "pane": session.session_id,
                    "tty": tty,
                    "path": await session.async_get_variable("path"),
                    "columns": session.grid_size.width,
                    "rows": session.grid_size.height,
                    "claude": claude_sessions.get(tty),
                })
            tabs.append({"layout": describe_layout(tab.root), "panes": panes})
        windows.append({
            "window": window.window_id,
            "frame": {
                "x": frame.origin.x,
                "y": frame.origin.y,
                "width": frame.size.width,
                "height": frame.size.height,
            },
            "tabs": tabs,
        })
    return windows


def claude_ids(windows):
    return sorted(
        pane["claude"]["session_id"]
        for window in windows
        for tab in window["tabs"]
        for pane in tab["panes"]
        if pane["claude"]
    )


def has_claude_session(path):
    try:
        with open(path) as file:
            return bool(claude_ids(json.load(file)["windows"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def prune_history(launch):
    # Without the launch time, the snapshots the restore needs can't be told apart, so none are
    # pruned.
    if launch is None:
        return

    saved_times = {}
    for path in glob.glob(os.path.join(SNAPSHOT_DIR, "history-*.json")):
        match = re.search(r"history-(\d+)\.json$", path)
        if match:
            saved_times[path] = int(match.group(1))

    # The restore skips snapshots without a Claude session, like the ones from an iTerm run that
    # relaunched for an update, so the window it reads ends at the newest one that has a session.
    restore_points = [
        saved
        for path, saved in saved_times.items()
        if saved < launch and has_claude_session(path)
    ]
    newest = max(restore_points) if restore_points else None

    history = sorted(saved_times, key=saved_times.get)
    for old in history[:-HISTORY_LIMIT]:
        saved = saved_times[old]
        if newest is not None and newest - SHUTDOWN_WINDOW_SECONDS <= saved <= newest:
            continue
        os.remove(old)


def save(windows, launch):
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    latest = os.path.join(SNAPSHOT_DIR, "latest.json")

    try:
        with open(latest) as file:
            previous = json.load(file)
        previous_ids = claude_ids(previous["windows"])
        previous_saved = int(previous["saved"])
    except (OSError, ValueError, KeyError, TypeError):
        previous = None

    if previous and previous_ids != claude_ids(windows):
        archived = os.path.join(SNAPSHOT_DIR, "history-%d.json" % previous_saved)
        os.replace(latest, archived)
        prune_history(launch)

    temporary = latest + ".tmp"
    with open(temporary, "w") as file:
        json.dump({"saved": time.time(), "windows": windows}, file, indent="\t")
    os.replace(temporary, latest)


async def main(connection):
    app = await iterm2.async_get_app(connection)
    try:
        launch = iterm_launch_time()
    except Exception as error:
        launch = None
        print("claude-session-snapshot: %r" % error)
    while True:
        try:
            save(await collect(app), launch)
        except Exception as error:
            print("claude-session-snapshot: %r" % error)
        await asyncio.sleep(INTERVAL_SECONDS)


iterm2.run_forever(main)
