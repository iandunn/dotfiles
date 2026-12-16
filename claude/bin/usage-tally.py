#!/usr/bin/env python3
"""Tally Claude Code token usage from session logs, priced at API rates so models compare.

Usage: python3 usage-tally.py [days] [project-substring ...]
"""

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

PROJECTS_ROOT = Path.home() / '.claude' / 'projects'
DEFAULT_PROJECTS = ['dotfiles', '10up-dmv', '10up-publix', '10up-williams']

# Model ID prefix -> $/MTok input, output, cache read. The first matching prefix wins, so list
# specific versions before their family. Cache writes are 1.25x input (5m) or 2x input (1h).
PRICES = [
	('claude-fable-5-2', (8.0, 40.0, 0.20)),
	('claude-fable', (10.0, 50.0, 1.00)),
	('claude-opus-5-5', (4.0, 20.0, 0.20)),
	('claude-opus', (5.0, 25.0, 0.50)),
	('claude-sonnet-5-5', (2.0, 10.0, 0.10)),
	('claude-sonnet-5', (2.0, 10.0, 0.20)),
	('claude-sonnet', (3.0, 15.0, 0.30)),
	('claude-haiku-5-5', (0.10, 0.50, 0.01)),
	('claude-haiku', (1.0, 5.0, 0.10)),
]


def price_family(model):
	for family in ('fable', 'opus', 'sonnet', 'haiku'):
		if family in (model or ''):
			return family
	return None


def prices_for(model):
	for prefix, prices in PRICES:
		if (model or '').startswith(prefix):
			return prices
	return None


def cost_of(model, usage):
	prices = prices_for(model)
	if not prices:
		return 0.0
	input_price, output_price, read_price = prices
	creation = usage.get('cache_creation') or {}
	write_5m = creation.get('ephemeral_5m_input_tokens', 0)
	write_1h = creation.get('ephemeral_1h_input_tokens', 0)
	if not creation:
		write_5m = usage.get('cache_creation_input_tokens', 0)
	return (
		usage.get('input_tokens', 0) * input_price
		+ usage.get('output_tokens', 0) * output_price
		+ usage.get('cache_read_input_tokens', 0) * read_price
		+ write_5m * input_price * 1.25
		+ write_1h * input_price * 2
	) / 1_000_000


def safe_label(value):
	"""Keep only label-safe characters, since log fields reach the terminal and an agent's context."""
	return re.sub(r'[^A-Za-z0-9._:/-]', '?', str(value))[:40]


def is_prompt_text(text):
	if text.startswith('[Request interrupted'):
		return False
	return not text.startswith('<')


def is_real_prompt(entry):
	if entry.get('isSidechain') or entry.get('isMeta') or entry.get('isCompactSummary'):
		return False
	# A prompt typed while Claude is working is logged only as a queued-command attachment.
	if entry.get('type') == 'attachment':
		attachment = entry.get('attachment') or {}
		prompt = attachment.get('prompt')
		return attachment.get('type') == 'queued_command' and isinstance(prompt, str) and is_prompt_text(prompt)
	if entry.get('type') != 'user':
		return False
	origin = entry.get('origin')
	if isinstance(origin, dict) and 'kind' in origin:
		return origin['kind'] == 'human'
	content = (entry.get('message') or {}).get('content')
	if isinstance(content, str):
		return is_prompt_text(content)
	if isinstance(content, list):
		return any(block.get('type') == 'text' and is_prompt_text(block.get('text', '')) for block in content)
	return False


def main():
	days = int(sys.argv[1]) if len(sys.argv) > 1 else 14
	wanted = sys.argv[2:] or DEFAULT_PROJECTS
	cutoff = time.time() - days * 86400
	cutoff_iso = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(cutoff))

	# Log fields print verbatim, so stay inside the projects folder rather than following symlinks out.
	root = PROJECTS_ROOT.resolve()
	folders = [
		p for p in PROJECTS_ROOT.iterdir()
		if p.is_dir() and not p.is_symlink() and any(w in p.name for w in wanted)
	]
	files = [
		f for folder in folders for f in folder.rglob('*.jsonl')
		if f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root) and f.stat().st_mtime >= cutoff
	]

	seen_requests = set()
	seen_prompts = set()
	prompts = 0
	sessions = set()
	by_bucket = defaultdict(lambda: {'cost': 0.0, 'output': 0, 'calls': 0})
	by_model = defaultdict(float)
	total = 0.0

	for path in files:
		for line in path.open(errors='replace'):
			try:
				entry = json.loads(line)
			except ValueError:
				continue
			if not isinstance(entry, dict) or not isinstance(entry.get('timestamp'), str):
				continue
			if entry['timestamp'] < cutoff_iso:
				continue
			# Skip lines whose fields have unexpected types, rather than aborting the whole tally.
			try:
				if is_real_prompt(entry):
					# A forked or resumed session copies earlier prompts under the same uuid.
					prompt_key = str(entry.get('uuid'))
					if prompt_key in seen_prompts:
						continue
					seen_prompts.add(prompt_key)
					prompts += 1
					sessions.add(str(entry.get('sessionId')))
					continue
				message = entry.get('message') or {}
				usage = message.get('usage')
				if entry.get('type') != 'assistant' or not usage:
					continue
				request_key = str(entry.get('requestId') or message.get('id'))
				if request_key in seen_requests:
					continue
				seen_requests.add(request_key)

				model = safe_label(message.get('model', ''))
				if entry.get('isSidechain'):
					role = 'sub:' + safe_label(entry.get('attributionAgent') or 'unknown')
				else:
					role = 'main'
				effort = safe_label(entry.get('effort') or '?')
				iterations = usage.get('iterations') or [dict(usage, type='message')]
				line_results = []
				for iteration in iterations:
					if iteration.get('type') == 'advisor_message':
						iteration_model = safe_label(iteration.get('model', ''))
						bucket = ('advisor', iteration_model, '-')
					else:
						iteration_model = model
						bucket = (role, model, effort)
					output_tokens = int(iteration.get('output_tokens', 0))
					line_results.append((bucket, iteration_model, cost_of(iteration_model, iteration), output_tokens))
			except (TypeError, AttributeError, ValueError, OverflowError):
				continue
			for bucket, iteration_model, cost, output_tokens in line_results:
				by_bucket[bucket]['cost'] += cost
				by_bucket[bucket]['output'] += output_tokens
				by_bucket[bucket]['calls'] += 1
				by_model[price_family(iteration_model) or iteration_model] += cost
				total += cost

	print(f'Last {days} days, projects matching {wanted}')
	print(f'Sessions with prompts: {len(sessions)}   User prompts: {prompts}   API-equivalent total: ${total:,.2f}')
	if total == 0:
		return
	if prompts:
		print(f'Per prompt: ${total / prompts:,.3f}   Per session: ${total / max(len(sessions), 1):,.2f}')
	print()
	print('By model:')
	for family, cost in sorted(by_model.items(), key=lambda item: -item[1]):
		print(f'  {family:<10} ${cost:>9,.2f}  {cost / total * 100:5.1f}%')
	print()
	print(f'{"role":<28} {"model":<20} {"effort":<7} {"calls":>7} {"out tok":>10} {"cost":>10} {"share":>6}')
	for (role, model, effort), data in sorted(by_bucket.items(), key=lambda item: -item[1]['cost']):
		if data['cost'] / total < 0.002:
			continue
		print(f'{role:<28} {model:<20} {effort:<7} {data["calls"]:>7} {data["output"]:>10,} ${data["cost"]:>9,.2f} {data["cost"] / total * 100:5.1f}%')


main()
