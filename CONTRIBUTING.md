# Contributing

## Scope and hardware

The verified working setup is a Station Mini 2 (`YNDX-00020`) with firmware
`0.369.1.46.4778262943.20261013.299`.

Use English for issues, pull requests, and documentation. Route hardware topics by purpose:

- Share root compatibility results for any model or firmware in
  [Root compatibility reports, issue #10](https://github.com/hu553in/yandex-station-root/issues/10).
- Open a short issue before writing code if you want to propose minimal support for another model or
  firmware.
- Keep large or device-specific customizations in a fork.

## Before you write code

Open a short issue first for new features, new device or firmware support, or structural changes.
Small bug fixes and documentation fixes can go straight to a pull request.

## Pull request bar

Every pull request must meet these requirements:

- Send one focused change per pull request. Do not combine unrelated fixes, features, and refactors.
- Prefer the simplest clean solution. Keep diffs small and preserve the staging path checks, backup
  verification, read-only root remount, and blocked updates by default.
- Isolate any change for another model or firmware so it stays small, leaves the Mini 2 path clean,
  and has automated coverage in `make check`.
- AI-assisted code is welcome, and unreviewed or bloated diffs are not. Review the whole diff,
  simplify it to the smallest clean change, and state what you tested on a physical Station and what
  remains untested. If you use a coding agent, have it follow [AGENTS.md](AGENTS.md).
- Pull requests are squash-merged, so use a Conventional Commit pull request title such as
  `fix: ...` or `docs: ...`.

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
privately through
[GitHub Security Advisories](https://github.com/hu553in/yandex-station-root/security/advisories/new),
not in public issues.
