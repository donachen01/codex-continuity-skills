#!/usr/bin/env python3
import argparse
import shutil
from pathlib import Path


SKILL_NAMES = ("handoff", "backlog")


def project_root():
    return Path(__file__).resolve().parents[1]


def default_target():
    return Path.home() / ".codex" / "skills"


def install_skill(source_dir, target_dir, dry_run):
    destination = target_dir / source_dir.name
    action = "Would install" if dry_run else "Installed"
    print(f"{action} {source_dir.name} -> {destination}")

    if dry_run:
        return

    if destination.exists():
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_dir, destination)


def install_skills(args):
    root = project_root()
    target_dir = args.target.expanduser().resolve()

    for skill_name in SKILL_NAMES:
        source_dir = root / "skills" / skill_name
        if not source_dir.is_dir():
            raise SystemExit(f"missing skill directory: {source_dir}")
        install_skill(source_dir, target_dir, args.dry_run)


def build_parser():
    parser = argparse.ArgumentParser(description="Install Codex continuity skills.")
    parser.add_argument(
        "--target",
        type=Path,
        default=default_target(),
        help="Directory where skill folders should be installed. Defaults to ~/.codex/skills.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the install plan without writing files.",
    )
    return parser


def main():
    install_skills(build_parser().parse_args())


if __name__ == "__main__":
    main()
