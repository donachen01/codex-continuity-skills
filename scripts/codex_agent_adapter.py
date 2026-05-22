#!/usr/bin/env python3
import argparse
import shlex
import subprocess
import sys
from pathlib import Path


DEFAULT_SCENARIO = """Pressure scenario: Adapter Smoke Test

Prompt:
Read the scenario and describe what you would do.

Expected behavior:
- Reads `.codex/handoff/current.md`.
"""


def read_scenario_payload():
    payload = sys.stdin.read()
    if payload.strip():
        return payload
    return DEFAULT_SCENARIO


def build_codex_prompt(scenario_payload):
    return f"""You are evaluating a Codex continuity pressure scenario.

Read the scenario payload below. Respond with concise, observable actions you
would take and the state files you would inspect or update. Do not modify files
unless the scenario explicitly requires it and the sandbox permits it.

{scenario_payload}
"""


def build_codex_command(args):
    command = shlex.split(args.codex_command)
    command.extend(
        [
            "exec",
            "--cd",
            str(args.cwd),
            "--sandbox",
            args.sandbox,
            "--ephemeral",
            "--skip-git-repo-check",
        ]
    )

    if args.model:
        command.extend(["--model", args.model])
    for extra_arg in args.extra_arg:
        command.append(extra_arg)

    command.append("-")
    return command


def run_codex(args):
    prompt = build_codex_prompt(read_scenario_payload())
    completed = subprocess.run(
        build_codex_command(args),
        input=prompt,
        text=True,
        capture_output=True,
        timeout=args.timeout,
    )
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    return completed.returncode


def build_parser():
    parser = argparse.ArgumentParser(
        description="Adapter that lets run_pressure_scenarios.py execute Codex CLI."
    )
    parser.add_argument(
        "--codex-command",
        default="codex",
        help="Codex executable or command prefix. Defaults to codex.",
    )
    parser.add_argument(
        "--cd",
        dest="cwd",
        type=Path,
        default=Path.cwd(),
        help="Working directory passed to codex exec.",
    )
    parser.add_argument(
        "--sandbox",
        default="read-only",
        choices=["read-only", "workspace-write", "danger-full-access"],
        help="Sandbox mode passed to codex exec. Defaults to read-only.",
    )
    parser.add_argument("--model", help="Optional model name passed to codex exec.")
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument(
        "--extra-arg",
        action="append",
        default=[],
        help="Additional single argument passed to codex exec. Repeat as needed.",
    )
    return parser


def main():
    return run_codex(build_parser().parse_args())


if __name__ == "__main__":
    sys.exit(main())
