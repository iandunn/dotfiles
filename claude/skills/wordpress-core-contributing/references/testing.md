# Testing

TL;DR: Write PHPUnit tests in `tests/phpunit/tests/` with Core's naming, annotations and fixture rules, then run them, PHPCS, the type checks and the JS checks before you hand off a patch.

Sources:

- https://make.wordpress.org/core/handbook/testing/ (2026-05-27)
- https://make.wordpress.org/core/handbook/testing/automated-testing/ (2020-10-10)
- https://make.wordpress.org/core/handbook/testing/automated-testing/phpunit/ (2023-04-20)
- https://make.wordpress.org/core/handbook/testing/automated-testing/writing-phpunit-tests/ (2024-05-09)
- https://make.wordpress.org/core/handbook/testing/automated-testing/phpcs/ (2026-01-07)
- https://make.wordpress.org/core/handbook/testing/automated-testing/qunit/ (2019-06-07)
- https://make.wordpress.org/core/handbook/testing/beta-testing/ (2024-08-12)
- https://make.wordpress.org/core/handbook/testing/user-testing/ (2016-05-18)
- https://make.wordpress.org/core/handbook/testing/user-testing/usability/ (2016-05-12)
- https://make.wordpress.org/core/handbook/testing/write-a-call-for-testing/ (2016-05-18)
- https://make.wordpress.org/core/handbook/references/phpunit-compatibility-and-wordpress-versions/ (2026-08-19)
- https://make.wordpress.org/core/handbook/references/php-compatibility-and-wordpress-versions/ (2026-11-04)

Repo paths below are relative to the `wordpress-develop` checkout root.


## Writing PHPUnit tests

Core uses PHPUnit for PHP and QUnit for JavaScript. A ticket that needs tests carries the `needs-unit-tests` keyword. Add tests with every bug fix you can cover, so the patch proves the fix and guards against a regression.

### Files and classes

Every test lives under `tests/phpunit/tests/`. The folder matches the primary `@group` of the tests inside it.

- Put each test class in its own file. Name the file in camelCase after the function it tests, such as `comment/getCommentClass.php`.
- Build the class name from the path. Replace each `/` with `_` and use TitleCase, so `comment/getCommentClass.php` holds `Tests_Comment_GetCommentClass`.
- Some older folders, such as `rest-api/`, use other file names. Match the sibling files in the folder you add to.
- Extend `WP_UnitTestCase`, or one of the specialised base classes below.
- Test one function or method per class. Group tests in a class when they cover different aspects of that one function, especially when they share fixtures.

### Test methods

PHPUnit runs only methods whose names start with `test_`.

- Write method names in snake_case.
- Describe the expected outcome, ideally with "should", such as `test_should_accept_comment_id()`. A good name lets the reader skip the source when the test fails.
- Never give helpers or hook callbacks the `test_` prefix.

### Annotations

Annotations go in the docblock of the class or the method. Class annotations apply to every method in the class. Never end an annotation with a full stop.

- `@group`: give every class at least one. Add more on methods as needed.
- `@ticket 12345`: add it to every test that addresses a Trac ticket. The suite turns it into a group, so `--group 12345` runs it.
- `@covers`: add one to every test. Use `::function_name` for a function and `Class_Name::method_name` for a method.
- `@requires`: add it when the test needs a PHP version, an extension or a function to pass.
- `@expectedDeprecated function_name`: add it when the test triggers a `_deprecated_*()` notice. The test fails if the notice is missing, and also fails if an unexpected one fires.
- `@expectedIncorrectUsage function_name`: the same rule for `_doing_it_wrong()` notices.
- `@dataProvider data_name`: links a data provider. See below.

### Assertions

Use `assertSame()`, not `assertEquals()`. It checks with `===`. Otherwise use the most specific assertion that fits, such as `assertTrue()`, `assertNull()`, `assertContains()` or `assertStringContainsString()`. Every PHPUnit 9 assertion works on every supported PHPUnit version, because Core loads the PHPUnit Polyfills.

Core adds its own assertions in `tests/phpunit/includes/abstract-testcase.php`. The common ones are listed here.

- `assertWPError()` and `assertNotWPError()`.
- `assertSameSets()` and `assertSameSetsWithIndex()` compare arrays and ignore order.
- `assertEqualSets()` and `assertEqualSetsWithIndex()` also ignore type. Prefer the `Same` versions.
- `assertSameIgnoreEOL()`, `assertDiscardWhitespace()`, `assertEqualHTML()` and `assertEqualFields()`.
- `assertQueryTrue()` checks which `is_*()` conditionals are true after `$this->go_to( $url )`.

Pass a `$message` as the last argument whenever a test has more than one assertion. The message shows on failure and names the check that broke.

### Fixtures and factories

Every test starts with an empty site, so create the posts, users and terms it needs with the factory.

- `self::factory()->post->create( $args )` returns an ID.
- `create_and_get( $args )` returns the object.
- `create_many( $count, $args )` returns IDs and keeps unique fields unique.
- Each factory class in `tests/phpunit/includes/factory/` documents its arguments in `__construct()`.

Create fixtures that every test in a class shares once, in `wpSetUpBeforeClass()`. Creating them in `set_up()` repeats the work before every test and slows the suite.

- Declare it `public static function wpSetUpBeforeClass( WP_UnitTest_Factory $factory )`.
- Use the `$factory` argument. Never call `self::factory()` inside it, because that breaks the factory's unique sequence.
- Store the results in static properties and read them as `self::$post_id`.
- `wpTearDownAfterClass()` exists for cleanup, but the suite usually cleans shared fixtures by itself.

### Set up and tear down

Use the snake_case fixture methods. They keep the tests compatible across PHPUnit versions. Never use the camelCase PHPUnit names.

- `set_up_before_class()` and `tear_down_after_class()` run once per class.
- `set_up()` and `tear_down()` run around every test.
- `assert_pre_conditions()` and `assert_post_conditions()` are also available.

Call `parent::set_up()` on the first line of `set_up()`. Call `parent::tear_down()` on the last line of `tear_down()`. The parent methods reset the database, globals, hooks and registered types.

### What the suite resets for you

The suite resets a lot of state after each test. Rely on that, and handle the rest yourself.

- It resets all actions and filters, so you never need to remove a hook that a test added.
- Use closures for one-off hook callbacks. Declare a closure `static` when it does not use `$this`.
- It resets `$wp`, `$wp_query`, `$post` and similar globals.
- It resets custom post types and taxonomies. Register them again in every test that needs them.
- It does not reset other globals. Save the original value, run the code, and restore the value before you assert. A failed assertion then cannot leak state into later tests.
- Each test runs in a MySQL transaction that rolls back at the end. A statement that causes an implicit commit, such as a schema change, ends that isolation.
- All tests run after `wp_loaded`. Default content is deleted before the run, except the admin user and the Uncategorized term.

### Data providers

Use a data provider instead of copying a test to change only its inputs.

- Name the provider after the test, with `data_` in place of `test_`.
- Declare the provider `public static function`. Core's data providers are all static.
- Return an array of arrays. Each inner array is one data set, passed to the test as arguments.
- Give every data set a descriptive string key, so a failure names the case.

### Embeds

When a test needs a video URL, use these fixed URLs.

- YouTube: `https://www.youtube.com/watch?v=72xdCU__XCk`
- Vimeo: `https://vimeo.com/76979871`

### Example

This example shows the conventions together. The file is `tests/phpunit/tests/formatting/trailingslashit.php`.

```php
<?php

/**
 * @group formatting
 *
 * @covers ::trailingslashit
 */
class Tests_Formatting_Trailingslashit extends WP_UnitTestCase {

	/**
	 * Shared post ID for the tests.
	 *
	 * @var int
	 */
	protected static $post_id;

	public static function wpSetUpBeforeClass( WP_UnitTest_Factory $factory ) {
		self::$post_id = $factory->post->create(
			array(
				'post_name' => 'sample',
			)
		);
	}

	public function set_up() {
		parent::set_up();

		$this->set_permalink_structure( '/%postname%/' );
	}

	/**
	 * @ticket 12345
	 *
	 * @dataProvider data_should_end_with_exactly_one_slash
	 *
	 * @param string $input    The string to pass in.
	 * @param string $expected The expected result.
	 */
	public function test_should_end_with_exactly_one_slash( $input, $expected ) {
		$this->assertSame( $expected, trailingslashit( $input ) );
	}

	/**
	 * Data provider for test_should_end_with_exactly_one_slash().
	 *
	 * @return array[]
	 */
	public static function data_should_end_with_exactly_one_slash() {
		return array(
			'no trailing slash'    => array( 'foo', 'foo/' ),
			'one trailing slash'   => array( 'foo/', 'foo/' ),
			'two trailing slashes' => array( 'foo//', 'foo/' ),
			'trailing backslash'   => array( 'foo\\', 'foo/' ),
		);
	}

	/**
	 * @ticket 12345
	 */
	public function test_should_not_double_the_slash_on_a_permalink() {
		$permalink = get_permalink( self::$post_id );
		$actual    = trailingslashit( $permalink );

		$this->assertStringEndsWith( '/', $permalink, 'The permalink should already end with a slash.' );
		$this->assertSame( $permalink, $actual, 'trailingslashit() should not add a second slash.' );
	}
}
```

### Multisite, AJAX and REST tests

The handbook does not cover these conventions. They come from the base classes and config files in the repo.

Multisite tests use groups that the two configs exclude.

- Tag a multisite-only class or test `@group ms-required`. `phpunit.xml.dist` excludes that group, so it runs only under `tests/phpunit/multisite.xml`.
- Tag a single-site-only test `@group ms-excluded`. `tests/phpunit/multisite.xml` excludes that group.
- Inside a method, `$this->skipWithoutMultisite()` and `$this->skipWithMultisite()` do the same job.
- Multisite classes usually also carry `@group multisite`.

AJAX tests extend `WP_Ajax_UnitTestCase` from `tests/phpunit/includes/testcase-ajax.php` and carry `@group ajax`. Both configs exclude that group by default.

- Set the user with `$this->_setRole( 'administrator' )`.
- Fill `$_POST`, including a nonce from `wp_create_nonce()`.
- Call `$this->_handleAjax( 'action-name' )` inside a `try` block that catches `WPAjaxDieContinueException` or `WPAjaxDieStopException`.
- Read the output from `$this->_last_response`.

REST tests extend `WP_Test_REST_TestCase`. Controller tests extend `WP_Test_REST_Controller_Testcase`. That class requires these methods: `test_register_routes()`, `test_context_param()`, `test_get_items()`, `test_get_item()`, `test_create_item()`, `test_update_item()`, `test_delete_item()`, `test_prepare_item()` and `test_get_item_schema()`.

- Build a request with `new WP_REST_Request( 'GET', '/wp/v2/...' )`.
- Send it with `rest_get_server()->dispatch( $request )`.
- Check errors with `$this->assertErrorResponse( $code, $response, $status )`.

Other groups that `phpunit.xml.dist` excludes by default are `ms-files`, `external-http` and `html-api-web-platform-tests`. Run them with `--group` when your change touches them.


## Running PHPUnit

Core also ships a Docker environment, with commands like `npm run env:start`, `npm run env:install`, `npm run test:php`, and `npm run typecheck:php`. Ian doesn't use Docker, so never run those commands. Run PHPUnit with Composer instead. It needs `wp-tests-config.php`, copied from `wp-tests-config-sample.php` and pointed at a separate database. The suite wipes that database on every run.

### Composer or a PHPUnit PHAR

Install the dependencies with `composer update -W`. Then use `vendor/bin/phpunit` or `composer test --`.

```bash
vendor/bin/phpunit --filter Tests_Formatting_Trailingslashit
vendor/bin/phpunit --filter test_should_end_with_exactly_one_slash
vendor/bin/phpunit --group 12345
vendor/bin/phpunit --group shortcode,17657
vendor/bin/phpunit -c tests/phpunit/multisite.xml
vendor/bin/phpunit -c tests/phpunit/multisite.xml --filter Tests_Multisite_GetSite
composer test -- --group rest-api
```

A global PHPUnit PHAR also needs the PHPUnit Polyfills. Set their path in a `WP_TESTS_PHPUNIT_POLYFILLS_PATH` constant in `wp-tests-config.php`.

### Useful options

These options work with every workflow.

- `--list-groups` lists every group.
- `--verbose` explains skipped and incomplete tests.
- Comma-separate groups to run several at once. Some shells need the list in double quotes.
- `WP_TESTS_SKIP_INSTALL=1 vendor/bin/phpunit --group privacy` skips the install step. Use it only for small groups, never for a full run.
- `npm run grunt phpunit` runs every config, including AJAX, multisite, `ms-files` and `external-http`.
- `npm run grunt watch:phpunit -- --group=privacy` reruns a group on every file save.

Result symbols are `.` for pass, `F` for a failed assertion, `E` for a PHP error, warning or notice, `S` for skipped, `R` for risky and `I` for incomplete. The config treats notices and deprecations as errors, and marks a test with no assertion as risky.

### PHP and PHPUnit versions

Core supports a range of PHP versions, and each PHP version runs the PHPUnit version that fits it. The PHPUnit Polyfills let one test suite run on all of them. Do not hard-code a version in tests or in advice. Read the current values from these sources.

- `composer.json` holds the minimum PHP version and the Polyfills version.
- The `trunk` copy of `.version-support-php.json` lists the PHP versions that each WordPress branch supports, under keys like `6-8`. Older branches don't have the file, so read it with `git show <upstream remote>/trunk:.version-support-php.json`. `<upstream remote>` is the remote for `WordPress/wordpress-develop`, as `patches-and-pull-requests.md` describes.
- Keep code and tests on a branch within the lowest PHP version listed under that branch's key.
- The two handbook reference pages under Sources hold the current PHP and PHPUnit matrices.

Use `@requires` or a skip for a test that only works on some PHP versions or extensions.


## Coding standards and linting

Run PHPCS on every PHP file you change, including tests. The ruleset in `phpcs.xml.dist` applies `WordPress-Core`. It relaxes some rules under `tests/phpunit/`, including the file-name rules.

```bash
vendor/bin/phpcs src/wp-includes/formatting.php tests/phpunit/tests/formatting/trailingslashit.php
composer lint:errors
composer format src/wp-includes/formatting.php
composer compat
```

- `vendor/bin/phpcs <files>` gives per-line output for the files you name. Use it instead of `composer lint <files>`, which prints only a summary.
- `composer lint` runs PHPCS. With no paths, it scans the whole repo.
- `composer lint:errors` hides warnings.
- `composer format` runs PHPCBF to fix what it can.
- `composer compat` checks PHP version compatibility against `phpcompat.xml.dist`.
- `npm run grunt lint:php` and `npm run grunt format:php` run the same tools on changed files only.

For JavaScript, run `npm run grunt jshint:corejs` and `npm run lint:jsdoc`. `npm run grunt precommit` runs the build, lint and test tasks that match the changed file types.

Run the type checks too. Trunk CI runs PHPStan on PHP and a TypeScript check on JavaScript.

```bash
composer phpstan
npm run typecheck:js
```

- Use `composer phpstan`, not `npm run typecheck:php`, which runs PHPStan in Docker.
- `npm run typecheck:js` runs `tsc` on the files that `tsconfig.json` lists.
- When a change fixes an error that a PHPStan baseline records, update the baseline in the same patch. Run `composer phpstan:fix`.
- `composer phpstan:baselines` regenerates the baselines. Use it only as a last resort for an error that can't be fixed yet.
- The `wp-phpstan` skill covers PHPStan in more depth.


## QUnit and other JavaScript tests

Core's QUnit tests live in `tests/qunit/`. They are much more limited than the PHPUnit suite.

- `npm run grunt qunit:compiled` builds the code and runs QUnit headless against both source and built scripts.
- To debug in a browser, open `tests/qunit/index.html` through the local site URL or as a `file://` path.
- `npm run test` runs QUnit and every PHPUnit config.
- `npm run test:e2e` runs the Playwright end-to-end tests in `tests/e2e/`.


## Beta testing

Beta testers run pre-release builds and report what breaks. Point testers at these routes.

- Install the WordPress Beta Tester plugin. Choose "Bleeding edge nightlies" for the next major release, or "Point release nightlies" for the next minor one. The "Beta/RC" option moves to the next tagged beta or RC.
- Or run `wp core update --version=trunk`.
- Report bugs on Trac, or in the Alpha/Beta support forum.
- To roll back, click "Re-install Now" on Dashboard > Updates.


## User testing and calls for testing

User testing checks whether a feature or patch does its job for real users. Reset the test site between sessions.

- Walk through the feature yourself first and note each step. Early in design, note open questions. Late in development, look only for blockers.
- Write tasks as realistic scenarios. Do not name the UI labels, and ask what people do, not what they think.
- Ask testers to think aloud, and do not lead them or answer questions.
- Open a report with the top five bugs and pain points. Follow with notes, then personal suggestions labelled as personal.

A call for testing on make/core states these things.

- A short explanation of the feature or change.
- A short list of specific testing steps.
- Known issues, if any.
- How to give feedback.
- The date testing ends.

Afterward, thank the testers and reply to feedback. Do not promise specific fixes in the replies.
