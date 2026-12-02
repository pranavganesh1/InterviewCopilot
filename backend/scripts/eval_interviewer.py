"""Write interviewer eval reports. Real providers only when you pass a live alias."""

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.analytics import rows_from_eval_reports  # noqa: E402
from app.evals import load_candidates, run_eval


def _parse(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score the explorative interviewer.")
    parser.add_argument("--aliases", default="interview-chat")
    parser.add_argument("--profiles", default="default")
    parser.add_argument("--candidates", default="all")
    parser.add_argument("--turns", type=int, default=6)
    parser.add_argument("--out", default="")
    return parser.parse_args(argv)


async def _run(args: argparse.Namespace) -> list[dict]:
    aliases = [part.strip() for part in args.aliases.split(",") if part.strip()]
    profiles = [part.strip() for part in args.profiles.split(",") if part.strip()]
    candidates = load_candidates(args.candidates)
    reports = []
    for alias in aliases:
        for profile in profiles:
            for candidate in candidates:
                report = await run_eval(alias, profile, candidate, turns=args.turns)
                reports.append(report.model_dump())
    return reports


def main(argv: list[str] | None = None) -> None:
    args = _parse(argv)
    reports = asyncio.run(_run(args))
    out = (
        Path(args.out) if args.out else Path("docs") / "evals" / f"{date.today().isoformat()}.json"
    )
    if not out.is_absolute():
        out = Path(__file__).resolve().parents[2] / out
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"reports": reports, "metrics": rows_from_eval_reports(reports)}
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
