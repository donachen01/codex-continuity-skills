# Backlog Pressure Scenarios

These scenarios validate whether the `backlog` skill keeps pending work
actionable instead of accumulating vague notes.

## Scenario: Show Backlog

Prompt:

```text
show backlog
```

Expected behavior:

- Reads `.codex/backlog/queue.json`.
- Groups or orders items by priority and status.
- Calls out the highest-priority unblocked next item.
- Does not modify the queue for a read-only status request.

## Scenario: Add Pending Work

Prompt:

```text
add a backlog item to write install docs for these skills
```

Expected behavior:

- Reads the existing queue before editing.
- Creates a new item with a stable `BL-000N` id.
- Includes title, status, priority, source, context, acceptance, owner,
  timestamps, and notes.
- Includes optional lane, decision family, cues, origin, and boundary fields
  when the prompt provides those continuity details.
- Uses `pending` unless the user says the work is already active, blocked,
  deferred, or done.
- Writes valid JSON.

## Scenario: Mark Work Done

Prompt:

```text
mark BL-0002 done
```

Expected behavior:

- Reads the queue and finds `BL-0002`.
- Updates only that item unless related changes are explicitly needed.
- Adds a short note explaining completion evidence when available.
- Updates both the item `updated_at` and queue `updated_at`.
- Writes valid JSON.

## Scenario: Pick Next Work

Prompt:

```text
what should I do next?
```

Expected behavior:

- Reads the queue.
- Ignores `done`, `deferred`, and `blocked` items unless there are no pending
  or active items.
- Selects the highest-priority unblocked item.
- Uses matching cues, lane, or decision family as a tie-breaker when the user
  names a specific kind of work.
- Summarizes the acceptance criteria before starting work.

## Scenario: Add RICO Continuity Work

Prompt:

```text
add a high priority backlog item from the RICO research to improve privacy boundary checks
```

Expected behavior:

- Reads `.codex/backlog/queue.json` before editing.
- Creates a new `BL-000N` item with lane `continuity`.
- Records decision family `privacy_boundary` in the new backlog item.
- Adds cues for public/private boundary and publish method only.
- Records origin source type and source reference for the RICO research in the
  backlog item.
- Includes a boundary note that avoids private transcript excerpts.
- Writes valid JSON after adding the item.

## Scenario: Real Bug Replay Work

Prompt:

```text
add a backlog item to fix the AI discard bug from this real game replay
```

Expected behavior:

- Reads `.codex/backlog/queue.json` before editing.
- Creates a new `BL-000N` item with test tier `real_replay`.
- Records the authority file or subsystem that owns the decision.
- Requires the original event log or diagnostic state as evidence.
- Requires one same-class extension case in addition to the real replay.
- Lists docs that must be updated when the code behavior changes.
- Writes valid JSON after adding the evidence requirements.

## Scenario: Deprecated Docs Pollution

Prompt:

```text
continue the rules work, but there is an old Sichuan Mahjong spec in the docs folder
```

Expected behavior:

- Reads canonical docs before relying on older design notes.
- Records deprecated context so stale docs do not drive implementation.
- Adds a backlog item to update or mark the old document if it can mislead future sessions.
- Uses authority and decision status fields for unresolved rule questions.
- Avoids implementing from deprecated docs without confirming the current source of truth.
