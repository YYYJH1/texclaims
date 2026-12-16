"""The check pass: reconcile every claim and exemption against the manuscript.

Produces the record stream and the per-file registry of claimed spans that
the coverage scan consumes.  Fail-closed rules enforced here:

* an anchor must occur exactly ``expect`` times (0 occurrences of a
  non-optional claim is MISS; any other mismatch is FAIL);
* every number occurrence may be claimed by at most one claim/exemption;
* sha256-pinned artifacts must hash to their pinned digest.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from .anchor import find_anchor_matches
from .artifact import load_artifact, select
from .compare import check_value
from .document import Document, parse_number, percent_suffix
from .errors import LedgerError
from .ledger import Claim, Exemption, Ledger, ValueRef
from .report import FAIL, MISS, PASS, Record, Report

Span = tuple[int, int]


@dataclass
class CheckState:
    ledger: Ledger
    report: Report
    documents: dict[str, Document] = field(default_factory=dict)
    artifacts: dict[str, Any] = field(default_factory=dict)
    # Per file, map each number's start offset to its end offset and owner.
    claimed_spans: dict[str, dict[int, tuple[int, str]]] = field(default_factory=dict)

    def document(self, rel_name: str) -> Document:
        if rel_name not in self.documents:
            self.documents[rel_name] = Document(self.ledger.root, rel_name)
        return self.documents[rel_name]

    def artifact(self, source: str) -> Any:
        if source not in self.artifacts:
            path = self.ledger.sources[source]
            self.artifacts[source] = load_artifact(path, f"sources.{source}")
        return self.artifacts[source]

    def resolve(self, ref: ValueRef, owner: str) -> int | float:
        try:
            return select(self.artifact(ref.source), ref.selector)
        except LedgerError as exc:
            raise LedgerError(f"[{ref.raw}] {exc}", path=owner) from exc

    def owner_of(self, rel_name: str, span: Span) -> str:
        return self.claimed_spans[rel_name][span[0]][1]

    def try_claim_span(self, rel_name: str, span: Span, owner: str) -> bool:
        """Register ownership of one number occurrence.

        Ownership is keyed on where the number *starts*: a claim capturing
        "12.7" and an exemption tokenising "12.7\\%" are the same occurrence,
        and only one entry may own it.
        """
        start, end = span
        spans = self.claimed_spans.setdefault(rel_name, {})
        if start in spans:
            return False
        spans[start] = (end, owner)
        return True


def _verify_pins(state: CheckState) -> None:
    for rel, digest in state.ledger.sha256_pins.items():
        h = hashlib.sha256()
        with open(state.ledger.root / rel, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        actual = h.hexdigest()
        if actual != digest:
            state.report.add(Record(
                status=FAIL, name="sha256-pin", file=rel,
                note=f"artifact hash {actual[:12]}… != pinned {digest[:12]}…",
            ))


def _check_claim(state: CheckState, claim: Claim) -> None:
    doc = state.document(claim.file)
    wanted = sorted(claim.groups) if claim.groups else []
    path = f"claim '{claim.name}'"
    matches = find_anchor_matches(claim.anchor, doc, wanted, path)

    if not matches:
        if not claim.optional:
            state.report.add(Record(
                status=MISS, name=claim.name, file=claim.file,
                note="anchor not found (re-anchor the claim; do not delete it)",
            ))
        return
    if len(matches) != claim.expect:
        line, column = doc.location(matches[0].span[0])
        state.report.add(Record(
            status=FAIL, name=claim.name, file=claim.file,
            line=line, column=column,
            note=f"anchor matched {len(matches)} time(s), expect {claim.expect}",
        ))
        return

    # Resolve expectations once per claim.
    expected: dict[int, int | float] = {}
    if claim.value is not None:
        expected[1] = claim.transform.apply(state.resolve(claim.value, path))
    else:
        for g, ref in claim.groups.items():
            expected[g] = claim.transform.apply(state.resolve(ref, f"{path} group {g}"))

    for match in matches:
        for hit in match.numbers:
            line, column = doc.location(hit.span[0])
            label = f"{claim.name}#g{hit.group}" if claim.groups else claim.name
            if not state.try_claim_span(claim.file, hit.span, claim.name):
                state.report.add(Record(
                    status=FAIL, name=label, file=claim.file, line=line,
                    column=column, claimed=hit.text,
                    note="this number occurrence is already claimed by "
                         f"{state.owner_of(claim.file, hit.span)!r}",
                ))
                continue
            target = expected[hit.group if claim.groups else 1]
            claimed = parse_number(hit.text)
            verdict = check_value(claimed, target, claim.abs_tol, claim.rel_tol)
            note = ""
            if not verdict.ok:
                diff = str(verdict.diff) if isinstance(verdict.diff, int) else f"{verdict.diff:.6g}"
                note = f"|claimed - expected| = {diff} exceeds {verdict.note} tolerance"
            state.report.add(Record(
                status=PASS if verdict.ok else FAIL, name=label,
                file=claim.file, line=line, column=column, claimed=hit.text,
                expected=target, tolerance=verdict.tolerance,
                note=note,
            ))


def _check_exemption(state: CheckState, exemption: Exemption) -> None:
    doc = state.document(exemption.file)
    path = f"exemption '{exemption.name}'"
    matches = find_anchor_matches(exemption.anchor, doc, [], path)
    if len(matches) != exemption.expect:
        line, column = doc.location(matches[0].span[0]) if matches else (None, None)
        state.report.add(Record(
            status=FAIL, name=exemption.name, file=exemption.file,
            line=line, column=column,
            note=f"exemption anchor matched {len(matches)} time(s), expect {exemption.expect}",
        ))
        return
    for match in matches:
        # An exemption covers every number token inside its anchor occurrence,
        # tokenised on the same view the coverage scan uses: on `masked` a
        # number glued to a control word could never be waived at all.
        start, end = match.span
        for tok in doc.number_tokens(start, end):
            # A percent suffix may sit outside the anchor, as it can for a
            # claim. Every other part of the number must fall inside it.
            if tok.start() < start or not percent_suffix(doc.raw[end:tok.end()]):
                continue
            if not state.try_claim_span(exemption.file, tok.span(0), exemption.name):
                line, column = doc.location(tok.start())
                state.report.add(Record(
                    status=FAIL, name=exemption.name, file=exemption.file,
                    line=line, column=column, claimed=tok.group(0),
                    note="this number occurrence is already claimed by "
                         f"{state.owner_of(exemption.file, tok.span(0))!r}",
                ))
            else:
                state.report.waive(exemption.name)


def run_check(ledger: Ledger, report: Report | None = None) -> CheckState:
    state = CheckState(ledger=ledger, report=report or Report())
    _verify_pins(state)
    for claim in ledger.claims:
        _check_claim(state, claim)
    for exemption in ledger.exemptions:
        _check_exemption(state, exemption)
    unused = set(ledger.patterns) - ledger.used_patterns
    for name in sorted(unused):
        state.report.warn(f"pattern {name!r} is defined but never used")
    return state
