# Design Notes

## Handoff

`handoff` answers: "How does the next Codex session continue?"

It should create:

- `.codex/handoff/current.md`
- `.codex/handoff/archive/YYYY-MM-DD-HHMM-<slug>.md`

The snapshot should include:

- goal
- current state
- completed work
- changed files
- decisions
- validation evidence
- blockers
- next steps
- risks
- resume prompt

The snapshot should be concise, actionable, and recovery-oriented. It should
not be a transcript.

## Backlog

`backlog` answers: "What unfinished work remains?"

It should create and maintain:

- `.codex/backlog/queue.json`

The queue should contain only actionable tasks. Each item should have:

- id
- title
- status
- priority
- source
- context
- acceptance
- owner
- timestamps
- notes

The initial statuses are:

- `pending`
- `active`
- `blocked`
- `deferred`
- `done`

## Interaction

`handoff` produces next steps.

`backlog` can convert those next steps into queue items.

When resuming work, Codex should read handoff first and backlog second. The
handoff restores context; the backlog selects action.

