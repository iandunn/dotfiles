# Core Practices

TL;DR: Build Core changes on Core APIs, keep backward compatibility, follow the spelling and i18n conventions, and judge every patch against the WordPress design philosophy and the settled design decisions below.

Sources:

- https://make.wordpress.org/core/handbook/best-practices/ (2026-06-16)
- https://make.wordpress.org/core/handbook/best-practices/core-apis/ (2021-08-20)
- https://make.wordpress.org/core/handbook/best-practices/internationalization/ (2020-03-08)
- https://make.wordpress.org/core/handbook/best-practices/spelling/ (2024-04-24)
- https://make.wordpress.org/core/handbook/best-practices/tools/ (2026-05-05)
- https://make.wordpress.org/core/handbook/contribute/design-decisions/ (2024-09-30)
- https://wordpress.org/about/philosophy/ (2026-05-31)
- https://make.wordpress.org/core/handbook/tutorials/external-libraries/ (2025-12-02)
- https://make.wordpress.org/core/handbook/tutorials/external-libraries/twemoji/ (2025-11-10)
- https://make.wordpress.org/core/handbook/tutorials/writing-developer-notes/ (2020-09-03)
- https://make.wordpress.org/core/handbook/about/licensing/ (2019-05-11)
- https://make.wordpress.org/core/handbook/references/retired-official-core-team-plugins/ (2026-05-12)
- https://make.wordpress.org/core/handbook/glossary/ (2026-03-12)


## Design philosophy for patch review

Use these principles to decide whether a change belongs in Core. They come from the WordPress philosophy page, which the handbook links as the project's guiding philosophy.

- **Decisions, not options.** Every new setting pushes a choice onto users who often don't understand or care about it. Make the design decision in code. Push back on patches that add a setting to avoid a decision.
- **Design for the majority.** Most users are not technical. They want to write without problems, so design Core for them.
- **Clean, lean, and mean.** Core stays small and fast. A Core feature must be one that at least 80% of users will appreciate and use. If most users would want to turn a feature off, it belongs in a plugin. Plugins and themes cover the remaining needs, so Core does not have to.
- **Out of the box.** WordPress must work with little configuration. Setup asks for as few technical details as possible, and explains any it asks for.
- **Striving for simplicity.** Each release should be easier to use than the last.
- **Deadlines are not arbitrary.** Trim scope to meet a release deadline. Do not delay a release for one more feature. The glossary calls growth past the approved scope "scope creep", and the project avoids it.
- **The vocal minority.** Loud feedback online comes from a small share of users. Do not treat it as the view of the majority.

Backward compatibility is a driving philosophy of WordPress. Plugins and themes must not break under a new release, and Core avoids breaking changes at almost any cost. The whole Core team considers any backward-incompatible change, announces it, and often contacts the authors of affected plugins. Bundled external libraries such as jQuery do break compatibility between their own major versions, so flag a library upgrade as a compatibility risk.


## Settled design decisions

The handbook records decisions that come up often. Do not propose to reverse one of them in a patch without new reasoning. Cite the ticket when a reporter raises one again.

- **Absolute URLs in the database.** WordPress stores absolute URLs, not relative ones. Content travels to feeds and other sites, and permalinks change shape, so a relative URL breaks. A search and replace on the domain handles site moves. Use the Core URL functions such as `site_url()` instead of relative paths. The project may revisit this decision in #17048.
- **No forwarding-header support.** Core does not read `X-Forwarded-For` or `X-Forwarded-Proto`. Trusting them causes infinite redirects, and servers format them differently. The server must pass mapped headers to PHP, or `wp-config.php` must map them. See #9235, #15009, #15733, #19337, and #24394.
- **Strict oEmbed provider rules.** Add a provider to the Core allowed list only if it is well established, popular, and mainstream. It must also implement the oEmbed spec fully and be clearly trustworthy. oEmbed handles raw HTML, so a provider that dies or loses its domain becomes a malware risk. Reject new or niche services.
- **Unfiltered HTML is by design.** Administrators and Editors can publish unfiltered HTML in titles, content, and comments. On multisite, only super admins can. Run security tests as a lower-privileged user. The `DISALLOW_UNFILTERED_HTML` constant turns it off for everyone.
- **Owner-writeable files only on upgrade.** Core does not support group-writeable files during upgrades. See #10205.
- **Some MySQL settings are not supported.** Core does not support MySQL strict mode or `autocommit = 0`. See #8857, #16821, and #16429.

A server or `wp-config.php` maps a forwarded protocol header this way:

```php
if (
	isset( $_SERVER['HTTP_X_FORWARDED_PROTO'] ) &&
	'https' === $_SERVER['HTTP_X_FORWARDED_PROTO']
) {
	$_SERVER['HTTPS'] = 'on';
}
```


## Use the Core APIs

The handbook strongly encourages Core code to use the existing Core APIs, not reimplement what they do. The APIs handle database calls, input validation, security, and form building. They also keep code backward compatible.

Reach for the matching API before writing new plumbing. The Core APIs are Dashboard Widgets, Database, File Header, Filesystem, HTTP, Metadata, Options, Plugin (hooks), Quicktags, Rewrite, Settings, Shortcode, Theme Modification, Customizer, Transients, Widgets, and XML-RPC. For example, use the HTTP API for remote requests, the Filesystem API for file writes, and the Transients API for cached data with an expiration.

The best practices index also points to the coding standards, the inline documentation standards, commit messages, and writing patches. Other reference files in this skill cover those topics.


## Security in Core code

Treat every input as hostile. That covers request data, database values, remote responses, and filtered values from plugins.

- Use the Core APIs for escaping, sanitizing, nonces, and validation. Do not write custom versions.
- Check capabilities with `current_user_can()` before any privileged action. A capability is permission for one type of task, such as `edit_posts` or `edit_others_posts`. Roles grant capabilities, so check the capability, not the role.
- Escape output late, at the point of output.
- Never disclose a vulnerability in a public Trac ticket, GitHub PR, commit message, or dev note.


## Spelling and terminology

These rules apply to user-facing strings, docs, comments, and, where possible, function and variable names. Consistency in user-facing text matters most. Use American spelling, such as `-ize` and `-or`.

Use the term on the left, not the alternatives:

- `a user`, `a URL`, not `an user` or `an URL`
- `Ajax`, not `ajax` or `AJAX`
- `allowed list`, `allowed`, or `permitted`, not `whitelist`
- `block list`, `disallowed list`, or `disallowed`, not `blacklist`
- `auto-update`, not `auto update` or `autoupdate`
- `back end` as a noun and `back-end` as an adjective, never `backend`
- `front end` as a noun and `front-end` as an adjective, never `frontend`
- `backward compatibility` or `back-compat`, not `backwards`
- `block editor`, not `Block Editor` or `Gutenberg`, when you mean the editor
- `block theme`, not `block-based theme`
- `Classic Editor` for the plugin, `classic editor` for the interface
- `visual editor` and `code editor`, lowercase
- `Customizer`, not `Theme Customizer` or `customizer`
- `Dark Mode`, not `dark mode`
- `email`, not `e-mail`
- `full site editing`, lowercase and without a hyphen
- `homepage`, not `home page`
- `installation` as a noun, not `install`
- `JavaScript`, not `Javascript`
- `log in` as a verb, not `login`
- `meta box`, not `metabox`
- `oEmbed`, not `embed`
- `Paragraph block`: capitalize the block name, keep `block` lowercase
- `retrieve`, not `retreive`
- `term meta`, not `termmeta`
- `WordPress`, not `WP`, except in a version like `WP 5.0`

Use abbreviations and acronyms only when they are familiar. In DocBlocks, use straight quotes. In user-facing strings, use curly quotes. Write them as entities such as `&#8216;`, `&#8217;`, `&#8220;`, and `&#8221;`, so the source file stays free of literal smart quotes.


## Internationalization

The handbook page is a draft. Only two rules on it are written out in full:

- Make every translatable message a complete sentence. Do not build a message from fragments, because word order differs across languages.
- End normal sentences with a full stop. Translators use the full stop to tell a sentence from a heading or list item.

The draft also lists topics without detail. They are plural forms, where the singular is not always used for one item, and translator comments for every placeholder. Translator comments and context are different tools. The list also covers escaping translated strings, keeping HTML out of strings where possible, and using entities such as `&mdash;` and `&#8217;` for dashes and apostrophes. Apply these as rules even though the page does not expand them.


## External libraries

Core bundles third-party libraries through npm in `package.json` and through Composer in `composer.json`. Check those files for the current list, because the handbook tables are mostly empty. Every bundled library must be compatible with GPLv2 and keeps its own copyright.

Core has adopted some libraries whose maintainers abandoned them. MagpieRSS, `Services_JSON`, and Farbtastic are examples. For these, the Core codebase is now the canonical location, so fix them in Core.

### Upgrading Twemoji

Twemoji is not an npm dependency. Changeset [55186] moved it to `src/js/_enqueues/vendor/twemoji.js` to add WordPress code. Core changed that file in two places to support a `doNotParse()` callback. `// WP start` and `// WP end` comments mark both changes. The callback itself is in `src/js/_enqueues/wp/emoji.js`. It skips emoji replacement inside any element with the `wp-exclude-emoji` class. Follow these steps in order:

1. A human uploads the new image assets to the wordpress.org CDN before any testing happens. Loading a URL primes the CDN cache indefinitely. Reuse the old folder when the release only adds new emoji. Add a new folder when changed emoji change meaning, as in #51356.
2. Update `src/js/_enqueues/vendor/twemoji.js`, and keep the two `// WP start` and `// WP end` blocks in it.
3. Update `baseUrl`, `svgUrl`, and `$cdn_url` in `src/wp-includes/formatting.php`. Update `$png_cdn` and `$svg_cdn` in `tests/phpunit/tests/formatting/emoji.php`.
4. Update the Twemoji version that the `replace:emoji-regex` task queries in `Gruntfile.js`.
5. Run `npm run grunt precommit:emoji` to regenerate the entity and partial lists in `formatting.php`.
6. Update the `emoji` case in `browserSupportsEmoji()` to test a character from the newest supported emoji version.
7. For new or changed flags, review the support checks in `src/js/_enqueues/lib/emoji-loader.js`. A new letter-locale flag replaces the previous newest one, which is Sark as of Emoji 16 in [60227]. England and the transgender flag use special sequences that may need their own checks.
8. Update the assertions in `Tests_Formatting_Emoji::test_wp_emoji_list_returns_data`.

To test before the CDN upload, use the Local Twemoji plugin. You can also point the CDN paths at a raw GitHub URL for a release tag or commit SHA, such as `https://raw.githubusercontent.com/jdecked/twemoji/v17.0.2/assets/72x72/1f004.png`.


## Developer notes

A dev note is a post on the Make Core blog that explains a technical change in an upcoming release. Trac marks candidate tickets with the `needs-dev-note` keyword. After the note is published, draft a ticket comment that links it and swaps the keyword for `has-dev-note`, for Ian to approve.

- Write a note only once the change is clearly in the release. Focus on `closed` tickets, and sometimes `reopened` ones.
- The best author is the committer or a contributor who knows the change well.
- State the problem, why it matters, and how developers handle it today. Then describe the change and show correct usage. Cover backward compatibility for Core, plugins, and themes. List the edge cases and link the tickets and changesets.
- Group small related changes into one note, such as one per component or a "Miscellaneous developer-focused changes in X.Y" note. First ask whether the change needs a note at all, or only one sentence.
- Get at least two reviews. One checks technical accuracy and one checks copy. Then ask the release documentation lead for a publish window. Avoid three or more notes on the same day.
- Wait a few days after the commit so testing can surface problems. Publish every note before RC1, when the Field Guide collects them.
- Tag the note `dev-notes` and the version, such as `6.9`, plus any component tags. Follow the post and comment guidelines.
- End the note with a props line that credits the reviewers.


## Licensing

WordPress is licensed GPLv2 or later. Contributors keep the copyright to their code. Submitting code to Trac releases it under GPLv2. Third-party libraries must be GPLv2-compatible and keep their own copyright.


## Glossary terms that are easy to misread

The handbook uses some words in a narrow way:

- **Site, blog, and network.** On multisite, a network holds many blogs. Older names in Core use "site" for a network and "blog" for a site, such as the `wp_site` and `wp_blogs` tables.
- **Hook priority.** A lower number runs earlier.
- **Major release.** The first two numbers, such as `6.9`. A point release is the third number and takes only security fixes, critical bugs, and regressions.
- **Branch and tag.** Both are SVN directories. A branch holds one major version and its point releases. A tag is one release snapshot, not a post tag.
- **Severity and priority.** Severity is how bad the reporter thinks a bug is. Priority is its rank against other tickets.
- **Bug and enhancement.** After feature freeze, only bugs are fixed, and regressions come first. Performance work counts as an enhancement.
- **Punt.** Move a ticket to a later release.
- **Unprops.** Credit in a revert commit for the people who took the risk on the original change.
- **Task (blessed).** A major feature ticket that the Core team approved for a release. No other ticket gets this type.

The Workflows and Tools page lists only Alfred shortcuts, so it has nothing to apply. Feature plugins that were merged or abandoned are closed, and the retired-plugins page lists them.
