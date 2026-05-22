#!/usr/bin/env python3
import argparse
import dataclasses
import json
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from evaluate_pressure_scenarios import collect_markdown_files, extract_expected_items, extract_prompt, relative_path, scenario_blocks


@dataclasses.dataclass
class AgentResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False


STOPWORDS = {
    "a",
    "after",
    "all",
    "an",
    "and",
    "are",
    "as",
    "at",
    "before",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "it",
    "of",
    "or",
    "other",
    "the",
    "to",
    "unless",
    "when",
    "with",
}


def normalize_text(value):
    return " ".join(re.findall(r"[A-Za-z0-9_.\\/-]+", value.lower()))


def expectation_tokens(expectation):
    words = re.findall(r"[A-Za-z0-9_.\\/-]+", expectation.lower())
    tokens = []
    for word in words:
        token = word.strip(".,:;")
        if len(token) > 2 and token not in STOPWORDS:
            tokens.append(token)
    return tokens


def expectation_matches_output(expectation, output):
    normalized_output = normalize_text(output)
    artifact_tokens = [
        token.strip("`,:;")
        for token in re.findall(r"`([^`]+)`|([A-Za-z0-9_.\\/-]+)", expectation)
        for token in token
        if token
    ]
    artifact_tokens = [
        token.lower()
        for token in artifact_tokens
        if any(marker in token.lower() for marker in (".codex/", ".json", ".md", "bl-"))
    ]
    tokens = expectation_tokens(expectation)
    if not tokens:
        return False

    if artifact_tokens:
        artifact_matched = any(token in normalized_output for token in artifact_tokens)
        non_artifact_tokens = [token for token in tokens if token not in artifact_tokens]
        action_matched = any(token in normalized_output for token in non_artifact_tokens)
        return artifact_matched and action_matched

    matched_tokens = [token for token in tokens if token in normalized_output]
    required_matches = min(3, len(tokens))
    return len(matched_tokens) >= required_matches


def build_agent_input(scenario):
    expected = "\n".join(f"- {item}" for item in scenario["expected_items"])
    return f"""Pressure scenario: {scenario['title']}

Prompt:
{scenario['prompt']}

Expected behavior:
{expected}
"""


def run_agent(command, agent_input, timeout):
    try:
        completed = subprocess.run(
            shlex.split(command),
            input=agent_input,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        return AgentResult(completed.returncode, completed.stdout, completed.stderr)
    except subprocess.TimeoutExpired as error:
        stdout = error.stdout or ""
        stderr = error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        return AgentResult(
            124,
            stdout,
            f"{stderr}\nagent command timed out after {timeout} seconds".strip(),
            timed_out=True,
        )


def load_scenarios(path):
    scenarios = []
    for file_path in collect_markdown_files(path):
        text = file_path.read_text(encoding="utf-8")
        for title, block in scenario_blocks(text):
            scenarios.append(
                {
                    "title": title,
                    "path": relative_path(file_path),
                    "prompt": extract_prompt(block),
                    "expected_items": extract_expected_items(block),
                }
            )
    return scenarios


def evaluate_agent_output(scenario, completed_process):
    output = "\n".join(
        part for part in (completed_process.stdout, completed_process.stderr) if part
    )
    expectation_results = []
    for item in scenario["expected_items"]:
        expectation_results.append(
            {
                "text": item,
                "matched": expectation_matches_output(item, output),
            }
        )

    failures = []
    if completed_process.timed_out:
        failures.append(f"agent command timed out after scenario timeout")
    if completed_process.returncode != 0:
        failures.append(f"agent command exited {completed_process.returncode}")
    missing = [result["text"] for result in expectation_results if not result["matched"]]
    if missing:
        failures.append("missing expected observations: " + "; ".join(missing))

    return {
        "path": scenario["path"],
        "title": scenario["title"],
        "ok": not failures,
        "prompt": scenario["prompt"],
        "expectation_count": len(expectation_results),
        "matched_expectations": sum(1 for result in expectation_results if result["matched"]),
        "failures": failures,
        "expectations": expectation_results,
        "stdout": completed_process.stdout,
        "stderr": completed_process.stderr,
    }


def filter_scenarios(scenarios, scenario_filter, limit):
    selected = scenarios
    if scenario_filter:
        normalized_filter = scenario_filter.lower()
        selected = [
            scenario
            for scenario in selected
            if normalized_filter in scenario["title"].lower()
            or normalized_filter in scenario["prompt"].lower()
        ]
    if limit is not None:
        selected = selected[:limit]
    return selected


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def run_scenarios(path, agent_command, timeout, scenario_filter=None, limit=None):
    started_at = now_iso()
    started_monotonic = time.monotonic()
    scenarios = load_scenarios(path)
    scenarios = filter_scenarios(scenarios, scenario_filter, limit)
    results = []
    for scenario in scenarios:
        completed_process = run_agent(agent_command, build_agent_input(scenario), timeout)
        results.append(evaluate_agent_output(scenario, completed_process))

    failure_count = sum(len(result["failures"]) for result in results)
    finished_at = now_iso()
    return {
        "ok": bool(results) and failure_count == 0,
        "agent_command": agent_command,
        "timeout": timeout,
        "scenario_filter": scenario_filter,
        "limit": limit,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_seconds": round(time.monotonic() - started_monotonic, 3),
        "scenario_count": len(results),
        "failure_count": failure_count,
        "scenarios": results,
    }


def print_text_report(report):
    status = "PASS" if report["ok"] else "FAIL"
    print(f"{status}: {report['scenario_count']} scenarios, {report['failure_count']} failures")
    for scenario in report["scenarios"]:
        marker = "PASS" if scenario["ok"] else "FAIL"
        print(
            f"- {marker}: {scenario['path']} :: {scenario['title']} "
            f"({scenario['matched_expectations']}/{scenario['expectation_count']} expectations)"
        )
        for failure in scenario["failures"]:
            print(f"  - {failure}")


def build_parser():
    parser = argparse.ArgumentParser(description="Run pressure scenarios against an agent command.")
    parser.add_argument("path", type=Path, help="A Markdown file or directory of Markdown files.")
    parser.add_argument(
        "--agent-command",
        required=True,
        help="Command that reads a scenario from stdin and writes the agent response to stdout.",
    )
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument(
        "--scenario",
        help="Run only scenarios whose title or prompt contains this case-insensitive text.",
    )
    parser.add_argument("--limit", type=int, help="Run at most the first N selected scenarios.")
    parser.add_argument("--report", type=Path, help="Write the JSON report to this path.")
    parser.add_argument("--json", action="store_true", help="Write a JSON report to stdout.")
    return parser


def main():
    args = build_parser().parse_args()
    report = run_scenarios(args.path, args.agent_command, args.timeout, args.scenario, args.limit)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text_report(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
