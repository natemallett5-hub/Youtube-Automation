import argparse
import subprocess
from pathlib import Path

from .fixture import make_fixture
from .render import render
from .speech import Flite, Kokoro, SpeechSession, narrate


def main():
    parser = argparse.ArgumentParser(description="Build local review cuts")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("fixture").add_argument("folder", type=Path)
    speech = commands.add_parser("narrate")
    speech.add_argument("script", type=Path)
    speech.add_argument("--engine", default="flite", choices=("flite", "kokoro"))
    speech.add_argument("--voice", help="Flite: rms, slt, awb, kal, kal16. Kokoro: a name or weighted blend")
    speech.add_argument("--models", type=Path, default=Path("assets/kokoro"), help="Kokoro model folder")
    speech.add_argument("--speed", type=float, default=1.0, help="Kokoro only")
    run = commands.add_parser("render")
    run.add_argument("job", type=Path)
    run.add_argument("--runs", type=Path, default=Path("runs"))
    args = parser.parse_args()
    try:
        if args.action == "fixture":
            print(make_fixture(args.folder))
        elif args.action == "narrate":
            if args.engine == "kokoro":
                options = {"voice": args.voice} if args.voice else {}
                provider = Kokoro(args.models, speed=args.speed, **options)
            else:
                provider = Flite(args.voice or "rms")
            session = SpeechSession(provider)
            print(narrate(args.script, session))
            print(f"{session.hits} cached takes reused")
        else:
            print(render(args.job, args.runs))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
