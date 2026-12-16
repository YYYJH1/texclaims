# Ledger reference

A ledger maps passages in a manuscript to fields in result files. Paths are
relative to the ledger's directory and must stay inside it. The default file
name is `claims.yaml`. Use `--ledger` to select another file.

This example runs against the files in [examples/demo](../examples/demo).
The required top-level fields are `version`, `documents`, `sources`, and
`claims`. The other sections are optional. Unknown fields and duplicate
YAML keys are configuration errors.

## Full schema (version 1)

```yaml
version: 1
documents: [paper.tex]
sources:
  summary: results/summary.json
  runs: results/runs.csv
defaults:
  file: paper.tex
patterns:
  latency_row: 'from \$([\d.]+) \\pm ([\d.]+)\$\\,ms to \$([\d.]+) \\pm ([\d.]+)\$\\,ms'
claims:
  - name: headline-improvement
    anchor: { template: 'throughput by {num}\%' }
    expect: 2
    value: 'summary:.improvement.throughput_pct'
  - name: latency-row
    anchor: { pattern: latency_row }
    expect: 1
    groups:
      1: 'summary:.baseline.mean_ms'
      2: 'summary:.baseline.std_ms'
      3: 'summary:.fastcache.mean_ms'
      4: 'summary:.fastcache.std_ms'
  - name: hit-rate
    anchor: { template: 'hit rate of {num}\%' }
    expect: 1
    value: 'runs:[] | .hit_rate | mean'
    transform: { scale: 100 }
  - name: seed-count
    anchor: { template: 'across {num} seeds' }
    expect: 2
    value: 'summary:.n_seeds'
    abs_tol: 0
exemptions:
  - name: confidence-level
    file: paper.tex
    anchor: { template: 'the {num}\% confidence level' }
    expect: 1
    reason: 'The protocol fixes the confidence level before the experiment.'
scan:
  regions:
    - { file: paper.tex, start: '\section{Evaluation}' }
emit:
  output: numbers.tex
  macros:
    - { name: HeadlineImprovement, value: 'summary:.improvement.throughput_pct', format: '.1f' }
    - { name: MeanHitRate, value: 'runs:[] | .hit_rate | mean', scale: 100, format: '.1f' }
```

## Anchoring

Each claim needs a unique `name`, a `file` listed in `documents`, an `anchor`,
an exact match count (`expect`), and either `value` or `groups`. Claim fields
other than `name` can be supplied in `defaults`. A claim overrides a default
by supplying the field itself.

- `template` matches literal text with flexible whitespace. Each `{num}`
  captures a number. Use a stable phrase or row label so the same anchor
  works when the result changes.
- `pattern` accepts a regular expression or a name from `patterns`. With
  `value` it uses the first capture. With `groups`, each numbered capture
  maps to its own field. Capture the entire number, including the sign.
- `near: { context: 'Mean utility of', occurrence: 2 }` selects the second
  number from the start of the context to the end of the paragraph.
  The default occurrence is 1.

The same bindings apply at every match. Use separate claims for table rows
that point to different fields. A required claim with zero matches reports
`MISS`. Set `optional: true` to allow zero matches in a draft. If the passage
appears, the exact count still applies.

Numbers may include a sign, Unicode minus, thousands separators (`50,000`,
`50{,}000`, `50\,000`), scientific notation, or a leading decimal point (`.05`).
Write a negative value as `$-5$`. A detached sign in `$- 5$` leaves a positive
number. A percent sign has no effect on the numeric value.

## Artifacts and selectors

A reference has the form `source:selector`. A JSON source can contain nested
objects or arrays. CSV headers supply field names and each row becomes an
object. Numeric cells are converted to numbers.

| Selector | Result |
|---|---|
| `summary:.methods["ca-mappo"].utility` | A field in a nested object |
| `summary:.per_seed[0].reward` | The first seed's reward |
| `runs:[] \| .hit_rate \| mean` | The mean hit rate over CSV rows |

`[]` expands a list or object. The built-in operations are `mean`, `median`,
`max`, `min`, `sum`, `len`, `abs`, `first`, and `last`. The final result must be
one number. Compute other derived quantities in the analysis script and
save them as fields.

`transform` applies `scale`, `negate`, `absolute`, then `offset`. The defaults
are `1`, `false`, `false`, and `0`. Use `scale: 100` to convert a ratio to a
percentage. For integer counts, the reader preserves integral JSON and CSV
values above 2^53 written in decimal or exponent notation within float range.

The default tolerance is half a unit in the last displayed place, adjusted
for the exponent. `12.7` allows a difference of `0.05` and `1.5e-3` allows
`0.00005`. Non-negative `abs_tol` and `rel_tol` replace this default. If
both are present, either can pass. Relative tolerance uses the magnitude
of the expected value.

To check file contents, map each path under `pinning.sha256` to its
64-character lowercase SHA-256 digest. A mismatch reports `FAIL`.

## Scan regions

`scan --strict` requires at least one claim and a region for every document.
The optional `start` and `end` markers are literal source text with flexible
whitespace. Each must match once, with the end searched after the start.
The markers themselves are excluded. Omit both to scan the entire file.

```yaml
documents: [main.tex, sections/results.tex, sections/discussion.tex]
scan:
  regions:
    - { file: main.tex, start: '\section{Introduction}' }
    - { file: sections/results.tex }
    - { file: sections/discussion.tex }
```

Overlapping regions count each occurrence once. A number intersecting a
boundary is checked in full.

`init --doc main.tex --discover` adds local `.tex` sections to both lists.
It follows literal `\input`, `\include`, `\subfile` and import commands
recursively, checking the ledger directory first, then the including file's
directory. It tries the given name and then appends `.tex`. Repeated and
circular references add each file once. Unresolved or external paths produce
warnings. Paths built by macros need manual entries.

`scan --discover` scans newly found sections in full for that run. It preserves
existing regions, skips the configured macro output and leaves the ledger
unchanged. Add a section to `documents` and `scan.regions` before writing
claims for it. Without discovery, an unlisted local section produces a
warning or, with `--strict`, a configuration error.

The TeX scanner masks comments, common verbatim environments, citation keys,
references, and recognised layout dimensions. It keeps the live `\else`
branch of `\iffalse`. Unknown nested conditionals inside `\iffalse` and
unterminated blocks raise a configuration error. Markdown is scanned as
plain text.

An exemption requires a unique name, file, anchor, exact match count, and
a reason of at least eight characters. Names are shared with claims.
An exemption covers every whole number in its match. Use `near` to exempt
one number in a sentence containing several. Each occurrence can belong
to only one claim or exemption.

## LaTeX macros

Run `texclaims generate` and include the output with `\input{numbers}`.
Use `\HeadlineImprovement\%` in the paper. Each macro needs a letters-only
name and a value reference. The optional `scale` defaults to 1. The default
`format` uses six significant figures and may produce scientific notation.
Use `.1f` for one decimal place or `d` for an integer count.

## Output

Use `--columns` with `check` or `scan` to print `file:line:column`. JSON
always includes `line` and `column`. Both start at 1 and count source
characters, including tabs as one character. Both are null for file-level
findings such as a missing anchor.

In a GitHub Actions job, run `texclaims scan --strict --github` after
installation. Errors point to paths relative to `GITHUB_WORKSPACE`.
Unmapped numbers produce warnings unless `--strict` is set. Successful
checks appear only in the summary. Choose one of `--columns`, `--json`
and `--github` per invocation.

`check` and `scan` print records to stdout and diagnostics and totals to
stderr. With `--json`, stdout contains `records`, `warnings`, `waived`, and
`summary`. The demo's JSON summary can be inspected with `jq`.

```console
$ texclaims check --json | jq -c '.summary'
{"FAIL":0,"MISS":0,"PASS":9,"UNMAPPED":0,"WAIVED":1,"verdict":"OK"}
```

`WAIVED` is the total number of exempted occurrences. The `waived` object
lists the count for each exemption.
A completed audit returns `OK` (exit 0) or `FAIL` (exit 1). For ledger or
artifact errors, `summary.verdict` is `CONFIG_ERROR` (exit 2). The message
appears in `error.message`, the record and warning lists are empty, and no
counts are reported.

To reproduce an uncovered number, insert `Throughput reached 8123 QPS. `
immediately before `All intervals use` in the original demo. After the
nine passing checks, the scan reports

```console
$ texclaims scan --ledger claims.yaml --strict
UNMAPPED - paper.tex:13 claimed=8123 :: .2\% across 5 seeds. Throughput reached 8123 QPS. All intervals use the 95\% confide
== 9 PASS, 0 FAIL, 0 MISS, 1 UNMAPPED, 1 WAIVED — FAIL ==
```

## Optional integration

For Claude Code, copy the [`skills/texclaims/` directory](../skills/texclaims/)
into `.claude/skills/`. Its instructions cover ledger setup and audit findings.
