#!/usr/bin/env python3
"""Estimate GPT-6.3 Astra token cost, including the 272K input cliff.

Prices are USD per 1M tokens, from OpenAI's launch materials (Dec 11, 2026):

  at or under 272K input:  $8 input / $0.40 cached / $40 output
  above 272K input:        $16 / $0.80 / $60 on the WHOLE request
  cache writes:            $20 (30 min) or $40 (12h) per 1M
  Batch is 0.5x. Fast is 2x.

"Above 272K" means more than 272,000 input tokens. Exactly 272,000 stays
on the standard rates. Input tokens for the cliff are the prompt total:
uncached input + cached input + cache-write tokens.

Cached input at $0.40 is 20x cheaper than uncached input at $8.
"""

from __future__ import annotations

import argparse
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CLIFF_INPUT_TOKENS = 272_000
MILLION = Decimal(1_000_000)
CENTI_MICRO = Decimal("0.000001")

# USD per 1M tokens.
STANDARD = {
    "input": Decimal("8"),
    "cached": Decimal("0.40"),
    "output": Decimal("40"),
}
CLIFF = {
    "input": Decimal("16"),
    "cached": Decimal("0.80"),
    "output": Decimal("60"),
}
CACHE_WRITE_30M = Decimal("20")
CACHE_WRITE_12H = Decimal("40")


def over_cliff(prompt_input_tokens: int) -> bool:
    """True when the whole request is billed at the higher rates."""
    return prompt_input_tokens > CLIFF_INPUT_TOKENS


def money(amount: Decimal) -> Decimal:
    return amount.quantize(CENTI_MICRO, rounding=ROUND_HALF_UP)


def format_usd(amount: Decimal) -> str:
    return f"${money(amount):.6f}"


def _nonneg(name: str, value: int) -> int:
    if value < 0:
        raise ValueError(f"{name} must be >= 0")
    return value


def estimate_usd(
    input_tokens: int,
    cached_tokens: int = 0,
    output_tokens: int = 0,
    *,
    cache_write_30m_tokens: int = 0,
    cache_write_12h_tokens: int = 0,
    batch: bool = False,
    fast: bool = False,
) -> Decimal:
    """Return the estimated USD for one request.

    ``input_tokens`` is the uncached input pile (not already counted in
    ``cached_tokens`` or the cache-write piles). The cliff looks at the sum.
    """
    input_tokens = _nonneg("input_tokens", input_tokens)
    cached_tokens = _nonneg("cached_tokens", cached_tokens)
    output_tokens = _nonneg("output_tokens", output_tokens)
    cache_write_30m_tokens = _nonneg("cache_write_30m_tokens", cache_write_30m_tokens)
    cache_write_12h_tokens = _nonneg("cache_write_12h_tokens", cache_write_12h_tokens)
    if batch and fast:
        raise ValueError("batch and fast cannot both be set")

    prompt_input = (
        input_tokens + cached_tokens + cache_write_30m_tokens + cache_write_12h_tokens
    )
    rates = CLIFF if over_cliff(prompt_input) else STANDARD
    total = (
        Decimal(input_tokens) * rates["input"]
        + Decimal(cached_tokens) * rates["cached"]
        + Decimal(output_tokens) * rates["output"]
        + Decimal(cache_write_30m_tokens) * CACHE_WRITE_30M
        + Decimal(cache_write_12h_tokens) * CACHE_WRITE_12H
    ) / MILLION
    if batch:
        total *= Decimal("0.5")
    elif fast:
        total *= Decimal(2)
    return money(total)


def prompt_input_tokens(
    input_tokens: int,
    cached_tokens: int = 0,
    cache_write_30m_tokens: int = 0,
    cache_write_12h_tokens: int = 0,
) -> int:
    return input_tokens + cached_tokens + cache_write_30m_tokens + cache_write_12h_tokens


def _to_plain(value):
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        dumped = value.model_dump()
        if isinstance(dumped, dict):
            return dumped
    if hasattr(value, "__dict__"):
        return {key: item for key, item in vars(value).items() if not key.startswith("_")}
    return None


def tokens_from_usage(usage) -> dict[str, int]:
    """Split a Responses API ``usage`` object into billing piles.

    ``input_tokens`` on the API object is the prompt total. ``cached_tokens``
    and ``cache_write_tokens`` are a breakdown of that total when they fit
    inside it. ``ttl_30m_tokens`` and ``ttl_12h_tokens`` split the writes.
    """
    data = _to_plain(usage) or {}
    total_in = int(data.get("input_tokens") or 0)
    output = int(data.get("output_tokens") or 0)
    details = _to_plain(data.get("input_tokens_details")) or {}
    cached = int(details.get("cached_tokens") or 0)
    cache_write = int(details.get("cache_write_tokens") or 0)
    write_details = _to_plain(details.get("cache_write_tokens_details")) or {}
    write_30m = int(write_details.get("ttl_30m_tokens") or 0)
    write_12h = int(write_details.get("ttl_12h_tokens") or 0)
    if write_30m == 0 and write_12h == 0:
        write_30m = cache_write
    elif cache_write > write_30m + write_12h:
        write_30m += cache_write - (write_30m + write_12h)
    write_total = write_30m + write_12h
    pieces = cached + write_total
    if pieces <= total_in:
        uncached = total_in - pieces
        prompt = total_in
    else:
        uncached = total_in
        prompt = total_in + pieces
    return {
        "input": uncached,
        "cached": cached,
        "output": output,
        "cache_write_30m": write_30m,
        "cache_write_12h": write_12h,
        "prompt_input": prompt,
    }


def estimate_usage_usd(usage) -> tuple[Decimal, dict[str, int]]:
    """Estimate USD from a response usage object or dict. 1x, not Batch or Fast."""
    parts = tokens_from_usage(usage)
    cost = estimate_usd(
        parts["input"],
        parts["cached"],
        parts["output"],
        cache_write_30m_tokens=parts["cache_write_30m"],
        cache_write_12h_tokens=parts["cache_write_12h"],
    )
    return cost, parts


def _comma(value: int) -> str:
    return f"{value:,}"


def cliff_example_lines() -> list[str]:
    under = estimate_usd(271_000, 0, 0)
    over = estimate_usd(273_000, 0, 0)
    marginal = estimate_usd(2_000, 0, 0)
    extra = money(over - under)
    return [
        "272K cliff: 271K vs 273K input (cached 0, output 0)",
        f"  271,000 input tokens: {format_usd(under)}  (standard, $8 / 1M)",
        f"  273,000 input tokens: {format_usd(over)}  (cliff, $16 / 1M on the whole request)",
        f"  2,000 extra tokens add {format_usd(extra)}.",
        f"  At the standard rate those 2,000 tokens cost {format_usd(marginal)}.",
        "  Crossing 272K reprices every input token, not only the overflow.",
    ]


def _line(label: str, tokens: int, per_million: Decimal, cost: Decimal) -> str:
    rate = f"${per_million} / 1M"
    return (
        f"  {label:<22} {_comma(tokens):>14}  x {rate:<12} = {format_usd(cost)}"
    )


def render_report(
    input_tokens: int,
    cached_tokens: int,
    output_tokens: int,
    *,
    cache_write_30m_tokens: int = 0,
    cache_write_12h_tokens: int = 0,
    batch: bool = False,
    fast: bool = False,
) -> tuple[str, bool]:
    prompt = prompt_input_tokens(
        input_tokens, cached_tokens, cache_write_30m_tokens, cache_write_12h_tokens
    )
    cliff = over_cliff(prompt)
    rates = CLIFF if cliff else STANDARD
    multiplier = Decimal("0.5") if batch else Decimal(2) if fast else Decimal(1)
    input_cost = money(Decimal(input_tokens) * rates["input"] / MILLION)
    cached_cost = money(Decimal(cached_tokens) * rates["cached"] / MILLION)
    output_cost = money(Decimal(output_tokens) * rates["output"] / MILLION)
    write_30m_cost = money(Decimal(cache_write_30m_tokens) * CACHE_WRITE_30M / MILLION)
    write_12h_cost = money(Decimal(cache_write_12h_tokens) * CACHE_WRITE_12H / MILLION)
    total = estimate_usd(
        input_tokens,
        cached_tokens,
        output_tokens,
        cache_write_30m_tokens=cache_write_30m_tokens,
        cache_write_12h_tokens=cache_write_12h_tokens,
        batch=batch,
        fast=fast,
    )
    schedule = "above 272K, whole request" if cliff else "at or under 272K"
    lines = [
        "GPT-6.3 Astra cost estimate",
        f"  schedule: {schedule}",
        f"  prompt input tokens: {_comma(prompt)}",
        _line("uncached input", input_tokens, rates["input"], input_cost),
        _line("cached input", cached_tokens, rates["cached"], cached_cost),
        _line("output", output_tokens, rates["output"], output_cost),
        _line("cache write 30 min", cache_write_30m_tokens, CACHE_WRITE_30M, write_30m_cost),
        _line("cache write 12h", cache_write_12h_tokens, CACHE_WRITE_12H, write_12h_cost),
        f"  multiplier: {multiplier}x",
        f"  total: {format_usd(total)}",
        "",
        *cliff_example_lines(),
        "",
        "Rates per 1M tokens. At or under 272K input: $8 input / $0.40 cached / $40 output.",
        "Above 272K input, the whole request: $16 / $0.80 / $60.",
        "Cache writes stay $20 / 1M (30 min) or $40 / 1M (12h).",
        "Batch is 0.5x. Fast is 2x. Cached input is 20x cheaper than uncached input.",
    ]
    return "\n".join(lines) + "\n", cliff


def _parse_int(text: str) -> int:
    try:
        return int(text, 10)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("token counts must be integers") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Print the GPT-6.3 Astra cost for N input / cached / output tokens. "
            "Warns when input exceeds 272K and shows the 271K vs 273K example."
        )
    )
    parser.add_argument(
        "tokens",
        nargs="*",
        type=_parse_int,
        metavar="N",
        help="positional input, cached, output token counts",
    )
    parser.add_argument("--input", type=_parse_int, default=None, help="uncached input tokens")
    parser.add_argument("--cached", type=_parse_int, default=None, help="cached input tokens")
    parser.add_argument("--output", type=_parse_int, default=None, help="output tokens")
    parser.add_argument(
        "--cache-write-30m",
        type=_parse_int,
        default=0,
        help="tokens written to a 30-minute cache ($20 / 1M)",
    )
    parser.add_argument(
        "--cache-write-12h",
        type=_parse_int,
        default=0,
        help="tokens written to a 12-hour cache ($40 / 1M)",
    )
    parser.add_argument("--batch", action="store_true", help="apply the 0.5x Batch multiplier")
    parser.add_argument("--fast", action="store_true", help="apply the 2x Fast multiplier")
    return parser


def _take(flag: int | None, positional: list[int], index: int, default: int = 0) -> int:
    if flag is not None:
        return flag
    if index < len(positional):
        return positional[index]
    return default


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.batch and args.fast:
        print("batch and fast cannot both be set", file=sys.stderr)
        return 2
    has_request = args.input is not None or args.cached is not None or args.output is not None or bool(args.tokens)
    input_tokens = _take(args.input, args.tokens, 0, 0)
    cached_tokens = _take(args.cached, args.tokens, 1, 0)
    output_tokens = _take(args.output, args.tokens, 2, 0)
    if len(args.tokens) > 3:
        print("pass at most three positional counts: input cached output", file=sys.stderr)
        return 2
    try:
        if not has_request and args.cache_write_30m == 0 and args.cache_write_12h == 0 and not args.batch and not args.fast:
            report = "\n".join(cliff_example_lines()) + "\n"
            cliff = False
        else:
            report, cliff = render_report(
                input_tokens,
                cached_tokens,
                output_tokens,
                cache_write_30m_tokens=args.cache_write_30m,
                cache_write_12h_tokens=args.cache_write_12h,
                batch=args.batch,
                fast=args.fast,
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    sys.stdout.write(report)
    if cliff:
        prompt = prompt_input_tokens(
            input_tokens, cached_tokens, args.cache_write_30m, args.cache_write_12h
        )
        print(
            "WARNING: input exceeds 272K "
            f"({_comma(prompt)} = {_comma(input_tokens)} uncached + {_comma(cached_tokens)} cached "
            f"+ {_comma(args.cache_write_30m + args.cache_write_12h)} cache-write). "
            "Uncached input, cached input, and output on the WHOLE request "
            "are billed at $16 / $0.80 / $60 per 1M, not only the tokens above the line. "
            "Cache writes stay $20 / 1M (30 min) or $40 / 1M (12h).",
            file=sys.stderr,
        )
    if args.fast:
        print("WARNING: Fast is 2x. The overnight setup skips Fast.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
