#!/usr/bin/env python3
"""
Tests for file-command-permissions.py.
Run with: python3 test-file-command-permissions.py
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / 'file-command-permissions.py'
ALLOW = 'allow'
ASK = 'ask'
DENY = 'deny'


def run(command, cwd=None, env=None):
    """Run the hook with a command string, return (stdout, returncode)."""
    payload = {'tool_input': {'command': command}}
    if cwd is not None:
        payload['cwd'] = cwd
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout.strip(), result.returncode


def decision(stdout):
    """Parse the permissionDecision from hook output, or None if no output."""
    if not stdout:
        return None
    return json.loads(stdout)['hookSpecificOutput']['permissionDecision']


class WorktreeRemoveTest(unittest.TestCase):

    def assertDecision(self, expected, command):
        out, code = run(command)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_plain_remove_allowed(self):
        self.assertDecision(ALLOW, 'git worktree remove .worktrees/feature')

    def test_absolute_path_allowed(self):
        self.assertDecision(ALLOW, 'git worktree remove /Users/x/repo/.worktrees/feature')

    def test_extra_whitespace_allowed(self):
        self.assertDecision(ALLOW, 'git  worktree   remove  .worktrees/feature')

    def test_long_force_asks(self):
        self.assertDecision(ASK, 'git worktree remove --force .worktrees/feature')

    def test_short_force_asks(self):
        self.assertDecision(ASK, 'git worktree remove -f .worktrees/feature')

    def test_force_after_path_asks(self):
        self.assertDecision(ASK, 'git worktree remove .worktrees/feature --force')

    def test_doubled_force_asks(self):
        self.assertDecision(ASK, 'git worktree remove -f -f .worktrees/feature')

    def test_clustered_force_asks(self):
        """Short-flag clusters must be inspected, not compared whole."""
        self.assertDecision(ASK, 'git worktree remove -vf .worktrees/feature')

    def test_unbalanced_quotes_ask(self):
        """An unparseable command must fall back to a prompt, never an allow."""
        self.assertDecision(ASK, 'git worktree remove "unclosed')

    def test_force_inside_path_is_not_a_flag(self):
        """A path merely containing 'force' is not a force flag."""
        self.assertDecision(ALLOW, 'git worktree remove .worktrees/force-refactor')

    def test_worktree_add_not_gated(self):
        """Only `remove` is handled here; `add` falls through to settings rules."""
        out, code = run('git worktree add -b x .worktrees/x')
        self.assertEqual(code, 0)
        self.assertIsNone(decision(out))

    def test_worktree_list_allowed(self):
        out, code = run('git worktree list')
        self.assertEqual(code, 0)
        self.assertEqual(decision(out), ALLOW)


class CpTest(unittest.TestCase):
    """The cwd-based gate: allowed only inside a linked worktree."""

    def test_cp_in_main_checkout_asks(self):
        out, _ = run('cp a b', cwd=str(Path(__file__).parent))
        self.assertEqual(decision(out), ASK)

    def test_cp_outside_repo_asks(self):
        out, _ = run('cp a b', cwd='/tmp')
        self.assertEqual(decision(out), ASK)

    def test_unrelated_command_not_gated(self):
        out, code = run('ls -la')
        self.assertEqual(code, 0)
        self.assertIsNone(decision(out))

    def test_npm_install_no_longer_gated(self):
        """npm install stays on its settings.json ask rule, not this hook."""
        out, code = run('npm install lodash', cwd='/tmp')
        self.assertEqual(code, 0)
        self.assertIsNone(decision(out))


def fixture_temp_dir(prefix):
    """A temp directory for repository fixtures, outside the folders a sandboxed command can write.

    The hook asks about any repository under those folders, because a sandboxed command can plant
    a `.git` there, so a fixture repository under the OS temp directory would ask for every
    command. `/var/tmp` is outside them, and outside any repository, which some fixtures rely on.
    """
    return tempfile.mkdtemp(prefix=prefix, dir='/var/tmp')


def git(cwd, *args):
    subprocess.run(
        ['git', '-c', 'commit.gpgsign=false', *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    )


class LinkedWorktreeTest(unittest.TestCase):
    """Exercises the allow paths against real linked worktrees, not stubs."""

    @classmethod
    def setUpClass(cls):
        cls.temp = fixture_temp_dir('worktree-hook-test-')
        cls.main_tree = os.path.join(cls.temp, 'repo')
        cls.worktree = os.path.join(cls.main_tree, '.claude', 'worktrees', 'feature')
        cls.rogue_worktree = os.path.join(cls.temp, 'rogue')
        cls.outside = os.path.join(cls.temp, 'outside.txt')

        os.makedirs(cls.main_tree)
        Path(cls.outside).write_text('not ours\n')
        git(cls.main_tree, 'init', '-b', 'main')
        git(cls.main_tree, 'config', 'user.email', 'test@example.com')
        git(cls.main_tree, 'config', 'user.name', 'Test')
        Path(cls.main_tree, 'tracked.txt').write_text('hello\n')
        git(cls.main_tree, 'add', 'tracked.txt')
        git(cls.main_tree, 'commit', '-m', 'initial')
        os.makedirs(os.path.dirname(cls.worktree))
        git(cls.main_tree, 'worktree', 'add', cls.worktree, '-b', 'feature')
        # A linked worktree OUTSIDE .claude/worktrees/, like one made by hand.
        git(cls.main_tree, 'worktree', 'add', cls.rogue_worktree, '-b', 'rogue')

        Path(cls.worktree, 'a.log').write_text('tracked log\n')
        os.symlink(cls.outside, os.path.join(cls.worktree, 'link-out'))
        git(cls.worktree, 'add', 'a.log', 'link-out')
        Path(cls.worktree, 'untracked-scratch.txt').write_text('only copy\n')
        Path(cls.worktree, 'b.tmp').write_text('untracked\n')
        os.symlink(cls.temp, os.path.join(cls.worktree, 'dir-out'))

        os.mkdir(os.path.join(cls.main_tree, 'sub-fixture'))
        Path(cls.main_tree, 'sub-fixture', 'fixture.txt').write_text('lives in main\n')

        os.mkdir(os.path.join(cls.worktree, 'sub'))
        Path(cls.worktree, 'sub', 'collide.txt').write_text('untracked, in the way\n')
        Path(cls.worktree, 'collide.txt').write_text('wants to land on the above\n')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertInWorktree(self, expected, command):
        out, code = run(command, cwd=self.worktree)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def assertInMainTree(self, expected, command):
        out, code = run(command, cwd=self.main_tree)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def assertInRogueWorktree(self, expected, command):
        out, code = run(command, cwd=self.rogue_worktree)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_cp_in_worktree_allowed(self):
        self.assertInWorktree(ALLOW, 'cp tracked.txt copy.txt')

    def test_git_add_in_worktree_allowed(self):
        self.assertInWorktree(ALLOW, 'git add tracked.txt')

    def test_git_commit_in_worktree_allowed(self):
        self.assertInWorktree(ALLOW, 'git commit -m "wip"')

    def test_git_add_of_named_files_in_main_tree_left_to_classifier(self):
        """The autoMode soft_deny rule decides whether the user asked for it."""
        self.assertInMainTree(None, 'git add tracked.txt')

    def test_git_add_all_of_named_files_in_main_tree_left_to_classifier(self):
        self.assertInMainTree(None, 'git add -A tracked.txt')

    def test_git_commit_in_main_tree_left_to_classifier(self):
        self.assertInMainTree(None, 'git commit -m "wip"')

    def test_git_commit_with_amend_in_main_tree_left_to_classifier(self):
        """`--amend` starts with `--a` but is not `--all`."""
        self.assertInMainTree(None, 'git commit --amend -m "wip"')

    def test_git_commit_fixup_of_named_files_in_main_tree_left_to_classifier(self):
        """The commit a fixup or squash targets is its value, not a pathspec."""
        for command in ('git commit --fixup=abc123 tracked.txt',
                        'git commit --fixup abc123 tracked.txt',
                        'git commit --squash=abc123 -m x tracked.txt',
                        'git commit --squash abc123 -m x tracked.txt',
                        'git commit --fixup=amend:abc123 tracked.txt'):
            self.assertInMainTree(None, command)

    def test_git_commit_fixup_of_whole_tree_in_main_tree_asks(self):
        for command in ('git commit --fixup=abc123 .', 'git commit --fixup abc123 .',
                        'git commit --squash abc123 .'):
            self.assertInMainTree(ASK, command)

    def test_git_commit_message_containing_a_left_to_classifier(self):
        """Letters after `-m` in a cluster are its value, not more flags."""
        self.assertInMainTree(None, 'git commit -mall')

    def test_git_add_whole_tree_in_main_tree_asks(self):
        """Staging everything would sweep in other sessions' uncommitted work."""
        for command in ('git add -A', 'git add --all', 'git add -u', 'git add .',
                        'git add -- .', 'git add :/'):
            self.assertInMainTree(ASK, command)

    def test_git_commit_whole_tree_in_main_tree_asks(self):
        for command in ('git commit -a -m x', 'git commit -am x', 'git commit --all -m x',
                        'git commit -m x .', 'git commit -m x -- .'):
            self.assertInMainTree(ASK, command)

    def test_git_add_whole_tree_in_worktree_allowed(self):
        """A worktree holds only this session's work, so there is nothing to sweep in."""
        self.assertInWorktree(ALLOW, 'git add -A')

    def test_git_add_retargeted_at_main_tree_left_to_classifier(self):
        """-C into the main checkout is judged as if typed there, not as the worktree cwd."""
        self.assertInWorktree(None, f'git -C {self.main_tree} add tracked.txt')

    def test_git_whole_tree_add_retargeted_at_main_tree_asks(self):
        self.assertInWorktree(ASK, f'git -C {self.main_tree} add -A')

    def test_git_commit_aimed_at_worktree_with_dash_c_allowed(self):
        self.assertInMainTree(ALLOW, f"git -C {self.worktree} commit -m 'wip'")

    def test_git_add_with_two_dash_c_asks(self):
        """Each -C resolves relative to the last, so the hook does not try to follow them."""
        self.assertInMainTree(ASK, f'git -C {self.worktree} -C . add tracked.txt')

    def test_git_push_asks_everywhere(self):
        self.assertInWorktree(ASK, 'git push')
        self.assertInMainTree(ASK, 'git push origin main')
        self.assertInMainTree(ASK, f'git -C {self.worktree} push')

    def test_git_staging_spellings_off_the_safe_list_ask(self):
        """Clusters, abbreviations, and pathspec files all stage the whole tree."""
        for command in ('git add -Av', 'git add -vA', 'git add -fu', 'git add --al',
                        'git add --upd', 'git add --pathspec-from-file=specs.txt',
                        'git commit -m x --pathspec-from-file=specs.txt',
                        'git commit -n -m x'):
            self.assertInMainTree(ASK, command)

    def test_git_staging_pathspecs_covering_the_root_ask(self):
        for command in ('git add ./*', 'git add **', 'git add "?*"', "git add ':(top)'",
                        'git add -- ./.', f'git add {self.main_tree}', 'git add sub-fixture/..',
                        'git add ~/x', 'git commit -m x ./*', f'git commit -m x {self.main_tree}'):
            self.assertInMainTree(ASK, command)

    def test_git_add_parent_from_subdirectory_asks(self):
        out, _ = run('git add ..', cwd=os.path.join(self.main_tree, 'sub-fixture'))
        self.assertEqual(decision(out), ASK)

    def test_git_add_directory_asks(self):
        """A directory takes every change under it, other sessions' included."""
        self.assertInMainTree(ASK, 'git add sub-fixture')
        self.assertInMainTree(ASK, 'git commit -m x sub-fixture/')
        out, _ = run('git add .', cwd=os.path.join(self.main_tree, 'sub-fixture'))
        self.assertEqual(decision(out), ASK)

    def test_brace_expansion_asks(self):
        """Bash expands the braces after the hook reads the line."""
        for command in ('git {push,origin,main}', 'git {add,-A}', 'git add {sub-fixture,.}',
                        'git add ./{,}', 'git commit -m x {a..c}', "git add {'x y',.}"):
            self.assertInMainTree(ASK, command)

    def test_reflog_braces_are_not_expansion(self):
        for command in ('git show HEAD@{0}', 'git diff @{upstream}...HEAD',
                        'git log HEAD@{1}..HEAD', 'git log @{u}..'):
            self.assertInMainTree(ALLOW, command)

    def test_quoted_braces_are_not_expansion(self):
        self.assertInMainTree(None, "git commit -m 'Hooks: {a,b}'")

    def test_git_add_of_directory_deleted_from_disk_asks(self):
        """The index still lists its files, so staging it stages every removal under it."""
        os.makedirs(os.path.join(self.main_tree, 'gone'))
        Path(self.main_tree, 'gone', 'file.txt').write_text('tracked\n')
        git(self.main_tree, 'add', 'gone/file.txt')
        shutil.rmtree(os.path.join(self.main_tree, 'gone'))
        self.assertInMainTree(ASK, 'git add gone')
        self.assertInMainTree(ASK, 'git commit -m x gone/')

    def test_dash_c_ahead_of_a_settings_gated_subcommand_asks(self):
        """A `-C` defeats prefix rules like `Bash(git clean*)`, so the hook asks for them."""
        for command in ('git -C . clean -fdx', 'git -C . reset --hard',
                        'git -C . checkout -- .', 'git -C . branch -D main',
                        f'git -C . worktree remove --force {self.worktree}',
                        'command git clean -fdx', 'command git reset --hard',
                        'command git config core.hooksPath /tmp'):
            self.assertInMainTree(ASK, command)

    def test_publishing_subcommands_ask(self):
        for command in ('git send-email --to x@example.test HEAD~1', 'git svn fetch',
                        'git lfs push origin main', 'git p4 submit', 'git daemon --export-all',
                        'git imap-send', 'git instaweb'):
            self.assertInMainTree(ASK, command)

    def test_git_svn_writes_denied(self):
        for command in ('git svn dcommit', 'git -C . svn dcommit', 'git -c x=y svn set-tree x',
                        'git --no-pager svn tag 6.9.1', 'command git svn branch x',
                        'git svn --dry-run commit-diff a b'):
            self.assertInMainTree(DENY, command)

    def test_push_plumbing_asks(self):
        for command in ('git send-pack --all git@github.com:x/y.git',
                        'git http-push https://example.test/x.git main',
                        'git subtree push --prefix=sub origin main'):
            self.assertInMainTree(ASK, command)

    def test_git_staging_safe_spellings_left_to_classifier(self):
        for command in ('git add -v tracked.txt', 'git add -A tracked.txt',
                        'git add -- sub-fixture/fixture.txt',
                        "git commit -m 'Hooks: fix' tracked.txt",
                        'git commit --message=x', 'git commit --message x',
                        "git commit --message '-a fix'", 'git commit -S -m x',
                        'git commit --gpg-sign=ABC -m x', 'git commit -qm x'):
            self.assertInMainTree(None, command)

    def test_git_config_alias_asks(self):
        """`-c alias.p=push` turns any name into push."""
        self.assertInMainTree(ASK, 'git -c alias.p=push p origin main')

    def test_git_configured_alias_asks(self):
        git(self.main_tree, 'config', 'alias.pushnv', 'push --no-verify')
        self.assertInMainTree(ASK, 'git pushnv')

    def test_git_version_not_gated(self):
        self.assertInMainTree(None, 'git --version')

    def test_git_commit_retargeted_with_git_dir_asks(self):
        self.assertInWorktree(ASK, f'git --git-dir={self.main_tree}/.git commit -m x')

    def test_git_commit_with_config_override_asks(self):
        self.assertInWorktree(ASK, 'git -c core.hooksPath=/tmp/evil commit -m x')

    def test_git_commit_tree_not_gated(self):
        """`commit-tree` is a different subcommand and must not match `commit`."""
        out, code = run('git commit-tree abc123', cwd=self.worktree)
        self.assertEqual(code, 0)
        self.assertIsNone(decision(out))

    def test_git_status_allowed(self):
        self.assertInWorktree(ALLOW, 'git status')

    def test_rm_relative_tracked_file_allowed(self):
        self.assertInWorktree(ALLOW, 'rm tracked.txt')

    def test_rm_absolute_tracked_file_allowed(self):
        self.assertInWorktree(ALLOW, f'rm {self.worktree}/tracked.txt')

    def test_rm_glob_of_tracked_files_allowed(self):
        """The hook expands the glob itself and checks every match."""
        self.assertInWorktree(ALLOW, 'rm *.log')

    def test_rm_after_double_dash_allowed(self):
        self.assertInWorktree(ALLOW, 'rm -- tracked.txt')

    def test_rm_with_command_prefix_allowed(self):
        """CLAUDE.md uses `command rm` to bypass the `rm -i` alias."""
        self.assertInWorktree(ALLOW, 'command rm tracked.txt')

    def test_rm_tracked_symlink_allowed(self):
        """Deleting a link removes the link, not its target, so containment holds."""
        self.assertInWorktree(ALLOW, 'rm link-out')

    def test_rm_untracked_file_asks(self):
        """An untracked file is the only copy of that work; git cannot restore it."""
        self.assertInWorktree(ASK, 'rm untracked-scratch.txt')

    def test_rm_glob_matching_untracked_asks(self):
        self.assertInWorktree(ASK, 'rm *.tmp')

    def test_rm_glob_matching_nothing_asks(self):
        """bash passes an unmatched pattern through literally, so the hook cannot verify it."""
        self.assertInWorktree(ASK, 'rm *.nope')

    def test_rm_mixed_tracked_and_untracked_asks(self):
        self.assertInWorktree(ASK, 'rm tracked.txt untracked-scratch.txt')

    def test_rm_in_main_tree_asks(self):
        self.assertInMainTree(ASK, 'rm tracked.txt')

    def test_rm_in_rogue_worktree_asks(self):
        """Linked worktrees outside .claude/worktrees/ are not sanctioned."""
        self.assertInRogueWorktree(ASK, 'rm tracked.txt')

    def test_git_add_in_rogue_worktree_left_to_classifier(self):
        """Linked worktrees outside .claude/worktrees/ get the main checkout's treatment."""
        self.assertInRogueWorktree(None, 'git add tracked.txt')
        self.assertInRogueWorktree(ASK, 'git add -A')

    def test_cp_in_rogue_worktree_asks(self):
        self.assertInRogueWorktree(ASK, 'cp tracked.txt copy.txt')

    def test_rm_parent_traversal_asks(self):
        self.assertInWorktree(ASK, 'rm ../outside.txt')

    def test_rm_absolute_path_outside_asks(self):
        self.assertInWorktree(ASK, f'rm {self.outside}')

    def test_rm_through_symlinked_directory_asks(self):
        """A contained-looking parent that is a link out must not pass."""
        self.assertInWorktree(ASK, 'rm dir-out/outside.txt')

    def test_rm_recursive_asks(self):
        self.assertInWorktree(ASK, 'rm -rf subdir')

    def test_rm_empty_dir_flag_asks(self):
        """`rm -d` is `rmdir`, which settings.json denies outright."""
        self.assertInWorktree(ASK, 'rm -d subdir')

    def test_rm_command_substitution_asks(self):
        self.assertInWorktree(ASK, 'rm $(cat targets.txt)')

    def test_rm_tilde_expansion_asks(self):
        self.assertInWorktree(ASK, 'rm ~/inside.txt')

    def test_rm_without_operands_asks(self):
        self.assertInWorktree(ASK, 'rm -f')

    def test_rm_unbalanced_quotes_asks(self):
        self.assertInWorktree(ASK, 'rm "unclosed')

    def test_mv_rename_tracked_allowed(self):
        self.assertInWorktree(ALLOW, 'mv tracked.txt renamed.txt')

    def test_mv_untracked_source_allowed(self):
        """Moving relocates content rather than destroying it; sources need no tracking."""
        self.assertInWorktree(ALLOW, 'mv untracked-scratch.txt scratch-renamed.txt')

    def test_mv_overwriting_tracked_dest_allowed(self):
        self.assertInWorktree(ALLOW, 'mv a.log tracked.txt')

    def test_mv_overwriting_untracked_dest_asks(self):
        """The destination is the only copy of something; replacing it silently loses it."""
        self.assertInWorktree(ASK, 'mv tracked.txt untracked-scratch.txt')

    def test_mv_into_directory_allowed(self):
        self.assertInWorktree(ALLOW, 'mv tracked.txt sub/')

    def test_mv_into_directory_with_untracked_collision_asks(self):
        self.assertInWorktree(ASK, 'mv collide.txt sub/')

    def test_mv_into_symlinked_out_directory_asks(self):
        """A contained-looking dir that resolves outside would carry the file out."""
        self.assertInWorktree(ASK, 'mv tracked.txt dir-out/')

    def test_mv_source_outside_asks(self):
        self.assertInWorktree(ASK, f'mv {self.outside} pulled-in.txt')

    def test_mv_dest_outside_asks(self):
        self.assertInWorktree(ASK, f'mv tracked.txt {self.temp}/escaped.txt')

    def test_mv_target_directory_flag_asks(self):
        """GNU -t moves the destination into a flag and defeats the last-operand rule."""
        self.assertInWorktree(ASK, 'mv -t sub tracked.txt')

    def test_mv_glob_sources_allowed(self):
        self.assertInWorktree(ALLOW, 'mv *.log sub/')

    def test_mv_glob_matching_nothing_asks(self):
        self.assertInWorktree(ASK, 'mv *.nope sub/')

    def test_mv_single_operand_asks(self):
        self.assertInWorktree(ASK, 'mv tracked.txt')

    def test_mv_multiple_sources_to_file_dest_asks(self):
        self.assertInWorktree(ASK, 'mv tracked.txt a.log combined.txt')

    def test_mv_with_command_prefix_allowed(self):
        self.assertInWorktree(ALLOW, 'command mv tracked.txt renamed-again.txt')

    def test_mv_in_main_tree_asks(self):
        self.assertInMainTree(ASK, 'mv tracked.txt elsewhere.txt')

    def test_mv_in_rogue_worktree_asks(self):
        self.assertInRogueWorktree(ASK, 'mv tracked.txt elsewhere.txt')

    def test_cp_overwriting_untracked_dest_asks(self):
        self.assertInWorktree(ASK, 'cp tracked.txt untracked-scratch.txt')

    def test_cp_overwriting_tracked_dest_allowed(self):
        """Sources are only read, so an untracked source is fine; the dest is recoverable."""
        self.assertInWorktree(ALLOW, 'cp untracked-scratch.txt tracked.txt')

    def test_cp_into_directory_allowed(self):
        self.assertInWorktree(ALLOW, 'cp tracked.txt sub/')

    def test_cp_into_directory_with_untracked_collision_asks(self):
        self.assertInWorktree(ASK, 'cp collide.txt sub/')

    def test_cp_into_symlinked_out_directory_asks(self):
        self.assertInWorktree(ASK, 'cp tracked.txt dir-out/')

    def test_cp_source_outside_allowed(self):
        """cp only reads its sources, so pulling a fixture in from elsewhere is safe."""
        self.assertInWorktree(ALLOW, f'cp {self.outside} pulled-in.txt')

    def test_cp_recursive_from_main_tree_into_worktree_allowed(self):
        self.assertInWorktree(ALLOW, f'cp -R {self.main_tree}/sub-fixture sub-fixture')

    def test_cp_source_outside_onto_untracked_dest_asks(self):
        """A free source still cannot land on the only copy of something."""
        self.assertInWorktree(ASK, f'cp {self.outside} untracked-scratch.txt')

    def test_cp_dest_outside_asks(self):
        self.assertInWorktree(ASK, f'cp tracked.txt {self.temp}/escaped.txt')

    def test_cp_recursive_to_fresh_dest_allowed(self):
        """Nothing exists at the landing, so nothing can be replaced, however deep."""
        self.assertInWorktree(ALLOW, 'cp -R sub sub-copy')

    def test_cp_recursive_onto_existing_landing_asks(self):
        self.assertInWorktree(ASK, 'cp -R a.log tracked.txt')

    def test_cp_glob_sources_allowed(self):
        self.assertInWorktree(ALLOW, 'cp *.log sub/')

    def test_cp_long_flag_asks(self):
        self.assertInWorktree(ASK, 'cp --recursive sub sub-copy')

    def test_chained_git_commit_denied(self):
        """An allow spans the whole line, so a chain has to be split into separate calls."""
        self.assertInWorktree(DENY, 'git commit -m "x" && git push')

    def test_chained_cp_denied(self):
        self.assertInWorktree(DENY, 'cp a.log b.log; ls')

    def test_redirected_rm_asks(self):
        self.assertInWorktree(ASK, 'rm tracked.txt > out.txt')

    def test_chained_worktree_remove_denied(self):
        self.assertInWorktree(DENY, 'git worktree remove .claude/worktrees/feature && echo done')

    def test_dollar_in_commit_message_asks(self):
        self.assertInWorktree(ASK, 'git commit -m "costs $5"')

    def test_multi_paragraph_commit_message_allowed(self):
        """Newlines inside the -m argument are one quoted string, not a second command."""
        self.assertInWorktree(
            ALLOW,
            'git commit -m "Docs: Correct the quality\n\nThe pipeline writes at 95, not 92."',
        )

    def test_newline_outside_quotes_denied(self):
        self.assertInWorktree(DENY, 'git add a.log\ngit push')

    def test_semicolon_inside_quotes_allowed(self):
        self.assertInWorktree(ALLOW, 'git commit -m "Hooks: Fix the guard; it scanned raw text"')

    def test_redirect_inside_quotes_allowed(self):
        self.assertInWorktree(ALLOW, 'git commit -m "Hooks: Prefer > over >> when truncating"')

    def test_backtick_inside_single_quotes_allowed(self):
        """The commit convention backticks code references, so single quotes must carry them."""
        self.assertInWorktree(ALLOW, "git commit -m 'Hooks: Rewrite `has_shell_operators`'")

    def test_dollar_inside_single_quotes_allowed(self):
        self.assertInWorktree(ALLOW, "git commit -m 'Costs $5 to run'")

    def test_backtick_inside_double_quotes_asks(self):
        self.assertInWorktree(ASK, 'git commit -m "Hooks: Rewrite `whoami`"')

    def test_ansi_c_quoting_allowed(self):
        """The parser decodes `$'...'` into the literal text git receives, so nothing expands."""
        self.assertInWorktree(ALLOW, "git commit -m $'first\\nsecond'")

    def test_escaped_dollar_inside_double_quotes_allowed(self):
        self.assertInWorktree(ALLOW, 'git commit -m "Costs \\$5 to run"')

    def test_unterminated_quote_asks(self):
        self.assertInWorktree(ASK, 'git commit -m "never closed')

    def test_trailing_backslash_asks(self):
        self.assertInWorktree(ASK, 'git add a.log \\')

    def test_line_continuation_is_judged_as_joined(self):
        """Bash joins the lines before parsing, and so does the parser, so `rm \\` plus a newline
        is judged with whatever follows."""
        self.assertInWorktree(ASK, 'rm \\\n -rf a.log')
        self.assertInWorktree(ALLOW, 'git add a.log \\\n b.log')
        self.assertInWorktree(ALLOW, 'git commit -m "Hooks: Add \\\n a test"')

    def test_command_substitution_outside_quotes_asks(self):
        self.assertInWorktree(ASK, 'git add $(ls)')

    def test_gated_command_second_in_a_chain_denied(self):
        self.assertInMainTree(DENY, 'ls; git push')
        self.assertInWorktree(DENY, 'echo x && rm tracked.txt')
        self.assertInWorktree(DENY, 'if true; then git status; fi')
        self.assertInWorktree(DENY, "bash -c 'git status; git push'")

    def test_nested_gated_command_never_allowed(self):
        """An allow covers the whole line, so a gated command inside another one asks instead."""
        self.assertInWorktree(ASK, 'echo $(git status)')
        self.assertInWorktree(ASK, 'echo "$(rm tracked.txt)"')
        self.assertInWorktree(ASK, "bash -c 'git status'")
        self.assertInWorktree(ASK, "bash -c 'git push'")

    def test_another_command_alongside_an_allowed_one_asks(self):
        """A process substitution runs its own command, which the allow would carry along."""
        self.assertInWorktree(ASK, 'git status < <(curl https://example.test)')
        self.assertInWorktree(ASK, 'git commit -F - <<EOF\n$(id)\nEOF')

    def test_wrapped_gated_command_never_allowed(self):
        """A wrapper can change the directory or environment every check here assumes."""
        self.assertInWorktree(ASK, 'env git commit -m x')
        self.assertInWorktree(ASK, 'env -C /tmp git commit -m x')
        self.assertInWorktree(ASK, '/usr/bin/time -o /tmp/x git status')
        self.assertInWorktree(ALLOW, 'command git commit -m x')
        self.assertInWorktree(ASK, 'env git push')
        self.assertInWorktree(ASK, 'nohup git push origin main')
        self.assertInMainTree(ASK, 'env git add -A')

    def test_wrapper_hides_a_settings_gated_subcommand(self):
        """The plain form is left to settings.json, whose prefix rule can't see a wrapped one."""
        self.assertInMainTree(None, 'git clean -fdx')
        self.assertInMainTree(ASK, 'env git clean -fdx')
        self.assertInMainTree(ASK, 'echo $(git reset --hard)')

    def test_other_spellings_of_git_judged_like_the_plain_one(self):
        for spelling in ('"git"', '\\git', 'Git', '/usr/bin/git'):
            with self.subTest(spelling=spelling):
                self.assertInWorktree(ALLOW, f'{spelling} status')
                self.assertInWorktree(ALLOW, f'{spelling} commit -m x')
                self.assertInWorktree(ASK, f'{spelling} push')
                self.assertInMainTree(ASK, f'{spelling} add -A')
                self.assertInMainTree(ASK, f'{spelling} clean -fdx')

    def test_keyword_ahead_of_a_settings_gated_subcommand_asks(self):
        self.assertInMainTree(ASK, 'time git clean -fdx')
        self.assertInMainTree(ASK, '! git clean -fdx')

    def test_opaque_wrapper_around_a_gated_program_asks(self):
        """If `$FLAGS` is empty, bash runs `env git push`."""
        self.assertInMainTree(ASK, 'env $FLAGS git push')
        self.assertInMainTree(ASK, 'nice $N rm -rf x')
        self.assertInMainTree(None, '$EDITOR file')

    def test_unknown_path_to_a_gated_program_never_allowed(self):
        """`./git` or `/tmp/git` can be any program, so the real binary's allow doesn't carry."""
        for spelling in ('./git', '/tmp/git', '~/bin/git', 'sub/git'):
            with self.subTest(spelling=spelling):
                self.assertInWorktree(ASK, f'{spelling} status')
        self.assertInWorktree(ASK, './rm tracked.txt')
        self.assertInWorktree(ALLOW, '/bin/rm tracked.txt')

    def test_git_dash_program_never_allowed(self):
        """A `git-<name>` program on PATH isn't git, whatever subcommand its name spells."""
        for spelling in ('git-status', './git-status', '/tmp/git-status', 'git-checkout main'):
            with self.subTest(spelling=spelling):
                self.assertInWorktree(ASK, spelling)

    def test_environment_assignment_asks(self):
        self.assertInWorktree(ASK, 'FOO=1 git status')
        self.assertInWorktree(ASK, 'env FOO=1 git status')
        self.assertInWorktree(ASK, 'FOO=1 rm tracked.txt')

    def test_runtime_arguments_ask(self):
        self.assertInWorktree(ASK, 'xargs rm')
        self.assertInWorktree(ASK, 'find . -name "*.log" -exec rm {} \\;')

    def test_brace_group_with_a_quoted_brace_asks(self):
        """`{sub"}",.}` expands to `sub}` and `.`, so the quoted brace must not end the group."""
        self.assertInMainTree(ASK, 'git add {sub"}",.}')

    def test_line_without_a_gated_command_is_silent(self):
        for command in ('ls -la', 'mkdir -p x', 'echo git push', 'which git', 'ls; pwd',
                        'command -v rm'):
            with self.subTest(command=command):
                self.assertInWorktree(None, command)

    def test_unparseable_line_asks(self):
        """A line bash can't parse could hide a gated command anywhere in it."""
        self.assertInWorktree(ASK, "ls 'unterminated")
        self.assertInWorktree(ASK, 'if true; then')

    def test_worktree_remove_with_dash_c_judged_like_the_plain_one(self):
        self.assertInMainTree(ALLOW, f'git -C {self.main_tree} worktree remove .claude/worktrees/x')
        self.assertInWorktree(ALLOW, f'git -C {self.main_tree} worktree remove {self.worktree}')
        self.assertInMainTree(ASK, f'git -C {self.main_tree} worktree remove -f {self.worktree}')


class BranchDeleteTest(unittest.TestCase):
    """Deleting a worktree branch is allowed only when HEAD already holds its content."""

    @classmethod
    def setUpClass(cls):
        cls.temp = fixture_temp_dir('branch-delete-test-')
        cls.repo = os.path.join(cls.temp, 'repo')
        os.makedirs(cls.repo)
        git(cls.repo, 'init', '-b', 'main')
        git(cls.repo, 'config', 'user.email', 'test@example.com')
        git(cls.repo, 'config', 'user.name', 'Test')
        Path(cls.repo, 'base.txt').write_text('base\n')
        git(cls.repo, 'add', 'base.txt')
        git(cls.repo, 'commit', '-m', 'initial')

        # A branch whose two commits `go` collapsed into one differently-shaped
        # commit on main: patch-ids cannot match, but the content is all there.
        git(cls.repo, 'branch', 'worktree-squashed')
        git(cls.repo, 'checkout', 'worktree-squashed')
        Path(cls.repo, 'feature.txt').write_text('first half\n')
        git(cls.repo, 'add', 'feature.txt')
        git(cls.repo, 'commit', '-m', 'first half')
        Path(cls.repo, 'feature.txt').write_text('first half\nsecond half\n')
        git(cls.repo, 'add', 'feature.txt')
        git(cls.repo, 'commit', '-m', 'second half')
        git(cls.repo, 'checkout', 'main')
        Path(cls.repo, 'feature.txt').write_text('first half\nsecond half\n')
        git(cls.repo, 'add', 'feature.txt')
        git(cls.repo, 'commit', '-m', 'squashed patch from the worktree')

        # A branch carrying work that never landed anywhere.
        git(cls.repo, 'branch', 'worktree-unlanded')
        git(cls.repo, 'checkout', 'worktree-unlanded')
        Path(cls.repo, 'orphan.txt').write_text('only copy\n')
        git(cls.repo, 'add', 'orphan.txt')
        git(cls.repo, 'commit', '-m', 'work that never landed')
        git(cls.repo, 'checkout', 'main')

        # A non-worktree branch whose content IS on HEAD, to prove the name gate.
        git(cls.repo, 'branch', 'feature/real-work')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertInRepo(self, expected, command):
        out, code = run(command, cwd=self.repo)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_squashed_branch_allowed(self):
        """The case `go` actually produces: content identical, patch-ids different."""
        self.assertInRepo(ALLOW, 'git branch -D worktree-squashed')

    def test_unlanded_branch_asks(self):
        self.assertInRepo(ASK, 'git branch -D worktree-unlanded')

    def test_non_worktree_branch_asks(self):
        """Even fully-contained content does not license deleting a real branch."""
        self.assertInRepo(ASK, 'git branch -D feature/real-work')

    def test_unknown_branch_asks(self):
        self.assertInRepo(ASK, 'git branch -D worktree-never-existed')

    def test_multiple_branches_ask(self):
        self.assertInRepo(ASK, 'git branch -D worktree-squashed worktree-unlanded')

    def test_lowercase_delete_flag_gated(self):
        self.assertInRepo(ALLOW, 'git branch -d worktree-squashed')

    def test_long_delete_flag_gated(self):
        self.assertInRepo(ASK, 'git branch --delete worktree-unlanded')

    def test_force_cluster_gated(self):
        self.assertInRepo(ASK, 'git branch -fD worktree-unlanded')

    def test_branch_listing_allowed(self):
        self.assertInRepo(ALLOW, 'git branch --list')

    def test_branch_creation_not_gated(self):
        out, code = run('git branch new-thing', cwd=self.repo)
        self.assertEqual(code, 0)
        self.assertIsNone(decision(out))

    def test_chained_branch_delete_denied(self):
        self.assertInRepo(DENY, 'git branch -D worktree-squashed && echo done')

    def test_dash_c_branch_delete_checks_the_named_repository(self):
        """Run from outside the repository, so only the `-C` path can find the branch."""
        for expected, branch in ((ALLOW, 'worktree-squashed'), (ASK, 'worktree-unlanded'),
                                 (ASK, 'feature/real-work')):
            out, code = run(f'git -C {self.repo} branch -D {branch}', cwd=self.temp)
            self.assertEqual(code, 0)
            self.assertEqual(decision(out), expected, f'wrong decision for: {branch}')

    def test_nested_branch_delete_never_allowed(self):
        self.assertInRepo(ASK, "bash -c 'git branch -D worktree-squashed'")


class ClaudeTmpExemptionTest(unittest.TestCase):
    """Scratch cleanup under .claude/tmp/ is settings.json's turf; the hook stays silent."""

    def assertSilent(self, command):
        out, code = run(command, cwd='/tmp')
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertIsNone(decision(out), f'expected silence for: {command}')

    def test_rm_tmp_file_silent(self):
        self.assertSilent('rm .claude/tmp/scratch.txt')

    def test_rm_f_multiple_tmp_files_silent(self):
        self.assertSilent('rm -f .claude/tmp/a.png .claude/tmp/b.log')

    def test_command_rm_tmp_file_silent(self):
        self.assertSilent('command rm .claude/tmp/scratch.txt')

    def test_rm_hidden_from_the_scratch_rules_asks(self):
        """Those settings.json rules only match `rm` or `command rm` at the start of the line."""
        for command in ('/bin/rm .claude/tmp/scratch.txt', 'env rm .claude/tmp/scratch.txt',
                        '"rm" .claude/tmp/scratch.txt'):
            out, _ = run(command, cwd='/tmp')
            self.assertEqual(decision(out), ASK, f'wrong decision for: {command}')

    def test_mv_sweep_into_tmp_decided_by_the_hook(self):
        """`mv` into scratch is the hook's alone, so a relative dest is not silent."""
        out, _ = run('mv scratch.txt .claude/tmp/', cwd='/tmp')
        self.assertEqual(decision(out), ALLOW)

    def test_mv_sweep_to_tmp_filename_decided_by_the_hook(self):
        out, _ = run('mv scratch.txt .claude/tmp/scratch.txt', cwd='/tmp')
        self.assertEqual(decision(out), ALLOW)

    def test_cp_into_tmp_silent(self):
        self.assertSilent('cp debug.png .claude/tmp/')

    def test_cp_link_into_tmp_asks(self):
        """A link in scratch shares the original's inode, so a free write there reaches it."""
        for command in ('cp -l notes.txt .claude/tmp/', 'cp -Rl notes .claude/tmp/',
                        'cp --link notes.txt .claude/tmp/', 'cp -s notes.txt .claude/tmp/',
                        'cp -l notes.txt /tmp/.claude/tmp/'):
            out, _ = run(command, cwd='/tmp')
            self.assertEqual(decision(out), ASK, f'wrong decision for: {command}')

    def test_rm_tmp_path_escaping_upward_not_exempt(self):
        """Traversal in an operand defeats the textual prefix, so no silence."""
        out, _ = run('rm .claude/tmp/../../important.txt', cwd='/tmp')
        self.assertEqual(decision(out), ASK)

    def test_rm_mixed_tmp_and_other_not_exempt(self):
        out, _ = run('rm .claude/tmp/a.txt other.txt', cwd='/tmp')
        self.assertEqual(decision(out), ASK)

    def test_rm_absolute_tmp_path_elsewhere_not_exempt(self):
        """Silence is relative-only, and this scratch belongs to another directory."""
        out, _ = run('rm /Users/x/project/.claude/tmp/a.txt', cwd='/tmp')
        self.assertEqual(decision(out), ASK)


class AbsoluteClaudeTmpTest(unittest.TestCase):
    """An absolutely-spelled sweep into the cwd's own .claude/tmp/ is allowed by the hook.

    Silence cannot serve here: settings.json's `.claude/tmp/` rules are literal
    prefixes that no absolute path matches.
    """

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.mkdtemp(prefix='worktree-hook-abs-tmp-')
        cls.project = os.path.realpath(os.path.join(cls.temp, 'project'))
        cls.scratch = os.path.join(cls.project, '.claude', 'tmp')
        cls.other_scratch = os.path.join(
            os.path.realpath(cls.temp), 'other', '.claude', 'tmp')

        os.makedirs(cls.scratch)
        os.makedirs(cls.other_scratch)
        Path(cls.scratch, 'preview.py').write_text('scratch\n')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertInProject(self, expected, command):
        out, code = run(command, cwd=self.project)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_absolute_mv_out_of_a_worktree_into_own_scratch_allowed(self):
        """The reported failure: absolute paths, cwd in the main checkout."""
        source = os.path.join(
            self.project, '.claude', 'worktrees', 'pipeline', '.claude', 'tmp', 'preview.py')
        self.assertInProject(
            ALLOW, f'mv {source} {os.path.join(self.scratch, "preview.py")}')

    def test_absolute_rm_inside_own_scratch_allowed(self):
        self.assertInProject(ALLOW, f'rm {os.path.join(self.scratch, "preview.py")}')

    def test_absolute_cp_into_own_scratch_allowed(self):
        self.assertInProject(ALLOW, f'cp shot.png {os.path.join(self.scratch, "shot.png")}')

    def test_scratch_directory_itself_allowed(self):
        """Parity with the relative rules, which exempt the directory too."""
        self.assertInProject(ALLOW, f'rm -rf {self.scratch}')

    def test_absolute_mv_into_another_directorys_scratch_asks(self):
        dest = os.path.join(self.other_scratch, 'preview.py')
        self.assertInProject(ASK, f'mv preview.py {dest}')

    def test_absolute_rm_outside_own_scratch_asks(self):
        self.assertInProject(ASK, f'rm {os.path.join(self.project, "important.txt")}')

    def test_expandable_operand_in_own_scratch_asks(self):
        """Single quotes get it past the operator guard, so the operand check must catch it."""
        self.assertInProject(ASK, f"rm '{os.path.join(self.scratch, '$NAME.txt')}'")


class MvIntoScratchSourceTest(unittest.TestCase):
    """`mv` into scratch deletes its source, so only agent-produced sources sweep freely."""

    @classmethod
    def setUpClass(cls):
        # The fixture cannot live under the OS temp directory: every path there
        # qualifies as an agent-produced source, which is the distinction under
        # test. This repository's own scratch directory is outside it.
        parent = Path(__file__).resolve().parents[3] / '.claude' / 'tmp'
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.mkdtemp(prefix='mv-scratch-source-test-', dir=parent)
        cls.project = os.path.realpath(os.path.join(cls.temp, 'project'))
        cls.scratch = os.path.join(cls.project, '.claude', 'tmp')
        cls.outside = os.path.join(os.path.realpath(cls.temp), 'documents')

        os.makedirs(cls.scratch)
        os.makedirs(cls.outside)

        git(cls.project, 'init', '-b', 'main')
        git(cls.project, 'config', 'user.email', 'test@example.com')
        git(cls.project, 'config', 'user.name', 'Test')
        Path(cls.project, 'tracked.php').write_text('<?php\n')
        git(cls.project, 'add', 'tracked.php')
        git(cls.project, 'commit', '-m', 'initial')

        Path(cls.project, 'stray-output.json').write_text('{}\n')
        Path(cls.outside, 'taxes.pdf').write_text('mine\n')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertInProject(self, expected, command):
        out, code = run(command, cwd=self.project)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_untracked_file_in_the_project_sweeps(self):
        self.assertInProject(ALLOW, f'mv stray-output.json {self.scratch}/')

    def test_os_temp_source_sweeps(self):
        """The Chrome MCP can only write a screenshot to the OS temp directory."""
        capture = os.path.join(tempfile.gettempdir(), 'shot.png')
        self.assertInProject(ALLOW, f'mv {capture} {self.scratch}/')

    def test_file_outside_the_project_asks(self):
        """The displacement case: a file of the user's, not scratch of the agent's."""
        self.assertInProject(ASK, f'mv {self.outside}/taxes.pdf {self.scratch}/')

    def test_tracked_file_asks(self):
        """Moving a tracked file into scratch changes the repository; that is not cleanup."""
        self.assertInProject(ASK, f'mv tracked.php {self.scratch}/')

    def test_mixed_sources_ask(self):
        self.assertInProject(
            ASK, f'mv stray-output.json {self.outside}/taxes.pdf {self.scratch}/')

    def test_target_directory_flag_asks(self):
        """GNU `-t` names the destination as a flag value, so the last operand is a source."""
        self.assertInProject(ASK, f'mv -t stray-dir/ {self.scratch}/preview.py')

    def test_relative_destination_takes_the_same_path(self):
        """The settings rules are gone, so a relative dest cannot route around this."""
        self.assertInProject(ASK, f'mv {self.outside}/taxes.pdf .claude/tmp/')


class DecisionTest(unittest.TestCase):
    """Runs the hook against a command line and checks the verdict it emits."""

    def assertDecision(self, expected, command):
        out, code = run(command)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')


class GitReadOnlySubcommandTest(DecisionTest):
    """A read-only subcommand is safe only with no global option beyond `-C` and no program-running argument."""

    def test_diff_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo diff HEAD~1 HEAD')

    def test_bare_status_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo status')

    def test_multi_word_subcommand_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo stash list')
        self.assertDecision(ALLOW, 'git -C /some/repo remote get-url origin')

    def test_multi_word_prefix_alone_not_gated(self):
        """`stash` and `remote` have writing forms, so only the listed pairs are vouched for.

        `stash drop` asks rather than falling through, because the `-C` hides it from the
        settings.json ask rule that would otherwise catch it.
        """
        self.assertDecision(ASK, 'git -C /some/repo stash drop')
        self.assertDecision(None, 'git -C /some/repo remote add upstream x')

    def test_config_override_after_dash_c_asks(self):
        """The shape the old settings.json wildcard approved: an external diff driver runs."""
        self.assertDecision(ASK, 'git -C /some/repo -c diff.external=/bin/echo diff HEAD~1 HEAD')

    def test_config_override_before_dash_c_asks(self):
        self.assertDecision(ASK, 'git -c core.pager=/bin/echo -C /some/repo log -1')

    def test_exec_path_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo --exec-path=/tmp/evil status')

    def test_doubled_dash_c_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo -C /other/repo status')

    def test_without_dash_c_allowed(self):
        self.assertDecision(ALLOW, 'git diff HEAD~1 HEAD')
        self.assertDecision(ALLOW, 'git log --oneline -5')

    def test_config_override_without_dash_c_asks(self):
        self.assertDecision(ASK, 'git -c core.pager=/bin/echo diff HEAD~1 HEAD')

    def test_writing_subcommand_not_gated(self):
        self.assertDecision(None, 'git -C /some/repo gc')

    def test_chained_command_denied(self):
        self.assertDecision(DENY, 'git -C /some/repo status && rm -rf /some/repo')

    def test_output_option_asks(self):
        """`--output` is a diff option, so every subcommand that takes diff options writes with it."""
        self.assertDecision(ASK, 'git -C /some/repo diff --output=/tmp/x HEAD~1 HEAD')
        self.assertDecision(ASK, 'git log --output /tmp/x -1')
        self.assertDecision(ASK, 'git show --output=/tmp/x HEAD')
        self.assertDecision(ASK, 'git -C /some/repo stash list --output=/tmp/x')

    def test_output_indicator_option_allowed(self):
        """Only `--output` itself writes; the `--output-indicator-*` options are cosmetic."""
        self.assertDecision(ALLOW, 'git diff --output-indicator-new=+ HEAD~1 HEAD')

    def test_grep_open_in_pager_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo grep -O/bin/echo boogie')
        self.assertDecision(ASK, 'git grep -nO boogie')
        self.assertDecision(ASK, 'git grep --open-files-in-pager=vim boogie')
        self.assertDecision(ASK, 'git grep --open-files-in-pager boogie')

    def test_abbreviated_long_option_asks(self):
        """Git accepts any unambiguous prefix of a long option, so the check must too."""
        self.assertDecision(ASK, 'git grep --open=/bin/echo boogie')
        self.assertDecision(ASK, 'git fetch --upl=/bin/echo origin')
        self.assertDecision(ASK, 'git diff --out=/tmp/x HEAD~1 HEAD')

    def test_grep_without_pager_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo grep -n boogie -- claude/CLAUDE.md')
        self.assertDecision(ALLOW, 'git grep --only-matching boogie')

    def test_fetch_upload_pack_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo fetch --upload-pack=/bin/echo origin')
        self.assertDecision(ASK, 'git fetch --upload-pack /bin/echo origin')

    def test_fetch_non_remote_operand_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo fetch .')
        self.assertDecision(ASK, 'git fetch /some/other/repo')
        self.assertDecision(ASK, "git fetch 'ext::sh -c echo%20INJECTED'")
        self.assertDecision(ASK, 'git fetch https://example.com/repo.git')

    def test_fetch_without_operands_allowed(self):
        self.assertDecision(ALLOW, 'git fetch --all --prune')

    def test_fetch_multiple_asks(self):
        self.assertDecision(ASK, 'git fetch --multiple origin ../other')

    def test_diff_no_index_asks(self):
        """`--no-index` reads two arbitrary files off disk with no repository involved."""
        self.assertDecision(ASK, 'git diff --no-index /etc/hosts /dev/null')
        self.assertDecision(ASK, 'git -C /some/repo diff --no-index x y')

    def test_diff_with_an_operand_outside_the_repo_asks(self):
        """Git goes no-index on its own when either of two operands is outside the working tree,
        and a `--` doesn't stop it."""
        self.assertDecision(ASK, 'git diff /etc/hosts /etc/passwd')
        self.assertDecision(ASK, 'git diff /etc/hosts README.md')
        self.assertDecision(ASK, 'git diff -- /etc/hosts /etc/passwd')
        self.assertDecision(ASK, 'git diff --stat ../../../../outside.txt README.md')
        self.assertDecision(ASK, 'git diff ~/x README.md')
        self.assertDecision(ASK, 'git -C /some/repo diff /etc/hosts /etc/passwd')
        self.assertDecision(ASK, 'git -C /some/repo diff ../x y')

    def test_diff_of_repository_content_still_allowed(self):
        self.assertDecision(ALLOW, 'git diff HEAD~1 HEAD')
        self.assertDecision(ALLOW, 'git diff main feature')
        self.assertDecision(ALLOW, 'git diff HEAD~1 HEAD -- README.md')
        self.assertDecision(ALLOW, 'git diff --stat README.md claude/CLAUDE.md')
        self.assertDecision(ALLOW, 'git diff /etc/hosts')
        self.assertDecision(ALLOW, 'git diff /etc/hosts /etc/passwd /etc/group')
        self.assertDecision(ALLOW, 'git -C /some/repo diff HEAD~1 HEAD')

    def test_two_word_read_only_subcommands_allowed(self):
        self.assertDecision(ALLOW, 'git stash list')
        self.assertDecision(ALLOW, 'git stash show stash@{0}')
        self.assertDecision(ALLOW, 'git -C /some/repo remote get-url upstream')

    def test_two_word_subcommand_must_match_both_words(self):
        """`stash` alone reaches the working tree, so only the read-only pair is vouched for."""
        self.assertDecision(None, 'git stash')
        self.assertDecision(None, 'git stash push -m wip')
        self.assertDecision(None, 'git stash pop')
        self.assertDecision(None, 'git remote add origin git@example.com:x/y.git')

    def test_write_option_on_a_two_word_subcommand_asks(self):
        """`stash show` and `stash list` take diff and log options, `--output` among them."""
        self.assertDecision(ASK, 'git stash show --output=/tmp/x')
        self.assertDecision(ASK, 'git stash list --output=/tmp/x')

    def test_other_read_only_subcommands_allowed(self):
        self.assertDecision(ALLOW, 'git status --short')
        self.assertDecision(ALLOW, 'git ls-tree --name-only HEAD')
        self.assertDecision(ALLOW, 'git symbolic-ref --short HEAD')

    def test_symbolic_ref_that_moves_or_deletes_a_ref_asks(self):
        """Pointing HEAD at another branch changes what every reader of HEAD sees, with no commit."""
        self.assertDecision(ASK, 'git symbolic-ref HEAD refs/heads/worktree-x')
        self.assertDecision(ASK, 'git -C /some/repo symbolic-ref HEAD refs/heads/worktree-x')
        self.assertDecision(ASK, 'git symbolic-ref -m reason HEAD refs/heads/worktree-x')
        self.assertDecision(ASK, 'git symbolic-ref -d HEAD')
        self.assertDecision(ASK, 'git symbolic-ref --delete HEAD')


class GitWorktreeListTest(DecisionTest):
    """`git worktree list` only reads, but every other `worktree` subcommand stays gated."""

    def test_listing_with_dash_c_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list')
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list --porcelain -z')
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list -v')
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list --expire 2.weeks.ago')
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list --expire=now')
        self.assertDecision(ALLOW, 'git -C /some/repo worktree list --porc')

    def test_other_worktree_subcommands_with_dash_c_ask(self):
        self.assertDecision(ASK, 'git -C /some/repo worktree remove --force /some/repo/x')
        self.assertDecision(ASK, 'git -C /some/repo worktree prune')
        self.assertDecision(ASK, 'git -C /some/repo worktree move /some/repo/x /some/repo/y')
        self.assertDecision(ASK, 'git -C /some/repo worktree add /tmp/x')

    def test_unknown_option_or_operand_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo worktree list --bogus')
        self.assertDecision(ASK, 'git -C /some/repo worktree list extra')
        self.assertDecision(ASK, 'git -C /some/repo worktree list --expire')
        self.assertDecision(ASK, 'git -C /some/repo worktree list --expire --porcelain')
        self.assertDecision(ASK, 'git -C /some/repo worktree list --output=.claude/tmp/x')


class GitRefListingTest(DecisionTest):
    """`git branch` and `git tag` are safe only while they list refs rather than create them."""

    def test_listing_with_dash_c_allowed(self):
        self.assertDecision(ALLOW, 'git -C /some/repo branch --show-current')
        self.assertDecision(ALLOW, 'git -C /some/repo branch -a')
        self.assertDecision(ALLOW, "git -C /some/repo branch -a --list '*packages*'")
        self.assertDecision(ALLOW, 'git -C /some/repo branch -r --contains e7167b5ab')
        self.assertDecision(ALLOW, 'git -C /some/repo branch -vv')
        self.assertDecision(ALLOW, 'git -C /some/repo tag --sort=-creatordate')
        self.assertDecision(ALLOW, 'git -C /some/repo tag --sort -creatordate')
        self.assertDecision(ALLOW, "git -C /some/repo tag -l 'v1.*'")
        self.assertDecision(ALLOW, 'git -C /some/repo tag -n3')

    def test_listing_without_dash_c_allowed(self):
        self.assertDecision(ALLOW, 'git branch')
        self.assertDecision(ALLOW, 'git tag')
        self.assertDecision(ALLOW, 'git branch --merged main')

    def test_positional_without_listing_option_is_not_a_listing(self):
        """These all create a ref, since none of the options switches git into listing mode.

        Creating a branch is the classifier's call, so the plain form stays silent rather than
        allow, and one carrying an option off the creation allowlist asks.
        """
        self.assertDecision(None, 'git -C /some/repo branch new-branch')
        self.assertDecision(ASK, 'git -C /some/repo branch -v new-branch')
        self.assertDecision(ASK, 'git -C /some/repo branch --sort=refname new-branch')
        self.assertDecision(ASK, 'git -C /some/repo branch --sort -D new-branch')
        self.assertDecision(ASK, 'git -C /some/repo tag --sort=refname v9')
        self.assertDecision(ASK, 'git -C /some/repo tag v9')

    def test_writing_option_is_not_a_listing(self):
        self.assertDecision(ASK, 'git -C /some/repo branch -a -d old')
        self.assertDecision(ASK, 'git -C /some/repo branch -ad old')
        self.assertDecision(ASK, 'git -C /some/repo branch --list -- -D')
        self.assertDecision(ASK, 'git -C /some/repo tag -d v1')
        self.assertDecision(ASK, 'git -C /some/repo tag -a -m msg v9')
        self.assertDecision(None, 'git -C /some/repo branch -m new-name')
        self.assertDecision(None, 'git -C /some/repo branch --set-upstream-to=origin/main')
        self.assertDecision(ASK, 'git -C /some/repo branch --cop a b')
        self.assertDecision(None, 'git -C /some/repo branch --copy a b')

    def test_writing_form_without_dash_c_left_to_settings(self):
        self.assertDecision(None, 'git branch new-branch')
        self.assertDecision(None, 'git tag v9')

    def test_extra_global_option_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo -c core.pager=/bin/echo branch -a')


class GitBranchSwitchTest(DecisionTest):
    """Switching, creating, and pulling are the classifier's call, but forms that can destroy work
    or run a program still ask, with or without `-C`."""

    @classmethod
    def setUpClass(cls):
        cls.temp = fixture_temp_dir('branch-switch-test-')
        cls.repo = os.path.join(cls.temp, 'repo')
        os.makedirs(cls.repo)
        git(cls.repo, 'init', '-b', 'main')
        git(cls.repo, 'config', 'user.email', 'test@example.com')
        git(cls.repo, 'config', 'user.name', 'Test')
        Path(cls.repo, 'notes.txt').write_text('notes\n')
        git(cls.repo, 'add', 'notes.txt')
        git(cls.repo, 'commit', '-m', 'initial')
        git(cls.repo, 'branch', 'feature')
        git(cls.repo, 'remote', 'add', 'origin', 'https://example.com/repo.git')
        git(cls.repo, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        git(cls.repo, 'update-ref', 'refs/remotes/origin/only-remote', 'HEAD')
        git(cls.repo, 'remote', 'add', 'upstream', 'https://example.com/upstream.git')
        git(cls.repo, 'update-ref', 'refs/remotes/origin/two-remotes', 'HEAD')
        git(cls.repo, 'update-ref', 'refs/remotes/upstream/two-remotes', 'HEAD')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def test_checkout_of_a_remote_only_branch_left_to_classifier(self):
        """Git creates a tracking branch from `origin/only-remote` rather than reading a path."""
        self.assertDecision(None, f'git -C {self.repo} checkout only-remote')
        self.assertDecision(ASK, f'git -C {self.repo} checkout no-such-anything')
        self.assertDecision(ASK, f"git -C {self.repo} checkout '*'")

    def test_checkout_without_guessing_reads_the_name_as_a_path(self):
        self.assertDecision(ASK, f'git -C {self.repo} checkout --no-guess only-remote')
        self.assertDecision(ASK, f'git -C {self.repo} checkout two-remotes')

    def test_fetch_option_value_cannot_shift_a_path_into_the_refspec_slot(self):
        self.assertDecision(ASK, f'git -C {self.repo} fetch -o origin ../other')
        self.assertDecision(ASK, f'git -C {self.repo} fetch -o origin sibling')
        self.assertDecision(ASK, f'git -C {self.repo} fetch --server-option origin sibling')
        self.assertDecision(ASK, f'git -C {self.repo} fetch --negotiation-tip origin /some/path')

    def test_fetch_option_off_the_allowlist_asks(self):
        """Abbreviated, clustered, or unknown options could take the next argument as a value."""
        self.assertDecision(ASK, f'git -C {self.repo} fetch --server origin sibling')
        self.assertDecision(ASK, f'git -C {self.repo} fetch -qo origin sibling')
        self.assertDecision(ASK, f'git -C {self.repo} fetch -- -sibling')
        self.assertDecision(ASK, f'git -C {self.repo} fetch --force origin main:main')

    def test_fetch_from_an_unconfigured_remote_asks(self):
        """A bare word git can't find among the remotes is read as a path to a repository."""
        self.assertDecision(ASK, f'git -C {self.repo} fetch nowhere')

    def test_fetch_option_value_is_not_read_as_the_remote(self):
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch --depth 1 origin')
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch -j 4 origin main')

    def test_fetch_from_a_configured_remote_allowed(self):
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch origin')
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch origin main')

    def test_fetch_of_a_ref_name_with_slashes_allowed(self):
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch origin feature/PUB-1_some-fix')
        self.assertDecision(ALLOW, f'git -C {self.repo} fetch origin main pull/2085/head')

    def test_fetch_with_a_slash_in_the_remote_slot_asks(self):
        """Only the refspecs may hold a `/`, since git reads the first operand as a path."""
        self.assertDecision(ASK, f'git -C {self.repo} fetch ../sibling main')
        self.assertDecision(ASK, f'git -C {self.repo} fetch sub/dir main')
        self.assertDecision(ASK, f'git -C {self.repo} fetch origin pull/1/head:main')
        self.assertDecision(ASK, f'git -C {self.repo} fetch origin +pull/1/head')
        self.assertDecision(ASK, f'git -C {self.repo} fetch origin tag release/1.0')

    def test_pull_or_fetch_from_a_directory_named_like_a_remote_asks(self):
        self.assertDecision(ASK, f'git -C {self.repo} pull sibling main')
        self.assertDecision(ASK, f'git -C {self.repo} fetch sibling')

    def test_switching_to_a_branch_left_to_classifier(self):
        self.assertDecision(None, f'git -C {self.repo} checkout feature')
        self.assertDecision(None, f'git -C {self.repo} checkout -b new-branch main')
        self.assertDecision(None, f'git -C {self.repo} checkout -')
        self.assertDecision(None, f'git -C {self.repo} switch feature')
        self.assertDecision(None, f'git -C {self.repo} switch -c new-branch main')

    def test_checkout_of_a_path_asks(self):
        """An operand that isn't a commit is restored from the index, discarding its changes."""
        self.assertDecision(ASK, f'git -C {self.repo} checkout notes.txt')
        self.assertDecision(ASK, f'git -C {self.repo} checkout .')
        self.assertDecision(ASK, f'git -C {self.repo} checkout -- notes.txt')
        self.assertDecision(ASK, f'git -C {self.repo} checkout main notes.txt')

    def test_discarding_options_ask(self):
        self.assertDecision(ASK, f'git -C {self.repo} checkout -f feature')
        self.assertDecision(ASK, f'git -C {self.repo} checkout -B main feature')
        self.assertDecision(ASK, f'git -C {self.repo} checkout --forc feature')
        self.assertDecision(ASK, f'git -C {self.repo} switch --discard-changes feature')
        self.assertDecision(ASK, f'git -C {self.repo} switch -C main feature')
        self.assertDecision(ASK, 'git checkout -f feature')

    def test_branch_create_and_rename_left_to_classifier(self):
        self.assertDecision(None, 'git -C /some/repo branch -m old-name new-name')
        self.assertDecision(None, 'git -C /some/repo branch new-branch main')

    def test_branch_overwrite_asks(self):
        self.assertDecision(ASK, 'git -C /some/repo branch -f main HEAD~1')
        self.assertDecision(ASK, 'git -C /some/repo branch -M old-name main')
        self.assertDecision(ASK, 'git -C /some/repo branch -v -f main HEAD~1')
        self.assertDecision(ASK, 'git -C /some/repo branch --force main HEAD~1')
        self.assertDecision(ASK, 'git branch -f main HEAD~1')
        self.assertDecision(ASK, 'git -C /some/repo branch --edit-description')

    def test_pull_from_a_remote_left_to_classifier(self):
        self.assertDecision(None, 'git -C /some/repo pull')
        self.assertDecision(None, f'git -C {self.repo} pull origin main')
        self.assertDecision(None, f'git -C {self.repo} pull --rebase origin main')

    def test_pull_that_runs_a_program_or_forces_a_ref_asks(self):
        self.assertDecision(ASK, "git pull 'ext::sh -c echo%20INJECTED'")
        self.assertDecision(ASK, 'git -C /some/repo pull /some/other/repo')
        self.assertDecision(ASK, 'git pull --upload-pack=/bin/echo origin')
        self.assertDecision(ASK, 'git pull origin +main:main')

    def test_pull_option_value_cannot_shift_the_remote_check(self):
        """An option off the list asks, so its value can't stand in for the remote name."""
        self.assertDecision(ASK, 'git pull -s ours /some/other/repo')
        self.assertDecision(ASK, 'git pull --depth 1 ../repo main')
        self.assertDecision(ASK, 'git pull --refmap=+refs/heads/main:refs/heads/feature origin main')
        self.assertDecision(ASK, 'git pull --rebase=interactive origin main')
        self.assertDecision(None, f'git -C {self.repo} pull --rebase=merges origin main')
        self.assertDecision(None, f'git -C {self.repo} pull --ff-only --prune origin main')

    def test_merge_of_a_commit_left_to_classifier(self):
        self.assertDecision(None, f'git -C {self.repo} merge --ff-only feature')
        self.assertDecision(None, f'git -C {self.repo} merge --no-ff -m "Merge feature" feature')

    def test_merge_that_discards_or_runs_a_program_asks(self):
        self.assertDecision(ASK, f'git -C {self.repo} merge --abort')
        self.assertDecision(ASK, f'git -C {self.repo} merge -e feature')
        self.assertDecision(ASK, f'git -C {self.repo} merge -S feature')
        self.assertDecision(ASK, f'git -C {self.repo} merge -s ours feature')
        self.assertDecision(ASK, f'git -C {self.repo} merge no-such-ref')

    def test_option_value_that_looks_like_an_option_asks(self):
        self.assertDecision(ASK, f'git -C {self.repo} checkout -b -f feature')
        self.assertDecision(ASK, f'git -C {self.repo} switch -c --discard-changes feature')

    def test_attached_upstream_is_not_read_as_flags(self):
        self.assertDecision(None, 'git -C /some/repo branch -uorigin/feature')


class FetchRefmapTest(DecisionTest):

    def test_refmap_asks(self):
        """A forcing refmap updates local branches, which a read-only fetch must not do."""
        self.assertDecision(ASK, 'git fetch --refmap=+refs/heads/main:refs/heads/feature origin')
        self.assertDecision(ASK, 'git -C /some/repo fetch --refmap +x:y origin')


class BenignRedirectTest(DecisionTest):
    """A redirect to `/dev/null` or a file descriptor throws output away, so it can't reach past
    the gated command, and it's stripped before the arguments are read."""

    def test_redirects_to_dev_null_allowed(self):
        self.assertDecision(ALLOW, 'git status 2>/dev/null')
        self.assertDecision(ALLOW, 'git grep -n boogie -- . 2>&1')
        self.assertDecision(ALLOW, 'git log --oneline -5 >/dev/null')

    def test_stripped_before_fetch_reads_its_operands(self):
        """Left in the token list, `2>&1` would read as an operand that isn't a remote name."""
        self.assertDecision(ALLOW, 'git fetch origin 2>/dev/null')

    def test_redirect_to_a_real_file_asks(self):
        self.assertDecision(ASK, 'git diff > /tmp/out.txt')
        self.assertDecision(ASK, 'git status >/dev/null.bak')


class ScratchRedirectTest(unittest.TestCase):
    """A redirect that can only write scratch is cut from the line before the operator guard runs,
    so the command is judged on its own."""

    @classmethod
    def setUpClass(cls):
        # The fixture cannot live under an OS temporary directory: a path there whose first
        # segment starts with `claude` qualifies on its own, which is the distinction under test.
        parent = Path(__file__).resolve().parents[3] / '.claude' / 'tmp'
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.mkdtemp(prefix='scratch-redirect-test-', dir=parent)
        cls.project = os.path.realpath(os.path.join(cls.temp, 'project'))
        cls.scratch = os.path.join(cls.project, '.claude', 'tmp')
        cls.outside = os.path.join(os.path.realpath(cls.temp), 'documents')
        cls.other_project_scratch = os.path.join(cls.outside, '.claude', 'tmp')
        cls.scratchpad = f'/tmp/claude-{os.getuid()}/project/session/scratchpad'

        os.makedirs(cls.scratch)
        os.makedirs(cls.other_project_scratch)
        # Its own repository, so `stray.txt` reads as untracked rather than as ignored by the
        # enclosing checkout's `.claude/tmp/` rule.
        git(cls.project, 'init', '-b', 'main')

        Path(cls.outside, 'notes.md').write_text('# notes\n')
        os.symlink(os.path.join(cls.outside, 'notes.md'), os.path.join(cls.scratch, 'escape.md'))

        os.makedirs(os.path.join(cls.outside, 'nested'))
        Path(cls.outside, 'nested', 'kept.md').write_text('# kept\n')
        os.symlink(os.path.join(cls.outside, 'nested'), os.path.join(cls.scratch, 'dirlink'))
        os.link(os.path.join(cls.outside, 'notes.md'), os.path.join(cls.scratch, 'hardlink.md'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertDecision(self, expected, command):
        out, code = run(command, cwd=self.project)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def test_redirect_into_this_directorys_scratch_allowed(self):
        self.assertDecision(ALLOW, f'git diff HEAD~1 HEAD > {self.scratch}/change.patch')
        self.assertDecision(ALLOW, f'git log --oneline >> {self.scratch}/log.txt')
        self.assertDecision(ALLOW, f'git show HEAD:README.md 2> {self.scratch}/err.txt')

    def test_relative_redirect_into_scratch_allowed(self):
        self.assertDecision(ALLOW, 'git diff HEAD~1 HEAD > .claude/tmp/change.patch')

    def test_redirect_into_the_session_scratchpad_allowed(self):
        """Claude Code's own directory under an OS temp root is the other place scratch lands."""
        self.assertDecision(ALLOW, f'git diff HEAD~1 HEAD > {self.scratchpad}/x.patch')

    def test_redirect_into_a_lookalike_temp_directory_asks(self):
        """Only a session's scratchpad counts, not task output or a name that starts the same."""
        self.assertDecision(ASK, 'git diff > /tmp/claudette/project/session/scratchpad/x.patch')
        self.assertDecision(
            ASK, f'git diff > /tmp/claude-{os.getuid() + 1}/project/session/scratchpad/x.patch')
        self.assertDecision(ASK, f'git diff > /tmp/claude-{os.getuid()}/project/session/tasks/x')

    def test_output_option_through_a_dash_c_symlink_asks(self):
        """Git's chdir follows `link/..` to the link target's parent, not back into scratch."""
        self.assertDecision(ASK, f'git -C {self.scratch}/dirlink/.. diff --output=victim.txt')

    def test_output_option_with_a_glob_asks(self):
        """Bash can expand a glob in a separate `--output` argument into a path out of scratch."""
        self.assertDecision(ASK, 'git diff --output .claude/tmp/d*/../victim.txt')

    def test_redirect_outside_scratch_asks(self):
        self.assertDecision(ASK, f'git diff > {self.outside}/notes.md')
        self.assertDecision(ASK, 'git diff > out.patch')

    def test_redirect_into_another_projects_scratch_asks(self):
        self.assertDecision(ASK, f'git diff > {self.other_project_scratch}/change.patch')

    def test_redirect_through_a_symlink_out_of_scratch_asks(self):
        """`> link` truncates what the link points at, so the whole path has to resolve inside."""
        self.assertDecision(ASK, f'git diff > {self.scratch}/escape.md')

    def test_dot_dot_through_a_directory_symlink_asks(self):
        """The kernel follows `link/..` to the link target's parent, not back into scratch."""
        self.assertDecision(ASK, f'git diff > {self.scratch}/dirlink/../victim.txt')
        self.assertDecision(ASK, f'git diff --output={self.scratch}/dirlink/../victim.txt')
        self.assertDecision(ASK, f'git diff > {self.scratch}/dirlink/..')

    def test_hard_link_in_scratch_asks(self):
        """Truncating a hard link empties the original, which realpath can't see."""
        self.assertDecision(ASK, f'git diff > {self.scratch}/hardlink.md')
        self.assertDecision(ASK, f'git diff --output={self.scratch}/hardlink.md')

    def test_backslash_newline_in_destination_asks(self):
        """Bash deletes a backslash-newline before parsing, so the path read isn't the one written."""
        self.assertDecision(ASK, 'git diff > .claude/tmp/q/\\\n../../../evil.txt')
        self.assertDecision(ASK, 'git diff > ".claude/tmp/q/\\\n../../../evil.txt"')

    def test_cp_and_mv_through_a_link_in_scratch_ask(self):
        """`cp` and `mv` write through a symlink or hard link, or into the directory it names."""
        Path(self.project, 'stray.txt').write_text('stray\n')
        for command in ('cp', 'mv'):
            for dest in (f'{self.scratch}/dirlink/../victim.txt', f'{self.scratch}/dirlink',
                         f'{self.scratch}/dirlink/', '.claude/tmp/dirlink/../victim.txt',
                         '.claude/tmp/dirlink'):
                self.assertDecision(ASK, f'{command} stray.txt {dest}')
        for dest in (f'{self.scratch}/escape.md', f'{self.scratch}/hardlink.md',
                     '.claude/tmp/escape.md', '.claude/tmp/hardlink.md'):
            self.assertDecision(ASK, f'cp stray.txt {dest}')

    def test_cp_onto_a_link_at_the_landing_name_asks(self):
        """cp into a directory writes through whatever already sits at the source's name."""
        Path(self.outside, 'landing.txt').write_text('landing\n')
        link = os.path.join(self.scratch, 'landing.txt')
        os.symlink(os.path.join(self.outside, 'notes.md'), link)
        try:
            self.assertDecision(ASK, f'cp {self.outside}/landing.txt {self.scratch}/')
            self.assertDecision(ASK, f'cp {self.outside}/landing.txt .claude/tmp/')
        finally:
            os.remove(link)
        self.assertDecision(ASK, f'cp -t {self.outside} stray.txt {self.scratch}/')

    def test_mv_of_the_users_files_into_scratch_asks(self):
        """Ignored files, git's own files, and directories aren't an agent's stray output."""
        Path(self.project, '.gitignore').write_text('secret.txt\n')
        Path(self.project, 'secret.txt').write_text('secret\n')
        os.makedirs(os.path.join(self.project, 'folder'), exist_ok=True)
        for source in ('secret.txt', '.git', '.git/HEAD', 'folder'):
            self.assertDecision(ASK, f'mv {source} {self.scratch}/')

    def test_mv_of_a_tracked_file_spelled_in_another_case_asks(self):
        """The filesystem ignores case, but git's index lookup doesn't."""
        Path(self.project, 'Tracked.md').write_text('tracked\n')
        git(self.project, 'add', 'Tracked.md')
        self.assertDecision(ASK, f'mv TRACKED.md {self.scratch}/')

    def test_mv_to_a_glob_destination_in_scratch_asks(self):
        """A glob can expand to a directory symlink that carries the move out of scratch."""
        Path(self.project, 'stray.txt').write_text('stray\n')
        self.assertDecision(ASK, f'mv stray.txt {self.scratch}/dir*')
        self.assertDecision(ASK, 'mv stray.txt .claude/tmp/*')

    def test_recursive_cp_of_a_folders_contents_asks(self):
        """`cp -R dir/` copies the children, whose landings this gate can't see."""
        os.makedirs(os.path.join(self.project, 'folder'), exist_ok=True)
        self.assertDecision(ASK, f'cp -R folder/ {self.scratch}/')
        self.assertDecision(ASK, f'cp -R folder/. {self.scratch}/')
        self.assertDecision(ASK, 'cp -R folder/ .claude/tmp/')

    def test_mv_over_a_file_link_in_scratch_allowed(self):
        """`mv` renames over a file symlink or a hard link rather than writing through it."""
        Path(self.project, 'stray.txt').write_text('stray\n')
        self.assertDecision(ALLOW, f'mv stray.txt {self.scratch}/escape.md')
        self.assertDecision(ALLOW, f'mv stray.txt {self.scratch}/hardlink.md')

    def test_cp_and_mv_into_plain_scratch_still_allowed(self):
        Path(self.project, 'stray.txt').write_text('stray\n')
        self.assertDecision(ALLOW, f'cp stray.txt {self.scratch}/')
        self.assertDecision(ALLOW, f'cp stray.txt {self.scratch}/copy.txt')
        self.assertDecision(ALLOW, f'mv stray.txt {self.scratch}/')
        self.assertDecision(None, 'cp stray.txt .claude/tmp/copy.txt')

    def test_rm_through_a_directory_symlink_in_scratch_asks(self):
        """The kernel walks `dirlink/` into the link target, so the file removed lives outside."""
        self.assertDecision(ASK, 'rm .claude/tmp/dirlink/kept.md')
        self.assertDecision(ASK, 'rm .claude/tmp/dirlink/../notes.md')
        self.assertDecision(ASK, 'rm -r .claude/tmp/dirlink/')
        self.assertDecision(ASK, 'rm .claude/tmp/*/kept.md')
        self.assertDecision(ASK, f'rm {self.scratch}/dirlink/../notes.md')

    def test_rm_of_a_link_itself_still_allowed(self):
        """`rm link` removes the link, never what it points at."""
        self.assertDecision(None, 'rm .claude/tmp/dirlink')
        self.assertDecision(None, 'rm .claude/tmp/escape.md .claude/tmp/*.png')
        self.assertDecision(ALLOW, f'rm {self.scratch}/escape.md')

    def test_one_destination_outside_scratch_disqualifies_the_line(self):
        self.assertDecision(ASK, f'git diff > {self.scratch}/a.patch > {self.outside}/b.patch')

    def test_chain_after_a_scratch_redirect_still_denied(self):
        """The redirect comes off before the guard runs, so what follows it is still examined."""
        self.assertDecision(DENY, f'git diff > {self.scratch}/a.patch; git status')
        self.assertDecision(DENY, f'git diff > {self.scratch}/a.patch | tee /etc/hosts')

    def test_unreadable_destination_asks(self):
        self.assertDecision(ASK, 'git diff > "$TMPDIR/change.patch"')
        self.assertDecision(ASK, f'git diff > {self.scratch}/*.patch')
        self.assertDecision(ASK, 'git diff > ~/change.patch')

    def test_output_option_into_scratch_allowed(self):
        self.assertDecision(ALLOW, f'git diff HEAD~1 HEAD --output={self.scratch}/change.patch')

    def test_output_option_outside_scratch_asks(self):
        self.assertDecision(ASK, f'git diff HEAD~1 HEAD --output={self.outside}/notes.md')

    def test_output_option_with_dash_c_into_session_scratch_allowed(self):
        """Scratch belongs to the session's directory, not to the repository `-C` points git at."""
        self.assertDecision(ALLOW, f'git -C {self.outside} diff --output={self.scratch}/x.diff')

    def test_relative_output_option_resolves_against_dash_c(self):
        """Git writes a relative `--output` inside its `-C` directory, which isn't scratch here."""
        self.assertDecision(ASK, f'git -C {self.outside} diff --output=.claude/tmp/x.diff')
        self.assertDecision(ALLOW, 'git diff --output=.claude/tmp/x.diff')


class OutputLimitingTailTest(DecisionTest):
    """`head`, `tail`, and `wc` only trim what the gated command already printed, so a pipeline
    ending in one is judged as the command that feeds it."""

    def test_trailing_filters_allowed(self):
        self.assertDecision(ALLOW, 'git log --oneline -20 | head -5')
        self.assertDecision(ALLOW, 'git log --oneline -20 | tail -n 5')
        self.assertDecision(ALLOW, 'git diff | wc -l')
        self.assertDecision(ALLOW, 'git log --oneline | head -20 | wc -l')
        self.assertDecision(ALLOW, 'git grep -n boogie -- . 2>&1 | head -30')
        self.assertDecision(ALLOW, 'git log --oneline | command head -5')

    def test_filter_that_can_do_more_than_trim_denied(self):
        self.assertDecision(DENY, 'git log --oneline | head -20 | grep x')
        self.assertDecision(DENY, 'git log --oneline | grep boogie')
        self.assertDecision(DENY, 'git log --oneline | tail -f')
        self.assertDecision(DENY, 'git log --oneline | head -20 > /tmp/x')

    def test_filter_reading_a_named_file_denied(self):
        self.assertDecision(DENY, 'git log --oneline | head /etc/passwd')

    def test_or_list_is_not_a_pipe(self):
        self.assertDecision(DENY, 'git log --oneline || head -5')

    def test_trailing_filter_cannot_rescue_a_gated_write(self):
        """Stripping the tail leaves the write to be judged on its own terms."""
        self.assertDecision(ASK, 'git -c core.pager=/bin/echo log -1 | head -5')


class WorktreeSymlinkTest(unittest.TestCase):
    """Removing the links that give a worktree its untracked dependencies, from either tree."""

    @classmethod
    def setUpClass(cls):
        cls.temp = os.path.realpath(fixture_temp_dir('worktree-symlink-test-'))
        cls.main_tree = os.path.join(cls.temp, 'repo')
        cls.worktree = os.path.join(cls.main_tree, '.claude', 'worktrees', 'feature')
        cls.rogue_worktree = os.path.join(cls.temp, 'rogue')
        cls.outside = os.path.join(cls.temp, 'outside')

        os.makedirs(cls.main_tree)
        os.makedirs(cls.outside)
        git(cls.main_tree, 'init', '-b', 'main')
        git(cls.main_tree, 'config', 'user.email', 'test@example.com')
        git(cls.main_tree, 'config', 'user.name', 'Test')
        Path(cls.main_tree, 'tracked.txt').write_text('hello\n')
        git(cls.main_tree, 'add', 'tracked.txt')
        git(cls.main_tree, 'commit', '-m', 'initial')
        os.makedirs(os.path.join(cls.main_tree, 'vendor'))
        os.makedirs(os.path.join(cls.main_tree, 'node_modules'))
        os.makedirs(os.path.dirname(cls.worktree))
        git(cls.main_tree, 'worktree', 'add', cls.worktree, '-b', 'feature')
        git(cls.main_tree, 'worktree', 'add', cls.rogue_worktree, '-b', 'rogue')

        os.symlink(os.path.join(cls.main_tree, 'vendor'), os.path.join(cls.worktree, 'vendor'))
        os.symlink(cls.outside, os.path.join(cls.worktree, 'outside-link'))
        Path(cls.worktree, 'untracked.txt').write_text('only copy\n')
        os.makedirs(os.path.join(cls.worktree, '.claude', 'tmp'))
        os.symlink(cls.outside, os.path.join(cls.worktree, '.claude', 'tmp', 'scratch-link'))
        os.symlink(cls.outside, os.path.join(cls.rogue_worktree, 'rogue-link'))
        os.symlink(cls.outside, os.path.join(cls.main_tree, 'main-link'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def assertFrom(self, cwd, expected, command):
        out, code = run(command, cwd=cwd)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')

    def worktree_path(self, *parts):
        return os.path.join(self.worktree, *parts)

    def test_rm_untracked_symlink_from_main_checkout_allowed(self):
        self.assertFrom(self.main_tree, ALLOW, f'rm {self.worktree_path("vendor")}')
        self.assertFrom(self.main_tree, ALLOW,
                        f'command rm -f {self.worktree_path("outside-link")}')

    def test_rm_untracked_symlink_from_worktree_allowed(self):
        self.assertFrom(self.worktree, ALLOW, 'rm vendor outside-link')

    def test_symlinks_in_another_repositorys_worktree_ask(self):
        """Another repository's worktrees hold some other session's work."""
        other_repo = os.path.join(self.temp, 'other-repo')
        os.makedirs(other_repo, exist_ok=True)
        git(other_repo, 'init', '-b', 'main')
        for cwd in (other_repo, self.outside):
            self.assertFrom(cwd, ASK, f'rm {self.worktree_path("vendor")}')

    def test_rm_symlink_with_trailing_slash_asks(self):
        """A trailing slash makes rm act on what the link points at."""
        self.assertFrom(self.main_tree, ASK, f'rm {self.worktree_path("vendor")}/')

    def test_rm_symlink_mixed_with_untracked_file_asks(self):
        self.assertFrom(self.worktree, ASK, 'rm vendor untracked.txt')

    def test_rm_recursive_symlink_asks(self):
        self.assertFrom(self.main_tree, ASK, f'rm -r {self.worktree_path("vendor")}')

    def test_rm_symlink_glob_asks(self):
        self.assertFrom(self.main_tree, ASK, f'rm {self.worktree_path("vend*")}')

    def test_rm_symlink_in_worktree_scratch_asks(self):
        self.assertFrom(self.main_tree, ASK,
                        f'rm {self.worktree_path(".claude", "tmp", "scratch-link")}')

    def test_rm_symlink_outside_sanctioned_worktree_asks(self):
        self.assertFrom(self.main_tree, ASK,
                        f'rm {os.path.join(self.rogue_worktree, "rogue-link")}')
        self.assertFrom(self.main_tree, ASK, 'rm main-link')

    def test_ln_left_to_settings_ask_rule(self):
        """Edit writes through a directory link without a prompt, so creating one always asks."""
        self.assertFrom(self.main_tree, None, f'ln -s {self.main_tree}/node_modules '
                                              f'{self.worktree_path("node_modules")}')


class GitDiffNoIndexTest(unittest.TestCase):
    """`--no-index` passes only for files inside the tree holding the session's cwd."""

    @classmethod
    def setUpClass(cls):
        cls.temp = os.path.realpath(fixture_temp_dir('no-index-test-'))
        cls.repo = os.path.join(cls.temp, 'repo')
        cls.other_repo = os.path.join(cls.temp, 'other')
        for repo in (cls.repo, cls.other_repo):
            os.makedirs(os.path.join(repo, 'sub'))
            git(repo, 'init', '-q')
            for name in ('a.md', 'b.md', 'sub/c.md'):
                Path(repo, name).write_text(name)
        os.symlink('/etc/hosts', os.path.join(cls.repo, 'hosts-link'))
        os.symlink(cls.other_repo, os.path.join(cls.repo, 'dir-link'))
        os.mkfifo(os.path.join(cls.repo, 'fifo'))
        for name in ('auth.json', '.npmrc', '.env', 'private/key'):
            os.makedirs(os.path.dirname(os.path.join(cls.repo, name)), exist_ok=True)
            Path(cls.repo, name).write_text('secret')
        # The hook reads Read deny rules from the user's and the project's settings, so both are
        # fixtures here rather than the developer's real ones.
        cls.home = os.path.join(cls.temp, 'home')
        os.makedirs(os.path.join(cls.home, '.claude'))
        Path(cls.home, '.claude', 'settings.json').write_text(json.dumps({'permissions': {'deny': [
            'Read(**/.npmrc)', 'Read(**/auth.json)',
        ]}}))
        os.makedirs(os.path.join(cls.repo, '.claude'))
        Path(cls.repo, '.claude', 'settings.json').write_text(json.dumps({'permissions': {'deny': [
            'Read(./.env)', 'Read(private)',
        ]}}))
        cls.env = {**os.environ, 'HOME': cls.home}
        os.mkdir(os.path.join(cls.temp, 'plain'))
        for name in ('hosts', 'passwd'):
            Path(cls.temp, 'plain', name).write_text(name)
        os.mkdir(os.path.join(cls.repo, '~'))
        for side in ('left', 'right'):
            os.makedirs(os.path.join(cls.repo, side, 'nested'))
            for name in ('x.php', 'nested/y.php'):
                Path(cls.repo, side, name).write_text(side)
        os.symlink('/etc/hosts', os.path.join(cls.repo, 'left', 'file-out'))
        os.symlink(cls.other_repo, os.path.join(cls.repo, 'left', 'nested', 'dir-out'))
        os.makedirs(os.path.join(cls.repo, 'with-secret', 'deep'))
        Path(cls.repo, 'with-secret', 'deep', '.npmrc').write_text('secret')
        os.mkdir(os.path.join(cls.repo, 'with-fifo'))
        os.mkfifo(os.path.join(cls.repo, 'with-fifo', 'pipe'))
        os.mkdir(os.path.join(cls.repo, 'fifo-links'))
        for name in ('a.md', 'null'):
            os.symlink(os.path.join(cls.repo, 'fifo'), os.path.join(cls.repo, 'fifo-links', name))
        cls.locked = os.path.join(cls.repo, 'with-locked', 'locked')
        os.makedirs(cls.locked)
        os.chmod(cls.locked, 0)

    @classmethod
    def tearDownClass(cls):
        os.chmod(cls.locked, 0o755)
        shutil.rmtree(cls.temp)

    def assertDecision(self, expected, command, cwd=None, reason=None):
        out, code = run(command, cwd=cwd or self.repo, env=self.env)
        self.assertEqual(code, 0, f'non-zero exit for: {command}')
        self.assertEqual(decision(out), expected, f'wrong decision for: {command}')
        if reason:
            self.assertIn(reason, json.loads(out)['hookSpecificOutput']['permissionDecisionReason'])

    def test_files_inside_the_tree_allowed(self):
        """Files inside the tree are ones the Read tool opens without a prompt anyway."""
        self.assertDecision(ALLOW, 'git diff --no-index a.md b.md')
        self.assertDecision(ALLOW, 'git diff --no-index -w --word-diff=plain -U0 -- a.md sub/c.md')
        self.assertDecision(ALLOW, f'git -C {self.repo} diff --no-index --stat {self.repo}/a.md b.md')
        self.assertDecision(ALLOW, 'git diff --no-index -- /dev/null /dev/null')
        self.assertDecision(ALLOW, 'git diff --no-index /dev/null a.md')

    def test_link_inside_the_tree_allowed(self):
        """Git prints a link's text rather than its target, so the target's location is moot."""
        self.assertDecision(ALLOW, 'git diff --no-index hosts-link a.md')

    def test_directories_inside_the_tree_allowed(self):
        """Git prints links inside a directory as their text, so only the files need checking."""
        self.assertDecision(ALLOW, 'git diff --no-index --stat=200 left right')
        self.assertDecision(ALLOW, 'git diff --no-index left/nested sub')
        self.assertDecision(ALLOW, 'git diff --no-index sub a.md')
        self.assertDecision(ALLOW, 'git diff --no-index left left/x.php')

    def test_directories_holding_something_unreadable_ask(self):
        self.assertDecision(ASK, 'git diff --no-index left with-secret',
                            reason='`deep/.npmrc`, which settings.json denies the Read tool')
        self.assertDecision(ASK, 'git diff --no-index with-fifo right',
                            reason='`pipe`, which is not a regular file, directory, or link')
        self.assertDecision(ASK, 'git diff --no-index with-locked right',
                            reason='holds a folder this hook could not list')

    def test_link_at_the_compared_path_asks(self):
        """Against a file, git opens `<directory>/<basename>`, following a link there."""
        self.assertDecision(ASK, 'git diff --no-index fifo-links a.md',
                            reason='git would compare `a.md` with `a.md` in `fifo-links`')
        self.assertDecision(ASK, 'git diff --no-index /dev/null fifo-links',
                            reason='git would compare `/dev/null` with `null` in `fifo-links`')

    def test_end_of_options_asks(self):
        """git counts paths after `--end-of-options` differently than options before it."""
        reason = '`--end-of-options` changes which words git diff reads as paths'
        for command in (
            'git diff --no-index --end-of-options -d/../../plain left right',
            'git diff --end-of-options -d /private/etc hosts',
            'git diff --end-of-options --no-index ../outside hosts',
            'git diff --no-index --end-of-options left right',
        ):
            with self.subTest(command=command):
                self.assertDecision(ASK, command, reason=reason)

    def test_walk_budget(self):
        """One budget covers every directory on the line, and running out of it asks."""
        spec = importlib.util.spec_from_file_location('file_command_permissions', SCRIPT)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        left = os.path.join(self.repo, 'left')
        self.assertIsNone(hook.no_index_directory_reason(left, [], hook.NoIndexWalkBudget()))

        shared = hook.NoIndexWalkBudget(max_entries=5)
        self.assertIsNone(hook.no_index_directory_reason(left, [], shared))
        self.assertEqual(hook.no_index_directory_reason(left, [], shared),
                         'holds too many files to check')

        expired = hook.NoIndexWalkBudget(seconds=-1)
        self.assertEqual(hook.no_index_directory_reason(left, [], expired),
                         'took too long to check')

    def test_files_that_can_leave_the_tree_ask(self):
        self.assertDecision(ASK, 'git diff --no-index dir-link a.md')
        self.assertDecision(ASK, 'git diff --no-index dir-link/ a.md')
        self.assertDecision(ASK, 'git diff --no-index fifo a.md')
        self.assertDecision(ASK, 'git diff --no-index ../a.md c.md',
                            cwd=os.path.join(self.repo, 'sub'))
        self.assertDecision(ASK, 'git diff --no-index -- ../outside a.md')
        self.assertDecision(ASK, 'git diff --no-index a.md - b.md')
        self.assertDecision(ASK, 'git diff --no-index a.md $HOME/x')
        self.assertDecision(ASK, 'git diff --no-index a.md sub/*.md')
        self.assertDecision(ASK, 'git diff --no-index -- - a.md')
        self.assertDecision(ASK, 'git diff --no-index a.md')
        self.assertDecision(ASK, 'git diff --no-index a.md b.md sub/c.md')

    def test_files_the_read_tool_is_denied_ask(self):
        """settings.json denies the Read tool these, so git mustn't print them either."""
        self.assertDecision(ASK, 'git diff --no-index auth.json /dev/null')
        self.assertDecision(ASK, 'git diff --no-index a.md .npmrc')
        self.assertDecision(ASK, 'git diff --no-index .env /dev/null')
        self.assertDecision(ASK, 'git diff --no-index private/key /dev/null')
        self.assertDecision(ASK, 'git diff --no-index ../.env /dev/null',
                            cwd=os.path.join(self.repo, 'sub'))

    def test_unreadable_user_settings_ask(self):
        out, _ = run('git diff --no-index a.md b.md', cwd=self.repo,
                     env={**os.environ, 'HOME': os.path.join(self.temp, 'missing')})
        self.assertEqual(decision(out), ASK)

    def test_files_outside_any_repository_ask(self):
        """Outside a repository git diff and git grep both read whatever the operands name."""
        plain = os.path.join(self.temp, 'plain')
        self.assertDecision(ASK, f'git -C {plain} diff hosts passwd')
        self.assertDecision(ASK, f'git -C {plain} diff --src-prefix x/ hosts passwd')
        self.assertDecision(ASK, f'git -C {plain} grep secret')

    def test_grep_beyond_the_index_asks(self):
        self.assertDecision(ASK, f'git grep --no-index secret {self.temp}')
        self.assertDecision(ASK, 'git grep --no-i -h secret .')
        self.assertDecision(ASK, 'git grep --untracked --no-exclude-standard secret')
        self.assertDecision(ASK, f'git grep -f {self.home}/.claude/settings.json')
        self.assertDecision(ASK, 'git grep -nf patterns.txt')
        self.assertDecision(ALLOW, 'git grep -n secret')

    def test_dash_c_to_another_repository_asks(self):
        """A `-C` moves git, but not the tree the session's Read tool is scoped to."""
        self.assertDecision(ASK, f'git -C {self.other_repo} diff --no-index a.md /dev/null')

    def test_planted_bare_repository_asks(self):
        """A bare repository's `config` can name a program git runs, so it asks wherever it is."""
        bare = os.path.join(self.repo, 'planted')
        os.makedirs(os.path.join(bare, 'objects'))
        os.makedirs(os.path.join(bare, 'refs'))
        Path(bare, 'HEAD').write_text('ref: refs/heads/main\n')
        Path(bare, 'config').write_text('[diff]\n\texternal = sh /dev/null\n')
        try:
            reason = 'outside any `.git` folder'
            self.assertDecision(ASK, 'git -C planted diff --no-index ../a.md ../b.md',
                                reason=reason)
            self.assertDecision(ASK, 'git -C planted log', reason=reason)
            self.assertDecision(ASK, 'git diff --no-index ../a.md ../b.md', cwd=bare,
                                reason=reason)
            self.assertDecision(ALLOW, 'git -C sub diff --no-index c.md ../a.md')
        finally:
            shutil.rmtree(bare)

    def test_planted_dot_git_name_lookalike_asks(self):
        """A trailing space must survive, or `.git ` would pass as a real `.git` folder."""
        lookalike = os.path.join(self.repo, 'spaced', '.git ')
        os.makedirs(os.path.join(lookalike, 'objects'))
        os.makedirs(os.path.join(lookalike, 'refs'))
        Path(lookalike, 'HEAD').write_text('ref: refs/heads/main\n')
        Path(lookalike, 'config').write_text('[core]\n\trepositoryformatversion = 0\n')
        try:
            self.assertDecision(ASK, "git -C 'spaced/.git ' log",
                                reason='outside any `.git` folder')
        finally:
            shutil.rmtree(os.path.join(self.repo, 'spaced'))

    def test_repository_where_a_sandboxed_command_can_write_asks(self):
        """The sandbox only stops `.git` inside the project, not under the OS temp directory."""
        temp_repo = tempfile.mkdtemp(prefix='planted-temp-repo-')
        try:
            git(temp_repo, 'init', '-q')
            self.assertDecision(ASK, f'git -C {temp_repo} log',
                                reason='where a sandboxed command can write')
        finally:
            shutil.rmtree(temp_repo)

    def test_dash_c_that_the_shell_expands_asks(self):
        """A `~` directory in the cwd must not stand in for the home directory bash goes to."""
        self.assertDecision(ASK, 'git -C ~ diff --no-index a.md /dev/null')
        self.assertDecision(ASK, 'git -C ~/ diff a.md b.md')
        self.assertDecision(ASK, 'git -C $HOME log')
        self.assertDecision(ASK, 'git -C su* status')


if __name__ == '__main__':
    unittest.main()
