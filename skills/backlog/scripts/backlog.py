#!/usr/bin/env python3
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


QUEUE_PATH = Path(".codex") / "待办" / "队列.json"
LEGACY_QUEUE_PATH = Path(".codex") / "backlog" / "queue.json"
STATUSES = {"pending", "active", "blocked", "deferred", "done"}
PRIORITIES = {"high", "normal", "low"}
STATUS_TO_CHINESE = {
    "pending": "待处理",
    "active": "进行中",
    "blocked": "阻塞",
    "deferred": "已暂缓",
    "done": "已完成",
}
CHINESE_TO_STATUS = {value: key for key, value in STATUS_TO_CHINESE.items()}
PRIORITY_TO_CHINESE = {
    "high": "高",
    "normal": "普通",
    "low": "低",
}
CHINESE_TO_PRIORITY = {value: key for key, value in PRIORITY_TO_CHINESE.items()}


def has_chinese(value):
    return bool(value and re.search(r"[\u4e00-\u9fff]", value))


def require_chinese(label, value):
    if value and not has_chinese(value):
        raise SystemExit(f"{label} 必须使用中文。技术路径、命令和标识符请放在专用字段或说明中。")


def require_chinese_list(label, values):
    for value in values:
        require_chinese(label, value)


def now_iso(value=None):
    if value:
        return datetime.fromisoformat(value).isoformat()
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_queue(timestamp=None):
    path = Path.cwd() / QUEUE_PATH
    if not path.exists():
        legacy_path = Path.cwd() / LEGACY_QUEUE_PATH
        if legacy_path.exists():
            return to_chinese_queue(json.loads(legacy_path.read_text(encoding="utf-8")))
        return {"版本": 1, "更新时间": now_iso(timestamp), "事项": []}
    return to_chinese_queue(json.loads(path.read_text(encoding="utf-8")))


def write_queue(queue):
    path = Path.cwd() / QUEUE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.loads(path.read_text(encoding="utf-8"))
    print(path)


def next_id(items):
    highest = 0
    for item in items:
        match = re.fullmatch(r"BL-(\d{4,})", item.get("编号", item.get("id", "")))
        if match:
            highest = max(highest, int(match.group(1)))
    return f"BL-{highest + 1:04d}"


def to_chinese_queue(queue):
    if "事项" in queue:
        queue.setdefault("版本", queue.pop("version", 1))
        queue.setdefault("更新时间", queue.pop("updated_at", now_iso()))
        queue["事项"] = [to_chinese_item(item) for item in queue.get("事项", [])]
        return queue

    return {
        "版本": queue.get("version", 1),
        "更新时间": queue.get("updated_at", now_iso()),
        "事项": [to_chinese_item(item) for item in queue.get("items", [])],
    }


def to_chinese_item(item):
    if "编号" in item:
        normalized = dict(item)
        if normalized.get("状态") in STATUSES:
            normalized["状态"] = STATUS_TO_CHINESE[normalized["状态"]]
        if normalized.get("优先级") in PRIORITIES:
            normalized["优先级"] = PRIORITY_TO_CHINESE[normalized["优先级"]]
        return normalized

    converted = {
        "编号": item.get("id"),
        "标题": item.get("title"),
        "状态": STATUS_TO_CHINESE.get(item.get("status"), item.get("status")),
        "优先级": PRIORITY_TO_CHINESE.get(item.get("priority"), item.get("priority")),
        "来源": item.get("source"),
        "上下文": item.get("context"),
        "验收标准": item.get("acceptance"),
        "负责人": item.get("owner"),
        "创建时间": item.get("created_at"),
        "更新时间": item.get("updated_at"),
        "备注": item.get("notes", []),
    }

    optional_keys = {
        "lane": "线路",
        "decision_family": "决策族",
        "cues": "唤醒线索",
        "boundary": "边界说明",
        "decision_status": "决策状态",
        "authority": "权威依据",
        "evidence_required": "所需证据",
        "test_tier": "验证层级",
        "docs_to_update": "需更新文档",
        "real_case_required": "需要真实案例",
        "extension_case_required": "需要扩展案例",
    }
    for english_key, chinese_key in optional_keys.items():
        if english_key in item:
            converted[chinese_key] = item[english_key]

    if "origin" in item:
        converted["来源信息"] = {
            "来源类型": item["origin"].get("source_type"),
            "来源引用": item["origin"].get("source_ref"),
        }
    return converted


def init_queue(args):
    queue = load_queue(args.timestamp)
    queue.setdefault("版本", 1)
    queue.setdefault("事项", [])
    queue["更新时间"] = now_iso(args.timestamp)
    write_queue(queue)


def add_item(args):
    if args.status not in STATUSES:
        raise SystemExit(f"invalid status: {args.status}")
    if args.priority not in PRIORITIES:
        raise SystemExit(f"invalid priority: {args.priority}")
    validate_chinese_item_args(args)

    timestamp = now_iso(args.timestamp)
    queue = load_queue(args.timestamp)
    queue["更新时间"] = timestamp
    item = {
        "编号": next_id(queue["事项"]),
        "标题": args.title,
        "状态": STATUS_TO_CHINESE[args.status],
        "优先级": PRIORITY_TO_CHINESE[args.priority],
        "来源": args.source,
        "上下文": args.context,
        "验收标准": args.acceptance,
        "负责人": args.owner,
        "创建时间": timestamp,
        "更新时间": timestamp,
        "备注": [],
    }
    if args.lane:
        item["线路"] = args.lane
    if args.decision_family:
        item["决策族"] = args.decision_family
    if args.cue:
        item["唤醒线索"] = args.cue
    if args.origin_type or args.origin_ref:
        item["来源信息"] = {
            "来源类型": args.origin_type,
            "来源引用": args.origin_ref,
        }
    if args.boundary:
        item["边界说明"] = args.boundary
    if args.decision_status:
        item["决策状态"] = args.decision_status
    if args.authority:
        item["权威依据"] = args.authority
    if args.evidence_required:
        item["所需证据"] = args.evidence_required
    if args.test_tier:
        item["验证层级"] = args.test_tier
    if args.docs_to_update:
        item["需更新文档"] = args.docs_to_update
    if args.real_case_required:
        item["需要真实案例"] = True
    if args.extension_case_required:
        item["需要扩展案例"] = True

    queue.setdefault("事项", []).append(item)
    write_queue(queue)


def mark_done(args):
    require_chinese("--note", args.note)
    timestamp = now_iso(args.timestamp)
    queue = load_queue(args.timestamp)
    for item in queue.get("事项", []):
        if item.get("编号") == args.item_id:
            item["状态"] = STATUS_TO_CHINESE["done"]
            item["更新时间"] = timestamp
            if args.note:
                item.setdefault("备注", []).append(args.note)
            queue["更新时间"] = timestamp
            write_queue(queue)
            return
    raise SystemExit(f"item not found: {args.item_id}")


def validate_chinese_item_args(args):
    require_chinese("--title", args.title)
    require_chinese("--context", args.context)
    require_chinese("--acceptance", args.acceptance)
    require_chinese("--source", args.source)
    require_chinese("--owner", args.owner)
    require_chinese("--boundary", args.boundary)
    require_chinese("--authority", args.authority)
    require_chinese_list("--cue", args.cue)
    require_chinese_list("--evidence-required", args.evidence_required)


def build_parser():
    parser = argparse.ArgumentParser(description="Manage Codex backlog queue state.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="Create or normalize the backlog queue.")
    init.add_argument("--timestamp")
    init.set_defaults(func=init_queue)

    add = subparsers.add_parser("add", help="Add a backlog item.")
    add.add_argument("--title", required=True)
    add.add_argument("--context", required=True)
    add.add_argument("--acceptance", required=True)
    add.add_argument("--priority", default="normal")
    add.add_argument("--status", default="pending")
    add.add_argument("--source", default="user request")
    add.add_argument("--owner")
    add.add_argument("--lane")
    add.add_argument("--decision-family")
    add.add_argument("--cue", action="append", default=[])
    add.add_argument("--origin-type")
    add.add_argument("--origin-ref")
    add.add_argument("--boundary")
    add.add_argument("--decision-status")
    add.add_argument("--authority")
    add.add_argument("--evidence-required", action="append", default=[])
    add.add_argument("--test-tier")
    add.add_argument("--docs-to-update", action="append", default=[])
    add.add_argument("--real-case-required", action="store_true")
    add.add_argument("--extension-case-required", action="store_true")
    add.add_argument("--timestamp")
    add.set_defaults(func=add_item)

    done = subparsers.add_parser("done", help="Mark a backlog item done.")
    done.add_argument("item_id")
    done.add_argument("--note")
    done.add_argument("--timestamp")
    done.set_defaults(func=mark_done)
    return parser


def main():
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
