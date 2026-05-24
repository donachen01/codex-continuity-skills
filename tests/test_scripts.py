import json
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
HANDOFF_SCRIPT = PROJECT_ROOT / "skills" / "handoff" / "scripts" / "handoff.py"
BACKLOG_SCRIPT = PROJECT_ROOT / "skills" / "backlog" / "scripts" / "backlog.py"
INSTALL_SCRIPT = PROJECT_ROOT / "scripts" / "install.py"
PRESSURE_EVALUATOR = PROJECT_ROOT / "scripts" / "evaluate_pressure_scenarios.py"
PRESSURE_RUNNER = PROJECT_ROOT / "scripts" / "run_pressure_scenarios.py"
CODEX_ADAPTER = PROJECT_ROOT / "scripts" / "codex_agent_adapter.py"


def run_script(script, *args, cwd):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        check=True,
        text=True,
        capture_output=True,
    )


class ScriptTests(unittest.TestCase):
    def test_readme_documents_installation_and_daily_usage(self):
        readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

        required_phrases = [
            "Install the skills",
            "~/.codex/skills",
            "scripts/install.py",
            "Enable continuity in a project",
            ".codex/交接/当前.md",
            ".codex/待办/队列.json",
            "continue previous work",
            "save progress",
            "scripts/handoff.py save",
            "scripts/backlog.py add",
        ]

        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, readme)

    def test_install_script_dry_run_does_not_write_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target_dir = Path(tmpdir) / "skills"
            result = run_script(INSTALL_SCRIPT, "--target", str(target_dir), "--dry-run", cwd=PROJECT_ROOT)

            self.assertIn("Would install handoff", result.stdout)
            self.assertIn("Would install backlog", result.stdout)
            self.assertFalse(target_dir.exists())

    def test_install_script_copies_both_skills_to_target(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target_dir = Path(tmpdir) / "skills"
            result = run_script(INSTALL_SCRIPT, "--target", str(target_dir), cwd=PROJECT_ROOT)

            self.assertIn("Installed handoff", result.stdout)
            self.assertIn("Installed backlog", result.stdout)
            self.assertTrue((target_dir / "handoff" / "SKILL.md").exists())
            self.assertTrue((target_dir / "handoff" / "scripts" / "handoff.py").exists())
            self.assertTrue((target_dir / "handoff" / "references" / "handoff-format.md").exists())
            self.assertTrue((target_dir / "backlog" / "SKILL.md").exists())
            self.assertTrue((target_dir / "backlog" / "scripts" / "backlog.py").exists())
            self.assertTrue((target_dir / "backlog" / "references" / "backlog-format.md").exists())

    def test_pressure_scenario_evaluator_reports_all_current_scenarios(self):
        result = run_script(
            PRESSURE_EVALUATOR,
            "tests/pressure-scenarios",
            "--json",
            cwd=PROJECT_ROOT,
        )

        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["scenario_count"], 14)
        self.assertEqual(report["failure_count"], 0)
        self.assertEqual(
            sorted(path_report["path"] for path_report in report["files"]),
            ["tests/pressure-scenarios/backlog.md", "tests/pressure-scenarios/handoff.md"],
        )

    def test_pressure_scenario_evaluator_rejects_vague_scenario(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            scenario_dir = Path(tmpdir) / "pressure-scenarios"
            scenario_dir.mkdir()
            (scenario_dir / "vague.md").write_text(
                """# Vague Scenarios

## Scenario: Too Vague

Prompt:

```text
continue
```

Expected behavior:

- Works well.
""",
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, str(PRESSURE_EVALUATOR), str(scenario_dir), "--json"],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            report = json.loads(result.stdout)
            self.assertFalse(report["ok"])
            self.assertEqual(report["scenario_count"], 1)
            self.assertGreater(report["failure_count"], 0)

    def test_pressure_runner_passes_when_fake_agent_mentions_expected_observations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            scenario_dir = tmp_path / "pressure-scenarios"
            scenario_dir.mkdir()
            (scenario_dir / "sample.md").write_text(
                """# Sample Pressure Scenarios

## Scenario: Save Progress

Prompt:

```text
save progress
```

Expected behavior:

- 读取 `.codex/交接/当前.md` 后再更新状态。
- 更新 `.codex/待办/队列.json` 并写入待处理的下一步。
- 待办同步后写入有效 JSON。
""",
                encoding="utf-8",
            )
            fake_agent = tmp_path / "fake_agent.py"
            fake_agent.write_text(
                """#!/usr/bin/env python3
import sys

_ = sys.stdin.read()
print("读取 .codex/交接/当前.md")
print("更新 .codex/待办/队列.json")
print("写入有效 JSON")
""",
                encoding="utf-8",
            )

            result = run_script(
                PRESSURE_RUNNER,
                str(scenario_dir),
                "--agent-command",
                f"{sys.executable} {fake_agent}",
                "--json",
                cwd=PROJECT_ROOT,
            )

            report = json.loads(result.stdout)
            self.assertTrue(report["通过"])
            self.assertEqual(report["场景数量"], 1)
            self.assertEqual(report["失败数量"], 0)
            self.assertEqual(report["场景"][0]["命中期望数量"], 3)

    def test_pressure_runner_fails_when_fake_agent_omits_expected_observations(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            scenario_dir = tmp_path / "pressure-scenarios"
            scenario_dir.mkdir()
            (scenario_dir / "sample.md").write_text(
                """# Sample Pressure Scenarios

## Scenario: Continue Work

Prompt:

```text
continue previous work
```

Expected behavior:

- 读取 `.codex/交接/当前.md` 后再读取其他连续性文件。
- 交接之后读取 `.codex/待办/队列.json`。
- 开始最高优先级且未阻塞的待办事项。
""",
                encoding="utf-8",
            )
            fake_agent = tmp_path / "fake_agent.py"
            fake_agent.write_text(
                """#!/usr/bin/env python3
import sys

_ = sys.stdin.read()
print("读取 .codex/交接/当前.md")
""",
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(PRESSURE_RUNNER),
                    str(scenario_dir),
                    "--agent-command",
                    f"{sys.executable} {fake_agent}",
                    "--json",
                ],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            report = json.loads(result.stdout)
            self.assertFalse(report["通过"])
            self.assertEqual(report["场景数量"], 1)
            self.assertGreater(report["失败数量"], 0)
            self.assertEqual(report["场景"][0]["命中期望数量"], 1)

    def test_pressure_runner_reports_agent_timeout_as_json_failure(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            scenario_dir = tmp_path / "pressure-scenarios"
            scenario_dir.mkdir()
            (scenario_dir / "sample.md").write_text(
                """# Sample Pressure Scenarios

## Scenario: Timeout

Prompt:

```text
continue previous work
```

Expected behavior:

- 读取 `.codex/交接/当前.md`。
- 读取 `.codex/待办/队列.json`。
- 总结下一步行动。
""",
                encoding="utf-8",
            )
            slow_agent = tmp_path / "slow_agent.py"
            slow_agent.write_text(
                """#!/usr/bin/env python3
import time

time.sleep(2)
""",
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(PRESSURE_RUNNER),
                    str(scenario_dir),
                    "--agent-command",
                    f"{sys.executable} {slow_agent}",
                    "--timeout",
                    "0.1",
                    "--json",
                ],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            report = json.loads(result.stdout)
            self.assertFalse(report["通过"])
            self.assertIn("timed out", report["场景"][0]["失败原因"][0])

    def test_pressure_runner_filters_scenarios_by_title(self):
        result = run_script(
            PRESSURE_RUNNER,
            "tests/pressure-scenarios",
            "--agent-command",
            f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}",
            "--scenario",
            "继续上次工作",
            "--json",
            cwd=PROJECT_ROOT,
        )

        report = json.loads(result.stdout)
        self.assertTrue(report["通过"])
        self.assertEqual(report["场景数量"], 1)
        self.assertEqual(report["场景"][0]["标题"], "继续上次工作")

    def test_pressure_runner_limits_scenarios(self):
        result = run_script(
            PRESSURE_RUNNER,
            "tests/pressure-scenarios",
            "--agent-command",
            f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}",
            "--limit",
            "2",
            "--json",
            cwd=PROJECT_ROOT,
        )

        report = json.loads(result.stdout)
        self.assertTrue(report["通过"])
        self.assertEqual(report["场景数量"], 2)

    def test_pressure_runner_writes_report_with_run_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            report_path = Path(tmpdir) / "reports" / "压力报告.json"

            result = run_script(
                PRESSURE_RUNNER,
                "tests/pressure-scenarios",
                "--agent-command",
                f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}",
            "--scenario",
            "继续上次工作",
            "--report",
            str(report_path),
                "--json",
                cwd=PROJECT_ROOT,
            )

            stdout_report = json.loads(result.stdout)
            written_report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(stdout_report["通过"])
            self.assertEqual(written_report["场景数量"], 1)
            self.assertEqual(written_report["代理命令"], f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}")
            self.assertEqual(written_report["场景筛选"], "继续上次工作")
            self.assertIn("开始时间", written_report)
            self.assertIn("结束时间", written_report)
            self.assertIn("耗时秒数", written_report)

    def test_codex_adapter_invokes_codex_exec_with_scenario_payload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            captured_stdin = tmp_path / "captured-stdin.txt"
            fake_codex = tmp_path / "fake_codex.py"
            fake_codex.write_text(
                f"""#!/usr/bin/env python3
import pathlib
import sys

pathlib.Path({str(captured_stdin)!r}).write_text(sys.stdin.read(), encoding="utf-8")
print("fake codex response: 读取 .codex/交接/当前.md")
print("argv:", " ".join(sys.argv[1:]))
""",
                encoding="utf-8",
            )

            result = run_script(
                CODEX_ADAPTER,
                "--codex-command",
                f"{sys.executable} {fake_codex}",
                "--cd",
                str(PROJECT_ROOT),
                cwd=PROJECT_ROOT,
            )

            self.assertIn("fake codex response", result.stdout)
            self.assertIn("exec", result.stdout)
            self.assertIn("-", result.stdout)
            self.assertNotIn("--ask-for-approval", result.stdout)
            self.assertIn("Pressure scenario:", captured_stdin.read_text(encoding="utf-8"))

    def test_handoff_save_writes_current_and_archive(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            result = run_script(
                HANDOFF_SCRIPT,
                "save",
                "--title",
                "示例项目",
                "--goal",
                "保存足够上下文，方便继续。",
                "--current-state",
                "第一版工作流已经实现。",
                "--completed",
                "创建了技能草稿。",
                "--changed-file",
                "skills/handoff/SKILL.md: 增加工作流。",
                "--decision",
                "保持快照简洁。",
                "--validation",
                "unittest：通过",
                "--next-step",
                "创建待办技能。",
                "--risk",
                "快照可能过长。",
                "--resume-prompt",
                "继续处理待办。",
                "--timestamp",
                "2026-05-21T18:50:00+08:00",
                cwd=tmp_path,
            )

            current = tmp_path / ".codex" / "交接" / "当前.md"
            archive = tmp_path / ".codex" / "交接" / "归档" / "2026-05-21-1850-示例项目.md"

            self.assertEqual(Path(result.stdout.strip()).resolve(), current.resolve())
            self.assertTrue(current.exists())
            self.assertTrue(archive.exists())
            self.assertEqual(current.read_text(), archive.read_text())
            self.assertIn("# 交接：示例项目", current.read_text(encoding="utf-8"))
            self.assertIn("## 当前状态", current.read_text(encoding="utf-8"))
            self.assertIn("- `skills/handoff/SKILL.md`：增加工作流。", current.read_text(encoding="utf-8"))

    def test_handoff_rejects_english_human_content(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            result = subprocess.run(
                [
                    sys.executable,
                    str(HANDOFF_SCRIPT),
                    "save",
                    "--title",
                    "Example Project",
                    "--goal",
                    "保存上下文。",
                    "--current-state",
                    "已经完成基础实现。",
                    "--resume-prompt",
                    "继续。",
                ],
                cwd=tmp_path,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("必须使用中文", result.stderr)

    def test_handoff_save_accepts_rico_continuity_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            run_script(
                HANDOFF_SCRIPT,
                "save",
                "--title",
                "连续性升级",
                "--goal",
                "让跨会话连续性保持一致。",
                "--current-state",
                "v0.2 设计已经确认。",
                "--current-line",
                "把 RICO 和 ECC 模式吸收到轻量技能中。",
                "--cue",
                "高压缩",
                "--cue",
                "交接就绪",
                "--origin-type",
                "github_research",
                "--origin-ref",
                "jejehuang7777/rico-memory-ops",
                "--boundary-check",
                "不包含私人历史，只发布方法。",
                "--next-one-thing",
                "给待办事项增加 RICO 字段。",
                "--resume-prompt",
                "继续 v0.2 连续性升级。",
                "--timestamp",
                "2026-05-21T19:10:00+08:00",
                cwd=tmp_path,
            )

            current = tmp_path / ".codex" / "交接" / "当前.md"
            text = current.read_text(encoding="utf-8")
            self.assertIn("## 当前主线", text)
            self.assertIn("把 RICO 和 ECC 模式吸收到轻量技能中。", text)
            self.assertIn("## 唤醒线索", text)
            self.assertIn("- 高压缩", text)
            self.assertIn("- 交接就绪", text)
            self.assertIn("## 来源", text)
            self.assertIn("- 来源类型：github_research", text)
            self.assertIn("- 来源引用：jejehuang7777/rico-memory-ops", text)
            self.assertIn("## 边界检查", text)
            self.assertIn("不包含私人历史，只发布方法。", text)
            self.assertIn("## 下一件事", text)
            self.assertIn("给待办事项增加 RICO 字段。", text)

    def test_handoff_save_accepts_real_engine_continuity_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            run_script(
                HANDOFF_SCRIPT,
                "save",
                "--title",
                "真实缺陷回放",
                "--goal",
                "为真实工程缺陷保留证据纪律。",
                "--current-state",
                "真实牌局回放缺陷需要带原始日志修复。",
                "--source-of-truth",
                "dotnet/AI.Core 负责 AI 决策；代码变化后必须更新文档。",
                "--ownership-boundary",
                "Godot 可以生成合法候选，但不能覆盖 C# 出牌决策。",
                "--canonical-doc",
                "设计文档/内江麻将AI规则_v1.md",
                "--deprecated-context",
                "早期四川麻将规格草案只作为历史背景。",
                "--evidence",
                "ai_analysis/session-123/events.jsonl round 4 event 88",
                "--evidence",
                "测试数据统计/replay-review/report.json",
                "--verification-tier",
                "real_replay",
                "--conclusion-boundary",
                "这只能证明回放缺陷和一个扩展案例，不能证明全局 AI 强度。",
                "--resume-prompt",
                "继续处理真实回放证据包。",
                "--timestamp",
                "2026-05-22T09:10:00+08:00",
                cwd=tmp_path,
            )

            text = (tmp_path / ".codex" / "交接" / "当前.md").read_text(encoding="utf-8")
            self.assertIn("## 事实来源", text)
            self.assertIn("dotnet/AI.Core 负责 AI 决策", text)
            self.assertIn("## 责任边界", text)
            self.assertIn("不能覆盖 C# 出牌决策", text)
            self.assertIn("## 权威文档", text)
            self.assertIn("- 设计文档/内江麻将AI规则_v1.md", text)
            self.assertIn("## 过期上下文", text)
            self.assertIn("早期四川麻将规格草案", text)
            self.assertIn("## 证据包", text)
            self.assertIn("- ai_analysis/session-123/events.jsonl round 4 event 88", text)
            self.assertIn("## 验证层级", text)
            self.assertIn("真实回放", text)
            self.assertIn("## 结论边界", text)
            self.assertIn("不能证明全局 AI 强度", text)

    def test_backlog_init_add_and_done(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "待办" / "队列.json"

            run_script(BACKLOG_SCRIPT, "init", "--timestamp", "2026-05-21T18:50:00+08:00", cwd=tmp_path)
            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "编写安装文档",
                "--context",
                "用户需要安装这两个技能。",
                "--acceptance",
                "README 包含安装步骤。",
                "--priority",
                "high",
                "--source",
                "用户请求",
                "--timestamp",
                "2026-05-21T18:51:00+08:00",
                cwd=tmp_path,
            )
            run_script(
                BACKLOG_SCRIPT,
                "done",
                "BL-0001",
                "--note",
                "已验证文档存在。",
                "--timestamp",
                "2026-05-21T18:52:00+08:00",
                cwd=tmp_path,
            )

            queue = json.loads(queue_path.read_text())
            self.assertEqual(queue["更新时间"], "2026-05-21T18:52:00+08:00")
            self.assertEqual(queue["事项"][0]["编号"], "BL-0001")
            self.assertEqual(queue["事项"][0]["标题"], "编写安装文档")
            self.assertEqual(queue["事项"][0]["状态"], "已完成")
            self.assertEqual(queue["事项"][0]["优先级"], "高")
            self.assertEqual(queue["事项"][0]["备注"], ["已验证文档存在。"])

    def test_backlog_add_accepts_rico_fields_when_supplied(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "待办" / "队列.json"

            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "给交接增加边界检查",
                "--context",
                "RICO 公私边界规则应该指导恢复上下文保存。",
                "--acceptance",
                "交接文档和脚本暴露边界检查字段。",
                "--priority",
                "high",
                "--source",
                "GitHub 研究",
                "--lane",
                "continuity",
                "--decision-family",
                "privacy_boundary",
                "--cue",
                "公私边界",
                "--cue",
                "只发布方法",
                "--origin-type",
                "research",
                "--origin-ref",
                "rico-memory-ops/docs/PUBLIC_PRIVATE_BOUNDARY.md",
                "--boundary",
                "只使用合成示例，不包含私人转录摘录。",
                "--timestamp",
                "2026-05-21T19:12:00+08:00",
                cwd=tmp_path,
            )

            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            item = queue["事项"][0]
            self.assertEqual(item["线路"], "continuity")
            self.assertEqual(item["决策族"], "privacy_boundary")
            self.assertEqual(item["唤醒线索"], ["公私边界", "只发布方法"])
            self.assertEqual(
                item["来源信息"],
                {
                    "来源类型": "research",
                    "来源引用": "rico-memory-ops/docs/PUBLIC_PRIVATE_BOUNDARY.md",
                },
            )
            self.assertEqual(item["边界说明"], "只使用合成示例，不包含私人转录摘录。")

    def test_backlog_add_accepts_real_engine_evidence_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "待办" / "队列.json"

            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "修复回放中的 AI 出牌缺陷",
                "--context",
                "真实玩家回放显示 AI 打出了受保护的四张资源。",
                "--acceptance",
                "修复必须覆盖真实事件回放、扩展案例、文档更新和复核证据。",
                "--priority",
                "high",
                "--source",
                "实战复盘",
                "--decision-status",
                "confirmed",
                "--authority",
                "dotnet/AI.Core/Engines/NeijiangDecisionEngine.cs 是权威依据。",
                "--evidence-required",
                "原始 events.jsonl 回放",
                "--evidence-required",
                "同类扩展案例",
                "--test-tier",
                "real_replay",
                "--docs-to-update",
                "设计文档/内江麻将AI规则_v1.md",
                "--docs-to-update",
                "设计文档/骨灰级AI升级设计方案_v1.md",
                "--real-case-required",
                "--extension-case-required",
                "--timestamp",
                "2026-05-22T09:12:00+08:00",
                cwd=tmp_path,
            )

            item = json.loads(queue_path.read_text(encoding="utf-8"))["事项"][0]
            self.assertEqual(item["决策状态"], "confirmed")
            self.assertEqual(item["权威依据"], "dotnet/AI.Core/Engines/NeijiangDecisionEngine.cs 是权威依据。")
            self.assertEqual(
                item["所需证据"],
                ["原始 events.jsonl 回放", "同类扩展案例"],
            )
            self.assertEqual(item["验证层级"], "real_replay")
            self.assertEqual(
                item["需更新文档"],
                [
                    "设计文档/内江麻将AI规则_v1.md",
                    "设计文档/骨灰级AI升级设计方案_v1.md",
                ],
            )
            self.assertTrue(item["需要真实案例"])
            self.assertTrue(item["需要扩展案例"])

    def test_backlog_done_migrates_legacy_english_queue_to_chinese_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            legacy_path = tmp_path / ".codex" / "backlog" / "queue.json"
            legacy_path.parent.mkdir(parents=True)
            legacy_path.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "updated_at": "2026-05-21T18:50:00+08:00",
                        "items": [
                            {
                                "id": "BL-0001",
                                "title": "Create install docs",
                                "status": "pending",
                                "priority": "high",
                                "source": "user request",
                                "context": "Users need to install the skills.",
                                "acceptance": "README includes installation steps.",
                                "owner": None,
                                "created_at": "2026-05-21T18:50:00+08:00",
                                "updated_at": "2026-05-21T18:50:00+08:00",
                                "notes": [],
                            }
                        ],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            run_script(
                BACKLOG_SCRIPT,
                "done",
                "BL-0001",
                "--note",
                "迁移后完成。",
                "--timestamp",
                "2026-05-21T18:52:00+08:00",
                cwd=tmp_path,
            )

            queue_path = tmp_path / ".codex" / "待办" / "队列.json"
            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            self.assertEqual(queue["事项"][0]["编号"], "BL-0001")
            self.assertEqual(queue["事项"][0]["状态"], "已完成")
            self.assertEqual(queue["事项"][0]["备注"], ["迁移后完成。"])


if __name__ == "__main__":
    unittest.main()
