# Backlog Queue Format

Use this format for `.codex/待办/队列.json`. The queue is intentionally
small, file-based, and dependency-free.

```json
{
  "版本": 1,
  "更新时间": "2026-05-21T18:45:00+08:00",
  "事项": [
    {
      "编号": "BL-0001",
      "标题": "创建第一版交接技能",
      "状态": "待处理",
      "优先级": "高",
      "来源": ".codex/交接/当前.md",
      "上下文": "项目需要能跨会话恢复的交接技能。",
      "验收标准": "技能文档和脚本能生成中文交接快照。",
      "线路": "continuity",
      "决策族": "resume_flow",
      "唤醒线索": ["继续上次", "交接就绪"],
      "来源信息": {
        "来源类型": "handoff",
        "来源引用": ".codex/交接/当前.md"
      },
      "边界说明": "只发布方法，不包含私人转录摘录。",
      "决策状态": "confirmed",
      "权威依据": "技能脚本负责确定生成文件协议。",
      "所需证据": ["中文文件名检查", "中文字段检查"],
      "验证层级": "pressure",
      "需更新文档": ["README.md"],
      "需要真实案例": true,
      "需要扩展案例": true,
      "负责人": null,
      "创建时间": "2026-05-21T18:45:00+08:00",
      "更新时间": "2026-05-21T18:45:00+08:00",
      "备注": []
    }
  ]
}
```

## Required Top-Level Fields

- `版本`: integer schema version. v0.1 uses `1`.
- `更新时间`: ISO 8601 timestamp with timezone.
- `事项`: array of backlog items.

## Required Item Fields

- `编号`: stable id in the form `BL-000N`.
- `标题`: short action phrase, written in Chinese.
- `状态`: one of `待处理`, `进行中`, `阻塞`, `已暂缓`, `已完成`.
- `优先级`: one of `高`, `普通`, `低`.
- `来源`: where the item came from, such as a handoff path or user request.
- `上下文`: why the work matters and what constraints apply, written in Chinese.
- `验收标准`: concrete finish condition, written in Chinese.
- `负责人`: string or `null`.
- `创建时间`: ISO 8601 timestamp with timezone.
- `更新时间`: ISO 8601 timestamp with timezone.
- `备注`: array of short strings.

## Optional RICO-Style Item Fields

These fields are optional and v0.2-compatible. Use them when they make future
selection or recovery clearer; omit them for simple items.

- `线路`: broad work lane such as `continuity`, `eval`, `docs`, `release`, or
  `maintenance`.
- `决策族`: reusable decision class such as `resume_flow`,
  `privacy_boundary`, `pressure_eval`, or `install_flow`.
- `唤醒线索`: short strings that explain when this item should wake up.
- `来源信息`: object with `source_type` and `source_ref`, used to trace where the
  work came from.
- `边界说明`: public/private note for work that may influence docs, examples,
  issues, releases, or shared artifacts.

## Optional Real-Engineering Fields

Use these fields for complex engineering projects where code, docs, tests,
diagnostics, and real user reports must stay aligned.

- `决策状态`: one of `confirmed`, `default`, or `needs_decision`.
  `confirmed` means the rule or requirement is settled. `default` means the
  project is using a pragmatic default until better evidence arrives.
  `needs_decision` means the user or maintainer must still decide.
- `权威依据`: source of truth for this item, such as a module, subsystem, test,
  canonical doc, or maintainer decision.
- `所需证据`: list of evidence that must exist before this item can be
  called done.
- `验证层级`: strongest required verification tier, such as `smoke`,
  `regression`, `pressure`, `real_replay`, or `real_run`.
- `需更新文档`: docs that must be updated if the behavior changes.
- `需要真实案例`: boolean for user-reported bugs that require original
  logs, replay data, diagnostic state, or equivalent real evidence.
- `需要扩展案例`: boolean for fixes that also require one same-class
  expanded test case, not only the exact reported event.

## Selection Rules

When choosing next work:

1. Prefer `active` over `pending` when priority is tied.
2. Prefer priority in this order: `high`, `normal`, `low`.
3. Ignore `blocked`, `deferred`, and `done` unless no runnable item exists.
4. If the user provides a cue such as "resume", "privacy", or "eval", prefer a
   runnable item whose `唤醒线索`, `线路`, or `决策族` matches that cue.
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
- Use `验证层级` to prevent overclaiming. A smoke test can close a smoke item,
  but it should not close work that requires real replay or real-run evidence.
- Validate with `python3 -m json.tool .codex/待办/队列.json`.
