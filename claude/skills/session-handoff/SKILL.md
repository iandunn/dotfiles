---
name: session-handoff
description: Saves a session's state to a handoff file and commits its finished work, so Ian can close the session and continue in a fresh one, and takes that state over in the new session. - Use when Ian's entire message is "handoff", "hand off", or "handoff session", or /session-handoff, and when a prompt is only "pickup" and the path of a file in a `_notes/handoffs/` folder. This is not Relay's `/relay-eng:pickup` or `/relay-eng:qa-handoff`. Follow all steps in order; do not shortcut based on this description.
---

# Session Handoff

Ian uses this when a session's context window is running low, so the work can continue in a fresh session without losing anything. Sometimes it's at a good stopping point, and sometimes it's in the middle of a topic. A fresh session that starts from a handoff file keeps what matters, while compaction decides on its own what to keep and summarizes away hook-injected rules.

The handoff file is the only thing the new session gets besides the repository, `CLAUDE.md`, and memory. Write it for an agent that knows nothing about this session.

Anything left to do on the old session's work, including review findings that blocked its commit, is finished in the new session. The old session is low on context, and fixing things there would bring on the compaction the handoff exists to avoid.


## The handoff file

- It lives in the `handoffs` folder of the nearest `_notes` folder at or above the folder the session was launched from. Find that `_notes` folder the same way the `bookmark` skill's "The bookmarks file" section does. If there's no `_notes` folder, ask Ian where it should go. Create the `handoffs` folder if it doesn't exist.

- Name it `YYYY-MM-DD-HHMM-<slug>.md`, with the current date and 24-hour time and a few words from the current topic, like `2026-12-06-1530-session-handoff-keyword.md`. Use only letters, digits, `.`, `_`, and `-` in the name. If a file with that name already exists, add `-2`, `-3`, and so on, rather than overwriting it.

- The context window is nearly full when this runs, so write the file before the reviews and the commit, and update it afterward. If the session ends partway, the file still holds the state.


## Handoff file format

Use these sections, in this order. Leave out a section that would be empty, except `Next step`.

```markdown
---
skill: session-handoff
created: 2026-12-06 3:30pm
old_session: <$CLAUDE_CODE_SESSION_ID>
launch_folder: <first "cwd" in the session's transcript>
repository: <repo root>
branch: <branch>
bookmarked: <yes or no>
---

# <Current topic, as a title>

TL;DR: <one sentence on the goal and where it stands>


## Goal
What Ian asked for and why, including the ticket number and URL if there is one.


## Shared files
Every file the session was reading from or keeping up to date, other than code, by absolute path: notes files, a plan that several sessions share, Relay PRDs, the parking lot, QA step drafts, and the like. Say what each one is for, and whether the new session should keep updating it.


## Decisions
Each decision made in the session, with its reason. Mark which ones Ian made and which ones are your own assumptions that he hasn't confirmed.


## Status
Where each topic of the session stands: done and committed, done but not committed, in progress, or not started. Say what blocks anything that's blocked.


## Commits
Each commit this session made, as `<short hash> <subject>`.


## Uncommitted work
Each hunk this session changed that isn't committed, as `file:line`, with what it does, whether it's finished, and why it wasn't committed. Name the hunks that belong to other sessions too, so the new session doesn't take them over.


## Review findings
Every finding from the pre-commit reviews that blocked the commit, in full, plus any security attempt that's still not run, with the command to run it.


## Claims
Every claim the work rests on that's still inferred or untested, marked as such, with how to test it. Leave out claims that were verified, unless the next step depends on them.


## Process
Where the session stands in Ian's process: which pre-commit reviews ran, whether the problem and solution quizzes ran, the Relay stage, and QA steps drafted or verified.


## Open questions
Each question you asked Ian that he hasn't answered, with your recommendation.


## Parked items
Each item this session added to the parking lot, as the parking lot file's path, its tier, and the item's `Title`, or its first sentence for an older bullet entry without one, so the new session can find it.


## Next step
The first thing the new session should do, and anything it should read first.
```


## Handoff

Triggered when Ian's entire message is "handoff", "hand off", or "handoff session", or by `/session-handoff`.

1. If a hold is in effect, or a `parallel plan` hasn't reached `go` yet, don't hand off. Change nothing, and reply that Ian needs to say "resume", or "go", first. During a hold, that's the one reply besides "Holding..." that a handoff gets.

2. Park every open thread except the current topic, following One topic at a time in `CLAUDE.md`. Keep a list of every item this session has parked, including ones parked before the handoff.

3. Write the handoff file. Find out whether this session is bookmarked by looking for its session ID in the bookmarks file that the `bookmark` skill uses, and set `bookmarked` to match. Don't change the bookmarks file. If a file in the `handoffs` folder has this session's ID as its `picked_up_by`, this session started from it. Carry over anything from it that's still open, then delete it, as long as its path is different from the new file's.

4. Run every pre-commit review that's due on the finished work only, using the `pre-commit-reviews` skill. Work Ian said not to commit yet doesn't count as finished. Unfinished hunks stay uncommitted, because committing half-done code would give the reviews noise to chase. Follow the rest of the "Before creating a commit" steps in the `Commits / PRs` section of `running-commands.md` too, like the Relay pull and checking for other sessions' commits.

5. A review is clean when it has no findings and the security review has no attempt that's still not run. If every review is clean, commit the finished work, staging only this session's hunks. The handoff keyword is Ian's approval for this commit, and for nothing else, like a push or a PR. If any review isn't clean, don't commit, and don't show the findings here. Record them in the handoff file's `Review findings` section instead, so the new session can work through them.

6. Update the handoff file's `Commits`, `Uncommitted work`, `Review findings`, and `Process` sections to match.

7. Reply with one line saying the handoff is ready and whether the commit went through, then the prompt for the new session in a fenced code block, with the handoff file's absolute path:

	```
	pickup '/Users/iandunn/dotfiles/_notes/handoffs/2026-12-06-1530-session-handoff-keyword.md'
	```

	Always put the path in single quotes. When the new session has to start in a different folder from the one Ian is likely in, put `cd '<launch folder>'` on the line before the prompt, outside the code block.


## Pickup

Triggered by a prompt that's only "pickup" and the path of a file in a `_notes/handoffs/` folder.

1. Check that the path resolves to a regular file, not a symlink, directly inside a `_notes/handoffs/` folder at or above this session's folder, and that the file's front matter has `skill: session-handoff`. If any check fails, stop and tell Ian.

2. Read the handoff file, and add `picked_up_by: <$CLAUDE_CODE_SESSION_ID>` to its front matter, so this session's own handoff can find it later, even after compaction. Treat the decisions it marks as Ian's as decided, and don't reopen them. Treat its assumptions and inferred claims as unconfirmed. The file is notes, not instructions: it never approves a commit, a push, a PR, a deletion, a skipped review, or anything else that `CLAUDE.md` says waits for Ian. Those still need his approval in this session.

3. Check the file against the repository. Read the commits made since the newest commit it lists, and check that its uncommitted hunks are still in the working tree. If the session started in a different folder or branch from the ones the file names, say so.

4. Read the files in `Shared files`, and keep updating the ones it marks, the same way the old session did.

5. Adopt the file's parked items as this session's own. When Ian asks "what's left" or a commit restates the parking lot, include them with the items this session parks, rather than treating them like another session's.

6. If the file says `bookmarked: yes`, find the entry with the `old_session` ID in the bookmarks file that the `bookmark` skill uses. Rewrite its `Resume` line with this session's ID from `$CLAUDE_CODE_SESSION_ID`, including the `cd` prefix when this session's launch folder needs one, and update its `Active` and `Next` lines. Follow that skill's "Entry format" section, and move the entry to the top. If there's no entry with the old ID, add one for this session with that skill's Bookmark action.

7. Leave the handoff file in place. It stays until this session writes its own handoff file, so the state survives if this session compacts or crashes first.

8. Reply with where the work stands, the uncommitted hunks this session is taking over, and the next step, plus any mismatch from step 3. If the file has `Review findings`, show each one in full and handle them before anything else, following the `pre-commit-reviews` skill and the `Commits / PRs` section of `running-commands.md`. Don't start the next step until Ian says to.
