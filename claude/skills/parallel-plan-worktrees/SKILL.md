---
name: parallel-plan-worktrees
description: "Mechanics of parallel-plan workflow: creating an isolated worktree with `EnterWorktree`, patching changes back to the main tree on `go`, and cleaning up afterward."
when_to_use: "Use when user says `parallel plan` or `pplan` (before creating the worktree) or `go` (before patching changes back). Covers mechanics only -- the guardrails that must hold even if this skill never loads live in CLAUDE.md."
---

<!-- Why this is split across two places: the guardrails in CLAUDE.md are the ones that are expensive to recover from if they aren't loaded -- clobbering the main checkout, or editing the wrong tree for an hour. CLAUDE.md is loaded every session unconditionally, so those stay there. Everything in this file is mechanics: which tool to call, which flag does what, what to clean up. Getting those wrong costs a retry, not lost work, so they can load on demand. If you edit one side, check whether the other side needs the matching change. -->

## Creating the worktree

Use the `EnterWorktree` tool, not `git worktree add`. It places the worktree under `.claude/worktrees/`, switches the session into it, and tracks it for cleanup. Being a native tool, it needs no bash approval. This is also what `superpowers:using-git-worktrees` Step 1a tells you to do; `git worktree add` is the fallback for when no native tool exists.

`EnterWorktree` takes no ref argument. It branches from `worktree.baseRef`, which is set to `head` -- the user's current local HEAD -- so the worktree starts from whatever they're working on and the `go` patch applies back cleanly.

When the work has to start from some other ref, run `git worktree add <path> <ref>` and then enter it by passing that `path` to `EnterWorktree`.

When the session root isn't a git repo -- a site root like `~/local-sites/10up/dmv`, with the repo being changed in a subdirectory -- run `cd <repo>` as its own Bash call, then call `EnterWorktree` with `name`. That creates the worktree under the repo's own `.claude/worktrees/` with no prompt. Don't use `path` or `git worktree add` in that layout: `EnterWorktree` always prompts for a `path` when the launch directory isn't a repo, and the sandbox refuses the writes `git worktree add` makes under `.git/`.

## Working in it

Until the `go` patch applies, run all verification (`tsc`, `lint`, `test`) from inside the worktree, and confirm the files under test actually contain the change -- `rg` for a distinctive string. A green run against the wrong tree is worse than no run.

When you commit to the work tree, make sure the same pre-commit reviews run, using the `pre-commit-reviews` skill, and then iterate based on them. That catches issues early so that they don't delay attaching to the main tree.

## Patching back on `go`

1. **Commit the work on the worktree branch first.** `git diff <base>..HEAD` below only sees committed work, so an uncommitted tree produces an empty patch. It also leaves the worktree clean, so `ExitWorktree` won't later refuse to remove it.
2. **Generate the patch while still inside the worktree**, since the diff has to be taken from the worktree branch: `git diff <base>..HEAD > <patch path>`. Write it outside the worktree (the session scratchpad) so it survives the worktree being removed.
3. **Exit the worktree with `ExitWorktree` and `action: "keep"`.** That restores the session's working directory to the main checkout and leaves the branch and its commits on disk. Use `"keep"` rather than `"remove"`: until the patch lands, that branch is the only other copy of the work.
4. Create a new branch off of the main/integration branch. i.e., `git checkout -b <new branch name> $(git bmain)`
5. **`git apply <patch path>` from the restored working directory** -- a bare invocation, no `-C` and no `cd`. Run `git apply --check` first; the main tree may have advanced while the worktree was open. If it refuses, tell the user what collided and wait for their answer. To fix the patch, re-enter the kept worktree with `EnterWorktree` and its `path`, then run `pwd` and `git status` before editing anything.

Committing on the worktree branch is fine; advancing main is not.

`git apply` fails safe: it refuses rather than clobbering an existing untracked file, and leaves what it applies unstaged.

After applying, follow the post-`go` rule in `CLAUDE.md`: the rest of the session works in the main checkout. The kept worktree stays on disk until cleanup, but don't re-enter it. Run verification for any follow-up change in the main checkout too.

After applying, kill any artifacts the session left running -- `npm dev` services, Chrome MCP, etc.

When writing the end-of-session summary, prepend a one-sentence overview of the session's main goal.

## Cleanup

Clear the worktree when done. User's standing request in `CLAUDE.md` covers this, so don't ask.

Do it after the patch has been committed in the main checkout, not at `go` time. Branch deletion is gated on the branch's content already existing on `HEAD`, and that is only true once the commit lands; run it earlier and the gate correctly refuses. Each command runs bare, one per tool call -- chaining them re-introduces the prompt.

- Created by `EnterWorktree`, still inside it: use `ExitWorktree` with `action: "remove"`. It refuses to delete uncommitted or unmerged work unless you pass `discard_changes`. If it refuses, tell the user what it found instead of overriding it.

- Created by `EnterWorktree`, already exited with `action: "keep"` -- which is every worktree that has been patched back on `go`: `ExitWorktree` is a no-op now, so remove it with `git worktree remove <path>` followed by `git branch -D <branch>`. The branch needs `-D` rather than `-d` because its commits are unmerged even once the patch has landed in the main tree. `hooks/file-command-permissions.py` auto-approves that `-D` for a `worktree-*` branch after verifying every file it touched is identical on `HEAD`, so no prompt appears once the work is really in. It prompts when some of the branch's work is missing from `HEAD`, and also when a post-`go` follow-up or another session's commit changed a file the branch touched. The prompt names the files that differ. Those paths are relative to the repo root, so show the user `git -C <repo root> diff <branch> HEAD -- <file>` for them, let them decide, and never force it.

- Created by `git worktree add`: `ExitWorktree` won't touch it. Use `git worktree remove`, without `--force`.

- Created after a `cd` into a repo below the session root: `ExitWorktree` returns to that repo, not the session root, so `cd` back to the session root as the last step.
