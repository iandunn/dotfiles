#!/usr/bin/env python3
"""
Tests for context-handoff-reminder.py.
Run with: python3 test-context-handoff-reminder.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / 'context-handoff-reminder.py'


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

    def injected_context(self, entries, raw_lines=()):
        """Run the hook against a transcript, return the injected context or None."""
        with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as transcript:
            for line in raw_lines:
                transcript.write(line + '\n')
            for entry in entries:
                transcript.write(json.dumps(entry) + '\n')
        self.addCleanup(Path(transcript.name).unlink)

        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps({'prompt': 'hi', 'transcript_path': transcript.name}),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        if not result.stdout.strip():
            return None
        return json.loads(result.stdout)['hookSpecificOutput']['additionalContext']

    def test_silent_below_threshold(self):
        self.assertIsNone(self.injected_context([assistant_entry(300_000)]))

    def test_reminds_above_threshold(self):
        context = self.injected_context([assistant_entry(380_000)])
        self.assertIn('381,002 tokens', context)
        self.assertIn('95%', context)

    def test_uses_last_usage_not_largest(self):
        entries = [assistant_entry(380_000), assistant_entry(100_000)]
        self.assertIsNone(self.injected_context(entries))

    def test_ignores_subagent_usage(self):
        entries = [assistant_entry(100_000), assistant_entry(380_000, is_sidechain=True)]
        self.assertIsNone(self.injected_context(entries))

    def test_compaction_resets_usage(self):
        self.assertIsNone(self.injected_context([assistant_entry(380_000), COMPACT_BOUNDARY]))

    def test_usage_after_compaction_counts(self):
        entries = [COMPACT_BOUNDARY, assistant_entry(380_000)]
        self.assertIsNotNone(self.injected_context(entries))

    def test_ignores_zero_usage_synthetic_entry(self):
        synthetic = {
            'type': 'assistant',
            'message': {
                'model': '<synthetic>',
                'usage': {'input_tokens': 0, 'cache_read_input_tokens': 0, 'output_tokens': 0},
            },
        }
        self.assertIsNotNone(self.injected_context([assistant_entry(380_000), synthetic]))

    def test_survives_invalid_utf8_and_huge_numbers(self):
        with tempfile.NamedTemporaryFile('wb', suffix='.jsonl', delete=False) as transcript:
            transcript.write(json.dumps(assistant_entry(380_000)).encode() + b'\n')
            transcript.write(b'{"x": ' + b'9' * 5000 + b'}\n')
            transcript.write(b'{"type":"user","x":"\xff\xe2\x80')
        self.addCleanup(Path(transcript.name).unlink)

        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps({'transcript_path': transcript.name}),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('381,002 tokens', result.stdout)

    def test_silent_with_non_string_transcript_path(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps({'transcript_path': ['/tmp/x.jsonl']}),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), '')

    def test_skips_malformed_lines(self):
        context = self.injected_context([assistant_entry(380_000)], raw_lines=['{not json', '[]'])
        self.assertIsNotNone(context)

    def test_silent_without_transcript(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps({'prompt': 'hi', 'transcript_path': '/nonexistent/x.jsonl'}),
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), '')


if __name__ == '__main__':
    unittest.main()
