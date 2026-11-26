# Release Cycle and Backports

TL;DR: Check the release phase before committing, and get a second committer's sign-off before any branch commit.

Sources:

- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/ (2026-10-26)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/version-numbering/ (2022-08-15)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/releasing-major-versions/ (2026-09-17)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/releasing-minor-versions/ (2026-10-01)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/releasing-beta-versions/ (2025-11-18)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/features-as-plugins/ (2018-02-07)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/block-editor-release-process-for-major-releases/ (2026-09-03)
- https://make.wordpress.org/core/handbook/about/how-the-release-cycle-works/update-bundled-themes/ (2026-08-19)
- https://make.wordpress.org/core/handbook/best-practices/backporting-commits/ (2026-10-01)
- https://make.wordpress.org/core/handbook/best-practices/when-you-become-a-committer/ (2026-06-17)
- https://make.wordpress.org/core/handbook/best-practices/attending-contributor-day-as-a-core-committer/ (2026-06-04)
- https://make.wordpress.org/core/handbook/references/wordpress-branches-and-node-js-npm-versions/ (2026-09-09)
- https://make.wordpress.org/core/handbook/tutorials/upgrading-node-js-npm-in-wordpress/ (2026-09-09)
- https://make.wordpress.org/core/handbook/best-practices/commit-messages/ (2026-08-17)
- https://make.wordpress.org/core/handbook/contribute/trac/keywords/ (2025-10-14)


## What each phase allows

A major release cycle lasts about four months. Find the current phase on the release's make/core page or the cycle's schedule post before you recommend a commit. Then apply the rules for that phase.

- **Alpha.** `trunk` is open for features, enhancements, and bug fixes.
- **Merge window.** Feature teams propose their plugins at the cycle's kickoff, and the plugins must be ready at the start of the merge window. The window lasts about two weeks.
- **Beta 1 onward.** No new enhancements or feature requests land for the rest of the release. Committers consider only tickets about functionality added in this release, test changes, and documentation. For block editor code, only fixes for bugs that regressed during alpha qualify. A blessed exception has the ticket type `task (blessed)`, and its work must be done before RC1.
- **Release Candidate.** A hard string freeze starts. Do not change any translatable string, including About page text. Fix only regressions introduced during the current cycle. Every change to `src/` needs two committers to sign off. Committers may commit to `tests/` at any time.
- **After the release branch exists.** A committer usually creates the branch at RC1. `trunk` then opens for the next major version. Fixes for the pending release land on `trunk` first, and a committer then backports them to the branch.
- **Minor releases.** These take only security fixes, critical bugs, and regressions. The version-numbering page also defines a minor release as one that adds no new deployed files. The release lead decides what goes in, with input from component maintainers and committers.

Pause all commits when someone posts `@committers` in `#core` asking committers to hold. This happens during Beta, RC, and release parties, and usually starts with a code freeze about an hour before. Do not commit again until someone posts in `#core` that committers may resume.

### Milestones and punting

Before each Beta, the milestone must hold no `enhancement` or `feature request` tickets, except `task (blessed)` ones. Before each RC, the milestone must be empty unless the release squad agreed to keep a ticket.

Punting a ticket means moving it out of the release milestone to a later one. Do not punt a ticket from release to release. If a ticket has no progress, move it to `Future Release`. Punt instead of rushing a fix that is not ready. Only committers may add the `early` keyword. It marks a ticket as a priority to handle early in the next cycle.

### Minor release fixes

Maintenance fixes land on `trunk` first, then on the branch. The [minor tickets query](https://core.trac.wordpress.org/tickets/minor) lists tickets that target the next minor release. Aim to land every patch at least 48 hours before the release. A string change in a minor release needs the Polyglots team told ahead of time.

Diff `src/` between the last release tag and the branch to confirm no file was added. New files often break automatic updates.

### Deleted files

A commit that deletes a file from the distributed build also adds that file to `$_old_files` in `src/wp-admin/includes/update-core.php`. The release squad checks the list again before the release. Deleted files from the Requests library go in `$_old_requests_files` instead. Files removed from bundled themes do not go in `$_old_files`. If a file is added back, comment out its `$_old_files` line with the version that restored it. Do not delete the line.


## Version numbers

A major version is the first two numbers, like `6.9` or `7.0`. A minor version adds a third number, like `6.9.1`. WordPress has no separate patch level, and `7.0` is not more special than `6.9`.

Use these formats when a version bump is part of the work:

- `src/wp-includes/version.php` always ends in `-src` on develop.svn. Examples are `6.9-beta1-src`, `6.9-RC1-src`, `6.9-src`, and `6.9.1-src`.
- After a release, the next version must include `-alpha-` and the changeset number, like `6.9.2-alpha-61234-src`. A bare `6.9.2` breaks `wp-env` setups that reference a branch.
- `package.json` and `composer.json` hold the plain version, like `6.9.1`, with no beta, RC, or `-src` suffix.
- Never edit `package-lock.json` by hand. Change `package.json`, then run `npm install`.
- A Beta version bump uses a commit message like `WordPress 6.9 Beta 1`. The final release bump uses `WordPress 6.9.`


## Double sign-off

Every commit to a branch needs a second committer to agree first. The same rule covers every `src/` commit to `trunk` during RC. Build and test-suite changes are exempt. The exemption does not remove the need to record mergeinfo.

The Trac flow for a backport follows the keywords page. Ian approves every Trac change before it is posted, so draft each comment and propose each keyword change.

- A committer commits the change to `trunk`.
- The ticket is reopened with a comment like "Reopening to request backporting [61234] to the 6.9 branch."
- The first reviewer sets `commit dev-feedback`.
- The second reviewer comments their approval and sets `commit dev-reviewed`.
- A committer backports the change. A different committer from the one who made the `trunk` commit is best, because it adds a review.

The backporting page's advice to remove `commit` when reopening conflicts with the keywords page. Follow the keywords page.

When a permanent committer wrote the patch, it needs only one more committer's review. Ask a veteran committer who knows that area of the code, so the review is meaningful. `fixed-major` marks a ticket that is fixed on `trunk` and still needs a merge to the release branch.

If a `trunk` change depends on earlier commits that the branch lacks, say so on the ticket. The committer doing the backport must merge the older changesets too.


## Backporting with SVN

These steps are reference for what Ian runs by hand. An agent may run only these read-only commands: `svn status`, `svn diff`, `svn log`, `svn blame`, `svn info`, `svn cat`, `svn list`, `svn proplist`, `svn propget`, `git svn log`, and `git svn blame`. Every other SVN and git-svn command is Ian's to run by hand.

Use a clean working copy for each backport. A fresh checkout of the target branch is the safest choice.

```bash
svn checkout https://develop.svn.wordpress.org/branches/6.9 wordpress-develop-6.9
cd wordpress-develop-6.9
svn up
```

Build commands create ignored and unversioned files. A path can be ignored on `trunk` but versioned on an older branch. In that case, `svn switch` stops with a tree conflict and leaves the working copy partly switched. Before you switch an existing working copy, run both of these and preserve any files you need, like `.env`:

```bash
svn status
svn status --no-ignore
```

Run the merge from the branch root, not from a subdirectory, because the SVN client sets `svn:mergeinfo` on the branch root.

```bash
svn switch '^/branches/6.9'
svn merge -c 61234 '^/trunk'
svn diff
svn ci
svn switch '^/trunk'
```

Follow these rules for every backport:

- Never commit to more than one branch in one commit. Doing so breaks the Git mirrors.
- Check that `svn diff` shows `svn:mergeinfo` under `Property changes on .` and that it includes the merged changeset.
- Test the merged change on a test site before committing.
- Group changesets only when they belong to the same fix, like `svn merge -c 61234,61240 '^/trunk'`. Backport unrelated fixes in separate commits.
- Run `svn up` between consecutive merges.
- If you committed without mergeinfo, add it afterward with `svn merge --record-only -c 61234 '^/trunk'`.
- Switch back to `trunk` when you finish.

The "eligible" link at the bottom of the branch's Trac browser page lists changesets not yet merged. A merged changeset should not appear there.

### Recover from an interrupted switch

SVN may report `local ... unversioned, incoming ... add upon switch`. Postpone the conflict and stop. Record the state with `svn info --show-item relative-url` and `svn status --no-ignore`. Copy needed unversioned files outside the working copy, and save versioned changes with `svn diff`. Move or remove only the paths SVN names as obstructions. Run `svn cleanup` if SVN asks, then retry the switch and confirm the branch.

`svn revert` permanently discards versioned changes and does not remove an unversioned obstruction. If nothing in the working copy is worth keeping, a fresh checkout is simpler.

### Backport commit message

Copy the `trunk` commit message, then add a `Reviewed by` line and a `Merges` line. A blank line goes before the pair, with no blank line between them. List several reviewers with commas. Do not use the words `backport`, `backports`, or `backporting` anywhere in the message. If another committer made the `trunk` commit, add their username to the props.

```text
Editor: Prevent a fatal error when a block has no attributes.

Reviewed by a-fellow-committer.
Merges r61234 to the 6.9 branch.

Props person, another.
Fixes #64000.
```


## Branching at RC1

These steps are reference for what Ian runs by hand. An agent may run only these read-only commands: `svn status`, `svn diff`, `svn log`, `svn blame`, `svn info`, `svn cat`, `svn list`, `svn proplist`, `svn propget`, `git svn log`, and `git svn blame`. Every other SVN and git-svn command is Ian's to run by hand.

A committer creates the branch with `svn cp`. First confirm that https://build.trac.wordpress.org/ has the latest `trunk` commit. If the latest commits only touched build files, make a version bump commit first.

```bash
svn cp https://develop.svn.wordpress.org/trunk https://develop.svn.wordpress.org/branches/7.1/ -m "Branch 7.1."
```

On `trunk`, make these changes:

- Bump the version in `src/wp-includes/version.php`, `composer.json`, and `package.json`, then run `npm install`.
- Update the version matrices in `.github/workflows/test-old-branches.yml`, `.github/workflows/upgrade-testing.yml`, and `.github/workflows/upgrade-develop-testing.yml`. WP-CLI cannot install an unreleased version, so use an RC version like `7.1-RC1` until the final release.
- Add keys for the new alpha version to `.version-support-mysql.json` and `.version-support-php.json`. Copy the previous version's values, and make policy changes in a separate commit.

On the new branch, make these changes:

- Run `npm run grunt post-branching`. Delete each removed workflow file with `svn rm`. A `!` in `svn status` means SVN will not delete that file on commit.
- In `.env.example`, change `LOCAL_PHP` and `LOCAL_DB_VERSION` from `latest` to the highest PHP and MySQL versions that the release supports. Make the same change to the defaults in `docker-compose.yml`.

Then create new Trac tickets for the recurring per-release tasks. Find them with a [query for summaries ending in the version number](https://core.trac.wordpress.org/query?summary=%24for+7.0&order=priority).


## Syncing Gutenberg packages to Core

Experimental Gutenberg features not meant for Core must sit behind `IS_GUTENBERG_PLUGIN` or a feature filter before a package sync. Stabilize `__experimental` APIs before Beta 1, because renames are not possible during Beta. Keep the old function and deprecate it.

The 7.0 branch and later no longer sync `@wordpress/*` npm packages. [61438] replaced that process, and [62062] removed the sync scripts. On those branches, the `gutenberg.sha` field in `package.json` pins a Gutenberg build, and `npm run gutenberg:download` fetches it. The handbook still describes the older npm sync, which applies only to the 6.9 branch and earlier. The rest of this section covers that older process.

After the `@wordpress/*` packages are published with the release's dist tag, sync them in `wordpress-develop`:

```bash
npm run sync-gutenberg-packages -- --dist-tag=wp-6.9
npm run postsync-gutenberg-packages
```

Then check the result:

- Confirm the PHP and `block.json` files changed for each block that changed, and that new blocks got their files.
- Add any new front-end script for a dynamic block to `tools/webpack/blocks.js` by hand.
- Expect `script-loader-packages.min.php` to change only when the packages have JavaScript changes. A CSS-only update leaves the hashes the same.
- Confirm in a local site that the issues the sync should fix are fixed.

PHP changes in Gutenberg's `lib` and `phpunit` folders need a manual backport PR to Core. The PHP in the `block-library` package does not, because Core generates it from the npm package.

Draft a Trac ticket and a `wordpress-develop` PR for Ian to approve, with the full Trac ticket URL in the PR description, like `Trac ticket: https://core.trac.wordpress.org/ticket/NNNNN`. List the Gutenberg PRs included, using `git --no-pager log --pretty='format:%s' <last commit hash>..HEAD`. Ask for a review during Beta. During RC, two committers must sign off. If the release branch exists, a different committer backports the `trunk` commit.


## Bundled themes

Any code change to a bundled theme needs a version bump and a changelog entry. Without a new version, the theme cannot be uploaded to the theme directory.

- Bump the version by 0.1 in each changed theme's `style.css`.
- Bump `version` in the theme's `package.json` and `composer.json` if they exist, then run `npm install`.
- Update "Tested up to" in the readme.
- Run the theme's build script if it has one, because some themes copy the version into generated files.
- For Twenty Ten and Twenty Eleven, a committer must update the POT file first, from `tools/i18n`.

Build theme ZIPs with the "Test Default Themes & Create ZIPs" GitHub Actions workflow. Run it from `trunk`, and set the source branch to the numbered branch that holds the theme code. Any Core committer can upload the ZIPs through the theme uploader. The committer posts in `#core` when they start and finish, and coordinates with the release squad on release days.


## Feature plugins

Before a feature plugin merges, make the plugin do nothing once Core has the code. Guard its code with `class_exists()` or `function_exists()` so it does not cause a fatal error. Also check that shared code does not clash with other plugins after the merge. The feature team stays responsible for the feature after it merges.


## Node.js and npm versions

Do not assume a Node.js version for any branch. Read `.nvmrc` and the `engines` field in `package.json` on the branch you are working on. The handbook's [branch reference page](https://make.wordpress.org/core/handbook/references/wordpress-branches-and-node-js-npm-versions/) lists past and current versions. `.npmrc` sets `engines-strict=true`, so npm refuses to run with versions outside the `engines` range.

When a change upgrades Node.js or npm, follow these rules:

- Never upgrade during Beta or RC. Avoid upgrading late in a cycle.
- Target only a version with Active LTS status. Before Node.js 27, that means an even-numbered version. Upgrade only for a compelling reason, not just because a newer version exists.
- Confirm the WordPress.org build server has the version before committing. Ask in `#meta`. If the build server lacks the major version, every build fails.
- At first, put the minor version from `engines.node` in `.nvmrc`. After about four to six weeks, change it to the major version only.
- Give `engines.node` and `engines.npm` a lower bound and usually no upper bound. `engines.npm` matches the npm bundled with that Node.js version.
- Update both `wordpress-develop` and `gutenberg`. Commit to `wordpress-develop` first, then merge the `gutenberg` PR after the build passes.
- Compare the `npm run build` output with the latest commit in the WordPress/WordPress mirror.
- Before backporting to an older branch, check whether built files or dependencies would change. If they would, keep the branch on its current version unless the upgrade is necessary.


## Committer habits

These habits apply to every commit, outside any release phase.

- Ask a relevant committer to review your first few patches and commit messages before you commit them.
- Ask for a review whenever you doubt a patch, especially outside your usual area.
- Add `svnusername@git.wordpress.org` to your GitHub email settings, so the GitHub mirror credits your commits.
- Ask committing questions, like SVN syntax or backports, in `#core-committers`. Discuss patch readiness and proposals in `#core`.
- At a Contributor Day, commit someone else's code, ideally from an attendee working on a patch there.
