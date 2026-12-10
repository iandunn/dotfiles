#!/usr/bin/env python3
"""UserPromptSubmit hook that adds a keyword's rules to the context only when a prompt uses it.

The hold/resume and parallel-plan rules are long and only matter in sessions that use those
keywords, so they live in `claude/prompt-rules/` instead of `CLAUDE.md`. `CLAUDE.md` keeps a short
guardrail for each, because compaction can summarize away the injected copy. The session-handoff
rules are short; they exist so those keywords reach their skill every time, rather than relying on
Claude matching the skill's description over Relay's similarly named commands.
"""
import json
import re
import sys
from pathlib import Path

RULES_DIR = Path(__file__).resolve().parent.parent / 'prompt-rules'

# "resume" joined to a path, a hyphenated name, or a file extension, like `/relay-eng:resume-work`
# or `resume.pdf`, isn't the keyword. "go" only counts at the very start of the prompt, like "go
# but keep the old name", and not as "go ahead" or "go-live".
#
# Relay has its own `pickup` and `qa-handoff` commands, so "handoff" only counts as the whole
# prompt, and "pickup" only counts when the rest of the prompt is the path of a `.md` file directly
# inside a `_notes/handoffs/` folder. The path is either plain, with backslash-escaped spaces, or
# in single quotes, which also allow spaces and a few other path characters but no shell syntax.
HANDOFF_PATH = (
    r'(?:~?/)?(?:(?:[\w.~-]|\\ )+/)*_notes/handoffs/[\w.-]+\.md'
    r"|'(?:~?/)?(?:[\w.~ +@,()-]+/)*_notes/handoffs/[\w.-]+\.md'"
)

TRIGGERS = {
    'hold-resume.md': [r'\bhold\b', r'(?<![\w/-])resume(?![\w-]|\.[a-z])'],
    'parallel-plan.md': [r'\bpplan\b', r'\bparallel plan\b', r'\A\W*go\b(?![\W_]*ahead\b)(?!-)'],
    'session-handoff.md': [
        r'\A\W*hand\s?off(?:\s+session)?[\s.!]*\Z',
        r'\A\W*pick\s?up\s+(?:' + HANDOFF_PATH + r')\s*\Z',
    ],
}

# Background-task notifications and agent messages arrive through this hook too, but they're
# never the user's keyword.
NON_USER_PROMPT_MARKERS = ('<task-notification>', '<agent-message ', '[SYSTEM NOTIFICATION')


def matching_rule_files(prompt):
    if any(marker in prompt for marker in NON_USER_PROMPT_MARKERS):
        return []

    matches = [
        name for name, patterns in TRIGGERS.items()
        if any(re.search(pattern, prompt, re.IGNORECASE) for pattern in patterns)
    ]

    # A handoff file's name comes from its topic, like `2026-12-06-hold-keyword.md`, so a pickup
    # prompt would otherwise also trigger whatever keyword the topic was about.
    if 'session-handoff.md' in matches:
        return ['session-handoff.md']

    return matches


def read_rules(name):
    try:
        return (RULES_DIR / name).read_text()
    except OSError as error:
        # A missing file would silently drop a guardrail, so surface it instead.
        path = RULES_DIR / name
        return f'The keyword rules file `{path}` could not be read ({error}). Tell the user.'


def main():
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    if not isinstance(payload, dict):
        return 0

    prompt = payload.get('prompt') or ''
    sections = [read_rules(name) for name in matching_rule_files(prompt)]

    if not sections:
        return 0

    print(json.dumps({
        'hookSpecificOutput': {
            'hookEventName': 'UserPromptSubmit',
            'additionalContext': '\n\n'.join(sections),
        }
    }))
    return 0


if __name__ == '__main__':
    sys.exit(main())
