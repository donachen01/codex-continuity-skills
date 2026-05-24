# Handoff Snapshot Format

Use this format for `.codex/交接/当前.md` and archived handoff snapshots.
Keep each section short, factual, and useful for recovery.

```markdown
# 交接：<中文项目或任务名>

## 目标

<用中文描述用户想达成的结果，不写流水账。>

## 当前主线

<用一句中文说明新会话应该优先唤醒的工作主线。>

## 当前状态

<用中文说明当前进展，让新会话不用重放聊天记录也能继续。>

## 事实来源

<用中文说明当代码、文档、测试或记忆冲突时，以哪个文件、模块、子系统、测试或维护者决定为准。>

## 责任边界

<用中文说明各层责任边界，未来修复应该落在哪一层，哪些层不应该越权补丁。>

## 权威文档

- <应优先读取的当前文档。>
- <需要时列出另一个当前文档。>

## 过期上下文

<用中文记录旧规格、陈旧笔记或历史假设，避免未来会话误当成当前依据。>

## 已完成

- <具体已完成事项。>
- <具体已完成事项。>

## 变更文件

- `<path>`：<用中文说明改了什么以及为什么改。>
- `<path>`：<用中文说明改了什么以及为什么改。>

## 决策

- <影响未来工作的决策。>
- <影响未来工作的决策。>

## 唤醒线索

- <应唤醒这份交接的中文短线索，例如 `高压缩`、`发布准备`、`隐私边界` 或 `继续上次`。>
- <需要时列出另一个线索。>

## 来源

- 来源类型：<user_request, handoff, backlog, research, evaluation, or other>
- 来源引用：<path, URL, commit, scenario name, or short reference>

## 验证

- `<command>`：<中文结果说明>
- 未运行：<命令或检查>，原因是 <中文原因>

## 边界检查

<用中文说明快照是否包含私人上下文。如果可能发布，确认内容聚焦方法、合成示例或已脱敏；否则说明哪些内容必须保密。>

## 证据包

- <真实事件日志、诊断状态、测试输入、报告、截图或复核目录路径。>
- <未来会话可检查的命令输出或产物路径。>

## 验证层级

<用中文写最强证据层级，例如：未运行、静态检查、冒烟、回归、压力、真实回放、真实运行。>

## 结论边界

<用中文说明证据能证明什么、不能证明什么。不要把冒烟测试扩张成真实世界行为结论。>

## 阻塞项

- 暂无。

Or:

- <阻塞项、负责人（如已知）以及解除阻塞条件。>

## 下一件事

<下一件最小且具体的行动，不应要求重读完整归档。>

## 下一步

1. <有清楚完成条件的具体下一步。>
2. <有清楚完成条件的具体下一步。>

## 风险

- <下一会话应该留意的风险。>

## 恢复提示

<下一会话可直接使用的简短中文恢复提示。>
```

## Archive Naming

Use local time unless project instructions say otherwise:

```text
.codex/交接/归档/YYYY-MM-DD-HHMM-<中文标题>.md
```

归档文件名必须包含中文。示例：

- `2026-05-21-1845-创建交接技能.md`
- `2026-05-21-1910-暂停待办脚本.md`

## Writing Rules

- Prefer bullets over prose when listing facts.
- Include file paths relative to the project root.
- Say `Not run` for missing validation instead of implying success.
- Use numbered next steps when order matters.
- Prefer `下一件事` for the immediate resume action.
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
