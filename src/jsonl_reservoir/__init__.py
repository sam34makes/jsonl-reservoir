"""Sample a JSON Lines stream uniformly without storing the entire input."""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import stat
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import BinaryIO, NoReturn


class RecordError(ValueError):
    """A physical line did not contain one UTF-8 JSON value."""

    def __init__(self, line: int) -> None:
        super().__init__(f"line {line}: expected one UTF-8 JSON value")
        self.line = line


def _invalid_constant(token: str) -> NoReturn:
    raise ValueError("Non-standard JSON numeric constant")


def sample(source: Iterable[bytes], size: int, seed: int) -> list[bytes]:
    """Validate every record and return up to size original records in input order."""
    rng = random.Random(seed)
    reservoir: list[tuple[int, bytes]] = []
    for number, raw in enumerate(source, start=1):
        record = raw.removesuffix(b"\n").removesuffix(b"\r")
        try:
            json.loads(record.decode("utf-8"), parse_constant=_invalid_constant)
        except (ValueError, RecursionError) as exc:
            raise RecordError(number) from exc

        if number <= size:
            reservoir.append((number, record))
        else:
            slot = rng.randrange(number)
            if slot < size:
                reservoir[slot] = (number, record)

    reservoir.sort()
    return [record for _, record in reservoir]


def _reject_output_file(source: BinaryIO) -> None:
    """Fail if stdout is redirected to the regular file being read."""
    try:
        read, written = os.fstat(source.fileno()), os.fstat(sys.stdout.fileno())
    except OSError:
        return
    if stat.S_ISREG(read.st_mode) and os.path.samestat(read, written):
        raise shutil.SameFileError


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a positive integer") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jsonl-sample", description=__doc__)
    parser.add_argument("input", metavar="INPUT", help="a JSON Lines file, or - to read stdin")
    parser.add_argument("--size", type=_positive_int, required=True, help="maximum records to keep")
    parser.add_argument("--seed", type=int, default=0, help="integer random seed (default: 0)")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            _reject_output_file(sys.stdin.buffer)
            records = sample(sys.stdin.buffer, args.size, args.seed)
        else:
            with Path(args.input).open("rb") as source:
                _reject_output_file(source)
                records = sample(source, args.size, args.seed)
        for record in records:
            sys.stdout.buffer.write(record + b"\n")
        sys.stdout.buffer.flush()
    except RecordError as exc:
        print(f"jsonl-sample: {exc}", file=sys.stderr)
        return 1
    except shutil.SameFileError:
        print("jsonl-sample: input and output are the same file.", file=sys.stderr)
        return 2
    except OSError:
        print("jsonl-sample: could not read input or write output.", file=sys.stderr)
        return 2
    return 0
