# Claude Code


## Permission hooks

The [hooks](./hooks/) cut down on nuisance approval prompts without opening security holes. They're `PreToolUse` hooks that auto-approve commands whose shape is safe and recoverable, prompt for anything they can't vouch for, and deny a few shapes outright.

* **[`bash_ast.py`](./hooks/bash_ast.py):** A shared parser that the other hooks use to read a Bash command. It runs `shfmt --to-json` and returns every simple command the line could run, including ones inside subshells, `$(...)`, heredocs, `bash -c` strings, and wrappers like `env`, `sudo`, and `xargs`. Hand-written quote scanners kept disagreeing with bash, and each disagreement was a way past a gate. You'll need `shfmt` installed.
* **[`dangerous-command-shapes.py`](./hooks/dangerous-command-shapes.py):** Denies chained commands (`;`, `&&`, `|`, etc), so that each approval covers exactly one command. It also prompts on commands that can't be read statically, like `$EDITOR foo` or `eval "$x"`, and denies destructive git forms however they're spelled.
* **[`file-command-permissions.py`](./hooks/file-command-permissions.py):** Auto-approves `git add`, `git commit`, `rm` of tracked files, and `cp`/`mv` that overwrite nothing untracked, inside a worktree under `.claude/worktrees/`. It also auto-approves read-only git subcommands anywhere. It checks the arguments rather than just the prefix, so `git fetch --upload-pack=<program>` or `git diff --output=<file>` still prompt.
* **[`command-allowlist-permissions.py`](./hooks/command-allowlist-permissions.py):** Auto-approves an allowlist of subcommands for a CLI, and prompts for everything else. It covers `wp`, `vip`, `localwp`, `gh`, and `glab` right now, but adding another CLI only takes a new entry in the `COMMANDS` table. It validates `wp db query` SQL so that reads pass and writes prompt, and it never auto-approves a production target.
* **[`safe-curl-check.py`](./hooks/safe-curl-check.py):** Auto-approves `curl` GET requests when every flag is on a known-safe list. Anything that could upload, write a file, or send credentials falls through to the normal prompt.
* **[`chrome-mcp-permissions.py`](./hooks/chrome-mcp-permissions.py):** Prompts before the Chrome DevTools MCP navigates to a non-local site. Once a site is approved, the agent can click and run scripts on it, so a prompt injection on the page could escalate to code execution. Sites you test against regularly, like a QA environment, can skip the prompt by going under `chromeDevtools.sites` in the global or project `settings.json`, or in `settings.local.json`.
* **[`desktop-app-permissions.py`](./hooks/desktop-app-permissions.py):** Denies writes into macOS app bundles, and prompts before a command launches a GUI app through `open`, `osascript`, etc.

There are tests for each hook in [`hooks/tests/`](./hooks/tests/).


## Other hooks

* **[`name-session.js`](./hooks/name-session.js):** Names a session after the ticket it's working on, and updates the name as the work changes. It looks the ticket up in Jira or Teamwork, so you'd need to swap in your own tracker. A manual `/rename` always wins.
* **[`inject-keyword-rules.py`](./hooks/inject-keyword-rules.py):** Adds a file from [`prompt-rules/`](./prompt-rules/) to the context when a prompt uses its keyword, like "hold" or "pplan". That keeps long, rarely-used instructions out of `CLAUDE.md`, so they don't take up space in every session.
* **[`inject-open-vscode-tabs.js`](./hooks/inject-open-vscode-tabs.js):** Tells Claude which tabs are open in VS Code, so "this file" or a fuzzy file name works in any terminal session, not just the one connected to the IDE. It reads state written by the [`claude-active-tab-informer`](../vscode/extensions/claude-active-tab-informer/) extension.
* **[`iterm-status-dot.py`](./hooks/iterm-status-dot.py):** Shows Claude's status as a colored dot on the iTerm2 tab, without the status words iTerm2 3.7.8 puts in the tab subtitle. The dot turns red while Claude is waiting on a permission prompt, because iTerm2's own blue for that matches its new-output dot. It needs `CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1` in iTerm, which `bash/.bashrc` sets.


## Skills and commands

* **[`/resumebody`](./commands/resumebody.md):** Finds a past session by what was said in it. The built-in `/resume` picker only matches the title, branch, and PR, so a session that changed topics can be hard to find. It uses [`bin/claude-session-search.sh`](./bin/claude-session-search.sh), which only matches text that you typed, rather than tool output or pasted files.
* **[`blocked-site-browser`](./skills/blocked-site-browser/SKILL.md):** Rules for a second Chrome DevTools MCP server that reads pages from sites that block `curl` and WebFetch, like stores and review sites. The server overrides the headless user agent and strips the automation flags that those sites detect. [`chrome-mcp-permissions.py`](./hooks/chrome-mcp-permissions.py) auto-approves the sites listed under `blockedSiteBrowser.sites` in `settings.json` and prompts for any others, and the skill tells the agent to treat page content as untrusted data.
* **[`reading-pdfs`](./skills/reading-pdfs/SKILL.md):** Extracts PDF text with poppler, instead of letting the Read tool render every page as an image. That uses a small fraction of the tokens.
* **[`chrome-mcp-setup`](./skills/chrome-mcp-setup/SKILL.md):** Runs the Chrome DevTools MCP headless with a throwaway profile for each session, so parallel sessions don't lock each other out, and the agent never touches your real browser profile. [`bin/close-isolated-chrome.sh`](./bin/close-isolated-chrome.sh) closes only the current session's Chrome, so the agent never needs `kill` permission.
* **[`reviewing-prs`](./skills/reviewing-prs/SKILL.md):** Reviews someone else's GitHub PR or GitLab MR. A code review and a security review run in parallel. It drops low-impact findings and nitpicks, because they're a waste of time for both the reviewer and the author. It drafts a comment for each issue that holds up, but walks you through the issues one at a time and only shows a draft if you ask for it. When the PR is part of a stack, it reviews every PR in the stack that hasn't been approved yet.
* **[`responding-to-code-review`](./skills/responding-to-code-review/SKILL.md):** Sorts the feedback other people leave on your PRs into fix, consider, and drop, based on whether each problem has a tangible impact or is only theoretical. Low-impact findings and nitpicks are common, and acting on them wastes time, so they're kept out of the way rather than treated like real problems. It walks you through the fix items one at a time, covers the rest in a single message, and then drafts a reply to the reviewer.
* **[`bookmark`](./skills/bookmark/SKILL.md):** Records an unfinished session in the project's bookmarks file, with the command that resumes it, so you can close the tab and find it again weeks later. `/unbookmark`, or "done" as the whole message, removes the entry, and `/bookmark cleanup` suggests stale entries to remove.
* **[`parallel-plan-worktrees`](./skills/parallel-plan-worktrees/SKILL.md):** Has the agent implement in its own git worktree, then patch the result into the main checkout when you say `go`. That lets several sessions work in the same repo without stepping on each other's changes.
* **[`wordpress-core-contributing`](./skills/wordpress-core-contributing/SKILL.md):** Distills the [Core contributor handbook](https://make.wordpress.org/core/handbook/) and the [coding standards](https://developer.wordpress.org/coding-standards/) into rules for commit messages, props, Trac keywords, pull requests, tests, and backports. Inside a `wordpress-develop` checkout, Core's conventions override the global rules.


## Instructions and status line

* **[`CLAUDE.md`](./CLAUDE.md):** My global instructions. They're specific to me, but some sections are easy to adapt. "Response Style" keeps replies short and tells the agent not to narrate its process. "One topic at a time" keeps a session from fanning out into a dozen open threads, by parking new topics in a file. "Hold / Resume" lets you send several prompts without getting a reply to each one.
* **[`rules/`](./rules/):** Rules for writing code and prose, running commands, and debugging. `writing-for-humans.md` is probably the most reusable one, but it refers to a `writing-in-my-voice` skill that isn't in this repo, so you'd need to remove that reference.
* **[`ccstatusline-reset-alert.js`](./ccstatusline-reset-alert.js):** A [ccstatusline](https://github.com/sirmalloc/ccstatusline) widget that only shows when your rate limit resets once you've used most of it, so it doesn't clutter the status line the rest of the time.
