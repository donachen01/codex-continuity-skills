---
name: handoff
description: Use when a user asks to continue, resume, inspect previous progress, pause, stop, save progress, hand off work, or preserve recovery context across Codex sessions
---

# Handoff

Use this skill to preserve or recover the minimum context needed for the next
Codex session to continue well. A handoff is a recovery snapshot, not a
transcript.

The v0.2 format borrows the useful part of RICO-style continuity:

- `Current Line`: the active thread to wake first.
- `Wake Cues`: short triggers that explain when this snapshot matters.
- `Origin`: where the snapshot or decision came from.
- `Boundary Check`: what can be shared and what must stay private.
- `Next One Thing`: the smallest concrete action for the next session.

The v0.3 format adds real-engineering continuity discipline:

- `Source Of Truth`: what wins when code, docs, tests, or memory disagree.
- `Ownership Boundary`: which layer owns which behavior.
- `Canonical Docs`: current documents to read first.
- `Deprecated Context`: stale docs or old assumptions that should not drive work.
- `Evidence Pack`: real logs, replay data, diagnostic state, reports, and commands.
- `Verification Tier`: not run, static check, smoke, regression, pressure, real
  replay, or real run.
- `Conclusion Boundary`: what the evidence proves and what it does not prove.

## State Files

Default project-local paths:

- Current snapshot: `.codex/handoff/current.md`
- Archive snapshots: `.codex/handoff/archive/YYYY-MM-DD-HHMM-<slug>.md`

If the project defines different continuity paths in `AGENTS.md` or another
project instruction file, follow the project instruction.

For the complete v0.1 snapshot format, read
`references/handoff-format.md` when creating or substantially updating a
handoff.

Optional helper:

- `scripts/handoff.py save`: writes `current.md` and a timestamped archive.
  Run `python3 scripts/handoff.py save --help` from the skill directory or pass
  the script path from a project root.

## Continue Or Resume Workflow

When the user asks to continue, resume, pick up previous work, inspect progress,
or determine what remains:

1. Read project instructions first if they are already in context or easy to
   locate.
2. Read `.codex/handoff/current.md` before reading other continuity state.
3. If a backlog file exists, read it after the handoff.
4. Wake only the bounded context needed for the current cue; do not reload long
   archives by default.
5. Summarize the goal, current line, source of truth, ownership boundary,
   blockers, boundary notes, verification tier, and next one thing briefly when
   those sections exist.
6. Start the highest-priority unblocked next action unless the user asked only
   for a status report.

Do not rewrite the handoff during resume unless new progress is made or the
user asks to save progress.

## Save Or Pause Workflow

When the user asks to pause, stop, save progress, hand off, end the session, or
preserve context:

1. Inspect the current workspace state relevant to the task.
2. Write `.codex/handoff/current.md` using the v0.1 snapshot format.
3. Archive the same snapshot under `.codex/handoff/archive/`.
4. Record validation evidence exactly as it stands, including commands not run.
5. Add wake cues and origin when they will help a future session load the right
   context.
6. Add a boundary check. Publish reusable methods and synthetic examples; keep
   private stories, transcripts, credentials, and identity-specific details out
   of public artifacts.
7. For multi-layer systems, record source of truth and ownership boundary. A
   future session should know whether to fix the engine, UI, adapter, docs, or
   tests instead of patching the wrong layer.
8. For real bug fixes or user-reported regressions, record an evidence pack:
   original event/log source, diagnostic state, test input, command, output, and
   review artifact path.
9. Record verification tier and conclusion boundary. Do not claim real-world
   behavior from smoke tests or partial pressure runs.
10. Note blockers, next one thing, and concrete next steps.
11. If a backlog protocol exists, sync unfinished next steps into it.

Keep the snapshot concise and recovery-oriented. Prefer specific file paths,
decisions, commands, and next actions over narrative history.

## Quality Bar

A good handoff lets a fresh Codex session answer these questions in under a
minute:

- What is the user trying to accomplish?
- What line of work should wake first?
- What changed already?
- What evidence exists?
- What is the strongest verification tier actually supported?
- What should not be concluded from the evidence?
- What can or cannot be shared?
- Which source of truth and ownership boundary should guide the next fix?
- What is blocked?
- What should happen next?

Avoid:

- Chat transcripts.
- Vague next steps such as "continue implementation".
- Claims that validation passed without fresh evidence.
- Claims that a smoke test proves real production or real-player behavior.
- Fix instructions that cross ownership boundaries without saying why.
- Private details copied into examples or public docs.
- Long background sections that do not affect recovery.
