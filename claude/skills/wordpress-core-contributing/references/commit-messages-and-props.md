# Commit Messages and Props

TL;DR: Every Core commit message follows one fixed layout of summary, description, links, follow-ups, merge lines, `Props`, and ticket references, and the props and ticket lines feed tools that parse them exactly.

Sources:

- https://make.wordpress.org/core/handbook/best-practices/commit-messages/ (modified 2026-08-17)
- https://make.wordpress.org/core/handbook/best-practices/contributor-attribution-props/ (modified 2025-12-22)
- https://make.wordpress.org/core/handbook/tutorials/linking-your-github-and-w-org-profiles/ (modified 2024-02-01)


## Full format

Use this layout and this order. Every section after the summary is optional, except that a commit for a ticket needs a ticket line.

```text
Component: Brief summary.

Longer description with more details, such as a `new_hook` being introduced with the context of a `$post` and a `$screen`.

More paragraphs can be added as needed.

Example usage:

{{{
// Multi-line code snippet.
add_filter( 'some_new_filter', 'some_filter_callback' );
}}}

Developed in: https://github.com/WordPress/wordpress-develop/pull/6395
Discussed in: https://wordpress.slack.com/archives/C18723MQ8/p1782986746738579

Follow-up to r27195, r41062.

Reviewed by a-fellow-committer, maybe-multiple.
Merges r26851 to the x.x branch.

Props person, another.
Fixes #30000. See #20202, #105.
```

Code blocks inside the description use Trac wiki syntax, `{{{` and `}}}`, not Markdown fences.

### Blank lines

These rules decide where a blank line goes. Trac and the props scripts depend on them.

- Put a blank line after the summary.
- Separate description paragraphs with blank lines.
- Put a blank line before `Follow-up to`.
- Put a blank line before the `Reviewed by` line. Put no blank line between `Reviewed by` and `Merges`.
- Put a blank line before `Props`.
- Put the ticket line directly under `Props`, with no blank line. With no `Props` line, put a blank line before the ticket line.

### Rules for every line

- Start each line with a capital letter and end it with a period.
- Wrap code, such as function and hook names, in backticks. Trac and Slack render them.
- Never hard wrap. Only the summary has a length limit.
- Write tickets as `#20202` and changesets as `r30000`. Both auto-link in Trac, Slack, GitHub, and make/core.
- Use `#` followed by digits only for a Trac ticket.
- Never commit to more than one branch in a single commit. That breaks the Git mirrors.


## Brief summary

The summary is the email subject, the Trac changelog entry, and the `git log --oneline` line.

- Keep it on one line.
- Aim for 50 characters. Stop at 70. The component prefix counts toward the limit.
- Prefix it with the component or focus, like `Taxonomy:` or `REST API:`.
- Use the imperative mood. Write "Relax term ID comparisons", not "Relaxes term ID comparisons".
- If the change does not fit in a short sentence, the commit is probably not atomic. Split it.


## Description

The description explains the _what_ and the _why_. The diff shows the _how_. Readers include developers on the commit list, people who write dev notes and Core Weekly, and future contributors reading history.

- Cover new hooks, gotchas for developers, alternatives you considered, and backstory that explains a decision.
- Use several paragraphs or a list when that reads better. The message may be longer than the diff.


## Optional link lines

`Developed in:` and `Discussed in:` take full URLs. Use `Developed in:` for the GitHub pull request where the change was built.


## Follow-up to

Use `Follow-up to` when the commit builds directly on earlier changesets. Examples are tests for a changeset or a quick fix after it.

- Put a blank line before it.
- Prefix each changeset with `r`, and separate them with a comma and a space.
- For a backport, use the `Reviewed by` and `Merges` lines instead.


## Reviewed by and Merges

Use these two lines when you merge a trunk commit to a release branch.

- Name every committer who reviewed it in `Reviewed by`, separated by commas.
- Name the target branch in `Merges`, like `Merges r26851 to the 6.8 branch.`
- The ticket records the review with the `dev-reviewed` keyword.
- Add the original committer to `Props` if they are not already in it.
- During the RC stage, a second committer must review every commit before it lands.

These commands are reference for what Ian runs by hand. An agent may run only these read-only commands: `svn status`, `svn diff`, `svn log`, `svn blame`, `svn info`, `svn cat`, `svn list`, `svn proplist`, `svn propget`, `git svn log`, and `git svn blame`. Every other SVN and git-svn command is Ian's to run by hand.

A committer cherry-picks a trunk commit to a branch with SVN like this. SVN then asks for an edited message at commit time.

```bash
svn switch ^/branches/6.8
svn merge -c 12345 ^/trunk
```


## Words to avoid

The props scripts and the changelog readers parse these words. Use them only where the format calls for them.

- `props`: Use it only at the start of the props line. Write "properties" in full, or pick another word.
- `backport`, `backports`, `backporting`: Never use them. The `Merges` line already says it.


## Props

Props credit everyone who contributed to the final commit. A WordPress.org script reads them from commit logs to build release credits and profile activity. Give props liberally.

### Who gets props

- Anyone who wrote or refreshed a patch, or suggested code.
- Anyone who contributed design, writing, or user testing, or spent significant time and effort.
- The person who reported the bug.
- Contributors on tickets closed as duplicates. Check those tickets too.
- Leave out people whose only comment was "Why is this still broken?" or similar. Keep people who added details, like "I see this on my site after updating to x.y". Those details help confirm the report.
- Review any list a tool generated by hand. Ask in `#core-committers` on Slack when unsure.

### Props line for SVN commits

```text
Props desrosj, jorbin, jeffpaul.
```

- Put a blank line before it.
- Write `Props` with no colon after it.
- Use WordPress.org usernames only. Never start a username with `@`.
- Separate usernames with a comma and a space. The line must match `/^Props (\s*([^,]+),?)+$/`.
- Copy and paste usernames to avoid typos.
- If a display name has a space, use the slug from the profile URL. "Frank Klein" becomes `frank-klein`.
- Put nothing else on the line. Write `Props jorbin.`, not `Props jorbin for testing.` Extra words like "implementation" match real usernames and create false credits.
- End the line with a period.

### Self-props

These rules apply when you commit with SVN.

- Prop yourself when the commit came from a large effort by many people. Examples are a major feature, a new API, or a hard bug.
- Omit yourself when you only adjusted style, rearranged logic, or handled a simple edge case. Your name on the commit already says you reviewed and tested it.
- Omit yourself when you commit your own code. Props are assumed.
- When you finished someone's idea yourself, you may write that in the description, like "Props X for initial patch". Keep that phrase out of the `Props` line.

### Merge commits in WordPress GitHub repositories

Some WordPress repositories merge on GitHub instead of SVN. Examples are Gutenberg and feature plugins. In those repositories, the Props Bot GitHub Action posts a contributor list on each pull request. Paste that list at the bottom of the merge commit message, then review it.

```text
Editor: Add a duotone filter to cover blocks.

Longer description.

Unlinked contributors: nacin, matt.

Signed-off-by: Some Person <someone@example.com>
Co-authored-by: desrosj <desrosj@git.wordpress.org>
Co-authored-by: iandunn <iandunn@git.wordpress.org>
Co-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>
```

- Put a blank line before the trailers.
- Put the `Unlinked contributors:` line before the `Co-authored-by` trailers. List GitHub usernames separated by a comma and a space, and end with a period.
- Leave any `Signed-off-by` trailers above the `Co-authored-by` trailers.
- Make the `Co-authored-by` trailers the last lines of the message.
- Use this form when you add someone by hand: `Co-authored-by: githubusername <dotorgusername@git.wordpress.org>`.
- Never use a personal email or a GitHub `noreply` email for a person. Only bot accounts like `dependabot` and `github-actions` keep their GitHub emails.
- GitHub may pre-fill `Co-authored-by` trailers in its own format. Confirm each person is in the Props Bot list, then convert them to the WordPress.org form. Deleting the GitHub-format copies is optional.
- Never start a username with `@`.
- Always include yourself, even when you author the merge commit. The WordPress.org-format trailer is what credits your profile.

### Find a contributor's WordPress.org username

Open `https://profiles.wordpress.org/github:GHUSERNAME`. It redirects to the WordPress.org profile when the accounts are linked. When it does not, add the GitHub username to `Unlinked contributors:`.

Check several GitHub accounts at once with the lookup API. The result maps each GitHub username to a slug and profile URL, or to `false` when no link exists. The request is a POST, so ask Ian before running it.

```bash
curl -s https://profiles.wordpress.org/wp-json/wporg-github/v1/lookup/ --data 'github_user[]=desrosj&github_user[]=nacin'
```

Point unlinked contributors to the handbook page on linking accounts. They link from their WordPress.org Edit Profile screen. Then they add `dotorgusername@git.wordpress.org` as an email on GitHub at https://github.com/settings/emails.


## Ticket references

Trac adds the commit message as a comment to every ticket the message names with `Fixes` or `See`. `Fixes #12345` also closes the ticket and makes you the owner if it has none.

- Put the ticket line directly under `Props`.
- Separate tickets with a comma and a space.
- Start with `Fixes` when you list both kinds. End each set with a period: `Fixes #19867, #9864. See #31696.`
- Put a long set on its own line.
- If a commit leaves out the ticket number, draft a ticket comment like `Fixed in r30000.` for Ian to approve. The comment may also quote the commit message.

### Forgotten props

If a commit leaves someone out, check whether they already have props in the current release. If they do not, the release coordinator adds them on release day. The Core props tool at https://make.wordpress.org/core/wp-admin/admin.php?page=props-edit-core also adds them. Draft a message for the release coordinator and a note for the contributor, on the ticket or in Slack, that says they will still get credit. Ian approves each message and each props tool change before it happens.


## Examples

The first message breaks most of the rules. It has no component, mixes props into the summary, and uses lowercase keywords.

```text
Don't use strict comparisons for term IDs. props booneiscool. fixes #3398.
```

The second message is better, but the summary is vague, and the keywords are still lowercase.

```text
Fixing `wp_dropdown_categories()` and other places that use term IDs.

props boonerocks. fixes #20000.
```

The third message follows the format.

```text
Taxonomy: Relax term ID comparisons.

Term IDs are sometimes provided as strings. This is particularly evident in `wp_dropdown_categories()`, where the `selected` argument was not being respected. Plugin authors should also be wary of using strict comparisons for term IDs.

Props booneistheman.
Fixes #13237.
```

The good example works for these reasons:

- `Taxonomy:` names the component, and the summary is short and imperative.
- The description says what broke and warns plugin authors.
- A blank line comes before `Props`, and `Fixes` sits directly under it.


## Commits on fork branches for a pull request

Ian sends most changes as a pull request from his fork to `WordPress/wordpress-develop`. A committer later lands the change with SVN.

- Write each branch commit as a complete Core commit message, including the `Props` and `Fixes #`/`See #` lines. Then the final SVN message can be copied from these commits. Core's format overrides the global rule against ticket numbers in commits.
- Include `iandunn` in `Props` when another committer will land the change. Omit him only when he commits it himself and the self-props rules above say to.
- Add the `Developed in:` line with the pull request URL, and any new reviewers to `Props`, in the next commit on the branch or in the final SVN message. Don't amend and force-push only to add them.
- Put the full Trac ticket URL in the PR body, like `Trac ticket: https://core.trac.wordpress.org/ticket/12345`. Use the full URL, not a bare `#12345`.
- Never describe a security vulnerability in a public ticket, PR, or commit message.


## Before an SVN commit

Run these checks in the `wordpress-develop` checkout. If you doubt that a patch is acceptable, ask other committers for a second opinion first.

Ian runs the SVN commit itself by hand. An agent may run only these read-only commands: `svn status`, `svn diff`, `svn log`, `svn blame`, `svn info`, `svn cat`, `svn list`, `svn proplist`, `svn propget`, `git svn log`, and `git svn blame`. Every other SVN and git-svn command is Ian's to run by hand.

When the tree holds contributor code, these commands fall under "Test a patch or pull request" in `patches-and-pull-requests.md`.

### Coding standards

Run the PHP linter on the whole codebase:

```bash
composer run lint:errors
```

Check every line of the changed files. First list them. With Git, run `git fetch <upstream remote>` and compare against `<upstream remote>/trunk`. The local `trunk` tracks Ian's fork. `<upstream remote>` is the remote for `WordPress/wordpress-develop`, as `patches-and-pull-requests.md` describes. The three-dot diff lists only committed changes. `git status --porcelain --untracked-files=all` also lists a patch that is applied but not committed, including the new files it adds. With SVN, `svn status -q` lists only changed files and prints a status letter before each path.

```bash
git fetch <upstream remote>
git diff <upstream remote>/trunk... --name-only --diff-filter=d
git status --porcelain --untracked-files=all
svn status -q --ignore-externals
```

Then pass the modified and added files to `vendor/bin/phpcs` as arguments. Leave out deleted files, which `svn status` and `git status` mark with `D`.

```bash
vendor/bin/phpcs src/wp-includes/formatting.php tests/phpunit/tests/formatting/emoji.php
```

Run JSHint. `npm run grunt precommit` also runs it.

```bash
npm run grunt jshint
```

Run the type checks. Trunk CI runs PHPStan on PHP and a TypeScript check on JavaScript.

```bash
composer phpstan
npm run typecheck:js
```

Run PHPStan with `composer phpstan`, not the Docker-based `npm run typecheck:php`. When a change fixes an error that a PHPStan baseline records, the baseline must change in the same commit. Run `composer phpstan:fix` to update it. `composer phpstan:baselines` regenerates the baselines. Use it only as a last resort for an error that can't be fixed yet. The `wp-phpstan` skill covers PHPStan in more depth.

Check HTML, CSS, and accessibility by hand. No tool covers them. The current rules live in `phpcs.xml.dist`, `.jshintrc`, and `package.json`.

### Dependencies, build, and tests

Update Composer dependencies. This matters most for `composer/ca-bundle`, which builds the certificate bundle.

```bash
composer update
```

Build and run the PHP and JavaScript test suites, plus the CSS and image tasks:

```bash
npm run grunt build
npm run grunt precommit
```

Some changes also need PHPUnit runs with extra flags, like a specific `--group`.

### Review the diff and file list

- Read the full diff one last time with `svn diff`. With Git, `git diff --staged` works too.
- Check the file list with `svn status`. Make sure new files are added.
- Read each new file. Applying a patch that adds a file can duplicate its contents.
- Make sure no new file has the same name as an entry in `$_old_files` in `src/wp-admin/includes/update-core.php`. Otherwise the updater deletes it. If one does, comment out that entry and note when the file came back. Never delete the entry.
- When you delete a file that ships in the WordPress build, add it to `$_old_files`.

This command lists changed files without untracked files or externals:

```bash
svn status -q --ignore-externals
```


## After an SVN commit

- Watch the matching run in GitHub Actions at https://github.com/WordPress/wordpress-develop/actions. Tests may fail in other environments.
- If the message missed a ticket, draft a ticket comment with the changeset number for Ian to approve.
- If the message missed a contributor, follow the steps in "Forgotten props".
