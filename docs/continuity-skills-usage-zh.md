# Codex Continuity Skills 中文操作手册

本文档说明如何安装、启用和日常使用本项目里的两个 Codex skills：

- `handoff`：保存和恢复跨会话上下文。
- `backlog`：维护可执行的项目待办队列。

这两个 skill 是独立的，但它们共享同一个项目本地状态目录：

```text
.codex/
  handoff/
    current.md
    archive/
  backlog/
    queue.json
```

一句话理解：

```text
handoff 保存“我现在做到哪了”；
backlog 保存“接下来具体做什么”。
```

它们解决的问题是：当一个 Codex 会话结束、新会话打开、项目切换、任务中断或需要交接时，新会话不用重新读完整聊天历史，也不用靠人脑回忆。只要用户说“继续上次”或“保存进度”，Codex 就能通过 `.codex/handoff/current.md` 和 `.codex/backlog/queue.json` 恢复上下文并继续推进。

## 适用场景

适合使用这两个 skill 的情况：

- 一个项目会跨多个 Codex 会话持续开发。
- 你经常中途暂停，然后几小时或几天后继续。
- 项目里有多个未完成事项，需要明确优先级和完成标准。
- 你希望 Codex 在新会话中自动知道当前状态，而不是每次重新解释。
- 你希望“保存进度”和“继续上次”成为固定工作流。
- 你希望把聊天里产生的下一步事项沉淀成结构化 backlog。

不太适合的情况：

- 一次性问答，不涉及长期状态。
- 非项目型聊天，不需要写入本地文件。
- 敏感项目中不希望把上下文保存到 `.codex/` 文件。

## 核心概念

### `handoff`

`handoff` 是恢复快照，不是聊天记录。

它保存的是下一个 Codex 会话继续工作所需的最小上下文，例如：

- 项目目标是什么。
- 当前做到哪一步。
- 已完成了什么。
- 改了哪些文件。
- 做过哪些关键决策。
- 跑过哪些验证命令。
- 有哪些阻塞。
- 下一步具体做什么。
- 下次如何恢复。

默认文件：

```text
.codex/handoff/current.md
.codex/handoff/archive/YYYY-MM-DD-HHMM-<slug>.md
```

`current.md` 是最新快照；`archive/` 里是历史快照。

### `backlog`

`backlog` 是待办队列，不是随手笔记。

它保存的是可以执行、可以完成、可以验证的工作项，例如：

```json
{
  "id": "BL-0001",
  "title": "Create install docs",
  "status": "pending",
  "priority": "normal",
  "context": "Users need to install the skills.",
  "acceptance": "README includes installation steps."
}
```

默认文件：

```text
.codex/backlog/queue.json
```

backlog 的作用是让 Codex 能回答：

- 还有什么没做？
- 下一项最该做什么？
- 哪些事情被阻塞？
- 哪些事情已完成？
- 某个待办的完成标准是什么？

## 安装 skill

在本仓库根目录运行：

```bash
python3 scripts/install.py
```

默认会安装到：

```text
~/.codex/skills
```

安装后的目录大致是：

```text
~/.codex/skills/
  handoff/
    SKILL.md
    references/
    scripts/
  backlog/
    SKILL.md
    references/
    scripts/
```

### 预览安装

如果你想先看看会安装到哪里，但不写文件：

```bash
python3 scripts/install.py --dry-run
```

### 安装到自定义目录

如果你的 Codex skills 目录不是默认路径：

```bash
python3 scripts/install.py --target /path/to/codex/skills
```

### 手动安装等价命令

安装脚本本质上做的是下面这些事：

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/handoff ~/.codex/skills/backlog
cp -R skills/handoff ~/.codex/skills/handoff
cp -R skills/backlog ~/.codex/skills/backlog
```

如果你不想用安装脚本，也可以手动执行这些命令。

## 在项目中启用 continuity

安装 skill 只是第一步。要让某个具体项目支持“继续上次 / 保存进度”，需要在该项目的 `AGENTS.md` 中加入 continuity 规则。

推荐加入以下内容：

```markdown
## Codex Continuity

This project uses Codex continuity files:

- `.codex/handoff/current.md` stores the latest recovery snapshot.
- `.codex/backlog/queue.json` stores actionable pending work.

When the user asks to continue, resume, pick up previous work, inspect progress,
or determine what remains:

1. Use the `handoff` skill if available.
2. Read `.codex/handoff/current.md` first.
3. Use the `backlog` skill if available.
4. Read `.codex/backlog/queue.json` second.
5. Summarize the current state briefly.
6. Start the highest-priority unblocked backlog item unless the user asks only
   for a status report.

When the user asks to pause, stop, save progress, hand off, or end the session:

1. Use the `handoff` skill if available.
2. Update `.codex/handoff/current.md`.
3. Archive a timestamped handoff.
4. Sync concrete unfinished next steps into `.codex/backlog/queue.json`.
```

这段规则的作用是告诉 Codex：

- 用户说“继续”“恢复”“上次”“进度”“还有什么”时，要先读 handoff，再读 backlog。
- 用户说“暂停”“保存进度”“先到这”“交接”时，要写 handoff，并同步 backlog。
- 如果用户只是问状态，不要擅自开始写代码。
- 如果用户明确要继续，就从最高优先级且未阻塞的 backlog item 开始。

## 第一次初始化项目状态

一个新项目刚开始时，通常还没有：

```text
.codex/handoff/current.md
.codex/backlog/queue.json
```

你可以让 Codex 根据当前项目创建：

```text
根据当前项目状态初始化 handoff 和 backlog
```

或者，如果你已有旧聊天记录：

```text
根据这段旧会话内容生成 handoff 和 backlog
```

Codex 应该做：

1. 阅读当前项目说明、代码、git 状态或你提供的旧会话摘要。
2. 创建 `.codex/handoff/current.md`。
3. 创建 `.codex/handoff/archive/<timestamp>.md`。
4. 创建 `.codex/backlog/queue.json`。
5. 把未完成事项拆成可执行 backlog items。

## 日常自然语言用法

设计目标是让用户不用记 CLI 命令，而是通过自然语言触发。

### 继续上次

你可以说：

```text
继续
```

或：

```text
继续上次
```

或：

```text
continue previous work
```

Codex 应该：

1. 读取 `.codex/handoff/current.md`。
2. 读取 `.codex/backlog/queue.json`。
3. 简短总结当前目标、状态、阻塞和下一步。
4. 找到最高优先级的未阻塞待办。
5. 如果用户不是只问状态，就开始做这项。

### 保存进度

你可以说：

```text
先到这，保存进度
```

或：

```text
pause here and save progress
```

Codex 应该：

1. 检查当前工作区状态。
2. 更新 `.codex/handoff/current.md`。
3. 归档一份快照到 `.codex/handoff/archive/`。
4. 把未完成的下一步同步进 `.codex/backlog/queue.json`。
5. 记录验证证据，包括哪些命令跑过，哪些没跑。

### 查看还有什么没做

你可以说：

```text
还有哪些没完成的？
```

或：

```text
what remains?
```

Codex 应该：

1. 读取 backlog。
2. 按状态和优先级总结。
3. 列出 `pending`、`active`、`blocked`、`deferred` 项。
4. 不主动开始实现，除非你接着说“继续做”。

### 看下一个待办

你可以说：

```text
下一个待办是什么？
```

Codex 应该选择：

1. 优先 `active`。
2. 再看 `pending`。
3. 优先级顺序是 `high`、`normal`、`low`。
4. 跳过 `blocked`、`deferred`、`done`。
5. 如果优先级相同，按文件里的顺序。

### 添加待办

你可以说：

```text
加一个 backlog：写安装说明
```

Codex 应该：

1. 读取现有 `.codex/backlog/queue.json`。
2. 生成下一个 `BL-000N` id。
3. 写入 `title`、`context`、`acceptance` 等字段。
4. 默认状态用 `pending`。
5. 默认优先级用 `normal`。
6. 写回 pretty-printed JSON。
7. 用 `python3 -m json.tool .codex/backlog/queue.json` 验证。

### 标记完成

你可以说：

```text
把 BL-0003 标记完成
```

Codex 应该：

1. 读取 backlog。
2. 找到 `BL-0003`。
3. 只更新这一项，除非有明确相关变更。
4. 设置 `status` 为 `done`。
5. 更新 item 和 queue 的 `updated_at`。
6. 添加一条简短 note，说明完成证据。
7. 验证 JSON。

### 标记阻塞

你可以说：

```text
把 BL-0004 标记 blocked，等 API 决策
```

Codex 应该：

1. 设置 `status` 为 `blocked`。
2. 在 `notes` 中写清阻塞原因。
3. 如有 owner 或解除条件，也写入 note。
4. 不删除该项。

### 暂缓待办

你可以说：

```text
这个先 deferred
```

Codex 应该：

1. 设置 `status` 为 `deferred`。
2. 记录为什么暂缓。
3. 之后选择下一项时跳过它。

## handoff 文件格式

`handoff` 使用 Markdown。

推荐格式：

```markdown
# Handoff: <项目或任务名称>

## Goal

<用户真正想完成什么。>

## Current State

<当前做到哪一步。>

## Completed

- <已完成事项。>

## Changed Files

- `<path>`: <改了什么，为什么改。>

## Decisions

- <影响后续工作的关键决策。>

## Validation

- `<command>`: <结果。>
- Not run: <没跑的检查> because <原因。>

## Blockers

- None currently.

## Next Steps

1. <下一步具体动作。>

## Risks

- <下个会话需要注意的风险。>

## Resume Prompt

<下一次恢复时可直接使用的提示。>
```

### 好的 handoff 应该具备

- 简短。
- 可恢复。
- 有文件路径。
- 有验证证据。
- 有明确下一步。
- 能让新会话一分钟内接上。

### 不好的 handoff

- 粘贴完整聊天记录。
- 写很多背景但没有下一步。
- 只说“继续开发”。
- 声称测试通过但没有命令。
- 把 secret、token、账号凭证写进去。

## backlog 文件格式

`backlog` 使用 JSON。

推荐结构：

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
      "owner": null,
      "created_at": "2026-05-21T18:45:00+08:00",
      "updated_at": "2026-05-21T18:45:00+08:00",
      "notes": []
    }
  ]
}
```

### 顶层字段

- `version`：schema 版本，目前是 `1`。
- `updated_at`：队列更新时间，ISO 8601。
- `items`：待办列表。

### item 字段

- `id`：稳定 id，例如 `BL-0001`。
- `title`：短动作标题。
- `status`：`pending`、`active`、`blocked`、`deferred`、`done`。
- `priority`：`high`、`normal`、`low`。
- `source`：来源，例如 `.codex/handoff/current.md` 或 `user request`。
- `context`：为什么要做、有什么限制。
- `acceptance`：完成标准。
- `owner`：负责人，未知用 `null`。
- `created_at`：创建时间。
- `updated_at`：更新时间。
- `notes`：简短备注数组。

### 状态说明

| 状态 | 含义 | 是否可被选为下一项 |
|---|---|---|
| `pending` | 准备开始 | 是 |
| `active` | 正在进行 | 是 |
| `blocked` | 被阻塞 | 否 |
| `deferred` | 暂缓 | 否 |
| `done` | 已完成 | 否 |

### 优先级说明

| 优先级 | 含义 |
|---|---|
| `high` | 优先处理 |
| `normal` | 默认优先级 |
| `low` | 可稍后处理 |

## helper scripts 用法

这些脚本主要给 Codex 用，用户一般不需要天天手敲。但了解它们有助于排查问题。

### 安装脚本

```bash
python3 scripts/install.py
python3 scripts/install.py --dry-run
python3 scripts/install.py --target /path/to/codex/skills
```

### handoff 脚本

从项目根目录运行：

```bash
python3 ~/.codex/skills/handoff/scripts/handoff.py save \
  --title "Example Project" \
  --goal "Keep enough context to resume." \
  --current-state "The current workflow is implemented." \
  --completed "Created the handoff skill." \
  --changed-file "skills/handoff/SKILL.md: Added resume and save workflows." \
  --decision "Keep snapshots concise." \
  --validation "python3 -m unittest tests/test_scripts.py: passed" \
  --next-step "Review install docs." \
  --risk "Snapshot may become too verbose." \
  --resume-prompt "continue previous work"
```

脚本会写：

```text
.codex/handoff/current.md
.codex/handoff/archive/<timestamp>-<slug>.md
```

### backlog 脚本

初始化：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py init
```

添加：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py add \
  --title "Create install docs" \
  --context "Users need to install the skills." \
  --acceptance "README includes installation steps." \
  --priority high \
  --source "user request"
```

标记完成：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py done BL-0001 \
  --note "Verified docs exist."
```

## 推荐工作流

### 单人长期项目

推荐流程：

```text
开始任务
  ↓
Codex 执行
  ↓
发现后续事项，写入 backlog
  ↓
用户说“保存进度”
  ↓
写 handoff + 更新 backlog
  ↓
新会话用户说“继续”
  ↓
读 handoff + backlog
  ↓
继续下一项
```

用户最需要记住的只有两句话：

```text
继续
保存进度
```

### 开始新功能

你可以说：

```text
我要做一个新功能，先加到 backlog
```

Codex 应该先创建 backlog item，再进入实现。

### 暂停当前工作

你可以说：

```text
先到这，把当前状态保存一下
```

Codex 应该更新 handoff，并把未完成事项同步到 backlog。

### 新会话恢复

打开新会话后说：

```text
继续上次
```

理想回复应该类似：

```text
我读取了 `.codex/handoff/current.md` 和 `.codex/backlog/queue.json`。

当前目标：...
当前状态：...
下一项：BL-0007 ...

我现在从这项开始。
```

如果你只是想看状态，说：

```text
看看现在进度，不要开始实现
```

## 是否提交 `.codex/` 到 Git

这取决于项目性质。

### 个人项目

可以提交：

```text
.codex/handoff/current.md
.codex/handoff/archive/
.codex/backlog/queue.json
```

好处是跨设备、跨会话都能恢复。

### 公司或开源项目

要谨慎。

`handoff` 可能包含：

- 内部决策。
- 未公开计划。
- 文件路径。
- 错误日志。
- 业务上下文。

建议默认不提交 handoff：

```gitignore
.codex/handoff/
```

backlog 如果不含敏感信息，可以考虑提交；如果也含内部信息，也应忽略：

```gitignore
.codex/backlog/
```

### 折中方案

本地保存：

```text
.codex/handoff/
.codex/backlog/
```

公开共享：

```text
docs/backlog.md
GitHub Issues
Linear
Notion
```

## 常见问题

### Codex 没有自动使用 skill 怎么办？

检查：

1. skill 是否已安装到 `~/.codex/skills`。
2. 目标项目是否有 `AGENTS.md` continuity 规则。
3. 用户提示是否包含“继续”“保存进度”“backlog”“handoff”等触发词。
4. 当前 Codex 环境是否加载了 skills。

你可以明确说：

```text
使用 handoff 和 backlog skill，继续上次
```

### 没有 `.codex/handoff/current.md` 怎么办？

说明项目还没有初始化 handoff。

可以说：

```text
根据当前项目状态初始化 handoff 和 backlog
```

### backlog JSON 损坏怎么办？

先运行：

```bash
python3 -m json.tool .codex/backlog/queue.json
```

如果报错，让 Codex 修 JSON。修复时要保留原有 item，不要重建丢历史。

### handoff 太长怎么办？

handoff 不是聊天记录。

可以让 Codex 精简：

```text
把 handoff 精简成恢复所需的最小信息，保留目标、当前状态、验证、阻塞和下一步
```

### backlog item 太大怎么办？

拆小。

坏例子：

```text
BL-0008 完成整个评估系统
```

好例子：

```text
BL-0008 添加 Markdown evaluator
BL-0009 添加 agent runner
BL-0010 添加 Codex CLI adapter
```

### 什么时候更新 handoff？

建议在这些时刻更新：

- 会话结束前。
- 完成一个关键 milestone 后。
- 新增重要决策后。
- 测试结果发生变化后。
- 下一步计划发生变化后。

不用每改一个文件就更新。

### 什么时候更新 backlog？

建议在这些时刻更新：

- 新增任务。
- 任务完成。
- 任务阻塞。
- 任务优先级变化。
- 从 handoff 的 next steps 中发现新待办。

## 评估和验证工具

本项目还包含 pressure scenario 评估工具，用于验证 skill 行为设计。

## v0.2 的 RICO / ECC 思路

v0.2 吸收了两个外部项目里最适合本项目的部分，但仍然保持轻量。

RICO 给我们的启发是：连续性不是记住更多，而是醒对上下文。对应到本项目：

- Roadmap：backlog item 里的 `lane` 和 `decision_family`。
- Intent：handoff 的目标，以及 backlog item 的 `context`。
- Cue：handoff 的 `Wake Cues`，以及 backlog item 的 `cues`。
- Origin：handoff 或 backlog item 里的来源类型和来源引用。

ECC 给我们的启发是：agent 行为要能被评估，而不是只靠感觉。因此本项目保留
Markdown pressure scenarios，并提供 agent-runner，把真实 agent 输出和预期行为做
对照，还可以把 JSON 报告保存到 `docs/evaluations/`。

### handoff 新增字段

保存 handoff 时，可以额外记录：

- Current Line：当前主线，一句话说明新会话应该先醒哪条线。
- Wake Cues：唤醒线索，例如 `resume_previous_work`、`privacy_boundary`、
  `pressure_eval`。
- Origin：来源，例如用户请求、旧 handoff、GitHub 研究、评估报告。
- Boundary Check：公开/私有边界检查。
- Next One Thing：下一件最小可执行动作。

示例：

```bash
python3 ~/.codex/skills/handoff/scripts/handoff.py save \
  --title "Continuity Upgrade" \
  --goal "把 RICO/ECC 中有用的连续性思想吸收到两个 skill 里。" \
  --current-line "给 handoff/backlog 增加 RICO 字段和评估报告。" \
  --current-state "测试已经补好，正在实现脚本和文档。" \
  --cue "resume_previous_work" \
  --cue "privacy_boundary" \
  --origin-type "github_research" \
  --origin-ref "jejehuang7777/rico-memory-ops" \
  --boundary-check "只发布方法和合成示例，不发布私人聊天摘录。" \
  --validation "python3 -m unittest tests/test_scripts.py: passed" \
  --next-one-thing "更新中文使用文档。" \
  --next-step "更新中文使用文档。" \
  --resume-prompt "继续 v0.2 continuity upgrade"
```

### backlog 新增字段

添加 backlog item 时，可以额外记录：

- `lane`：工作泳道，例如 `continuity`、`eval`、`docs`。
- `decision_family`：决策类别，例如 `resume_flow`、`privacy_boundary`。
- `cues`：触发线索。
- `origin`：来源对象。
- `boundary`：公开/私有边界说明。

示例：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py add \
  --title "Add boundary checks to handoff" \
  --context "RICO 的 public/private boundary 规则应该进入 handoff 流程。" \
  --acceptance "handoff 文档和脚本都支持 boundary check。" \
  --priority high \
  --source "GitHub research" \
  --lane "continuity" \
  --decision-family "privacy_boundary" \
  --cue "public_private_boundary" \
  --cue "publish_method_only" \
  --origin-type "research" \
  --origin-ref "rico-memory-ops/docs/PUBLIC_PRIVATE_BOUNDARY.md" \
  --boundary "只使用合成示例，不复制私人 transcript。"
```

这些字段不是每个 item 都必须写。简单任务可以继续只用 v0.1 字段。它们的作用是让
新会话更快判断：这项工作属于哪条线、为什么存在、什么时候该被唤醒、信息能不能
公开。

## v0.3 的真实工程连续性纪律

这版吸收了真实游戏工程文档里的经验：复杂项目不是只要“记住上下文”，还要记住
**谁是权威、哪一层负责、证据到什么等级、哪些结论不能夸大**。

适合使用 v0.3 字段的场景：

- 规则、AI、计分、结算、协议、适配器等多层系统。
- 文档和代码可能不一致。
- 项目里有当前主文档，也有旧草案或历史文档。
- 用户反馈真实 bug，需要用真实日志或复盘数据修。
- 只跑了烟测，但不能宣称已经证明真实生产能力。

### handoff 的真实工程字段

保存 handoff 时，可以额外记录：

- Source Of Truth：当前权威来源。比如“C# AI 引擎负责决策，Godot 只执行结果”。
- Ownership Boundary：职责边界。说明应该在哪一层修，哪一层不能越权补丁。
- Canonical Docs：当前主文档。新会话应优先读这些。
- Deprecated Context：过时文档或历史上下文。可以保留，但不能直接按它实现。
- Evidence Pack：证据包。包括真实日志、诊断状态、测试输入、命令、输出、报告路径。
- Verification Tier：验证等级。
- Conclusion Boundary：结论边界。说明这次验证证明了什么，没证明什么。

验证等级建议：

```text
not_run       没跑
static_check  静态检查或格式检查
smoke         单点烟测
regression    回归测试
pressure      压力场景或批量模拟
real_replay   真实日志 / 真实复盘用例
real_run      真实运行或真实用户流程
```

示例：

```bash
python3 ~/.codex/skills/handoff/scripts/handoff.py save \
  --title "Real Bug Replay" \
  --goal "修复真实牌局复盘发现的 AI 弃牌问题。" \
  --current-state "已定位到 C# 决策链，正在补真实事件回归。" \
  --source-of-truth "dotnet/AI.Core owns AI decisions; docs must follow code." \
  --ownership-boundary "Godot 生成合法候选和执行动画；不得覆盖 C# 弃牌决策。" \
  --canonical-doc "设计文档/内江麻将AI规则_v1.md" \
  --deprecated-context "早期四川麻将规格草案只作历史背景。" \
  --evidence "ai_analysis/session-123/events.jsonl round 4 event 88" \
  --evidence "测试数据统计/replay-review/report.json" \
  --verification-tier "real_replay" \
  --conclusion-boundary "只证明该真实复盘和一个扩展用例，不证明全局 AI 强度。" \
  --resume-prompt "继续真实复盘修复"
```

### backlog 的真实工程字段

复杂 item 可以额外写：

- `decision_status`：`confirmed`、`default`、`needs_decision`。
- `authority`：权威来源，例如某模块、某测试、某主文档。
- `evidence_required`：完成前必须有的证据。
- `test_tier`：要求达到的验证等级。
- `docs_to_update`：行为变更时必须同步更新的文档。
- `real_case_required`：是否必须有真实日志/复盘/诊断状态。
- `extension_case_required`：是否必须补一条同类扩展用例。

示例：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py add \
  --title "Fix replayed AI discard bug" \
  --context "真实玩家复盘显示 AI 拆掉了应保护的四张同牌资源。" \
  --acceptance "真实事件复盘、同类扩展用例、文档回写和证据包都完成。" \
  --priority high \
  --source "实战复盘" \
  --decision-status "confirmed" \
  --authority "dotnet/AI.Core/Engines/NeijiangDecisionEngine.cs" \
  --evidence-required "original events.jsonl replay" \
  --evidence-required "same-class extension case" \
  --test-tier "real_replay" \
  --docs-to-update "设计文档/内江麻将AI规则_v1.md" \
  --real-case-required \
  --extension-case-required
```

### 不要夸大验证结论

好写法：

```text
Verification Tier: smoke
Conclusion Boundary: 只证明 C# 单点模块能返回结果，不证明完整真实牌局能力。
```

坏写法：

```text
烟测过了，AI 已经达到真实实战水平。
```

### 真实 bug 的最低证据纪律

如果任务来自真实用户反馈或真实复盘，建议至少要求：

1. 第一条测试必须使用原始真实事件或同等粒度诊断状态。
2. 再补一条同类型扩展用例，防止只修一个事件号。
3. 证据包里放原始输入、执行命令、输出结果、修复前后关键诊断字段。
4. 最终反馈说明验证等级和结论边界。
5. 如果缺少关键日志字段，先补记录能力，不要用假数据冒充真实复盘。

### public/private boundary 的写法

可以公开：

- 抽象 schema。
- 操作规则。
- 合成示例。
- 不含私人上下文的使用文档。

不要公开：

- 真实私人聊天摘录。
- 能还原个人生活细节的任务板。
- token、密钥、凭证。
- 原始截图。
- 必须依赖私人故事才能理解的例子。

一句话规则：

```text
发布方法，不发布方法背后的私人生活。
```

### Markdown 场景质量检查

```bash
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios
```

JSON 输出：

```bash
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios --json
```

它检查每个场景是否包含：

- `## Scenario:` 标题。
- `Prompt:` 文本代码块。
- `Expected behavior:`。
- 至少三条具体期望。

### agent-runner 评估

用任意 agent command 跑场景：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py"
```

只跑某个场景：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --scenario "Continue Previous Work"
```

只跑前 N 个：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --limit 2
```

保存 JSON 报告：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --report docs/evaluations/local-pressure-report.json \
  --json
```

报告会包含：

- agent command。
- timeout。
- 场景过滤条件。
- 开始时间。
- 结束时间。
- 耗时。
- 每个场景的匹配结果和失败原因。

### 用真实 Codex CLI 跑

本项目提供：

```text
scripts/codex_agent_adapter.py
```

运行单个真实 Codex 场景：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 scripts/codex_agent_adapter.py --cd $(pwd) --timeout 180" \
  --scenario "Continue Previous Work" \
  --timeout 240 \
  --json
```

默认是：

```text
codex exec --cd <project> --sandbox read-only --ephemeral --skip-git-repo-check -
```

也就是说默认不会写项目文件，也不会持久化 Codex session。

如果你要测试真实写入行为，请复制一个临时工作区，并显式使用：

```bash
--sandbox workspace-write
```

不要直接在重要项目目录里跑写入型评估。

## 最佳实践

### 让自然语言成为主入口

优先使用：

```text
继续
保存进度
还有哪些没完成
把 BL-0003 标记完成
```

脚本主要给 Codex 调用，或用于调试。

### 每个 backlog item 都要有验收标准

不要只写：

```text
写文档
```

要写：

```text
title: Write Chinese usage guide
context: Users need a detailed Chinese manual for handoff/backlog skills.
acceptance: docs/continuity-skills-usage-zh.md explains installation, project enablement, daily prompts, state files, scripts, validation, and troubleshooting.
```

### 验证要写清楚

好的验证记录：

```text
python3 -m unittest tests/test_scripts.py: 13 tests passed.
python3 -m json.tool .codex/backlog/queue.json: parsed successfully.
```

不好的验证记录：

```text
Tests should pass.
Looks good.
```

### 不要把 handoff 写成小说

handoff 只为恢复服务。

如果一段内容不会帮助新会话继续工作，就不要写进去。

### 不要把 backlog 写成愿望清单

backlog item 必须可执行。

如果一项工作太大，就拆。

## 快速命令索引

安装：

```bash
python3 scripts/install.py
```

预览安装：

```bash
python3 scripts/install.py --dry-run
```

初始化 backlog：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py init
```

添加 backlog：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py add \
  --title "..." \
  --context "..." \
  --acceptance "..."
```

完成 backlog：

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py done BL-0001 --note "..."
```

保存 handoff：

```bash
python3 ~/.codex/skills/handoff/scripts/handoff.py save \
  --title "..." \
  --goal "..." \
  --current-state "..." \
  --resume-prompt "continue previous work"
```

验证 backlog JSON：

```bash
python3 -m json.tool .codex/backlog/queue.json
```

运行项目测试：

```bash
python3 -m unittest tests/test_scripts.py
```

检查 pressure scenarios：

```bash
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios
```

运行单个真实 Codex 场景：

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 scripts/codex_agent_adapter.py --cd $(pwd) --timeout 180" \
  --scenario "Continue Previous Work" \
  --timeout 240 \
  --json
```

## 推荐给用户记住的五句话

日常使用时，真正需要记住的不是命令，而是这些自然语言：

```text
继续
保存进度
还有哪些没完成
下一个待办是什么
把这个标记完成
```

只要项目配置了 `AGENTS.md` continuity 规则，并安装了这两个 skill，Codex 就应该能围绕这五句话完成大多数跨会话恢复和待办管理工作。
