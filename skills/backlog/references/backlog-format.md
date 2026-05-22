# Backlog Queue Format

Use this format for `.codex/backlog/queue.json`. The queue is intentionally
small, file-based, and dependency-free.

```json
{
  "version": 1,
  "updated_at": "2026-05-21T18:45:00+08:00",
  "items": [
    {
      "id": "BL-0001",
      "title": "Create the handoff skill first version",
      "status": "pending",
      "priority": "high",
      "source": ".codex/handoff/current.md",
      "context": "Why this work exists and any relevant constraints.",
      "acceptance": "Observable finish condition for this item.",
      "lane": "continuity",
      "decision_family": "resume_flow",
      "cues": ["resume_previous_work", "handoff_readiness"],
      "origin": {
        "source_type": "handoff",
        "source_ref": ".codex/handoff/current.md"
      },
      "boundary": "No private transcript excerpts; publish method only.",
      "decision_status": "confirmed",
      "authority": "dotnet/AI.Core owns AI decisions.",
      "evidence_required": ["original event replay", "same-class extension case"],
      "test_tier": "real_replay",
      "docs_to_update": ["docs/ai-rules.md"],
      "real_case_required": true,
      "extension_case_required": true,
      "owner": null,
      "created_at": "2026-05-21T18:45:00+08:00",
      "updated_at": "2026-05-21T18:45:00+08:00",
      "notes": []
    }
  ]
}
```

## Required Top-Level Fields

- `version`: integer schema version. v0.1 uses `1`.
- `updated_at`: ISO 8601 timestamp with timezone.
- `items`: array of backlog items.

## Required Item Fields

- `id`: stable id in the form `BL-000N`.
- `title`: short action phrase.
- `status`: one of `pending`, `active`, `blocked`, `deferred`, `done`.
- `priority`: one of `high`, `normal`, `low`.
- `source`: where the item came from, such as a handoff path or user request.
- `context`: why the work matters and what constraints apply.
- `acceptance`: concrete finish condition.
- `owner`: string or `null`.
- `created_at`: ISO 8601 timestamp with timezone.
- `updated_at`: ISO 8601 timestamp with timezone.
- `notes`: array of short strings.

## Optional RICO-Style Item Fields

These fields are optional and v0.2-compatible. Use them when they make future
selection or recovery clearer; omit them for simple items.

- `lane`: broad work lane such as `continuity`, `eval`, `docs`, `release`, or
  `maintenance`.
- `decision_family`: reusable decision class such as `resume_flow`,
  `privacy_boundary`, `pressure_eval`, or `install_flow`.
- `cues`: short strings that explain when this item should wake up.
- `origin`: object with `source_type` and `source_ref`, used to trace where the
  work came from.
- `boundary`: public/private note for work that may influence docs, examples,
  issues, releases, or shared artifacts.

## Optional Real-Engineering Fields

Use these fields for complex engineering projects where code, docs, tests,
diagnostics, and real user reports must stay aligned.

- `decision_status`: one of `confirmed`, `default`, or `needs_decision`.
  `confirmed` means the rule or requirement is settled. `default` means the
  project is using a pragmatic default until better evidence arrives.
  `needs_decision` means the user or maintainer must still decide.
- `authority`: source of truth for this item, such as a module, subsystem, test,
  canonical doc, or maintainer decision.
- `evidence_required`: list of evidence that must exist before this item can be
  called done.
- `test_tier`: strongest required verification tier, such as `smoke`,
  `regression`, `pressure`, `real_replay`, or `real_run`.
- `docs_to_update`: docs that must be updated if the behavior changes.
- `real_case_required`: boolean for user-reported bugs that require original
  logs, replay data, diagnostic state, or equivalent real evidence.
- `extension_case_required`: boolean for fixes that also require one same-class
  expanded test case, not only the exact reported event.

## Selection Rules

When choosing next work:

1. Prefer `active` over `pending` when priority is tied.
2. Prefer priority in this order: `high`, `normal`, `low`.
3. Ignore `blocked`, `deferred`, and `done` unless no runnable item exists.
4. If the user provides a cue such as "resume", "privacy", or "eval", prefer a
   runnable item whose `cues`, `lane`, or `decision_family` matches that cue.
5. Preserve file order as the final tie-breaker.

## Editing Rules

- Preserve unknown top-level fields or item fields if present.
- Do not renumber existing ids.
- Do not delete completed items unless the user asks to prune history.
- Use `null` for unknown owner rather than an empty string.
- Keep notes short and append-only unless correcting a mistake.
- Preserve optional RICO-style fields if present.
- Add boundary notes when an item could lead to publishing examples, docs,
  screenshots, transcripts, or private project context.
- Add authority and decision status when docs and implementation could
  disagree.
- Add evidence requirements for real bug fixes. Do not mark a replay-derived
  item done from a simplified handmade fixture alone.
- Add docs-to-update when changing behavior that is described in a canonical
  document.
- Use `test_tier` to prevent overclaiming. A smoke test can close a smoke item,
  but it should not close work that requires real replay or real-run evidence.
- Validate with `python3 -m json.tool .codex/backlog/queue.json`.
