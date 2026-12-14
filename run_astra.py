#!/usr/bin/env python3
"""Launch gpt-6.3-astra in persistent mode for up to 24 hours.

The request is the overnight setup: a background run, deadline "24h",
the hosted clock tool, and reasoning effort left unset. AGENTS.md is the
stable prefix (instructions) so repeated runs can hit the cache.

OPENAI_API_KEY is read from the environment only. This file has no key in it,
and the CLI has no flag for one.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import cost_calc  # noqa: E402

MODEL = "gpt-6.3-astra"
POLL_SECONDS = 60
TERMINAL_STATUSES = {"completed", "failed", "cancelled", "incomplete", "expired"}


def build_request(instructions: str, task: str) -> dict:
    """Return the JSON body for responses.create.

    Effort is omitted on purpose. Persistent mode leaves it unset.
    """
    return {
        "model": MODEL,
        "background": True,  # required for long runs
        "reasoning": {
            "experimental": {
                "persistent": {"deadline": "24h"}  # "24h" is the only supported value
            }
            # no "effort" here: leave it unset in persistent mode
        },
        "tools": [{"type": "clock"}],  # lets the model pace itself against the deadline
        "instructions": instructions,  # AGENTS.md, identical bytes every run -> cache hits
        "input": task,
    }


def read_required(path: Path) -> str:
    if not path.is_file():
        print(f"Missing file: {path}", file=sys.stderr)
        raise SystemExit(1)
    return path.read_text(encoding="utf-8")


def positive_usd(value: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("must be a number of USD") from exc
    if amount <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return amount


def summarize_response(response) -> tuple[Decimal, str]:
    """Estimate USD from response.usage. Missing usage estimates as $0."""
    usage = getattr(response, "usage", None)
    if usage is None and isinstance(response, dict):
        usage = response.get("usage")
    if usage is None:
        return Decimal("0"), "input=0 cached=0 output=0"
    cost, parts = cost_calc.estimate_usage_usd(usage)
    summary = (
        f"input={parts['prompt_input']} cached={parts['cached']} "
        f"output={parts['output']}"
    )
    writes = parts["cache_write_30m"] + parts["cache_write_12h"]
    if writes:
        summary += f" cache_write={writes}"
    if cost_calc.over_cliff(parts["prompt_input"]):
        summary += " cliff=yes"
    return cost, summary


def status_line(response, cost: Decimal, summary: str) -> str:
    response_id = getattr(response, "id", None)
    status = getattr(response, "status", None)
    if isinstance(response, dict):
        response_id = response.get("id", response_id)
        status = response.get("status", status)
    return f"{response_id} {status} {summary} est={cost_calc.format_usd(cost)}"


def poll_run(client, run, max_usd: Decimal | None, sleep, interval: int = POLL_SECONDS) -> int:
    """Print status every ``interval`` seconds. Cancel when the estimate exceeds max_usd."""
    while True:
        cost, summary = summarize_response(run)
        print(status_line(run, cost, summary), flush=True)
        if max_usd is not None and cost > max_usd:
            response_id = getattr(run, "id", None) or (run.get("id") if isinstance(run, dict) else None)
            print(
                f"Spend cap hit: estimated {cost_calc.format_usd(cost)} exceeds "
                f"--max-usd {max_usd}. Cancelling {response_id}.",
                flush=True,
            )
            cancelled = client.responses.cancel(response_id)
            cost, summary = summarize_response(cancelled)
            print(status_line(cancelled, cost, summary), flush=True)
            return 2
        status = getattr(run, "status", None)
        if isinstance(run, dict):
            status = run.get("status", status)
        if (status or "").lower() in TERMINAL_STATUSES:
            return 0 if (status or "").lower() == "completed" else 1
        sleep(interval)
        response_id = getattr(run, "id", None) or run["id"]
        run = client.responses.retrieve(response_id)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run gpt-6.3-astra in persistent mode (deadline 24h, clock tool, effort unset)."
    )
    parser.add_argument(
        "--task",
        default="TASK.md",
        help="path to the task file (default: TASK.md)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the request JSON and do not call the API",
    )
    parser.add_argument(
        "--max-usd",
        type=positive_usd,
        default=None,
        help="cancel the run when the estimated cost exceeds this many USD",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    instructions = read_required(Path("AGENTS.md"))
    task = read_required(Path(args.task))
    request = build_request(instructions, task)
    if "effort" in request["reasoning"]:
        print("Refusing to send reasoning effort in persistent mode.", file=sys.stderr)
        return 1

    if args.dry_run:
        json.dump(request, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0

    if not os.environ.get("OPENAI_API_KEY"):
        print(
            "OPENAI_API_KEY is not set. Export it in the environment. "
            "This script does not read a key from a flag or a file.",
            file=sys.stderr,
        )
        return 1

    try:
        from openai import OpenAI
    except ImportError:
        print(
            "The openai package is not installed. Run: pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    client = OpenAI()
    run = client.responses.create(**request)
    try:
        return poll_run(client, run, args.max_usd, time.sleep, POLL_SECONDS)
    except KeyboardInterrupt:
        print(
            f"\nStopped polling. The background run is still active: {run.id}",
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
