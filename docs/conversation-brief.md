# Conversation Brief

## Origin

The user wants to create first-version Codex skills named `handoff` and
`backlog`.

The skills should be independent, but they should share one `.codex` state
directory inside each project that uses them.

## User Goal

Build a practical Codex continuity workflow:

- `handoff` is a cross-session recovery snapshot.
- `backlog` is an actionable pending-work queue.
- Together they let Codex continue across old sessions, new sessions, context
  compaction, interruptions, and future work without losing progress.

## Agreed Landing Model

The user agreed that the most practical landing model is:

1. Install `handoff` and `backlog` skills.
2. Add project-level continuity rules to `AGENTS.md`.
3. Save recovery state in `.codex/handoff/current.md`.
4. Save actionable pending work in `.codex/backlog/queue.json`.
5. Use natural language triggers:
   - "continue previous work"
   - "save progress"
   - "show backlog"
   - "what is the next task?"
   - "mark this done"
6. Codex reads/writes the continuity files automatically when those triggers
   apply.

## Design Direction

The first version should stay lightweight:

- Two independent skill folders.
- A shared `.codex` state protocol.
- Markdown handoff snapshots.
- JSON backlog queue.
- Small deterministic scripts where they reduce schema mistakes.
- Pressure scenarios to validate agent behavior.

Do not start with a database, web UI, GitHub sync, or complex multi-agent
orchestration. Those can come after the simple loop works.

## Desired Repository Shape

Candidate structure:

```text
skills/
  handoff/
    SKILL.md
    scripts/
      create_handoff.py
    references/
      handoff-format.md
  backlog/
    SKILL.md
    scripts/
      backlog.py
    references/
      backlog-format.md
examples/
tests/
AGENTS.md
README.md
```

## Key Product Principle

The user should only need to remember two phrases for the main loop:

```text
continue previous work
save progress
```

