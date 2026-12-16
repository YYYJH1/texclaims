"""The coverage scan: negative-space auditing.

Inside every declared scan region, each number token must be covered by a
claim or an exemption — an unclaimed number is exactly where a fabricated
or stale figure hides.  The scan always runs the full check pass first, so
coverage can never be faked by a stale ledger.
"""

from __future__ import annotations

import re

from .anchor import _flex_escape
from .audit import CheckState, run_check
from .document import Document, percent_suffix
from .errors import LedgerError
from .ledger import Ledger, ScanRegion
from .report import UNMAPPED, Record, Report


def _locate(doc: Document, literal: str, which: str, region: ScanRegion,
            search_from: int = 0) -> tuple[int, int]:
    # Region bounds are literal source text, so they are located in the raw
    # document: a \label{...} makes a natural boundary and masking would hide
    # it.  Offsets are shared, since masking preserves length.
    pattern = re.compile(_flex_escape(literal), re.MULTILINE)
    hits = [m for m in pattern.finditer(doc.raw, search_from)]
    if len(hits) != 1:
        raise LedgerError(
            f"scan region {which} anchor {literal!r} in {region.file} matched "
            f"{len(hits)} time(s); it must match exactly once")
    return hits[0].span()


def _region_bounds(doc: Document, region: ScanRegion) -> tuple[int, int]:
    start = 0
    if region.start is not None:
        start = _locate(doc, region.start, "start", region)[1]
    end = len(doc.raw)
    if region.end is not None:
        end_span = _locate(doc, region.end, "end", region, search_from=start)
        end = end_span[0]
    if start >= end:
        raise LedgerError(f"scan region in {region.file} is empty or inverted")
    return start, end


def _covered(doc: Document, token_span: tuple[int, int],
             claimed: dict[int, tuple[int, str]]) -> bool:
    start, end = token_span
    occurrence = claimed.get(start)
    if occurrence is None:
        return False
    # A claim may capture "94.2" while the scan token is "94.2\%".  Only that
    # exact remainder counts: a claim capturing "88" must not vouch for the
    # token "88.9", whose decimals would then never be audited.
    claimed_end, _ = occurrence
    return claimed_end <= end and percent_suffix(doc.raw[claimed_end:end])


def _merge_regions(bounds: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in sorted(bounds):
        if merged and start <= merged[-1][1]:
            first, last = merged[-1]
            merged[-1] = (first, max(last, end))
        else:
            merged.append((start, end))
    return merged


def run_scan(ledger: Ledger, report: Report | None = None) -> CheckState:
    state = run_check(ledger, report)
    bounds: dict[str, list[tuple[int, int]]] = {}
    for region in ledger.scan_regions:
        doc = state.document(region.file)
        bounds.setdefault(region.file, []).append(_region_bounds(doc, region))
    for filename, regions in bounds.items():
        doc = state.document(filename)
        claimed = state.claimed_spans.get(filename, {})
        last_start = -1
        for start, end in _merge_regions(regions):
            for tok in doc.number_tokens(start, end):
                # A long token may intersect two even disjoint regions.
                if tok.start() <= last_start:
                    continue
                last_start = tok.start()
                if _covered(doc, tok.span(0), claimed):
                    continue
                line, column = doc.location(tok.start())
                state.report.add(Record(
                    status=UNMAPPED, name="-", file=filename,
                    line=line, column=column, claimed=tok.group(0),
                    note=doc.snippet(tok.start(), tok.end()),
                ))
    for name in ledger.unlisted_includes:
        state.report.warn(
            f"the manuscript pulls in {name!r}, which is not in 'documents'; "
            "nothing in it is audited")
    if not bounds:
        state.report.warn("no scan regions declared; coverage scan had nothing to do")
    else:
        # A multi-file paper is the normal case, and a document nobody scans is
        # a silent hole: the run goes green while a whole section is unaudited.
        for doc in ledger.documents:
            if doc not in bounds:
                state.report.warn(
                    f"{doc} has no scan region; nothing in it is checked for coverage")
    return state
