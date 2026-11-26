# JavaScript, CSS, HTML, and Accessibility Standards

TL;DR: Core JavaScript, CSS, and HTML follow the rules below, and every interface must meet WCAG 2.2 level AA.

Sources:

- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/javascript/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/inline-documentation-standards/javascript/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/css/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/html/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/accessibility/ (modified 2026-10-14)
- https://make.wordpress.org/core/handbook/best-practices/browser-support/ (modified 2021-04-23)

The handbook samples use spaces and smart quotes. Core files use tabs and straight quotes, and so does every sample here.


## JavaScript

Most rules in this section are manual. The linter catches only a few of them, so review your own diff against the whole list. Don't reformat lines you aren't changing, because whitespace-only patches to old files are strongly discouraged.

### What the linters enforce

Trunk CI runs two checks on JavaScript, JSHint and a TypeScript type check. Run both before you finish.

- Run `npm run grunt jshint` to check everything, or `npm run grunt jshint:core --file=admin-bar.js` for one file.
- Run `npm run typecheck:js`. It runs `tsc` on the files that `tsconfig.json` lists, and only on those.
- `.jshintrc` enforces braces on every block, `===` over `==`, single quotes, no undeclared globals, and no unused variables.
- The `jshint:core` target turns off the brace and `===` checks for `src/js/_enqueues/`. Check those two rules by hand there.
- `.jshintrc` sets `esversion: 11`. Syntax newer than ES2020 fails the lint, so don't use it in `src/js/`.
- `npm run lint:jsdoc` runs `wp-scripts lint-js`. CI does not run it.

JSHint checks no spacing, naming, or line-break rules. Those are your job.

### Spacing

WordPress spaces JavaScript like its PHP. The spacing is wider than jQuery's style.

- Indent with tabs. Spaces may align text inside a line or a doc block, but never at the start of a line.
- Leave no whitespace at the end of a line or on a blank line.
- Keep lines under 80 characters when you can, and never over 100. Count a tab as 4 spaces.
- Put a space inside the parentheses of calls, conditions, and loops: `foo( arg )`, `if ( x )`.
- Put a space inside array brackets and computed property brackets: `[ a, b ]`, `arr[ 0 ]`, `object[ key ]`.
- Leave empty constructs empty: `{}`, `[]`, `fn()`.
- Put a space after the `!` operator: `! condition`.
- Put no space between `++` or `--` and the operand.
- Put no space before `,`, `;`, or the `:` after an object key.
- Put a space on both sides of the `?` and `:` in a ternary.
- End every file with a newline.

### Braces, semicolons, and line breaks

Every statement ends with a semicolon. Never rely on automatic semicolon insertion.

- Give `if`, `else`, `for`, `while`, and `try` braces, and put the body on its own lines.
- Put the opening brace on the same line as the statement. Put the closing brace on the line after the last statement.
- Indent the body of a file-wide closure by one tab.
- Break a long statement after an operator, never before it.
- Split a long condition so each operand of `&&` or `||` sits on its own line, one level in.
- Split a long chain of method calls one call per line. Indent one more level when a call changes context.
- Put each part of a ternary on its own line when that reads better, even if it fits on one line.

```js
// Incorrect.
var html = '<p>The sum is ' + total
	+ '</p>';

// Correct.
var html = '<p>The sum is ' + total +
	'</p>';

if (
	firstCondition() &&
	secondCondition()
) {
	doStuff();
}

elements
	.addClass( 'foo' )
	.children()
		.html( 'hello' )
	.end()
	.appendTo( 'body' );
```

### Objects and arrays

Short objects and arrays may sit on one line. When one doesn't fit, put each member on its own line and end every line with a comma.

```js
var obj = {
	ready: 9,
	when: 4,
	'you are': 15,
};

var arr = [ 9, 4, 15 ];
```

- Create arrays with `[]` and objects with `{}`. Use `new` only when the object needs a specific prototype.
- Quote a property name only when it is a reserved word or contains special characters.
- Access properties with dot notation. Use brackets only for a variable key or a key that is not a valid identifier.

### Variables and globals

Match the file. Core still has a lot of ES5 code.

- In ES2015 code, use `const` by default and `let` when the value is reassigned. Never use `var`.
- Declare `const` and `let` where you first use them.
- In `var` code, start each function with one comma-separated `var` statement. Put each assignment on its own line, indented one extra tab.
- Assign large objects and functions after the `var` statement, not inside it.
- Never remove an existing global. Plugins may depend on it.
- Declare every global a file uses in a comment at the top, like `/* global passwordStrength */`.
- Add `:true` after the name only when the file defines that global.
- `.jshintrc` already allows `_`, `Backbone`, `jQuery`, and `wp`, so don't declare those.
- Pass `jQuery` into a closure as `$` instead of using `$` directly.
- Before a file adds to `wp`, set `window.wp = window.wp || {};` at the top.

### Naming

Use full words in camelCase with a lowercase first letter. Short names like `i` are fine only for loop indexes.

- Write acronyms in all capitals: `currentDOMDocument`.
- Write abbreviations with only the first letter capitalized: `userId`, `IdCollection`.
- At the start of a variable name, lowercase the whole acronym or abbreviation: `domDocument`, `userId`.
- Use UpperCamelCase for constructors, every `class`, and every `@wordpress/element` component, including function components.
- Use `SCREAMING_SNAKE_CASE` for values that never change. Define them in the top scope of the file.

### Comparisons and type checks

Use `===` everywhere. The one exception is `object == null`, which matches both `null` and `undefined`.

- Check primitives with `typeof object === 'string'`, `'number'`, `'boolean'`, or `'object'`.
- Check an undefined global with `typeof variable === 'undefined'`.
- Check an undefined local or property with `variable === undefined`.
- Check arrays, functions, and elements with Underscore, like `_.isArray()`, where the file already uses Underscore or Backbone. Otherwise use jQuery.

### Strings and iteration

Use single quotes for strings. Escape a single quote inside a string with a backslash: `'Note the \'quotes\''`.

Cache the end value of a `for` loop when computing it is costly: `for ( i = 0, max = getItemCount(); i < max; i++ )`. Use Underscore methods like `_.each` and `_.map` for plain data. Use jQuery `.each()` only on jQuery collections.

### Switch statements

Prefer `if` chains. Use `switch` only for many cases or for cases that share a block.

- Indent each `case` one tab inside the `switch`.
- End every case except `default` with `break`.
- Comment any intended fall-through.
- Set a variable inside the cases and return it after the `switch`. Don't return from inside a case.

### Comments

Put a comment on the line before the code it describes, with a blank line above it.

- Capitalize the first word. End full sentences with a period.
- Put one space after `//`.
- Start a multi-line comment with `/*`, never `/**`. Reserve `/**` for JSDoc.
- Inline comments are allowed only to label special parameters: `function foo( types, /* INTERNAL */ one )`.
- Use `/* jshint ignore:start */` and `/* jshint ignore:end */` only around third-party code inside a Core file.

### JSDoc

Core follows JSDoc 3. Document functions, class methods, objects, closures, object properties, requires, events, and file headers.

- Write the summary as one sentence that ends with a period. Use no markup.
- Use third-person singular verbs: "Handles a click", not "Handle a click".
- Describe what the code does and when. Put any "why" in the long description.
- Write descriptions as full sentences, except a file header summary. Use the serial comma.
- Markdown is allowed only in the long description.
- Don't put HTML in a summary, `@param`, or `@return`. Write "link tag", not `<a>`.
- Wrap doc text at 80 characters. Never exceed 120 characters in total width.
- Align the types, names, and descriptions of consecutive tags with spaces.
- Use three-part versions: `@since 3.6.0`, never `@since 3.6`.
- Add another `@since` line with a description for each significant change.
- Use `@since Unknown` only when `svn blame` can't find the version.
- Write `@deprecated x.x.x` with the replacement to use.
- Use `@access private` only for private functions. Private functions don't appear in the code reference.
- Don't refactor code in the same change as its documentation.

```js
/**
 * Handles a click on the toggle button.
 *
 * Long description, if needed.
 *
 * @since 6.8.0
 *
 * @fires   wp.Example#toggled
 * @listens event:click
 *
 * @param {Object}  event          The click event.
 * @param {boolean} [force=false]  Whether to skip the check.
 * @param {Object}  options        Options.
 * @param {string}  options.label  Button label.
 *
 * @return {boolean} Whether the panel is open.
 */
```

Mark optional parameters with `[name]` and defaults with `[name=default]`. Document generators with `@yield`. Order tag groups as the sample shows, with a blank line between groups.

Backbone and namespaced code need extra tags.

- In a Backbone `extend()` call, put `/** @lends namespace.Class.prototype */` right before the object.
- Document the class on `initialize` with `@constructs namespace.Class`, `@augments Parent`, and the constructor's parameters.
- A Backbone model receives `attributes` and `options`. A view receives `options`. Document them even if `initialize` doesn't list them.
- Mark a function held in a local variable with `@alias namespace~name`. Use `@borrows` where the class adopts it.
- Document a class member with `@since`, `@access`, `@type`, and `@property`.
- Document a namespace with `@namespace`, `@memberof`, `@since`, and `@property`.
- Start each file with a header that has a summary, `@since`, and `@file` where useful. Put JSHint options after the header.

Core doesn't support JSDoc's synonym tags. Use the first tag in each pair below.

- `@return`, not `@returns`. `@param`, not `@arg` or `@argument`. `@property`, not `@prop`.
- `@constant`, not `@const`. `@description`, not `@desc`. `@default`, not `@defaultvalue`.
- `@augments`, not `@extends`. `@class`, not `@constructor`. `@function`, not `@method` or `@func`. `@member`, not `@var`.
- `@fires`, not `@emits`. `@throws`, not `@exception`. `@file`, not `@fileoverview` or `@overview`.
- `@abstract`, not `@virtual`. `@external`, not `@host`.
- Never use `@summary`. Separate the summary from the description with a blank line.

### Browser support

Core's supported browsers are the `browserslist` key in `package.json`. Read that list instead of guessing. The make.wordpress.org browser support page explains it, and `@wordpress/browserslist-config` publishes the same list.


## CSS

No linter checks CSS style in Core. Every rule here is manual.

### Build tools

Core runs Autoprefixer and RTLCSS during the build. Don't do their work by hand.

- Don't write vendor prefixes. `npm run grunt precommit:css` runs Autoprefixer on `wp-admin/css/*.css` and `wp-includes/css/*.css`.
- Don't create or edit `-rtl.css` files. The build generates them from the source files.
- Core source files use `/*rtl:ignore*/` comments to keep a rule from being flipped. Read RTLCSS's docs before adding one.

### Structure

Each selector and each declaration gets its own line.

- Indent declarations with one tab.
- Put each selector in a list on its own line, ending in a comma or the opening brace.
- End every declaration with a semicolon.
- Put the closing brace flush with the selector.
- Leave one blank line between blocks and two blank lines between sections.

```css
/* Correct. */
#selector-1,
#selector-2 {
	background: #fff;
	color: #000;
}
```

### Selectors

Name selectors in lowercase words separated by hyphens. Don't use camelCase or underscores.

- Use names that say what the element is. `#c1-xr` is not acceptable.
- Quote attribute values with double quotes: `input[type="text"]`.
- Don't over-qualify. Write `.container`, not `div.container`.
- Put a class on the target element instead of reaching it through its parents. Write `.highlight`, not `.highlight a`.

### Properties and ordering

Write each property name with a colon and one space after it. Keep properties and values lowercase, except font names and vendor-specific properties.

- Write colors as short lowercase hex, like `#fff`. Use `rgba()` only when you need opacity. Don't use `rgb()`.
- Use shorthand for `background`, `border`, `font`, `list-style`, `margin`, and `padding`, unless you override a single side or value.
- Group properties in this order: display, positioning, box model, colors and typography, then everything else.
- Order sides as top, right, bottom, left.
- Order corners as top-left, top-right, bottom-right, bottom-left.
- Don't restate defaults, like `display: block` on a block element.
- Don't use magic numbers, like `margin-top: 37px` to nudge one element.
- Prefer fluid sizes to fixed dimensions.
- Use `height` only for embedded elements like images. Use `line-height` otherwise.
- When you fix a bug, try removing code before you add code.

### Values

These rules cover how a value is written.

- Don't pad parentheses with spaces: `rgba(0, 0, 0, 0.5)`.
- Separate values inside a function with a comma and a space.
- Use double quotes only when needed, such as font names with spaces and `content` values.
- Use numeric font weights: `400` and `700`, not `normal` and `bold`.
- Drop the unit on zero, unless the property needs it, like `transition-duration`.
- Make `line-height` unitless unless you need an exact pixel value.
- Write a leading zero on decimals: `0.5`, not `.5`.
- Put each part of a long multi-part value on its own line, indented one level. That includes the first part.

```css
.class {
	font-family: "Helvetica Neue", sans-serif;
	font-weight: 700;
	line-height: 1.4;
	box-shadow:
		0 0 0 1px #5b9dd9,
		0 0 2px 1px rgba(30, 140, 190, 0.8);
}
```

### Media queries

Keep media queries together at the bottom of the stylesheet. Indent the rule sets inside them one level. `wp-admin.css` sections are the exception, and each section keeps its media queries at its own bottom. Test above and below each breakpoint you add.

### Comments

Comment freely, because Core ships minified files. Break long comments at 80 characters.

- Add a numbered table of contents to long stylesheets, like `1.0` and `1.1`.
- Put a blank line before and after a section header.
- Put an inline comment directly above its rule, with no blank line.
- Explain every `!important` in a comment.

```css
/**
 * 1.1 Section title
 *
 * Description of the section.
 */
```


## HTML

No linter checks Core HTML. Check new markup in the W3C validator when you can, and review it by hand.

- Write tags and attribute names in lowercase.
- Write machine-read attribute values in lowercase. Use normal capitalization for human-read values like `title`.
- Close every element.
- Put exactly one space before the slash of a self-closing tag: `<br />`, not `<br/>`.
- Always quote attribute values, with double or single quotes.
- Write boolean attributes bare, like `disabled`, or as `disabled="disabled"`.
- Never write `true` or `false` as the value of a boolean attribute.
- Indent with tabs so the indentation shows the structure.
- In mixed PHP and HTML, indent PHP blocks to match the surrounding HTML.
- Give a closing PHP block the same indentation as its opening block.

```php
<?php if ( ! have_posts() ) : ?>
<div id="post-1" class="post">
	<h1 class="entry-title">Not Found</h1>
	<div class="entry-content">
		<p>Apologies, but no results were found.</p>
		<?php get_search_form(); ?>
	</div>
</div>
<?php endif; ?>
```


## Accessibility

Core must conform to WCAG 2.2 at levels A and AA. Meeting level AAA is encouraged where it applies. No automated check in Core enforces this, so test every interface you add or change.

### Standards that apply

The guidelines themselves are the requirement. Supporting documents only help you read them.

- Meet WCAG 2.2 A and AA: https://www.w3.org/TR/WCAG22/
- Follow WAI-ARIA 1.1 when you use ARIA: https://www.w3.org/TR/wai-aria/
- ATAG 2.0 is encouraged for new or updated interfaces, not required. Help users add alt text, captions, and semantic structure.
- Use the ARIA Authoring Practices Guide for widget patterns: https://www.w3.org/WAI/ARIA/apg/

### Requirements to check

These are the WCAG 2.2 AA criteria that Core UI changes most often touch. The list is not complete. Check the W3C quick reference for the rest.

- Give every image, icon, and icon-only control a text alternative. Give decorative images an empty `alt`.
- Give audio and video captions or a transcript.
- Use real headings, lists, tables, labels, and landmarks so structure doesn't depend on looks.
- Associate every form field with a visible `<label>`.
- Don't use color as the only way to convey information, such as an error state.
- Give normal text a contrast ratio of at least 4.5:1. Give large text at least 3:1.
- Give focus indicators, control borders, and meaningful icons at least 3:1 contrast against what is next to them.
- Keep content usable at 200% zoom and at 320 CSS pixels wide without scrolling in two directions.
- Make every function work with a keyboard alone, with no keyboard trap.
- Keep focus order logical and focus always visible.
- Don't let sticky headers, footers, or panels fully hide the focused element.
- Make pointer targets at least 24 by 24 CSS pixels, or give them enough space around them.
- Give every drag action a single-pointer alternative, such as buttons.
- Use a `<button>` for actions and an `<a href>` for navigation.
- Give each control an accessible name that contains its visible label.
- Don't change context, like submitting or moving focus, just because a field gets focus or a new value.
- Describe errors in text, and say how to fix them where possible.
- Don't make users re-enter information they already gave in the same process.
- Don't add time limits users can't extend, or content that flashes more than three times a second.
- Announce status messages to screen readers without moving focus.

### Core conventions

Core code already has helpers for common needs. These conventions come from the Core codebase, not the handbook.

- Announce a dynamic change with `wp.a11y.speak( message )`. Pass `'assertive'` as the second argument for urgent messages.
- Add `wp-a11y` as a dependency of any script that calls `wp.a11y.speak()`.
- Hide text visually but keep it for screen readers with the `screen-reader-text` class.
- Pass every announced or visually hidden string through the i18n functions like any other UI text.


## GitHub Actions workflows

Source: https://developer.wordpress.org/coding-standards/wordpress-coding-standards/github-actions/ (modified 2026-05-19)

Actionlint and Zizmor check every change to `.github/workflows` on pull requests. A failing Actionlint check blocks the commit, and a new Zizmor finding fails the "Code scanning results" check. Run both from the checkout root before pushing:

```bash
actionlint
zizmor .
```

- Never put a `${{ }}` expression inside a `run:` block or a `github-script` body. Pass the value through `env:` and read it as `${VAR}` or `process.env.VAR`.
- Avoid `pull_request_target` and `workflow_run`. If one is truly needed, never run code from the pull request's head ref, and add a comment that explains why the trigger is safe.
- Start each workflow with `permissions: {}`, and grant each job only the permissions it needs.
- Set `persist-credentials: false` on `actions/checkout`. Set it to `true` explicitly, with a comment, only when a later step pushes.
- Never write user-controlled input to `$GITHUB_ENV`, `$GITHUB_PATH`, or `$GITHUB_OUTPUT` without validating it first.
- Pin every third-party action to a full commit SHA with a version comment, like `actions/checkout@<SHA> # v6.0.2`. Update both together.
- Avoid caching in workflows that build or publish release artifacts. If one needs a cache, scope the key tightly and verify the contents before use.
