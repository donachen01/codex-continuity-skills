#!/usr/bin/env python3
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path


QUEUE_PATH = Path(".codex") / "backlog" / "queue.json"
STATUSES = {"pending", "active", "blocked", "deferred", "done"}
PRIORITIES = {"high", "normal", "low"}


def now_iso(value=None):
    if value:
        return datetime.fromisoformat(value).isoformat()
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_queue(timestamp=None):
    path = Path.cwd() / QUEUE_PATH
    if not path.exists():
        return {"version": 1, "updated_at": now_iso(timestamp), "items": []}
    return json.loads(path.read_text(encoding="utf-8"))


def write_queue(queue):
    path = Path.cwd() / QUEUE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(queue, indent=2) + "\n", encoding="utf-8")
    json.loads(path.read_text(encoding="utf-8"))
    print(path)


def next_id(items):
    highest = 0
    for item in items:
        match = re.fullmatch(r"BL-(\d{4,})", item.get("id", ""))
        if match:
            highest = max(highest, int(match.group(1)))
    return f"BL-{highest + 1:04d}"


def init_queue(args):
    queue = load_queue(args.timestamp)
    queue.setdefault("version", 1)
    queue.setdefault("items", [])
    queue["updated_at"] = now_iso(args.timestamp)
    write_queue(queue)


def add_item(args):
    if args.status not in STATUSES:
        raise SystemExit(f"invalid status: {args.status}")
    if args.priority not in PRIORITIES:
        raise SystemExit(f"invalid priority: {args.priority}")

    timestamp = now_iso(args.timestamp)
    queue = load_queue(args.timestamp)
    queue["updated_at"] = timestamp
    item = {
        "id": next_id(queue["items"]),
        "title": args.title,
        "status": args.status,
        "priority": args.priority,
        "source": args.source,
        "context": args.context,
        "acceptance": args.acceptance,
        "owner": args.owner,
        "created_at": timestamp,
        "updated_at": timestamp,
        "notes": [],
    }
    if args.lane:
        item["lane"] = args.lane
    if args.decision_family:
        item["decision_family"] = args.decision_family
    if args.cue:
        item["cues"] = args.cue
    if args.origin_type or args.origin_ref:
        item["origin"] = {
            "source_type": args.origin_type,
            "source_ref": args.origin_ref,
        }
    if args.boundary:
        item["boundary"] = args.boundary
    if args.decision_status:
        item["decision_status"] = args.decision_status
    if args.authority:
        item["authority"] = args.authority
    if args.evidence_required:
        item["evidence_required"] = args.evidence_required
    if args.test_tier:
        item["test_tier"] = args.test_tier
    if args.docs_to_update:
        item["docs_to_update"] = args.docs_to_update
    if args.real_case_required:
        item["real_case_required"] = True
    if args.extension_case_required:
        item["extension_case_required"] = True

    queue.setdefault("items", []).append(item)
    write_queue(queue)


def mark_done(args):
    timestamp = now_iso(args.timestamp)
    queue = load_queue(args.timestamp)
    for item in queue.get("items", []):
        if item.get("id") == args.item_id:
            item["status"] = "done"
            item["updated_at"] = timestamp
            if args.note:
                item.setdefault("notes", []).append(args.note)
            queue["updated_at"] = timestamp
            write_queue(queue)
            return
    raise SystemExit(f"item not found: {args.item_id}")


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
