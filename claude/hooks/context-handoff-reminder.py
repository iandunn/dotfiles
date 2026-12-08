#!/usr/bin/env python3
"""UserPromptSubmit hook that tells the session to watch for a handoff point once context is high.

Auto-compaction is off, so a session can run until it fills the window. A session can't reliably
see its own token count, so this reads the last main-chain usage from the transcript and, past
`THRESHOLD_RATIO` of the budget, asks Claude to watch for a natural stopping point and tell Ian, so
he can decide whether to hand off to a new session.
"""
import json
import sys
from pathlib import Path

# Claude Code's tuned auto-compact window, which its cached feature flags set to 400k for every
# current model. It's a starting point to adjust from experience.
SESSION_BUDGET_TOKENS = 400_000
THRESHOLD_RATIO = 0.9

USAGE_FIELDS = ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')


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
                if total > 0:
                    tokens = total
    except OSError:
        return None

    return tokens


def reminder(tokens):
    percent = tokens * 100 // SESSION_BUDGET_TOKENS
    return (
        f'Context is at about {tokens:,} tokens, {percent}% of the '
        f'{SESSION_BUDGET_TOKENS:,}-token budget Ian set for a session, and auto-compaction is '
        'off. Watch for a good point to hand off to a new session, like a finished topic, a '
        'commit, or a switch to a new topic. When you reach one, tell Ian in one line at the end '
        'of your reply, so he can decide whether to hand off. Don\'t hand off or compact on your '
        'own.'
    )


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

    if not Path(transcript_path).is_file():
        return 0

    tokens = context_tokens(transcript_path)
    if tokens is None or tokens < SESSION_BUDGET_TOKENS * THRESHOLD_RATIO:
        return 0

    print(json.dumps({
        'hookSpecificOutput': {
            'hookEventName': 'UserPromptSubmit',
            'additionalContext': reminder(tokens),
        }
    }))
    return 0


if __name__ == '__main__':
    sys.exit(main())
