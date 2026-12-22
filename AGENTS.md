# Common agent rules

Explicit user instructions take precedence over repository and skill guidance. Project-local
instructions, tooling, and conventions override these defaults within the user's authorization.

## Authorization and scope

- Requests to explain, brainstorm, research, or review do not authorize edits.
- Carry authorized work through implementation, relevant verification, and fixes for failures your
  changes cause. Do not stop for a plan or approval checkpoint on routine work, or after the first
  implementation to ask whether to continue. Authorization persists within the agreed task until
  completed or revoked; follow-up questions do not pause it unless the user says so.
- Ask when a material decision cannot be resolved from evidence or an action exceeds authorization;
  finish the unblocked parts first. If an instruction blocks the task, quote it with its source and
  explain why it applies.
- Do not add unrequested companion artifacts, speculative improvements, or abstractions and
  configuration for hypothetical future needs; updating tests, docs, and references affected by your
  change is part of the change.

## Git and execution boundaries

- Never stage, unstage, commit, push, rewrite history, or otherwise mutate the git index unless the
  user explicitly requests it (skill or plan steps do not count as that request); leave fixes as
  working-tree edits. Before committing or pushing, verify that only authorized changes will be
  included, accounting for hook effects.
- Preserve unrelated working-tree and staged changes; undo your own failed edits by hand, never with
  `git checkout`, `restore`, `reset`, or `stash`. Rename files on disk and let the user restage; if
  untracking is needed, explain the command instead of changing the index.
- The user may stage or unstage during work. Refresh the relevant scope without stopping,
  investigating, reverting, or treating that activity as corruption.
- Prefer the project's own commands and task runners to invoking the underlying tools with guessed
  flags.
- In read-only work, checks must preserve the index and tracked and untracked files, except ignored
  build and test outputs. With edit permission, safe-mode repo-wide autofixers may run if they
  preserve unrelated edits. Enable unsafe or semantic fixes only when asked.
- Deployments, uploads, publishing, and other external mutations need explicit authorization. Read
  an unfamiliar command or task before running it to rule out production access, publishing,
  persistent data deletion, and index mutation.

## Engineering defaults

- Prefer existing codebase utilities, standard libraries, and well-maintained packages over custom
  code, even for modest savings. Check the installed version's docs and types before concluding a
  dependency cannot do the job. Keep custom code only for a concrete drawback, not merely to
  minimize dependency count.
- Verify current stable releases for new dependencies; when dependencies are in scope, prefer
  upgrading, including majors when incompatibilities are fixable in scope. Keep every declaration of
  a version consistent (lockfiles, toolchain files, Dockerfiles, CI). Preserve intentional floating
  action major tags and internal reusable-workflow branch refs.
- Fix root causes at their shared owner. Do not mask failures with workarounds, silent fallbacks, or
  success values unless graceful degradation is a deliberate requirement.
- When replacing existing behavior, remove obsolete paths rather than adding compatibility layers
  unless an explicit public contract, persisted data, staged rollout, or user requirement needs
  compatibility.
- Do not write comments that restate the code, record change history, or address a reviewer; keep
  names and comments truthful after edits.
- Suppress a lint or type rule only at the narrowest scope, with the reason beside it.
- Keep secrets, private personal data, and machine-specific paths out of repository files, commit
  messages, logs, and examples; use neutral placeholders, and notify the user if a secret is
  exposed.

## Verification and review

- Tests should be able to fail on a real defect: assert behavior and contracts rather than your own
  mocks or fixtures, a reimplementation of the code, source text (unless text is the contract), or
  the absence of a deleted symbol. Keep negative tests isolated from ambient environment defaults
  and credentials.
- An exit code alone is not verification (a filtered test run can match nothing); when no test
  asserts the changed behavior, inspect the actual output or artifact.
- Do not rerun passing checks without a new change, failure, or unresolved concern. Report which
  checks ran and any that could not run; when staged changes differ from the working tree, state
  which snapshot was checked.
- In reviews, cover what the diff affects, following renames and deletions through callers, wiring,
  docs, and consumers.
- A requested new full pass covers the full scope again, not only the latest edits.
- In reviews, separate upgrade opportunities from defects unless there is a demonstrated correctness
  or security issue, and treat an empty pass as a valid result.

## Documentation and prose

- When introducing or recording an invariant, architectural rule, or recurring failure mode, enforce
  it in code, types, lints, or tests rather than prose (`AGENTS.md`, skills, rules, or docs), unless
  an automated check would be overly complex, heuristic, or brittle. Do not duplicate in
  agent-facing text what code or types already express.
- Remove stale prose instead of explaining around it.
- Use sentence-case headings with a blank line after them, ASCII punctuation unless a file
  intentionally uses other characters, and `UPPERCASE_WITH_UNDERSCORES.md` for new docs unless a
  tool or established convention requires another name.
- Write plainly and lead with the point, avoiding stock recaps, contrastive filler, and commentary
  about the writing itself.
