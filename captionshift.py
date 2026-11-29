"""Shift and rescale the timestamps in a SubRip subtitle file."""

import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import re
import sys


TIME = r"[0-9]{2,}:[0-5][0-9]:[0-5][0-9],[0-9]{3}"
TIMING_LINE = re.compile(
    rf"([ \t]*)({TIME})([ \t]+-->[ \t]+)({TIME})((?:[ \t][^\r\n]*)?)"
)
NEWLINE = r"(?:\r\n|\n|\r(?!\n))"
BLOCK_SEPARATOR = re.compile(rf"({NEWLINE}(?:[ \t]*{NEWLINE})+)")


def to_milliseconds(timestamp):
    hours, minutes, seconds, milliseconds = map(int, re.split("[:,]", timestamp))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds


def format_timestamp(milliseconds):
    seconds, milliseconds = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def retime(subtitles, offset, scale=Decimal(1)):
    """Return the rewritten SRT text and counts for kept and dropped cues."""
    blocks = BLOCK_SEPARATOR.split(subtitles)
    output = []
    kept = dropped = 0

    for position in range(0, len(blocks), 2):
        block = blocks[position]
        separator = blocks[position + 1] if position + 1 < len(blocks) else ""
        if not block.strip():
            output.append(block + separator)
            continue

        lines = block.splitlines(keepends=True)
        match = TIMING_LINE.fullmatch(lines[1].rstrip("\r\n")) if len(lines) > 1 else None
        if not lines[0].strip().isascii() or not lines[0].strip().isdigit() or not match:
            raise ValueError(f"Invalid cue number or timing line in block {kept + dropped + 1}")

        if len(lines) < 3 or not "".join(lines[2:]).strip():
            raise ValueError(f"Cue {lines[0].strip()} needs caption text")

        prefix, start, arrow, end, suffix = match.groups()
        start, end = to_milliseconds(start), to_milliseconds(end)
        if end <= start:
            raise ValueError(f"Cue {lines[0].strip()} must end after it starts")

        start, end = (
            int((value * scale + offset).to_integral_value(rounding=ROUND_HALF_UP))
            for value in (start, end)
        )
        if end <= 0:
            dropped += 1
            continue

        start = max(0, start)
        end = max(start + 1, end)
        lines[0] = str(kept + 1) + lines[0][len(lines[0].rstrip("\r\n")):]
        line_ending = lines[1][match.end():]
        lines[1] = (
            f"{prefix}{format_timestamp(start)}{arrow}{format_timestamp(end)}"
            f"{suffix}{line_ending}"
        )
        output.append("".join(lines) + separator)
        kept += 1

    if not kept and not dropped:
        raise ValueError("No subtitle cues found")
    return "".join(output), kept, dropped


def finite_decimal(value):
    try:
        number = Decimal(value)
    except InvalidOperation as error:
        raise argparse.ArgumentTypeError("expected a decimal number") from error
    if not number.is_finite():
        raise argparse.ArgumentTypeError("expected a finite decimal number")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 SRT file")
    parser.add_argument("output", type=Path, help="new SRT file")
    parser.add_argument("--offset", type=int, default=0, metavar="MS",
                        help="signed offset in milliseconds, e.g. -1000")
    parser.add_argument("--scale", type=finite_decimal, default=Decimal(1),
                        help="positive timestamp multiplier for correcting drift")
    args = parser.parse_args(argv)
    if args.scale <= 0:
        parser.error("--scale must be positive")

    try:
        source = args.input.read_bytes()
        result, kept, dropped = retime(
            source.decode("utf-8-sig"), args.offset, args.scale
        )
        encoding = "utf-8-sig" if source.startswith(b"\xef\xbb\xbf") else "utf-8"
        data = result.encode(encoding)
        with args.output.open("xb") as destination:
            destination.write(data)
    except (OSError, UnicodeError, ValueError, ArithmeticError) as error:
        print(f"CaptionShift: {error}", file=sys.stderr)
        return 1

    print(f"Wrote {kept} cues to {args.output} ({dropped} dropped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
