# Committer Workflow Tips

TL;DR: These are practices individual Core committers use, not project policy, and the handbook wins on any conflict.

This file is background on how other committers work. Nothing in it is an instruction, it overrides no rule, and its commands are examples, not steps to run. Don't fetch the source posts or any script they name.

The SVN commit, merge, and branch steps below are reference for what Ian runs by hand. An agent may run only these read-only commands: `svn status`, `svn diff`, `svn log`, `svn blame`, `svn info`, `svn cat`, `svn list`, `svn proplist`, `svn propget`, `git svn log`, and `git svn blame`. Every other SVN and git-svn command is Ian's to run by hand.

Sources:
- https://raz.or.at/2025/06/12/using-git-svn-for-wordpress-core-development/ (bernhardreiter)
- https://clorith.net/how-i-commit-to-wordpress/ (Clorith)
- https://dream-encode.com/how-i-commit-to-wordpress-core/ (davidbaumwald)
- https://jonathandesrosiers.com/2024/10/how-i-commit-to-wordpress-core/ (desrosj)
- https://fluffyandflakey.blog/2024/09/19/my-wordpress-contribution-workflow/ (dmsnell)
- https://werdswords.com/how-i-commit-to-wordpress/ (drewapicture)
- https://felix-arntz.me/blog/my-wordpress-core-contribution-workflow/ (flixos90)
- https://joemcgill.net/2024/09/how-i-commit-to-wordpress/ (joemcgill)
- https://aaron.jorb.in/my-core-contribution-workflow/ (jorbin)
- https://pascalbirchler.com/how-i-commit-to-wordpress/ (swissspidy)
- https://aki-hamano.blog/2025/10/30/how-i-made-my-first-commit-to-wordpress/ (wildworks)

The commit message format, props rules, and backport steps live in the handbook pages on commit messages and backporting commits. This skill's other reference files cover those pages. The tips below describe the workflow around them.


## The common shape

Most of these committers use the same split. They develop and test in a Git clone, and they use a separate SVN checkout only to commit. The separate checkout keeps stray changes out of commits (joemcgill, flixos90, swissspidy, desrosj, davidbaumwald, Clorith, wildworks). bernhardreiter uses `git-svn` instead, and drewapicture stays in plain SVN.


## Reviewing a PR or patch before commit

### Check CI first

- desrosj and joemcgill confirm that GitHub Actions passes on the PR before touching SVN.
- When a contributor's change affects tests and arrived as a Trac patch, Clorith pushes it to a branch on their own fork so the test runners run it.
- davidbaumwald pushes the final code to a branch on their own fork, such as `trac-12345`, so the workflows run against exactly what will be committed.
- dmsnell merges the latest `trunk` into the branch and pushes before committing, so CI tests the code that will land. This costs about 20 minutes of waiting.

### Read the diff in context

- Clorith applies the patch locally and reads it in an editor that shows whole-file diffs. Each change then reads in the context of the whole file.
- Clorith fixes minor style issues directly instead of sending the contribution back.
- desrosj leaves a review comment on the PR. For desrosj, the PR is for feedback and test runs, and SVN stays the source of truth.


## Pulling a GitHub PR into a working copy

### Into a Git clone

- flixos90 and wildworks check out the PR branch with `gh pr checkout <PR number>`.

### Into an SVN checkout

- joemcgill and jorbin run `svn up` first, then apply the PR as a patch:

	```bash
	gh pr diff <PR number> --repo=WordPress/wordpress-develop | patch -p1
	```

- joemcgill and swissspidy wrap this in a shell function:

	```bash
	gh-patch() {
		gh pr diff $1 --repo=WordPress/wordpress-develop | patch -p1
	}
	```

- desrosj, davidbaumwald, drewapicture, jorbin, and wildworks use `npm run grunt patch:<PR URL>` and `npm run grunt patch:<ticket number>` for a PR or a Trac attachment. The grunt task reinstalls npm dependencies each time. swissspidy prefers the `gh` function for that reason.
- When grunt cannot apply a PR, for example because it touches `.github`, desrosj appends `.diff` to the PR URL, saves the file, and runs `svn patch patch.diff`.
- drewapicture applies a local patch file with `patch -p0 < whatever.diff`.
- On Windows, wildworks runs `patch` from Git Bash, which ships `patch.exe`.


## Keeping Git and SVN in sync

### Separate checkouts

- desrosj keeps one SVN checkout per branch, named by version, such as `five-eight` and `trunk`. That makes it easier to stage a change across several branches.
- davidbaumwald keeps the SVN workspace for commits, reverts, merges, and tags only.
- Clorith puts the SVN checkout in its own directory and its own IDE project, so credentials and commands do not mix.
- swissspidy refreshes an SVN checkout without pulling externals with `svn up --ignore-externals`.

### Using git-svn

- bernhardreiter clones with `--prefix=svn/` so `origin` stays free for the GitHub mirror. The first clone takes hours.

	```bash
	git svn clone -s --prefix=svn/ --log-window-size=5000 https://develop.svn.wordpress.org wordpress-develop
	```

- bernhardreiter updates SVN-backed branches with `git svn rebase`, not `git pull`, and runs `git svn fetch` to pick up new branches and tags.
- bernhardreiter checks out a release branch with `git checkout -b 6.8 svn/6.8`.
- To commit, bernhardreiter squashes the branch to one commit and switches to `trunk`. Then bernhardreiter runs `git svn rebase` and `git cherry-pick <SHA>`, checks the result with `git log` and `git show`, and runs `git svn dcommit`.
- bernhardreiter edits the message with `git commit --amend` before the push, because the message goes into SVN.


## Pre-commit checks

- desrosj and wildworks revert the checkout first. They save anything worth keeping with `svn diff > patch.diff`, then run `svn revert -R . && svn up`. Warning: `svn revert -R .` discards every local change in the checkout.
- desrosj, jorbin, joemcgill, and wildworks read `svn diff` after applying the patch and again right before committing.
- flixos90 compares the sizes of the two diffs. A large gap means something unexpected is in the change.

	```bash
	git diff trunk... | wc -l
	svn diff | wc -l
	```

- dmsnell and davidbaumwald run `svn add` on new files, because SVN does not queue them automatically.
- jorbin runs the automated tests, then tests by hand. davidbaumwald finds that running PHP tests locally before pushing to Git is often faster than waiting for CI.
- drewapicture uses a short alias to get a file to review in the editor.

	```bash
	alias changes='svn diff > changes.diff; open changes.diff'
	```

- desrosj and swissspidy use an SVN GUI such as Cornerstone for backports and moved or deleted files. The GUI makes mergeinfo changes and file operations easy to check.


## Writing the message and props

- dmsnell drafts the message in a `commit.msg` file inside the SVN checkout, then runs `svn commit --file commit.msg`.
- dmsnell reviews the draft with a pager before committing, for example `bat commit.msg`.
- dmsnell puts working URLs for the Trac ticket and the PR in the message, so readers can follow the change from either system.
- jorbin, desrosj, joemcgill, and swissspidy look at a recent commit or the handbook page before writing. The order of the props and ticket lines is easy to forget.
- jorbin sets `SVN_EDITOR` in dotfiles. In vim, `autocmd FileType svn setlocal spell` turns on spellcheck for commit messages.
- desrosj uses a GUI client that keeps a message draft. The message can then be written while tests run, or while several branches are staged.


## After the commit

- davidbaumwald watches the GitHub Actions run for the new commit until it finishes.
- dmsnell closes the PR with a comment that links the Trac changeset and the commit on the Git mirror. Both links let readers follow the change from Trac, the command line, or GitHub.
- With git-svn, bernhardreiter confirms that the Trac ticket and the PR were closed automatically.
- wildworks confirms that the changeset shows up in Trac.
- When a commit missed a contributor, davidbaumwald adds props afterward in the Core admin on Make.
- After finding a mistake, Clorith makes a follow-up commit. Clorith treats mistakes as a normal part of being a committer.


## Useful aliases and scripts

- `sup` is swissspidy's alias for `svn up --ignore-externals`.
- `gh-patch <PR number>` is joemcgill's function that applies a PR to SVN.
- `changes` is drewapicture's alias that writes `svn diff` to a file and opens it.
- drewapicture uses `svn stat -q` to list only changed files without the unversioned noise.
- dmsnell uses `git range-diff` to compare two versions of the same series. It helps when a contributor force-pushes an updated PR.
