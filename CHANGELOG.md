# Changelog

## [Unreleased]

## [0.2.0] — 2026-12-16

### Added

- `check` and `scan` report source columns in JSON and with `--columns`.
  Use `--github` to annotate findings in GitHub Actions.
- `init --discover` and `scan --discover` follow local LaTeX sections recursively.

### Changed

- `scan --strict` requires a scan region for each listed document and
  rejects unlisted local sections referenced by supported include commands.
  Overlapping regions count each occurrence once. A boundary inside a number
  includes the entire number.
- Scan and anchor lookups reuse a per-document index. CSV rows are parsed
  incrementally.
- Summaries count waived occurrences. JSON also reports counts per exemption
  and returns `CONFIG_ERROR` for ledger or artifact errors.
- Selector errors identify the claim, capture group, or macro.
- `init` starts with an empty claim list and a commented example.
- The minimum PyYAML version is 6.0.3. CI tests Python 3.10 through 3.14
  and runs a separate advisory job on Python 3.15.
- The source distribution includes the demo, documentation, workflows,
  and tests. Release builds use PyPI Trusted Publishing.

### Fixed

- Preserve large integer counts through grouped, decimal, and exponent
  notation, integer scaling, explicit tolerances, and integer macro output.
- Reject negative tolerances, boolean results, duplicate keys, and
  malformed CSV rows. Preserve line breaks in quoted CSV fields.
- Keep measurements and assignments such as `width=128` visible in prose.
  Preserve active `\else` branches in `\iffalse` blocks.
- Reject partial number captures. Comment-only lines no longer split
  paragraphs for `near` anchors.
- Detect a missing final newline in `generate --check`.
- Preserve the exit code when the output pipe closes early and report
  out-of-range integers without crashing.

## [0.1.0] — 2026-08-08

Initial release with ledger schema v1, JSON and CSV sources, and the
`init`, `check`, `scan`, and `generate` commands.

[Unreleased]: https://github.com/YYYJH1/texclaims/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/YYYJH1/texclaims/releases/tag/v0.2.0
[0.1.0]: https://github.com/YYYJH1/texclaims/releases/tag/v0.1.0
