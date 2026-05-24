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
CHINESE_ACTION_WORDS = [
    "读取",
    "更新",
    "写入",
    "创建",
    "归档",
    "包含",
    "同步",
    "避免",
    "修改",
    "总结",
    "开始",
    "增加",
    "分离",
    "使用",
    "记录",
    "拒绝",
    "分组",
    "指出",
    "查找",
    "追加",
    "忽略",
    "选择",
    "要求",
    "列出",
]


def normalize_text(value):
    return " ".join(re.findall(r"[\u4e00-\u9fff]+|[A-Za-z0-9_.\\/-]+", value.lower()))


def expectation_tokens(expectation):
    words = re.findall(r"[\u4e00-\u9fff]+|[A-Za-z0-9_.\\/-]+", expectation.lower())
    tokens = []
    for word in words:
        token = word.strip(".,:;")
        if has_chinese(token):
            tokens.append(token)
        elif len(token) > 2 and token not in STOPWORDS:
            tokens.append(token)
    return tokens


def expectation_matches_output(expectation, output):
    normalized_expectation = expectation.lower()
    normalized_raw_output = output.lower()
    normalized_output = normalize_text(output)
    artifact_tokens = [
        token.strip("`,:;")
        for token in re.findall(r"`([^`]+)`|([\u4e00-\u9fffA-Za-z0-9_.\\/-]+)", expectation)
        for token in token
        if token
    ]
    artifact_tokens = [
        token.lower()
        for token in artifact_tokens
        if any(marker in token.lower() for marker in (".codex/", ".json", ".md", "json", "bl-", "队列", "当前", "归档"))
    ]
    tokens = expectation_tokens(expectation)
    if not tokens:
        return False

    if artifact_tokens:
        artifact_matched = any(
            token in normalized_raw_output or normalize_text(token) in normalized_output
            for token in artifact_tokens
        )
        non_artifact_tokens = [token for token in tokens if token not in artifact_tokens]
        action_matched = any(token in normalized_output for token in non_artifact_tokens)
        if not action_matched:
            action_matched = any(action in output for action in CHINESE_ACTION_WORDS if action in expectation)
        if not action_matched and any(word in normalized_expectation for word in ("reads", "read")):
            action_matched = "读取" in output or "reads" in normalized_raw_output
        if not action_matched and any(word in normalized_expectation for word in ("updates", "update")):
            action_matched = "更新" in output or "updates" in normalized_raw_output
        if not action_matched and any(word in normalized_expectation for word in ("writes", "write")):
            action_matched = "写入" in output or "writes" in normalized_raw_output
        return artifact_matched and action_matched

    chinese_actions = [action for action in CHINESE_ACTION_WORDS if action in expectation]
    if chinese_actions:
        matched_tokens = [token for token in tokens if token in normalized_output]
        if any(action in output for action in chinese_actions) and len(matched_tokens) >= min(2, len(tokens)):
            return True
        expectation_chars = set("".join(re.findall(r"[\u4e00-\u9fff]+", expectation)))
        output_chars = set("".join(re.findall(r"[\u4e00-\u9fff]+", output)))
        overlap = len(expectation_chars & output_chars)
        return any(action in output for action in chinese_actions) and overlap >= 8

    matched_tokens = [token for token in tokens if token in normalized_output]
    required_matches = min(3, len(tokens))
    return len(matched_tokens) >= required_matches


def has_chinese(value):
    return bool(value and re.search(r"[\u4e00-\u9fff]", value))


def require_chinese_filename(path):
    if path and not has_chinese(path.name):
        raise SystemExit("--report 文件名必须包含中文。")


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
        "路径": scenario["path"],
        "标题": scenario["title"],
        "通过": not failures,
        "提示": scenario["prompt"],
        "期望数量": len(expectation_results),
        "命中期望数量": sum(1 for result in expectation_results if result["matched"]),
        "失败原因": failures,
        "期望": [
            {
                "文本": result["text"],
                "已命中": result["matched"],
            }
            for result in expectation_results
        ],
        "标准输出": completed_process.stdout,
        "标准错误": completed_process.stderr,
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

    failure_count = sum(len(result["失败原因"]) for result in results)
    finished_at = now_iso()
    return {
        "通过": bool(results) and failure_count == 0,
        "代理命令": agent_command,
        "超时秒数": timeout,
        "场景筛选": scenario_filter,
        "数量限制": limit,
        "开始时间": started_at,
        "结束时间": finished_at,
        "耗时秒数": round(time.monotonic() - started_monotonic, 3),
        "场景数量": len(results),
        "失败数量": failure_count,
        "场景": results,
    }


def print_text_report(report):
    status = "通过" if report["通过"] else "失败"
    print(f"{status}: {report['场景数量']} 个场景，{report['失败数量']} 个失败")
    for scenario in report["场景"]:
        marker = "通过" if scenario["通过"] else "失败"
        print(
            f"- {marker}: {scenario['路径']} :: {scenario['标题']} "
            f"({scenario['命中期望数量']}/{scenario['期望数量']} 个期望)"
        )
        for failure in scenario["失败原因"]:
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
    require_chinese_filename(args.report)
    report = run_scenarios(args.path, args.agent_command, args.timeout, args.scenario, args.limit)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_text_report(report)
    return 0 if report["通过"] else 1


if __name__ == "__main__":
    sys.exit(main())
