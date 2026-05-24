#!/usr/bin/env python3
import argparse
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


def has_chinese(value):
    return bool(value and re.search(r"[\u4e00-\u9fff]", value))


def require_chinese(label, value):
    if value and not has_chinese(value):
        raise SystemExit(f"{label} 必须使用中文。技术路径、命令和标识符请放在专用字段或说明中。")


def require_chinese_list(label, values):
    for value in values:
        require_chinese(label, value)


def parse_timestamp(value):
    if value:
        return datetime.fromisoformat(value)
    return datetime.now(timezone.utc).astimezone()


def slugify(value):
    chinese_text = "".join(re.findall(r"[\u4e00-\u9fff]+", value))
    if chinese_text:
        value = chinese_text
    else:
        value = "交接快照"
    slug = re.sub(r"[^\w\u4e00-\u9fff]+", "-", value.strip().lower(), flags=re.UNICODE)
    slug = slug.strip("-_")
    return slug or "交接"


def normalize_changed_file(value):
    if ":" not in value:
        return f"- `{value}`"
    path, detail = value.split(":", 1)
    return f"- `{path.strip()}`：{detail.strip()}"


def bullet_list(values, default=None, formatter=None):
    if not values:
        return default or "- 暂无。"
    format_value = formatter or (lambda value: f"- {value}")
    return "\n".join(format_value(value) for value in values)


def numbered_list(values):
    if not values:
        return "1. 检查当前项目状态。"
    return "\n".join(f"{index}. {value}" for index, value in enumerate(values, start=1))


def render_snapshot(args):
    current_line = args.current_line or "未记录。"
    verification_tier = {
        "not_run": "未运行",
        "static_check": "静态检查",
        "smoke": "冒烟",
        "regression": "回归",
        "pressure": "压力",
        "real_replay": "真实回放",
        "real_run": "真实运行",
    }.get(args.verification_tier, args.verification_tier)
    origin_lines = []
    if args.origin_type:
        origin_lines.append(f"来源类型：{args.origin_type}")
    if args.origin_ref:
        origin_lines.append(f"来源引用：{args.origin_ref}")

    return f"""# 交接：{args.title}

## 目标

{args.goal}

## 当前主线

{current_line}

## 当前状态

{args.current_state}

## 事实来源

{args.source_of_truth or "未记录。"}

## 责任边界

{args.ownership_boundary or "未记录。"}

## 权威文档

{bullet_list(args.canonical_doc)}

## 过期上下文

{args.deprecated_context or "未记录。"}

## 已完成

{bullet_list(args.completed)}

## 变更文件

{bullet_list(args.changed_file, formatter=normalize_changed_file)}

## 决策

{bullet_list(args.decision)}

## 唤醒线索

{bullet_list(args.cue)}

## 来源

{bullet_list(origin_lines)}

## 验证

{bullet_list(args.validation, default="- 未运行：没有记录验证。")}

## 边界检查

{args.boundary_check or "未记录边界检查。"}

## 证据包

{bullet_list(args.evidence)}

## 验证层级

{verification_tier or "未记录。"}

## 结论边界

{args.conclusion_boundary or "未记录。"}

## 阻塞项

{bullet_list(args.blocker)}

## 下一件事

{args.next_one_thing or numbered_list(args.next_step).splitlines()[0].removeprefix("1. ")}

## 下一步

{numbered_list(args.next_step)}

## 风险

{bullet_list(args.risk)}

## 恢复提示

{args.resume_prompt}
"""


def save_handoff(args):
    validate_chinese_content(args)
    timestamp = parse_timestamp(args.timestamp)
    handoff_dir = Path.cwd() / ".codex" / "交接"
    archive_dir = handoff_dir / "归档"
    handoff_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)

    current_path = handoff_dir / "当前.md"
    archive_name = f"{timestamp.strftime('%Y-%m-%d-%H%M')}-{slugify(args.title)}.md"
    archive_path = archive_dir / archive_name

    current_path.write_text(render_snapshot(args), encoding="utf-8")
    shutil.copyfile(current_path, archive_path)
    print(current_path)


def validate_chinese_content(args):
    require_chinese("--title", args.title)
    require_chinese("--goal", args.goal)
    require_chinese("--current-state", args.current_state)
    require_chinese("--resume-prompt", args.resume_prompt)

    for label in (
        "current_line",
        "source_of_truth",
        "ownership_boundary",
        "deprecated_context",
        "conclusion_boundary",
        "boundary_check",
        "next_one_thing",
    ):
        require_chinese(f"--{label.replace('_', '-')}", getattr(args, label))

    for label in ("completed", "decision", "blocker", "next_step", "risk", "cue", "validation"):
        require_chinese_list(f"--{label.replace('_', '-')}", getattr(args, label))

    for changed_file in args.changed_file:
        if ":" in changed_file:
            _, detail = changed_file.split(":", 1)
            require_chinese("--changed-file 说明", detail)


def build_parser():
    parser = argparse.ArgumentParser(description="Create Codex handoff snapshots.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    save = subparsers.add_parser("save", help="写入 当前.md 并归档一份快照。")
    save.add_argument("--title", required=True)
    save.add_argument("--goal", required=True)
    save.add_argument("--current-state", required=True)
    save.add_argument("--completed", action="append", default=[])
    save.add_argument("--changed-file", action="append", default=[])
    save.add_argument("--decision", action="append", default=[])
    save.add_argument("--current-line")
    save.add_argument("--cue", action="append", default=[])
    save.add_argument("--origin-type")
    save.add_argument("--origin-ref")
    save.add_argument("--source-of-truth")
    save.add_argument("--ownership-boundary")
    save.add_argument("--canonical-doc", action="append", default=[])
    save.add_argument("--deprecated-context")
    save.add_argument("--evidence", action="append", default=[])
    save.add_argument("--verification-tier")
    save.add_argument("--conclusion-boundary")
    save.add_argument("--validation", action="append", default=[])
    save.add_argument("--boundary-check")
    save.add_argument("--blocker", action="append", default=[])
    save.add_argument("--next-one-thing")
    save.add_argument("--next-step", action="append", default=[])
    save.add_argument("--risk", action="append", default=[])
    save.add_argument("--resume-prompt", required=True)
    save.add_argument("--timestamp")
    save.set_defaults(func=save_handoff)
    return parser


def main():
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
