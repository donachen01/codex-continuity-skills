# Codex Continuity Skills

This project contains two independent Codex skills that share one `.codex`
state directory:

- `handoff`: preserves cross-session recovery context.
- `backlog`: preserves actionable unfinished work.

The practical loop is intentionally small:

1. Install the two skills.
2. Add continuity rules to a project's `AGENTS.md`.
3. Store recovery snapshots in `.codex/交接/当前.md`.
4. Store the task queue in `.codex/待办/队列.json`.
5. Let users say natural phrases such as "continue previous work" or "save progress".
6. Let Codex read/write those files and continue without losing context.

v0.2 adds lightweight RICO/ECC-inspired continuity:

- RICO-style fields for current line, wake cues, origin, boundary checks, lanes,
  decision families, and next one thing.
- ECC-style pressure scenario reports that can be saved as JSON evaluation
  artifacts.

v0.3 adds real-engineering continuity discipline learned from a live game
project:

- source-of-truth and ownership-boundary sections for multi-layer systems
- canonical docs versus deprecated context
- evidence packs for real bug reports and replay-driven fixes
- verification tiers that prevent smoke tests from being overclaimed
- backlog evidence fields for real cases, extension cases, docs to update, and
  required test tier

This repository is intentionally starting from a real conversation-derived
project brief so the skills can be designed against an actual workflow rather
than an abstract example.

Chinese usage guide: [`docs/continuity-skills-usage-zh.md`](docs/continuity-skills-usage-zh.md).

## Install the skills

Use the installer from this repository root:

```bash
python3 scripts/install.py
```

Preview the install plan without writing files:

```bash
python3 scripts/install.py --dry-run
```

Install into a custom skills directory:

```bash
python3 scripts/install.py --target /path/to/codex/skills
```

The default target is `~/.codex/skills`. The installer replaces the installed
`handoff` and `backlog` skill directories with the versions from this
repository.

Manual equivalent:

```bash
mkdir -p ~/.codex/skills
rm -rf ~/.codex/skills/handoff ~/.codex/skills/backlog
cp -R skills/handoff ~/.codex/skills/handoff
cp -R skills/backlog ~/.codex/skills/backlog
```

After installation, new Codex sessions can load the `handoff` skill when the
user asks to continue or save progress, and the `backlog` skill when the user
asks what remains, what is next, or how to update pending work.

## Enable continuity in a project

Add a short continuity section to the target project's `AGENTS.md`:

```markdown
## Codex Continuity

This project uses Codex continuity files:

- `.codex/交接/当前.md` stores the latest recovery snapshot.
- `.codex/待办/队列.json` stores actionable pending work.

When the user asks to continue, resume, pick up previous work, inspect progress,
or determine what remains:

1. Use the `handoff` skill if available.
2. Read `.codex/交接/当前.md` first.
3. Use the `backlog` skill if available.
4. Read `.codex/待办/队列.json` second.
5. Wake only the bounded context needed for the current request.
6. Summarize the current line, state, source of truth, ownership boundary,
   blockers, boundary notes, verification tier, conclusion boundary, and next
   one thing briefly when those details exist.
7. Start the highest-priority unblocked backlog item unless the user asks only
   for a status report.

When the user asks to pause, stop, save progress, hand off, or end the session:

1. Use the `handoff` skill if available.
2. Update `.codex/交接/当前.md`.
3. Archive a timestamped handoff.
4. Record validation evidence exactly as it stands.
5. Add a public/private boundary check when context may later be reused in
   docs, examples, issues, or a public repository.
6. Add source of truth, ownership boundary, evidence pack, verification tier,
   and conclusion boundary when they are relevant.
7. Sync concrete unfinished next steps into `.codex/待办/队列.json`.
```

The target project does not need a package manager or database. The shared
state lives in:

```text
.codex/交接/当前.md
.codex/交接/归档/
.codex/待办/队列.json
```

## Daily usage

Use natural language first. The scripts exist to help Codex make deterministic
file updates, not to turn the workflow into a manual CLI habit.

Common user prompts:

- `continue previous work`
- `save progress`
- `what remains?`
- `what is the next backlog item?`
- `mark this item done`
- `block this item until the API decision is made`

Expected behavior:

- `continue previous work`: Codex reads the handoff, then the backlog, then
  starts the highest-priority unblocked item.
- `save progress`: Codex writes a concise handoff snapshot, archives it, and
  updates unfinished backlog items.
- `what remains?`: Codex summarizes runnable, blocked, deferred, and completed
  backlog items without starting work unless asked.

## Helper scripts

Each skill includes a small dependency-free Python helper. Run helpers from the
target project root so they write into that project's `.codex` directory.

Create or update a handoff snapshot:

```bash
python3 ~/.codex/skills/handoff/scripts/handoff.py save \
  --title "示例项目" \
  --goal "保存足够上下文，方便下次继续。" \
  --current-line "完成连续性技能 v0.2 升级。" \
  --current-state "当前工作流已经实现。" \
  --source-of-truth "scripts/run_pressure_scenarios.py 负责评估运行器行为。" \
  --ownership-boundary "技能描述工作流，脚本负责确定性文件更新。" \
  --canonical-doc "skills/handoff/references/handoff-format.md" \
  --deprecated-context "旧聊天摘要只作为背景。" \
  --cue "继续上次" \
  --origin-type "handoff" \
  --origin-ref ".codex/交接/当前.md" \
  --boundary-check "不包含私人转录摘录，只发布方法。" \
  --evidence "docs/evaluations/latest-local-smoke.json" \
  --verification-tier "pressure" \
  --conclusion-boundary "这只证明选定压力场景，不代表所有代理行为。" \
  --completed "创建了交接技能。" \
  --changed-file "skills/handoff/SKILL.md: 增加继续和保存工作流。" \
  --validation "python3 -m unittest tests/test_scripts.py：通过" \
  --next-one-thing "复核安装文档。" \
  --next-step "复核安装文档。" \
  --resume-prompt "继续上次工作" \
  --timestamp "2026-05-21T18:50:00+08:00"
```

Initialize a queue and add work:

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py init

python3 ~/.codex/skills/backlog/scripts/backlog.py add \
  --title "编写安装文档" \
  --context "用户需要安装这两个技能。" \
  --acceptance "README 包含安装步骤。" \
  --priority high \
  --source ".codex/交接/当前.md" \
  --lane "docs" \
  --decision-family "install_flow" \
  --cue "安装文档" \
  --origin-type "handoff" \
  --origin-ref ".codex/交接/当前.md" \
  --boundary "只写公开文档，不包含私人项目历史。" \
  --decision-status "confirmed" \
  --authority "README.md 和 scripts/install.py 是权威依据。" \
  --evidence-required "安装器 dry-run 输出" \
  --test-tier "smoke" \
  --docs-to-update "README.md"
```

Mark work complete:

```bash
python3 ~/.codex/skills/backlog/scripts/backlog.py done BL-0001 \
  --note "已验证文档存在。"
```

## Validation

Run the local test suite from this repository root:

```bash
python3 -m unittest tests/test_scripts.py
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios
python3 -m json.tool .codex/待办/队列.json >/dev/null
```

When the Codex skill creator helpers are available, validate both skill
directories as skill packages:

```bash
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/handoff
python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/backlog
```

## Pressure scenario evaluation

Pressure scenarios live in `tests/pressure-scenarios/`. They are Markdown files
that describe realistic prompts and the behavior a future Codex session should
show when the skill is loaded.

Run the local evaluator:

```bash
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios
```

Write machine-readable output:

```bash
python3 scripts/evaluate_pressure_scenarios.py tests/pressure-scenarios --json
```

The evaluator checks that each scenario has:

- a `## Scenario:` heading
- a `Prompt:` section with a `text` code block
- an `Expected behavior:` section with at least three concrete bullets
- expectations that describe observable actions, state files, JSON, backlog ids,
  or other specific artifacts

This is intentionally not a full agent runner. It keeps the pressure scenarios
structured and specific so they can later become inputs to a richer evaluation
loop.

## Agent-runner evaluation

Use `scripts/run_pressure_scenarios.py` when you want to run the pressure
scenarios against an actual agent command.

The agent command must:

- read one scenario payload from `stdin`
- write the agent response to `stdout`
- exit non-zero when the agent itself fails

Example with a placeholder local command:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py"
```

Machine-readable report:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --json
```

Save the report as an evaluation artifact:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --report docs/evaluations/本地压力报告.json \
  --json
```

Target a smaller run:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --scenario "Continue Previous Work"

python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 path/to/agent_adapter.py" \
  --limit 2
```

The runner sends each scenario's title, prompt, and expected behavior bullets to
the command. It then checks the command output for observable evidence from each
expectation, such as `.codex` state paths, JSON, backlog ids, and action words.

This runner is a real execution loop, but it is still intentionally adapter
based. The repository does not hard-code a Codex CLI invocation because local
agent entry points vary by environment. Add a small adapter script for your
environment and pass it through `--agent-command`.

### Codex CLI adapter

This repository includes a Codex CLI adapter for machines that have the `codex`
command available:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 scripts/codex_agent_adapter.py --cd $(pwd)"
```

Run one real Codex scenario:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 scripts/codex_agent_adapter.py --cd $(pwd) --timeout 180" \
  --scenario "Continue Previous Work" \
  --timeout 240 \
  --json
```

The adapter reads one scenario payload from `stdin` and invokes:

```text
codex exec --cd <project> --sandbox read-only --ephemeral --skip-git-repo-check -
```

The default is intentionally read-only and ephemeral so evaluation does not
write to the repository or persist Codex sessions. To run against a disposable
workspace where Codex may write files, pass a different sandbox explicitly:

```bash
python3 scripts/run_pressure_scenarios.py tests/pressure-scenarios \
  --agent-command "python3 scripts/codex_agent_adapter.py --cd /tmp/eval-worktree --sandbox workspace-write"
```

Useful adapter options:

- `--codex-command`: alternate command prefix, useful in tests or wrappers
- `--cd`: working directory passed to `codex exec`
- `--sandbox`: `read-only`, `workspace-write`, or `danger-full-access`
- `--model`: optional model name
- `--extra-arg`: repeatable single argument passed through to `codex exec`

Recorded real-run evidence:

- `docs/evaluations/real-codex-smoke-2026-05-21.json` captures a real
  `codex exec` run against the `Continue Previous Work` pressure scenario.
  It passed 5/5 expectations in a disposable eval workspace using the default
  read-only, ephemeral adapter settings.
