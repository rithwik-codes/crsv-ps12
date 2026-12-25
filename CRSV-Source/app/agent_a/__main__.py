"""Run from the team repository root with python -m app.agent_a."""

import argparse
import sys
from pathlib import Path

from . import Abstention, GeminiProvider, ProviderError, PublishError, learn, publish
from .models import read_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract a distribution lesson. Default is dry-run."
    )
    parser.add_argument("feedback", help="JSON file, or - for stdin")
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--dry-run", action="store_true", help="print candidate without POST (default)"
    )
    action.add_argument(
        "--publish", metavar="ORIGIN", help="POST once, e.g. to http://127.0.0.1:8000"
    )
    route = parser.add_mutually_exclusive_group()
    route.add_argument("--model", help="override AGENT_A_MODEL for Gemini")
    route.add_argument(
        "--replay", type=Path, metavar="FILE", help="offline mock proposal, dry-run only"
    )
    args = parser.parse_args(argv)
    if args.replay and args.publish is not None:
        parser.error("offline replay cannot publish")

    try:
        if args.feedback == "-":
            raw = sys.stdin.buffer.read(8193)
        else:
            with Path(args.feedback).open("rb") as fp:
                raw = fp.read(8193)
        feedback = read_json(raw)
    except OSError:
        print("Cannot read feedback file.", file=sys.stderr)
        return 1
    except ValueError:
        print(Abstention(reason="invalid_feedback").model_dump_json())
        return 2

    if args.replay:
        print("Offline fixture replay. No model or API call.", file=sys.stderr)
        try:
            with args.replay.open(encoding="utf-8") as fp:
                proposal = fp.read(8193)
        except (ValueError, OSError):
            print("Could not read proposal fixture.", file=sys.stderr)
            return 1

        def provider(_example):
            return proposal
    else:
        provider = GeminiProvider(args.model)

    try:
        result = learn(feedback, provider=provider)
        if isinstance(result, Abstention):
            print(result.model_dump_json())
            return 2
        if args.publish is not None:
            result = publish(result, base_url=args.publish)
        print(result.model_dump_json(indent=2))
        return 0
    except (ProviderError, PublishError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
