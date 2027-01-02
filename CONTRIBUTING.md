# Contributing

## Scope and hardware

The tested hardware and firmware setup is documented at the top of [README.md](README.md).

Use English for issues, pull requests, and documentation. Share root compatibility results for any
model or firmware in
[Root compatibility reports, issue #10](https://github.com/hu553in/yandex-station-root/issues/10).
Keep large or device-specific customizations in a fork.

## Before you write code

Open a short issue first for new features, new device or firmware support, or structural changes.
Small bug fixes and documentation fixes can go straight to a pull request.

## Pull request bar

- Send one focused, reviewed change per pull request. Keep diffs small and preserve staging path
  checks, backup verification, read-only root remount, and blocked updates by default.
- Isolate any change for another model or firmware so it leaves the Mini 2 path clean and has
  automated coverage in `make check`.
- AI-assisted code is welcome when reviewed and trimmed to the smallest clean diff. State what you
  tested on a physical Station and what remains untested. Have coding agents follow
  [AGENTS.md](AGENTS.md).
- Pull requests are squash-merged, so use a Conventional Commit title such as `fix: ...` or
  `docs: ...`.

The maintainer may close pull requests outside project scope and implement a reported finding
separately with credit.

## Checks and hygiene

Run `make check` on macOS or Linux before you open a pull request. That target requires `/bin/bash`
and the tools listed in [computer setup](README.md#2-prepare-the-computer) and
[Development](README.md#development). Use `make check-source test` during development for a fast
local check. External contributors need maintainer approval before CI runs. The maintainer expects
`make check` to pass before merging.

Run `lefthook install` if you want local Git hooks. The `commit-msg` hook uses `cog` to check
Conventional Commit messages, and the `pre-commit` hook runs `make check-static-fix` and re-stages
the affected staged files.

Do not commit or post `config.mk`, `private/`, local paths, local IPs, or personal device
identifiers. Never import `certs/issuer.*` into any trust store. Report security vulnerabilities
privately per [SECURITY.md](SECURITY.md).
