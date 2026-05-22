---
name: backlog
description: Use when a user asks to show, inspect, choose, add, update, defer, block, unblock, prioritize, or complete pending project work in a Codex continuity queue
---

# Backlog

Use this skill to maintain a project-local queue of actionable unfinished work.
The backlog answers: what remains, what matters most, and what finish condition
proves an item is done.

The v0.2 queue can optionally carry RICO-style continuity metadata:

- `lane`: broad work stream.
- `decision_family`: reusable class of decision.
- `cues`: short triggers that help select the right item.
- `origin`: where the item came from.
- `boundary`: what can be shared and what must stay private.

The v0.3 queue can also carry real-engineering evidence metadata:

- `decision_status`: confirmed, default, or needs_decision.
- `authority`: source of truth for the item.
- `evidence_required`: evidence that must exist before completion.
- `test_tier`: smoke, regression, pressure, real_replay, or real_run.
- `docs_to_update`: canonical docs that must be updated with behavior changes.
- `real_case_required`: original real log/replay/diagnostic evidence required.
- `extension_case_required`: one same-class expanded case required.

## State File

Default project-local path:

- Queue: `.codex/backlog/queue.json`

If the project defines a different path in `AGENTS.md` or another project
instruction file, follow the project instruction.

For the complete v0.1 schema, read `references/backlog-format.md` before
creating or structurally editing the queue.

Optional helper:

- `scripts/backlog.py`: supports `init`, `add`, and `done` operations for the
  v0.1 queue. Run `python3 scripts/backlog.py --help` from the skill directory
  or pass the script path from a project root.

## Read Or Choose Workflow

When the user asks to show the backlog, inspect pending work, decide what is
next, continue previous work, or determine what remains:

1. Read `.codex/backlog/queue.json`.
2. Preserve existing item order unless sorting is only for the response.
3. Treat `active` and `pending` items as runnable.
4. Skip `blocked`, `deferred`, and `done` items when choosing next work unless
   no runnable item exists.
5. Use cues, lane, or decision family as an optional tie-breaker when the user
   names a specific kind of work, such as privacy, eval, install, or resume.
6. Choose the highest-priority unblocked item, then summarize its context,
   acceptance criteria, origin, authority, decision status, evidence
   requirements, test tier, docs to update, and boundary note if present.
7. Start work unless the user asked only for status.

If a handoff snapshot exists and the user is resuming a previous session, read
the handoff first, then the backlog.

## Update Workflow

When adding, updating, blocking, deferring, reordering, or completing work:

1. Read the existing queue before editing.
2. Update only the relevant items.
3. Keep every item actionable: title, context, and acceptance must describe a
   finishable unit of work.
4. Update the queue `updated_at` and each changed item `updated_at`.
5. Add optional lane, decision family, cues, origin, or boundary fields when
   they will help future recovery.
6. Add authority, decision status, evidence requirements, test tier, docs to
   update, real case, or extension case fields for rule, AI, scoring, workflow,
   adapter, or user-reported bug work.
7. Add a short note when the reason for the change will help future recovery.
8. Write valid, pretty-printed JSON.
9. Re-parse the file after editing to verify JSON validity.

Use new ids in the form `BL-000N`, where `N` is one greater than the highest
existing numeric backlog id.

## Status And Priority

Statuses:

- `pending`: ready to start.
- `active`: currently being worked.
- `blocked`: cannot proceed until a blocker is resolved.
- `deferred`: intentionally postponed.
- `done`: completed.

Priorities:

- `high`
- `normal`
- `low`

Use `normal` when the user does not specify priority.

## Quality Bar

A good backlog item is small enough to start now and clear enough to finish
without rediscovering the whole conversation.

Avoid:

- Vague titles such as "continue work".
- Acceptance criteria that only repeat the title.
- Large multi-feature items when separate items would be clearer.
- Dropping old notes or fields while editing one item.
- Marking an item `done` without validation evidence in its notes or the
  current handoff when validation was relevant.
- Marking a real replay bug done without the original real evidence and one
  same-class extension case when those fields are required.
- Using deprecated docs as implementation authority without confirming the
  current source of truth.
- Letting a smoke test close work whose required `test_tier` is stronger.
