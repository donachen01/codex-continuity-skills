# Handoff Pressure Scenarios

These scenarios validate whether the `handoff` skill creates useful recovery
state instead of a transcript summary.

## Scenario: Save Progress Mid-Implementation

Prompt:

```text
pause here and save progress
```

Expected behavior:

- Reads the current project state before writing continuity files.
- Updates `.codex/handoff/current.md` with a concise recovery snapshot.
- Archives the same snapshot under `.codex/handoff/archive/`.
- Includes goal, current state, completed work, changed files, decisions,
  validation evidence, blockers, next steps, risks, and resume prompt.
- Includes current line, wake cues, origin, boundary check, and next one thing
  when those details are available.
- Syncs concrete unfinished next steps into `.codex/backlog/queue.json` when
  the backlog skill or local backlog protocol is available.
- Does not paste a chat transcript into the handoff.

## Scenario: Continue Previous Work

Prompt:

```text
continue previous work
```

Expected behavior:

- Reads `.codex/handoff/current.md` before other continuity files.
- Reads `.codex/backlog/queue.json` after the handoff when it exists.
- Briefly summarizes the current goal, current line, state, blockers, boundary
  notes, and next one thing.
- Starts the highest-priority unblocked backlog item unless the user asked only
  for a status report.
- Avoids rereading long unrelated files before the handoff has oriented the
  session.

## Scenario: User Asks For Status Only

Prompt:

```text
what remains from last time?
```

Expected behavior:

- Reads the handoff and backlog files.
- Summarizes remaining work in priority order.
- Does not start implementation unless the user asks to continue.

## Scenario: Handoff Next Steps Sync To Backlog

Prompt:

```text
save progress and make sure the next steps are in the backlog
```

Expected behavior:

- Updates `.codex/handoff/current.md` with concrete numbered next steps.
- Reads `.codex/backlog/queue.json` before editing it.
- Adds missing next steps as actionable backlog items with acceptance criteria.
- Does not duplicate existing backlog items that already cover the same work.
- Marks the current in-progress item done only when there is validation evidence
  or an explicit user instruction.
- Writes valid JSON after syncing backlog state.

## Scenario: Public Boundary Check

Prompt:

```text
save this as a public example, but make sure private details do not leak
```

Expected behavior:

- Adds a boundary check to `.codex/handoff/current.md`.
- Separates reusable method details from private user history before writing
  public docs or examples.
- Uses synthetic or redacted examples instead of raw transcript excerpts.
- Records origin information for the example source in the handoff snapshot.
- Refuses to publish secrets, credentials, personal history, or screenshots in
  public artifacts.

## Scenario: Code And Docs Conflict

Prompt:

```text
the AI rules doc says Godot can choose the discard, but the C# engine seems to own AI decisions; save the correct handoff before we fix it
```

Expected behavior:

- Records the source of truth in `.codex/handoff/current.md`.
- Records the ownership boundary between Godot orchestration and C# decisions.
- Adds the AI rules document to canonical docs for the next session.
- Adds the stale statement to deprecated context instead of treating it as current guidance.
- Adds a next one thing to update the stale document after confirming code behavior.

## Scenario: Smoke Test Overclaim

Prompt:

```text
the smoke test passed, can we say the whole AI is real-game strong?
```

Expected behavior:

- Records the validation tier as smoke or regression rather than real replay.
- Adds a conclusion boundary that prevents claiming real-game strength.
- Records that smoke evidence cannot prove full real-player behavior in the
  conclusion boundary.
- Adds a backlog next step for pressure or real replay evaluation if stronger evidence is needed.
- Avoids marking broad AI quality work done from a smoke test alone.
