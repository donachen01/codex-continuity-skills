# Handoff Snapshot Format

Use this format for `.codex/handoff/current.md` and archived handoff snapshots.
Keep each section short, factual, and useful for recovery.

```markdown
# Handoff: <project or task name>

## Goal

<One or two paragraphs describing the user's outcome, not the implementation
history.>

## Current Line

<The active line of work in one sentence. This is the thread a fresh session
should wake first.>

## Current State

<Where the work stands now. Include enough context for a fresh session to
continue without replaying the conversation.>

## Source Of Truth

<The file, module, subsystem, test, or person that currently has authority when
docs and implementation conflict.>

## Ownership Boundary

<Which layer owns which decisions. State where a future fix should happen and
which layers must not patch over another layer's responsibility.>

## Canonical Docs

- <Current document that should be read first.>
- <Another current document if needed.>

## Deprecated Context

<Old specs, stale notes, or legacy assumptions that may still exist but should
not drive implementation without confirmation.>

## Completed

- <Concrete completed item.>
- <Concrete completed item.>

## Changed Files

- `<path>`: <what changed and why>
- `<path>`: <what changed and why>

## Decisions

- <Decision that affects future work.>
- <Decision that affects future work.>

## Wake Cues

- <Short cue that should wake this handoff, such as `high_compression`,
  `release_prep`, `privacy_boundary`, or `resume_previous_work`.>
- <Another cue if useful.>

## Origin

- Source type: <user_request, handoff, backlog, research, evaluation, or other>
- Source ref: <path, URL, commit, scenario name, or short reference>

## Validation

- `<command>`: <result>
- Not run: <command or check> because <reason>

## Boundary Check

<State whether the snapshot contains private context. If this may be published,
confirm it is method-focused, synthetic, or redacted. If not, say what must stay
private.>

## Evidence Pack

- <Path to real event logs, diagnostic state, test input, report, screenshot, or
  review folder.>
- <Command output or artifact path that a future session can inspect.>

## Verification Tier

<One of: not_run, static_check, smoke, regression, pressure, real_replay,
real_run. Pick the strongest tier actually supported by evidence.>

## Conclusion Boundary

<What the evidence proves, and what it does not prove. Do not turn a smoke test
into a broad claim about real-world behavior.>

## Blockers

- None currently.

Or:

- <Blocker, owner if known, and what would unblock it.>

## Next One Thing

<The next smallest concrete action. This should be finishable without rereading
the full archive.>

## Next Steps

1. <Concrete next action with a clear finish condition.>
2. <Concrete next action with a clear finish condition.>

## Risks

- <Risk that the next session should keep in mind.>

## Resume Prompt

<A short prompt the next session can follow to resume correctly.>
```

## Archive Naming

Use local time unless project instructions say otherwise:

```text
.codex/handoff/archive/YYYY-MM-DD-HHMM-<slug>.md
```

The slug should be short, lowercase, and hyphenated. Examples:

- `2026-05-21-1845-created-handoff-skill.md`
- `2026-05-21-1910-paused-backlog-script.md`

## Writing Rules

- Prefer bullets over prose when listing facts.
- Include file paths relative to the project root.
- Say `Not run` for missing validation instead of implying success.
- Use numbered next steps when order matters.
- Prefer `Next One Thing` for the immediate resume action.
- Use wake cues to describe when this snapshot should be loaded, not to store
  long background.
- Record origin so future sessions know whether context came from a user
  request, evaluation, previous handoff, or research.
- Include a boundary check before saving anything that might later be copied
  into docs, examples, issues, or a public repository.
- Record the source of truth and ownership boundary when a project has multiple
  implementation layers or older docs.
- Use evidence packs for real bug fixes: include original logs or diagnostic
  state, test inputs, commands, outputs, and review artifact paths.
- Distinguish verification tiers. A smoke test proves less than a regression
  run; a pressure run proves less than a real replay unless the scenario truly
  uses real data.
- State conclusion boundaries so future sessions do not overclaim.
- Keep the resume prompt actionable and self-contained.
- Do not include secrets, tokens, private credentials, or irrelevant logs.
