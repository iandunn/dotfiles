# Trac and Communication

TL;DR: Keep the Trac ticket as the official record by setting its fields and workflow keywords correctly, commenting there after every change, and using Slack and make/core only for the discussion that Trac is not for.

Ian approves every Trac change before it is posted. That covers new tickets, comments, keyword and field changes, attachments, and reopening or closing a ticket. Draft each change and propose it to him. The rules below describe what a good change looks like.

Sources:

- https://make.wordpress.org/core/handbook/contribute/trac/ (modified 2025-08-26)
- https://make.wordpress.org/core/handbook/contribute/trac/keywords/ (modified 2025-10-14)
- https://make.wordpress.org/core/handbook/tutorials/trac/ (modified 2024-07-03)
- https://make.wordpress.org/core/handbook/tutorials/trac/new-user-quick-start/ (modified 2020-01-15)
- https://make.wordpress.org/core/handbook/tutorials/trac/opening-a-ticket/ (modified 2015-07-09)
- https://make.wordpress.org/core/handbook/testing/reporting-bugs/ (modified 2025-12-03)
- https://make.wordpress.org/core/handbook/testing/bug-gardening/ (modified 2021-10-05)
- https://make.wordpress.org/core/handbook/tutorials/leading-bug-scrubs/ (modified 2025-08-21)
- https://make.wordpress.org/core/handbook/best-practices/post-comment-guidelines/ (modified 2026-06-22)
- https://make.wordpress.org/core/handbook/about/communication/ (modified 2024-07-08)
- https://make.wordpress.org/core/handbook/about/organization/ (modified 2026-09-07)
- https://make.wordpress.org/core/handbook/tutorials/faq-for-new-contributors/ (modified 2025-07-23)
- https://make.wordpress.org/core/handbook/tutorials/navigating-the-community/ (modified 2020-12-09)
- https://make.wordpress.org/core/handbook/contribute/git/github-pull-requests-for-code-review/ (modified 2024-08-06)
- https://make.wordpress.org/core/handbook/best-practices/backporting-commits/ (modified 2026-10-01)


## Workflow keywords

Keywords record where a ticket is in the workflow, and Trac reports are built from them. Use only the defined keywords below. They are not free-form tags. Separate several keywords with spaces in the `Keywords` field.

The handbook restricts only a few keywords to committers. The "Who sets it" column says "Anyone" wherever the handbook states no restriction. Do not invent stricter rules than these.

### Status keywords

These keywords describe the state of the ticket or its patch.

| Keyword | Meaning | Who sets it, and rules |
| --- | --- | --- |
| `changes-requested` | Someone gave feedback, and the attached patch needs an update. | Anyone. |
| `close` | The ticket is a candidate to close as `wontfix`, `worksforme`, `invalid`, or `duplicate`. | Anyone. Often paired with `reporter-feedback` or `2nd-opinion`. If the case is clear, close the ticket instead of adding `close`. There is no rush to close. |
| `early` | The ticket is a priority and should land early in the next release cycle. | Committers only. |
| `good-first-bug` | The ticket is a good starting point for a new contributor. | Anyone. |
| `has-patch` | A proposed solution is attached or linked, and it is ready for review. | Anyone. Add it when a patch or PR exists and the keyword is missing. |
| `has-screenshots` | At least one screenshot is on the ticket. | Anyone. Never remove it from a closed ticket. It feeds visual changelogs and the "Today in the Nightly" posts. |
| `has-unit-tests` | The ticket is reviewed, worth solving, and the latest patch includes unit tests. | Anyone. It also signals that the change is high risk. |
| `needs-codex` | Codex documentation needs an update. | Anyone. Remove it once the Codex is updated. |
| `needs-docs` | Inline documentation is needed before commit. | Anyone. |
| `needs-patch` | The ticket is reviewed and worth solving, and it needs a patch. It also means the current patch does not work and must be redone. | Anyone. Replace `has-patch` with `needs-patch` when the patch fails review. |
| `needs-refresh` | The patch no longer applies cleanly to trunk. | Anyone. |
| `needs-screenshots` | The patch or commit changes the UI and needs screenshots. | Anyone. Remove it only once screenshots exist for at least a desktop and a phone. New patches need new screenshots. Add `has-screenshots` as soon as one screenshot exists. |
| `needs-unit-tests` | The ticket is reviewed and worth solving, and it needs unit tests before commit because the risk is high. | Anyone. |
| `phpNN` | Names the PHP version that first caused a compatibility issue, like `php80` for PHP 8.0. | Anyone. Pair it with the `php-compatibility` focus. |

### Action keywords

These keywords ask for a specific action or record that one happened.

| Keyword | Meaning | Who sets it, and rules |
| --- | --- | --- |
| `2nd-opinion` | Another person should give an opinion on the problem or the solution. | Anyone. |
| `commit` | A trusted member of the community reviewed and tested the patch. It is a commit candidate. | A trusted reviewer. After a release branch exists, it is the first half of double sign-off. |
| `dev-feedback` | A response is wanted from a Core developer or another trusted contributor. | Anyone may ask for feedback. During double sign-off, the first reviewer sets `commit dev-feedback`. |
| `dev-reviewed` | A second permanent committer approved the change for a release branch. | The second permanent committer, who sets `commit dev-reviewed`. |
| `fixed-major` | The fix is in trunk and still needs a merge to the upcoming release branch. | Set after a release branch exists. A permanent committer does the merge. |
| `fixed-minor` | The fix is on a minor release branch and still needs a merge back to trunk. | Same rules as `fixed-major`. |
| `gutenberg-merge` | The code is already in Gutenberg and needs a commit to Core SVN. | Anyone. |
| `needs-copy-review` | A copywriter should review the wording changes. | Anyone. |
| `has-copy-review` | A copywriter reviewed the wording changes. | Anyone. |
| `needs-design` | A designer should prototype the change before anyone writes code. | Anyone. |
| `needs-design-feedback` | A designer should review the proposed change. | Anyone. The Design team works from a report on this keyword. |
| `needs-dev-note` | The change warrants a dev note on make/core. | Anyone. Always required for significant new functionality, a large refactor, or a breaking change. |
| `has-dev-note` | The dev note for the change is published on make/core. | Anyone. |
| `needs-privacy-review` | The Core privacy team should review the privacy implications. | Anyone. |
| `has-privacy-review` | The Core privacy team reviewed the privacy implications. | Anyone. |
| `i18n-change` | The change alters strings after string freeze, so translators need notice. | Use it only after string freeze. |
| `needs-testing` | One or more people should test the solution. | Anyone. Each test report names the patch file or PR tested, how it was tested, and the WordPress version. For an unreleased version, include the SVN revision. |
| `reporter-feedback` | The reporter needs to answer questions before anyone investigates further. | Anyone. |

### Double sign-off on release branches

After a release branch exists, every change to it needs review by two permanent committers. Build and test suite changes are exempt. A permanent committer who wrote the patch needs only one more review.

- The first reviewer sets `commit dev-feedback`.
- The second reviewer comments with approval and sets `commit dev-reviewed`.
- When the change is already in trunk, the backport request is a reopened ticket with a comment, like `Reopening #15705 to request backporting [27195] to the 6.8 branch.` Draft the comment and propose the reopen for Ian to approve.

See the backporting page for the SVN steps. It also says to remove `commit` when reopening, which differs from the keywords page. Follow the keywords page.

### Older early keyword

The 2021 bug gardening page uses a versioned form, like `3.7-early`. The current keywords page defines only `early`. Use `early`.


## Ticket fields

Set each field to describe the problem accurately. Milestone and keywords drive the reports, so they matter most.

### Summary and description

Write the summary as the problem, not the solution. The description holds the details.

- For a bug, give steps to reproduce, the actual result, and the expected result.
- For an enhancement, give the rationale for the change.
- Describe a possible solution if one is known.
- Attach a screenshot when the problem is visual.

### Type

Pick the type that matches the change. Fix the type during triage if the reporter chose the wrong one.

| Type | Use it for |
| --- | --- |
| `defect (bug)` | An error or unexpected result. Performance and code optimization are enhancements, not defects. After feature freeze, only bugs are handled, and regressions come first. |
| `enhancement` | A small improvement to an existing feature, like a new hook. A "bug" that changes behavior that already works is an enhancement. |
| `feature request` | A new feature. Unsolicited feature tickets are discouraged. Propose features first in a scope discussion, a plugin, or a make/core post. |
| `task (blessed)` | A major feature or enhancement the Core team accepted for the release. Never set it otherwise. It does not appear on the new ticket form. |

### Milestone

The milestone is the release where the ticket should be resolved. New tickets start in `Awaiting Review`. Only committers and trusted Core contributors can change it.

| Milestone | What belongs there |
| --- | --- |
| `Awaiting Review` | Every new ticket, until someone triages it. |
| Next point release, like `6.8.2` | Security fixes, critical bugs, and regressions from the previous version only. Never ordinary bugs or enhancements. |
| Next major release, like `6.9` | Tasks and features for the release, bugs in those features, and regressions in the current alpha or beta. Existing bugs qualify when a solution exists or the bug is severe. Enhancements are at committer discretion, and only before beta 1. Large enhancements are out of scope. |
| `Future Release` | Confirmed bugs and accepted enhancements that are not slated for the next release. |

Check https://core.trac.wordpress.org/roadmap for the current milestone names. Do not hard-code version numbers.

Follow these rules when moving a ticket:

- Put regressions and critical bugs in the next point release with the highest priority. A critical bug breaks a major feature for most users. Use this rarely.
- Before beta 1, a ready patch can go to the current milestone.
- After beta 1, move non-critical ready fixes to `Future Release` and add `early`.
- Punting means moving a ticket out of a release milestone. Punt to `Future Release`, never to the next major or minor release. That way a maintainer must choose to milestone it again, and tickets do not roll over from release to release.
- If a ticket has no progress, put it in `Future Release`.

### Component

The component is the area of WordPress the ticket affects. Pick the most specific one over `General` or `Administration`. Importers and other Core plugins go under `Plugins` or `Import`. Default themes, current and former, go under `Bundled Theme`. Issues with the WordPress.org site go to https://meta.trac.wordpress.org/ instead.

Read the component list and maintainers at https://make.wordpress.org/core/components/. Each component also has a page like https://core.trac.wordpress.org/component/Bootstrap/Load.

### Focuses

Focuses mark work that spans components, like a language or a specialty. Select every focus that applies. Read the current list from the ticket form. Examples include `accessibility`, `javascript`, `docs`, `performance`, `rest-api`, `multisite`, and `php-compatibility`. Each focus has a page like https://core.trac.wordpress.org/focus/javascript.

### Severity and priority

Severity is how bad the reporter thinks the problem is. Priority is how the project ranks it against other tickets.

- Severity values are `blocker`, `critical`, `major`, `normal`, `minor`, and `trivial`.
- Priority values are `highest omg bbq`, `high`, `normal`, `low`, and `lowest`.
- Only committers and trusted Core contributors change priority. The quick start guide says the same for severity.
- Leave both at `normal` unless a trusted Core contributor agreed on another value.
- Lower the priority for typo fixes, inline docs, and minor style fixes.

### Version

The version is the earliest WordPress version the bug affects. Never raise it to a later version once it is set. Trac uses it to track ticket age and regressions. If the bug still happens in a newer version, say so in a comment.

### Owner

Leave the owner blank, even when you wrote the patch. Committers and trusted contributors use it to accept a ticket, signal that they are investigating or committing it, or assign it to the right reviewer.

### Resolution

A ticket closes as `fixed` after one or more commits. Other resolutions exist for tickets that end without a commit. The values overlap somewhat, so pick the closest.

| Resolution | Use it when |
| --- | --- |
| `fixed` | A commit resolved the ticket. The committer closes it. |
| `duplicate` | Another ticket covers the same issue. Reference that ticket in the closing comment. |
| `invalid` | The ticket is not a bug, or it is a support request. |
| `worksforme` | Nobody can reproduce the bug, or an existing plugin, hook, or feature makes it moot. |
| `wontfix` | The project will not address it, like an acceptable edge case or a rejected enhancement. |
| `maybelater` | The ticket is not rejected but has no current traction. |
| `reported-upstream` | The problem is in an external library, like Gutenberg, and is reported and fixed there. |


## Opening and maintaining tickets

Trac is the official record of Core work. Search https://core.trac.wordpress.org/search before opening a ticket.

- Never disclose a vulnerability in a public ticket or PR.
- If a ticket already exists, comment on it with your details instead of opening a duplicate.
- If a similar ticket exists but your issue differs enough, open a new ticket and link the old one.
- Never reopen a ticket that was fixed in a milestone that has shipped. Open a new ticket and reference the old one and its changeset.
- Comment on a recently closed ticket if you disagree with the resolution. Do not reopen a ticket that has been closed for a long time.
- Confirm the bug is in Core and not in a plugin or theme. Reproduce it on a fresh install with no extra plugins when you can.

### Trac link syntax

Trac turns these forms into links in comments and descriptions.

| Syntax | Links to |
| --- | --- |
| `#12345` | Ticket 12345. |
| `[56789]` | Changeset 56789. |
| `[attachment:12345.2.diff]` | An attachment on the current ticket. |

### Attachments

Name attachments so they sort with the ticket.

- Name patches `12345.diff` or `12345.patch`, where `12345` is the ticket number.
- If other patches exist, add an increment, like `12345.2.diff`. Trac adds the increment itself if the name is taken. A short purpose in the name is allowed.
- Name screenshots `12345.short-description-of-problem.png`.

Uploading a patch does not notify anyone. Each upload needs a comment that says what changed and why, and links the patch with `[attachment:12345.2.diff]`. Draft that comment for Ian to approve. If an agent helped with the patch, the comment carries the AI disclosure that "Disclose AI use" in `patches-and-pull-requests.md` describes. The same rule covers the pull request body. When you change someone else's patch, the comment links to the diff between the two versions.

### Linked GitHub pull requests

A PR to `WordPress/wordpress-develop` shows on the ticket when the PR body contains the full ticket URL, like `See https://core.trac.wordpress.org/ticket/49295`. GitHub PRs are never merged, and nobody monitors them without a linked ticket.

- The PR bot copies top-level PR comments to the ticket. These copies do not email ticket subscribers.
- Inline review comments on the PR never reach the ticket.
- So, after any PR activity that matters, draft a comment for the ticket itself. Propose any keyword change in the same edit, like adding `has-patch` or `needs-testing`. Post it only after Ian approves it.
- Trac does not close PRs after the ticket's change is committed. Propose closing them, and close them only after Ian approves.


## Trac etiquette

Write ticket comments in a formal, concise tone. They become part of the permanent public record.

- Comment on the ticket to get attention. A comment notifies the owner, everyone watching, and the component maintainers.
- Read the whole change history before starting work, to see what others tried and who is active.
- Every comment should move the ticket toward a resolution. Summarize the discussion, give review feedback, ask a named person a question, or adjust keywords.
- When a discussion moves to Slack, post the outcome back to the ticket.
- Contributors are volunteers. Expect slow responses and stay patient.

### Triaging a ticket

Triage aims at a constructive dialog with the reporter that ends in a resolution.

- Thank the reporter. On an old ticket, a short apology for the delay is fine.
- Welcome a first-time reporter. Trac shows a notice above the comment box when it is their first ticket.
- Close a support request as `invalid`, kindly, and point to the support forums at https://wordpress.org/support/.
- Change a bug report that is really an enhancement to `enhancement`.
- Search for a duplicate that is further along.
- Move the ticket to a more specific component when one fits.
- Skip tickets that carry `reporter-feedback` or `dev-feedback` unless you are the person being asked.

### Confirming a bug

Test on trunk. For critical bugs and regressions, also test on the latest stable release.

- If the report is unclear and you cannot reproduce it, ask the reporter and add `reporter-feedback`.
- If the report is clear and you still cannot reproduce it, comment with what you tested.
- If you are the second person, besides the reporter, who cannot reproduce it, add `dev-feedback`.
- If you can write clearer steps to reproduce, add them.
- A reproducible bug needs a patch, and unit tests where they apply.

### Reviewing a patch

Test the latest patch on the same install where you reproduced the bug. Test older patches too if nobody has. Turn on debug mode while testing.

Propose replacing `has-patch` with `needs-patch` when any of these is true:

- The patch does not apply cleanly. Also add `needs-refresh`.
- The patch breaks the coding standards.
- The patch does not fix the bug, or fixes it only for some PHP, MySQL, or multisite setups.
- The patch adds new errors or warnings.
- New unit tests fail with the patch applied.
- The patch skips data validation, output escaping, or capability checks where it needs them.
- The patch is inadequate for another reason. Point out code that should be more legible, efficient, or secure.

Every change to these keywords needs a comment that explains the reason. Draft the comment and the keyword change for Ian to approve. When the patch passes, the comment says what you tested and how. If the patch touches WordPress internals, it probably needs unit tests.


## Bug scrubs

A bug scrub is a scheduled Slack meeting that moves a list of tickets toward resolution. Anyone can lead one.

- Choose a report from https://make.wordpress.org/core/reports/ or build a custom query. Have it ready before the scrub.
- Open the scrub in the channel and link the ticket list.
- Post each ticket by number, like `#12345`, so Slack links it. Spend about 5 minutes per ticket.
- Move long discussions back to the ticket with a summary.
- Make one person responsible for updating each ticket with the decision.
- Punt tickets that will not make their milestone to `Future Release`.
- Announce scrubs ahead of time. Ping the release's triage lead, raise it in the dev chat open floor, or add it to the dev chat agenda. Add recurring scrubs to https://make.wordpress.org/meetings/.
- Most scrubs run in `#core`. Some components have their own channels.

### Useful reports

These Trac views come up often.

- All reports: https://make.wordpress.org/core/reports/
- Tickets that request dev feedback: https://core.trac.wordpress.org/tickets/dev-feedback
- Patches to defects that need review: https://core.trac.wordpress.org/report/46
- Tickets with no patch: https://core.trac.wordpress.org/tickets/no-patch
- Good first bugs: https://core.trac.wordpress.org/tickets/good-first-bugs
- Tickets you commented on: https://core.trac.wordpress.org/my-comments


## Communication channels

Each channel has one job. Trac is for code. Philosophical questions and debates about a possible future feature belong on Slack or make/core, not in a ticket.

| Channel | Use it for |
| --- | --- |
| Trac, https://core.trac.wordpress.org/ | Bugs, enhancements, tasks, patches, and code review. The official record. |
| `#core` on https://wordpress.slack.com/ | Real-time Core discussion and the weekly dev chat. Raise a ticket here outside meetings, or in the dev chat open floor. |
| `#core-editor` | The block editor and Gutenberg. |
| `#core-js` | JavaScript in Core. |
| `#accessibility` | Accessibility questions. Flag accessibility work early. |
| `#docs`, `#design`, `#core-themes` | Documentation, design, and themes. |
| Component channels | Some components have their own channel and scrubs. Check the component page. |
| make/core, https://make.wordpress.org/core/ | Dev notes, proposals, meeting agendas and summaries, and feature plugin posts. Feedback here is usually larger than on Trac. |
| Other make blogs, https://make.wordpress.org/ | Each team has one, like make/accessibility, make/meta, and make/polyglots. |
| `wp-svn` and `wp-trac` mailing lists | Feeds of every commit and every Trac comment. Read-only. |

Meeting times live at https://make.wordpress.org/meetings/. If you cannot attend a meeting, comment on its agenda post, and the facilitator raises the item for you. Slack is logged and searchable.

Gutenberg work happens on GitHub, not Trac. A change can start in one and finish in the other. Share large changes early, so more people hear about them in time.


## Posting on make/core

make/core is the official voice of the Core team. Thousands of people read it, and many do not speak English as a first language. Write simply, and keep the tone friendly.

### When to post

Committers and component maintainers should post often.

- Dev notes cover API changes, like new hooks, changed hook order, query enhancements, or new helper functions. Publish them by the end of the first beta period of the release that ships the change. Grouping related changes into one post is fine. See https://make.wordpress.org/core/handbook/tutorials/writing-developer-notes/.
- Announce a new meeting once. Weekly announcements are not needed, though dev chat agendas help.
- Post notes after component chats, feature plugin chats, and one-off meetings.
- Post feature plugin introductions, and merge proposals when the release lead asks.

### Style rules

These rules apply to the body of the post.

- Avoid first-person pronouns. Put personal opinions in the comments instead.
- Avoid "we" unless the post says which group is speaking, like the attendees of a meeting.
- Start a proposal's title with `Proposal`, and state in the opening paragraph that no decision has been made yet.
- Do not add a table of contents. If a post needs one, the content probably belongs in a handbook or on the Developer Hub.
- End with a props footnote that credits helpers, like `Props @desrosj for historical background, @chanthaboune for proofreading.`

### Review and tags

Ask a trusted team member to proofread before publishing. A Core committer, a site editor, or a team rep is best. Confirm with each reviewer that you addressed their feedback, since they get props. The release lead or a designee reads dev notes and merge proposals before they are published.

Tag every post this way:

- Tag component-related posts with each component name.
- Tag API changes with the release number, the component, and `dev-notes`.
- Tag anything about a release, like agendas, summaries, and dev notes, with the release number.
- Tag feature plugin and project posts with the project name.
- Use the time shortcode for meeting times, so readers see their local time.

### Access and comments

Ask for posting access in `#core`. Ideally someone who already has access asks for you. Use a strong, random password and two-factor authentication on WordPress.org before you ask.

Comments on make/core close after 180 days. Add the `#keep-comments-open` tag only for a set period. Keep comments respectful and professional. Over-communicate when a misunderstanding is likely, because many readers are not native English speakers.
