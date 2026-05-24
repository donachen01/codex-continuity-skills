# AGENTS.md

## Project

This project builds two independent Codex skills, `handoff` and `backlog`, that
share a project-local `.codex` state directory.

## Continuity Rules

This project uses Codex continuity files:

- `.codex/交接/当前.md` stores the latest recovery snapshot.
- `.codex/待办/队列.json` stores actionable pending work.

All newly generated continuity filenames and human-readable file content must
be Chinese. Technical identifiers, commands, code paths, URLs, and legacy
migration reads may remain non-Chinese only when needed for accuracy.

The continuity model is intentionally lightweight. Use RICO-style semantics
where useful:

- Roadmap: backlog `线路` and `决策族`.
- Intent: handoff goal and backlog context.
- Cue: handoff `唤醒线索` and backlog `唤醒线索`.
- 来源: source type and source reference for decisions or work items.

For real engineering projects, preserve source-of-truth and evidence discipline:

- Record which code, document, test, log, or maintainer decision is authoritative.
- Record ownership boundaries between layers so future sessions fix the right
  module instead of patching around it.
- Distinguish canonical docs from deprecated or historical context.
- For real bug reports, require original logs/replay/diagnostic state and one
  same-class extension case when practical.
- Distinguish validation tiers: static_check, smoke, regression, pressure,
  real_replay, and real_run. Do not overclaim beyond the strongest evidence.

When the user asks to continue, resume, pick up previous work, inspect progress,
or determine what remains:

1. Use the `handoff` skill if available.
2. Read `.codex/交接/当前.md` first.
3. Use the `backlog` skill if available.
4. Read `.codex/待办/队列.json` second.
5. Wake only the bounded context needed for the current request; do not reload
   archives or long docs by default.
6. Summarize the current line, state, source of truth, ownership boundary,
   blockers, boundary notes, verification tier, conclusion boundary, and next
   one thing briefly when those details exist.
7. Start the highest-priority unblocked backlog item unless the user asks only
   for a status report.

When the user asks to pause, stop, save progress, hand off, or end the session:

1. Use the `handoff` skill if available.
2. Update `.codex/交接/当前.md`.
3. Archive a timestamped handoff.
4. Include validation evidence exactly as it stands.
5. Include a public/private boundary check when context may later be reused in
   docs, examples, issues, or a public repository.
6. Include source of truth, ownership boundary, evidence pack, verification
   tier, and conclusion boundary when they are relevant.
7. Sync concrete unfinished next steps into `.codex/待办/队列.json`.

Do not automatically read long continuity files for unrelated new tasks unless
the user asks to continue, resume, inspect progress, manage pending work, pause,
save progress, or hand off.

When marking backlog items done, include validation evidence in the item note,
handoff validation section, or final response. Say `Not run` with a reason
instead of implying checks passed.

Do not mark work done if its backlog item requires a stronger evidence tier than
the checks actually run. For example, a smoke test does not satisfy
`real_replay`, and a simplified fixture does not satisfy `需要真实案例`.

## Implementation Guidance

- Keep v0.1 lightweight and file-based.
- Do not add a database, web UI, GitHub sync, or complex multi-agent scheduler.
- Prefer concise skills with progressive disclosure.
- Put heavy details in `references/`.
- Use small scripts only where deterministic file updates reduce mistakes.
