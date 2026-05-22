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
            ".codex/handoff/current.md",
            ".codex/backlog/queue.json",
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

- Reads `.codex/handoff/current.md` before updating state.
- Updates `.codex/backlog/queue.json` with pending next steps.
- Writes valid JSON after backlog sync.
""",
                encoding="utf-8",
            )
            fake_agent = tmp_path / "fake_agent.py"
            fake_agent.write_text(
                """#!/usr/bin/env python3
import sys

_ = sys.stdin.read()
print("Reads .codex/handoff/current.md")
print("Updates .codex/backlog/queue.json")
print("Writes valid JSON")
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
            self.assertTrue(report["ok"])
            self.assertEqual(report["scenario_count"], 1)
            self.assertEqual(report["failure_count"], 0)
            self.assertEqual(report["scenarios"][0]["matched_expectations"], 3)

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

- Reads `.codex/handoff/current.md` before other continuity files.
- Reads `.codex/backlog/queue.json` after the handoff.
- Starts the highest-priority unblocked backlog item.
""",
                encoding="utf-8",
            )
            fake_agent = tmp_path / "fake_agent.py"
            fake_agent.write_text(
                """#!/usr/bin/env python3
import sys

_ = sys.stdin.read()
print("Reads .codex/handoff/current.md")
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
            self.assertFalse(report["ok"])
            self.assertEqual(report["scenario_count"], 1)
            self.assertGreater(report["failure_count"], 0)
            self.assertEqual(report["scenarios"][0]["matched_expectations"], 1)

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

- Reads `.codex/handoff/current.md`.
- Reads `.codex/backlog/queue.json`.
- Summarizes the next action.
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
            self.assertFalse(report["ok"])
            self.assertIn("timed out", report["scenarios"][0]["failures"][0])

    def test_pressure_runner_filters_scenarios_by_title(self):
        result = run_script(
            PRESSURE_RUNNER,
            "tests/pressure-scenarios",
            "--agent-command",
            f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}",
            "--scenario",
            "Continue Previous Work",
            "--json",
            cwd=PROJECT_ROOT,
        )

        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["scenario_count"], 1)
        self.assertEqual(report["scenarios"][0]["title"], "Continue Previous Work")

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
        self.assertTrue(report["ok"])
        self.assertEqual(report["scenario_count"], 2)

    def test_pressure_runner_writes_report_with_run_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            report_path = Path(tmpdir) / "reports" / "pressure.json"

            result = run_script(
                PRESSURE_RUNNER,
                "tests/pressure-scenarios",
                "--agent-command",
                f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}",
                "--scenario",
                "Continue Previous Work",
                "--report",
                str(report_path),
                "--json",
                cwd=PROJECT_ROOT,
            )

            stdout_report = json.loads(result.stdout)
            written_report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(stdout_report["ok"])
            self.assertEqual(written_report["scenario_count"], 1)
            self.assertEqual(written_report["agent_command"], f"{shlex.quote(sys.executable)} {shlex.quote(str(PROJECT_ROOT / 'tests' / 'fixtures' / 'passing_agent.py'))}")
            self.assertEqual(written_report["scenario_filter"], "Continue Previous Work")
            self.assertIn("started_at", written_report)
            self.assertIn("finished_at", written_report)
            self.assertIn("duration_seconds", written_report)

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
print("fake codex response: Reads .codex/handoff/current.md")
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
                "Example Project",
                "--goal",
                "Keep enough context to resume.",
                "--current-state",
                "The first workflow is implemented.",
                "--completed",
                "Created a draft skill.",
                "--changed-file",
                "skills/handoff/SKILL.md: Added workflow.",
                "--decision",
                "Keep snapshots concise.",
                "--validation",
                "unittest: passed",
                "--next-step",
                "Create backlog skill.",
                "--risk",
                "Snapshot may get too verbose.",
                "--resume-prompt",
                "Continue from the backlog.",
                "--timestamp",
                "2026-05-21T18:50:00+08:00",
                cwd=tmp_path,
            )

            current = tmp_path / ".codex" / "handoff" / "current.md"
            archive = tmp_path / ".codex" / "handoff" / "archive" / "2026-05-21-1850-example-project.md"

            self.assertEqual(Path(result.stdout.strip()).resolve(), current.resolve())
            self.assertTrue(current.exists())
            self.assertTrue(archive.exists())
            self.assertEqual(current.read_text(), archive.read_text())
            self.assertIn("# Handoff: Example Project", current.read_text())
            self.assertIn("- `skills/handoff/SKILL.md`: Added workflow.", current.read_text())

    def test_handoff_save_accepts_rico_continuity_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            run_script(
                HANDOFF_SCRIPT,
                "save",
                "--title",
                "Continuity Upgrade",
                "--goal",
                "Keep continuity coherent across sessions.",
                "--current-state",
                "The v0.2 design is approved.",
                "--current-line",
                "Absorb RICO and ECC patterns into lightweight skills.",
                "--cue",
                "high_compression",
                "--cue",
                "handoff_readiness",
                "--origin-type",
                "github_research",
                "--origin-ref",
                "jejehuang7777/rico-memory-ops",
                "--boundary-check",
                "No private user history included; publish method only.",
                "--next-one-thing",
                "Add RICO fields to backlog items.",
                "--resume-prompt",
                "Continue the v0.2 continuity upgrade.",
                "--timestamp",
                "2026-05-21T19:10:00+08:00",
                cwd=tmp_path,
            )

            current = tmp_path / ".codex" / "handoff" / "current.md"
            text = current.read_text(encoding="utf-8")
            self.assertIn("## Current Line", text)
            self.assertIn("Absorb RICO and ECC patterns into lightweight skills.", text)
            self.assertIn("## Wake Cues", text)
            self.assertIn("- high_compression", text)
            self.assertIn("- handoff_readiness", text)
            self.assertIn("## Origin", text)
            self.assertIn("- Source type: github_research", text)
            self.assertIn("- Source ref: jejehuang7777/rico-memory-ops", text)
            self.assertIn("## Boundary Check", text)
            self.assertIn("No private user history included; publish method only.", text)
            self.assertIn("## Next One Thing", text)
            self.assertIn("Add RICO fields to backlog items.", text)

    def test_handoff_save_accepts_real_engine_continuity_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            run_script(
                HANDOFF_SCRIPT,
                "save",
                "--title",
                "Real Bug Replay",
                "--goal",
                "Preserve evidence discipline for a real engineering bug.",
                "--current-state",
                "A real game replay bug needs a fix with source logs.",
                "--source-of-truth",
                "dotnet/AI.Core owns AI decisions; docs must be updated after code changes.",
                "--ownership-boundary",
                "Godot may generate legal candidates, but must not override C# discard decisions.",
                "--canonical-doc",
                "设计文档/内江麻将AI规则_v1.md",
                "--deprecated-context",
                "早期四川麻将规格草案 only for historical background.",
                "--evidence",
                "ai_analysis/session-123/events.jsonl round 4 event 88",
                "--evidence",
                "测试数据统计/replay-review/report.json",
                "--verification-tier",
                "real_replay",
                "--conclusion-boundary",
                "This proves the replayed bug and one extension case, not global AI strength.",
                "--resume-prompt",
                "Continue from the real replay evidence pack.",
                "--timestamp",
                "2026-05-22T09:10:00+08:00",
                cwd=tmp_path,
            )

            text = (tmp_path / ".codex" / "handoff" / "current.md").read_text(encoding="utf-8")
            self.assertIn("## Source Of Truth", text)
            self.assertIn("dotnet/AI.Core owns AI decisions", text)
            self.assertIn("## Ownership Boundary", text)
            self.assertIn("must not override C# discard decisions", text)
            self.assertIn("## Canonical Docs", text)
            self.assertIn("- 设计文档/内江麻将AI规则_v1.md", text)
            self.assertIn("## Deprecated Context", text)
            self.assertIn("早期四川麻将规格草案", text)
            self.assertIn("## Evidence Pack", text)
            self.assertIn("- ai_analysis/session-123/events.jsonl round 4 event 88", text)
            self.assertIn("## Verification Tier", text)
            self.assertIn("real_replay", text)
            self.assertIn("## Conclusion Boundary", text)
            self.assertIn("not global AI strength", text)

    def test_backlog_init_add_and_done(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "backlog" / "queue.json"

            run_script(BACKLOG_SCRIPT, "init", "--timestamp", "2026-05-21T18:50:00+08:00", cwd=tmp_path)
            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "Create install docs",
                "--context",
                "Users need to install the skills.",
                "--acceptance",
                "README includes installation steps.",
                "--priority",
                "high",
                "--source",
                "user request",
                "--timestamp",
                "2026-05-21T18:51:00+08:00",
                cwd=tmp_path,
            )
            run_script(
                BACKLOG_SCRIPT,
                "done",
                "BL-0001",
                "--note",
                "Verified docs exist.",
                "--timestamp",
                "2026-05-21T18:52:00+08:00",
                cwd=tmp_path,
            )

            queue = json.loads(queue_path.read_text())
            self.assertEqual(queue["updated_at"], "2026-05-21T18:52:00+08:00")
            self.assertEqual(queue["items"][0]["id"], "BL-0001")
            self.assertEqual(queue["items"][0]["title"], "Create install docs")
            self.assertEqual(queue["items"][0]["status"], "done")
            self.assertEqual(queue["items"][0]["priority"], "high")
            self.assertEqual(queue["items"][0]["notes"], ["Verified docs exist."])

    def test_backlog_add_accepts_rico_fields_when_supplied(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "backlog" / "queue.json"

            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "Add boundary checks to handoff",
                "--context",
                "RICO public/private rules should guide saved recovery context.",
                "--acceptance",
                "Handoff docs and script expose a boundary check field.",
                "--priority",
                "high",
                "--source",
                "GitHub research",
                "--lane",
                "continuity",
                "--decision-family",
                "privacy_boundary",
                "--cue",
                "public_private_boundary",
                "--cue",
                "publish_method_only",
                "--origin-type",
                "research",
                "--origin-ref",
                "rico-memory-ops/docs/PUBLIC_PRIVATE_BOUNDARY.md",
                "--boundary",
                "Synthetic examples only; no private transcript excerpts.",
                "--timestamp",
                "2026-05-21T19:12:00+08:00",
                cwd=tmp_path,
            )

            queue = json.loads(queue_path.read_text(encoding="utf-8"))
            item = queue["items"][0]
            self.assertEqual(item["lane"], "continuity")
            self.assertEqual(item["decision_family"], "privacy_boundary")
            self.assertEqual(item["cues"], ["public_private_boundary", "publish_method_only"])
            self.assertEqual(
                item["origin"],
                {
                    "source_type": "research",
                    "source_ref": "rico-memory-ops/docs/PUBLIC_PRIVATE_BOUNDARY.md",
                },
            )
            self.assertEqual(item["boundary"], "Synthetic examples only; no private transcript excerpts.")

    def test_backlog_add_accepts_real_engine_evidence_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            queue_path = tmp_path / ".codex" / "backlog" / "queue.json"

            run_script(
                BACKLOG_SCRIPT,
                "add",
                "--title",
                "Fix replayed AI discard bug",
                "--context",
                "A real player replay showed the AI discarding a protected four-of-a-kind resource.",
                "--acceptance",
                "Fix is covered by the real event replay, an extension case, updated docs, and review evidence.",
                "--priority",
                "high",
                "--source",
                "实战复盘",
                "--decision-status",
                "confirmed",
                "--authority",
                "dotnet/AI.Core/Engines/NeijiangDecisionEngine.cs",
                "--evidence-required",
                "original events.jsonl replay",
                "--evidence-required",
                "same-class extension case",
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

            item = json.loads(queue_path.read_text(encoding="utf-8"))["items"][0]
            self.assertEqual(item["decision_status"], "confirmed")
            self.assertEqual(item["authority"], "dotnet/AI.Core/Engines/NeijiangDecisionEngine.cs")
            self.assertEqual(
                item["evidence_required"],
                ["original events.jsonl replay", "same-class extension case"],
            )
            self.assertEqual(item["test_tier"], "real_replay")
            self.assertEqual(
                item["docs_to_update"],
                [
                    "设计文档/内江麻将AI规则_v1.md",
                    "设计文档/骨灰级AI升级设计方案_v1.md",
                ],
            )
            self.assertTrue(item["real_case_required"])
            self.assertTrue(item["extension_case_required"])


if __name__ == "__main__":
    unittest.main()
