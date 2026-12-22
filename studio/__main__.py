import argparse
import subprocess
from pathlib import Path

from .fixture import make_fixture
from .render import render
from .speech import Flite, SpeechSession, narrate


def main():
    parser = argparse.ArgumentParser(description="Build local review cuts")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fixture").add_argument("folder", type=Path)
    speech = commands.add_parser("narrate")
    speech.add_argument("script", type=Path)
    speech.add_argument("--voice", default="rms", choices=("awb", "kal", "kal16", "rms", "slt"))
    run = commands.add_parser("render")
    run.add_argument("job", type=Path)
    run.add_argument("--runs", type=Path, default=Path("runs"))
    args = parser.parse_args()
    try:
        if args.action == "fixture":
            print(make_fixture(args.folder))
        elif args.action == "narrate":
            session = SpeechSession(Flite(args.voice))
            print(narrate(args.script, session))
            print(f"{session.hits} cached takes reused")
        else:
            print(render(args.job, args.runs))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
