"""Record model, output rendering, and exit-code policy.

Line protocol (stable, grep-friendly):

    PASS     <name> <file>:<line> claimed=<v> expected=<v> tol=<t>
    FAIL     <name> <file>:<line> ... :: <note>
    MISS     <name> <file> :: anchor not found
    UNMAPPED - <file>:<line> claimed=<t> :: <snippet>
    WARN     <message>

Ledger lines go to stdout; the summary/verdict line goes to stderr.
The summary includes a WAIVED counter for exempted number occurrences;
JSON also reports counts by exemption name. Waivers add no record lines.
Exit codes: 0 clean, 1 reconciliation failure, 2 configuration error.
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _in_float_range(value: int | float) -> bool:
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _jsonable(value: int | float | None) -> int | float | str | None:
    """Non-finite numbers become text; bare NaN is not valid JSON."""
    # JSON can represent an integer that float cannot. Keep the exact value
    # rather than crashing while rendering an already-failed audit.
    if value is None or isinstance(value, int) or _in_float_range(value):
        return value
    return str(value)


PASS = "PASS"
FAIL = "FAIL"
MISS = "MISS"
UNMAPPED = "UNMAPPED"
WAIVED = "WAIVED"

_FAILING = (FAIL, MISS, UNMAPPED)


def _escape(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def github_annotation(level: str, message: str, file: str | None = None,
                      line: int | None = None, column: int | None = None) -> str:
    """Encode a single Actions command, including untrusted manuscript text."""
    props = ""
    if file:
        props = " file=" + _escape(file).replace(":", "%3A").replace(",", "%2C")
        if line is not None:
            props += f",line={line}"
            if column is not None:
                props += f",col={column}"
    return f"::{level}{props}::{_escape(message)}"


@dataclass(frozen=True)
class Record:
    status: str
    name: str
    file: str
    line: int | None = None
    claimed: str | None = None
    expected: int | float | None = None
    tolerance: float | None = None
    note: str = ""
    column: int | None = None

    def render(self, columns: bool = False) -> str:
        loc = self.file if self.line is None else f"{self.file}:{self.line}"
        if columns and self.column is not None:
            loc += f":{self.column}"
        parts = [f"{self.status:<8} {self.name} {loc}"]
        if self.claimed is not None:
            parts.append(f"claimed={self.claimed}")
        if self.expected is not None:
            expected = (str(self.expected) if isinstance(self.expected, int)
                        else f"{self.expected:.10g}")
            parts.append(f"expected={expected}")
        if self.tolerance is not None:
            parts.append(f"tol={self.tolerance:.3g}")
        line = " ".join(parts)
        if self.note:
            line += f" :: {self.note}"
        return line


@dataclass
class Report:
    records: list[Record] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    # A non-strict scan reports uncovered numbers without failing the run, so
    # the rendered verdict has to agree with the exit code.
    unmapped_is_failure: bool = True
    waived: dict[str, int] = field(default_factory=dict)

    def add(self, record: Record) -> None:
        self.records.append(record)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def waive(self, name: str) -> None:
        # A greedy exemption can cover an entire sentence. Count its tokens
        # without emitting a line per token or changing reconciliation status.
        self.waived[name] = self.waived.get(name, 0) + 1

    def counts(self) -> dict[str, int]:
        counts = {PASS: 0, FAIL: 0, MISS: 0, UNMAPPED: 0,
                  WAIVED: sum(self.waived.values())}
        for record in self.records:
            counts[record.status] = counts.get(record.status, 0) + 1
        return counts

    @property
    def failed(self) -> bool:
        statuses = _FAILING if self.unmapped_is_failure else (FAIL, MISS)
        return any(r.status in statuses for r in self.records)

    def exit_code(self) -> int:
        return 1 if self.failed else 0

    def emit_text(self, columns: bool = False) -> None:
        for record in self.records:
            print(record.render(columns))
        sys.stdout.flush()  # or the summary on stderr overtakes the records
        for warning in self.warnings:
            print(f"WARN     {warning}", file=sys.stderr)
        self._emit_summary()

    def emit_github(self, root: Path) -> None:
        workspace = Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
        paths: dict[str, str | None] = {}
        for record in self.records:
            if record.status == PASS:
                continue
            level = "warning" if record.status == UNMAPPED and not self.unmapped_is_failure else "error"
            if record.file not in paths:
                path = (root / record.file).resolve()
                paths[record.file] = (path.relative_to(workspace).as_posix()
                                      if path.is_relative_to(workspace) else None)
            print(github_annotation(level, record.render(columns=True), paths[record.file],
                                    record.line, record.column))
        for warning in self.warnings:
            print(github_annotation("warning", warning))
        sys.stdout.flush()
        self._emit_summary()

    def _emit_summary(self) -> None:
        c = self.counts()
        verdict = "FAIL" if self.failed else "OK"
        print(
            f"== {c[PASS]} PASS, {c[FAIL]} FAIL, {c[MISS]} MISS, "
            f"{c[UNMAPPED]} UNMAPPED, {c[WAIVED]} WAIVED — {verdict} ==",
            file=sys.stderr,
        )

    def emit_json(self) -> None:
        payload = {
            "records": [
                {
                    "status": r.status,
                    "name": r.name,
                    "file": r.file,
                    "line": r.line,
                    "column": r.column,
                    "claimed": r.claimed,
                    "expected": _jsonable(r.expected),
                    "tolerance": _jsonable(r.tolerance),
                    "note": r.note,
                }
                for r in self.records
            ],
            "warnings": list(self.warnings),
            "waived": dict(self.waived),
            "summary": {**self.counts(), "verdict": "FAIL" if self.failed else "OK"},
        }
        # allow_nan would emit bare NaN/Infinity, which no strict JSON parser
        # accepts; a non-finite expectation is rendered as its text instead.
        json.dump(payload, sys.stdout, indent=2, sort_keys=True, allow_nan=False,
                  default=str)
        print()
