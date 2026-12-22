import argparse
import subprocess
from pathlib import Path

from .fixture import make_fixture
from .render import render


def main():
    parser = argparse.ArgumentParser(description="Build local review cuts")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fixture").add_argument("folder", type=Path)
    run = commands.add_parser("render")
    run.add_argument("job", type=Path)
    run.add_argument("--runs", type=Path, default=Path("runs"))
    args = parser.parse_args()
    try:
        if args.action == "fixture":
            print(make_fixture(args.folder))
        else:
            print(render(args.job, args.runs))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
