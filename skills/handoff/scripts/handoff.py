#!/usr/bin/env python3
import argparse
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path


def parse_timestamp(value):
    if value:
        return datetime.fromisoformat(value)
    return datetime.now(timezone.utc).astimezone()


def slugify(value):
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "handoff"


def normalize_changed_file(value):
    if ":" not in value:
        return f"- `{value}`"
    path, detail = value.split(":", 1)
    return f"- `{path.strip()}`:{detail.rstrip()}"


def bullet_list(values, default=None, formatter=None):
    if not values:
        return default or "- None currently."
    format_value = formatter or (lambda value: f"- {value}")
    return "\n".join(format_value(value) for value in values)


def numbered_list(values):
    if not values:
        return "1. Review the current project state."
    return "\n".join(f"{index}. {value}" for index, value in enumerate(values, start=1))


def render_snapshot(args):
    current_line = args.current_line or "Not recorded."
    origin_lines = []
    if args.origin_type:
        origin_lines.append(f"Source type: {args.origin_type}")
    if args.origin_ref:
        origin_lines.append(f"Source ref: {args.origin_ref}")

    return f"""# Handoff: {args.title}

## Goal

{args.goal}

## Current Line

{current_line}

## Current State

{args.current_state}

## Source Of Truth

{args.source_of_truth or "Not recorded."}

## Ownership Boundary

{args.ownership_boundary or "Not recorded."}

## Canonical Docs

{bullet_list(args.canonical_doc)}

## Deprecated Context

{args.deprecated_context or "None recorded."}

## Completed

{bullet_list(args.completed)}

## Changed Files

{bullet_list(args.changed_file, formatter=normalize_changed_file)}

## Decisions

{bullet_list(args.decision)}

## Wake Cues

{bullet_list(args.cue)}

## Origin

{bullet_list(origin_lines)}

## Validation

{bullet_list(args.validation, default="- Not run: no validation recorded.")}

## Boundary Check

{args.boundary_check or "No boundary check recorded."}

## Evidence Pack

{bullet_list(args.evidence)}

## Verification Tier

{args.verification_tier or "Not recorded."}

## Conclusion Boundary

{args.conclusion_boundary or "Not recorded."}

## Blockers

{bullet_list(args.blocker)}

## Next One Thing

{args.next_one_thing or numbered_list(args.next_step).splitlines()[0].removeprefix("1. ")}

## Next Steps

{numbered_list(args.next_step)}

## Risks

{bullet_list(args.risk)}

## Resume Prompt

{args.resume_prompt}
"""


def save_handoff(args):
    timestamp = parse_timestamp(args.timestamp)
    handoff_dir = Path.cwd() / ".codex" / "handoff"
    archive_dir = handoff_dir / "archive"
    handoff_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)

    current_path = handoff_dir / "current.md"
    archive_name = f"{timestamp.strftime('%Y-%m-%d-%H%M')}-{slugify(args.title)}.md"
    archive_path = archive_dir / archive_name

    current_path.write_text(render_snapshot(args), encoding="utf-8")
    shutil.copyfile(current_path, archive_path)
    print(current_path)


def build_parser():
    parser = argparse.ArgumentParser(description="Create Codex handoff snapshots.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    save = subparsers.add_parser("save", help="Write current.md and an archived snapshot.")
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
