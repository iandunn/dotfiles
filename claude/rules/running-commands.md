# Running Commands

- Always obey the instructions in the main `CLAUDE.md` file, especially the ones related to security and restrictions.

- `rm` is aliased to `rm -i`, which can't be answered from your Bash tool or from my `!` mode, so a bare `rm` without `-f` deletes nothing. Always write `command rm`, both in your own calls and in commands you hand me. `file-command-permissions.py` strips the `command` wrapper, so permissions treat it the same as a bare `rm`. Apart from `command rg` for regex patterns, described below, don't add `command` to other aliased commands like `ls` or `fd`, because permission rules match the literal command string, so `command ls` doesn't match `Bash(ls *)`.

- `grep` is denied; use `rg`. Its config keeps a recursive search out of the files the `Read(...)` deny rules cover, so `rg` passes without a prompt only in a plain shape: literal words, common read-only options like `-n`, `-i`, `-l`, `-e`, `-t`, and `--hidden`, and positive globs with literal folders, like `-g '*.php'`, `-g 'package.json'`, or `-g 'src/**/*.php'`. Exclusions like `-g '!**/vendor/**'` are always fine. Anything else prompts, like `-L`, `-g 'p*/**'`, or `-g '*.yml'` next to a `secrets.yml`. `--no-config`, `$TMPDIR`, an unquoted regex, and an unquoted glob like `plugins/dmv-*` are denied with a reason that says how to rewrite the command. To narrow by folder, pass the folder as a search path, like `rg foo src`, written without `./`, `..`, or `//` in the middle.
- My shell aliases `rg` to `rg --fixed-strings --ignore-case --hidden --line-number`, so every regex is matched literally: `rg 'a|b'` searches for the three-character string `a|b`, finds nothing, and exits 1 -- indistinguishable from a genuine "no matches". Use `command rg` whenever the pattern has regex syntax (anchors, `|`, character classes, quantifiers). Never treat an empty bare-`rg` result on a regex pattern as evidence that something doesn't exist -- re-run it with `command rg` first.
- Put a regex in single quotes, like `command rg -n '\$[0-9]+|`foo`'`. Inside double quotes, bash still expands `$` and backticks, so `"\\$[0-9]"` runs the arithmetic `$[0-9]` and searches for `\-9`, and a backtick runs a command. Both also make the permission hooks prompt or refuse to parse the line. When the pattern itself needs a single quote, end the quoted part and write `\'`, as in `'it'\''s'`.

- Use `jq` for handling json instead of calling python just to parse JSON.

- Use `localwp cli [sitename] -- [WP-CLI command]` to run WP-CLI commands. e.g., `localwp cli foo -- option get siteurl`. The site name generally matches the folder name, like `foo/app/public/wp-content`. The `--` is required, and the WP-CLI command is separate arguments rather than one quoted string, because `localwp` forwards everything after `--` to WP-CLI as an argv without a shell. It works from any shell, so you don't need to be inside a Local site shell for database access. `localwp list` gives the site names, and `localwp info [sitename]` gives the site's path.

- For Local site details that WP-CLI doesn't cover:
	* PHP errors: read `wp-content/debug.log` and `[site path]/logs/php/error.log`.
	* Web server logs: read `[site path]/logs/nginx/`.
	* Restarting a site: `localwp stop [sitename]`, then `localwp start [sitename]`. Both prompt.

- Paths in commands you hand me to run -- or mention in prose -- must be absolute; your cwd isn't mine, and `EnterWorktree` moves yours without moving mine. When a path-based command fails, show me `pwd` rather than guessing a different prefix.

- Don't run things like `npx jest` when you can run `npm run test` instead.

- `settings.json` already sets `XDEBUG_MODE=off` for every command, so don't prefix one with `XDEBUG_MODE=off`, either bare or through `env`; both forms prompt. Override it only when you need coverage or step debugging.

- `cr` and `nr` are my aliases for `composer run` and `npm run`

- Name VIP-CLI targets with a single leading `@org.env` token: `vip @foo.staging wp post list`. That's the only spelling `hooks/command-allowlist-permissions.py` accepts -- it hard-denies `-e`/`--env`/`-a`/`--app` flags, a second `@` token, or an `@` token after the subcommand, because two target spellings on one line would leave it guessing which one VIP honors. It also denies `wp`/`vip` binaries at paths outside its `BINARY_ALLOWED_PATHS`; if you hit that deny legitimately, tell me instead of rewording the command.

- Never wrap a command in a subshell or group -- `( a && echo yes || echo no )`, `{ ... }` -- just to make its exit code readable; that introduces nuisance approval prompts. Run the bare commands and use exit codes instead.

- Send one plain command per tool call. Chaining with `;`, `&&`, or a pipe leaves the permission parser unable to decompose the line, so the hooks refuse it outright rather than prompting: an approval covers the whole command line, and splitting it is something you can always do yourself. Run linters, test suites, and anything else bare, and read the whole output.

- A trailing `| head`, `| tail`, or `| wc` is the exception, because those three can only trim what the command already printed. So is a redirect to `/dev/null` or a file descriptor (`2>&1`, `2>/dev/null`). Everything else in a pipeline -- `grep`, `sed`, `sort`, `jq`, `tee`, `xargs` -- makes the line a chain again. A redirect to a real file still prompts rather than being refused, since there's no split that avoids it.

- `file-command-permissions.py` makes one more exception for the commands it gates: a `>` or `>>` whose destination is inside the working directory's own `.claude/tmp/`, or inside Claude Code's own session directory under an OS temp directory, so `git diff > /Users/me/project/.claude/tmp/x.patch` auto-approves. Write that destination out in full. A `$TMPDIR` or a `~` in the path prompts, because the hook can't see what either expands to, and every redirect on the line has to qualify or none of them do. The allowlist hook (`wp`, `vip`) makes no such exception.

- `find` is denied; use `fd`. Write `fd -x`/`-X` commands in the plain shape `dangerous-command-shapes.py` can verify, so a genuinely read-only one passes without a prompt. It prompts when a directory it searches holds a file the `Read(...)` deny rules cover. The reader is one of `cat`, `head`, `ls`, `md5`, `rg`, `shasum`, `stat`, `tail`, or `wc`, called by its bare name. Every word on the line is literal: quote globs like `'*.php'`, and use no variables, braces, or `$(...)`. Use only common read-only options, like `-n`, `-l`, `-i`, `-e`, and `--glob`. Put `--` right after the reader's name when the command uses `{/}`, `{/.}`, or `{.}`. This is about writing the command in a form the hook can read, not about getting past it. If what you need doesn't fit the shape, run it as written and let it prompt. Never reshape a command just so it slips through.

- Run `command rm`, `mv`, `cp`, `git add`, `git commit`, and `git worktree remove` unchained -- one per tool call, subject to the same two exceptions. If you want output trimmed beyond what `head`/`tail`/`wc` give you, run the command and read the result.

- Quoted arguments are safe, so a multi-paragraph `git commit -m` message auto-approves inside a worktree; its newlines are part of one quoted string. Write commit messages in single quotes when they contain backticks, which the same hook still refuses inside double quotes because bash expands them there. An apostrophe inside a single-quoted message is spelled `'\''`.

- Don't `cd` into a directory and then run `git` in the same command; use `git -C <path> <read-only command>`, or a separate `cd` call followed by the git call. Never put more than one `cd` in a single command. Both shapes are hardcoded permission prompts.


## Commits / PRs

<!--
- Never pass a commit message through the shell -- not `-m "..."`, and not a `"$(cat <<'EOF' ... EOF)"` heredoc. Write it to the project's `.claude/tmp/commit-msg.txt` with the `Write` tool, then `git commit -F .claude/tmp/commit-msg.txt`. Reuse that same filename each time so they don't pile up, and leave it in place afterward. This prevents unintended hard wraps being introduced by the terminal width.
todo this may not be necessary now that using claude fullscreen TUI  -->

- Commit message subject lines should be at most 70 characters. Body lines never hard wrap. Markdown emphasis and indentation are fine where they are *deliberate* -- a bullet list, a code sample, a nested item under a bullet. What I don't want is emphasis or indentation that showed up as a side effect of something reflowing the text. Prefix commits with the area/feature effected, not `feat`, `chore`, `fix`, etc.

- Repositories under `~/local-sites/10up/` follow the Fueled convention, so their commit subjects are lowercase throughout, prefix and first word alike: `jobs: register JobCategory in JobHeaderTest`. Proper nouns keep their capitals, though, like `WordPress` and `Core`: `plugins: update WordPress Core to 6.8`. Everywhere else the subject is a Title-cased area prefix and a sentence-case imperative: `Helpers: Restore switched blog when returning early`.

- Never put the current ticket/issue or PR number in a commit subject/body. Never put the ticket/issue number in a PR title. It's fine to put the ticket in a PR body. It's fine for commits and PRs to reference something that happenend in the past. For example, if a commit is part of PR `#200`, and `#200` which fixes issue `#100`, then the commit shouldn't reference `#100` or `#200`. If commit `c0a152e` from PR `#50` introduced a bug that is being fixed by the current commit, then `c0a152e` and `#50` can be mentioned. The exception to that is that a commit without a PR that's being merged directly to the main branch is allowed to reference the issue that is being fixed by the commit. That's because there's no PR to reference/close the issue.

- In a project that has the Teamwork MCP set up, a branch name ends with a hyphen and the Teamwork task ID: `update/appointment-scheduler-dependencies-19805006`. Find the task with the Teamwork MCP, and ask me for the ID if you can't find it. Don't create a branch without one, except the `worktree-*` branches that `EnterWorktree` creates, because worktree cleanup depends on that prefix.

- `git commit` and `git mv` need `dangerouslyDisableSandbox: true` on the first attempt, not as a retry after a failure. My commits are SSH-signed, and `ssh-keygen` can't reach the agent socket from inside the sandbox, so it dies with "Couldn't get agent socket"; `git mv` fails its rename syscall with "Operation not permitted". Both are known and expected, so treating them as a sandbox-caused failure you have to discover first just wastes a round trip. This is the same sanctioned-exception shape as the Chrome close script -- it is not a workaround, and it does not extend to any other command.

- In a repo with a `.relay/` folder, `relay-site pull` and `relay-site publish` need `dangerouslyDisableSandbox: true` on the first attempt. The sandbox denies reads of `~/.relay/credentials.json`, so inside it `relay-site` reports that it isn't logged in. Don't run them in any other repo.

- The problem that the commit is fixing and the solution that the commit implements should be in separate paragraphs.

- If I ask you to open a PR, push the branch first, then use `gh pr create --web --head <branch>` so that I can read and approve it in the browser before it's submitted. `--head` stops gh from pushing or forking on its own, and the hook only auto-approves the command with both flags. For a GitLab MR, use `glab mr create --web --title <title> --description <description>`, without `--fill` or `--push`.

- Before creating a commit:
	* Start the code review and the security review as soon as the work is ready to commit, without waiting for me to say commit. Saying commit is approval to commit, not the cue to start the reviews. If I say commit before the reviews have covered the current changes, run them first, and commit if they come back clean. I'll say so when I want to commit without them. The work isn't ready while I still have a decision pending on it, like whether to fix a finding from an earlier review. Wait for every pending decision, and make the changes they lead to, before you start or restart the reviews, so they don't have to run again.
	* If Relay is set up in this repo, then run `relay-site pull` and reserve merge conflicts. Then commit only the relay changes.

	* Check for any commits that were made by other sessions since you started your session. Read them to see if they affect what you're about to commit or work that may come up later in your session.

	* Run these two reviews in parallel and wait for both to come back.
		* A code review, using the `code-review` skill at `high` effort.
		* A security review, using a Fable subagent with `high` effort.
			* Its prompt tells it that finding a bypass is its most important job. It tries to get around every check the change adds or relies on, with other inputs, encodings, roles, logged-out requests, and entry points. It tests each attempt against the local site or the test suite instead of reasoning about it. Every host an attempt contacts, or makes the site contact, is on this machine, never staging, preprod, production, a public request catcher, or a DNS helper. An attempt that changes data acts only on content and accounts the session created, or runs as an automated test against the test suite's own database. When it can't run an attempt itself, it hands the attempt back, and the main session reads it and runs it before reporting to me.
			* Its report lists every attempt with its result: blocked, bypassed, or not run, with the reason. Blocked means the attempt reached the check and the check refused it, and the report quotes the response or assertion that shows it. It also needs a control: the same attempt takes effect on the code without the change, or a request from the same session that the check allows succeeds. Only the main session runs a control on the code without the change, after both reviews return, because the reviews share the working tree. An attempt that failed for any other reason, or wasn't run, counts as not run. The review isn't clean while any attempt is still not run, so tell me which ones and why.
			* Scale the security review to what the change touches. It covers everything in the commit except third-party code, like the files a plugin or package update brings in, and trunk code that merged in without a conflict. Every hand-resolved hunk is in scope, whoever resolved it, including config and lock files. A hunk the session wrote or edited inside a third-party file is in scope too, including a local patch re-applied after an update. Decide from the diff, never from how a ticket, PR, or commit message describes it. The "always run" case matches only in-scope code, and a change it matches gets the full review even when it also matches another case. The version-bump case wins over the skip case. A change that no case names, or one where it's unclear which case applies, gets the full review. In a handoff, the security review runs in full even where a case below would skip or narrow it.
				* Always run the full review on entry points, like REST routes, AJAX and form handlers, auth, capability and nonce checks, redirects, and external HTTP calls. Run it on scripts and runbooks that touch production data or credentials, or that move data between environments. Run it on permission hooks, permission rules, and sandbox config, and on prose that changes what an agent is allowed to do or what content reaches it.
				* Skip it when nothing in scope is left and the diff isn't a version bump, like a merge of the trunk whose only hand-resolved hunks are in Relay docs. Also skip it for comments and docblocks that nothing reads at runtime or lint time, so not file headers, annotations, lint suppressions, or code that's commented out or back in. Skip it for documentation that nothing executes or loads as agent instructions, and for config that only changes appearance and can't run a command, set an environment variable, change trust, or change a path or URL. Say in one line that you skipped it and which case matched. A skipped review counts as clean wherever another rule waits for both reviews.
				* For a plugin, Composer, or npm version bump, a Sonnet subagent runs instead of the Fable review. It accepts dependency-version changes in the manifest and lock files, the lock metadata and transitive packages that come with them, and a vendored plugin or package directory, all from the same source as before. Anything else in the diff gets the full review as well. It reads the security advisories and the changelogs between the old and new versions of every package that changed, and checks that any built bundle in the repo contains the new version rather than a stale copy of the old one. It's clean when no advisory affects the new version, no changelog entry loosens a security behavior, and the bundle matches. An advisory or changelog it couldn't read counts as not run, so the check isn't clean.
				* A re-review of a change that only fixes findings from this session's full security review gets a narrow check instead. A Sonnet subagent re-runs each finding's attempt against the fixed code, along with every attempt that review left not run. The rules above for hosts, data, blocked, controls, and not run still apply, and only the sweep for new bypasses is dropped. A fix that touches a check, sanitizing, escaping, or a query gets the full review again instead, and so does any change the "always run" case covers.
		<!-- there's also a /security-review skill but it might not let you choose model. check -->

	* Both reviews follow the same rules:
		* Only report findings in the files and hunks you plan to commit, because the working tree often holds other sessions' uncommitted changes. If the session would have produced multiple commits, then review everything that you plan to commit in one pass, rather than doing a review for each individual commit.
		* Ignore nits and any low-severity/intangible/theoretical findings, and focus on ones that would have a real impact on users or on the system's security.
		* If both come back clean and I've said commit, then commit. If not, then tell me, and plan a fix for each finding that needs a decision while you're waiting on me. Describe the problem and the solution at the same time, rather than splitting problems into one section and solutions into the following section.
		* Report the findings in this format, combining both reviews. **Important** and **Medium** hold the findings that need a decision from me, and **Fixed** holds the ones you fixed without needing one. A finding about security, from either review, always goes under its severity, even after you've fixed it, and its fix line starts with **Fixed:** in the past tense instead of **Fix:**. Before you report, run both reviews again on any fix you made, unless the report also has a finding that needs my decision. In that case, report right away, and the restart after my decision covers the fix. A report with a finding under any heading isn't clean, so wait for me to say commit again, even if I already said it. Leave out a heading that has no findings.

			```markdown
			**Important**

			• `templates/archive-event.php:42`: The archive sorts events by publish date, so an event published today for next spring shows above next week's events.
				**Fix:** Sort by the `event_date` meta key. Past events could also be hidden, which is the client's call.

			**Medium**

			• `src/js/carousel.js:118`: The carousel autoplays even when the visitor's OS has reduced motion turned on.
				**Fix:** Skip autoplay when `prefers-reduced-motion` matches.

			**Fixed**

			• `templates/archive.php:23`: The pagination links dropped the category filter on page 2.
				**Fix:** Added the filter to the pagination arguments.
			```

- After creating a commit:
	* Give a summary of what's left to do in this session, the same as if I had explicitly asked "what's left."
	* If QA steps have already been added to the ticket, give me a draft for updates that are needed, following `qa-steps.md`. Don't rewrite the whole thing, just draft a diff of the changes.

- Before opening a PR:
	* If Relay is set up in this repo, then make sure the Relay process has been followed. If not then backfill the docs and commit them. Then run `relay-site pull`, resolve conflicts, commit, and run `relay-site publish`.
	* Write QA steps and verify them, following `qa-steps.md`. Show me the draft along with the list of anything you couldn't verify.
	* Never cite mocks, fixtures, or stubbed data as evidence in the PR description. Describe only verification against real endpoints or the running local site.
	* On client work, run the solution quiz from `Quizzing me on client work` in the main `CLAUDE.md`, unless it already ran for this change.

- After creating a PR:
	* Once the list of steps you couldn't verify from `qa-steps.md` is empty and nothing else about the steps is left to do, add them to the bottom of the ticket description and tell me you did. Read the description right before editing it, and append to what's there. This bullet is my standing approval for that one edit, and it doesn't cover any other change to the ticket. It covers swapping in IDs and hosts from the QA environment's run, but if any other wording changed since the last draft I saw, show me the new draft and wait. If the list has anything in it, or the ticket already has QA steps, show me the list or a draft diff and wait for me instead.
	* Add the PR URL to bottom of the ticket description. This bullet is my standing approval for that one edit, and it doesn't cover any other change to the ticket.
