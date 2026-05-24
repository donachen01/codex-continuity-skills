#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path


ACTION_WORDS = {
    "add",
    "adds",
    "archive",
    "archives",
    "avoid",
    "avoids",
    "call",
    "calls",
    "create",
    "creates",
    "does",
    "find",
    "finds",
    "group",
    "groups",
    "ignore",
    "ignores",
    "include",
    "includes",
    "list",
    "lists",
    "mark",
    "marks",
    "record",
    "records",
    "refuse",
    "refuses",
    "require",
    "requires",
    "read",
    "reads",
    "separate",
    "separates",
    "select",
    "selects",
    "start",
    "starts",
    "summarize",
    "summarizes",
    "sync",
    "syncs",
    "update",
    "updates",
    "use",
    "uses",
    "write",
    "writes",
}
CHINESE_ACTION_WORDS = {
    "读取",
    "更新",
    "写入",
    "创建",
    "增加",
    "归档",
    "包含",
    "同步",
    "避免",
    "总结",
    "开始",
    "排序",
    "分组",
    "指出",
    "查找",
    "标记",
    "追加",
    "修改",
    "选择",
    "使用",
    "记录",
    "要求",
    "列出",
    "拒绝",
    "分离",
    "给",
    "把",
    "确认",
    "完成",
}


def relative_path(path):
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def scenario_blocks(text):
    pattern = re.compile(r"^## Scenario:\s*(?P<title>.+?)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        yield match.group("title").strip(), text[start:end]


def extract_prompt(block):
    match = re.search(r"Prompt:\s*```text\s*(?P<prompt>.*?)```", block, re.DOTALL)
    if not match:
        return ""
    return match.group("prompt").strip()


def extract_expected_items(block):
    match = re.search(r"Expected behavior:\s*(?P<body>.*)", block, re.DOTALL)
    if not match:
        return []
    items = []
    for line in match.group("body").splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            items.append(stripped[2:].strip())
        elif items and stripped:
            items[-1] = f"{items[-1]} {stripped}"
    return items


def expectation_is_specific(item):
    words = {word.lower() for word in re.findall(r"[A-Za-z]+", item)}
    has_action = bool(words & ACTION_WORDS)
    has_chinese_action = any(action in item for action in CHINESE_ACTION_WORDS)
    has_artifact = any(
        token in item
        for token in (
            ".codex/",
            "BL-",
            "`",
            ".json",
            ".md",
            "JSON",
            "queue",
            "队列",
            "当前",
            "归档",
            "字段",
            "事项",
        )
    )
    has_enough_detail = len(words) >= 5 or len(item) >= 12
    return (has_action or has_chinese_action) and (has_artifact or has_enough_detail)


def evaluate_scenario(title, block):
    failures = []
    prompt = extract_prompt(block)
    expected_items = extract_expected_items(block)

    if not prompt:
        failures.append("missing Prompt text code block")
    if not expected_items:
        failures.append("missing Expected behavior bullet list")
    if len(expected_items) < 3:
        failures.append("expected behavior should contain at least 3 bullets")

    vague_items = [item for item in expected_items if not expectation_is_specific(item)]
    if vague_items:
        failures.append("expected behavior contains vague bullets: " + "; ".join(vague_items))

    return {
        "title": title,
        "ok": not failures,
        "prompt": prompt,
        "expectation_count": len(expected_items),
        "failures": failures,
    }


def evaluate_file(path):
    text = path.read_text(encoding="utf-8")
    scenarios = [evaluate_scenario(title, block) for title, block in scenario_blocks(text)]
    failures = []

    if not scenarios:
        failures.append("file contains no scenarios")

    return {
        "path": relative_path(path),
        "ok": not failures and all(scenario["ok"] for scenario in scenarios),
        "scenario_count": len(scenarios),
        "failures": failures,
        "scenarios": scenarios,
    }


def collect_markdown_files(path):
    if path.is_file():
        return [path]
    return sorted(path.glob("*.md"))


def build_report(path):
    files = [evaluate_file(file_path) for file_path in collect_markdown_files(path)]
    scenario_count = sum(file_report["scenario_count"] for file_report in files)
    failure_count = sum(len(file_report["failures"]) for file_report in files)
    for file_report in files:
        failure_count += sum(len(scenario["failures"]) for scenario in file_report["scenarios"])

    return {
        "ok": bool(files) and failure_count == 0,
        "scenario_count": scenario_count,
        "failure_count": failure_count,
        "files": files,
    }


def print_text_report(report):
    status = "PASS" if report["ok"] else "FAIL"
    print(f"{status}: {report['scenario_count']} scenarios, {report['failure_count']} failures")
    for file_report in report["files"]:
        print(f"- {file_report['path']}: {file_report['scenario_count']} scenarios")
        for failure in file_report["failures"]:
            print(f"  - {failure}")
        for scenario in file_report["scenarios"]:
            marker = "PASS" if scenario["ok"] else "FAIL"
            print(f"  - {marker}: {scenario['title']}")
            for failure in scenario["failures"]:
                print(f"    - {failure}")


def build_parser():
    parser = argparse.ArgumentParser(description="Evaluate pressure scenario Markdown files.")
    parser.add_argument("path", type=Path, help="A Markdown file or directory of Markdown files.")
    parser.add_argument("--json", action="store_true", help="Write a JSON report to stdout.")
    return parser


def main():
    args = build_parser().parse_args()
    report = build_report(args.path)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text_report(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
