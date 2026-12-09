#!/usr/bin/env python3
"""UserPromptSubmit hook that tells the session to plan a handoff once context is high.

Auto-compaction is off, so a session can run until it fills the window. A session can't reliably
see its own token count, so this reads the last main-chain usage from the transcript. The first
prompt past `THRESHOLD_RATIO` of the budget asks Claude to tell Ian what's left before a good
stopping point, and to tell him when it gets there. After that it only repeats a short reminder
every `REMINDER_INTERVAL` prompts, so it doesn't nag on every reply.
"""
import json
import os
import re
import secrets
import stat
import sys
from pathlib import Path

# Claude Code's tuned auto-compact window, which its cached feature flags set to 400k for every
# current model. It's a starting point to adjust from experience.
SESSION_BUDGET_TOKENS = 400_000
THRESHOLD_RATIO = 0.95
REMINDER_INTERVAL = 6

USAGE_FIELDS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')

# The hook keeps nothing in memory between prompts, so the count lives in a file per session.
STATE_DIR_PARTS = ('.local', 'state', 'claude-context-handoff')
SESSION_ID_PATTERN = re.compile(r'\A[A-Za-z0-9-]{1,100}\Z')
STATE_FILE_MAX_BYTES = 1024

# No real context or prompt count gets near these, and capping them keeps a crafted transcript or
# counter from producing numbers too long for Python to format.
MAX_TOKENS = 10**9
MAX_COUNT = 10**9


def context_tokens(transcript_path):
    """Return the context size at the last main-chain API call, or None if it can't be found."""
    tokens = None

    try:
        # A read can land mid-append and cut a multibyte character on the last line.
        with open(transcript_path, encoding='utf-8', errors='replace') as transcript:
            for line in transcript:
                try:
                    entry = json.loads(line)
                except (ValueError, RecursionError):
                    continue

                if not isinstance(entry, dict):
                    continue

                # Usage recorded before a `/compact` describes the old, larger context.
                if entry.get('type') == 'system' and entry.get('subtype') == 'compact_boundary':
                    tokens = None
                    continue

                if entry.get('type') != 'assistant' or entry.get('isSidechain'):
                    continue

                message = entry.get('message')
                usage = message.get('usage') if isinstance(message, dict) else None
                if not isinstance(usage, dict):
                    continue

                # Claude Code records API errors and interrupts as `<synthetic>` entries with
                # zero usage, which say nothing about the context size.
                values = (usage.get(field) for field in USAGE_FIELDS)
                total = sum(value for value in values if isinstance(value, int))
                if 0 < total < MAX_TOKENS:
                    tokens = total
    except OSError:
        return None

    return tokens


def usage_summary(tokens):
    percent = tokens * 100 // SESSION_BUDGET_TOKENS
    return (
        f'Context is at about {tokens:,} tokens, {percent}% of the '
        f'{SESSION_BUDGET_TOKENS:,}-token budget Ian set for a session, and auto-compaction is off.'
    )


HANDOFF_LINE = '"This session is now at a good point where it can be handed off."'


def first_reminder(tokens):
    return (
        f'{usage_summary(tokens)} At the end of this reply, tell Ian in a sentence or two what '
        'still has to be done before this session reaches a good stopping point, like finishing '
        'the current topic or making a commit. When the session reaches that point, end that '
        f'reply with this line: {HANDOFF_LINE} If it\'s already there, end this reply with that '
        'line instead. Don\'t hand off or compact on your own.'
    )


def repeat_reminder(tokens):
    return (
        f'{usage_summary(tokens)} The session still hasn\'t been handed off. At the end of this '
        'reply, remind Ian in one line that the session is near or past its context budget. If '
        f'it\'s at a good stopping point, end the reply with this line: {HANDOFF_LINE} If it '
        'isn\'t, say what still has to be done first. Don\'t hand off or compact on your own.'
    )


def state_file_name(payload, transcript_path):
    """Return this session's counter file name, or None if there's no safe ID to name it with."""
    session_id = payload.get('session_id')
    if not isinstance(session_id, str) or not SESSION_ID_PATTERN.match(session_id):
        session_id = Path(transcript_path).stem
        if not SESSION_ID_PATTERN.match(session_id):
            return None

    return f'{session_id}.json'


def open_state_dir(create):
    """Return a descriptor for the state folder, or None if it's missing or any part is a link.

    Hooks run outside the sandbox. Opening each folder with `O_NOFOLLOW` and working relative to
    the final descriptor keeps a planted or swapped-in symlink anywhere in the path from turning a
    write or delete into one somewhere else.
    """
    try:
        descriptor = os.open(Path.home(), os.O_RDONLY | os.O_DIRECTORY)
    except (OSError, RuntimeError):
        return None

    for part in STATE_DIR_PARTS:
        try:
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=descriptor)
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
        except OSError:
            os.close(descriptor)
            return None

        os.close(descriptor)
        descriptor = child

    return descriptor


def prompts_since_first_reminder(name):
    """Return the stored count, or None when this session hasn't been reminded yet."""
    state_dir = open_state_dir(create=False)
    if state_dir is None:
        return None

    try:
        # `O_NONBLOCK` keeps a FIFO from hanging the open.
        descriptor = os.open(
            name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=state_dir
        )
    except OSError:
        return None
    finally:
        os.close(state_dir)

    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            return None
        contents = os.read(descriptor, STATE_FILE_MAX_BYTES)
        count = json.loads(contents).get('prompts_since_first_reminder')
    except (OSError, ValueError, RecursionError, AttributeError):
        return None
    finally:
        os.close(descriptor)

    if isinstance(count, bool) or not isinstance(count, int):
        return None

    return count if 0 <= count < MAX_COUNT else None


def save_count(name, count):
    """Store the count, and return whether it was saved."""
    state_dir = open_state_dir(create=True)
    if state_dir is None:
        return False

    # A new temporary file and a rename never write through a symlink at the counter's name, and
    # a hook killed partway through can't leave a half-written counter.
    temporary_name = f'.{name}.{secrets.token_hex(8)}.tmp'
    try:
        descriptor = os.open(
            temporary_name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=state_dir,
        )
        try:
            os.write(descriptor, json.dumps({'prompts_since_first_reminder': count}).encode())
        finally:
            os.close(descriptor)
        os.replace(temporary_name, name, src_dir_fd=state_dir, dst_dir_fd=state_dir)
    except (OSError, ValueError):
        try:
            os.unlink(temporary_name, dir_fd=state_dir)
        except OSError:
            pass
        return False
    finally:
        os.close(state_dir)

    return True


def forget_count(name):
    state_dir = open_state_dir(create=False)
    if state_dir is None:
        return

    try:
        os.unlink(name, dir_fd=state_dir)
    except OSError:
        pass
    finally:
        os.close(state_dir)


def choose_reminder(tokens, name):
    """Return the reminder for this prompt, or None, and update the session's count."""
    if tokens < SESSION_BUDGET_TOKENS * THRESHOLD_RATIO:
        # A `/compact` can bring context back under the threshold, so start over next time.
        forget_count(name)
        return None

    count = prompts_since_first_reminder(name)

    # Without a saved count, every later prompt would look like the first one and nag on every
    # reply, so stay silent when the count can't be stored.
    if count is None:
        return first_reminder(tokens) if save_count(name, 0) else None

    count = (count + 1) % MAX_COUNT
    if not save_count(name, count):
        return None

    return repeat_reminder(tokens) if count % REMINDER_INTERVAL == 0 else None


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, RecursionError):
        return 0

    if not isinstance(payload, dict):
        return 0

    transcript_path = payload.get('transcript_path')
    if not isinstance(transcript_path, str) or not transcript_path:
        return 0

    try:
        if not Path(transcript_path).is_file():
            return 0
    except (OSError, ValueError):
        return 0

    name = state_file_name(payload, transcript_path)
    tokens = context_tokens(transcript_path)
    if name is None or tokens is None:
        return 0

    reminder = choose_reminder(tokens, name)
    if reminder is None:
        return 0

    print(json.dumps({
        'hookSpecificOutput': {
            'hookEventName': 'UserPromptSubmit',
            'additionalContext': reminder,
        }
    }))
    return 0


if __name__ == '__main__':
    sys.exit(main())
