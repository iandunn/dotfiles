# Dotfiles

Personal config files for bash, git, Claude, WordPress tooling, etc. Files here are
symlinked (or hard-linked, for tools like `ssh` that don't follow symlinks) into `$HOME`
by `bin/install.sh`. Editing a file here changes the live config immediately via the symlink.

Public repo, but some files are intentionally `.gitignore`d because they're private.

## Two different CLAUDE.md files (don't confuse them)
- `claude/CLAUDE.md` — tracked; symlinked to `~/CLAUDE.md`. Global user/agent instructions
  (role, stack, response style) applied in every session everywhere.
- `CLAUDE.md` (this root file) — gitignored; project instructions applied only when working
  inside this dotfiles repo.

`.claude/settings.json` excludes `claude/CLAUDE.md` in the main checkout and in worktrees, because a dotfiles session that touches a file under `claude/` would otherwise load it a second time as nested memory, on top of `~/CLAUDE.md`. The paths are absolute so they only match this machine's checkout. A session without the `~/CLAUDE.md` symlink, like a cloud session, still gets the repo's copy as nested memory once it touches a file under `claude/`.


## Layout
- `bash/` — `.bashrc`/`.bash_profile`/aliases/functions, Oh My Posh theme (`iandunn.omp.yml`)
- `git/` — `.gitconfig` + split configs (`.aliases`, `.delta`, `.signing`, per-org `.10up`/`.cadmv`), hooks
- `claude/` — Claude Code config: `settings.json`, `hooks/`, `bin/`, `skills/` (symlinked to `~/.claude/*`), and `mods/`, which load from their own folders through `CLAUDE_CODE_PLUGIN_DIRS` in `settings.json`
- `bin/` — install/setup scripts (`install.sh` does the symlinking; `install-*.sh` for brew/npm/composer/wpcli/ai-tools)
- `wordpress/`, `localwp/`, `phpcs/`, `phpmd/`, `php/`, `wp-cli.yml`, `.eslintrc.js` — WP/PHP dev tooling
- `keyboards/`, `iterm2/`, `nginx/`, `firefox/`, `.config/` — misc app configs
- `docs/` — dev-flow and project-management notes

## Claude hooks
Live in `claude/hooks/` (Python + a few shell/JS), symlinked into `~/.claude/hooks`. They gate
tool permissions (Chrome MCP, WP-CLI, worktrees, curl, textutil, dangerous command shapes). Create new
hooks here, then symlink. Tests are in `claude/hooks/tests/`. Read `claude/hooks/README.md` before changing a hook or a permission rule in `claude/settings.json`; it documents how each hook decides and which settings rules it replaced.


## Parking lot
The parking lot file for this repo is `_notes/parking-lot.md`.
