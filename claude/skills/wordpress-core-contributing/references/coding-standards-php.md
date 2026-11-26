# PHP Coding and Documentation Standards

TL;DR: Write Core PHP that passes `WordPress-Core` PHPCS, then hand-check the naming, docblocks, `@since` versions, and hook docs that PHPCS does not catch.

Sources:

- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/php/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/inline-documentation-standards/php/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/inline-documentation-standards/ (modified 2026-10-14)
- https://developer.wordpress.org/coding-standards/wordpress-coding-standards/ (modified 2026-10-14)


## What PHPCS checks for you

Core's `phpcs.xml.dist` loads the `WordPress-Core` ruleset. It checks most whitespace, brace, array, and operator formatting. Run it on every file you touch.

- `composer run lint` reports a summary for the whole tree.
- `composer run lint:errors` is the same run with `-n`, so it hides warnings.
- `vendor/bin/phpcs <files>` gives per-line output for the files you name.
- `composer run format` runs `phpcbf` to fix what it can automatically.
- `composer run compat` checks PHP version compatibility with `phpcompat.xml.dist`.

Core downgrades five sniffs to warnings, so `lint:errors` passes them silently. Check these by hand or run `lint` without `-n`:

- Variable names that are not snake_case.
- Class file names that do not match the class.
- More than one class, interface, trait, or enum in one file.
- The two `PreparedSQL` sniffs for unprepared or interpolated SQL.

PHPCS does not judge meaning. It cannot tell a vague name from a good one, a wrong `@since` from a right one, or a summary in the wrong voice. Most of this file covers those rules.


## Naming

Names in Core are lowercase snake_case for code and Capitalized_Snake_Case for types. Pick names that explain themselves.

- Functions, variables, hooks, and parameters use lowercase words separated by underscores. Never use camelCase.
- Do not abbreviate. Write `$attachment_id`, not `$att_id`. Write `$user_id`, not `$this->id`, when the value goes into a hook name.
- Classes, interfaces, traits, and enums use capitalized words separated by underscores. Acronyms are all caps: `WP_HTTP`, `Walker_Category`.
- Constants are all caps with underscores: `DOING_AJAX`.
- Do not use reserved keywords such as `$list` or `$class` as parameter names. Named arguments make them confusing.
- Treat a parameter rename as a breaking change. Callers on PHP 8.0 and later can pass arguments by name.
- Do not use the `wp` or `WordPress` namespace prefixes outside WordPress itself.

### File names

File names are lowercase words separated by hyphens.

- A class file is `class-` plus the class name, with underscores turned into hyphens. `WP_Error` lives in `class-wp-error.php`.
- Core's PHPUnit tests follow the file and class naming in `testing.md`, not a PSR-4 rule.
- A file of template tags in `wp-includes` ends in `-template`, like `general-template.php`.

### Dynamic hook names

Build a dynamic hook name by interpolation inside double quotes. Wrap each variable in curly braces.

```php
// Correct.
do_action( "{$new_status}_{$post->post_type}", $post->ID, $post );

// Incorrect.
do_action( $new_status . '_' . $post->post_type, $post->ID, $post );
```


## Syntax rules to get right the first time

Some of these rules have sniffs. Write them correctly anyway, so that review does not stall on lint output.

### PHP tags

Always use full `<?php` tags. Never use `<?` or `<?=`. In a multi-line PHP block inside HTML, put the open and close tags on their own lines.

```php
// Correct.
<?php echo esc_html( $title ); ?>

// Incorrect.
<?= esc_html( $title ) ?>
```

Leave out the closing `?>` at the end of a PHP-only file.

### Conditions

Use Yoda conditions for `==`, `!=`, `===`, and `!==`. Put the constant, literal, or function call on the left and the variable on the right. Do not use Yoda order for `<`, `>`, `<=`, or `>=`.

```php
// Correct.
if ( 'publish' === $post->post_status ) {

// Incorrect.
if ( $post->post_status === 'publish' ) {
```

- Use strict comparisons. Use a loose comparison only when the code truly needs one.
- Write `elseif`, never `else if`. The colon syntax for `if` blocks cannot use `else if`.
- Never assign inside an `if` condition. Assign on the line before, then test the variable. Core's ruleset allows assignment inside a `while` condition.
- Always use braces, even for a one-line body. In templates, you may use the colon syntax such as `if ( ... ) :` with `endif;`.

### Ternaries

Make a ternary test for the true case. Testing `! empty()` is the one accepted negative form.

```php
// Correct.
$music_type = ( 'jazz' === $music ) ? 'cool' : 'blah';

// Incorrect.
$music_type = ( 'jazz' !== $music ) ? 'blah' : 'cool';
$label      = $title ?: __( 'Untitled' );
```

Never use the short ternary `?:`.

### Arrays, calls, and operators

Core uses long array syntax only. Write `array( 1, 2, 3 )`, never `[ 1, 2, 3 ]`.

- Put each item of a keyed array with more than one item on its own line. End with a trailing comma.
- Split a long function call with one argument per line. If one argument needs several lines, assign it to a variable first.
- Always use parentheses when you create an object: `new Foo()`, not `new Foo`.
- Use single quotes unless the string interpolates a variable.
- Use `require_once` for unconditional includes, with no parentheses: `require_once ABSPATH . WPINC . '/file.php';`.
- Use pre-increment and pre-decrement for a standalone statement: `++$count;`, not `$count++;`.
- Avoid the `@` error control operator. Check for the error instead.
- Write type casts in short lowercase form: `(int)`, `(bool)`, `(float)`.

### Banned constructs

Core code must never use the following constructs.

- `goto`.
- `eval()` and `create_function()`.
- `extract()`.
- The backtick shell operator.
- The `/e` modifier in `preg_replace()`. Use `preg_replace_callback()`.
- `else if`, short open tags, and short ternaries, as covered above.

### Closures

Closures are fine as callbacks to functions such as `preg_replace_callback()` or `usort()`. Never pass a closure to `add_action()` or `add_filter()`. Other code cannot easily remove it with `remove_action()` or `remove_filter()`. Use a named function or a method instead. Test code is the exception. As `testing.md` says, a test may use a closure for a one-off hook callback.

```php
// Correct.
add_filter( 'the_content', 'wp_filter_content_tags' );

// Incorrect.
add_filter(
	'the_content',
	function ( $content ) {
		return wp_filter_content_tags( $content );
	}
);
```

### Readable code over clever code

Write the obvious form, even when it takes more lines.

```php
// Correct.
if ( ! isset( $value ) ) {
	$value = some_function();
}

// Incorrect.
isset( $value ) || $value = some_function();
```

- Pass descriptive strings instead of bare booleans when you design a new function. Write `eat( 'mushrooms', 'slowly' )`, not `eat( 'mushrooms', true )`.
- Use an `$args` array when a function needs several optional settings. Validate the keys before you use them.
- In a `switch`, a `case` with a body must end in `break` or `return`, or carry a `// no break` comment.
- Write regular expressions with the `preg_` functions. Put the pattern in single quotes.


## Database queries

Use an existing API function before you write SQL. Write a raw query only when no function covers the need.

- Write SQL keywords in capitals: `SELECT`, `UPDATE`, `WHERE`.
- Expect unescaped input. Escape it at the query with `$wpdb->prepare()`.
- Use the placeholders `%d`, `%f`, `%s`, and `%i` for identifiers such as table names. Never put quotes around a placeholder.

```php
$wpdb->query(
	$wpdb->prepare(
		"UPDATE $wpdb->posts SET post_title = %s WHERE ID = %d",
		$title,
		$post_id
	)
);
```


## Classes and type declarations

Core has specific limits on newer PHP features. The handbook allows more in plugins than in Core.

### Structure

Put one class, interface, trait, or enum in each file.

- Declare visibility on every property and method. Never use `var`.
- Order class modifiers as `abstract` or `final`, then `readonly`.
- Order property modifiers as visibility, then `static` or `readonly`, then the type.
- Order method modifiers as `abstract` or `final`, then visibility, then `static`.
- Put trait `use` statements at the top of the class body, after one blank line.

### Namespaces and imports

Core does not use namespaces. Do not add a namespace to a Core file. The handbook strongly discourages import `use` statements in Core, so reference global classes by name.

### Type declarations

Add type declarations to existing Core code with great care. They are safe only on new code, `private` methods, and global functions that are always declared.

- Never change the signature of a method that plugins or themes can override.
- Prefer `iterable` over `array` in a type declaration.
- Write keyword types in lowercase and class types in their declared case.
- Put one space before and after each type, and no space between `?` and its type.
- Put no space between `)` and the `:` of a return type.

### PHP version gates

Never use a PHP feature newer than the minimum PHP version of the branch you are changing. Read the minimum from the `trunk` copy of `.version-support-php.json`, because older branches don't have that file. Run `git show <upstream remote>/trunk:.version-support-php.json`, where `<upstream remote>` is the remote for `WordPress/wordpress-develop`. `patches-and-pull-requests.md` explains how to find it.

Find the key for the branch, like `6-8` for the 6.8 branch. The minimum is the lowest version listed under that key. For `trunk`, use the newest key. These features need the PHP version shown:

- `bool`, `int`, `float`, and `string` types, and return types: 7.0.
- Nullable types, `iterable`, `void`, and class constant visibility: 7.1.
- The `object` type and trailing commas in group `use` statements: 7.2.
- Typed properties and spread of numeric arrays: 7.4.
- Union types, `mixed`, `static` return types, and named arguments: 8.0.
- Intersection types, `never`, `readonly` properties, `final` class constants, and spread of string-keyed arrays: 8.1.
- Readonly classes and types that mix union and intersection: 8.2.

`mixed` already includes `null`, so it cannot be nullable.


## Docblocks

Every function, method, class, property, constant, hook, required file, and file header gets a docblock. Developer Resources builds the Code Reference from these blocks, so the format matters.

### Summary wording

The summary is one sentence of at most two lines that ends with a period. It says what the element does, or when a hook fires. It does not say why the element exists.

- Use a third-person singular verb. Read it with "It" in front: "(It) Retrieves the post." Write "Retrieves", "Displays", "Filters", or "Fires", never "Retrieve" or "Display".
- A filter summary names what it filters: "Filters the post content."
- An action summary says when it fires: "Fires after most of Core is loaded, and the user is authenticated."
- Use no HTML or Markdown in the summary. Write "img element" or "link tag", not `<img>`.
- Write every descriptive part as a complete sentence. File header summaries are the only exception.
- Use the serial comma in every list: "posts, pages, and attachments."

### Description

The description is optional and follows a blank line. It may use Markdown but never HTML outside code samples.

- Make a list with `-` or `1.`, with a blank line before and after.
- Indent a code sample by 4 spaces with a blank line before and after.
- Put URLs in an `@link` tag, never inline.
- Link a hook inline with `{@see 'hook_name'}`. For a dynamic hook, drop the curly braces inside the quotes: `{@see '$old_status_to_$new_status'}`.

### Function and method template

Keep the tag order and the blank lines exactly as shown. Inside the block, align with spaces, never tabs.

```php
/**
 * Retrieves the attachment IDs for a gallery.
 *
 * Optional longer description.
 *
 * @since 6.9.0
 *
 * @see get_posts()
 * @link https://core.trac.wordpress.org/ticket/12345
 * @global wpdb $wpdb WordPress database abstraction object.
 *
 * @param int    $post_id Post ID.
 * @param string $order   Optional. Sort order. Accepts 'ASC' or 'DESC'. Default 'ASC'.
 * @return int[]|false Array of attachment IDs, or false if the post has no gallery.
 */
```

### `@param`, `@return`, and `@var`

These tags carry a type, the variable name, and a sentence. Align the types, names, and descriptions within each group.

- Write `bool` and `int`, never `boolean` or `integer`.
- Start an optional parameter's description with "Optional." Name the accepted values and the default: "Optional. Accepts 'post', 'term', or empty. Default empty."
- Put default and accepted values in single quotes.
- Say so in the description when a string is translatable.
- List every possible return type, joined with `|`, and describe each one: `@return WP_Post|null Post object on success, null on failure.`
- Never use `@return void` in Core. The only exceptions are the bundled themes and PHP compatibility shims.
- Document each global the function reads with `@global type $name Description.`
- Wrap docblock text after about 80 characters. Never go past 120 characters in total width.

### Array parameters

Document an `$args` array with hash notation in the function that first defines it. Other functions that accept the same array reference it with `@see`.

```php
/**
 * @param array $args {
 *     Optional. Arguments to retrieve posts.
 *
 *     @type int    $number Number of posts to return. Default 5.
 *     @type string $status Post status to query. Accepts 'publish', 'draft',
 *                          or 'any'. Default 'publish'.
 * }
 */
```

Mark the whole array "Optional." once. Mark single keys optional only when the array itself is required.

### `@since` versions

Every function, method, class, property, constant, and hook needs `@since`. Always use three digits: `@since 6.9.0`, never `@since 6.9`.

- For new code, use the version in development. Read `$wp_version` in `src/wp-includes/version.php` and drop the suffix. `6.9-alpha-60093-src` means `@since 6.9.0`.
- Add a changelog line with a new version for each significant change. Significant changes include new parameters, required parameters that become optional, changed defaults or behavior, a function that becomes a wrapper, and a renamed parameter.
- Write each changelog line as a sentence in sentence case. Put parameter and argument names in backticks.
- Keep existing `@since` lines as written, including `@since MU (3.0.0)`.
- Use `svn blame` or `git log -S` to find the version for undocumented existing code. If you cannot find it, write `@since Unknown`.

```php
 * @since 3.0.0
 * @since 3.8.0 Added the `post__in` argument.
 * @since 6.9.0 The `$force` parameter is now optional.
```

### Deprecated functions

A deprecated function gets `@deprecated` with the version and the replacement, followed by a matching `@see`.

```php
/**
 * Retrieves the old thing.
 *
 * @since 2.1.0
 * @deprecated 6.9.0 Use get_new_thing()
 * @see get_new_thing()
 *
 * @return string The thing.
 */
```

### Hooks

Document each `do_action()`, `do_action_ref_array()`, `apply_filters()`, and `apply_filters_ref_array()` call in the line right above it. Use the same tags as a function, but never `@return`. An action returns nothing, and a filter returns its first parameter.

```php
/**
 * Filters the list of post types to query.
 *
 * @since 6.9.0
 *
 * @param string[] $post_types Post type names.
 * @param WP_Query $query      The current query.
 */
$post_types = apply_filters( 'example_post_types', $post_types, $query );
```

- Describe the first parameter of a filter as the value being filtered.
- If the hook sits inside HTML or a long condition, put the docblock right before that block. Break the HTML or add PHP tags if you must.
- Document a hook that appears more than once only at its first or most logical location. Every other call gets a one-line comment: `/** This filter is documented in wp-includes/post.php */`, or the same with "action".

### Classes, properties, and constants

A class docblock has a summary, an optional description, and `@since`. Add `@see Parent_Class` for a subclass.

Properties and constants use a summary, `@since`, and `@var`, with no blank line between the tags.

```php
/**
 * Post type key.
 *
 * @since 6.9.0
 * @var string $name
 */
public $name;
```

### File headers

Give every file a header docblock, including class files. The summary is a title with no trailing period.

```php
/**
 * Widgets API: WP_Widget class
 *
 * @package WordPress
 * @subpackage Widgets
 * @since 2.8.0
 */
```

- Use `@package WordPress` in every Core file.
- Keep `@subpackage` in new and existing docblocks.
- Name the specific purpose, like "Widgets API: WP_Widget class", not "Core widgets class".

### Includes

Give a `require` or `include` line a short summary docblock.

```php
/**
 * Post template functions.
 */
require_once ABSPATH . WPINC . '/post-template.php';
```

### Tags to avoid

Leave these tags out of Core docblocks.

- `@author`, `@copyright`, and `@license`. Keep them only in bundled external libraries.
- `@static`, `@staticvar`, and `@uses`.
- `@access private`, except where a visibility keyword cannot express it.
- `@link` that points to a function, class, or hook. Use `@see` instead.

### Inline comments

Write a single-line comment with `//` and a multi-line comment with `/*`. Never start a normal comment with `/**`, because the parser reads it as a docblock.

```php
// Allow plugins to change the list.

/*
 * This comment is long enough to span several lines.
 * Each line starts with an aligned asterisk.
 */
```

Only space out the lines you are documenting. Do not reformat unrelated code in the same file.
