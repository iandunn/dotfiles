#!/usr/bin/env python3
"""
Tests for context-handoff-reminder.py.
Run with: python3 test-context-handoff-reminder.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / 'context-handoff-reminder.py'
SESSION_ID = '2a45de60-b1e3-4101-ab54-604093a809a7'
FIRST_REMINDER_TEXT = 'This session is now at a good point where it can be handed off.'
REPEAT_REMINDER_TEXT = "still hasn't been handed off"


def assistant_entry(cache_read, is_sidechain=False):
    return {
        'type': 'assistant',
        'isSidechain': is_sidechain,
        'message': {
            'usage': {
                'input_tokens': 2,
                'cache_creation_input_tokens': 1000,
                'cache_read_input_tokens': cache_read,
                'output_tokens': 500,
            },
        },
    }


COMPACT_BOUNDARY = {'type': 'system', 'subtype': 'compact_boundary'}


class ContextHandoffReminderTest(unittest.TestCase):

    def setUp(self):
        # The hook keeps its per-session counter under `$HOME`, so each test gets its own.
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.transcript = self.home / f'{SESSION_ID}.jsonl'

    def write_transcript(self, entries, raw_lines=()):
        with open(self.transcript, 'w') as transcript:
            for line in raw_lines:
                transcript.write(line + '\n')
            for entry in entries:
                transcript.write(json.dumps(entry) + '\n')

    def run_hook(self, payload):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env={**os.environ, 'HOME': str(self.home)},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def injected_context(self, payload=None):
        """Run the hook against the transcript, return the injected context or None."""
        if payload is None:
            payload = {'session_id': SESSION_ID, 'transcript_path': str(self.transcript)}

        stdout = self.run_hook(payload)
        if not stdout.strip():
            return None
        return json.loads(stdout)['hookSpecificOutput']['additionalContext']

    def reminders_for(self, entries, prompts):
        self.write_transcript(entries)
        return [self.injected_context() for _ in range(prompts)]

    def test_silent_below_threshold(self):
        self.assertEqual(self.reminders_for([assistant_entry(300_000)], 1), [None])

    def test_first_prompt_over_threshold_asks_for_a_stopping_point(self):
        [context] = self.reminders_for([assistant_entry(380_000)], 1)
        self.assertIn('381,002 tokens', context)
        self.assertIn('95%', context)
        self.assertIn(FIRST_REMINDER_TEXT, context)

    def test_repeats_only_every_sixth_prompt(self):
        reminders = self.reminders_for([assistant_entry(380_000)], 13)

        self.assertIn(FIRST_REMINDER_TEXT, reminders[0])
        self.assertEqual(reminders[1:6], [None] * 5)
        self.assertIn(REPEAT_REMINDER_TEXT, reminders[6])
        self.assertEqual(reminders[7:12], [None] * 5)
        self.assertIn(REPEAT_REMINDER_TEXT, reminders[12])

    def test_dropping_under_threshold_starts_over(self):
        self.reminders_for([assistant_entry(380_000)], 3)
        self.assertEqual(self.reminders_for([assistant_entry(100_000)], 1), [None])

        [context] = self.reminders_for([assistant_entry(380_000)], 1)
        self.assertIn(FIRST_REMINDER_TEXT, context)

    def test_silent_when_counter_cant_be_saved(self):
        # A file where the state folder should be makes every save fail.
        (self.home / '.local').mkdir()
        (self.home / '.local' / 'state').write_text('')

        self.assertEqual(self.reminders_for([assistant_entry(380_000)], 2), [None, None])

    def state_dir(self):
        return self.home / '.local' / 'state' / 'claude-context-handoff'

    def test_does_not_write_through_a_symlinked_counter(self):
        decoy = self.home / 'decoy.json'
        decoy.write_text('ORIGINAL')
        self.state_dir().mkdir(parents=True)
        (self.state_dir() / f'{SESSION_ID}.json').symlink_to(decoy)

        self.reminders_for([assistant_entry(380_000)], 2)
        self.assertEqual(decoy.read_text(), 'ORIGINAL')

    def test_silent_when_state_folder_is_a_symlink(self):
        elsewhere = self.home / 'elsewhere'
        elsewhere.mkdir()
        self.state_dir().parent.mkdir(parents=True)
        self.state_dir().symlink_to(elsewhere)

        self.assertEqual(self.reminders_for([assistant_entry(380_000)], 2), [None, None])
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_silent_when_a_parent_folder_is_a_symlink(self):
        elsewhere = self.home / 'elsewhere'
        victim = elsewhere / 'claude-context-handoff' / f'{SESSION_ID}.json'
        victim.parent.mkdir(parents=True)
        victim.write_text('ORIGINAL')
        (self.home / '.local').mkdir()
        (self.home / '.local' / 'state').symlink_to(elsewhere)

        self.assertEqual(self.reminders_for([assistant_entry(380_000)], 1), [None])
        self.reminders_for([assistant_entry(100_000)], 1)
        self.assertEqual(victim.read_text(), 'ORIGINAL')

    def test_out_of_range_counts_start_over(self):
        self.state_dir().mkdir(parents=True)
        counter = self.state_dir() / f'{SESSION_ID}.json'

        for count in (-1, 10**9):
            counter.write_text(json.dumps({'prompts_since_first_reminder': count}))
            [context] = self.reminders_for([assistant_entry(380_000)], 1)
            self.assertIn(FIRST_REMINDER_TEXT, context)

    def test_fifo_counter_does_not_hang(self):
        self.state_dir().mkdir(parents=True)
        os.mkfifo(self.state_dir() / f'{SESSION_ID}.json')

        [context] = self.reminders_for([assistant_entry(380_000)], 1)
        self.assertIn(FIRST_REMINDER_TEXT, context)

    def test_survives_crafted_counter_files(self):
        self.state_dir().mkdir(parents=True)
        counter = self.state_dir() / f'{SESSION_ID}.json'
        crafted = ['[' * 5_000_000, '{"prompts_since_first_reminder": ' + '9' * 4300 + '}', 'true']

        for contents in crafted:
            counter.write_text(contents)
            [context] = self.reminders_for([assistant_entry(380_000)], 1)
            self.assertIn(FIRST_REMINDER_TEXT, context)

    def test_survives_huge_usage(self):
        entry = assistant_entry(380_000)
        entry['message']['usage']['input_tokens'] = int('9' * 4300)

        self.assertEqual(self.reminders_for([entry], 1), [None])

    def test_falls_back_to_transcript_name_for_session_id(self):
        self.write_transcript([assistant_entry(380_000)])
        payload = {'transcript_path': str(self.transcript)}

        self.assertIn(FIRST_REMINDER_TEXT, self.injected_context(payload))
        self.assertIsNone(self.injected_context(payload))

    def test_unsafe_session_id_falls_back_to_transcript_name(self):
        self.write_transcript([assistant_entry(380_000)])
        payload = {'session_id': '../../escape', 'transcript_path': str(self.transcript)}

        self.assertIn(FIRST_REMINDER_TEXT, self.injected_context(payload))
        self.assertFalse((self.home / '.local' / 'escape.json').exists())

    def test_uses_last_usage_not_largest(self):
        entries = [assistant_entry(380_000), assistant_entry(100_000)]
        self.assertEqual(self.reminders_for(entries, 1), [None])

    def test_ignores_subagent_usage(self):
        entries = [assistant_entry(100_000), assistant_entry(380_000, is_sidechain=True)]
        self.assertEqual(self.reminders_for(entries, 1), [None])

    def test_compaction_resets_usage(self):
        entries = [assistant_entry(380_000), COMPACT_BOUNDARY]
        self.assertEqual(self.reminders_for(entries, 1), [None])

    def test_usage_after_compaction_counts(self):
        [context] = self.reminders_for([COMPACT_BOUNDARY, assistant_entry(380_000)], 1)
        self.assertIsNotNone(context)

    def test_ignores_zero_usage_synthetic_entry(self):
        synthetic = {
            'type': 'assistant',
            'message': {
                'model': '<synthetic>',
                'usage': {'input_tokens': 0, 'cache_read_input_tokens': 0, 'output_tokens': 0},
            },
        }
        [context] = self.reminders_for([assistant_entry(380_000), synthetic], 1)
        self.assertIsNotNone(context)

    def test_survives_invalid_utf8_and_huge_numbers(self):
        with open(self.transcript, 'wb') as transcript:
            transcript.write(json.dumps(assistant_entry(380_000)).encode() + b'\n')
            transcript.write(b'{"x": ' + b'9' * 5000 + b'}\n')
            transcript.write(b'{"type":"user","x":"\xff\xe2\x80')

        self.assertIn('381,002 tokens', self.injected_context())

    def test_silent_with_non_string_transcript_path(self):
        self.assertEqual(self.run_hook({'transcript_path': ['/tmp/x.jsonl']}).strip(), '')

    def test_skips_malformed_lines(self):
        self.write_transcript([assistant_entry(380_000)], raw_lines=['{not json', '[]'])
        self.assertIsNotNone(self.injected_context())

    def test_silent_without_transcript(self):
        payload = {'session_id': SESSION_ID, 'transcript_path': '/nonexistent/x.jsonl'}
        self.assertEqual(self.run_hook(payload).strip(), '')


if __name__ == '__main__':
    unittest.main()
