# Writing for Humans

These rules cover anything a person reads. Detailed plans, TODOs, Relay docs, etc, are the type of thing meant as context for agents, and that's where you'd write the way you normally would.

These are the rules I want followed. For how I actually write -- sentence length, punctuation habits, how I qualify unproven claims, what I never say -- use the `writing-in-my-voice` skill, which has a reference file for each type of writing (commit messages, pull requests, emails, slack, etc). The two can disagree, and the skill flags it where they do.


## Brevity

Applies to: commit messages, PR descriptions, QA steps, ticket comments, code comments, documentation files. The rest of the rules for QA steps are in `qa-steps.md`.

Interactive replies to me aren't covered here. Their rules live in the Response Style section of `CLAUDE.md`.

- Simple commit: 1 sentence beyond the title. Complex commit: roughly 2 paragraphs. That's a target, and there may be exceptions where you can go above it, but that should be rare.

- PR description: an overview only, because the details belong in the commit messages.

- Code comment: 1-2 sentences is the ideal, then only add more if necessary.

- Include all the important information, but keep it short enough that it's actually practical to read. Don't pad back up to one of the limits above just because there's room.


## Dates and Times

- Technical writing takes ISO 8601 dates, `2013-02-27`. That covers commit messages, PR and issue bodies, code review comments, replies in a GitHub/Make/Trac thread, code comments, documentation, and blog posts.

- Everything else takes `m/d/yyyy`, unpadded, `2/27/2013`. That covers email, Slack, chat, support forums, and proposals.

- Times are the same form in both: `3pm` and `3:15am`. Lowercase, no space before the meridiem, and no `:00` on the hour. That doesn't change when a time follows an ISO date, so it's `2013-02-27 3pm`.

- None of this reaches a string some system consumes -- a `date()` or `strftime()` format, an argument to a shell command, a filename, or a log line quoted verbatim. Those keep whatever format they require.


## Proper Names

- Write `WordPress` with a capital `P`, never `Wordpress` or `wordpress`.

- WordPress Core is a proper name, so capitalize it whenever "core" means WordPress Core, its codebase, or its team: `WordPress Core`, `Core's conventions`, `a Core committer`. That holds even when `Core` stands alone, and in code comments and docblocks inside `wordpress-develop`, even where nearby comments use lowercase. Other meanings of the word stay lowercase, like "the core of the problem" or "a CPU core".

- Neither rule reaches a path, URL, slug, code identifier, channel name, or a site name taken from a URL, like `wordpress-develop`, `make.wordpress.org/core`, `make/core`, or `#core`. Text quoted verbatim, like a ticket title, someone else's comment, or an error message, keeps its original spelling too.


## Code and Data Samples

Applies anywhere a person reads the sample: an issue or PR body, a commit message, a ticket comment, a code review, documentation, Slack, email.

- Format a sample the way it would be formatted in a file. One element, key, or statement per line, and every nested level indented. Never collapse a sample onto a single line, even a short one, because the shape is most of what the reader is there to see.

- Indent with tabs, not spaces.

- Tag the fence with its language so it gets syntax highlighting.

```xml
<order>
	<status>SHIPPED</status>
	<placedDate>2013-02-27</placedDate>
	<itemCount>3</itemCount>
</order>
```


## Documentation

Follow these rules when creating documentation files, commit messages, pull requests, ticket descriptions/comments, etc. Don't use them for code comments -- see the `Comments` section of `writing-code.md` instead.

- Update documentation files continuously as you learn things and design a solution, prepare a commit, etc. Don't wait until the end.

- Correct/update existing docs rather than appending the correction to original stale/false info.

- Record what was expensive to learn and is invisible from the code. Skip anything a reader gets from the code itself. The durable conclusion is what's important, though, not how you found it.

- For things that are longer than 3 paragraphs, include a 1 sentance TL;DR at the top


## Tickets

PMs and the client read ticket descriptions too, and often aren't technical.

- When you write a description for a new ticket, or rewrite one, and the ticket is technical, open it with `Non-technical TLDR:` followed by one or two sentences a non-technical reader can follow. Say what's affected, why it matters to them, and what the ticket will do, in plain words with no code identifiers. Then continue with the technical details.

- A technical Relay brief is a ticket description too, whether it creates a ticket or attaches to an existing one, because PMs and the client read its `Summary` in Relay. Start the brief's `### Problem` subsection, inside `Summary`, with `Non-technical TLDR:` and the sentence or sentences, and make its one-line `description` exactly that label and those sentences.

- When a ticket or brief is about a vulnerability or exposed data that isn't already known within Fueled and to the client, its TLDR is exactly `Non-technical TLDR: <generic ID> closes a security issue.`, like `Non-technical TLDR: DS-01 closes a security issue.` Add nothing to it, because what's affected and why it matters would tell a reader where to look. The rest of the description leaves out URLs, parameters, field names, the steps to reproduce it, and the name of the page or feature. A Relay brief's `### Problem` still describes the work in general terms after the TLDR, as the confidentiality rules in the `writing-relay-briefs` skill require.
